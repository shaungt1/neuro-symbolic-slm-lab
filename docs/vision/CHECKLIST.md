# Checklist: every part of the vision

State of 29 December 2026.

- **Done** means it works, is covered by automatic tests, and was tried with a small real model or in the browser.
- **Partly** means it works with a limit that is named here.
- **Open** means it does not exist. The [roadmap](ROADMAP.md) says when.

"Done" describes the tool. It does not say that a method helps your model. **No method has been proven here yet.** That takes tests with your own questions.

## 1. Start and experiments

| Part | State | Notes |
|---|---|---|
| Start screen with four tools and all experiments below | Done | Create, chat, visualize, load |
| Setup of a new experiment, step by step | Done | Goal, model, data, abilities, targets. Gives you a data brief to pass on |
| Each experiment has its own folder, ID, data, models and results | Done | |
| Only the tools and files of the loaded experiment are shown | Done | Chat, Visualizer, Models and Library also work without one |
| Documents with thumbnails and readers | Done | PDF, Markdown, text, images |
| Borrow an ability from another experiment | Done | |
| Save an experiment to a file and bring it back | Done | Models are named in the file, not included |

## 2. Models

| Part | State | Notes |
|---|---|---|
| One shared store of originals that never changes | Done | New downloads are locked and fingerprinted. For models you had before, press **Protect** |
| Every change makes a new copy in the experiment | Done | |
| A full copy of the original inside the experiment | Done | A button, because it takes as much space again |
| Search, download, or use models from any drive | Done | |
| Everything about one model on one panel | Done | What it has, what was done to it, what fits it |
| Model card and parts list | Done | |
| Models that read images | Open | The lab uses the text part only. Needed for drawings such as AutoCAD plans |

## 3. Seeing and changing a model

| Part | State | Notes |
|---|---|---|
| Every layer as a block, with its inner parts, size and settings | Done | |
| Drag, copy, move, remove and switch off layers, with undo | Done | |
| Borrow a layer from another model of the same shape | Done | |
| Live estimate of size, memory and speed | Done | An estimate. Only a test shows quality |
| Measure what each layer does for your questions | Done | |
| Turn the design into a list of jobs and run it | Done | Build, prune, train, compress |
| The full computing graph | Done | Opens in Netron |
| Delete layers from every model | Partly | Models whose layers share information, such as small Gemma 4 models, can only switch them off |

## 4. Training

| Part | State | Notes |
|---|---|---|
| LoRA, QLoRA, DoRA, full training | Done | |
| Distillation from a larger model | Done | |
| Learning from better and worse answers (DPO) | Done | Strong settings damaged knowledge in our trial. Start gently |
| Live training curve, going on after an interruption | Done | |
| Try several values of one setting | Done | One job for each value, each with its best validation loss |
| Combine models into a mixture of experts | Done | For models of the same shape. In our trial, plain averaging did as well in a smaller file |
| Measure and remove unused experts | Done | |
| Training on more than one graphics card | Open | The second card here is too old for the installed PyTorch |
| Heavy training in the cloud | Partly | Built for AWS and tested with a stand-in. A run in a real account is missing. See [CLOUD.md](CLOUD.md) |

## 5. Smaller and faster

| Part | State | Notes |
|---|---|---|
| 21 file formats | Partly | See the next table |
| Checks after compression | Done | By hand, with the AI in the app, with an AI outside it, or with an agent here |
| Pruning channels, layers and experts | Done | |
| Four answers at once, smaller history, guessing ahead from the text | Done | GGUF only |
| A small model drafts for a large one | Open | First step on the roadmap |
| Own compute kernels, ahead-of-time compilation | Open | Only worth it once a measurement shows the need |

| Formats | What was tried |
|---|---|
| GPTQ, AWQ, compressed-tensors, ModelOpt, torchao, HQQ, AutoRound, bitsandbytes, GGUF, ONNX for the processor, OpenVINO | Made and run on this computer with SmolLM2-135M |
| EXL3 | Made and run with a tiny random model |
| ONNX for CUDA, DirectML and WebGPU | Made here, not run here |
| EXL2, AQLM, SpQR, MLX, Core ML, LiteRT, Qualcomm QNN, RKLLM, Hailo HAR and HEF | The lab prepares a folder with scripts for the computer that can do it. **Not run by us**, because they need other hardware, systems or accounts |

## 6. Neuro-symbolic abilities

| Part | State | Notes |
|---|---|---|
| Semantic parsing, knowledge graph, meaning of links, multi-step reasoning | Done | |
| Document lookup, worked examples, own instructions, rules in the prompt | Done | |
| Fixed answer format, majority vote | Done | Fixed format: GGUF models only |
| Answer checking, check and try again, rule engine decides, matched pairs | Done | |
| Test each ability alone and in combination | Done | |
| Tools for the model: calculator, logic solver, search | Open | |
| Sending easy questions to a small model | Open | |
| Steering without training | Open | Research |

## 7. Data and tests

| Part | State | Notes |
|---|---|---|
| Question lists from Chat: load a table, ask, mark, compare | Done | Numbers, exact answers, several right or wrong answers, intent, own marks |
| Keep such a list as a question set | Done | |
| Tables with any columns, public test sets | Done | |
| Is the data good enough? Leaks, near copies, private text | Done | |
| Scores with their uncertainty, AI judge with an exam, verdicts | Done | |
| Scanned pages and complicated tables | Open | |
| Reworded questions, instruction-following tests, named test suites | Open | See [the detailed page](gaps-data-and-scoring.md) |

## 8. Library

| Part | State | Notes |
|---|---|---|
| Cards for methods, tools and measures, with definition, needs, sources and how to undo | Done | |
| Import from a spreadsheet, by AI or by an agent | Done | Skills in [.agents/skills](../../.agents/skills/) |
| What fits the loaded model | Done | |
| What worked, from your own tests | Done | Empty until there are verdicts |

## 9. Reliability

| Part | State | Notes |
|---|---|---|
| Several things at once, live news to every page | Done | [Architecture, section 11](../ARCHITECTURE.md#11-many-things-at-once) |
| Recovery from crashes, full drives, hanging jobs, damaged files | Done | |
| Security, supply chain, accessibility | Partly | [ENTERPRISE.md](ENTERPRISE.md) |
