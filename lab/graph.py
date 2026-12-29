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
