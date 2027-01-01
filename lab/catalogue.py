"""The catalogue: every method that can be added to a language model, as reference text.

docs/reference/capabilities.yaml holds one entry per method. An entry is a description, not working code:
it says what a method is, how it works, what it needs and produces, what it costs, how it reaches
production and when not to use it. Nothing here runs a model.

Two different things, often confused:
  the catalogue (this file)  what exists in the world. Reference only. Written from papers and documentation.
  the library (lab/library)  what this lab can actually run. A card points at code and has to be proven.

A catalogue entry becomes a library card when somebody builds it. Until then it is a reading list.

python -m lab.catalogue list                    every entry, one line each
python -m lab.catalogue list --family logic     one family
python -m lab.catalogue find "unit"             search names, plain words and definitions
python -m lab.catalogue show text-to-sql        one entry in full
python -m lab.catalogue places                  how many methods act on each place
python -m lab.catalogue index                   the table for .agents/skills/choose-capabilities
"""

import argparse
import json
import sys
from functools import lru_cache

import yaml

from .paths import ROOT

FILE = ROOT / "docs" / "reference" / "capabilities.yaml"
DOCUMENT = "docs/plans/modular/2-CAPABILITY-CATALOGUE.md"

# Where a method touches the model. The same ten places the modular plan uses.
PLACES = {
    "data": "Training data",
    "objective": "Training goal",
    "weights": "Weights",
    "architecture": "Layers",
    "activations": "Hidden states",
    "decoding": "Decoding",
    "context": "Context",
    "loop": "Loop",
    "output": "Output",
    "evaluation": "Measuring",
}
# What shape a part has. One of these fifteen, never a new one for a single use case.
TEMPLATES = [
    "context-provider", "translator", "engine", "decoder", "verifier", "controller", "trainer",
    "data-maker", "module", "activation-hook", "learner", "measure", "model-operation", "runtime", "packager",
]
FAMILIES = {
    "translate": "Language and symbols",
    "knowledge": "Knowledge",
    "logic": "Logic and solvers",
    "uncertainty": "Uncertainty",
    "training": "Training",
    "inside": "Inside the network",
    "decoding": "Decoding",
    "loops": "Reasoning loops",
    "verify": "Verification",
    "induce": "Learning symbols",
    "world": "The real world",
    "universal": "Universal methods",
    "optimize": "Optimizations",
}
# The same three lists in everyday words, for the page that lets you narrow the book down. Every value has a name that
# says something by itself, and a sentence or two that say what you would choose it for.
SHAPES = {
    "context-provider": ("Adds text to the prompt", "It looks something up, such as facts, rules or examples, and puts it in front of the question. The model itself does not change. This is the quickest shape to try, and it costs room in the prompt with every question."),
    "translator": ("Turns words into exact form", "It turns a question or an answer into something a program can work with, such as a database query, a formula or fields with fixed names. It is needed before a solver or a rule engine can help."),
    "engine": ("Works something out exactly", "A program, such as a rule engine, a solver or a calculator, works out the answer or a part of it. The result is as right as the rules and the data you give it."),
    "decoder": ("Steers the choice of words", "It works while the model writes, and allows, blocks or prefers words. It can guarantee the form of an answer. It cannot guarantee that the content is true."),
    "verifier": ("Checks the finished answer", "It reads the finished answer and says which of your rules it breaks. It finds mistakes. It does not repair them, unless it is joined with something that asks again."),
    "controller": ("Decides what happens next", "It decides about the next step: ask again, ask another model, use a tool, or stop. Each extra step costs another answer, so it makes the whole slower."),
    "trainer": ("Trains the model", "It changes the model by showing it examples, so it needs data, a graphics card and time. Afterwards the skill is inside the model and needs no room in the prompt."),
    "data-maker": ("Makes training or test data", "It makes questions, examples or labels from what you already have. Its output has to be checked, because every mistake in the data is learned or measured as if it were right."),
    "module": ("A new part inside the network", "It adds a layer or a memory to the model itself. This needs code that fits the architecture, and nearly always training."),
    "activation-hook": ("Changes the running model", "It reads or changes the inner numbers of the model while it answers. The weights on the disk stay as they are. It needs a program that gives access to those numbers, which most servers do not."),
    "learner": ("Learns rules from data", "It finds rules, a graph or a formula in your data, in a form that a person can read and correct."),
    "measure": ("Only measures", "It changes nothing about the model or the answer. It tells you how good the answer is, or how sure you can be of a result."),
    "model-operation": ("Rewrites the weights", "It makes a changed copy of the model without training, for example smaller, with layers left out, or joined with another model."),
    "runtime": ("Changes how the model is run", "It changes the program around the model so that it answers faster or needs less memory. What the model knows stays the same."),
    "packager": ("Packs everything for use", "It puts the model, its rules and its files together, so that they work in the same way outside the lab."),
}
PLACE_TEXT = {
    "data": "The examples that the model learns from. A change here only works through training.",
    "objective": "What counts as right during training. It can reward an answer that follows your rules, and not only one that looks like the example.",
    "weights": "The stored numbers of the model. A change here stays in the model wherever you run it.",
    "architecture": "The layers and how they are connected. Changes here are the deepest, and usually need training afterwards.",
    "activations": "The inner numbers while the model is thinking. They can be read or pushed in a direction without changing the file.",
    "decoding": "The moment the next word is chosen. Words can be blocked or preferred here.",
    "context": "The text that the model reads before it answers, such as facts, rules and examples.",
    "loop": "The steps around the model, such as ask, check, ask again or use a tool. Each extra step takes more time.",
    "output": "The finished answer. It can be checked, corrected by rules, or held back.",
    "evaluation": "The test. Nothing about the model changes, only how well you know it.",
}
INSIDE = ("weights", "architecture", "activations", "objective", "decoding")  # These change the model itself.
FAMILY_TEXT = {
    "translate": "Turn language into exact symbols, such as a query, a formula or fields, and back again.",
    "knowledge": "Store facts and links in an exact form, and bring the right ones to the model.",
    "logic": "Use rules and solvers that prove a result instead of guessing it.",
    "uncertainty": "Work with facts that are only likely, and say how sure an answer is.",
    "training": "Teach the model with examples that rules, proofs or a solver have checked, so that the skill ends up inside it.",
    "inside": "Put memory, rules or new parts into the network itself. This is the deepest kind, and usually needs code and training.",
    "decoding": "Control which words the model may write while it writes them.",
    "loops": "Let the model plan, act, look at the result and try again, instead of answering in one go.",
    "verify": "Check an answer with exact means before anybody uses it.",
    "induce": "Learn rules, formulas or concepts from data, in a form that people can read.",
    "world": "Join the model with things outside language, such as sensors, machines, places and time.",
    "universal": "General methods that help any model, such as examples in the prompt or retrieval. They are not neuro-symbolic.",
    "optimize": "Make the model smaller, faster or cheaper to run. They are not neuro-symbolic.",
}
TEXT = ["simple", "what", "how", "needs", "gives", "why", "example", "cost", "ships", "limits"]


@lru_cache(maxsize=1)
def entries() -> tuple[dict, ...]:
    """Every entry, in the order of the file. Empty if the file is not there."""
    if not FILE.exists():
        return ()
    return tuple(yaml.safe_load(FILE.read_text("utf8")) or [])


def by_id(entry_id: str) -> dict | None:
    return next((e for e in entries() if e["id"] == entry_id), None)


def select(family: str | None = None, place: str | None = None, template: str | None = None,
           maturity: str | None = None) -> list[dict]:
    """Entries that match every filter given."""
    return [
        e for e in entries()
        if (family is None or e["family"] == family)
        and (place is None or place in e["attaches"])
        and (template is None or e["template"] == template)
        and (maturity is None or e["maturity"] == maturity)
    ]


def find(words: str) -> list[dict]:
    """Entries whose name, id, plain sentence or definition contains all the words given."""
    wanted = [w for w in words.lower().split() if w]
    out = []
    for e in entries():
        hay = " ".join([e["id"], e["name"], e["simple"], e["what"], e["family"]]).lower()
        if all(w in hay for w in wanted):
            out.append(e)
    return out


def counts() -> dict:
    """How the catalogue is made up. Used by the app and by the documents."""
    rows = entries()
    neuro = [e for e in rows if e["family"] not in ("universal", "optimize")]
    return {
        "total": len(rows),
        "neuro_symbolic": len(neuro),
        "universal": len(select(family="universal")),
        "optimizations": len(select(family="optimize")),
        "on_the_model": sum(
            bool(set(e["attaches"]) & {"weights", "architecture", "activations", "decoding", "objective"})
            for e in neuro
        ),
        "sources": len({s["url"] for e in rows for s in e["sources"]}),
        "by_family": {f: len(select(family=f)) for f in FAMILIES},
        "by_place": {p: len(select(place=p)) for p in PLACES},
        "by_template": {t: len(select(template=t)) for t in TEMPLATES},
        "by_maturity": {m: sum(e["maturity"] == m for e in neuro)
                        for m in ("established", "emerging", "research")},
    }


def one_line(e: dict) -> str:
    return f"{e['id']:<42} {FAMILIES[e['family']]:<20} {e['maturity']:<12} {e['name']}"


def full(e: dict) -> str:
    lines = [e["name"], "=" * len(e["name"]), "",
             f"id {e['id']}   family {FAMILIES[e['family']]}   template {e['template']}",
             f"acts on {', '.join(PLACES[p] for p in e['attaches'])}   state {e['maturity']}", ""]
    labels = {"simple": "In plain words", "what": "What it is", "how": "How it works", "needs": "What it needs",
              "gives": "What it produces", "why": "Why it helps", "example": "Example", "cost": "Cost",
              "ships": "To production", "limits": "When not to use it"}
    for key in TEXT:
        lines += [f"{labels[key]}: {' '.join(e[key].split())}", ""]
    lines += ["How to customize it:"] + [f"  - {' '.join(c.split())}" for c in e["customize"]] + [""]
    if e.get("see_also"):
        lines += ["Related: " + ", ".join(e["see_also"]), ""]
    lines += ["Sources:"] + [f"  {s['title']}  {s['url']}" for s in e["sources"]]
    return "\n".join(lines)


def index_table() -> str:
    """The reference table that the choose-capabilities skill reads."""
    c = counts()
    out = [
        "# Every method in the catalogue, on one table",
        "",
        "Generated from [docs/reference/capabilities.yaml](../../../docs/reference/capabilities.yaml) by",
        "`python -m lab.catalogue index`. Do not edit by hand.",
        "",
        f"{c['total']} methods: {c['neuro_symbolic']} neuro-symbolic, {c['universal']} universal, "
        f"{c['optimizations']} optimizations. The full entry for any id is in",
        f"[{DOCUMENT}](../../../{DOCUMENT}) or `python -m lab.catalogue show ID`.",
        "",
        "**These are descriptions, not working parts.** Nothing here is built, measured or proven in this lab.",
        "",
        "| id | Method | Family | Acts on | Template | State |",
        "|---|---|---|---|---|---|",
    ]
    for e in entries():
        out.append(
            f"| `{e['id']}` | {e['name'].replace('|', '/')} | {FAMILIES[e['family']]} | "
            f"{', '.join(PLACES[p] for p in e['attaches'])} | {e['template']} | {e['maturity']} |"
        )
    return "\n".join(out) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="lab.catalogue", description=__doc__.splitlines()[0])
    jobs = parser.add_subparsers(dest="job", required=True)
    listing = jobs.add_parser("list", help="every entry, one line each")
    for name, choices in (("family", FAMILIES), ("place", PLACES), ("template", TEMPLATES),
                          ("maturity", ("established", "emerging", "research"))):
        listing.add_argument(f"--{name}", choices=list(choices))
    listing.add_argument("--json", action="store_true")
    searching = jobs.add_parser("find", help="search names and definitions")
    searching.add_argument("words")
    searching.add_argument("--json", action="store_true")
    showing = jobs.add_parser("show", help="one entry in full")
    showing.add_argument("id")
    showing.add_argument("--json", action="store_true")
    jobs.add_parser("places", help="how many methods act on each place")
    jobs.add_parser("counts", help="how the catalogue is made up")
    jobs.add_parser("index", help="write the table for the choose-capabilities skill")
    args = parser.parse_args(argv)

    if not entries():
        print(f"The catalogue is not there: {FILE}", file=sys.stderr)
        return 1

    if args.job == "list":
        rows = select(args.family, args.place, args.template, args.maturity)
        print(json.dumps(rows, indent=2) if args.json else
              "\n".join(one_line(e) for e in rows) + f"\n{len(rows)} methods")
    elif args.job == "find":
        rows = find(args.words)
        print(json.dumps(rows, indent=2) if args.json else
              ("\n".join(one_line(e) for e in rows) + f"\n{len(rows)} methods" if rows else "nothing found"))
    elif args.job == "show":
        entry = by_id(args.id)
        if not entry:
            near = [e["id"] for e in find(args.id)][:5]
            print(f"No method has the id {args.id}." + (f" Did you mean: {', '.join(near)}" if near else ""),
                  file=sys.stderr)
            return 1
        print(json.dumps(entry, indent=2) if args.json else full(entry))
    elif args.job == "places":
        for key, label in PLACES.items():
            print(f"{label:<16} {len(select(place=key)):>4}")
    elif args.job == "counts":
        print(json.dumps(counts(), indent=2))
    elif args.job == "index":
        out = ROOT / ".agents" / "skills" / "choose-capabilities" / "every-method.md"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(index_table(), "utf8", newline="\n")
        print(f"{out.relative_to(ROOT)}: {counts()['total']} methods")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
