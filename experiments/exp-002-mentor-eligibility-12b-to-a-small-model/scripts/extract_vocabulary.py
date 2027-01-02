"""Write the request vocabulary out of this experiment's own ontology.

Semantic parsing is the first of the six capabilities, and the lab asks for the vocabulary as a
file of its own. The owner's ontology already holds one, under `vocabulary`, and the meaning of
each field is stated in their own instructions in `prompts/mentor.txt`. This derives one from the
other so the two can never drift: every value below is read from the ontology, and every sentence
is the owner's own wording, not a description invented here.

Only the three fields a request is read into are written: mode, industry and market. The rest of
the ontology's vocabulary describes the answer and the decision order, which the rules apply and
the model is not asked to parse.

Run:  python scripts/extract_vocabulary.py
      python scripts/extract_vocabulary.py --check
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parents[1]
ONTOLOGY = HERE / "knowledge" / "ontology.json"
TARGET = HERE / "knowledge" / "vocabulary.json"

# The owner's own sentences, from prompts/mentor.txt. The allowed values come from the ontology.
SAID = {
    "mode": "The kind of help asked for. Mentoring for ongoing help, consultation for one session. "
            "Use null when the request does not settle it; then ask about this field first.",
    "industry": "The industry the help is about. Use null when the request does not settle it.",
    "market": "The market the company is entering, as its two-letter code. "
              "Use null when the request does not settle it.",
    "role": "How the association registers the member. Not read from the request; it comes from the records.",
}
MEANS = {
    "mentoring": "Ongoing help over time",
    "consultation": "One session",
    "software": "A software company",
    "manufacturing": "A manufacturing company",
    "DE": "Germany",
    "FR": "France",
}
READ_FROM_THE_REQUEST = ("mode", "industry", "market")


def build():
    found = json.loads(ONTOLOGY.read_text("utf8")).get("vocabulary") or {}
    fields = {}
    for name in READ_FROM_THE_REQUEST:
        allowed = found.get(name)
        if allowed is None:
            continue
        # A list gives the values; an object already maps each value to what it means.
        values = {v: MEANS.get(v, v) for v in allowed} if isinstance(allowed, list) else dict(allowed)
        fields[name] = dict(description=SAID[name], values=values)
    order = found.get("clarification_order") or list(READ_FROM_THE_REQUEST)
    return dict(
        fields=fields,
        note="A later correction replaces only the field it names and leaves the others as they were. "
             "When more than one field is unresolved, ask about them in this order: " + ", ".join(order) + ".",
    )  # fmt: skip


def main():
    ask = argparse.ArgumentParser(description=__doc__)
    ask.add_argument("--check", action="store_true", help="change nothing; say whether it is current")
    done = ask.parse_args()
    text = json.dumps(build(), indent=2, ensure_ascii=False) + "\n"
    was = TARGET.read_text("utf8") if TARGET.exists() else ""
    if text == was:
        print(f"{TARGET.name}: already current")
        return
    if done.check:
        print(f"{TARGET.name}: differs from the ontology")
        return
    TARGET.write_text(text, encoding="utf8", newline="\n")
    print(f"{TARGET.name}: written, {len(build()['fields'])} fields read from the request")


if __name__ == "__main__":
    main()
