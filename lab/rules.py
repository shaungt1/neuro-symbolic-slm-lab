"""Ordered decision rules as data. The first rule that applies decides.

{"rules": [{"id": "too-new", "when": [{"field": "years", "is": "<", "value": 5}],
            "then": {"decision": "ineligible"}, "text": "Fewer than five years"}],
 "otherwise": {"decision": "eligible"}}

Every condition in `when` must hold. A rule without conditions always applies.
"""

import json

MISSING = object()
TESTS = {
    "==": lambda a, b: a == b,
    "!=": lambda a, b: a != b,
    "<": lambda a, b: a < b,
    "<=": lambda a, b: a <= b,
    ">": lambda a, b: a > b,
    ">=": lambda a, b: a >= b,
    "in": lambda a, b: a in b,
    "not in": lambda a, b: a not in b,
    "contains": lambda a, b: b in a,
}
WORDS = {"==": "is", "!=": "is not", "<": "is below", "<=": "is at most", ">": "is above",
         ">=": "is at least", "in": "is one of", "not in": "is not one of",
         "contains": "contains", "missing": "is missing", "present": "is present"}  # fmt: skip


def problems(data):
    if not isinstance(data, dict) or not isinstance(data.get("rules"), list) or not data["rules"]:
        return ['Needs an object with a non-empty "rules" list']
    out, seen = [], set()
    for i, rule in enumerate(data["rules"], 1):
        where = f"rule {i}"
        if not isinstance(rule, dict):
            out.append(f"{where}: must be an object")
            continue
        if not rule.get("id") or rule["id"] in seen:
            out.append(f"{where}: needs its own id")
        seen.add(rule.get("id"))
        if not isinstance(rule.get("then"), dict) or not rule["then"]:
            out.append(f'{where}: needs a "then" object with the outcome')
        if not isinstance(rule.get("when", []), list):
            out.append(f'{where}: "when" must be a list of conditions')
            continue
        for c in rule.get("when", []):
            if not isinstance(c, dict) or not isinstance(c.get("field"), str):
                out.append(f'{where}: each condition needs a "field"')
            elif c.get("is") not in WORDS:
                out.append(f'{where}: "is" must be one of {", ".join(WORDS)}')
            elif c["is"] in TESTS and "value" not in c:
                out.append(f'{where}: "{c["is"]}" needs a "value"')
            elif c["is"] in ("in", "not in") and not isinstance(c["value"], list):
                out.append(f'{where}: "{c["is"]}" needs a list')
    if not isinstance(data.get("otherwise"), dict):
        out.append('Needs an "otherwise" object for cases no rule covers')
    return out


def lookup(facts, field):
    value = facts
    for part in field.split("."):
        if not isinstance(value, dict) or part not in value:
            return MISSING
        value = value[part]
    return value


def holds(condition, facts):
    value, test = lookup(facts, condition["field"]), condition["is"]
    if test == "missing":
        return value is MISSING or value is None
    if test == "present":
        return value is not MISSING and value is not None
    if value is MISSING or value is None:
        return False
    try:
        return bool(TESTS[test](value, condition["value"]))
    except TypeError:
        return False


def decide(data, facts):
    """Return (outcome, id of the rule that decided)."""
    for rule in data["rules"]:
        if all(holds(c, facts) for c in rule.get("when", [])):
            return rule["then"], rule["id"]
    return data["otherwise"], "otherwise"


def fields(data):
    return sorted({c["field"] for r in data["rules"] for c in r.get("when", [])})


def describe(data):
    """The same rules in words, for the prompt and for people."""

    def outcome(then):
        return ", ".join(f"{k} = {json.dumps(v)}" for k, v in then.items())

    lines = ["Decide in this order and stop at the first rule that applies:"]
    for i, rule in enumerate(data["rules"], 1):
        tests = [
            f"{c['field']} {WORDS[c['is']]}"
            + (f" {json.dumps(c['value'])}" if c["is"] in TESTS else "")
            for c in rule.get("when", [])
        ]
        text = f" ({rule['text']})" if rule.get("text") else ""
        lines.append(f"{i}. If {' and '.join(tests) or 'nothing above applied'}{text}: "
                     f"{outcome(rule['then'])}.")  # fmt: skip
    lines.append(f"{len(data['rules']) + 1}. Otherwise: {outcome(data['otherwise'])}.")
    return "\n".join(lines)
