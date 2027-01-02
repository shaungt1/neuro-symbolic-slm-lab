# Proposal: turn the lab into an experiment platform

29 December 2026. **Proposal only. Nothing described here is built yet.**

## 1. The idea in one page

The repo mixes two things today: the **tool** (code that runs, changes and measures models) and **one experiment** (the Gemma mentor work). This proposal separates them.

| Part | What it is | Where it lives |
|---|---|---|
| **Tool** | Pages, pipelines, measurements. Works for any model and any experiment | `lab/`, `web/`, `docs/`, `tests/`, `tools/` |
| **Library** | Reusable parts: models, capabilities, optimizations | `models/`, `adapters/`, `lab/techniques/`, `lab/optimizations.py` |
| **Experiments** | One folder each, holding everything specific to that experiment | `experiments/` |

Five rules hold it together:

1. **One experiment is one folder with one definition file**, `experiment.yaml`. It states the question, the resources, the steps and what counts as success.
2. **Files are the truth. SQLite is a fast index of them.** If the database is lost, it is rebuilt from the folders.
3. **Models are stored once and linked by ID.** A 24 GB model is never copied into an experiment folder.
4. **Originals are locked.** Every operation writes a new variant that records its parent, its settings and its experiment.
5. **Nothing runs unless it belongs to an experiment** or to the Sandbox, which is for casual chat and is never counted as evidence.

## 2. What I found

I read the code, the UI, the other agent's roadmap and your experiment folder.

### What we can reuse

Most of the engine is reusable: 12 pipelines, the job runner, benchmark comparison, the technique plug-ins, model lineage, the ONNX viewer and GPU detection.

### What blocks reuse today

| Problem | Where | Effect |
|---|---|---|
| Fixed folders | `data/`, `datasets/`, `runs/` and `knowledge-graph/` are written directly into about ten Python files | Two experiments would share and mix their data |
| Only three models are possible | `registry()` in `lab/models.py` has a fixed label list | Adding a fourth model to the catalog would crash the Models page |
| The downloader expects Gemma's file list | `lab/download.py` | A model split over several weight files, such as a large DeepSeek, cannot be downloaded |
| Text only | `lab/models.py` skips the image and audio parts on purpose | An image or AutoCAD experiment needs new loading, chat and scoring code first |
| Chat accepts one use case | `lab/runs.py` allows only `mentor` | A new experiment cannot use techniques in Chat |
| "Experiments" page is chat history | `web/src/App.tsx` | The name is taken by something else |
| `experiment.py` and `experiment.json` are not experiments | They run one operation and describe one model | Confusing for people and agents |
| Benchmarks do not save the exact prompt | `lab/benchmark.py` saves a fingerprint of it, plus the answer | An answer cannot be fully traced |
| Git would silently skip experiment files | `.gitignore` ignores any folder named `models`, `runs`, `datasets`, `adapters` or `build`, at any depth | Your prebuilt data would never be committed, with no warning |

### Your experiment data

I tested a scratch copy. Your folder was not changed.

| Check | Result |
|---|---|
| Your package's own checks | All pass: 244 cases, 8 tests |
| Do the lab's existing rules reach the same answers as your 244? | **Yes, 244 of 244**, including the evidence |
| Cases approved by a reviewer | **0 of 244.** 240 are drafts. Four are demonstrations |

So the lab's rule engine can already serve your data. It needs a loader for your file format, not new logic.

Two differences must be settled before results count:

- **The prompts differ.** Yours (`prompt.txt`) already contains the policy order and the "same event" rule. The lab adds those as separate techniques. See decision 2 in section 13.
- **The input format differs.** Yours sends the records as JSON. The lab sends text lines. Experiment 1 should use yours.

## 3. The experiment folder

```text
experiments/
├── _template/                      copied when a new experiment is created
├── exp-000-model-compression/      what was already built and tested
└── exp-001-neurosymbolic-slm/      your experiment
    ├── experiment.yaml             the definition: question, resources, steps, success
    ├── README.md                   short summary for people
    ├── documents/                  papers, briefs and notes you upload
    ├── data/                       source data, training, development, calibration, test
    ├── knowledge/                  graphs, ontology, rules
    ├── prompts/
    ├── capabilities/               new capability code still being tried out
    ├── configs/                    saved pipeline settings, as JSON
    ├── checks/                     examples that test the experiment's own checkers
    ├── runs/                       one folder per run: settings, trace, scores
    ├── reports/                    scorecards, comparisons, conclusion
    └── sealed/                     final test answers, never committed to Git
```

Creating an experiment makes only the folders it needs. The rest appear when something is added.

### Names and IDs

| Thing | Pattern | Example |
|---|---|---|
| Experiment | `EXP-` + three digits | `EXP-001` |
| Folder | ID + short name | `exp-001-neurosymbolic-slm` |
| Run | Experiment + `R` + number | `EXP-001-R007` |
| Model variant | Experiment, parent, change, version | `exp001-12b-prune05-v1` |
| Data release | Name + version | `mentor@1` |

IDs are never reused, even after an experiment is archived.

### How a resource is attached

| Type | Used for | What is recorded |
|---|---|---|
| **Owned** | Documents, data, prompts, graphs | Path inside the experiment folder, plus a checksum |
| **Linked** | Models, adapters, capabilities, optimizations | ID and exact version |

If an owned file changes after a run used it, its checksum no longer matches and the page says so. Old results stay tied to the old version.

## 4. The definition file

This is the object the UI, the pipelines and the agents all read. The UI writes it for you. It is YAML so people can read it. The same structure can be pasted as JSON.

```yaml
id: EXP-001
name: Neuro-symbolic small language model
status: draft            # draft, ready, running, concluded, archived
owner: ""

question: >
  Which route gives the more accurate small model: shrinking a large model that has
  neuro-symbolic capabilities, or adding those capabilities to an existing small one?

hypotheses:
  Hypothesis 1: Capabilities raise the full 12B's accuracy above its plain baseline.
  Hypothesis 2: A compressed 12B keeps that accuracy within the allowed loss.
  Hypothesis 3: One of the two small models is measurably more accurate than the other.

models:
  large: gemma-4-12b         # original, locked
  small: gemma-4-e4b         # original, locked, not compressed

task: mentor                 # how questions are asked and answers are marked

resources:
  documents: [documents/research-brief.docx, documents/applied-techniques.md]
  data:
    package: data/mentor-data          # kept whole, because its files are checksummed
    training: data/mentor-data/build/runner/train.jsonl
    development: data/mentor-data/build/runner/development.jsonl
    calibration: data/mentor-data/build/runner/calibration.jsonl
    test: sealed/test.jsonl
  knowledge:
    ontology: data/mentor-data/ontology.json
    graphs: data/mentor-data/build/graphs
  prompts: {baseline: prompts/baseline.txt}

capabilities: [semantic_parsing, knowledge_graph, multi_hop, rules, verification, counterfactual]
optimizations: [prune, quantize]

measures:
  primary: complete_answer_accuracy
  also: [eligible_precision, eligible_recall, pair_accuracy, retention, latency, peak_gpu_memory, size]

success:                               # agreed before the final test is opened
  target_accuracy: 0.95
  allowed_loss_after_compression: null # you decide

steps:
  - {id: A, name: Plain baselines, model: large, run: benchmark}
  - {id: B, name: Add capabilities one by one, model: large, needs: [A], run: capability_ladder}
  - {id: C, name: Compress the best version, model: large, needs: [B], run: compression_ladder}
  - {id: D, name: Same capabilities on the small model, model: small, needs: [B], run: capability_ladder}
  - {id: E, name: Final comparison, needs: [C, D], run: final_test}
```

**The plan locks when the final test is first opened.** Later changes to the question, measures or success rule create a new revision, and the report shows both. This stops anyone, including an agent, from moving the goalposts after seeing results.

## 5. Creating an experiment

You can do this in the UI or ask an agent. Both use the same code and produce the same folder.

| Step | You provide | The lab does |
|---|---|---|
| 1. Describe | Name, question, what you expect | Reserves the next ID |
| 2. Models | Pick from the library, or request a download | Shows size and whether each one fits your GPU |
| 3. Changes | Capabilities, optimizations, or both | Lists what each one requires |
| 4. Resources | Upload or point to data, documents, graphs | Copies them in, records checksums, checks formats |
| 5. Success | Main measure, target, allowed loss | Warns if there are too few questions to prove it |
| 6. Review | Read the finished definition | Creates the folders, saves the file, adds it to the index |

An experiment stays in **draft** until every requirement is met. The page shows what is missing, for example: "Pruning needs calibration prompts. None attached."

### Three examples of the same process

| Experiment | Models | Changes | Needs | Possible today? |
|---|---|---|---|---|
| Your mentor experiment | 12B, E4B | Six capabilities, then compression | Reviewed questions, rules, graph | Yes, after phases 1 to 4 |
| How far can a DeepSeek model be compressed? | DeepSeek | Quantize, prune | Question set, calibration prompts | After phase 6. Pruning needs checking for each model family |
| Teach a model to read AutoCAD drawings | A vision model | Adapter training, tools | Images with reviewed answers | No. Image support must be built first |

## 6. Capabilities: a list you can add to

The lab already has a plug-in system for techniques: add one file and it appears everywhere. I would keep it and add a **manifest** to each capability, so the lab knows its settings and needs.

```yaml
id: rules
name: Symbolic rule reasoning
category: rules
version: 1
acts_on: prompt              # prompt, generation, after_answer, tool_call, training
works_with: [pytorch, gguf]
settings:
  show_policy_order: {type: boolean, default: true}
needs:
  - {resource: rules, why: The policy to apply}
  - {resource: questions, minimum: 20, must_include: cases on both sides of each limit}
measures: [decision_accuracy, reason_accuracy, boundary_accuracy]
```

- **To add one:** write the plug-in in the experiment's `capabilities/` folder, test it there, then promote it to the shared library once it has proved useful.
- **To apply one:** tick it. It works on any model whose task supplies what it needs.
- **To test one:** the lab runs it alone, then added to the ones already accepted. That shows what each contributes.

### Categories and what each requires

There are far too many techniques to list. These categories cover the main families, and each has a starting rule for data.

| Category | Examples | Must supply | Training? |
|---|---|---|---|
| Understanding | Semantic parsing, slot filling | Requests labelled with their meaning | Optional |
| Knowledge | Knowledge graph, ontology, retrieval | Fact tables, allowed links | No |
| Connected reasoning | Multi-hop paths | Questions with the correct chain of facts | Optional |
| Rules and logic | Policies, decision tables | Rules, and cases on each side of every limit | No |
| Tools and solvers | Calculator, logic solver, rule engine as a tool | The tool, and examples that do and do not need it | Usually |
| Verification | Answer checkers, citation checks | Good **and** deliberately broken answers | No |
| Constrained output | JSON Schema, grammar | The schema | No |
| Consistency | Counterfactual pairs | Pairs that differ by one fact | Optional |
| Teaching symbols to the model | Training on rule-checked answers | Reviewed training data, separate test data | Yes |
| Routing | Rules choose a model or adapter | Requests labelled with the right route | No |

### Which of these survive compression?

Most capabilities sit **around** the model, in the prompt or in checking code. They still run after compression. The open question is whether the smaller model still follows them, and step C measures that. Only adapter training puts a behavior **into** the weights, and that needs reviewed training data.

## 7. Optimizations: your list, as part of the system

Optimizations get the same kind of manifest: settings, needs, and which models and runtimes they support.

| From your list | Type | In an experiment you would |
|---|---|---|
| Quantization, model conversion, mixed precision, sharding | Makes a new variant | Run a pipeline and choose the settings |
| KV cache, operator fusion | Switch at run time | Turn on or off for each run |
| Graph optimization | Part of ONNX export | See it recorded |
| Memory reuse, fused dequantization | Built into llama.cpp | See it recorded. There is nothing to switch |
| Kernels, ahead-of-time compilation, mixture of experts | Not available yet | See it marked as planned |

Pruning, layer removal, distillation, LoRA, QLoRA and DoRA are already pipelines and join the same list.

## 8. Pipeline settings as a form or JSON

This is phase 1 of the [workbench roadmap](03-Browser-Model-Workbench-Roadmap.md), extended with an experiment ID. Each pipeline has a **Form** tab and a **JSON** tab showing the same settings. Paste JSON and the form fills in. The lab checks it before anything starts.

**Distillation example**

```json
{
  "pipeline": "distill",
  "version": 1,
  "experiment": "EXP-001",
  "step": "C",
  "teacher": {"model": "gemma-4-12b", "precision": "nf4"},
  "student": {"model": "gemma-4-e4b", "precision": "nf4"},
  "transfer": "decisions",
  "soft_weight": 0.25,
  "data": {"training": "mentor@1/training", "validation_share": 0.1, "max_tokens": 1024},
  "adapter": {"type": "lora", "rank": 8, "targets": "attention", "dora": false},
  "training": {"epochs": 1, "learning_rate": 0.0001, "accumulate": 1, "seed": 42},
  "output": "exp001-e4b-distill-v1",
  "reason": "Does the 12B's decision signal help the small model?"
}
```

**Pruning example**

```json
{
  "pipeline": "prune",
  "version": 1,
  "experiment": "EXP-001",
  "step": "C",
  "model": "gemma-4-12b",
  "fraction": 0.05,
  "rank_by": "activation",
  "rehearsal": true,
  "data": {"calibration": "mentor@1/calibration"},
  "output": "exp001-12b-mask05-v1",
  "reason": "Silence 5% first, before physically removing anything"
}
```

The guided version asks the same things as questions: which is the large model, which is the small one, what data, how strongly to train. The JSON is only data. It can never contain a command or a path outside the lab.

## 9. Model manifest

Each model folder gets a `model.yaml`. A generated `models/manifest.yaml` lists them all and is stored in Git, although the weights are not.

```yaml
id: exp001-12b-prune05-v1
kind: variant                # original or variant
locked: false                # originals are always locked
experiment: EXP-001
parent: gemma-4-12b
created_by: EXP-001-R012     # the run that holds the full settings
change: {pipeline: prune, fraction: 0.05, rank_by: activation}
family: gemma4
inputs: [text]
layers: 48
parameters: null             # measured when the variant is built
format: safetensors          # or gguf, onnx, har
precision: bf16
bytes: null
checksum: null
source: {repo: google/gemma-4-12B-it, revision: 43c9d014b231474fa7212dbb48a762566c2b255d}
license: ""
usable_for: [chat, benchmark, train, prune, quantize]
```

`usable_for` prevents mistakes, such as pruning a GGUF file or chatting with the graph sample.

### Would zipping save space?

I compressed a 128 MB sample of each type:

| File | Space saved |
|---|---|
| Quantized GGUF | 0.4% |
| Original full-precision weights | 21% to 26% |

**Zipping is not worth it.** Better: an **Archive** action that keeps the record, settings and scores but removes the weights, with a **Rebuild** button that recreates the variant from its saved settings. You have 1.3 TB free, so this is not urgent.

## 10. Measuring success

### Trace every answer

Each run saves, for every question: the exact prompt, the raw answer, the parsed answer, every check, the token counts, the timing and the memory. It also saves the model, data, prompt and code versions. A failed or cut-off answer counts as wrong and is never dropped.

### One scorecard for every experiment

| Section | Shows | Source |
|---|---|---|
| **Correctness** | Fully correct answers, precision, recall, and each capability's own measures | The experiment's task |
| **What changed** | Answers kept, lost and gained against the parent model | Built, extend |
| **Reliability** | Broken format, cut-off answers, repeat runs that disagree | Partly built |
| **Speed and memory** | Latency, first token, tokens per second, GPU and process memory, loading time | Built |
| **Size** | File size, parameters | Built |
| **General ability** | A standard public test, to see whether compression damaged unrelated skills | New |
| **Verdict** | Supported, not supported, or **not enough evidence** | New |

### Statistics that prevent false conclusions

| Situation | What it really means |
|---|---|
| 4 correct out of 4 | True accuracy could be anywhere from 51% to 100% |
| 19 out of 20 | 76% to 99% |
| 95 out of 100 | 89% to 98% |
| Two models, same questions, 100 cases, 10 answers differ | The difference is uncertain by about 6 points either way |

These are 95% ranges, and paired questions make them somewhat wider. The rules I would build in:

- **Compare models on the same questions**, answer by answer. At least six answers must change, all in one direction, before a difference is unlikely to be chance.
- **Keep pairs together** when calculating uncertainty, as your own guide proposes.
- **Choose on development questions, prove on test questions.** The lab counts and shows every opening of the test set.
- **Always show the number of questions** beside a percentage.
- **Allow "not enough evidence"** as a result.

Comparing on the same questions, and keeping related questions together, follows published guidance on [language model evaluations](https://arxiv.org/abs/2411.00640). The six-answer minimum is my calculation from an exact paired test.

### Reports

When a run or step finishes, the lab writes a report into the experiment's `reports/` folder as Markdown, with the numbers as CSV. Code calculates every number. A written explanation by a model can come later, under the rules in the [report proposal](03-automated-reports.md).

### Packages

| Need | Recommendation |
|---|---|
| Database | SQLite. Python already includes it |
| YAML | PyYAML. It is already in the project's optional export set and would become a core package |
| Statistics | A small module, checked against scikit-learn and known examples |
| General ability tests | [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness), in its own environment. It can test GGUF models through a llama.cpp server. I have not tried it here |
| Experiment tracker such as [MLflow](https://mlflow.org/docs/latest/ml/tracking/tutorials/local-database/) | Not now. It also runs locally on SQLite, but would add a second UI and a second record of the same runs |

## 11. The UI

The header gets an **experiment selector**. Every page then shows and saves work for that experiment.

| Page | Change |
|---|---|
| **Experiments** | New. List, "New experiment", and a page per experiment: Overview, Plan, Resources, Capabilities, Runs, Scorecard, Reports, Documents |
| **Chat** | Same chat. Gains a History tab, which is today's "Experiments" page |
| **Models** | Tabs: Library, Variants, Download |
| **Pipelines** | Form and JSON tabs. Results are filed under the selected experiment |
| **Benchmarks** | Filtered by experiment. Adds the scorecard |
| **Knowledge graph** | Shows the selected experiment's graphs |

The chat window keeps its layout. Choosing the mentor use case would no longer switch every technique on by itself, because that prevents one-by-one testing.

### What SQLite holds

| Table | Content |
|---|---|
| `experiments`, `resources` | Definitions, and what is attached |
| `models` | The manifest, searchable |
| `runs`, `metrics` | Status, versions and scores |
| `findings` | One row per question and check: expected, observed, passed |
| `jobs` | The queue |

Your guide proposes about 20 result tables. The single `findings` table can supply most of them as views, so each new capability does not need its own table. Your `mentor.sqlite` stays separate and read-only, as your guide requires.

Large files, prompts and raw answers stay on disk. The database stores their paths.

## 12. Where everything goes

### Folders

| Today | Becomes |
|---|---|
| `lab/`, `web/`, `tools/` | Stay. This is the tool |
| `tests/` | Stays. These test the software, not the models |
| `models/`, `adapters/` | Stay as shared storage, with a manifest and experiment labels |
| `data/`, `prompts/` | Move to EXP-000, which used them. EXP-001 gets your full versions |
| `datasets/` | Stays for shared question sets only. Experiment data goes in the experiment |
| `runs/` | New runs go in the experiment. The top folder keeps Sandbox chats and logs |
| `knowledge-graph/` | Stays as the built-in sample that Chat uses |
| `docs/` | General guides only |
| `.admin-local/neurosymbolic-slm-experment-1/` | **Copied** into EXP-001 and compared by checksum. Your original stays |
| `docs/knowlege-graph-data/` | Empty. Remove if you agree |
| New: `experiments/` | See section 3 |
| New: `AGENTS.md`, `.agents/` | See below |

`lab/experiment.py` would be renamed `lab/operations.py`, and each model's `experiment.json` would become `model.yaml`. The lab would keep reading the old files.

### Documents

| Document | Action |
|---|---|
| `README.md` | Rewrite: what this is, start, folder map, create an experiment, list of experiments |
| `docs/DATA.md` | Split. General rules stay. Mentor file formats move to the experiment |
| `docs/TECHNIQUES.md`, `docs/PRUNING.md` | Become general guides to capabilities and optimizations |
| `docs/Gemma-4-Model-Engineering.md` and its PDF | Move to `docs/models/gemma-4/`. Other models get their own folder |
| Mentor build spec, its first revision, overview PDF, `Applied-Neurosymbolic-Techniques.md` | Move to EXP-001 `documents/` |
| `docs/plans/` | Stays |
| New | `docs/EXPERIMENTS.md`: the process, naming rules, definition file and success rules |

### The two first experiments

**EXP-000, model compression.** A record of what was already done:

- the three quantized models (`12b-q4km`, `e4b-q4km`, `e2b-q4km`) and the graph sample `e2b-graph2`
- the eight benchmark runs and the four demo questions
- the 10 made-up examples, marked "used only to test that pipelines run". They are still in a temporary folder and would be copied in
- the pruning measurements in `docs/PRUNING.md`

Its conclusion must be honest: it shows that **the pipelines work**. It says little about accuracy, because it used four unreviewed questions, switched all techniques on together and never tested the original 12B. The logs of its early pipeline jobs no longer exist.

**EXP-001, neuro-symbolic small language model.** Your experiment, with the plan in section 4.

| Your files | Use |
|---|---|
| `source/`, `build/`, `seed/`, `ontology.json`, `schema.sql` | Keep whole and unchanged. They are protected by checksums |
| `manage.py`, `pipeline.py`, `synthesize.py`, `contract.py`, `audit_run.py`, `check_records.py`, `check_tokens.py`, `test_data.py` | Keep as this experiment's data tools |
| The 32 checker examples | Attach as `checks/`. They test the checker before any model is scored |
| The model kit's `lab.py` in `companion/` | Do not merge. The lab's pipelines cover the same work. Keep it as a reference |

One detail to settle in step C: your kit and the lab rank channels for pruning differently. Yours sums **squared** activity. The lab averages **absolute** activity. They may cut different channels, so the plan must name one.

### Instructions for agents

`AGENTS.md` in the root would hold the rules every agent must follow: never change originals, never run a pipeline without an approved step, never train on test questions, never invent reviewers. Step-by-step skills go in `.agents/skills/`:

`create-experiment`, `add-data`, `add-model`, `add-capability`, `run-pipeline`, `run-benchmark`, `write-report`

Tools look in different folders. Codex reads `.agents/skills/`, Copilot's folder is `.github/skills/` and Claude's is `.claude/skills/` ([VS Code reference](https://code.visualstudio.com/docs/agents/reference/agent-skills-reference)). I would keep the real instructions in `.agents/` and generate short pointer files for the other two. Current Claude Code versions [read `AGENTS.md` directly](https://code.claude.com/docs/en/memory#agents-md) when there is no `CLAUDE.md`.

## 13. Order of work and your decisions

| Phase | Delivers | Done when |
|---|---|---|
| **1. Experiment core** | Folder layout, definition file, checks, IDs, SQLite index, Git rules, general docs, agent instructions. EXP-000 filed | An experiment can be created, checked and listed from the command line. All existing tests pass. Deleting the database and rebuilding it gives the same list |
| **2. Experiments in the UI** | Selector, creation steps, experiment page, document upload | You create an experiment in the browser and see its folder appear |
| **3. Measurement** | Full traces, scorecard, uncertainty, automatic reports | Your 32 checker examples give the expected results. Known statistical examples match |
| **4. EXP-001 baseline** | Your data loaded and reviewed. Plain 12B and small model measured | A scorecard exists for each original, with nothing added |
| **5. JSON settings and queue** | Form and JSON tabs, saved settings, several jobs in line | The same run started from the form and from JSON gives identical settings |
| **6. Any model** | Model manifest, general downloader, Models tabs | A non-Gemma text model downloads, chats and benchmarks |
| **Later** | Graph editing and per-layer changes (roadmap), cloud models and GPUs, images, Hailo export | Each gets its own plan |

After phase 4 we go through the capabilities **one at a time, with you**.

**Cloud.** Two needs should stay separate: fetching models from storage such as Amazon S3, and running jobs on a rented GPU. The JSON job files from phase 5 contain no local paths, so the same file could later be sent to a remote machine.

### Risks

- **The full 12B does not fit on the 12 GB GPU.** It has to share the work with system memory. The smaller E4B at full precision ran at about 10 tokens per second here. The full 12B has not been timed, so phase 4 starts with a four-question timing run.
- **Compression training needs approved data.** Until the training answers are reviewed, only plain tests, capabilities that need no training, and quantization can go ahead.
- **Moving files can break links.** Phase 1 moves them with Git history and runs every test before and after.

### Decisions I need from you

1. **Is this structure right?** If yes, I start with phase 1 only and stop for your review.
2. **What does "plain model" mean in EXP-001?** Your prompt already explains the rules and how to connect facts. I recommend a baseline prompt with only the task, records and answer format. Each capability then adds its own part, so its effect can be measured.
3. **Who reviews the 240 answers?** Your process needs two different people. Agents must not stand in for them.
4. **Can we add development questions?** There are only 20, too few to choose between six capabilities. I recommend about 100, made with your `synthesize.py` as a new data version and reviewed the same way.
5. **Which existing small model is the main comparison, E4B or E2B?** I used E4B above.
6. **How much accuracy may compression lose?** This has to be set before the final test.

Only decision 1 is needed to begin.
