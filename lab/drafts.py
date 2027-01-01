"""Drafts made by the connected assistant: a capability from a description, a graph from a text, or any file of a known kind.

A draft is checked like an upload and handed back to the page. Nothing is saved here, and a fault in a
draft is reported, never repaired in silence. A person looks at it, changes it and saves it.
"""

import json

from . import assistant, framework, grading, resources, store

HEAD = """You help a person prepare one part of an experiment with a language model.
Use only facts from what the person wrote and from the attached documents. Never fill a gap with a guess.
When something is not stated, leave it out. Everything you write is a draft that a person checks.
Return one JSON object and nothing else."""


def asked(key, task, words, attached):
    experiment = store.load(key)
    found = assistant.ready(experiment)
    system = HEAD + "\n\n" + task
    if attached:
        system += "\n\n" + assistant.documents(experiment, attached)
    text, cut = assistant.reply(found, system, [dict(role="user", content=words)])
    if cut:
        raise ValueError("The draft became too long and was cut off. Ask for a smaller part")
    data = grading.parse_json(text)[0]
    if not isinstance(data, dict):
        raise ValueError("The assistant did not answer in the agreed form. Describe it in other words, or try again")
    return data


def capability(key, words, attached=()):
    """What somebody wants, as a filled-in form: which method could run it, and what to add to it."""
    offered = [k for k in framework.listing(store.load(key)) if k["provider"]["runs"]]
    rows = [dict(kind=k["kind"], name=k["name"], does=k["summary"], settings=[
        {x: s[x] for x in ("name", "label", "kind", "options", "min", "max") if s.get(x) is not None} for s in k["settings"]]) for k in offered]  # fmt: skip
    data = asked(key, f"""The person describes something the model should be able to do. Choose the method that fits best and fill in its form.
Methods:
{json.dumps(rows, ensure_ascii=False)}
Form: {{"kind": one of the methods, or "" when none fits, "name": short name, "description": what it does in one or two sentences,
"expected": what should be better afterwards, "why": why this method, "settings": {{name: value}},
"extras": [{{"type": "field" or "rule" or "step", "name": short, "value": text}}]}}""", words, attached)
    spec = next((k for k in offered if k["kind"] == data.get("kind")), None)
    known = {s["name"]: s for s in spec["settings"]} if spec else {}
    settings, dropped = {}, []
    for name, value in (data.get("settings") or {}).items() if isinstance(data.get("settings"), dict) else []:
        s = known.get(name)
        fits = s and (value in s["options"] if s["kind"] == "choice" else isinstance(value, bool) if s["kind"] == "flag"
                      else isinstance(value, int | float) and s.get("min", value) <= value <= s.get("max", value) if s["kind"] == "number"
                      else isinstance(value, str))  # fmt: skip
        if fits:
            settings[name] = value
        else:
            dropped.append(name)
    extras = [dict(id=f"added-{i}", type=x["type"], name=str(x.get("name") or x["type"])[:120], value=str(x.get("value") or "")[:8000], to="model")
              for i, x in enumerate(data.get("extras") or [], 1) if isinstance(x, dict) and x.get("type") in ("field", "rule", "step")]  # fmt: skip
    said = lambda name, most: str(data.get(name) or "")[:most]  # noqa: E731
    return dict(kind=spec["kind"] if spec else "", name=said("name", 120), description=said("description", 4000), expected=said("expected", 4000),
                why=said("why", 600), settings=settings, extras=extras, dropped=dropped,
                others=framework.recommend(words=words, experiment=store.load(key)))  # fmt: skip


def graph(key, words, attached=(), ontology=""):
    from .graph import ontologies

    allowed = next((o for o in ontologies(store.load(key)) if o["id"] == ontology), None)
    rule = (f"Use only these kinds of things and links: {json.dumps(dict(kinds=allowed['kinds'], links=allowed['relations']), ensure_ascii=False)}"
            if allowed else "Give every thing a short kind, such as Person or Project, and every link a name in capital letters.")  # fmt: skip
    data = asked(key, f"""Draw the facts as a knowledge graph: things, and links from one thing to another.
{rule}
Form: {{"nodes": [{{"id": short id, "label": name, "kind": kind}}], "edges": [{{"source": id, "relation": link, "target": id}}]}}""",
                 words, attached)  # fmt: skip
    nodes, edges = data.get("nodes") or [], data.get("edges") or []
    if not isinstance(nodes, list) or not isinstance(edges, list):
        raise ValueError("The assistant did not answer in the agreed form. Try again")
    errors, notes = resources.check_graph(dict(nodes=nodes, edges=edges))
    good = [n for n in nodes if isinstance(n, dict) and n.get("id")]
    ends = {n["id"] for n in good}
    sound = [e for e in edges if isinstance(e, dict) and {e.get("source"), e.get("target")} <= ends and e.get("relation")]
    return dict(resources.layout(dict(nodes=good, edges=sound)), problems=errors, notes=notes)


def file(key, kind, words, attached=()):
    """One file of a kind the lab knows, as text, with what its check says about it."""
    if kind not in resources.KINDS or kind not in resources.STRUCTURED:
        raise ValueError("The assistant can draft rules, a vocabulary, an ontology, checks, a schema or a graph here")
    data = asked(key, "Write one file in exactly this form.\n\n" + resources.describe(kind), words, attached)
    text = json.dumps(data, ensure_ascii=False, indent=1)
    found = resources.inspect(kind, "draft.json", text.encode())
    return dict(text=text, problems=found["errors"], notes=found.get("notes") or found.get("warnings") or [])
