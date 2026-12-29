"""Knowledge graphs of one experiment, in the form the viewer draws and the prompt uses."""

from . import resources, store
from .capabilities import links
from .usecases import task_for

COLUMNS = dict(Member=0, Event=1, Company=2, Market=3, Industry=3)


def datasets(key):
    """The graphs of this experiment only. Another experiment's graphs are never offered."""
    experiment = store.load(key)
    rows = [dict(id=r.id, name=r.name, source=r.path) for r in experiment.of("graph")]
    if experiment.plugin == "mentor":
        rows += [dict(id="org-" + s["id"], name=s["name"], source="data/facts/*.csv")
                 for s in task_for(key).scopes()]  # fmt: skip
    return rows


def query(key, graph):
    experiment = store.load(key)
    if experiment.plugin == "mentor" and graph.startswith("org-"):
        return organization(store.folder(key), graph[4:])
    r = experiment.resource(graph)
    if r.kind != "graph":
        raise ValueError(f"{r.name} is not a graph")
    path = store.locate(experiment, r)
    data = resources.layout(resources.graph_data(path.name, path.read_bytes()))
    nodes = [dict(n, description=n.get("description") or n["label"]) for n in data["nodes"]]
    return dict(id=r.id, name=r.name, experiment=key, nodes=nodes, edges=data["edges"], digest=r.sha256)


def organization(home, org):
    """One organization of the mentor data, laid out left to right by record type."""
    from .usecases.mentor import Tables

    tables = Tables(home)
    if org not in tables.policies:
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
    name = tables.vocabulary["organizations"][org]
    return dict(id="org-" + org, name=name, nodes=nodes, edges=edges, digest=tables.hash)


def evidence(key, graph):
    return links(query(key, graph))
