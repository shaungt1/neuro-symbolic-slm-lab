# Plan 4: what we should build

**Proposal for your decision.** 30 December 2026. It sums up [the modular system](1-MODULAR-SYSTEM.md), [the catalogue](2-CAPABILITY-CATALOGUE.md) and [the repair](3-REPAIR-PLAN.md).

## The goal it is measured against

> An expert laboratory for AI engineers, scientists and architects. They take any model, up to frontier size, open it, change it, and add neuro-symbolic capabilities **to the model itself**, so that it gives production results for any use case they define. They build, train, test and compare it here, report the results for academic and enterprise research, then package it and use it in production pipelines outside this tool.

## The recommendation

**Build the modular system. Use the whole catalogue as its documentation and its recipes. Write a method only when an experiment needs it.**

1. **Delete** the 14 built-in methods and all use-case code from the app.
2. **Build** the small core with 15 templates, and prove it with three unlike use cases before any page is built on it.
3. **Import** all catalogue entries as documentation, so that every method can be read, compared and chosen from the first day, also when its code does not exist yet. The app says clearly which is which.
4. **Write methods on demand,** in the experiment that needs them. If one turns out to be good, you make it universal.
5. **Start with the five universal methods,** because every experiment needs them as the baseline.

## Both ways compared

| | A. Ready-made: build the whole catalogue | B. Modular: templates, parts, recipes | Recommended: B, with A as its library |
|---|---|---|---|
| A use case nobody thought of | Only if a method happens to fit | Yes. You add what is missing in its own folder | Yes |
| Your own data shape and properties | Each method needs its own change | Same way for every method | Same way for every method |
| Choice on the first day | Very large | Small | **All of it documented**, a few with code |
| Capabilities in the model itself | Possible, one by one | Possible, by template | Possible, by template |
| An experiment shows only its own | Needs plan 1 anyway | Yes | Yes |
| To production | Each method on its own | One way for all | One way for all |
| Speed | Depends on each method | One run system, every method measured | One run system, every method measured |
| Upkeep | Very high | Low: only what is used | Low: only what is used |
| Main risk | Large, rigid and never finished. The same mistake as now | A contract that does not fit | Lowered by the trial in step 2 |

**A without B repeats today's mistake on a larger scale. B without A leaves you with an empty workshop and no manual.** Together they do what you described: start from a clean slate, choose or define a capability, shape it for the use case, and share it only if you want to.

## What it looks like when it works

1. You open experiment 45. It shows its use case and what you put into it, and nothing else.
2. You describe a new capability. The lab suggests recipes from the catalogue, with one click to the explanation of each.
3. You connect your data. You add properties that no one has ever used before.
4. One step does not fit. You or an agent write your own part in this experiment's folder, from a template.
5. You choose where it acts: beside the model, while it writes, trained into it, or as a new layer. The lab compares them with the unchanged model on the same questions.
6. You package the best one. It runs in your pipeline without the lab and gives the same answers.
7. You switch sharing on for the part, for two other experiments, or for all.

## Is this the right plan? The same gate, applied to it

| Question | Answer |
|---|---|
| **Goal** | Serves all 17 requirements. The strongest changes are requirement 1.3, capabilities in the model, and requirement 1.4, leaving the lab |
| **What it does not solve** | Models larger than your memory still need rented computers. Closed models cannot be opened. Whether a method helps is only known after a test |
| **Modular** | The app contains no method, no use case and no fixed list |
| **Separate** | The server refuses what is not assigned |
| **Cost** | Handing work to a separate process took 36 µs here. The design keeps work for every token inside the model process |
| **Tried** | Two unlike use cases on one core, and one generic tool on five kinds of tiny models. **Only throwaway scripts, without a real model** |
| **Weakest point** | The contract of the templates. That is why step 2 comes before everything else and ends with your approval |

## What I need from you

| # | Decision | My suggestion |
|---|---|---|
| 1 | Which way: A, B, or B with A as its library? | B with A as its library |
| 2 | May I delete the 14 methods and the mentor code from the app, after marking the present state in Git? The old results stay readable | Yes. It is step 1 |
| 3 | Which three use cases should prove the contract? | Turbine failures, drug interactions and tender documents, with made-up data. Or name your own. Your experiment number 1 stays untouched |
| 4 | Which model for the trial? | SmolLM2-135M, small enough for training and new layers on your card |
| 5 | May the trial train that small model? | Yes, only that one. Otherwise nobody can show that a capability can go into a model |

**Until you decide, nothing in the app is changed.**
