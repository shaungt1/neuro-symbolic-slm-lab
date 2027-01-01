"""Cancellable model runs shared by the CLI and the WebSocket. One request at a time."""

import json
import platform
import threading
import time
import uuid
from datetime import UTC, datetime
from importlib.metadata import version
from typing import Literal

import psutil
from pydantic import BaseModel, ConfigDict, Field

from . import events, grading, scope, store, surgery
from .models import NATIVE, Engine, Sampling, Selection, locate, manifest, resolve
from .paths import STATE

RUNS = STATE  # Chats that belong to no experiment.
engine = Engine()
lock = threading.Lock()


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=32000)


class Request(Sampling):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    op: Literal["chat", "load", "unload", "impact", "scan", "trace", "bulk"] = "chat"
    experiment: str | None = Field(default=None, pattern=store.ID)
    targets: list[Selection] = Field(
        default_factory=lambda: [Selection()], min_length=1, max_length=6
    )
    parallel: bool = True
    prompt: str = Field(default="", max_length=32000)
    system: str = Field(default="", max_length=16000)
    history: list[Turn] = Field(default_factory=list, max_length=40)
    graph: str | None = Field(default=None, max_length=64)
    expected: str | None = Field(default=None, max_length=4096)
    org: str = Field(default="", max_length=64)
    member: str = Field(default="", max_length=64)
    techniques: list[str] = Field(default_factory=list, max_length=32)
    part: Literal["layer", "attention", "mlp"] = "layer"
    texts: list[str] = Field(default_factory=list, max_length=24)
    design: str = Field(default="", max_length=4000)  # Layers in a new order, for op "impact".
    bulk: str | None = Field(default=None, pattern=r"^[a-f0-9]{16}$")  # The question run, for op "bulk".
    variants: list[list[str]] = Field(default_factory=list, max_length=40)  # Sets of capabilities to try in turn.
    first: int | None = Field(default=None, ge=1, le=5000)  # Only this many questions.
    conversation: str | None = Field(default=None, pattern=r"^([a-f0-9]{16}|[a-f0-9]{32})$")  # The chat this belongs to.
    turn: int | None = Field(default=None, ge=0, le=5000)  # Its place in that chat, counted from 0.

    def sampling(self):
        return Sampling(**self.model_dump(include=set(Sampling.model_fields)))


def home(experiment):
    """Where a chat is saved: in its experiment, or in the sandbox."""
    return store.folder(experiment) / "runs" if experiment else RUNS


def prepare_case(req):
    """Build the messages. Everything used comes from the chosen experiment, or from nowhere."""
    if not req.experiment:
        if req.techniques or req.graph:
            raise ValueError("Choose an experiment to use its graphs and capabilities")
        messages = [t.model_dump() for t in req.history]
        return None, [*messages, dict(role="user", content=req.prompt)], []
    from .usecases import task_for

    task = task_for(req.experiment)
    if req.member and task.scopes():
        # Earlier model answers are never evidence, so only the member's turns are kept.
        turns = [t.content for t in req.history if t.role == "user"][-7:]
        case = task.adhoc(req.org, req.member, [*turns, req.prompt])
    elif task.scopes():
        if req.techniques:
            raise ValueError("Choose who the question is about to use these capabilities")
        messages = [t.model_dump() for t in req.history]
        return None, [*messages, dict(role="user", content=req.prompt)], []
    else:
        case = task.adhoc([req.prompt], [t.model_dump() for t in req.history])
    messages, facts = case.messages(req.techniques)
    if req.graph:
        from .graph import evidence

        found = evidence(req.experiment, req.graph)
        facts = [*facts, *found]
        messages[-1] = dict(messages[-1], content="Reference facts from the graph:\n"
                            + "\n".join(found) + "\n\n" + messages[-1]["content"])  # fmt: skip
    return case, messages, facts


def execute(req, stop, send):
    if not lock.acquire(False):
        send(dict(type="error", message="A model is busy. Try again when the current work ends."))
        return
    try:
        if req.op == "unload":
            engine.clear()
            send(dict(type="unloaded"))
            return
        scope.require_targets(req.experiment, req.targets)
        if req.op in ("impact", "scan"):
            study(req, stop, send)
            return
        if req.op == "trace":
            follow(req, send)
            return
        if req.op == "bulk":
            from . import bulk

            bulk.execute(req, stop, send)
            return
        if req.op == "chat" and not req.prompt:
            raise ValueError("Enter a prompt")
        seen = [t.model_dump_json() for t in req.targets]
        if len(set(seen)) < len(seen):
            raise ValueError("Two of the models are identical. Change a model, precision, adapter or layer switch")
        case, messages, facts = prepare_case(req) if req.op == "chat" else (None, [], [])
        if req.system:
            messages = with_system(messages, req.system)
        group = uuid.uuid4().hex
        together = req.parallel and len(req.targets) > 1
        plan = engine.together(req.targets) if together else [[i] for i in range(len(req.targets))]
        for members in plan:
            if stop.is_set():
                break
            answer_together(req, group, members, facts, messages, stop, send, case)
    except KeyError as e:
        send(dict(type="error", message=f"Not found: {e.args[0]}"))
    except Exception as e:
        send(dict(type="error", message=str(e)[:800]))
    finally:
        lock.release()
        events.publish("models")


def with_system(messages, text):
    """Gemma and most chat templates accept a leading system turn."""
    return [dict(role="system", content=text), *messages]


def answer_together(req, group, members, facts, messages, stop, send, case):
    """Load one after another, then answer at the same time."""
    keep = [req.targets[i] for i in members]
    gates = [threading.Event() for _ in range(len(members) + 1)]
    gates[0].set()
    threads = []
    for n, i in enumerate(members):
        work = dict(turn=(gates[n], gates[n + 1]), keep=keep, beside=len(members) - 1)
        args = (req, group, i, req.targets[i], facts, messages, stop, send, case)
        if len(members) == 1:
            run_one(*args, **work)
        else:
            threads.append(threading.Thread(target=run_one, args=args, kwargs=work, daemon=True))
    for t in threads:
        t.start()
    for t in threads:
        t.join()


def study(req, stop, send):
    """Measure what the current layer switches do, or try every layer in turn."""
    target = req.targets[0]
    if target.precision not in NATIVE:
        raise ValueError("Layers can only be switched off in a PyTorch model. Choose the original")
    send(dict(type="progress", done=0, total=0, label="Loading the model"))
    order = None
    if req.design and req.op == "impact":
        from . import workbench

        picked = workbench.parse(req.design)
        workbench.check(target.model, picked)
        if any(donor for donor, _ in picked):
            raise ValueError("Layers from another model can be measured after you make the new model")
        order = [i for _, i in picked]
    # Switches of a design are numbered in its new order, so they are set while it is measured.
    tokenizer, model = engine.prepare(target if order is None else target.base())
    began = time.perf_counter()
    result = surgery.study(
        tokenizer, model, target.off, req.texts, True, req.part if req.op == "scan" else None,
        stop, lambda row: send(dict(type="progress", **row)), order,
    )  # fmt: skip
    result.update(
        id=uuid.uuid4().hex, op=req.op, created=datetime.now(UTC).isoformat(), experiment=req.experiment,
        target=target.model_dump(), design=req.design, seconds=round(time.perf_counter() - began, 1),
        status="cancelled" if stop.is_set() else "complete",
    )  # fmt: skip
    place = (store.folder(req.experiment) if req.experiment else RUNS) / "surgery"
    store.write(place / f"{result['id']}.json", json.dumps(result, indent=2))
    send(dict(type="study", study=result))


def follow(req, send):
    """Trace one prompt through every layer. Nothing is saved."""
    target = req.targets[0]
    if target.precision not in NATIVE:
        raise ValueError("Only a PyTorch model can be followed layer by layer. Choose the original")
    if not req.prompt:
        raise ValueError("Write a prompt to follow")
    send(dict(type="progress", done=0, total=0, label="Loading the model"))
    tokenizer, model = engine.prepare(target)
    send(dict(type="traced", traced=surgery.trace(tokenizer, model, req.prompt, target.off)))


def run_one(
    req, group, index, target, facts, messages, stop, send, case=None, save=True,
    turn=None, keep=(), beside=0,
):  # fmt: skip
    run = dict(
        id=group + "-" + str(index),
        index=index,
        created=datetime.now(UTC).isoformat(),
        request=req.model_dump(),
        target=target.model_dump(),
        facts=facts,
        messages=messages,
        beside=beside,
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
            run["adapter"] = manifest(locate(target.adapter, "adapters"))
        if facts:
            trace(f"{len(facts)} facts added", "\n".join(facts))
        if req.techniques:
            trace("Capabilities", "\n".join(t.name for t in case.select(req.techniques)))
        if messages:
            trace("Exact prompt", "\n\n".join(f"[{m['role']}]\n{m['content']}" for m in messages))
        if turn:
            turn[0].wait()
        cached = target.base() in engine.loaded
        trace(
            "Reusing checkpoint" if cached else "Loading checkpoint",
            f"{target.model} / {target.precision}",
        )
        try:
            engine.prepare(target, keep)
        finally:
            if turn:
                turn[1].set()
        if target.off:
            trace(f"{len(target.off)} parts switched off", ", ".join(target.off))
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

            schema = case.grammar(req.techniques) if case else None

            def once(sampling, emit, talk=None):
                return engine.generate(target, talk or messages, sampling, stop, emit, **(dict(schema=schema) if schema else {}))

            repeat = [t for t in case.select(req.techniques) if t.stage == "repeat"] if case else []
            if len(repeat) > 1:
                raise ValueError(f"Choose one of {' and '.join(t.name for t in repeat)}. Both ask the model again")
            if repeat:
                answer, info, more = repeat[0].ask(once, req.sampling(), case, stop, trace, messages, req.techniques)
                run |= more
                emit(answer)
            else:
                info = once(req.sampling(), emit)
            seconds = time.perf_counter() - t
            run["device_map"] = info.pop("device_map")
            run["placement"] = info.pop("placement", {})
            gpu_mb = info.pop("gpu_mb", None)
            metrics.update(
                info,
                latency_ms=round(seconds * 1000),
                tokens_s=round(info["output_tokens"] / max(seconds, 1e-9), 2),
                rss_mb=round(psutil.Process().memory_info().rss / 2**20),
                peak_gpu_mb=gpu_mb
                if gpu_mb is not None
                else round(torch.cuda.max_memory_allocated(0) / 2**20)
                if torch.cuda.is_available()
                else None,
            )
            if case and not stop.is_set():
                result = run["judgement"] = grading.settle(case, run["answer"], req.techniques)
                if result["error"]:
                    trace("Answer format failed", result["error"])
                if result["checks"]:
                    bad = [c for c in result["checks"] if not c["ok"]]
                    trace(
                        f"Verification: {len(bad)} failed" if bad else "Verification passed",
                        "\n".join(
                            f"{'PASS' if c['ok'] else 'FAIL'}  {c['name']}"
                            + (f"  {c['detail']}" if c["detail"] and not c["ok"] else "")
                            for c in result["checks"]
                        ),
                    )
                if found := result.get("assisted"):
                    trace("Rules decide", f"{found['decision']} / {found['reason']}")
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
    finally:
        if turn:
            turn[1].set()  # A failure must not leave the next model waiting.
    if not save:
        return run
    if req.op == "chat":  # Loading a model is not a result worth keeping.
        store.write(home(req.experiment) / (run["id"] + ".json"), json.dumps(run, indent=2))
    event("result", run=run)
    return run
