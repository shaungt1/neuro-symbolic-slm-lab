"""This computer: what it has, what is free, and where the lab keeps things."""

import os
import platform
import shutil
import subprocess
import sys

import psutil

from . import devices, paths


def cpu():
    if sys.platform == "win32":
        import winreg

        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\CentralProcessor\0") as k:
            return winreg.QueryValueEx(k, "ProcessorNameString")[0].strip()
    if os.path.exists("/proc/cpuinfo"):
        with open("/proc/cpuinfo", encoding="utf8") as f:
            return next((x.split(":")[1].strip() for x in f if x.startswith("model name")), platform.processor())
    return platform.processor()


def tool(name, *args):
    exe = shutil.which(name)
    if not exe:
        return None
    out = subprocess.run([exe, *args], capture_output=True, text=True, timeout=20)
    lines = [x.strip() for x in (out.stdout + out.stderr).splitlines() if "version" in x.lower()]
    return lines[0][:120] if lines else "installed"


def profile():
    import torch
    import transformers

    memory = psutil.virtual_memory()
    report = devices.report()
    fits = {d["name"] for d in report["torch"] if d["usable"]}
    vulkan = {d["name"] for d in report["llama"]}
    disk = shutil.disk_usage(paths.ROOT)
    return dict(
        system=f"{platform.system()} {platform.release()}", cpu=cpu(),
        cores=psutil.cpu_count(logical=False), threads=psutil.cpu_count(),
        ram_mb=round(memory.total / 2**20), ram_free_mb=round(memory.available / 2**20),
        gpus=[dict(g, uses=[name for name, have in (("Train and run original models", g["name"] in fits),
                                                    ("Run GGUF models", g["name"] in vulkan)) if have])
              for g in report["gpus"]],
        disk=dict(total=disk.total, free=disk.free),
        software=dict(Python=platform.python_version(), PyTorch=torch.__version__,
                      Transformers=transformers.__version__, **{"llama.cpp": tool("llama-cli", "--version")}),
        places=[
            dict(name="Original models", path=str(paths.MODELS), what="Downloads. Shared by every experiment."),
            dict(name="Experiments", path=str(paths.EXPERIMENTS), what="One folder per experiment, with everything it owns."),
            dict(name="Working files", path=str(paths.STATE), what="Chats outside experiments, job logs, uploads "
                 "waiting for review, and the search index."),
            dict(name="Saved keys", path=str(paths.KEYS), what="Your API keys, encrypted by Windows for your account. "
                 "This folder is outside the project, so Git never uploads it."),
        ],
    )  # fmt: skip
