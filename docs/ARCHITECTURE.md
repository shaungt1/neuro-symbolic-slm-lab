# Architecture

This is the map of the whole lab: every part, what it does, where its files are, and how the parts talk to each other. It describes the code as it is now, not a plan.

**One idea explains most of it: an experiment is a folder.** You load one experiment at a time. Every page then reads and writes that folder only.

Contents: [the whole system](#1-the-whole-system) · [an experiment](#2-an-experiment) · [what is on disk](#3-what-is-on-disk) · [one chat message](#4-one-chat-message) · [one pipeline](#5-one-pipeline) · [a test](#6-a-test) · [adding files](#7-adding-files) · [capabilities](#8-capabilities) · [model surgery](#9-model-surgery) · [models in memory](#10-models-in-memory) · [code map](#11-code-map) · [web addresses](#12-web-addresses-the-pages-call) · [safety rules](#13-safety-rules) · [limits](#14-known-limits)

## 1. The whole system

```mermaid
flowchart TB
  subgraph Browser["Your browser"]
    UI["Start screen, and three sections<br/>Plan and set up: Experiment, Models, Knowledge graph, Library<br/>Change models: Visualizer, Pipelines<br/>Run and test: Chat, Tests"]
  end
  subgraph Server["Lab server (Python), this computer only"]
    Routes["Routes<br/>lab/routes, lab/api.py"]
    Services["Services<br/>store, workspace, quality, benchmark, bulk,<br/>pipelines, jobs, index, hub, assistant"]
    Engine["Model engine<br/>runs, models, llama, surgery, workbench"]
  end
  subgraph Work["Separate processes, one per job"]
    Ops["Train, shrink, convert, test, download<br/>lab/operations, lab/benchmark, lab/hub"]
  end
  subgraph Disk["Your disk"]
    Exp["experiments/<br/>one folder each"]
    Orig["models/<br/>original downloads"]
    State["runs/<br/>job logs, search index"]
  end
  UI -- "requests" --> Routes
  UI <-- "live answers (WebSocket)" --> Routes
  Routes --> Services
  Routes --> Engine
  Services -- "starts" --> Ops
  Services --> Exp
  Services --> State
  Engine -- "reads" --> Orig
  Engine -- "reads models, saves chats" --> Exp
  Ops -- "reads" --> Orig
  Ops -- "writes results" --> Exp
```

| Layer | Job | Rule |
|---|---|---|
| **Pages** (`web/src`) | Show things and collect input | Hold no experiment rules. Forms are built from lists the server sends |
| **Routes** (`lab/routes`) | Check a request and pass it on | No work happens here |
| **Services** (`lab/*.py`) | Do the work | Usable from the pages, the terminal and tests alike |
| **Plug-ins** (`experiments/<id>/extensions` and `plugins`, `lab/extensions`, `lab/techniques`, `lab/usecases`) | Add new abilities | An experiment's own are read again whenever the file changes and are seen by that experiment alone. Shared ones are found at start. No other file changes |
| **Files** | Keep the record | The files are the truth. The database can be deleted and is rebuilt |

## 2. An experiment

```mermaid
erDiagram
  EXPERIMENT ||--o{ RESOURCE : "owns files"
  EXPERIMENT ||--o{ CAPABILITY : "adds to a model"
  EXPERIMENT ||--|| TASK : "asks and marks with"
  EXPERIMENT ||--|| SUCCESS : "aims for"
  EXPERIMENT }o--o{ MODEL : "uses"
  EXPERIMENT ||--o{ VARIANT : "produces"
  EXPERIMENT ||--o{ TEST : "scores"
  EXPERIMENT ||--o{ CHAT : "keeps"
  EXPERIMENT ||--o{ STUDY : "measures layers in"
  CAPABILITY }o--o{ RESOURCE : "reads"
  VARIANT }o--|| MODEL : "is a copy of"
  TEST }o--|| RESOURCE : "asks one question set"
  EXPERIMENT {
    string id "EXP-001"
    string name
    string goal
    string question
    string expectation
    string conclusion
  }
  RESOURCE {
    string kind "questions, graph, rules ..."
    string source "where it came from"
    string made_by
    string reviewed_by "empty until a person checks it"
    string sha256
  }
  CAPABILITY {
    string kind
    map settings
    map uses "role to file"
  }
```

All of this is in one readable file, `experiment.yaml`. The classes that define it are in [store.py](../lab/store.py). An invalid definition cannot be saved.

**What "loaded" means.** The page keeps one experiment in memory ([session.tsx](../web/src/session.tsx)). Loading another one replaces it, resets the chat, and starts with every capability off, so you see the plain model first. The server enforces the same boundary: a request that names a graph, capability or data file is refused unless it belongs to the named experiment.

```mermaid
stateDiagram-v2
  [*] --> None: start screen
  None --> Loaded: load or create an experiment
  Loaded --> Loaded: load another one, everything is swapped
  Loaded --> None: close it
  state None {
    [*] --> Free: Chat, Visualizer, Models and Library with the original models
  }
  state Loaded {
    [*] --> OwnThings: its models, files, graphs, capabilities, pipelines, tests and chats
  }
```

## 3. What is on disk

```text
neuro-symbolic-slm-lab/
├── start.sh                     every command starts here
├── models/                      original downloads, shared, never changed
├── experiments/
│   └── exp-001-atlas-demo/
│       ├── experiment.yaml      the definition
│       ├── data/                questions, training examples, tables
│       ├── knowledge/           graphs, link meanings, rules, vocabularies
│       ├── documents/           PDFs, pictures, notes
│       ├── prompts/             prompt files
│       ├── configs/             saved pipeline and test settings
│       ├── models/              models this experiment made        (not in Git)
│       ├── adapters/            adapters this experiment trained  (not in Git)
│       ├── tests/<id>/          every scored test, with every answer
│       ├── surgery/             saved layer measurements
│       ├── handovers/           folders for another computer
│       ├── runs/                chats, and question lists in bulk/ (not in Git)
│       └── trash/               files you removed                 (not in Git)
├── runs/                        job logs, uploads waiting for review, savepoints,
│                                tools for other formats, lab.db   (not in Git)
├── library/                     one card per method, tool, measure and model family
├── docs/reference/              the catalogue: 555 described methods, reference only
├── lab/                         the server
├── web/                         the pages
├── tests/                       automatic checks of the code
├── tools/                       converters installed on first use  (not in Git)
└── docs/                        these guides
```

A folder appears when something is first saved in it. The exact folder for each file type is in [DATA-FORMATS.md](DATA-FORMATS.md).

These places can be moved with environment variables: `LAB_MODELS`, `LAB_EXPERIMENTS`, `LAB_STATE` and `LAB_KEYS`. Saved API keys are the one thing kept outside the project: in `%LOCALAPPDATA%\NeuroSLM Lab` on Windows. A lab started with its own `LAB_STATE` keeps its keys there, so a copy or a test never touches yours.

**Models on other drives.** Models are large, so they do not have to live in the project. On the Models page, the Folders tab adds a folder on any drive. The lab looks through it for GGUF files (also split ones), model folders with safetensors weights, and the folders of Ollama, LM Studio and Hugging Face. It reads them where they are. You can also choose where new downloads go, and move a model to another drive. The list is kept in `runs/model-folders.json`, on this computer only.

```mermaid
flowchart LR
  Own["models/"] --> List["One list of models"]
  Drive["Folder on another drive"] -- "scan reads only the headers" --> Map["runs/model-folders.json"]
  Ollama["Ollama, LM Studio,<br/>Hugging Face folders"] -- "scan" --> Map
  Map --> List
  List --> Use["Chat, tests, pipelines"]
```

**Protecting originals.** Nothing in the lab writes to an original. Protecting one ([originals.py](../lab/originals.py)) goes further: it records the checksum of every file in `runs/originals/` and makes the files read-only. New downloads are protected at once. For models you already had, press **Protect it** on the model's page. If a file changes later, the lab marks the model and refuses to chat, test or build from it until you download it again or accept the new files. An experiment points to its originals, and every operation makes its own copy. **Make a full copy** puts a complete second copy in the experiment, for when you want to edit files yourself.

A drive that is not connected keeps its models in the list, marked as not connected, so experiments keep their names. A model the lab cannot use stays visible with the reason. Moving copies every file, compares the fingerprints, and removes the first copy only when all of them match.

**The search index.** `runs/lab.db` is a SQLite database. It makes long lists and search fast. Each time a list is opened, files that changed since the last time are read again. Deleting it loses nothing.

```mermaid
flowchart LR
  F["Files in experiments/ and runs/"] -- "changed since last time?" --> S["index.sync"]
  S --> D[("runs/lab.db")]
  D --> L["Lists, counts, search"]
  F -- "full details" --> P["Pages"]
```

## 4. One chat message

```mermaid
sequenceDiagram
  participant You
  participant Page as Chat page
  participant Api as lab/api.py
  participant Run as lab/runs.py
  participant Task as Experiment task
  participant Eng as Engine
  You->>Page: send a prompt
  Page->>Api: request with the experiment, models and switches
  Api->>Run: execute
  Run->>Task: build the prompt from the chosen capabilities
  Task-->>Run: exact messages and facts
  Run->>Eng: load the model, or reuse it
  Eng->>Eng: switch the chosen layers off
  loop each piece of text
    Eng-->>Page: text as it is written
  end
  Run->>Task: check the answer
  Task-->>Run: checks, and what the rules would decide
  Run->>Run: save the chat in the experiment
  Run-->>Page: result, timing and memory
```

- The step list on the right of the chat shows these events, including the exact prompt.
- The model's answer is never edited. Checks and rule decisions are shown beside it.
- With several models, the lab answers at the same time if they fit in memory, and one after another if not.
- One request runs at a time. A lock is shared with pipelines, so a chat and a training job never compete for the GPU.

**How the prompt is put together**, in this order: the experiment's instructions, each chosen capability's text, the facts, the question's own context, the question.

### A whole list of questions

Chat has a second mode, **Question list**. It asks a table of questions, for a quick comparison without setting up a scored test.

```mermaid
flowchart LR
  Table["Excel, CSV, JSON"] --> Guess["Guess what each column is"]
  Guess --> You["You check the columns<br/>and how to mark"]
  You --> Ask["Ask each question<br/>for every model and capability choice"]
  Ask --> Line["Save the reply at once<br/>answers.jsonl"]
  Line --> Mark["Mark it with grading.py"]
  Mark --> Sum["Score, likely range,<br/>what changed against the control"]
```

The table and all replies stay in `runs/bulk/ID/` of the experiment, or of the lab when none is loaded. The asking runs in the background, so you can leave or reload the page. A stopped run continues where it ended. With the switch **Four answers at once**, a GGUF model answers four questions side by side. Marks are worked out again when you change the columns, so nothing has to be asked twice. Questions of a final test are refused here.

## 5. One pipeline

```mermaid
flowchart TB
  Form["Form or pasted JSON"] --> Check["pipelines.command<br/>checks every value"]
  Check -- "a problem" --> Form
  Check --> Queue{"Which queue?"}
  Queue -- "uses a model" --> M["Model queue<br/>one at a time"]
  Queue -- "download" --> D["Download queue<br/>two at a time"]
  Queue -- "only reads and copies files" --> F["File queue<br/>two at a time"]
  M --> Free["Unload chat models"]
  Free --> P["New process: lab.operations,<br/>lab.benchmark or lab.formats"]
  D --> H["New process: lab.hub or lab.download"]
  F --> O["New process: lab.originals or lab.formats"]
  P --> Temp["Hidden folder while it works"]
  Temp -- "finished" --> Out["experiment/models, adapters or tests"]
  Temp -- "failed or stopped" --> Gone["Removed. Nothing half-finished stays"]
  P --> Log["runs/jobs/ID.log<br/>shown live"]
  H --> Orig["models/"]
```

A test is the exception to "nothing half-finished stays": its answers are saved one by one, so a stopped test keeps what it has and is marked as partial.

| Group | Pipelines | Result |
|---|---|---|
| Measure | Test a model | A test with every answer |
| Train | Fine-tune (QLoRA, LoRA, DoRA, or every weight), learn from a larger model, learn from preferences, merge an adapter, average or combine models | An adapter, or a new model |
| Shrink | Prune channels, remove layers, remove unused experts, build a changed layer plan, save switched-off parts, quantize (GGUF), quantize for PyTorch, quantize for another program | A new model. For a format this computer cannot make: a hand-over folder |
| Check | Check a quantized copy against its parent | `checks.json` beside the copy |
| Look inside | Measure the experts, export a graph to look at | A count on the page of the model, or an ONNX file |
| Models | Download a model, move a model to another drive, protect an original, make a full copy | An original in `models/` or in your chosen folder, or a copy in the experiment |

What each pipeline does, every setting, and how it can go wrong is in [guides/PIPELINES.md](guides/PIPELINES.md). That file is written by `./start.sh manual` from [manual.py](../lab/manual.py) and [pipelines.py](../lab/pipelines.py), and `./start.sh check` fails when it is out of date. The Pipelines page shows the same text. Before a start, [review.py](../lab/review.py) says whether the work fits on the drive and the card, and how long it took before.

Tests are documented the same way: [guides/TESTS.md](guides/TESTS.md) is written by the same command from [testguide.py](../lab/testguide.py), and the Tests page shows it under "How it works". For every answer, a test also saves the steps the lab took and when, so that one answer can be opened and followed from the question to the mark. A test that is running can be read but not renamed, repeated or compared.

Every page has a guide. Its text is one file in [lab/guides/](../lab/guides/), checked by [pageguide.py](../lab/pageguide.py) and given to the pages by `GET /api/guides`. The Guide button, the walkthrough, the help window and the [handbook](guides/HANDBOOK.md) all show that one text. A part of a page is found by its `data-guide` mark or by the name of its tab. `tests/test_pageguide.py` fails when a page has no guide, or when a guide names a part that is no longer there. To explain a new page, add a file and the marks. No other code changes.

Every new model has a `model.json` with its parent, the reason you gave, all settings, a fingerprint of the data, and the sizes. That is how the Models page draws the family tree.

### Other formats

Most formats need a tool whose packages would clash with the lab's own. So each tool gets its own Python environment, and the lab talks to it as a separate program. The full list, what was tried, and the rules for checking are in [FORMATS.md](FORMATS.md).

```mermaid
flowchart LR
  subgraph Lab["Lab server"]
    Work["work.py<br/>names, folders, report"]
    Talk["talk.py<br/>starts and stops the helper"]
  end
  subgraph Tool["runs/toolchains/TOOL, its own Python"]
    Make["runner.py make"]
    Serve["runner.py serve<br/>model stays loaded"]
  end
  Work --> Make -- "hidden folder, then renamed" --> Copy["experiment/models/NAME"]
  Copy --> Check["checks.py<br/>compare with the parent"] --> Report["checks.json"]
  Chat["Chat, question lists, tests"] --> Talk
  Talk -- "word numbers, one line of JSON each" --> Serve
  Serve -- "next words" --> Talk
  Work -- "cannot be made here" --> Hand["experiment/handovers/NAME<br/>script, texts, steps, checks"]
```

## 6. A test

```mermaid
flowchart LR
  Q["Question set"] --> Ask
  C["Chosen capabilities"] --> Ask["Ask one question"]
  M["Model + precision + adapter<br/>+ layers switched off"] --> Ask
  Ask --> Mark["Mark the answer<br/>against the expected one"]
  Mark --> Save["Save this answer at once<br/>predictions.jsonl"]
  Save -- "next question" --> Ask
  Save --> Sum["Scores: accuracy, precision,<br/>recall, F1, uncertainty, speed"]
  Person["Your own marks<br/>grades.json"] --> Sum
  Sum --> Cmp["Compare tests, report"]
```

| File in `tests/<id>/` | Contents |
|---|---|
| `manifest.json` | Model, settings, capabilities, question set, code version, fingerprints |
| `predictions.jsonl` | One line per question: exact prompt, answer, marks, timing |
| `summary.json` | Scores as they were when the test ended |
| `grades.json` | Marks given by a person. They count over the automatic ones, and both are kept |
| `judgements.json` | Marks given by AI judges, per rubric and model, and a person's marks per rubric. They change a score only after the exam |

Scores on the page are always worked out again from the raw answers.

**Kinds of comparison**, all from the Tests page: the plain model, one capability alone, each one added in turn, all together, all but one, and software without any model. Comparing warns you when two tests used different questions, prompts or limits.

**The final test is protected.** The first time a `test` set is opened, the question, target and marking are recorded. The page shows it if you change them later.

## 7. Adding files

```mermaid
flowchart LR
  U["Upload, zip, paste<br/>or assistant draft"] --> W["Waiting area<br/>runs/, joins nothing"]
  W --> G["Guess the type"]
  P["Public set, or a table<br/>with other columns"] --> M["Match the columns<br/>lab/importing.py"] --> W
  G --> K["Check contents<br/>lab/resources.py"]
  K -- "errors, with line numbers" --> Fix["Fix and try again"]
  K -- "no errors" --> You["You confirm type and purpose"]
  You --> A["Copied into the experiment<br/>with source and fingerprint"]
  A --> R["A person reviews it"]
  A --> QC["Quality checks<br/>lab/quality.py"]
```

One table in [resources.py](../lab/resources.py) defines every file type. The checks, the "what it needs" explanations, the data brief and [DATA-FORMATS.md](DATA-FORMATS.md) are all made from it, so they cannot disagree.

**Quality checks** look for: a question used in two sets, near copies between training and test, text that looks private, answers that contradict the rules, unbalanced outcomes, matched pairs that differ in more than one thing, marking that would accept a wrong answer, graph links that do not fit their definitions, and prompts that are too long for the model.

## 8. Capabilities

A capability is something an experiment adds to a model. It has a **kind** (from the list below), **settings**, and the **files** it uses. Each one is a switch in Chat and in tests.

```mermaid
flowchart LR
  Before["<b>Before the answer</b><br/>Semantic parsing<br/>Worked examples<br/>Knowledge graph<br/>Meaning of the links<br/>Multi-step reasoning<br/>Document lookup<br/>Decision rules<br/>Your own instructions"]
  During["<b>While it answers</b><br/>Fixed answer format<br/>(GGUF models)<br/>Majority vote"]
  Inside["<b>Inside the model</b><br/>Trained behavior<br/>Learned from a larger model"]
  After["<b>After the answer</b><br/>Answer checking<br/>Check and try again<br/>Rule engine decides"]
  Before --> Model(["Model"])
  During --> Model
  Inside -. "changes the weights" .-> Model
  Model --> After
```

Matched pairs is one more kind. It changes only the test.

**How a kind is described.** [framework.json](../lab/framework.json) holds the words: 12 families, 8 templates, 13 ways of applying a method, and an explanation of every shared kind. [framework.py](../lab/framework.py) joins them with what is really there. The class or pipeline that runs a kind, its file, and whether it belongs to the lab or to one experiment are read from the code. A name in the JSON file never makes something run.

```mermaid
flowchart LR
  Words["framework.json<br/>families, templates, methods"] --> Card
  Code["The class or pipeline<br/>that runs the kind"] --> Card
  Files["Files of this experiment"] --> Card
  Card["<b>One card</b><br/>what runs it, what it reads,<br/>how far it is"] --> Stage["A stage"]
  Card -- "its own switch" --> Pool["The pool<br/>settings, never files"]
  Limits["What must be kept apart"] -- "checked before a start" --> Stage
```

**Its own switch.** A capability belongs to its experiment. The switch on its card puts its method, settings, added parts and limits into the pool ([pool.py](../lab/pool.py)), where every experiment can take a copy. Files never go along. An entry of an experiment that stays on this computer is written to `templates/local/`, which Git leaves out.

**What must be kept apart.** Some limits come with a method, and the owner can add more. They are checked at three moments:

| When | What is refused |
|---|---|
| Saving a capability | A limit that names something that is not there, training that its own limits rule out, and training for what only code can do, such as a majority vote |
| Removing one | One that another capability can only work with |
| Starting a stage or a test | Capabilities, models and ways of training that do not go together |

**Trying one without a model** ([trials.py](../lab/trials.py)). The part that code does is measured on practice questions: whether the right records were found, whether the rules reach the right answer, and whether the checker stops answers with known faults. The final test is never used. How much it helps a model is measured by a stage.

Three kinds are listed but need code first: tool use, routing and activation steering. The page marks them that way. [EXTENDING.md](EXTENDING.md) shows how to add one.

**Two ways an experiment can ask and mark:**

- **From its files** ([tasks.py](../lab/tasks.py)). Every new experiment works like this. No code is needed.
- **With its own Python** ([usecases/](../lab/usecases/)). Only EXP-000 does this. Its fictional mentor association is the first example the lab was built on.

## 9. Model surgery

```mermaid
flowchart LR
  Pick["Switch parts off<br/>layer, attention or feed-forward"] --> Live["Takes effect at once<br/>nothing is reloaded or saved"]
  Live --> Chat["Chat, side by side<br/>with the complete model"]
  Live --> Impact["Measure the change"]
  Pick --> Scan["Scan: try every layer<br/>one after another"]
  Scan --> Pick
  Chat --> Decide{"Keep it?"}
  Impact --> Decide
  Decide -- "no" --> Reset["Switch back on"]
  Decide -- "yes" --> Perm["Remove layers, or save<br/>switched-off parts"]
  Perm --> Copy["A new model<br/>the original stays"]
```

**The Visualizer** is the page for this. It draws every layer of a model as a block you can click, drag, copy, switch off or remove.

```mermaid
flowchart LR
  Read["Read the file headers<br/>lab/layers.py"] --> Draw["Blocks for every layer,<br/>its parts and its tensors"]
  Draw --> Design["Your design<br/>order, copies, gaps, switches"]
  Design -- "on every change" --> Est["Estimate: size, parameters,<br/>limits. lab/workbench.py"]
  Design -- "only switched off or removed" --> Live2["Measure or trace now<br/>on the loaded model"]
  Design --> Plan["Jobs tab: build, prune,<br/>train, compress, test"]
  Plan -- "checked as one list" --> Jobs["Job queue. Each step uses<br/>the result of the step before"]
```

- The size and the number of parameters are counted from the file. Memory and speed are marked as estimates.
- Moved, copied and borrowed layers cannot be tried live. The model has to be built first, and the page says so.
- Pruning chosen layers only is possible as a rehearsal. A smaller file needs the same cut in all layers, because every layer has to keep the same width.

- **Measure** compares the next-token predictions of the model with and without the parts, on short sample texts. It shows damage quickly. It does not replace a test.
- **Remove layers** makes a smaller, faster model. It works where layers do not depend on each other. Gemma 4 E2B and E4B share information between layers, so there you use **Save switched-off parts**, which keeps the size.
- Switches work on PyTorch models. A GGUF file cannot be changed this way, so start from the original.

## 10. Models in memory

```mermaid
flowchart TB
  Want["A model is needed"] --> In{"Already loaded?"}
  In -- "yes" --> Use["Use it"]
  In -- "no" --> Type{"Format?"}
  Type -- "GGUF" --> L["llama.cpp server<br/>any GPU, also older ones"]
  Type -- "Original or trained" --> T["PyTorch<br/>BF16, 8-bit or 4-bit"]
  L --> Room["Unload the oldest idle model<br/>if there is no room"]
  T --> Room
  Room --> Fit{"Fits on the GPU?"}
  Fit -- "yes" --> Use
  Fit -- "no" --> Split["Rest goes to normal memory<br/>slower, and shown on the page"]
  Split --> Use
```

Any text model that Transformers can load without running foreign code can be downloaded and used. Training, pruning and conversion are offered per model, based on what its structure supports.

## 11. Many things at once

```mermaid
flowchart LR
  Page1["Page"] -- "POST /jobs" --> Batch["jobs.batch<br/>checks everything first"]
  Batch --> Lanes["Queues: model 1, downloads 2, files 2, cloud 4"]
  Lanes --> Work["Worker threads.<br/>Each job is its own process"]
  Work --> Hub(("events.py"))
  Runs["Chat and question lists"] --> Hub
  Watch["Looks once a second at progress,<br/>logs and changed files"] --> Hub
  Hub -- "WebSocket /events" --> Page1
  Hub -- "the same news" --> Page2["Every other open page"]
  Page1 -- "show me this log" --> Hub
```

| Question | How it works here | Where |
|---|---|---|
| Who may use the models? | One request at a time holds a lock: a chat, a question list or a model job. A job waits until a chat has answered | `lock` in [runs.py](../lab/runs.py) |
| What runs beside it? | Downloads, checking and copying originals, and waiting for a rented computer. They need no graphics card | `LANES` in [jobs.py](../lab/jobs.py) |
| What about steps that build on each other? | A job starts when the jobs it needs are finished, also when they are in another queue. If one of them fails, the job is skipped | `pick`, `unmet` |
| How do pages learn about changes? | Every change is published once and reaches every open page. A slow page keeps only the newest note about each thing, so it can never fill the memory | [events.py](../lab/events.py) |
| And without that connection? | The page tries again after 1, 2, 4 seconds and so on, up to 30. Until then it asks regularly. Even with a connection it looks now and then | [news.ts](../web/src/news.ts), `usePoll` |

### When something breaks

| What breaks | What happens |
|---|---|
| A job fails or cannot start | Its message and log stay, the queue goes on, and **Start again** repeats it with the same settings |
| The lab is closed or crashes | Its jobs and model servers end with it on Windows. At the next start the jobs are marked as interrupted, and half-finished folders are removed |
| The page is closed | Jobs and question lists go on. A chat answer stops |
| A question list is interrupted | Every reply was saved at once. **Ask** continues with the open questions |
| A model fails three questions in a row | The list stops and says why, instead of failing hundreds of times |
| The drive is nearly full | Work that makes a model is refused before it starts. So are downloads, copies and moves |
| Power fails while a file is written | The old file is still complete, because a new one replaces it in one step. A damaged job file hides nothing else |
| A job hangs | After five minutes without output, its row says so. You decide whether to stop it |
| The lab is closed during a cloud run | The run goes on in AWS and ends by itself. **Start again** finds it and collects the result |
| A cloud run cannot be stopped | The job stays on the list and is still watched, because it costs money |
| An original changes | It is refused until you accept or replace it |
| Training is interrupted | It saved its state every 5 minutes, or every 30 for full fine-tuning. Start it again with the same settings and it goes on from there, with the same result. In a terminal, `--fresh` starts over instead. See [savepoints.py](../lab/savepoints.py) |

## 12. Code map

### Server

| Area | Files |
|---|---|
| Entry | [api.py](../lab/api.py) server and live answers · [launch.py](../lab/launch.py) starts server and pages · [routes/](../lab/routes/) one file per area |
| Experiments | [store.py](../lab/store.py) definition, IDs, saving · [scope.py](../lab/scope.py) which models and adapters an experiment may use · [stages.py](../lab/stages.py) the steps of an experiment, what each would run, its scorecard, and a preview of capabilities without a model · [describe.py](../lab/describe.py) what one file is and what uses it · [history.py](../lab/history.py) what happened, read from the records · [workspace.py](../lab/workspace.py) files, capabilities, what is missing, data brief, export, terminal commands · [index.py](../lab/index.py) search index · [paths.py](../lab/paths.py) locations |
| Catalogue | [catalogue.py](../lab/catalogue.py) reads `docs/reference/capabilities.yaml`: 555 described methods, searchable, the source of every information dialog and of the shelf **Look it up** of the Library. It also knows which entries this lab can run, from `described_by` on the cards. Reference only, nothing runs. Guide: [reference/README.md](reference/README.md) |
| Library | [library.py](../lab/library.py) cards, checks, what fits a model, upkeep list · [intake.py](../lab/intake.py) inbox, AI drafts, table import. Guide: [LIBRARY.md](LIBRARY.md) |
| Data | [resources.py](../lab/resources.py) file types and checks · [quality.py](../lab/quality.py) deeper checks, graph from tables, review sheets · [importing.py](../lab/importing.py) tables with any columns, public question sets · [explore.py](../lab/explore.py) what is in the data, leaks, near copies · [graph.py](../lab/graph.py) graphs for the viewer and prompt · [rules.py](../lab/rules.py) decision rules |
| Capabilities | [capabilities.py](../lab/capabilities.py) the shared kinds, and the loader for an experiment's own · [framework.py](../lab/framework.py) what runs each one, recommendations, and what must be kept apart · [pool.py](../lab/pool.py) the ones every experiment may use · [trials.py](../lab/trials.py) trying them without a model · [reading.py](../lab/reading.py) reading a request with a vocabulary · [designs.py](../lab/designs.py) methods defined in an experiment · [drafts.py](../lab/drafts.py) drafts by the assistant, checked and never saved · [tasks.py](../lab/tasks.py) asking and grading from files, and the hooks a plug-in overrides · [extensions/](../lab/extensions/) kinds every experiment may use · [usecases/](../lab/usecases/) finds the plug-in an experiment names, in its own folder first · [techniques/](../lab/techniques/) how a capability joins a prompt. An experiment's own code is in `experiments/<id>/extensions/` and `experiments/<id>/plugins/`, never here |
| Running models | [runs.py](../lab/runs.py) one chat request · [live.py](../lab/live.py) work that goes on when its page is closed, and following it from another page · [chats.py](../lab/chats.py) saved answers put together as whole chats · [models.py](../lab/models.py) list, load, unload · [llama.py](../lab/llama.py) GGUF · [devices.py](../lab/devices.py) GPUs · [optimizations.py](../lab/optimizations.py) speed switches and what applies to each model · [families.py](../lab/families.py) what a model's structure allows |
| Changing models | [operations.py](../lab/operations.py) train, prune, remove, merge, compress · [distill.py](../lab/distill.py) · [experts.py](../lab/experts.py) mixture of experts: measure, trim, combine, and averaging models · [export.py](../lab/export.py), [gguf_convert.py](../lab/gguf_convert.py), [onnx_export.py](../lab/onnx_export.py) formats made with the lab's own packages · [formats/](../lab/formats/) every other format · [surgery.py](../lab/surgery.py) live switches, measuring and tracing · [workbench.py](../lab/workbench.py) layer designs and estimates |
| Looking inside | [layers.py](../lab/layers.py) layer list · [viewer.py](../lab/viewer.py) Netron graph viewer |
| Background work | [pipelines.py](../lab/pipelines.py) forms and checks · [manual.py](../lab/manual.py) what each one does, in words · [testguide.py](../lab/testguide.py) the same for tests · [pageguide.py](../lab/pageguide.py) the same for every page, from [guides/](../lab/guides/) · [apiguide.py](../lab/apiguide.py) the same for the addresses agents use, from the routes themselves · [review.py](../lab/review.py) the check before a start, for pipelines and for tests · [jobs.py](../lab/jobs.py) queues, logs, stopping, tidying up · [savepoints.py](../lab/savepoints.py) going on after an interruption · [events.py](../lab/events.py) news for the pages · [cloud.py](../lab/cloud.py) one training run on a rented computer, with [aws/](../lab/aws/) for the setup and the start script. Guide: [CLOUD.md](vision/CLOUD.md) |
| Measuring | [bulk.py](../lab/bulk.py) question lists from Chat · [benchmark.py](../lab/benchmark.py) tests, comparison, report, and marking saved answers again when a rule changes · [grading.py](../lab/grading.py) is one answer right · [metrics.py](../lab/metrics.py) scores and uncertainty · [measures.py](../lab/measures.py) every library measure of a test · [verdicts.py](../lab/verdicts.py) did a change work · [judges.py](../lab/judges.py) marks by an AI and its exam |
| Keeping it safe | [backup.py](../lab/backup.py) experiments as zip files and back |
| Getting models | [hub.py](../lab/hub.py) search and download from Hugging Face · [download.py](../lab/download.py) the three pinned Gemma models · [folders.py](../lab/folders.py) model folders on any drive, moving models, and giving a finished model its name: when Windows refuses the name, `finish` keeps the model and `waiting` names it at the next start · [originals.py](../lab/originals.py) lock, compare and copy originals · [passport.py](../lab/passport.py) a model card and a parts list (CycloneDX 1.7) from what was recorded |
| Help and machine | [assistant.py](../lab/assistant.py) optional AI help · [keys.py](../lab/keys.py) encrypted keys · [guard.py](../lab/guard.py) memory limit and clean-up · [machine.py](../lab/machine.py) computer profile · [data.py](../lab/data.py) data commands for any experiment, through the task's own hooks |

### How the server files depend on each other

```mermaid
flowchart TB
  routes --> importing & explore & workspace & benchmark & jobs & quality & runs & assistant & hub & library & intake
  intake --> library & assistant
  library --> capabilities & pipelines & families & store
  jobs --> pipelines & runs & cloud
  cloud --> pipelines & models & store
  pipelines -. "starts" .-> operations & benchmark & hub & formats
  models --> formats
  benchmark --> runs & usecases & metrics & grading & judges
  verdicts --> benchmark & measures & library
  judges --> assistant & library
  runs --> usecases & models & surgery & bulk & graphs["graph"]
  bulk --> intake & grading & metrics
  usecases --> tasks
  tasks --> capabilities & resources
  workspace --> capabilities & resources & store
  quality --> tasks & workspace & rules & explore
  importing --> workspace & intake & library & hub
  capabilities --> resources & rules & techniques & extensions
  operations --> models & workbench & export & distill & surgery
  models --> llama & devices & surgery & store
  index --> store
  store --> paths
```

### Pages

| File | What it is |
|---|---|
| [App.tsx](../web/src/App.tsx) | Header, page switching, loading an experiment, the live connection |
| [Help.tsx](../web/src/Help.tsx), [Explain.tsx](../web/src/Explain.tsx) | First steps, the pages (from the guides) and the rules of the lab, and the information icon: one method of the catalogue in full, or the whole catalogue searched |
| [session.tsx](../web/src/session.tsx), [news.ts](../web/src/news.ts) | What every page shares, and the connection for news |
| [Home.tsx](../web/src/Home.tsx), [Picker.tsx](../web/src/Picker.tsx), [Wave.tsx](../web/src/Wave.tsx) | Start screen, and choosing a model: first the source, then the model |
| [Wizard.tsx](../web/src/Wizard.tsx), [Experiments.tsx](../web/src/Experiments.tsx) | Setup of a new experiment, and the experiment page with its tabs, the Report tab included |
| [Import.tsx](../web/src/Import.tsx) | Matching columns, public question sets, marking of a set, what is in the data |
| [Capabilities.tsx](../web/src/Capabilities.tsx), [CapabilityForm.tsx](../web/src/CapabilityForm.tsx) | Capabilities tab: the cards, one card in full, adding one, and the one form that every capability uses |
| [StageCapabilities.tsx](../web/src/StageCapabilities.tsx) | The cards that one stage uses, to drop in or press |
| [DataEdit.tsx](../web/src/DataEdit.tsx), [GraphEdit.tsx](../web/src/GraphEdit.tsx) | Changing rules, vocabularies, checks and tables as a form. Drawing a graph, or making one for every question from its records |
| [Designer.tsx](../web/src/Designer.tsx) | The form of a method that an experiment made itself |
| [Stages.tsx](../web/src/Stages.tsx) | Stages tab: the list, one guided page for each stage, and the scorecard |
| [Tools.tsx](../web/src/Tools.tsx), [Preview.tsx](../web/src/Preview.tsx) | Tools tab, with this experiment's own programs apart from the shared tools, and the preview of capabilities |
| [History.tsx](../web/src/History.tsx) | History tab: the timeline and the chats |
| [Files.tsx](../web/src/Files.tsx), [Reader.tsx](../web/src/Reader.tsx) | Data and Documents tabs, upload and review, thumbnails and readers |
| [Chat.tsx](../web/src/Chat.tsx), [Inspector.tsx](../web/src/Inspector.tsx), [Markdown.tsx](../web/src/Markdown.tsx) | Chat, its settings, the step list, formatted answers |
| [ChatTools.tsx](../web/src/ChatTools.tsx) | What surrounds a chat: the plan, the ways to change the model, earlier chats, and making test questions or training examples from a chat |
| [Bulk.tsx](../web/src/Bulk.tsx) | Question lists in Chat |
| [Visualizer.tsx](../web/src/Visualizer.tsx), [Nodes.tsx](../web/src/Nodes.tsx), [Panels.tsx](../web/src/Panels.tsx) | The layer canvas, its blocks, and the panels for a layer, the result and measuring |
| [Tree.tsx](../web/src/Tree.tsx), [Units.tsx](../web/src/Units.tsx), [Changes.tsx](../web/src/Changes.tsx) | The model as a tree, the channels and heads of a layer, and what changed against the parent. Read by [insides.py](../lab/insides.py) |
| [design.ts](../web/src/design.ts), [Services.tsx](../web/src/Services.tsx) | The layer design as data with undo, and turning it into a list of jobs |
| [Details.tsx](../web/src/Details.tsx) | Everything about one model, and its optimization panel |
| [Graph.tsx](../web/src/Graph.tsx) | Knowledge graph page: look at a graph, change it, or make one |
| [Pipelines.tsx](../web/src/Pipelines.tsx) | The one model you work on, and the four parts of the page |
| [PipelineSetup.tsx](../web/src/PipelineSetup.tsx), [Control.tsx](../web/src/Control.tsx), [Formats.tsx](../web/src/Formats.tsx) | Set up: choose the work, settings, name, check and start. One setting as a field. Choosing a format, and the checks of a copy |
| [PipelineWork.tsx](../web/src/PipelineWork.tsx), [Versions.tsx](../web/src/Versions.tsx) | Running work with its log and settings, and the family tree of the versions |
| [PipelineManual.tsx](../web/src/PipelineManual.tsx), [manual.ts](../web/src/manual.ts), [Pictures.tsx](../web/src/Pictures.tsx) | The documentation in the app, names that say what was done, and the before and after drawings |
| [Tests.tsx](../web/src/Tests.tsx), [testing.ts](../web/src/testing.ts) | The five parts of the Tests page, and its shared types and sums. An experiment's own Tests tab is the same component without "Set up" |
| [TestSetup.tsx](../web/src/TestSetup.tsx), [TestWork.tsx](../web/src/TestWork.tsx) | Set up in four steps with the check before a start, and running tests question by question |
| [TestResults.tsx](../web/src/TestResults.tsx), [TestDetail.tsx](../web/src/TestDetail.tsx), [TestCompare.tsx](../web/src/TestCompare.tsx) | The list of results, one opened test with every step of every answer, and two tests side by side |
| [TestManual.tsx](../web/src/TestManual.tsx), [TestPictures.tsx](../web/src/TestPictures.tsx) | The documentation in the app, and the drawings |
| [Scoring.tsx](../web/src/Scoring.tsx) | Verdicts, every measure, topics, score against size, judges, answers from outside, progress |
| [Insight.tsx](../web/src/Insight.tsx) | Training curve, use of experts |
| [Models.tsx](../web/src/Models.tsx), [Folders.tsx](../web/src/Folders.tsx) | Models, family tree, optimization coverage, downloads, model folders |
| [Library.tsx](../web/src/Library.tsx) | The Library and its three shelves. The third one is here: measures, tools, model families, inbox, adding, upkeep |
| [LibraryUse.tsx](../web/src/LibraryUse.tsx), [cards.tsx](../web/src/cards.tsx) | The shelf **Ready to use** and the page of one method, and what all shelves share |
| [Methods.tsx](../web/src/Methods.tsx) | The shelf **Look it up**: the reference book of 555 methods, and building one of them in the open experiment |
| [About.tsx](../web/src/About.tsx), [Explain.tsx](../web/src/Explain.tsx) | The information dialog of a section, the drawing that shows where a method acts, and one entry of the reference book |
| [Settings.tsx](../web/src/Settings.tsx) | Computer profile, storage, assistant, keys, refresh, reset |
| [Cloud.tsx](../web/src/Cloud.tsx) | Settings for rented computers, and the question before money is spent |
| [Guide.tsx](../web/src/Guide.tsx), [Tour.tsx](../web/src/Tour.tsx), [guides.ts](../web/src/guides.ts) | The guide of the open page, the walkthrough that points at its parts, and reading the guides |
| [access.ts](../web/src/access.ts) | Used by the page tests only: finds controls without a name, skipped headings and similar faults |
| [parts.tsx](../web/src/parts.tsx), [Pick.tsx](../web/src/Pick.tsx), [types.ts](../web/src/types.ts), [style.css](../web/src/style.css) | Shared pieces, the one drop-down list every page uses, data shapes, look. [choosing.ts](../web/src/choosing.ts) chooses from such a list in the page tests |

## 13. Web addresses the pages call

All start with `/api`. `EXP` is an experiment ID. What an agent or a script can send, field by field, is in [guides/API.md](guides/API.md). `./start.sh manual` writes that file from the words beside each route and field, and `tests/test_apiguide.py` fails when a finished area has one without words. An area that is not finished is named there as not described. To finish one, describe its routes and fields and add it to `AREAS` in [apiguide.py](../lab/apiguide.py). A full interactive list is at `http://127.0.0.1:8000/docs` while the lab runs.

| Area | Address | Use |
|---|---|---|
| Experiments | `GET POST /experiments`, `GET PATCH /experiments/EXP` | List, create, load, change |
| | `POST /experiments/EXP/capabilities` | Add one, or copy one from another experiment |
| | `GET /experiments/EXP/brief`, `/export` | Data brief, zip of the experiment |
| | `POST /experiments/restore` | Bring an experiment back from its zip |
| | `GET /kinds` | Goals, file types and capability kinds that forms are built from |
| Capabilities | `GET /framework`, `/framework/recommend` | Everything that can be added, and what could run something new |
| | `GET /experiments/EXP/cards` | Each capability with what runs it, its files, its stages and how far it is |
| | `POST /experiments/EXP/capabilities/new`, `PATCH DELETE /experiments/EXP/capabilities/CAP` | Add a whole one, change it, remove it |
| | `PUT /experiments/EXP/capabilities/CAP/shared` | Its own switch: `{"on": true}` offers it to every experiment |
| | `GET /pool`, `DELETE /pool/ID`, `POST /experiments/EXP/pool/ID` | The offered ones: list, take back, use in an experiment |
| | `GET /experiments/EXP/capabilities/CAP/exam`, `POST .../what-if` | The exam of a checker, and the rules with one fact changed. No model |
| | `POST /experiments/EXP/draft` | A draft of a graph, file or capability by the assistant. Checked, never saved |
| Files | `POST /experiments/EXP/uploads`, `/uploads/TOKEN` | Upload to the waiting area, then accept |
| | `GET /uploads/TOKEN/FILE` | Look at a waiting file |
| | `POST /experiments/EXP/files` | Add a file written in the page |
| | `GET PATCH DELETE /experiments/EXP/files/FILE`, `/raw`, `/thumbnail` | Read, edit, remove, show |
| | `GET POST /experiments/EXP/files/FILE/sheet` | Blind review sheet: download, then upload when filled in |
| | `GET /experiments/EXP/quality`, `/lengths`, `/explore` | Quality checks, and what is in the data |
| | `POST /imports/look`, `/imports/try`, `/experiments/EXP/imports` | Columns of a table or public set, a trial of a recipe, then the result into the waiting area |
| | `POST /experiments/EXP/graphs`, `GET /experiments/EXP/graphs/NAME` | Build a graph from tables, open one |
| | `PUT /experiments/EXP/graphs`, `GET /experiments/EXP/graphs/FILE/edit` | Save a drawn graph, open one to change it |
| | `GET /experiments/EXP/files/FILE/graph-map`, `POST /experiments/EXP/graphs/generate` | How records become graphs, then one for every question |
| Chats | `WebSocket /ws` | Chat, load, unload, measure, scan and trace layers. `{"op": "follow", "id": ID}` joins an answer that is still being written. A chat answer goes on when its page is closed; other work stops |
| | `GET /chats`, `/chats/writing`, `GET DELETE /chats/ID` | Whole chats of an experiment: list, the one being answered now, open, move to the trash |
| News | `WebSocket /events` | Everything that changes. The page can ask for the log of a job |
| | `GET POST /bulk`, `POST /bulk/set`, `GET PUT DELETE /bulk/ID`, `POST DELETE /bulk/ID/run`, `PUT /bulk/ID/mark`, `POST /bulk/ID/keep`, `GET /bulk/ID/export` | Question lists: upload, set up, ask, stop, results, your marks, download |
| | `GET /runs`, `DELETE /runs/ID`, `GET /studies`, `GET /search` | Saved chats, layer measurements, search |
| Models | `GET /models`, `/models/ID/layers`, `/optimizations`, `/documents`, `PUT /models/ID/notes` | What is here and what is inside |
| | `GET /hub/search`, `/hub/details` | Find a model to download |
| | `GET POST DELETE /folders`, `PUT /folders/downloads`, `GET /folders/browse` | Model folders on any drive |
| | `GET /models/ID/layers/N`, `/donors`, `/scans`, `POST /models/ID/design` | One layer in detail, models to borrow layers from, saved scans, estimate of a design |
| | `GET /formats` | Every format, whether its tool is installed, and whether it fits a model |
| | `GET /models/ID/checks`, `PUT …/checks/ROW`, `POST …/checks/ask` | The checks of a compressed copy, your decision on one point, the assistant's opinion |
| | `GET /models/ID/experts` | How often each expert was chosen at the last measurement |
| | `GET /models/ID/card`, `/parts` | Model card and parts list to download |
| | `GET POST /viewer` | Graph viewer |
| Pipelines | `GET /pipelines`, `GET /pipelines/manual`, `POST /pipelines/review`, `GET POST /jobs`, `POST /jobs/check`, `GET /jobs/ID/log`, `/jobs/ID/curve`, `POST /jobs/ID/again`, `DELETE /jobs/ID` | Forms, documentation, the check before a start, start, check only, log, training curve, start again, stop |
| | `GET POST /experiments/EXP/configs`, `DELETE …/configs/PIPELINE/NAME` | Saved settings |
| Tests | `GET /tests`, `/tests/ID`, `/tests/compare`, `PUT /tests/ID/grade` | Results, comparison, your marks |
| Verdicts and judges | `GET, POST /tests/verdict`, `GET /tests/ID/measures`, `/tests/ID/judge/RUBRIC` with `/sheet` and `/marks` | See [SCORING.md](SCORING.md) |
| Answers from outside | `GET, POST /experiments/KEY/answers/SET` | Questions as a file, answers back |
| Library | `GET /library`, `/library/audit`, `/library/plan`, `/library/brief`, `/library/templates/KIND` | Cards, upkeep list, a fair test, instructions for an AI, templates |
| | `POST /library/cards`, `GET DELETE /library/cards/KIND/ID`, `POST /library/check`, `/library/use` | Save, read, remove, check only, add to an experiment |
| | `GET POST /library/inbox`, `/inbox/file`, `/inbox/ID/draft`, `/inbox/ID/answer`, `POST /library/import` | Raw material, AI drafts, tables |
| Computer | `GET /machine`, `/devices`, `POST /refresh`, `/reset` | Profile, free memory, re-read files, unload everything |
| Cloud | `GET PUT /cloud`, `POST /cloud/check`, `/cloud/plan` | Settings, can a run start, price and contents of a run. A run itself is a job with the agreed price |
| Assistant | `GET POST DELETE /assistant`, `POST /assistant/ask`, `/assistant/models` | Connect, disconnect, ask, what a service offers |
| Keys | `GET POST /keys`, `PATCH DELETE /keys/ID` | Save, choose the first one, remove |

## 14. Safety rules

1. **Originals are never changed.** Every operation writes a new folder and refuses a name that is already used. A protected original is read-only, and a change to it is noticed before any work starts. Moving a model, which only you can start, removes the first copy after every byte was compared.
2. **This computer only.** The server listens on `127.0.0.1`. Requests from other websites are refused.
3. **No free commands.** A pipeline is a fixed command with checked values.
4. **No foreign code.** Model repositories that need their own Python, or have no safetensors weights, are refused. Uploaded programs and weight files are refused.
5. **Documents cannot run anything.** Uploaded files are shown as data.
6. **Test questions never train a model.** Test and demo sets cannot be chosen as training data, and the same question cannot be in two sets.
7. **Nobody is invented.** A file counts as reviewed only when a person enters a name. An AI draft stays a draft.
8. **Keys are encrypted and never shown.** Keys you save in Settings are kept in `keys.db` in the private folder of your account, outside the project, so publishing the project can never publish them. A key that an older version saved in `runs/keys.db` is moved there the next time the keys are read. Windows encrypts them for your account. Pages, logs and answers only get the last four characters. A key typed for one session is not saved, and the `.env` file is read but never copied. An experiment marked "local only" is never sent to an outside service, and the lab tells Git to leave its folder out.
9. **Removed files go to `trash/`** inside the experiment.
10. **The computer stays usable.** A model that would leave less than 6 GB of free memory is refused before it is loaded. A model server ends when the lab ends, even if the lab is stopped by force ([guard.py](../lab/guard.py)).
11. **No money without a yes.** The cloud is off at first. Every run shows its highest price and what is sent, and is refused if it could cost more than you agreed to. AWS itself ends it after the hours you allowed. The lab never sees an AWS key.

### Checks of the code itself

| Check | When |
|---|---|
| All tests on Windows and Linux, the pages, and known security problems in the packages | At every push and pull request on GitHub, without models or keys ([check.yml](../.github/workflows/check.yml)) |
| `./start.sh check` | Before you say that you are done |
| `./start.sh audit` | Known security problems, on your computer |

## 15. Known limits

- One model job runs at a time, because each needs the graphics card. Tests ask one question after another, so their speed numbers stay comparable.
- Text only. The picture and sound parts of Gemma are not loaded.
- The Netron graph viewer shows a file. It does not edit it. Editing layers happens in the Visualizer.
- Moving, copying and borrowing layers works for models whose layers do not depend on each other. Gemma 4 E2B and E4B share information between layers, so there layers can only be switched off.
- Full fine-tuning needs much more memory than a 12 GB card. Use QLoRA, or [rent a computer](vision/CLOUD.md).
- The cloud was tested with a stand-in, not yet in a real AWS account. Only training runs there.
- Speed work that is still open is listed in [plans/02-optimizations.md](plans/02-optimizations.md).
