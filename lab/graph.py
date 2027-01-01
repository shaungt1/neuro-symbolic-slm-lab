"""Knowledge graphs of one experiment, in the form the viewer draws and the prompt uses.

A graph is normally a file in the experiment. A task may also build one from its own records: it
says so in graphs() and returns it from graph(). The lab asks the task and never asks which
plug-in it is, so a new use case needs no change here.
"""

import json

from . import resources, store, workspace
from .capabilities import links
from .usecases import task_for


def datasets(key):
    """The graphs of this experiment only. Another experiment's graphs are never offered."""
    experiment = store.load(key)
    rows = [dict(id=r.id, name=r.name, source=r.path, each=r.kind == "graphs") for r in experiment.of("graph", "graphs")]
    return rows + list(task_for(key).graphs())


def query(key, graph, case=""):
    experiment = store.load(key)
    if built := task_for(key).graph(graph):
        return built
    r = experiment.resource(graph)
    if r.kind == "graphs":
        one = open_one(key, graph, case)
        nodes = [dict(n, description=n.get("description") or n["label"]) for n in one["nodes"]]
        return dict(id=r.id, name=r.name, experiment=key, nodes=nodes, edges=one["edges"], digest=r.sha256, case=one["case"], cases=one["cases"])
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


# --- Making and changing graphs


def held(key, rid):
    """(the experiment, the file, the graphs in it by question, or one graph under an empty name)."""
    experiment = store.load(key)
    r = experiment.resource(rid)
    if r.kind not in ("graph", "graphs"):
        raise ValueError(f"{r.name} is not a graph")
    path = store.locate(experiment, r)
    if r.kind == "graph":
        return experiment, r, {"": resources.graph_data(path.name, path.read_bytes())}
    return experiment, r, resources.structured(path.name, path.read_bytes())


def open_one(key, rid, case=""):
    """One graph with everything its editor needs: its things, its links, and what an ontology allows."""
    experiment, r, found = held(key, rid)
    if r.kind == "graphs":
        case = case or next(iter(found))
        if case not in found:
            raise ValueError(f"{r.name} has no graph for {case}")
    one = resources.layout(dict(nodes=found[case]["nodes"], edges=found[case].get("edges") or []))
    return dict(id=r.id, name=r.name, kind=r.kind, case=case, cases=list(found) if r.kind == "graphs" else [],
                nodes=one["nodes"], edges=one["edges"], ontologies=ontologies(experiment))  # fmt: skip


def ontologies(experiment):
    out = []
    for r in experiment.of("ontology"):
        path = store.locate(experiment, r)
        kinds, relations = resources.ontology_parts(resources.structured(path.name, path.read_bytes()))
        out.append(dict(id=r.id, name=r.name, kinds=kinds, relations=relations))
    return out


def checked(nodes, edges, rules=None):
    """The graph in its stored form, or an error that names every fault. Nothing is repaired in silence."""
    from .quality import match_ontology

    graph = dict(nodes=[{k: v for k, v in n.items() if v not in (None, "")} for n in nodes], edges=edges)
    if errors := resources.check_graph(graph)[0]:
        raise ValueError(". ".join(errors[:5]))
    if rules and (wrong := match_ontology(graph, rules)):
        raise ValueError("Does not fit the ontology. " + ". ".join(wrong[:5]))
    return graph


def save(key, nodes, edges, rid="", case="", name="", ontology=""):
    """Write a new graph, or the changed form of one that is there. The old file goes to the trash folder."""
    experiment = store.load(key)
    graph = checked(nodes, edges, task_for(key).read(ontology) if ontology else None)
    if not rid:
        return workspace.attach(key, f"{store.unique(name or 'graph', set())}.json", json.dumps(graph, ensure_ascii=False).encode(),
                                "graph", title=name or "Graph", source="Made in the lab").id  # fmt: skip
    r = experiment.resource(rid)
    if r.kind == "graphs":
        found = held(key, rid)[2]
        if not case:
            raise ValueError("Say which question this graph belongs to")
        graph = {**found, case: graph}
    workspace.change(key, rid, dict(text=json.dumps(graph, ensure_ascii=False, indent=1)))
    return rid


# --- A graph for every question, made from the records behind it


def places(record):
    """{where: its rows} for everything in a record that can be a thing of a graph."""
    out = {}
    for name, value in record.items():
        rows = [value] if isinstance(value, dict) else value if isinstance(value, list) else []
        if rows and all(isinstance(x, dict) for x in rows):
            out[name] = rows
    return out


def simple(row):
    return {k: v for k, v in row.items() if isinstance(v, str | int | float | bool)}


def behind(key, questions):
    task = task_for(key)
    r = store.load(key).resource(questions)
    if not r.records:
        raise ValueError(f"{r.name} has no records behind it. Connect them on that question set first")
    return task.behind(r)


def proposal(key, questions):
    """A first map from records to a graph, worked out from the records: a value that names a row elsewhere is a link."""
    rows = behind(key, questions)
    merged = {}
    for record in rows.values():
        for name, found in places(record).items():
            merged.setdefault(name, []).extend(simple(x) for x in found)
    title = lambda name: (name[:-3] + "y" if name.endswith("ies") else name.removesuffix("s")).replace("_", " ").title()  # noqa: E731
    things, links = [], []
    for name, found in merged.items():
        fields = list(dict.fromkeys(f for row in found for f in row))
        pick = lambda wanted, fields=fields: next((f for f in wanted if f in fields), None)  # noqa: E731
        ident = pick(("ref", "id", "key", "code", "name")) or (fields[0] if fields else "")
        if ident:
            things.append(dict(place=name, kind=title(name), id=ident, label=pick(("name", "title", "label")) or ident))
    for a in things:
        for b in things:
            if a is b:
                continue
            left, right = merged[a["place"]], merged[b["place"]]
            for f in dict.fromkeys(f for row in left for f in row if isinstance(row[f], str)):
                mine = {row[f] for row in left if f in row}
                for g in dict.fromkeys(g for row in right for g in row if isinstance(row[g], str)):
                    other = [row[g] for row in right if g in row]
                    # It points at the other row when every value is found there, in the field that names that row.
                    names = (b["id"], b["kind"].lower().replace(" ", "_"))
                    new = not any(x["source"] == a["kind"] and x["target"] == b["kind"] for x in links)
                    if new and g in names and mine <= set(other):
                        links.append(dict(source=a["kind"], relation=f"HAS_{b['kind'].upper().replace(' ', '_')}", target=b["kind"], left=f, right=g))
    return dict(things=things, links=links, fields={name: list(dict.fromkeys(f for row in found for f in row)) for name, found in merged.items()},
                questions=len(rows))  # fmt: skip


def from_records(record, things, links):
    """One graph from one record. Two rows with the same id are one thing."""
    found, nodes, edges = {}, {}, []
    for t in things:
        for row in places(record).get(t["place"], []):
            ident = row.get(t["id"])
            if ident in (None, ""):
                continue
            node = dict(simple(row), id=str(ident), label=str(row.get(t["label"]) or ident), kind=t["kind"])
            nodes.setdefault(node["id"], node)
            found.setdefault(t["kind"], []).append((node["id"], row))
    for x in links:
        for a, left in found.get(x["source"], []):
            for b, right in found.get(x["target"], []):
                same = not x.get("left") or left.get(x["left"]) == right.get(x.get("right") or x["left"]) is not None
                edge = dict(source=a, relation=x["relation"], target=b)
                if same and a != b and edge not in edges:
                    edges.append(edge)
    return dict(nodes=list(nodes.values()), edges=edges)


def generate(key, questions, things, links, name="", ontology="", preview=False):
    """Build the graph of every question of one or more sets, or show the first one."""
    rules = task_for(key).read(ontology) if ontology else None
    out = {}
    for rid in questions:
        for ident, record in behind(key, rid).items():
            one = from_records(record, things, links)
            try:
                out[ident] = checked(one["nodes"], one["edges"], rules)
            except ValueError as e:
                raise ValueError(f"{ident}: {e}") from e
            if preview:
                return dict(case=ident, **resources.layout(out[ident]))
    made = workspace.attach(key, f"{store.unique(name or 'graphs', set())}.json", json.dumps(out, ensure_ascii=False).encode(), "graphs",
                            title=name or "A graph for each question", source="Made in the lab from the records of the questions")  # fmt: skip
    return dict(id=made.id, graphs=len(out))
