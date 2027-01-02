"""The library: one card for everything that can be done to a model, and for every way to measure it.

library/methods/    capabilities, optimizations, training, architecture, runtime
library/measures/   what can be measured, and by whom
library/rubrics/    what a judge has to look for in written answers
library/families/   what is known about each family of models
library/tools/      packages, programs, public benchmarks and data sets, and what we think of them

A card is a small YAML file. It says what a method is for, what it needs, what it must not break and how to
prove it. The code it runs stays where it is: a card points to it with `run`. An experiment can keep cards
of its own in its library/ folder. New cards arrive through lab/intake.py.

python -m lab.library list
python -m lab.library audit
python -m lab.library check my-card.yaml
python -m lab.library plan rules --model e2b --experiment EXP-001
"""

import argparse
import json
import re
from datetime import date
from difflib import SequenceMatcher
from importlib import metadata
from pathlib import Path
from typing import Any, Literal

import yaml
from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    ValidationError,
    model_validator,
)

from . import capabilities, catalogue, optimizations, resources, store
from .paths import ROOT, STATE

HOME = ROOT / "library"
ID = r"^[a-z][a-z0-9_]{1,47}$"
KINDS = {
    "capability": "Adds a skill or control around the model",
    "optimization": "Makes the model smaller or faster",
    "training": "Teaches the model with examples",
    "architecture": "Changes how the model is built",
    "runtime": "Changes how the model runs, not what it knows",
}
STATUS = {
    "idea": "Written down. Nothing to run yet",
    "draft": "Can be described or run, but nobody has tested it here",
    "trial": "Runs here. Not proven on a real question set yet",
    "proven": "Passed a real test here, on the families listed under Tried",
    "retired": "Kept for the record. Do not start new work with it",
}


class Part(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Card(Part):
    _owner: str | None = PrivateAttr(None)  # The experiment that keeps it, or None for the shared library.
    _file: Path | None = PrivateAttr(None)


class Works(Part):
    families: list[str] = Field(default=["any"], min_length=1)
    start_from: list[Literal["any", "bf16", "int8", "nf4", "gguf"]] = Field(default=["any"], min_length=1)
    ability: str = ""  # What the model's structure must allow, such as prune. See lab/families.py.


class Need(Part):
    kind: str
    why: str = Field(min_length=3)
    minimum: int = Field(default=1, ge=1)
    required: bool = True


class Improve(Part):
    measure: str
    at_least: float = Field(gt=0)
    by: Literal["points", "share"] = "points"


class Protect(Part):
    """Give either the loss you accept, or a ceiling. A loss of zero can never be proven.
    For a rate the loss is in points. For a number such as speed it is a share: 0.1 means a tenth worse."""

    measure: str
    allowed_loss: float | None = Field(default=None, gt=0, le=30)
    at_most: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def one(self):
        if (self.allowed_loss is None) == (self.at_most is None):
            raise ValueError("give either allowed_loss or at_most, above zero")
        return self


class Control(Part):
    name: str = Field(min_length=3)
    why: str = ""


class Tried(Part):
    family: str
    model: str
    result: Literal["works", "mixed", "fails"]
    what: str = Field(min_length=3)
    evidence: str = Field(min_length=3)
    date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


class Method(Card):
    type: Literal["method"] = "method"
    format: Literal[1] = 1
    id: str = Field(pattern=ID)
    name: str = Field(min_length=2, max_length=80)
    kind: Literal["capability", "optimization", "training", "architecture", "runtime"]
    status: Literal["idea", "draft", "trial", "proven", "retired"] = "draft"
    version: int = Field(default=1, ge=1)
    made_by: str = ""
    tags: list[str] = Field(default=[], max_length=20)
    goal: str = Field(min_length=8)
    how: str = ""
    changes: Literal["weights", "file", "prompt", "answer", "runtime", "test", ""] = ""
    makes: Literal["model", "adapter", "switch", "file", ""] = ""
    works_with: Works = Works()
    needs: list[Need] = []
    settings: dict[str, str] = {}  # Advice per setting. The settings themselves are defined in the code.
    preset: dict[str, str | float | bool] = {}  # Values to start with. This makes a new method without new code.
    improves: list[Improve] = []
    protects: list[Protect] = []
    watch: list[str] = []
    check: str = ""  # The test people forget most often.
    controls: list[Control] = []
    conflicts: list[str] = []
    undo: str = ""
    described_by: str = ""  # The entry of the reference book (lab/catalogue.py) that explains the same idea.
    run: str = Field(default="", pattern=r"^((capability|pipeline|optimization):[a-z0-9_-]+)?$")
    tried: list[Tried] = []
    sources: list[str] = []

    def gaps(self):
        """What an idea still needs before it can be tested."""
        return [name for name in ("how", "changes", "makes", "improves", "protects", "controls", "undo")
                if not getattr(self, name)]

    @model_validator(mode="after")
    def honest(self):
        if self.status != "idea" and (gaps := self.gaps()):
            raise ValueError(f"status {self.status} also needs {', '.join(gaps)}. Without them it is an idea")
        if self.status in ("trial", "proven") and not self.run:
            raise ValueError(f"status {self.status} needs something to run")
        if self.status == "proven" and not any(t.result == "works" for t in self.tried):
            raise ValueError("status proven needs an entry under tried that works, with its evidence")
        return self


class Measure(Card):
    """One number a test can report, and everything a reader needs in order to trust it.

    R12 asks every method to say what it is, how it works, what it needs, what it produces, why it
    helps, what it costs, where it fails, and to give an example. A measure is held to the same
    standard, because a number nobody can recalculate is not evidence. `formula`, `example`, `why`,
    `cost` and `caution` below are that standard, and a measure the lab says is ready cannot leave
    any of them out. They are written once, on this card, and the screen, the exported table and
    the written report all read them from here, so the three can never disagree.
    """

    type: Literal["measure"] = "measure"
    format: Literal[1] = 1
    id: str = Field(pattern=ID)
    name: str
    group: str
    answers: str  # The question it answers, in plain words.
    by: Literal["code", "judge", "person"]
    shape: Literal["rate", "score", "number"]
    better: Literal["higher", "lower"]
    unit: str = ""
    needs: str = ""
    # How it is worked out: first in plain words, then the arithmetic, matching what lab/measures.py
    # actually does. If the code changes, this changes with it.
    formula: str = ""
    # The same arithmetic on small real numbers, so a reader can check the formula by following it.
    example: str = ""
    why: str = ""  # Why this number is worth taking in an experiment.
    cost: str = ""  # What taking it costs: extra model calls, extra time, or nothing.
    caution: str = ""  # Where it misleads. Every ready measure has one, because every measure has one.
    status: Literal["ready", "planned"] = "ready"

    @model_validator(mode="after")
    def explains_itself(self):
        """A measure that cannot explain itself is planned, not ready (R12)."""
        if self.status == "ready" and (gaps := [n for n in ("formula", "example", "why", "cost", "caution") if not getattr(self, n)]):
            raise ValueError(f"a ready measure also needs {', '.join(gaps)}. Without them a reader cannot check the number")
        return self


class Rubric(Card):
    type: Literal["rubric"] = "rubric"
    format: Literal[1] = 1
    id: str = Field(pattern=ID)
    name: str
    version: int = Field(default=1, ge=1)
    question: str = Field(min_length=8)
    passes: str = Field(min_length=8)
    fails: str = Field(min_length=8)
    needs_answer: bool = False  # The judge also sees the right answer.
    needs_facts: bool = False  # The judge also sees the whole prompt, with the facts and instructions the model was given.


class Family(Card):
    type: Literal["family"] = "family"
    format: Literal[1] = 1
    id: str = Field(pattern=ID)
    name: str
    matches: list[str] = Field(min_length=1)  # model_type or GGUF architecture names.
    layout: str
    chat: str
    watch: list[str] = []
    tried: list[Tried] = []
    sources: list[str] = []


class Recipe(Part):
    """Which column of a table is what. A name such as `question`, or a sentence such as `{passage} Question: {question}`."""

    config: str = ""  # Which part of a public set.
    split: str = ""
    to: Literal["questions", "training", "calibration", "examples"] = "questions"
    prompt: str = Field(min_length=1)
    answer: str = ""
    after: str = ""  # Keep only what follows this mark, such as ####.
    if_empty: str = ""  # The right answer for rows that have none, such as unknown.
    replace: dict[str, str] = Field(default_factory=dict)
    options: str = ""  # The choices of a multiple-choice question. The answer becomes a letter.
    accept: str = ""
    context: str = ""
    group: str = ""
    id: str = ""
    scoring: Literal["exact", "contains", "number", "label", "json", "meaning", "manual"] = "exact"
    labels: list[str] = Field(default_factory=list, max_length=200)  # Empty: every answer that occurs.
    shortest: int = Field(default=0, ge=0)  # Leave out questions with fewer characters.
    instructions: str = ""  # May contain {labels}.


class Tool(Card):
    """Something made elsewhere that the lab uses, or could use."""

    type: Literal["tool"] = "tool"
    format: Literal[1] = 1
    id: str = Field(pattern=ID)
    name: str = Field(min_length=2)
    kind: Literal["package", "program", "benchmark", "dataset", "service"]
    use_for: list[str] = Field(min_length=1)
    what: str = Field(min_length=8)
    status: Literal["used", "optional", "candidate", "avoid"]  # Part of the lab, on demand, worth trying, or not.
    why: str = ""  # Why it has this status.
    package: str = ""  # Its name on PyPI.
    licence: str
    link: str = Field(pattern=r"^https://")
    released: str = ""
    checked: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")  # When these facts were last looked up.
    recipe: Recipe | None = None  # How a public test set becomes questions of this lab.


TYPES = dict(methods=Method, measures=Measure, rubrics=Rubric, families=Family, tools=Tool)
SINGLE = dict(method="methods", measure="measures", rubric="rubrics", family="families", tool="tools")


def explain(error):
    """A validation error in one readable line."""
    if isinstance(error, ValidationError):
        return "; ".join(f"{'.'.join(map(str, e['loc'])) or 'card'}: {e['msg'].removeprefix('Value error, ')}"
                         for e in error.errors()[:6])  # fmt: skip
    return re.sub(r"\s+", " ", str(error))[:300]


def folders(experiment=None):
    out = [(HOME, None)]
    if experiment:
        out.append((store.folder(experiment) / "library", experiment))
    return out


seen: dict = {}  # file -> (change time, size, cards or error). A card is read again only when its file changes.


def held(file, kind, owner):
    now = file.stat()
    key = (now.st_mtime_ns, now.st_size)
    if file not in seen or seen[file][0] != key:
        try:
            data = yaml.safe_load(file.read_text("utf8"))
            rows = [TYPES[kind].model_validate(r) for r in (data if isinstance(data, list) else [data])]
            for card in rows:
                card._owner, card._file = owner, file
            seen[file] = (key, rows, None)
        except (ValueError, yaml.YAMLError, TypeError) as e:
            seen[file] = (key, [], explain(e))
    return seen[file][1:]


def cards(kind, experiment=None):
    """Every card of one type by ID. A damaged file is reported, and never hides the others."""
    found, problems = {}, []
    for home, owner in folders(experiment):
        for file in sorted((home / kind).glob("*.yaml")):
            rows, problem = held(file, kind, owner)
            if problem:
                problems.append(dict(file=file.name, problem=problem))
            for card in rows:
                if card.id in found:
                    problems.append(dict(file=file.name, problem=f"the id {card.id} is used twice"))
                else:
                    found[card.id] = card
    return found, problems


def target(card, experiment=None):
    """The code a card points to, or a reason why it cannot run."""
    from . import pipelines

    if not card.run:
        return None, "There is nothing to run yet"
    area, name = card.run.split(":", 1)
    if area == "capability":
        spec = capabilities.spec_for(name, experiment or card._owner)
        if spec and spec["status"] == "code":
            return spec, "This kind still needs code"
    elif area == "pipeline":
        spec = pipelines.BY_ID.get(name)
    else:
        found = optimizations.BY_ID.get(name)
        spec = found and dict(name=found.name, runtime=found.runtime, status=found.status)
        if found and found.status == "planned":
            return spec, "This is planned, not built"
    return (spec, None) if spec else (None, f"{card.run} does not exist in this lab")


def check(card, experiment=None):
    """Problems a schema cannot see: names that do not exist, settings the code does not have."""
    measures, _ = cards("measures")
    rubrics, _ = cards("rubrics", experiment)
    families, _ = cards("families")
    out = []
    used = [*(i.measure for i in card.improves), *(p.measure for p in card.protects), *card.watch]
    for m in dict.fromkeys(used):
        if m not in measures and m not in rubrics:
            out.append(f"There is no measure called {m}")
    for i in card.improves:
        if i.by == "points" and i.measure in measures and measures[i.measure].shape == "number":
            out.append(f"{i.measure} is a number, so say by: share. 0.5 means better by half")
    for p in card.protects:
        if (p.allowed_loss or 0) > 1 and not (p.measure in measures and measures[p.measure].shape == "number"):
            out.append(f"{p.measure} is a share, so the allowed loss cannot be more than 1, which is 100 points")
    for n in card.needs:
        if n.kind not in resources.KINDS:
            out.append(f"There is no file type called {n.kind}")
    names = {"any", *families, *(m for f in families.values() for m in f.matches)}
    if extra := set(card.works_with.families) - names:
        out.append(f"There is no model family called {', '.join(sorted(extra))}")
    if card.works_with.ability and card.works_with.ability not in ABILITIES:
        out.append(f"There is no ability called {card.works_with.ability}")
    if card.described_by and not catalogue.by_id(card.described_by):
        out.append(f"The reference book has no entry called {card.described_by}")
    spec, problem = target(card)
    if card.run and not spec:
        out.append(problem)
    known = {f["name"]: f for f in (spec or {}).get("fields") or (spec or {}).get("settings") or []}
    if spec and (extra := {*card.settings, *card.preset} - set(known)):
        out.append(f"{card.run} has no setting called {', '.join(sorted(extra))}")
    for name, value in card.preset.items():
        options = [o["value"] if isinstance(o, dict) else o for o in known.get(name, {}).get("options") or []]
        if options and value not in options:
            out.append(f"{name} must be one of {', '.join(map(str, options))}")
    for t in card.tried:
        if (why := evidence(t.evidence)) is not None:
            out.append(why)
    if card.status in ("trial", "proven") and problem and spec:
        out.append(problem)
    return out


ABILITIES = ("chat", "test", "quantize", "convert", "switch", "train", "prune", "silence", "remove_layers",
             "trim_experts")  # fmt: skip


def evidence(text):
    """A result counts only when it can be looked up: a test here, a file of the project, or a web page."""
    if text.startswith("https://"):
        return None
    if text.startswith("test:"):
        from . import benchmark

        try:
            for run in text.removeprefix("test:").split(","):
                benchmark.find(run.strip())
            return None
        except KeyError:
            return f"The test in the evidence does not exist here: {text}"
    path = (ROOT / text.split("#")[0]).resolve()
    return None if ROOT in path.parents and path.is_file() else (
        f"Evidence must be test:ID, a file of this project or an https address, not: {text}")  # fmt: skip


def family_of(model, families=None):
    families = cards("families")[0] if families is None else families
    name = str(model.get("family") or "").removesuffix("_text")
    return next((f for f in families.values() if name in f.matches), None)


def fit(card, model, experiment=None, families=None):
    """Can this method be used on this model now? `state` is yes, needs or no, with the reasons."""
    stop, lacks = [], []
    family = family_of(model, families)
    names = {str(model.get("family") or "").removesuffix("_text"), family.id if family else None}
    if "any" not in card.works_with.families and not names & set(card.works_with.families):
        stop.append(f"Written for {', '.join(card.works_with.families)} models")
    have = model.get("fixed") or "bf16"
    if "any" not in card.works_with.start_from and have not in card.works_with.start_from:
        stop.append("Needs the original, uncompressed model" if have != "bf16" else
                    f"Works on {', '.join(card.works_with.start_from).upper()} copies. Compress the model first")  # fmt: skip
    spec, problem = target(card)
    if problem:
        stop.append(problem)
    ability = card.works_with.ability or (spec or {}).get("needs") if card.run.startswith("pipeline:") else ""
    if ability and not stop and ability not in model["can"]:
        stop.append((model.get("cannot") or {}).get(ability) or "This copy cannot be changed. Start from the original")
    runtime = (spec or {}).get("runtime")
    if runtime and not stop and (runtime == "gguf") != (have == "gguf"):
        stop.append("Works with GGUF models only" if runtime == "gguf" else "Works with PyTorch models only")
    if experiment:
        for n in card.needs:
            count = sum(r.count or 1 for r in experiment.of(n.kind))
            if count < n.minimum and n.required:
                what = resources.KINDS[n.kind]["name"]
                lacks.append(f"{what}: {n.why}" + (f" (have {count}, advised {n.minimum})" if n.minimum > 1 else ""))
    tried = [t for t in card.tried if family and t.family == family.id]
    return dict(state="no" if stop else "needs" if lacks else "yes", stop=stop, lacks=lacks,
                tried=[t.model_dump() for t in tried])  # fmt: skip


def named(experiment=None):
    """Everything a card can aim at: measures by code, and what a judge looks for."""
    return {**cards("rubrics", experiment)[0], **cards("measures")[0]}


def words(card, measures):
    """The targets of a card as sentences."""
    def name(m):
        return measures[m].name if m in measures else m

    out = []
    for i in card.improves:
        amount = f"{i.at_least:.0%}" if i.by == "share" else f"{i.at_least * 100:g} points"
        out.append(dict(kind="improve", measure=i.measure, text=f"{name(i.measure)}: better by at least {amount}"))
    for p in card.protects:
        if p.allowed_loss is not None:
            number = getattr(measures.get(p.measure), "shape", "rate") == "number"
            text = f"{name(p.measure)}: worse by at most {p.allowed_loss * 100:g}{'%' if number else ' points'}"
        else:
            m = measures.get(p.measure)
            text = f"{name(p.measure)}: at most " + (f"{p.at_most:.0%}" if getattr(m, "shape", "rate") != "number" else
                                                     f"{p.at_most:g} {m.unit}")  # fmt: skip
        out.append(dict(kind="protect", measure=p.measure, text=text))
    return out


def view(card, experiment=None):
    """A card with everything the page shows, worked out from the code it points to."""
    measures = named(experiment)
    spec, problem = target(card, experiment)
    fields = (spec or {}).get("fields") or (spec or {}).get("settings") or []
    return dict(
        **card.model_dump(), problems=check(card, experiment), blocked=problem, owner=card._owner, gaps=card.gaps(),
        targets=words(card, measures), watches=[measures[m].name if m in measures else m for m in card.watch],
        fields=[dict(name=f["name"], label=f["label"], help=f.get("help", ""), advice=card.settings.get(f["name"], ""))
                for f in fields if f["name"] not in ("model", "out", "reason")],
        need_names=[dict(n.model_dump(), name=resources.KINDS[n.kind]["name"]) for n in card.needs if n.kind in resources.KINDS],
    )  # fmt: skip


def without_card():
    """Things the lab can do that nobody has described yet. A test keeps this list empty."""
    from . import pipelines

    have = {c.run for c in cards("methods")[0].values()}
    can = [f"capability:{k}" for k in capabilities.KINDS]
    can += [f"optimization:{o.id}" for o in optimizations.OPTIMIZATIONS]
    can += [f"pipeline:{p['id']}" for p in pipelines.PIPELINES if p["group"] in ("Train", "Shrink")]
    covered = {c for x in cards("methods")[0].values() for c in ALSO.get(x.id, [])}
    return [c for c in can if c not in have | covered]


# One card can describe several entries in the code that are the same idea.
ALSO = dict(
    quantization=["optimization:quantization"], any_format=["pipeline:handover", "pipeline:check"], gguf=["optimization:mixed_precision"],
    prune_channels=["optimization:pruning"], remove_layers=["optimization:layer_removal"],
    mixture_of_experts=["pipeline:combine", "optimization:moe"], trim_experts=["pipeline:look"],
    distillation=["optimization:distillation", "capability:distilled_skill"], qlora=["capability:trained_skill"],
)  # fmt: skip


def listing(experiment=None, model=None):
    from . import models

    e = store.load(experiment) if experiment else None
    methods, bad = cards("methods", experiment)
    families, worse = cards("families")
    measures, more = cards("measures")
    rubrics, most = cards("rubrics", experiment)
    tools, last = cards("tools", experiment)
    item = next((m for m in models.registry() if m["id"] == model), None) if model else None
    rows = [view(c, experiment) for c in methods.values()]
    if item:
        for row, card in zip(rows, methods.values()):
            row["fit"] = fit(card, item, e, families)
    order = list(KINDS)
    return dict(
        methods=sorted(rows, key=lambda r: (order.index(r["kind"]), r["name"])),
        measures=[m.model_dump() for m in measures.values()], rubrics=[r.model_dump() for r in rubrics.values()],
        families=[f.model_dump() for f in families.values()], tools=[t.model_dump() for t in tools.values()], problems=bad + worse + more + most + last,
        kinds=KINDS, status=STATUS, abilities=ABILITIES, family=(f := family_of(item, families)) and f.id if item else None,
    )  # fmt: skip


def parse(text):
    """A pasted card, checked. Raises with every problem in plain words."""
    if len(text) > 60_000:
        raise ValueError("This card is too long")
    try:
        data = yaml.safe_load(text)
        if not isinstance(data, dict):
            raise ValueError("Write one card, starting with type: method")
        kind = SINGLE.get(str(data.get("type")))
        if not kind:
            raise ValueError("A card starts with its type: " + ", ".join(SINGLE))
        return kind, TYPES[kind].model_validate(data)
    except (yaml.YAMLError, ValidationError) as e:
        raise ValueError(explain(e)) from e


def save(text, experiment=None, by=""):
    """Add a card, or a new version of one. A card made here can never call itself proven without evidence."""
    kind, card = parse(text)
    if card.id == "short_name":
        raise ValueError("This is still the template. Give the card its own id and name first")
    if kind == "methods" and (problems := check(card, experiment)):
        raise ValueError(". ".join(problems))
    with store.guard:
        known = cards(kind, experiment)[0]
        old = known.get(card.id)
        if old and old._owner != experiment:
            raise ValueError(f"The shared library already has {card.id}. Choose another id")
        if kind == "methods":  # Who made it and what was tried are kept, whatever the new text leaves out.
            card.made_by = card.made_by or (old.made_by if old else "") or by
            card.tried = card.tried or (old.tried if old else [])
        if old and isinstance(yaml.safe_load(old._file.read_text("utf8")), list):
            raise ValueError(f"{card.id} is kept in a list. Change it in {old._file.name}")
        if old:
            same = old.model_dump(exclude={"version"}) == card.model_dump(exclude={"version"})
            card.version = old.version if same else old.version + 1
        home = (store.folder(experiment) / "library" if experiment else HOME) / kind
        store.write(old._file if old else home / f"{card.id}.yaml", dump(card))
    return card


def dump(card):
    """A card as text, without the parts nobody filled in."""
    data = dict(type=card.type, format=1) | card.model_dump(exclude_defaults=True)
    if card.type == "method":
        data |= dict(status=card.status, version=card.version)
        data = {k: data[k] for k in type(card).model_fields if k in data}
    return yaml.dump(data, Dumper=store.Dumper,
                     sort_keys=False, allow_unicode=True, width=110)  # fmt: skip


def remove(kind, ident, experiment=None):
    """Take a card out. The file moves to runs/trash, and tested cards are retired instead of removed."""
    with store.guard:
        card = cards(kind, experiment)[0].get(ident)
        if not card or card._owner != experiment:
            raise KeyError(ident)
        if getattr(card, "tried", None):
            raise ValueError("This card holds test results. Set its status to retired instead")
        data = yaml.safe_load(card._file.read_text("utf8"))
        bin = STATE / "trash" / f"{store.now()[:19].replace(':', '')}-{ident}.yaml"
        store.write(bin, dump(card))
        if isinstance(data, list):
            rest = [r for r in data if r["id"] != ident]
            store.write(card._file, yaml.dump(rest, Dumper=store.Dumper, sort_keys=False, allow_unicode=True, width=110))
        else:
            card._file.unlink()


def use(ident, experiment):
    """Add a method to an experiment as a switch, with the values its card starts from."""
    from . import workspace

    card = cards("methods", experiment)[0].get(ident)
    if not card:
        raise KeyError(ident)
    spec, problem = target(card, experiment)
    if problem or not card.run.startswith("capability:"):
        raise ValueError(problem or "This method makes a new model. Start it on the Pipelines page")
    with store.guard:
        e = store.load(experiment)
        made = workspace.adopt(spec["id"], {c.id for c in e.capabilities}, card.name, e)
        made.settings |= card.preset
        made.description, made.expected = card.goal, " ".join(w["text"] + "." for w in words(card, named(experiment)))
        capabilities.validate(made, e)
        # When the experiment has exactly one fitting file for a role, that is the one.
        for n in spec["needs"]:
            fitting = e.of(n["kind"])
            if len(fitting) == 1 and n["kind"] != "questions":
                made.uses[n["role"]] = fitting[0].id
        e.capabilities.append(made)
        store.save(e)
    return made


def remember(ident, tried, experiment=None):
    """Write down that a method was tried. This is how the library learns from the tests."""
    with store.guard:
        card = cards("methods", experiment)[0].get(ident)
        if not card:
            raise KeyError(ident)
        entry = Tried.model_validate(tried)
        if (why := evidence(entry.evidence)) is not None:
            raise ValueError(why)
        others = [t for t in card.tried if t.evidence != entry.evidence]
        new = Method.model_validate(card.model_dump() | dict(tried=[*[t.model_dump() for t in others], entry.model_dump()]))
        if new.status == "trial" and entry.result == "works":
            new.status = "proven"
        new.version += 1
        store.write(card._file, dump(new))
    return new


def source(kind, ident, experiment=None):
    """The card as text, to copy or edit."""
    card = cards(kind, experiment)[0].get(ident)
    if not card:
        raise KeyError(ident)
    return dump(card)


def installed(package):
    try:
        return metadata.version(package)
    except metadata.PackageNotFoundError:
        return None


def alike(card, methods):
    """Cards that may describe the same thing: a very similar name, or the same sources."""
    out = []
    for other in methods.values():
        if other.id == card.id:
            continue
        near = SequenceMatcher(None, card.name.casefold(), other.name.casefold()).ratio() > 0.9
        same = card.sources and set(card.sources) == set(other.sources) and not (card.run and other.run)
        if near or same:
            out.append(other.id)
    return out


def audit():
    """What needs attention, most important first. This is the work list for keeping the library in order."""
    from . import intake, models

    out = []

    def add(level, card, what, do):
        out.append(dict(level=level, card=card, what=what, do=do))

    methods = {}
    for kind in TYPES:
        found, bad = cards(kind)
        methods = found if kind == "methods" else methods
        for b in bad:
            add("broken", b["file"], b["problem"], "Correct the file")
    for run in without_card():
        add("broken", run, "The lab can do this, but no card describes it", "Write a card that points to it")
    twins = set()
    for c in methods.values():
        for p in check(c):
            add("broken", c.id, p, "Correct the card")
        for other in alike(c, methods):
            if frozenset((c.id, other)) not in twins and other not in c.conflicts and c.id not in methods[other].conflicts:
                twins.add(frozenset((c.id, other)))
                add("look", c.id, f"Looks like {other}", "Join them, or name each other under conflicts")
        if not c.sources and not c.run:
            add("look", c.id, "Has no source and nothing to run", "Add where the idea comes from")
        if c.status == "idea":
            add("next", c.id, "Is an idea" + (f" without {', '.join(c.gaps())}" if c.gaps() else ""),
                "Complete the card, or build what it needs")
        elif c.status in ("draft", "trial") and not any(t.evidence.startswith("test:") for t in c.tried):
            add("next", c.id, "Was never tested here", "Plan a test of it on a real question set")
    for t in cards("tools")[0].values():
        if t.status == "used" and t.package and not installed(t.package):
            add("broken", t.id, "Is marked as used, but is not installed", "Install it, or change its status")
        if (date.today() - date.fromisoformat(t.checked)).days > 180:
            add("look", t.id, f"Was last looked up on {t.checked}", "Check version, licence and status again")
    known = cards("families")[0]
    for m in models.registry():
        if m["ready"] and not m.get("parent") and not family_of(m, known):
            add("look", m["id"], f"Its family, {m.get('family')}, has no card", "Write a family card")
    for i in intake.inbox():
        if i["state"] in ("new", "drafted"):
            add("next", i["id"], f"Waiting in the inbox: {i['title']}",
                "Turn it into a card" if i["state"] == "new" else "Read the draft and accept or drop it")  # fmt: skip
    order = ["broken", "look", "next"]
    return sorted(out, key=lambda x: order.index(x["level"]))


def plan(ident, model, experiment):
    """The tests that would prove or refute a method on one model, in order."""
    from . import metrics, models

    e = store.load(experiment)
    methods, _ = cards("methods", experiment)
    card = methods.get(ident)
    item = next((m for m in models.registry() if m["id"] == model), None)
    if not card or not item:
        raise KeyError(ident if not card else model)
    fits = fit(card, item, e)
    measures = cards("measures")[0]
    steps = [dict(name="Before", what=f"Test {item['name']} as it is. Everything else is compared with this.")]
    if card.makes != "switch":
        steps += [dict(name="Make it", what=f"Run {card.name}. The original stays as it is."),
                  dict(name="First look", what="Load the result and ask one question. Stop here if it writes nonsense.")]  # fmt: skip
    steps.append(dict(name="After", what="The same questions, limits and seed. Only this one thing is different."))
    steps += [dict(name="Control", what=c.name + (f". {c.why}" if c.why else "")) for c in card.controls]
    if card.check:
        steps.append(dict(name="Often forgotten", what=card.check))
    counted = [r.count for r in e.of("questions") if r.split == "development" and r.count]
    protect = [p.allowed_loss for p in card.protects if p.allowed_loss]
    return dict(method=view(card, experiment), fit=fits, steps=steps, targets=words(card, measures),
                questions=dict(have=max(counted, default=0), advised=metrics.needed(min(protect)) if protect else None),
                also=sorted({measures[m].needs for m in [*(p.measure for p in card.protects), *(i.measure for i in card.improves)]
                             if m in measures and measures[m].needs}))  # fmt: skip


def running(method, path):
    """Ask the lab that runs on this computer."""
    import urllib.error
    import urllib.request

    from .launch import API

    asked = urllib.request.Request(f"http://127.0.0.1:{API}/api/{path}", method=method)
    try:
        with urllib.request.urlopen(asked, timeout=900) as r:
            return json.loads(r.read())
    except urllib.error.HTTPError as e:
        raise ValueError(json.loads(e.read()).get("detail", "The lab refused this")) from e
    except urllib.error.URLError as e:
        raise ValueError("The lab is not running. Start it with ./start.sh") from e


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("list", help="every card")
    sub.add_parser("audit", help="what needs attention, as a work list").add_argument("--json", action="store_true")
    sub.add_parser("inbox", help="raw material that waits to become a card")
    s = sub.add_parser("work", help="let the connected assistant draft cards for the inbox. The lab must be running")
    s.add_argument("--most", type=int, default=5, help="how many items at most. Each one is a paid request with most assistants")
    s = sub.add_parser("note", help="put a link, an idea or a text file into the inbox")
    s.add_argument("text", nargs="?", default="")
    s.add_argument("--file", type=Path)
    s.add_argument("--link", default="")
    s.add_argument("--title", default="")
    s.add_argument("--by", default="")
    s = sub.add_parser("brief", help="everything an AI needs to write a card, optionally for one inbox item")
    s.add_argument("item", nargs="?")
    s = sub.add_parser("done", help="close an inbox item")
    s.add_argument("item")
    s.add_argument("--card", default="")
    s.add_argument("--note", default="")
    s = sub.add_parser("import", help="many rows from CSV, TSV, XLSX, JSON or YAML. Shows a preview first")
    s.add_argument("file", type=Path)
    s.add_argument("--apply", action="store_true")
    s.add_argument("--by", default="")
    s = sub.add_parser("tried", help="record the result of a test on a card")
    s.add_argument("id")
    s.add_argument("--model", required=True)
    s.add_argument("--result", required=True, choices=["works", "mixed", "fails"])
    s.add_argument("--what", required=True)
    s.add_argument("--evidence", required=True, help="test:ID, a file of this project or an https address")
    s = sub.add_parser("show")
    s.add_argument("id")
    s = sub.add_parser("check")
    s.add_argument("file", type=Path)
    s = sub.add_parser("add")
    s.add_argument("file", type=Path)
    s.add_argument("--experiment")
    s.add_argument("--by", default="")
    s.add_argument("--from", dest="item", default="", help="the inbox item it was made from")
    s = sub.add_parser("plan")
    s.add_argument("id")
    s.add_argument("--model", required=True)
    s.add_argument("--experiment", required=True)
    args: Any = p.parse_args()
    from lab import intake  # Uses this module by its real name.
    from lab import library as me

    try:
        if args.action == "audit":
            rows = me.audit()
            if args.json:
                print(json.dumps(rows, indent=2))
            else:
                for r in rows:
                    print(f"{r['level']:7} {r['card']:28} {r['what']}. {r['do']}.")
                print(f"{len(rows)} things to do")
            raise SystemExit(any(r["level"] == "broken" for r in rows))
        if args.action == "inbox":
            for i in intake.inbox():
                print(f"{i['id']}  {i['state']:8} {i['title']}  {i['link']}")
            raise SystemExit
        if args.action == "work":
            for line in intake.work(args.most, running):
                print(line, flush=True)
            raise SystemExit
        if args.action == "note":
            text = args.file.read_text("utf8") if args.file else args.text
            print(intake.receive(text, args.link, args.title, args.by)["id"])
            raise SystemExit
        if args.action == "brief":
            print(intake.brief(args.item))
            raise SystemExit
        if args.action == "done":
            intake.close(args.item, args.card, args.note)
            raise SystemExit
        if args.action == "import":
            found = intake.table(args.file.name, args.file.read_bytes(), args.apply, args.by)
            for r in found["rows"]:
                print(f"{r['row']:4} {r['becomes']:8} {r['name'][:50]:50} {r['why']}")
            print(found["summary"] + ("" if args.apply else ". Nothing was saved. Add --apply to save"))
            raise SystemExit
        if args.action == "tried":
            from . import models

            item = next((m for m in models.registry() if m["id"] == args.model), None)
            family = item and me.family_of(item)
            if not family:
                raise ValueError(f"{args.model} is not here, or its family has no card yet")
            card = me.remember(args.id, dict(family=family.id, model=args.model, result=args.result, what=args.what,
                                             evidence=args.evidence, date=store.now()[:10]))  # fmt: skip
            print("Saved", card.id, "version", card.version, "status", card.status)
            raise SystemExit
        if args.action == "list":
            found = listing()
            for m in found["methods"]:
                print(f"{m['id']:24} {m['kind']:13} {m['status']:8} {m['name']}")
            for bad in found["problems"]:
                print("PROBLEM", bad["file"], bad["problem"])
            raise SystemExit(bool(found["problems"]))
        if args.action == "show":
            print(source("methods", args.id))
        elif args.action == "check":
            kind, card = parse(args.file.read_text("utf8"))
            problems = check(card) if kind == "methods" else []
            print("\n".join(problems) or "This card is valid")
            raise SystemExit(bool(problems))
        elif args.action == "add":
            card = me.save(args.file.read_text("utf8"), args.experiment, args.by)
            if args.item:
                intake.close(args.item, card.id)
            print("Saved", card.id, "version", card.version)
        else:
            print(json.dumps(plan(args.id, args.model, args.experiment), indent=2))
    except KeyError as e:
        raise SystemExit(f"Stopped: {e.args[0]} was not found") from e
    except (ValueError, OSError) as e:
        raise SystemExit(f"Stopped: {e}") from e
