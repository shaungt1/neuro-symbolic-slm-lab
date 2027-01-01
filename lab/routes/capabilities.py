"""Capabilities: what can be added, what runs each one, the shared pool, graphs, and trying them out."""

from typing import Any, Literal

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .. import (
    benchmark,
    drafts,
    framework,
    graph,
    pipelines,
    pool,
    stages,
    store,
    trials,
    workspace,
)
from .experiments import view

router = APIRouter(prefix="/api")


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@router.get("/framework")
def words(experiment: str = ""):
    """Families, templates and methods, and every kind that can be added, with what runs it."""
    about = {k: v for k, v in framework.data().items() if k != "kinds"}
    trains = [dict(id=p, name=pipelines.BY_ID[p]["name"], summary=pipelines.BY_ID[p]["summary"],
                   fields=[f for f in pipelines.BY_ID[p]["fields"] if f["name"] not in stages.OWN])
              for p in stages.CHANGES if pipelines.BY_ID[p]["group"] == "Train"]  # fmt: skip
    return dict(about, kinds=framework.listing(store.load(experiment) if experiment else None), trains=trains,
                shapes={t["id"]: framework.shapes_of(t["id"]) for t in about["templates"]})  # fmt: skip


@router.get("/framework/recommend")
def recommend(template: str = "", method: str = "", family: str = "", words: str = "", experiment: str = ""):
    return framework.recommend(template, method, family, words, store.load(experiment) if experiment else None)


@router.get("/experiments/{key}/cards")
def cards(key: str):
    """Each capability of an experiment as a card: what runs it, its files, models and stages, and whether it is ready."""
    e = store.load(key)
    tested = {t for r in benchmark.listing(key) if r["status"] == "complete" for t in (r.get("target") or {}).get("techniques") or r.get("techniques") or []}
    return dict(cards=framework.cards(e, tested, pool.held_by(key)), pool=[x.model_dump() for x in pool.listing()])


class Added(Body):
    """A new capability. With a kind it runs on that method. Without one it is a method of this experiment's own."""

    kind: str = ""
    template: str = ""
    name: str = Field(min_length=1, max_length=120)
    description: str = ""
    expected: str = ""
    settings: dict[str, Any] = {}
    uses: dict[str, str] = {}
    families: list[str] = []
    extras: list[dict[str, Any]] = []
    limits: list[dict[str, Any]] = []
    training: dict[str, Any] | None = None


@router.post("/experiments/{key}/capabilities/new")
def add(key: str, body: Added):
    made = workspace.introduce(key, **body.model_dump())
    return dict(view(key), added=made)


@router.patch("/experiments/{key}/capabilities/{ident}")
def change(key: str, ident: str, body: dict[str, Any]):
    workspace.adjust(key, ident, body)
    pool.refresh(key)
    return view(key)


@router.delete("/experiments/{key}/capabilities/{ident}")
def drop(key: str, ident: str):
    workspace.discard(key, ident)
    return view(key)


# --- The pool


class Switch(Body):
    on: bool


@router.put("/experiments/{key}/capabilities/{ident}/shared")
def share(key: str, ident: str, body: Switch):
    """The switch on a card. Only a person uses it."""
    pool.switch(key, ident, body.on)
    return cards(key)


@router.get("/pool")
def pooled():
    return [x.model_dump() for x in pool.listing()]


@router.delete("/pool/{ident}")
def unpool(ident: str):
    pool.remove(pool.find(ident).id)
    return pooled()


@router.post("/experiments/{key}/pool/{ident}")
def take(key: str, ident: str):
    made = pool.take(key, ident)
    return dict(view(key), added=made.id)


# --- Trying them


@router.get("/experiments/{key}/capabilities/{ident}/exam")
def exam(key: str, ident: str):
    return trials.exam(key, ident)


class Fact(Body):
    path: str = Field(min_length=1, max_length=200)
    value: Any = None


class WhatIf(Body):
    questions: str
    number: int = Field(default=0, ge=0)
    changes: list[Fact] = Field(default_factory=list, max_length=12)


@router.post("/experiments/{key}/capabilities/{ident}/what-if")
def what_if(key: str, ident: str, body: WhatIf):
    return trials.what_if(key, ident, body.questions, body.number, [c.model_dump() for c in body.changes])


# --- Graphs: open, write, and make from records


@router.get("/experiments/{key}/graphs/{rid}/edit")
def open_graph(key: str, rid: str, case: str = ""):
    return graph.open_one(key, rid, case)


class Drawn(Body):
    nodes: list[dict[str, Any]] = Field(max_length=20000)
    edges: list[dict[str, Any]] = Field(max_length=60000)
    id: str = ""
    case: str = ""
    name: str = Field(default="", max_length=120)
    ontology: str = ""


@router.put("/experiments/{key}/graphs")
def save_graph(key: str, body: Drawn):
    rid = graph.save(key, body.nodes, body.edges, body.id, body.case, body.name, body.ontology)
    return dict(view(key), saved=rid)


@router.get("/experiments/{key}/files/{rid}/graph-map")
def graph_map(key: str, rid: str):
    return graph.proposal(key, rid)


class Thing(Body):
    place: str
    kind: str = Field(min_length=1, max_length=80)
    id: str
    label: str


class Link(Body):
    source: str
    relation: str = Field(min_length=1, max_length=80)
    target: str
    left: str = ""
    right: str = ""


class Generate(Body):
    questions: list[str] = Field(min_length=1, max_length=20)
    things: list[Thing] = Field(min_length=1, max_length=30)
    links: list[Link] = Field(default_factory=list, max_length=60)
    name: str = Field(default="", max_length=120)
    ontology: str = ""
    preview: bool = False


@router.post("/experiments/{key}/graphs/generate")
def generate(key: str, body: Generate):
    made = graph.generate(key, body.questions, [t.model_dump() for t in body.things], [x.model_dump() for x in body.links],
                          body.name, body.ontology, body.preview)  # fmt: skip
    return made if body.preview else dict(view(key), saved=made["id"], graphs_made=made["graphs"])


# --- Drafts by the connected assistant. Nothing is saved.


class Draft(Body):
    what: Literal["capability", "graph", "file"]
    words: str = Field(min_length=3, max_length=40_000)
    attached: list[str] = Field(default_factory=list, max_length=12)
    kind: str = ""
    ontology: str = ""


@router.post("/experiments/{key}/draft")
def draft(key: str, body: Draft):
    if body.what == "capability":
        return drafts.capability(key, body.words, body.attached)
    if body.what == "graph":
        return drafts.graph(key, body.words, body.attached, body.ontology)
    return drafts.file(key, body.kind, body.words, body.attached)
