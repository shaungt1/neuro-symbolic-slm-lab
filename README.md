# NeuroSLM Lab

A local workstation for making small language models smaller, faster and more reliable. It runs Gemma 4, adds symbolic techniques around it, trains and compresses copies, and measures what each change did. Models, prompts and results stay on your computer.

## Start

You need Windows or Linux, [uv](https://docs.astral.sh/uv/), Node 22 or newer, Git, and an NVIDIA GPU. For GGUF models, also install llama.cpp (`winget install llama.cpp`). Run commands in Git Bash on Windows.

```bash
./start.sh setup           # install dependencies
./start.sh download e2b    # smallest model, 10 GB. Also: e4b, 12b
./start.sh all             # open the app at http://127.0.0.1:5173
```

Run `./start.sh` alone for a menu, and `./start.sh check` to run every test.

## What each page does

| Page | Use it to |
|---|---|
| **Chat** | Talk to a model, compare two, and switch techniques on or off |
| **Knowledge graph** | Look at the facts and links the techniques use |
| **Pipelines** | Train, distill, prune, quantize, convert or benchmark, with a live log |
| **Benchmarks** | Compare runs, read each answer, copy or print a report |
| **Experiments** | Replay earlier chats |
| **Models** | See each variant's parent and reason, inspect layers, open the graph viewer, add tags |

## A first experiment

1. **Pipelines, Convert to GGUF.** Choose E2B and name it `e2b-q4km`. This is the fastest way to run a model here.
2. **Pipelines, Benchmark.** Choose `e2b-q4km` and `mentor · demo`, and tick "Allow answers no one has reviewed".
3. Run it again with all techniques ticked.
4. **Benchmarks.** Tick both runs and press Compare.

To see the network itself, run **Export ONNX graph** and then open **Models, Inspect layers**. The first export installs a separate environment in `tools/`.

## Guides

- [Plan of action and build specification](docs/Gemma-4-Mentor-Lab-Build-Spec.md)
- [Preparing data](docs/DATA.md)
- [Techniques, and how to add one](docs/TECHNIQUES.md)
- [Pruning rules](docs/PRUNING.md)
- [Model engineering manual](docs/Gemma-4-Model-Engineering.md)
- [Optimizations and what is next](docs/plans/02-optimizations.md)
- [Proposal for automated reports](docs/plans/03-automated-reports.md)
- [Browser workbench roadmap](docs/plans/03-Browser-Model-Workbench-Roadmap.md): editing the graph itself, nested settings and a job queue

## Good to know

- Original models are never changed. Each pipeline writes a new folder in `models/` or `adapters/`.
- One job uses the GPU at a time. Chat waits while a pipeline runs.
- `models/`, `adapters/`, `runs/`, `datasets/` and `tools/` are not stored in Git. Back up anything there that you want to keep.
- The people, companies and policies in `data/` and `knowledge-graph/` are fictional.
- The app only accepts connections from this computer.
- Gemma has its own license. Read it before you share a changed model.
