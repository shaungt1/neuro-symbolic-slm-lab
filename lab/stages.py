"""The steps of an experiment. Each one says what it starts from, what is done to the model, which data it uses,
how it is measured and what came of it. Nothing in here knows what an experiment is about.

A stage has three things it can do, each started by the owner and each shown in full before it starts:
    make       change the model, as jobs that run one after another
    practice   test the result on questions that may be looked at while building
    final      test it on the questions that are kept for the end
"""

import re
from functools import lru_cache

from . import (
    benchmark,
    framework,
    jobs,
    library,
    measures,
    metrics,
    pipelines,
    scope,
    store,
)
from .models import registry
from .usecases import task_for

ACTIONS = ("make", "practice", "final")
ADAPTERS = ("lora", "qlora", "dora", "dpo", "distill")  # These leave an add-on beside the model.
OWN = ("model", "adapter", "out", "reason", "stage", "label")  # Filled in by the stage, never by hand.
# What a stage may do to a model. Each of them leaves one new model or add-on under a name chosen here.
CHANGES = [p["id"] for p in pipelines.BY_ID.values() if p["group"] in ("Train", "Shrink")
           and p["id"] not in ("merge", "handover") and any(f["name"] == "out" for f in p["fields"])]  # fmt: skip
UNITS = dict(tokens_per_second="word pieces per second", response_ms="ms", response_ms_p95="ms", first_text_ms="ms",
             load_s="s", gpu_mb="MB", memory_mb="MB", size_gb="GB", answer_tokens="word pieces",
             prompt_tokens="word pieces")  # fmt: skip

STARTS = [
    dict(id="baseline", name="Measure the model as it is", unchanged=True,
         goal="Find out what the unchanged model can already do. Every later stage is compared with this one.",
         text="Nothing is changed. Always do this first, because without it you cannot say that a change helped."),
    dict(id="train", name="Train the model", groups=["Train"],
         goal="Teach the model from examples with right answers, then see what it gained and what it lost.",
         text="Learns from your training examples. LoRA, QLoRA and DoRA train a small add-on and leave the model alone."),
    dict(id="shrink", name="Make the model smaller", groups=["Shrink"],
         goal="Make the model smaller or faster and find out how much quality that costs.",
         text="Removes parts or stores the numbers with fewer bits. Every step makes a new copy."),
    dict(id="help", name="Add help around the model", unchanged=True, help=True,
         goal="See what rules, facts or checks add to the model, scored apart from the model alone.",
         text="The model stays the same. Your capabilities supply facts, guide the answer or check it."),
    dict(id="empty", name="Start from nothing", goal="", text="You decide every part yourself."),
]  # fmt: skip


def find(experiment, ident):
    found = next((s for s in experiment.stages if s.id == ident), None)
    if not found:
        raise ValueError(f"{experiment.id} has no stage called {ident}")
    return found


def files_of(stage):
    """Every file of the experiment that this stage uses."""
    out = [stage.practice, stage.final]
    for change in stage.changes:
        fields = {f["name"] for f in pipelines.BY_ID[change.pipeline]["fields"] if f["kind"] == "data"}
        out += [change.values.get(name) for name in fields]
    return [x for x in out if x]


def check(experiment, stage):
    """Refuse a stage that points at something that is not in this experiment, and say what."""
    held = {r.id: r for r in experiment.resources}
    others = {s.id for s in experiment.stages if s.id != stage.id}
    for model in stage.models:
        scope.require(experiment.id, model)
    if stage.compare and stage.compare not in others:
        raise ValueError(f"There is no stage called {stage.compare} to compare with")
    if gone := set(stage.capabilities) - {c.id for c in experiment.capabilities}:
        raise ValueError(f"Not a capability of this experiment: {', '.join(sorted(gone))}")
    for name, split in ((stage.practice, "practice"), (stage.final, "final")):
        if not name:
            continue
        if name not in held or held[name].kind != "questions":
            raise ValueError(f"{name} is not a question set of this experiment")
        if (held[name].split == "test") != (split == "final"):
            raise ValueError(f"{held[name].name} is {'the final test. It' if held[name].split == 'test' else 'not a final test. It'} "
                             f"cannot be used as the {split} set")  # fmt: skip
    if stage.unchanged and stage.changes:
        raise ValueError("Choose either no change or a list of changes, not both")
    for change in stage.changes:
        spec = pipelines.BY_ID.get(change.pipeline)
        if not spec or change.pipeline not in CHANGES:
            raise ValueError(f"{change.pipeline} is not something that can be done to a model in a stage")
        known = {f["name"] for f in spec["fields"]} - set(OWN)
        if extra := set(change.values) - known:
            raise ValueError(f"{spec['name']}: unknown setting {', '.join(sorted(extra))}")
    for used in files_of(stage):
        if used not in held:
            raise ValueError(f"{used} is not a file of this experiment")


def save(key, stage, before=None):
    """Put one stage in its place. `before` is its old id when it already exists."""
    with store.guard:
        e = store.load(key)
        if before and find(e, before).done:
            raise ValueError("This stage is finished. Reopen it before you change it")
        check(e, stage)
        rows = [stage if s.id == before else s for s in e.stages] if before else [*e.stages, stage]
        store.update(key, dict(stages=[s.model_dump() for s in rows]))
    return stage


def free(name, taken):
    """An id made from a name, that nothing else has."""
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")[:32].strip("-") or "stage"
    ident, n = base, 2
    while ident in taken:
        ident, n = f"{base}-{n}", n + 1
    return ident


def add(key, start="empty", name="", copy=None):
    """A new stage from one of the starting points, or as a copy of another one. It follows the last stage."""
    e = store.load(key)
    taken = {s.id for s in e.stages}
    if copy:
        old = find(e, copy)
        title = name or f"{old.name}, again"
        new = old.model_copy(update=dict(id=free(title, taken), name=title, makes=[], jobs=[], result="", failed="", done=None))
        return save(key, new)
    kind = next((s for s in STARTS if s["id"] == start), None)
    if not kind:
        raise ValueError(f"Unknown starting point: {start}")
    # Numbered from one, and never from nought: the owner counts the first step of the work as
    # stage one, and a stage zero reads as something that happened before the experiment began.
    title = name or f"Stage {len(e.stages) + 1}"
    sets = e.of("questions")
    first = lambda *splits: next((r.id for s in splits for r in sets if r.split == s), None)  # noqa: E731
    return save(key, store.Stage(
        id=free(title, taken), name=title, goal=kind["goal"], unchanged=kind.get("unchanged", False),
        models=e.stages[-1].models if e.stages else e.models[:8], compare=e.stages[0].id if e.stages else None,
        capabilities=[c.id for c in e.capabilities] if kind.get("help") else [],
        practice=first("development", "demo"), final=first("test"),
    ))  # fmt: skip


def edit(key, ident, changes):
    e = store.load(key)
    own = set(store.Stage.model_fields) - {"id", "makes", "jobs", "done"}
    if extra := set(changes) - own:
        raise ValueError("Cannot be edited: " + ", ".join(sorted(extra)))
    old = find(e, ident)
    new = store.Stage.model_validate(old.model_dump() | changes)
    # What was made with other settings is not the result of this stage any more. The files stay.
    if [c.model_dump() for c in new.changes] != [c.model_dump() for c in old.changes] or new.models != old.models:
        new.makes = []
    return save(key, new, ident)


def drop(key, ident):
    with store.guard:
        e = store.load(key)
        if find(e, ident).done:
            raise ValueError("This stage is finished. Reopen it before you remove it")
        rows = [s.model_dump() for s in e.stages if s.id != ident]
        for s in rows:
            s["compare"] = None if s["compare"] == ident else s["compare"]
        store.update(key, dict(stages=rows))


def move(key, ident, by):
    with store.guard:
        e = store.load(key)
        rows, at = list(e.stages), e.stages.index(find(e, ident))
        rows.insert(max(0, min(len(rows) - 1, at + by)), rows.pop(at))
        store.update(key, dict(stages=[s.model_dump() for s in rows]))


def lacking(change):
    """The settings of a change that somebody still has to fill in, by the name the page shows."""
    spec = pipelines.BY_ID[change.pipeline]
    out = [f["label"] for f in spec["fields"] if f.get("required") and f["name"] not in OWN
           and change.values.get(f["name"], f.get("default")) in (None, "", [])]  # fmt: skip
    if not change.why.strip() and any(f["name"] == "reason" and f.get("required") for f in spec["fields"]):
        out.append("Why you do this")
    return [f"{spec['name']}: fill in \"{name}\"" for name in out]


# --- What a stage would do


def subjects(stage, models):
    """The models that are tested: the ones it starts from, or the ones it made. Also what is not there yet."""
    if stage.unchanged:
        return [store.Made(source=m, model=m) for m in stage.models], []
    there = {m["id"]: m for m in models if m["ready"]}
    ready = [m for m in stage.makes if m.model in there and (not m.adapter or m.adapter in there[m.model]["adapters"])]
    return ready, [m for m in stage.models if m not in {x.source for x in ready}]


def making(experiment, stage, models):
    """The jobs that make the changed models, and the names they will have."""
    taken = {m["id"] for m in models} | {a for m in models for a in m["adapters"]}
    items, makes = [], []
    for source in stage.models:
        model, adapter = source, None

        def named(last, source=source):
            name = free(f"{stage.id}-{source}" + ("" if last else "-step"), taken)
            taken.add(name)
            return name

        for n, change in enumerate(stage.changes):
            spec = pipelines.BY_ID[change.pipeline]
            if adapter:  # The next step works on one whole model, so the add-on is joined with it first.
                whole = named(False)
                items.append(dict(pipeline="merge", values=dict(model=model, adapter=adapter, out=whole)))
                model, adapter = whole, None
            out = named(n == len(stage.changes) - 1)
            values = {k: v for k, v in change.values.items() if v not in (None, "")} | dict(model=model, out=out)
            if change.why and any(f["name"] == "reason" for f in spec["fields"]):
                values["reason"] = change.why
            items.append(dict(pipeline=change.pipeline, values=values))
            model, adapter = (model, out) if change.pipeline in ADAPTERS else (out, None)
        makes.append(store.Made(source=source, model=model, adapter=adapter))
    return items, makes


def testing(experiment, stage, models, which):
    """One test of each model alone, and one more with the help around it when some was chosen."""
    known, chosen = {m["id"]: m for m in models}, getattr(stage, which)
    trusted = bool(chosen and experiment.resource(chosen).reviewed_by)
    items = []
    for made in subjects(stage, models)[0]:
        fixed = (known.get(made.model) or {}).get("fixed")
        for names in [[], stage.capabilities] if stage.capabilities else [[]]:
            values = dict(model=made.model, precision=fixed or stage.precision, set=chosen, stage=stage.id,
                          label=stage.name)  # fmt: skip
            if made.adapter:
                values["adapter"] = made.adapter
            if names:
                values["techniques"] = list(names)
            if not trusted:
                values["allow-draft"] = True
            items.append(dict(pipeline="benchmark", values=values))
    return items


def words_of(item, names):
    """What one job does, in a sentence that needs no knowledge of the lab."""
    v, spec = item["values"], pipelines.BY_ID[item["pipeline"]]
    who = names.get(v["model"], v["model"]) + (f" with the add-on {v['adapter']}" if v.get("adapter") and item["pipeline"] != "merge" else "")
    if item["pipeline"] == "benchmark":
        return dict(title=f"Ask {who}", does="The model answers alone, without any help." if not v.get("techniques")
                    else f"The model answers with help from: {', '.join(names.get(t, t) for t in v['techniques'])}.",
                    gives="A test with every answer and its score.")  # fmt: skip
    if item["pipeline"] == "merge":
        return dict(title=f"Join {v['adapter']} with {who}", does="The next step needs one whole model, so the add-on is joined with it first.",
                    gives=f"A new model called {v['out']}.")  # fmt: skip
    return dict(title=f"{spec['name']}: {who}", does=spec["steps"], gives=f"{spec['makes']} It is called {v['out']}.")


def plan(key, ident, action):
    """Everything an action would do, and everything that still stops it. Nothing is started."""
    if action not in ACTIONS:
        raise ValueError(f"Choose one of: {', '.join(ACTIONS)}")
    e = store.load(key)
    stage, models = find(e, ident), registry()
    known = {m["id"]: m for m in models}
    names = {m["id"]: m["name"] for m in models} | {c.id: c.name for c in e.capabilities}
    stops, notes, items, makes, questions = [], [], [], [], 0
    if stage.done:
        stops.append("This stage is finished. Reopen it to run it again.")
    if not stage.models:
        stops.append("Choose the model to start from.")
    for m in stage.models:
        if m not in known or not known[m]["ready"]:
            stops.append(f"{names.get(m, m)} is not on this computer yet.")
    if action == "make":
        if stage.unchanged:
            stops.append("This stage changes nothing, so there is nothing to make. Test the model instead.")
        elif not stage.changes:
            stops.append("Choose what is done to the model.")
        stops += [f"{x} on step 3." for c in stage.changes for x in lacking(c)]
        stops += framework.conflicts(e, stage.capabilities, [known[m] for m in stage.models if m in known], [c.pipeline for c in stage.changes])
        if not stops:
            items, makes = making(e, stage, models)
        notes.append("The models you start from are only read. Every result is a new copy inside this experiment.")
    else:
        ready, open_ = subjects(stage, models)
        if not stage.unchanged and not stage.changes:
            stops.append("Say what is done to the model, or that nothing is changed.")
        elif open_ and stage.models:
            stops.append(f"Make the changed model first. Not there yet: {', '.join(names.get(m, m) for m in open_)}.")
        chosen = getattr(stage, action)
        if not chosen:
            stops.append(f"Choose the {'practice questions' if action == 'practice' else 'final test'}.")
        else:
            r = e.resource(chosen)
            questions = r.count or 0
            if not r.reviewed_by and action == "final":
                stops.append(f"Say whether the answers in {r.name} are right.")
            elif not r.reviewed_by:
                notes.append(f"The answers in {r.name} are not confirmed yet, so the score is marked as a draft.")
        if action == "final" and not e.scorecard:
            stops.append("Fill in the scorecard first, so that you decide what is good before you see the result.")
        if not e.marking(chosen).instructions if chosen else False:
            notes.append("The model gets no instructions with these questions. If it has to know a task or an answer format, "
                         "write them under Overview, Asking and marking.")  # fmt: skip
        task = task_for(key)
        usable = {t.id for t in task.techniques()}
        for c in stage.capabilities:
            if c not in usable:
                stops.append(f"{names.get(c, c)} is not ready: {'; '.join(task.problems.get(c, ['it needs code or training first']))}.")
        stops += framework.conflicts(e, stage.capabilities, [known[m.model] for m in ready if m.model in known])
        if action == "final" and not e.plan_lock:
            notes.append("This opens the final test for the first time. The plan is locked from then on, and the report shows later changes.")
        if not stops:
            items = testing(e, stage, models, action)
    if items:
        try:
            jobs.planned(items, key)  # The same check that a job gets when it is started.
        except ValueError as error:
            stops.append(str(error))
    return dict(action=action, stops=stops, notes=notes, questions=questions, makes=[m.model_dump() for m in makes],
                items=[words_of(i, names) | dict(pipeline=i["pipeline"], values=i["values"]) for i in items])  # fmt: skip


def start(key, ident, action):
    """Put the jobs of an action into the queue. They run one after another."""
    found = plan(key, ident, action)
    if found["stops"]:
        raise ValueError(found["stops"][0])
    queued = jobs.batch([dict(pipeline=i["pipeline"], values=i["values"]) for i in found["items"]], key)
    with store.guard:
        e = store.load(key)
        stage = find(e, ident)
        stage.jobs = [*stage.jobs, *(j["id"] for j in queued)][-200:]
        if action == "make":
            stage.makes = [store.Made.model_validate(m) for m in found["makes"]]
        store.update(key, dict(stages=[s.model_dump() for s in e.stages]))
    return queued


# --- Every go at a stage, kept or not


def tried(key, ident, what, **more):
    """Write down one thing tried in a stage. Nothing here is ever removed by the lab.

    A stage takes several goes, and most of them are worth recording precisely because they did
    not work: what was tried, on which model, with what settings, and what it did. That is what
    stops the same ground being covered twice, and it is what a report has to be able to show.
    """
    if not str(what).strip():
        raise ValueError("Say what was tried, in a sentence")
    with store.guard:
        e = store.load(key)
        stage = find(e, ident)
        if more.get("model"):
            scope.require(key, more["model"])
        if (p := more.get("pipeline")) and p not in pipelines.BY_ID:
            raise ValueError(f"There is no operation called {p}")
        made = store.Attempt(
            id=store.unique(store.slug(str(what)[:40]) or "try", {a.id for a in stage.tried}),
            at=store.now(), what=str(what).strip(),
            model=more.get("model") or "", pipeline=more.get("pipeline") or "",
            values=more.get("values") or {}, found=(more.get("found") or "").strip(),
            outcome=more.get("outcome") or "open", tests=list(more.get("tests") or []),
        )  # fmt: skip
        stage.tried.append(made)
        store.update(key, dict(stages=[x.model_dump() for x in e.stages]))
        return made


def retry(key, ident, attempt, changes):
    """Change what is written about one attempt: usually what it found, and whether it was kept."""
    allowed = {"what", "found", "outcome", "model", "pipeline", "values", "tests"}
    if extra := set(changes) - allowed:
        raise ValueError("Cannot be edited: " + ", ".join(sorted(extra)))
    with store.guard:
        e = store.load(key)
        stage = find(e, ident)
        one = next((a for a in stage.tried if a.id == attempt), None)
        if not one:
            raise ValueError(f"{ident} has nothing tried called {attempt}")
        if changes.get("model"):
            scope.require(key, changes["model"])
        stage.tried = [store.Attempt.model_validate(a.model_dump() | changes) if a.id == attempt else a
                       for a in stage.tried]  # fmt: skip
        store.update(key, dict(stages=[x.model_dump() for x in e.stages]))
        return next(a for a in stage.tried if a.id == attempt)


def forget(key, ident, attempt):
    """Take one attempt off the record. Only a person does this, never the lab."""
    with store.guard:
        e = store.load(key)
        stage = find(e, ident)
        if not any(a.id == attempt for a in stage.tried):
            raise ValueError(f"{ident} has nothing tried called {attempt}")
        stage.tried = [a for a in stage.tried if a.id != attempt]
        store.update(key, dict(stages=[x.model_dump() for x in e.stages]))
        return stage


# --- What came of it


def finish(key, ident, result, failed=""):
    """Close a stage with its conclusion. The fingerprints say later whether anything changed since."""
    with store.guard:
        e = store.load(key)
        stage = find(e, ident)
        if not result.strip():
            raise ValueError("Write what you learned, in one sentence or more")
        known = {m["id"]: m for m in registry()}
        used = {x for m in subjects(stage, list(known.values()))[0] for x in (m.source, m.model)}
        stage.result, stage.failed = result.strip(), failed.strip()
        stage.done = dict(
            at=store.now(), files=marks(e, stage), task=e.task.model_dump(),
            models={m: dict(name=known[m]["name"], revision=known[m].get("revision"), bytes=known[m]["bytes"]) for m in used if m in known},
            tests=[t["id"] for t in tests_of(key, ident) if t["status"] == "complete"],
        )  # fmt: skip
        store.update(key, dict(stages=[s.model_dump() for s in e.stages]))


def reopen(key, ident):
    with store.guard:
        e = store.load(key)
        find(e, ident).done = None
        store.update(key, dict(stages=[s.model_dump() for s in e.stages]))


def marks(experiment, stage):
    return {r.id: r.sha256 for r in experiment.resources if r.id in files_of(stage)}


def tests_of(key, ident):
    return [t for t in benchmark.listing(key) if t.get("stage") == ident]


@lru_cache(256)
def numbers(key, run_id, stamp):
    """Every measure of one test. The time stamps are part of the key, so a new mark is seen at once.

    The third item is the answer to each question, one by one. It is what lets two runs over the
    same questions be compared as pairs rather than as two separate samples, which is both the
    right test and a far more sensitive one. It is small — a number per question per measure — and
    is read from the same file that was opened anyway.
    """
    test = benchmark.load(run_id, rows=True)
    return measures.values(test), test.get("summary") or {}, measures.each(test)


def taken(key, test):
    """Everything one test measured. Read it once and hand it to every line, not once per line.

    The measures themselves are cached, but the look at the files that tells the cache whether they
    are still good is not, and a scorecard is as long as its owner wants it to be.
    """
    home = benchmark.find(test["id"])[0]
    stamp = tuple(f.stat().st_mtime_ns for name in ("predictions.jsonl", "grades.json") if (f := home / name).exists())
    return numbers(key, test["id"], stamp)


def one_by_one(taken, line):
    """What this test answered for each question, for this line, or nothing if it cannot say.

    Only the measures of the lab keep an answer per question. A line measuring one part of an
    answer or one topic of the questions is summarised in the test's own summary and has no
    per-question record here, so those are still compared by their ranges.
    """
    return taken[2].get(line.metric) if len(taken) > 2 and ":" not in line.metric else None


def reading(key, test, line):
    """One line of the scorecard for one test, or nothing when this test cannot say it."""
    return cell(taken(key, test), line)


def cell(taken, line):
    """One line against what one test measured. No files are opened here."""
    found, summary = taken[0], taken[1]
    kind, _, name = line.metric.partition(":")
    if name:
        rates = (summary.get("quality") or {}).get("fields") if kind == "field" else summary.get("groups")
        rate = (rates or {}).get(name)
        # A line that measures one part of an answer or one topic of a question set is a rate of
        # hits over a total, so it gets the same 95% range as every other rate. Without one, nine
        # lines of EXP-002's scorecard invited a reader to compare 11 of 20 with 6 of 20 as if the
        # difference were certain. Uncertainty belongs on every number, not only on the easy ones.
        got = rate and rate["total"] and dict(value=rate["rate"], hits=rate["hits"], total=rate["total"],
                                              range=metrics.wilson(rate["hits"], rate["total"]))  # fmt: skip
    else:
        got = found.get(line.metric)
    if not got or got.get("value") is None:
        return None
    ok = None if line.target is None else (got["value"] <= line.target if line.lower else got["value"] >= line.target)
    return dict(got, ok=ok)


def results(key, experiment, stage, compared=None):
    """The scorecard of a stage: a column for each test, with the test it is held against first."""
    mine = [t for t in tests_of(key, stage.id) if t["status"] == "complete"]
    held = [t for t in tests_of(key, compared.id) if t["status"] == "complete" and t.get("split") == "test"][:1] if compared else []
    columns = [*held, *mine[:6]]
    was = {t["id"]: taken(key, t) for t in columns}  # Once for each test, not once for every line.
    cards = measures.explained()  # Read once for the whole table, not once for each line.
    return dict(
        columns=[dict(id=t["id"], name=benchmark.name_of(t), model=t["model"], split=t.get("split"), set=t.get("set_name"),
                      help=t.get("technique_names") or [], created=t["created"], draft=bool(t["draft_keys"]), before=t in held) for t in columns],
        rows=[dict(line.model_dump(), unit=UNITS.get(line.metric, "percent"),
                   cells=[cell(was[t["id"]], line) for t in columns],
                   card=explains(line, None if ":" in line.metric else cards.get(line.metric)))
              for line in experiment.scorecard],
    )  # fmt: skip


# What a measure belongs under when it is not one of the library's own. A line can also measure one
# part of an answer or one topic of a question set, and those are the experiment's, not the lab's.
PARTS = dict(field="Each part of the answer", group="Each topic of the questions")
OTHER = "Everything else"


@lru_cache(1)
def _grouped(stamp):
    return {k: card.group for k, card in library.cards("measures")[0].items()}


def grouped():
    """{measure: the heading it belongs under}, from the library's own cards.

    The lab never decides how an experiment's measures are grouped by naming them: it asks the
    cards. An experiment that measures something the lab has never heard of gets its line under
    "Everything else" rather than silently losing it.
    """
    home = library.HOME / "measures"
    try:
        stamp = tuple(sorted((f.name, f.stat().st_mtime_ns) for f in home.glob("*.yaml")))
    except OSError:
        return {}
    return _grouped(stamp)


def settled(test):
    """Exactly how one run was made, so that somebody else could make it again.

    Exact versions and settings belong beside every number. A score with no record of the
    seed, the sampling, the code it ran on or the questions it was asked is an anecdote; the run
    already writes all of it down, so it is carried here rather than left in a file nobody opens.
    """
    target, sampling, code = test.get("target") or {}, test.get("sampling") or {}, test.get("code") or {}
    return dict(
        adapter=target.get("adapter"), optimizations=target.get("optimizations") or [], off=target.get("off") or [],
        seed=sampling.get("seed", test.get("seed")), temperature=sampling.get("temperature"),
        limit=sampling.get("limit", test.get("limit")), questions=test.get("cases"),
        commit=code.get("commit"), uncommitted=bool(code.get("dirty")),
        packages=(test.get("environment") or {}).get("packages") or {},
        gpu=(test.get("environment") or {}).get("gpu"), python=(test.get("environment") or {}).get("python"),
        where=test.get("placement") or {},
        prompt_hash=test.get("prompt_hash"), case_hash=test.get("case_hash"), lock_hash=test.get("lock_hash"),
    )  # fmt: skip


def explains(line, card):
    """What this line means, in whichever words exist for it.

    The lab's card if it has one, and over the top of it anything the experiment wrote itself. A
    line measuring one part of an answer or one topic of the questions has no card at all, and
    then the experiment's words are all there is — which is why they can be written.
    """
    mine = {k: v for k, v in line.explains.model_dump().items() if v}
    if not card and not mine:
        return None
    base = dict(card or dict(name=line.name, group="", answers=line.what, by="code",
                             shape="rate", better="lower" if line.lower else "higher",
                             unit="", needs="", formula="", example="", why="", cost="", caution=""))
    return dict(base, **mine, mine=bool(mine))


def tracked(key):
    """Every finished test of an experiment against every line of its scorecard.

    The stage board answers "how did this stage do". This answers the other question: how has
    this measure moved across everything that has been run, in the order it was run. One is for
    judging a step, the other for seeing a trend, and a trend over two numbers is the only way to
    tell a real change from a run that happened to go well.

    Nothing is computed twice: the same cached per-test measures the board reads, looked at once
    for each test rather than once for each line of the scorecard.
    """
    e = store.load(key)
    named = {s.id: s.name for s in e.stages}
    done = [t for t in benchmark.listing(key) if t["status"] == "complete"]
    done.sort(key=lambda t: t["created"])
    tests = [dict(settled(t),
        id=t["id"], name=benchmark.name_of(t), model=t["model"], precision=(t.get("target") or {}).get("precision"),
        stage=t.get("stage"), stage_name=named.get(t.get("stage") or "", ""), set=t.get("set_name"),
        split=t.get("split"), created=t["created"], draft=bool(t["draft_keys"]),
        capabilities=t.get("technique_names") or [],
    ) for t in done]  # fmt: skip
    lines, said, bands, cards = [], measures.needs(), grouped(), measures.explained()
    held = {t["id"]: taken(key, t) for t in done}  # Each test's files are looked at once, not once per line.
    for line in e.scorecard:
        cells, before, earlier = {}, None, None
        for t in done:
            got = cell(held[t["id"]], line)
            if got and got.get("value") is not None:
                # Against the last run that measured this line, never against the column to the
                # left, which may not have measured it. Whether the difference is established is
                # decided here and not in the page, so every reader of it gets the same answer.
                cells[t["id"]] = dict(value=got["value"], range=got.get("range"),
                                      hits=got.get("hits"), total=got.get("total"), ok=got.get("ok"),
                                      was=before and before["value"],
                                      established=measures.established(got, before, one_by_one(held[t["id"]], line), earlier))  # fmt: skip
                before, earlier = got, one_by_one(held[t["id"]], line)
        kind, _, part = line.metric.partition(":")
        lines.append(dict(line.model_dump(), unit=UNITS.get(line.metric, "percent"), cells=cells,
                          group=PARTS.get(kind) if part else bands.get(kind, OTHER),
                          measured=len(cells), needs="" if cells else said.get(kind, ""),
                          card=explains(line, None if part else cards.get(kind))))  # fmt: skip
    return dict(tests=tests, lines=lines,
                empty=[dict(name=x["name"], needs=x["needs"]) for x in lines if not x["measured"]])  # fmt: skip


def board(key):
    """Every stage with what is set, what is missing, what runs and what came of it."""
    e, models = store.load(key), registry()
    ready, by_model = {m["id"] for m in models if m["ready"]}, {m["id"]: m for m in models}
    listed = {j["id"]: j for j in jobs.listing(key, everywhere=False, limit=200)}
    by_id, out = {s.id: s for s in e.stages}, []
    for s in e.stages:
        there, open_ = subjects(s, models)
        tests = tests_of(key, s.id)
        finals = [t for t in tests if t["status"] == "complete" and t.get("split") == "test"]
        mine = [listed[j] for j in reversed(s.jobs) if j in listed]
        steps = [
            # Each name says what you do on the step, in the words somebody would use out loud.
            # "Start from", "What changes" and "Questions" said nothing to the owner, who had to
            # open each one to find out what it wanted.
            dict(id="goal", name="What this stage is for", done=bool(s.goal.strip()),
                 why="Write what you want to know by the end of it, what it has to work inside, and the rules it holds itself to."),
            dict(id="model", name="Which model it works on", done=bool(s.models) and set(s.models) <= ready,
                 why="The model this stage starts from: one the experiment began with, or one an earlier stage made."),
            dict(id="change", name="What is applied to it", done=s.unchanged or bool(s.changes) and not any(lacking(c) for c in s.changes),
                 why="What is done to the model itself, what is put around it, or that nothing is done at all."),
            dict(id="data", name="What it is asked and what is measured", done=bool(s.final or s.practice),
                 why="The questions it has to answer, anything extra said to it here, and the measurements its result is judged by."),
            dict(id="run", name="Run it", done=bool(finals),
                 why="Make the model if this stage makes one, practise on questions you may read, then open the final test once."),
            dict(id="result", name="What came of it", done=bool(s.done),
                 why="What the result was, what you learned from it, and what was tried that did not work."),
        ]
        state = "done" if s.done else "running" if any(j["status"] in jobs.LIVE for j in mine) else "tested" if finals else "started" if s.jobs else "planned"
        old = (s.done or {}).get("files") or {}
        out.append(dict(
            s.model_dump(), state=state, steps=steps, runs=mine[:12], ready=[m.model_dump() for m in there], waiting=open_,
            results=results(key, e, s, by_id.get(s.compare)),
            conflicts=framework.conflicts(e, s.capabilities, [by_model[m] for m in s.models if m in by_model], [c.pipeline for c in s.changes]),
            training=framework.shared_training(e, s.capabilities),
            moved=[k for k, v in old.items() if marks(e, s).get(k) != v],
        ))  # fmt: skip
    cards = measures.explained()
    return dict(stages=out, changes=CHANGES, starts=[dict(id=x["id"], name=x["name"], text=x["text"], goal=x["goal"]) for x in STARTS],
                scorecard=[dict(x.model_dump(), unit=UNITS.get(x.metric, "percent"),
                                card=explains(x, None if ":" in x.metric else cards.get(x.metric))) for x in e.scorecard])  # fmt: skip


# --- The scorecard


def suggest(key):
    """Lines that fit how this experiment marks its answers and what its questions contain. A proposal, not saved."""
    e = store.load(key)
    line = lambda metric, name, what, **more: store.Line(id=free(metric, set()), metric=metric, name=name, what=what, **more).model_dump()  # noqa: E731
    target = e.success.target
    out = [line("accuracy", "Fully right", "Every required part of the answer is right.", target=target)]
    if e.task.scoring in ("json", "label") and (e.task.positive or e.task.labels):
        yes = e.task.positive or "yes"
        out += [
            line("precision", f"Right when it says {yes}", f"Of all answers that say {yes}, how many are right.", target=target),
            line("recall", f"Finds every {yes}", f"Of all cases that really are {yes}, how many it finds."),
            line("false_positives", f"Wrongly says {yes}", f"Cases that are not {yes}, but the model says so.", role="guard", target=0, lower=True),
        ]
    if e.task.scoring == "json":
        out.append(line("valid_format", "Readable by a program", "The answer has the agreed form.", role="guard", target=1))
        out += [line(f"field:{f}", f"Part: {f}", f"Only this part of the answer, whatever the rest says: {f}.", role="info") for f in e.task.fields]
    rows = next((task_for(key).read(r.id) for r in sorted(e.of("questions"), key=lambda r: r.split != "test")), [])
    if any(r.get("pair") for r in rows):
        kinds = {r.get("pair_expects") for r in rows}
        if "change" in kinds:
            out.append(line("pairs_change", "Notices what matters", "Two versions differ in a fact that changes the answer. Both must be right."))
        if "stable" in kinds:
            out.append(line("pairs_stable", "Ignores what does not matter", "Two versions differ in something that must not change the answer. Both must be right."))
    topics = sorted({str(r["group"]) for r in rows if r.get("group")})
    if 1 < len(topics) <= 12:
        out += [line(f"group:{g}", f"Topic: {g}", f"Only the questions about {g}.", role="info") for g in topics]
    out += [line("response_ms", "Time for an answer", "Half of all answers were faster than this.", role="info", lower=True),
            line("gpu_mb", "Graphics memory", "The most it used while answering.", role="info", lower=True)]  # fmt: skip
    return out


def choices(key):
    """Everything a line can measure here: the measures of the lab, and the parts and topics of this experiment."""
    from . import library

    e, cards = store.load(key), measures.explained()
    # Each choice carries its own card, so the person choosing a measure can read how it is worked
    # out, a worked example and where it misleads before they put it on a scorecard, rather than
    # after a run has been spent on it. A part of an answer or a topic of the questions has no card.
    out = [dict(metric=m["id"], name=m["name"], what=m["answers"], group=m["group"], lower=m["better"] == "lower", card=cards.get(m["id"]))
           for m in library.listing()["measures"]]  # fmt: skip
    out += [dict(metric=f"field:{f}", name=f, what="One part of the answer", group="Parts of the answer", lower=False, card=None) for f in e.task.fields]
    found = {str(row["group"]) for r in e.of("questions") for row in task_for(key).read(r.id) if row.get("group")}
    if len(found) <= 40:
        out += [dict(metric=f"group:{g}"[:86], name=g, what="Only the questions of this topic", group="Topics", lower=False, card=None) for g in sorted(found)]
    return [dict(c, unit=UNITS.get(c["metric"], "percent")) for c in out]
