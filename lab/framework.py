"""How capabilities are classified, what runs each one, and what must not be combined.

`framework.json` holds the words: families, templates, methods and an explanation of every shared
kind. This file joins them with what is really there: the class that runs a kind, the file that
class is in, and whether it belongs to the lab or to one experiment. A name in the JSON file never
makes something run. Only a class or a pipeline does.
"""

import inspect
import json
from functools import lru_cache
from pathlib import Path

from . import capabilities, designs, pipelines, resources

FILE = Path(__file__).with_name("framework.json")
# What a design made from a described method is called here, by the family of the catalogue it came from.
FAMILY_OF = dict(
    translate="neuro-symbolic", knowledge="knowledge", logic="neuro-symbolic", uncertainty="metacognitive", training="adaptation",
    inside="architectural", decoding="inference", loops="inference", verify="neuro-symbolic", induce="neuro-symbolic",
    world="multimodal", universal="inference", optimize="optimization",
)  # fmt: skip
METHOD_OF = dict(prompt="prompt", generation="decoding", verification="checking", repeat="voting", evaluation="pairs",
                 routing="tools", tool="tools", training="training")  # fmt: skip
STATES = {
    "blocked": ("Not ready", "Something it needs is still missing."),
    "code": ("Needs a program", "It is described, but nothing runs it yet."),
    "training": ("Runs as training", "It changes the model in a stage. Nothing is switched on in Chat."),
    "ready": ("Ready", "Everything it needs is there. It has not been measured yet."),
    "tested": ("Measured", "At least one finished test used it."),
}


@lru_cache(maxsize=1)
def data():
    return json.loads(FILE.read_text("utf8"))


def by_id(part):
    return {x["id"]: x for x in data()[part]}


def classify(spec):
    """Family, approach, template and method of any kind, also one that an experiment made itself."""
    if found := data()["kinds"].get(spec["id"]):
        return dict(found, known=True)
    design, method = spec.get("design"), METHOD_OF.get(spec["stage"], "prompt")
    template = by_id("methods")[method]["template"]
    family = "neuro-symbolic"
    if design:
        template = next((t["id"] for t in data()["templates"] if design["shape"] in t["shapes"]), template)
        family = FAMILY_OF.get(design["family"], family)
        method = next((m["id"] for m in data()["methods"] if m["template"] == template), method) if design["shape"] not in (
            "context-provider", "measure") else method  # fmt: skip
    return dict(families=[family], approach="hybrid", template=template, method=method, trainable=True, metrics=[], limits=[],
                explain=dict(idea=spec["summary"], picture=[], good="", bad="", fails=(design or {}).get("limits", ""),
                             cost=(design or {}).get("cost", "")), known=False)  # fmt: skip


def provider(spec, experiment=None):
    """What really runs a kind: its class, the file of that class, and who may use it."""
    cls, mine = capabilities.classes(experiment).get(spec["id"]), bool(spec.get("owner"))
    scope = "own" if mine else "shared"
    if spec["status"] == "pipeline":
        names = [pipelines.BY_ID[p]["name"] for p in spec["pipelines"] if p in pipelines.BY_ID]
        return dict(type="pipeline", name=", ".join(names), file="lab/pipelines.py", scope="shared", runs=True,
                    text="Pipelines of the lab. Every experiment can use them.")  # fmt: skip
    if cls is None:
        return dict(type="none", name="No program yet", file="", scope=scope, runs=False,
                    text="Nothing runs this yet. Write a starter file, or connect a method that already has a program.")  # fmt: skip
    if spec.get("design") and cls.__module__ == "lab.designs":
        return dict(type="form", name="Runs from its own form", file="lab/designs.py", scope=scope, runs=True,
                    text="The lab reads the form itself. No program had to be written.")  # fmt: skip
    path = Path(inspect.getsourcefile(cls) or "")
    file = path.name if not path.is_absolute() else next(
        (path.relative_to(root).as_posix() for root in (FILE.parents[1],) if root in path.parents), f"extensions/{path.name}")  # fmt: skip
    return dict(type="class", name=cls.__name__, file=file, scope=scope, runs=True,
                text="Belongs to this experiment alone. No other experiment can use it." if mine
                else "Part of the lab. Every experiment can use it with its own files.")  # fmt: skip


def about(spec, experiment=None):
    """Everything a page shows about one kind, before it is added to an experiment."""
    found = classify(spec)
    method = by_id("methods")[found["method"]]
    return dict(found, kind=spec["id"], name=spec["name"], summary=spec["summary"], how=spec["how"], proof=spec["proof"],
                status=spec["status"], runtime=spec["runtime"], pipelines=spec["pipelines"], owner=spec.get("owner"),
                needs=[dict(n, name=resources.KINDS[n["kind"]]["name"]) for n in spec["needs"]], settings=spec["settings"],
                place=method["where"], effect=method["effect"], provider=provider(spec, experiment))  # fmt: skip


def listing(experiment=None):
    """Every kind somebody can add here: all shared ones, and the ones this experiment made."""
    shared = capabilities.listing()
    own = [k for k in capabilities.listing(experiment) if k.get("owner")] if experiment is not None else []
    return [about(k, experiment) for k in [*own, *shared]]


def state(experiment, capability, tested=()):
    """(how far a capability is, why) from what is really there. Nobody ticks this by hand."""
    spec = capabilities.spec_for(capability.kind, experiment)
    if not spec:
        return "blocked", [f"Its method is not here: {capability.kind}"]
    if lacks := capabilities.missing(experiment, capability):
        return "blocked", lacks
    if capability.id in tested:
        return "tested", []
    if spec["status"] == "pipeline":
        return "training", []
    return ("ready" if capability.kind in capabilities.classes(experiment) else "code"), []


def cards(experiment, tested=(), pool=()):
    """What the page needs to draw each capability of an experiment as a card, all worked out here."""
    out, held = {}, {r.id: r for r in experiment.resources}
    for c in experiment.capabilities:
        spec = capabilities.spec_for(c.kind, experiment)
        where, why = state(experiment, c, tested)
        used = [s for s in experiment.stages if c.id in s.capabilities]
        row = dict(id=c.id, state=where, state_name=STATES[where][0], state_text=STATES[where][1], why=why,
                   stages=[dict(id=s.id, name=s.name) for s in used], models=sorted({m for s in used for m in s.models}),
                   shared=c.id in pool, files=[dict(role=role, id=rid, name=held[rid].name, kind=held[rid].kind, count=held[rid].count)
                                               for role, rid in c.uses.items() if rid in held])  # fmt: skip
        if spec:
            row["about"] = dict(about(spec, experiment))
            if c.families:
                row["about"]["families"] = c.families
        out[c.id] = row
    return out


# --- Recommending what could run something new


def recommend(template="", method="", family="", words="", experiment=None):
    """Kinds that could run a new capability, the best first, each with the reason it was named."""
    wanted, out = {w for w in capabilities.words(words) if len(w) > 3}, []
    for k in listing(experiment):
        why, points = [], 0
        if template and k["template"] == template:
            points, why = points + 3, [*why, "does the same kind of work"]
        if method and k["method"] == method:
            points, why = points + 3, [*why, "is applied in the same way"]
        if family and family in k["families"]:
            points, why = points + 1, [*why, "belongs to the same family"]
        text = " ".join([k["name"], k["summary"], k["how"], k["explain"]["idea"]])
        if both := sorted(wanted & set(capabilities.words(text))):
            points, why = points + min(4, len(both)), [*why, "speaks of " + ", ".join(both[:4])]
        if points > (0 if words else 2) and k["provider"]["runs"]:
            out.append(dict(kind=k["kind"], name=k["name"], points=points, why="It " + " and ".join(why) + ".", provider=k["provider"],
                            summary=k["summary"], families=k["families"], method=k["method"], template=k["template"]))  # fmt: skip
    return sorted(out, key=lambda r: -r["points"])[:5]


# --- What must not be combined


def conflicts(experiment, ids, models=(), changes=()):
    """What stops these capabilities from being used together, in words. `models` are rows of the model list."""
    chosen = [c for c in experiment.capabilities if c.id in ids]
    kinds, names, out = {c.kind for c in chosen}, {c.id: c.name for c in experiment.capabilities}, []
    title = lambda x: names.get(x) or (capabilities.KINDS.get(x) or {}).get("name") or x  # noqa: E731
    pipeline = lambda x: pipelines.BY_ID.get(x, {}).get("name", x)  # noqa: E731
    for c in chosen:
        spec = capabilities.spec_for(c.kind, experiment)
        built_in = classify(spec)["limits"] if spec else []
        for x in [*built_in, *(limit.model_dump() for limit in c.limits)]:
            about_, says, values = x["about"], x["says"], x["values"]
            why = f" {x['why']}" if x.get("why") else ""
            if about_ == "capability":
                held = {v: v in ids or v in kinds for v in values}
                if says == "needs":
                    out += [f"{c.name} needs {title(v)}.{why}" for v, here in held.items() if not here]
                elif says == "never":
                    out += [f"{c.name} cannot be used together with {title(v)}.{why}" for v, here in held.items() if here]
                else:
                    out += [f"{c.name} may only be used together with {', '.join(title(v) for v in values)}, and {x.name} is here too.{why}"
                            for x in chosen if x.id != c.id and not {x.id, x.kind} & set(values)]  # fmt: skip
            elif about_ == "training":
                for p in {p for p in changes if p in pipelines.BY_ID}:
                    if (says == "never" and p in values) or (says == "only" and pipelines.BY_ID[p]["group"] == "Train" and p not in values):
                        out.append(f"{c.name} must not be used with {pipeline(p)}.{why}")
            elif about_ == "model":
                for m in models:
                    fits = m["id"] in values or (m.get("fixed") or "") in values
                    if (says == "only" and not fits) or (says == "never" and fits):
                        out.append(f"{c.name} cannot be used with {m['name']}.{why}")
    return list(dict.fromkeys(out))


def contradictions(experiment, c):
    """What a capability rules out about itself. It is refused when it is saved, not when a stage starts hours later."""
    spec, out = capabilities.spec_for(c.kind, experiment), []
    found = classify(spec)
    others = {x.id for x in experiment.capabilities if x.id != c.id} | set(capabilities.specs(experiment))
    for limit in c.limits:
        if limit.about == "capability":
            out += [f"{v} is not a capability of this experiment" for v in limit.values if v not in others]
            if limit.says == "never" and c.kind in limit.values:
                out.append("it cannot rule out its own method")
        elif limit.says == "needs" and limit.about != "written":
            out.append("only another capability can be needed. Choose “only with” for a model or a way of training")
        if limit.about != "written" and not limit.values:
            out.append("a limit names nothing. Choose what it is about, or remove it")
    if c.training:
        if not found["trainable"]:
            out.append(f"{spec['name']} is done by code while the model answers, so a model cannot be taught it")
        for limit in [*found["limits"], *(x.model_dump() for x in c.limits)]:
            there = c.training.pipeline in limit["values"]
            if limit["about"] == "training" and ((limit["says"] == "never" and there) or (limit["says"] == "only" and not there)):
                out.append(f"its own limits rule out {pipelines.BY_ID[c.training.pipeline]['name']}, which it is trained with")
    return list(dict.fromkeys(out))


def shared_training(experiment, ids):
    """The one training run that teaches every chosen capability that is meant to be trained.

    Six capabilities are six things to learn from the same examples, not six add-ons. When their
    settings differ, one run cannot do both, and the page says which ones disagree.
    """
    chosen = [c for c in experiment.capabilities if c.id in ids and c.training]
    if not chosen:
        return None
    first, disagree = chosen[0].training, []
    for c in chosen[1:]:
        if c.training.pipeline != first.pipeline:
            disagree.append(f"{c.name} uses {pipelines.BY_ID[c.training.pipeline]['name']}, {chosen[0].name} uses {pipelines.BY_ID[first.pipeline]['name']}")
        disagree += [f"{c.name} has another value for {k}" for k in {*c.training.values, *first.values}
                     if c.training.values.get(k) != first.values.get(k)]  # fmt: skip
    return dict(names=[c.name for c in chosen], ids=[c.id for c in chosen], change=first.model_dump(),
                pipeline=pipelines.BY_ID[first.pipeline]["name"], disagree=disagree)  # fmt: skip


def shapes_of(template):
    found = by_id("templates").get(template)
    if not found:
        raise ValueError(f"There is no template called {template}")
    return found["shape"] if found["shape"] in designs.SHAPES else "context-provider"
