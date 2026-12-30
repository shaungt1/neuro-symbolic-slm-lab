"""Run GGUF variants through llama-server. It can use every GPU, including older ones."""

import http.client
import json
import shutil
import socket
import subprocess
import time
import urllib.request

import psutil

from . import folders, guard, optimizations
from .devices import llama_devices, nvidia
from .paths import STATE


def open_model(selection):
    from transformers import AutoTokenizer

    from .models import ggufs, locate, manifest

    known = folders.read()["models"].get(selection.model)
    meta = {} if known and known["file"] else manifest(locate(selection.model))
    # The original tokenizer renders the prompt, so both runtimes see identical token ids. A file from
    # somewhere else has no original here. llama.cpp then uses the tokenizer and chat format inside it.
    tokenizer = None
    if meta.get("root"):
        tokenizer = AutoTokenizer.from_pretrained(locate(meta["root"]), local_files_only=True)
    return tokenizer, Server(ggufs(selection.model), meta, selection, (known or {}).get("layers"))


def room(size, places=1):
    """MiB a GGUF needs: weights, plus the 8K cache of every place and compute buffers."""
    return size / 2**20 * 1.05 + 1200 * places


def device_flags(size, gpus, layers=None, places=1):
    """Prefer one GPU. Splitting is far slower here, so it is only for models that need it."""
    fits = [g for g in gpus if g["free_mb"] > room(size, places)]
    if fits:
        return ["-dev", max(fits, key=lambda g: g["total_mb"])["id"]]
    if layers and sum(g["free_mb"] for g in gpus) < room(size, places) + 1200:
        # Too large for all cards together. The rest runs on the processor, which is slow but works.
        return partial_flags(size, dict(num_hidden_layers=layers), gpus)
    # llama.cpp's automatic fitting crashes on Gemma 4's shared layers with two GPUs.
    return ["-fit", "off"]


def partial_flags(size, config, gpus):
    """Put as many layers as fit on the largest GPU and the rest on the processor.

    Calibration reads the full BF16 file, which is often larger than one card.
    """
    layers = config["num_hidden_layers"]
    # llama.cpp keeps the per-layer lookup table in system memory. BF16 uses two bytes.
    lookup = (
        2 * layers * (config.get("hidden_size_per_layer_input") or 0)
        * (config.get("vocab_size_per_layer_input") or 0)
    )  # fmt: skip
    if not gpus:
        return ["-ngl", "0", "-fit", "off"]
    gpu = max(gpus, key=lambda g: g["total_mb"])
    each = (size - lookup) / 2**20 / layers
    count = max(0, int((gpu["free_mb"] - 1500) / each))
    return ["-dev", gpu["id"], "-ngl", str(99 if count > layers else count), "-fit", "off"]


class Server:
    def __init__(self, files, meta, selection, layers=None):
        exe = shutil.which("llama-server")
        if not exe:
            raise ValueError("llama-server not found. Install it: winget install llama.cpp")
        guard.room("This model", sum(f.stat().st_size for f in files), "gguf")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        self.parameters = meta.get("parameters")
        before = sum(g["used_mb"] for g in nvidia())
        logs = STATE / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        # One log per port, because several servers can run at once.
        for old in sorted(logs.glob("llama-server-*.log"), key=lambda f: f.stat().st_mtime)[:-8]:
            try:
                old.unlink()
            except OSError:
                pass  # Still open in another process.
        path = logs / f"llama-server-{port}.log"
        self.log = path.open("w", encoding="utf8")
        gpus = llama_devices()
        place = device_flags(sum(f.stat().st_size for f in files), gpus, layers,
                             optimizations.places(selection.optimizations))  # fmt: skip
        # The card's name, or None when the model is spread over several.
        self.gpu = next((g["name"] for g in gpus if g["id"] == place[1]), None)
        self.process = subprocess.Popen(
            [exe, "-m", str(files[0]), "--host", "127.0.0.1", "--port", str(port),
             "-c", "8192", "-np", "1", *([] if "-ngl" in place else ["-ngl", "99"]), "--no-webui", "--cache-ram", "0", *place,
             *optimizations.server_flags(selection.optimizations)],
            stdout=self.log, stderr=subprocess.STDOUT,
        )  # fmt: skip
        guard.tie(self.process)
        try:
            deadline = time.monotonic() + 240
            while not self.healthy():
                if self.process.poll() is not None or time.monotonic() > deadline:
                    raise ValueError(
                        f"llama-server did not start. See {path}"
                    )
                time.sleep(0.3)
            # The driver compiles GPU shaders on the first long prompt. Do that while loading.
            warm = dict(prompt=[2, *[1000] * 1100], n_predict=4, cache_prompt=False)
            with self.post(warm) as reply:
                reply.read()
            # The cache is reserved at the start, so this stays right while other models load.
            self.gpu_mb = max(0, sum(g["used_mb"] for g in nvidia()) - before)
        except BaseException:
            self.close()
            raise

    def post(self, body, path="/completion"):
        request = urllib.request.Request(
            self.url + path,
            json.dumps(body).encode(),
            {"Content-Type": "application/json"},
        )
        return urllib.request.urlopen(request, timeout=600)

    def healthy(self):
        try:
            with urllib.request.urlopen(self.url + "/health", timeout=2) as r:
                return r.status == 200
        except OSError:
            return False

    def close(self):
        if self.process.poll() is None:
            self.process.terminate()
            try:
                self.process.wait(10)
            except subprocess.TimeoutExpired:
                self.process.kill()
                self.process.wait()
        self.log.close()

    def generate(self, tokenizer, messages, sampling, stop, emit, schema):
        if tokenizer:
            prompt = ids = tokenizer.apply_chat_template(
                messages, tokenize=True, add_generation_prompt=True, return_dict=False, enable_thinking=False
            )
        else:
            form = dict(messages=messages, chat_template_kwargs=dict(enable_thinking=False))
            with self.post(form, "/apply-template") as reply:
                prompt = json.load(reply)["prompt"]
            with self.post(dict(content=prompt, add_special=True, parse_special=True), "/tokenize") as reply:
                ids = json.load(reply)["tokens"]
        if len(ids) + sampling.limit > 8192:
            raise ValueError(
                "Context exceeds lab limit. Start a new chat or shorten the prompt."
            )
        body = dict(prompt=prompt, n_predict=sampling.limit, seed=sampling.seed,
                    temperature=sampling.temperature, stream=True, cache_prompt=False)  # fmt: skip
        for ours, theirs in (("top_p", "top_p"), ("top_k", "top_k"), ("min_p", "min_p"),
                             ("repetition_penalty", "repeat_penalty")):  # fmt: skip
            if getattr(sampling, ours) is not None:
                body[theirs] = getattr(sampling, ours)
        if sampling.stop:
            body["stop"] = sampling.stop
        if schema:
            body["json_schema"] = schema
        last = {}
        try:
            with self.post(body) as stream:
                for line in stream:
                    if stop.is_set():
                        break
                    if line.startswith(b"data: "):
                        last = json.loads(line[6:])
                        if last.get("content"):
                            emit(last["content"])
        except (OSError, http.client.HTTPException) as e:
            raise ValueError(f"llama.cpp stopped while it was answering ({e}). See {self.log.name}") from e
        return dict(
            input_tokens=len(ids),
            output_tokens=last.get("tokens_predicted", 0),
            decode_tokens_s=round(last.get("timings", {}).get("predicted_per_second", 0), 2),
            truncated=last.get("stop_type") == "limit",
            device="llama.cpp" + (f" on {self.gpu}" if self.gpu else ""),
            parameters=self.parameters,
            device_map={},
            placement={self.gpu or "all GPUs": self.gpu_mb},
            gpu_mb=self.gpu_mb,
            server_rss_mb=round(psutil.Process(self.process.pid).memory_info().rss / 2**20),
        )
