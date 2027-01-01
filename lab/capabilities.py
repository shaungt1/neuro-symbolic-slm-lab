"""Kinds of capability an experiment can add to a model, what each one needs, and how it works.

A kind is generic. An experiment adds one by naming it, choosing settings and attaching files, so
no code changes are needed.

Kinds come from two places:

- **Shared.** `lab/extensions/*.py`, loaded once at start. Every experiment may use them.
- **Private.** `experiments/<id>/extensions/*.py`, loaded for that experiment only. Nothing else in
  the lab can see them, so one experiment's own code can never appear in another.

An experiment may also narrow the shared set: `allowed` in experiment.yaml lists the kinds it works
with. Empty means every shared kind. Private kinds are always offered to their owner.
"""

import hashlib
import importlib
import importlib.util
import json
import math
import pkgutil
import re
import sys
from collections import Counter

import networkx as nx

from . import designs, extensions, grading, paths, reading, resources, rules
from .techniques import Technique

PLACES = {
    "around": ("Around the model", "Works in the prompt or on the answer. The weights stay the same, "
               "so it can be switched on and off, and it moves to a smaller model."),
    "inside": ("Inside the model", "Changes the weights by training on your examples. Makes a new adapter or model."),
    "both": ("Both", "Code and the model work together, or a trained model uses an outside tool."),
    "measure": ("In the test", "Changes nothing about the model. Makes the test harder to pass by luck."),
}  # fmt: skip


def need(role, kind, why, required=True, either=""):
    """One file a kind reads. Needs with the same `either` stand for each other: one of them is enough."""
    return dict(role=role, kind=kind, why=why, required=required) | (dict(either=either) if either else {})


def setting(name, label, kind="text", **extra):
    return dict(name=name, label=label, kind=kind, **extra)


KINDS, CLASSES = {}, {}  # The shared set. Every experiment may use these.
OWNED = {}  # experiment id -> dict(kinds=..., classes=..., stamp=...). Loaded on demand.
_into = None  # While an experiment's own extensions load, the pair they register into.
_owner = None  # ... and whose experiment it is.


STAGES = ("prompt", "generation", "verification", "repeat", "evaluation", "routing", "tool", "training")
STATUSES = ("ready", "code", "pipeline")


def add(id, name, where, summary, how, needs=(), settings=(), status="ready", stage="prompt",
        order=50, runtime=None, proof="", pipelines=()):  # fmt: skip
    """Register a kind. Used as a decorator when the lab can run it.

    Every choice is checked here, while the file is being read, so a typo is reported against that
    file instead of breaking a page later.
    """
    kinds, classes = _into or (KINDS, CLASSES)
    if id in KINDS or id in kinds:
        raise ValueError(f"Capability kind already exists: {id}")
    if where not in PLACES:
        raise ValueError(f"{id}: where must be one of {', '.join(PLACES)}, not {where!r}")
    if stage not in STAGES:
        raise ValueError(f"{id}: stage must be one of {', '.join(STAGES)}, not {stage!r}")
    if status not in STATUSES:
        raise ValueError(f"{id}: status must be one of {', '.join(STATUSES)}, not {status!r}")
    if unknown := [n["kind"] for n in needs if n["kind"] not in resources.KINDS]:
        raise ValueError(f"{id}: not a kind of file: {', '.join(unknown)}")
    # A choice that names no options has nothing to choose from, so it is a field to type in.
    settings = [dict(s, kind="text") if s["kind"] == "choice" and not s.get("options") else s for s in settings]
    kinds[id] = dict(
        id=id, name=name, where=where, summary=summary, how=how, needs=list(needs),
        settings=settings, status=status, stage=stage, order=order, runtime=runtime,
        proof=proof, pipelines=list(pipelines), owner=None if kinds is KINDS else _owner,
    )  # fmt: skip

    def keep(cls):
        classes[id] = cls
        return cls

    return keep


class Bound(Technique):
    """One capability of one experiment, with its settings and files."""

    def __init__(self, spec, capability, files):
        self.id, self.name = capability.id, capability.name
        self.summary = capability.description or spec["summary"]
        self.stage, self.order, self.runtime = spec["stage"], spec["order"], spec["runtime"]
        self.settings = {s["name"]: s.get("default") for s in spec["settings"]} | capability.settings
        self.files = files  # role -> parsed contents
        self.extras = [x for x in getattr(capability, "extras", ()) if x.to == "model"]

    def added(self):
        """The fields, rules, steps and files the owner added to this capability for the model to read."""
        pick = lambda kind: [x for x in self.extras if x.type == kind]  # noqa: E731
        out = [f"{x.name}: {x.value}" for x in pick("field") if x.value]
        if found := pick("rule"):
            out += [f"{self.name}, rules to follow:", *(f"- {x.value or x.name}" for x in found)]
        if found := pick("step"):
            out += [f"{self.name}, steps to take:", *(f"{i}. {x.value or x.name}" for i, x in enumerate(found, 1))]
        for x in pick("resource"):
            if got := designs.lines(self.files.get(f"added:{x.id}"), 60):
                out += [f"{x.name}:", *got]
        return "\n".join(out) or None


# --- Understanding the request


@add(
    "semantic_parsing", "Semantic parsing", "around",
    "Turns free wording into precise fields.",
    "Adds the meaning of each field and its allowed values to the prompt. It can also read the fields from the words of "
    "the conversation by itself. A later message then replaces only the fields it names.",
    [need("vocabulary", "vocabulary", "The fields, their allowed values and what each value means"),
     need("examples", "examples", "Requests with their correct fields, shown to the model", False)],
    [setting("reading", "Who reads the request", "choice", options=["the model", "code first, then the model"], default="the model",
             help="Code knows only the words in your vocabulary. Leave this on the model when you want to measure how well the model reads.")],
    order=10,
    proof="Questions that ask for the same thing in different words, and some that leave a field unclear.",
)  # fmt: skip
class SemanticParsing(Bound):
    def prompt(self, case):
        lines = ["Request fields:"]
        for name, f in self.files["vocabulary"]["fields"].items():
            values = "; ".join(f"{k} = {v}" for k, v in (f.get("values") or {}).items())
            lines.append(f"- {name}: {f['description']}" + (f" Values: {values}." if values else ""))
        if note := self.files["vocabulary"].get("note"):
            lines.append(str(note))
        if self.settings.get("reading") == "code first, then the model":
            found = reading.read(self.files["vocabulary"], case.turns)
            lines += ["Read from the words of this request:", *(f"- {k} = {json.dumps(v)}" for k, v in found["fields"].items())]
            if found["open"]:
                lines.append(f"Still open: {', '.join(found['open'])}.")
        if rows := self.files.get("examples"):
            lines.append(shots(rows, 4))
        return "\n".join(lines)


def shots(rows, count):
    out = ["Worked examples:"]
    for r in rows[:count]:
        out.append(f"Question: {r['prompt']}\nAnswer: {resources.as_text(r['answer'])}")
    return "\n\n".join(out)


@add(
    "examples", "Worked examples", "around",
    "Shows the model a few solved questions first.",
    "Places the examples in the prompt, in file order.",
    [need("examples", "examples", "Solved questions in the form you want")],
    [setting("count", "How many to show", "number", default=4, min=1, max=20)],
    order=45, proof="Normal test questions. Compare with the same model without examples.",
)  # fmt: skip
class Examples(Bound):
    def prompt(self, case):
        return shots(self.files["examples"], int(self.settings["count"]))


# --- Knowledge


def mentioned(graph, text):
    """Nodes whose id or label appears in the text as whole words."""
    words = " " + re.sub(r"[^\w]+", " ", text.casefold()) + " "
    found = []
    for n in graph["nodes"]:
        for name in {str(n["id"]), str(n["label"])}:
            plain = re.sub(r"[^\w]+", " ", name.casefold()).strip()
            if plain and f" {plain} " in words:
                found.append(n["id"])
                break
    return found


def links(graph, only=None):
    names = {n["id"]: n.get("description") or n["label"] for n in graph["nodes"]}
    return [f"{names[e['source']]} -> {e['relation']} -> {names[e['target']]}"
            for e in graph["edges"] if only is None or (e["source"] in only and e["target"] in only)]  # fmt: skip


def nearby(graph, start, hops, forward=False):
    near, edge = set(start), set(start)
    for _ in range(hops):
        edge = {b for e in graph["edges"]
                for a, b in ((e["source"], e["target"]), *(() if forward else ((e["target"], e["source"]),)))
                if a in edge} - near  # fmt: skip
        near |= edge
    return near


SCALARS = (str, int, float, bool)
DRAWN = ("id", "label", "kind", "description", "x", "y", "name")  # Shown already, or only there to draw with.


class GraphReader(Bound):
    """What every capability that walks a graph has in common: which graph, where to begin, how far."""

    def graph(self, case):
        """The graph of this question, or the one graph that every question shares."""
        own = (self.files.get("graphs") or {}).get(case.id)
        return dict(nodes=own["nodes"], edges=own.get("edges") or []) if own else self.files.get("graph")

    def start(self, case, graph):
        """Where to begin: the thing the records name, or else the things the question names."""
        path, held = str(self.settings.get("start") or "").strip(), {n["id"] for n in graph["nodes"]}
        if path:
            found = [str(x) for x in rules.collect(case.records, path.split(".")) if str(x) in held]
            if found:
                return found
        return mentioned(graph, case.text)


def shown(node):
    """One thing of a graph on one line, with its id, so that an answer can name it."""
    more = ", ".join(f"{k} {json.dumps(v) if isinstance(v, bool) else v}" for k, v in node.items()
                     if k not in DRAWN and isinstance(v, SCALARS) and str(v) != "" and str(v) != str(node["label"]))  # fmt: skip
    return f"{node['id']}: {node['label']}" + (f" ({more})" if more else "")


START = setting("start", "Where to begin", default="",
                help="The place in the records that names the thing to begin with, such as member.ref. Leave it empty to begin with the things named in the question.")  # fmt: skip


@add(
    "knowledge_graph", "Knowledge graph", "around",
    "Gives the model facts from a graph.",
    "Finds the thing the question is about, follows its links, and adds those facts to the prompt. With an ontology it "
    "also says what each kind of thing and each link means. It uses the graph of the question itself when there is one.",
    [need("graph", "graph", "One graph that every question shares", either="graph"),
     need("graphs", "graphs", "A graph for each question, when questions have records of their own", either="graph"),
     need("ontology", "ontology", "What each kind of thing and each link means", False)],
    [setting("scope", "Which facts", "choice", options=["mentioned", "all"], default="mentioned"),
     START,
     setting("direction", "Which links to follow", "choice", options=["both ways", "only forward"], default="both ways",
             help="Only forward keeps out what merely points at the same thing, such as the work of somebody else."),
     setting("hops", "Steps to follow", "number", default=2, min=1, max=6),
     setting("always", "Kinds that always belong", default="", help="Kinds to add even when no step reaches them, such as Policy. Separate them with commas."),
     setting("form", "How facts are written", "choice", options=["links", "records"], default="links",
             help="Links writes one line per link. Records also gives every thing its id and its values, so that an answer can name its evidence."),
     setting("limit", "Most facts to add", "number", default=60, min=1, max=500)],
    order=20, proof="Questions whose answers are only in the graph, plus some the graph cannot answer.",
)  # fmt: skip
class KnowledgeGraph(GraphReader):
    def reached(self, case):
        """(the graph, the ids it found for this question, or None for everything)."""
        graph = self.graph(case)
        if not graph:
            return dict(nodes=[], edges=[]), set()
        if self.settings["scope"] != "mentioned":
            return graph, None
        start = self.start(case, graph)
        if not start:
            return graph, None
        near = nearby(graph, start, int(self.settings["hops"]), self.settings.get("direction") == "only forward")
        kinds = {k.strip() for k in str(self.settings.get("always") or "").split(",") if k.strip()}
        return graph, near | {n["id"] for n in graph["nodes"] if n.get("kind") in kinds}

    def supplied(self, case):
        graph, only = self.reached(case)
        return {n["id"] for n in graph["nodes"]} if only is None else only

    def facts(self, case):
        if self.settings.get("form") == "records":
            return None
        graph, only = self.reached(case)
        return links(graph, only)[: int(self.settings["limit"])]

    def prompt(self, case):
        out = []
        if self.settings.get("form") == "records":
            graph, only = self.reached(case)
            kinds = {}
            for n in graph["nodes"]:
                if only is None or n["id"] in only:
                    kinds.setdefault(n["kind"], []).append("- " + shown(n))
            lines = [x for kind, rows in kinds.items() for x in (f"{kind}:", *rows)]
            edges = [f"- {e['source']} -> {e['relation']} -> {e['target']}" for e in graph["edges"]
                     if only is None or (e["source"] in only and e["target"] in only)]  # fmt: skip
            if lines:
                out += ["Records from the knowledge graph:", *lines, "Links between them:", *edges[: int(self.settings["limit"])]]
        if self.files.get("ontology"):
            out.append(meanings(self.files["ontology"]))
        return "\n".join(out) or None


def meanings(ontology):
    """An ontology in words."""
    kinds, relations = resources.ontology_parts(ontology)
    lines = ["What the facts mean:"]
    lines += [f"- {k}: {v['meaning']}" for k, v in kinds.items() if v.get("meaning")]
    return "\n".join(lines + [f"- \"{k}\" goes from a {a} to a {b}." for k, (a, b) in relations.items()])


@add(
    "ontology", "Meaning of the links", "around",
    "Tells the model what each kind of thing and each link means.",
    "Writes the ontology in words and adds it to the prompt. Use it together with a knowledge graph.",
    [need("ontology", "ontology", "The kinds of things and the links between them")],
    order=25, proof="Questions where two similar links are easy to confuse, or a link can be read backwards.",
)  # fmt: skip
class Ontology(Bound):
    def prompt(self, case):
        return meanings(self.files["ontology"])


@add(
    "multi_hop", "Multi-step reasoning", "around",
    "Shows the chains of facts that connect the things in a question.",
    "Follows the links of a graph from the thing the question is about, and adds every chain to the prompt. It keeps the "
    "facts of one chain together, so that the model cannot join the industry of one project with the country of another.",
    [need("graph", "graph", "One graph that every question shares", either="graph"),
     need("graphs", "graphs", "A graph for each question, when questions have records of their own", either="graph")],
    [setting("chains", "Which chains", "choice", options=["between the named things", "every branch from the start"], default="between the named things",
             help="Between the named things looks for paths that join two things in the question. Every branch follows each link away from the start and groups what belongs together."),
     START,
     setting("branch", "Link that starts a branch", default="", help="For example LED, so that each project someone led becomes a branch of its own. Leave it empty for every link."),
     setting("hops", "Longest chain", "number", default=4, min=2, max=8),
     setting("limit", "Most chains to add", "number", default=12, min=1, max=100)],
    order=30, proof="Questions that need two or more links, and near misses where one link is wrong.",
)  # fmt: skip
class MultiHop(GraphReader):
    RULE = "Use one continuous chain of facts. Never join parts of different chains."

    def branches(self, case):
        """Every branch from the start: [(what it begins with, [paths through it])]. Each path is a list of (link, id)."""
        graph, limit = self.graph(case), int(self.settings["limit"])
        if not graph:
            return []
        after, want, out = {}, str(self.settings.get("branch") or "").strip(), []
        for e in graph["edges"]:
            after.setdefault(e["source"], []).append((e["relation"], e["target"]))

        def walk(path, seen, left):
            steps = [(r, t) for r, t in after.get(path[-1][1], []) if t not in seen] if left else []
            return [p for r, t in steps for p in walk([*path, (r, t)], {*seen, t}, left - 1)] if steps else [path]

        for a in self.start(case, graph):
            for relation, b in after.get(a, []):
                if not want or relation == want:
                    out.append((a, walk([(relation, b)], {a, b}, int(self.settings["hops"]) - 1)))
        return out[:limit]

    def supplied(self, case):
        if self.settings.get("chains") != "every branch from the start":
            return set()
        return {x for a, paths in self.branches(case) for p in paths for x in (a, *(t for _, t in p))}

    def prompt(self, case):
        if self.settings.get("chains") == "every branch from the start":
            graph = self.graph(case)
            names = {n["id"]: f"{n['label']} ({n['id']})" for n in graph["nodes"]} if graph else {}
            out = []
            for i, (a, found) in enumerate(self.branches(case), 1):
                out.append(f"Chain {i}, everything here belongs to {names[found[0][0][1]]}:")
                out += ["- " + names[a] + "".join(f" -> {r} -> {names[t]}" for r, t in p) for p in found]
            return self.RULE + "\n" + ("\n".join(out) if out else "No chain starts here.")
        return self.between(case)

    def between(self, case):
        graph = self.graph(case) or dict(nodes=[], edges=[])
        g = nx.DiGraph()
        for e in graph["edges"]:
            g.add_edge(e["source"], e["target"], relation=e["relation"])
        names = {n["id"]: n["label"] for n in graph["nodes"]}
        start = [n for n in mentioned(graph, case.text) if n in g]
        hops, limit, out = int(self.settings["hops"]), int(self.settings["limit"]), []
        for a in start:
            for b in start:
                if a != b and len(out) < limit:
                    for path in nx.all_simple_paths(g, a, b, cutoff=hops):
                        chain = names[path[0]]
                        for x, y in zip(path, path[1:]):
                            chain += f" -> {g.edges[x, y]['relation']} -> {names[y]}"
                        out.append("- " + chain)
                        if len(out) >= limit:
                            break
        return self.RULE + ("\nChains that connect the things in this question:\n" + "\n".join(out) if out else "")


def pieces(text, size=900):
    """Split a document at blank lines into parts of about `size` characters."""
    out, now = [], ""
    for block in re.split(r"\n\s*\n", text):
        if now and len(now) + len(block) > size:
            out.append(now.strip())
            now = ""
        now += block + "\n\n"
    return [p for p in (*out, now.strip()) if p]


def words(text):
    return re.findall(r"\w{2,}", text.casefold())


def search(parts, question, count):
    """Rank parts by shared words, giving rare words more weight (BM25)."""
    bags = [Counter(words(p)) for p in parts]
    average = sum(sum(b.values()) for b in bags) / max(1, len(bags))
    scores = []
    for i, bag in enumerate(bags):
        total, length = 0.0, sum(bag.values())
        for w in set(words(question)):
            if bag[w]:
                seen = sum(w in b for b in bags)
                rare = math.log(1 + (len(bags) - seen + 0.5) / (seen + 0.5))
                total += rare * bag[w] * 2.2 / (bag[w] + 1.2 * (0.25 + 0.75 * length / average))
        scores.append((total, -i))
    return [parts[-i] for s, i in sorted(scores, reverse=True)[:count] if s > 0]


@add(
    "document_lookup", "Document lookup", "around",
    "Finds the passages of a document that fit the question.",
    "Splits the document at blank lines, ranks the parts by shared words and adds the best ones.",
    [need("document", "document", "A text or Markdown file with the answers in it")],
    [setting("count", "Passages to add", "number", default=3, min=1, max=12)],
    order=22, proof="Questions the document answers, and some it does not.",
)  # fmt: skip
class DocumentLookup(Bound):
    def facts(self, case):
        return search(pieces(self.files["document"]), case.text, int(self.settings["count"]))


# --- Rules


@add(
    "rules", "Decision rules in the prompt", "around",
    "Tells the model your policy as clear, ordered steps.",
    "Writes the rules in words and adds them to the prompt. The model still has to apply them.",
    [need("rules", "rules", "The policy, in the order it applies")],
    order=40, proof="Questions on both sides of every limit, and exactly on it.",
)  # fmt: skip
class Rules(Bound):
    def prompt(self, case):
        return rules.describe(self.files["rules"])


@add(
    "symbolic_executor", "Rule engine decides", "both",
    "The model reads the request. Code makes the decision.",
    "Takes the fields that the model read, and the records behind the question, and runs your rules on them. The result "
    "is scored separately. The model's own answer is never changed.",
    [need("rules", "rules", "The policy to run"),
     need("vocabulary", "vocabulary", "Needed only when code reads the request", False)],
    [setting("reading", "Who reads the request", "choice", options=["the model", "code"], default="the model",
             help="The rules need to know what was asked. With code, the vocabulary supplies it and the model is not involved."),
     setting("under", "Field that holds what was asked", default="", help="For example criteria, when the answer keeps those values together. Leave it empty when they are at the top."),
     setting("tell", "Also show the rules to the model", "flag", default=False, help="Writes the same rules into the question, so that the model can follow them.")],
    stage="verification", order=70, proof="The same questions, compared with the model deciding alone.",
)  # fmt: skip
class SymbolicExecutor(Bound):
    def prompt(self, case):
        return rules.describe(self.files["rules"]) if self.settings.get("tell") else None

    def decide(self, case, prediction):
        """The decision of the rules for one question, or nothing when there is no request to work with."""
        facts = {**(prediction if isinstance(prediction, dict) else {}), **case.facts, **case.records}
        if self.settings.get("reading") == "code" and self.files.get("vocabulary"):
            asked, under = reading.read(self.files["vocabulary"], case.turns)["fields"], self.settings.get("under")
            facts |= {under: asked} if under else asked
        elif not isinstance(prediction, dict):
            return None
        return rules.work_out(self.files["rules"], facts)

    def after(self, case, prediction):
        found = self.decide(case, prediction)
        if not found:
            return dict(assisted=None)
        field = self.files["rules"].get("cite_as") or "evidence"
        return dict(assisted=dict(outcome=found["outcome"], reason=found["rule"], decision=case.headline(found["outcome"]),
                                  others=[{field: refs} for refs in found["accepted"][1:]]))  # fmt: skip


# --- Controlling and checking answers


@add(
    "constrained_output", "Fixed answer format", "around",
    "The model can only write answers that fit your format.",
    "Blocks every token that would break the JSON Schema. Works with GGUF models only.",
    [need("schema", "schema", "The allowed fields and values")],
    stage="generation", order=50, runtime="gguf", proof="Compare the share of valid answers with it on and off.",
)  # fmt: skip
class ConstrainedOutput(Bound):
    def schema(self, case):
        return self.files["schema"]


@add(
    "self_consistency", "Majority vote", "around",
    "Asks several times and keeps the most common answer.",
    "Lets the model answer the same question several times with some chance in it, and counts. Two answers are the same "
    "when they name the same number, label or fields. For free text the most typical answer is taken. "
    "Five answers take five times as long.",
    [],
    [setting("answers", "How often to ask", "number", default=5, min=3, max=25),
     setting("temperature", "How much chance", "number", default=0.7, min=0.1, max=1.5)],
    stage="repeat", order=55, proof="Accuracy gained against the extra time.",
)  # fmt: skip
class MajorityVote(Bound):
    def ask(self, once, sampling, case, stop, trace, messages=(), ids=()):
        """`once(sampling, emit)` gives one answer. Returns the chosen answer, its numbers and what is worth keeping."""
        spec = getattr(getattr(case, "task", None), "spec", None)
        said, infos, count = [], [], int(self.settings["answers"])
        for i in range(count):
            text, chance = [], sampling.temperature or float(self.settings["temperature"])
            info = once(sampling.model_copy(update=dict(seed=(sampling.seed + i) % 2**31, temperature=chance)), text.append)
            if stop.is_set() and said:
                break  # Half an answer has no vote.
            said.append("".join(text))
            infos.append(info)
            trace(f"Answer {i + 1} of {count}", said[-1][:600])
            if stop.is_set():
                break
        found = grading.vote(said, spec)
        pick = found.pop("pick")
        if found["said"]:
            trace(f"{found['top']} of {found['of']} agree", "\n".join(f"{x['times']} × {x['answer']}" for x in found["said"]))
        info = dict(infos[pick], output_tokens=sum(x["output_tokens"] for x in infos))
        return said[pick], info, dict(votes=dict(found, answers=[a[:2000] for a in said]))


def authority(prediction, case, files, under):
    """What the rules decide for this question, from the records and the words of the request. Never from the answer key."""
    facts = {**(prediction if isinstance(prediction, dict) else {}), **case.facts, **case.records}
    if files.get("vocabulary"):
        asked = reading.read(files["vocabulary"], case.turns)["fields"]
        facts |= {under: asked} if under else asked
    return rules.work_out(files["rules"], facts)


def once_only(answer):
    """A key that stands twice in one object. A JSON reader keeps the last one and says nothing."""
    twice = []

    def pairs(found):
        names = [k for k, _ in found]
        twice.extend(k for k in set(names) if names.count(k) > 1)
        return dict(found)

    try:
        json.loads(answer, object_pairs_hook=pairs)
    except (ValueError, RecursionError):
        return None
    return twice[0] if twice else None


def named_in(records):
    """Every text value in the records, so that something an answer names can be looked up."""
    if isinstance(records, dict):
        return [x for v in records.values() for x in named_in(v)]
    if isinstance(records, list):
        return [x for v in records for x in named_in(v)]
    return [records] if isinstance(records, str) else []


def run_check(check, answer, prediction, case, files):
    """One declared check. Returns (passed, detail)."""
    kind, want = check["type"], check.get("value")
    if kind == "schema":
        if not files.get("schema"):
            return False, "No answer format is attached to this capability"
        if not isinstance(prediction, dict):
            return False, "The answer is not a complete JSON object"
        if twice := once_only(answer):
            return False, f"{twice} stands there twice"
        fault = resources.misfit(files["schema"], prediction)
        return not fault, fault or ""
    if kind == "request":
        if not files.get("vocabulary"):
            return False, "No vocabulary is attached to this capability"
        said = prediction.get(check["field"]) if check.get("field") and isinstance(prediction, dict) else prediction
        found = reading.read(files["vocabulary"], case.turns)["fields"]
        wrong = [k for k, v in found.items() if not isinstance(said, dict) or said.get(k) != v]
        return not wrong, "The request says " + ", ".join(f"{k} = {json.dumps(found[k])}" for k in wrong) if wrong else ""
    is_json = isinstance(prediction, dict)
    if kind == "json":
        return is_json, "" if is_json else "The answer is not a JSON object"
    if kind == "required":
        missing = [k for k in want if not is_json or prediction.get(k) in (None, "")]
        return not missing, "Missing: " + ", ".join(missing) if missing else ""
    value = prediction.get(check["field"]) if check.get("field") and is_json else answer
    if check.get("field") and not is_json:
        return False, "The answer is not a JSON object"
    if kind == "allowed":
        return value in want, f"Got {value!r}"
    if kind == "in_graph":
        known = {str(n["id"]) for n in files["graph"]["nodes"]} if files.get("graph") else set()
        cited = value if isinstance(value, list) else [value]
        unknown = [str(c) for c in cited if str(c) not in known]
        return not unknown, "Not in the graph: " + ", ".join(unknown) if unknown else ""
    if kind == "no_repeats":
        rows = value if isinstance(value, list) else [value]
        again = [str(x) for i, x in enumerate(rows) if x in rows[:i]]
        return not again, "More than once: " + ", ".join(again) if again else ""
    if kind == "in_records":
        known = set(named_in(case.records))
        unknown = [str(x) for x in (value if isinstance(value, list) else [value]) if str(x) not in known]
        return not unknown, "Not in the records: " + ", ".join(unknown) if unknown else ""
    if kind in ("follows_rules", "evidence"):
        if not files.get("rules"):
            return False, "No rules file is attached to this capability"
        if not is_json:
            return False, "The answer is not a JSON object"
        found = authority(prediction, case, files, check.get("under"))
        if kind == "evidence":
            ways = found["accepted"] or [[]]
            best = min(ways, key=lambda way: len(set(way) ^ set(map(str, value or []))))
            gone, extra = [x for x in best if x not in (value or [])], [str(x) for x in value or [] if str(x) not in best]
            detail = "; ".join(filter(None, [gone and "Missing: " + ", ".join(gone), extra and "Does not prove it: " + ", ".join(extra)]))
            return not detail, detail
        outcome = {k: v for k, v in found["outcome"].items() if not want or k in want}
        wrong = {k: v for k, v in outcome.items() if not grading.equal(prediction.get(k), v)}
        return not wrong, f"Rule {found['rule']} gives {json.dumps(outcome)}" if wrong else ""
    text = resources.as_text(value) if value is not None else ""
    if kind == "matches":
        return bool(re.search(want, text[:20000])), f"Does not match {want}"
    if kind == "contains":
        return want.casefold() in text.casefold(), f"Does not mention {want}"
    if kind == "not_contains":
        return want.casefold() not in text.casefold(), f"Mentions {want}"
    count = len(text.split())
    return count <= want, f"{count} words, the limit is {want}"


@add(
    "verification", "Answer checking", "around",
    "Code tests every finished answer against your checks.",
    "Runs each check on the answer and reports pass or fail. Tests also show how many wrong answers "
    "were caught and how many right ones were blocked.",
    [need("checks", "checks", "What must be true of a good answer"),
     need("graph", "graph", "Needed for checks that look things up", False),
     need("rules", "rules", "Needed for checks that apply the policy", False),
     need("schema", "schema", "Needed to check the form of the answer", False),
     need("vocabulary", "vocabulary", "Needed to check what was read from the request", False),
     need("exam", "other", "Answers with known faults, to test the checker itself", False)],
    [setting("after", "When a check has failed", "choice", options=["run the other checks too", "stop there"], default="run the other checks too",
             help="Stop there names the first fault only. That is clearer when a later check means nothing after an earlier one failed.")],
    stage="verification", order=60, proof="Good answers and deliberately broken ones.",
)  # fmt: skip
class Verification(Bound):
    def after(self, case, prediction, answer=""):
        out = []
        for c in self.files["checks"]["checks"]:
            ok, detail = run_check(c, answer, prediction, case, self.files)
            out.append(dict(name=c["name"], ok=ok, detail="" if ok else detail))
            if not ok and self.settings.get("after") == "stop there":
                break
        return dict(checks=out)


@add(
    "answer_repair", "Check and try again", "around",
    "When a check fails, the model hears why and gets another try.",
    "Runs Answer checking on each answer. If a check fails, the model sees its own answer and the reason, and answers again. "
    "The answer with the fewest failed checks counts. The checks never know the right answer.",
    [],
    [setting("tries", "Most extra tries", "number", default=1, min=1, max=5),
     setting("reason", "What the model is told", "choice", options=["the reason", "only to check again"], default="the reason")],
    stage="repeat", order=65, proof="More right answers than when it is only asked again, and no right answer turned wrong.",
)  # fmt: skip
class AnswerRepair(Bound):
    def ask(self, once, sampling, case, stop, trace, messages=(), ids=()):
        checks = [t for t in case.select(ids) if isinstance(t, Verification)]
        if not checks:
            raise ValueError(f"{self.name} needs Answer checking. Switch it on too")
        talk, tries, infos = list(messages), [], []
        for i in range(int(self.settings["tries"]) + 1):
            text = []
            info = once(sampling, text.append, talk)
            answer = "".join(text)
            if stop.is_set() and tries:
                break  # Half an answer replaces nothing.
            said = grading.final(answer) or ""
            found = [c for t in checks for c in t.after(case, grading.parse_json(said)[0], said)["checks"]]
            bad = [c["name"] + (f": {c['detail']}" if c["detail"] else "") for c in found if not c["ok"]]
            tries.append(dict(answer=answer, failed=bad))
            infos.append(info)
            if stop.is_set() or not bad or i == int(self.settings["tries"]):
                break
            trace(f"{len(bad)} checks failed, asking again", "\n".join(bad))
            why = "Your answer failed these checks:\n" + "\n".join(f"- {b}" for b in bad) if self.settings["reason"] == "the reason" else (
                "Check your answer again.")
            talk += [dict(role="assistant", content=said), dict(role="user", content=(
                why + "\n\nAnswer the question again, in the same form as before. Give only the answer."))]
        best = min(range(len(tries)), key=lambda i: len(tries[i]["failed"]))  # On a tie the earlier answer stays.
        info = dict(infos[best], output_tokens=sum(x["output_tokens"] for x in infos))
        return tries[best]["answer"], info, dict(repair=dict(used=best, tries=[t | dict(answer=t["answer"][:2000]) for t in tries]))


@add(
    "counterfactual", "Matched pairs", "measure",
    "Two questions that differ by one fact must both be right.",
    "Scores each pair together, so one lucky answer earns nothing.",
    [need("questions", "questions", "Questions with pair and pair_expects filled in"),
     need("changes", "table", "What was changed in each pair, so that a result can be read by kind of change", False)],
    stage="evaluation", order=80, proof="The pairs are the proof.",
)  # fmt: skip
class Counterfactual(Bound):
    pass


@add(
    "instructions", "Your own instructions", "around",
    "Any behavior you can describe in words.",
    "Adds your text to the prompt. Use it to try an idea quickly before building anything.",
    [], [setting("text", "Instructions to add", "longtext", required=True)],
    order=15, proof="Questions where the behavior matters, and some where it should not appear.",
)  # fmt: skip
class Instructions(Bound):
    def prompt(self, case):
        return self.settings.get("text") or None


# --- Inside the weights. These run as pipelines, so there is no class to switch on.

add("trained_skill", "Trained behavior", "inside",
    "Teaches the model a behavior by example, so it no longer needs long instructions.",
    "Train an adapter from your examples, then test it against the same model without the adapter.",
    [need("training", "training", "Reviewed examples of the exact behavior"),
     need("questions", "questions", "Separate questions to prove it learned the skill, not the examples")],
    status="pipeline", stage="training", pipelines=["qlora", "lora", "dora", "full"],
    proof="Questions with names, facts and wording that never appear in training.")  # fmt: skip
add("distilled_skill", "Learned from a larger model", "inside",
    "A small model learns from the answers of a larger one.",
    "The larger model answers your prompts, correct answers are kept, and the small one trains on them.",
    [need("training", "training", "Prompts with reviewed answers"),
     need("questions", "questions", "Separate questions for the final comparison")],
    status="pipeline", stage="training", pipelines=["distill"],
    proof="Compare the small model before, the small model after, and the teacher.")  # fmt: skip

# --- Known families that need code before the lab can run them.

add("tool_use", "Tool use", "both", "The model calls a calculator, solver or search and uses the result.",
    "Needs a plug-in that runs the tool and returns its result to the model.",
    [need("questions", "questions", "Tasks that need the tool, and some that do not")],
    status="code", stage="tool", proof="Right tool, right inputs, right final answer.")  # fmt: skip
add("routing", "Routing", "both", "Rules choose which model or adapter answers.",
    "Needs a plug-in that picks a model for each question.",
    [need("questions", "questions", "Questions labelled with the right route")],
    status="code", stage="routing", proof="Share sent to the right place, and total time saved.")  # fmt: skip
add("steering", "Activation steering", "inside",
    "Pushes the model toward a behavior by adding a direction to its hidden state.",
    "Needs a plug-in that finds and applies the direction.",
    [need("examples", "examples", "Contrasting examples of the behavior")],
    status="code", stage="generation", proof="The behavior changes and general skill does not drop.")  # fmt: skip

SHARED_PROBLEMS = []  # Files in lab/extensions/ or templates/ that would not load, in words.

for module in pkgutil.iter_modules(extensions.__path__):
    try:
        importlib.import_module(f"{extensions.__name__}.{module.name}")
    except Exception as e:  # One bad shared file must not stop the whole lab from starting.
        SHARED_PROBLEMS.append(f"lab/extensions/{module.name}.py: {type(e).__name__}: {e}")


def load_templates():
    """Designs an owner handed from an experiment to the whole lab. Re-read when a file changes."""
    global _templates_stamp
    folder = paths.TEMPLATES
    files = sorted(folder.glob("*.yaml")) if folder.is_dir() else []
    stamp = [(f.name, f.stat().st_mtime_ns) for f in files]
    if stamp == _templates_stamp:
        return
    for ident in list(SHARED_DESIGNS):  # Taking one back has to remove it, not only stop adding it.
        KINDS.pop(ident, None)
        CLASSES.pop(ident, None)
    SHARED_DESIGNS.clear()
    SHARED_PROBLEMS[:] = [p for p in SHARED_PROBLEMS if not p.startswith("templates/")]
    found, problems = designs.templates()
    SHARED_PROBLEMS.extend(problems)
    for design in found:
        if design.id in KINDS:
            SHARED_PROBLEMS.append(f"templates/{design.id}.yaml: the lab already has a capability called {design.id}")
            continue
        SHARED_DESIGNS.add(design.id)
        KINDS[design.id] = designs.kind_of(design, None)
        if design.runs_itself():
            CLASSES[design.id] = designs.runner(design)
    _templates_stamp = stamp


SHARED_DESIGNS = set()  # Ids in KINDS that came from templates/, so taking one back can remove it.
_templates_stamp = None
load_templates()


# --- What one experiment may use


def home(key):
    """Where an experiment keeps capabilities of its own."""
    return paths.EXPERIMENTS / folder_name(key) / "extensions" if (folder_name(key)) else None


def folder_name(key):
    from . import store

    try:
        return store.folder(key).name
    except (KeyError, OSError):
        return None


_MADE = {}  # experiment -> (what the file looked like, its designs, their fingerprint)


def made_here(key):
    """The designs this experiment wrote, with a fingerprint of them.

    The fingerprint is of the designs themselves, not of the file's timestamp: an experiment can
    be saved twice inside one second, and a stale capability is worse than a slow one.

    Reading and validating the whole experiment to work that out costs about as much as answering
    a small request, and this is asked once for every capability a page shows: nearly forty times
    to draw one screen, which was most of the time that screen took. So the file is looked at
    first, and the reading only happens when it has actually moved. A look is one stat call.
    """
    from . import store

    try:
        path = store.folder(key) / "experiment.yaml"
        stat = path.stat()
        seen = (stat.st_mtime_ns, stat.st_size)
    except (KeyError, OSError):
        _MADE.pop(key, None)
        return [], None
    if (held := _MADE.get(key)) and held[0] == seen:
        return held[1], held[2]
    try:
        e = store.load(key)
    except (KeyError, OSError, ValueError):
        _MADE.pop(key, None)
        return [], None
    mine = list(e.designs)
    if not mine:
        _MADE[key] = (seen, [], None)
        return [], None
    text = json.dumps([d.model_dump() for d in mine], sort_keys=True, default=str)
    found = (mine, hashlib.sha256(text.encode()).hexdigest())
    _MADE[key] = (seen, *found)
    return found


def owned(key):
    """Kinds this experiment keeps for itself: its designs, and the Python in its extensions folder.

    Both are read again when they change, so an engineer can edit one and see it in the app without
    restarting the lab. A broken design or file is reported, never silently ignored.
    """
    global _into, _owner
    if not key:
        return {}, {}, []
    place = home(key)
    mine, changed = made_here(key)
    files = sorted(f for f in place.glob("*.py") if not f.name.startswith("_")) if place and place.is_dir() else []
    if not files and not mine:
        OWNED.pop(key, None)
        return {}, {}, []
    stamp = [(f.name, f.stat().st_mtime_ns) for f in files] + [("designs", changed)]
    held = OWNED.get(key)
    if held and held["stamp"] == stamp:
        return held["kinds"], held["classes"], held["problems"]
    kinds, classes, problems = {}, {}, []
    for file in files:
        name = f"lab.extensions._own_{key.replace('-', '_').lower()}_{file.stem}"
        spec = importlib.util.spec_from_file_location(name, file)
        module = importlib.util.module_from_spec(spec)
        _into, _owner = (kinds, classes), key
        try:
            sys.modules[name] = module
            spec.loader.exec_module(module)
        except Exception as e:  # One bad file must not take the experiment down.
            problems.append(f"{file.name}: {type(e).__name__}: {e}")
            sys.modules.pop(name, None)
        finally:
            _into, _owner = None, None
    # Designs last: a design whose code has been written is already registered by that file, and the
    # file is what runs from then on. The rest are registered from the design itself.
    problems += designs.register(mine, kinds, classes, key)
    OWNED[key] = dict(kinds=kinds, classes=classes, problems=problems, stamp=stamp)
    return kinds, classes, problems


def specs(experiment=None):
    """Every kind this experiment may use: the shared ones handed to it, plus its own.


    An experiment starts with none of the shared set. Nothing from the lab reaches it until its
    owner puts it there, exactly as nothing an experiment makes reaches the lab. With no experiment
    at all, this is the shared set itself, which is what the reference pages show.
    """
    load_templates()  # A capability handed over, or taken back, takes effect without a restart.
    key, allowed = keyed(experiment)
    if experiment is None:
        return dict(KINDS)
    kinds = {k: v for k, v in KINDS.items() if k in allowed}
    return kinds | owned(key)[0]


def classes(experiment=None):
    return CLASSES | owned(keyed(experiment)[0])[1]


def spec_for(kind, experiment=None):
    """One kind, private first. Falls back to the shared set so a narrowed list never breaks a
    capability the experiment already holds."""
    key = keyed(experiment)[0]
    return owned(key)[0].get(kind) or KINDS.get(kind)


def keyed(experiment):
    """(experiment id, allowed kinds) from an id, an experiment or nothing."""
    if experiment is None:
        return None, ()
    if isinstance(experiment, str):
        from . import store

        try:
            experiment = store.load(experiment)
        except (KeyError, OSError, ValueError):
            return experiment, ()
    return experiment.id, tuple(getattr(experiment, "allowed", ()) or ())


def listing(experiment=None):
    """The kinds to offer, in the order they apply. Private ones are marked with their owner."""
    found = specs(experiment)
    return [dict(k, place=PLACES[k["where"]][0]) for k in sorted(found.values(), key=lambda k: k["order"])]


def missing(experiment, capability):
    """What this capability still needs, in words."""
    spec = spec_for(capability.kind, experiment)
    if not spec:
        return [f"Unknown kind of capability: {capability.kind}"]
    out = []
    held = {r.id: r for r in experiment.resources}
    for n in spec["needs"]:
        key = capability.uses.get(n["role"])
        if key and (key not in held or held[key].kind != n["kind"]):
            out.append(f"{resources.KINDS[n['kind']]['name']}: the chosen file is gone")
        elif n.get("either"):
            group = [x for x in spec["needs"] if x.get("either") == n["either"]]
            if n is group[0] and not any(capability.uses.get(x["role"]) for x in group):
                out.append(" or ".join(resources.KINDS[x["kind"]]["name"] for x in group) + f": {n['why']}")
        elif n["required"] and not key and n["kind"] != "questions":
            out.append(f"{resources.KINDS[n['kind']]['name']}: {n['why']}")
        elif n["required"] and n["kind"] == "questions" and not experiment.of("questions"):
            out.append(f"Question set: {n['why']}")
    for s in spec["settings"]:
        if s.get("required") and not capability.settings.get(s["name"]):
            out.append(s["label"])
    out += [f"{x.name}: the chosen file is gone" for x in capability.extras if x.type == "resource" and x.value and x.value not in held]
    return out


def validate(capability, experiment=None):
    """Check settings against the kind, so a pasted object cannot smuggle in anything else."""
    spec = spec_for(capability.kind, experiment)
    if not spec:
        raise ValueError(f"Unknown kind of capability: {capability.kind}")
    known = {s["name"]: s for s in spec["settings"]}
    if extra := set(capability.settings) - set(known):
        raise ValueError(f"{capability.name}: unknown setting {', '.join(sorted(extra))}")
    if extra := set(capability.uses) - {n["role"] for n in spec["needs"]}:
        raise ValueError(f"{capability.name}: unknown file role {', '.join(sorted(extra))}")
    for name, value in capability.settings.items():
        s = known[name]
        if value is None:
            continue
        if s["kind"] == "number" and not (
            isinstance(value, int | float) and s.get("min", value) <= value <= s.get("max", value)
        ):
            raise ValueError(f"{s['label']} must be from {s.get('min', 'any')} to {s.get('max', 'any')}")
        if s["kind"] == "choice" and value not in s["options"]:
            raise ValueError(f"{s['label']} must be one of {', '.join(s['options'])}")
        if s["kind"] == "flag" and not isinstance(value, bool):
            raise ValueError(f"{s['label']} must be on or off")
        if s["kind"] in ("text", "longtext") and not isinstance(value, str):
            raise ValueError(f"{s['label']} must be text")
