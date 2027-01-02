# NeuroSLM Lab

A workstation on your own computer for working on small language models. Load an experiment, test a model, add capabilities to it, switch its layers off, train or shrink a copy, and measure what each change did. Models, data and results stay on your computer.

## Start

You need Windows or Linux, [uv](https://docs.astral.sh/uv/), Node 22 or newer, Git, and an NVIDIA GPU. For GGUF models, also install llama.cpp (`winget install llama.cpp`). Run commands in Git Bash on Windows.

```bash
./start.sh setup           # install dependencies, also after an update
./start.sh download e2b    # smallest Gemma 4, 10 GB. Also: e4b, 12b, or a name like Qwen/Qwen3-0.6B
./start.sh all             # open the app at http://127.0.0.1:5173
```

Run `./start.sh` alone for a menu, and `./start.sh check` to run every test.

## Everything is an experiment

An experiment is a folder with a question, its models, data, documents, capabilities and results. **You load one at a time, and every page then shows only that one.** The app opens on a start screen with four tools (create an experiment, chat with a model, visualize a model, load a model) and all your experiments below them. Chat, the Visualizer, Models and the Library also work without an experiment.

| Page | Use it to |
|---|---|
| **Experiment** | Its plan, files, capabilities, tests and what is still missing |
| **Models** | Load or download models, look inside, see what can be done with each one |
| **Visualizer** | See every layer of a model. Switch off, remove, move and copy layers, measure the effect, then build, prune, train and compress the result |
| **Chat** | Talk to a model, compare several, or ask a whole table of questions and have every reply marked |
| **Knowledge graph** | Look at the facts and links of this experiment |
| **Pipelines** | Train, distill, prune, compress or convert a copy, with a live log. Choose from 21 file formats |
| **Tests** | Find out how good a model is and whether a change helped: set up, watch, read every answer, compare, print a report. [How it works](docs/guides/TESTS.md) |
| **Library** | What you can do to a model and how to start it, a reference book of 555 methods, and what every measure means. [How it works](docs/LIBRARY.md) |

Two experiments come with the lab:

- **EXP-000, Compression and first checks:** the first tests made while building the lab. It is finished.
- **EXP-001, Atlas demo:** a small made-up knowledge graph about Maya, Atlas and Nova. Use it to try things.

## Guides

Every page of the app has a **Guide** button at the top. It says what the page is for, explains each part, and can walk you through the page.

| Guide | Read it to |
|---|---|
| [Handbook](docs/guides/HANDBOOK.md) | Learn every page of the app: what it is for, its parts, and the steps of common tasks |
| [Working with experiments](docs/EXPERIMENTS.md) | Create one and get results you can trust |
| [Preparing data](docs/DATA.md) and [data formats](docs/DATA-FORMATS.md) | Write or request the files |
| [Capabilities](docs/TECHNIQUES.md) | See what you can add to a model |
| [The library](docs/LIBRARY.md) | Add methods, tools and results, by hand, with an AI or from a table |
| [Scoring](docs/SCORING.md) | How answers are marked, when an AI judge counts, how sure a score is, whether a change worked |
| [Pruning rules](docs/PRUNING.md) | Remove parts of a model safely |
| [Pipelines, how they work](docs/guides/PIPELINES.md) | Make a new version of a model: what each operation does, every setting, and how it can go wrong |
| [File formats](docs/FORMATS.md) | Choose a format for your hardware, and check that a compressed copy is right |
| [Architecture](docs/ARCHITECTURE.md) | See how every part of the lab fits together, with diagrams |
| [The lab for agents and scripts](docs/guides/API.md) | Use the lab from a program: every address that is described so far, with its fields and examples |
| [Adding to the lab](docs/EXTENDING.md) | Add a capability, file type or pipeline |
| [Model engineering manual](docs/Gemma-4-Model-Engineering.md) | Understand the methods in depth |

**Where this is going:** [the vision, the checklist and the roadmap](docs/vision/README.md).

Plans and background: [master plan](docs/plans/00-Master-Plan.md), [optimizations and what is next](docs/plans/02-optimizations.md), [automated reports](docs/plans/03-automated-reports.md), [browser workbench roadmap](docs/plans/03-Browser-Model-Workbench-Roadmap.md), [proposal for the experiment platform](docs/plans/04-experiment-platform-proposal.md), [proposal for a method library and richer testing](docs/plans/05-library-testing-and-reports.md), [proposal for the lab agent, with a map of every control and address](docs/lab-agent/README.md), [future: your own inference engine](docs/plans/2026-12-31-own-inference-engine.md), [gap analysis of every screen](docs/requirements/3-SCREEN-GAP-ANALYSIS.md), [specification of the first use case](docs/Gemma-4-Mentor-Lab-Build-Spec.md).

Coding agents start with [AGENTS.md](AGENTS.md). Changes are in [CHANGELOG.md](CHANGELOG.md), and [SECURITY.md](SECURITY.md) says how to report a problem.

## Good to know

- Original models are never changed. Every operation makes a new copy inside the experiment. New downloads are locked and fingerprinted, and you can do the same for models you already have.
- One model job runs at a time. Chat waits while it runs. Training that is interrupted goes on where it was.
- Every model has papers: a model card and a parts list, on its page or with `./start.sh passport card MODEL`.
- `./start.sh audit` looks for known security problems in the packages. `./start.sh parts` writes the lab's own parts lists.
- Git stores each experiment's definition, data, documents and test results. It does not store models, adapters, chats or `runs/`. `./start.sh experiment backup FOLDER` saves every experiment with its chats as a zip and names the models it left out. Bring one back on the start screen, or with `./start.sh experiment restore FILE`.
- The people, companies and policies in both experiments are fictional.
- The app only accepts connections from this computer.
- Each model has its own licence. Read it before you share a changed copy.
