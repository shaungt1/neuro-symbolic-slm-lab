"""The reference for somebody — or something — writing a script that belongs to one experiment.

An experiment may need code that belongs to nobody else. The lab runs it from the experiment's own
`scripts/` folder, and the one thing a writer has to understand is that it runs **isolated**: the
lab is not importable from inside it. So the reference a script needs is not a list of the lab's
classes. It is: where it runs, what it will find there, what shape each of those files is in, what
its output means, and how to reach the lab if it needs to.

Everything here that could drift is read from the code — the kinds of file an experiment holds,
the folders it keeps them in, the limits a run is held to — so the guide cannot quietly stop being
true. The prose around them is written once.
"""

from .paths import ROOT

FILE = ROOT / "docs" / "guides" / "SCRIPTS.md"

INTRO = """This is for an agent or a person writing a script that belongs to one experiment. The lab
keeps such scripts in that experiment's `scripts/` folder, runs them on purpose, and reads the
experiment's files again afterwards.

**A script runs isolated.** It is started with `python -I`, so it cannot import `lab`, and it
cannot import whatever happens to sit in the current directory either. It is an ordinary Python
program. Everything it needs, it reads from files or asks the lab for over HTTP.

**It runs with the experiment's folder as its working directory.** A relative path therefore names
something of that experiment, and nothing of the lab or of another experiment. A name with a
slash, a name starting with a dot, and any path climbing out of the folder are refused before the
script starts.

**Nothing runs it by itself.** Not a page load, not a test, not opening the experiment. It runs
when somebody presses the button or calls the address, and never otherwise.
"""

OUTPUT = """## What the lab does with what it prints

Everything the script writes, to its output and to its error stream, is kept and shown — whether
it succeeded or not, and including the last part of the output of a script that had to be stopped.
There is no special line the lab looks for: write for somebody reading a log.

What the lab reads rather than only shows:

- **The exit code.** Nought is success. Anything else is a failure, and the error stream is shown
  as the reason.
- **How long it took.**
- **Which of the experiment's files changed.** Afterwards the lab reads the experiment's files
  again and lists the ones that are new or different, because the point of most of these scripts
  is to produce one. A file the script writes into `data/` appears in the experiment without
  anybody adding it.

"""

REACHING = """## Reaching the lab from a script

A script cannot import the lab, but the lab is listening, and every address in
[the API reference](API.md) is open to it:

```python
import json, urllib.request

def lab(path, body=None, method="GET"):
    \"\"\"One call to the lab running on this computer.\"\"\"
    url = "http://127.0.0.1:8000/api/" + path.lstrip("/")
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=30) as answer:
        return json.load(answer)

key = "EXP-001"
print(lab(f"experiments/{key}")["experiment"]["name"])
lab(f"experiments/{key}/notes", {"text": "The script ran and found 12 gaps.", "by": "a script"}, "POST")
```

Use the port in `LAB_API_PORT` if it is set. A script that only reads and writes files of its own
experiment does not need this at all, and is simpler for not using it.
"""

RULES = """## What a script must not do

These are the lab's rules, and a script is not outside them.

- **Never change anything in `models/`.** Originals are read and never written. Write a new copy
  into the experiment instead.
- **Never write a key or anything personal** into a file, a log or the output. An experiment marked
  as staying on this computer stays on it, and a script must not send anything from it anywhere.
- **Never invent a number.** A script that estimates something says that it estimated it.
- **Never write test answers into training data.** If a script builds training examples, it takes
  them from the training split and nowhere else.
"""


# What each folder of an experiment is for. The set of them is read below from the kinds of file
# the lab knows; these are the words for the ones a script writer meets.
ABOUT = {
    "data": "Questions, answers, records, rules and graphs. A file written here joins the experiment.",
    "documents": "Papers and notes kept for a person to read. They do not enter a prompt.",
    "knowledge": "Knowledge graphs and ontologies.",
    "prompts": "The instruction sent with every question.",
}


def layout():
    """The folders of an experiment: the ones files are kept in, and the ones the lab writes."""
    from . import resources

    rows = [("scripts/", "This experiment's own code. A script runs with the experiment folder as its "
                         "working directory, so `scripts/mine.py` writes to `data/out.jsonl` as `data/out.jsonl`.")]
    for name in sorted({v["folder"] for v in resources.KINDS.values()}):
        rows.append((name + "/", ABOUT.get(name, "Files of this experiment.")))
    rows += [
        ("extensions/", "Capabilities this experiment wrote for itself. Loaded by the lab, not run by a script."),
        ("plugins/", "How this experiment asks its questions and marks its answers."),
        ("runs/", "What the lab writes: the answers and scores of every test. A script reads these and never writes them."),
        ("experiment.yaml", "The definition. Change it through the lab's addresses, never by writing the file."),
    ]
    return rows


def kinds():
    """Every kind of file an experiment can hold: what it is, where it goes and what shape it is in."""
    from . import resources

    return [(k, v["what"], v["folder"], ", ".join(f"`{e}`" for e in v["extensions"]), v.get("shape", ""))
            for k, v in sorted(resources.KINDS.items())]  # fmt: skip


def document():
    out = ["# Writing a script for one experiment", "", INTRO, "## Where it runs, and what is there", ""]
    rows = layout()
    if rows:
        out += ["| Folder | What is in it |", "|---|---|"]
        out += [f"| `{name}` | {what} |" for name, what in rows]
        out += [""]
    found = kinds()
    if found:
        out += ["### The kinds of file an experiment holds", "",
                "Every file of an experiment has a kind, and the kind decides what the lab does with it. A "
                "script that writes one of these writes it into the folder named here, in the shape named here.", "",
                "| Kind | What it is | Folder | Endings | Shape |", "|---|---|---|---|---|"]
        out += [f"| `{k}` | {what} | `{folder}/` | {ends} | {shape} |" for k, what, folder, ends, shape in found]
        out += [""]
    out += [OUTPUT, REACHING, RULES]
    out += ["---", "",
            "Generated by `./start.sh manual` from the code this describes. Do not edit it by hand.", ""]
    return "\n".join(out)


def write():
    FILE.parent.mkdir(parents=True, exist_ok=True)
    FILE.write_text(document(), "utf8")
    return FILE
