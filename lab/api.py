"""Loopback-only HTTP metadata and bidirectional experiment stream."""

import asyncio
import json
import re
import threading

from fastapi import (
    FastAPI,
    HTTPException,
    Query,
    Request,
    WebSocket,
    WebSocketDisconnect,
)
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, PlainTextResponse

from . import benchmark, devices, jobs, layers, pipelines, runs, viewer
from .graph import datasets, query, query_usecase
from .models import MODELS, NAME, lineage, registry

app = FastAPI(title="NeuroSymbolic Lab")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


ORIGIN = r"http://(localhost|127\.0\.0\.1):(5173|8000)"


@app.middleware("http")
async def same_origin(request: Request, call_next):
    """Other websites open in the browser must not be able to start jobs here."""
    origin = request.headers.get("origin")
    if request.method != "GET" and origin and not re.fullmatch(ORIGIN, origin):
        return JSONResponse(dict(detail="Origin not allowed"), 403)
    return await call_next(request)


@app.exception_handler(ValueError)
async def invalid(request, error):
    return JSONResponse(dict(detail=str(error)[:600]), 422)


@app.exception_handler(KeyError)
async def missing(request, error):
    return JSONResponse(dict(detail="Not found"), 404)


@app.exception_handler(RuntimeError)
async def conflict(request, error):
    return JSONResponse(dict(detail=str(error)[:600]), 409)


@app.get("/api/models")
def models():
    return dict(
        models=registry(), loaded=runs.engine.selection, busy=runs.lock.locked()
    )


@app.get("/api/graph")
def graph(
    association: str | None = None,
    node: str | None = None,
    hops: int = Query(default=1, ge=0, le=5),
    dataset: str = "atlas",
):
    try:
        if dataset != "atlas":
            return query_usecase(dataset)
        return query(association, node, hops)
    except ValueError as e:
        raise HTTPException(422, str(e)) from e


@app.get("/api/runs")
def history():
    records = (
        f
        for f in runs.RUNS.glob("*.json")
        if re.fullmatch(r"[a-f0-9]{32}-[01]", f.stem)
    )
    files = sorted(records, key=lambda p: p.stat().st_mtime_ns, reverse=True)
    return [json.loads(f.read_bytes()) for f in files[:50]]


@app.get("/api/graphs")
def graph_datasets():
    return datasets()


@app.get("/api/devices")
def device_report():
    return devices.report()


def known(model):
    if model not in {m["id"] for m in registry()}:
        raise KeyError(model)
    return MODELS / model


@app.get("/api/models/{model}/layers")
def model_layers(model: str):
    folder = known(model)
    if not list(folder.glob("*.safetensors")):
        raise ValueError("Open GGUF files in the graph viewer")
    ledger = folder / "pruning.json"
    return dict(
        **layers.describe(folder),
        lineage=lineage(model),
        pruning=json.loads(ledger.read_bytes()) if ledger.exists() else None,
    )


class Notes(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    tags: list[str] = Field(default_factory=list, max_length=12)
    note: str = Field(default="", max_length=2000)


@app.put("/api/models/{model}/notes")
def save_notes(model: str, body: Notes):
    if any(not re.fullmatch(NAME, t) for t in body.tags):
        raise ValueError("Tags use letters, numbers, - and _")
    (known(model) / "notes.json").write_text(body.model_dump_json(indent=2), "utf8")
    return body


@app.get("/api/viewer")
def viewer_files(model: str):
    return viewer.listing(model)


class View(BaseModel):
    model: str
    file: str


@app.post("/api/viewer")
def open_viewer(body: View):
    return viewer.show(body.model, body.file)


@app.get("/api/pipelines")
def pipeline_catalog():
    return pipelines.catalog()


class Job(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pipeline: str
    values: dict[str, str | float | bool | list[str] | None] = {}


@app.get("/api/jobs")
def job_list():
    return jobs.listing()


@app.post("/api/jobs")
def job_start(body: Job):
    return jobs.start(body.pipeline, body.values)


@app.get("/api/jobs/{job}/log")
def job_log(job: str):
    if not re.fullmatch(r"[a-f0-9]{32}", job):
        raise KeyError(job)
    return PlainTextResponse(jobs.tail(job))


@app.delete("/api/jobs/{job}")
def job_stop(job: str):
    jobs.stop(job)
    return dict(status="stopping")


@app.get("/api/benchmarks")
def benchmark_list():
    return benchmark.listing()


@app.get("/api/benchmarks/compare")
def benchmark_compare(ids: str):
    result = benchmark.compare(ids.split(",")[:8])
    return dict(**result, markdown=benchmark.markdown(result))


@app.get("/api/benchmarks/{run}")
def benchmark_detail(run: str):
    return benchmark.load(run, rows=True)


@app.websocket("/api/ws")
async def socket(ws: WebSocket):
    origin = ws.headers.get("origin")
    if origin and not re.fullmatch(ORIGIN, origin):
        await ws.close(code=1008)
        return
    await ws.accept()
    stop = threading.Event()
    loop = asyncio.get_running_loop()
    queue = asyncio.Queue()

    def send(event):
        loop.call_soon_threadsafe(queue.put_nowait, event)

    async def listen():
        try:
            while True:
                if (await ws.receive_json()).get("op") == "cancel":
                    return
        finally:
            stop.set()

    reader = None
    try:
        req = runs.Request.model_validate(await ws.receive_json())
        reader = asyncio.create_task(listen())

        def run():
            try:
                runs.execute(req, stop, send)
            finally:
                send(dict(type="done"))

        worker = asyncio.create_task(asyncio.to_thread(run))
        while True:
            event = await queue.get()
            await ws.send_json(event)
            if event["type"] == "done":
                break
        await worker
    except (ValidationError, ValueError) as e:
        await ws.send_json(dict(type="error", message=str(e)[:600]))
    except (WebSocketDisconnect, OSError):
        pass
    finally:
        stop.set()
        if reader:
            reader.cancel()
            await asyncio.gather(reader, return_exceptions=True)
        if ws.client_state.name == "CONNECTED":
            await ws.close()
