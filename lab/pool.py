"""Capabilities that somebody switched to "every experiment".

An entry holds how a capability is set up: its method, settings, added parts and limits. It never
holds a file, because files belong to the experiment. Whoever takes one connects files of their own.

Entries of an experiment that must stay on this computer go into a folder that Git leaves out.
"""

from datetime import UTC, datetime
from typing import Any

import yaml
from pydantic import Field

from . import capabilities, designs, paths, pipelines, store


class Entry(store.Part):
    id: str
    name: str
    kind: str
    description: str = ""
    expected: str = ""
    settings: dict[str, Any] = Field(default_factory=dict)
    families: list[str] = Field(default_factory=list)
    extras: list[store.Extra] = Field(default_factory=list)
    limits: list[store.Limit] = Field(default_factory=list)
    training: store.Change | None = None
    design: designs.Design | None = None  # Given along when the method was made in the experiment.
    experiment: str = ""  # Where it came from, and which capability it was there.
    capability: str = ""
    at: str = ""
    local: bool = False


def folders():
    return paths.TEMPLATES / "capabilities", paths.TEMPLATES / "local"


def listing():
    out = []
    for folder in folders():
        for file in sorted(folder.glob("*.yaml")) if folder.is_dir() else []:
            try:
                out.append(Entry.model_validate(yaml.safe_load(file.read_text("utf8"))))
            except (ValueError, yaml.YAMLError):
                continue  # One damaged entry must not hide the others.
    return out


def find(ident):
    found = next((e for e in listing() if e.id == ident), None)
    if not found:
        raise ValueError("This capability is no longer in the pool")
    return found


def held_by(key):
    """{capability of this experiment: its entry}."""
    return {e.capability: e for e in listing() if e.experiment == key}


def entry_of(experiment, c):
    spec = capabilities.spec_for(c.kind, experiment)
    if not spec:
        raise ValueError(f"The method of {c.name} is not here, so it cannot be given to other experiments")
    design = next((d for d in experiment.designs if d.id == c.kind), None)
    if spec.get("owner") and not (design and design.runs_itself()):
        raise ValueError(f"{c.name} runs on a program in the folder of {experiment.id}. Other experiments cannot use that program. "
                         "Connect a method of the lab, or move the program to lab/extensions first")  # fmt: skip
    files = {f["name"] for f in pipelines.BY_ID[c.training.pipeline]["fields"] if f["kind"] == "data"} if c.training else set()
    training = c.training.model_copy(update=dict(values={k: v for k, v in c.training.values.items() if k not in files})) if c.training else None
    return Entry(
        id=f"{experiment.id.lower()}-{c.id}", name=c.name, kind=c.kind, description=c.description, expected=c.expected,
        settings=c.settings, families=c.families, training=training, design=design, experiment=experiment.id, capability=c.id,
        # A file is left out, but its place stays, so that the next owner sees that something belongs there.
        extras=[x.model_copy(update=dict(value="")) if x.type == "resource" else x for x in c.extras],
        limits=c.limits, at=datetime.now(UTC).isoformat(timespec="seconds"), local=experiment.local_only,
    )  # fmt: skip


def switch(key, ident, on):
    """Put one capability in the pool, or take it out. What others took before stays theirs."""
    e = store.load(key)
    c = next((c for c in e.capabilities if c.id == ident), None)
    held = held_by(key).get(ident)
    if on:
        if not c:
            raise ValueError(f"{key} has no capability called {ident}")
        write(entry_of(e, c))
    elif held:
        remove(held.id)


def write(entry):
    remove(entry.id)
    folder = folders()[entry.local]
    folder.mkdir(parents=True, exist_ok=True)
    text = yaml.safe_dump(entry.model_dump(exclude_none=True), sort_keys=False, allow_unicode=True, width=100)
    store.write(folder / f"{entry.id}.yaml", text)


def remove(ident):
    for folder in folders():
        for file in folder.glob("*.yaml") if folder.is_dir() else []:
            if file.stem == ident:
                file.unlink()


def refresh(key):
    """The pool follows the experiment: a change to a shared capability is a change for the next one who takes it."""
    e, held = store.load(key), held_by(key)
    for c in e.capabilities:
        if old := held.get(c.id):
            new = entry_of(e, c)
            if new.model_dump(exclude={"at"}) != old.model_dump(exclude={"at"}):
                write(new)


def take(key, ident):
    """Copy an entry into an experiment. Its files have to be connected there."""
    found = find(ident)
    with store.guard:
        e = store.load(key)
        if found.design and not any(d.id == found.design.id for d in e.designs):
            e.designs.append(found.design)
        elif not found.design and found.kind not in e.allowed:
            e.allowed = sorted([*e.allowed, found.kind])
        taken = {c.id for c in e.capabilities}
        e.capabilities.append(store.Capability(
            id=store.unique(found.capability or found.kind, taken), kind=found.kind, name=found.name, description=found.description,
            expected=found.expected, settings=found.settings, families=found.families, extras=found.extras, limits=found.limits,
            training=found.training))  # fmt: skip
        store.save(e)
        return e.capabilities[-1]
