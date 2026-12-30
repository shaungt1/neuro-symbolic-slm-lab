"""Pipelines, the job queue, saved settings and scored tests."""

import re
from typing import Any

from fastapi import APIRouter
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from .. import benchmark, grading, jobs, pipelines, store, workspace

router = APIRouter(prefix="/api")


@router.get("/pipelines")
def catalog():
    return pipelines.catalog()


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pipeline: str
    values: dict[str, str | float | bool | list[str] | None] = {}


class Batch(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: str | None = None
    jobs: list[Item] = Field(min_length=1, max_length=200)


@router.get("/jobs")
def listing(experiment: str | None = None):
    return jobs.listing(experiment, everywhere=experiment is None)


@router.post("/jobs")
def start(body: Batch):
    """Queue one or many. All are checked before the first one is queued."""
    return jobs.batch([j.model_dump() for j in body.jobs], body.experiment)


@router.post("/jobs/check")
def check(body: Batch):
    """What would run, without running it."""
    return [args[2:] for _, _, args, _ in jobs.planned([j.model_dump() for j in body.jobs], body.experiment)]


@router.get("/jobs/{job}/log")
def log(job: str):
    if not re.fullmatch(r"[a-f0-9]{32}", job):
        raise KeyError(job)
    return PlainTextResponse(jobs.tail(job))


@router.delete("/jobs/{job}")
def stop(job: str):
    jobs.stop(job)
    return dict(status="stopping")


@router.get("/experiments/{key}/configs")
def configs(key: str):
    return workspace.configs(key)


class Config(BaseModel):
    model_config = ConfigDict(extra="forbid")
    name: str
    pipeline: str
    values: dict[str, Any]


@router.post("/experiments/{key}/configs")
def save_config(key: str, body: Config):
    spec = pipelines.BY_ID.get(body.pipeline)
    if not spec or set(body.values) - {f["name"] for f in spec["fields"]}:
        raise ValueError("These settings do not fit this pipeline")
    return workspace.save_config(key, body.name, body.pipeline, body.values)


@router.delete("/experiments/{key}/configs/{pipeline}/{name}")
def drop_config(key: str, pipeline: str, name: str):
    workspace.drop_config(key, pipeline, name)
    return workspace.configs(key)


@router.get("/tests")
def tests(experiment: str | None = None, everywhere: bool = False):
    if experiment and not everywhere:
        store.folder(experiment)
    return benchmark.listing(experiment, everywhere)


@router.get("/tests/compare")
def compare(ids: str):
    result = benchmark.compare(ids.split(",")[:12])
    return dict(**result, markdown=benchmark.markdown(result))


@router.get("/tests/{run}")
def detail(run: str):
    return benchmark.load(run, rows=True)


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")
    answer: str = Field(max_length=200_000)
    right: Any = None
    method: str = "exact"
    accept: list[Any] = Field(default_factory=list, max_length=100)
    labels: list[str] = Field(default_factory=list, max_length=100)
    fields: list[str] = Field(default_factory=list, max_length=60)
    label_field: str = ""
    tolerance: float = Field(default=0, ge=0)


@router.post("/grade")
def mark(body: Answer):
    """Mark one answer without an experiment. Nothing is saved."""
    return grading.grade(body.answer, body.right, **body.model_dump(exclude={"answer", "right"}))


class Grade(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    case: str = Field(max_length=200)
    ok: bool | None = None
    note: str = Field(default="", max_length=2000)
    by: str = Field(default="", max_length=120)


@router.put("/tests/{run}/grade")
def grade(run: str, body: Grade):
    return benchmark.grade(run, body.case, body.ok, body.note, body.by)
