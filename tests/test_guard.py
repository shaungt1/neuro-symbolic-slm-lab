"""The lab must never fill the computer's memory or leave a model server behind."""

import subprocess
import sys
import time
from types import SimpleNamespace

import psutil
import pytest

from lab import guard

PARENT = """
import subprocess, sys, time
from lab import guard
child = subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)"])
print(child.pid, guard.tie(child), flush=True)
time.sleep(60)
"""


@pytest.mark.skipif(sys.platform != "win32", reason="Windows only")
def test_a_server_ends_when_its_parent_is_killed():
    parent = subprocess.Popen([sys.executable, "-c", PARENT], stdout=subprocess.PIPE, text=True)
    pid, tied = parent.stdout.readline().split()
    assert tied == "True"
    child = psutil.Process(int(pid))
    # The interpreter in a virtual environment is a small starter, so end the real parent too.
    for p in [*psutil.Process(parent.pid).children(), psutil.Process(parent.pid)]:
        if p.pid != child.pid:
            p.kill()
    end = time.monotonic() + 5
    while psutil.pid_exists(child.pid) and time.monotonic() < end:
        time.sleep(0.05)
    assert not psutil.pid_exists(child.pid)


def test_a_model_that_does_not_fit_is_refused(monkeypatch):
    gb = 2**30
    monkeypatch.setattr(guard.psutil, "virtual_memory", lambda: SimpleNamespace(available=20 * gb))
    guard.room("Small", 3 * gb, "gguf")
    with pytest.raises(ValueError, match="17 GB of memory. 20 GB is free"):
        guard.room("Big", 17 * gb, "gguf", gpu_free=30 * gb)
    guard.room("Compressed while loading", 24 * gb, "nf4", gpu_free=10 * gb)
    with pytest.raises(ValueError, match="smaller model"):
        guard.room("The same one uncompressed", 24 * gb, "bf16", gpu_free=10 * gb)
