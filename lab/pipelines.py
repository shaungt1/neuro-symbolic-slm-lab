"""Pipelines the UI can start. Each one is a form plus a fixed command, never free text."""

import re
import sys

from . import optimizations, techniques
from .download import ROOT
from .experiment import TARGETS
from .export import QUANTS
from .models import NAME, registry
from .usecases import USECASES


def field(name, label, kind="text", **extra):
    return dict(name=name, label=label, kind=kind, **extra)


MODEL = field("model", "Model", "model", required=True)
OUT = field("out", "New variant name", required=True, hint="Letters, numbers, - and _")
REASON = field("reason", "Why are you making this?")
DATA = field("data", "Training data", "data", required=True)
CALIBRATION = field("data", "Calibration data (optional)", "data")
TUNING = [
    field("rank", "Rank", "number", default=8, min=1, max=256),
    field("targets", "Layers to adapt", "choice", options=list(TARGETS), default="attention"),
    field("epochs", "Epochs", "number", default=1, min=1, max=100),
    field("lr", "Learning rate", "number", default=0.0001, min=1e-7, max=0.1),
    field("accumulate", "Examples per step", "number", default=1, min=1, max=256),
    field("validation", "Validation share", "number", default=0.1, min=0, max=0.9),
    field("window", "Max tokens per example", "number", default=1024, min=64, max=8192),
]


def pipeline(id, name, group, summary, fields, fixed=(), gpu=True, module="experiment"):
    return dict(id=id, name=name, group=group, summary=summary, fields=fields,
                fixed=list(fixed), gpu=gpu, module=module)  # fmt: skip


PIPELINES = [
    pipeline(
        "benchmark", "Benchmark", "Measure",
        "Score a model on a question set, with any mix of techniques.",
        [
            MODEL,
            field("precision", "Precision", "choice", options=["bf16", "nf4", "int8", "gguf"], default="bf16"),
            field("adapter", "Adapter", "adapter"),
            field("set", "Question set", "set", required=True),
            field("techniques", "Techniques", "techniques"),
            field("optimizations", "Optimizations", "optimizations"),
            field("limit", "Max answer tokens", "number", default=384, min=1, max=2048),
            field("label", "Label"),
            field("allow-draft", "Allow answers no one has reviewed", "flag"),
        ],
        ["run"], module="benchmark",
    ),
    pipeline("qlora", "QLoRA", "Adapt", "Train a small adapter on a 4-bit copy. Lowest memory.",
             [MODEL, DATA, OUT, field("dora", "Use DoRA", "flag"), *TUNING, REASON],
             ["--precision", "nf4"]),
    pipeline("lora", "LoRA", "Adapt", "Train a small adapter on full BF16 weights.",
             [MODEL, DATA, OUT, field("rslora", "Rank-stabilized scaling", "flag"), *TUNING, REASON]),
    pipeline("dora", "DoRA", "Adapt", "LoRA that also learns the size of each weight vector.",
             [MODEL, DATA, OUT, *TUNING, REASON]),
    pipeline("full", "Full fine-tuning", "Adapt",
             "Update every weight. Needs far more than 12 GB for these models.",
             [MODEL, DATA, OUT, *TUNING[2:], REASON]),
    pipeline("distill", "Distillation", "Adapt",
             "A larger teacher guides the student. Answers copies its full replies. Decisions adds "
             "how strongly it preferred each outcome to your reviewed answers.",
             [MODEL, field("teacher", "Teacher", "model", required=True, default="12b"),
              field("transfer", "Learn from the teacher's", "choice",
                    options=["decisions", "answers"], default="decisions"),
              field("precision", "Student precision", "choice", options=["nf4", "bf16"], default="nf4"),
              DATA, OUT, field("dora", "Use DoRA", "flag"), *TUNING, REASON]),
    pipeline("merge", "Merge adapter", "Adapt", "Write an adapter into a new BF16 checkpoint.",
             [MODEL, field("adapter", "Adapter", "adapter", required=True), OUT, REASON], gpu=False),
    pipeline("prune", "Prune channels", "Shrink",
             "Remove the least used feed-forward channels from every layer and log each one. Ranking by "
             "weight needs no data, but it destroyed the 12B at 5%.",
             [MODEL, field("fraction", "Share to remove", "number", default=0.05, min=0.01, max=0.9),
              field("importance", "Rank by", "choice", options=["activation", "weight"], default="activation"),
              field("mask", "Rehearsal: silence the channels, keep the size", "flag"),
              field("data", "Calibration data (needed to rank by activation)", "data"),
              OUT, {**REASON, "required": True}]),
    pipeline("drop-layers", "Remove layers", "Shrink", "Delete whole layers. 12B family only.",
             [MODEL, field("layers", "Layer numbers", required=True, hint="For example 20,21"),
              OUT, {**REASON, "required": True}], gpu=False),
    pipeline("quantize", "Quantize for PyTorch", "Shrink", "Save an NF4 or INT8 copy.",
             [MODEL, field("precision", "Precision", "choice", options=["nf4", "int8"], default="nf4"),
              OUT, REASON]),
    pipeline("gguf", "Convert to GGUF", "Export",
             "Quantize for llama.cpp, the fastest way to run a model here. Needs about three times the model size in disk space.",
             [MODEL, field("quant", "Quantization", "choice", options=list(QUANTS), default="Q4_K_M"),
              CALIBRATION, OUT, REASON]),
    pipeline("onnx", "Export ONNX graph", "Export", "Create a graph to explore in the layer viewer.",
             [MODEL, field("blocks", "First N layers (0 = whole model)", "number", default=6, min=0, max=128),
              OUT, REASON], gpu=False),
]  # fmt: skip
BY_ID = {p["id"]: p for p in PIPELINES}


def datasets():
    return sorted(p.name for p in (ROOT / "datasets").glob("*.jsonl"))


def catalog():
    sets = [
        dict(id=f"{u.id}:{s}", name=f"{u.name} · {s}")
        for u in USECASES.values()
        for s in u.splits()
    ]
    return dict(
        pipelines=PIPELINES, datasets=datasets(), sets=sets,
        techniques=techniques.listing(), optimizations=optimizations.listing(),
        usecases=[dict(id=u.id, name=u.name, scopes=u.scopes()) for u in USECASES.values()],
    )  # fmt: skip


def command(name, values):
    """Validate a submitted form and return the exact argument list to run."""
    spec = BY_ID.get(name)
    if not spec:
        raise ValueError(f"Unknown pipeline: {name}")
    known = {f["name"] for f in spec["fields"]}
    if set(values) - known:
        raise ValueError("Unknown option: " + ", ".join(sorted(set(values) - known)))
    models = {m["id"]: m for m in registry()}
    args = [sys.executable, "-u", "-m", f"lab.{spec['module']}"]
    args += [spec["id"]] if spec["module"] == "experiment" else []
    args += spec["fixed"]
    for f in spec["fields"]:
        key, kind, label = f["name"], f["kind"], f["label"]
        value = values.get(key, f.get("default"))
        if value in (None, "", False, []):
            if f.get("required"):
                raise ValueError(f"{label} is required")
            continue
        if kind == "flag":
            args.append(f"--{key}")
            continue
        if kind == "number":
            value = float(value)
            if not f["min"] <= value <= f["max"]:
                raise ValueError(f"{label} must be from {f['min']} to {f['max']}")
            value = int(value) if value.is_integer() else value
        elif kind == "choice":
            allowed = f["options"]
        elif kind == "model":
            allowed = [m for m in models if models[m]["ready"]]
        elif kind == "adapter":
            allowed = models.get(values.get("model"), {}).get("adapters", [])
        elif kind == "data":
            allowed = datasets()
        elif kind == "set":
            allowed = [s["id"] for s in catalog()["sets"]]
        elif kind in ("techniques", "optimizations"):
            source = techniques if kind == "techniques" else optimizations
            allowed = {x["id"] for x in source.listing()}
            if not isinstance(value, list) or set(value) - allowed:
                raise ValueError(f"Unknown entry in {label}")
            args.append(f"--{key}={','.join(value)}")
            continue
        elif key == "out" and not re.fullmatch(NAME, str(value)):
            raise ValueError(f"{label}: use letters, numbers, - and _")
        elif key == "layers" and not re.fullmatch(r"\d+(,\d+)*", str(value)):
            raise ValueError(f"{label}: use numbers separated by commas")
        if kind in ("choice", "model", "adapter", "data", "set") and value not in allowed:
            raise ValueError(f"{label}: {value} is not available")
        if kind == "data":
            value = str(ROOT / "datasets" / value)
        # One token per option, so a value can never be read as another option.
        args.append(f"--{key}={str(value)[:500]}")
    return spec, args
