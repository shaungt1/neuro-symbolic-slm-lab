"""Ordered decision rules as data. The first rule that applies decides.

{"rules": [{"id": "too-new", "when": [{"field": "years", "is": "<", "value": 5}],
            "then": {"decision": "ineligible"}, "text": "Fewer than five years"}],
 "otherwise": {"decision": "eligible"}}

Every condition in `when` must hold. A rule without conditions always applies.

A policy usually lives in records, so a rule can also read them:

- `value_from` compares with another value instead of a fixed one. A part in braces is filled in
  first: "policy.{criteria.mode}.roles" looks up the roles of whichever service was asked for.
- `has` and `has none` look through a list. Every condition in `where` must hold for the same item,
  which is what stops a fact of one record being joined with a fact of another.
- `joins` puts a record of one list inside an item of another, by a shared key, before any rule runs.
- `cite` names the records a rule relied on. They are collected into the field `cite_as` names.
"""

import copy
import json
import re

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
         "contains": "contains", "missing": "is missing", "present": "is present",
         "has": "has one where", "has none": "has none where"}  # fmt: skip
LISTS = ("has", "has none")


def wrong_conditions(conditions, where):
    """What is wrong with a list of conditions, in words."""
    if not isinstance(conditions, list):
        return [f'{where}: "when" must be a list of conditions']
    out = []
    for c in conditions:
        if not isinstance(c, dict) or not isinstance(c.get("field"), str):
            out.append(f'{where}: each condition needs a "field"')
        elif c.get("is") not in WORDS:
            out.append(f'{where}: "is" must be one of {", ".join(WORDS)}')
        elif c["is"] in LISTS:
            if not isinstance(c.get("where"), list) or not c["where"]:
                out.append(f'{where}: "{c["is"]}" needs "where", a list of conditions for one item')
            else:
                out += wrong_conditions(c["where"], where)
        elif c["is"] in TESTS and "value" not in c and not isinstance(c.get("value_from"), str):
            out.append(f'{where}: "{c["is"]}" needs a "value" or a "value_from"')
        elif c["is"] in ("in", "not in") and "value" in c and not isinstance(c["value"], list):
            out.append(f'{where}: "{c["is"]}" needs a list')
    return out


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
        if not isinstance(rule.get("cite", []), list) or not all(isinstance(x, str) for x in rule.get("cite", [])):
            out.append(f'{where}: "cite" must be a list of fields')
        out += wrong_conditions(rule.get("when", []), where)
    for i, j in enumerate(data.get("joins") or [], 1):
        if not isinstance(j, dict) or not all(isinstance(j.get(k), str) and j[k] for k in ("list", "field", "to", "on")):
            out.append(f'join {i}: needs "list", "field", "to" and "on"')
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


def filled(path, facts):
    """A path with every {part} replaced by the value it names, or None when one is not known."""
    for name in re.findall(r"{([^{}]+)}", path):
        value = lookup(facts, name)
        if not isinstance(value, str | int):
            return None
        path = path.replace("{" + name + "}", str(value))
    return path


def collect(value, parts):
    """Every value at the end of a path, looking inside lists on the way."""
    if isinstance(value, list):
        return [x for item in value for x in collect(item, parts)]
    if not parts:
        return [] if value is None else [value]
    return collect(value[parts[0]], parts[1:]) if isinstance(value, dict) and parts[0] in value else []


def holds(condition, facts):
    return bool(check(condition, facts)[0])


def check(condition, facts):
    """(does it hold, the items of a list that fit). Something that is not known never holds."""
    path, test = filled(condition["field"], facts), condition["is"]
    value = MISSING if path is None else lookup(facts, path)
    if test in LISTS:
        items = value if isinstance(value, list) else []
        fit = [x for x in items if isinstance(x, dict) and all(holds(c, {**facts, **x, "all": facts}) for c in condition["where"])]
        return bool(fit) == (test == "has"), fit
    if test == "missing":
        return value is MISSING or value is None, []
    if test == "present":
        return value is not MISSING and value is not None, []
    if "value" in condition:
        other = condition["value"]
    else:
        source = filled(condition["value_from"], facts)
        other = MISSING if source is None else lookup(facts, source)
    if value is MISSING or value is None or other is MISSING or other is None:
        return False, []
    try:
        return bool(TESTS[test](value, other)), []
    except TypeError:
        return False, []


def joined(data, facts):
    """The facts with every join made. The facts themselves are never changed."""
    if not data.get("joins"):
        return facts
    facts = copy.deepcopy(facts)
    for j in data["joins"]:
        to = {r.get(j["on"]): r for r in facts.get(j["to"]) or [] if isinstance(r, dict)}
        for item in facts.get(j["list"]) or []:
            if isinstance(item, dict):
                item[j.get("as") or j["to"]] = to.get(item.get(j["field"]))
    return facts


def work_out(data, facts):
    """The decision and everything that led to it.

    `accepted` holds every set of records that proves the same decision, because two records can
    each be enough on their own. `steps` says for each rule that was looked at whether it applied.
    """
    facts, steps = joined(data, facts), []
    for rule in data["rules"]:
        found = [(c, *check(c, facts)) for c in rule.get("when", [])]
        applies = all(ok for _, ok, _ in found)
        steps.append(dict(id=rule["id"], text=rule.get("text") or "", applied=applies))
        if applies:
            fits = next(((c["as"], fit) for c, _, fit in found if c.get("as") and fit), None)
            return finish(data, rule["then"], rule.get("cite"), rule["id"], facts, fits, steps)
    return finish(data, data["otherwise"], data.get("otherwise_cite"), "otherwise", facts, None, steps)


def finish(data, outcome, cite, name, facts, fits, steps):
    accepted = []
    if cite is not None:
        field = data.get("cite_as") or "evidence"
        for item in sorted(fits[1], key=lambda x: json.dumps(x, sort_keys=True, default=str)) if fits else [None]:
            scope = {**facts, fits[0]: item} if fits else facts
            refs = [str(x) for path in cite for x in collect(scope, path.split("."))]
            refs = list(dict.fromkeys(refs))
            if refs not in accepted:
                accepted.append(refs)
        accepted.sort()  # Turning the records around must never change which ones are cited.
        outcome = {**outcome, field: accepted[0] if accepted else []}
    return dict(outcome=outcome, rule=name, accepted=accepted, steps=steps)


def decide(data, facts):
    """Return (outcome, id of the rule that decided)."""
    found = work_out(data, facts)
    return found["outcome"], found["rule"]


def fields(data):
    return sorted({c["field"] for r in data["rules"] for c in r.get("when", [])})


def says(c):
    """One condition in words."""
    text = f"{c['field']} {WORDS[c['is']]}"
    if c["is"] in LISTS:
        return text + " " + " and ".join(says(x) for x in c["where"])
    if c["is"] in TESTS:
        return text + " " + (json.dumps(c["value"], ensure_ascii=False) if "value" in c else c["value_from"])
    return text


def describe(data):
    """The same rules in words, for the prompt and for people."""

    def outcome(then):
        return ", ".join(f"{k} = {json.dumps(v)}" for k, v in then.items())

    lines = ["Decide in this order and stop at the first rule that applies:"]
    for i, rule in enumerate(data["rules"], 1):
        tests = [says(c) for c in rule.get("when", [])]
        text = f" ({rule['text']})" if rule.get("text") else ""
        cite = f" Cite {', '.join(rule['cite'])}." if rule.get("cite") else ""
        lines.append(f"{i}. If {' and '.join(tests) or 'nothing above applied'}{text}: "
                     f"{outcome(rule['then'])}.{cite}")  # fmt: skip
    lines.append(f"{len(data['rules']) + 1}. Otherwise: {outcome(data['otherwise'])}.")
    return "\n".join(lines)
