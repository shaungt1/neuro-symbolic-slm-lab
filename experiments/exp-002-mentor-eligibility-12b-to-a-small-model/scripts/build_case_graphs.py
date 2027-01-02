"""Collect this experiment's per-case graph snapshots into one file, keyed by case.

The lab's knowledge-graph capability takes one graph. That fits the four demonstrations, whose
facts live in the ITLA and Guild graphs, and fits nothing else: the other 240 cases each carry
their own organization, with refs like `o1315/member/m4`, so looking any of them up in the ITLA
graph finds nothing at all. That is why the graph capability was adding an empty string to 240 of
244 questions.

The halves of a pair deliberately disagree - one fact is changed and the rest held still - so the
snapshots cannot be merged into a single graph without destroying exactly what the pair is for.
They are kept apart instead, one graph per case, in one file the experiment's own capability reads
by case id.

Source:  the GraphML snapshots of the owner's package, 240 of them.
Writes:  knowledge/case-graphs.json  -> {case id: {"nodes": [...], "edges": [...]}}

Run:  python scripts/build_case_graphs.py --from <folder holding build/graphs/snapshots>
      python scripts/build_case_graphs.py --check
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
TARGET = HERE / "knowledge" / "case-graphs.json"


def read(path):
    """One GraphML file as nodes and edges, keeping every attribute the file carries."""
    import networkx as nx

    g = nx.read_graphml(path)
    nodes = [dict(d, id=str(k), label=str(d.get("label") or d.get("name") or k),
                  kind=str(d.get("kind") or d.get("type") or ""),
                  description=str(d.get("description") or "")) for k, d in g.nodes(data=True)]  # fmt: skip
    edges = [dict(d, source=str(a), target=str(b), relation=str(d.get("relation") or d.get("label") or ""))
             for a, b, d in g.edges(data=True)]  # fmt: skip
    return dict(nodes=nodes, edges=edges)


def build(root: Path):
    found, where = {}, root / "build" / "graphs" / "snapshots"
    if not where.is_dir():
        raise SystemExit(f"no snapshots under {where}")
    for path in sorted(where.rglob("*.graphml")):
        found[path.stem] = read(path)
    return found


def main():
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--from", dest="root", type=Path, help="the folder holding build/graphs/snapshots")
    ask.add_argument("--check", action="store_true", help="change nothing; report what is there")
    done = ask.parse_args()

    if done.check or not done.root:
        if not TARGET.exists():
            print(f"{TARGET.name}: not built yet")
            return
        found = json.loads(TARGET.read_text("utf8"))
        nodes = sum(len(v["nodes"]) for v in found.values())
        print(f"{TARGET.name}: {len(found)} cases, {nodes} nodes in all")
        return

    found = build(done.root)
    TARGET.write_text(json.dumps(found, ensure_ascii=False) + "\n", encoding="utf8", newline="\n")
    nodes = sum(len(v["nodes"]) for v in found.values())
    print(f"{TARGET.name}: {len(found)} cases, {nodes} nodes, {TARGET.stat().st_size // 1024} KB")


if __name__ == "__main__":
    main()
