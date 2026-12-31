"""What one file of an experiment is: where it came from, what is in each column, and what uses it."""

from collections import Counter

from . import pipelines, resources, store
from .usecases import task_for


def told(value):
    text = resources.as_text(value)
    return text if len(text) <= 160 else text[:157] + "..."


def columns(rows, meanings):
    """Each column with how often it is filled and what is in it. Few different values are counted, others are shown."""
    names = list(dict.fromkeys(k for r in rows[:2000] for k in r))
    out = []
    for name in names[:60]:
        filled = [r[name] for r in rows if r.get(name) not in (None, "", [], {})]
        seen = Counter(told(v) for v in filled)
        out.append(dict(name=name, means=meanings.get(name, ""), filled=len(filled), rows=len(rows), different=len(seen),
                        values=[list(x) for x in seen.most_common(8)] if len(seen) <= 8 else [[told(v), 1] for v in filled[:2]],
                        counted=len(seen) <= 8))  # fmt: skip
    return out


def about(key, rid):
    e = store.load(key)
    r = e.resource(rid)
    kind = resources.KINDS[r.kind]
    out = dict(kind=kind["name"], what=kind["what"], columns=[], facts=[], sample=None, problem=None)
    try:
        body = task_for(key).read(rid) if r.kind != "document" else None
        if r.kind == "graph":
            kinds = Counter(d.get("kind") or "no kind" for d in body["nodes"])
            links = Counter(d.get("relation") or d.get("label") or "link" for d in body["edges"])
            out["facts"] = [["Things", len(body["nodes"])], ["Links", len(body["edges"])]]
            out["columns"] = [dict(name=n, means=t, filled=sum(c.values()), rows=sum(c.values()), different=len(c), values=[list(x) for x in c.most_common(12)], counted=True)
                              for n, t, c in (("Kinds of things", "What the dots stand for", kinds), ("Kinds of links", "What the lines say", links))]  # fmt: skip
        elif isinstance(body, list) and body and all(isinstance(x, dict) for x in body):
            out["columns"], out["sample"] = columns(body, {f["name"]: f["text"] for f in kind["fields"]}), body[0]
            out["facts"] = [["Rows", len(body)], ["Columns", len(out["columns"])]]
        elif isinstance(body, dict):
            out["facts"] = [["Sections", len(body)]]
            out["columns"] = [dict(name=k, means="", filled=1, rows=1, different=1, values=[[told(v), 1]], counted=False) for k, v in list(body.items())[:40]]
        elif isinstance(body, str):
            out["facts"], out["sample"] = [["Words", len(body.split())]], body[:4000]
    except Exception as error:  # An odd file still has a name, a source and a purpose.
        out["problem"] = str(error)[:300]
    closed = r.split == "test" and not e.plan_lock
    if closed:  # Reading the final test before it is used would spoil it. The counts are safe to show.
        out["sample"] = None
        for c in out["columns"]:
            c["values"] = []
    uses = [dict(where="Capability", name=c.name, tab="capabilities") for c in e.capabilities if rid in c.uses.values()]
    for s in e.stages:
        if rid == s.practice:
            uses.append(dict(where="Stage, practice questions", name=s.name, tab="stages"))
        if rid == s.final:
            uses.append(dict(where="Stage, final test", name=s.name, tab="stages"))
        for c in s.changes:
            if rid in c.values.values():
                uses.append(dict(where=f"Stage, {pipelines.BY_ID[c.pipeline]['name']}", name=s.name, tab="stages"))
    return dict(out, uses=uses, closed=closed, path=str(store.locate(e, r)), fingerprint=r.sha256, unchanged=store.locate(e, r).is_file() and store.digest(store.locate(e, r)) == r.sha256)


