"""Run GGUF variants through llama-server. It can use every GPU, including older ones."""

import json
import shutil
import socket
import subprocess
import time
import urllib.request

import psutil

from . import optimizations
from .devices import llama_devices, nvidia
from .download import MODELS, ROOT


def open_model(selection):
    from transformers import AutoTokenizer

    from .models import manifest

    folder = MODELS / selection.model
    meta = manifest(folder)
    # The original tokenizer renders the prompt, so both runtimes see identical token ids.
    tokenizer = AutoTokenizer.from_pretrained(MODELS / meta["root"], local_files_only=True)
    return tokenizer, Server(folder, meta, selection)


def device_flags(size, gpus):
    """Prefer one GPU. Splitting is far slower here, so it is only for models that need it."""
    room = size / 2**20 * 1.05 + 1200  # Weights, plus the 8K cache and compute buffers.
    fits = [g for g in gpus if g["free_mb"] > room]
    if fits:
        return ["-dev", max(fits, key=lambda g: g["total_mb"])["id"]]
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
    def __init__(self, folder, meta, selection):
        exe = shutil.which("llama-server")
        if not exe:
            raise ValueError("llama-server not found. Install it: winget install llama.cpp")
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            port = s.getsockname()[1]
        self.url = f"http://127.0.0.1:{port}"
        self.parameters = meta.get("parameters")
        self.before = sum(g["used_mb"] for g in nvidia())
        logs = ROOT / "runs" / "logs"
        logs.mkdir(parents=True, exist_ok=True)
        self.log = (logs / "llama-server.log").open("w", encoding="utf8")
        file = sorted(folder.glob("*.gguf"))[0]
        place = device_flags(file.stat().st_size, llama_devices())
        self.process = subprocess.Popen(
            [exe, "-m", str(file), "--host", "127.0.0.1", "--port", str(port),
             "-c", "8192", "-np", "1", "-ngl", "99", "--no-webui", "--cache-ram", "0", *place,
             *optimizations.server_flags(selection.optimizations)],
            stdout=self.log, stderr=subprocess.STDOUT,
        )  # fmt: skip
        try:
            deadline = time.monotonic() + 240
            while not self.healthy():
                if self.process.poll() is not None or time.monotonic() > deadline:
                    raise ValueError(
                        "llama-server did not start. See runs/logs/llama-server.log"
                    )
                time.sleep(0.3)
            # The driver compiles GPU shaders on the first long prompt. Do that while loading.
            warm = dict(prompt=[2, *[1000] * 1100], n_predict=4, cache_prompt=False)
            with self.post(warm) as reply:
                reply.read()
        except BaseException:
            self.close()
            raise

    def post(self, body):
        request = urllib.request.Request(
            self.url + "/completion",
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

    def generate(
        self, tokenizer, messages, limit, seed, temperature, stop, emit, schema
    ):
        ids = tokenizer.apply_chat_template(
            messages, tokenize=True, add_generation_prompt=True, return_dict=False
        )
        if len(ids) + limit > 8192:
            raise ValueError(
                "Context exceeds lab limit. Start a new chat or shorten the prompt."
            )
        body = dict(prompt=ids, n_predict=limit, seed=seed, temperature=temperature,
                    stream=True, cache_prompt=False)  # fmt: skip
        if schema:
            body["json_schema"] = schema
        last = {}
        with self.post(body) as stream:
            for line in stream:
                if stop.is_set():
                    break
                if line.startswith(b"data: "):
                    last = json.loads(line[6:])
                    if last.get("content"):
                        emit(last["content"])
        used = sum(g["used_mb"] for g in nvidia())
        return dict(
            input_tokens=len(ids),
            output_tokens=last.get("tokens_predicted", 0),
            decode_tokens_s=round(last.get("timings", {}).get("predicted_per_second", 0), 2),
            truncated=last.get("stop_type") == "limit",
            device="llama.cpp",
            parameters=self.parameters,
            device_map={},
            placement={"all GPUs": max(0, used - self.before)},
            gpu_mb=max(0, used - self.before),
            server_rss_mb=round(psutil.Process(self.process.pid).memory_info().rss / 2**20),
        )
