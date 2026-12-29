"""Asking and marking for any experiment that is described only by its files."""

import json
import re

from . import capabilities, metrics, resources, store
from .techniques import pick


def number(text):
    found = re.findall(r"-?\d[\d,]*\.?\d*(?:[eE][-+]?\d+)?", text)
    return float(found[-1].replace(",", "").rstrip(".")) if found else None


def parse_json(text):
    """The JSON object in an answer, and a format error if anything surrounds it."""
    fence = re.fullmatch(r"\s*```(?:json)?\s*\n(.*?)\n?\s*```\s*", text, re.S)
    try:
        found = json.loads(fence[1] if fence else text.strip())
    except (ValueError, RecursionError):
        return None, "The answer is not valid JSON"
    if not isinstance(found, dict):
        return None, "The answer is not a JSON object"
    return found, "Wrapped in a code fence" if fence else None


def equal(said, gold):
    """Lists match in any order, as long as nothing is repeated, missing or extra."""
    if isinstance(said, list) and isinstance(gold, list):
        return sorted(map(resources.as_text, said)) == sorted(map(resources.as_text, gold))
    return said == gold


class Question:
    """One question of one experiment."""

    def __init__(self, record, task, draft=False):
        self.id, self.record, self.task, self.draft = str(record["id"]), record, task, draft
        self.key = record.get("answer") if record.get("answer") not in (None, "") else None
        self.facts = record.get("facts") or {}
        self.text = "\n".join(filter(None, [record.get("context"), record["prompt"]]))
        self.meta = dict(pair_id=record.get("pair"), pair_expects=record.get("pair_expects"),
                         group=record.get("group"))  # fmt: skip

    def select(self, ids):
        return pick(self.task.techniques(), ids)

    def headline(self, outcome):
        """The one value of an answer object that names the decision."""
        field = self.task.spec.label_field
        value = outcome.get(field) if field else next(iter(outcome.values()), None)
        return resources.as_text(value) if value is not None else ""

    def messages(self, ids):
        facts, sections = [], []
        for t in self.select(ids):
            facts += t.facts(self) or []
            if text := t.prompt(self):
                sections.append(text)
        if self.facts:
            facts = [f"{k}: {json.dumps(v, ensure_ascii=False)}" for k, v in self.facts.items()] + facts
        parts = [
            self.task.spec.instructions, *sections,
            "Facts:\n" + "\n".join(f"- {f}" for f in facts) if facts else "",
            self.record.get("context") or "", self.record["prompt"],
        ]  # fmt: skip
        history = self.record.get("history") or []
        return [*history, dict(role="user", content="\n\n".join(p for p in parts if p))], facts

    def grammar(self, ids):
        found = [t.schema(self) for t in self.select(ids) if t.stage == "generation"]
        return found[-1] if found else None

    def mark(self, answer, prediction):
        """True, False, or None when a person has to decide. Also the labels being compared."""
        spec, said = self.task.spec, answer.strip()
        if self.key is None or spec.scoring == "manual":
            return None, None
        right = [resources.as_text(a) for a in (self.key, *(self.record.get("accept") or []))]
        plain = [resources.same(a).rstrip(".") for a in right]
        got = resources.same(said).rstrip(".")
        if spec.scoring == "exact":
            return got in plain, None
        if spec.scoring == "contains":
            return any(p in got for p in plain), None
        if spec.scoring == "number":
            value, wanted = number(said), [number(a) for a in right]
            ok = value is not None and any(w is not None and abs(value - w) <= spec.tolerance for w in wanted)
            return ok, None
        if spec.scoring == "label":
            found = [x for x in spec.labels if re.search(rf"(?<!\w){re.escape(x)}(?!\w)", said, re.I)]
            label = next((x for x in spec.labels if resources.same(x) == got), None) or (
                found[0] if len(found) == 1 else "unclear"
            )
            return resources.same(label) in plain, (right[0], label)
        golds = [a if isinstance(a, dict) else parse_json(resources.as_text(a))[0]
                 for a in (self.key, *(self.record.get("accept") or []))]  # fmt: skip
        gold = golds[0]
        if None in golds:
            raise ValueError(f"{self.id}: the expected answer is not a JSON object")
        ok = prediction is not None and any(
            all(equal(prediction.get(f), g.get(f)) for f in spec.fields or list(g)) for g in golds
        )
        labels = None
        if spec.label_field:
            value = (prediction or {}).get(spec.label_field)
            labels = (resources.as_text(gold.get(spec.label_field)),
                      resources.as_text(value) if value is not None else "unclear")  # fmt: skip
        return ok, labels

    def judge(self, answer, ids):
        prediction, error = parse_json(answer)
        wants_json = self.task.spec.scoring == "json"
        result = dict(prediction=prediction if prediction is not None else answer.strip(),
                      error=error if wants_json else None, checks=[], score=None)  # fmt: skip
        for t in self.select(ids):
            extra = (t.after(self, prediction, answer) if isinstance(t, capabilities.Verification)
                     else t.after(self, prediction)) or {}  # fmt: skip
            result["checks"] += extra.pop("checks", [])
            result.update(extra)
        ok, labels = self.mark(answer, prediction)
        if ok is not None:
            result["score"] = dict(total=ok and not result["error"], content=ok)
            result["expected"] = self.key
        elif self.key is not None:
            result["expected"] = self.key
        if labels:
            result["labels"] = list(labels)
        if (found := result.get("assisted")) and self.key is not None:
            gold = self.key if isinstance(self.key, dict) else parse_json(resources.as_text(self.key))[0]
            if gold is not None:
                found["correct"] = all(gold.get(k) == v for k, v in found["outcome"].items() if k in gold)
            else:
                found["correct"] = resources.same(found["decision"]) == resources.same(str(self.key))
        return result


class ExperimentTask:
    """The files of one experiment behind the interface the chat and the tests use."""

    def __init__(self, experiment):
        self.experiment, self.spec = experiment, experiment.task
        self.id, self.name = experiment.id, experiment.name
        self.problems, self.bound = {}, None

    def read(self, key):
        r = self.experiment.resource(key)
        path = store.locate(self.experiment, r)
        if r.kind in ("questions", "training", "calibration", "examples"):
            return [row for _, row in resources.records(path.name, path.read_bytes())]
        if r.kind == "graph":
            return resources.graph_data(path.name, path.read_bytes())
        if r.kind in ("rules", "vocabulary", "checks", "schema", "ontology"):
            return resources.structured(path.name, path.read_bytes())
        if path.suffix.lower() not in (".txt", ".md", ".csv", ".html"):
            raise ValueError(f"{r.name}: only text and Markdown can be read by a capability")
        return path.read_text("utf-8-sig")

    def techniques(self):
        """Capabilities that have everything they need. The others are explained in `problems`."""
        if self.bound is None:
            self.bound = []
            for c in self.experiment.capabilities:
                kind = capabilities.KINDS.get(c.kind)
                if lacks := capabilities.missing(self.experiment, c):
                    self.problems[c.id] = lacks
                elif c.kind in capabilities.CLASSES:
                    try:
                        files = {role: self.read(key) for role, key in c.uses.items()}
                    except (ValueError, OSError) as e:
                        self.problems[c.id] = [str(e)]
                        continue
                    self.bound.append(capabilities.CLASSES[c.kind](kind, c, files))
        return self.bound

    def splits(self):
        return [r.id for r in self.experiment.of("questions")]

    def scopes(self):
        return []

    def cases(self, key, allow_draft=False):
        r = self.experiment.resource(key)
        if r.kind != "questions":
            raise ValueError(f"{r.name} is not a question set")
        if store.digest(store.locate(self.experiment, r)) != r.sha256:
            raise ValueError(f"{r.name} was changed after it was added. Check it in, then try again")
        draft = not r.reviewed_by
        if draft and not allow_draft:
            raise ValueError(f"No one has reviewed the answers in {r.name} yet")
        return [Question(row, self, draft) for row in self.read(key)]

    def by_field(self, rows):
        """Which part of a JSON answer goes wrong. Each field is counted on its own."""
        found = {}
        for r in rows:
            gold = r.get("expected")
            gold = gold if isinstance(gold, dict) else parse_json(resources.as_text(gold or ""))[0]
            said = r["prediction"] if isinstance(r.get("prediction"), dict) else {}
            for f in self.spec.fields or list(gold or {}):
                found.setdefault(f, []).append(gold is not None and f in said and equal(said[f], gold.get(f)))
        return {k: metrics.rate(sum(v), len(v)) for k, v in found.items()}

    def adhoc(self, turns, history=()):
        return Question(dict(id="chat", prompt=turns[-1], history=list(history)), self)

    def summarize(self, rows):
        out = {**metrics.checks(rows), **metrics.pairs(rows)}
        marked = [r for r in rows if r.get("score")]
        if self.spec.scoring == "json" and marked:
            out["content"] = metrics.rate(sum(r["score"]["content"] for r in marked), len(marked))
            out["valid"] = metrics.rate(sum(r["error"] is None for r in marked), len(marked))
            out["fields"] = self.by_field(marked)
        assisted = [r for r in rows if "assisted" in r]
        if assisted:
            hits = sum(bool(r["assisted"] and r["assisted"].get("correct")) for r in assisted)
            out["assisted_decision"] = metrics.rate(hits, len(assisted))
        return out
