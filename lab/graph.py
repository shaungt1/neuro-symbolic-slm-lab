"""Knowledge graphs of one experiment, in the form the viewer draws and the prompt uses.

A graph is normally a file in the experiment. A task may also build one from its own records: it
says so in graphs() and returns it from graph(). The lab asks the task and never asks which
plug-in it is, so a new use case needs no change here.
"""

from . import resources, store
from .capabilities import links
from .usecases import task_for


def datasets(key):
    """The graphs of this experiment only. Another experiment's graphs are never offered."""
    experiment = store.load(key)
    rows = [dict(id=r.id, name=r.name, source=r.path) for r in experiment.of("graph")]
    return rows + list(task_for(key).graphs())


def query(key, graph):
    experiment = store.load(key)
    if built := task_for(key).graph(graph):
        return built
    r = experiment.resource(graph)
    if r.kind != "graph":
        raise ValueError(f"{r.name} is not a graph")
    path = store.locate(experiment, r)
    data = resources.layout(resources.graph_data(path.name, path.read_bytes()))
    nodes = [dict(n, description=n.get("description") or n["label"]) for n in data["nodes"]]
    return dict(id=r.id, name=r.name, experiment=key, nodes=nodes, edges=data["edges"], digest=r.sha256)


def columns(g, order, describe=None):
    """Lay a graph out left to right, one column per kind of node.

    `order` maps a node's kind to its column number. `describe` turns a node into the line shown
    under it. Any task that builds a graph from records can use this instead of its own layout.
    """
    held = {}
    for key, d in g.nodes(data=True):
        if d.get("kind") not in order:
            raise ValueError(f"{key}: no column for {d.get('kind')!r}")
        held.setdefault(order[d["kind"]], []).append(key)
    # Enough height for a label under every node. The viewer scrolls when it gets tall.
    height = max(215, 42 * max(len(keys) for keys in held.values()))
    place = {
        key: (50 + 170 * c, round(height * (i + 0.5) / len(keys)) - 6)
        for c, keys in held.items()
        for i, key in enumerate(sorted(keys))
    }
    nodes = []
    for key, d in g.nodes(data=True):
        x, y = place[key]
        text = describe(key, d) if describe else d["label"]
        nodes.append(dict(id=key, label=d["label"], kind=d["kind"], description=text, x=x, y=y))
    edges = [dict(source=a, target=b, relation=r) for a, b, r in g.edges(data="relation")]
    return nodes, edges


def evidence(key, graph):
    return links(query(key, graph))
