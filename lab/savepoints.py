"""Training that was interrupted goes on where it was, with the same result as if nothing had happened.

A savepoint holds what training has changed so far, the optimizer, the order of the examples and the state of
every random generator. It belongs to exactly one run: other settings, data or weights never pick it up.
"""

import hashlib
import json
import os
import shutil
import time

from .paths import STATE

HOME = STATE / "savepoints"
IGNORED = ("out", "reason", "experiment", "fresh")  # These do not change what is learned.
KEEP_DAYS = 30


class Savepoint:
    def __init__(self, opts, base, pairs, params, optimizer, schedule, order, every=None):
        same = {k: str(v) for k, v in vars(opts).items() if k not in IGNORED}
        text = json.dumps([same, base, pairs], sort_keys=True, default=str)
        self.path = HOME / (hashlib.sha256(text.encode()).hexdigest()[:32] + ".pt")
        self.params, self.optimizer, self.schedule, self.order = params, optimizer, schedule, order
        # A full model is large, so it is saved less often than an adapter.
        self.every = every if every is not None else 1800 if opts.method == "full" else 300
        self.last = time.monotonic()

    def load(self):
        """What `save` was given last, or None. Everything else is put back in place."""
        import torch

        if not self.path.exists():
            return None
        try:
            found = torch.load(self.path, map_location="cpu", weights_only=True)
        except Exception as e:  # Damaged, for example by a power failure. Training can start over.
            print("The savepoint cannot be read, so training starts over:", str(e)[:200], flush=True)
            return None
        with torch.no_grad():
            for name, p in self.params.items():
                p.copy_(found["params"][name])
        self.optimizer.load_state_dict(found["optimizer"])
        self.schedule.load_state_dict(found["schedule"])
        kind, numbers, rest = found["order"]
        self.order.setstate((kind, tuple(numbers), rest))
        torch.set_rng_state(found["random"])
        if found["cuda"] and torch.cuda.is_available():
            torch.cuda.set_rng_state_all(found["cuda"])
        return found["progress"]

    def save(self, progress, force=False):
        import torch

        if not force and time.monotonic() - self.last < self.every:
            return
        self.last = time.monotonic()
        size = 3 * sum(p.numel() * p.element_size() for p in self.params.values())
        HOME.mkdir(parents=True, exist_ok=True)
        if size + 2 * 2**30 > shutil.disk_usage(HOME).free:
            print("No savepoint: the drive is nearly full. Training goes on", flush=True)
            return
        temp = self.path.with_suffix(f".{os.getpid()}.tmp")
        try:
            torch.save(dict(
                params={n: p.detach().cpu() for n, p in self.params.items()}, optimizer=self.optimizer.state_dict(),
                schedule=self.schedule.state_dict(), order=self.order.getstate(), random=torch.get_rng_state(),
                cuda=torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [], progress=progress,
            ), temp)  # fmt: skip
            os.replace(temp, self.path)
            print("Savepoint written", flush=True)
        except (OSError, RuntimeError) as e:  # A savepoint is a safety net. Without one, training still goes on.
            print("No savepoint:", str(e)[:200], flush=True)
        finally:
            temp.unlink(missing_ok=True)

    def done(self):
        self.path.unlink(missing_ok=True)


def clean():
    """Remove savepoints that nobody came back for."""
    for file in HOME.glob("*") if HOME.is_dir() else []:
        if time.time() - file.stat().st_mtime > KEEP_DAYS * 86400:
            file.unlink(missing_ok=True)
