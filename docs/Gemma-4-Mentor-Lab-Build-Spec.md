# Gemma 4 Mentor Lab

**Build specification and plan of action | Revision 2 | 28 December 2026**

The first revision described a repository that did not exist yet, in the order it should be built. Most of it now exists. This revision keeps the use case and the data design, replaces the build phases with what is really there, and sets out the remaining work. The original is kept in [archive](archive/Gemma-4-Mentor-Lab-Build-Spec-Revision-1.md).

## Contents

| Part | What it covers |
|---|---|
| [1. The question](#1-decide-what-counts-as-a-correct-answer) | The use case and what a correct answer is |
| [2. The data](#2-the-fictional-association) | Tables, policies and reviewed answers |
| [3. What is built](#3-what-is-built) | Each requirement, and the code that meets it |
| [4. Plan of action](#4-plan-of-action) | The path to three finished models |
| [5. Rules for a fair comparison](#5-rules-for-a-fair-comparison) | What must not change between runs |

Related guides: [gap analysis](plans/01-gap-analysis.md), [data](DATA.md), [techniques](TECHNIQUES.md), [pruning](PRUNING.md), [model engineering manual](Gemma-4-Model-Engineering.md), [optimizations](plans/02-optimizations.md), [automated reports](plans/03-automated-reports.md), [browser workbench roadmap](plans/03-Browser-Model-Workbench-Roadmap.md).

## 1. Decide what counts as a correct answer

### Why use a mentor decision?

[Sapience AI’s public examples](https://sapienceai.co/) include questions about member expertise and an illustration of answering a question about mentor pairs from multiple sources. Its [platform description](https://sapienceai.co/platform/) describes access levels and source permissions. These observations support an experiment in interpreting a member’s needs, connecting records and respecting organizational boundaries. The interview context motivated our interest in local execution. We have no verified target device or private implementation details.

We will use the fictional **International Technology Leadership Association** and a second fictional association with a different policy. The policies, names, records and answers below are our test design. We are making no claim that Sapience uses Gemma, these rules, or this system architecture.

The experiment combines **Knowledge Graph Reasoning and Intelligent Matching** with the request interpretation needed from **Contextual Intelligence and Intelligent Routing**. Start with one selected candidate per request. Searching a directory, booking a meeting, calling business tools and extracting new facts from transcripts would each introduce another possible source of failure. A named candidate lets the developer isolate a much more useful question. Given all relevant evidence, can the model use it correctly?

### What the model has to decide

A reviewer selects the association and candidate. The reviewer then describes the help they need in ordinary language. The model must identify whether they want ongoing mentoring or one consultation, which industry and market they mean, and whether the candidate personally led the expansion. It must apply the current policy and cite the records that support its conclusion. The caller supplies the candidate identity, so this test does not measure name lookup.

| Question, in the first association unless indicated | Correct result | What distinguishes a correct answer |
|---|---|---|
| Could David mentor me on taking a software company into Germany? | Eligible | His role, availability, leadership record and the company’s industry all agree. |
| Could Michael mentor me on the same expansion? | Ineligible | Michael is an expert. The first association reserves ongoing mentorship for mentors. |
| Could Michael advise me once about that expansion? | Eligible | The request changed. A one-time consultation permits an expert. |
| Could Michael mentor me under the second association’s policy? | Eligible | That policy accepts experienced experts. Michael has seven years of experience. |
| Could Jennifer mentor me about that expansion? | Ineligible | Her experience matches, but she is unavailable. |
| I need help expanding a software company into Germany. Could Michael help? | Clarify | The member needs to specify ongoing mentoring or a one-time consultation. |
| Can Priya mentor me on German software expansion? | Insufficient evidence | Her availability record is missing. Ask the association to verify it. |

In the actual dataset, spell out the business requirement in every independent request or provide the full preceding conversation. The table uses shortened references only for readability. A member’s missing preference and an association’s missing record have different owners and must produce different outcomes.

### How the parts work together

The neural component is Gemma. The symbolic component is a set of explicit relationships, rules and checks that people can inspect. Keeping them separate gives us a way to find out whether a better result came from the model, the evidence supplied to it, or a software safeguard.

| Capability | Model responsibility | Code responsibility |
|---|---|---|
| Semantic parsing | Translate wording and corrections into a precise request. | Define the allowed fields and compare the interpretation with the reviewed request. |
| Knowledge graph and ontology | Interpret the supplied relationship types. | Define what a member, expansion and company mean. Supply authorized, unfiltered evidence for that candidate. |
| Multi-hop reasoning | Connect a person to an expansion and that same expansion to a company. | Check that the references form one continuous path. |
| Symbolic rule reasoning | Apply the supplied policy to the facts. | Independently compute what that policy permits. |
| Symbolic verification | Return a decision with checkable references. | Reject invented, incomplete or contradictory support and retain the original answer. |
| Counterfactual reasoning | Change or preserve a judgment when one fact changes. | Generate matched cases and score both answers together. |

These are six experimental components. The graph is a representation, verification is a safeguard, and paired cases are an evaluation method. None requires installing a dedicated neural layer. We will only train for a demonstrated gap. If a conventional rule can decide a case from structured fields, use it as the benchmark. The model earns its place by interpreting varied language and applying supplied relationships to new situations.

**Review before proceeding.** Have a second reader explain why Michael receives different answers and why Priya’s outcome differs from Jennifer’s. Resolve any disagreement by revising the policy or the question before generating data. Keep the assumptions of this fictional scenario separate from product evidence.

## 2. The fictional association

### Dataset 1. People, companies and experience

Three comma-separated tables in `experiments/exp-000-compression-and-first-checks/data/facts/` form one factual dataset. An identifier has meaning only within its organization. Use the combination of organization, record type and local identifier as the lookup key. All rows below are fictional. Each person’s years represent relevant leadership experience. The expansion table contains only events that person personally led. All cases here concern expansion leadership.

`members.csv`

```csv
org,member,name,role,available,years,history_complete
itla,david,David,mentor,true,9,true
itla,michael,Michael,expert,true,7,true
itla,jennifer,Jennifer,mentor,false,10,true
itla,priya,Priya,mentor,unknown,6,true
itla,sarah,Sarah,mentor,true,8,true
itla,robert,Robert,mentor,true,6,false
guild,michael,Michael,expert,true,7,true
```

`companies.csv`

```csv
org,company,name,industry
itla,arc,Arc Works,software
itla,forge,Forge Works,manufacturing
guild,arc,Arc Works,software
```

`expansions.csv`

```csv
org,event,leader,company,market
itla,d1,david,arc,DE
itla,m1,michael,arc,DE
itla,j1,jennifer,arc,DE
itla,p1,priya,arc,DE
itla,s1,sarah,arc,FR
itla,s2,sarah,forge,DE
itla,r1,robert,arc,FR
guild,m1,michael,arc,DE
```

Sarah’s records are the critical test. She led a software expansion into France and a manufacturing expansion into Germany. Combining her two records would create a qualification she does not have in the complete history. Robert’s French record alone cannot rule out German experience because his history is incomplete. This distinction prevents a missing row from becoming an automatic rejection.

### Dataset 2. Vocabulary and policies

`experiments/exp-000-compression-and-first-checks/data/rules/vocabulary.json` is a small dictionary of supported concepts, display labels and relations. Use `mentoring` for ongoing support and `consultation` for one conversation, `software` and `manufacturing` for the sectors, `DE` and `FR` for the markets, and `mentor` and `expert` for the roles. Use `null` for an unresolved request field. Keep examples of synonyms in the authoring guide so the data loader cannot quietly translate the user’s request before the model sees it.

These fictional rules are in `experiments/exp-000-compression-and-first-checks/data/rules/policies.json`. The second association uses the internal name `guild`. Treat the five-year threshold as a test fixture. It is not a company requirement.

```json
{
  "itla": {
    "version": "1",
    "mentoring": {"roles": ["mentor"], "min_years": 0},
    "consultation": {"roles": ["expert", "mentor"], "min_years": 0},
    "requires_available": true
  },
  "guild": {
    "version": "1",
    "mentoring": {"roles": ["expert", "mentor"], "min_years": 5},
    "consultation": {"roles": ["expert", "mentor"], "min_years": 0},
    "requires_available": true
  }
}
```

The importer (`Tables` in [mentor.py](../experiments/exp-000-compression-and-first-checks/plugins/mentor.py)) rejects missing or extra columns, empty values, duplicate identifiers, unknown vocabulary and links to records that do not exist in the same organization. Treat the two Michael records as independent copies. Their matching facts create a controlled comparison.

### The graph

The lab builds one directed graph per organization in memory from the tables, using [NetworkX](https://networkx.org/). The tables remain the authority, so there is no stored graph to fall out of date. Run `./start.sh data graphs` if you want GraphML copies to open in another tool.

```mermaid
flowchart TD
  S["Sarah"] -->|LED| F["Event s1"]
  S -->|LED| G["Event s2"]
  F -->|FOR_COMPANY| A["Arc Works"]
  F -->|IN_MARKET| FR["France"]
  G -->|FOR_COMPANY| B["Forge Works"]
  G -->|IN_MARKET| DE["Germany"]
  A -->|IN_INDUSTRY| SW["Software"]
  B -->|IN_INDUSTRY| M["Manufacturing"]
```

For the records above, ITLA has 19 nodes and 23 edges and Guild has 5 nodes and 4 edges. Policy stays in its own file, so it can change without touching the graph.

A request receives the selected member and everything that can be reached by following links forward: their events, markets, companies and industries. The lab never follows a company back to other people. It also never filters to the right market, because a graph that supplies only the right answer has removed the reasoning we want to measure.

### Dataset 3. Questions and independently verified answers

Use JSON Lines, one object per line, for conversations. Separate the public input from its answer even though both belong to the same test collection. The model receives only the allowed context, the conversation and the task instructions. Filenames, grouping labels, hidden answers, scores and reviewer comments never enter the prompt.

`experiments/exp-000-compression-and-first-checks/data/cases/demo.jsonl` holds these four inputs. The final turn supersedes an earlier condition only when the user explicitly changes it.

```jsonl
{"id":"demo-01","org":"itla","member":"michael","turns":["Could Michael mentor me on expanding a software company into Germany?"]}
{"id":"demo-02","org":"guild","member":"michael","turns":["Could Michael mentor me on expanding a software company into Germany?"]}
{"id":"demo-03","org":"itla","member":"sarah","turns":["Could Sarah mentor me on expanding a software company into Germany?"]}
{"id":"demo-04","org":"itla","member":"sarah","turns":["Could Sarah mentor me on expanding a software company into Germany?","Actually, make that France."]}
```

The expected outcomes are below. A test checks them. Case identifiers, grouping labels and answers never enter the prompt.

| Case | Final intent, sector, market | Decision / reason | Required records, prefixed with the selected organization |
|---|---|---|---|
| demo-01 | mentoring, software, DE | ineligible / role | member/michael, policy/1 |
| demo-02 | mentoring, software, DE | eligible / match | member/michael, policy/1, event/m1, company/arc |
| demo-03 | mentoring, software, DE | ineligible / experience | member/sarah, policy/1, event/s1, company/arc, event/s2, company/forge |
| demo-04 | mentoring, software, FR | eligible / match | member/sarah, policy/1, event/s1, company/arc |

### Derive the answer without asking Gemma

`reference()` in [mentor.py](../experiments/exp-000-compression-and-first-checks/plugins/mentor.py) reads the original tables. A human author records the intended fields before generating alternative wording. A second reviewer reads the wording without seeing those labels, independently fills the fields and resolves mismatches. The reference code applies the following decision order to those verified fields. The graph and the model prediction are never inputs to the answer generator.

1. If the member’s request leaves the mode, industry or market unresolved, return `clarify` with reason `request` and the first missing field in that order. Ask about one field. An explicit correction replaces the old value. Conflicting choices without a correction remain unresolved.
2. Check the permitted roles first, then required years, then known unavailability. Return `ineligible` with `role`, `years` or `unavailable` at the first failure. Cite the selected member and policy. Unknown availability leaves that condition pending.
3. Join events to companies using both organization and company identifier. Require the selected leader, the target market and the requested industry on the same event path. If there is no match and history is complete, return `ineligible / experience`. Cite all events and linked companies examined, plus member and policy.
4. If required availability is unknown, return `insufficient / availability_unknown`. If no path matches and history is incomplete, return `insufficient / history_unknown`. Cite member and policy for missing availability. For incomplete history also cite the event and company records examined. A known disqualification takes priority over a missing record.
5. Otherwise, return `eligible / match` with member, policy and one complete matching event and company. Store each alternative valid path as an acceptable set. Treat evidence order as immaterial. For `clarify` use an empty evidence list. For every other result set the clarification field to null.

Out-of-vocabulary, unrelated or multiple-candidate requests fall outside this first scored task. In Chat they can be asked, but nothing is scored. A free-text request has no independently established intent until a reviewer labels it. The system may check consistency with the model’s interpretation immediately, but it cannot award interpretation accuracy from that interpretation alone.

### Expand the examples without contaminating the test

This is the data you will provide. [DATA.md](DATA.md) has the exact formats. The proposed first target is **100 held-out test cases organized into 50 pairs**. Each pair shares a base situation, so the rows within it are deliberately dependent. Use 10 pairs per row of the table below. Keep the four demos outside the 100. Build additional, disjoint development cases for debugging.

| Primary test group | Change in a pair | What must happen |
|---|---|---|
| Language and context | Paraphrase a request or append one explicit correction. | Preserve unchanged fields and update the corrected one. |
| Linked experience | Change the company linked to a qualifying event or change one market. | Decide from the connected event, including near misses. |
| Policy application | Change the permitted role or move from four to five years under the Guild policy. | Apply the exact current rule including equality. |
| Uncertainty | Omit the requested mode or change known availability to unknown. | Distinguish a user clarification from a missing organizational fact. |
| Robustness | Change a distractor, record ordering or an irrelevant fact. | Preserve the decision and cite valid evidence. |

For factual variants, store an immutable `snapshot_id` on the case and materialize a separate copy of the tables and graph for each named snapshot. The four demos default to `base`. Keep the change log in test metadata. Do not mutate the graph shared by concurrent requests. Include positive and negative results in each applicable group and both changes and stable outcomes. Check every pair differs only in its intended variable. Different policy organizations are a useful combined demonstration. A strictly controlled policy test holds organization and all other fields fixed.

If you generate variations with a script, fix its random seed. Use new names, events, company combinations and sentence families across splits. [Faker](https://faker.readthedocs.io/) is optional for names only. Author the meaning first, then vary the words. A paraphrase must pass the same two-person review. Place all variants of one base situation in the same split. Keep future `train` and `calibration` examples separate from development and test data. Reserve a fresh final set if the team uses test failures to redesign the model.

**Review before proceeding.** A reviewer must approve each scored row, the corresponding references and the expected direction of every pair. `./start.sh data check` fails on duplicate IDs, unmatched keys, split overlap and keys that no longer match the tables. Benchmarks refuse unreviewed answers by default. Public keys make the demonstration reproducible. A genuinely blind independent evaluation requires an additional withheld set.

## 3. What is built

### How a request travels

```mermaid
flowchart TD
  A["Chat or benchmark case"] --> B["Load only this member's records and policy"]
  B --> C["Apply the chosen techniques to the prompt"]
  C --> D["Generate once, in PyTorch or llama.cpp"]
  D --> E["Save the untouched answer and timings"]
  E --> F["Symbolic checks on the answer"]
  E --> I["Score against the reviewed answer"]
  G["Source tables and reviewed meaning"] --> H["Separately derived answer key"]
  H --> I
  F --> J["Trace, metrics and report"]
  I --> J
```

Chat and benchmarks share this path, so a result in one can be repeated in the other.

### Requirement by requirement

| Requirement | State | Where |
|---|---|---|
| Local app with chat, model choice and two-model comparison | Built | [App.tsx](../web/src/App.tsx) |
| Three pinned Gemma checkpoints | Built | [catalog.json](../lab/catalog.json), `./start.sh download` |
| Validated tables, policies and graph | Built | [mentor.py](../experiments/exp-000-compression-and-first-checks/plugins/mentor.py) |
| Answer key derived separately from the graph checks | Built. A test compares both on every possible request | [test_mentor.py](../experiments/exp-000-compression-and-first-checks/tests/test_mentor.py) |
| Techniques that can be added and switched | Built, 8 techniques | [techniques](../lab/techniques/) |
| Benchmarks, comparison and reports | Built | [benchmark.py](../lab/benchmark.py) |
| LoRA, QLoRA, DoRA, full fine-tuning, merge | Built | [operations.py](../lab/operations.py) |
| Distillation by answers or by decisions | Built | [distill.py](../lab/distill.py) |
| Channel pruning with rehearsal, layer removal | Built | [operations.py](../lab/operations.py), [rules](PRUNING.md) |
| PyTorch and GGUF quantization | Built | [export.py](../lab/export.py) |
| ONNX graph and layer viewer | Built | [viewer.py](../lab/viewer.py), [layers.py](../lab/layers.py) |
| Versions with parent, reason, tags and notes | Built | `model.json` and `notes.json` in each variant |
| Reviewed training, development and test data | **Waiting for data** | [DATA.md](DATA.md) |
| Browser and phone delivery | Planned | [plans/02](plans/02-optimizations.md) |
| Reports written by a model | Proposed | [plans/03](plans/03-automated-reports.md) |

Full fine-tuning is available but will not fit these models on a 12 GB card. Use QLoRA.

### What differs from revision 1

- The package is called `lab`, and `start.sh` replaces the separate command-line program.
- Results are stored as files inside each experiment. A small database only speeds up lists and search, and can be deleted.
- The text part of each model is loaded. Vision and audio parts are skipped on purpose, which is what the long "UNEXPECTED" list in earlier load reports was about.
- The Atlas graph is a separate small demo in its own experiment, EXP-001. This use case is EXP-000 and has its own graph, built from the tables.

## 4. Plan of action

### The three models

| | Starting point | Changes | Question it answers |
|---|---|---|---|
| **A. Reference** | 12B | None at first. Techniques on and off | How good is the full model? |
| **B. Derived** | 12B | Prune, recover, quantize | How small can 12B get before it loses decisions? |
| **C. Adapted** | E4B | QLoRA or decision distillation, then quantize | Does a smaller model with training match 12B? |

E2B is the quick test bed. Try each new idea there first.

### Starting measurements

Measured on 28 December 2026 with the RTX 4070. "Techniques" means the default set: parsing, graph, multi-hop, rules, verification and the executor, plus constrained output on GGUF models.

| Model | Files | Techniques | Tokens/s | Median answer | Peak GPU memory | Fully correct | Decision correct |
|---|---|---|---|---|---|---|---|
| 12B GGUF Q4_K_M | 7.4 GB | Off | 37.5 | 2.9 s | 7,851 MB | 0 of 4 | 2 of 4 |
| 12B GGUF Q4_K_M | 7.4 GB | On | 34.9 | 2.9 s | 7,869 MB | 1 of 4 | 2 of 4 |
| E4B PyTorch BF16 | 16.0 GB | Off | 10.4 | 5.8 s | 8,969 MB | 0 of 4 | 2 of 4 |
| E4B PyTorch BF16 | 16.0 GB | On | 9.4 | 10.1 s | 9,036 MB | 2 of 4 | 3 of 4 |
| E4B GGUF Q4_K_M | 5.3 GB | Off | 62.2 | 0.9 s | 3,283 MB | 0 of 4 | 2 of 4 |
| E4B GGUF Q4_K_M | 5.3 GB | On | 66.5 | 1.3 s | 3,246 MB | 1 of 4 | 2 of 4 |
| E2B GGUF Q4_K_M | 3.4 GB | Off | 94.9 | 0.9 s | 1,712 MB | 0 of 4 | 2 of 4 |
| E2B GGUF Q4_K_M | 3.4 GB | On | 98.9 | 1.0 s | 1,691 MB | 0 of 4 | 2 of 4 |

"Fully correct" needs the right decision and exactly the right citations. The symbolic executor, which works out the decision from the records, was right on 4 of 4 in every run with techniques on. The checks flagged every wrong model answer.

These come from four demo cases with unreviewed answers. They show that the system works and how fast it is. They are far too few to rank the models. Every figure should be measured again on the development set.

### Pipelines that have run on the real models

Made on the same day with throwaway data (4 to 10 examples), only to prove that each step works. The outputs were deleted afterwards.

| Step | Result |
|---|---|
| QLoRA with DoRA on E2B | 8 examples, saved and reloaded |
| QLoRA on E4B | Fits. 8,613 MB peak GPU memory |
| Distillation, 12B to E2B, decisions | Used 4 of 4 teacher answers. 7,545 MB peak |
| Prune 10% of E2B's channels, by activation | 4.63 to 4.50 billion parameters. The removal log matches the saved tensors in all 35 layers |
| Quantize the pruned copy to NF4 | 6.4 GB. Reloads and answers |
| Merge an adapter | Same predictions as the adapter at full precision (KL divergence 0.00003) |
| Calibrate for GGUF | E4B on the GPU in 95 s. 12B with 20 of 48 layers on the GPU in 244 s |
| Prune E2B 10% by activation, calibrate, convert to GGUF | Runs, but the cut was too deep to use without recovery training. It wrapped every answer in an extra layer: valid format fell from 4 of 4 to 0 of 4 |
| Prune 12B 5% **by weight**, convert to GGUF | **Random text only.** Same at NF4. See [PRUNING.md](PRUNING.md#how-channels-are-ranked) |
| Prune 12B 5% **by activation**, convert to GGUF | 11.91 to 11.48 billion parameters, 7.1 GB. Valid format 4 of 4 and decisions 2 of 4, the same as the original |

Not run at real size: QLoRA on 12B, layer removal, full fine-tuning, and answer distillation.

### Step 1. Provide the data

This is the only step that blocks the rest. Follow [DATA.md](DATA.md). **Done when** `./start.sh data check` lists `train`, `development`, `calibration` and `test` with no answers awaiting review.

### Step 2. Baselines

Benchmark all three models on `mentor:development`, once with no techniques and once with all of them. Add the `rules` and `keywords` controls. **Done when** one report shows all of these side by side.

### Step 3. Find out which techniques help

Starting from all techniques on, switch off one at a time. Keep those whose removal loses cases. **Done when** you have a short list with evidence for each entry.

### Step 4. Model C

1. Render the training split with the techniques you kept.
2. Train with QLoRA. Benchmark.
3. Train a fresh adapter with Distillation, set to `decisions`, with 12B as teacher and the same data. Benchmark.
4. Merge the better one. Benchmark again, because merging can change answers.
5. Convert to GGUF with the calibration file. Benchmark again.

**Done when** the GGUF keeps at least 95% of the cases that 12B gets right, or the lost cases are listed and explained.

### Step 5. Model B

Follow the process in [PRUNING.md](PRUNING.md). Start with a 5% rehearsal on 12B, ranked by activation on the calibration file, then the real cut, a recovery adapter, a merge, and GGUF. **Done when** the smallest version that still passes is tagged `keep`.

12B does not fit on the GPU at full precision, so benchmark each stage at NF4 or as GGUF, and always compare it with an original 12B in the same format.

### Step 6. One final test

Freeze the candidates, then run the `test` split once. If you change anything after seeing the result, you need a fresh test set.

### Commands in the manual and their equivalents here

The [engineering manual](Gemma-4-Model-Engineering.md) uses its own `lab.py`, which is not in this repository. Use these instead. Every one is also a form on the Pipelines page.

| Manual | Here |
|---|---|
| `inspect`, `meta` | Models, Inspect layers |
| `eval` | `./start.sh benchmark run --model NAME --set mentor:development` |
| `compare` | `./start.sh benchmark compare RUN RUN` |
| `fit` | `./start.sh pipeline qlora --model e4b --precision nf4 --data FILE --out NAME` |
| `teach`, then `fit --soft` | `./start.sh pipeline distill --transfer decisions --model e4b --precision nf4 --data FILE --out NAME` |
| `mask` | `./start.sh pipeline prune --mask --model 12b --fraction 0.05 --data CALIBRATION --reason WHY --out NAME` |
| `prune --remove 768` | The same command without `--mask` |
| `merge` | `./start.sh pipeline merge --model e4b --adapter NAME --out NAME` |
| `quant` | `./start.sh pipeline quantize --model NAME --precision nf4 --out NAME` |

The ranking differs slightly. The manual sums squared activations. The lab uses mean absolute activation times the output norm.

## 5. Rules for a fair comparison

- Compare runs with the same questions, techniques and answer limit. The report warns you when they differ.
- Change one thing between two runs.
- Benchmark each stage: original, adapted, merged, converted. If quality drops, you know where.
- Report invalid answers as wrong. Never repair an answer before scoring it.
- Look at lost cases before averages.
- Credit the checker separately. If only the symbolic executor gets a case right, the model did not.
- Keep test questions out of training, out of ranking and out of prompt changes.
- State the number of cases beside every percentage.
