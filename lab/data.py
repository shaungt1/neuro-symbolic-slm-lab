"""Check and prepare the data of the experiment that uses the mentor plug-in (EXP-000).

Other experiments use typed files instead. See docs/DATA-FORMATS.md. Run: python -m lab.data ACTION
"""

import argparse
import json

import networkx as nx

from . import store
from .techniques import REGISTRY
from .usecases import mentor

PROMPT_TECHNIQUES = [t for t in REGISTRY if REGISTRY[t].stage == "prompt"]


def check():
    """Validate every table, snapshot, case, key and split. Returns (lines, ok)."""
    lines, ok, seen = [], True, {}
    home = mentor.default_home()
    usecase, tables = mentor.Mentor(home), mentor.Tables(home)
    lines.append(f"tables: {len(tables.members)} members, {len(tables.companies)} companies, "
                 f"{len(tables.events)} expansions")  # fmt: skip
    for split in mentor.SPLITS:
        if split not in usecase.splits():
            lines.append(f"{split}: not provided yet")
            continue
        try:
            cases = usecase.cases(split, allow_draft=True)
            drafts = sum(c.key.review_status == "draft" for c in cases)
            pairs = len({c.key.pair_id for c in cases if c.key.pair_id})
            lines.append(f"{split}: {len(cases)} cases, {pairs} pairs, {drafts} awaiting review")
            for c in cases:
                question = json.dumps([c.org, c.member, c.record.turns, c.record.snapshot_id])
                for key in filter(None, (c.id, question, c.key.family)):
                    if seen.setdefault(key, split) != split:
                        raise ValueError(f"{c.id}: also used in the {seen[key]} split")
        except ValueError as e:
            ok = False
            lines.append(f"{split}: FAILED {e}")
    return lines, ok


def render(split, out, techniques=None):
    """Turn a reviewed split into prompt/answer JSONL for the training pipelines."""
    if split in ("test", "demo"):
        raise ValueError("Demo and test cases must never be used for training")
    names = PROMPT_TECHNIQUES if techniques is None else techniques
    home = mentor.default_home()
    rows = [
        dict(prompt=c.messages(names)[0][0]["content"], answer=c.key.expected.model_dump_json())
        for c in mentor.Mentor(home).cases(split)
    ]
    from .workspace import attach

    key = next(k for k, folder in store.folders().items() if folder == home)
    body = ("\n".join(map(json.dumps, rows)) + "\n").encode()
    saved = attach(key, f"{out}.jsonl", body, "training", source=f"Rendered from {split}")
    return saved.path, len(rows)


def graphs():
    tables = mentor.Tables(mentor.default_home())
    folder = tables.home / "knowledge"
    folder.mkdir(exist_ok=True)
    for org in tables.policies:
        nx.write_graphml(tables.graph(org), folder / f"{org}.graphml")
        yield folder / f"{org}.graphml"


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("check")
    sub.add_parser("graphs")
    k = sub.add_parser("keys", help="derive draft answers from data/intents")
    k.add_argument("split", choices=mentor.SPLITS)
    a = sub.add_parser("approve", help="record a person's review")
    a.add_argument("split", choices=mentor.SPLITS)
    a.add_argument("--reviewer", required=True)
    a.add_argument("--ids", default="", help="comma-separated; default is the whole split")
    r = sub.add_parser("render", help="add training examples to the experiment")
    r.add_argument("split", choices=["train", "development", "calibration"])
    r.add_argument("--out", required=True)
    r.add_argument("--techniques", help="comma-separated; default is every prompt technique")
    args = p.parse_args()
    try:
        if args.action == "check":
            report, passed = check()
            print(*report, sep="\n")
            raise SystemExit(not passed)
        if args.action == "graphs":
            print(*graphs(), sep="\n")
        elif args.action == "keys":
            print("Drafted", mentor.draft_keys(mentor.default_home(), args.split))
        elif args.action == "approve":
            ids = [i for i in args.ids.split(",") if i]
            print("Approved", mentor.approve(mentor.default_home(), args.split, args.reviewer, ids))
        else:
            chosen = None if args.techniques is None else [t for t in args.techniques.split(",") if t]
            print(*render(args.split, args.out, chosen))
    except ValueError as e:
        raise SystemExit(f"Stopped: {e}") from e
