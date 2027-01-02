"""Rebuild this experiment's question sets from its own untouched records.

The records in `data/*-records.jsonl` are exactly as the owner's pipeline wrote them. The question
sets beside them are a projection of those records into the shape the lab asks and marks with. An
earlier projection lost four things, and each loss silently disabled a measurement:

  pair      the 50 matched pairs of each 100-case file. Counterfactual reasoning is scored on
            complete pairs, so without it that capability cannot be measured at all.
  group     one of context, links, policy, uncertainty, stability, twenty cases each. These five
            groups ARE the capability measurement; the earlier run wrote the case family here
            instead, which turned five groups of twenty into fifty groups of two.
  family    the story a case belongs to, which keeps a story inside one split.
  approved  the owner's own review-release flag. It is false on every case until a person signs
            the worksheet off, and this file never changes it.

It also flattened multi-turn conversations into one line. A correction such as "Actually, make that
France" only means anything after the turn it corrects, so the turns are kept as a conversation.

Run:  python scripts/rebuild_questions.py          (writes the sets)
      python scripts/rebuild_questions.py --check  (changes nothing, reports what differs)
"""

from __future__ import annotations

import argparse
import csv
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
DATA = HERE / "data"
# A question set carries its reviewed answer. Calibration does not: its job is to show which parts
# of a model a realistic prompt uses, so pruning and quantization can choose, and the owner's
# specification says in as many words to keep answers out of it.
SETS = {"test": True, "development": True, "demo": True, "train": True, "calibration": False}

# What each record of the owner's own data is called where a person reads it.
MARKETS = {"DE": "Germany", "FR": "France", "ES": "Spain", "IT": "Italy", "NL": "Netherlands"}


def market(code):
    return MARKETS.get(code, code)


def context_of(record):
    """The member, policy, companies and events of one case, as text the model can read.

    Every line keeps the record's own reference, because the answer has to cite those references
    and a model cannot cite what it was never shown.
    """
    put = record.get("input") or {}
    member, policy = put.get("member") or {}, put.get("policy") or {}
    lines = ["MEMBER"]
    if member:
        lines.append(
            f"  {member.get('name')} ({member['ref']}) — role {member.get('role')}, "
            f"{member.get('years')} years, "
            f"{'available' if member.get('available') else 'not available'}, "
            f"history {'complete' if member.get('history_complete') else 'incomplete'}"
        )
    lines.append("POLICY")
    if policy:
        lines.append(f"  {policy['ref']}")
        for service in ("mentoring", "consultation"):
            if rule := policy.get(service):
                roles = ", ".join(rule.get("roles") or [])
                lines.append(f"    {service}: allowed roles {roles}; at least {rule.get('min_years', 0)} years")
        if policy.get("requires_available") is not None:
            lines.append(f"    availability required: {'yes' if policy['requires_available'] else 'no'}")
    lines.append("COMPANIES")
    for c in put.get("companies") or []:
        lines.append(f"  {c.get('name')} ({c['ref']}) — {c.get('industry')}")
    lines.append("PROJECTS THIS MEMBER LED")
    for e in put.get("events") or []:
        lines.append(f"  {e['ref']} — led by {e.get('leader')}, company {e.get('company')}, market {market(e.get('market'))}")
    return "\n".join(lines)


def turns_of(record):
    """(the history before the last turn, the last turn). A correction needs what it corrects."""
    turns = [t for t in ((record.get("input") or {}).get("turns") or []) if str(t).strip()]
    if not turns:
        return [], ""
    return [dict(role="user", content=t) for t in turns[:-1]], turns[-1]


def expectations(records):
    """pair -> "change" or "stable", read from the reviewed answers themselves.

    pairs.csv separates decision_changed from evidence_changed, and three pairs of each 100-case
    file keep the decision while the proof moves. The lab asks one question only — should the
    ANSWER be the same — so comparing the two reviewed answers is the one reading that can never
    disagree with what is actually in the file. The finer split stays in pairs.csv for the report.
    """
    sides = {}
    for r in records:
        if pair := r.get("pair"):
            sides.setdefault(pair, []).append(r.get("gold"))
    return {p: ("stable" if len(g) == 2 and g[0] == g[1] else "change") for p, g in sides.items()}


def changes(name):
    """What pairs.csv says moved in each pair, for the report rather than for marking."""
    path, found = DATA / "pairs.csv", {}
    if not path.exists():
        return found
    for row in csv.DictReader(path.read_text("utf-8-sig").splitlines()):
        if (row.get("split") or "").strip() == name and (pair := (row.get("pair") or "").strip()):
            found[pair] = {k: str(row.get(k, "")).strip().lower() == "true"
                           for k in ("decision_changed", "evidence_changed", "interpretation_changed")}  # fmt: skip
    return found


def question(record, expects, answered=True):
    """One record, as a question the lab can ask and, when it is answered, mark."""
    history, last = turns_of(record)
    gold = record.get("gold") if answered else None
    # Each alternative is another acceptable EVIDENCE list, not another whole answer.
    accept = [dict(gold, evidence=alt) for alt in (record.get("alternatives") or []) if isinstance(gold, dict)]
    row = dict(id=record["id"], prompt=last, context=context_of(record))
    if gold is not None:
        row["answer"] = gold
    if history:
        row["history"] = history
    if accept:
        row["accept"] = accept
    for field in ("pair", "family", "group"):
        if value := record.get(field):
            row[field] = value
    if (pair := record.get("pair")) and pair in expects:
        row["pair_expects"] = expects[pair]
    return row


def rebuild(name, write=True, answered=True):
    source = DATA / f"{name}-records.jsonl"
    if not source.exists():
        return None
    records = [json.loads(line) for line in source.read_text("utf8").splitlines() if line.strip()]
    expects = expectations(records)
    rows = [question(r, expects, answered) for r in records]
    moved = changes(name)
    target = DATA / f"{name}.jsonl"
    text = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows)
    was = target.read_text("utf8") if target.exists() else ""
    if write and text != was:
        target.write_text(text, encoding="utf8", newline="\n")
    return dict(
        name=name, cases=len(rows), changed=text != was,
        pairs=len({r["pair"] for r in rows if r.get("pair")}),
        groups={g: sum(1 for r in rows if r.get("group") == g) for g in sorted({r.get("group") for r in rows if r.get("group")})},
        conversations=sum(1 for r in rows if r.get("history")),
        with_alternatives=sum(1 for r in rows if r.get("accept")),
        stable=sum(1 for p, v in expects.items() if v == "stable"),
        changing=sum(1 for p, v in expects.items() if v == "change"),
        proof_only=sum(1 for p, m in moved.items() if not m["decision_changed"] and m["evidence_changed"]),
    )  # fmt: skip


def main():
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--check", action="store_true", help="change nothing; only say what differs")
    done = ask.parse_args()
    for name in SETS:
        found = rebuild(name, write=not done.check, answered=SETS[name])
        if not found:
            print(f"{name:12} no records in this experiment, skipped")
            continue
        state = "differs" if found["changed"] else "already correct"
        print(f"{found['name']:12} {found['cases']:>3} cases, {found['pairs']:>2} pairs "
              f"({found['changing']} change, {found['stable']} stable, of which {found['proof_only']} move only the proof), "
              f"{found['conversations']} conversations, {found['with_alternatives']} with other proofs: {state}")  # fmt: skip
        print(f"{'':12} groups: {found['groups'] or 'none'}")


if __name__ == "__main__":
    main()
