# Adding to the lab

Most new work needs no code. Try these first:

| You want | Do this |
|---|---|
| A new subject, rules, graph or question set | Add files to an experiment |
| To remember a method, tool or benchmark | Add a card to the [library](LIBRARY.md). By hand, with an AI, or from a table |
| A behavior you can describe in words | Add the capability **Your own instructions**. To reuse it, make a library card with that text as its `preset` |
| A behavior learned from examples | Add training examples and run QLoRA |
| **Any other method, including one nobody has written up** | **Create it.** Capabilities tab → *Add a capability* → *Create your own* |

Write code only for something the lab cannot do yet.

## Defining a capability, without writing Python first

This is the usual way to add a neuro-symbolic method. Capabilities tab → **Add a capability**.

1. **Choose the kind of help.** The tabs are families, such as neuro-symbolic AI, knowledge or
   training. Each one shows first what works around the model, then what works inside it.
2. **Choose a method, or Create your own.** Describe what the model should be able to do and choose
   one of the eight kinds of work. The lab names the methods that could run it, each with the reason.
   When none fits, it makes a new method for this experiment. The 555 described methods are there too.
3. **Fill in the form.** It is the same form for everything: what it is, the files it reads, its
   properties, your own additions, training, and what to keep apart. Parts that do not apply are left
   out. Files can be made, drawn, drafted or brought in without leaving it.

Your own additions are fields, files, rules, steps and measurements. Each one has a switch. Switched
on, it is written into the question and the model reads it. Switched off, it is a note for people.

What the lab does with a new method depends on its shape:

| Shape | What happens |
|---|---|
| `context-provider`, `measure` | **The lab runs it from the definition.** No code at all |
| Any of the other thirteen | The lab writes `extensions/<name>.py` into your experiment, with your properties and files already wired, and the logic left for you |

A defined capability belongs to the experiment that defined it. No other experiment is offered it,
can name it, or can borrow it. Its owner can offer it to every experiment with the **switch on its
card**, which writes `templates/capabilities/<id>.yaml`. Switching it off takes it back. Files never
go along, and a program in `extensions/` has to be moved to `lab/extensions/` first.

An experiment also starts with **none** of the lab's shared methods. Choosing one for an experiment
is itself the act of handing it over, and it is written into that experiment's own `allowed` list, so
nothing is ever available without a record. `./start.sh experiment offers EXP-00X` does the same from
a terminal.

## A new kind of capability, written as code

Define it first, let the lab write the starter, then fill it in. Write a file from nothing only when
no shape fits at all.

Decide first **who owns it**. This is the most important choice in the lab, and it cannot be got wrong by accident.

| Where the file goes | Who sees it | Use it when |
|---|---|---|
| `experiments/EXP-00X/extensions/*.py` | **That experiment only.** Nothing else in the lab can see it, name it or copy it | Almost always. Start here. A method written for one use case stays in that use case |
| `lab/extensions/*.py` | **Every experiment** | Only once two or more experiments need the same mechanism, and you have proved it on one of them |

The file is the same either way. Put it in the experiment's folder, prove it there, and move it to `lab/extensions/` later if a second experiment needs it. Every new experiment is made with an `extensions/`, `plugins/` and `tests/` folder already in it, and a README that repeats this table. The experiment's own files are read again whenever they change, so you can edit one and see it in the app without restarting the lab. A file that will not load is reported on the experiment's page by name, never silently dropped.

An experiment may also narrow the shared set, so a new engineer sees five relevant methods instead of nineteen. Do it with `./start.sh experiment offers EXP-00X --only rules examples`; `--only` with nothing after it offers them all again. A kind the experiment already holds keeps working even after the list narrows; it just cannot be added again. The experiment's own kinds are always offered and are never on that list.

```python
"""Restates key terms before the question."""

from lab.capabilities import Bound, add, need


@add(
    "definitions",
    "Definitions first",
    "around",  # around, inside, both or measure
    "Explains the important words before the question.",
    "Adds the vocabulary to the prompt as plain sentences.",
    [need("words", "vocabulary", "The words and what they mean")],
    order=15,  # position in the prompt
    proof="Questions that people often misunderstand.",
)
class Definitions(Bound):
    def prompt(self, case):
        fields = self.files["words"]["fields"]
        return "\n".join(f"{name}: {f['description']}" for name, f in fields.items())
```

| Method | Return | Use it to |
|---|---|---|
| `facts(case)` | A list of lines, or `None` | Add evidence |
| `prompt(case)` | Text, or `None` | Add instructions |
| `schema(case)` | A JSON Schema | Limit what may be written. Set `stage="generation", runtime="gguf"` |
| `after(case, prediction)` | A dictionary | Check the answer. Never change it. Set `stage="verification"` |

- `self.files` holds the files by role, already parsed: rows as a list of dictionaries, JSON and
  YAML as the object they hold, everything else as text. A file of a shape the lab does not know is
  added as **Other data** and read the same way, so your own code can bring its own format.
- `case.text` is the question, `case.facts` its facts, `case.key` the expected answer. **Never put `case.key` in a prompt.**
- Add a test next to it. An experiment's own test goes in `experiments/EXP-00X/tests/`, which `./start.sh check` runs with the rest. Show that the plain model and the capability give different prompts.
- Add a card to the [library](LIBRARY.md) with `run: capability:definitions`. It says when to use it, what it needs and how to prove that it helps. An automatic test fails when a building block has no card.

## A new file type

Add one entry to `KINDS` in [resources.py](../lab/resources.py), with an example and a check. Then run `./start.sh formats docs`. An automatic test makes sure that every example passes its own check.

## A new pipeline

1. Write the operation in [operations.py](../lab/operations.py). It gets a loaded copy and saves a new folder. Never write to the parent.
2. Add its form in [pipelines.py](../lab/pipelines.py). Every field explains what it does, and what happens when it goes up or down.
3. Say which models can use it in [families.py](../lab/families.py).
4. Add a test with a tiny random model, like the ones in [test_training.py](../tests/test_training.py).
5. Add a card to the [library](LIBRARY.md) with `run: pipeline:NAME`.

## An experiment that asks and grades in its own way

Use this only when files cannot describe how to ask or grade: a use case with its own records, its own answer schema or its own rules.

1. Write `experiments/EXP-00X/plugins/<name>.py`. End it with `TASK = YourClass`.
2. Choose it on the experiment's **Capabilities** tab, under *How it asks and grades*. From a
   terminal: `./start.sh experiment plugin EXP-00X <name>`, or with no name to see what there is.
   Choosing *The lab's own task* again, or `plugin EXP-00X none`, puts it back.

That is all. The lab loads it from the experiment folder, and no other experiment can see it.

```python
"""Rows of our own, and software that answers them without a model."""

from lab.tasks import ExperimentTask, Question


class Measurements(ExperimentTask):
    def __init__(self, folder, experiment):
        super().__init__(experiment)
        self.home = folder

    def splits(self):  # What can be tested. Here: every table, not every question set.
        return [r.id for r in self.experiment.of("table")]

    def cases(self, key, allow_draft=False):
        own = self.for_set(key)
        return [Question(dict(id=r["id"], prompt=r["question"], answer=f"{r['value']} {r['unit']}",
                              facts=dict(quantity=r["quantity"])), own)
                for r in self.read(key)]

    def controls(self):  # Something for the model to beat.
        return {**super().controls(), "table": "Straight from the table, no model"}

    def control(self, name, case):
        return str(case.key) if name == "table" else super().control(name, case)

    def check(self):  # What ./start.sh data check reports, on top of the usual checks.
        lines, ok = super().check()
        for r in self.experiment.of("table"):
            lines.append(f"{r.id}: {len(self.read(r.id))} measurements")
        return lines, ok


TASK = Measurements
```

[mentor.py](../experiments/exp-000-compression-and-first-checks/plugins/mentor.py) is the large worked example: its own records, its own answer schema and its own rules.

The class takes `(folder, experiment)` and answers the same questions as [tasks.py](../lab/tasks.py). Override only what differs; the rest is inherited behaviour the lab already has:

| Hook | The lab asks it for | Leave it alone unless |
|---|---|---|
| `techniques()` | the capabilities that are ready | your records are not typed files |
| `cases(set)` / `adhoc(...)` | the questions to ask | the same |
| `splits()` / `scopes()` | what can be tested, and over what | the same |
| `controls()` / `control(name, case)` | software that answers without a model, so the model has something to beat | you have a rule engine of your own |
| `graphs()` / `graph(id)` | graphs it can draw that are not files | you build a graph from records |
| `check()` | what `./start.sh data check` reports | you have records the lab cannot read |
| `rows_for_training(set)` | prompt/answer rows for the training pipelines | your answers are not plain text |
| `summarize(rows)` | measures beyond accuracy | you want measures of your own |

**The lab never asks which plug-in an experiment uses.** It asks the task. A test fails if shared code ever compares `experiment.plugin` to a name again, because that is how one use case leaked into the whole app before.

## Before you finish

```bash
./start.sh check
```

If you changed how parts connect, update [ARCHITECTURE.md](ARCHITECTURE.md).
