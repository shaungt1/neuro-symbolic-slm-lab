"""Any JSONL of prompt/answer pairs, scored by exact match. No neuro-symbolic parts."""

import json

from ..download import ROOT


class Item:
    def __init__(self, record):
        self.id, self.record = record["id"], record
        self.key, self.meta = record.get("answer"), {}

    def messages(self, techniques):
        if techniques:
            raise ValueError("Techniques need a use case with records and rules")
        return [dict(role="user", content=self.record["prompt"])], []

    schema = None

    def judge(self, answer, techniques):
        text = answer.strip()
        ok = None if self.key is None else text.casefold() == self.key.strip().casefold()
        return dict(prediction=text, error=None, checks=[], score=dict(total=ok))


class Generic:
    id, name = "generic", "Prompt and answer pairs"

    def splits(self):
        return sorted(p.stem for p in (ROOT / "datasets").glob("*.jsonl"))

    def scopes(self):
        return []

    def cases(self, split, allow_draft=False):
        if split not in self.splits():
            raise ValueError(f"No datasets/{split}.jsonl")
        lines = (ROOT / "datasets" / f"{split}.jsonl").read_text("utf8").splitlines()
        rows = [json.loads(x) for x in lines if x.strip()]
        return [Item({"id": f"{split}-{i + 1}", **r}) for i, r in enumerate(rows)]

    def summarize(self, rows):
        return {}
