"""Optimization registry: what exists, where it runs and what is still open.

`apply` entries change a loaded PyTorch model. `server` entries are llama-server flags.
Everything else is documentation the UI shows, so a gap is visible instead of implied.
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
        "quantization", "Quantization", "ready", "Pipelines: quantize, gguf",
        "NF4 and INT8 for PyTorch. Q8_0, Q6_K, Q5_K_M and Q4_K_M for llama.cpp.",
    ),
    Optimization(
        "mixed_precision", "Mixed-precision quantization", "ready", "Pipeline: gguf",
        "The K-quant types already mix bit widths per tensor. Calibration text guides them.",
    ),
    Optimization(
        "conversion", "Model conversion", "ready", "Pipelines: gguf, onnx",
        "Hugging Face to GGUF for running, and to ONNX for graph inspection.",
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
        "kernels", "Compute kernel optimization", "planned", "docs/plans/02",
        "Uses upstream kernels today. Custom kernels need a measured bottleneck first.",
    ),
    Optimization(
        "aot", "Ahead-of-time compilation", "planned", "docs/plans/02",
        "torch.compile and torch.export have not been validated on this machine.",
    ),
    Optimization(
        "moe", "Mixture of experts", "planned", "docs/plans/02",
        "A new architecture with its own training, not a conversion of these weights.",
    ),
]
BY_ID = {o.id: o for o in OPTIMIZATIONS}


def listing():
    return [asdict(o) for o in OPTIMIZATIONS]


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
