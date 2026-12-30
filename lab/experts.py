"""Mixture of experts: see which experts a model uses, keep only those, or build one from ordinary models.

A layer with experts holds several feed-forward blocks. A small router picks a few of them for every word.
So a large file can answer as fast as a small one, but all experts still have to fit in memory.

python -m lab.experts look --model NAME --data texts.jsonl
"""

import argparse
import json
from pathlib import Path

from . import store
from .families import EXPERTS
from .models import Selection, load, locate
from .paths import STATE

HOME = STATE / "experts"
WORDS = 4000  # Word pieces per expert and layer that the new router learns from. More changes little.
PARTNER = dict(llama="mixtral", mistral="mixtral", qwen3="qwen3_moe")
SHARED = ("vocab_size", "hidden_size", "intermediate_size", "num_hidden_layers", "num_attention_heads",
          "num_key_value_heads", "head_dim", "hidden_act", "max_position_embeddings", "rms_norm_eps", "rope_parameters",
          "tie_word_embeddings", "bos_token_id", "eos_token_id", "pad_token_id", "sliding_window")  # fmt: skip
SAME = SHARED[:7]  # Experts of another shape do not fit in one layer.


def blocks(model):
    """[(layer, block, router)] for every layer with experts."""
    found = []
    for i, layer in enumerate(model.model.layers):
        for block in layer.children():
            router = getattr(block, "gate", None) or getattr(block, "router", None)
            if hasattr(block, "experts") and router is not None:
                found.append((i, block, router))
    if not found:
        raise ValueError("This model has no experts")
    return found


def tokens(tokenizer, text, window):
    return tokenizer.apply_chat_template([dict(role="user", content=text)], add_generation_prompt=True,
                                         tokenize=True, return_dict=False)[:window]  # fmt: skip


def usage(model, tokenizer, prompts, window=1024):
    """How often each expert is chosen, and how much weight it gets, while the model reads the prompts."""
    import torch

    rows, handles, read = {}, [], 0
    for layer, _, router in blocks(model):

        def hook(module, inputs, output, layer=layer):
            logits, scores, picked = output
            row = rows.setdefault(layer, torch.zeros(2, logits.shape[-1], dtype=torch.float64))
            picked = picked.reshape(-1).cpu()
            row[0].index_add_(0, picked, torch.ones(len(picked), dtype=torch.float64))
            row[1].index_add_(0, picked, scores.reshape(-1).double().cpu())

        handles.append(router.register_forward_hook(hook))
    try:
        with torch.inference_mode():
            for n, text in enumerate(prompts, 1):
                ids = tokens(tokenizer, text, window)
                model(input_ids=torch.tensor([ids], device=model.device), use_cache=False)
                read += len(ids)
                print(f"read {n}/{len(prompts)}", flush=True)
    finally:
        for handle in handles:
            handle.remove()
    return dict(words=read, layers=[
        dict(layer=i, chosen=[round(float(x), 5) for x in row[0] / read],
             weight=[round(float(x), 5) for x in row[1] / row[1].sum()]) for i, row in sorted(rows.items())])  # fmt: skip


def look(opts):
    """Measure the experts of one model and keep the result for its page."""
    from .operations import cases

    records = cases(opts.data, answers=False)
    tokenizer, model = load(Selection(model=opts.model))
    found = dict(usage(model, tokenizer, [r.prompt for r in records], opts.window), model=opts.model,
                 when=store.now(), texts=len(records), data=opts.data.name)  # fmt: skip
    HOME.mkdir(parents=True, exist_ok=True)
    store.write(HOME / f"{opts.model}.json", json.dumps(found))
    for row in found["layers"]:
        idle = sum(x == 0 for x in row["chosen"])
        print(f"layer {row['layer']}: {idle} of {len(row['chosen'])} experts were never chosen", flush=True)
    return found


def seen(model):
    """The last measurement, or None."""
    file = HOME / f"{model}.json"
    return json.loads(file.read_bytes()) if file.is_file() else None


def trim(model, found, keep):
    """Keep the experts that carried the most weight in each layer, and remove the others for good."""
    import torch
    from transformers import AutoModelForCausalLM

    config = model.config
    key = next(k for k in EXPERTS if getattr(config, k, None))
    count, picks = getattr(config, key), config.num_experts_per_tok
    if (getattr(config, "n_group", None) or 1) > 1:
        raise ValueError("The experts of this model work in fixed groups, so single ones cannot be removed")
    if not picks <= keep < count:
        raise ValueError(f"Keep from {picks} to {count - 1} experts. This model uses {picks} for every word")
    before, share, gone = model.num_parameters(), {r["layer"]: r["weight"] for r in found["layers"]}, []
    for layer, block, router in blocks(model):
        weight = torch.tensor(share[layer])
        stay = weight.topk(keep).indices.sort().values
        out = sorted(set(range(count)) - set(stay.tolist()))
        gone.append(dict(layer=layer, removed=out, score_share=round(float(weight[out].sum()), 5)))
        for part in (router, block.experts):
            for name, p in [*part.named_parameters(recurse=False), *part.named_buffers(recurse=False)]:
                if p.shape[:1] != (count,):
                    raise ValueError(f"Unknown part of an expert: {name}")
                cut = p.index_select(0, stay).contiguous()
                setattr(part, name, torch.nn.Parameter(cut) if isinstance(p, torch.nn.Parameter) else cut)
    setattr(config, key, keep)
    with torch.device("meta"):
        want = {k: v.shape for k, v in AutoModelForCausalLM.from_config(config).state_dict().items()}
    if want != {k: v.shape for k, v in model.state_dict().items()}:
        raise ValueError("The smaller model would not load again")
    return dict(parameters_before=before, parameters_after=model.num_parameters(), experts_before=count,
                experts_after=keep), gone  # fmt: skip


def settings(model):
    return json.loads((locate(model) / "config.json").read_bytes())


def alike(models):
    """Can the weights of these models be averaged? Says why not, before anything is loaded."""
    if len(set(models)) < 2:
        raise ValueError("Choose at least two different models")
    first = settings(models[0])
    for name in models:
        other = settings(name)
        if other.get("quantization_config"):
            raise ValueError(f"{name} is compressed. Use the originals and compress the result")
        if other.get("model_type") != first.get("model_type"):
            raise ValueError(f"{name} is another kind of model than {models[0]}")
    if len({(locate(m) / "tokenizer.json").read_bytes() for m in models}) > 1:
        raise ValueError("These models split text into different word pieces")


def fits(models):
    """Can these models become the experts of one? Says why not, before anything is loaded."""
    first = settings(models[0])
    kind = first.get("model_type")
    if len(models) < 2:
        raise ValueError("Choose at least two models")
    if kind not in PARTNER:
        raise ValueError(f"Building with experts works for Llama, Mistral and Qwen 3 models. {models[0]} is a {kind} model")
    for name in models:
        other = settings(name)
        if other.get("model_type") != kind or any(other.get(k) != first.get(k) for k in SAME):
            raise ValueError(f"{name} has another structure than {models[0]}. All experts need the same kind, width and layers")
        if other.get("attention_bias") or other.get("mlp_bias"):
            raise ValueError(f"{name} uses extra bias values, which models with experts do not have")
        if other.get("quantization_config"):
            raise ValueError(f"{name} is compressed. Use the originals and compress the result")
    words = {(locate(m) / "tokenizer.json").read_bytes() for m in models}
    if len(words) > 1:
        raise ValueError("These models split text into different word pieces, so they cannot share one router")
    return kind


def heard(model, tokenizer, texts, window):
    """What each layer's feed-forward block receives while the model reads these texts."""
    import torch

    kept, handles = [[] for _ in model.model.layers], []
    for i, layer in enumerate(model.model.layers):
        handles.append(layer.mlp.register_forward_pre_hook(lambda m, x, i=i: kept[i].append(x[0][0].float().cpu())))
    try:
        with torch.inference_mode():
            for text in texts:
                model(input_ids=torch.tensor([tokens(tokenizer, text, window)], device=model.device), use_cache=False)
                if sum(map(len, kept[0])) >= WORDS:
                    break
    finally:
        for handle in handles:
            handle.remove()
    return [torch.cat(x)[:WORDS] for x in kept]


def router(groups, rounds=60):
    """Learn from examples which expert a word belongs to. One weight row per expert, no bias."""
    import torch

    x = torch.cat(groups)
    y = torch.cat([torch.full((len(g),), n) for n, g in enumerate(groups)])
    size = x.square().mean().sqrt().clamp(min=1e-6)
    x, balance = x / size, torch.tensor([len(y) / len(groups) / len(g) for g in groups])
    weight = torch.zeros(len(groups), x.shape[1], requires_grad=True)
    steps = torch.optim.LBFGS([weight], max_iter=rounds, line_search_fn="strong_wolfe")

    def error():
        steps.zero_grad()
        loss = torch.nn.functional.cross_entropy(x @ weight.T, y, weight=balance) + 0.01 * weight.square().sum()
        loss.backward()
        return loss

    steps.step(error)
    return (weight.detach() / size).float()


def average(models, each=None):
    """One model whose every weight is the mean of several models. `each` sees every model before it is let go."""
    import torch

    total, base, words = {}, None, None
    for name in models:
        print("Loading", name, flush=True)
        tokenizer, model = load(Selection(model=name), cpu=True)
        if each:
            each(model)
        mine = dict(model.named_parameters())
        if base is None:
            base, words, total = model, tokenizer, {k: p.detach().float().clone() for k, p in mine.items()}
            continue
        if {k: p.shape for k, p in mine.items()} != {k: t.shape for k, t in total.items()}:
            raise ValueError(f"{name} has another structure than {models[0]}, so their weights cannot be averaged")
        for key, p in mine.items():
            total[key].add_(p.detach())
    with torch.no_grad():
        for key, p in base.named_parameters():
            p.copy_(total.pop(key).div_(len(models)))
    return words, base


def gather(models, shared):
    """The feed-forward blocks of every model, and one model that holds everything else.

    `average`: attention and all other weights are the mean of the models. `first`: they come from the first model.
    """
    import torch

    parts = []

    def blocks(model):
        parts.append([(torch.cat([x.mlp.gate_proj.weight, x.mlp.up_proj.weight]).detach().clone(),
                       x.mlp.down_proj.weight.detach().clone()) for x in model.model.layers])  # fmt: skip

    if shared == "average":
        words, base = average(models, blocks)
    else:
        for name in models[1:] + models[:1]:  # The first one last, so that only one is in memory.
            print("Loading", name, flush=True)
            words, base = load(Selection(model=name), cpu=True)
            blocks(base)
        parts.insert(0, parts.pop())
    if all(torch.equal(a, b) for other in parts[1:] for x, y in zip(parts[0], other) for a, b in zip(x, y)):
        raise ValueError(
            "The feed-forward parts of these models are all the same, so there is nothing to choose between. "
            "LoRA changes only attention unless Layers to adapt is set to all_linear. Train them again that way, "
            "or use Average models"
        )
    return words, base, [list(x) for x in zip(*parts)]


def combine(models, texts, picks=1, window=1024, shared="average"):
    """One model whose layers hold the feed-forward blocks of several models. `shared` says where the rest comes from.

    A router is trained for every layer on example texts for each expert. Every fifth text is kept back
    to measure how often the router finds the right expert.
    """
    import torch
    from transformers import AutoConfig, AutoModelForCausalLM

    kind = fits(models)
    if len(texts) != len(models) or any(len(t) < 5 for t in texts):
        raise ValueError("Every expert needs at least 5 example texts")
    if not 1 <= picks <= len(models):
        raise ValueError("A word can use from one to all experts")
    tokenizer, base, parts = gather(models, shared)
    learn, check = [], []
    for n, group in enumerate(texts):
        check.append(heard(base, tokenizer, group[::5], window))
        learn.append(heard(base, tokenizer, [t for i, t in enumerate(group) if i % 5], window))
        print(f"read {n + 1}/{len(texts)}", flush=True)
    old, count = base.config, len(models)
    extra = (dict(num_local_experts=count) if PARTNER[kind] == "mixtral" else
             dict(num_experts=count, moe_intermediate_size=old.intermediate_size, decoder_sparse_step=1,
                  mlp_only_layers=[], norm_topk_prob=True))  # fmt: skip
    have = old.to_dict()
    config = AutoConfig.for_model(PARTNER[kind], num_experts_per_tok=picks, dtype="bfloat16",
                                  **{k: have[k] for k in SHARED if k in have}, **extra)  # fmt: skip
    with torch.device("meta"):
        model = AutoModelForCausalLM.from_config(config)
    state = {k: v for k, v in base.state_dict().items() if ".mlp." not in k}
    gates, right = [], []
    for i in range(old.num_hidden_layers):
        gates.append(router([g[i] for g in learn]))
        score = [float((g[i] @ gates[i].T).argmax(-1).eq(n).float().mean()) for n, g in enumerate(check)]
        right.append(sum(score) / count)
        print(f"router {i + 1}/{old.num_hidden_layers} right {right[-1]:.1%}", flush=True)
    for i, gate in enumerate(gates):
        at = f"model.layers.{i}.mlp."
        state[at + "gate.weight"] = gate.to(torch.bfloat16)
        state[at + "experts.gate_up_proj"] = torch.stack([p[0] for p in parts[i]])
        state[at + "experts.down_proj"] = torch.stack([p[1] for p in parts[i]])
    model.load_state_dict(state, assign=True, strict=True)
    model.tie_weights()
    model.generation_config = base.generation_config
    return tokenizer, model, dict(
        parameters_before=base.num_parameters(), parameters_after=model.num_parameters(), experts=models,
        experts_per_word=picks, other_weights=shared, router_right=[round(r, 4) for r in right], router_chance=round(1 / count, 4))  # fmt: skip


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("action", choices=["look"])
    p.add_argument("--model", required=True)
    p.add_argument("--data", type=Path, required=True)
    p.add_argument("--window", type=int, default=1024)
    p.add_argument("--experiment", help="accepted for the app, not needed")
    try:
        look(p.parse_args())
    except ValueError as e:
        raise SystemExit(f"Stopped: {e}") from e


if __name__ == "__main__":
    main()
