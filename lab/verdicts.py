"""Did it work? Compares two tests against the targets of a library card.

supported            every target passed, even at the unlucky end of its likely range
rejected             at least one target clearly failed
not enough evidence  anything else, with an estimate of how many questions would settle it

The verdict is about one method, on one model, with one set of questions. It never says that a method works in general.

python -m lab.verdicts TEST_BEFORE TEST_AFTER --method qlora
"""

import argparse
import json
import math
import statistics
from datetime import date

from . import benchmark, library, measures, metrics, store

MET, MISSED, OPEN = "met", "missed", "open"
OVERALL = dict(supported="Supported", rejected="Rejected", open="Not enough evidence")


# --- What is different between two tests


def changes(a, b):
    """Every difference in how two tests were made. A fair comparison has exactly one."""
    out = []
    ta, tb = a.get("target") or {}, b.get("target") or {}
    if a["model"] != b["model"]:
        out.append(dict(kind="model", text=f"model {a['model']} → {b['model']}", **made_from(a["model"], b["model"])))
    for key, word in (("precision", "precision"), ("adapter", "adapter")):
        # A model that was made in another precision is one change, not two.
        if ta.get(key) != tb.get(key) and not (key == "precision" and a["model"] != b["model"]):
            out.append(dict(kind=key, text=f"{word} {ta.get(key) or 'none'} → {tb.get(key) or 'none'}"))
    for key, word in (("optimizations", "optimization"), ("off", "switched-off part")):
        for x in sorted(set(tb.get(key) or []) ^ set(ta.get(key) or [])):
            out.append(dict(kind=key, value=x, text=f"{word} {x} {'added' if x in (tb.get(key) or []) else 'removed'}"))
    na = dict(zip(a["techniques"], a.get("technique_names") or a["techniques"]))
    nb = dict(zip(b["techniques"], b.get("technique_names") or b["techniques"]))
    for x in sorted(na.keys() ^ nb.keys()):
        out.append(dict(kind="capability", value=x, name=(nb | na)[x],
                        text=f"{(nb | na)[x]} {'added' if x in nb else 'removed'}"))  # fmt: skip
    for key, word in (("set", "questions"), ("limit", "answer length limit"), ("seed", "seed")):
        if a.get(key) != b.get(key) and None not in (a.get(key), b.get(key)):
            out.append(dict(kind=key, unfair=True, text=f"different {word}"))
    if a.get("set") == b.get("set") and a["case_hash"] != b["case_hash"]:
        out.append(dict(kind="cases", unfair=True, text="the question set was changed in between"))
    if a.get("sampling") and b.get("sampling") and a["sampling"]["temperature"] != b["sampling"]["temperature"]:
        out.append(dict(kind="temperature", unfair=True, text="different temperature"))
    return out


def made_from(old, new):
    """How the second model was made from the first, if it was."""
    from . import models

    known = {m["id"]: m for m in models.registry()}
    item, steps = known.get(new), []
    while item and item["id"] != old and item.get("parent") and len(steps) < 20:
        steps.append(item.get("method"))
        item = known.get(item["parent"])
    return dict(steps=steps) if item and item["id"] == old and steps else {}


def method_of(change, experiment):
    """The library card that describes one difference."""
    cards = library.cards("methods", experiment)[0]

    def runs(address):
        found = [c for c in cards.values() if c.run == address]
        return next((c.id for c in found if not c.preset), None) or next(
            (k for k, also in library.ALSO.items() if address in also and k in cards), found[0].id if len(found) == 1 else None
        )

    if change["kind"] == "capability":
        try:
            e = store.load(experiment)
            own = next((c for c in e.capabilities if c.id == change["value"]), None)
        except (KeyError, ValueError, TypeError):
            own = None
        by_name = next((c.id for c in cards.values() if c.name == (own.name if own else change["name"])), None)
        return by_name or runs(f"capability:{own.kind if own else change['value']}")
    if change["kind"] == "optimizations":
        return runs(f"optimization:{change['value']}")
    if change["kind"] == "precision":
        return runs("pipeline:quantize")
    if change["kind"] == "model" and len(set(change.get("steps", []))) == 1:
        return runs(f"pipeline:{change['steps'][0]}")
    return None


# --- One target


def settle(low, high, least):
    """Better by at least `least`? A negative `least` is the loss you accept."""
    return MET if low >= least and low > min(least, 0) else MISSED if high < least else OPEN


def rate_change(name, a, b, lower):
    """How much better b is than a, in points, with its range. Only questions both tests have."""
    shared = sorted(a.keys() & b.keys())
    if not shared:
        return None
    sign = -1 if lower else 1
    diffs = [sign * (b[k] - a[k]) for k in shared]
    if all(d in (-1.0, 0.0, 1.0) for d in diffs):
        lost, fixed = sum(x < 0 for x in diffs), sum(x > 0 for x in diffs)
        d, low, high = metrics.paired(lost, fixed, len(shared))
        return dict(change=d, range=[low, high], questions=len(shared), changed=lost + fixed, lost=lost, fixed=fixed)
    else:
        d = sum(diffs) / len(diffs)
        _, floor_low, floor_high = metrics.paired(0, 0, len(shared))
        edge = metrics.resample(len(diffs), lambda rows: sum(diffs[i] for i in rows) / len(rows)) or (-1, 1)
        low, high = min(edge[0], d + floor_low), max(edge[1], d + floor_high)
    return dict(change=d, range=[low, high], questions=len(shared), changed=sum(x != 0 for x in diffs))


def label_change(name, a, b):
    """The same for F1 and the other measures that need all labels at once."""
    pa, pb = ({r["id"]: p for r in t["rows"] if (p := measures.pair(r))} for t in (a, b))
    shared = sorted(pa.keys() & pb.keys())
    if not shared:
        return None
    x, y = [pa[k] for k in shared], [pb[k] for k in shared]
    positive, (names, count) = measures.positive_of(a, x), measures.tables(x, y)

    def value(rows):
        one, two = (measures.label_value(name, t, names, positive) for t in count(rows))
        return None if one is None or two is None else two - one

    d = value(list(range(len(shared))))
    if d is None:
        return None
    # A few questions can look certain by luck, so the range is never narrower than for "nothing changed".
    fewest = min((n for n in ([sum(e == positive for e, _ in x)] if not name.startswith(("macro", "mcc"))
                              else [sum(e == k for e, _ in x) for k in {e for e, _ in x}]) if n), default=1)  # fmt: skip
    _, floor_low, floor_high = metrics.paired(0, 0, fewest)
    edge = metrics.resample(len(shared), value) or (-1, 1)
    return dict(change=d, range=[min(edge[0], d + floor_low), max(edge[1], d + floor_high)], questions=len(shared),
                changed=sum(p != q for p, q in zip(x, y)))  # fmt: skip


def number_change(a, b, lower):
    """How much better a number is, as a share of the first one. 0.5 is half the memory, or one and a half times the speed."""
    sign = -1 if lower else 1
    if not isinstance(a, dict):
        return dict(change=sign * (b - a) / a, range=None, questions=None)
    shared = sorted(a.keys() & b.keys())
    if not shared:
        return None

    def value(rows):
        one, two = (statistics.median(t[shared[i]] for i in rows) for t in (a, b))
        return sign * (two - one) / one if one else None

    edge = metrics.resample(len(shared), value, 1000) if len(shared) > 5 else None
    return dict(change=value(range(len(shared))), range=list(edge) if edge else None, questions=len(shared))


def compared(name, a, b, card):
    """The change of one measure, or the reason there is none."""
    lower = getattr(card, "better", "higher") == "lower"
    va, vb = measures.each(a), measures.each(b)
    if name == "kept_answers":
        won = [k for k, v in va.get("accuracy", {}).items() if v and k in vb.get("accuracy", {})]
        kept = sum(vb["accuracy"][k] for k in won) if won else 0
        low_high = metrics.wilson(int(kept), len(won))
        return dict(change=kept / len(won) - 1, range=[x - 1 for x in low_high], questions=len(won)) if won else "Nothing was right before"
    if name in ("wrong_blocked", "correct_blocked"):
        ra, rb = (((t.get("summary") or {}).get("quality") or {}).get(name) for t in (a, b))
        if not rb or not rb["total"]:
            return "The second test has no answer checks"
        if ra and ra["total"]:
            d, low, high = metrics.unpaired(ra, rb)
        else:  # Without checks nothing is ever blocked.
            d, (low, high) = rb["rate"], metrics.wilson(rb["hits"], rb["total"])
        d, low, high = (-d, -high, -low) if lower else (d, low, high)
        return dict(change=d, range=[low, high], questions=rb["total"])
    if name in measures.LABELS:
        return label_change(name, a, b) or "Needs answers that are one of a few labels, and for some a label that matters most"
    if name == "calibration_error":
        sa, sb = measures.confidence(a), measures.confidence(b)
        if not (both := sorted(sa.keys() & sb.keys())):
            return "Both tests need the majority vote, which shows how sure the model is"

        def gain(rows):
            before, after = (measures.calibration([s[both[i]] for i in rows]) for s in (sa, sb))
            return before - after

        d, edge = gain(range(len(both))), metrics.resample(len(both), gain, 1000)
        _, floor_low, floor_high = metrics.paired(0, 0, len(both))  # Few questions can look certain by luck.
        return dict(change=d, range=[min(edge[0], d + floor_low), max(edge[1], d + floor_high)], questions=len(both))
    if name in measures.MIDDLE:
        na, nb = measures.numbers(a), measures.numbers(b)
        return number_change(na[name], nb[name], lower) if name in na and name in nb and (
            na[name].keys() & nb[name].keys()) else "Was not measured in both tests"  # fmt: skip
    sa, sb = measures.single(a), measures.single(b)
    if name in sa and name in sb:
        return number_change(sa[name], sb[name], lower)
    if name in va and name in vb:
        return rate_change(name, va[name], vb[name], lower) or "The two tests share no questions"
    if name in measures.ELSEWHERE:
        return measures.ELSEWHERE[name]
    if getattr(card, "type", "") == "rubric":
        return f"Needs a judge or a person for: {card.name}"
    return f"Was not measured in both tests{'. Needs: ' + card.needs if getattr(card, 'needs', '') else ''}"


def target(kind, spec, a, b, cards, known):
    """One target of a card: met, missed or open, with the numbers behind it. `known` holds all measures of both tests."""
    card = cards.get(spec.measure)
    number = getattr(card, "shape", "rate") == "number"
    name = card.name if card else spec.measure
    out = dict(kind=kind, measure=spec.measure, name=name, state=OPEN, unit="share" if number else "points", more=None,
               before=known[0].get(spec.measure, {}).get("value"), after=None, why="")  # fmt: skip
    mine = known[1].get(spec.measure)
    out["after"] = (mine or {}).get("value")
    ceiling = getattr(spec, "at_most", None)
    if ceiling is not None:
        out["limit"] = ceiling
        if not mine:
            return out | dict(why="Was not measured in the second test")
        low, high = mine.get("range") or (mine["value"], mine["value"])
        out |= dict(change=None, range=[low, high], questions=mine["total"])
        out["state"] = MET if high <= ceiling else MISSED if low > ceiling else OPEN
        if out["state"] == OPEN and mine["value"] <= ceiling:
            out["more"] = math.ceil(3.84 * max(ceiling * (1 - ceiling), 0.01) / max(ceiling - mine["value"], ceiling / 2) ** 2)
        return out
    least = spec.at_least if kind == "improve" else -spec.allowed_loss
    out["limit"] = least
    found = compared(spec.measure, a, b, card)
    if found is None or isinstance(found, str):
        return out | dict(why=found or "Was not measured in both tests")
    out |= found
    if found["range"] is None:
        out["state"] = MET if found["change"] >= least else MISSED
        out["why"] = "Measured once, so there is no range"
        return out
    low, high = found["range"]
    out["state"] = settle(low, high, least)
    if out["state"] == OPEN and not number and found["change"] > least:
        out["more"] = enough(found, least)
    return out


def enough(found, least):
    """How many questions until the unlucky end reaches the target, if answers keep changing as they did here."""
    n, half = found["questions"], (found["range"][1] - found["range"][0]) / 2
    if "lost" not in found:
        return math.ceil(n * (half / (found["change"] - least)) ** 2 * 1.2)
    for count in (round(20 * 1.1**i) for i in range(90)):
        if count > n and metrics.paired(found["lost"] * count / n, found["fixed"] * count / n, count)[1] >= least:
            return count
    return None


# --- The verdict


def verdict(first, second, method=None):
    """Judge the second test against the first one, with the targets of a library card."""
    a, b = (t if isinstance(t, dict) else benchmark.load(t, rows=True) for t in (first, second))
    experiment = b.get("experiment") or a.get("experiment")
    found = changes(a, b)
    unfair = [c["text"] for c in found if c.get("unfair")]
    real = [c for c in found if not c.get("unfair")]
    guess = method_of(real[0], experiment) if len(real) == 1 else None
    cards = library.cards("methods", experiment)[0]
    card = cards.get(method or guess)
    if method and not card:
        raise KeyError(method)
    notes = []
    if unfair:
        notes.append("Not a fair comparison: " + ", ".join(unfair))
    if len(real) > 1:
        notes.append(f"{len(real)} things changed at once, so nobody can tell which one did it")
    if not real:
        notes.append("Nothing was changed between these tests. This shows how much results vary by themselves")
    if any(t["status"] != "complete" for t in (a, b)):
        notes.append("At least one test did not finish")
    if a.get("draft_keys") or b.get("draft_keys"):
        notes.append("Some right answers have not been checked by a person, so this is preliminary")
    if any(t.get("split") == "demo" for t in (a, b)):
        notes.append("Demo questions show how something works. They do not prove anything")
    out = dict(first=a["id"], second=b["id"], experiment=experiment, changes=[c["text"] for c in found], notes=notes,
               method=card.id if card else None, name=card.name if card else None, targets=[], result=None, text="",
               can_record=False, blocked=[])  # fmt: skip
    if not card or not (card.improves or card.protects):
        out["text"] = f"{card.name} has no targets yet. Add them to its card" if card else (
            "Choose the method you want to judge")
        return out
    named, known = library.named(experiment), (measures.values(a), measures.values(b))
    out["targets"] = [target("improve", i, a, b, named, known) for i in card.improves]
    out["targets"] += [target("protect", p, a, b, named, known) for p in card.protects]
    states = [t["state"] for t in out["targets"]]
    out["result"] = "rejected" if MISSED in states else "supported" if set(states) == {MET} else "open"
    if out["result"] != "rejected" and (unfair or len(real) > 1):
        out["result"] = "open"
    met = states.count(MET)
    out["text"] = f"{OVERALL[out['result']]}: {met} of {len(states)} targets met" + (
        f", {states.count(MISSED)} missed" if MISSED in states else "")  # fmt: skip
    more = max((t["more"] or 0 for t in out["targets"]), default=0)
    if out["result"] == "open" and more:
        out["text"] += f". About {round_up(more):,} questions would probably settle it"
    out["blocked"] = refused(out, a, b, unfair, real)
    out["can_record"] = not out["blocked"]
    return out


def goal(test, known):
    """Did this test reach the target of its experiment? Set on the experiment before the results are known."""
    try:
        aim = store.load(test["experiment"]).success
    except (KeyError, ValueError, TypeError):
        return None
    found = known.get(aim.metric)
    if aim.target is None or not found:
        return None
    low, high = found.get("range") or (found["value"], found["value"])
    state = MET if low >= aim.target else MISSED if high < aim.target else OPEN
    return dict(measure=aim.metric, target=aim.target, value=found["value"], range=[low, high], state=state)


def round_up(n):
    step = 10 ** max(0, len(str(n)) - 2) * (5 if n >= 100 else 1)
    return math.ceil(n / step) * step


def refused(v, a, b, unfair, real):
    """Why this result may not go on a card of the shared library."""
    out = []
    if unfair or len(real) != 1:
        out.append("Only a comparison with one change can be recorded")
    if any(t["status"] != "complete" for t in (a, b)):
        out.append("Both tests must be finished")
    if any(t.get("split") == "demo" for t in (a, b)):
        out.append("Demo questions do not count as proof")
    try:
        if store.load(v["experiment"]).local_only:
            out.append("This experiment stays on this computer, and the library is shared through Git")
    except (KeyError, ValueError, TypeError):
        out.append("The tests do not belong to an experiment")
    if v["result"] == "supported" and (a.get("draft_keys") or b.get("draft_keys")):
        out.append("A person must check the right answers first")
    return out


def record(first, second, method):
    """Write the verdict on the library card. Only what the two tests show, in one sentence."""
    from . import models

    v = verdict(first, second, method)
    if v["blocked"]:
        raise ValueError(". ".join(v["blocked"]))
    if not v["result"]:
        raise ValueError(v["text"])
    b = benchmark.load(second)
    item = next((m for m in models.registry() if m["id"] == b["model"]), {})
    said = "; ".join(sentence(t) for t in v["targets"])
    entry = dict(family=str(item.get("family") or "unknown"), model=b["model"], date=date.today().isoformat(),
                 result=dict(supported="works", rejected="fails", open="mixed")[v["result"]],
                 what=f"{v['text']}. {said}"[:900], evidence=f"test:{v['first']},{v['second']}")  # fmt: skip
    card = library.cards("methods", v["experiment"])[0][v["method"]]
    return library.remember(v["method"], entry, card._owner)


def sentence(t):
    if t.get("change") is None:
        value = "not measured" if t["after"] is None else f"{t['after']:.1%}" if t["unit"] == "points" else f"{t['after']:g}"
        return f"{t['name']} {value}"
    amount = f"{t['change'] * 100:+.1f}" + ("%" if t["unit"] == "share" else " points")
    edge = t.get("range")
    return f"{t['name']} {amount}" + (f" (likely {edge[0] * 100:+.0f} to {edge[1] * 100:+.0f})" if edge else "")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("first")
    p.add_argument("second")
    p.add_argument("--method")
    p.add_argument("--json", action="store_true")
    args = p.parse_args()
    try:
        v = verdict(args.first, args.second, args.method)
    except (ValueError, KeyError) as e:
        raise SystemExit(f"Stopped: {e}") from e
    if args.json:
        print(json.dumps(v, indent=2, ensure_ascii=False))
    else:
        print(v["text"], *(f"! {n}" for n in v["notes"]), "Changed: " + (", ".join(v["changes"]) or "nothing"),
              *(f"{t['state']:7} {t['kind']:8} {sentence(t)}  {t['why']}" for t in v["targets"]), sep="\n")  # fmt: skip
