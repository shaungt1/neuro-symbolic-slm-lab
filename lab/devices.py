"""What each GPU in this machine can do, per runtime. Nothing here loads a model."""

import re
import shutil
import subprocess
from functools import lru_cache


def nvidia():
    """Every NVIDIA GPU in PCI order, including ones hidden from PyTorch."""
    exe = shutil.which("nvidia-smi")
    if not exe:
        return []
    fields = "index,name,memory.total,memory.used,utilization.gpu"
    out = subprocess.run(
        [exe, f"--query-gpu={fields}", "--format=csv,noheader,nounits"],
        capture_output=True,
        text=True,
        timeout=10,
    ).stdout
    rows = []
    for line in out.splitlines():
        index, name, total, used, load = (x.strip() for x in line.split(","))
        rows.append(
            dict(
                index=int(index),
                name=name,
                total_mb=int(total),
                used_mb=int(used),
                load=int(load) if load.isdigit() else None,
            )
        )
    return rows


@lru_cache(1)
def torch_devices():
    """GPUs PyTorch can really run on. Old architectures are listed but unusable."""
    import torch

    if not torch.cuda.is_available():
        return []
    built = [
        int(m[1]) for a in torch.cuda.get_arch_list() if (m := re.match(r"sm_(\d+)$", a))
    ]
    rows = []
    for i in range(torch.cuda.device_count()):
        major, minor = torch.cuda.get_device_capability(i)
        rows.append(
            dict(
                index=i,
                name=torch.cuda.get_device_name(i),
                capability=f"{major}.{minor}",
                usable=not built or major * 10 + minor >= min(built),
            )
        )
    return rows


def llama_devices():
    """GPUs the installed llama.cpp build can use (Vulkan also covers older cards)."""
    exe = shutil.which("llama-cli")
    if not exe:
        return []
    out = subprocess.run(
        [exe, "--list-devices"], capture_output=True, text=True, timeout=30
    )
    return [
        dict(id=m[1], name=m[2].strip(), total_mb=int(m[3]), free_mb=int(m[4]))
        for m in re.finditer(
            r"^\s*(\w+\d+): (.+?) \((\d+) MiB, (\d+) MiB free", out.stdout + out.stderr, re.M
        )
    ]


def cuda():
    """Index of the GPU used by PyTorch, or None."""
    return next((d["index"] for d in torch_devices() if d["usable"]), None)


def report():
    return dict(gpus=nvidia(), torch=torch_devices(), llama=llama_devices())
