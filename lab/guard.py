"""Keeps the computer safe: no model server outlives the lab, and no model is loaded that does not fit."""

import ctypes
import sys

import psutil

RESERVE = 6 * 2**30  # Memory that stays free for everything else on this computer.
SHARE = dict(bf16=1.0, int8=0.55, nf4=0.35, gguf=1.0)  # Size in memory compared with the files.
job = None


def tie(process):
    """End this child when the lab ends, however that happens. Windows does not do that by itself."""
    global job
    if sys.platform != "win32":
        return False
    kernel = ctypes.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = ctypes.c_void_p
    if job is None:
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION: 144 bytes on 64-bit Windows. The limit flags are at byte 16.
        limits = ctypes.create_string_buffer(144)
        ctypes.c_uint32.from_buffer(limits, 16).value = 0x2000  # Kill the children when the job closes.
        made = kernel.CreateJobObjectW(None, None)
        if not made or not kernel.SetInformationJobObject(ctypes.c_void_p(made), 9, limits, len(limits)):
            return False
        job = made  # Never closed by us. Windows closes it when this process ends.
    return bool(kernel.AssignProcessToJobObject(ctypes.c_void_p(job), ctypes.c_void_p(int(process._handle))))


def room(name, files, precision, gpu_free=0):
    """Refuse a model that would leave too little memory. `gpu_free` is what the graphics card can take.

    Originals pass through normal memory before they move to the card, and llama.cpp maps its file there,
    so for those two the card does not count. A model compressed while it loads goes to the card directly."""
    size = files * SHARE.get(precision, 1.0)
    needed = max(0, size - gpu_free) if precision in ("nf4", "int8") else size
    free = psutil.virtual_memory().available
    if needed + RESERVE > free:
        raise ValueError(
            f"{name} needs about {needed / 2**30:.0f} GB of memory. {free / 2**30:.0f} GB is free, and the lab keeps "
            f"{RESERVE / 2**30:.0f} GB for the rest of your computer. Close other programs or choose a smaller model"
        )
