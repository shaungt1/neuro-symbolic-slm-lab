"""Operations that change a model. Each writes a new checkpoint or adapter, never an in-place edit."""

import argparse
import hashlib
import json
import os
import random
import re
import shutil
import threading
import uuid
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from . import families, resources, store, surgery
from .distill import encode, signals, site
from .models import (
    ADAPTERS,
    CATALOG,
    MODELS,
    NAME,
    Engine,
    Sampling,
    Selection,
    homes,
    join_layers,
    lineage,
    load,
    locate,
    manifest,
    resolve,
)

ADAPTER_METHODS = ("lora", "qlora", "dora", "dpo", "distill")
TARGETS = dict(
    attention=["q_proj", "v_proj"],
    all_attention=["q_proj", "k_proj", "v_proj", "o_proj"],
    all_linear=[
        "q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"
    ],
)  # fmt: skip


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    prompt: str = Field(min_length=1, max_length=16000)
    answer: str | None = Field(default=None, min_length=1, max_length=4096)


def cases(file, answers=True):
    records = []
    for line, row in resources.records(file.name, file.read_bytes()):
        try:
            answer = resources.as_text(row["answer"]) if row.get("answer") not in (None, "") else None
            prompt = "\n\n".join(filter(None, [row.get("context"), row["prompt"]]))
            records.append(Case(prompt=prompt, answer=answer))
        except (KeyError, ValueError) as e:
            raise ValueError(f"{file.name}, line {line}: {str(e)[:200]}") from e
    if not records or (answers and any(not r.answer for r in records)):
        raise ValueError(
            "Provide nonempty JSONL with prompt and answer for every example"
        )
    return records


class Pair(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    prompt: str = Field(min_length=1, max_length=16000)
    chosen: str = Field(min_length=1, max_length=4096)
    rejected: str = Field(min_length=1, max_length=4096)


def preferences(file):
    rows = []
    for line, row in resources.records(file.name, file.read_bytes()):
        try:
            rows.append(Pair(prompt=row["prompt"], **{k: resources.as_text(row[k]) for k in ("chosen", "rejected")}))
        except (KeyError, ValueError) as e:
            raise ValueError(f"{file.name}, line {line}: needs prompt, chosen and rejected. {str(e)[:150]}") from e
    if not rows:
        raise ValueError(f"{file.name} has no rows")
    return rows


def activity(model, tokenizer, records, max_length):
    """Mean absolute feed-forward activation per channel over calibration prompts."""
    import torch

    totals, handles, count = {}, [], 0
    for i, layer in enumerate(model.model.layers):

        def hook(module, inputs, i=i):
            x = inputs[0].detach().float().abs().sum(dim=(0, 1))
            totals[i] = totals.get(i, 0) + x

        handles.append(layer.mlp.down_proj.register_forward_pre_hook(hook))
    try:
        with torch.inference_mode():
            for record in records:
                ids = tokenizer.apply_chat_template(
                    [dict(role="user", content=record.prompt)],
                    add_generation_prompt=True,
                    tokenize=True,
                    return_dict=False,
                )[:max_length]
                model(input_ids=torch.tensor([ids], device=model.device), use_cache=False)
                count += len(ids)
    finally:
        for handle in handles:
            handle.remove()
    return {i: (t / count).cpu() for i, t in totals.items()}


def measure(target, records, opts):
    """Watch the calibration prompts on the GPU. The full copy is then cut in memory."""
    import gc

    import torch

    from .devices import cuda

    if cuda() is None:
        tokenizer, model = load(target, cpu=True)
        return activity(model, tokenizer, records, opts.window), "bf16 on CPU"
    print("Measuring channel activity on an NF4 copy", flush=True)
    copy = Selection(model=target.model, precision="nf4")
    tokenizer, model = load(copy)
    try:
        return activity(model, tokenizer, records, opts.window), "nf4 on GPU"
    finally:
        del model
        gc.collect()
        torch.cuda.empty_cache()


def drop_layers(model, remove):
    """Delete whole decoder layers and renumber the rest."""
    total = model.config.num_hidden_layers
    remove = sorted(set(remove))
    if not remove or remove[0] < 0 or remove[-1] >= total or len(remove) >= total:
        raise ValueError(f"Choose layers between 0 and {total - 1}, and keep at least one")
    info = arrange(model, [(None, i) for i in range(total) if i not in remove])
    return dict(info, removed_layers=remove)


def arrange(model, order, donors=None):
    """Rebuild a model from a list of (donor, layer): leave out, move, repeat or bring in layers.

    `donors` holds the loaded models the other layers come from. Afterwards the result is compared
    with an empty model made from the new settings, so a saved copy is known to load again.
    """
    import copy

    import torch
    from transformers import AutoModelForCausalLM

    if not surgery.movable(model):
        raise ValueError(
            "This model shares attention state and per-layer embeddings between layers. "
            "Layer removal is supported for 12B. Use prune for E4B and E2B."
        )
    before, config = model.num_parameters(), model.config
    mine, seen, picked, picks = list(model.model.layers), set(), [], []
    for donor, i in order:
        source = donors[donor] if donor else model
        layer = source.model.layers[i] if donor else mine[i]
        # Every use is saved as its own weights, because a file cannot store one layer twice.
        picked.append(copy.deepcopy(layer) if (donor, i) in seen else layer)
        seen.add((donor, i))
        picks.append((source.config, i))
    surgery.place(model, picked, join_layers(config, picks))
    model.config = model.model.config
    with torch.device("meta"):
        empty = AutoModelForCausalLM.from_config(model.config)
    want = {k: tuple(v.shape) for k, v in empty.state_dict().items()}
    have = {k: tuple(v.shape) for k, v in model.state_dict().items()}
    if want != have:
        odd = sorted(k for k in want.keys() | have.keys() if want.get(k) != have.get(k))
        raise ValueError(f"These layers do not form a working model. First difference: {odd[0]}")
    return dict(parameters_before=before, parameters_after=model.num_parameters(), layers_before=len(mine),
                layers_after=len(picked))


ONE_WIDTH = ("A saved model has one feed-forward width for all its layers. In chosen layers, only a rehearsal is possible. "
             "Turn on Rehearsal only, or leave the layers empty to cut them all")  # fmt: skip


def prune(model, fraction, active=None, ledger=None, mask=False, only=None):
    """Rank matching gate/up/down channels and physically replace all three tensors.

    `active` adds measured activations to the ranking. `ledger` receives, per layer, exactly
    which channels were removed and how much of the ranking score they carried. `mask` silences
    the same channels and keeps every shape, to test the cut before making it. `only` limits it to some
    layers. That works with `mask` alone, because a saved model has one width for all its layers.
    """
    import torch

    if not 0 < fraction < 1:
        raise ValueError("Prune fraction must be between zero and one")
    if only is not None and len(only) < len(model.model.layers) and not mask:
        raise ValueError(ONE_WIDTH)
    old = model.config.intermediate_size
    # Block quantizers pack rows in groups of 256. Other widths would be stored less compactly.
    block = 256 if old % 256 == 0 else 1
    width = round(old * (1 - fraction) / block) * block
    if not 0 < width < old:
        raise ValueError(f"This share leaves {width} of {old} channels. Choose another share")
    before = model.num_parameters()
    with torch.no_grad():
        for index, layer in enumerate(model.model.layers):
            if only is not None and index not in only:
                continue
            mlp = layer.mlp
            up, gate, down = mlp.up_proj, mlp.gate_proj, mlp.down_proj
            if up.out_features not in (old, 2 * old) or any(
                p.bias is not None for p in (up, gate, down)
            ):
                raise ValueError("Requires a dense gated, bias-free MLP")
            count = width * (up.out_features // old)
            if active is None:
                rank = (
                    up.weight.float().norm(dim=1)
                    * gate.weight.float().norm(dim=1)
                    * down.weight.float().norm(dim=0)
                )
            else:
                rank = active[index].to(down.weight.device) * down.weight.float().norm(
                    dim=0
                )
            keep = rank.topk(count).indices.sort().values
            if ledger is not None:
                gone = torch.ones_like(rank, dtype=torch.bool)
                gone[keep] = False
                ledger.append(
                    dict(
                        layer=index,
                        removed=gone.nonzero().flatten().tolist(),
                        score_share=float(rank[gone].sum() / rank.sum()),
                    )
                )
            if mask:
                gone = torch.ones_like(rank, dtype=torch.bool)
                gone[keep] = False
                down.weight[:, gone] = 0
                continue
            for proj, dim in ((up, 0), (gate, 0), (down, 1)):
                proj.weight = torch.nn.Parameter(
                    proj.weight.index_select(dim, keep).contiguous()
                )
                proj.out_features, proj.in_features = proj.weight.shape
            mlp.intermediate_size = count
    if not mask:
        model.config.intermediate_size = width
    return dict(
        parameters_before=before,
        parameters_after=model.num_parameters(),
        width=width,
        masked=mask,
        only=only,
    )


def examples(tokenizer, records, max_length):
    for record in records:
        prefix, answer = encode(tokenizer, record.prompt, record.answer)
        if len(prefix) + len(answer) > max_length:
            raise ValueError(
                f"An example has {len(prefix) + len(answer)} tokens. Raise --window above "
                f"{max_length} or shorten it"
            )
        yield prefix + answer, [-100] * len(prefix) + answer


def likelihood(model, ids, labels):
    """How likely the model finds this answer: the sum of the log-probabilities of its words."""
    import torch

    at = next(i for i, x in enumerate(labels) if x != -100)
    logits = model(input_ids=torch.tensor([ids], device=model.device), use_cache=False).logits[0, at - 1 : -1].float()
    want = torch.tensor(labels[at:], device=logits.device)
    return logits.log_softmax(-1).gather(1, want[:, None]).sum()


def compared(model, tokenizer, records, opts):
    """Both answers of every pair, with how likely the model finds them before any training."""
    import torch

    better = examples(tokenizer, [Case(prompt=r.prompt, answer=r.chosen) for r in records], opts.window)
    worse = examples(tokenizer, [Case(prompt=r.prompt, answer=r.rejected) for r in records], opts.window)
    out = []
    model.eval()
    with torch.no_grad(), model.disable_adapter():
        for n, (a, b) in enumerate(zip(better, worse, strict=True), 1):
            out.append((*a, *b, float(likelihood(model, *a) - likelihood(model, *b))))
            print(f"reading pairs {n}/{len(records)}", flush=True)
    model.train()
    return out


def fit(model, tokenizer, records, opts, soft=None, base=None, every=None):
    """Train on reviewed answers. `soft` adds the teacher's decision preference per record. `base` says which
    weights it starts from, so an interrupted run only continues from its own savepoint."""
    import torch

    from .distill import loss as decision_loss
    from .savepoints import Savepoint

    if opts.method != "full":
        from peft import LoraConfig, get_peft_model

        model.requires_grad_(False)
        model = get_peft_model(
            model,
            LoraConfig(
                r=opts.rank,
                lora_alpha=opts.alpha or 2 * opts.rank,
                lora_dropout=opts.dropout,
                target_modules=TARGETS[opts.targets],
                use_dora=opts.method == "dora" or opts.dora,
                use_rslora=opts.rslora,
                task_type="CAUSAL_LM",
                layers_to_transform=surgery.numbers(opts.only, len(surgery.blocks(model))),
            ),
        )
        model.enable_input_require_grads()
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False}
    )
    model.train()
    named = {n: p for n, p in model.named_parameters() if p.requires_grad}
    params = list(named.values())
    optimizer = torch.optim.AdamW(params, lr=opts.lr, weight_decay=opts.weight_decay)

    def loss_of(ids, labels, extra=None):
        out = model(
            input_ids=torch.tensor([ids], device=model.device),
            labels=torch.tensor([labels], device=model.device),
            use_cache=False,
        )
        if extra is None:
            return out.loss
        at, tokens, target = extra
        return out.loss + opts.soft_weight * decision_loss(out.logits[0, at], tokens, target)

    def preference(ids, labels, other, others, before):
        """Direct preference optimization: move towards the better answer, measured from where the model started."""
        gap = likelihood(model, ids, labels) - likelihood(model, other, others)
        return -torch.nn.functional.logsigmoid(opts.beta * (gap - before))

    order = random.Random(opts.seed)
    dpo = opts.method == "dpo"
    if dpo:
        loss_of = preference
        pairs = compared(model, tokenizer, records, opts)
    else:
        pairs = list(examples(tokenizer, records, opts.window))
    if soft:
        for i, (record, target) in enumerate(zip(records, soft, strict=True)):
            if target:
                before, tokens, _ = site(tokenizer, record.prompt, record.answer, opts.field, opts.choices)
                pairs[i] = (*pairs[i], (len(before) - 1, tokens, target))
    held = []
    if opts.validation:
        order.shuffle(pairs)
        cut = max(1, round(len(pairs) * opts.validation))
        if cut >= len(pairs):
            raise ValueError("Not enough examples for the validation share")
        held, pairs = pairs[:cut], pairs[cut:]
    losses, validation = [], []
    step = opts.accumulate
    updates = -(-len(pairs) // step) * opts.epochs
    # Start gently, then slow down towards the end when asked to.
    schedule = torch.optim.lr_scheduler.LambdaLR(
        optimizer,
        lambda n: min(1.0, (n + 1) / (opts.warmup + 1))
        * (max(0.05, 1 - n / updates) if opts.decay else 1.0),
    )
    if opts.keep_best and not held:
        raise ValueError("Keeping the best epoch needs a validation share")
    safe = Savepoint(opts, base, [[p[:4] for p in x] if dpo else x for x in (pairs, held)], named, optimizer, schedule, order, every)
    line, first, begin, best = list(range(len(pairs))), 0, 0, None
    if not opts.fresh and (was := safe.load()):
        line, first, begin = was["line"], was["epoch"], was["start"]
        losses, validation, best = was["losses"], was["validation"], was["best"]
        print(f"Continuing an interrupted run at epoch {first + 1}, example {begin}", flush=True)
    for epoch in range(first, opts.epochs):
        if not begin:
            order.shuffle(line)
        for start in range(begin, len(line), step):
            safe.save(dict(line=line, epoch=epoch, start=start, losses=losses, validation=validation, best=best))
            group = [pairs[i] for i in line[start : start + step]]
            optimizer.zero_grad(set_to_none=True)
            for example in group:
                loss = loss_of(*example)
                if not torch.isfinite(loss):
                    raise ValueError("Nonfinite training loss")
                (loss / len(group)).backward()
                losses.append(float(loss.detach()))
            torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
            optimizer.step()
            schedule.step()
            print(
                f"epoch {epoch + 1}/{opts.epochs} "
                f"example {min(start + step, len(pairs))}/{len(pairs)} "
                f"loss {losses[-1]:.4f}",
                flush=True,
            )
        begin = 0
        if held:
            model.eval()
            with torch.no_grad():
                validation.append(sum(float(loss_of(*(p if dpo else p[:2]))) for p in held) / len(held))
            model.train()
            print(f"validation loss {validation[-1]:.4f}", flush=True)
            if opts.keep_best and validation[-1] == min(validation):
                best = dict(epoch=epoch + 1, params={n: p.detach().cpu().clone() for n, p in named.items()})
    if best:
        with torch.no_grad():
            for n, p in named.items():
                p.copy_(best["params"][n])
        print(f"Kept epoch {best['epoch']} of {opts.epochs}, which had the lowest validation loss", flush=True)
    model.savepoint = safe  # Removed when the result is saved.
    return model, dict(
        losses=losses,
        validation_losses=validation,
        kept_epoch=best and best["epoch"],
        trainable=sum(p.numel() for p in params),
        examples=len(pairs),
        peak_gpu_mb=round(torch.cuda.max_memory_allocated(model.device) / 2**20)
        if model.device.type == "cuda"
        else None,
    )


def same(expected, answer):
    """Exact text, or equal JSON values regardless of spacing and evidence order."""

    def shape(text):
        try:
            data = json.loads(text)
        except ValueError:
            return text.strip()
        if isinstance(data, dict) and isinstance(data.get("evidence"), list):
            data["evidence"] = sorted(map(str, data["evidence"]))
        return data

    return shape(expected) == shape(answer)


def teach(teacher, records, opts):
    """The teacher's own full answers, for prompts that may not have a reviewed answer."""
    engine = Engine()
    pairs = []
    try:
        for case in records:
            chunks = []
            engine.generate(
                teacher,
                [dict(role="user", content=case.prompt)],
                Sampling(limit=opts.limit, seed=opts.seed),
                threading.Event(),
                chunks.append,
            )
            pairs.append(Case(prompt=case.prompt, answer="".join(chunks)))
            print(f"teacher {len(pairs)}/{len(records)}", flush=True)
    finally:
        engine.clear()
    return pairs


def prefer(teacher, records, opts):
    engine = Engine()
    try:
        return signals(*engine.prepare(teacher), records, opts.field, opts.choices)
    finally:
        engine.clear()


def choices(records, field):
    """The decisions that appear in the reviewed answers."""
    found = set()
    for r in records:
        try:
            value = json.loads(r.answer)[field]
        except (ValueError, KeyError, TypeError) as e:
            raise ValueError(f'Every answer must be JSON with a "{field}" field') from e
        if not isinstance(value, str):
            raise ValueError(f'"{field}" must be text in every answer')
        found.add(value)
    if len(found) < 2:
        raise ValueError(f'The examples need at least two different values of "{field}"')
    return sorted(found)


def size_of(folder):
    return sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())


def check_space(dest, needed):
    """Hours of work must not end because the drive is full."""
    home = next(p for p in dest.parents if p.exists())
    free = shutil.disk_usage(home).free
    if needed + 2 * 2**30 > free:
        raise ValueError(f"This can need {needed / 2**30:.1f} GB on the drive, and 2 GB must stay free. "
                         f"Only {free / 2**30:.1f} GB is free. Remove something or move a model to another drive")  # fmt: skip


def run(opts):
    import torch
    import transformers

    transformers.set_seed(opts.seed)
    method = opts.method
    target = Selection(model=opts.model, precision=opts.precision, adapter=opts.adapter)
    base = resolve(target)
    info = dict(
        id=uuid.uuid4().hex,
        base=opts.model,
        root=lineage(opts.model)[-1],
        revision=base["revision"],
        method=method,
        reason=opts.reason,
        experiment=opts.experiment,
        created=store.now(),
        options=vars(opts),
        torch=str(torch.__version__),
        transformers=transformers.__version__,
    )
    records = None
    needs_data = method in (*ADAPTER_METHODS, "full", "combine")
    if needs_data and not opts.data:
        raise ValueError("--data is required")
    if opts.data:
        records = preferences(opts.data) if method == "dpo" else cases(
            opts.data,
            needs_data and method != "combine" and not (method == "distill" and opts.transfer == "answers"),
        )
        info["data_sha256"] = hashlib.sha256(opts.data.read_bytes()).hexdigest()
    if not opts.out or not re.fullmatch(NAME, opts.out):
        raise ValueError("Specify --out with a new local identifier")
    adapter = method in ADAPTER_METHODS
    kind = "adapters" if adapter else "models"
    shared = ADAPTERS if adapter else MODELS
    dest = (store.folder(opts.experiment) / kind if opts.experiment else shared) / opts.out
    if opts.out in CATALOG or any(p.name == opts.out for p, _ in homes(kind)):
        raise ValueError(f"The name {opts.out} is already used. Choose another")
    if (method == "merge") != bool(target.adapter):
        raise ValueError("--adapter is required for merge, and only there")
    if method == "qlora" and opts.precision != "nf4":
        raise ValueError("QLoRA requires --precision nf4")
    if method in ("full", "lora", "prune", "drop-layers", "arrange", "silence", "merge", "onnx", "gguf", "combine", "average",
                  "trim-experts") and (
        opts.precision != "bf16"
    ):
        raise ValueError("Use BF16 weights")
    if method == "quantize" and opts.precision not in ("nf4", "int8"):
        raise ValueError("Choose --precision nf4 or int8")
    if method in ("prune", "drop-layers", "arrange", "silence", "trim-experts") and not opts.reason.strip():
        raise ValueError("--reason is required. Record why this structure is removed")
    if method == "prune" and opts.importance == "activation" and not records:
        raise ValueError("Ranking by activation needs calibration prompts. Choose a calibration file (--data)")
    if method == "prune" and opts.only and not opts.mask:
        raise ValueError(ONE_WIDTH)
    if method == "trim-experts" and not records:
        raise ValueError("Choosing experts needs typical prompts (--data)")
    others = [(m, d) for m, d in ((opts.second, opts.second_data), (opts.third, opts.third_data),
                                  (opts.fourth, opts.fourth_data)) if m]  # fmt: skip
    if method == "combine":
        if any(not d for _, d in others):
            raise ValueError("Every expert needs its own example texts")
        info["experts_data"] = {m: hashlib.sha256(d.read_bytes()).hexdigest() for m, d in others}
    if adapter and manifest(locate(opts.model)).get("precision"):
        raise ValueError("Train on the unquantized parent and choose the precision here")
    needed = sum(size_of(locate(m)) for m in {opts.model, *(m for m, _ in others if method == "combine")})
    check_space(dest, 0 if adapter else needed * (0.6 if method == "quantize" else 1.05))
    staging = dest.with_name(f".{info['id']}.{os.getpid()}")  # lab/jobs.py cleans up after a crash.
    try:
        if method in ("gguf", "onnx"):
            from . import export

            staging.mkdir(parents=True)
            info.update(getattr(export, method)(locate(opts.model), staging, opts, records))
        else:
            produce(method, target, records, opts, info, staging, adapter)
        info["output_bytes"] = size_of(staging)
        (staging / "model.json").write_text(
            json.dumps(info, indent=2, default=str), encoding="utf8"
        )
        staging.rename(dest)
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise
    print("Saved", dest, flush=True)
    return dest


def save_checkpoint(model, tokenizer, folder, shard_size="50GB"):
    """Keep the text model's own tensor names. The published files use the names of the full
    multimodal model, which would not match the text-only config saved beside them. Models with experts keep the
    published names, one file entry per expert, because other programs expect those."""
    own = families.experts(model.config.to_dict()) and not model.config.model_type.startswith("gemma")
    model.save_pretrained(folder, save_original_format=bool(own), max_shard_size=shard_size)
    tokenizer.save_pretrained(folder)


def produce(method, target, records, opts, info, staging, adapter):
    """Methods that load the model with PyTorch and save a changed copy."""
    import transformers

    soft = None
    if method == "distill":
        teacher = Selection(
            model=opts.teacher,
            precision=opts.teacher_precision,
            adapter=opts.teacher_adapter,
        )
        info["teacher"] = resolve(teacher)
        if opts.transfer == "decisions":
            opts.choices = info["choices"] = choices(records, opts.field)
            soft = info["soft_targets"] = prefer(teacher, records, opts)
            used = sum(t is not None for t in soft)
            info["teacher_answers"] = dict(total=len(soft), kept=used, verified=len(soft))
            print("Teacher preferences used", used, "of", len(soft), flush=True)
            if not used:
                raise ValueError("The teacher preferred a wrong decision in every example")
        else:
            answers = teach(teacher, records, opts)
            kept = [
                a
                for r, a in zip(records, answers)
                if a.answer and (r.answer is None or same(r.answer, a.answer))
            ]
            info["teacher_answers"] = dict(
                total=len(answers),
                kept=len(kept),
                verified=sum(r.answer is not None for r in records),
            )
            print("Teacher answers kept", len(kept), "of", len(answers), flush=True)
            if not kept:
                raise ValueError("No teacher answer matched the reviewed answers")
            records = kept
            info["pseudo_labels"] = [x.model_dump() for x in records]
        transformers.set_seed(opts.seed)
    if method == "average":
        from . import experts

        mixed = [opts.model, *(m for m in (opts.second, opts.third, opts.fourth) if m)]
        experts.alike(mixed)
        tokenizer, model = experts.average(mixed)
        info.update(averaged=mixed, parameters_before=model.num_parameters(), parameters_after=model.num_parameters())
        print("Saving", flush=True)
        staging.mkdir(parents=True)
        return save_checkpoint(model, tokenizer, staging, opts.shard_size)
    if method == "combine":
        from . import experts

        files = [(opts.model, opts.data), *((m, d) for m, d in (
            (opts.second, opts.second_data), (opts.third, opts.third_data), (opts.fourth, opts.fourth_data)) if m)]  # fmt: skip
        tokenizer, model, stats = experts.combine(
            [m for m, _ in files], [[c.prompt for c in cases(d, answers=False)] for _, d in files], opts.per_word, opts.window, opts.shared)
        info.update(stats)
        print("Saving", flush=True)
        staging.mkdir(parents=True)
        return save_checkpoint(model, tokenizer, staging, opts.shard_size)
    found = None
    if method == "trim-experts":
        import gc

        import torch

        from . import experts

        tokenizer, model = load(target)
        found = info["experts_used"] = experts.usage(model, tokenizer, [r.prompt for r in records], opts.window)
        del model
        gc.collect()
        torch.cuda.empty_cache()
    active = None
    if method == "prune" and opts.importance == "activation":
        active, info["ranking"] = measure(target, records, opts)
    print("Loading", target.model, target.precision, flush=True)
    tokenizer, model = load(
        target,
        training=adapter or method == "full",
        cpu=method in ("prune", "drop-layers", "arrange", "silence", "merge", "trim-experts"),
        keep=surgery.numbers(opts.keep) if method == "quantize" else None,
    )
    ledger = []
    if method == "prune":
        info.update(prune(model, opts.fraction, active, ledger, opts.mask,
                          surgery.numbers(opts.only, len(model.model.layers))))
    elif method == "trim-experts":
        stats, ledger = experts.trim(model, found, opts.experts)
        info.update(stats)
    elif method == "drop-layers":
        info.update(drop_layers(model, [int(x) for x in opts.layers.split(",") if x]))
    elif method == "arrange":
        from . import workbench

        order = workbench.parse(opts.design)
        workbench.check(opts.model, order)
        off = [x for x in opts.off.split(",") if x]
        surgery.check(off)
        donors = {d: load(Selection(model=d), cpu=True)[1] for d in {d for d, _ in order if d}}
        info.update(design=workbench.text(order), donors=sorted(donors), **arrange(model, order, donors))
        if off:
            info.update(surgery.silence(model, off))
    elif method == "silence":
        parts = [x for x in opts.off.split(",") if x]
        surgery.check(parts)
        if not parts:
            raise ValueError("Choose at least one part to switch off")
        info.update(surgery.silence(model, parts))
    elif method == "merge":
        info["adapter"] = dict(name=opts.adapter, **manifest(locate(opts.adapter, "adapters")))
        model = model.merge_and_unload(safe_merge=True)
    elif method == "quantize":
        info.update(precision=opts.precision, kept=surgery.numbers(opts.keep))
    else:
        model, stats = fit(model, tokenizer, records, opts, soft, info["revision"] or info["base"])
        info.update(stats)
    print("Saving", flush=True)
    staging.mkdir(parents=True)
    if adapter:
        model.save_pretrained(staging, safe_serialization=True)
    else:
        save_checkpoint(model, tokenizer, staging, opts.shard_size)
    if hasattr(model, "savepoint"):
        model.savepoint.done()
    if ledger:
        (staging / "pruning.json").write_text(json.dumps(ledger), encoding="utf8")


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "method",
        choices=[
            "lora", "qlora", "dora", "dpo", "full", "distill", "merge", "average", "prune", "combine", "trim-experts",
            "drop-layers", "arrange", "silence", "quantize", "gguf", "onnx",
        ],
    )  # fmt: skip
    p.add_argument("--model", default="e4b")
    p.add_argument("--adapter")
    p.add_argument("--precision", choices=["bf16", "nf4", "int8"], default="bf16")
    p.add_argument("--teacher", default="12b")
    p.add_argument("--teacher-precision", default="nf4")
    p.add_argument("--teacher-adapter")
    p.add_argument("--transfer", choices=["answers", "decisions"], default="answers")
    p.add_argument("--soft-weight", type=float, default=0.25)
    p.add_argument("--field", default="decision", help="distill: the answer field that holds the decision")
    p.add_argument("--experiment", help="save the result in this experiment, for example EXP-003")
    p.add_argument("--out")
    p.add_argument("--reason", default="", help="why this variant exists")
    p.add_argument("--data", type=Path)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--limit", type=int, default=256)
    p.add_argument("--fraction", type=float, default=0.1)
    p.add_argument("--importance", choices=["activation", "weight"], default="activation")
    p.add_argument("--mask", action="store_true", help="prune: silence, do not remove")
    p.add_argument("--layers", default="", help="comma-separated layer numbers")
    p.add_argument("--only", default="", help="prune and training: work on these layers only, such as 3,7-9")
    p.add_argument("--keep", default="", help="quantize, gguf: layers to store with more bits, such as 0,1,47")
    p.add_argument("--keep-type", default="Q8_0", help="gguf: precision of the layers in --keep")
    p.add_argument("--design", default="", help="arrange: the layers in order, such as 0-11,13,12,20-47")
    p.add_argument("--off", default="", help="silence, arrange: parts such as layer:12,attention:3,mlp:3")
    p.add_argument("--rank", type=int, default=8)
    p.add_argument("--targets", choices=list(TARGETS), default="attention")
    p.add_argument("--alpha", type=int, default=0, help="adapter strength, 0 = twice the rank")
    p.add_argument("--dropout", type=float, default=0.0)
    p.add_argument("--weight-decay", type=float, default=0.01)
    p.add_argument("--warmup", type=int, default=0, help="steps before the full learning rate")
    p.add_argument("--decay", action="store_true", help="lower the learning rate towards the end")
    p.add_argument("--dora", action="store_true", help="use DoRA with qlora or distill")
    p.add_argument("--rslora", action="store_true")
    p.add_argument("--beta", type=float, default=0.1, help="dpo: how firmly to stay near the model's own style")
    p.add_argument("--experts", type=int, default=0, help="trim-experts: how many to keep in every layer")
    p.add_argument("--shared", choices=["average", "first"], default="average",
                   help="combine: where attention and the other weights come from")
    p.add_argument("--per-word", type=int, default=1, help="combine: experts used for every word")
    for name in ("second", "third", "fourth"):
        p.add_argument(f"--{name}", help="combine, average: another model")
        p.add_argument(f"--{name}-data", type=Path, help="combine: example texts for that expert")
    p.add_argument("--lr", type=float, default=1e-4)
    p.add_argument("--epochs", type=int, default=1)
    p.add_argument("--accumulate", type=int, default=1)
    p.add_argument("--validation", type=float, default=0.0, help="held-out share")
    p.add_argument("--keep-best", action="store_true", help="keep the epoch with the lowest validation loss")
    p.add_argument("--fresh", action="store_true", help="start over, even if an interrupted run could go on")
    p.add_argument("--window", type=int, default=1024)
    p.add_argument("--shard-size", default="50GB")
    p.add_argument("--quant", default="Q4_K_M")
    p.add_argument("--output-type", default="", help="gguf: precision of the final layer")
    p.add_argument("--embedding-type", default="", help="gguf: precision of the word table")
    p.add_argument("--blocks", type=int, default=0, help="onnx: export first N layers")
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    if min(args.epochs, args.rank, args.window, args.limit, args.lr, args.accumulate) <= 0:
        raise SystemExit("Training settings must be positive")
    if not 0 <= args.validation < 1:
        raise SystemExit("Validation share must be from 0 up to 1")
    try:
        run(args)
    except (ValueError, FileExistsError) as e:
        raise SystemExit(f"Stopped: {e}") from e
