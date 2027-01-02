"""Scoped knowledge graph per case — context-provider, defined in EXP-002.

The lab's shared knowledge-graph capability takes one graph for the whole experiment. That is
right for most work and wrong for this one: only the four demonstrations live in the ITLA and
Guild graphs, and the other 240 cases each carry their own organization, with references like
`o1315/member/m4`. Looking one of those up in the ITLA graph finds nothing, which is why the
shared capability was adding an empty string to 240 of 244 questions.

The halves of a pair disagree on purpose, so the snapshots cannot be merged into one graph without
destroying what the pair measures. They are held apart instead, one graph per case, built by
scripts/build_case_graphs.py, and this reads the right one by case id.

What it adds to the prompt is the selected member's own records and nothing else: the association,
the policy, the member, the events that member led, and the company and market of each. Another
member's work stays in the graph and out of the evidence, which is the distinction the experiment
exists to test.

It also reports what it retrieved, so retrieval can be scored apart from the model. The owner's
specification is explicit about this: "an omitted project is a retrieval defect, while attributing
a supplied project to the wrong company is a model error."
"""

import json

from lab.capabilities import Bound, add, need, setting

LED = "LED"  # The one relation that ties a member to an event they personally led.


def graph_of(files, case_id):
    """The graph belonging to one case, or None when the file does not hold that case."""
    found = files.get("graphs")
    if isinstance(found, (str, bytes)):
        found = json.loads(found)
    if not isinstance(found, dict):
        return None
    return found.get(str(case_id))


def walk(graph, member_ref):
    """The records one member's own history reaches, and nothing another member's does.

    Returns (records in the order a reader would examine them, every reference reached).
    """
    nodes = {n["id"]: n for n in graph.get("nodes") or []}
    edges = graph.get("edges") or []
    out, seen = [], []

    def take(ref):
        if ref and ref in nodes and ref not in seen:
            seen.append(ref)
            out.append(nodes[ref])
            return True
        return False

    take(member_ref)
    # The association and the policy apply to everyone in the snapshot, so they are always examined.
    for n in nodes.values():
        if n.get("kind") in ("Association", "Policy"):
            take(n["id"])
    # Only events this member led, then whatever each of those events reaches.
    mine = [e["target"] for e in edges if e.get("source") == member_ref and e.get("relation") == LED]
    for event in mine:
        take(event)
        for e in edges:
            if e.get("source") == event:
                take(e.get("target"))
    return out, seen


# The order a reader examines the records in. A kind that is not named here is still shown, after
# these, because a record the model never sees is a record it can never cite.
READING_ORDER = ("Association", "Policy", "Member", "Expansion", "Company", "Industry", "Market")
TELLS = ("role", "years", "available", "history_complete", "industry", "code", "market", "company")


def describe(records, edges=()):
    """The records as lines a model can read, each keeping its own reference.

    An expansion also carries where its own links go. Deciding whether one project meets both the
    industry and the market means following that project to its company and to its market, so the
    links have to be on the page; choosing the right project is the part left to the model.
    """
    links = {}
    for e in edges or ():
        links.setdefault(e.get("source"), []).append((e.get("relation"), e.get("target")))
    kinds = [k for k in READING_ORDER if any(r.get("kind") == k for r in records)]
    kinds += sorted({str(r.get("kind") or "Other") for r in records} - set(READING_ORDER))
    held = {r["id"] for r in records}
    lines = []
    for kind in kinds:
        group = [r for r in records if (r.get("kind") or "Other") == kind]
        if not group:
            continue
        lines.append(kind.upper())
        for r in group:
            said = r.get("description") or r.get("label") or r["id"]
            extra = ", ".join(f"{k} {r[k]}" for k in TELLS if r.get(k) not in (None, ""))
            went = ", ".join(f"{rel.lower().replace('_', ' ')} {to}"
                             for rel, to in links.get(r["id"], []) if to in held)  # fmt: skip
            lines.append(f"  {r['id']} — {said}" + (f" ({extra})" if extra else "") + (f" -> {went}" if went else ""))
    return "\n".join(lines)


@add(
    "case_graph", "Knowledge graph and ontology", "around",
    summary="Looks the named member up in this case's own graph, adds the records their history reaches, and says what each kind of thing and each link means.",
    how="Each case has a graph of its own. The member is found in it, then the events that member personally "
        "led, then the company, industry and market each of those events reaches. Another member's work stays "
        "in the graph and out of what is added. The ontology goes with them, because a record whose kind and "
        "links are not explained is a string: the owner's paper names the graph and the ontology as one "
        "responsibility for that reason.",
    needs=[need("graphs", "other", "One file holding every case's graph, keyed by case id"),
           need("meanings", "ontology", "What each kind of thing and each link means", required=False)],
    settings=[
        setting("heading", "Heading above the records", default="Records you may cite"),
        setting("hops", "How far to follow a link from an event", kind="number", default=1, min=1, max=3),
    ],
    stage="prompt", order=20,
    proof="Questions whose answer is only in the graph, and near misses where another member led the "
          "matching project. Retrieval is scored on its own, before the model is judged.",
)  # fmt: skip
class CaseGraph(Bound):
    def member_of(self, case):
        """The reference of the member this case is about, from the case's own record."""
        record = getattr(case, "record", None) or {}
        return ((record.get("input") or {}).get("member") or {}).get("ref")

    def prompt(self, case):
        graph = graph_of(self.files, getattr(case, "id", ""))
        member = self.member_of(case)
        if not graph or not member:
            return ""
        records, _ = walk(graph, member)
        if not records:
            return ""
        heading = self.settings.get("heading") or "Records you may cite"
        said = [f"{heading}:\n{describe(records, graph.get('edges') or [])}"]
        if meant := self.meanings():
            said.append(meant)
        return "\n\n".join(said)

    def meanings(self):
        """What each kind of thing and each link means, from this experiment's ontology.

        One of the six is "knowledge graphs AND ontologies". Records without their meanings are
        just strings: the distinction between leading an expansion and working for a company is
        in the ontology, not in the graph.
        """
        found = self.files.get("meanings")
        if isinstance(found, (str, bytes)):
            found = json.loads(found)
        if not isinstance(found, dict):
            return ""
        lines = []
        for name, about in (found.get("kinds") or {}).items():
            said = (about or {}).get("meaning") if isinstance(about, dict) else None
            lines.append(f"- {name}: {said}" if said else f"- {name}")
        for name, ends in (found.get("relations") or {}).items():
            if isinstance(ends, list) and len(ends) == 2:
                lines.append(f'- "{name}" goes from a {ends[0]} to a {ends[1]}.')
        return "What the facts mean:\n" + "\n".join(lines) if lines else ""

    def facts(self, case):
        """What was retrieved, recorded beside the answer so retrieval can be scored on its own."""
        graph = graph_of(self.files, getattr(case, "id", ""))
        member = self.member_of(case)
        if not graph or not member:
            return []
        _, refs = walk(graph, member)
        return [f"retrieved: {len(refs)} records for {member}"]
