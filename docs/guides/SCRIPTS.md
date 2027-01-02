# Writing a script for one experiment

This is for an agent or a person writing a script that belongs to one experiment. The lab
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

## Where it runs, and what is there

| Folder | What is in it |
|---|---|
| `scripts/` | This experiment's own code. A script runs with the experiment folder as its working directory, so `scripts/mine.py` writes to `data/out.jsonl` as `data/out.jsonl`. |
| `data/` | Questions, answers, records, rules and graphs. A file written here joins the experiment. |
| `documents/` | Papers and notes kept for a person to read. They do not enter a prompt. |
| `knowledge/` | Knowledge graphs and ontologies. |
| `prompts/` | The instruction sent with every question. |
| `extensions/` | Capabilities this experiment wrote for itself. Loaded by the lab, not run by a script. |
| `plugins/` | How this experiment asks its questions and marks its answers. |
| `runs/` | What the lab writes: the answers and scores of every test. A script reads these and never writes them. |
| `experiment.yaml` | The definition. Change it through the lab's addresses, never by writing the file. |

### The kinds of file an experiment holds

Every file of an experiment has a kind, and the kind decides what the lab does with it. A script that writes one of these writes it into the folder named here, in the shape named here.

| Kind | What it is | Folder | Endings | Shape |
|---|---|---|---|---|
| `calibration` | Typical prompts, without answers. Pruning and quantization watch which parts they use. | `data/` | `.jsonl`, `.json`, `.csv` | One JSON object per line. |
| `checks` | Tests that code runs on every answer. They never change the answer. | `knowledge/` | `.json`, `.yaml`, `.yml` | One JSON object with a list of checks. |
| `document` | Papers, briefs and notes. Text and Markdown can also be searched by a capability. | `documents/` | `.md`, `.txt`, `.pdf`, `.docx`, `.pptx`, `.xlsx`, `.html`, `.png`, `.jpg`, `.jpeg`, `.webp`, `.json`, `.yaml`, `.yml`, `.csv`, `.sql`, `.sqlite`, `.zip` | Any document. |
| `examples` | A few solved examples placed in the prompt to show the model the pattern. | `data/` | `.jsonl`, `.json`, `.csv` | One JSON object per line. |
| `graph` | Things and the links between them, as facts the model can use. | `knowledge/` | `.json`, `.graphml`, `.csv` | One JSON object with nodes and edges. GraphML also works, and so does a CSV of links with the columns source, relation, target. |
| `graphs` | One small graph for every question, when each question has records of its own. | `knowledge/` | `.json` | One JSON object. Each name is the id of a question, and its value is a graph with nodes and edges. |
| `ontology` | The kinds of things in a graph and which links may join them. Graphs are checked against it. | `knowledge/` | `.json`, `.yaml`, `.yml` | One JSON object with kinds and relations. |
| `other` | Data in a form of its own, read by code you wrote for one experiment. The lab keeps it and shows it, but does not check what is inside. | `data/` | `.json`, `.jsonl`, `.yaml`, `.yml`, `.csv`, `.txt`, `.sql` | Any text data. |
| `preferences` | Two answers to the same question, one better than the other. Needed for learning from preferences. | `data/` | `.jsonl`, `.json`, `.csv` | One JSON object per line. CSV with the same column names also works. |
| `prompt` | Instructions or a saved prompt. | `prompts/` | `.txt`, `.md` | Plain text or Markdown. |
| `questions` | Questions with the right answers. Every score comes from one of these. | `data/` | `.jsonl`, `.json`, `.csv` | One JSON object per line. CSV with the same column names also works. |
| `rules` | The policy as an ordered list. The first rule that applies decides. | `knowledge/` | `.json`, `.yaml`, `.yml` | One JSON object. Each condition has a field, a test and a value. |
| `schema` | A JSON Schema. The model can only write answers that fit it (GGUF models). | `knowledge/` | `.json` | A JSON Schema whose top level is an object. |
| `table` | Source records. A place to keep the facts your questions and graph came from. | `data/` | `.csv` | CSV with a header row, saved as UTF-8. |
| `training` | Examples that teach the model. Needed for LoRA, QLoRA, DoRA, full tuning and distillation. | `data/` | `.jsonl`, `.json`, `.csv` | One JSON object per line. CSV with the same column names also works. |
| `vocabulary` | What each field in a request means, so different wording leads to the same value. | `knowledge/` | `.json`, `.yaml`, `.yml` | One JSON object. |

## What the lab does with what it prints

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


## Reaching the lab from a script

A script cannot import the lab, but the lab is listening, and every address in
[the API reference](API.md) is open to it:

```python
import json, urllib.request

def lab(path, body=None, method="GET"):
    """One call to the lab running on this computer."""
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

## What a script must not do

These are the lab's rules, and a script is not outside them.

- **Never change anything in `models/`.** Originals are read and never written. Write a new copy
  into the experiment instead.
- **Never write a key or anything personal** into a file, a log or the output. An experiment marked
  as staying on this computer stays on it, and a script must not send anything from it anywhere.
- **Never invent a number.** A script that estimates something says that it estimated it.
- **Never write test answers into training data.** If a script builds training examples, it takes
  them from the training split and nowhere else.

---

Generated by `./start.sh manual` from the code this describes. Do not edit it by hand.
