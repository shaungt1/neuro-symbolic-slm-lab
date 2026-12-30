"""Ways to make a model smaller or faster: what each one is, and what it means for one model.

Entries with a runtime are switches for a run. Torch entries change a loaded model, gguf entries
are llama-server flags. `coverage` says for one chosen model what is on, possible or not possible.
"""

import types
from dataclasses import asdict, dataclass, field


@dataclass(frozen=True)
class Optimization:
    id: str
    name: str
    status: str  # ready | built-in | planned
    where: str
    summary: str
    runtime: str | None = None  # "torch" or "gguf" when it can be toggled per run
    server: tuple = field(default=())


def fuse_norms(model):
    """Replace the six-operation Gemma RMSNorm with PyTorch's single fused call."""
    import torch

    def forward(self, x):
        scale = self.weight.float() if self.with_scale else None
        y = torch.rms_norm(x.float(), (x.shape[-1],), scale, self.variance_epsilon)
        return y.type_as(x)

    count = 0
    for module in model.modules():
        if type(module).__name__.endswith("RMSNorm") and hasattr(
            module, "variance_epsilon"
        ):
            module.forward = types.MethodType(forward, module)
            count += 1
    return count


APPLY = {"fused_norm": fuse_norms}

OPTIMIZATIONS = [
    Optimization(
        "split_embeddings", "Memory placement", "built-in", "lab/models.py",
        "Keeps the E2B/E4B per-layer lookup table on the CPU and every layer on the GPU.",
    ),
    Optimization(
        "fused_norm", "Operator fusion", "ready", "lab/optimizations.py",
        "One fused RMSNorm call instead of six operations per norm.", "torch",
    ),
    Optimization(
        "quantization", "Quantization", "ready", "Pipelines: format, quantize, gguf",
        "Stores each number with fewer bits, such as 4 instead of 16.",
    ),
    Optimization(
        "mixed_precision", "Mixed-precision quantization", "ready", "Pipeline: gguf",
        "The K-quant types already mix bit widths per tensor. Calibration text guides them.",
    ),
    Optimization(
        "conversion", "Model conversion", "ready", "Pipelines: gguf, onnx",
        "Changes the file format so another program can run or show the model.",
    ),
    Optimization(
        "sharding", "Weight sharding", "ready", "--shard-size, llama.cpp split",
        "Splits saved weights into files. GGUF layers use both GPUs only when one is too small.",
    ),
    Optimization(
        "kv_q8", "KV cache quantization", "ready", "lab/llama.py",
        "Stores attention history in 8 bits instead of 16.", "gguf",
        ("-ctk", "q8_0", "-ctv", "q8_0"),
    ),
    Optimization(
        "four_places", "Four answers at once", "ready", "lab/llama.py",
        "llama.cpp answers four questions side by side. Question lists finish sooner. One reply alone does not, "
        "and the history needs four times the memory.", "gguf", ("-np", "4", "-c", "32768"),
    ),
    Optimization(
        "text_drafts", "Guess ahead from the text", "ready", "lab/llama.py",
        "When a reply repeats words that are already in the chat, llama.cpp guesses the next ones and checks them "
        "together. Helps with quotes, facts and JSON. Other replies take as long as before.", "gguf",
        ("--spec-type", "ngram-simple"),
    ),
    Optimization(
        "memory_reuse", "Memory reuse", "built-in", "llama.cpp",
        "The runtime plans and reuses compute buffers. PyTorch reuses its allocator.",
    ),
    Optimization(
        "fused_dequantization", "Fused dequantization", "built-in", "llama.cpp",
        "Quantized blocks are expanded inside the matrix kernels, not in a separate pass.",
    ),
    Optimization(
        "graph", "Graph optimization", "ready", "Pipeline: onnx",
        "The exporter folds constants and removes dead operations.",
    ),
    Optimization(
        "pruning", "Pruning", "ready", "Pipeline: prune",
        "Removes the least used channels from every layer.",
    ),
    Optimization(
        "layer_removal", "Layer removal", "ready", "Pipelines: drop-layers, silence",
        "Deletes whole layers, or switches them off when they cannot be deleted.",
    ),
    Optimization(
        "distillation", "Distillation", "ready", "Pipeline: distill",
        "Moves skill from a larger model into a smaller one.",
    ),
    Optimization(
        "kernels", "Compute kernel optimization", "planned", "docs/plans/02",
        "Uses upstream kernels today. Custom kernels need a measured bottleneck first.",
    ),
    Optimization(
        "aot", "Ahead-of-time compilation", "planned", "docs/plans/02",
        "torch.compile and torch.export have not been validated on this machine.",
    ),
    Optimization(
        "moe", "Mixture of experts", "ready", "Pipelines: combine, look, trim-experts",
        "Layers hold several feed-forward blocks, and a router uses only a few for every word.",
    ),
]
BY_ID = {o.id: o for o in OPTIMIZATIONS}


def listing():
    return [asdict(o) for o in OPTIMIZATIONS]


def places(chosen):
    """How many questions the model can answer side by side with these switches."""
    return 4 if "four_places" in chosen else 1


def coverage(model):
    """What each optimization means for one model. `state` is on, available, no or planned."""
    gguf, fixed, can = model.get("fixed") == "gguf", model.get("fixed"), model["can"]
    gemma = str(model.get("family") or "").startswith("gemma")
    full = "This copy is already compressed. Start from the original instead."
    first = "Works in llama.cpp. Compress the model to GGUF first."

    def refusal(ability):
        found = (model.get("cannot") or {}).get(ability)
        return found + "." if found else full

    def answer(id):
        if id in ("quantization", "mixed_precision"):
            mixed = gguf and "_K" in (model.get("quant") or "")
            if fixed and (id == "quantization" or mixed):
                return "on", f"This copy is stored as {model.get('quant') or fixed}.", None
            if fixed:
                return "no", full, None
            return "available", "Makes a smaller copy. This model stays as it is.", "format" if id == "quantization" else "gguf"
        if id == "split_embeddings":
            if gguf:
                return "on", "llama.cpp decides where each part goes.", None
            return (("on", "The lookup table stays in normal memory, which frees GPU memory.", None)
                    if model.get("lookup_table") else ("no", "This model has no separate lookup table.", None))  # fmt: skip
        if id == "fused_norm":
            if gguf:
                return "no", "llama.cpp has its own version of this.", None
            return (("available", "Switch it on in Chat or in a test.", "switch") if gemma
                    else ("no", "Written for Gemma models.", None))  # fmt: skip
        if id in ("kv_q8", "four_places", "text_drafts"):
            return ("available", "Switch it on in Chat or in a test.", "switch") if gguf else ("no", first, "gguf")
        if id == "conversion":
            return ("on", "Already converted.", None) if gguf else (
                ("available", "Convert to GGUF to run it faster.", "gguf") if "convert" in can else ("no", full, None))
        if id == "graph":
            return ("available", "Done while exporting an ONNX graph.", "onnx") if "convert" in can else ("no", full, None)
        if id in ("memory_reuse", "sharding"):
            return "on", "Handled automatically while the model runs.", None
        if id == "fused_dequantization":
            return ("on", "Part of llama.cpp.", None) if gguf else ("no", first, "gguf")
        if id == "pruning":
            return ("available", "Removes the least used channels.", "prune") if "prune" in can else ("no", refusal("prune"), None)
        if id == "layer_removal":
            if "remove_layers" in can:
                return "available", "Try it with switches in the Visualizer first.", "drop-layers"
            return "no", refusal("remove_layers"), "silence" if "silence" in can else None
        if id == "distillation":
            return ("available", "A smaller model learns from a larger one.", "distill") if "train" in can else ("no", refusal("train"), None)
        if id == "moe":
            if model.get("experts"):
                return "on", f"Each layer holds {model['experts']} experts.", "trim-experts" if "trim_experts" in can else None
            from .experts import PARTNER

            if "quantize" in can and model.get("family") in PARTNER:
                return "available", "Combine it with other models of the same structure.", "combine"
            return "no", full if fixed else "Combining works for Llama, Mistral and Qwen 3 models.", None
        return "planned", "Not built yet.", None

    out = []
    for o in OPTIMIZATIONS:
        state, why, action = answer(o.id) if o.status != "planned" else ("planned", "Not built yet.", None)
        out.append(dict(id=o.id, name=o.name, summary=o.summary, state=state, why=why, action=action))
    return out


def check(ids, runtime):
    for name in ids:
        item = BY_ID.get(name)
        if not item or item.runtime != runtime:
            raise ValueError(f"Optimization {name} is not available for {runtime} models")


def apply(model, ids):
    check(ids, "torch")
    return {name: APPLY[name](model) for name in ids}


def server_flags(ids):
    check(ids, "gguf")
    return [flag for name in ids for flag in BY_ID[name].server]
