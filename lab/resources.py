"""Typed files an experiment can hold. One table drives checking, the UI, briefs and the docs.

python -m lab.resources docs     rewrite docs/DATA-FORMATS.md
python -m lab.resources check FILE [--kind KIND]
"""

import csv
import io
import json
import re
import zipfile
from collections import Counter
from pathlib import PurePosixPath

import networkx as nx

from . import rules

SPLITS = {
    "development": "Use while building. Look at it as often as you like.",
    "test": "The final exam. Opening it locks the plan. Never build against it.",
    "demo": "A few examples to see how things work. Never counts as proof.",
    "calibration": "Prompts that show typical use. Pruning and quantization watch them.",
}
LIMIT = 256 * 2**20  # One file.
BLOCKED = {".py", ".exe", ".dll", ".bat", ".cmd", ".ps1", ".sh", ".js", ".msi", ".scr", ".vbs",
           ".bin", ".pt", ".pth", ".pkl", ".pickle", ".ckpt"}  # fmt: skip


def column(name, type, text, required=False):
    return dict(name=name, type=type, text=text, required=required)


# Files with one row per question. The lab compares them with each other, so no test question is ever trained on.
ROWS = ("questions", "training", "preferences", "calibration", "examples")

KINDS = {
    "questions": dict(
        name="Question set", folder="data", extensions=[".jsonl", ".json", ".csv"], split=True,
        what="Questions with the right answers. Every score comes from one of these.",
        shape="One JSON object per line. CSV with the same column names also works.",
        fields=[
            column("prompt", "text", "The question, exactly as the model should see it.", True),
            column("answer", "text or JSON", "The right answer. Leave it out to grade by hand."),
            column("id", "text", "A short name that never changes. Made for you if missing."),
            column("accept", "list of text", "Other answers that are also right. In a table, separate them with | or ;"),
            column("context", "text", "Background shown with this question."),
            column("facts", "JSON object", "Known values the rules can check, such as {\"years\": 7}."),
            column("group", "text", "A topic or difficulty, so scores can be split by it."),
            column("family", "text", "Questions about the same story share a family. A family stays in one file."),
            column("pair", "text", "The same value on two questions that differ by one fact."),
            column("pair_expects", "change or stable", "Whether that one fact should change the answer."),
            column("source", "text", "Where the answer can be looked up, such as handbook.pdf, page 4. The model never sees it."),
            # Both of these are read by tasks.Question and were left off this list, so the check
            # reported them as not used and nobody adding a file could know they existed.
            column("history", "list of turns", "What was said before the question, as a list of {\"role\": \"user\" or \"assistant\", \"content\": \"…\"}. Use it when the answer depends on an earlier turn, such as a correction. The question itself goes in prompt, not here."),
            column("records", "JSON object", "The records this question is about, for programs to read. The model is never shown them by itself, and they never hold the right answer."),
        ],
        example=[
            dict(id="q-001", prompt="Can a two-year member mentor?", answer="no", facts=dict(years=2),
                 group="limits", pair="years-1", pair_expects="change"),
            dict(id="q-002", prompt="Can a seven-year member mentor?", answer="yes", facts=dict(years=7),
                 group="limits", pair="years-1", pair_expects="change"),
        ],
        rules=[
            "Every id is different.",
            "No question appears in more than one set, in any wording that only changes case or spacing.",
            "The answer uses the same form every time. Do not mix \"yes\" and \"Yes, they can\".",
            "Include hard and borderline questions, and some that should be refused or asked back.",
            "20 questions show a rough direction. 100 or more are needed to tell close models apart.",
            "A conversation belongs in history, one turn per entry. Joining the turns into one prompt with a line break asks the model something else: it never sees a correction arrive after an answer.",
        ],
    ),
    "training": dict(
        name="Training examples", folder="data", extensions=[".jsonl", ".json", ".csv"], split=False,
        what="Examples that teach the model. Needed for LoRA, QLoRA, DoRA, full tuning and distillation.",
        shape="One JSON object per line. CSV with the same column names also works.",
        fields=[
            column("prompt", "text", "What the model receives, with everything it will have in real use.", True),
            column("answer", "text or JSON", "Exactly what it should reply.", True),
            column("family", "text", "The story this example belongs to. Never shared with a question set."),
            column("source", "text", "Where the answer can be looked up. The model never sees it."),
        ],
        example=[
            dict(prompt="Can a two-year member mentor?", answer="no"),
            dict(prompt="Can a seven-year member mentor?", answer="yes"),
        ],
        rules=[
            "Never include a question from a test set, or one that only changes its names.",
            "Write the answer in the exact form you want back.",
            "A person checks the answers before training.",
        ],
    ),
    "preferences": dict(
        name="Better and worse answers", folder="data", extensions=[".jsonl", ".json", ".csv"], split=False,
        what="Two answers to the same question, one better than the other. Needed for learning from preferences.",
        shape="One JSON object per line. CSV with the same column names also works.",
        fields=[
            column("prompt", "text", "What the model receives.", True),
            column("chosen", "text or JSON", "The better answer.", True),
            column("rejected", "text or JSON", "The worse answer. A real mistake of your model teaches the most.", True),
            column("family", "text", "The story this row belongs to. Never shared with a question set."),
            column("source", "text", "Who decided which one is better, or where that can be looked up."),
        ],
        example=[
            dict(prompt="Can a two-year member mentor?", chosen="No. Mentors need five years.",
                 rejected="Yes, every member can mentor."),
            dict(prompt="Who approves a mentor?", chosen="The board.", rejected="Probably someone in the office."),
        ],
        rules=[
            "The two answers differ in what matters. If the better one is always longer, the model only learns to write more.",
            "Never include a question from a test set.",
            "A person decides which answer is better.",
            "Take the worse answers from the model you will train.",
        ],
    ),
    "calibration": dict(
        name="Calibration prompts", folder="data", extensions=[".jsonl", ".json", ".csv"], split=False,
        what="Typical prompts, without answers. Pruning and quantization watch which parts they use.",
        shape="One JSON object per line.",
        fields=[column("prompt", "text", "A realistic prompt.", True)],
        example=[dict(prompt="Can a two-year member mentor?"), dict(prompt="Who approves a new mentor?")],
        rules=["Use prompts like the real work, not general text.", "Keep them out of the test set.",
               "50 to 200 varied prompts are a sensible start."],
    ),
    "examples": dict(
        name="Worked examples", folder="data", extensions=[".jsonl", ".json", ".csv"], split=False,
        what="A few solved examples placed in the prompt to show the model the pattern.",
        shape="One JSON object per line.",
        fields=[column("prompt", "text", "An example question.", True),
                column("answer", "text or JSON", "Its ideal answer.", True)],
        example=[dict(prompt="Can a two-year member mentor?", answer="no")],
        rules=["Two to six are usually enough.", "Never reuse a development or test question."],
    ),
    "graph": dict(
        name="Knowledge graph", folder="knowledge", extensions=[".json", ".graphml", ".csv"], split=False,
        what="Things and the links between them, as facts the model can use.",
        shape="One JSON object with nodes and edges. GraphML also works, and so does a CSV of links "
              "with the columns source, relation, target.",
        fields=[
            column("nodes[].id", "text", "A unique name.", True),
            column("nodes[].label", "text", "What people call it.", True),
            column("nodes[].kind", "text", "Its type, such as Member or Policy.", True),
            column("nodes[].description", "text", "The fact stated in words. The label is used if missing."),
            column("edges[].source", "node id", "Where the link starts.", True),
            column("edges[].relation", "text", "What the link means, such as \"belongs to\".", True),
            column("edges[].target", "node id", "Where the link ends.", True),
        ],
        example=dict(
            nodes=[dict(id="maya", label="Maya", kind="Member", description="Maya Chen, member for 7 years"),
                   dict(id="board", label="Board", kind="Group", description="The governing board")],
            edges=[dict(source="maya", relation="participates in", target="board")],
        ),
        rules=["Every link joins two nodes that exist.", "Use one spelling for each relation.",
               "Links have a direction. Write them the way the sentence reads."],
    ),
    "graphs": dict(
        name="Graph for each question", folder="knowledge", extensions=[".json"], split=False,
        what="One small graph for every question, when each question has records of its own.",
        shape="One JSON object. Each name is the id of a question, and its value is a graph with nodes and edges.",
        fields=[
            column("<question id>.nodes", "list of things", "As in a knowledge graph.", True),
            column("<question id>.edges", "list of links", "As in a knowledge graph.", True),
        ],
        example={"case-1": dict(
            nodes=[dict(id="sarah", label="Sarah", kind="Member"), dict(id="growth", label="Growth group", kind="Group")],
            edges=[dict(source="sarah", relation="participates in", target="growth")])},
        rules=["Use the ids of your question set, letter for letter.",
               "Use this only when questions have records of their own. One shared graph is simpler."],
    ),
    "ontology": dict(
        name="Ontology", folder="knowledge", extensions=[".json", ".yaml", ".yml"], split=False,
        what="The kinds of things in a graph and which links may join them. Graphs are checked against it.",
        shape="One JSON object with kinds and relations.",
        fields=[
            column("kinds.<name>.meaning", "text", "What this kind of thing is."),
            column("kinds.<name>.fields", "list of text", "Values every thing of this kind must have."),
            column("relations.<name>", "two kinds", "Where the link starts and where it ends.", True),
        ],
        example=dict(
            kinds=dict(Member=dict(meaning="A person who belongs to the association", fields=["description"]),
                       Group=dict(meaning="A team inside the association")),
            relations={"participates in": ["Member", "Group"]}),
        rules=["Use the same names as the graph, letter for letter.",
               "Give two links different names when they mean different things."],
    ),
    "rules": dict(
        name="Decision rules", folder="knowledge", extensions=[".json", ".yaml", ".yml"], split=False,
        what="The policy as an ordered list. The first rule that applies decides.",
        shape="One JSON object. Each condition has a field, a test and a value.",
        fields=[
            column("rules[].id", "text", "A unique name.", True),
            column("rules[].when", "list of conditions", "All must hold. Empty means always.", True),
            column("rules[].when[].field", "text", "A value from the question's facts or the model's answer.", True),
            column("rules[].when[].is", "test", "One of: " + ", ".join(rules.WORDS) + ".", True),
            column("rules[].when[].value", "any", "What to compare with. Not needed for missing or present."),
            column("rules[].when[].value_from", "text", "Compare with another value instead, such as policy.{mode}.min_years."),
            column("rules[].when[].where", "list of conditions", "For has and has none: what must hold for one and the same item of a list."),
            column("rules[].when[].as", "text", "A name for the item that was found, so that cite can use it."),
            column("rules[].cite", "list of text", "The records this rule relied on, such as member.ref."),
            column("cite_as", "text", "The field of the answer that lists those records. Normally evidence."),
            column("joins", "list", "Puts a record of one list inside an item of another: list, field, to, on, as."),
            column("rules[].then", "JSON object", "The outcome, using the same field names as the answer.", True),
            column("rules[].text", "text", "The rule in plain words."),
            column("otherwise", "JSON object", "The outcome when no rule applies.", True),
        ],
        example=dict(
            rules=[dict(id="unknown", when=[{"field": "years", "is": "missing"}], then=dict(decision="ask"),
                        text="We do not know how long they have been a member"),
                   dict(id="too-new", when=[{"field": "years", "is": "<", "value": 5}],
                        then=dict(decision="no"), text="Fewer than five years")],
            otherwise=dict(decision="yes"),
        ),
        rules=["Order matters. Put exceptions first.",
               "Have questions on both sides of every limit, and exactly on it."],
    ),
    "vocabulary": dict(
        name="Vocabulary", folder="knowledge", extensions=[".json", ".yaml", ".yml"], split=False,
        what="What each field in a request means, so different wording leads to the same value.",
        shape="One JSON object.",
        fields=[
            column("fields.<name>.description", "text", "What the field means and how to fill it.", True),
            column("fields.<name>.values", "JSON object", "Each allowed value and its meaning."),
            column("fields.<name>.words", "JSON object", "For each value, the words people use for it. Code reads a request with them."),
            column("order", "list of text", "Which open field to ask about first."),
        ],
        example=dict(fields=dict(mode=dict(
            description="The kind of help requested. Use null when it is unclear.",
            values=dict(mentoring="Ongoing help over months", consultation="One conversation")))),
        rules=["Describe values by meaning, not only by keywords.", "Say what to do when it is unclear."],
    ),
    "schema": dict(
        name="Answer format", folder="knowledge", extensions=[".json"], split=False,
        what="A JSON Schema. The model can only write answers that fit it (GGUF models).",
        shape="A JSON Schema whose top level is an object.",
        fields=[column("type", "\"object\"", "Always object.", True),
                column("properties", "JSON object", "Each field of the answer.", True),
                column("required", "list of text", "Fields that must be present.")],
        example=dict(type="object", properties=dict(
            decision=dict(enum=["yes", "no", "ask"]), reason=dict(type="string")),
            required=["decision", "reason"], additionalProperties=False),
        rules=["List every allowed value with enum where you can.", "Set additionalProperties to false."],
    ),
    "checks": dict(
        name="Answer checks", folder="knowledge", extensions=[".json", ".yaml", ".yml"], split=False,
        what="Tests that code runs on every answer. They never change the answer.",
        shape="One JSON object with a list of checks.",
        fields=[
            column("checks[].name", "text", "What is checked, in words.", True),
            column("checks[].type", "check type",
                   "json, required, allowed, matches, contains, not_contains, max_words, in_graph, follows_rules, "
                   "schema, request, in_records, no_repeats or evidence.", True),
            column("checks[].field", "text", "The answer field to look at. The whole answer if missing."),
            column("checks[].value", "any", "Allowed values, the pattern, the text or the number."),
            column("checks[].fault", "text", "A short name for what is wrong when this check fails, such as evidence. The exam compares it."),
            column("checks[].under", "text", "Where the answer holds what the request asked for, when it is a group of fields."),
        ],
        example=dict(checks=[
            dict(name="Answer is JSON", type="json"),
            dict(name="Has a decision", type="required", value=["decision"]),
            dict(name="Decision is allowed", type="allowed", field="decision", value=["yes", "no", "ask"])]),
        rules=["Test the checks with good answers and deliberately broken ones."],
    ),
    "prompt": dict(
        name="Prompt", folder="prompts", extensions=[".txt", ".md"], split=False,
        what="Instructions or a saved prompt.", shape="Plain text or Markdown.", fields=[],
        example="Answer with yes, no or ask. Give one short reason.", rules=[],
    ),
    "table": dict(
        name="Data table", folder="data", extensions=[".csv"], split=False,
        what="Source records. A place to keep the facts your questions and graph came from.",
        shape="CSV with a header row, saved as UTF-8.", fields=[], example="id,name,years\nmaya,Maya Chen,7",
        rules=["One row per thing, one fact per column."],
    ),
    "document": dict(
        name="Document", folder="documents", split=False,
        extensions=[".md", ".txt", ".pdf", ".docx", ".pptx", ".xlsx", ".html", ".png", ".jpg", ".jpeg",
                    ".webp", ".json", ".yaml", ".yml", ".csv", ".sql", ".sqlite", ".zip"],
        what="Papers, briefs and notes. Text and Markdown can also be searched by a capability.",
        shape="Any document.", fields=[], example="", rules=[],
    ),
    "other": dict(
        name="Other data", folder="data", split=False,
        extensions=[".json", ".jsonl", ".yaml", ".yml", ".csv", ".txt", ".sql"],
        what="Data in a form of its own, read by code you wrote for one experiment. The lab keeps it and "
             "shows it, but does not check what is inside.",
        shape="Any text data.", fields=[], example="", rules=[],
    ),
}  # fmt: skip
STRUCTURED = ("rules", "vocabulary", "checks", "schema", "ontology", "graphs")  # Files that hold one object.
CHECKS = {"json", "required", "allowed", "matches", "contains", "not_contains", "max_words",
          "in_graph", "follows_rules", "schema", "request", "in_records", "no_repeats", "evidence"}  # fmt: skip


def text_of(data):
    try:
        return data.decode("utf-8-sig")
    except UnicodeDecodeError as e:
        raise ValueError("Not UTF-8 text. Save the file as UTF-8") from e


def structured(name, data):
    """Parse JSON or YAML into plain data."""
    text = text_of(data)
    if name.lower().endswith((".yaml", ".yml")):
        import yaml

        try:
            return yaml.safe_load(text)
        except yaml.YAMLError as e:
            raise ValueError(f"Not valid YAML: {str(e)[:200]}") from e
    try:
        return json.loads(text)
    except (ValueError, RecursionError) as e:
        raise ValueError(f"Not valid JSON: {e}") from e


def several(cell):
    """Several values in one cell of a table: a JSON list, or simply separated by | or ;"""
    try:
        found = json.loads(cell)
        if isinstance(found, list):
            return found
    except ValueError:
        pass
    return [x for x in re.split(r"\s*[|;]\s*", cell.strip()) if x]


def records(name, data):
    """Rows from JSONL, a JSON list or CSV. Returns [(line number, row)]."""
    text = text_of(data)
    if name.lower().endswith(".csv"):
        reader = csv.DictReader(io.StringIO(text))
        out = []
        for line, row in enumerate(reader, 2):
            if None in row:
                raise ValueError(f"Line {line}: more values than columns. Put quotes around text with commas")
            clean = {k.strip(): v for k, v in row.items() if k and v not in (None, "")}
            if "accept" in clean:
                clean["accept"] = several(clean["accept"])
            if "facts" in clean:
                try:
                    clean["facts"] = json.loads(clean["facts"])
                except ValueError as e:
                    raise ValueError(f"Line {line}: facts must be JSON, such as {{\"years\": 7}}") from e
            out.append((line, clean))
        return out
    if text.lstrip().startswith("["):
        rows = structured("x.json", data)
        return list(enumerate(rows, 1))
    out = []
    for line, raw in enumerate(text.splitlines(), 1):
        if raw.strip():
            try:
                out.append((line, json.loads(raw)))
            except (ValueError, RecursionError) as e:
                raise ValueError(f"Line {line} is not valid JSON: {e}") from e
    return out


def as_text(value):
    """Answers may be text or JSON. The model always reads and writes text."""
    if isinstance(value, str):
        return value
    return json.dumps(value, ensure_ascii=False, separators=(",", ":"))


def same(text):
    return re.sub(r"\s+", " ", text).strip().casefold()


def check_rows(kind, rows):
    spec = {f["name"]: f for f in KINDS[kind]["fields"]}
    errors, notes, ids, prompts, extra = [], [], set(), {}, Counter()
    pairs = {}
    for line, row in rows:
        where = f"Line {line}"
        if not isinstance(row, dict):
            errors.append(f"{where}: must be an object")
            continue
        extra.update(set(row) - set(spec))
        for name, f in spec.items():
            if f["required"] and row.get(name) in (None, ""):
                errors.append(f"{where}: {name} is missing")
        if not isinstance(row.get("prompt", ""), str):
            errors.append(f"{where}: prompt must be text")
            continue
        if key := row.get("id"):
            if not isinstance(key, str | int) or str(key) in ids:
                errors.append(f"{where}: id {key} is used twice")
            ids.add(str(key))
        prompt = same(row.get("prompt", "")) + "|" + same(str(row.get("context", ""))) + "|" + (
            json.dumps(row.get("facts"), sort_keys=True))  # fmt: skip
        if prompt in prompts:
            notes.append(f"{where}: same question as line {prompts[prompt]}")
        prompts.setdefault(prompt, line)
        if "facts" in row and not isinstance(row["facts"], dict):
            errors.append(f"{where}: facts must be an object")
        if "accept" in row and not isinstance(row["accept"], list):
            errors.append(f"{where}: accept must be a list")
        if "records" in row and not isinstance(row["records"], dict):
            errors.append(f"{where}: records must be an object")
        # A conversation is read turn by turn at run time. A turn of the wrong shape would be
        # passed to the model as nothing at all, so it is refused here instead.
        if "history" in row:
            said = row["history"]
            if not isinstance(said, list):
                errors.append(f"{where}: history must be a list of turns")
            else:
                for n, turn in enumerate(said, 1):
                    if not isinstance(turn, dict) or not isinstance(turn.get("content"), str):
                        errors.append(f"{where}: turn {n} of history needs a content of text")
                    elif turn.get("role") not in ("user", "assistant"):
                        errors.append(f"{where}: turn {n} of history must have role user or assistant")
                if said and not any(t.get("role") == "user" for t in said if isinstance(t, dict)):
                    notes.append(f"{where}: history has no turn from the person, so nothing was asked before this")
        if row.get("pair_expects") not in (None, "change", "stable"):
            errors.append(f"{where}: pair_expects must be change or stable")
        if kind == "preferences" and row.get("chosen") and row.get("chosen") == row.get("rejected"):
            errors.append(f"{where}: both answers are the same")
        if kind == "questions" and row.get("pair"):
            pairs.setdefault(str(row["pair"]), []).append(row)
    if not rows:
        errors.append("The file has no rows")
    for name, group in pairs.items():
        if len(group) != 2 or len({r.get("pair_expects") for r in group}) != 1:
            errors.append(f"Pair {name}: needs exactly two questions with the same pair_expects")
        elif group[0].get("pair_expects") and all("answer" in r for r in group):
            differs = same(as_text(group[0]["answer"])) != same(as_text(group[1]["answer"]))
            if differs != (group[0]["pair_expects"] == "change"):
                errors.append(f"Pair {name}: the answers do not match pair_expects")
    if extra:
        notes.append("Not used: " + ", ".join(sorted(map(str, extra))))
    if kind == "questions" and rows:
        blank = sum(isinstance(r, dict) and r.get("answer") in (None, "") for _, r in rows)
        if blank:
            notes.append(f"{blank} without an answer. You will grade those by hand")
        if len(rows) < 20:
            notes.append(f"{len(rows)} questions can only show a rough direction")
    return errors, notes


def graph_data(name, data):
    """Nodes and edges from JSON, GraphML or a CSV of links."""
    lower = name.lower()
    if lower.endswith(".csv"):
        rows = [r for _, r in records(name, data)]
        if not rows or not {"source", "relation", "target"} <= set(rows[0]):
            raise ValueError("A CSV graph needs the columns source, relation, target")
        nodes = {}
        for r in rows:
            for end in ("source", "target"):
                key = r.get(end)
                if key:
                    nodes.setdefault(key, dict(id=key, label=key, kind=r.get(end + "_kind", "Thing")))
        edges = [{k: r.get(k) for k in ("source", "relation", "target")} for r in rows]
        return dict(nodes=list(nodes.values()), edges=edges)
    if lower.endswith(".graphml"):
        if b"<!DOCTYPE" in data or b"<!ENTITY" in data:
            raise ValueError("GraphML with a document type is not accepted")
        try:
            g = nx.parse_graphml(text_of(data))
        except Exception as e:
            raise ValueError(f"Not valid GraphML: {str(e)[:200]}") from e
        # Everything else the node carries is kept. A GraphML file written from real records holds a
        # field per column, and an ontology that names those fields can only be checked if they
        # survive being read. Dropping them made a complete graph look like it was missing half of
        # itself. The four the lab needs are set from their usual names and win over a repeat.
        nodes = [dict(d, id=str(k), label=str(d.get("label") or d.get("name") or k),
                      kind=str(d.get("kind") or d.get("type") or "Thing"),
                      description=str(d.get("description") or ""))
                 for k, d in g.nodes(data=True)]  # fmt: skip
        edges = [dict(d, source=str(a), target=str(b),
                      relation=str(d.get("relation") or d.get("label") or "linked to"))
                 for a, b, d in g.edges(data=True)]  # fmt: skip
        return dict(nodes=nodes, edges=edges)
    found = structured(name, data)
    if not isinstance(found, dict) or not isinstance(found.get("nodes"), list):
        raise ValueError('Needs an object with "nodes" and "edges" lists')
    return dict(nodes=found["nodes"], edges=found.get("edges") or [])


def check_graph(data):
    errors, notes, ids = [], [], set()
    for i, n in enumerate(data["nodes"], 1):
        if not isinstance(n, dict) or not n.get("id"):
            errors.append(f"Node {i}: id is missing")
            continue
        if n["id"] in ids:
            errors.append(f"Node {n['id']} appears twice")
        ids.add(n["id"])
        errors += [f"Node {n['id']}: {k} is missing" for k in ("label", "kind") if not n.get(k)]
    linked = set()
    for i, e in enumerate(data["edges"], 1):
        if not isinstance(e, dict) or not all(e.get(k) for k in ("source", "relation", "target")):
            errors.append(f"Link {i}: needs source, relation and target")
            continue
        for end in ("source", "target"):
            if e[end] not in ids:
                errors.append(f"Link {i}: {e[end]} is not a node")
            linked.add(e[end])
    if not ids:
        errors.append("The graph has no nodes")
    if loose := ids - linked:
        notes.append(f"{len(loose)} nodes have no links: {', '.join(sorted(map(str, loose))[:5])}")
    return errors, notes


def check_checks(data):
    if not isinstance(data, dict) or not isinstance(data.get("checks"), list) or not data["checks"]:
        return ['Needs an object with a non-empty "checks" list']
    out = []
    for i, c in enumerate(data["checks"], 1):
        if not isinstance(c, dict) or not c.get("name"):
            out.append(f"Check {i}: needs a name")
            continue
        if c.get("type") not in CHECKS:
            out.append(f"Check {i}: type must be one of {', '.join(sorted(CHECKS))}")
        elif c["type"] in ("allowed", "required") and not isinstance(c.get("value"), list):
            out.append(f"Check {i}: value must be a list")
        elif c["type"] in ("contains", "not_contains") and not isinstance(c.get("value"), str):
            out.append(f"Check {i}: value must be text")
        elif c["type"] == "max_words" and not isinstance(c.get("value"), int):
            out.append(f"Check {i}: value must be a number")
        elif c["type"] in ("in_graph", "allowed", "in_records", "no_repeats", "evidence") and not c.get("field"):
            out.append(f"Check {i}: needs a field")
        elif c["type"] == "matches":
            try:
                re.compile(c.get("value") or 0)
            except (re.error, TypeError):
                out.append(f"Check {i}: value is not a valid pattern")
    return out


def misfit(schema, value, root=None, at="the answer"):
    """The first place where a value does not fit a JSON Schema, in words, or nothing.

    It knows the parts of JSON Schema that an answer format uses: types, allowed values, fields,
    lists, alternatives and references inside the file.
    """
    root = schema if root is None else root
    if ref := schema.get("$ref"):
        found = root
        for part in ref.removeprefix("#/").split("/"):
            found = found.get(part, {}) if isinstance(found, dict) else {}
        return misfit(found, value, root, at)
    if options := schema.get("anyOf") or schema.get("oneOf"):
        faults = [misfit(o, value, root, at) for o in options]
        return None if None in faults else faults[0]
    types = {"object": dict, "array": list, "string": str, "boolean": bool, "null": type(None)}
    want = schema.get("type")
    want = [want] if isinstance(want, str) else want or []
    number = isinstance(value, int | float) and not isinstance(value, bool)
    fits = {t: number and (t == "number" or float(value).is_integer()) if t in ("number", "integer")
            else isinstance(value, types.get(t, object)) for t in want}  # fmt: skip
    if want and not any(fits.values()):
        return f"{at} must be {' or '.join(want)}"
    if "enum" in schema and value not in schema["enum"]:
        return f"{at} is {value!r}, which is not one of the allowed values"
    if "const" in schema and value != schema["const"]:
        return f"{at} must be {schema['const']!r}"
    if isinstance(value, dict):
        known = schema.get("properties") or {}
        if gone := [k for k in schema.get("required") or [] if k not in value]:
            return f"{at} has no {', '.join(gone)}"
        if schema.get("additionalProperties") is False and (extra := sorted(set(value) - set(known))):
            return f"{at} has a field that does not belong there: {', '.join(extra)}"
        return next((f for k, v in value.items() if k in known and (f := misfit(known[k], v, root, k))), None)
    if isinstance(value, list):
        if len(value) > schema.get("maxItems", len(value)) or len(value) < schema.get("minItems", 0):
            return f"{at} has {len(value)} entries, which is not an allowed number"
        return next((f for v in value if (f := misfit(schema.get("items") or {}, v, root, f"an entry of {at}"))), None)
    if isinstance(value, str):
        if len(value) > schema.get("maxLength", len(value)) or len(value) < schema.get("minLength", 0):
            return f"{at} does not have an allowed length"
        if schema.get("pattern") and not re.search(schema["pattern"], value):
            return f"{at} does not have the right form"
    return None


def check_graphs(data):
    """A file with one graph per question: the faults of every graph, each with the question it is in."""
    if not isinstance(data, dict) or not data:
        return ["Needs an object with a graph for each question id"], []
    errors, loose = [], 0
    for name, g in data.items():
        if not isinstance(g, dict) or not isinstance(g.get("nodes"), list) or not isinstance(g.get("edges", []), list):
            errors.append(f'{name}: needs "nodes" and "edges" lists')
            continue
        wrong, notes = check_graph(dict(nodes=g["nodes"], edges=g.get("edges") or []))
        errors += [f"{name}: {w}" for w in wrong]
        loose += bool(notes)
    return errors, [f"{loose} graphs have things without a link"] if loose else []


def check_schema(data):
    if not isinstance(data, dict) or data.get("type") != "object" or not isinstance(
        data.get("properties"), dict
    ):
        return ['Needs "type": "object" and "properties"']
    unknown = set(data.get("required", [])) - set(data["properties"])
    return [f"Required fields without a definition: {', '.join(sorted(unknown))}"] if unknown else []


def check_vocabulary(data):
    fields = data.get("fields") if isinstance(data, dict) else None
    if not isinstance(fields, dict) or not fields:
        return ['Needs an object with "fields"']
    out = [f"{k}: needs a description" for k, v in fields.items()
           if not isinstance(v, dict) or not v.get("description")]  # fmt: skip
    for k, v in fields.items():
        words = (v.get("words") or {}) if isinstance(v, dict) else {}
        if not isinstance(words, dict) or not all(isinstance(w, list) and all(isinstance(x, str) and x for x in w) for w in words.values()):
            out.append(f"{k}: words must name a list of words for each value")
        elif unknown := set(words) - set(v.get("values") or {}):
            out.append(f"{k}: words for a value that does not exist: {', '.join(sorted(unknown))}")
    if unknown := set(data.get("order") or []) - set(fields):
        out.append(f"order names a field that does not exist: {', '.join(sorted(unknown))}")
    return out


def ontology_parts(data):
    """Kinds with their details, and relations as [from, to]. A plain list of kinds also works."""
    kinds = data.get("kinds", data.get("entities")) or {}
    if isinstance(kinds, list):
        kinds = {str(k): {} for k in kinds}
    return kinds, data.get("relations") or {}


def check_ontology(data):
    if not isinstance(data, dict) or not isinstance(data.get("relations"), dict) or not data["relations"]:
        return ['Needs an object with "kinds" and "relations"']
    kinds, relations = ontology_parts(data)
    if not isinstance(kinds, dict) or not kinds:
        return ['Needs "kinds"']
    out = [f"{k}: must be an object" for k, v in kinds.items() if not isinstance(v, dict)]
    for name, ends in relations.items():
        if not isinstance(ends, list) or len(ends) != 2:
            out.append(f"{name}: needs exactly two kinds")
        else:
            out += [f"{name}: {k} is not one of the kinds" for k in ends if k not in kinds]
    return out


def inspect(kind, name, data):
    """Check one file. Returns what the UI shows and what `clean` would save."""
    spec = KINDS.get(kind)
    if not spec:
        raise ValueError(f"Unknown type: {kind}")
    report = dict(kind=kind, name=name, bytes=len(data), count=None, errors=[], notes=[], preview="")
    suffix = PurePosixPath(name).suffix.lower()
    if suffix not in spec["extensions"]:
        report["errors"].append(f"{spec['name']} files end in {', '.join(spec['extensions'])}")
        return report
    if len(data) > LIMIT:
        report["errors"].append(f"Larger than {LIMIT // 2**20} MB")
        return report
    try:
        if kind in ROWS:
            rows = records(name, data)
            report["count"] = len(rows)
            report["errors"], report["notes"] = check_rows(kind, rows)
            report["preview"] = "\n".join(json.dumps(r, ensure_ascii=False)[:400] for _, r in rows[:3])
        elif kind == "graph":
            graph = graph_data(name, data)
            report["errors"], report["notes"] = check_graph(graph)
            report["count"] = len(graph["nodes"])
            report["preview"] = "\n".join(
                f"{e.get('source')} → {e.get('relation')} → {e.get('target')}"
                for e in graph["edges"][:5] if isinstance(e, dict)
            )  # fmt: skip
        elif kind == "graphs":
            found = structured(name, data)
            report["errors"], report["notes"] = check_graphs(found)
            report["count"] = len(found) if isinstance(found, dict) else None
            report["preview"] = json.dumps(found, ensure_ascii=False)[:900]
        elif kind == "rules":
            found = structured(name, data)
            report["errors"] = rules.problems(found)
            if not report["errors"]:
                report["count"], report["preview"] = len(found["rules"]), rules.describe(found)[:900]
        elif kind in ("vocabulary", "schema", "checks", "ontology"):
            found = structured(name, data)
            test = dict(vocabulary=check_vocabulary, schema=check_schema, checks=check_checks,
                        ontology=check_ontology)[kind]  # fmt: skip
            report["errors"] = test(found)
            report["preview"] = json.dumps(found, ensure_ascii=False, indent=1)[:900]
            if not report["errors"]:
                report["count"] = len(found.get("fields") or found.get("properties") or found.get("checks")
                                      or found.get("relations"))
        elif suffix in (".txt", ".md", ".csv", ".json", ".yaml", ".yml", ".html", ".sql"):
            report["preview"] = text_of(data)[:900]
            if kind == "table":
                report["count"] = max(0, len(text_of(data).splitlines()) - 1)
        if kind not in ("document", "other") and not data.strip():
            report["errors"].append("The file is empty")
    except ValueError as e:
        report["errors"].append(str(e))
    report["errors"] = report["errors"][:30]
    return report


def clean(kind, name, data):
    """The bytes to store, in one standard form per kind. Documents are kept exactly as they are."""
    stem = PurePosixPath(name).stem
    if kind in ROWS:
        rows = []
        for n, (_, row) in enumerate(records(name, data), 1):
            row = dict(row)
            if kind == "questions":
                row = {"id": str(row.pop("id", None) or f"{stem[:40]}-{n:04d}"), **row}
            rows.append(json.dumps(row, ensure_ascii=False))
        return stem + ".jsonl", ("\n".join(rows) + "\n").encode()
    if kind == "graph":
        return stem + ".json", (json.dumps(graph_data(name, data), ensure_ascii=False, indent=1) + "\n").encode()
    if kind in STRUCTURED:
        return stem + ".json", (json.dumps(structured(name, data), ensure_ascii=False, indent=1) + "\n").encode()
    return PurePosixPath(name).name, data


def detect(name, data):
    """The most likely type, from the contents first and the name second."""
    path = PurePosixPath(name)
    suffix, words = path.suffix.lower(), str(path).lower()
    try:
        if suffix in (".jsonl", ".csv") or (suffix == ".json" and data.lstrip()[:1] == b"["):
            rows = [r for _, r in records(name, data)[:50]]
            keys = set().union(*(r.keys() for r in rows if isinstance(r, dict))) if rows else set()
            if {"source", "relation", "target"} <= keys:
                return "graph"
            if {"prompt", "chosen", "rejected"} <= keys:
                return "preferences"
            if "prompt" in keys:
                if "calib" in words:
                    return "calibration"
                if "train" in words:
                    return "training"
                if "example" in words or "shot" in words:
                    return "examples"
                return "questions" if "id" in keys or "answer" in keys else "calibration"
            return "table" if suffix == ".csv" else "other"
        if suffix == ".graphml":
            return "graph"
        if suffix in (".json", ".yaml", ".yml"):
            found = structured(name, data)
            if isinstance(found, dict):
                for key, kind in (("nodes", "graph"), ("relations", "ontology"), ("rules", "rules"), ("checks", "checks"),
                                  ("fields", "vocabulary"), ("properties", "schema")):  # fmt: skip
                    if key in found:
                        return kind
        if suffix in (".txt", ".md") and "prompt" in words:
            return "prompt"
    except ValueError:
        if suffix == ".csv" and "prompt" in data[:2000].decode("utf8", "replace").splitlines()[0].lower().split(","):
            return "questions"  # Its contents have a mistake, and only the right check can name it.
    return "other" if suffix in (".json", ".jsonl", ".yaml", ".yml", ".sql") else "document"


def guess_split(name):
    words = name.lower()
    for split in ("demo", "calibration", "development", "test"):
        if split[:5] in words:
            return split
    return "development"


def unpack(name, data):
    """Files in an upload. A zip is read in memory, so nothing inside it can choose where it lands."""
    if not name.lower().endswith(".zip"):
        return [(PurePosixPath(name.replace("\\", "/")).name, data)], {}
    try:
        archive = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as e:
        raise ValueError("Not a valid zip file") from e
    entries = [e for e in archive.infolist() if not e.is_dir()]
    if len(entries) > 500 or sum(e.file_size for e in entries) > 2 * LIMIT:
        raise ValueError("The zip is too large. Use at most 500 files and 512 MB")
    files, manifest = [], {}
    for entry in entries:
        path = entry.filename.replace("\\", "/")
        if entry.flag_bits & 1:
            raise ValueError("The zip is protected with a password")
        if path.startswith("__MACOSX/") or PurePosixPath(path).name.startswith("."):
            continue
        body = archive.read(entry)
        if PurePosixPath(path).name == "package.json":
            found = structured("package.json", body)
            if isinstance(found, dict) and isinstance(found.get("files"), list):
                manifest = found
                continue
        files.append((path, body))
    return files, manifest


def refuse(name):
    suffix = PurePosixPath(name).suffix.lower()
    if suffix in BLOCKED:
        return f"{suffix} files are not accepted. Data packages never contain programs or raw weights"


def layout(graph):
    """Add coordinates for drawing when the file has none."""
    nodes = graph["nodes"]
    if nodes and all("x" in n and "y" in n for n in nodes):
        return graph
    g = nx.DiGraph()
    g.add_nodes_from(n["id"] for n in nodes)
    g.add_edges_from((e["source"], e["target"]) for e in graph["edges"])
    place = nx.spring_layout(g, seed=7, k=2.2 / max(1, len(nodes) ** 0.5), iterations=80)
    span = max(1.0, (len(nodes) / 14) ** 0.5)
    return dict(graph, nodes=[
        {**n, "x": round(245 * span + 190 * span * float(place[n["id"]][0])),
         "y": round(110 * span + 85 * span * float(place[n["id"]][1]))} for n in nodes
    ])  # fmt: skip


def example_text(kind):
    example = KINDS[kind]["example"]
    if isinstance(example, str):
        return example
    if isinstance(example, list):
        return "\n".join(json.dumps(r, ensure_ascii=False) for r in example)
    return json.dumps(example, ensure_ascii=False, indent=2)


def describe(kind, level="##"):
    """One type explained in Markdown, for the docs, the UI and other assistants."""
    k = KINDS[kind]
    lines = [f"{level} {k['name']} (`{kind}`)", "", k["what"], "",
             f"**File:** {', '.join(k['extensions'])}. {k['shape']}", ""]  # fmt: skip
    if k["fields"]:
        lines += ["| Field | Type | Needed | Meaning |", "|---|---|---|---|"]
        lines += [f"| `{f['name']}` | {f['type']} | {'Yes' if f['required'] else 'No'} | "
                  f"{f['text'].replace('|', '/')} |" for f in k["fields"]] + [""]  # fmt: skip
    if example_text(kind):
        tag = "json" if not isinstance(k["example"], str) else "text"
        lines += ["Example:", "", f"```{tag}", example_text(kind), "```", ""]
    if k["rules"]:
        lines += ["Rules:", "", *(f"- {r}" for r in k["rules"]), ""]
    return "\n".join(lines)


def package_help():
    return "\n".join([
        "## Sending several files at once", "",
        "Put the files in one `.zip`. Add a `package.json` beside them so nothing has to be guessed:", "",
        "```json",
        json.dumps(dict(files=[
            dict(path="development.jsonl", kind="questions", split="development", name="Development questions"),
            dict(path="graph.json", kind="graph", name="Association graph"),
        ]), indent=2),
        "```", "",
        "`split` is only for question sets: " + ", ".join(f"`{s}`" for s in SPLITS) + ".",
        "Without `package.json`, the lab guesses each type from its contents and asks you to confirm.",
        "Programs and weight files are refused.", "",
    ])  # fmt: skip


def document():
    head = [
        "# Data formats", "",
        "Every file you can add to an experiment, and exactly what must be in it. This page is made "
        "from `lab/resources.py`. After changing that file, run `python -m lab.resources docs`.", "",
        "## Question sets have a purpose", "",
        *(f"- **{s}:** {t}" for s, t in SPLITS.items()), "",
    ]  # fmt: skip
    return "\n".join([*head, *(describe(k) for k in KINDS), package_help()]).rstrip() + "\n"


if __name__ == "__main__":
    import argparse
    from pathlib import Path

    from .paths import ROOT

    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="action", required=True)
    sub.add_parser("docs")
    c = sub.add_parser("check")
    c.add_argument("file", type=Path)
    c.add_argument("--kind", choices=list(KINDS))
    args = p.parse_args()
    if args.action == "docs":
        (ROOT / "docs" / "DATA-FORMATS.md").write_text(document(), "utf8", newline="\n")
    else:
        bad = False
        found, plan = unpack(args.file.name, args.file.read_bytes())
        stated = {f.get("path"): f for f in plan.get("files", [])}
        for name, body in found:
            kind = args.kind or stated.get(name, {}).get("kind") or detect(name, body)
            result = inspect(kind, name, body)
            bad |= bool(result["errors"])
            print(f"{name}: {KINDS[kind]['name']}, {result['count'] or 0} items")
            print(*(f"  ERROR {e}" for e in result["errors"]), *(f"  note  {n}" for n in result["notes"]),
                  sep="\n")  # fmt: skip
        raise SystemExit(bad)
