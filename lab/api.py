"""Loopback-only web server: the routes, their safety checks and the live model stream."""

import asyncio
import re
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse

from . import folders, runs
from .launch import API, UI
from .routes import ROUTERS


@asynccontextmanager
async def start(app):
    """Look for model files that were copied in while the lab was closed. The pages do not wait for it."""
    threading.Thread(target=folders.scan, daemon=True).start()
    yield


app = FastAPI(title="NeuroSymbolic Lab", lifespan=start)
app.add_middleware(
    TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1", "testserver"]
)


ORIGIN = rf"http://(localhost|127\.0\.0\.1):({UI}|{API})"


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


@app.exception_handler(RequestValidationError)
async def unreadable(request, error):
    """Which field is wrong and why. The value itself is left out, because it can be a key."""
    found = [f"{'.'.join(str(x) for x in e['loc'][1:])}: {e['msg'].removeprefix('Value error, ')}" for e in error.errors()]
    return JSONResponse(dict(detail="; ".join(found)[:600]), 422)


@app.exception_handler(KeyError)
async def missing(request, error):
    return JSONResponse(dict(detail="Not found"), 404)


@app.exception_handler(FileNotFoundError)
async def gone(request, error):
    return JSONResponse(dict(detail="A file is missing. Refresh the page"), 404)


@app.exception_handler(RuntimeError)
async def conflict(request, error):
    return JSONResponse(dict(detail=str(error)[:600]), 409)


for router in ROUTERS:
    app.include_router(router)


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
