"""This computer, the session, and the optional assistant."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .. import assistant, devices, folders, index, machine, runs

router = APIRouter(prefix="/api")


@router.get("/devices")
def device_report():
    return devices.report()


@router.get("/machine")
def profile():
    return machine.profile()


@router.post("/refresh")
def refresh():
    """Read every experiment, saved file and model folder again."""
    found = folders.scan()
    return dict(records=index.rebuild(), models=found["found"], stopped=found["stopped"])


@router.post("/reset")
def reset():
    """Unload every model. Nothing saved is touched."""
    if not runs.lock.acquire(False):
        raise RuntimeError("A model is busy. Stop it or wait")
    try:
        runs.engine.clear()
    finally:
        runs.lock.release()
    return dict(loaded=[])


@router.get("/assistant")
def status():
    return assistant.status()


class Connect(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    provider: str
    key: str = Field(default="", max_length=400, repr=False)
    model: str = Field(default="", max_length=120)
    url: str = Field(default="", max_length=300)


@router.post("/assistant")
def connect(body: Connect):
    return assistant.connect(body.provider, body.key, body.model, body.url)


@router.delete("/assistant")
def disconnect():
    assistant.disconnect()
    return assistant.status()


class Turn(BaseModel):
    role: Literal["user", "assistant"]
    content: str = Field(min_length=1, max_length=100_000)


class Ask(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: str
    turns: list[Turn] = Field(min_length=1, max_length=60)
    attached: list[str] = Field(default_factory=list, max_length=12)


@router.post("/assistant/ask")
def ask(body: Ask):
    return assistant.ask(body.experiment, [t.model_dump() for t in body.turns], body.attached)
