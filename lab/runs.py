"""Serial, cancellable experiment execution shared by the CLI and WebSocket."""

import json
import os
import platform
import threading
import time
import uuid
from datetime import UTC, datetime
from importlib.metadata import version
from typing import Literal

import psutil
from pydantic import BaseModel, ConfigDict, Field

from .download import ROOT
from .graph import evidence, query
from .models import ADAPTERS, Engine, Selection, manifest, resolve

RUNS = ROOT / "runs"
engine = Engine()
lock = threading.Lock()


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=32000)


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    op: Literal["chat", "load", "unload"] = "chat"
    targets: list[Selection] = Field(
        default_factory=lambda: [Selection()], min_length=1, max_length=2
    )
    prompt: str = Field(default="", max_length=16000)
    history: list[Turn] = Field(default_factory=list, max_length=20)
    graph: bool = False
    association: str = Field(default="atlas", max_length=64)
    limit: int = Field(default=256, ge=1, le=2048)
    seed: int = Field(default=42, ge=0, le=2147483647)
    temperature: float = Field(default=0, ge=0, le=2)
    expected: str | None = Field(default=None, max_length=4096)


def execute(req, stop, send):
    if not lock.acquire(False):
        send(dict(type="error", message="Model in use. Retry after the current run."))
        return
    try:
        if req.op == "unload":
            engine.clear()
            send(dict(type="unloaded"))
            return
        if req.op == "chat" and not req.prompt:
            raise ValueError("Enter a prompt")
        if len(req.targets) > 1 and req.targets[0] == req.targets[1]:
            raise ValueError(
                "Select different models, precisions or adapters to compare"
            )
        graph = query(req.association) if req.graph else None
        facts = evidence(graph) if graph else []
        messages = [t.model_dump() for t in req.history]
        context = (
            ("Reference facts from the local graph:\n" + "\n".join(facts) + "\n\n")
            if facts
            else ""
        )
        messages.append(dict(role="user", content=context + req.prompt))
        group = uuid.uuid4().hex
        for index, target in enumerate(req.targets):
            if stop.is_set():
                break
            run_one(req, group, index, target, graph, facts, messages, stop, send)
    except Exception as e:
        send(dict(type="error", message=str(e)[:800]))
    finally:
        lock.release()


def run_one(req, group, index, target, graph, facts, messages, stop, send):
    run = dict(
        id=group + "-" + str(index),
        index=index,
        created=datetime.now(UTC).isoformat(),
        request=req.model_dump(),
        target=target.model_dump(),
        facts=facts,
        graph_digest=graph and graph["digest"],
        trace=[],
        answer="",
        metrics={},
        status="running",
    )
    start = time.perf_counter()

    def event(kind, **fields):
        send(dict(type=kind, index=index, **fields))

    def trace(label, detail=""):
        row = dict(
            label=label, detail=detail, ms=round((time.perf_counter() - start) * 1000)
        )
        run["trace"].append(row)
        event("trace", **row)

    event("start", id=run["id"])
    try:
        run["checkpoint"] = resolve(target)
        if target.adapter:
            run["adapter"] = manifest(ADAPTERS / target.adapter)
        if graph:
            trace("Graph retrieval", "\n".join(facts))
        cached = engine.selection == target
        trace(
            "Reusing checkpoint" if cached else "Loading checkpoint",
            f"{target.model} / {target.precision}",
        )
        engine.prepare(target)
        import torch

        run["environment"] = dict(
            python=platform.python_version(),
            packages={
                p: version(p)
                for p in ("torch", "transformers", "peft", "networkx", "accelerate")
            },
            gpu=torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
        )
        metrics = run["metrics"]
        metrics["load_ms"] = round((time.perf_counter() - start) * 1000)
        trace("Model ready", target.adapter or "No adapter")
        if req.op == "chat" and not stop.is_set():
            if torch.cuda.is_available():
                torch.cuda.reset_peak_memory_stats(0)
            trace("Generating response")
            t = time.perf_counter()

            def emit(text):
                metrics.setdefault(
                    "first_text_ms", round((time.perf_counter() - t) * 1000)
                )
                run["answer"] += text
                event("delta", text=text)

            info = engine.generate(
                target, messages, req.limit, req.seed, req.temperature, stop, emit
            )
            seconds = time.perf_counter() - t
            run["device_map"] = info.pop("device_map")
            metrics.update(
                info,
                latency_ms=round(seconds * 1000),
                tokens_s=round(info["output_tokens"] / max(seconds, 1e-9), 2),
                rss_mb=round(psutil.Process().memory_info().rss / 2**20),
                peak_gpu_mb=round(torch.cuda.max_memory_allocated(0) / 2**20)
                if torch.cuda.is_available()
                else None,
            )
            if req.expected and not stop.is_set():
                metrics["exact"] = (
                    req.expected.casefold() == run["answer"].strip().casefold()
                )
                trace("Exact match", "Pass" if metrics["exact"] else "Fail")
        run["status"] = "cancelled" if stop.is_set() else "complete"
        trace(run["status"].capitalize())
    except Exception as e:
        run["status"] = "failed"
        trace("Error", str(e)[:800])
    RUNS.mkdir(exist_ok=True)
    path = RUNS / (run["id"] + ".json")
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(run, indent=2), encoding="utf8")
    os.replace(tmp, path)
    event("result", run=run)
