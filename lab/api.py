"""Loopback-only HTTP metadata and bidirectional experiment stream."""

import asyncio
import json
import re
import threading

from fastapi import FastAPI, HTTPException, Query, WebSocket, WebSocketDisconnect
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware

from . import runs
from .graph import query
from .models import registry

app = FastAPI(title="NeuroSymbolic Lab")
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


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
):
    try:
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


@app.websocket("/api/ws")
async def socket(ws: WebSocket):
    origin = ws.headers.get("origin")
    if origin and not re.fullmatch(
        r"http://(localhost|127\.0\.0\.1):(5173|8000)", origin
    ):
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
