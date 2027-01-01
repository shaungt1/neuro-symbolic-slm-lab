"""Models: what is here, what is inside them, downloads and the graph viewer."""

import json
import re

from fastapi import APIRouter
from fastapi.responses import JSONResponse, PlainTextResponse
from pydantic import BaseModel, ConfigDict, Field

from .. import (
    experts,
    folders,
    formats,
    hub,
    insides,
    optimizations,
    passport,
    runs,
    scope,
    store,
    viewer,
    workbench,
)
from ..formats import work
from ..models import NAME, lineage, locate, notes, notes_file, registry

router = APIRouter(prefix="/api")


@router.get("/models")
def models():
    return dict(models=registry(), loaded=runs.engine.loaded, busy=runs.lock.locked())


def known(model):
    found = next((m for m in registry() if m["id"] == model), None)
    if not found:
        raise KeyError(model)
    return found, locate(model)


@router.get("/models/{model}/card")
def card(model: str):
    known(model)
    return PlainTextResponse(passport.card(model), media_type="text/markdown",
                             headers={"Content-Disposition": f'attachment; filename="{model}-card.md"'})  # fmt: skip


@router.get("/models/{model}/parts")
def parts(model: str):
    known(model)
    return JSONResponse(passport.parts(model), headers={"Content-Disposition": f'attachment; filename="{model}.cdx.json"'})


@router.get("/formats")
def every_format(model: str | None = None):
    """Every format, what is possible on this computer, and what is known about this kind of model."""
    return dict(targets=[dict(id=t, name=name, formats=ids) for t, name, ids in formats.TARGETS],
                formats=formats.listing(known(model)[1] if model else None))  # fmt: skip


@router.get("/models/{model}/experts")
def use_of_experts(model: str):
    """How often each expert was chosen at the last measurement."""
    known(model)
    return experts.seen(model)


@router.get("/models/{model}/checks")
def checks(model: str):
    """What was measured after compressing. `report` is the same as text."""
    known(model)
    found = work.record(model)
    return dict(found=found, report=work.report(model) if found else "", command=f"./start.sh compress verify --model {model}")


class Seen(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    ok: bool | None = None
    note: str = Field(default="", max_length=400)


@router.put("/models/{model}/checks/{row}")
def look(model: str, row: str, body: Seen):
    known(model)
    return work.seen(model, row, body.ok, body.note)


@router.post("/models/{model}/checks/ask")
def ask_about_checks(model: str):
    known(model)
    return work.second_opinion(model)


@router.get("/models/{model}/layers")
def model_layers(model: str):
    item, folder = known(model)
    ledger = folder / "pruning.json"
    return dict(**workbench.look(model), lineage=lineage(model), can=item["can"],
                pruning=json.loads(ledger.read_bytes()) if ledger.exists() else None)  # fmt: skip


@router.get("/models/{model}/layers/{index}")
def layer_numbers(model: str, index: int):
    """Facts about the numbers inside one layer. Reads that layer from disk."""
    known(model)
    return workbench.statistics(model, index)


@router.get("/models/{model}/layers/{index}/units")
def layer_units(model: str, index: int):
    """The channels and heads inside one layer, and how strong each one is."""
    known(model)
    return insides.units(model, index)


@router.get("/models/{model}/cut")
def cut_preview(model: str, fraction: float):
    """What pruning this share of the channels would remove. Nothing is made."""
    known(model)
    return insides.cut(model, fraction)


@router.get("/models/{model}/difference")
def difference(model: str, adapter: str | None = None):
    """This model beside the one it was made from, layer by layer. Reads file headers only."""
    known(model)
    return insides.difference(model, adapter)


@router.get("/models/{model}/difference/{index}")
def layer_difference(model: str, index: int, adapter: str | None = None):
    """How far the numbers of one layer moved. A page asks for one layer after another."""
    known(model)
    return insides.moved(model, index, adapter)


class Design(BaseModel):
    model_config = ConfigDict(extra="forbid")
    design: str = Field(default="", max_length=4000)
    off: list[str] = Field(default_factory=list, max_length=600)
    tokens: int = Field(default=8192, ge=1, le=2_000_000)


@router.post("/models/{model}/design")
def design(model: str, body: Design):
    """What a changed model would be like. Nothing is made and nothing is loaded."""
    known(model)
    return workbench.estimate(model, body.design, body.off, body.tokens)


@router.get("/models/{model}/donors")
def layer_donors(model: str, experiment: str | None = None):
    """Models whose layers fit into this one, and that this experiment may use."""
    known(model)
    return [d for d in workbench.donors(model) if not scope.foreign(experiment, d["id"])]


@router.get("/models/{model}/scans")
def layer_scans(model: str):
    """The newest measurement of every part of this model."""
    known(model)
    return workbench.scans(model)


@router.get("/models/{model}/optimizations")
def model_optimizations(model: str):
    return optimizations.coverage(known(model)[0])


@router.get("/models/{model}/documents")
def model_documents(model: str):
    """Documents that any experiment says are about this model."""
    known(model)
    return [dict(r.model_dump(), experiment=e.id) for e in store.listing() for r in e.resources
            if r.about_model(model)]  # fmt: skip


class Notes(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    tags: list[str] = Field(default_factory=list, max_length=12)
    note: str = Field(default="", max_length=2000)
    title: str | None = Field(default=None, max_length=80)  # None leaves the name as it is.


@router.put("/models/{model}/notes")
def save_notes(model: str, body: Notes):
    if any(not re.fullmatch(NAME, t) for t in body.tags):
        raise ValueError("Tags use letters, numbers, - and _")
    known(model)
    title = notes(model)["title"] if body.title is None else body.title
    if title and any(m["name"].lower() == title.lower() and m["id"] != model for m in registry()):
        raise ValueError(f"Another model is already called {title}")
    saved = dict(body.model_dump(), title=title)
    store.write(notes_file(model), json.dumps(saved, indent=2, ensure_ascii=False))
    return saved


@router.get("/folders")
def model_folders():
    """Where models are read from, on every drive."""
    return dict(folders=folders.listing(), suggestions=folders.suggestions())


class Folder(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    path: str = Field(default="", max_length=1000)


@router.post("/folders")
def add_folder(body: Folder):
    return folders.add(body.path)


@router.delete("/folders")
def forget_folder(body: Folder):
    """Stop looking there. Nothing on the drive is touched."""
    folders.forget(body.path)
    return model_folders()


@router.put("/folders/downloads")
def download_folder(body: Folder):
    folders.choose(body.path)
    return model_folders()


@router.get("/folders/browse")
def browse(path: str = ""):
    return folders.browse(path[:1000])


@router.get("/viewer")
def viewer_files(model: str):
    return viewer.listing(model)


class View(BaseModel):
    model: str
    file: str


@router.post("/viewer")
def open_viewer(body: View):
    return viewer.show(body.model, body.file)


@router.get("/hub/search")
def hub_search(q: str):
    return hub.search(q[:200]) if q.strip() else []


@router.get("/hub/details")
def hub_details(repo: str):
    return hub.details(repo)
