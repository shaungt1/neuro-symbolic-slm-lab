"""This computer, the session, and the optional assistant."""

from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .. import assistant, cloud, devices, folders, index, keys, machine, runs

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


@router.post("/assistant/models")
def offered(body: Connect):
    """What this service offers, to choose from."""
    return dict(models=assistant.offered(body.provider, body.key, body.url))


@router.get("/keys")
def saved_keys():
    return keys.listing()


class Key(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    vendor: str
    key: str = Field(max_length=600, repr=False)
    label: str = Field(default="", max_length=80)
    url: str = Field(default="", max_length=300)


@router.post("/keys")
def add_key(body: Key):
    return keys.add(body.vendor, body.key, body.label, body.url)


class KeyChange(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    label: str | None = Field(default=None, max_length=80)
    preferred: bool = False


@router.patch("/keys/{ident}")
def change_key(ident: int, body: KeyChange):
    return keys.change(ident, body.label, body.preferred)


@router.delete("/keys/{ident}")
def remove_key(ident: int):
    return keys.remove(ident)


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


@router.get("/cloud")
def cloud_settings():
    return cloud.overview()


class CloudChange(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    on: bool | None = None
    region: str | None = None
    computer: str | None = None
    hours: float | None = None
    spot: bool | None = None
    most: float | None = None


@router.put("/cloud")
def change_cloud(body: CloudChange):
    return cloud.change(body.model_dump())


@router.post("/cloud/check")
def check_cloud():
    """Asks AWS whether a run could start. Changes nothing."""
    return cloud.check()


class CloudPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: str
    pipeline: str
    values: dict[str, str | float | bool | list[str] | None] = {}


@router.post("/cloud/plan")
def plan_cloud(body: CloudPlan):
    """What a run would send and cost at most. Starts nothing."""
    return cloud.plan(body.pipeline, body.values, body.experiment)
