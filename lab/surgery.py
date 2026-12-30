"""Switch parts of a loaded model off, measure what that does, and make it permanent.

Switches are live: nothing is reloaded and nothing is saved. A part that is off still computes,
because later layers can reuse its attention state, but it no longer adds anything to the result.
"""

import copy
import re
from contextlib import contextmanager

SWITCH = r"^(layer|attention|mlp):\d{1,4}$"
PARTS = ("layer", "attention", "mlp")
MODULES = dict(attention="self_attn", mlp="mlp")
# Short and varied on purpose. They show damage quickly. They do not replace a real test.
PROBES = [
    "The capital of France is Paris. The capital of Japan is Tokyo. The capital of Italy is Rome.",
    "If every editor is a member, and Maya is an editor, then Maya is a member. Leo is not a member, "
    "so Leo cannot be an editor.",
    'def add(a, b):\n    """Return the sum of two numbers."""\n    return a + b\n\nprint(add(2, 3))  # 5',
    '{"name": "Sarah", "role": "mentor", "years": 7, "available": true}',
    "To make tea, boil the water, pour it over the leaves, wait three minutes, and then remove the leaves.",
    "Twelve boxes hold six pens each, so there are seventy-two pens. If ten are lost, sixty-two remain.",
]


def blocks(model):
    """The decoder layers, also when an adapter wraps the model."""
    inner = model
    if hasattr(inner, "peft_config"):
        inner = inner.base_model.model
    layers = getattr(getattr(inner, "model", None), "layers", None)
    if layers is None:
        raise ValueError("The lab does not know where this model keeps its layers")
    return layers


def first(value, replacement):
    return (replacement, *value[1:]) if isinstance(value, tuple) else replacement


def bypass(module, args, kwargs, output):
    given = args[0] if args else kwargs["hidden_states"]
    out = output[0] if isinstance(output, tuple) else output
    return first(output, given.to(out.device))


def silence_output(module, args, output):
    import torch

    out = output[0] if isinstance(output, tuple) else output
    return first(output, torch.zeros_like(out))


def switch(model, off):
    """Turn exactly these parts off. Calling again with fewer turns the others back on."""
    for handle in getattr(model, "_lab_switches", []):
        handle.remove()
    model._lab_switches = []
    if not off:
        return
    layers = blocks(model)
    for name in sorted(set(off)):
        part, index = name.split(":")
        if int(index) >= len(layers):
            raise ValueError(f"This model has layers 0 to {len(layers) - 1}")
        layer = layers[int(index)]
        if part == "layer":
            handle = layer.register_forward_hook(bypass, with_kwargs=True)
        else:
            module = getattr(layer, MODULES[part], None)
            if module is None:
                raise ValueError(f"Layer {index} has no separate {part} part")
            handle = module.register_forward_hook(silence_output)
        model._lab_switches.append(handle)


def inner(model):
    """The part that holds the layers and runs them, also when an adapter wraps the model."""
    blocks(model)
    return (model.base_model.model if hasattr(model, "peft_config") else model).model


def place(model, picked, config):
    """Put these layer objects into the model, numbered from zero, with settings that match."""
    import torch

    core = inner(model)
    old = core.config
    core.layers = torch.nn.ModuleList(picked)
    for i, layer in enumerate(core.layers):
        for module in layer.modules():
            if hasattr(module, "layer_idx"):
                module.layer_idx = i
    for module in model.modules():
        if getattr(module, "config", None) is old:
            module.config = config
    if hasattr(core, "first_kv_shared_layer_idx"):
        core.first_kv_shared_layer_idx = len(picked) - (getattr(config, "num_kv_shared_layers", 0) or 0)


def movable(model):
    config = inner(model).config
    return not (getattr(config, "num_kv_shared_layers", 0) or getattr(config, "hidden_size_per_layer_input", 0))


@contextmanager
def arranged(model, order):
    """Run a model with its layers in another order, left out or repeated. No weights are copied,
    and the model is exactly as before afterwards."""
    from .models import keep_layers

    core = inner(model)
    old, config = list(core.layers), core.config
    if not movable(model):
        raise ValueError("The layers of this model share information, so their order cannot change")
    if not order or max(order) >= len(old) or min(order) < 0:
        raise ValueError(f"This model has layers 0 to {len(old) - 1}")
    seen, picked = set(), []
    for i in order:
        layer = old[i]
        if i in seen:  # A second use needs its own number, but reads the same weights.
            same = {id(x): x for x in (*layer.parameters(), *layer.buffers(), config)}
            layer = copy.deepcopy(layer, same)
        seen.add(i)
        picked.append(layer)
    try:
        place(model, picked, keep_layers(config, order))
        yield
    finally:
        place(model, old, config)


def silence(model, off):
    """Write the same switches into the weights, so a saved copy behaves the same way."""
    import torch

    layers, count = blocks(model), 0
    with torch.no_grad():
        for name in sorted(set(off)):
            part, index = name.split(":")
            if int(index) >= len(layers):
                raise ValueError(f"This model has layers 0 to {len(layers) - 1}")
            layer = layers[int(index)]
            last = []
            if part in ("layer", "attention"):
                last.append(getattr(layer.self_attn, "o_proj", None))
            if part in ("layer", "mlp"):
                last.append(getattr(layer.mlp, "down_proj", None))
            if part == "layer" and hasattr(layer, "per_layer_projection"):
                last.append(layer.per_layer_projection)
            if None in last:
                raise ValueError("This model's layers are built differently. It cannot be silenced yet")
            for proj in last:
                count += int(proj.weight.count_nonzero())
                proj.weight.zero_()
                if proj.bias is not None:
                    proj.bias.zero_()
            if part == "layer" and hasattr(layer, "layer_scalar"):
                layer.layer_scalar.fill_(1)
    return dict(switched_off=sorted(set(off)), weights_silenced=count,
                parameters_after=model.num_parameters())  # fmt: skip


def encode(tokenizer, texts, chat, longest=160):
    out = []
    for text in texts:
        if chat:
            ids = tokenizer.apply_chat_template([dict(role="user", content=text)], tokenize=True,
                                                add_generation_prompt=True, return_dict=False)  # fmt: skip
        else:
            ids = list(tokenizer(text)["input_ids"])
            # Gemma 4 does not add its start mark by itself, and predicts nonsense without it.
            begin = tokenizer.bos_token_id
            if begin is not None and ids[:1] != [begin]:
                ids.insert(0, begin)
        if len(ids) > 1:
            out.append(list(ids)[:longest])
    if not out:
        raise ValueError("Give at least one text to measure with")
    return out


def predictions(model, ids):
    import torch

    with torch.inference_mode():
        tokens = torch.tensor([ids], device=model.device)
        return model(input_ids=tokens, use_cache=False).logits[0].float().log_softmax(-1)


def loss(logp, ids):
    import torch

    following = torch.tensor(ids[1:], device=logp.device)
    return float(-logp[:-1].gather(1, following[:, None]).mean())


def compare(model, batch, base, off):
    """How far the predictions move when these parts are off."""
    switch(model, off)
    return against(model, batch, base)


def against(model, batch, base):
    """The model as it is now, next to its first predictions."""
    shift = agree = change = tokens = 0
    for ids, before in zip(batch, base):
        after, reference = predictions(model, ids), before["logp"].to(model.device).float()
        shift += float((reference.exp() * (reference - after)).sum())
        agree += int((before["top"] == after.argmax(-1).cpu()).sum())
        change += (loss(after, ids) - before["loss"]) * (len(ids) - 1)
        tokens += len(ids)
    scored = tokens - len(batch)
    return dict(shift=round(max(0.0, shift / tokens), 5), agreement=round(agree / tokens, 4),
                loss_change=round(change / scored, 5), verdict=verdict(agree / tokens))  # fmt: skip


def verdict(agreement):
    """A plain label for a quick look. The cut-offs are the lab's own, not a standard."""
    if agreement >= 0.98:
        return "Barely changes"
    if agreement >= 0.9:
        return "Small change"
    if agreement >= 0.7:
        return "Large change"
    return "Likely broken"


def study(tokenizer, model, off, texts, chat, scan, stop, report, order=None):
    """Measure one set of switches, or every layer in turn on top of them. With `order`, measure a
    whole new design, whose switches are numbered in the new order.

    `report` receives progress. Returns rows with the most harmless part first when scanning.
    """
    batch = encode(tokenizer, texts or PROBES, chat and bool(texts))
    count = len(blocks(model))
    already = set(off)
    try:
        switch(model, [])
        base = []
        for ids in batch:
            logp = predictions(model, ids)
            # Half precision saves memory. The top choice and the loss are taken before rounding.
            base.append(dict(logp=logp.half().cpu(), top=logp.argmax(-1).cpu(), loss=loss(logp, ids)))
        original = round(sum(b["loss"] for b in base) / len(base), 4)
        if order is not None:
            with arranged(model, order):
                try:
                    row = dict(part=None, **compare(model, batch, base, already))
                finally:
                    switch(model, [])
            report(dict(done=1, total=1, row=row))
        rows, total = ([row], 0) if order is not None else ([], count if scan else 1)
        for i in range(total):
            if stop.is_set():
                break
            extra = {f"{scan}:{i}"} if scan else set()
            if scan and extra & already:
                continue
            row = dict(part=next(iter(extra), None), **compare(model, batch, base, already | extra))
            rows.append(row)
            report(dict(done=i + 1, total=total, row=row))
    finally:
        switch(model, [] if order is not None else off)
    return dict(off=sorted(already), scan=scan, layers=count, texts=len(batch),
                tokens=sum(map(len, batch)), own_texts=bool(texts), loss=original, rows=rows)  # fmt: skip


def trace(tokenizer, model, prompt, off=(), top=5):
    """Follow one prompt through the layers: what each layer changes, and which next word the model
    would say if it stopped there (the "logit lens")."""
    import torch

    ids = encode(tokenizer, [prompt], True, 512)[0]
    held, hooks, core = [], [], inner(model)
    head = model.get_output_embeddings()

    def keep(module, args, kwargs, output):
        given = args[0] if args else kwargs["hidden_states"]
        out = output[0] if isinstance(output, tuple) else output
        held.append((given[0].float(), out[0].float()))

    try:
        switch(model, off)
        hooks = [layer.register_forward_hook(keep, with_kwargs=True) for layer in core.layers]
        final = predictions(model, ids)[-1]
        rows = []
        for i, (before, after) in enumerate(held):
            change = (after - before).norm(dim=-1) / before.norm(dim=-1).clamp_min(1e-9)
            alike = torch.cosine_similarity(before, after, dim=-1)
            with torch.inference_mode():
                state = core.norm(after[-1:].to(next(core.norm.parameters()).dtype))
                guess = head(state.to(head.weight.dtype if head.weight.is_floating_point() else state.dtype))
            chance = guess[0].float().softmax(-1)
            best = chance.topk(top)
            # The first position is a fixed start mark. It would hide what happens to the real words.
            rows.append(dict(layer=i, change=round(float(change[1:].mean()), 4), alike=round(float(alike[1:].mean()), 4),
                             words=[dict(word=tokenizer.decode([int(k)]), share=round(float(v), 4))
                                    for v, k in zip(best.values, best.indices)]))
        best = final.exp().topk(top)
        answer = [dict(word=tokenizer.decode([int(k)]), share=round(float(v), 4)) for v, k in zip(best.values, best.indices)]
    finally:
        for hook in hooks:
            hook.remove()
    settled = len(rows)
    while settled and rows[settled - 1]["words"][0]["word"] == answer[0]["word"]:
        settled -= 1
    return dict(prompt=prompt, tokens=len(ids), rows=rows, answer=answer, settled=settled if settled < len(rows) else None)


def numbers(text, count=None):
    """Layer numbers written as 3,7-9. Empty means every layer, and gives None."""
    if not str(text or "").strip():
        return None
    out = set()
    for bit in str(text).split(","):
        m = re.fullmatch(r"\s*(\d{1,4})(?:-(\d{1,4}))?\s*", bit)
        if not m or int(m[2] or m[1]) < int(m[1]):
            raise ValueError("Write layer numbers such as 3,7-9")
        out.update(range(int(m[1]), int(m[2] or m[1]) + 1))
    if count is not None and max(out) >= count:
        raise ValueError(f"This model has layers 0 to {count - 1}")
    return sorted(out)


def check(names):
    for name in names:
        if not re.fullmatch(SWITCH, name):
            raise ValueError(f"Unknown part: {name}. Use layer:5, attention:5 or mlp:5")
