"""File-backed, typed NetworkX fixture. Every retrieved fact is a directed edge."""

import csv
import hashlib
import json

import networkx as nx

from .download import ROOT

BASE = ROOT / "knowledge-graph"
OUTPUT = BASE / "graphs" / "association.graphml"


def rows(name):
    with (BASE / "data" / (name + ".csv")).open(encoding="utf8", newline="") as f:
        yield from csv.DictReader(f)


def build():
    spec = json.loads((BASE / "ontology" / "ontology.json").read_bytes())
    g = nx.DiGraph()
    for row in rows("entities"):
        key = row.pop("id")
        if key in g or row["kind"] not in spec["entities"]:
            raise ValueError(f"Invalid node {key}")
        g.add_node(key, **row)
    for row in rows("relationships"):
        a, b, rel = row["source"], row["target"], row["relation"]
        if (
            a not in g
            or b not in g
            or g.has_edge(a, b)
            or spec["relations"].get(rel) != [g.nodes[a]["kind"], g.nodes[b]["kind"]]
        ):
            raise ValueError(f"Invalid edge {row}")
        g.add_edge(a, b, relation=rel)
    return g


def query(association=None, node=None, hops=1):
    g = build()
    if association:
        if association not in g or g.nodes[association]["kind"] != "Association":
            raise ValueError("Unknown association")
        g = g.subgraph(nx.node_connected_component(g.to_undirected(), association))
        if sum(d["kind"] == "Association" for _, d in g.nodes(data=True)) != 1:
            raise ValueError("Association boundaries overlap")
    if node:
        if node not in g:
            raise ValueError("Unknown entity in this association")
        g = nx.ego_graph(g, node, radius=hops, undirected=True)
    data = dict(
        nodes=[dict(id=k, **v) for k, v in g.nodes(data=True)],
        edges=[dict(source=a, target=b, **v) for a, b, v in g.edges(data=True)],
    )
    data["digest"] = hashlib.sha256(
        json.dumps(data, sort_keys=True).encode()
    ).hexdigest()
    return data


def datasets():
    """Graphs the viewer offers: the original demo, then each use case organization."""
    from .usecases import get

    mentor = [
        dict(id="mentor:" + s["id"], name=s["name"], source="data/facts/*.csv")
        for s in get("mentor").scopes()
    ]
    demo = dict(id="atlas", name="Atlas demo", source="knowledge-graph/data/*.csv")
    return [demo, *mentor]


COLUMNS = dict(Member=0, Event=1, Company=2, Market=3, Industry=3)


def query_usecase(dataset):
    """A use case graph in the viewer's format, laid out left to right by record type."""
    from .usecases.mentor import Tables

    kind, _, org = dataset.partition(":")
    tables = Tables()
    if kind != "mentor" or org not in tables.policies:
        raise ValueError("Unknown graph")
    g = tables.graph(org)
    columns = {}
    for key, d in g.nodes(data=True):
        columns.setdefault(COLUMNS[d["kind"]], []).append(key)
    # Enough height for a label under every node. The viewer scrolls when it gets tall.
    height = max(215, 42 * max(len(keys) for keys in columns.values()))
    place = {
        key: (50 + 170 * c, round(height * (i + 0.5) / len(keys)) - 6)
        for c, keys in columns.items()
        for i, key in enumerate(sorted(keys))
    }
    nodes = []
    for key, d in g.nodes(data=True):
        text = d["label"]
        if d["kind"] == "Member":
            text += f" · {d['role']} · {d['years']} years · available: {d['available']}"
        x, y = place[key]
        nodes.append(dict(id=key, label=d["label"], kind=d["kind"], description=text, x=x, y=y))
    edges = [dict(source=a, target=b, relation=r) for a, b, r in g.edges(data="relation")]
    return dict(nodes=nodes, edges=edges, digest=tables.hash)


def evidence(data):
    labels = {n["id"]: n["description"] for n in data["nodes"]}
    return [
        f"{labels[e['source']]} -> {e['relation']} -> {labels[e['target']]}"
        for e in data["edges"]
    ]


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser()
    parser.add_argument("--node")
    parser.add_argument("--hops", type=int, default=1)
    opts = parser.parse_args()
    OUTPUT.parent.mkdir(exist_ok=True)
    nx.write_graphml(build(), OUTPUT)
    print(*evidence(query(node=opts.node, hops=opts.hops)), sep="\n")
