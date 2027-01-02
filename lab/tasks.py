"""Asking and marking for any experiment that is described only by its files."""

import copy
import json

from . import capabilities, grading, metrics, resources, rules, store
from .grading import equal, parse_json
from .techniques import pick

# Files already read, by what the file looked like when it was read. A file that changes gets a
# different key, so nothing stale is ever handed back.
_PARSED: dict = {}
ANSWERS = ("answer", "gold", "expected", "accept", "alternatives", "id", "prompt")  # Never handed over as records.
KEEP = 64


class Question:
    """One question of one experiment."""

    def __init__(self, record, task, draft=False):
        # An id is optional in a question set: the lab makes one when a file arrives without it. A
        # file rewritten outside the lab has not been through that yet, so one is made here rather
        # than ending whatever is reading the file.
        self.id = str(record.get("id") or f"row-{abs(hash(record.get('prompt'))) % 10**8:08d}")
        self.record, self.task, self.draft = record, task, draft
        self.key = record.get("answer") if record.get("answer") not in (None, "") else None
        self.facts = record.get("facts") or {}
        # Structured records behind the question. Programs read them. They are never shown to the
        # model by themselves, and never hold the right answer.
        self.records = record.get("records") or {}
        self.text = "\n".join(filter(None, [record.get("context"), record.get("prompt") or ""]))
        self.meta = dict(pair_id=record.get("pair"), pair_expects=record.get("pair_expects"),
                         group=record.get("group"))  # fmt: skip

    @property
    def turns(self):
        """What the person said, in order, with the question last."""
        said = [t["content"] for t in self.record.get("history") or [] if t.get("role") == "user"]
        return [*said, self.record.get("prompt") or ""]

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
            sections += [text for text in (t.prompt(self), t.added()) if text]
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
        found = [s for t in self.select(ids) if t.stage == "generation" and (s := t.schema(self))]
        return found[-1] if found else None

    def mark(self, answer):
        """True, False, or None when a person or a judge has to decide. Also the labels being compared, and why."""
        spec = self.task.spec
        found = grading.grade(answer, self.key, spec.scoring, self.record.get("accept"), spec.labels, spec.fields,
                              spec.label_field, spec.tolerance)  # fmt: skip
        ok = {"right": True, "wrong": False}.get(found["result"])
        return ok, found["labels"], found["why"]

    def judge(self, answer, ids):
        prediction, error, note = parse_json(answer)
        wants_json = self.task.spec.scoring == "json"
        result = dict(prediction=prediction if prediction is not None else answer.strip(),
                      error=error if wants_json else None, note=note if wants_json else None,
                      checks=[], score=None)  # fmt: skip
        for t in self.select(ids):
            extra = (t.after(self, prediction, answer) if isinstance(t, capabilities.Verification)
                     else t.after(self, prediction)) or {}  # fmt: skip
            result["checks"] += extra.pop("checks", [])
            result.update(extra)
        ok, labels, why = self.mark(answer)
        if why:
            result["why"] = why
        if ok is not None:
            # `content` is whether the answer said the right thing; `total` also requires that it
            # could be read at all. Only a reason it could not be read belongs in `error`. A code
            # fence used to arrive there too, which meant a model that wrapped its JSON in one
            # scored nought however right it was: on 2 January 2027 the 12B with six capabilities
            # answered 18 of 20 questions perfectly and this line reported 0 of 20.
            result["score"] = dict(total=ok and not result["error"], content=ok)
            result["expected"] = self.key
        elif self.key is not None:
            result["expected"] = self.key
        if labels:
            result["labels"] = list(labels)
        if (found := result.get("assisted")) and self.key is not None:
            gold = self.key if isinstance(self.key, dict) else parse_json(resources.as_text(self.key))[0]
            # A capability of an experiment writes `assisted` itself, so neither key is guaranteed.
            # A missing one leaves `correct` unset instead of ending the whole answer.
            outcome, decision = found.get("outcome"), found.get("decision")
            if gold is not None and isinstance(outcome, dict):
                # One decision can be proven by more than one set of records, and each of them is right.
                ways = [outcome, *({**outcome, **other} for other in found.get("others") or [])]
                found["correct"] = any(all(equal(way[k], gold[k]) for k in way if k in gold) for way in ways)
            elif gold is None and decision is not None:
                found["correct"] = resources.same(decision) == resources.same(str(self.key))
        return result


class ExperimentTask:
    """The files of one experiment behind the interface the chat and the tests use."""

    def __init__(self, experiment):
        self.experiment, self.spec = experiment, experiment.task
        self.id, self.name = experiment.id, experiment.name
        self.problems, self.bound = {}, None

    def read(self, key):
        """One of this experiment's files, in the shape its kind implies.

        Rows come back as a list of dictionaries, structured files as the object they hold, and
        anything else as text. A file of a shape the lab does not know ("Other data") is read by
        its extension, because the code that reads it is the experiment's own.

        The result is kept until the file changes. Listing the capabilities of an experiment reads
        every file they use, which for one real experiment meant parsing most of a megabyte of
        graph to draw a page; the same page asks several times over. A file that has moved is read
        again, so editing one outside the lab still shows up at once.
        """
        r = self.experiment.resource(key)
        path = store.locate(self.experiment, r)
        try:
            stat = path.stat()
            token = (str(path), stat.st_mtime_ns, stat.st_size, r.kind)
        except OSError:
            token = None
        if token is not None and token in _PARSED:
            return _PARSED[token]
        found = self._parse(r, path)
        if token is not None:
            if len(_PARSED) >= KEEP:  # Oldest out first, so one busy experiment cannot fill memory.
                _PARSED.pop(next(iter(_PARSED)))
            _PARSED[token] = found
        return found

    def _parse(self, r, path):
        suffix = path.suffix.lower()
        # A table is rows, like a question set, so it is parsed rather than handed back as text.
        if r.kind in resources.ROWS or r.kind == "table":
            return [row for _, row in resources.records(path.name, path.read_bytes())]
        if r.kind == "graph":
            return resources.graph_data(path.name, path.read_bytes())
        if r.kind in resources.STRUCTURED:
            return resources.structured(path.name, path.read_bytes())
        if suffix == ".jsonl":
            return [row for _, row in resources.records(path.name, path.read_bytes())]
        if suffix in (".json", ".yaml", ".yml"):
            return resources.structured(path.name, path.read_bytes())
        if suffix not in (".txt", ".md", ".csv", ".html", ".sql"):
            raise ValueError(f"{r.name}: a capability can read text, JSON, YAML and CSV, not {suffix or 'this file'}")
        return path.read_text("utf-8-sig")

    def techniques(self):
        """Capabilities that have everything they need. The others are explained in `problems`."""
        if self.bound is None:
            self.bound = []
            for c in self.experiment.capabilities:
                kind = capabilities.spec_for(c.kind, self.experiment)
                runnable = capabilities.classes(self.experiment)
                if lacks := capabilities.missing(self.experiment, c):
                    self.problems[c.id] = lacks
                elif c.kind in runnable:
                    try:
                        files = {role: self.read(key) for role, key in c.uses.items()}
                        files |= {f"added:{x.id}": self.read(x.value) for x in c.extras
                                  if x.type == "resource" and x.to == "model" and x.value}  # fmt: skip
                    except (ValueError, OSError) as e:
                        self.problems[c.id] = [str(e)]
                        continue
                    self.bound.append(runnable[c.kind](kind, c, files))
        return self.bound

    def for_set(self, key):
        """The same task with the marking of one question set."""
        own = copy.copy(self)
        own.spec = self.experiment.marking(key)
        return own

    def splits(self):
        return [r.id for r in self.experiment.of("questions")]

    def scopes(self):
        return []

    # --- Hooks a plug-in may override. The lab asks the task; it never asks which plug-in it is.

    def controls(self):
        """Ordinary software that can answer the same questions, so a model has something to beat.

        Returns {id: what it is, in words}. A plug-in may add its own.
        """
        return {"rules": "Rules only, no model"} if self.experiment.of("rules") else {}

    def control(self, name, case):
        """What that software answers. Text, so it is graded exactly like a model's answer."""
        if name != "rules":
            raise ValueError(f"{self.id} has no control called {name}")
        outcome, _ = rules.decide(self.read(self.experiment.of("rules")[0].id), case.facts)
        return case.headline(outcome) if self.spec.scoring != "json" else json.dumps(outcome)

    def graphs(self):
        """Graphs this task can draw that are not files in the experiment, as the file rows look."""
        return []

    def graph(self, ident):
        """One of those graphs, or None when the id is not one of its own."""
        return None

    def check(self):
        """Read every question set and report what is there. Returns (lines, everything is sound).

        This is the same check for every experiment: the files parse, the answers have been
        reviewed, matched pairs line up, and no question appears in two splits at once. A plug-in
        with records of its own extends it by overriding this and calling super().check().
        """
        lines, ok, seen = [], True, {}
        for r in self.experiment.of("questions"):
            try:
                cases = self.cases(r.id, allow_draft=True)
            except (ValueError, OSError) as e:
                ok = False
                lines.append(f"{r.id}: FAILED {e}")
                continue
            drafts = sum(c.draft or c.key is None for c in cases)
            pairs = len({c.meta["pair_id"] for c in cases if c.meta["pair_id"]})
            lines.append(f"{r.id} ({r.split or 'no split'}): {len(cases)} questions, {pairs} pairs, "
                         f"{drafts} without a reviewed answer")  # fmt: skip
            for c in cases:
                for mark in filter(None, (c.id, c.text)):
                    if seen.setdefault(mark, r.id) != r.id:
                        ok = False
                        lines.append(f"  {c.id}: the same question is also in {seen[mark]}")
        if not self.experiment.of("questions"):
            lines.append("No question sets yet. Add one on the Files page.")
        return lines, ok

    def rows_for_training(self, key, ids=None):
        """Reviewed questions as prompt/answer rows, with the capabilities applied to the prompt.

        Never call this on a test or demo set: those exist to grade, not to teach.
        """
        r = self.experiment.resource(key)
        if r.split in ("test", "demo"):
            raise ValueError("Demo and test questions must never be used for training")
        names = ids if ids is not None else [t.id for t in self.techniques() if t.stage == "prompt"]
        out = []
        for c in self.cases(key):
            if c.key is None:
                raise ValueError(f"{c.id} has no answer. Every training row needs one")
            out.append(dict(prompt=c.messages(names)[0][-1]["content"], answer=resources.as_text(c.key)))
        return out

    def cases(self, key, allow_draft=False):
        r = self.experiment.resource(key)
        if r.kind != "questions":
            raise ValueError(f"{r.name} is not a question set")
        if store.digest(store.locate(self.experiment, r)) != r.sha256:
            raise ValueError(f"{r.name} was changed after it was added. Check it in, then try again")
        draft = not r.reviewed_by
        if draft and not allow_draft:
            raise ValueError(f"No one has reviewed the answers in {r.name} yet")
        own, behind = self.for_set(key), self.behind(r)
        return [Question({**row, "records": behind[row["id"]]} if row.get("id") in behind else row, own, draft)
                for row in self.read(key)]  # fmt: skip

    def behind(self, r):
        """The records behind each question of a set, by question id. Only the part the owner named."""
        if not r.records:
            return {}
        rows = self.read(r.records.file)
        if not isinstance(rows, list):
            raise ValueError(f"{self.experiment.resource(r.records.file).name} has no rows to read records from")
        part = r.records.field.split(".") if r.records.field else []
        out = {}
        for row in rows:
            found = rules.lookup(row, ".".join(part)) if part else {k: v for k, v in row.items() if k not in ANSWERS}
            if isinstance(found, dict):
                out[str(row.get("id"))] = found
        return out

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
