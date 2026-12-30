"""The library: methods, measures, tools, and everything that waits to become one of them."""

from typing import Any, Literal

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from .. import intake, library

router = APIRouter(prefix="/api/library")
Kind = Literal["methods", "measures", "rubrics", "families", "tools"]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@router.get("")
def listing(experiment: str | None = None, model: str | None = None):
    return library.listing(experiment, model)


@router.get("/audit")
def audit():
    return library.audit()


@router.get("/cards/{kind}/{ident}")
def source(kind: Kind, ident: str, experiment: str | None = None):
    return PlainTextResponse(library.source(kind, ident, experiment))


@router.get("/templates/{kind}")
def template(kind: Literal["method", "tool", "rubric", "family", "measure"]):
    return PlainTextResponse(intake.template(kind))


class Text(Body):
    text: str = Field(min_length=1, max_length=60_000)
    experiment: str | None = None
    by: str = Field(default="", max_length=120)
    item: str = ""


@router.post("/check")
def check(body: Text):
    """What a pasted card or answer holds, and what is wrong with it. Nothing is saved."""
    return dict(drafts=intake.drafts(body.text))


@router.post("/cards")
def save(body: Text):
    card = library.save(body.text, body.experiment, body.by)
    if body.item:
        intake.close(body.item, card.id)
    return dict(id=card.id, version=card.version)


@router.delete("/cards/{kind}/{ident}")
def remove(kind: Kind, ident: str, experiment: str | None = None):
    library.remove(kind, ident, experiment)
    return dict(status="removed")


class Use(Body):
    method: str
    experiment: str


@router.post("/use")
def use(body: Use):
    return library.use(body.method, body.experiment)


@router.get("/plan")
def plan(method: str, model: str, experiment: str):
    return library.plan(method, model, experiment)


@router.get("/inbox")
def inbox(everything: bool = False):
    return intake.inbox(everything)


class Note(Body):
    text: str = Field(default="", max_length=intake.LONGEST)
    link: str = Field(default="", max_length=2000)
    title: str = Field(default="", max_length=120)
    by: str = Field(default="", max_length=120)


@router.post("/inbox")
def receive(body: Note):
    return intake.receive(body.text, body.link, body.title, body.by)


async def limited(request, most):
    """The uploaded bytes, refused as soon as there are too many."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > most * 2**20:
            raise ValueError(f"This file is too large. Use at most {most} MB")
    return bytes(data)


@router.post("/inbox/file")
async def receive_file(request: Request, name: str):
    data = await limited(request, 40)
    return await run_in_threadpool(lambda: intake.receive(intake.words_of(name, data), title=name))


@router.get("/brief")
def brief(item: str | None = None):
    return PlainTextResponse(intake.brief(item))


@router.post("/inbox/{item}/draft")
def draft(item: str):
    """Let the connected assistant write the cards."""
    return intake.ask(item)


class Answer(Body):
    text: str = Field(min_length=1, max_length=200_000)
    by: str = Field(default="AI draft", max_length=120)


@router.post("/inbox/{item}/answer")
def answer(item: str, body: Answer):
    return intake.answer(item, body.text, body.by)


class State(Body):
    state: Literal["new", "done", "dropped"]
    note: str = Field(default="", max_length=2000)


@router.patch("/inbox/{item}")
def change(item: str, body: State) -> dict[str, Any]:
    return intake.close(item, note=body.note, state=body.state)


@router.post("/import")
async def bring(request: Request, name: str, apply: bool = False, by: str = ""):
    data = await limited(request, 20)
    return await run_in_threadpool(intake.table, name, data, apply, by)
