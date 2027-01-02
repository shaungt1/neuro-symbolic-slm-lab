"""Experiments: their definition, files, documents, graphs and capabilities."""

import uuid
from typing import Annotated, Any, Literal

from fastapi import APIRouter, Path, Query, Request
from fastapi.responses import FileResponse, PlainTextResponse, Response
from pydantic import BaseModel, ConfigDict, Field
from starlette.concurrency import run_in_threadpool

from .. import (
    apiguide,
    backup,
    benchmark,
    capabilities,
    catalogue,
    describe,
    designs,
    explore,
    graph,
    history,
    importing,
    index,
    library,
    notes,
    paths,
    pipelines,
    quality,
    reports,
    resources,
    reuse,
    runs,
    scripts,
    stages,
    store,
    techniques,
    trials,
    workspace,
)
from ..models import registry
from ..usecases import classes as plugin_names
from ..usecases import task_for

router = APIRouter(prefix="/api")
BLOCK = 8 << 20  # How much of an upload is gathered before it is written, so a 4 GB zip is not 65,000 hops.


class Body(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


def summary(e, counts):
    n = counts.get(e.id, {})
    return dict(id=e.id, name=e.name, goal=e.goal, status=e.status, question=e.question, description=e.description, created=e.created,
                updated=e.updated, models=len(e.models), uses=e.models, files=len(e.resources), capabilities=len(e.capabilities),
                chats=n.get("run", 0), tests=n.get("test", 0))  # fmt: skip


@router.get("/kinds")
def kinds(experiment: str = ""):
    """Everything the forms are built from.

    With an experiment, the capability list is that experiment's: the shared kinds it allows, plus
    the kinds kept in its own extensions folder. Without one, the whole shared set.
    """
    return dict(
        goals=[dict(id=k, name=n, text=t) for k, (n, t) in store.GOALS.items()],
        resources=[dict(id=k, name=v["name"], what=v["what"], shape=v["shape"], extensions=v["extensions"],
                        fields=v["fields"], rules=v["rules"], split=v["split"], example=resources.example_text(k))
                   for k, v in resources.KINDS.items()],
        splits=resources.SPLITS, capabilities=capabilities.listing(experiment or None),
        places=[dict(id=k, name=n, text=t) for k, (n, t) in capabilities.PLACES.items()],
        scoring=workspace.SCORING,
    )  # fmt: skip


@router.get("/experiments", summary="Every experiment in this lab")
def listing():
    """One row for each, with its name, what it is for, how far it has got, and what it holds."""
    counts = index.counts()
    return [summary(e, counts) for e in store.listing()]


class New(Body):
    name: str = Field(min_length=1, max_length=120, description="What to call it. The only thing needed to begin.")
    goal: str = Field(default="open", description="What kind of experiment it is: `measure`, `compare`, `capability`, `optimize`, `train`, or `open` for undecided. `GET /api/kinds` gives what each means.")
    description: str = Field(default="", description="What this experiment is, in a sentence or two.")
    question: str = Field(default="", description="What it wants to find out, written as a question.")
    expectation: str = Field(default="", description="What you expect to happen, written before anything is measured.")
    models: list[str] = Field(default=[], description="The ids of the untouched models it starts from. They are never changed.")
    optimizations: list[str] = Field(default=[], description="The ids of the ways of making a model smaller or faster it means to try.")
    capabilities: list[str] = Field(default=[], description="The ids of ready capabilities to add. Its own are defined afterwards.")
    task: dict[str, Any] = Field(default={}, description="How every question is asked and how every answer is marked.")
    success: dict[str, Any] = Field(default={}, description="What counts as success: `metric`, `floor`, `target`, `max_loss`.")
    wanted: list[dict[str, Any]] = Field(default=[], description="Things it needs that the lab does not offer yet, each with `kind`, `name` and `note`.")
    local_only: bool = Field(default=False, description="True keeps everything in this experiment on this computer.")

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, json_schema_extra=dict(
        example=dict(name="Small model with a rule engine", goal="optimize",
                     question="Can a 4B model with rules match a 12B model on its own?",
                     expectation="It matches on decisions and loses on free text.", local_only=True)))


# Changing part of a thing: every field it has, none of them required, each described where it is
# stored. Built from the stored shape rather than written out again, so the reference and the check
# cannot drift away from what the lab will actually accept. The fields left out are the ones that
# are not a person's to set, or that have an address of their own because they are added one at a
# time: a file, a note, an attempt.
PartOfAnExperiment = apiguide.partial(
    "PartOfAnExperiment", store.Experiment,
    leave=tuple(f for f in store.Experiment.model_fields if f not in store.EDITABLE))
PartOfAStage = apiguide.partial(
    "PartOfAStage", store.Stage, leave=("id", "makes", "jobs", "done"))


@router.post("/experiments", summary="Make an experiment")
def create(body: New):
    """Makes the folder, writes its definition, and returns everything its page shows.

    Only `name` is needed; everything else can be filled in afterwards through `PATCH`.
    """
    return view(workspace.create(**body.model_dump()).id)


@router.get("/experiments/{key}", summary="One experiment, and everything its page shows")
def view(key: str):
    """The definition itself is under `experiment`. The rest is what the lab worked out about it:
    the models it can reach, the capabilities offered to it, what is missing, and what it made."""
    e, models = store.load(key), registry()
    n = index.counts().get(key, {})
    try:
        task = task_for(key)
        offered, problems = techniques.listing(task.techniques()), task.problems
        scopes, sets = task.scopes(), pipelines.sets_of(e)
        graphs = graph.datasets(key)
    except (ValueError, OSError) as error:  # A damaged file must not make the experiment unreachable.
        offered, problems, scopes, sets, graphs = [], {"experiment": [str(error)]}, [], [], []
    own, _, broken = capabilities.owned(key)
    mine, shared_plugins = plugin_names(key)
    return dict(
        experiment=e.model_dump(), folder=str(store.folder(key)), steps=workspace.readiness(e, models),
        techniques=offered, problems=problems, scopes=scopes, sets=sets, graphs=graphs,
        offers=capabilities.listing(e), own=sorted(own), own_problems=broken,
        # The names this experiment groups its files under, each with how many it holds. The list
        # is read from the files themselves, so naming a new one needs nothing set up first.
        collections=[dict(name=c, files=sum(1 for r in e.resources if r.collection == c))
                     for c in sorted({r.collection for r in e.resources if r.collection})],
        shared=[dict(id=k["id"], name=k["name"], place=k["place"]) for k in capabilities.listing()],
        plugins=dict(own=mine, shared=shared_plugins), lab_problems=list(capabilities.SHARED_PROBLEMS),
        made=[m["id"] for m in models if m["experiment"] == key],
        adapters=[a for m in models for a in m["adapters"]
                  if (store.folder(key) / "adapters" / a).is_dir()],
        controls=[dict(id=c, name=n) for c, n in benchmark.controls(e).items()],
        counts=dict(chats=n.get("run", 0), tests=n.get("test", 0), studies=n.get("study", 0)),
        plan_changed=store.plan_changed(e),
    )  # fmt: skip


@router.patch("/experiments/{key}", summary="Change what an experiment is")
def change(key: str, body: PartOfAnExperiment):
    """Send only the parts you are changing; everything left out stays as it is. A field that is
    not in the table below is refused by name, so a spelling mistake is never lost in silence.

    Files, notes and attempts are not here: each is added one at a time through its own address.
    """
    # Typed, so that every field this accepts is in the reference above with what it means. Only
    # what was actually sent is passed on: a field left out must stay as it is, not become empty.
    body = body.model_dump(exclude_unset=True)
    if "capabilities" in body:
        current = store.load(key)
        for raw in body["capabilities"]:
            workspace.checked(current, store.Capability.model_validate(raw))
        if len({c["id"] for c in body["capabilities"]}) < len(body["capabilities"]):
            raise ValueError("Two capabilities have the same id")
    if "models" in body and (gone := set(body["models"]) - {m["id"] for m in registry()} - set(store.load(key).models)):
        raise ValueError(f"Unknown model: {', '.join(sorted(gone))}")
    if body.get("plugin"):  # Only a plug-in this experiment actually has. Empty means the lab's own task.
        mine, shared_plugins = plugin_names(key)
        if body["plugin"] not in mine + shared_plugins:
            raise ValueError(
                f"This experiment has no plug-in called {body['plugin']}. Put it in "
                f"{store.folder(key).name}/plugins/{body['plugin']}.py first"
            )
    if "allowed" in body and (gone := set(body["allowed"]) - set(capabilities.KINDS)):
        raise ValueError(f"Not a shared kind of capability: {', '.join(sorted(gone))}")
    store.update(key, {**body, "plugin": body["plugin"] or None} if "plugin" in body else body)
    return view(key)


class Adopt(Body):
    kind: str = Field(default="", description="The id of a kind from the framework, for a new one with its default settings.")
    name: str = Field(default="", max_length=120, description="What a person calls it. Empty takes the name of its kind.")
    source: str = Field(default="", description="For a copy: the id of the experiment it comes from.")
    capability: str = Field(default="", description="For a copy: its id there.")


@router.post("/experiments/{key}/capabilities", summary="Add one with default settings, or copy one")
def add_capability(key: str, body: Adopt):
    """A new one from the list, or a copy from another experiment. To fill in everything at once, use *Add a capability*.

    Gives back the experiment.
    """
    if body.source:
        workspace.borrow(key, body.source, body.capability)
    else:
        workspace.extend(key, body.kind, body.name)
    return view(key)


# --- Capabilities this experiment defines for itself


Method = Annotated[str, Path(description="The id of a design of this experiment.")]


@router.get("/shapes", summary="Read what a design is made of")
def shapes():
    """What an engineer picks from when defining a capability: the shape, the family, the place.

    `runs` says whether the lab can run a shape without any code.
    """
    return dict(
        shapes=[dict(id=s, text=t, runs=s in designs.RUNS_ITSELF, stage=designs.STAGE_OF[s],
                     place=designs.PLACE_OF[s]) for s, t in designs.SHAPES.items()],
        families=[dict(id=i, name=n) for i, n in catalogue.FAMILIES.items()],
        places=[dict(id=i, name=n) for i, n in catalogue.PLACES.items()],
        properties=list(designs.PROPERTY_KINDS), stages=list(designs.STAGES),
        files=[dict(id=i, name=v["name"]) for i, v in resources.KINDS.items()],
    )  # fmt: skip


class Start(Body):
    """Where a new design comes from: a described method, or a bare shape."""

    model_config = ConfigDict(json_schema_extra=dict(example=dict(shape="context-provider", name="House style")))

    source: str = Field(default="", max_length=120, description="The id of a described method, from `GET /api/catalogue`. It fills in the design.")
    shape: str = Field(default="", max_length=40, description="Instead of a source: the shape of an empty design.")
    name: str = Field(default="", max_length=120, description="The name of an empty design.")


@router.post("/experiments/{key}/designs", summary="Start a design")
def start_design(key: str, body: Start):
    """Begin a capability of this experiment's own, pre-filled or empty. Nothing else can see it.

    The new design is the last one under `experiment.designs` in the answer. Add a capability with its id as `kind` to use it.
    """
    e = store.load(key)
    taken = {d.id for d in e.designs} | set(capabilities.KINDS)
    if body.source:
        try:
            design = designs.from_catalogue(body.source, taken)
        except KeyError:
            raise ValueError(f"No described method with the id {body.source}") from None
    elif body.shape:
        design = designs.blank(body.shape, body.name)
    else:
        raise ValueError("Choose a described method to start from, or a shape to define your own")
    while design.id in taken:
        design.id = (design.id + "_2")[:40]
    if wrong := design.check():
        raise ValueError(". ".join(wrong))
    store.update(key, dict(designs=[d.model_dump() for d in e.designs] + [design.model_dump()]))
    return view(key)


Redesign = apiguide.partial("Redesign", designs.Design, leave=("id", "shared"))


@router.patch("/experiments/{key}/designs/{ident}", summary="Change a design")
def change_design(key: str, ident: Method, body: Redesign):
    """Edit one. Send only what changes. Its id never changes, because capabilities already added point at it by id.

    Gives back the experiment.
    """
    e = store.load(key)
    found = next((d for d in e.designs if d.id == ident), None)
    if not found:
        raise ValueError(f"{key} has no capability of its own called {ident}")
    design = designs.Design.model_validate(found.model_dump() | body.model_dump(exclude_unset=True))
    if wrong := design.check():
        raise ValueError(". ".join(wrong))
    rows = [design if d.id == ident else d for d in e.designs]
    store.update(key, dict(designs=[d.model_dump() for d in rows]))
    return view(key)


@router.delete("/experiments/{key}/designs/{ident}", summary="Remove a design")
def drop_design(key: str, ident: Method):
    """Refused while a capability uses it. A program already written for it stays. Gives back the experiment."""
    e = store.load(key)
    if used := [c.name for c in e.capabilities if c.kind == ident]:
        raise ValueError(f"Remove {', '.join(used)} from this experiment first")
    rows = [d for d in e.designs if d.id != ident]
    if len(rows) == len(e.designs):
        raise ValueError(f"{key} has no capability of its own called {ident}")
    store.update(key, dict(designs=[d.model_dump() for d in rows]))
    return view(key)


@router.post("/experiments/{key}/designs/{ident}/starter", summary="Write the program to fill in")
def write_starter(key: str, ident: Method):
    """Write the Python file for a shape the lab cannot run on its own, ready to be filled in.

    A file that is already there is never written over. `wrote` is where it is, and `view` is the experiment.
    """
    e = store.load(key)
    design = next((d for d in e.designs if d.id == ident), None)
    if not design:
        raise ValueError(f"{key} has no capability of its own called {ident}")
    if design.runs_itself():
        raise ValueError(f"{design.name} needs no code. The lab runs it from the design itself")
    folder = store.folder(key) / "extensions"
    folder.mkdir(exist_ok=True)
    file = folder / f"{ident}.py"
    if file.exists():
        raise ValueError(f"{file.name} is already there. Open it and fill it in")
    file.write_text(designs.starter(design, key), encoding="utf-8")
    return dict(wrote=f"{store.folder(key).name}/extensions/{file.name}", view=view(key))


# --- Files


@router.post("/experiments/{key}/uploads")
async def upload(key: str, request: Request, name: str, token: str = ""):
    """The raw bytes of one file or zip. It waits for review and joins nothing yet."""
    data, size = [], 0
    async for part in request.stream():
        size += len(part)
        if size > resources.LIMIT * 2:
            raise ValueError("This file is too large for an upload. Copy it into the experiment folder instead")
        data.append(part)
    return await run_in_threadpool(workspace.receive, key, token, name, b"".join(data))


class Choice(Body):
    id: str
    kind: str
    split: Literal["development", "test", "demo", "calibration"] | None = None
    title: str = ""
    about: list[str] = []


class Commit(Body):
    files: list[Choice] = Field(max_length=500)
    source: str = ""
    made_by: str = ""
    vouched: str = Field(default="", max_length=120)  # Who says that the answers are right.


@router.get("/uploads/{token}/{file}")
def check_again(token: str, file: str, kind: str):
    return workspace.recheck(token, file, kind)


@router.post("/experiments/{key}/uploads/{token}")
def add_files(key: str, token: str, body: Commit):
    done = workspace.commit(key, token, [c.model_dump() for c in body.files], body.source, body.made_by, body.vouched)
    return dict(done, view=view(key))


class Written(Body):
    model_config = ConfigDict(extra="forbid")
    name: str = Field(min_length=1, max_length=120)
    kind: str
    text: str = Field(max_length=4 * 2**20)
    split: Literal["development", "test", "demo", "calibration"] | None = None
    about: list[str] = []


@router.post("/experiments/{key}/files")
def write_file(key: str, body: Written):
    if "/" in body.name or "\\" in body.name:
        raise ValueError("The name cannot contain a slash")
    workspace.write_text(key, body.name, body.text, body.kind, body.split, body.about)
    return view(key)


@router.patch("/experiments/{key}/files/{rid}")
def change_file(key: str, rid: str, body: dict[str, Any]):
    workspace.change(key, rid, body)
    return view(key)


@router.get("/experiments/{key}/scripts")
def all_scripts(key: str):
    """Every script this experiment keeps, with the first sentence of what each is for."""
    return dict(scripts=scripts.listing(key), folder=str(scripts.home(key)))


@router.get("/experiments/{key}/scripts/{name}")
def read_script(key: str, name: str):
    return dict(name=name, text=scripts.read(key, name))


@router.put("/experiments/{key}/scripts/{name}")
def write_script(key: str, name: str, body: dict[str, Any]):
    scripts.write(key, name, body.get("text") or "")
    return dict(scripts=scripts.listing(key))


@router.delete("/experiments/{key}/scripts/{name}")
def remove_script(key: str, name: str):
    return dict(scripts=scripts.remove(key, name))


@router.post("/experiments/{key}/scripts/{name}/run")
def run_script(key: str, name: str, body: dict[str, Any] | None = None):
    """Run one of this experiment's own scripts and say exactly what happened.

    The lab reads the experiment's files again afterwards, because most of these write one.
    """
    body = body or {}
    found = scripts.run(key, name, tuple(body.get("args") or ()), int(body.get("seconds") or scripts.LIMIT))
    return dict(found, view=view(key))


@router.post("/experiments/{key}/reseal")
def reseal_files(key: str, only: list[str] | None = None):
    """Read this experiment's files again after one of its own scripts rewrote them.

    Each file is checked exactly as an upload is checked. A file that no longer fits its kind is
    refused with the reason and the experiment keeps the record it had.
    """
    return dict(view(key), resealed=workspace.reseal(key, tuple(only or ())))


@router.delete("/experiments/{key}/files/{rid}")
def remove_file(key: str, rid: str):
    workspace.remove(key, rid)
    return view(key)


@router.get("/experiments/{key}/files/{rid}")
def read_file(key: str, rid: str):
    """Text comes back as data, so a stored HTML page can never run in the lab's own address."""
    found = workspace.read(key, rid)
    return dict(type=found["type"], format=found.get("format"), text=found.get("text"), cut=found.get("cut", False))


@router.get("/experiments/{key}/files/{rid}/raw")
def raw_file(key: str, rid: str, download: bool = False):
    found = workspace.read(key, rid)
    e = store.load(key)
    path = store.locate(e, e.resource(rid))
    safe = found["type"] if found["type"] in workspace.SEEN.values() else "application/octet-stream"
    inline = not download and safe != "application/octet-stream"
    return FileResponse(path, media_type=safe, filename=path.name, headers={"X-Content-Type-Options": "nosniff"},
                        content_disposition_type="inline" if inline else "attachment")  # fmt: skip


@router.get("/experiments/{key}/files/{rid}/thumbnail")
def thumbnail(key: str, rid: str):
    return FileResponse(workspace.thumbnail(key, rid), media_type="image/png")


# --- Tables with other column names, and public test sets


class Source(Body):
    """Either a waiting upload (token, file) or a public set (repo, config, split)."""

    token: str = ""
    file: str = ""
    repo: str = Field(default="", max_length=200)
    config: str = ""
    split: str = ""


class Recipe(Body):
    source: Source
    recipe: library.Recipe


class Bring(Recipe):
    take: int = Field(default=100, ge=1, le=1000)
    title: str = Field(default="", max_length=120)
    split: Literal["development", "test", "demo", "calibration"] = "development"


@router.post("/imports/look")
def look_at_table(body: Source):
    return importing.look(body.model_dump())


@router.post("/imports/try")
def try_recipe(body: Recipe):
    return importing.attempt(body.source.model_dump(), body.recipe.model_dump())


@router.post("/experiments/{key}/imports")
def bring_table(key: str, body: Bring):
    return importing.bring(key, body.source.model_dump(), body.recipe.model_dump(), body.take, body.title, body.split)


# --- Data quality and review


@router.get("/experiments/{key}/quality")
def check_quality(key: str):
    return quality.report(key)


@router.get("/experiments/{key}/explore")
def explore_data(key: str):
    """Numbers about every file: how many, how long, which answers and topics."""
    return explore.look(key)


@router.get("/experiments/{key}/lengths")
def token_lengths(key: str, model: str):
    task, held = quality.load_rows(store.load(key))
    return quality.lengths(model, task, held)


@router.get("/experiments/{key}/files/{rid}/sheet")
def review_sheet(key: str, rid: str):
    name = f"{key}-{rid}-review.csv"
    return Response(quality.sheet(key, rid), media_type="text/csv",
                    headers={"Content-Disposition": f'attachment; filename="{name}"'})  # fmt: skip


@router.post("/experiments/{key}/files/{rid}/sheet")
async def return_sheet(key: str, rid: str, request: Request):
    return await run_in_threadpool(quality.review, key, rid, await request.body())


class Build(Body):
    things: str = Field(description="The id of a table with the columns id, label and kind.")
    links: str = Field(description="The id of a table with the columns source, relation and target.")
    ontology: str | None = Field(default=None, description="The id of an ontology file. The graph is refused when it does not fit.")
    name: str = Field(min_length=1, max_length=80, description="The name of the new graph.")


@router.post("/experiments/{key}/graphs", summary="Build a graph from two tables")
def build_graph(key: str, body: Build):
    """Joins a table of things and a table of links into one new graph file. Gives back the experiment."""
    quality.build_graph(key, body.things, body.links, body.name, body.ontology)
    return view(key)


# --- Graphs, hand-over and history


@router.get("/experiments/{key}/graphs/{name}", summary="Read a graph")
def one_graph(key: str, name: Annotated[str, Path(description="The id of a graph. `graphs` of the experiment lists them.")],
              case: Annotated[str, Query(description="Which question, when there is a graph for each. Empty opens the first.")] = ""):  # fmt: skip
    """Its `nodes` and `edges`, ready to be drawn."""
    return graph.query(key, name, case)


@router.post("/experiments/restore")
async def restore(request: Request):
    """The bytes of a zip from Export. They go to a file first, because old experiments can be large."""
    file = paths.STATE / "uploads" / f"{uuid.uuid4().hex}.zip"
    file.parent.mkdir(parents=True, exist_ok=True)
    try:
        # A zip may be four gigabytes. Writing it from the event loop would stop every other
        # request for as long as it took, so the writing happens on a thread. The parts are
        # gathered into blocks first, because one hop per part would be tens of thousands of them.
        held, waiting, size = [], 0, 0
        with file.open("wb") as out:
            async for part in request.stream():
                size += len(part)
                if size > backup.BYTES:
                    raise ValueError("The zip is too large for one experiment")
                held.append(part)
                waiting += len(part)
                if waiting >= BLOCK:
                    await run_in_threadpool(out.write, b"".join(held))
                    held, waiting = [], 0
            if held:
                await run_in_threadpool(out.write, b"".join(held))
        return await run_in_threadpool(backup.restore, file)
    finally:
        file.unlink(missing_ok=True)


@router.get("/experiments/{key}/brief", summary="The experiment as plain text, for a person or an agent to read")
def brief(key: str):
    """Everything that defines it in one page: what it is for, its models, its data, its
    capabilities, its stages and what is still missing. Written to be pasted into a conversation."""
    return PlainTextResponse(workspace.brief(key))


@router.get("/experiments/{key}/report")
def report(key: str, download: bool = False):
    """The write-up of this experiment, as Markdown, built only from what it holds."""
    text = reports.write(key)
    if not download:
        return dict(text=text, name=f"{key}-report.md")
    return Response(text, media_type="text/markdown; charset=utf-8",
                    headers={"Content-Disposition": f'attachment; filename="{key}-report.md"'})  # fmt: skip


@router.get("/experiments/{key}/export")
def export(key: str):
    body = workspace.export(key)
    name = store.folder(key).name + ".zip"
    return Response(body, media_type="application/zip", headers={"Content-Disposition": f'attachment; filename="{name}"'})


@router.get("/runs")
def chats(experiment: str | None = None):
    """Chats of one experiment, or the ones that belong to none."""
    if experiment:
        store.folder(experiment)
    return index.listing("run", experiment, limit=60)


@router.get("/studies")
def studies(experiment: str | None = None):
    if experiment:
        store.folder(experiment)
    return index.listing("study", experiment, limit=30)


@router.delete("/runs/{run}")
def remove_run(run: str, experiment: str | None = None):
    """Take one chat out of the history. It moves to a trash folder."""
    if not index.RUN.fullmatch(run):
        raise KeyError(run)
    path = runs.home(experiment) / f"{run}.json"
    if not path.exists():
        raise KeyError(run)
    bin = (store.folder(experiment) if experiment else runs.RUNS) / "trash"
    bin.mkdir(exist_ok=True)
    path.replace(bin / path.name)
    return dict(removed=run)


@router.get("/search")
def search(q: str):
    return index.search(q)


@router.post("/experiments/{key}/designs/{ident}/share", summary="Share a design")
def share_design(key: str, ident: Method):
    """Hand a capability this experiment defined to every experiment. **Only the owner does this. An agent never does.**"""
    e = store.load(key)
    design = next((d for d in e.designs if d.id == ident), None)
    if not design:
        raise ValueError(f"{key} has no capability of its own called {ident}")
    file = designs.hand_over(design, key)
    capabilities.load_templates()
    return dict(wrote=f"templates/{file.name}", view=view(key))


@router.delete("/shared/{ident}", summary="Take a shared design back")
def unshare_design(ident: Annotated[str, Path(description="The id of a shared design.")]):
    """Take a shared capability back out of the lab. Experiments that hold one keep working. **Only the owner does this. An agent never does.**"""
    designs.take_back(ident)
    capabilities.load_templates()
    return dict(took_back=ident)


@router.get("/shared", summary="List the shared designs")
def shared_designs():
    """Every capability an owner handed to the whole lab, and any template that would not load."""
    found, problems = designs.templates()
    return dict(designs=[d.model_dump() for d in found], problems=problems)


# --- Stages, the scorecard, the history, and what one file is


@router.get("/experiments/{key}/stages", summary="Every stage, with what it needs and what came of it")
def all_stages(key: str):
    """`stages` holds them in order, each with its six steps and whether each is filled in.
    `starts` are the kinds a new stage can begin from, and `scorecard` is what every stage measures."""
    return stages.board(key)


class NewStage(Body):
    start: str = Field(default="empty", description="What to start from. `GET /api/experiments/{key}/stages` lists the kinds under `starts`; `empty` decides nothing for you.")
    name: str = Field(default="", max_length=120, description="What to call it. Empty names it from its position, counted from one.")
    copy_of: str | None = Field(default=None, description="The id of a stage to copy, with its settings and without its results.")

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, json_schema_extra=dict(
        example=dict(start="empty", name="Stage 1")))


@router.post("/experiments/{key}/stages", summary="Add a stage")
def add_stage(key: str, body: NewStage):
    """Adds it at the end and returns the whole board, with `added` naming the new stage's id.
    A stage with no name is named from its position, counted from one and never from nought."""
    made = stages.add(key, body.start, body.name, body.copy_of)
    return dict(stages.board(key), added=made.id)


@router.patch("/experiments/{key}/stages/{ident}", summary="Change one stage")
def change_stage(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], body: PartOfAStage):
    """Send only the parts you are changing. Changing which model it works on, or what is applied
    to it, clears what the stage had already made, because that is no longer its result."""
    # exclude_unset, so that leaving a field out leaves it alone rather than setting it to nothing.
    stages.edit(key, ident, body.model_dump(exclude_unset=True))
    return stages.board(key)


@router.delete("/experiments/{key}/stages/{ident}", summary="Remove a stage")
def drop_stage(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")]):
    """Its settings and notes go. Models, adapters and tests it made stay in the experiment.
    A finished stage is refused until it is reopened."""
    stages.drop(key, ident)
    return stages.board(key)


class Move(Body):
    by: Literal[-1, 1] = Field(description="-1 moves the stage one place earlier, 1 one place later.")


@router.post("/experiments/{key}/stages/{ident}/move", summary="Move a stage earlier or later")
def move_stage(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], body: Move):
    """Stages run in the order they are listed in, so this is how that order is changed."""
    stages.move(key, ident, body.by)
    return stages.board(key)


@router.get("/experiments/{key}/stages/{ident}/plan/{action}")
def plan_stage(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], action: Annotated[str, Path(description="What to do: `make` builds the changed model, `practice` asks the practice questions, `final` opens the final test once.")]):
    """What would run, step by step, and what still stops it. Nothing is started."""
    return stages.plan(key, ident, action)


@router.post("/experiments/{key}/stages/{ident}/start/{action}", summary="Start the work of a stage")
def start_stage(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], action: Annotated[str, Path(description="What to do: `make` builds the changed model, `practice` asks the practice questions, `final` opens the final test once.")]):
    """Starts what `plan` described, and returns at once: the work goes on after the answer.
    Read `GET /api/experiments/{key}/stages` for how it is getting on. `final` can be opened once."""
    stages.start(key, ident, action)
    return stages.board(key)


class Finish(Body):
    result: str = Field(max_length=8000, description="What was learnt. What the numbers mean for what this stage set out to do.")
    failed: str = Field(default="", max_length=8000, description="What did not work, so that nobody tries it a second time.")


@router.post("/experiments/{key}/stages/{ident}/tried", summary="Write down something tried in a stage")
def add_attempt(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], body: dict[str, Any]):
    """Write down one thing tried in this stage, whether it worked or not."""
    stages.tried(key, ident, body.pop("what", ""), **body)
    return stages.board(key)


@router.patch("/experiments/{key}/stages/{ident}/tried/{attempt}", summary="Change what an attempt says")
def change_attempt(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], attempt: Annotated[str, Path(description="The id of the attempt, as the stage gives it.")], body: dict[str, Any]):
    """`what` was tried, `found` what came of it, and `outcome` is `open`, `kept` or `dropped`."""
    stages.retry(key, ident, attempt, body)
    return stages.board(key)


@router.delete("/experiments/{key}/stages/{ident}/tried/{attempt}", summary="Remove an attempt")
def drop_attempt(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], attempt: Annotated[str, Path(description="The id of the attempt, as the stage gives it.")]):
    """Only the person who wrote it decides this. An attempt that did not work is usually the most
    useful line in a stage, because it is what stops the same ground being covered twice."""
    stages.forget(key, ident, attempt)
    return stages.board(key)


@router.post("/experiments/{key}/stages/{ident}/finish", summary="Finish a stage")
def finish_stage(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")], body: Finish):
    """Locks its settings and keeps a fingerprint of the data and models it used, so its result can
    always be traced back to exactly what produced it."""
    stages.finish(key, ident, body.result, body.failed)
    return stages.board(key)


@router.post("/experiments/{key}/stages/{ident}/reopen", summary="Reopen a finished stage")
def reopen_stage(key: str, ident: Annotated[str, Path(description="The id of the stage, as the board gives it.")]):
    """Unlocks its settings. What it already measured stays, and the report says it was reopened."""
    stages.reopen(key, ident)
    return stages.board(key)


@router.get("/experiments/{key}/measures")
def measures_of(key: str):
    """Every finished test of this experiment against every line of its scorecard, oldest first."""
    return stages.tracked(key)


@router.get("/experiments/{key}/scorecard")
def scorecard_choices(key: str):
    """What can be measured here, and a proposal that fits the answers of this experiment."""
    return dict(choices=stages.choices(key), proposal=stages.suggest(key))


@router.get("/experiments/{key}/trial/{rid}", summary="See what the capabilities add to a question")
def try_capabilities(key: str, rid: Annotated[str, Path(description="The id of a question set. A final test is refused.")],
                     number: Annotated[int, Query(description="Which question to show, counted from 0.")] = 0):  # fmt: skip
    """Runs the code of every capability over the whole set, and shows one question with and without them.

    `alone` and `sent` are the two versions of that question. In `capabilities`, `verdict` says in words whether each one works,
    and `alone` counts how often its code is right by itself, where that can be told. A capability that cannot run is under `idle`.
    """
    return trials.trial(key, rid, number)


class Writing(Body):
    text: str = Field(min_length=1, max_length=20000, description="What the note says. Headings, lists and tables work.")
    by: str = Field(default="", max_length=120, description="Who wrote it. Empty means the owner.")
    about: list[str] = Field(default_factory=list, max_length=20,
                             description='What it concerns: "stage:two", "capability:rules", "measures", "objective". Empty means the experiment as a whole.')  # fmt: skip
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, json_schema_extra=dict(
        example=dict(text="The graph lifts recall but costs 400 ms a question.", by="Owner", about=["stage:two"])))


class Rewriting(Body):
    text: str | None = Field(default=None, min_length=1, max_length=20000, description="What it says, replaced.")
    by: str | None = Field(default=None, max_length=120, description="Who wrote it, replaced.")
    about: list[str] | None = Field(default=None, max_length=20, description="What it concerns, replaced entirely.")


class StartedFrom(Body):
    name: str = Field(min_length=1, max_length=120, description="What to call the new experiment.")
    source: str = Field(description="The id of the experiment whose design to copy.")
    parts: list[str] = Field(min_length=1, description="What to bring over. `GET /api/reuse` lists them under `parts`.")
    local_only: bool | None = Field(default=None, description="True keeps everything in the new experiment on this computer.")

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, json_schema_extra=dict(
        example=dict(name="The same question on a smaller model", source="EXP-001",
                     parts=["objective", "success", "scorecard", "constraints", "task", "stages"])))


class Brought(Body):
    source: str = Field(description="The id of the experiment whose design to copy from.")
    parts: list[str] = Field(min_length=1, description="What to bring over. `GET /api/reuse` lists them under `parts`.")

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True, json_schema_extra=dict(
        example=dict(source="EXP-001", parts=["scorecard", "constraints"])))


@router.get("/reuse", summary="What can be set up again from another experiment")
def can_reuse():
    """`parts` is everything that travels, each with what it is and what it brings. `experiments`
    lists every experiment that holds any of them, and which ones it holds."""
    return reuse.offers()


@router.post("/experiments/from", summary="Make an experiment set up like another one")
def start_from(body: StartedFrom):
    """The design travels: what it measures, what it works inside, what it gives up, how answers
    are marked, and the shape of its stages. Nothing measured travels, and nothing belonging to the
    other experiment travels: no model, no file, no result, no note. Everything copied is then
    ordinary content of the new experiment and can be renamed, changed or removed."""
    made = reuse.start(body.name, body.source, body.parts, local_only=body.local_only)
    return view(made.id)


@router.post("/experiments/{key}/from", summary="Bring part of another experiment's design into this one")
def bring_into(key: str, body: Brought):
    """Lists are added to, never replaced, because whoever does this has usually written something
    already. A line that ends up there twice is theirs to remove."""
    reuse.bring(key, body.source, body.parts)
    return view(key)


@router.get("/experiments/{key}/notes", summary="The running record of an experiment")
def notes_of(key: str):
    """Every note, newest first, under `entries`. `before` holds the single block of text an
    experiment kept before notes became a record, which is read-only."""
    return notes.listing(key)


@router.post("/experiments/{key}/notes", summary="Write a note")
def write_note(key: str, body: Writing):
    """Adds one entry and touches nothing already written. Returns the entry, with its id and time."""
    return notes.write(key, body.text, body.by, body.about)


@router.patch("/experiments/{key}/notes/{ident}", summary="Change one note")
def change_note(key: str, ident: Annotated[str, Path(description="The id of the note, as the record gives it.")],
                body: Rewriting):  # fmt: skip
    """Changes what one note says, who wrote it, or what it is about. Its time does not move."""
    return notes.change(key, ident, **body.model_dump(exclude_unset=True))


@router.delete("/experiments/{key}/notes/{ident}", summary="Remove one note")
def drop_note(key: str, ident: Annotated[str, Path(description="The id of the note, as the record gives it.")]):
    """Removes one entry. The rest are untouched."""
    return notes.forget(key, ident)


@router.get("/experiments/{key}/history")
def past(key: str):
    return history.events(key)


@router.get("/experiments/{key}/files/{rid}/about")
def about_file(key: str, rid: str):
    return describe.about(key, rid)
