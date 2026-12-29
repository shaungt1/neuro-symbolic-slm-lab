"""Offline text experiments. Outputs are new checkpoints or adapters, never in-place edits."""

import argparse
import hashlib
import json
import re
import threading
import uuid
from pathlib import Path

from pydantic import BaseModel, ConfigDict, Field

from . import runs
from .models import ADAPTERS, MODELS, NAME, Engine, Selection, load, resolve


class Case(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    prompt: str = Field(min_length=1, max_length=16000)
    answer: str | None = Field(default=None, min_length=1, max_length=4096)
    association: str = "atlas"


def cases(file, answers=True):
    records = [
        Case.model_validate_json(line)
        for line in file.read_bytes().splitlines()
        if line.strip()
    ]
    if not records or (answers and any(not r.answer for r in records)):
        raise ValueError(
            "Provide nonempty JSONL with prompt and answer for every example"
        )
    return records


def scores(expected, predicted):
    from sklearn.metrics import accuracy_score, precision_recall_fscore_support

    p, r, f, _ = precision_recall_fscore_support(
        expected, predicted, average="macro", zero_division=0
    )
    return dict(
        accuracy=float(accuracy_score(expected, predicted)),
        macro_precision=float(p),
        macro_recall=float(r),
        macro_f1=float(f),
    )


def batch(target, records, opts):
    predictions = []
    gold = []
    ids = []
    for record in records:
        events = []
        req = runs.Request(
            prompt=record.prompt,
            expected=record.answer,
            association=record.association,
            graph=opts.graph,
            targets=[target],
            seed=opts.seed,
            limit=opts.limit,
        )
        runs.execute(req, threading.Event(), events.append)
        result = events[-1].get("run")
        if not result or result["status"] != "complete":
            raise RuntimeError(result["trace"][-1]["detail"] if result else events[-1])
        gold.append(record.answer.casefold())
        predictions.append(result["answer"].strip().casefold())
        ids.append(result["id"])
    return dict(**scores(gold, predictions), runs=ids)


def prune(model, fraction):
    """Rank matching gate/up/down channels and physically replace all three tensors."""
    import torch

    if not 0 < fraction < 1:
        raise ValueError("Prune fraction must be between zero and one")
    old = model.config.intermediate_size
    width = int(old * (1 - fraction))
    if width < 1:
        raise ValueError("No channels left")
    before = model.num_parameters()
    with torch.no_grad():
        for layer in model.model.layers:
            mlp = layer.mlp
            up, gate, down = mlp.up_proj, mlp.gate_proj, mlp.down_proj
            if up.out_features not in (old, 2 * old) or any(
                p.bias is not None for p in (up, gate, down)
            ):
                raise ValueError("Requires a dense gated, bias-free MLP")
            count = width * (up.out_features // old)
            rank = (
                up.weight.float().norm(dim=1)
                * gate.weight.float().norm(dim=1)
                * down.weight.float().norm(dim=0)
            )
            keep = rank.topk(count).indices.sort().values
            for proj, dim in ((up, 0), (gate, 0), (down, 1)):
                proj.weight = torch.nn.Parameter(
                    proj.weight.index_select(dim, keep).contiguous()
                )
                proj.out_features, proj.in_features = proj.weight.shape
            mlp.intermediate_size = count
    model.config.intermediate_size = width
    return dict(
        parameters_before=before, parameters_after=model.num_parameters(), width=width
    )


def examples(tokenizer, records, max_length):
    for record in records:
        user = [dict(role="user", content=record.prompt)]
        prefix = tokenizer.apply_chat_template(
            user, add_generation_prompt=True, tokenize=True, return_dict=False
        )
        full = tokenizer.apply_chat_template(
            user + [dict(role="assistant", content=record.answer)],
            tokenize=True,
            return_dict=False,
        )
        if (
            full[: len(prefix)] != prefix
            or len(full) <= len(prefix)
            or len(full) > max_length
        ):
            raise ValueError(
                "Invalid chat template boundary or example exceeds training window"
            )
        yield full, [-100] * len(prefix) + full[len(prefix) :]


def fit(model, tokenizer, records, opts):
    import torch

    if opts.method != "full":
        from peft import LoraConfig, get_peft_model

        model.requires_grad_(False)
        model = get_peft_model(
            model,
            LoraConfig(
                r=opts.rank,
                lora_alpha=2 * opts.rank,
                target_modules=["q_proj", "v_proj"],
                task_type="CAUSAL_LM",
            ),
        )
        model.enable_input_require_grads()
    model.gradient_checkpointing_enable(
        gradient_checkpointing_kwargs={"use_reentrant": False}
    )
    model.train()
    params = [p for p in model.parameters() if p.requires_grad]
    optimizer = torch.optim.AdamW(params, lr=opts.lr)
    losses = []
    for _ in range(opts.epochs):
        for ids, labels in examples(tokenizer, records, opts.window):
            optimizer.zero_grad(set_to_none=True)
            loss = model(
                input_ids=torch.tensor([ids], device=model.device),
                labels=torch.tensor([labels], device=model.device),
                use_cache=False,
            ).loss
            if not torch.isfinite(loss):
                raise ValueError("Nonfinite training loss")
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0, error_if_nonfinite=True)
            optimizer.step()
            losses.append(float(loss.detach()))
    return model, dict(losses=losses, trainable=sum(p.numel() for p in params))


def teach(teacher, records, opts):
    engine = Engine()
    pairs = []
    try:
        for case in records:
            chunks = []
            engine.generate(
                teacher,
                [dict(role="user", content=case.prompt)],
                opts.limit,
                opts.seed,
                0,
                threading.Event(),
                chunks.append,
            )
            pairs.append(Case(prompt=case.prompt, answer="".join(chunks)))
    finally:
        engine.clear()
    return pairs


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
        revision=base["revision"],
        method=method,
        options=vars(opts),
        torch=str(torch.__version__),
        transformers=transformers.__version__,
    )
    if method not in ("prune", "quantize"):
        if not opts.data:
            raise ValueError("--data is required")
        records = cases(opts.data, method != "distill")
        info["data_sha256"] = hashlib.sha256(opts.data.read_bytes()).hexdigest()
    if method == "evaluate":
        info.update(batch(target, records, opts))
        dest = runs.RUNS / ("evaluation-" + info["id"] + ".json")
        dest.write_text(json.dumps(info, default=str, indent=2))
        print(dest, info["accuracy"])
        return
    if not opts.out or not re.fullmatch(NAME, opts.out):
        raise ValueError("Specify --out with a new local identifier")
    adapter = method in ("lora", "qlora", "distill")
    dest = (ADAPTERS if adapter else MODELS) / opts.out
    if dest.exists() or opts.out in ("e4b", "12b", "e2b"):
        raise FileExistsError(dest)
    if target.adapter:
        raise ValueError("--adapter is for evaluation")
    if method == "qlora" and opts.precision != "nf4":
        raise ValueError("QLoRA requires --precision nf4")
    if method in ("full", "lora", "prune") and opts.precision != "bf16":
        raise ValueError("Use BF16 weights")
    if method == "quantize" and opts.precision == "bf16":
        raise ValueError("Choose --precision nf4 or int8")
    if method == "distill":
        teacher = Selection(
            model=opts.teacher,
            precision=opts.teacher_precision,
            adapter=opts.teacher_adapter,
        )
        info["teacher"] = resolve(teacher)
        records = teach(teacher, records, opts)
        info["pseudo_labels"] = [x.model_dump() for x in records]
        transformers.set_seed(opts.seed)
    tokenizer, model = load(
        target, training=method != "quantize", cpu=method == "prune"
    )
    if method == "prune":
        info.update(prune(model, opts.fraction))
    elif method == "quantize":
        info["precision"] = opts.precision
    else:
        model, stats = fit(model, tokenizer, records, opts)
        info.update(stats)
    staging = dest.with_name("." + info["id"])
    staging.mkdir(parents=True)
    model.save_pretrained(staging, safe_serialization=True)
    if not adapter:
        tokenizer.save_pretrained(staging)
    (staging / "experiment.json").write_text(json.dumps(info, indent=2, default=str))
    staging.rename(dest)
    print(dest)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "method",
        choices=["evaluate", "lora", "qlora", "full", "distill", "prune", "quantize"],
    )
    p.add_argument("--model", default="e4b")
    p.add_argument("--adapter")
    p.add_argument("--precision", choices=["bf16", "nf4", "int8"], default="bf16")
    p.add_argument("--teacher", default="12b")
    p.add_argument("--teacher-precision", default="nf4")
    p.add_argument("--teacher-adapter")
    p.add_argument("--graph", action="store_true")
    p.add_argument("--out")
    p.add_argument("--data", type=Path)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--limit", type=int, default=256)
    p.add_argument("--fraction", type=float, default=0.1)
    p.add_argument("--rank", type=int, default=8)
    p.add_argument("--lr", type=float, default=1e-4)
    p.add_argument("--epochs", type=int, default=1)
    p.add_argument("--window", type=int, default=1024)
    return p


if __name__ == "__main__":
    args = parser().parse_args()
    if min(args.epochs, args.rank, args.window, args.limit, args.lr) <= 0:
        raise SystemExit("Training settings must be positive")
    run(args)
