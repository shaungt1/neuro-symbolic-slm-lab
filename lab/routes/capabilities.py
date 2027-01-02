"""Capabilities: what can be added, what runs each one, the shared pool, graphs, and trying them out."""

from typing import Annotated, Any, Literal

from fastapi import APIRouter, Path, Query
from pydantic import BaseModel, ConfigDict, Field

from .. import (
    apiguide,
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

Ident = Annotated[str, Path(description="The id of a capability of this experiment.")]
Entry = Annotated[str, Path(description="The id of an entry of the pool. `GET /api/pool` lists them.")]
Within = Annotated[str, Query(description="The id of an experiment. Its own methods are then offered too.")]


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


@router.get("/framework", summary="Read what can be added")
def words(experiment: Within = ""):
    """Families, templates and methods, and every kind that can be added, with what runs it.

    `kinds` is the list to choose from. In each, `needs` are the files it reads, `settings` what can be set, and `provider`
    which program runs it. `trains` are the ways to teach a capability to a model, with their settings.
    """
    about = {k: v for k, v in framework.data().items() if k != "kinds"}
    trains = [dict(id=p, name=pipelines.BY_ID[p]["name"], summary=pipelines.BY_ID[p]["summary"],
                   fields=[f for f in pipelines.BY_ID[p]["fields"] if f["name"] not in stages.OWN])
              for p in stages.CHANGES if pipelines.BY_ID[p]["group"] == "Train"]  # fmt: skip
    return dict(about, kinds=framework.listing(store.load(experiment) if experiment else None), trains=trains,
                shapes={t["id"]: framework.shapes_of(t["id"]) for t in about["templates"]})  # fmt: skip


@router.get("/framework/recommend", summary="Find a method that could run an idea")
def recommend(template: Annotated[str, Query(description="The id of a template: what sort of work it does.")] = "",
              method: Annotated[str, Query(description="The id of a method: how it is applied.")] = "",
              family: Annotated[str, Query(description="The id of a family.")] = "",
              words: Annotated[str, Query(description="The idea in your own words.")] = "", experiment: Within = ""):  # fmt: skip
    """Up to five kinds that the lab can run, the best first. `why` says why each was named. They are compared by
    words and by the three ids. No model is asked."""
    return framework.recommend(template, method, family, words, store.load(experiment) if experiment else None)


@router.get("/experiments/{key}/cards", summary="See the state of every capability")
def cards(key: str):
    """Each capability of an experiment as a card: what runs it, its files, models and stages, and whether it is ready.

    `state` is `blocked` when something is missing, `code` when no program runs it yet, `training` when it is done in a
    stage, `ready`, or `tested` when a finished test used it. `why` names what is missing. `pool` is what other experiments offer.
    """
    e = store.load(key)
    tested = {t for r in benchmark.listing(key) if r["status"] == "complete" for t in (r.get("target") or {}).get("techniques") or r.get("techniques") or []}
    return dict(cards=framework.cards(e, tested, pool.held_by(key)), pool=[x.model_dump() for x in pool.listing()])


def about(name, **rest):
    """A field described by the same words as the one that is stored."""
    return Field(description=store.Capability.model_fields[name].description, **rest)


class Added(Body):
    """A new capability. With a kind it runs on that method. Without one it is a method of this experiment's own."""

    model_config = ConfigDict(json_schema_extra=dict(example=dict(
        kind="symbolic_executor", name="Who may drive", description="Works out from the records whether the rules allow it.",
        uses=dict(rules="rules"), limits=[dict(about="written", why="The rules are those of this year.")])))  # fmt: skip

    kind: str = Field(default="", description="The id of a kind from the framework. Empty makes a method of this experiment's own.")
    template: str = Field(default="", description="Only without a kind: the id of a template, which decides what sort of method is made.")
    name: str = about("name", min_length=1, max_length=120)
    description: str = about("description", default="")
    expected: str = about("expected", default="")
    settings: dict[str, Any] = about("settings", default={})
    uses: dict[str, str] = about("uses", default={})
    families: list[str] = about("families", default=[])
    extras: list[store.Extra] = about("extras", default=[])
    limits: list[store.Limit] = about("limits", default=[])
    training: store.Change | None = about("training", default=None)


@router.post("/experiments/{key}/capabilities/new", summary="Add a capability")
def add(key: str, body: Added):
    """Adds it to this experiment only. Nothing runs. It is refused whole when a file, a setting or a limit does not fit.

    Gives back the experiment, and the id of the new capability as `added`.
    """
    made = workspace.introduce(key, **body.model_dump())
    return dict(view(key), added=made)


Changed = apiguide.partial("Changed", store.Capability, leave=("id", "kind"))


@router.patch("/experiments/{key}/capabilities/{ident}", summary="Change a capability")
def change(key: str, ident: Ident, body: Changed):
    """Send only what changes. A list or an object that is sent replaces the old one as a whole.

    What it runs on cannot be swapped: add a new one and remove this one. When the owner shared it, the pool follows.
    Gives back the experiment.
    """
    workspace.adjust(key, ident, body.model_dump(exclude_unset=True))
    pool.refresh(key)
    return view(key)


@router.delete("/experiments/{key}/capabilities/{ident}", summary="Remove a capability")
def drop(key: str, ident: Ident):
    """Takes it out of the experiment and out of its open stages. Its files stay. It is refused while a finished stage
    uses it, or while another capability can only work with it. Gives back the experiment."""
    workspace.discard(key, ident)
    return view(key)


# --- The pool


class Switch(Body):
    on: bool = Field(description="true offers it to every experiment. false takes it back.")


@router.put("/experiments/{key}/capabilities/{ident}/shared", summary="Share a capability or take it back")
def share(key: str, ident: Ident, body: Switch):
    """The switch on a card. **Only the owner uses it. An agent never does.**

    Its method, wording, settings and limits are offered. Files, records and results stay in the experiment. Gives back the cards.
    """
    pool.switch(key, ident, body.on)
    return cards(key)


@router.get("/pool", summary="List what every experiment may use")
def pooled():
    """Every capability the owner switched on for every experiment, with its settings and where it came from. It holds no files."""
    return [x.model_dump() for x in pool.listing()]


@router.delete("/pool/{ident}", summary="Take an entry out of the pool")
def unpool(ident: Entry):
    """**Only the owner does this. An agent never does.** Experiments that already took it keep their copy. Gives back what is left."""
    pool.remove(pool.find(ident).id)
    return pooled()


@router.post("/experiments/{key}/pool/{ident}", summary="Take a capability from the pool")
def take(key: str, ident: Entry):
    """Copies it into this experiment. Connect files of this experiment afterwards, with a change to `uses`.

    Gives back the experiment, and the id of the copy as `added`.
    """
    made = pool.take(key, ident)
    return dict(view(key), added=made.id)


# --- Trying them


@router.get("/experiments/{key}/capabilities/{ident}/exam", summary="Test the checker itself")
def exam(key: str, ident: Ident):
    """Gives a capability that checks answers a file of answers with known faults. It must stop those and accept the right ones.

    `accepted` of `good` right answers passed, `stopped` of `broken` wrong ones were caught, and `named` of them for the right
    reason. `rows` holds each one. Questions of a final test are never used.
    """
    return trials.exam(key, ident)


class Fact(Body):
    path: str = Field(min_length=1, max_length=200, description="Where the value stands in the records, with dots, such as `driver.years` or `trips.0.town`.")
    value: Any = Field(default=None, description="The value it gets for this one try.")


class WhatIf(Body):
    model_config = ConfigDict(json_schema_extra=dict(example=dict(questions="practice", number=0, changes=[dict(path="driver.years", value=1)])))

    questions: str = Field(description="The id of a question set that has records behind it. A final test is refused.")
    number: int = Field(default=0, ge=0, description="Which question, counted from 0.")
    changes: list[Fact] = Field(default_factory=list, max_length=12, description="The facts to change. Only a value that is already there can be changed.")


@router.post("/experiments/{key}/capabilities/{ident}/what-if", summary="Ask what would change the decision")
def what_if(key: str, ident: Ident, body: WhatIf):
    """Lets the rules decide one question twice: with the records as they are, and with some facts changed.

    Needs a capability in which rules decide. Nothing is saved. `before` and `after` are the two decisions, and `changed`
    says whether they differ.
    """
    return trials.what_if(key, ident, body.questions, body.number, [c.model_dump() for c in body.changes])


# --- Graphs: open, write, and make from records


Graph = Annotated[str, Path(description="The id of a graph file of this experiment.")]


@router.get("/experiments/{key}/graphs/{rid}/edit", summary="Open a graph to change it")
def open_graph(key: str, rid: Graph, case: Annotated[str, Query(description="Which question, when the file holds a graph for each. Empty opens the first.")] = ""):
    """Its `nodes` and `edges` as they are stored, the questions in `cases`, and what the ontologies of this experiment allow."""
    return graph.open_one(key, rid, case)


class Drawn(Body):
    model_config = ConfigDict(json_schema_extra=dict(example=dict(
        name="Towns", nodes=[dict(id="anna", label="Anna", kind="Driver"), dict(id="ly", label="Lyon", kind="Town")],
        edges=[dict(source="anna", relation="DROVE_TO", target="ly")])))  # fmt: skip

    nodes: list[dict[str, Any]] = Field(max_length=20000, description="The things. Each needs `id`, `label` and `kind`, and may hold more.")
    edges: list[dict[str, Any]] = Field(max_length=60000, description="The links. Each needs `source`, `relation` and `target`. The two ends are ids of things.")
    id: str = Field(default="", description="The file to change. Empty makes a new one.")
    case: str = Field(default="", description="Which question, when the file holds a graph for each.")
    name: str = Field(default="", max_length=120, description="The name of a new graph.")
    ontology: str = Field(default="", description="The id of an ontology file. The graph is refused when it does not fit.")


@router.put("/experiments/{key}/graphs", summary="Save a graph")
def save_graph(key: str, body: Drawn):
    """Writes a new graph, or the changed form of one. The whole graph is sent. The old file goes to the trash folder.

    A graph with a fault is refused, and every fault is named. Gives back the experiment, and the id of the file as `saved`.
    """
    rid = graph.save(key, body.nodes, body.edges, body.id, body.case, body.name, body.ontology)
    return dict(view(key), saved=rid)


@router.get("/experiments/{key}/files/{rid}/graph-map", summary="Propose how records become graphs")
def graph_map(key: str, rid: Annotated[str, Path(description="The id of a question set that has records behind it.")]):
    """A first map, worked out from the records: a value that names a row elsewhere becomes a link. Read it and correct it.

    `things` and `links` can be sent to *Make a graph for every question*. `fields` lists what each part of a record holds.
    """
    return graph.proposal(key, rid)


class Thing(Body):
    place: str = Field(description="The part of a record that holds these things.")
    kind: str = Field(min_length=1, max_length=80, description="What they are called in the graph, such as `Town`.")
    id: str = Field(description="The field that names each one. Two rows with the same value are one thing.")
    label: str = Field(description="The field that is shown.")


class Link(Body):
    source: str = Field(description="The kind of thing the link starts at.")
    relation: str = Field(min_length=1, max_length=80, description="The name of the link.")
    target: str = Field(description="The kind of thing it goes to.")
    left: str = Field(default="", description="A field of the first thing. The link is made where it equals `right`. Empty links all of them.")
    right: str = Field(default="", description="The field of the second thing. Empty means the same field as `left`.")


class Generate(Body):
    model_config = ConfigDict(json_schema_extra=dict(example=dict(
        questions=["practice"], things=[dict(place="trips", kind="Trip", id="ref", label="ref"), dict(place="towns", kind="Town", id="ref", label="name")],
        links=[dict(source="Trip", relation="WENT_TO", target="Town", left="town", right="ref")], preview=True)))  # fmt: skip

    questions: list[str] = Field(min_length=1, max_length=20, description="The ids of question sets that have records behind them.")
    things: list[Thing] = Field(min_length=1, max_length=30, description="Which parts of a record become things.")
    links: list[Link] = Field(default_factory=list, max_length=60, description="Which things are linked.")
    name: str = Field(default="", max_length=120, description="The name of the new file.")
    ontology: str = Field(default="", description="The id of an ontology file. A graph that does not fit is refused.")
    preview: bool = Field(default=False, description="true gives back the graph of the first question and saves nothing.")


@router.post("/experiments/{key}/graphs/generate", summary="Make a graph for every question")
def generate(key: str, body: Generate):
    """Builds one graph for each question from the records behind it, and keeps them in one new file.

    Gives back the experiment, the id of the file as `saved`, and how many graphs it holds as `graphs_made`.
    """
    made = graph.generate(key, body.questions, [t.model_dump() for t in body.things], [x.model_dump() for x in body.links],
                          body.name, body.ontology, body.preview)  # fmt: skip
    return made if body.preview else dict(view(key), saved=made["id"], graphs_made=made["graphs"])


# --- Drafts by the connected assistant. Nothing is saved.


class Draft(Body):
    what: Literal["capability", "graph", "file"] = Field(description="What to draft.")
    words: str = Field(min_length=3, max_length=40_000, description="What you want, or the text a graph is drawn from.")
    attached: list[str] = Field(default_factory=list, max_length=12, description="The ids of documents of this experiment that the assistant reads.")
    kind: str = Field(default="", description="Only for a file: the kind of file, such as `rules` or `ontology`.")
    ontology: str = Field(default="", description="Only for a graph: the id of an ontology file. Only its kinds and links are used.")


@router.post("/experiments/{key}/draft", summary="Ask the assistant for a draft")
def draft(key: str, body: Draft):
    """Sends your words to the assistant that is connected in the settings, which can cost money. Nothing is saved.

    A draft is not checked knowledge. Read it, correct it, and then save it with the address for that kind of thing.
    """
    if body.what == "capability":
        return drafts.capability(key, body.words, body.attached)
    if body.what == "graph":
        return drafts.graph(key, body.words, body.attached, body.ontology)
    return drafts.file(key, body.kind, body.words, body.attached)
