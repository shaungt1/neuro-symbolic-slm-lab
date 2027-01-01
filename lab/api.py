"""Loopback-only web server: the routes, their safety checks and the live model stream."""

import asyncio
import logging
import re
import threading
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, WebSocket, WebSocketDisconnect
from fastapi.exceptions import RequestValidationError
from pydantic import ValidationError
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse

from . import events, folders, jobs, live, runs
from .launch import API, UI
from .routes import ROUTERS


class Quieter(logging.Filter):
    """Drops the line uvicorn writes for every connection, and keeps everything else.

    A page holds one connection and reconnects when it has to, so these say nothing a person
    needs: "connection open", "connection closed", and the accepted line for each. They are
    written at INFO on uvicorn's own logger, which is the same logger that carries the startup
    lines and every warning, so the level cannot simply be raised without losing those too.
    Anything above INFO passes untouched, so a real problem is never hidden.
    """

    QUIET = ("connection open", "connection closed", "connection failed", "connection rejected")

    def filter(self, record):
        if record.levelno > logging.INFO:
            return True
        said = record.getMessage()
        return not (said in self.QUIET or ("WebSocket" in said and "[accepted]" in said))


@asynccontextmanager
async def start(app):
    """Tidy up after a crash and look for model files that were copied in while the lab was closed. The pages do
    not wait for it."""

    def tidy():
        for work in (jobs.recover, folders.scan):
            try:
                work()
            except Exception as e:  # A slow or missing drive must not keep the lab from starting.
                print("start:", str(e)[:300], flush=True)

    # Put on here rather than at import, because uvicorn sets its logging up before it loads this.
    for name in ("uvicorn", "uvicorn.error", "uvicorn.access"):
        logging.getLogger(name).addFilter(Quieter())
    threading.Thread(target=tidy, daemon=True).start()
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


async def welcome(ws):
    """Accept a page of this lab. Any other website is turned away."""
    origin = ws.headers.get("origin")
    if origin and not re.fullmatch(ORIGIN, origin):
        await ws.close(code=1008)
        return False
    await ws.accept()
    return True


BEAT = 20  # Seconds between signs of life, so a page notices a connection that died silently.


async def end_all(*tasks):
    """End helper tasks. Not with `gather`: if this connection is cancelled too, it would raise a cancellation that
    looks like theirs, and the server could not tell that it was its own."""
    for task in tasks:
        task.cancel()
    for task in (await asyncio.wait(tasks))[0]:
        if not task.cancelled():
            task.exception()  # A page that closed is nothing to report.


@app.websocket("/api/events")
async def news(ws: WebSocket):
    """Everything that changes, sent as it happens. The page can ask for the log of a job in return."""
    if not await welcome(ws):
        return
    listener = events.listen(asyncio.get_running_loop())

    async def hear():
        while True:
            said = await ws.receive_json()
            job = str(said.get("job", ""))
            if said.get("op") == "log" and re.fullmatch(r"[a-f0-9]{32}", job) and len(listener.logs) < 20:
                listener.logs[job] = -1
            elif said.get("op") == "quiet":
                listener.logs.pop(job, None)

    async def tell():
        await ws.send_json(dict(type="hello", beat=BEAT))
        while True:
            try:
                found = await asyncio.wait_for(listener.take(), BEAT)
            except TimeoutError:
                found = [dict(type="beat")]
            for event in found:
                await ws.send_json(event)

    both = [asyncio.create_task(hear()), asyncio.create_task(tell())]
    try:
        await asyncio.wait(both, return_when=asyncio.FIRST_COMPLETED)
    finally:
        events.close(listener)
        await end_all(*both)


@app.websocket("/api/ws")
async def socket(ws: WebSocket):
    if not await welcome(ws):
        return
    queue, work, both = asyncio.Queue(), None, []

    async def listen():
        """The page presses Stop, or it goes away. A chat answer is finished without it: see lab/live.py."""
        try:
            while True:
                if (await ws.receive_json()).get("op") == "cancel":
                    work.stop.set()
        finally:
            if work.req.op not in live.KEEP_GOING:
                work.stop.set()

    async def tell():
        for event in work.follow(asyncio.get_running_loop(), queue):
            await ws.send_json(event)
            if event["type"] == "done":
                return
        while (event := await queue.get())["type"] != "done":
            await ws.send_json(event)
        await ws.send_json(event)

    try:
        asked = await ws.receive_json()
        if isinstance(asked, dict) and asked.get("op") == "follow":
            work = live.find(asked.get("id"))
        else:
            work = live.start(runs.Request.model_validate(asked))
        both = [asyncio.create_task(listen()), asyncio.create_task(tell())]
        await asyncio.wait(both, return_when=asyncio.FIRST_COMPLETED)
    except (ValidationError, ValueError) as e:
        await ws.send_json(dict(type="error", message=str(e)[:600]))
    except (WebSocketDisconnect, OSError):
        pass
    finally:
        if work:
            work.leave(queue)
        if both:
            await end_all(*both)
        if ws.client_state.name == "CONNECTED":
            await ws.close()
