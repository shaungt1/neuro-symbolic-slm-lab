"""Trying capabilities without a model: what each one adds, whether its program works, and how good it is by itself.

Nothing here uses the final test. What is measured is the part that code does: whether the right records
were found, whether the rules reach the reviewed decision, and whether the checker knows right from wrong.
How much all of that helps a model is measured by a test, with and without the capability.
"""

import copy

from . import capabilities, framework, grading, reading, resources, rules, store
from .usecases import task_for


def questions(key, rid):
    e = store.load(key)
    if e.resource(rid).split == "test":
        raise ValueError("The final test stays closed. Try this with your practice questions")
    task = task_for(key).for_set(rid)
    cases = task.cases(rid, allow_draft=True)
    if not cases:
        raise ValueError("This question set is empty")
    return e, task, cases


def gold(case):
    return case.key if isinstance(case.key, dict) else grading.parse_json(resources.as_text(case.key or ""))[0]


def named_records(case, graph):
    """The records that the right answer names as its evidence, whether the graph holds them or not."""
    held = {n["id"] for n in graph["nodes"]} if graph else set()

    def walk(x):
        if isinstance(x, str):
            held.add(x)
        for y in x.values() if isinstance(x, dict) else x if isinstance(x, list) else ():
            walk(y)

    walk(case.records)
    return {x for v in (gold(case) or {}).values() if isinstance(v, list) for x in v if isinstance(x, str) and x in held}


def fields_of(answer, names):
    """The part of an answer that holds these fields, at the top or one level down."""
    for part in [answer, *(v for v in (answer or {}).values() if isinstance(v, dict))] if isinstance(answer, dict) else []:
        if set(names) <= set(part):
            return {k: part[k] for k in names}
    return None


def measured(t, cases):
    """How good the code of a capability is by itself, as (hits, of, in words), or nothing when it cannot be told."""
    if isinstance(t, capabilities.MultiHop):  # A chain can only hold what its links reach.
        rows = []
        for c in cases:
            graph = t.graph(c)
            reach = capabilities.nearby(graph, t.start(c, graph), 99, True) if graph else set()
            rows.append((named_records(c, graph) & reach, t.supplied(c)))
        rows = [(want, got) for want, got in rows if want and got]
        return (sum(want <= got for want, got in rows), len(rows), "Every linked record the right answer names lies on a chain") if rows else None
    if isinstance(t, capabilities.Counterfactual):
        pairs, field = {}, cases[0].task.spec.label_field
        for c in cases:
            if c.meta["pair_id"] and c.key is not None:
                pairs.setdefault(c.meta["pair_id"], []).append(c)
        rows = [(a.meta["pair_expects"], gold(a) or a.key, gold(b) or b.key) for a, b in (p for p in pairs.values() if len(p) == 2)]
        part = lambda x: x.get(field, x) if isinstance(x, dict) else x  # noqa: E731
        good = [a != b if expects == "change" else part(a) == part(b) for expects, a, b in rows]
        return (sum(good), len(good), "The reviewed answers change, or stay the same, as their pair says") if good else None
    if hasattr(t, "supplied"):
        rows = [(named_records(c, t.graph(c)), t.supplied(c)) for c in cases]
        rows = [(want, got) for want, got in rows if want]
        return (sum(want <= got for want, got in rows), len(rows), "Every record the right answer names was found") if rows else None
    if isinstance(t, capabilities.SymbolicExecutor):
        found = [t.decide(c, gold(c)) for c in cases if c.key is not None]
        marks = [c.judge(resources.as_text(c.key), [t.id]).get("assisted") for c in cases if c.key is not None] if any(found) else []
        marks = [m.get("correct") for m in marks if m]
        return (sum(map(bool, marks)), len(marks), "The rules reach the reviewed decision, with the same evidence") if marks else None
    if isinstance(t, capabilities.SemanticParsing):
        names, rows = list(t.files["vocabulary"]["fields"]), []
        for c in cases:
            if want := fields_of(gold(c), names):
                rows.append(reading.read(t.files["vocabulary"], c.turns)["fields"] == want)
        return (sum(rows), len(rows), "Your vocabulary alone reads the request as the reviewed answer does") if rows else None
    if isinstance(t, capabilities.Verification):
        rows = [not any(not x["ok"] for x in t.after(c, gold(c), resources.as_text(c.key))["checks"]) for c in cases if c.key is not None]
        return (sum(rows), len(rows), "The checker accepts the reviewed answer") if rows else None
    return None


def trial(key, rid, number=0):
    """What each capability really adds, over a whole question set, and what one question looks like with it."""
    e, task, cases = questions(key, rid)
    number = max(0, min(number, len(cases) - 1))
    out, bound, cards = [], task.techniques(), framework.cards(e)
    for t in bound:
        added, faults, refused = [], [], 0
        for c in cases:
            try:
                parts = [*(t.facts(c) or []), t.prompt(c) or "", t.added() or ""]
                added.append("\n".join(p for p in parts if p))
                if c.key is not None:  # A checker must accept the right answer, and must not break on it.
                    checks = c.judge(resources.as_text(c.key), [t.id])["checks"]
                    refused += any(not x["ok"] for x in checks)
            except Exception as error:  # The code of an experiment can fail in any way. That is what this finds.
                added.append("")
                faults.append(f"{type(error).__name__}: {error}")
        filled = [a for a in added if a]
        try:
            alone = measured(t, cases)
        except Exception as error:
            alone = None
            faults.append(f"{type(error).__name__}: {error}")
        out.append(dict(
            id=t.id, name=t.name, stage=t.stage, questions=len(cases), changed=len(filled), different=len(set(filled)),
            adds=added[number], faults=len(faults), fault=faults[0] if faults else None, refused=refused,
            verdict=verdict(t.stage, len(cases), filled, faults, refused), card=cards.get(t.id),
            alone=dict(hits=alone[0], of=alone[1], text=alone[2]) if alone else None,
        ))  # fmt: skip
    case = cases[number]
    try:
        sent, _ = case.messages([t.id for t in bound])
    except Exception as error:
        sent = [dict(role="user", content=f"This question could not be put together: {type(error).__name__}: {error}")]
    alone, _ = case.messages([])
    return dict(number=number, questions=len(cases), id=case.id, alone=alone, sent=sent, answer=resources.as_text(case.key) if case.key is not None else None,
                capabilities=out, idle=[dict(id=k, why=v) for k, v in task.problems.items()], instructions=bool(task.spec.instructions),
                models=list(e.models), data=e.resource(rid).name)  # fmt: skip


def verdict(stage, questions, filled, faults, refused):
    """(how serious, in words). It names the pattern. Whether that pattern is a mistake stays with the owner."""
    if faults:
        return ["problem", f"It stops with an error on {len(faults)} of {questions} questions."]
    if refused:
        return ["problem", f"It rejects the right answer on {refused} of {questions} questions."]
    if filled and questions > 1 and len(set(filled)) == 1:
        return ["note", "It adds exactly the same text to every question. That is right for general rules, and wrong for facts about one case."]
    if filled:
        return ["ok", f"It adds text to {len(filled)} of {questions} questions, in {len(set(filled))} versions."]
    if stage in ("generation", "verification", "repeat", "loop"):
        return ["ok", "It adds nothing to the question. It works while the model answers, or checks the answer afterwards."]
    if stage == "evaluation":
        return ["ok", "It adds nothing to the question. It changes how a test is scored."]
    return ["problem", "It adds nothing to any question."]


# --- Does the checker itself work?


def exam(key, ident):
    """Give the checker answers with known faults. It must stop those and accept the right ones."""
    e, task = store.load(key), task_for(key)
    t = next((t for t in task.techniques() if t.id == ident), None)
    if t is None:
        raise ValueError("; ".join(task.problems.get(ident, ["This capability is not ready"])))
    rows = t.files.get("exam") if isinstance(t, capabilities.Verification) else None
    if not isinstance(rows, list):
        raise ValueError("Connect a file of answers with known faults first. Each row has the id of a question, a response and what is expected")
    cases = {c.id: c for r in e.of("questions") if r.split != "test" for c in task.for_set(r.id).cases(r.id, allow_draft=True)}
    faults, out = {c["name"]: c.get("fault") or c["name"] for c in t.files["checks"]["checks"]}, []
    for row in rows:
        if str(row.get("id")) not in cases:
            raise ValueError(f"There is no practice question called {row.get('id')}")
        said = resources.as_text(row.get("response"))
        checks = t.after(cases[str(row["id"])], grading.parse_json(said)[0], said)["checks"]
        bad = next((c for c in checks if not c["ok"]), None)
        got = faults[bad["name"]] if bad else "pass"
        out.append(dict(id=str(row["id"]), change=row.get("mutation") or "", expected=row["expected"], got=got, why=bad["detail"] if bad else "",
                        right=got == row["expected"]))  # fmt: skip
    good, broken = [r for r in out if r["expected"] == "pass"], [r for r in out if r["expected"] != "pass"]
    return dict(rows=out, accepted=sum(r["got"] == "pass" for r in good), good=len(good),
                stopped=sum(r["got"] != "pass" for r in broken), broken=len(broken), named=sum(r["right"] for r in broken))  # fmt: skip


# --- What if one fact were different?


def put(records, path, value):
    """Change one value. Only something that is already there can be changed, so a slip never adds a field."""
    *way, last = path.split(".")
    at = records
    for part in way:
        at = at[int(part)] if isinstance(at, list) else at[part]
    if isinstance(at, list):
        at[int(last)] = value
    elif last in at:
        at[last] = value
    else:
        raise KeyError(last)


def what_if(key, ident, rid, number=0, changes=()):
    """The decision of the rules for one question, before and after one or more facts are changed."""
    _, task, cases = questions(key, rid)
    t = next((t for t in task.techniques() if t.id == ident), None)
    if not isinstance(t, capabilities.SymbolicExecutor):
        raise ValueError("Choose a capability in which rules decide")
    case = cases[max(0, min(number, len(cases) - 1))]
    if not case.records:
        raise ValueError("These questions have no records behind them. Connect the records on the question set first")
    said, before = gold(case), t.decide(case, gold(case))
    other = copy.copy(case)
    other.records = copy.deepcopy(case.records)
    for c in changes:
        try:
            put(other.records, c["path"], c["value"])
        except (KeyError, IndexError, ValueError, TypeError) as e:
            raise ValueError(f"There is no value at {c['path']}") from e
    after = t.decide(other, said)
    return dict(id=case.id, number=number, questions=len(cases), turns=case.turns, records=case.records, before=before, after=after,
                changed=before["outcome"] != after["outcome"], rules=rules.describe(t.files["rules"]))  # fmt: skip
