# The vision of the NeuroSLM Lab

**A surgical toolkit for language models.** One place where an engineer or AI scientist can open a model, see every part of it, change it on purpose, add neuro-symbolic abilities to it, make it small and fast, and prove with numbers whether the change helped.

This folder holds the whole vision:

| Page | What it answers |
|---|---|
| **This page** | What the lab should be, and how its parts belong together |
| [Checklist](CHECKLIST.md) | Every part of the vision, and whether it exists today |
| [Roadmap](ROADMAP.md) | What comes next, in which order, and when a step is done |
| [Data, scoring and library gaps](gaps-data-and-scoring.md) | The same check in depth for data and tests |
| [Enterprise standards](ENTERPRISE.md) | Security, supply chain, governance and accessibility, compared with published standards |
| [Heavy work in the cloud](CLOUD.md) | When this computer is too small, what to rent, and what it costs |

## Why it exists

Small language models run on hardware you own. They are private, cheap and fast, but weaker than large ones. The lab tests one idea: **a small model plus the right symbolic parts can do a narrow job as well as a much larger model.** Symbolic parts are things like a knowledge graph, rules, an ontology, checks and fixed answer formats.

That can only be shown by careful comparison. So every tool here ends in a test, and every test starts with the plain model.

## What the lab must do

1. **Work on any model.** Any open model, any common file format, original or compressed.
2. **Show the inside.** Every layer visible, with what it costs and what happens without it.
3. **Change anything, safely.** Remove, reorder, copy, prune, train, combine, compress. The original is never touched.
4. **Add abilities.** Before the answer, during it, after it, or inside the weights.
5. **Prove it.** Same questions, one change at a time, targets written down first.
6. **Keep everything apart.** Each experiment has its own data, models, documents and results.
7. **Be reachable four ways.** By hand in the app, with an AI inside the app, with an AI outside it, and with an agent in the code editor.
8. **Keep growing.** New methods, tools and measures are added as cards, not as rewrites.
9. **Stay private.** It runs on this computer. Anything that leaves it is a choice you make.

## How the parts belong together

```mermaid
flowchart LR
  subgraph Start["Start screen"]
    A["Create an experiment"]
    B["Chat with a model"]
    C["Visualize a model"]
    D["Load a model"]
  end
  Store["Original models<br/>one shared store, never changed"]
  subgraph Exp["One experiment"]
    Plan["Question, targets, plan"]
    Data["Data, documents,<br/>graphs, rules"]
    Copy["Changed copies"]
    Proof["Tests and verdicts"]
  end
  Lib["Library<br/>methods, tools, measures"]
  D --> Store
  A --> Plan
  Store -- "copy" --> Copy
  C -- "design a change" --> Copy
  Plan --> Data --> Proof
  Copy --> Proof
  B -- "quick checks" --> Proof
  Lib -- "what fits this model" --> Copy
  Lib -- "abilities" --> Data
  Proof -- "what worked" --> Lib
```

## The loop every experiment follows

| Step | Question | Where in the app |
|---|---|---|
| 1. Ask | What should be better, by how much, and what must not get worse? | Create an experiment |
| 2. Gather | Which model, data, documents and rules does that need? | Experiment, Models |
| 3. Measure the plain model | Can it do the job already? | Benchmarks |
| 4. Change one thing | One ability, one training run or one compression | Visualizer, Pipelines, Library |
| 5. Check the change | Is the new copy sound? | Checks of the copy |
| 6. Compare | Better, worse, or too few questions to tell? | Benchmarks, verdict |
| 7. Keep what was learned | What worked, for which model, and what did not? | Library |

## The four ways to change a model

| | What it means | Examples in the lab |
|---|---|---|
| **Around the model** | The weights stay as they are | Knowledge graph, document lookup, rules in the prompt, fixed answer format, majority vote, checking and trying again |
| **Inside the weights** | It learns or is rebuilt | LoRA, QLoRA, DoRA, full training, distillation, learning from preferences, combining into experts, averaging |
| **Smaller** | Parts are removed or stored in fewer bits | Pruning, removing layers, removing experts, 21 file formats |
| **Faster** | Same answers in less time | Four answers at once, smaller history, guessing ahead from the text |

## What it will not become

- **A training system for large models from nothing.** It adapts models that exist.
- **A service for many users.** It is a workbench for one engineer on one computer. Accounts and permissions would be a different product.
- **A place that claims results it did not measure.** No made-up scores, sources or reviewers.

## Your own first experiment

**Neuro symbolic SLM experiment number 1** is prepared outside the lab and has not been added, built or run. It waits for its owner. The lab was built so that it can be added like any other experiment.
