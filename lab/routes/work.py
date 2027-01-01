"""Pipelines, the job queue, saved settings and scored tests."""

import re
from typing import Any, Literal

from fastapi import APIRouter, Request
from fastapi.responses import PlainTextResponse, Response
from pydantic import BaseModel, ConfigDict, Field

from .. import (
    benchmark,
    grading,
    intake,
    jobs,
    judges,
    library,
    manual,
    measures,
    pipelines,
    review,
    store,
    testguide,
    verdicts,
    workspace,
)
from .library import limited

router = APIRouter(prefix="/api")


@router.get("/pipelines")
def catalog():
    return pipelines.catalog()


class Item(BaseModel):
    model_config = ConfigDict(extra="forbid")
    pipeline: str
    values: dict[str, str | float | bool | list[str] | None] = {}
    cloud: float | None = Field(default=None, gt=0, le=1000)  # The highest price the person agreed to, in dollars.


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


class Plan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: str | None = None
    pipeline: str
    values: dict


@router.post("/pipelines/review")
def review_pipeline(body: Plan):
    """What this would do, and whether it fits, before it is started. Nothing runs."""
    return review.look(body.pipeline, body.values, body.experiment)


@router.get("/pipelines/manual")
def pipeline_manual():
    return manual.explained()


@router.get("/jobs/{job}/log")
def log(job: str):
    if not re.fullmatch(r"[a-f0-9]{32}", job):
        raise KeyError(job)
    return PlainTextResponse(jobs.tail(job))


@router.get("/jobs/{job}/curve")
def curve(job: str):
    if not re.fullmatch(r"[a-f0-9]{32}", job):
        raise KeyError(job)
    return jobs.curve(job)


@router.post("/jobs/{job}/again")
def again(job: str):
    """Start a job that did not finish once more."""
    return jobs.again(job)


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


@router.get("/tests/manual")
def tests_manual():
    """What a test is and how to read it. The same text as docs/guides/TESTS.md."""
    return testguide.explained()


class TestPlan(BaseModel):
    model_config = ConfigDict(extra="forbid")
    experiment: str
    tests: list[dict] = Field(min_length=1, max_length=200)


@router.post("/tests/review")
def review_tests(body: TestPlan):
    """Whether these tests can start, how sure their score will be, and how long they take. Nothing runs."""
    return review.tests(body.tests, body.experiment)


@router.get("/experiments/{key}/questions/{rid}")
def questions(key: str, rid: str):
    """The first questions of a set. Those of a final test stay closed."""
    return benchmark.look_at(key, rid)


@router.get("/tests/compare")
def compare(ids: str):
    result = benchmark.compare(ids.split(",")[:12])
    return dict(**result, markdown=benchmark.markdown(result))


@router.get("/tests/verdict")
def verdict(first: str, second: str, method: str | None = None):
    """Did it work? The second test against the first, with the targets of a library card."""
    return verdicts.verdict(first, second, method or None)


class Recorded(BaseModel):
    model_config = ConfigDict(extra="forbid")
    first: str
    second: str
    method: str


@router.post("/tests/verdict")
def record(body: Recorded):
    """Write the verdict on the library card."""
    return verdicts.record(body.first, body.second, body.method).model_dump()


def table(text, name):
    return Response(text, media_type="text/csv", headers={"Content-Disposition": f'attachment; filename="{name}.csv"'})


@router.get("/tests/export")
def export_tests(experiment: str | None = None):
    """Every test with every measure, one row each."""
    if experiment:
        store.folder(experiment)
    return table(benchmark.results_table(experiment), f"{experiment or 'all'}-tests")


@router.get("/tests/{run}/export")
def export_answers(run: str):
    """Every answer of one test, one row each."""
    return table(benchmark.answers_table(run), f"test-{run[:8]}")


@router.get("/tests/{run}")
def detail(run: str):
    return benchmark.load(run, rows=True)


class Label(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    label: str = Field(max_length=80)


@router.put("/tests/{run}/name")
def name_test(run: str, body: Label):
    return benchmark.rename(run, body.label)


@router.post("/tests/{run}/again")
def test_again(run: str):
    """The same test once more, with the same settings."""
    experiment, values = benchmark.again(run)
    return jobs.batch([dict(pipeline="benchmark", values=values)], experiment)[0]


@router.get("/tests/{run}/measures")
def all_measures(run: str):
    """Every measure of the library this test can give, in the order of the library."""
    test = benchmark.load(run, rows=True)
    found, cards = measures.values(test), library.named(test["experiment"])
    # `answers` is the plain sentence the card already carries. Without it the page can only show a
    # name and a number, and nobody can tell what the number means.
    rows = [dict(id=k, name=c.name, group=getattr(c, "group", "Judged"), better=getattr(c, "better", "higher"), unit=getattr(c, "unit", ""),
                 shape=getattr(c, "shape", "rate"), caution=getattr(c, "caution", ""), answers=getattr(c, "answers", ""),
                 by=getattr(c, "by", "code"), **found[k])
            for k, c in cards.items() if k in found]  # fmt: skip
    return dict(measures=rows, goal=verdicts.goal(test, found))


@router.get("/tests/{run}/judge/{rubric}")
def judge(run: str, rubric: str):
    return judges.state(run, rubric)


@router.post("/tests/{run}/judge/{rubric}")
def judge_step(run: str, rubric: str, which: Literal["needed", "exam", "all"] = "needed"):
    """The connected assistant marks the next few answers."""
    return judges.step(run, rubric, which)


@router.get("/tests/{run}/judge/{rubric}/sheet", response_class=PlainTextResponse)
def judge_sheet(run: str, rubric: str, which: Literal["needed", "exam", "all"] = "needed"):
    return judges.sheet(run, rubric, which)


class Marks(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    text: str = Field(max_length=2_000_000)
    by: str = Field(min_length=2, max_length=120)


@router.post("/tests/{run}/judge/{rubric}/marks")
def judge_marks(run: str, rubric: str, body: Marks):
    """Marks that another AI or an agent gave."""
    return judges.take(run, rubric, body.text, body.by)


@router.get("/experiments/{key}/answers/{rid}", response_class=PlainTextResponse)
def questions_for_elsewhere(key: str, rid: str, techniques: str = ""):
    return benchmark.ask_elsewhere(key, rid, [t for t in techniques.split(",") if t])


@router.post("/experiments/{key}/answers/{rid}")
async def bring(request: Request, key: str, rid: str, file: str, model: str, by: str = "", techniques: str = "", draft: bool = False):
    """Answers of a model the lab cannot run, marked like any other test."""
    rows = intake.rows_of(file, await limited(request, 50))
    return benchmark.bring(key, rid, model, rows, by, draft, [t for t in techniques.split(",") if t])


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
    rubric: str | None = None
    case: str = Field(max_length=200)
    ok: bool | None = None
    note: str = Field(default="", max_length=2000)
    by: str = Field(default="", max_length=120)


@router.put("/tests/{run}/grade")
def grade(run: str, body: Grade):
    if body.rubric:
        return judges.person(run, body.rubric, body.case, body.ok, body.by)
    return benchmark.grade(run, body.case, body.ok, body.note, body.by)
