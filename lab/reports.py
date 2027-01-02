"""The write-up of an experiment, built only from what the experiment actually holds.

Nothing here is composed, inferred or filled in. Every sentence is either a label or something a
person wrote in the lab, and every number is read from a finished test. Where there is no answer
the report says so in those words, because a gap that is stated is usable and a gap that is
papered over is not.

That is the whole point: a report good enough to hand to a reviewer has to be checkable line by
line against the thing it describes, and the fastest way to make it checkable is to let it say
nothing the experiment cannot show.
"""

from __future__ import annotations

from . import benchmark, measures, stages, store
from .models import registry

NOTHING = "_Not written down._"
UNITS = {"percent": lambda v: f"{v * 100:.1f}%", "GB": lambda v: f"{v:.2f} GB"}


def reads(value, unit="percent"):
    if value is None:
        return "—"
    return UNITS.get(unit, lambda v: f"{v:,.1f} {unit}")(value)


def said(text, fallback=NOTHING):
    text = (text or "").strip()
    return text if text else fallback


def spread(low, high, unit="percent"):
    """The range a measured value is probably in. Every number carries one; a bare number is not a result."""
    if low is None or high is None:
        return ""
    return f" (likely {reads(low, unit)} to {reads(high, unit)})"


def sure(key, experiment, columns, was):
    """Which of the differences in that table are unlikely to be the run going differently.

    A table of numbers invites a reader to compare any two of them. On a small question set most of
    those comparisons are not differences at all, and saying so is the difference between a result
    and a claim. The judgement is lab/measures.py's, the same one the Measurements panel shows, on
    the same evidence, so a reader of the report and a reader of the screen are never told two
    different things.

    Where both runs answered the same questions the questions are paired: the ones the later run
    fixed are counted against the ones it broke, which is the only part of the two scores that
    carries any evidence about which model is better. Where they cannot be paired the two likely
    ranges are compared instead, which is the cautious reading.
    """
    if len(columns) < 2:
        return []
    first, last = columns[0], columns[-1]
    real, doubtful, same, how = [], [], 0, set()
    for line in experiment.scorecard:
        a, b = stages.cell(was[first["id"]], line), stages.cell(was[last["id"]], line)
        # The same judgement the screen makes, on the same evidence: where both runs answered the
        # same questions, the pairs decide it. A report and a panel that disagree about the same
        # two numbers are worse than either of them alone.
        now, then = stages.one_by_one(was[last["id"]], line), stages.one_by_one(was[first["id"]], line)
        verdict = measures.established(b, a, now, then)
        # Which test decided it, so a reader can weigh the verdict rather than take it. They are
        # not equally strong: the paired one reads the questions the two runs disagreed on, and
        # comparing two ranges is the cautious reading that stays silent about real differences.
        if verdict is not None:
            how.add("paired" if measures.pairing(now, then) is not None else "ranges")
        if verdict is None:
            same += 1
        elif verdict:
            real.append(line.name)
        else:
            doubtful.append(line.name)
    if not real and not doubtful:
        return []
    out = [f"Comparing **{benchmark.name_of(first)}** with **{benchmark.name_of(last)}**, of "
           f"{len(real) + len(doubtful) + same} measures on the scorecard:"]  # fmt: skip
    out += [f"- **{len(real)}** show a difference unlikely to be the run going differently"
            + (f": {', '.join(real)}." if real else ".")]  # fmt: skip
    out += [f"- **{len(doubtful)}** moved, but the move could be the run going differently, so the difference is not established"
            + (f": {', '.join(doubtful)}." if doubtful else ".")]  # fmt: skip
    if same:
        out += [f"- **{same}** did not move, or only one of the two runs measured them."]
    out += ["", "A measure in the second group is not evidence of anything, in either direction."]
    said = {
        "paired": "Where both runs answered the same questions, the verdict comes from the questions one got "
                  "right and the other got wrong, counted in each direction (McNemar's exact test). Those are "
                  "the only questions that carry evidence about which run is better.",
        "ranges": "Where the two runs cannot be paired — a measure with no answer per question, or two different "
                  "question sets — the two 95% ranges are compared. That is the cautious reading and it stays "
                  "silent about some real differences.",
    }
    out += ["", *[said[k] for k in ("paired", "ranges") if k in how], ""]
    return out


def one_stage(key, experiment, stage, by_id):
    """One stage: what it set out to do, what it did, what it found, and what it gave up on."""
    out = [f"### {stage.name}", "", said(stage.goal, "_No objective was written for this stage._"), ""]

    models = ", ".join(stage.models) or "none named"
    what = "nothing; the model is measured as it is" if stage.unchanged else (
        "; ".join(f"**{c.pipeline}**" + (f" — {c.why.strip()}" if c.why.strip() else "") for c in stage.changes)
        or "_nothing is set yet_")
    against = by_id[stage.compare].name if stage.compare in by_id else "nothing; this is a starting point"
    out += [
        f"- **Models:** {models}, loaded at {stage.precision}",
        f"- **What changes:** {what}",
        f"- **Compared with:** {against}",
        f"- **Questions:** practice {stage.practice or 'none'}, final {stage.final or 'none'}",
        "",
    ]

    # What was tried here, kept or not. The dropped ones are why this section exists.
    if stage.tried:
        out += ["**What was tried**", "", "| What | On | Outcome | What it found |", "|---|---|---|---|"]
        for a in stage.tried:
            how = " · ".join(filter(None, [a.model, a.pipeline])) or "—"
            out.append(f"| {a.what} | {how} | {a.outcome} | {said(a.found, '—')} |")
        out.append("")

    # Numbers, only from finished tests, each with the range it is probably in.
    done = sorted((t for t in stages.tests_of(key, stage.id) if t["status"] == "complete"),
                  key=lambda t: t["created"])  # Oldest first, so the report reads in the order the work happened.  # fmt: skip
    if not done:
        out += ["**Result:** no test of this stage has finished, so there is nothing to report yet.", ""]
    else:
        held = ([t for t in stages.tests_of(key, by_id[stage.compare].id)
                 if t["status"] == "complete" and t.get("split") == "test"][:1] if stage.compare in by_id else [])
        columns = [*held, *done[:4]]
        head = " | ".join(("compared: " if t in held else "") + benchmark.name_of(t) for t in columns)
        out += ["**Measured**", "", f"| Measure | {head} | Good enough |", "|---" * (len(columns) + 2) + "|"]
        was = {t["id"]: stages.taken(key, t) for t in columns}  # Once for each test, not once for every line.
        for line in experiment.scorecard:
            cells = []
            for t in columns:
                cell = stages.cell(was[t["id"]], line)
                if not cell or cell.get("value") is None:
                    cells.append("—")
                    continue
                unit = stages.UNITS.get(line.metric, "percent")
                range_ = (cell.get("range") or [None, None])
                cells.append(reads(cell["value"], unit) + spread(range_[0], range_[1], unit))
            target = reads(line.target, stages.UNITS.get(line.metric, "percent")) if line.target is not None else "—"
            out.append(f"| {line.name} | {' | '.join(cells)} | {target} |")
        out += ["", *sure(key, experiment, columns, was)]

    if stage.done:
        used = stage.done.get("models") or {}
        if used:
            out += ["**Exactly what was used**", ""]
            for mid, about in sorted(used.items()):
                rev = about.get("revision") or "no revision recorded"
                out.append(f"- `{mid}` — {about.get('name', mid)}, {rev}")
            out.append("")
        out += [f"**What was learned:** {said(stage.result)}", ""]
        if stage.failed.strip():
            out += [f"**What did not work:** {stage.failed.strip()}", ""]
        out += [f"_Finished {stage.done['at']}._", ""]
    else:
        out += ["_This stage is not finished._", ""]
    return out


def nested(text):
    """Somebody's own Markdown, put one level deeper so it reads as a part of this document.

    The objective is written in full, with its own headings. Dropped in as it stands, a heading of
    theirs would sit beside *The models* and *The stages* as though the lab had written it.
    """
    out = []
    fenced = False
    for line in text.splitlines():
        if line.lstrip().startswith("```"):
            fenced = not fenced
        out.append(f"#{line}" if not fenced and line.startswith("#") else line)
    return "\n".join(out)


def write(key):
    """The whole write-up, as Markdown."""
    e = store.load(key)
    by_id = {s.id: s for s in e.stages}
    known = {m["id"]: m for m in registry()}
    finished = [s for s in e.stages if s.done]

    out = [
        f"# {e.name}", "",
        f"**Experiment** {e.id} · **state** {e.status} · written {store.now()}", "",
        "## The question", "", said(e.question), "",
        "## What was expected", "", said(e.expectation), "",
        # The objective in full, then what the work had to happen inside and what it gave up. A
        # reader who is not told the constraints reads every result as though it could have been
        # got any other way, and one who is not told the trade-offs reads a low number as a failure
        # rather than as the price that was agreed in advance. Both were written down before the
        # first run, so both belong in the write-up and not only on the page.
        *(["## The objective in full", "", nested(e.objective), ""] if e.objective else []),
        *(["## What this work had to happen inside", "",
           *(f"- **{x.name}** — {x.note}" if x.note else f"- **{x.name}**" for x in e.constraints), ""]
          if e.constraints else []),
        *(["## What was given up, and for what", "",
           *(f"- **{x.name}** — {x.note}" if x.note else f"- **{x.name}**" for x in e.tradeoffs), ""]
          if e.tradeoffs else []),
        "## How an answer is judged", "",
        f"- **Target:** {e.success.metric}" + (f", at least {reads(e.success.target)}" if e.success.target else ", no target set"),
        # The floor and the allowance are part of the judgement and were written down before the
        # first run. Reporting only the target would leave out the half that cannot be argued with
        # afterwards: how far down still counted.
        *([f"- **Lowest result that still counts:** {reads(e.success.floor)}"] if e.success.floor is not None else []),
        *([f"- **Most that may be lost against the unchanged model:** {reads(e.success.max_loss)} of "
           f"{e.success.metric}"] if e.success.max_loss is not None else []),
        f"- **An answer counts as right when:** {said(e.task.scoring, 'not set')}"
        + (f", matching on {', '.join(e.task.fields)}" if e.task.fields else ""),
        "",
    ]

    out += ["## The models", ""]
    for mid in e.models:
        m = known.get(mid)
        out.append(f"- `{mid}` — " + (f"{m['name']}, {m['bytes'] / 1e9:.2f} GB" if m else "not on this computer"))
    made = [m for m in known.values() if m.get("experiment") == key]
    for m in made:
        out.append(f"- `{m['id']}` — made here from `{m.get('parent')}`" + (f" by {m['method']}" if m.get("method") else ""))
    out.append("")

    out += ["## The data", "", "| File | What it is | Items | Confirmed by |", "|---|---|---|---|"]
    for r in e.resources:
        out.append(f"| {r.name} | {r.collection or r.kind} | {r.count if r.count is not None else '—'} "
                   f"| {r.reviewed_by or 'nobody yet'} |")  # fmt: skip
    out.append("")

    if e.capabilities:
        out += ["## The capabilities", "", "| Capability | What it should do here | What was expected of it |", "|---|---|---|"]
        for c in e.capabilities:
            out.append(f"| {c.name} | {said(c.description, '—')} | {said(c.expected, '—')} |")
        out.append("")

    out += ["## The stages", ""]
    if not e.stages:
        out += ["_No stage has been planned._", ""]
    for s in e.stages:
        out += one_stage(key, e, s, by_id)

    out += ["## What this report does not show", ""]
    open_ = [s.name for s in e.stages if not s.done]
    if open_:
        out.append(f"- {len(open_)} of {len(e.stages)} stages are not finished: {', '.join(open_)}.")
    if not any(stages.tests_of(key, s.id) for s in e.stages):
        out.append("- No model has been run in any stage, so every number above would be empty.")
    unchecked = [r.name for r in e.resources if r.kind == "questions" and not r.reviewed_by]
    if unchecked:
        out.append(f"- Nobody has confirmed the answers in: {', '.join(unchecked)}. Scores from them are drafts.")
    if not e.scorecard:
        out.append("- No scorecard is set, so there is nothing to compare stages on.")
    if not open_ and finished:
        out.append("- Nothing. Every stage is finished.")
    out.append("")
    out += ["---", "", "_Written by the lab from this experiment's own records. Every number comes from a finished "
            "test and every sentence from something a person wrote here. Nothing is filled in._"]  # fmt: skip
    return "\n".join(out) + "\n"
