# Adding to the lab

Most new work needs no code. Try these first:

| You want | Do this |
|---|---|
| A new subject, rules, graph or question set | Add files to an experiment |
| To remember a method, tool or benchmark | Add a card to the [library](LIBRARY.md). By hand, with an AI, or from a table |
| A behavior you can describe in words | Add the capability **Your own instructions**. To reuse it, make a library card with that text as its `preset` |
| A behavior learned from examples | Add training examples and run QLoRA |

Write code only for something the lab cannot do yet.

## A new kind of capability

Add one file in `lab/extensions/`. It is loaded at start and then appears in the app, in tests and in the data brief.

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

- `self.files` holds the files by role. `self.settings` holds the settings.
- `case.text` is the question, `case.facts` its facts, `case.key` the expected answer. **Never put `case.key` in a prompt.**
- Add a test in `tests/`. Show that the plain model and the capability give different prompts.
- Add a card to the [library](LIBRARY.md) with `run: capability:definitions`. It says when to use it, what it needs and how to prove that it helps. An automatic test fails when a building block has no card.

## A new file type

Add one entry to `KINDS` in [resources.py](../lab/resources.py), with an example and a check. Then run `./start.sh formats docs`. An automatic test makes sure that every example passes its own check.

## A new pipeline

1. Write the operation in [operations.py](../lab/operations.py). It gets a loaded copy and saves a new folder. Never write to the parent.
2. Add its form in [pipelines.py](../lab/pipelines.py). Every field explains what it does, and what happens when it goes up or down.
3. Say which models can use it in [families.py](../lab/families.py).
4. Add a test with a tiny random model, like the ones in [test_training.py](../tests/test_training.py).
5. Add a card to the [library](LIBRARY.md) with `run: pipeline:NAME`.

## An experiment with its own Python

Use this only when files cannot describe how to ask or mark. Add a class in `lab/usecases/`, list it in `PLUGINS` in [usecases/\_\_init\_\_.py](../lab/usecases/__init__.py), and write its name as `plugin` in the experiment's `experiment.yaml`. [mentor.py](../lab/usecases/mentor.py) is the example.

## Before you finish

```bash
./start.sh check
```

If you changed how parts connect, update [ARCHITECTURE.md](ARCHITECTURE.md).
