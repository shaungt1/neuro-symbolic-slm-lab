# Neuro-symbolic techniques

Each technique can be switched on or off by itself, in Chat, in a benchmark, or on the command line. That is how you find out which one helps. The ideas are explained in [Applied Neurosymbolic Techniques](Applied-Neurosymbolic-Techniques.md). This page covers the code.

## What exists

| Id | Where it acts | What it does |
|---|---|---|
| `semantic_parsing` | Prompt | Defines each request field so wording becomes precise criteria |
| `knowledge_graph` | Prompt | Sends the same records as typed graph links |
| `multi_hop` | Prompt | Asks for one unbroken path from member to event to company |
| `rules` | Prompt | Gives the policy as an ordered procedure |
| `constrained_output` | Generation | Allows only valid answers that cite records in the case. Needs a GGUF model |
| `verification` | After the answer | Checks citations, evidence and policy with separate code |
| `symbolic_executor` | After the answer | Decides from the criteria the model extracted |
| `counterfactual` | Scoring | Marks a benchmark as a paired test. Pair scores appear whenever the data has pairs |

## Reading the results

- **The model's answer is never edited.** Verification adds a verdict beside it.
- **The executor is scored separately.** If "Decision with symbolic executor" is high and "Decision and reason" is low, the model understood the request but applied the rules badly.
- **Verification has a blind spot.** If the model misreads Germany as France and then reasons correctly about France, every check passes. Only the reviewed answer catches that.
- **Compare with ordinary software.** Benchmark the controls `rules` (perfect criteria, then code) and `keywords` (word matching, then code). A model that does not beat `keywords` has not earned its cost.

```bash
./start.sh benchmark run --model keywords --set mentor:development
```

## Adding a technique

Create a file in `lab/techniques/`. No other file needs to change. It appears in the API, Chat, Pipelines and benchmarks after a restart.

```python
from . import Technique, register


@register
class Definitions(Technique):
    id, name, order = "definitions", "Definitions first", 15
    summary = "Restates key terms before the records."

    def prompt(self, case):
        return "A mentor gives ongoing support. A consultant answers once."
```

| Hook | Return | Use it for |
|---|---|---|
| `facts(case)` | List of evidence lines, or `None` | Changing how records are presented |
| `prompt(case)` | Text, or `None` | Adding instructions |
| `after(case, prediction)` | Dictionary of findings | Checks. `prediction` is `None` when the answer was unusable |

`order` sets the position in the prompt. Set `runtime = "gguf"` if it needs llama.cpp.

## Adding a use case

Copy the shape of [generic.py](../lab/usecases/generic.py), which is the smallest one. A use case provides `splits()`, `scopes()`, `cases()` and `summarize()`. Each case provides `messages()` and `judge()`. Register it in [usecases/__init__.py](../lab/usecases/__init__.py). A technique that calls a mentor-specific method, such as `rules_text`, needs the same method on your new case.

Benchmarks pick up a new use case by themselves. The Chat switch currently offers the mentor use case only.
