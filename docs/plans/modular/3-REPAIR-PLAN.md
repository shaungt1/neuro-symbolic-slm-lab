# Plan 3: what is wrong today, and how to repair it

**Proposal. Nothing has been removed or changed.** 30 December 2026. This is a trace through the whole code at commit `eca4328`: about 20,000 lines of Python and all pages. R-numbers are the requirements in [AGENTS.md](../../../AGENTS.md).

**The result in one sentence:** the workshop around the model is usable, but the capabilities, the lists of methods, the separation of experiments and the way out to production are built the wrong way and need to be replaced.

Contents: [today against the requirements](#1-today-against-your-requirements) · [every problem found](#2-every-problem-found) · [the 14 methods](#3-the-14-methods-one-by-one) · [what stays](#4-what-stays-what-goes) · [the repair, step by step](#5-the-repair-step-by-step) · [how drift is caught](#6-how-drift-is-caught-from-now-on) · [risks](#7-risks)

---

## 1. Today against your requirements

| Requirement | Today | Why |
|---|---|---|
| **requirement 1.1** Any model | **No** | Tools expect layers named like Llama's. GPT-2 and Mamba type models can only be used, quantized and converted. T5 type models cannot even chat |
| **requirement 1.2** Any part | **Partly** | Layers can be moved, copied, removed and borrowed. A new kind of layer cannot be added |
| **requirement 1.3** Capabilities in the model | **No** | Almost everything is text in the prompt or a check afterwards. No graph, rule or solver can reach the weights, layers, training goal or hidden states |
| **requirement 1.4** Leaves the lab | **No** | Only weights are exported. The rules, graphs and checks that were tested stay behind |
| **requirement 2.1** Use case first, clean slate | **Partly** | There is a question and a goal, but no use case, and capabilities come from a fixed list |
| **requirement 2.2** Only what was assigned | **No** | Methods, pipelines, optimizations, library cards and originals of the whole lab are shown in every experiment |
| **requirement 2.3** Private or shared, with a switch | **No** | It does not exist |
| **requirement 2.4** No use case in the app | **No** | The mentor demo is in server and page code |
| **requirement 3.1** Fully modular | **No** | A new method means editing up to six shared files |
| **requirement 3.2** Any method, any data | **No** | 14 methods, 15 file types, 7 ways to score, all fixed |
| **requirement 3.3** Universal methods separate | **No** | 5 of the 14 are general methods, listed as neuro-symbolic |
| **requirement 3.4** Documentation with one click | **Partly** | The library has cards, but not for every method, not from every icon, and not in full depth |
| **requirement 3.5** Simple to use | **Partly** | Plain words, but the shapes of files must be learned |
| **requirement 4.1** Research quality | **Partly** | Same questions, uncertainty and origin of files work. Results with capabilities cannot be repeated outside |
| **requirement 5.1** Expert structure | **No** | 12 files above 500 lines with several jobs each, long chains of special cases, at least 19 circular dependencies hidden inside functions |
| **requirement 5.2** Asynchronous, concurrent, streaming | **No** | One lock for the whole lab |
| **requirement 5.3** Every method weighed | **No** | No costs are written down, and some grow badly |

**0 of 17 fully met, 5 partly, 12 not.** My earlier checklist said "Done" for much of this. It measured whether code runs, not whether it does what you asked for.

## 2. Every problem found

Severity: **A** breaks a main requirement, **B** serious, **C** should be repaired on the way.

### Methods and modularity

| # | | Problem | Where |
|---|---|---|---|
| 1 | A | 14 methods are written into one shared file, with a fixed list of settings and stages | [capabilities.py](../../../lab/capabilities.py) |
| 2 | A | Five general methods are mixed with neuro-symbolic ones | the same |
| 3 | A | Three more are listed without any working code: tool use, routing, steering | `capabilities.py:470-482` |
| 4 | A | The plug-in folder is empty, shared by all, loaded at start, and one broken file stops the whole app | `capabilities.py:484` |
| 5 | A | A second, older set of 8 methods exists for the mentor demo | [techniques/core.py](../../../lab/techniques/core.py) |
| 6 | A | Extra properties in data are ignored without a word | `capabilities.py:127` |
| 7 | A | A model operation is spread over forms, chains and lists. A new one needs changes in `operations.py`, `pipelines.py`, `families.py`, and often three more | `operations.py:612`, `pipelines.py:117` |
| 8 | B | File types, answer checks, ways to score, measures and formats are fixed lists too | `resources.py:37`, `grading.py:15`, `store.py:51`, `measures.py:63` |
| 9 | B | A library card can only point to a method that is already in the code | `library.py:304` |

### Use cases inside the app

| # | | Problem | Where |
|---|---|---|---|
| 10 | A | Server code of the mentor demo: 632 lines, a whole data tool, and checks for its name | [mentor.py](../../../lab/usecases/mentor.py), [data.py](../../../lab/data.py), `benchmark.py:36`, `graph.py:14` |
| 11 | A | **Chat has "Association" and "Member" fields**, and the graph page colours "Member" and "Company" | `Chat.tsx:185`, `Graph.tsx:10` |
| 12 | A | Shared measures look for the demo's fields: `decision`, `evidence`, `interpretation` | `measures.py:28,76` |
| 13 | B | **The default texts for measuring layers contain the demo**, such as `"role": "mentor"`. So layer measurements used it unless you gave your own texts | `surgery.py:17` |
| 14 | C | Example texts for file types use the demo | `resources.py:56-202` |
| 15 | B | Gemma is the assumed default in several places | `models.py:34`, `operations.py:744` |

### Experiments are not separate

| # | | Problem | Where |
|---|---|---|---|
| 16 | A | Every experiment is offered all methods, pipelines, optimizations and library cards | `routes/work.py:28`, `library.py:257` |
| 17 | A | The server accepts any model and any optimization for an experiment, also ones that were never assigned | `pipelines.py:480,507` |
| 18 | A | The list of optimizations in an experiment has no effect. It is only a note | `Experiments.tsx:96` |
| 19 | A | No permission, sharing or universal switch | nowhere |

### The model itself

| # | | Problem | Where |
|---|---|---|---|
| 20 | A | No way to insert a new kind of layer. A changed structure is refused if it differs from the standard one | `operations.py:174` |
| 21 | A | No knowledge can reach training. The goals are: right next word, a teacher's preference, better against worse answers | `operations.py:335` |
| 22 | A | While writing, only a JSON format can be enforced, and only for GGUF models | `llama.py:169` |
| 23 | B | Adapters fit only certain names of layers. Phi-3 type models cannot be trained | `operations.py:36` |
| 24 | B | Models with their own code are refused at download, without a safe way to allow one | `hub.py:75` |
| 25 | B | Combining into experts works for three families only | `experts.py:20` |
| 26 | B | The parts of a model that read images or sound are skipped | `models.py:19` |

### Production

| # | | Problem | Where |
|---|---|---|---|
| 27 | A | No package joins the model with its rules, graphs, checks and prompts | [export.py](../../../lab/export.py) |
| 28 | A | A score made with capabilities cannot be repeated with the exported model | follows from 27 |
| 29 | B | The file of a saved experiment holds the rules but not the model or its own code | `workspace.py:464` |

### Speed, streaming and running at the same time

| # | | Problem | Where |
|---|---|---|---|
| 30 | A | **One lock for the whole lab.** While a test or a training job runs, Chat answers "A model is busy". There is no queue | `runs.py:95` |
| 31 | A | Tests ask one question after the other, also where the runtime could take several | `benchmark.py:145` |
| 32 | A | The only thing a page can send into a running answer is Stop | `api.py:152` |
| 33 | B | The queue from the model to the page has no limit | `api.py:147` |
| 34 | B | Capabilities see only the finished answer. Voting and retrying show nothing until the end | `runs.py:316` |
| 35 | B | **Graph lookup reads the whole graph for every question:** 367 ms with 100,000 things and 300,000 links, measured. An index needs 0.2 ms | `capabilities.py:114` |
| 36 | B | Chains between things grow exponentially: six times longer for each extra link, measured. No time limit | `capabilities.py:194` |
| 37 | B | Document search counts again inside a loop, so its time grows with the square of the number of passages | `capabilities.py:223` |
| 38 | B | Question lists read all files of the experiment again for every question | `bulk.py:409` |
| 39 | B | Methods run inside the server, without a time limit. Jobs have none either | `tasks.py:64`, `jobs.py:228` |
| 40 | B | One failing method ends a whole test | `benchmark.py:120` |
| 41 | C | Lists of experiments, models and tests read every file again on each request | `store.py:229`, `benchmark.py:332` |
| 42 | C | Progress is found by looking once a second, not by events | `events.py:83` |

### Documents

| # | | Problem | Where |
|---|---|---|---|
| 43 | A | The checklist calls capabilities "Done", and says "any model" for tools that are not | [CHECKLIST.md](../../vision/CHECKLIST.md) |
| 44 | B | The vision describes a tool for *small* models with things *around* them. That is smaller than your goal | [vision](../../vision/README.md) |
| 45 | B | The old main goal was not in the instructions for agents, so nothing stopped the drift | now in [AGENTS.md](../../../AGENTS.md) |

## 3. The 14 methods, one by one

**All 14 are deleted from the app.** What is worth having is written new, as a separate package. Nothing is moved over as it is.

| # | Today | After | What changes |
|---|---|---|---|
| 1 | Semantic parsing | New *translator* package | Really translates into your fields, a query or logic, and checks the result. Today it only adds text |
| 2 | Knowledge graph | New *context provider* package | Index, any properties on links, dates, confidence. Can also act on training, decoding and layers |
| 3 | Ontology | New *engine* and *verifier* package | Really checks and derives. Today it only explains words |
| 4 | Multi-step reasoning | New *engine* package | The program finds and proves the chain, with limits. Today the model still has to reason |
| 5 | Rules in the prompt | Merged into 6 as one of its places | One set of rules, several places |
| 6 | Rule engine | New *engine* package | Several rules together, comparing fields, formulas, reasons. Today only the first match against a fixed value |
| 7 | Fixed answer format | New *decoder* package | Any grammar, on every runtime that can do it |
| 8 | Answer checking | New *verifier* template | Checks are parts of their own, also private ones |
| 9 | Check and retry | New *controller* package | Works with any check, streams its rounds, has a budget |
| 10 | Document lookup | **Universal** package: retrieval | Parameters: method, size of pieces, number, filter |
| 11 | Worked examples | **Universal** package: examples | Parameters: number, choice by similarity, order |
| 12 | Own instructions | **Universal** package: instructions | Parameters: text with fields, position, version |
| 13 | Majority vote | **Universal** package: voting | Parameters: number, how to compare, stop early |
| 14 | Matched pairs | **Universal** package: paired measure | A way to measure, not a capability |

**Classes for 10 to 14:** each is one class with a settings object, derived from a template of [plan 1](1-MODULAR-SYSTEM.md#4-the-15-templates): `Retrieval(ContextProvider)`, `Examples(ContextProvider)`, `Instructions(ContextProvider)`, `Voting(Controller)`, `PairedMeasure(Measure)`. An experiment can override one step, such as how two answers are compared.

## 4. What stays, what goes

| Part of the app | Decision |
|---|---|
| Design, colours, Chat window, start screen | **Stay.** Only the "Association" and "Member" fields go |
| Shared store of originals, never changed, with fingerprints | Stays |
| Origin and history of every model, parts list | Stays, and grows with parts and releases |
| Experiment folders, files as the truth, index | Stay. Their content changes |
| Job queues, continuing after an interruption, live news | Stay and move under the new run controller |
| Visualizer, layer measurements | Stay. They get the general model reader and neutral texts |
| Training, pruning, merging, formats | The working code stays. Each becomes its own package |
| Statistics, judges, verdicts, reports | Stay. Ways to score become packages |
| Library cards | Rewritten into the full documentation, with [plan 2](2-CAPABILITY-CATALOGUE.md) as the source |
| Cloud training | Stays. It must also carry an experiment's own parts |
| `capabilities.py`, `rules.py`, `tasks.py`, `techniques/`, `extensions/` | **Deleted** and replaced |
| `usecases/`, `data.py`, mentor code in `benchmark.py`, `graph.py`, `runs.py`, `bulk.py` and the pages | **Deleted from the app.** The code is kept inside the folder of EXP-000, as a record |
| Results of EXP-000 and EXP-001 | **Stay readable.** Their numbers are saved as they are, before the code goes. They can no longer be run again |
| Your experiment number 1 | Not touched, not needed for any of this |

## 5. The repair, step by step

Each step ends with the gate in AGENTS.md, a list of remaining gaps, and **your approval before the next step starts.** Every step is one or more separate commits that can be taken back.

| Step | What happens | Done when |
|---|---|---|
| **0. Safety** | Mark the present state in Git as `before-modular`. Save the numbers of the old tests | Going back is one command |
| **1. Clean slate** | Delete the 14 methods, the older 8, the empty plug-in folder and all mentor code from the app | A search for any use case in shared code finds nothing. The app starts, chats, trains and compresses. An experiment has no capabilities |
| **2. The contract** | Core, templates, `part.yaml`, access rules, run controller. Tried **without pages** on three unlike use cases. **At least one puts a capability into the model** through training and a new layer | All three run without one line in the core about any of them. An agent adds a fourth, unplanned one in its own folder only. You have seen it |
| **3. Separate experiments** | Private, shared, universal, with the switch. The server answers only with what is assigned | A test tries to reach everything from another experiment and is refused everywhere |
| **4. Building a capability** | Use case first, then describe, pick or build. Connecting data, properties, info icons, documentation page | Someone who does not program connects a new table and tries a question. An engineer writes a part from a template |
| **5. Running** | Queue for each card, batching, streaming between parts, two-way messages, deadlines, continuing | Chat answers while a test runs. Speed and memory are measured before and after, on the same questions |
| **6. Any model** | Layers found by structure, general selection, new layers, training goals from knowledge, all operations as packages | The same operations pass on at least six differently built models |
| **7. Release** | Model, parts and knowledge in one package, with a small runner and the proof test | A release runs without the lab and gives the same answers |
| **8. Filling the library** | The five universal methods, then the recipes you choose from plan 2 | Each has its documentation, contract test, cost and a trial |
| **9. Final comparison** | every requirement again, with evidence for each, and a search for what nobody asked about | You accept it |

**Why the contract comes before the pages:** if the contract is wrong, everything built on it is wrong again. Step 2 is the cheapest place to find out.

**What you can do meanwhile:** chat, test, train, prune and compress models as today. What is missing between steps 1 and 4 are capabilities.

## 6. How drift is caught from now on

| Guard | How it works |
|---|---|
| **The goal comes first** | AGENTS.md holds the main goal and every requirement. Claude Code reads it through CLAUDE.md, and `.agents/README.md` sends other agents to it |
| **The gate** | Every change answers eight questions, with its remaining gaps |
| **Automatic boundary test** | Fails if the core imports a method, or shared code contains words from an experiment |
| **The stranger test** | For every step, a use case that nobody planned for, with data in another shape. If the app has to be changed for it, the design has failed |
| **Honest words** | "Done" is allowed only for a requirement with evidence that can be opened. Everything else is "partly" or "open" |
| **Stop rule** | A design problem is reported to you before anything is built around it |

The boundary test and the stranger test do not exist yet. They are part of steps 1 and 2.

## 7. Risks

| Risk | What limits it |
|---|---|
| The templates do not fit a kind of method | Three unlike use cases and one unplanned one before anything is built on them |
| Private code does harm | Private parts run in their own process, which protects against crashes. Code from strangers needs a container. No part becomes universal without your switch |
| Batching changes answers slightly | Comparisons use the same way of running for both sides. The lab reports the setting |
| It gets complicated for simple things | The first path in the app has no code and no files. Checked in step 4 with a real person |
| A long rebuild without results | Every step ends with something that can be used or tried |
