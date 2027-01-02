"""Setting up one experiment from the way another was set up.

The owner asked that everything put into an experiment be usable again in the next one: pick it,
rename it, change it, use it as many times as needed. A capability already travels, through the
pool. Nothing else did. So the way an experiment was designed — what it measures, what it has to
work inside, what it is giving up, how its answers are marked, and the shape of its stages — stayed
locked in the experiment it was written in, and setting up the next one meant typing it again and
getting it slightly different.

What travels and what does not:

- **The design travels.** The scorecard, the constraints, the trade-offs, the marking, and the
  stages as shapes: their names, what each is for, what it works inside and the rules it keeps.
- **Nothing that was measured travels.** No result, no model, no file, no note, no attempt, no
  finished state. A copied stage starts empty, because its result would belong to the other
  experiment's model and its other experiment's questions, and carrying it over would be the
  fastest way to publish a number that was never measured.
- **Nothing that belongs to the other experiment travels.** Its models and its data are its own;
  the new experiment names its own. A stage keeps the *shape* of what was done to the model — the
  operation and its settings — because that is a design decision, and drops the model it was done
  to, because that is not.

Everything copied is then ordinary content of the new experiment: editable, renameable and
removable like anything else written there.
"""

from . import store

# What a person can choose to bring. The wording is what the page shows, so the two cannot differ.
PARTS = [
    dict(id="objective", name="What it is for",
         what="The objective, the question, what is expected to happen, and what kind of experiment it is."),
    dict(id="success", name="What counts as success",
         what="The measure that settles it, the lowest result that still counts, and the result being aimed at."),
    dict(id="scorecard", name="What is measured",
         what="Every line of the scorecard, with what each is for and what would be good enough."),
    dict(id="constraints", name="What it has to work inside",
         what="The constraints, word for word."),
    dict(id="tradeoffs", name="What it is giving up",
         what="The trade-offs, word for word."),
    dict(id="task", name="How answers are marked",
         what="The way every question is asked and every answer is marked, including the labels and the fields."),
    dict(id="stages", name="The shape of the stages",
         what="Each stage's name, what it is for, what it works inside, its rules and what is done to the model. "
              "No model, no questions, no result: those are named again here."),
]
NAMES = {p["id"] for p in PARTS}


def offers():
    """Every experiment that has something worth copying, and what it has."""
    out = []
    for e in store.listing():
        has = [p["id"] for p in PARTS if held(e, p["id"])]
        if has:
            out.append(dict(id=e.id, name=e.name, status=e.status, has=has))
    return dict(parts=PARTS, experiments=out)


def held(e, part):
    """Does this experiment have anything under that heading? An empty one is not worth offering."""
    if part == "objective":
        return bool(e.question or e.expectation or e.description or e.objective)
    if part == "success":
        return e.success.floor is not None or e.success.target is not None or e.success.max_loss is not None
    if part == "task":
        return bool(e.task.model_dump(exclude_defaults=True))
    return bool(getattr(e, part, None))


def shaped(s):
    """One stage as a shape: what it is for and what is done, without what it was done to.

    The result, the questions, the models and everything the stage made are left behind. What is
    kept is the design: the order, the objective, what it works inside, the rules, whether the
    model is changed at all, and the operations with their settings.
    """
    out = dict(
        id=s.id, name=s.name, goal=s.goal,
        constraints=[c.model_dump() for c in s.constraints],
        rules=[r.model_dump() for r in s.rules],
        instructions=s.instructions,
        unchanged=s.unchanged, precision=s.precision,
        # An operation and its settings are a design decision and travel. A setting that names a
        # file or a model of the other experiment does not, because that file is not here.
        changes=[dict(pipeline=c.pipeline, values={}) for c in s.changes],
    )
    return out


def parts_of(key, parts):
    """What would be copied out of one experiment, as plain fields ready to be written."""
    unknown = set(parts) - NAMES
    if unknown:
        raise ValueError("Nothing called " + ", ".join(sorted(unknown)) + " can be brought over")
    e, out = store.load(key), {}
    if "objective" in parts:
        out.update(goal=e.goal, question=e.question, expectation=e.expectation,
                   description=e.description, objective=e.objective)
    if "success" in parts:
        out["success"] = e.success.model_dump()
    if "scorecard" in parts:
        out["scorecard"] = [line.model_dump() for line in e.scorecard]
    if "constraints" in parts:
        out["constraints"] = [c.model_dump() for c in e.constraints]
    if "tradeoffs" in parts:
        out["tradeoffs"] = [x.model_dump() for x in e.tradeoffs]
    if "task" in parts:
        out["task"] = e.task.model_dump()
    if "stages" in parts:
        out["stages"] = [shaped(s) for s in e.stages]
    return out


def start(name, source, parts, **more):
    """Make an experiment set up the way another one is. Returns the new experiment."""
    from . import workspace

    fields = parts_of(source, parts)
    fields.update({k: v for k, v in more.items() if v is not None})
    made = workspace.create(name=name, **{k: v for k, v in fields.items() if k != "stages"})
    if stages := fields.get("stages"):
        with store.guard:
            e = store.load(made.id)
            e.stages = [store.Stage.model_validate(s) for s in stages]
            store.save(e)
    return store.load(made.id)


def bring(key, source, parts):
    """Bring parts of another experiment's design into one that already exists.

    Lists are added to rather than replaced, because somebody doing this has usually written
    something already and would not expect it to disappear. A line that is there twice is the
    owner's to remove; silently dropping one of them would be the lab deciding which they meant.
    """
    fields = parts_of(source, parts)
    with store.guard:
        e = store.load(key)
        now = e.model_dump()
        for field in ("scorecard", "constraints", "tradeoffs", "stages"):
            if field in fields:
                fields[field] = now[field] + taken(now[field], fields[field], field)
        store.save(store.Experiment.model_validate(now | fields))
    return store.load(key)


def taken(have, coming, field):
    """The incoming rows, with any id that is already used given a free one."""
    if field in ("constraints", "tradeoffs"):
        return coming  # No ids: a constraint is just its words.
    used = {row["id"] for row in have}
    out = []
    for row in coming:
        row = dict(row)
        if row["id"] in used:
            n, base = 2, row["id"]
            while f"{base}-{n}" in used:
                n += 1
            row["id"] = f"{base}-{n}"
        used.add(row["id"])
        out.append(row)
    return out
