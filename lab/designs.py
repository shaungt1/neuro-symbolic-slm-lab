"""A capability an experiment defines for itself.

The lab ships a small number of capability kinds as code. That can never cover neuro-symbolic work,
because a method is a shape with choices, not a fixed thing: the same knowledge graph is a dozen
different capabilities depending on what it reads, how far it walks, and what it writes into the
prompt. A design is how an engineer says what their method is, without writing Python first.

A design is built either from a described method in the catalogue, which pre-fills its properties and
the files it needs, or from nothing, by choosing a shape and writing the properties out. Either way
it belongs to the experiment that made it, is offered to no other experiment, and can be handed to
the shared set only by the owner.

What the lab does with a design depends on its shape. Some shapes the lab can run straight from the
design, with no code at all. The rest get a starter file in the experiment's own extensions folder,
with the properties and the files already wired, for the logic to be written into.
"""

from typing import Any, Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from . import catalogue, paths, resources


class Part(BaseModel):
    """The same strictness every stored part of an experiment has: no unknown fields."""

    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)

# Shapes the lab can run from the design alone. Every other shape needs code, and says so.
RUNS_ITSELF = ("context-provider", "measure")

# What each shape is, in the words an engineer uses, and whether the lab can run it unaided.
SHAPES = {
    "context-provider": "Puts your files into the prompt. The lab runs this one from the design.",
    "measure": "Changes nothing about the answer. Scores or marks it. The lab runs this one.",
    "translator": "Turns the question into a structured form before the model sees it.",
    "engine": "A solver or rule engine works out the answer, or part of it.",
    "verifier": "Checks the finished answer against your rules and reports what failed.",
    "controller": "Decides what happens next: retry, ask again, route elsewhere.",
    "decoder": "Restricts or steers which words the model may produce.",
    "activation-hook": "Reaches into the hidden states while the model runs.",
    "trainer": "Changes the weights by training on your examples.",
    "learner": "Learns the symbols, rules or graph from your data.",
    "data-maker": "Makes training or test data from what you already have.",
    "module": "A part added to the network itself.",
    "model-operation": "Rewrites the weights: prune, merge, arrange, quantize.",
    "runtime": "How the finished model is served.",
    "packager": "Bundles the model with everything it needs to leave the lab.",
}

PROPERTY_KINDS = ("text", "number", "choice", "flag")
STAGES = ("prompt", "generation", "verification", "repeat", "evaluation", "routing", "tool", "training")

# Which stage each shape runs in, unless the design says otherwise.
STAGE_OF = {
    "context-provider": "prompt", "translator": "prompt", "engine": "verification",
    "verifier": "verification", "controller": "repeat", "decoder": "generation",
    "activation-hook": "generation", "trainer": "training", "learner": "training",
    "data-maker": "training", "module": "generation", "model-operation": "training",
    "runtime": "generation", "packager": "training", "measure": "evaluation",
}  # fmt: skip

# Where a shape acts, so a design made from nothing still answers "does this touch the model?"
PLACE_OF = {
    "context-provider": "context", "translator": "context", "engine": "loop", "verifier": "output",
    "controller": "loop", "decoder": "decoding", "activation-hook": "activations",
    "trainer": "weights", "learner": "data", "data-maker": "data", "module": "architecture",
    "model-operation": "weights", "runtime": "output", "packager": "output", "measure": "evaluation",
}  # fmt: skip


class Property(Part):
    """One choice the engineer can make about this capability, and the value it has now."""

    name: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$", description="Its name in the code: small letters, digits and underscores.")
    label: str = Field(min_length=1, max_length=120, description="What the form calls it.")
    kind: Literal["text", "number", "choice", "flag"] = Field(default="text", description="What it holds. A `flag` is on or off.")
    value: Any = Field(default=None, description="The value it starts with.")
    options: list[str] = Field(default_factory=list, max_length=40, description="What can be chosen. A `choice` needs at least one.")
    low: float | None = Field(default=None, description="The smallest number allowed.")
    high: float | None = Field(default=None, description="The largest number allowed.")
    help: str = Field(default="", max_length=600, description="One or two sentences that explain it.")


class Slot(Part):
    """One kind of file this capability reads. `many` accepts several at once."""

    role: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$", description="Its name in the code, and in `uses` of a capability.")
    label: str = Field(min_length=1, max_length=120, description="What the form calls it.")
    kind: str = Field(description="The kind of file. `files` of the shapes lists them.")
    many: bool = Field(default=False, description="Several files can be given at once.")
    required: bool = Field(default=True, description="The capability is not ready without it.")
    why: str = Field(default="", max_length=600, description="What the file is for.")


class Design(Part):
    """A capability this experiment defined. Private to it until its owner shares it."""

    id: str = Field(pattern=r"^[a-z][a-z0-9_]{0,39}$", description="Its id. It never changes, because capabilities point at it.")
    name: str = Field(min_length=1, max_length=120, description="What a person calls it.")
    shape: str = Field(description="What sort of thing it is. `shapes` lists them, and says which run with no code.")
    family: str = Field(default="universal", description="The family of methods it belongs to. `families` of the shapes lists them.")
    place: str = Field(default="context", description="Where on the model it acts. `places` of the shapes lists them.")
    stage: str = Field(default="prompt", description="When it runs. `stages` of the shapes lists them.")
    source: str = Field(default="", max_length=120, description="The described method it started from.")
    # What it is, for the information icon. R12 asks for all of this, so the form asks for all of it.
    simple: str = Field(default="", max_length=2000, description="What it is, for somebody without technical knowledge.")
    what: str = Field(default="", max_length=4000, description="What it is, exactly.")
    how: str = Field(default="", max_length=4000, description="How it works, step by step.")
    why: str = Field(default="", max_length=2000, description="Why it should help.")
    example: str = Field(default="", max_length=4000, description="One example.")
    limits: str = Field(default="", max_length=2000, description="Where it fails.")
    cost: str = Field(default="", max_length=2000, description="What it costs in time, memory and model calls.")
    proof: str = Field(default="", max_length=2000, description="How you would know that it helps.")
    properties: list[Property] = Field(default_factory=list, max_length=40, description="The choices somebody can make about it. Each becomes a setting.")
    slots: list[Slot] = Field(default_factory=list, max_length=20, description="The files it reads.")
    measures: list[str] = Field(default_factory=list, max_length=20, description="The names of the numbers you want out of it.")
    shared: bool = Field(default=False, description="The owner handed it to every experiment.")

    def runs_itself(self):
        return self.shape in RUNS_ITSELF

    def check(self):
        """Everything wrong with this design, in words. Empty means it can be registered."""
        wrong = []
        if self.shape not in SHAPES:
            wrong.append(f"{self.shape} is not a shape. Choose one of: {', '.join(SHAPES)}")
        if self.family not in catalogue.FAMILIES:
            wrong.append(f"{self.family} is not a family of methods")
        if self.place not in catalogue.PLACES:
            wrong.append(f"{self.place} is not a place on the model")
        if self.stage not in STAGES:
            wrong.append(f"{self.stage} is not a stage of a run")
        for s in self.slots:
            if s.kind not in resources.KINDS:
                wrong.append(f"{s.role}: {s.kind} is not a kind of file")
        for p in self.properties:
            if p.kind == "choice" and not p.options:
                wrong.append(f"{p.name}: a choice needs at least one option")
        if len({s.role for s in self.slots}) != len(self.slots):
            wrong.append("Two files cannot share a role")
        if len({p.name for p in self.properties}) != len(self.properties):
            wrong.append("Two properties cannot share a name")
        return wrong


# --- Starting points


def blank(shape, name="", key=""):
    """An empty design of one shape, with the stage and place that shape implies."""
    if shape not in SHAPES:
        raise ValueError(f"{shape} is not a shape. Choose one of: {', '.join(SHAPES)}")
    return Design(
        id=key or "my_" + shape.replace("-", "_"), name=name or "My " + shape.replace("-", " "),
        shape=shape, place=PLACE_OF[shape], stage=STAGE_OF[shape],
    )  # fmt: skip


def split(option):
    """A catalogue customize line, "name: what it is (range)", as (label, help)."""
    label, _, rest = option.partition(":")
    return label.strip()[:120] or option[:120], rest.strip()[:600]


def slug(text, fallback):
    out = "".join(c if c.isalnum() else "_" for c in text.lower()).strip("_")
    out = "_".join(filter(None, out.split("_")))[:40]
    return out if out and out[0].isalpha() else fallback


def from_catalogue(ident, taken=()):
    """A design pre-filled from a described method: its properties, its files, its documentation.

    Nothing here is invented. Every field is the catalogue's own words, so the engineer edits a
    real description instead of an empty form, and the information icon says where it came from.
    """
    entry = catalogue.by_id(ident)
    if not entry:
        raise KeyError(ident)
    shape = entry["template"] if entry["template"] in SHAPES else "context-provider"
    used, properties = set(), []
    for option in entry.get("customize", []):
        label, help = split(option)
        name = slug(label, f"option_{len(properties) + 1}")
        if name in used:
            name = f"{name}_{len(properties) + 1}"
        used.add(name)
        properties.append(Property(name=name, label=label, kind="text", help=help))
    ident_key = slug(entry["id"], "my_method")
    while ident_key in taken:
        ident_key = (ident_key + "_2")[:40]
    return Design(
        id=ident_key, name=entry["name"][:120], shape=shape, family=entry["family"],
        place=entry["attaches"][0] if entry.get("attaches") else PLACE_OF[shape],
        stage=STAGE_OF[shape], source=entry["id"], simple=entry.get("simple", "")[:2000],
        what=entry.get("what", "")[:4000], how=entry.get("how", "")[:4000],
        why=entry.get("why", "")[:2000], example=entry.get("example", "")[:4000],
        limits=str(entry.get("limits", ""))[:2000], cost=str(entry.get("cost", ""))[:2000],
        properties=properties,
        # The catalogue says what a method needs in a sentence, not as file kinds. The engineer
        # chooses the kinds, so the sentence is carried as the reason rather than guessed at.
        slots=[Slot(role="data", label="What it reads", kind="other", required=False,
                    why=entry.get("needs", "")[:600])],
    )  # fmt: skip


# --- Running a design the lab understands


def lines(value, limit):
    """Any parsed file as prompt lines: rows, a mapping, a list or text."""
    if value is None:
        return []
    if isinstance(value, str):
        return [t for t in (line.rstrip() for line in value.splitlines()) if t][:limit]
    if isinstance(value, dict):
        return [f"{k}: {written(v)}" for k, v in list(value.items())[:limit]]
    if isinstance(value, (list, tuple)):
        return [written(v) for v in value[:limit]]
    return [written(value)][:limit]


def written(value):
    if isinstance(value, dict):
        return ", ".join(f"{k} {written(v)}" for k, v in value.items())
    if isinstance(value, (list, tuple)):
        return ", ".join(written(v) for v in value)
    return str(value)


def runner(design):
    """The class that runs this design, for the shapes the lab can run on its own."""
    from .capabilities import Bound

    if design.shape == "measure":

        class Measured(Bound):
            """Nothing is added to the prompt. The design records what to look at."""

        return Measured

    class Context(Bound):
        """Writes the experiment's own files into the prompt, under the headings it chose."""

        def prompt(self, case):
            limit = int(self.settings.get("limit") or 60)
            heading = self.settings.get("heading")
            out = []
            for slot in design.slots:
                got = lines(self.files.get(slot.role), limit)
                if got:
                    out.append("\n".join(([slot.label + ":"] if slot.label else []) + got))
            text = "\n\n".join(out)
            return f"{heading}\n{text}" if heading and text else text

    return Context


def kind_of(design, owner):
    """One design as a capability kind, in the shape the registry and the pages already use."""
    return dict(
        id=design.id, name=design.name, where=where_of(design.place),
        summary=design.simple or design.what or f"A {design.shape} this experiment defined.",
        how=design.how or SHAPES.get(design.shape, ""),
        needs=[dict(role=s.role, kind=s.kind, why=s.why, required=s.required) for s in design.slots],
        settings=[
            dict(name=p.name, label=p.label, kind=p.kind, default=p.value, options=p.options,
                 low=p.low, high=p.high, help=p.help,
                 **{k: v for k, v in (("min", p.low), ("max", p.high)) if v is not None})
            for p in design.properties
        ],
        status="ready" if design.runs_itself() else "code", stage=design.stage, order=50,
        runtime=None, proof=design.proof, pipelines=[], owner=owner, design=design.model_dump(),
    )  # fmt: skip


def where_of(place):
    """The place a design acts on, as one of the four words the pages group capabilities by."""
    if place in ("weights", "architecture", "activations", "objective", "data"):
        return "inside"
    if place == "evaluation":
        return "measure"
    if place in ("decoding", "loop"):
        return "both"
    return "around"


def register(designs, kinds, classes, owner):
    """Add an experiment's designs to the kinds and classes it owns. Returns what would not load.

    A design whose id a file in the extensions folder already registered is skipped without a word:
    that file is the written-out form of the design, so the code is the capability from then on.
    """
    problems, seen = [], set()
    for design in designs:
        if design.id in seen:
            problems.append(f"{design.id}: two capabilities of this experiment share that name")
            continue
        seen.add(design.id)
        if wrong := design.check():
            problems.append(f"{design.id}: " + ". ".join(wrong))
        elif design.id not in kinds:
            kinds[design.id] = kind_of(design, owner)
            if design.runs_itself():
                classes[design.id] = runner(design)
    return problems


# --- A starter file, for the shapes that need code


STARTER = '''"""{name} — {shape}, defined in {key}.

{simple}

How it is meant to work:
{how}

This file belongs to {key} alone. No other experiment can see it or borrow it.
The properties and files below come from the design, so only the logic is left to write.
"""

from lab.capabilities import Bound, add, need, setting


@add(
    "{id}", "{name}", "{where}",
    "{summary}",
    "{how_line}",
    [{needs}],
    [{settings}],
    stage="{stage}", proof="{proof}",
)  # fmt: skip
class {cls}(Bound):
    """{name}.

    Read this experiment's files with self.files["<role>"], and its properties with
    self.settings["<name>"]. Fill in the method below and delete the ones you do not use.
    """

{body}
'''

BODIES = {
    "prompt": '''    def prompt(self, case):
        """Text added to the question. Return an empty string to add nothing."""
        raise NotImplementedError("Write what this adds to the prompt")
''',
    "verification": '''    def after(self, case, prediction):
        """What your code found out about the finished answer. The answer is never edited."""
        raise NotImplementedError("Write the check this performs")
''',
    "evaluation": '''    def after(self, case, prediction):
        """What to record about this answer when the run is scored."""
        raise NotImplementedError("Write what this measures")
''',
}


def quoted(text, length=200):
    return text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", " ").strip()[:length]


def starter(design, key):
    """The Python file for a design the lab cannot run on its own, ready to be filled in."""
    needs = ", ".join(
        f'need("{s.role}", "{s.kind}", "{quoted(s.why or s.label)}", required={s.required})'
        for s in design.slots
    )
    # The whole property goes along. A choice without its options cannot be shown or checked later.
    settings = ", ".join(
        f'setting("{p.name}", "{quoted(p.label, 120)}", "{p.kind}"'
        + "".join(f", {k}={v!r}" for k, v in dict(options=p.options or None, min=p.low, max=p.high,
                                                  default=p.value).items() if v is not None) + ")"
        for p in design.properties
    )  # fmt: skip
    return STARTER.format(
        name=design.name, shape=design.shape, key=key, simple=design.simple or "No description yet.",
        how=design.how or SHAPES.get(design.shape, ""), id=design.id,
        where=where_of(design.place), summary=quoted(design.simple or design.name),
        how_line=quoted(design.how or SHAPES.get(design.shape, "")), needs=needs,
        settings=settings, stage=design.stage, proof=quoted(design.proof),
        cls="".join(w.capitalize() for w in design.id.split("_")) or "Designed",
        body=BODIES.get(design.stage, BODIES["prompt"]),
    )  # fmt: skip


# --- Handing a design to every experiment, and taking it back


def shared_file(ident):
    return paths.TEMPLATES / f"{ident}.yaml"


def templates():
    """Every design an owner handed to the whole lab, and what would not load, in words."""
    out, problems = [], []
    if not paths.TEMPLATES.is_dir():
        return out, problems
    for file in sorted(paths.TEMPLATES.glob("*.yaml")):
        try:
            design = Design.model_validate(yaml.safe_load(file.read_text("utf-8")))
            if wrong := design.check():
                raise ValueError(". ".join(wrong))
            out.append(design)
        except Exception as e:  # One bad template must never stop the lab from starting.
            problems.append(f"templates/{file.name}: {type(e).__name__}: {e}")
    return out, problems


def hand_over(design, came_from):
    """Write a design into the shared set, so every experiment may be handed it.

    The file records which experiment it came from, because a capability that leaves its experiment
    stops being that experiment's evidence and becomes the lab's.
    """
    if wrong := design.check():
        raise ValueError(". ".join(wrong))
    file = shared_file(design.id)
    if file.exists():
        raise ValueError(f"{design.name} is already shared. Take it back first to replace it")
    paths.TEMPLATES.mkdir(parents=True, exist_ok=True)
    out = design.model_dump() | dict(shared=True)
    header = (
        f"# {design.name}\n"
        f"# Handed to every experiment from {came_from}. Delete this file to take it back.\n"
        f"# Any experiment may now be handed it; none is handed it without a record in its own file.\n"
    )
    file.write_text(header + yaml.dump(out, sort_keys=False, allow_unicode=True, width=100), encoding="utf-8")
    return file


def take_back(ident):
    file = shared_file(ident)
    if not file.exists():
        raise ValueError(f"{ident} is not a shared capability")
    file.unlink()
    return file
