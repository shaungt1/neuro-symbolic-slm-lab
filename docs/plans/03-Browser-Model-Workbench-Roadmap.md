# Browser model workbench: what is viable and how to build it

Proposal, 28 December 2026. Nothing in this document has been built yet unless it says so.

> **The order of work in section 9 has been replaced by the [master plan](00-Master-Plan.md).** This document stays as the record of what was tested on models and why each method was accepted or rejected.

## 1. The short answer

Yes. You can pick a model in the browser, open its graph, remove or change parts of it, train adapters, quantize, convert, and then load the result and test it, all without leaving the page.

Three facts shape the design:

1. **The browser is the control panel. Python on this computer does the work.** A 24 GB model cannot be edited inside a browser tab. The current lab already works this way, so we extend it.
2. **You click on the graph, but the edit is made to the real model.** An edited ONNX file cannot be turned back into a model you can train or convert to GGUF. Each graph node records which part of the PyTorch model it came from, so a click can be translated into a safe edit of the original weights. The graph is then exported again.
3. **Some edits must be uniform.** Gemma 4 stores one feed-forward width and one attention-head count for the whole model. You can *mute* anything in any single layer. *Physically removing* channels or heads has to remove the same number in every layer.

### Verdicts

| Verdict | Methods |
|---|---|
| **Already in the lab** | LoRA, QLoRA, DoRA, rank-stabilized LoRA, full fine-tuning, distillation, merge, channel pruning, layer removal (12B), NF4, INT8, GGUF conversion, ONNX graph export, KV cache quantization, one fused operation, benchmarks |
| **Build** | Interactive graph, live muting, layer scan, layer removal for E2B and E4B, head removal, 9 more adapter types, per-tensor quantization, dataset import and mapping, schemas, JSON configs, job queue, recipes |
| **Build with limits** | Mixture of adapters, true mixture of experts, speculative decoding, weight sharding controls, ONNX quantization, running a custom model inside the tab |
| **Not worth building here** | Custom compute kernels, ahead-of-time compilation on native Windows, free-form deletion of single math operations as a way to make a usable model, full fine-tuning of these models on the 12 GB GPU |

## 2. What exists today

This is the working copy as of this evening. Another session is still changing it, and most of it is not on `main` yet.

| Area | Today | Gap for this proposal |
|---|---|---|
| Pipelines | 12 pipelines, each with a form (`lab/pipelines.py`, `web/src/Lab.tsx`) | Flat fields only. No JSON view, presets, or nested settings |
| Jobs | One job at a time, with log and stop (`lab/jobs.py`) | No queue, chaining, or charts. Chat is blocked during every job, even CPU-only ones |
| Graph | Netron opens inside the page (`lab/viewer.py`) | View only. It cannot send a click back to the lab |
| Layers | Table of layers, tensors and sizes (`lab/layers.py`) | Nothing can be selected or edited |
| Pruning | Channels in every model, whole layers in 12B only | No heads, no E2B/E4B layers, no live preview |
| Data | Files placed by hand in `datasets/` | No import, preview, mapping or validation in the UI |
| Neuro-symbolic techniques | 8 switches for benchmarks | No per-technique settings, and no editor for rules or vocabulary |

**The biggest blocker is data, not code.** `datasets/` is empty, and the mentor use case has 4 demo cases whose answers are not reviewed. Training pipelines cannot show a real improvement until there is reviewed training data.

## 3. Viability of every method

"Tested" means I ran it for this proposal. Most tests used a tiny Gemma 4 with random weights, which proves the mechanics but says nothing about answer quality. Section 11 has the details.

### Shrink the model

| Method | Verdict | Models | Basis and limits |
|---|---|---|---|
| Mute a layer, attention block, feed-forward block, head or channel | Build | All | Tested. Nothing is saved and it can be undone, so this is the safe first step |
| Layer scan: skip each layer in turn and measure the change | Build | All | Tested on the real E2B: 35 layers in 67 seconds on the CPU with one short prompt |
| Remove whole layers | In the lab for 12B. Build for E2B, E4B | All | Tested: the smaller model matched the muted one exactly, before and after reloading |
| Remove feed-forward channels | In the lab | All | Same width in every layer |
| Remove attention heads | Build | All | Tested. Same count in every layer. Heads must come evenly from each key/value group, or the results change |
| Different width per layer | Mute only | All | The saved model format has one width setting |
| Low-rank factorization of weights | Not planned | | Needs a custom model class that GGUF and other tools cannot open |

Rules the editor must enforce:

- **E2B layers 13 and 14, and E4B layers 22 and 23, cannot be removed.** Later layers reuse their attention data.
- **The last remaining layer must be a full-attention layer.** Transformers changes the setting without asking if it is not.
- **12B can only go from 16 heads to 8** unless its key/value groups are also changed.

### Quantize

| Method | Verdict | Basis and limits |
|---|---|---|
| NF4 and INT8 for PyTorch | In the lab | |
| GGUF from Q3 to Q8, with optional calibration | In the lab | |
| Choose the precision per layer or tensor | Build | Tested with llama.cpp's `--tensor-type`. This is the most useful quantization control to add. Fixing one tensor also changed the automatic choice for another, so the UI must show the final precision of every tensor |
| More GGUF types (IQ, Q2, ternary) | Build | Offered by the installed tool. The very small types can damage quality badly |
| Size preview before running | Build | Tested: llama.cpp's `--dry-run` reported the final size in about a second for a tiny model |
| ONNX 8-bit and 4-bit | Build with limits | Tested. Only useful if we also run ONNX models |
| GPTQ and AWQ | Defer | Not installed or tested. GGUF covers the same need here |

llama.cpp also has its own `--prune-layers`. **Do not use it for E2B or E4B.** In my test it wrote a file that would not load. Removing layers in PyTorch first and then converting did work.

### Adapters

| Type | Verdict | Notes |
|---|---|---|
| LoRA, DoRA, rsLoRA | In the lab | |
| PiSSA, OLoRA, AdaLoRA, LoHa, LoKr, OFT, VeRA, IA3, layer-norm tuning | Build | Tested on both model families: trained, reloaded and merged correctly |
| Prefix tuning | Build, low priority | Trains and reloads, but cannot be merged into the model |
| Prompt tuning | 12B only | Fails on E2B and E4B because of their per-layer inputs |

These tests used full-precision weights. Each type still needs a check on 4-bit weights before the form offers that combination.

### Mixture of experts

There are two different things under this name.

| Option | Verdict | Explanation |
|---|---|---|
| **Mixture of adapters.** Several specialist adapters on one base, with a router choosing | Build | Tested: two requests in one batch used different adapters correctly, and adapters could be blended. A rule or the knowledge graph can be the router, which suits this project |
| **True mixture of experts.** Add expert layers and a router inside the network | Experiment, after everything else | Tested: Gemma 4's own code has expert layers. A dense model can be converted with almost no starting change, trained, and exported to GGUF |

A true conversion makes the model **bigger**, not smaller, and gains nothing until the experts are trained. The [original upcycling paper](https://arxiv.org/abs/2212.05055) used about half of the dense model's pretraining compute. Start with the mixture of adapters.

### Speed and memory

| Item from your list | Verdict | What the UI would offer |
|---|---|---|
| KV cache optimization | In the lab, extend | 8-bit cache exists. Add 4-bit, context size and prompt reuse |
| Operator fusion | In the lab | On/off for the fused norm |
| Graph optimization | In the lab | Applied during ONNX export |
| Memory reuse, fused dequantization | Built into llama.cpp | Show as information. There is nothing to switch on |
| Weight sharding | Build with limits | File size per shard, and how layers split across the two GPUs |
| Speculative decoding | Build with limits | llama.cpp has the options and its converter lists Gemma 4 draft models. I have not run one |
| Ahead-of-time compilation | Not on native Windows | Tested: `torch.compile` failed on the CPU (no C++ compiler) and on the GPU (no Triton). Linux through WSL may work, untested |
| Compute kernels | Not planned | llama.cpp already ships tuned kernels. Reconsider only if profiling shows a specific bottleneck |

### Output and runtime

| Method | Verdict | Notes |
|---|---|---|
| Output formatting with a JSON Schema | In the lab for GGUF, extend | Let you choose or edit the schema in the UI |
| Conversion to GGUF and ONNX | In the lab | The ONNX export is for inspection. It has no attention cache, so it would be slow for chat |
| Load a finished model and test it in the UI | In the lab, extend | Add one "Test this" action after each job |
| Run Google's ready-made Gemma 4 inside the tab | Build with limits | [LiteRT-LM](https://developers.google.com/edge/litert-lm/js) supports E2B, E4B and 12B with WebGPU |
| Run *our* modified model inside the tab | Experiment | The converter [has no Windows version](https://github.com/google-ai-edge/litert-torch/issues/968), so it needs WSL or Docker. Models with removed layers are untested |

## 4. The interactive graph

### What you would see

A new **Workbench** page with three areas: the graph in the middle, details for the selected part on the right, and a list of pending edits at the bottom.

The full graph has 3,056 operations for E2B and 4,580 for 12B. Drawing all of them at once is slow and hard to read, so the graph opens in levels:

1. **Model:** 35 to 48 layer blocks, colored by size, sensitivity or precision.
2. **Layer:** attention, feed-forward, norms and per-layer input.
3. **Operations:** the ONNX nodes for that one part, about 70 to 120 per layer.

A layout test took about 0.1 seconds for one open layer and 5.6 seconds for a graph of about 4,500 nodes. Netron stays available for the complete flat graph.

### What you can do to a selected part

| Selection | Actions |
|---|---|
| Layer | Mute, remove, set precision, include in or exclude from adapter training |
| Attention block or head | Mute, remove heads (all layers), set precision, target with an adapter |
| Feed-forward block | Mute, remove channels (all layers), set precision, target with an adapter |
| Single weight tensor | Inspect shape and value distribution, set precision |
| Single math operation | Inspect. An "ONNX only" sandbox can bypass it and compare outputs |

### From click to new model

1. Click a node. The lab reads its source path, for example `model.layers.5.mlp`.
2. The action goes into an **edit plan**. The server checks the plan against the rules in section 3 and shows the expected size.
3. **Try it.** The edits are applied as mutes on the loaded model. You chat or run a quick test and compare with the original.
4. **Build it.** A job makes a new variant. The original is never changed.
5. The graph is exported again from the new variant, and "Test this" opens it.

The edit plan is JSON, so it can be saved, copied and rerun:

```json
{
  "model": "e2b",
  "out": "e2b-trim-1",
  "reason": "Layer scan showed little effect on the development set",
  "edits": [
    {"action": "remove_layers", "layers": [20, 21]},
    {"action": "remove_channels", "fraction": 0.1, "rank_by": "activation", "data": "calibration.jsonl"}
  ]
}
```

**Do not cut from a single prompt.** In my scan, skipping most of E2B's later layers did not change the answer to "What is the capital of France?" That question is too easy to prove those layers are unnecessary. The scan must use a development set, and the screen should show how many prompts it used.

## 5. Pipeline settings: a form and JSON together

You asked for either input boxes or JSON. I recommend both, showing the same settings. Edit the form and the JSON updates. Edit or paste JSON and the form updates.

### What is missing now

- `/api/jobs` accepts only flat values. I sent it a nested setting and it was refused.
- The runner has 8 options that no form shows: `dropout`, `seed`, `limit`, `graph`, `shard-size`, `soft-weight`, `teacher-adapter` and `teacher-precision`.
- LoRA alpha is fixed at twice the rank, the optimizer is always AdamW, and there is no learning-rate schedule.
- Adapter targets are three presets. You cannot pick specific layers.

### Design

1. **One definition per pipeline.** Each pipeline gets a Pydantic model in Python. It produces the JSON Schema, checks the request, and gives the default values. The form, the JSON editor and the command line can then never disagree.
2. **Two tabs in each pipeline: Form and JSON.** Common settings are visible. The rest sit under "Advanced".
3. **Check before start.** `POST /api/pipelines/{id}/check` returns errors next to the right field, plus estimated disk use. It starts nothing.
4. **The job saves its exact config** as `runs/jobs/<id>.config.json`. The runner reads that file, so nested settings work and every run can be repeated.
5. **Presets.** Save, load, import and export configs by name.

Only known fields are accepted. The JSON is data. It can never contain a command or a file path outside the lab folders.

Example for QLoRA:

```json
{
  "pipeline": "qlora",
  "version": 1,
  "model": "e2b",
  "out": "e2b-mentor-r16",
  "reason": "First adapter on reviewed mentor cases",
  "data": {"train": "mentor-train.jsonl", "validation": 0.1, "max_tokens": 1024},
  "adapter": {
    "type": "lora", "dora": false, "rank": 16, "alpha": 32, "dropout": 0.05,
    "targets": {"modules": ["q_proj", "v_proj"], "layers": "all"}
  },
  "training": {
    "epochs": 1, "learning_rate": 0.0001, "accumulate": 4,
    "schedule": "constant", "seed": 42
  },
  "after": ["benchmark"]
}
```

### Settings per pipeline

| Pipeline | Main settings | Advanced settings (new ones in bold) |
|---|---|---|
| LoRA family | Model, data, name, type, rank, targets, epochs, learning rate | Dropout, seed, validation share, max tokens, **alpha, schedule, chosen layers, early stopping, checkpoint interval** |
| Distillation | Teacher, student, data, transfer type | Teacher precision, teacher adapter, soft weight, **temperature**, plus all LoRA settings |
| Prune | Edit plan from the graph, or fraction and ranking | Rehearsal mode, calibration data, **recovery training afterwards** |
| Quantize for PyTorch | NF4 or INT8 | **Double quantization, layers to leave alone** |
| GGUF | Type, calibration data | **Precision per tensor, embedding and output precision, size preview** |
| ONNX | Number of layers | **8-bit or 4-bit, compare with PyTorch** |
| Merge | Adapter, name | **Blend several adapters with weights** |
| Mixture of adapters | Base, adapters, router type | **Router rules, fallback adapter** |
| Benchmark | Model, question set, techniques | **Technique settings, output schema, repeat count** |

### Jobs and recipes

- **Queue:** submit several jobs. One GPU job runs at a time. Chat stays available during CPU-only jobs when enough memory is free.
- **Recipe:** a saved chain, such as *prune → recovery LoRA → merge → GGUF → benchmark*. It stops at the first failure and keeps finished steps.
- **Progress:** the runner writes structured events (step, loss, validation loss, memory). The UI draws live charts from them.

## 6. Data and schemas

**Import.** Upload JSONL, JSON or CSV, or download a named Hugging Face dataset. The launcher sets offline mode, so a download must be its own job that you start deliberately. Parquet needs one new package, `pyarrow`.

**Map.** Preview the first rows, then choose which column is the prompt, the answer, the system text and the group. Every mapping produces the same internal row that training uses now.

**Check.** Show rows that are empty, duplicated or too long, the token-length distribution, and any overlap with test questions.

**Split and review.** Make train, development, calibration and test sets. Related questions stay together. Test and demo rows are refused for training, which the current mentor tool already does. A review screen marks answers as approved.

**Schemas.** Keep a small library of JSON Schemas in the lab. One schema can be used to:

- check the answers in a dataset
- restrict a GGUF model's output
- score a benchmark field by field
- build a question form for testing by hand

## 7. Neuro-symbolic features in the browser

Rules and facts should stay outside the weights, as your optimization notes say. That makes them the easiest parts to edit safely in a browser.

| Feature | What you would do in the UI |
|---|---|
| Technique settings | Turn each technique on and adjust it, with the final prompt shown |
| Rules and vocabulary | Edit policies in a form or JSON, check them, and save a new version |
| Knowledge graph | Add or change facts, with links checked against the ontology |
| Tools and constrained output | Attach a schema or a rule function that the model must use |
| Adapter routing | Choose the specialist adapter from a rule or graph fact |
| Ablation grid | Run every chosen model against every chosen technique, then compare |

The ablation grid matters most for your main goal. It shows whether an improvement came from the model edit, the training, or the symbolic part.

## 8. The loop you would use

1. **Choose** a model and see its baseline score.
2. **Inspect** the graph and run a layer scan on a development set.
3. **Change** it: an edit plan, an adapter, a quantization, or a recipe.
4. **Test** it automatically when the job ends, against its parent model.
5. **Decide:** keep, tag, or delete. The comparison shows accuracy, lost answers, size, memory and speed.
6. **Chat** with it, side by side with the original.

## 9. Roadmap

Size is relative: S is a small change, L is a major piece. Each phase is useful by itself.

| Phase | Delivers | Size | Done when |
|---|---|---|---|
| **0. Settle the base** | The other session's work is merged to `main` with tests passing | S | `./start.sh check` passes on a clean copy |
| **1. Configs and jobs** | Pydantic definitions, Form and JSON tabs, check endpoint, presets, queue, structured progress | L | A QLoRA run started from pasted JSON gives the same settings as the form, and can be repeated from its saved file |
| **2. Data and schemas** | Import, mapping, checks, splits, review, schema library | M | A CSV becomes a reviewed training set without touching the file system |
| **3. More methods** | 9 adapter types, per-tensor quantization, size preview, cache options | M | Every option passes a train, save, reload and compare test |
| **4. Graph, view and try** | Workbench page, levels, details, live muting, layer scan | L | Muting from the graph gives the same output as the same mute in Python |
| **5. Graph, build** | Edit plans, layer removal for E2B/E4B, head removal, new graph after the edit | L | The built model matches the muted preview, reloads, converts to GGUF and answers in chat |
| **6. Recipes and symbolic controls** | Job chains, ablation grid, rule and fact editors, adapter routing | M | One click runs prune, recover, convert and benchmark, with a final comparison |
| **7. Experiments** | True mixture of experts, speculative decoding, custom models inside the tab | L | Each has a written result: keep it or drop it |

Phase 1 comes first because every later feature needs nested settings and a queue. Phases 2 and 4 can run in parallel after it.

### Main code changes

| Part | Files |
|---|---|
| Config definitions | New `lab/configs/`, replacing the field list in `lab/pipelines.py` |
| Queue, events, recipes | `lab/jobs.py`, new `lab/recipes.py` |
| Edit plans and muting | New `lab/surgery.py`, using code now in `lab/experiment.py` |
| Graph data for the browser | New `lab/graphview.py`, reading the ONNX file without its weights |
| Import and schemas | `lab/data.py`, new `lab/schemas/` |
| Live muting | The model engine in `lab/models.py`, with an "edited" mark on every answer |
| UI | New `Workbench.tsx`, `ConfigEditor.tsx` and `Datasets.tsx` |

New UI pieces: shadcn tabs, select, sheet, table, slider, progress, tooltip and command menu, [React Flow](https://reactflow.dev) for the graph (MIT), dagre for layout (MIT) and CodeMirror for JSON. I avoided the ELK layout library because its license is more restrictive (EPL or GPL) and we do not need it for one open layer.

## 10. Limits, risks and your decisions

**Hardware.** The RTX 4070 has 12 GB. PyTorch cannot use the GTX 1070 Ti in the installed version, but llama.cpp can.

| Task | On this computer |
|---|---|
| Prune, merge or convert any of the three | CPU and 96 GB RAM. Expected to fit, slow for 12B |
| QLoRA on E2B | Your notes cite under 10 GB. Not measured here yet |
| QLoRA on E4B | Unknown. Measure before promising it |
| QLoRA on 12B | Likely too large once training memory is added. Measure, or rent a GPU |

**Risks**

- **Quality loss.** Every cut can break answers that a small test misses. Require a baseline and a reason for each variant.
- **Disk use.** Each full-precision copy takes about 10 to 24 GB. The UI needs a storage view and a confirmed delete.
- **Two sessions in one folder.** Building this while the other session edits the same files will cause conflicts. Finish phase 0 first, then use a separate branch and worktree.
- **ONNX exporter.** It is marked experimental and needs a newer PyTorch. The lab now keeps it in its own environment, which is the right choice.

**Decisions I need from you**

1. **Start with phase 1, then 2 and 4?** I recommend this. Starting with the graph would look better sooner, but its edits would have no proper way to run.
2. **Is mixture of adapters what you want first from "mixture of experts"?** I recommend it. A true conversion makes the model larger and needs far more training.
3. **Must finished models run inside the browser tab itself?** If running on your computer and testing through the browser is enough, we can leave that experiment until last.

## 11. What I tested

All tests ran in a scratch folder. No project code or model was changed. "Tiny" means a Gemma 4 with random weights and either E2B-style or 12B-style structure.

| Test | Result |
|---|---|
| Remove layers, tiny, both styles | Output identical to muting those layers, before and after reload |
| Remove heads, tiny | Identical for E2B style. 12B style is identical only when taken evenly from each group |
| Dense to mixture of experts, tiny | Difference of 0.000003 at the start with a very small norm constant. With the real constant, I estimate under 0.01% per layer from E2B's measured values. Experts then trained, and a converted file loaded in llama.cpp |
| 14 adapter types, tiny, both styles | 13 trained on both. Prompt tuning failed on E2B style |
| ONNX export, tiny | Matches PyTorch to 0.00001. Every node names its source module |
| Same mute in ONNX and in PyTorch | Same output to 0.00001 |
| ONNX graph size | E2B 3,056 operations in 155 seconds. 12B 4,580 in 296 seconds. Full depth, reduced width, both running at once on 4 CPU threads each |
| GGUF conversion, tiny | Full, Q4, mixed precision and layer-removed versions all loaded |
| llama.cpp `--prune-layers`, tiny E2B style | File created but failed to load |
| Layer scan, real E2B on CPU | Worked: 35 layers, one 21-token prompt, 67 seconds |
| `torch.compile` | Failed on CPU and GPU for the reasons in section 3 |

**Not tested:** real training runs, quality after any edit, adapters on 4-bit weights, React Flow with this data, speculative decoding, and anything running inside the browser tab.
