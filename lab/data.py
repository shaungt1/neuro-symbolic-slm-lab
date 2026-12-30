"""Check and prepare the data of any experiment.

Every action asks the experiment's task, so it works the same whether the experiment is described
only by its files or has a plug-in of its own. A plug-in with records the lab does not know about
extends an action by overriding the matching hook. See docs/EXTENDING.md.

    python -m lab.data check    --experiment EXP-001
    python -m lab.data graphs   --experiment EXP-001
    python -m lab.data keys     SET --experiment EXP-001
    python -m lab.data approve  SET --reviewer NAME --experiment EXP-001
    python -m lab.data render   SET --out NAME --experiment EXP-001

Leave --experiment out when the lab holds only one experiment.
"""

import argparse
import json

import networkx as nx

from . import store
from .usecases import task_for


def only(key=""):
    """The experiment to work on. One experiment needs no flag; several do."""
    if key:
        store.folder(key)  # Fails clearly when the id is unknown.
        return key
    found = list(store.folders())
    if len(found) == 1:
        return found[0]
    raise ValueError(f"Say which experiment: --experiment {' | '.join(found) or 'EXP-001'}")


def check(key=""):
    """Validate the data. With no experiment, every experiment in turn. Returns (lines, ok)."""
    keys = [key] if key else list(store.folders())
    lines, ok = [], True
    for one in keys:
        lines.append(f"--- {one}" if len(keys) > 1 else f"{one}")
        try:
            said, passed = task_for(one).check()
        except (ValueError, KeyError, OSError) as e:
            said, passed = [f"FAILED {e}"], False
        lines += [f"  {line}" for line in said]
        ok = ok and passed
    if not keys:
        lines.append("No experiments yet. Make one with ./start.sh experiment create")
    return lines, ok


def graphs(key=""):
    """Write every graph this experiment can draw into its knowledge folder, as GraphML."""
    key = only(key)
    task, folder = task_for(key), store.folder(key) / "knowledge"
    folder.mkdir(exist_ok=True)
    for row in task.graphs():
        built = task.graph(row["id"])
        g = nx.DiGraph()
        for n in built["nodes"]:
            g.add_node(n["id"], **{k: v for k, v in n.items() if k != "id"})
        for e in built["edges"]:
            g.add_edge(e["source"], e["target"], relation=e.get("relation", ""))
        out = folder / f"{row['id']}.graphml"
        nx.write_graphml(g, out)
        yield out


def render(split, out, key="", techniques=None):
    """Turn a reviewed question set into prompt/answer JSONL for the training pipelines."""
    from .workspace import attach

    key = only(key)
    rows = task_for(key).rows_for_training(split, techniques)
    body = ("\n".join(json.dumps(r) for r in rows) + "\n").encode()
    saved = attach(key, f"{out}.jsonl", body, "training", source=f"Rendered from {split}",
                   made_by="./start.sh data render")  # fmt: skip
    return saved.path, len(rows)


def keys(split, key=""):
    task = task_for(only(key))
    if not hasattr(task, "draft_keys"):
        raise ValueError("This experiment keeps its answers in the question file. Edit it on the Files page")
    return task.draft_keys(split)


def approve(split, reviewer, ids=(), key=""):
    task = task_for(only(key))
    if not hasattr(task, "approve"):
        raise ValueError("This experiment records its reviewer on the file itself, on the Files page")
    return task.approve(split, reviewer, list(ids))


def main(words=None):
    p = argparse.ArgumentParser(prog="./start.sh data", description=__doc__.split("\n\n")[0])
    sub = p.add_subparsers(dest="action", required=True)
    c = sub.add_parser("check", help="read every question set and say what is there")
    g = sub.add_parser("graphs", help="write the graphs this experiment can draw")
    k = sub.add_parser("keys", help="derive draft answers, when the task can")
    k.add_argument("split", help="the id of a question set")
    a = sub.add_parser("approve", help="record a person's review")
    a.add_argument("split", help="the id of a question set")
    a.add_argument("--reviewer", required=True)
    a.add_argument("--ids", default="", help="comma-separated; the whole set when left out")
    r = sub.add_parser("render", help="add training examples to the experiment")
    r.add_argument("split", help="the id of a question set. Never a test or demo set")
    r.add_argument("--out", required=True)
    r.add_argument("--techniques", help="comma-separated; every prompt capability when left out")
    for x in (c, g, k, a, r):
        x.add_argument("--experiment", default="", help="for example EXP-001")
    args = p.parse_args(words)
    try:
        if args.action == "check":
            report, passed = check(args.experiment)
            print(*report, sep="\n")
            raise SystemExit(not passed)
        if args.action == "graphs":
            written = list(graphs(args.experiment))
            print(*written, sep="\n") if written else print("This experiment builds no graphs of its own")
        elif args.action == "keys":
            print("Drafted", keys(args.split, args.experiment))
        elif args.action == "approve":
            print("Approved", approve(args.split, args.reviewer,
                                      [i for i in args.ids.split(",") if i], args.experiment))  # fmt: skip
        else:
            chosen = None if args.techniques is None else [t for t in args.techniques.split(",") if t]
            print(*render(args.split, args.out, args.experiment, chosen))
    except (ValueError, KeyError, OSError) as e:
        raise SystemExit(f"Stopped: {e}") from e


if __name__ == "__main__":
    main()
