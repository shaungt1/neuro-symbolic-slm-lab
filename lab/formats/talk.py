"""Chat and score with a compressed copy that only its own tool can read.

The tool runs beside the lab in its own environment and holds the model. The lab sends word numbers and gets
word numbers back, so the chat format and the words come from the same tokenizer as for every other model.
"""

import json
import os
import subprocess
import tempfile
import threading
import time
from collections import deque
from pathlib import Path

import psutil

from .. import guard
from ..devices import cuda, nvidia, torch_devices
from ..paths import ROOT, STATE
from . import RUNNER, choose, find, installed, python

LONGEST = 8192


def cannot(meta):
    """Why this copy cannot answer here, or None."""
    try:
        entry = find(meta.get("format"))
        way = choose(entry, meta.get("variation"))
    except ValueError as e:
        return str(e)
    if not entry["reader"] or not way["runs_here"]:
        return f"{entry['name']} {way['name']} does not run on this computer. {entry['check']}"
    if entry["where"] == "own" and not installed(entry["tool"]):
        return f"The program that reads {entry['name']} is not installed. Install it under Pipelines, Quantize, For another program"
    if way["runs_on_gpu"] and cuda() is None:
        return f"{entry['name']} {way['name']} needs a usable NVIDIA graphics card"
    return None


def place(entry, way, size):
    """The graphics card when the tool can use it and the model fits, else the processor."""
    packages = " ".join((installed(entry["tool"]) or {}).get("packages", []))
    able = entry["where"] == "lab" or ("+cu" in packages and entry["reader"] not in ("onnx", "openvino"))
    card = cuda() if able else None
    if card is None:
        return "cpu"
    import torch

    fits = size * 1.15 + 1.2 * 2**30 < torch.cuda.mem_get_info(card)[0]
    if not fits and way["runs_on_gpu"]:
        raise ValueError("This copy only runs on the graphics card, and it does not fit in the memory that is free there")
    return f"cuda:{card}" if fits else "cpu"


def ends(folder, tokenizer):
    """The word numbers that finish an answer."""
    found = [tokenizer.eos_token_id]
    for name in ("generation_config.json", "genai_config.json", "config.json"):
        if (folder / name).exists():
            data = json.loads((folder / name).read_bytes())
            value = data.get("model", data).get("eos_token_id")
            found += value if isinstance(value, list) else [value]
    return sorted({x for x in found if isinstance(x, int)})


def open_model(selection):
    from transformers import AutoTokenizer

    from ..models import lineage, locate, manifest

    folder = locate(selection.model)
    meta = manifest(folder)
    if reason := cannot(meta):
        raise ValueError(reason)
    own = (folder / "tokenizer.json").exists() or (folder / "tokenizer_config.json").exists()
    tokenizer = AutoTokenizer.from_pretrained(folder if own else locate(lineage(selection.model)[-1]), local_files_only=True)
    return tokenizer, Helper(folder, meta, ends(folder, tokenizer))


class Helper:
    """One tool process that holds one model."""

    def __init__(self, folder, meta, ends):
        entry = find(meta["format"])
        way = choose(entry, meta["variation"])
        size = sum(f.stat().st_size for f in folder.rglob("*") if f.is_file())
        self.device = place(entry, way, size)
        if self.device == "cpu":
            guard.room(folder.name, size, "format")
        self.name, self.ends, self.count, self.parameters = entry["name"], ends, 0, meta.get("parameters")
        self.gpu = None if self.device == "cpu" else next(
            (d["name"] for d in torch_devices() if d["index"] == int(self.device[5:])), None)  # fmt: skip
        self.room = tempfile.TemporaryDirectory(prefix="lab-talk-", ignore_cleanup_errors=True)
        job = Path(self.room.name) / "job.json"
        job.write_text(json.dumps(dict(action="serve", reader=entry["reader"], folder=str(folder), device=self.device,
                                       root=str(ROOT))), encoding="utf8")  # fmt: skip
        logs = STATE / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        self.path = logs / f"format-{entry['id']}.log"
        self.log, self.last = self.path.open("ab"), deque(maxlen=12)
        before = sum(g["used_mb"] for g in nvidia())
        env = {**os.environ, "PYTHONUTF8": "1", "HF_HUB_OFFLINE": "1", "TOKENIZERS_PARALLELISM": "false",
               "TEMP": self.room.name, "TMP": self.room.name, "TMPDIR": self.room.name}  # fmt: skip
        self.process = subprocess.Popen(
            [str(python(entry["tool"] if entry["where"] == "own" else "lab")), "-u", "-P",
             str(Path(RUNNER)), str(job)],
            env=env, cwd=self.room.name, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf8", errors="replace")  # fmt: skip
        guard.tie(self.process)
        self.reader = threading.Thread(target=self.keep, daemon=True)
        self.reader.start()
        try:
            slow = threading.Timer(600, self.process.kill)  # A load that hangs must not hold the lab for ever.
            slow.start()
            try:
                self.read()
            finally:
                slow.cancel()
            self.gpu_mb = max(0, sum(g["used_mb"] for g in nvidia()) - before) if self.gpu else None
        except BaseException:
            self.close()
            raise

    def keep(self):
        """What the tool prints goes to a log. The last lines explain a crash."""
        for line in self.process.stderr:
            self.log.write(line.encode("utf8"))
            if line.strip():
                self.last.append(line.strip())

    def read(self):
        line = self.process.stdout.readline()
        if not line:
            self.process.wait()
            self.reader.join(2)
            raise ValueError(f"{self.name} stopped. Its last words: {' / '.join(list(self.last)[-3:])[:500]}. "
                             f"All of them are in {self.path}")  # fmt: skip
        return json.loads(line)

    def write(self, row):
        try:
            self.process.stdin.write(json.dumps(row) + "\n")
            self.process.stdin.flush()
        except OSError:
            self.read()  # Explains why it is gone.

    def generate(self, tokenizer, messages, sampling, stop, emit, schema):
        import torch
        from transformers import TextStreamer

        if schema:
            raise ValueError("A fixed answer format requires a GGUF model")
        ids = tokenizer.apply_chat_template(messages, tokenize=True, add_generation_prompt=True, return_dict=False,
                                            enable_thinking=False)  # fmt: skip
        if len(ids) + sampling.limit > LONGEST:
            raise ValueError("Context exceeds lab limit. Start a new chat or shorten the prompt.")
        self.count += 1
        n, said, made, asked = self.count, "", 0, False

        class Stream(TextStreamer):
            def on_finalized_text(self, text, stream_end=False):
                nonlocal said
                if text:
                    said += text
                    emit(text)

        streamer = Stream(tokenizer, skip_special_tokens=True)
        how = dict(sampling.model_dump(exclude={"stop"}), ends=self.ends)
        self.write(dict(n=n, ids=ids, how=how))
        done = threading.Event()

        def watch():
            """Pass a click on Stop on, also while the tool is still reading the question."""
            while not done.wait(0.1):
                if stop.is_set():
                    return self.write(dict(stop=n))

        threading.Thread(target=watch, daemon=True).start()
        began = first = time.perf_counter()
        try:
            while True:
                row = self.read()
                if row.get("n") != n:
                    continue
                if row.get("error"):
                    raise ValueError(f"{self.name}: {row['error']}")
                if row.get("done"):
                    break
                if not made:
                    first = time.perf_counter()
                for token in row["tokens"]:
                    made += 1
                    if token not in self.ends:
                        streamer.put(torch.tensor([token]))
                if sampling.stop and not asked and any(x in said for x in sampling.stop):
                    asked = True
                    self.write(dict(stop=n))
            streamer.end()
        finally:
            done.set()
        spent = time.perf_counter() - (first if made > 1 else began)
        return dict(
            input_tokens=len(ids), output_tokens=made, decode_tokens_s=round(max(made - 1, 0) / max(spent, 1e-9), 2),
            truncated=made >= sampling.limit, device=f"{self.name} on {self.gpu or 'the processor'}",
            parameters=self.parameters, device_map={}, placement={self.gpu or "cpu": self.gpu_mb or self.rss()},
            gpu_mb=self.gpu_mb or 0, server_rss_mb=self.rss(),
        )  # fmt: skip

    def rss(self):
        try:
            return round(psutil.Process(self.process.pid).memory_info().rss / 2**20)
        except psutil.Error:
            return 0

    def close(self):
        if self.process.poll() is None:
            try:
                self.process.stdin.close()  # It ends by itself when nobody is listening.
                self.process.wait(5)
            except (OSError, subprocess.TimeoutExpired):
                self.process.kill()
                self.process.wait()
        self.reader.join(2)
        self.log.close()
        self.room.cleanup()
