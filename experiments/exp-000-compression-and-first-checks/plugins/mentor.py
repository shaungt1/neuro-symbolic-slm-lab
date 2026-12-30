"""Mentor eligibility: the fictional association from docs/Gemma-4-Mentor-Lab-Build-Spec.md.

This plug-in belongs to this experiment alone. The lab loads it because experiment.yaml names it,
and nothing outside this folder can see it. Two separate implementations decide a case: `reference`
joins the CSV tables and derives answer keys, and `Case.verify` walks the graph and checks a
model's answer. Neither one reads the other.

What is generic here lives in the lab, not in this file: the column layout comes from
lab/graph.py, the task interface from lab/tasks.py, and the shared capabilities from
lab/capabilities.py. What is left is this use case's own schema and its eligibility rules.
"""

import copy
import csv
import hashlib
import json
import re
from collections import defaultdict
from typing import Literal

import networkx as nx
from pydantic import BaseModel, ConfigDict, Field, ValidationError

from lab import graph as layout
from lab import store
from lab.techniques import REGISTRY, select

ID = r"^[a-z0-9][a-z0-9_-]{0,63}$"
SPLITS = ("demo", "development", "test", "train", "calibration")
COLUMNS = dict(Member=0, Event=1, Company=2, Market=3, Industry=3)  # Where each kind of node is drawn.


class Record(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Criteria(Record):
    mode: Literal["mentoring", "consultation"] | None
    industry: Literal["software", "manufacturing"] | None
    market: Literal["DE", "FR"] | None


class Prediction(Record):
    criteria: Criteria
    decision: Literal["eligible", "ineligible", "clarify", "insufficient"]
    reason: Literal[
        "match", "role", "years", "unavailable", "experience", "request",
        "availability_unknown", "history_unknown",
    ]  # fmt: skip
    ask_for: Literal["mode", "industry", "market"] | None
    evidence: list[str] = Field(max_length=64)


class CaseInput(Record):
    id: str = Field(pattern=ID)
    org: str = Field(pattern=ID)
    member: str = Field(pattern=ID)
    turns: list[str] = Field(min_length=1, max_length=8)
    snapshot_id: str = Field(default="base", pattern=ID)


class Key(Record):
    id: str
    expected: Prediction
    acceptable_evidence_sets: list[list[str]]
    reviewer: str | None = None
    review_status: Literal["draft", "approved"] = "draft"
    source_hash: str
    family: str | None = None
    pair_id: str | None = None
    pair_expects: Literal["change", "stable"] | None = None


class Tables:
    """Validated source records for one snapshot. The CSV files are the authority."""

    def __init__(self, home, snapshot="base"):
        if not re.fullmatch(ID, snapshot):
            raise ValueError("Invalid snapshot name")
        self.home, data = home, home / "data"
        root = data if snapshot == "base" else data / "snapshots" / snapshot
        if not (root / "facts").is_dir():
            raise ValueError(f"Missing snapshot: {snapshot}")
        self.vocabulary = json.loads((data / "rules/vocabulary.json").read_bytes())
        self.policies = json.loads((root / "rules/policies.json").read_bytes())
        files = [root / "facts" / f"{n}.csv" for n in ("members", "companies", "expansions")]
        digest = hashlib.sha256()
        for file in [*files, root / "rules/policies.json"]:
            digest.update(file.read_bytes().replace(b"\r\n", b"\n"))
        self.hash = digest.hexdigest()
        self.members = self.table(
            files[0], "member", "org,member,name,role,available,years,history_complete"
        )
        self.companies = self.table(files[1], "company", "org,company,name,industry")
        self.events = self.table(files[2], "event", "org,event,leader,company,market")
        self.check()

    @staticmethod
    def table(file, key, columns):
        with file.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames != columns.split(","):
                raise ValueError(f"{file.name}: expected columns {columns}")
            rows = {}
            for line, row in enumerate(reader, 2):
                where = f"{file.name}:{line}"
                if None in row or any(not v for v in row.values()):
                    raise ValueError(f"{where}: empty or extra value")
                if not re.fullmatch(ID, row["org"]) or not re.fullmatch(ID, row[key]):
                    raise ValueError(f"{where}: invalid identifier")
                if (row["org"], row[key]) in rows:
                    raise ValueError(f"{where}: duplicate {key} {row[key]}")
                rows[row["org"], row[key]] = row
        return rows

    def check(self):
        words = self.vocabulary
        for (org, name), m in self.members.items():
            if org not in self.policies or org not in words["organizations"]:
                raise ValueError(f"{org}: missing policy or organization name")
            if m["role"] not in words["role"] or not m["years"].isdigit():
                raise ValueError(f"{org}/{name}: invalid role or years")
            if m["available"] not in ("true", "false", "unknown"):
                raise ValueError(f"{org}/{name}: available must be true, false or unknown")
            if m["history_complete"] not in ("true", "false"):
                raise ValueError(f"{org}/{name}: history_complete must be true or false")
        for (org, name), c in self.companies.items():
            if c["industry"] not in words["industry"]:
                raise ValueError(f"{org}/{name}: unknown industry")
        for (org, name), e in self.events.items():
            if (org, e["leader"]) not in self.members:
                raise ValueError(f"{org}/{name}: unknown leader {e['leader']}")
            if (org, e["company"]) not in self.companies:
                raise ValueError(f"{org}/{name}: unknown company {e['company']}")
            if e["market"] not in words["market"]:
                raise ValueError(f"{org}/{name}: unknown market")
        for org, policy in self.policies.items():
            for mode in words["mode"]:
                rule = policy[mode]
                if not set(rule["roles"]) <= set(words["role"]) or rule["min_years"] < 0:
                    raise ValueError(f"{org}: invalid {mode} rule")

    def graph(self, org):
        g = nx.DiGraph()
        for (o, k), m in sorted(self.members.items()):
            if o == org:
                g.add_node(f"{org}/member/{k}", kind="Member", label=m["name"], **{
                    f: m[f] for f in ("role", "available", "years", "history_complete")
                })  # fmt: skip
        for (o, k), c in sorted(self.companies.items()):
            if o == org:
                g.add_node(f"{org}/company/{k}", kind="Company", label=c["name"])
                g.add_node(f"{org}/industry/{c['industry']}", kind="Industry",
                           label=self.vocabulary["industry"][c["industry"]])  # fmt: skip
                g.add_edge(f"{org}/company/{k}", f"{org}/industry/{c['industry']}",
                           relation="IN_INDUSTRY")  # fmt: skip
        for (o, k), e in sorted(self.events.items()):
            if o == org:
                node = f"{org}/event/{k}"
                g.add_node(node, kind="Event", label=k)
                g.add_node(f"{org}/market/{e['market']}", kind="Market",
                           label=self.vocabulary["market"][e["market"]])  # fmt: skip
                g.add_edge(f"{org}/member/{e['leader']}", node, relation="LED")
                g.add_edge(node, f"{org}/company/{e['company']}", relation="FOR_COMPANY")
                g.add_edge(node, f"{org}/market/{e['market']}", relation="IN_MARKET")
        return g


def reference(tables, org, member, criteria):
    """Derive the answer from the source tables. Returns (prediction, evidence sets)."""
    fields = Criteria.model_validate(criteria)

    def answer(decision, reason, sets, ask=None):
        sets = [sorted(s) for s in sets]
        return Prediction(
            criteria=fields, decision=decision, reason=reason, ask_for=ask, evidence=sets[0]
        ), sets

    for name in ("mode", "industry", "market"):
        if getattr(fields, name) is None:
            return answer("clarify", "request", [[]], name)
    person, policy = tables.members[org, member], tables.policies[org]
    base = [f"{org}/member/{member}", f"{org}/policy/{policy['version']}"]
    rule = policy[fields.mode]
    if person["role"] not in rule["roles"]:
        return answer("ineligible", "role", [base])
    if int(person["years"]) < rule["min_years"]:
        return answer("ineligible", "years", [base])
    if policy["requires_available"] and person["available"] == "false":
        return answer("ineligible", "unavailable", [base])
    led = [(k[1], e) for k, e in tables.events.items() if k[0] == org and e["leader"] == member]
    records = {f"{org}/event/{k}" for k, _ in led} | {
        f"{org}/company/{e['company']}" for _, e in led
    }
    paths = [
        [*base, f"{org}/event/{k}", f"{org}/company/{e['company']}"]
        for k, e in led
        if e["market"] == fields.market
        and tables.companies[org, e["company"]]["industry"] == fields.industry
    ]
    if not paths and person["history_complete"] == "true":
        return answer("ineligible", "experience", [[*base, *records]])
    if policy["requires_available"] and person["available"] == "unknown":
        return answer("insufficient", "availability_unknown", [base])
    if not paths:
        return answer("insufficient", "history_unknown", [[*base, *records]])
    return answer("eligible", "match", paths)


KEYWORDS = dict(
    mode={
        "mentoring": r"\bmentor(ing|ship)?\b|ongoing|over the next|long[- ]term",
        "consultation": r"\bconsult(ation)?\b|\bonce\b|one[- ]time|(one|single) (call|conversation)",
    },
    industry={"software": r"\bsoftware\b", "manufacturing": r"\bmanufactur\w*"},
    market={"DE": r"\bGerman(y)?\b", "FR": r"\bFrance\b|\bFrench\b"},
)


def keyword_criteria(turns):
    """The ordinary-software control: fixed phrases, latest turn wins, conflicts stay open."""
    found = dict(mode=None, industry=None, market=None)
    for turn in turns:
        for name, words in KEYWORDS.items():
            hits = [k for k, pattern in words.items() if re.search(pattern, turn, re.I)]
            if hits:
                found[name] = hits[0] if len(hits) == 1 else None
    return found


def parse(text):
    """Return (prediction, error). Only a bare JSON object passes the format rule.

    An answer that is right apart from a surrounding code fence is still read, so the report can
    separate a formatting habit from a reasoning mistake. It keeps its format error either way.
    """
    fence = re.fullmatch(r"\s*```(?:json)?\s*\n(.*?)\n?\s*```\s*", text, re.S)
    if fence:
        prediction, error = parse(fence[1])
        return prediction, error or "format: wrapped in a code fence"

    def unique(pairs):
        if len({k for k, _ in pairs}) != len(pairs):
            raise ValueError("Duplicate key")
        return dict(pairs)

    try:
        data = json.loads(text.strip(), object_pairs_hook=unique)
        return Prediction.model_validate(data), None
    except ValidationError as e:
        first = e.errors()[0]
        return None, f"schema: {'.'.join(map(str, first['loc']))}: {first['msg']}"
    except (ValueError, RecursionError) as e:
        return None, f"format: {e}"


class Case:
    """One question with its authorized evidence, shared by the browser and the benchmark."""

    schema = Prediction.model_json_schema()

    def __init__(self, record, tables, key=None):
        self.record = CaseInput.model_validate(record)
        self.id, self.key = self.record.id, key
        self.draft = bool(key) and key.review_status == "draft"
        self.tables = tables
        self.org, self.member = self.record.org, self.record.member
        if (self.org, self.member) not in self.tables.members:
            raise ValueError(f"No member {self.member} in {self.org}")
        self.policy = self.tables.policies[self.org]
        self.policy_id = f"{self.org}/policy/{self.policy['version']}"
        whole = self.tables.graph(self.org)
        self.me = f"{self.org}/member/{self.member}"
        # Follow outgoing links only, so no other member can be reached through a company.
        self.graph = whole.subgraph({self.me} | nx.descendants(whole, self.me)).copy()
        self.meta = dict(
            family=key and key.family, pair_id=key and key.pair_id,
            pair_expects=key and key.pair_expects, snapshot=self.record.snapshot_id,
            source_hash=self.tables.hash,
        )  # fmt: skip

    # Evidence and instruction text used by the technique plug-ins.

    def links(self, node, relation):
        return sorted(
            b for _, b, d in self.graph.out_edges(node, data=True) if d["relation"] == relation
        )

    def rows(self):
        m = self.graph.nodes[self.me]
        lines = [
            f"{self.me}: name={m['label']}, role={m['role']}, available={m['available']}, "
            f"years={m['years']}, history_complete={m['history_complete']}"
        ]
        companies = set()
        for event in self.links(self.me, "LED"):
            company = self.links(event, "FOR_COMPANY")[0]
            companies.add(company)
            market = self.links(event, "IN_MARKET")[0].rsplit("/", 1)[1]
            lines.append(f"{event}: leader={self.me}, company={company}, market={market}")
        for company in sorted(companies):
            industry = self.links(company, "IN_INDUSTRY")[0].rsplit("/", 1)[1]
            name = self.graph.nodes[company]["label"]
            lines.append(f"{company}: name={name}, industry={industry}")
        return lines

    def graph_lines(self):
        person = self.rows()[:1]
        edges = sorted(self.graph.edges(data="relation"), key=lambda e: (e[0], e[2], e[1]))
        return person + [f"({a}) -[{relation}]-> ({b})" for a, b, relation in edges]

    def vocabulary_text(self):
        words = self.tables.vocabulary
        lines = ["Request fields. Use null when the member leaves a field unresolved."]
        for name in ("mode", "industry", "market"):
            options = "; ".join(f"{k} = {v}" for k, v in words[name].items())
            lines.append(f"- {name}: {options}")
        lines.append(
            "A later correction replaces only the field it names. "
            "The market is the expansion destination, not where the member lives."
        )
        return "\n".join(lines)

    def ontology_text(self):
        relations = self.tables.vocabulary["relations"]
        return "Relationship meanings:\n" + "\n".join(f"- {k}: {v}" for k, v in relations.items())

    def path_text(self):
        return (
            "Experience counts only when one event satisfies every condition: the member LED the "
            "event, that same event is in the requested market, and that same event's company is "
            "in the requested industry. Never combine two events."
        )

    def rules_text(self):
        return "\n".join([
            "Decide in this order and stop at the first that applies:",
            "1. A request field is null: clarify / request. Set ask_for to the first of mode, "
            "industry, market. Use empty evidence.",
            "2. Role not allowed for the mode: ineligible / role.",
            "3. Years below min_years: ineligible / years. Equal is enough.",
            "4. Known to be unavailable: ineligible / unavailable.",
            "5. No qualifying event and history_complete is true: ineligible / experience.",
            "6. Availability unknown: insufficient / availability_unknown.",
            "7. No qualifying event and history_complete is false: insufficient / history_unknown.",
            "8. Otherwise: eligible / match.",
        ])  # fmt: skip

    def citable(self):
        kinds = ("Member", "Event", "Company")
        return {n for n, k in self.graph.nodes(data="kind") if k in kinds} | {self.policy_id}

    def select(self, technique_ids):
        return select(technique_ids)

    def grammar(self, technique_ids):
        """The answer schema, with citations limited to records in this case."""
        if not any(t.stage == "generation" for t in select(technique_ids)):
            return None
        schema = copy.deepcopy(self.schema)
        schema["properties"]["evidence"]["items"] = dict(enum=sorted(self.citable()))
        return schema

    def messages(self, technique_ids):
        techniques = select(technique_ids)
        facts, sections = None, []
        for t in techniques:
            facts = t.facts(self) or facts
            if text := t.prompt(self):
                sections.append(text)
        facts = facts or self.rows()
        prompt = (self.tables.home / "prompts/mentor-v1.txt").read_text("utf8").strip()
        evidence = (
            "Evidence: cite identifiers exactly as written, such as "
            f"{self.me}. Always cite the member and the policy. For match add the one qualifying "
            "event and its company. For experience or history_unknown add every event and company. "
            "For clarify cite nothing. ask_for is null unless the decision is clarify."
        )
        turns = "\n".join(f"{i}. {t}" for i, t in enumerate(self.record.turns, 1))
        content = "\n\n".join([
            prompt, *sections, evidence,
            "Response schema:\n" + json.dumps(self.schema, separators=(",", ":")),
            f"Policy {self.policy_id}:\n" + json.dumps(self.policy),
            "Records:\n" + "\n".join(facts),
            "Member's turns, in order:\n" + turns,
        ])  # fmt: skip
        return [dict(role="user", content=content)], facts

    # Checks and scoring. The model's own answer is never changed.

    def walk(self, criteria):
        """Decide from the graph for the given criteria: (decision, reason, evidence sets)."""
        if None in (criteria.mode, criteria.industry, criteria.market):
            return "clarify", "request", [set()]
        me, rule = self.graph.nodes[self.me], self.policy[criteria.mode]
        cite = {self.me, self.policy_id}
        away = me["available"] if self.policy["requires_available"] else "true"
        blocked = (
            "role" if me["role"] not in rule["roles"]
            else "years" if int(me["years"]) < rule["min_years"]
            else "unavailable" if away == "false" else None
        )  # fmt: skip
        if blocked:
            return "ineligible", blocked, [cite]
        seen, paths = set(cite), []
        for event in self.links(self.me, "LED"):
            company = self.links(event, "FOR_COMPANY")[0]
            seen |= {event, company}
            if self.graph.has_edge(event, f"{self.org}/market/{criteria.market}") and (
                self.graph.has_edge(company, f"{self.org}/industry/{criteria.industry}")
            ):
                paths.append(cite | {event, company})
        if not paths and me["history_complete"] == "true":
            return "ineligible", "experience", [seen]
        if away == "unknown":
            return "insufficient", "availability_unknown", [cite]
        if not paths:
            return "insufficient", "history_unknown", [seen]
        return "eligible", "match", paths

    def verify(self, p):
        def row(name, ok, detail=""):
            return dict(name=name, ok=ok, detail=detail)

        if p is None:
            return [row("Answer schema", False, "No valid prediction to check")]
        cited = set(p.evidence)
        unknown = sorted(cited - self.citable())
        decision, reason, sets = self.walk(p.criteria)
        missing = next((f for f in ("mode", "industry", "market")
                        if getattr(p.criteria, f) is None), None)  # fmt: skip
        return [
            row("Answer schema", True),
            row("Citations exist", not unknown and len(cited) == len(p.evidence),
                "Unknown: " + ", ".join(unknown) if unknown else ""),
            row("Evidence is complete", cited in sets,
                "" if cited in sets else "Expected: " + " or ".join(", ".join(sorted(s)) for s in sets)),
            row("Policy was followed", (p.decision, p.reason) == (decision, reason),
                f"Graph and policy give {decision} / {reason} for these criteria"),
            row("Clarification matches", p.ask_for == missing, f"Expected {missing}"),
        ]  # fmt: skip

    def execute(self, p):
        """What the rules decide when the model only supplies the criteria."""
        decision, reason, sets = self.walk(p.criteria)
        return dict(decision=decision, reason=reason, evidence=sorted(sets[0]))

    def judge(self, answer, technique_ids):
        p, error = parse(answer)
        result = dict(prediction=p and p.model_dump(), error=error, checks=[], score=None)
        for t in select(technique_ids):
            result.update(t.after(self, p) or {})
        if self.key:
            gold = self.key.expected
            score = dict(valid=error is None)
            for name in ("mode", "industry", "market"):
                score[name] = bool(p) and getattr(p.criteria, name) == getattr(gold.criteria, name)
            score["interpretation"] = bool(p) and p.criteria == gold.criteria
            score["decision"] = bool(p) and (p.decision, p.reason) == (gold.decision, gold.reason)
            score["clarification"] = bool(p) and p.ask_for == gold.ask_for
            sets = [set(s) for s in self.key.acceptable_evidence_sets]
            score["evidence"] = (
                bool(p) and len(set(p.evidence)) == len(p.evidence) and set(p.evidence) in sets
            )
            parts = ("interpretation", "decision", "clarification", "evidence")
            score["content"] = all(score[k] for k in parts)
            score["total"] = score["content"] and score["valid"]
            result.update(score=score, expected=gold.model_dump(),
                          labels=[gold.decision, p.decision if p else "unclear"])  # fmt: skip
            if assisted := result.get("assisted"):
                assisted["correct"] = (assisted["decision"], assisted["reason"]) == (
                    gold.decision, gold.reason
                )  # fmt: skip
        return result


def read(home, kind, split):
    if split not in SPLITS:
        raise ValueError(f"Split must be one of {', '.join(SPLITS)}")
    file = home / "data" / kind / f"{split}.jsonl"
    if not file.exists():
        return []
    return [json.loads(x) for x in file.read_text("utf-8-sig").splitlines() if x.strip()]


class Mentor:
    """The rules and answer format are Python here. The facts come from the experiment's folder."""

    id, name = "mentor", "Mentor eligibility"
    problems = {}

    def __init__(self, home, experiment=None):
        self.home, self.experiment = home, experiment

    def techniques(self):
        return list(REGISTRY.values())

    def for_set(self, key):
        return self

    def splits(self):
        return [s for s in SPLITS if (self.home / "data/cases" / f"{s}.jsonl").exists()]

    def scopes(self):
        t = Tables(self.home)
        orgs = defaultdict(list)
        for (org, key), m in sorted(t.members.items()):
            orgs[org].append(dict(id=key, name=m["name"]))
        names = t.vocabulary["organizations"]
        return [dict(id=o, name=names[o], members=m) for o, m in orgs.items()]

    def cases(self, split, allow_draft=False):
        """Load a split and re-derive every key, so stale or wrong keys stop the run."""
        records, keys = read(self.home, "cases", split), {}
        for raw in read(self.home, "keys", split):
            key = Key.model_validate(raw)
            if key.id in keys:
                raise ValueError(f"Duplicate key {key.id}")
            keys[key.id] = key
        ids = [r["id"] for r in records]
        if not ids or len(set(ids)) != len(ids) or set(ids) != set(keys):
            raise ValueError(f"{split}: empty, duplicate ids, or cases and keys do not match")
        tables, cases = {}, []
        for record in records:
            name, key = record.get("snapshot_id", "base"), keys[record["id"]]
            t = tables.get(name) or tables.setdefault(name, Tables(self.home, name))
            expected, sets = reference(t, record["org"], record["member"], key.expected.criteria)
            same = expected.model_copy(update=dict(evidence=[])) == key.expected.model_copy(
                update=dict(evidence=[])
            )
            if not same or sorted(sets) != sorted(map(sorted, key.acceptable_evidence_sets)):
                raise ValueError(f"{key.id}: key disagrees with the source tables")
            if key.source_hash != t.hash:
                raise ValueError(f"{key.id}: source tables changed after the key was written")
            if key.review_status != "approved" and not allow_draft:
                raise ValueError(f"{key.id}: key is not approved by a reviewer")
            cases.append(Case(record, t, key))
        pairs = defaultdict(list)
        for c in cases:
            if c.key.pair_id:
                pairs[c.key.pair_id].append(c)
        for name, pair in pairs.items():
            if len(pair) != 2 or len({c.key.pair_expects for c in pair} - {None}) != 1:
                raise ValueError(f"Pair {name}: needs two cases with the same pair_expects")
        return cases

    def adhoc(self, org, member, turns):
        return Case(dict(id="manual", org=org, member=member, turns=turns), Tables(self.home))

    # --- The hooks the lab asks every task for. Nothing in the lab names this plug-in.

    def controls(self):
        """Two answerers without a model: the rules alone, and word matching plus the rules."""
        return dict(rules="Rules only, no model", keywords="Word matching and rules, no model")

    def control(self, name, case):
        if name not in self.controls():
            raise ValueError(f"This experiment has no control called {name}")
        fields = case.key.expected.criteria if name == "rules" else keyword_criteria(case.record.turns)
        return reference(case.tables, case.org, case.member, fields)[0].model_dump_json()

    def graphs(self):
        """One graph per organization, built from the CSV tables rather than from a graph file."""
        return [dict(id="org-" + s["id"], name=s["name"], source="data/facts/*.csv") for s in self.scopes()]

    def graph(self, ident):
        if not ident.startswith("org-"):
            return None
        org, tables = ident[4:], Tables(self.home)
        if org not in tables.policies:
            raise ValueError("Unknown graph")

        def describe(key, d):
            text = d["label"]
            if d["kind"] == "Member":
                text += f" \u00b7 {d['role']} \u00b7 {d['years']} years \u00b7 available: {d['available']}"
            return text

        nodes, edges = layout.columns(tables.graph(org), COLUMNS, describe)
        return dict(id=ident, name=tables.vocabulary["organizations"][org], nodes=nodes, edges=edges,
                    digest=tables.hash)  # fmt: skip

    def check(self):
        """Validate every table, snapshot, case, key and split of this use case."""
        lines, ok, seen = [], True, {}
        tables = Tables(self.home)
        lines.append(f"tables: {len(tables.members)} members, {len(tables.companies)} companies, "
                     f"{len(tables.events)} expansions")  # fmt: skip
        for split in SPLITS:
            if split not in self.splits():
                lines.append(f"{split}: not provided yet")
                continue
            try:
                cases = self.cases(split, allow_draft=True)
                drafts = sum(c.key.review_status == "draft" for c in cases)
                pairs = len({c.key.pair_id for c in cases if c.key.pair_id})
                lines.append(f"{split}: {len(cases)} cases, {pairs} pairs, {drafts} awaiting review")
                for c in cases:
                    question = json.dumps([c.org, c.member, c.record.turns, c.record.snapshot_id])
                    for mark in filter(None, (c.id, question, c.key.family)):
                        if seen.setdefault(mark, split) != split:
                            raise ValueError(f"{c.id}: also used in the {seen[mark]} split")
            except ValueError as e:
                ok = False
                lines.append(f"{split}: FAILED {e}")
        return lines, ok

    def rows_for_training(self, split, ids=None):
        if split in ("test", "demo"):
            raise ValueError("Demo and test cases must never be used for training")
        names = ids if ids is not None else [t for t in REGISTRY if REGISTRY[t].stage == "prompt"]
        return [dict(prompt=c.messages(names)[0][0]["content"], answer=c.key.expected.model_dump_json())
                for c in self.cases(split)]  # fmt: skip

    def draft_keys(self, split):
        return draft_keys(self.home, split)

    def approve(self, split, reviewer, ids=()):
        return approve(self.home, split, reviewer, list(ids))

    def summarize(self, rows):
        """Use-case metrics on top of overall accuracy. Rows are benchmark results."""
        scored = [r for r in rows if r["score"]]
        if not scored:
            return {}

        def rate(hits, total):
            return dict(hits=hits, total=total, rate=round(hits / total, 4) if total else None)

        n = len(scored)
        out = {k: rate(sum(r["score"][k] for r in scored), n)
               for k in ("content", "valid", "interpretation", "decision", "evidence")}  # fmt: skip
        said = [r for r in scored if (r["prediction"] or {}).get("decision") == "eligible"]
        true = [r for r in scored if r["expected"]["decision"] == "eligible"]
        both = sum(r["expected"]["decision"] == "eligible" for r in said)
        out["eligible_precision"] = rate(both, len(said))
        out["eligible_recall"] = rate(both, len(true))
        checked = [r for r in scored if r["checks"]]
        if checked:
            passed = [all(c["ok"] for c in r["checks"]) for r in checked]
            wrong = [not r["score"]["total"] for r in checked]
            out["wrong_blocked"] = rate(
                sum(w and not p for w, p in zip(wrong, passed)), sum(wrong)
            )
            out["correct_blocked"] = rate(
                sum(not w and not p for w, p in zip(wrong, passed)), n - sum(wrong)
            )
        assisted = [r for r in scored if "assisted" in r]
        if assisted:
            out["assisted_decision"] = rate(
                sum(bool(r["assisted"] and r["assisted"].get("correct")) for r in assisted),
                len(assisted),
            )
        pairs = defaultdict(list)
        for r in scored:
            if r["meta"]["pair_id"]:
                pairs[r["meta"]["pair_id"], r["meta"]["pair_expects"]].append(r["score"]["total"])
        for kind in ("change", "stable"):
            group = [all(v) for (_, k), v in pairs.items() if k == kind]
            if group:
                out[f"pairs_{kind}"] = rate(sum(group), len(group))
        return out


def default_home():
    """The folder of the experiment that uses this plug-in."""
    for key, folder in store.folders().items():
        if store.load(key).plugin == "mentor":
            return folder
    raise ValueError("No experiment uses the mentor plug-in")


def draft_keys(home, split):
    """Derive draft keys from data/intents/<split>.jsonl, where people wrote what each request means."""
    file = home / "data/keys" / f"{split}.jsonl"
    done = [r["id"] for r in read(home, "keys", split) if r["review_status"] == "approved"]
    if done:
        raise ValueError(f"{file.name} has approved keys. Move it aside to start the review again")
    intents, records = read(home, "intents", split), read(home, "cases", split)
    ids = [r["id"] for r in intents]
    if not ids or len(set(ids)) != len(ids) or set(ids) != {r["id"] for r in records}:
        raise ValueError(f"intents/{split}.jsonl must have exactly one line per case")
    by_id, lines = {r.pop("id"): r for r in intents}, []
    for record in records:
        extra = by_id[record["id"]]
        fields = {k: extra.pop(k) for k in ("mode", "industry", "market")}
        t = Tables(home, record.get("snapshot_id", "base"))
        expected, sets = reference(t, record["org"], record["member"], fields)
        key = Key(id=record["id"], expected=expected, acceptable_evidence_sets=sets,
                  source_hash=t.hash, **extra)  # fmt: skip
        lines.append(key.model_dump_json())
    file.parent.mkdir(exist_ok=True)
    file.write_text("\n".join(lines) + "\n", "utf8", newline="\n")
    return file


def approve(home, split, reviewer, ids=None):
    """Record that a named person checked these keys."""
    if not reviewer.strip():
        raise ValueError("Name the person who reviewed these answers")
    Mentor(home).cases(split, allow_draft=True)  # Never approve keys that disagree with the tables.
    rows = read(home, "keys", split)
    unknown = set(ids or []) - {r["id"] for r in rows}
    if unknown:
        raise ValueError(f"No such case: {', '.join(sorted(unknown))}")
    chosen = [r for r in rows if not ids or r["id"] in ids]
    for r in chosen:
        r.update(review_status="approved", reviewer=reviewer.strip())
    text = "\n".join(Key.model_validate(r).model_dump_json() for r in rows)
    (home / "data/keys" / f"{split}.jsonl").write_text(text + "\n", "utf8", newline="\n")
    return len(chosen)


TASK = Mentor
