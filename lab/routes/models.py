"""Models: what is here, what is inside them, downloads and the graph viewer."""

import json
import re

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .. import hub, layers, optimizations, runs, store, viewer, workbench
from ..models import NAME, lineage, locate, registry

router = APIRouter(prefix="/api")


@router.get("/models")
def models():
    return dict(models=registry(), loaded=runs.engine.loaded, busy=runs.lock.locked())


def known(model):
    found = next((m for m in registry() if m["id"] == model), None)
    if not found:
        raise KeyError(model)
    return found, locate(model)


@router.get("/models/{model}/layers")
def model_layers(model: str):
    item, folder = known(model)
    ledger = folder / "pruning.json"
    return dict(**layers.describe(folder), lineage=lineage(model), can=item["can"],
                pruning=json.loads(ledger.read_bytes()) if ledger.exists() else None)  # fmt: skip


@router.get("/models/{model}/layers/{index}")
def layer_numbers(model: str, index: int):
    """Facts about the numbers inside one layer. Reads that layer from disk."""
    known(model)
    return workbench.statistics(model, index)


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
def layer_donors(model: str):
    known(model)
    return workbench.donors(model)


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
            if model in r.about]  # fmt: skip


class Notes(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    tags: list[str] = Field(default_factory=list, max_length=12)
    note: str = Field(default="", max_length=2000)


@router.put("/models/{model}/notes")
def save_notes(model: str, body: Notes):
    if any(not re.fullmatch(NAME, t) for t in body.tags):
        raise ValueError("Tags use letters, numbers, - and _")
    store.write(known(model)[1] / "notes.json", body.model_dump_json(indent=2))
    return body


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
