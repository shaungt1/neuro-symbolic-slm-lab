# 2. How far the application is from the requirements

**State of the code on 31 December 2026, commit `d3bd935`.** It compares the app with [1. What this application should be](1-REQUIREMENTS.md). Requirement numbers are from that page. This is a review by an AI agent that read the code and ran small checks. No model was run for it, and nothing in the app was changed.

## Summary

- **The base is good and worth keeping:** models, layer view, training, compression, data checks, tests, statistics and reports all exist.
- **The biggest gap is the socket for your own code.** Your code can work before and after the model. It cannot yet reach inside the model, the training or the model operations. For 234 of the 555 catalogued techniques the app has a description, but no place to plug in the code.
- **The second gap is stages.** An experiment is one flat folder. Nothing can belong to a stage.
- **The third gap is hardware control.** You cannot choose your own llama.cpp build, the context size, or which card does what. There is no Docker setup.
- **The app has too many lists of the same thing.** Five separate lists describe methods. They should become one toolbox.
- **You can start now.** Testing the plain model, outside rules, checks, training and compression are built. You do not need to wait for the new parts.

**Score of the 57 requirements:** 18 are built, 26 partly, 13 not yet. This counts requirements, not work: some of the missing ones are the largest.

Contents: [today's architecture](#1-the-architecture-today) · [sockets](#2-the-eight-sockets-today) · [every requirement](#3-every-requirement) · [flow](#4-creating-an-experiment-today-and-as-it-should-be) · [keep and simplify](#5-what-to-keep-and-what-to-simplify) · [reusable parts](#6-parts-of-a-use-case-that-can-serve-every-experiment) · [target architecture](#7-the-architecture-to-aim-for) · [order of work](#8-order-of-work) · [start now](#9-what-you-can-do-with-it-now)

## 1. The architecture today

```mermaid
flowchart TB
  subgraph Ways["Ways in"]
    UI["Web pages<br/>localhost:5173"]
    CLI["Commands<br/>./start.sh"]
    AG["Agents in VS Code<br/>skills, AGENTS.md"]
  end
  UI --> API["Server, localhost:8000"]
  CLI --> CORE
  API --> CORE
  AG --> CLI
  subgraph CORE["The lab, in Python"]
    EXP["Experiments<br/>definition, data, rules"]
    CAP["Capabilities<br/>before and after the model"]
    OPS["27 pipelines<br/>train, prune, merge, compress"]
    TEST["Tests<br/>scores, statistics, reports"]
    JOBS["Job list<br/>one model job at a time"]
  end
  CORE --> PT["PyTorch<br/>original models, one graphics card"]
  CORE --> LL["llama.cpp<br/>GGUF files"]
  CORE --> AWS["AWS<br/>training only"]
  CORE --> DISK[("Folders on disk<br/>models, experiments, runs")]
```

| Layer | Where | State |
|---|---|---|
| Web pages, nine plus settings | [web/src](../../web/src/) | Good looking, but too many |
| Server | [lab/api.py](../../lab/api.py), [lab/routes](../../lab/routes/) | Answers this computer only. No login |
| Experiments | [lab/store.py](../../lab/store.py) | Clear, private by default. No stages |
| Your own code | [lab/techniques](../../lab/techniques/__init__.py), [lab/designs.py](../../lab/designs.py) | Five hooks, all around the model |
| Model bench | [lab/surgery.py](../../lab/surgery.py), [lab/workbench.py](../../lab/workbench.py) | Live switching of layers and their two main parts |
| Pipelines | [lab/pipelines.py](../../lab/pipelines.py), [lab/operations.py](../../lab/operations.py) | A fixed list of 27 |
| Running models | [lab/models.py](../../lab/models.py), [lab/llama.py](../../lab/llama.py) | Works. Settings are fixed in code |
| Memory protection | [lab/guard.py](../../lab/guard.py) | Refuses a model that does not fit. Keep it |

## 2. The eight sockets today

"Your own code" means a Python file in the experiment's `extensions/` folder. I defined one capability for each of the 15 shapes in a scratch folder and looked at what the app offered.

| Socket | Built-in tools | Your own code | Techniques |
|---|---|---|---|
| 1. Step | Yes: facts, prompts, rules, checks, voting | **Works**, with one defect, see below | 268 |
| 2. Word filter | Fixed answer format (JSON Schema) on GGUF models | A schema only. No own logic for each word | 32 |
| 3. Layer part | Switch layers and their parts off | **No place** | 64 |
| 4. Trainer | LoRA, QLoRA, DoRA, full, distillation, preferences | **No place** | 57 |
| 5. Model operation | Prune, merge, rearrange, compress | **No place** | 28 |
| 6. Data job | Import and checks | **No place** | 64 |
| 7. Measure | Scores, speed, size, confidence | **Works** from its definition, without code | 21 |
| 8. Runner | llama.cpp and PyTorch | **No place** | 21 |

**What this means in practice:**

- 289 techniques fit sockets that take your code today, 32 partly, and 234 not at all.
- **The app gives a false impression here.** For the 234, *Write the starter* does create a file, but that file can only add text to the prompt. Someone who picks a training or layer technique would believe that it is connected.
- **One defect:** the starter for techniques that ask the model several times also contains only the prompt method. The app then looks for a method named `ask`, which the file does not have. So the starter as written cannot run. I read this in the code and did not run it with a model.
- Only one technique that asks the model again can be active at a time.

## 3. Every requirement

**Yes** = built. **Partly** = usable, with the gap named. **No** = not there.

### Platform and computers

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 1 | Desktop with its own cards | Yes | PyTorch on the newer card, llama.cpp on every card |
| 2 | Docker | No | No container setup, no login. It answers only this computer. Saving keys in the app needs Windows |
| 3 | See the hardware | Partly | Cards, memory and the lab's own drive. Not drive speed |
| 4 | Decide what a job may use | No | The app decides. PyTorch uses one card |
| 5 | Your own llama.cpp build | No | Always the installed `llama-server`, with fixed options |
| 6 | Rented computers | Partly | AWS, training only. Tested only against a stand-in, never on a real machine |
| 7 | Long work survives a crash | Yes | Training continues from savepoints. Jobs can be stopped |
| 8 | Nothing leaves the computer | Yes | An experiment can be marked local only |

### Experiments and stages

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 9 | Self-contained | Yes | The server enforces it, and a test checks it |
| 10 | Stages | No | A stage can only be described in text |
| 11 | Tie things to a stage | No | Only to the experiment |
| 12 | See plans and progress | Partly | Jobs and tests show progress. There is no plan with steps |
| 13 | Compare any two stages | Partly | Any two or more tests can be compared, and judged against targets |
| 14 | Global tools apart from your own | Partly | Separate. Tools do not have their own versions yet |
| 15 | Run a finished stage again | Partly | Settings, seed and fingerprints are saved. No button that repeats it exactly |
| 16 | Branch | No | |
| 17 | Save and bring back | Yes | As a zip file, without model weights |

### The model bench

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 18 | Load any open model | Partly | Text only, at most 8,192 word pieces, thinking always off |
| 19 | See every layer | Yes | Layers, parts, sizes and settings |
| 20 | Change parts live | Partly | On and off only. No strength slider, no steering |
| 21 | Build a changed copy | Yes | Originals are never changed |
| 22 | Rehearse first | Yes | For switching parts off and for pruning |
| 23 | Heads, channels, experts, tensors | Partly | Channels and experts by share, not one you pick. No single heads or tensors |
| 24 | Look inside | Partly | What each layer would say next, and how much it changes the signal. No attention view, no tracing of causes |
| 25 | Several adapters with a strength | Partly | One at a time, at a fixed strength. It can be merged into the model |
| 26 | Train back after a cut | Yes | As a list of jobs. Not proven here with a large model |

### Blocks and capabilities

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 27 | Eight sockets | Partly | Two take your code, one partly, five not |
| 28 | Says how it is applied | Partly | The catalogue says it. The capability in your experiment does not say it clearly |
| 29 | Catalogue | Yes | 555 methods in 13 families, searchable |
| 30 | Shape it yourself, no fixed templates | Yes | *Define a capability*, from a method or from nothing |
| 31 | Own properties and several data sets | Yes | |
| 32 | Own code in every socket | Partly | Only around the model |
| 33 | Own code from the screen | No | The app refuses Python files. They must be put in the folder by hand |
| 34 | A block tests itself | Partly | You can write tests for it. The app does not demand one |
| 35 | Chain blocks on screen | No | |
| 36 | Same knowledge in several places | Partly | As a rule and as a check. Not carried over into training |
| 37 | Outside methods are labelled | Partly | In the catalogue only |
| 38 | Private first, then share | Yes | |

### Data

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 39 | Any number and kind of files | Partly | CSV, Excel, JSON and documents work. A database file is stored, not used as a table |
| 40 | Data jobs as steps | No | Planned, never approved |
| 41 | Leaks, doubles, contradictions | Yes | |
| 42 | One fingerprint for a data package | Partly | Every file has one, the package has not |

### Measuring

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 43 | Targets set before the test | Partly | One quality target per experiment. Speed and size are measured, but only library cards can set a target for them |
| 44 | Plain model first | Partly | It is offered and explained, not required |
| 45 | Uncertainty | Yes | With ranges, and a warning when there are too few questions |
| 46 | Own measures | Yes | |
| 47 | Each step scored separately | Partly | Checks are recorded for each answer. There is no score for each step |
| 48 | Side effects | Partly | Possible with public question sets, not automatic |
| 49 | Charts and reports | Yes | |
| 50 | Wrong answers by cause | Partly | An agent can do it with a skill. Not on screen |

### Working in it

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 51 | Screen, commands, Python kit, agents | Partly | No Python kit |
| 52 | Code editor | No | Only text documents can be edited |
| 53 | Terminal | No | |
| 54 | A guide for the next step | No | The app says what fits a model, not what to try |
| 55 | One history | Partly | Each run and model keeps its origin. No single timeline |

### Leaving the lab

| No. | Requirement | Today | What is there, and what is missing |
|---|---|---|---|
| 56 | Package and test outside | No | The model can be exported, without its rules, graph and checks |
| 57 | Model card and parts list | Yes | What was never recorded is shown as missing |

## 4. Creating an experiment, today and as it should be

**Today**, *New experiment* has seven pages: Goal → Models → Capabilities → Optimizations → Data and files → Marking → Summary. Only a name is required.

| Problem | Better |
|---|---|
| You choose capabilities before the plain model was tested, so you guess the cure before you know the problem | Goal, targets, data, then the plain model. Capabilities come in stage 2 |
| Everything is asked once, at the start | A short start, then one small plan for each stage |
| Capabilities and optimizations are two separate lists | One question: "What should change?" Then the sockets that fit |
| The target is one number, set on the marking page | Three targets at the start: quality, what must not get worse, size and speed |
| Nothing tells you what is missing | Each stage lists what it needs before it can run |

## 5. What to keep and what to simplify

**Keep:** the look, Chat, the model store, the memory protection, the layer view, the pipelines, the job list, tests with statistics, reports, private experiments, backup, savepoints and the catalogue.

**Simplify:**

| Now | Change to |
|---|---|
| Five lists: 19 capability kinds, 18 optimizations, 27 pipelines, 56 library cards, 555 catalogue entries | **One toolbox.** Each entry is a block that runs, or a description you can build a block from. The label says which |
| Three ways to add a method: built-in kind, defined capability, own code | One: a block |
| Pages: Experiment, Models, Visualizer, Knowledge graph, Pipelines, Chat, Benchmarks, Library, Methods | **Five:** Experiment, Model bench (Models, Visualizer), Toolbox (Library, Methods, Pipelines), Chat, Computers. Tests and graphs move into the experiment |
| Eight experiment tabs | Stages first. Data, blocks and results open inside a stage |
| 37 documents, many of them old plans | This page, the requirements, one guide and the reference. Old plans go to the archive |

**Do not start again from zero.** The parts that are hard to build already exist and are tested. What is missing sits between them.

## 6. Parts of a use case that can serve every experiment

These ideas hold for any subject. Several are already in [lab/quality.py](../../lab/quality.py). The fields, rules and values stay in the experiment.

| Reusable part | What it does | Socket | In the app today |
|---|---|---|---|
| Tables to graph | Turns tables into linked records and checks them against the allowed types | Data job | Yes, from one table of things and one of links |
| Fact selector | Gives the model only the records that belong to the question | Step | Yes, the neighbors of a thing in the graph. Own conditions need code |
| Answer contract | One definition of the answer's fields, used by prompt, format and check | Step, word filter | Partly |
| Answer checker with a trap test | Finds wrong answers, and proves it by catching answers broken on purpose | Step | Partly. The trap test exists for the marking, not for your own checker |
| Matched pairs | Makes two cases that differ in one fact, and checks that only one changed | Data job, measure | Partly. The check exists, the maker does not |
| Second calculation | Works out the right answer in two independent ways and compares | Data job | Yes, when a rules file decides. Not with your own code |
| Review and release of answers | A person approves each reference answer | Data job | Yes, with a sheet that hides the stored answer |
| Made-up practice data | Repeatable from the same seed | Data job | No |
| Data manifest | One fingerprint for sources, code and result | Data job | Partly |

**Stays in your experiment:** the vocabulary, the limits, the decision order and the wording of answers.

## 7. The architecture to aim for

```mermaid
flowchart TB
  W["Screen · commands · Python kit · agents"] --> C
  subgraph C["Small core"]
    E["Experiments<br/>and stages"]
    B["Blocks<br/>8 sockets"]
    J["Jobs"]
    P["Proof<br/>tests, history"]
  end
  T["Toolbox<br/>shared blocks"] --> B
  X["Your experiment<br/>own blocks and data"] --> B
  J --> R{"Where to run"}
  R --> L["This computer"]
  R --> D["Docker"]
  R --> K["Rented computer"]
  P --> REL["Release<br/>model and its outside parts"]
```

**Three rules keep it simple:**

1. Every method is a block. The built-in ones use the same contract as yours.
2. The core knows experiments, stages, blocks, jobs and proof. It knows no use case and no technique.
3. Where a job runs is a setting. It is never part of a block.

## 8. Order of work

Each step is useful alone. Nothing here is started before you approve it.

| Step | What | Why here | Requirements |
|---|---|---|---|
| 1 | Approve or correct the two reports. Archive the old plans | One source of truth | |
| 2 | Be honest on screen: mark the techniques that cannot be connected yet, and repair the starter | Small, and stops a false impression | 28, 37 |
| 3 | **Stages**, and the new order of setup | You need it for your first real experiment | 10 to 13, 16, 43, 44 |
| 4 | **The block contract**, with step, measure and data job. Rebuild your six capabilities with it | Proves the main idea on a real case | 27, 32, 34, 40, 47 |
| 5 | Your own llama.cpp build, context size, thinking, and choice of card | Independent of the rest. Opens your drive experiment | 3 to 5, 18 |
| 6 | Word filter, layer part, trainer and model operation sockets | Deeper changes, after the contract is proven | 20, 23 to 25, 32 |
| 7 | One toolbox and five pages | Easier once everything is a block | 14, 29 |
| 8 | Add code on screen, with an editor | Needs the contract, so that uploads can be checked | 33, 52 |
| 9 | Release with rules, graph and checks | Needs a result worth releasing | 56 |
| 10 | Docker at home, then a server with a login | Same app, one more place to run | 2, 6 |
| 11 | Python kit, guide, terminal | Best built on finished parts | 51, 53, 54 |

**The risks I see:**

- **Building more before using it.** Steps 3 and 4 should be shaped by one real experiment, not by imagination.
- **Two agents changing the same code.** Another session has also been working on `main`. Give each one its own step.
- **A contract that grows.** If a block needs a special case in the core, the contract is wrong. Stop and correct the contract.

## 9. What you can do with it now

These work without any of the steps above:

1. Create an experiment and add your files. For Excel and similar files, use *Match the columns*.
2. Test the **plain model** and see the score with its uncertainty.
3. Add facts, rules and an answer check, one at a time, and compare each test with the plain model.
4. Train one adapter on your reviewed examples, and test it on the same questions.
5. Prune or compress a copy, and compare again.

**Until stages exist, name each test after its stage,** such as `S1 plain`, `S2 rules`, `S3 adapter`. That keeps the comparison readable, and it can be sorted into real stages later.

**What I did not check:** whether any technique improves your model. No scored model test of your own experiment exists yet, so nobody can know.
