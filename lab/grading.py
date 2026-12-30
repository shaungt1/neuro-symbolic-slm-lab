"""Is this answer right? The same rules for tests, for the API and for answers made elsewhere.

python -m lab.grading --method number --answer "It costs 1,200 euros." --right 1200

Every result is right, wrong or unclear. Unclear means that code cannot decide it, so a person or a judge has to.
"""

import argparse
import json
import re

from . import resources

METHODS = dict(
    exact="it matches the expected text, ignoring case and spacing.",
    contains="the expected text appears somewhere in it.",
    number="the last number in it matches.",
    label="it names the right one of the allowed answers.",
    json="it is JSON and the listed fields match.",
    meaning="it says the same in any words. A judge or a person decides.",
    manual="you say so. A person marks every answer.",
)
BY_CODE = ("exact", "contains", "number", "label", "json")


def final(text):
    """What a model says after it has finished thinking. None when it never stopped thinking."""
    text = text or ""
    if "</think>" in text:
        return text.rsplit("</think>", 1)[1].strip()
    return None if text.lstrip().startswith("<think>") else text


def number(text):
    found = re.findall(r"-?\d[\d,]*\.?\d*(?:[eE][-+]?\d+)?", text)
    return float(found[-1].replace(",", "").rstrip(".")) if found else None


def parse_json(text):
    """The JSON object in an answer, and a format error if anything surrounds it."""
    fence = re.fullmatch(r"\s*```(?:json)?\s*\n(.*?)\n?\s*```\s*", text, re.S)
    try:
        found = json.loads(fence[1] if fence else text.strip())
    except (ValueError, RecursionError):
        return None, "The answer is not valid JSON"
    if not isinstance(found, dict):
        return None, "The answer is not a JSON object"
    return found, "Wrapped in a code fence" if fence else None


def equal(said, gold):
    """Lists match in any order, as long as nothing is repeated, missing or extra."""
    if isinstance(said, list) and isinstance(gold, list):
        return sorted(map(resources.as_text, said)) == sorted(map(resources.as_text, gold))
    return said == gold


def grade(answer, key, method="exact", accept=(), labels=(), fields=(), label_field="", tolerance=0):
    """Marks one answer. `key` is the right answer, `accept` holds others that are also right."""
    if method not in METHODS:
        raise ValueError(f"There is no way of marking called {method}. Choose one of: {', '.join(METHODS)}")
    out = dict(result="unclear", why="", scored_by="code", method=method, labels=None)

    def result(ok, why):
        return out | dict(result="right" if ok else "wrong", why=why)

    said = final(answer)
    if said is None:
        return result(False, "It stopped while it was still thinking, so there is no answer")
    if key in (None, "") or method == "manual":
        return out | dict(why="A person has to decide this", scored_by="person")
    said = said.strip()
    if not said:
        return result(False, "The answer is empty")
    right = [resources.as_text(a) for a in (key, *(accept or []))]
    plain = [resources.same(a).rstrip(".") for a in right]
    got = resources.same(said).rstrip(".")
    if method == "meaning":
        if got in plain:
            return result(True, "The same words as the right answer")
        return out | dict(why="Only a judge or a person can compare the meaning", scored_by="judge")
    if method == "exact":
        return result(got in plain, "The same text" if got in plain else "The text is different")
    if method == "contains":
        hit = next((a for a, p in zip(right, plain) if p in got), None)
        return result(hit is not None, f"Contains: {hit}" if hit is not None else f"Does not contain: {right[0]}")
    if method == "number":
        value, wanted = number(said), [number(a) for a in right]
        ok = value is not None and any(w is not None and abs(value - w) <= tolerance for w in wanted)
        return result(ok, "There is no number in the answer" if value is None else f"The last number is {value:g}")
    if method == "label":
        found = [x for x in labels if re.search(rf"(?<!\w){re.escape(x)}(?!\w)", said, re.I)]
        label = next((x for x in labels if resources.same(x) == got), None) or (
            found[0] if len(found) == 1 else "unclear"
        )
        why = f"It says {label}" if label != "unclear" else (
            "It names more than one of the allowed answers" if found else "It names none of the allowed answers"
        )
        return result(resources.same(label) in plain, why) | dict(labels=[right[0], label])
    golds = [a if isinstance(a, dict) else parse_json(resources.as_text(a))[0] for a in (key, *(accept or []))]
    if None in golds:
        raise ValueError("The expected answer is not a JSON object")
    said_json, error = parse_json(said)

    def differs(gold):
        return [f for f in fields or list(gold) if not equal((said_json or {}).get(f), gold.get(f))]

    wrong = min((differs(g) for g in golds), key=len)
    ok = said_json is not None and not wrong
    why = "Every field matches" if ok else error if said_json is None else f"Different: {', '.join(wrong)}"
    out = result(ok, why)
    if label_field:
        value = (said_json or {}).get(label_field)
        out["labels"] = [resources.as_text(golds[0].get(label_field)),
                         resources.as_text(value) if value is not None else "unclear"]  # fmt: skip
    return out


def settle(case, answer, names):
    """Mark the answer to one question of an experiment, without the thinking before it."""
    said = final(answer)
    out = case.judge(said or "", names)
    if said is None:
        out |= dict(error="It stopped while it was still thinking", why="There is no answer", unfinished=True)
        if out["score"] is not None:
            out["score"] = {**out["score"], "total": False}
    elif said != answer:
        out["said"] = said
    return out


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    p.add_argument("--answer", required=True)
    p.add_argument("--right", required=True)
    p.add_argument("--method", default="exact", choices=list(METHODS))
    p.add_argument("--labels", default="", help="allowed answers, separated by commas")
    p.add_argument("--tolerance", type=float, default=0)
    args = p.parse_args()
    try:
        print(json.dumps(grade(args.answer, args.right, args.method, tolerance=args.tolerance,
                               labels=[x.strip() for x in args.labels.split(",") if x.strip()]), ensure_ascii=False))  # fmt: skip
    except ValueError as e:
        raise SystemExit(f"Stopped: {e}") from e
