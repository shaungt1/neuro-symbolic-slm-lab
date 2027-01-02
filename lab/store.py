"""Experiments. One folder each, described by experiment.yaml. The files are the record.

experiments/exp-001-short-name/
    experiment.yaml   the definition everything else reads
    documents/ data/ knowledge/ prompts/   resources, listed in the definition
    configs/          saved pipeline and test settings, as JSON
    models/ adapters/ what this experiment produced
    tests/ runs/      scored tests and chats
    reports/
"""

import copy
import hashlib
import json
import os
import re
import threading
import time
from datetime import UTC, datetime
from functools import lru_cache
from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, model_validator

from . import paths
from .designs import Design

ID = r"^EXP-\d{3,}$"
NAME = r"^[a-zA-Z0-9][a-zA-Z0-9_-]{0,63}$"
GOALS = {
    "measure": ("Test a model as it is", "Find out what a model can already do, before changing it."),
    "compare": ("Compare models", "Give the same questions to several models and see which does better."),
    "capability": ("Add a capability", "Give a model something it cannot do reliably, and prove it helped."),
    "optimize": ("Optimize a model", "Make a model smaller or faster, and measure what that costs."),
    "train": ("Train or adapt a model", "Change the weights with your own examples."),
    "open": ("Not sure yet", "Start with a name. Decide the rest as you go."),
}
guard = threading.RLock()


def now():
    return datetime.now(UTC).isoformat(timespec="seconds")


class Part(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)


class Task(Part):
    """How every question is asked and how every answer is marked."""

    instructions: str = Field(default="", max_length=20000, description="What the model is told before every question of this experiment, in Chat and in every test. It is data, not a setting: two runs with different instructions are not comparable, so it is recorded with every test and shown beside its score.")
    scoring: Literal["exact", "contains", "number", "label", "json", "meaning", "manual"] = Field(default="exact", description="When an answer counts as right. `exact`: word for word. `contains`: the confirmed answer appears in it. `number`: within `tolerance`. `label`: one of `labels`. `json`: the fields in `fields` all match. `meaning`: judged by an AI or a person. `manual`: marked by hand. `GET /api/kinds` gives the wording for each.")
    labels: list[str] = Field(default_factory=list, max_length=200, description="For `label` marking: every answer the model may give. Precision, recall and F1 are worked out for each one.")
    fields: list[str] = Field(default_factory=list, max_length=60, description="For `json` marking: the fields that have to match. Empty compares every field of the confirmed answer.")
    label_field: str = Field(default="", max_length=64, description="For `json` marking: which field carries the decision. Precision, recall and F1 are worked out for its values.")
    positive: str = Field(default="", max_length=100, description="The one answer that matters most, such as `eligible`. Its precision and recall are reported on their own.")
    tolerance: float = Field(default=0, ge=0, description="For `number` marking: how far from the confirmed number still counts as right.")


class Success(Part):
    """What counts as having succeeded, decided before anything is measured.

    Success is a band, not a single number. `floor` is the lowest result that still counts as
    having worked and `target` is the result being aimed at; a run that lands between them has
    succeeded and is worth reporting, and one below the floor has not. A single number invites
    the result to be explained away afterwards, which is the thing this field exists to stop.
    """

    metric: Literal["accuracy", "precision", "recall", "f1", "macro_f1"] = Field(default="accuracy", description="The one measurement the question is settled on. Everything on the scorecard is still measured and reported; this is the one success is judged by.")
    floor: float | None = Field(default=None, ge=0, le=1, description="The lowest result that still counts as the change having worked, as a share. Below it, it has not worked. Empty means nothing has been decided, which is the thing this field exists to prevent.")
    target: float | None = Field(default=None, ge=0, le=1, description="The result being aimed at, as a share. It cannot be below the floor.")
    max_loss: float | None = Field(
        default=None, ge=0, le=1,
        description="The most of this measurement the experiment is willing to lose against the unchanged model, as a "
                    "share. Only meaningful where something is taken away — a smaller model, fewer bits, a capability "
                    "switched off. 0.02 means a changed model may score two points below the one it was made from and "
                    "still count as having worked. Empty means nothing may be lost.")

    @model_validator(mode="after")
    def _band_reads_upwards(self):
        if self.floor is not None and self.target is not None and self.floor > self.target:
            raise ValueError("The lowest result that still counts cannot be above the result you are aiming at")
        return self


class Item(Part):
    """One line of the design of an experiment or of one of its stages.

    Used for the two things an experiment has to state about itself before it is believable: the
    constraints it works under, and the trade-offs it has decided to accept. Both are written in
    the owner's own words, because no fixed list of them would survive the next use case.
    """

    name: str = Field(min_length=1, max_length=200, description="The constraint or the trade-off itself, in a few words.")
    note: str = Field(default="", max_length=2000, description="Why it holds, or what it costs. Optional.")


class Records(Part):
    """The structured records behind a question set, so a program never has to read them out of text."""

    file: str = Field(pattern=NAME)  # Rows with the same ids as the questions.
    field: str = Field(default="", max_length=120)  # The part of a row that may be used.


class Resource(Part):
    id: str = Field(pattern=NAME)
    kind: str
    name: str = Field(max_length=200)
    path: str
    sha256: str
    bytes: int
    added: str
    split: Literal["development", "test", "demo", "calibration"] | None = None
    count: int | None = None
    source: str = Field(default="", max_length=500)
    made_by: str = Field(default="", max_length=120)
    reviewed_by: str = Field(default="", max_length=120)
    reviewed_at: str = ""
    note: str = Field(default="", max_length=2000)
    # What this file is about, as parts of this same experiment. Each entry is either a bare
    # word for a part there is only one of — "objective", "measures", "notes" — or a kind and
    # an id joined by a colon: "stage:s1", "capability:case_graph", "model:gemma-3-12b-it",
    # "data:members", "tool:export". A value with no colon that is not one of the bare words is
    # read as a model, which is what this field used to hold and nothing else.
    about: list[str] = Field(default_factory=list, max_length=40)
    marking: Task | None = None  # How the answers of this question set are marked, if not like the rest.
    # A name the owner of the experiment gives a group of files, so that a set of twenty can be
    # read as one thing. A file belongs to at most one. The lab never invents or requires one: an
    # experiment with no collections reads exactly as it did before.
    collection: str = Field(default="", max_length=80)
    records: Records | None = None  # Only for a question set.

    def attached(self):
        """What this file is about, as (kind, id) pairs, with the older bare model names read too."""
        out = []
        for raw in self.about:
            kind, _, ident = raw.partition(":")
            if ident:
                out.append((kind, ident))
            elif kind in ALONE:
                out.append((kind, ""))
            else:  # The field held nothing but model names before it could hold anything else.
                out.append(("model", kind))
        return out

    def about_model(self, ident):
        return ("model", ident) in self.attached()


# Parts of an experiment there is exactly one of, so a file that is about one names no id.
ALONE = ("objective", "measures", "notes")
# Parts there are many of. A file names which one by its id.
MANY = ("stage", "capability", "model", "data", "document", "tool")


class Extra(Part):
    """Something the owner added to a capability that its method does not ask for.

    `to` says what it does. "model" writes it into the question, so the model really reads it.
    "note" only records it, and the page says so. An added part never pretends to do more.
    """

    id: str = Field(pattern=NAME, description="A short name of your choice, used once in this capability.")
    type: Literal["field", "resource", "rule", "step", "metric"] = Field(description="What kind of part it is: a fact, a file, a rule, a step or a measurement.")
    name: str = Field(min_length=1, max_length=120, description="What a person calls it.")
    value: str = Field(default="", max_length=8000, description="Its text. For a resource, the id of a file of this experiment. For a metric, the measurement.")
    to: Literal["model", "note"] = Field(default="note", description="`model` writes it into every question, so the model reads it. `note` only records it.")


class Limit(Part):
    """What must not, or must, be combined with a capability. Checked before a stage starts."""

    about: Literal["training", "model", "capability", "written"] = Field(
        description="What the limit is about. `written` is a limit in your own words, which a person reads and no code checks.")
    says: Literal["only", "never", "needs"] = Field(default="never", description="`only` with these, `never` with these, or `needs` these. Only another capability can be needed.")
    values: list[str] = Field(default_factory=list, max_length=40, description="The ids it names: pipelines, models or capabilities. A written limit has none.")
    why: str = Field(default="", max_length=600, description="The reason. It is shown when the limit stops something.")


class Change(Part):
    """One thing done to the model: a pipeline of the lab and its settings."""

    pipeline: str = Field(max_length=40, description="The id of the pipeline, such as `qlora`.")
    values: dict[str, Any] = Field(default_factory=dict, description="Its settings by name. A setting that is left out keeps its default.")
    why: str = Field(default="", max_length=600, description="Why this was chosen.")


class Capability(Part):
    id: str = Field(pattern=NAME, description="Its id in this experiment. It never changes.")
    kind: str = Field(description="The method that runs it. It never changes.")
    name: str = Field(min_length=1, max_length=120, description="What a person calls it.")
    description: str = Field(default="", max_length=8000, description="What it does in this experiment.")
    expected: str = Field(default="", max_length=4000, description="What should be better with it. Written before it is measured.")
    settings: dict[str, Any] = Field(default_factory=dict, description="The settings of its method, by name. `settings` of its kind in the framework lists them.")
    uses: dict[str, str] = Field(default_factory=dict, description="The files it reads: the role, then the id of a file of this experiment. `needs` of its kind lists the roles.")
    families: list[str] = Field(default_factory=list, max_length=12, description="The ids of its families. Empty means those of its method.")
    extras: list[Extra] = Field(default_factory=list, max_length=60, description="Parts you added that its method does not ask for.")
    limits: list[Limit] = Field(default_factory=list, max_length=20, description="What it must not, or must, be combined with.")
    training: Change | None = Field(default=None, description="How it is also taught to the model. Capabilities of one stage share one training run.")


class Wanted(Part):
    """Something this experiment needs that the lab does not offer yet, or that is not here yet."""

    kind: Literal["model", "data", "capability", "optimization", "other"] = Field(default="other", description="What sort of thing is missing, so the page can point at where it would go.")
    name: str = Field(min_length=1, max_length=200, description="What is needed, in a few words.")
    note: str = Field(default="", max_length=2000, description="Why it is needed, or where to find it. Optional.")
    done: bool = Field(default=False, description="True once it has been sorted out. Nobody but the owner sets this.")


class Explained(Part):
    """What a reader is owed about a number before it counts as evidence.

    The lab's own measures carry this on their card in library/measures/. A line that measures one
    part of an answer or one topic of the questions has no such card, because the part and the
    topic belong to the experiment and the lab invents neither — so the experiment writes it here,
    to the same standard. A number nobody can recalculate is not evidence, whoever defined it.
    """

    formula: str = Field(default="", max_length=3000, description="How it is worked out: plain words first, then the arithmetic.")
    example: str = Field(default="", max_length=3000, description="The same arithmetic on small real numbers, so a reader can follow it.")
    why: str = Field(default="", max_length=2000, description="Why this number is worth taking in this experiment.")
    cost: str = Field(default="", max_length=1000, description="What taking it costs: extra model calls, extra time, or nothing.")
    caution: str = Field(default="", max_length=2000, description="Where it misleads. Every measure has somewhere.")

    def written(self):
        """Has anybody written any of it? An empty one is not shown rather than shown empty."""
        return any((self.formula, self.example, self.why, self.cost, self.caution))


class Line(Part):
    """One line of the scorecard: what is measured, what it means here, and what would be good enough."""

    id: str = Field(pattern=NAME, description="Made from the name when the line is added, and never changed, so that recorded numbers keep pointing at it.")
    name: str = Field(min_length=1, max_length=120, description="What this line is called on the page, in the exported table and in the report.")
    what: str = Field(default="", max_length=600, description="What this line is for in this experiment, in a sentence. Why it is on the card at all.")
    metric: str = Field(pattern=r"^([a-z0-9_]+|(field|group):.{1,80})$", description="A measure of the lab, such as `accuracy`; or one part of an answer, such as `field:reason`; or one topic of the questions, such as `group:limits`. `GET /api/experiments/{key}/measures` lists what this experiment can count.")
    role: Literal["goal", "guard", "info"] = Field(default="goal", description="`goal` carries a score it has to reach and decides whether the experiment worked. `guard` is a line that must not get worse. `info` is reported and decides nothing.")
    target: float | None = Field(default=None, description="The score this line has to reach, as a share. A goal without one cannot be passed or failed. Empty for a line kept for information.")
    lower: bool = Field(default=False, description="True when less is better, as with time, memory and wrong answers.")
    explains: Explained = Field(default_factory=Explained, description="What this line means in the experiment's own words. Filled in for a line the lab has no card for, and it may also be written for one that has: the experiment's words are shown first, because whoever wrote them knows what the number means here.")


class Note(Part):
    """One entry in the record somebody keeps while the work is going on.

    Kept as a list rather than one block of text, because a note is written at a moment and is
    worth reading next to the moment it was written at. An entry is never changed by the lab; the
    person who wrote it decides. `about` points it at the thing it concerns, in the same shape a
    file uses, so a note about a stage can be read on that stage rather than only here.
    """

    id: str = Field(pattern=NAME)
    at: str = Field(description="When it was written, as a date and time.")
    text: str = Field(min_length=1, max_length=20000, description="What it says. Headings, lists and tables work.")
    by: str = Field(default="", max_length=120, description="Who wrote it.")
    about: list[str] = Field(default_factory=list, max_length=20,
                             description='What it concerns, as "kind:id" — stage:two, capability:rules, measures, objective.')  # fmt: skip


class Made(Part):
    """What a stage makes from one model. The names are given before the work starts."""

    source: str = Field(description="The id of the model it is made from. That model is only read and is never changed.")
    model: str = Field(description="The id the new model will have inside this experiment. Given before the work starts, so that what a stage is going to make can be read before it runs.")
    adapter: str | None = Field(default=None, description="The name of the add-on the work will train, when it trains one rather than making a whole model.")


class Attempt(Part):
    """One thing tried in a stage, and what came of it.

    A stage usually takes several goes. Most of them are worth keeping a record of precisely
    because they did not work: knowing that a setting was already tried, on which model, and what
    it did, is what stops the same ground being covered twice and is what a report has to show.
    An attempt is never deleted by the lab; the person who made it decides.
    """

    id: str = Field(pattern=NAME, description="Given by the lab when the attempt is written down.")
    at: str = Field(description="When it was written down.")
    what: str = Field(min_length=1, max_length=2000, description="What was tried, in words.")
    model: str = Field(default="", max_length=80, description="The id of the model it was tried on, if it was one.")
    pipeline: str = Field(default="", max_length=40, description="The id of the operation used, if any.")
    values: dict[str, Any] = Field(default_factory=dict, description="The settings it was tried with, by name.")
    found: str = Field(default="", max_length=4000, description="What happened, measured or observed.")
    outcome: Literal["open", "kept", "dropped"] = Field(default="open", description="`open` while it is being judged, then `kept` or `dropped`. A dropped attempt is never deleted by the lab.")
    tests: list[str] = Field(default_factory=list, max_length=40, description="The ids of the scored tests that belong to this attempt.")


class Stage(Part):
    """One step of an experiment, with everything that belongs to it."""

    id: str = Field(pattern=NAME, description="Made from the name when the stage is added, and never changed afterwards, so that tests and models made in it keep pointing at it.")
    name: str = Field(min_length=1, max_length=120, description="What this stage is called. Shown everywhere it appears.")
    # What this stage is for. The field is called goal because that is what it was called when
    # the first experiments were written and renaming it would break them; everywhere a person
    # can read it, it is the stage's objective.
    goal: str = Field(default="", max_length=2000, description="The objective of this stage: what you want to know by the end of it.")
    # What this stage has to work inside, and the rules it holds itself to while it runs. The
    # experiment has the same two for itself; these are the ones that apply to this step only,
    # such as a card that cannot hold the unquantized model, or a rule that the final test is
    # not opened twice. Both are written in the owner's own words.
    constraints: list[Item] = Field(default_factory=list, max_length=20, description="What this stage has to work inside, each with a `name` and a `note`.")
    rules: list[Item] = Field(default_factory=list, max_length=20, description="Rules this stage holds itself to while it runs, each with a `name` and a `note`.")
    # An instruction sent with every question of this stage only, added after the experiment's
    # own. Empty means the stage asks exactly what the rest of the experiment asks, which is
    # what makes two stages comparable, so anything written here is shown as a difference.
    instructions: str = Field(default="", max_length=8000, description="Anything said to the model in this stage only, after the experiment's own instruction. Usually empty: two stages that say different things are not measuring the same question.")
    models: list[str] = Field(default_factory=list, max_length=8, description="The id of the model this stage works on. One, so that a result belongs to one model.")
    compare: str | None = Field(default=None, max_length=64, description="The id of the stage this one's result is read against. Empty means it stands alone.")
    unchanged: bool = Field(default=False, description="True means the model is measured exactly as it is. Said on purpose, so that nothing-yet and nothing-at-all stay apart.")
    changes: list[Change] = Field(default_factory=list, max_length=8, description="What is done to the model itself, in order. Each names a `pipeline` and its `values`.")
    precision: Literal["bf16", "int8", "nf4"] = Field(default="bf16", description="How the model is loaded for the tests. bf16 is the original; int8 and nf4 use less memory and can change answers.")
    capabilities: list[str] = Field(default_factory=list, max_length=60, description="The ids of the capabilities switched on in this stage. Empty means the model is asked on its own.")
    practice: str | None = Field(default=None, max_length=64, description="The id of the question set it practises on. Its answers may be read as often as you like.")
    final: str | None = Field(default=None, max_length=64, description="The id of the question set of its final test. Opened once, and never used for tuning.")
    makes: list[Made] = Field(default_factory=list, max_length=8, description="What this stage produced. Written by the lab, not by a person.")
    jobs: list[str] = Field(default_factory=list, max_length=200, description="The ids of the work this stage started. Written by the lab.")
    result: str = Field(default="", max_length=8000, description="What was learnt: what the numbers mean for what this stage set out to do.")
    failed: str = Field(default="", max_length=8000, description="What was tried and did not work, in summary, so nobody tries it a second time.")
    # Every go at this stage, kept or not. `failed` says it in a sentence; this says it one by one.
    tried: list[Attempt] = Field(default_factory=list, max_length=200, description="Every go at this stage, kept or dropped. Added one at a time through its own address.")
    done: dict[str, Any] | None = Field(default=None, description="When the stage was finished, with the fingerprints of that moment, so it is clear what the experiment looked like then. Written by *Finish this stage*.")


class Experiment(Part):
    """One experiment: a folder of its own, and everything in it.

    Every field here is one a person fills in through a form, or one the lab writes itself. Which
    is which, and the form behind each, is in `docs/guides/BY-HAND.md`, and `tests/test_byhand.py`
    fails if a field is added here that nobody can reach. The words on each field are the ones the
    API reference serves, so they are written once, here, beside what they describe.
    """

    id: str = Field(pattern=ID, description="Given out by the lab when the folder is made, and never changed: EXP-000, EXP-001, and so on.")
    name: str = Field(min_length=1, max_length=120, description="What to call it. It can be changed at any time; the folder keeps its first name so nothing pointing at the experiment breaks.")
    goal: Literal["measure", "compare", "capability", "optimize", "train", "open"] = Field(default="open", description="What kind of work this is. It sets the icon and the wording and nothing else. `GET /api/kinds` says what each means.")
    status: Literal["draft", "active", "concluded", "archived"] = Field(default="draft", description="How far along it is: `draft` while being set up, `active` while being worked on, `concluded` once the question has an answer, `archived` when it is out of the way.")
    description: str = Field(default="", max_length=8000, description="What this experiment is, in a sentence or two. It is the line shown at the top of every one of its pages, so it is written for somebody who has never seen it.")
    question: str = Field(default="", max_length=4000, description="What it wants to find out, written so that a result could answer it yes or no.")
    expectation: str = Field(default="", max_length=4000, description="What is expected to happen, written before anything is measured. This is the sentence that stops a surprising result being rewritten afterwards as the thing that was expected all along.")
    objective: str = Field(default="", max_length=20000, description="The objective in full, in Markdown: what is being done to the model, why, by which methods, and what would count as having answered the question. The three fields above are the short form that fits on a card; this is the part somebody actually reads.")
    created: str = Field(default="", description="When the folder was made. Written by the lab.")
    updated: str = Field(default="", description="When anything in the definition last changed. Written by the lab on every save.")
    models: list[str] = Field(default_factory=list, max_length=40, description="The ids of the untouched models it starts from. They are only ever read; anything done to one makes a new copy inside this experiment.")
    optimizations: list[str] = Field(default_factory=list, max_length=40, description="The ids of the ways of making a model smaller or faster this experiment means to try. A list of intentions: nothing runs until it is started.")
    plugin: str | None = Field(default=None, pattern=r"^[a-z_][a-z0-9_]{0,39}$", description="The file in this experiment's `plugins/` folder that says how it asks its questions and marks the answers. Empty means the lab's own task, which reads this experiment's files.")
    allowed: list[str] = Field(default_factory=list, max_length=200, description="The shared capability kinds handed over to this experiment. Kept up to date as capabilities are added, so nothing of the lab's is ever offered to an experiment in silence. Kinds in the experiment's own `extensions/` folder are always its own and are never listed here.")
    task: Task = Field(default_factory=Task, description="How every question is asked and how every answer is marked. Every number anywhere in this experiment comes from it.")
    success: Success = Field(default_factory=Success, description="What would count as success, decided before the first run: which measurement settles it, the lowest result that still counts, the result being aimed at, and how much may be lost.")
    constraints: list[Item] = Field(default_factory=list, max_length=40, description="What this experiment cannot do anything about: the hardware it runs on, the data it may use, the time it has. A reader who does not know these reads every result as though it could have been done any other way.")
    tradeoffs: list[Item] = Field(default_factory=list, max_length=40, description="What is being given up to get something else, decided in advance and in the open: accuracy for size, recall for precision, a slower answer for a checkable one.")
    designs: list[Design] = Field(default_factory=list, max_length=60, description="Capability kinds this experiment defined for itself, from a described method or from nothing. They are its own, exactly like the Python in its `extensions/` folder, and no other experiment sees one until its owner shares it.")
    capabilities: list[Capability] = Field(default_factory=list, max_length=60, description="What this experiment puts around a model or teaches into it, each with its own settings and the files it reads. Each one is switched on and off by itself, which is the only way to measure what it adds.")
    resources: list[Resource] = Field(default_factory=list, max_length=500, description="Every file this experiment holds, with its kind, its checksum and where it came from. Written as files are added; a file is never listed here until it has passed the check for its kind.")
    wanted: list[Wanted] = Field(default_factory=list, max_length=100, description="Things this experiment needs that the lab does not offer yet. They stay on the page until they are done, so nothing is quietly forgotten.")
    stages: list[Stage] = Field(default_factory=list, max_length=40, description="The work, in the order it is done. A stage takes a model, changes one thing about it or nothing at all, asks the same questions, and keeps its result so it can be held against the stage before it.")
    scorecard: list[Line] = Field(default_factory=list, max_length=40, description="What this experiment will be judged by, written down before anything is measured. Without it, whichever number came out well becomes the headline.")
    notes: str = Field(default="", max_length=40000, description="The old single block of notes. Kept so nothing written before is lost, and shown as the first entry of the record. Nothing writes to it any more; use `entries`.")
    entries: list[Note] = Field(default_factory=list, max_length=500, description="The running record: dated notes, each keeping who wrote it and which stage or capability it is about. A note is added to the record and never replaces the one before it. Added one at a time through `POST /api/experiments/{key}/notes`.")
    conclusion: str = Field(default="", max_length=20000, description="The answer to the question, written once there is one. Printed in the report.")
    local_only: bool = Field(default=False, description="True keeps everything in this experiment on this computer: the connected assistant is refused anything from it.")
    plan_lock: dict[str, Any] | None = Field(default=None, description="Written the moment the final test set is first opened, so that any later change to the objective is shown in the report. Written by the lab.")

    def resource(self, key):
        found = next((r for r in self.resources if r.id == key), None)
        if not found:
            raise ValueError(f"{self.id} has no resource called {key}")
        return found

    def marking(self, key):
        """How a question set is asked and marked: its own way, or the way of the experiment."""
        own = next((r.marking for r in self.resources if r.id == key), None)
        return own or self.task

    def of(self, *kinds):
        return [r for r in self.resources if r.kind in kinds]


class Dumper(yaml.SafeDumper):
    pass


Dumper.add_representer(
    str,
    lambda d, text: d.represent_scalar(
        "tag:yaml.org,2002:str", text, style="|" if "\n" in text else None
    ),
)


_FOLDERS = (None, {})  # (what the experiments directory looked like, the folders it held)


def folders():
    """Every experiment folder, by ID.

    Asked very often: anything that names an experiment comes through here, which on one page is
    over a hundred times. Walking the directory each time is most of what that page costs, so the
    answer is kept until the directory itself changes. Adding, renaming or removing an experiment
    changes the directory's own timestamp, which is what is compared.
    """
    global _FOLDERS
    root = paths.EXPERIMENTS
    try:
        stat = root.stat()
        seen = (stat.st_mtime_ns, stat.st_size)
    except OSError:
        _FOLDERS = (None, {})
        return {}
    if _FOLDERS[0] == seen:
        return _FOLDERS[1]
    found = {}
    for file in sorted(root.glob("exp-*/experiment.yaml")):
        number = re.match(r"exp-(\d{3,})-", file.parent.name + "-")
        if number:
            found[f"EXP-{number[1]}"] = file.parent
    _FOLDERS = (seen, found)
    return found


def folder(key):
    found = folders().get(key)
    if not found:
        raise KeyError(key)
    return found


def load(key):
    return Experiment.model_validate(copy.deepcopy(parsed((folder(key) / "experiment.yaml").read_text("utf8"))))


@lru_cache(64)
def parsed(text):
    """Reading YAML is slow, and one page asks for the same experiment dozens of times. The text itself is the
    key, so a change made anywhere is always seen. The result is shared: copy it before use."""
    return yaml.safe_load(text)


def write(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_name(f".{path.name}.{os.getpid()}.{threading.get_ident()}.tmp")
    temp.write_text(text, encoding="utf8", newline="\n")
    for wait in (0.02, 0.05, 0.1, 0.2, 0.4, 0.8, None):
        try:
            return os.replace(temp, path)
        except PermissionError:  # On Windows another program may hold the file for a moment.
            if wait is None:
                temp.unlink(missing_ok=True)
                raise
            time.sleep(wait)


KEPT_HERE = "# This experiment is marked to stay on this computer. The lab wrote this file.\n*\n"


def save(experiment):
    experiment.updated = now()
    # Validate again, so an invalid change can never reach the file.
    clean = Experiment.model_validate(experiment.model_dump())
    text = yaml.dump(clean.model_dump(), Dumper=Dumper, sort_keys=False, allow_unicode=True, width=100)
    write(folder(clean.id) / "experiment.yaml", text)
    # Git leaves a folder out when it says so itself. Without this, a private experiment could be published by a push.
    private = folder(clean.id) / ".gitignore"
    if clean.local_only:
        write(private, KEPT_HERE)
    elif private.is_file() and private.read_text("utf8") == KEPT_HERE:
        private.unlink()
    return clean


def slug(name):
    text = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:40].strip("-")
    return text or "experiment"


LAYOUT = {
    "data": "Question sets, tables and training rows. Added through the app or ./start.sh experiment add.",
    "knowledge": "Graphs, rules, vocabularies, ontologies and answer formats.",
    "documents": "Papers, notes and anything a capability reads as text.",
    "extensions": "This experiment's own capabilities, in Python. No other experiment can see them.",
    "plugins": "How this experiment asks and grades, when files cannot say it. Choose one on the Capabilities tab.",
    "tests": "This experiment's own tests. ./start.sh check runs them with the rest.",
}

GUIDE = """# {name}

`{key}`. Everything in this folder belongs to this experiment alone. Nothing here is shared with
another experiment unless you say so.

| Folder | What goes in it |
|---|---|
{rows}

`experiment.yaml` is the definition: the question, the models, the capabilities and every file that
has been checked in. Change it through the app or `./start.sh experiment`, never by hand.

## Writing code for this experiment

A capability of your own goes in `extensions/<id>.py`. A worked example and the full method list are
in [docs/EXTENDING.md](../../docs/EXTENDING.md). The file is read again whenever you change it, and
one that will not load is named on this experiment's page instead of being dropped.

If files cannot describe how this experiment asks or grades, write `plugins/<name>.py`, end it with
`TASK = YourClass`, and choose it on the Capabilities tab.

Put a test beside either one in `tests/`.
"""


def guide(experiment):
    """The README that says what belongs where. Written once, when the experiment is made."""
    rows = "\n".join(f"| `{name}/` | {what} |" for name, what in LAYOUT.items())
    return GUIDE.format(name=experiment.name, key=experiment.id, rows=rows)


def create(**fields):
    """Reserve the next ID, make the folder and write the first definition.

    Every folder an experiment may use is made at once, each one explained in the README, so an
    engineer opening a new experiment can see where their own files and code go.
    """
    with guard:
        taken = [int(k.split("-")[1]) for k in folders()]
        number = max(taken, default=-1) + 1
        fields["id"] = f"EXP-{number:03d}"
        experiment = Experiment.model_validate({**fields, "created": now(), "updated": now()})
        home = paths.EXPERIMENTS / f"exp-{number:03d}-{slug(experiment.name)}"
        home.mkdir(parents=True)
        (home / "experiment.yaml").touch()
        for name in LAYOUT:
            (home / name).mkdir(exist_ok=True)
        write(home / "README.md", guide(experiment))
        return save(experiment)


def listing():
    rows = []
    for key in folders():
        try:
            rows.append(load(key))
        except (ValueError, yaml.YAMLError) as e:
            rows.append(Experiment(id=key, name=f"Cannot be read: {str(e)[:80]}", status="draft"))
    return rows


# What a person may change through the page or through the API. A field of the experiment that is
# not here is refused, which is the right default: `id`, what a stage produced, and the lock taken
# when the final test was opened are not somebody's to edit. But a field left out by accident is a
# form that silently cannot save, so tests/test_store.py checks this list against the model and
# names anything new that has not been decided either way.
EDITABLE = {
    "name", "goal", "status", "question", "expectation", "objective", "models", "optimizations",
    "task", "success", "capabilities", "notes", "conclusion", "local_only", "description",
    "wanted", "allowed", "plugin", "designs", "stages", "scorecard", "constraints", "tradeoffs",
}  # fmt: skip
# Deliberately not editable, and why. Together with EDITABLE this has to name every field of an
# experiment, so that adding one forces a decision rather than leaving a form that cannot save.
FIXED = {
    "id": "given when the experiment is made, and everything else refers to it",
    "created": "when it was made",
    "resources": "files are added and removed through their own addresses, not by sending a list",
    "entries": "notes are written one at a time through their own addresses",
    "plan_lock": "taken by the lab when the final test is opened",
    "updated": "set by the lab every time anything is saved",
}  # fmt: skip


def update(key, changes):
    unknown = set(changes) - EDITABLE
    if unknown:
        raise ValueError("Cannot be edited: " + ", ".join(sorted(unknown)))
    with guard:
        current = load(key).model_dump()
        return save(Experiment.model_validate({**current, **changes}))


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def locate(experiment, resource):
    """The resource's file, never outside its experiment."""
    home = folder(experiment.id).resolve()
    path = (home / resource.path).resolve()
    if home not in path.parents:
        raise ValueError(f"{resource.name}: path leaves the experiment folder")
    if not path.is_file():
        raise ValueError(f"{resource.name}: file is missing")
    return path


def unique(name, taken):
    base = re.sub(r"[^a-zA-Z0-9_-]+", "-", name).strip("-_")[:48] or "item"
    key, n = base, 2
    while key in taken:
        key, n = f"{base}-{n}", n + 1
    return key


def lock_plan(key, run):
    """Record the question and the target the first time the final test is opened."""
    with guard:
        experiment = load(key)
        if experiment.plan_lock is None:
            experiment.plan_lock = dict(at=now(), run=run, **plan(experiment))
            save(experiment)


def plan(experiment):
    keep = experiment.model_dump(include={"question", "expectation", "success", "task"})
    own = {r.id: r.marking.model_dump() for r in experiment.resources if r.marking and r.split == "test"}
    if own:
        keep["marking"] = own
    if experiment.scorecard:
        keep["scorecard"] = [x.model_dump() for x in experiment.scorecard]
    return dict(plan=keep, hash=hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest())


def plan_changed(experiment):
    lock = experiment.plan_lock
    return bool(lock) and lock["hash"] != plan(experiment)["hash"]
