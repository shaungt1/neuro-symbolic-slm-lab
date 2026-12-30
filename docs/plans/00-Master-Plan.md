# Master plan: a surgical lab for language models

29 December 2026. **This is a plan. Nothing in it is built unless it says "today".**

This is the main plan. It replaces the order of work in the [workbench roadmap](03-Browser-Model-Workbench-Roadmap.md), which stays as the record of what was tested on models. It builds on the [experiment platform proposal](04-experiment-platform-proposal.md), which defines the experiment folder, naming and success rules.

The [library, testing and reports proposal](05-library-testing-and-reports.md) works out sections 6 to 8 in detail.

**Contents**

1. [The short version](#1-the-short-version)
2. [Where we are](#2-where-we-are)
3. [How the system fits together](#3-how-the-system-fits-together)
4. [The standard objects](#4-the-standard-objects)
5. [Reusing the mentor data](#5-reusing-the-mentor-data)
6. [The six capabilities, and adding more](#6-the-six-capabilities-and-adding-more)
7. [Testing one, several or all](#7-testing-one-several-or-all)
8. [Operations on the model](#8-operations-on-the-model)
9. [The surgery room](#9-the-surgery-room)
10. [Running, tracking and two-way signals](#10-running-tracking-and-two-way-signals)
11. [Storage and SQLite](#11-storage-and-sqlite)
12. [The interface](#12-the-interface)
13. [Getting help from an AI](#13-getting-help-from-an-ai)
14. [Production standard](#14-production-standard)
15. [Order of work](#15-order-of-work)
16. [Decisions and risks](#16-decisions-and-risks)
17. [What was tested](#17-what-was-tested)

Appendices: [A. The mentor subject as data](#appendix-a-the-mentor-subject-as-data) · [B. The brief for an outside AI](#appendix-b-the-brief-for-an-outside-ai)

---

## 1. The short version

The lab should let you pick a model, change it or add something around it, and prove whether that helped. Everything belongs to an experiment, and originals are never changed.

**Three things can be done to a model:**

| Kind | Examples | Result |
|---|---|---|
| **Change the model** | Prune, quantize, train, merge | A new model. The original is untouched |
| **Change how it runs** | Cache, memory, batching | A setting. No new model |
| **Add something around it** | Knowledge, rules, checks | A capability that can be switched on and tested |

**The main finding.** Your mentor data does not need its own special code. I described it as plain data (tables, links, rules) and ran it through a small general engine that knows nothing about mentors. It reproduced **all 244 answers and all 244 graphs**. The same engine then ran a made-up second subject, equipment loans, with no new code.

So a future experiment of this type can be added by supplying files, not by writing a program.

**Build first:** the experiment core, then the general data format, then measurement. The interface and surgery room depend on those.

---

## 2. Where we are

### The two experiments

| | Experiment 0: compression | Experiment 1: neuro-symbolic small model |
|---|---|---|
| **Done** | 12B, E4B and E2B compressed to 4-bit. Eight benchmark runs | 244 cases, 122 pairs, graphs, rules, checker and guide |
| **Shows** | The pipelines work | Nothing yet. No model has been scored on this data |
| **Missing** | Baselines for the original 12B and E2B, and more than four questions | Independent review: 0 of 240 answers are approved |

### What the lab can and cannot do

| Area | Today | Gap |
|---|---|---|
| Running models | PyTorch and llama.cpp, one model loaded at a time | Two loaded together, any model family |
| Changing models | 12 pipelines | Nested settings, queue, chained steps, finer control |
| Capabilities | 8 switches | They only work with mentor data |
| Comparing | Two models in Chat, up to eight benchmark runs | Chat cannot compare the same model with and without capabilities |
| Data | Files copied in by hand | Upload, checks, review and versions |
| Knowledge graphs | A demo graph and the mentor graphs, view only | Your own graphs, editing, versions |
| Seeing inside | Layer sizes, tensor lists, view-only graph | Behavior inside the layers, and editing |
| Experiments | A page that lists past chats | The experiment itself |

---

## 3. How the system fits together

```mermaid
flowchart TD
  UI["Browser"] --> C["Controllers: receive a request and check it"]
  AG["Agents and command line"] --> C
  C --> S["Services: decide what should happen"]
  S --> Q["Queue"]
  Q --> H["Handlers: do one job, such as prune or benchmark"]
  H --> P["Plug-ins: capabilities and operations"]
  H --> E["Engines: PyTorch, llama.cpp, ONNX export"]
  H -. "events" .-> S
  S -. "live updates" .-> UI
  S --> F[("Experiment files")]
  S --> D[("SQLite index")]
```

| Layer | Job | Rule |
|---|---|---|
| **Controllers** | Receive requests from the browser, agents or command line | No model code here |
| **Services** | Experiments, data, knowledge, models, runs, reports, assistance | The only layer that writes records |
| **Handlers** | One job each, in a separate process | Must report progress and accept a stop signal |
| **Plug-ins** | One capability or operation each | Described by a card (section 4). Added without editing other files |
| **Engines** | Load and run models | Know nothing about experiments |
| **Resources** | Models, data, graphs, prompts | Have versions. Never edited in place once used |

**Why this matters to you:** quantizing is written once. Experiments 0, 1 and 50 all call the same code with different settings. The browser and an agent also use the same path, so they cannot give different results.

### What moves

| Today | Becomes |
|---|---|
| `lab/api.py`, one file | One controller per area, same addresses kept |
| `lab/jobs.py` | Queue, events and stop, pause and resume |
| `lab/pipelines.py` and `lab/experiment.py` | One operation plug-in per pipeline |
| `lab/techniques/` | Capability plug-ins with cards. The current plug-in system is kept and extended |
| `lab/usecases/mentor.py` | The general engine plus a mentor data pack |
| `lab/benchmark.py` | The measurement service. Its saved format is kept |

Each move is one small change with the existing tests passing before and after.

---

## 4. The standard objects

Consistency comes from a short list of objects. Each has one definition in Python, which produces its JSON Schema. The form in the browser, the JSON editor, the file check and the instructions for an AI are all made from that schema, so they cannot disagree.

| Object | Answers the question | Written by |
|---|---|---|
| **Experiment** | What are we trying to find out? | You, in the browser |
| **Model** | What is this, and what was it made from? | The lab |
| **Pack** | What are the facts, links, rules and allowed words of this subject? | You or an AI, then checked |
| **Dataset** | Which questions and answers, for which purpose, reviewed by whom? | You or an AI, then reviewed |
| **Capability** | What behavior is added, what does it need, how is it tested? | A developer or agent |
| **Operation** | What change is made, with what settings and limits? | A developer or agent |
| **Recipe** | Which steps, in what order? | You, in the browser |
| **Run** | What exactly happened? | The lab |
| **Finding** | For one question and one check: expected, observed, result | The lab |
| **Report** | What do we conclude, from which runs? | The lab. You add the decision |

Rules for all of them:

- Every object has an `id`, a `type` and a format version. Old versions stay readable.
- Unknown fields are refused, so a typing mistake cannot be silently ignored.
- An object used by a run is frozen. A change creates a new version.
- No object can contain a command or a path outside the lab.

### Borrowing between experiments

Experiment 2 can link to experiment 1's pack, dataset, model or recipe. It links to an exact version, so later edits cannot change old results. The lab refuses to train on any question that a linked experiment uses for testing.

### The capability card

This extends the manifest in the [platform proposal](04-experiment-platform-proposal.md#6-capabilities-a-list-you-can-add-to) with routes, controls and findings.

```yaml
type: capability
format: 1
id: rules
name: Symbolic rule reasoning
family: reasoning
version: 1
purpose: Apply the current policy in the agreed order and give the right reason.
routes:                      # ways to provide it. Each can be tested alone
  prompt: {handler: rules_prompt}
  software: {handler: rules_engine, after_answer: true}
  training: {needs_dataset: train, approved_only: true}
needs:
  - {object: pack, part: rules}
  - {object: dataset, purpose: development, minimum: 20}
settings:
  show_order: {type: boolean, default: true}
findings: [decision, reason, policy_followed]
measures: [decision_accuracy, reason_accuracy, boundary_accuracy, false_approvals]
controls: [without_capability, software_only, wrong_rules]
works_with: [pytorch, gguf]
limits: One subject per question. No arithmetic beyond comparisons.
```

An operation card has the same shape. It replaces `routes` with `changes_model`, and adds `supports` (model families and formats) and `estimate` (size, memory and disk).

---

## 5. Reusing the mentor data

The package in `.admin-local/neurosymbolic-slm-experment-1/mentor-data/` is well designed. It separates facts from intended meanings, hides answers from the model, checks itself with damaged answers, and refuses to release unreviewed data. **Those ideas should become standard for every experiment.**

What ties it to one subject is the detail inside: field names, two services, two industries, two countries and fixed file sizes.

### What each file becomes

| File | What it does | Plan |
|---|---|---|
| `contract.py` | Defines a valid answer | **Generalize.** The answer format is generated from the pack |
| `check_records.py` | Checks every complete record | **Generalize.** One checker driven by the pack. Runs on every upload |
| `pipeline.py` | Builds the database, graphs, model input and expected answers | **Split up.** See below |
| `manage.py` | Check, show, release and teacher check | **Generalize.** Becomes the Data page: Check, Preview, Release |
| `audit_run.py` | Recalculates a report from the raw answers | **Generalize.** Every report is recalculated before it is shown |
| `check_tokens.py` | Measures question and answer lengths | **Generalize.** Shown for any dataset and chosen model |
| `test_data.py` | Tests the package | **Keep and copy the pattern.** Every pack ships with its own tests |
| `synthesize.py` | Writes fictional cases in pairs that differ by one thing | **Split.** The "change one thing" method becomes general. The mentor wording stays with experiment 1 |
| `schema.sql` | Fact tables with strict checks | **Generate from the pack.** The original stays with experiment 1 |
| `ontology.json` | Kinds, links and allowed words | **Becomes part of the pack** |
| `prompt.txt` | Task instructions | **Keep as version 1.** See the decision on the plain baseline in section 16 |
| `source/`, `seed/`, `build/` | Facts, cases, graphs, keys | **Import unchanged** as `mentor`, version 1 |
| `build/checks/verifier.jsonl` | 32 answers, 28 deliberately broken | **Keep.** Every pack gets its own set, made automatically |
| `build/review/` | Blind sheet and approval sheet | **Generalize.** Becomes the review screen |
| `companion/` model kit | Separate training and pruning runner | **Do not merge.** The lab already covers this work. Keep it as a reference |

### Splitting `pipeline.py`

| Functions | New home | Reusable? |
|---|---|---|
| `check`, `sha`, `digest`, `save`, `unique` | Shared helpers | Yes, as they are |
| `database`, `fetch` | Pack loader | After reading tables from the pack |
| `graph`, `validate`, `scope`, `project`, `same` | Knowledge service | After reading kinds and links from the pack |
| `gold` | Rule engine | After reading rules from the pack. **Tested: 244 of 244** |
| `independent` | A second opinion on the answers | Keep the original for experiment 1. A new pack needs its own second check |
| `verify_reply` | Verification capability | Yes. Extend it to record every check, not only the first failure |
| `challenges` | Checker self-test | Yes, driven by the answer format |
| `changed` | Pair checker | Almost as it is |
| `build` | Dataset release service | After removing fixed sizes |

### Problems to fix while adapting

| Found by running a copy | Effect | Fix |
|---|---|---|
| A rebuild on Windows writes different line endings in 22 files. It also writes `\` in the manifest's paths | Same content, different fingerprints. Two computers cannot agree that the data matches | Always write `\n` and `/` |
| Scripts only run from their own folder | Another program cannot call them | Pass folders in explicitly |
| Text files are read without naming the encoding | Accented names could be misread on Windows | Always use UTF-8 |
| Sizes 4, 100, 20, 20 and 100 are fixed in the code | You cannot add questions without editing code | Put sizes in the dataset |
| The lab has its own second copy of the rules and answer format | Two versions can drift apart | Replace both with the general engine, then compare |

**The originals stay untouched.** The import copies them and compares fingerprints. The general version is accepted only if it gives the same 244 answers, 244 graphs and 32 checker results.

### The pack: what a subject looks like

```text
packs/mentor/1/
├── pack.yaml          tables, kinds, links, rules, allowed words, answer format
├── tables/            facts as CSV
├── datasets/          questions, meanings and expected answers, by purpose
├── prompts/
├── checks/            valid and deliberately broken answers
└── sources.md         where each fact came from
```

[Appendix A](#appendix-a-the-mentor-subject-as-data) shows the complete mentor definition. I tested that exact text.

**Limits of the general engine as tested:** one subject per question, and one chain of links between the subject and the requested values. Arithmetic, repeated steps and several candidates at once need extra rule types. For anything unusual, a pack can name a Python plug-in instead.

### Kinds of dataset

| Kind | Each row holds | Used for |
|---|---|---|
| Plain question | Question, expected answer | Simple tests and training |
| Structured decision | Question, meaning, decision, reason, evidence | Experiment 1 |
| Pair | Two rows that differ in one named thing | Counterfactual tests, and tracing inside the model |
| Damaged answer | An answer and the fault it contains | Testing the checker |
| Preference | One question, a better and a worse answer | Preference training, later |
| Calibration | Typical questions, no answers | Pruning and quantization |

Every dataset is marked for **one purpose**: demo, training, development, calibration or test. Related questions always stay in the same purpose.

---

## 6. The six capabilities, and adding more

Your guide makes an important point that changes the design. These are six **behaviors we want from the model**, not six add-ons. They share the same questions, and each can be provided in up to three ways:

| Route | Meaning | Survives compression? |
|---|---|---|
| **Prompt** | Give the model the knowledge or instructions | Still supplied, but the smaller model may follow it less well |
| **Training** | Teach the behavior into an adapter | Must be measured |
| **Software** | Ordinary code does or checks the work | The code still works. It still needs a usable answer from the model |

The lab should score the routes separately. Otherwise we could credit the model for work done by code.

### Your six

| Capability | Needs | Routes | Its own measures | In the browser |
|---|---|---|---|---|
| **1. Semantic parsing** | Questions with their intended meaning | Prompt, training | Service, industry and market right. Corrections applied. Other details kept. Right clarifying question | Edit words and meanings. See expected and understood side by side |
| **2. Knowledge graph** | Tables, kinds and links | Prompt, software | Right facts supplied, none from elsewhere. Every citation exists | Browse and edit facts. Highlight what an answer cited |
| **3. Multi-hop reasoning** | Facts joined by at least two links | Prompt, training, software | Complete path right. False connections | Draw the path the answer used beside the correct one |
| **4. Rule reasoning** | Rules in order, cases on both sides of each limit | Prompt, training, software | Decision and reason right. Limits right. False approvals | Edit rules. Change a limit and test again |
| **5. Verification** | Valid and deliberately broken answers | Software | Faults caught. Good answers wrongly rejected | Show every check. Try a broken answer |
| **6. Counterfactual** | Pairs that differ in one thing | Training, scoring | Both halves right. Missed changes. Needless changes | Change one fact, ask again, see both answers |

Verification runs after the answer, and counterfactual testing is mainly a way of scoring. Neither should be presented as something that makes the model itself smarter.

### Families for later

| Family | Later examples |
|---|---|
| Knowledge | Document retrieval, several graphs, facts with dates |
| Translation | Text to a query, text to logic |
| Reasoning | Logic solver, planner, constraint solver |
| Constraint | Allowed formats, allowed values |
| Verification | Citation check, unit check, contradiction check |
| Control | Choose a tool, adapter or model |
| Learning | Preference training, rule-checked training data |

### Adding a capability nobody has defined yet

1. **Describe it.** Fill in the card: purpose, family, needs, measures, limits.
2. **Supply data.** The lab turns the card's `needs` into a checklist and a brief for an AI.
3. **Write the handler** in the experiment's `capabilities/` folder. If a general engine already covers it, this step disappears.
4. **Prove the checker first.** It must accept good answers and reject broken ones before any model is scored.
5. **Test it alone**, with its controls.
6. **Promote it** to the shared library when it has earned its place.

It then appears in Chat, Test, Benchmarks and Reports without changing those pages.

---

## 7. Testing one, several or all

| Test | What runs | Question answered |
|---|---|---|
| **Baseline** | The model with nothing added | Where do we start? |
| **One alone** | Baseline plus one capability | Does it help by itself? |
| **Ladder** | Add one at a time, keep what helps | What does each one add to the rest? |
| **All** | Everything on | What is the best total? |
| **Remove one** | All except one | Is each one still needed? |
| **Wrong knowledge** | Deliberately false facts or rules | Does the model use what we give it? |
| **Software only** | Rules with the correct meaning supplied | How much needs no language model? |
| **Before and after** | A model and its parent, same questions | What did the change break or fix? |

For six capabilities, alone, laddered and with one removed, that is up to 18 runs per model with the baseline. The compressed 12B took about 2.9 seconds per answer on the lab's four demo questions, so 18 runs of 100 questions would take roughly an hour and a half. The full 12B will be much slower.

### The comparison you asked for

| | Without capabilities | With capabilities |
|---|---|---|
| **Original model** | Starting point | What the capabilities add |
| **Changed model** | What the change cost | Whether the capabilities win it back |

The report also shows the **gap closed**: how much of the difference between a small model and the 12B disappears once capabilities are added.

### Three checks on every changed model

1. **Your task**, using the experiment's questions.
2. **Damage check:** how often it still picks the same next word as its parent, and how far its probabilities moved.
3. **General skills:** a fixed public test, so improvement here does not hide loss elsewhere.

The statistical rules in the [platform proposal](04-experiment-platform-proposal.md#10-measuring-success) apply to all of this. In particular, "not enough evidence" is a valid result.

---

## 8. Operations on the model

Your eleven techniques, plus the ones I think are missing. They apply to local, cloud or browser use unless noted.

**Status:** *In the lab* works today. *Tested* worked on tiny models with random weights, so quality is unknown. *Not tested* is a candidate.

| Goal | Operation | Main settings | Status |
|---|---|---|---|
| **Shrink** | Quantization | Bits, calibration data | In the lab |
| | Precision per layer or tensor | Bits for each part | Tested |
| | Channel pruning | Share, ranking | In the lab |
| | Layer removal | Which layers | In the lab for 12B. Tested for E2B style |
| | Head removal | How many per layer | Tested |
| | Low-rank factorization | Rank | Not tested |
| | Vocabulary trimming | Words to keep | Not tested |
| **Teach** | LoRA, QLoRA, DoRA, rsLoRA | Rank, targets, learning rate | In the lab |
| | Nine more adapter types | Depends on type | Tested |
| | Distillation | Teacher, student, signal | In the lab |
| | Preference training | Better and worse answers | Not tested |
| | Steering vectors | Direction, strength, layers | Not tested |
| **Grow or combine** | Mixture of adapters | Adapters, router | Tested |
| | Mixture of experts | Layers, number of experts, router | Tested |
| | Model merging | Models, shares | Not tested |
| **Run** | KV cache | Bits, context size | 8-bit in the lab |
| | Prompt reuse | On or off | Available, switched off |
| | Batching | Batch size, parallel questions | Not tested |
| | Memory placement | GPU or CPU for each part | Partly in the lab |
| | Speculative decoding | Draft model, draft length | Not tested |
| | Operator fusion | On or off | In the lab |
| | Memory reuse, fused dequantization | None. The runtime does it | Built in |
| **Ship** | Conversion | GGUF, ONNX | In the lab |
| | Conversion for browsers | LiteRT | Needs Linux. Not tested |
| | Sharding | File size, GPU split | Partly in the lab |
| | Graph optimization | Applied during ONNX export | In the lab |
| **Not planned** | Custom compute kernels | | No measured need |
| | Ahead-of-time compilation | | Failed on Windows here |

**Mixture of experts:** choose layers, copy each feed-forward block into several experts, add a router, then train. The model gets bigger, and gains nothing until trained. I would expect the 12B to need a rented GPU. A mixture of adapters gives most of the benefit of specialists at far lower cost, so it comes first.

### Every operation follows the same path

**Check** the settings and limits → **estimate** size, memory and disk → **preview** if possible → **run** on a copy → **verify** it loads and matches the preview → **compare** with its parent → **keep, archive or delete**.

---

## 9. The surgery room

This is where the lab can go further than the tools I checked.

| Tool | What it does | Saves an edited model? |
|---|---|---|
| [Netron](https://github.com/lutzroeder/netron) | Views model files | Described only as a viewer |
| [ModelMRI](https://pypi.org/project/modelmri/) | Runs locally. Ranks heads, traces answers through layers | Not mentioned. Gemma 4 is not on its verified list |
| [Neuronpedia](https://www.neuronpedia.org/) | Explores features inside models online. Lists Gemma 4 | Not mentioned |
| [LLM Transparency Tool](https://github.com/facebookresearch/llm-transparency-tool) | Shows how information flows. Archived in February 2026 | Not mentioned |

They help you **look**. This lab would connect looking to **changing, building, testing on your own questions and recording the result**.

### Views

| View | Shows | Status |
|---|---|---|
| **Structure** | Layers, then blocks, then operations. Size and precision | Tested: opening one layer takes about 0.1 s |
| **Importance** | How much answers change when a part is muted | Tested on real E2B |
| **Answer forming** | What the model would say if it stopped at each layer | Tested on real E2B |
| **Fact trace** | Where a changed fact takes effect | Tested on real E2B |
| **Attention** | Which words each head looks at | Not tested |
| **Difference** | What changed between a model and its parent | Not tested |

### An example from your data

I asked E2B Sarah's two questions, which differ only by "Actually, make that France." I then copied the internal state at one layer from the France run into the Germany run, at the last word only.

| Layer copied | The Germany question now answers |
|---|---|
| 5, 10, 15 or 20 | Germany |
| 25, 30 or 34 | France |

So for this one pair, the choice of country reaches the final position somewhere between layers 20 and 25. **One pair proves the method, not a general fact about E2B.**

Your 120 controlled pairs are ideal for this, because each one changes a single thing. Repeating the trace over them would give a **capability map**: which layers carry corrections, rules or connected facts. The lab could then:

- warn before you prune a layer that a capability depends on
- suggest higher precision for those layers
- show whether the map moved after compression

This is a proposal to test, not a proven way to choose layers.

### Working on a model

1. **Scan** on development questions. Colors show importance. Locks show parts that cannot be removed alone. In E2B, for example, layers 13 and 14 feed later layers.
2. **Mark** parts to remove, shrink, protect, retrain or give a different precision. Nothing has changed yet.
3. **Preview.** Size is calculated. Behavior comes from muting those parts and comparing answers side by side.
4. **Go.** The edit plan becomes a job and builds a new model.
5. **Verify.** It must match the preview, reload, convert and pass the damage check.
6. **Recover or reject.** Retrain briefly, or archive it with the reason.

**Limits**

- Muting previews removal. It cannot preview quantization or training.
- Channels and heads must be removed in equal numbers from every layer.
- You can add adapters or experts. You cannot add arbitrary operations.
- The full 12B does not fit on the GPU. Its preview would use a 4-bit copy or be slow.
- Only Gemma 4 has been tested. Each new family needs a description of its layers and locked parts.

---

## 10. Running, tracking and two-way signals

**Today:** Chat has a live connection that can only be cancelled. Jobs are different: the page asks for news every three seconds, and the only control is Stop.

**Plan:** one live connection for everything.

| The lab sends | You or an agent can send |
|---|---|
| `queued`, `started`, `progress` | `start`, `stop` |
| `metric` (loss, speed, memory) | `pause`, `resume` |
| `finding` (one question scored) | `approve` or `reject` at a checkpoint |
| `warning` (memory, disk, unusual loss) | `retry`, `skip` |
| `needs_decision` | `reprioritize` |
| `artifact` (model or report ready) | `note` |
| `finished`, `failed`, `stopped` | |

```json
{
  "type": "finding",
  "format": 1,
  "sequence": 214,
  "run": "EXP-001-R007",
  "time": "2026-12-29T15:04:05Z",
  "case": "demo-04",
  "check": "market",
  "expected": "FR",
  "observed": "DE",
  "result": "fail"
}
```

- **Nothing is lost.** Events are numbered and saved. After a refresh, the page asks for everything since its last number.
- **Pause and stop happen at safe points:** between questions, training steps or pipeline steps.
- **Checkpoints wait for you.** A recipe can stop before an expensive or final step.
- **Work is grouped by model**, so each is loaded once per batch.
- **One GPU job at a time.** Other work continues while there is enough memory.
- **Agents see the same events** and need the same approvals.

A recipe is a saved chain, for example *prune → recover → quantize → benchmark → compare with parent*. It stops at the first failure and keeps finished steps.

---

## 11. Storage and SQLite

**Files are the truth. SQLite makes them searchable** and can be rebuilt from them. Python already includes SQLite.

| Database | Holds | Access |
|---|---|---|
| One per pack version | Facts, as in your `mentor.sqlite` | Read-only after it is built |
| `lab.sqlite` | Experiments, runs, findings, events | Written only by the services |

Your guide lists 33 result tables and views. Most hold the same thing: for one question and one check, what was expected and what was observed. One `findings` table can supply them as views, so a new capability needs no new table.

| Table | Holds |
|---|---|
| `experiments`, `resources` | Definitions and what is attached |
| `models` | The catalog and family tree |
| `cases`, `pairs` | Questions and links between them, by dataset version |
| `runs`, `answers` | Settings, versions, raw answers, timing and memory |
| `findings` | Expected, observed, and `pass`, `fail`, `blocked` or `not applicable` |
| `metrics` | Numerator, denominator, value and definition version |
| `jobs`, `events` | Queue and history |
| `reviews` | Who approved what, and the exact version approved |

Rules carried over from your guide: keep raw answers even when they cannot be read, never count a failed job as a finished one, save a run in one transaction, refuse a reused ID with different content, and keep expected answers away from the process that asks the model.

---

## 12. The interface

**Your look stays:** the colors, the navigation bar, the chat window and the side panel. New work goes into tabs, plus one new item called **Data**. The current experiment shows in the header, and everything you run is filed under it.

| Page | Tabs | You can edit or trigger |
|---|---|---|
| **Chat** | Chat · Compare · Test · History | Model, capabilities and graph for each side. Save a message as a test question |
| **Knowledge graph** | One per graph, plus Add graph | Facts, links and rules. Change one fact and ask again. Compare versions |
| **Data** (new) | Datasets · Upload · Review · Schemas | Column matching, purpose, checks, approval, release |
| **Pipelines** | Catalog · Build a sequence · Queue · Past jobs | Settings as a form or JSON. Start, pause, stop, reorder |
| **Benchmarks** | Runs · Compare · Report | Which tests, models and capabilities. Print the report |
| **Experiments** | All · Create · Run · Results | Goal, resources, steps, success rule, decision |
| **Models** | Library · Add model · Family tree · Surgery | Load, archive, inspect, mark and build |

### Creating an experiment

1. **Goal:** question, expected result and what counts as success.
2. **Models:** choose originals or variants.
3. **Changes:** choose capabilities and operations.
4. **Resources:** upload, or borrow from another experiment.
5. **Checklist:** the lab lists what is missing, and offers the brief for an AI.
6. **Review and start.**

### The Test tab

Choose a dataset and one or two setups. A question loads with its expected answer beside it. The models answer, and you see each check, the evidence used and the metrics. You can correct a score, add a note or continue. **Run all** turns the same set into a benchmark.

### Numbers in the side panel

Latency, throughput, output tokens and memory stay. **Input tokens, time to first word, load time and memory placement are already recorded** and only need to be shown. New ones are context used, tokens added by each capability and checking time.

### The report

One printable page: the question, models and changes, the four-way comparison, quality against size and speed, what was lost and gained, example answers side by side, warnings, and your decision. Code calculates every number.

### Components

The project has eight [shadcn components](https://ui.shadcn.com/docs/components). Add Tabs, Field, Select, Table, Chart, Sheet, Resizable, Progress, Tooltip, Command and Skeleton, all using your theme. The graphs use React Flow, styled to match.

---

## 13. Getting help from an AI

All three modes use the same instructions, return the same files and pass the same checks.

| Mode | How it works | Data leaves this computer? |
|---|---|---|
| **In the lab** | Ollama, or a key for Claude, ChatGPT or Grok | Only with an outside service |
| **Agents in VS Code** | A skill reads the experiment and works in its folder | Depends on the agent |
| **Your own AI** | Download the brief, then upload the result | Yes, what you paste |

Each experiment has a **local only** switch that blocks the outside options in the lab.

**What decides, and what drafts.** A fixed process controls each experiment: draft → requirements met → ready → running → reviewed → concluded. An AI can draft facts, questions, rules and explanations. It cannot approve answers, open the final test or mark an experiment complete.

### Skills for agents

| Skill | Produces | Must not |
|---|---|---|
| `create-experiment` | A draft experiment | Start runs |
| `build-pack` | Tables, links and rules with sources | Invent facts or fill gaps |
| `build-dataset` | Questions, meanings and draft answers | Mark anything as reviewed |
| `check-data` | A list of problems | Change the data |
| `add-capability` | Card, handler, broken-answer tests | Skip the checker test |
| `add-operation` | Card, handler, tiny-model test | Touch an original model |
| `run-experiment` | Runs for approved steps | Open the final test |
| `write-report` | An explanation of finished numbers | Produce new numbers |

The skill text and the brief are generated from the object schemas, so they stay current. [Appendix B](#appendix-b-the-brief-for-an-outside-ai) has a brief you can already use.

**Memory:** a local helper and a model under test compete for the same GPU. The helper is unloaded before a scored run.

---

## 14. Production standard

For a tool that runs on your own computer, "production ready" means you can trust it with weeks of work.

| Area | Requirement |
|---|---|
| **Safety of originals** | Fingerprint recorded and rechecked. Every write goes to a new folder, then is renamed when complete |
| **Recovery** | A crash or restart never loses finished work. Long jobs save checkpoints |
| **Repeatability** | Any run can be started again from its saved record |
| **Matching versions** | The page warns when the browser and API are from different versions |
| **Contained errors** | One failing panel cannot blank the app |
| **Preflight** | Memory, disk and rules are checked before a job starts |
| **Backups** | One action backs up experiments and the database. Restore is tested |
| **Secrets** | API keys stay in the operating system's credential store, never in an experiment |
| **Privacy** | Local address only. Outside calls are visible and can be blocked |
| **Tests** | Every plug-in runs, saves and reloads on a tiny model. Main screens are tested in a real browser |
| **Usability** | Keyboard access, clear empty and error states, undo or trash instead of instant delete |
| **Upgrades** | Database and file formats have versions and tested migrations |

Accounts, permissions for several engineers and cloud deployment are left out on purpose. The controller and service split makes them possible later.

---

## 15. Order of work

Each phase is useful by itself and ends with a check you can see.

| Phase | Delivers | Done when |
|---|---|---|
| **0. Safeguard** | Backup of experiment 1, restart of the running lab, agreement on this plan | A second copy exists and matches |
| **1. Experiment core** | Folders, objects, IDs, SQLite index. Phase 1 of the platform proposal. Experiment 0 filed | An experiment can be created and listed. Deleting and rebuilding the index gives the same list |
| **2. Packs and data** | General engine, checks, release, mentor import, the AI brief and first skills | Mentor gives 244 of 244 answers and graphs, and 32 of 32 checker results. A second subject loads without new code |
| **3. Running and measuring** | Queue, recipes, live signals, findings, JSON settings, damage check, audited reports | A run survives a page refresh. Its report is recalculated from raw answers |
| **4. Interface** | Experiments, Data, Test, four-way comparison, metrics and printable report | You create an experiment, upload data, test two setups and print the result without a terminal |
| **5. Experiment 1** | Plain baselines, then the six capabilities one at a time | Each capability has a result with its controls, and a decision |
| **6. Surgery room** | Structure, importance, answer forming and fact trace, then editing. E2B first, then 12B | A model built from marks matches its preview and is compared with its parent |
| **7. Extend** | More operations, other model families, in-app AI help, mixture of adapters, then experts | Each has a written result: keep it or drop it |

**What can overlap:** you can review answers during phases 1 to 4. Surgery can start after phase 3, alongside phase 5.

**Two agents, one codebase.** The other agent owns phase 1. Phase 2 can be designed alongside it, but shared files should have one owner at a time, and each phase should be merged before the next one changes the same files.

---

## 16. Decisions and risks

### Decisions for you

1. **Approve this order, starting with phases 0 and 1?**
2. **Settled: no reviewers are needed to start.** This question caused confusion. It was about people who check that the 240 *right answers* in the example data are really right. You can start without that. Results then say "answers not checked". One person, for example you, can check them at any time on the Data tab. A second person is only worth it before you publish a claim.
3. **What is the plain baseline?** Your prompt already contains the rules and how to connect facts. I agree with the platform proposal: use a short prompt with only the task, records and answer format, and test your full prompt as "all prompt support on".

The platform proposal has further questions about more development questions, the main small model and the allowed loss. They can wait until phase 5.

### Where this plan differs from the platform proposal

| Topic | Platform proposal | This plan | Reason |
|---|---|---|---|
| Mentor scripts | Keep as experiment 1's own tools | Keep the originals, and also build general versions | You want them reusable, and the test shows it works |
| Capabilities | One place each acts on | Up to three routes, scored separately | Your guide compares model, trained model and software |
| Data in the interface | Inside the experiment page | Also its own page | Data is shared between experiments |
| Queue and JSON settings | After the experiment 1 baseline | Before it | Testing six capabilities needs many runs |

### Risks

| Risk | Response |
|---|---|
| **Experiment 1 is not backed up by Git.** `.admin-local/` is ignored, so it is never pushed | Phase 0 |
| Answers reviewed by nobody look like proof | Unreviewed results are marked everywhere and cannot support a conclusion |
| The test set is not secret. Its answers are in the same folder, and agents have read or processed them | Treat it as a comparison set. Write a new sealed set for the final claim |
| Only 20 development questions, with one needing clarification | Add more before choosing between capabilities |
| Test wording comes from similar templates | Add questions written by people who have not seen them |
| Rebuilding everything at once breaks what works | Small moves, with tests before and after |
| A general engine becomes too complicated | Keep it small. Use a plug-in for unusual subjects |
| Impressive screens with weak evidence | Measurement comes before surgery |

---

## 17. What was tested

All tests used copies or read-only access. No model, project code or original data was changed.

| Test | Result |
|---|---|
| Mentor package's own checks on a copy | 244 cases valid, 8 tests pass |
| Rebuild on this computer | Valid. 252 files identical, 20 differ only in line endings. The manifest and database file differ |
| Regenerate the source files | 5 identical, 2 differ only in line endings |
| General engine with the mentor definition | 244 of 244 answers with evidence, 244 of 244 graphs, in about 3 seconds |
| Same engine with a second subject | 4 of 4 expected decisions |
| Answer forming and fact trace on real E2B, on the CPU | Worked. One pair of questions, about 3.4 seconds per pass |
| The lab's own tests, on 29 December | 66 Python and 2 browser tests pass |

The engine test used the intended meanings, so it checks facts, links and rules. It does **not** show that a model understands the questions.

The [workbench roadmap](03-Browser-Model-Workbench-Roadmap.md#11-what-i-tested) lists the earlier model tests.

**Not tested:** training on this data, any model's score on it, two models loaded together, the live connection as designed, and the capability map over more than one pair.

---

## Appendix A. The mentor subject as data

This is the complete definition used in the 244-case test. It contains no code. It is the working format from the test, and phase 2 may tidy the names.

```yaml
type: pack
format: 1
name: mentor
version: 1
id: "{org}/{kind}/{key}"          # how every citation is written
scope: [org, snapshot]            # facts never cross these

tables:
  associations: {file: associations.csv, fields: {}}
  policies:
    file: policies.csv
    fields: {mentoring_roles: list, mentoring_min: int, consultation_roles: list, consultation_min: int}
  members:
    file: members.csv
    fields: {role: str, available: tristate, years: int, history_complete: tristate}
  companies: {file: companies.csv, fields: {}}
  expansions: {file: expansions.csv, fields: {}}

nodes:
  Association: {table: associations, key: org}
  Policy: {table: policies, key: version}
  Member: {table: members, key: member}
  Expansion: {table: expansions, key: event, slug: event}
  Company: {table: companies, key: company}
  Market: {table: expansions, key: market}
  Industry: {table: companies, key: industry}

edges:
  HAS_MEMBER: {table: members, from: [Association, org], to: [Member, member]}
  USES_POLICY: {table: policies, from: [Association, org], to: [Policy, version]}
  LED: {table: expansions, from: [Member, leader], to: [Expansion, event]}
  FOR_COMPANY: {table: expansions, from: [Expansion, event], to: [Company, company]}
  IN_MARKET: {table: expansions, from: [Expansion, event], to: [Market, market]}
  IN_INDUSTRY: {table: companies, from: [Company, company], to: [Industry, industry]}

subject: Member                   # who or what each question is about
context:
  policy: {edge: USES_POLICY, from: Association}

path:                             # the chain of facts that counts as proof
  start: LED
  steps:
    - {as: company, from: start, edge: FOR_COMPANY}
    - {as: market, from: start, edge: IN_MARKET}
    - {as: industry, from: company, edge: IN_INDUSTRY}
  match: {market: market, industry: industry}
  cite: [start, company]

rules:                            # checked in order. The first match decides
  - when: [["$request.mode", isnull, true]]
    then: {decision: clarify, reason: request, ask_for: mode}
    cite: none
  - when: [["$request.industry", isnull, true]]
    then: {decision: clarify, reason: request, ask_for: industry}
    cite: none
  - when: [["$request.market", isnull, true]]
    then: {decision: clarify, reason: request, ask_for: market}
    cite: none
  - when: [["$subject.role", notin, "$policy.{mode}_roles"]]
    then: {decision: ineligible, reason: role, ask_for: null}
    cite: base
  - when: [["$subject.years", lt, "$policy.{mode}_min"]]
    then: {decision: ineligible, reason: years, ask_for: null}
    cite: base
  - when: [["$subject.available", eq, false]]
    then: {decision: ineligible, reason: unavailable, ask_for: null}
    cite: base
  - when: [["", path, false], ["$subject.history_complete", eq, true]]
    then: {decision: ineligible, reason: experience, ask_for: null}
    cite: all
  - when: [["$subject.available", isnull, true]]
    then: {decision: insufficient, reason: availability_unknown, ask_for: null}
    cite: base
  - when: [["", path, false]]
    then: {decision: insufficient, reason: history_unknown, ask_for: null}
    cite: all
  - when: []
    then: {decision: eligible, reason: match, ask_for: null}
    cite: one
```

| Word | Meaning |
|---|---|
| `tristate` | True, false or unknown. Unknown is never treated as false |
| `cite: base` | The subject and the policy |
| `cite: all` | Those, plus every record examined |
| `cite: one` | Those, plus one complete chain. Any valid chain is accepted |

---

## Appendix B. The brief for an outside AI

Paste this into Claude, ChatGPT, Grok or a local model, then fill in the first block. Until the Upload page exists, ask an agent in VS Code to check the files that come back.

```text
You are preparing test material for an experiment on a language model.
Your output will be checked by software and then by two people.

MY EXPERIMENT
- Subject:
- Decision or answer the model must produce:
- Who asks the questions:
- Source documents I am giving you:
- How many questions I need for training / development / calibration / test:

RULES
1. Use only facts from my sources. Record the source of every fact.
2. If something is missing or contradictory, list it. Do not fill the gap.
3. Mark every answer as "draft". You may not approve anything.
4. Unknown is not the same as false. Write "unknown" when the source does not say.
5. Do not put hints about the expected answer in a question or an ID.
6. Do not include real personal information. Use fictional names.

FIRST, interview me. Ask one short group of questions at a time until you know:
- the goal, and what counts as a correct answer
- the kinds of things involved and how they are linked
- the allowed words for each field
- the rules, their order, their limits and their exceptions
- what must be cited as evidence
- when the model should ask for clarification, and when it should say that
  the records are not enough

THEN produce these files:
1. pack.yaml       tables, kinds, links, allowed words, evidence and ordered rules
2. tables/*.csv    one table per kind of fact, with a stable lowercase ID per row
3. questions.jsonl one object per line:
   {"id":"q-0001","purpose":"development","pair":"p-0001","family":"f-0001",
    "change":"country","scope":{},"subject":"","turns":["..."]}
4. meanings.jsonl  the intended meaning of each question, by id. Use null if unresolved.
5. answers.jsonl   the draft answer, reason and evidence, by id, with "review":"draft"
6. broken.jsonl    wrong answers, each with the single fault it contains
7. sources.md      where each fact and rule came from
8. problems.md     gaps, contradictions and assumptions you need me to settle

QUESTIONS MUST INCLUDE
- every possible decision, not mostly one kind
- cases just below, exactly at and just above every limit
- missing information, unknown facts and conflicting statements
- facts that look relevant but belong to someone or something else
- pairs in which exactly one thing changes: some where the answer should change,
  and some where it should stay the same
- wording that varies between questions

KEEP SEPARATE
- A pair and all rewordings of one situation share a family.
- A family appears in only one purpose.
- Test questions use different wording and different records from training questions.

BEFORE YOU FINISH, check that every ID is unique, every link points to an existing
record, every question has one meaning and one draft answer, every pair has exactly
two questions, and every citation exists. Report the counts and any failure.
```
