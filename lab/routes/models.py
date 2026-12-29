"""Models: what is here, what is inside them, downloads and the graph viewer."""

import json
import re

from fastapi import APIRouter
from pydantic import BaseModel, ConfigDict, Field

from .. import folders, hub, layers, optimizations, runs, store, viewer
from ..models import NAME, lineage, locate, notes_file, registry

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
    if item.get("fixed") == "gguf" or not list(folder.glob("*.safetensors")):
        raise ValueError("Layers can be shown for PyTorch models. Open this file in the graph viewer instead")
    ledger = folder / "pruning.json"
    return dict(**layers.describe(folder), lineage=lineage(model), can=item["can"],
                pruning=json.loads(ledger.read_bytes()) if ledger.exists() else None)  # fmt: skip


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
    known(model)
    store.write(notes_file(model), body.model_dump_json(indent=2))
    return body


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
