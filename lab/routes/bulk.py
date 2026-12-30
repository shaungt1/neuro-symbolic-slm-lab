"""Question runs from Chat. They run in the background, and the pages hear about them through /api/events."""

from typing import Literal

from fastapi import APIRouter, Request, Response
from pydantic import BaseModel, ConfigDict, Field

from .. import bulk, runs

router = APIRouter(prefix="/api/bulk")
LIMIT = 20 * 2**20


@router.get("")
def listing(experiment: str | None = None):
    return bulk.listing(experiment)


@router.post("")
async def upload(request: Request, name: str, experiment: str | None = None):
    """A table as CSV, TSV, XLSX, JSON, JSONL or YAML."""
    data = bytearray()
    async for part in request.stream():
        data += part
        if len(data) > LIMIT:
            raise ValueError("This file is larger than 20 MB. Split it")
    from starlette.concurrency import run_in_threadpool

    return await run_in_threadpool(bulk.upload, name, bytes(data), experiment)


class Chosen(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: str
    set: str


@router.post("/set")
def from_set(body: Chosen):
    return bulk.from_set(body.experiment, body.set)


@router.get("/{ident}")
def view(ident: str):
    return bulk.view(ident)


@router.put("/{ident}")
def setup(ident: str, body: bulk.Setup):
    return bulk.setup(ident, body)


class Keep(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: str
    split: Literal["development", "test", "demo"] = "development"


@router.post("/{ident}/keep")
def keep(ident: str, body: Keep):
    """Make the list a question set of an experiment."""
    return bulk.keep(ident, body.experiment, body.split)


class Decision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    run: str
    row: str
    result: Literal["right", "wrong", "unclear"] | None = None
    note: str = Field(default="", max_length=500)


@router.put("/{ident}/mark")
def decide(ident: str, body: Decision):
    return bulk.decide(ident, body.run, body.row, body.result, body.note)


@router.post("/{ident}/run")
def run(ident: str, body: runs.Request):
    if body.op != "bulk" or body.bulk != ident:
        raise ValueError("The request does not fit this question run")
    bulk.begin(body)
    return dict(status="running")


@router.delete("/{ident}/run")
def halt(ident: str):
    bulk.halt(ident)
    return dict(status="stopping")


@router.get("/{ident}/export")
def export(ident: str, form: Literal["csv", "jsonl"] = "csv"):
    kind = "text/csv" if form == "csv" else "application/x-ndjson"
    return Response(bulk.export(ident, form), media_type=kind + "; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="run-{ident}.{form}"'})  # fmt: skip


@router.delete("/{ident}")
def drop(ident: str):
    bulk.drop(ident)
    return dict(status="removed")
