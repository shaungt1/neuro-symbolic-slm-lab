# Gemma 4 Mentor Lab | Model engineering manual

## 1. Engineering a smaller Gemma model

We want a small language model (SLM) that can read a member’s request, follow the correct business relationships and apply the current organization’s rules on a local device. The engineering question is how to retain those decisions as we reduce the resources needed to produce them. We will measure every change against the original models.

Consider Sarah. She led a software expansion into France and a manufacturing expansion into Germany. She is available and registered as a mentor. A request for German software experience should fail. When the member changes the destination to France, the same candidate should qualify. The rejection must account for both events. The approval must cite the French software expansion.

### Keep the experiments separate

| Experiment | Starting point | What we change | Comparison |
|---|---|---|---|
| Baseline | 12B, E4B, E2B | Nothing learned or compressed | Independent answer key |
| Direct adaptation | Original E4B or E2B | Train small updates on reviewed answers | Same model without updates |
| Teacher transfer | Fresh E4B or E2B | Add a decision signal from 12B | Direct adaptation on identical rows |
| Structural reduction | A copy of 12B | Remove channels, then train for recovery | Original, masked and physically smaller versions |
| Quantization | Each selected parent | Store selected weights in 8 or 4 bits | Its own high-precision parent |

Direct adaptation is the first path. The second path starts from 12B and has two distinct branches. Distillation teaches an existing smaller network. Pruning creates a physically smaller descendant of 12B. Run those branches independently before combining techniques.

### How to use this manual

The companion archive contains the executable commands in this guide. Run them from the directory containing `lab.py`. Sections 2 and 3 require only the published configurations and tokenizers. Section 4 prepares the data. Sections 5 through 10 require actual weights. Section 11 covers reporting. Section 12 offers controls to run before final testing.

**Scope.** This is a text-only, single-device experiment. It accepts the member’s complete authorized records as input. The graph builder and browser can stay offline during training. Keep policies and changing facts outside the model. We are testing whether it learns to use them.

**First checkpoint.** A colleague should be able to inspect all three model structures, explain Sarah’s outcome and identify the comparison for each experiment before allocating a training machine.

## 2. Prepare the Python environment

Use the supplied folder as a standalone project or place it under `experiments/gemma/` in the existing repository. Work in Bash on Linux or Windows Subsystem for Linux. Keep the same working directory in the terminal and VS Code. The Python environment below is isolated from the web application.

### Install the CPU inspection environment

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands. Open the terminal in the extracted folder. Stop at any failed command and inspect its message. Set `set -e` when copying loops into a Bash script. The first install requires internet access. The CPU list records the versions used for these checks.

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
uv pip install -r cpu-tested.txt
python -c 'import torch, transformers, peft; print(torch.__version__)'
```

### Prepare a separate training environment

For the full runs, use a single NVIDIA GPU that supports bfloat16, a 16-bit floating-point format. Select the supported PyTorch build for the actual driver. The following example uses CUDA 12.8. Change the wheel index if the [official PyTorch matrix](https://pytorch.org/get-started/previous-versions/) requires it. The CPU lock must never replace the GPU build.

```bash
deactivate
uv venv .gpu --python 3.12
source .gpu/bin/activate
uv pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu128
uv pip install -r training.txt
uv pip check
nvidia-smi
python - <<'PY'
import torch
assert torch.cuda.is_available() and torch.cuda.is_bf16_supported()
print(torch.cuda.get_device_name(0))
PY
uv pip freeze > gpu-resolved.txt
```

On a CPU-only workstation, skip the second block. Use the CPU environment for the Section 3 checks. In VS Code select the active environment’s `bin/python` using **Python: Select Interpreter**. Use one process at a time. The full-model runner intentionally avoids silent offloading to disk or multiple accelerators.

### Check capacity before downloading

The reference has about 11.96 billion parameters. At two bytes per parameter, the weights alone occupy roughly 23.92 decimal GB. Activations, cached tokens, temporary buffers and training state require additional space. A 24 GB GPU is therefore no guarantee of success. Keep disk space for the original, masked, pruned and merged copies, or process them on separate runs.

**Stop condition.** If 12B cannot complete one forward pass and one training update on the selected host, move that experiment to a larger host. You can continue E2B testing separately. Retain the missing 12B measurement as pending.

## 3. Open the models and inspect the layers

Start with a small download. Unpack the companion archive before starting. The registry pins each instruction-tuned checkpoint to a specific publisher revision. The `meta` command constructs the architecture with shape information only. It does not allocate billions of trained weights. This is the fastest way to examine the network without owning a large accelerator.

```bash
mkdir -p runs
unset HF_HUB_OFFLINE
for m in 12B E4B E2B; do
  python lab.py fetch models/$m --small-download
  python lab.py meta models/$m > runs/$m-structure.json
done
export HF_HUB_OFFLINE=1
python selftest.py
python test_quant.py
```

### Compare your inspection with the supplied inventories

| Checkpoint | Text blocks | Hidden width | Query / value targets | Trainable LoRA weights at rank 8 |
|---|---:|---:|---:|---:|
| Gemma 4 12B Unified | 48 | 3,840 | 48 / 40 | 5,193,728 |
| Gemma 4 E4B | 42 | 2,560 | 42 / 24 | 2,269,184 |
| Gemma 4 E2B | 35 | 1,536 | 35 / 15 | 1,339,392 |

These counts come from constructing the pinned architectures with Transformers 5.27.1. Some 12B attention blocks reuse the key calculation for values. Some smaller-model blocks reuse earlier key and value states. A script that assumes one separate value projection per block would target nonexistent matrices.

### Where to look in VS Code

1. Open `lab.py`. Put a breakpoint inside `inventory`. Start the debugger with script `lab.py` and arguments `meta models/12B`. Expand `m.model.language_model.layers` and select blocks 0 and 5. Compare the attention type, projection names and dimensions.

2. Expand `self_attn`. The query projection forms a representation of what the current token is looking for. The value projection, where present, supplies information that attention combines. The adapter targets only the text modules listed in `targets`.

3. Expand `mlp`, the block’s feed-forward network. On 12B, `gate_proj` and `up_proj` each expand 3,840 features to 15,360. Their outputs combine element by element. `down_proj` maps those channels back to 3,840. These three matrices must stay aligned when pruned.

**Verify.** Compare the JSON with `evidence/`. Meta tensors have shapes but no learned values. To inspect actual numbers, repeat with the loaded checkpoint in Section 5. An unexpected architecture or target count requires a new inventory before editing weights.

## 4. Build and review the examples

The runner accepts one JSON object per line. Open `data/demo.jsonl` for the four complete Michael and Sarah examples. Each row separates the evidence that the model may read from the reviewed answer used to teach or evaluate it.

| Field | Contents | Who sees it |
|---|---|---|
| `input.turns` | The member’s request and any correction in order | Model |
| `input.member` | Role, availability, experience and history status | Model |
| `input.events` and `input.companies` | Event links, companies, industries and markets | Model |
| `input.policy` | Authorized roles, minimum years and policy reference | Model |
| `gold` | Criteria, decision, primary reason, clarification field and references | Training loss or evaluator |
| `id`, `pair`, `family`, `approved` | Identity, grouped variants and review status | Experiment runner only |

### Generate the draft collections

```bash
python drafts.py
wc -l drafts/*.jsonl
```

The proposed starting set has 100 training rows, 20 development rows, 20 calibration rows and 100 test rows. These are draft workloads. They are too formulaic to support a claim about real customers. The generator refuses to overwrite its previous drafts.

1. Have one reviewer read only the inputs. For each request, write the final mode, industry and market. Independently follow the selected person’s events to their companies and apply the supplied policy. A second reviewer compares that judgment with `gold`. Resolve disagreements before approval.

2. Replace repeated sentence patterns with varied phrasing. Include a missing requirement, an unknown record, a change of country, a misleading second event and a policy boundary. Keep only one intended change in each pair. Remove shortcuts that let names, reference codes or ordering reveal the expected answer. Keep paired situations together.

3. Save reviewed copies in `data/` under the same four filenames. Mark `approved` true only on reviewed rows. Record reviewer names and the source hashes in a separate review log. Never copy the demo cases into training. If several evidence sets are valid, add `alternatives` as a list of additional lists of references.

```bash
python lab.py audit
```

**Verify.** The audit checks IDs, cross-split overlap, schema, references and 50 test pairs. It cannot certify that the labels are true. Run the separate association rule checker from the build specification or independently resolve every decision before signing off. Freeze the reviewed files before comparing models.


## 5. Establish the unchanged baseline

Run `source .gpu/bin/activate` and download the original instruction-tuned checkpoints. Each download uses the same repository revision as its structure scan. The full weights are separate from the companion archive. Check the license and storage for each before downloading. Use the GPU environment for the following work.

```bash
unset HF_HUB_OFFLINE
for m in 12B E4B E2B; do
  python lab.py fetch models/$m
done
export HF_HUB_OFFLINE=1
for m in 12B E4B E2B; do
  python lab.py inspect models/$m --out runs/inspect-$m
  python lab.py eval models/$m --split demo --out runs/demo-$m
  python lab.py eval models/$m --split development --out runs/base-$m
done
python lab.py compare runs/base-12B runs/base-E4B runs/base-E2B
```

### Inspect a real weight before changing it

In the debugger, pause immediately after `m = load(...)` in `main`. Evaluate the following expressions in the debug console. The first reports the shape. The second copies just eight numbers to the CPU. The third confirms which text modules can receive adapters.

```python
m.model.language_model.layers[0].mlp.gate_proj.weight.shape
m.model.language_model.layers[0].mlp.gate_proj.weight[0,:8].detach().float().cpu()
targets(m)[:6]
```

### Check that the task works before training

Open `runs/demo-12B/predictions.jsonl`. Find the original answer in `raw`, then inspect the parsed outcome and checks. Michael should fail the first policy and pass the second. Sarah should fail for Germany and pass after the correction to France. Record disagreement as a finding. Never revise a key just to agree with a model.

The runner uses the native chat template, disabled thinking, greedy decoding, one prompt at a time and a ceiling of 384 generated tokens. It does not repair malformed output. Strict parsing removes the terminal stop token only. Each scored run records the dataset and prompt hashes. Preserve these settings across variants.

**Decision.** If all models fail the same case, check the question, records, prompt and reference first. If an unchanged small model already performs well, keep it as a serious candidate. Use development results to choose training settings. Reserve the independent test comparison until the candidates are frozen.

## 6. Adapt the existing small models

In the first path, we add Low-Rank Adaptation (LoRA) to selected attention calculations. The original weights remain frozen. A small pair of trainable matrices learns an adjustment to each selected calculation. This lets us measure how much the update changes the decision and remove it without losing the original checkpoint.

### Configure the first trial

In `attach`, the runner discovers existing text query and value projections, sets rank 8, scaling parameter 16 and dropout 0, then checks that only the two adapter matrices per target can change. Rank determines the width of the learned correction. These are starting settings for a controlled experiment. They have no privileged claim to optimality.

In `encode`, render the user request with the actual generation prefix. Append the reviewed answer and the end-of-turn token. In `supervised`, score only predictions of those answer tokens. This avoids updating the adapter for copying the prompt. The 12B generation template adds control tokens that can change the boundary if the full conversation is formatted a second way.

The runner uses AdamW, one case per update, a learning rate of 0.0001, a gradient norm limit of 1 and one pass through the training examples. The same shuffled order starts from seed 42. Inspect `losses.json` for the case ID, loss and gradient norm. A lower training loss alone cannot establish better decisions.

```bash
for m in E4B E2B; do
  python lab.py fit models/$m --epochs 1 --lr 0.0001 --out runs/direct-$m
  python lab.py eval models/$m --adapter runs/direct-$m/adapter \
    --split development --out runs/dev-direct-$m
  python lab.py compare runs/base-$m runs/dev-direct-$m
done
```

### Verify the adapter in isolation

1. Compare the saved `adapter_config.json` with the target inventory. Check the base hashes in `manifest.json`. Only the corresponding checkpoint can load that adapter.

2. Review one case that changed. If Sarah now qualifies for German software expansion, find out whether the model changed the market, confused the companies or applied the wrong rule. Record the exact failure before trying a second setting.

3. Reload the original without `--adapter` as the disabled control. If repeating the trial, begin from the same original weights and change only one setting. Give each run a new output name.

**Keep or roll back.** Retain a candidate only if the improvement is relevant to the identified weakness. If it fixes phrasing but invents evidence, report both changes. The original remains available without retraining.

## 7. Transfer decisions from 12B

The second path starts with 12B. The original study proposed teaching a smaller model with verified 12B answers. If all those answers are identical to the existing labels, repeating them would add no new supervision. This manual proposes a controlled variant called **decision distillation**. It transfers the teacher’s relative preference among the four outcomes while keeping the complete reviewed answer as the main training target.

### Create the teacher file

```bash
python lab.py teach models/12B --out runs/teacher
python - <<'PY'
import json
d = json.load(open("runs/teacher/teacher.json"))
print(d["order"])
print(sum(v["use"] for v in d["records"].values()), "usable of", len(d["records"]))
PY
```

For each training case, the teacher sees the prompt and the correct answer prefix up to the decision. The runner locates the first token distinguishing eligible, ineligible, clarify and insufficient. It extracts those four scores and normalizes them with temperature 2, which softens the preference. Teacher and student locate the corresponding token positions independently.

If 12B favors the wrong outcome, the runner suppresses the extra signal for that case. The row still receives ordinary supervised training. If it favors the right outcome, the student learns from both the full answer and the restricted teacher distribution. These four values are conditional teaching signals. They do not measure how confident the model should be in a real recommendation.

### Train a fresh student for each comparison

```bash
for m in E4B E2B; do
  python lab.py fit models/$m --soft runs/teacher/teacher.json \
    --epochs 1 --lr 0.0001 --out runs/distill-$m
  python lab.py eval models/$m --adapter runs/distill-$m/adapter \
    --split development --out runs/dev-distill-$m
  python lab.py compare runs/base-$m runs/dev-direct-$m runs/dev-distill-$m
done
```

Both arms use the same starting weights, adapter layout, rows, order and number of updates. Only the student adds a distribution-matching loss. The formula is full-answer cross-entropy plus 0.25 × temperature² × KL divergence from teacher to student. KL divergence measures the difference between the two distributions.

**Interpretation.** The teacher sees reviewed criteria at the decision boundary. This isolates decision transfer. It cannot by itself demonstrate transfer of parsing or citation quality. Test those from the raw request with no supplied answer. If you adapt 12B first, use Section 6 with 12B, evaluate it, then pass its adapter to `teach` in a separate run. Never transfer the 12B adapter file onto E4B or E2B.

## 8. Prune and recover a 12B copy

This branch physically removes feed-forward channels from Gemma 4 12B Unified. Keep the attention layout, vocabulary, hidden width and number of blocks unchanged. Do not apply the same slice to E2B or E4B. Their layer structure and sharing patterns differ.

### Rank the channels and test the proposed cut

For each calibration prompt, `prune` records the input to every `down_proj` calculation. It sums squared activations for each channel across the observed tokens. Within each layer it ranks channels by that score and proposes removing the least active 768. A rarely active channel could still be essential for an unusual question. Measure the effect before accepting the edit.

```bash
python lab.py mask models/12B --remove 768 --out runs/masked
python lab.py eval runs/masked/model --split development --out runs/dev-mask
python lab.py compare runs/base-12B runs/dev-mask
```

The mask sets selected output columns to zero in a separate copy. It preserves all dimensions. If it breaks a required distinction, stop, reduce the proposed cut or change the ranking method, and rerun from the original. Discard the mask as a deployment candidate.

### Physically remove the same channels

```bash
python lab.py prune models/12B --remove 768 --out runs/pruned
cmp runs/masked/keep.json runs/pruned/keep.json
python lab.py inspect runs/pruned/model --out runs/inspect-pruned
python lab.py eval runs/pruned/model --split development --out runs/dev-pruned
python lab.py compare runs/base-12B runs/dev-mask runs/dev-pruned
```

For each block, retain the same row indices in `gate_proj` and `up_proj` and the corresponding columns in `down_proj`. Save 14,592 as the new intermediate width. Reload in a clean process. Verify the parameter count fell by 48 × 3 × 3,840 × 768 = **424,673,280 parameters**, about 849 MB at 16 bits. Removing 5% of these channels removes only about 3.55% of the whole network. This modest cut leaves a roughly 11.54B model. Device readiness still requires measurement.

### Recover behavior and measure the cost

```bash
python lab.py fit runs/pruned/model --out runs/recovery
python lab.py eval runs/pruned/model --adapter runs/recovery/adapter \
  --split development --out runs/dev-recovered
python lab.py compare runs/base-12B runs/dev-pruned runs/dev-recovered
```

This is a low-cost recovery trial using a fresh adapter. A second recovery trial can add `--soft runs/teacher/teacher.json`. If accuracy remains below the target, keep the last acceptable parent. Do not schedule deeper cuts until the first recovered model has been measured.


## 9. Merge adapters and quantize candidates

Measure the adapter separately before combining it with its parent. A merge adds the learned correction to a fresh copy of the base weights. Saving that copy gives the quantizer one complete model. Do not add the adapter a second time after merging.

### Merge and test at the original precision

```bash
for method in direct distill; do
  for m in E4B E2B; do
    v=$method-$m
    python lab.py merge models/$m --adapter runs/$v/adapter --out runs/merged-$v
    python lab.py eval runs/merged-$v/model --split development --out runs/check-$v
    python lab.py compare runs/dev-$v runs/check-$v
  done
done
python lab.py merge runs/pruned/model --adapter runs/recovery/adapter \
  --out runs/merged-recovered
python lab.py eval runs/merged-recovered/model --split development \
  --out runs/check-recovered
python lab.py compare runs/dev-recovered runs/check-recovered
```

Check both directions of disagreement after reloading. A precision change during merging can alter generation. Resolve differences before attributing later losses to quantization. A merged model with a material regression is a failed conversion.

### Create two independent lower-precision copies

Quantization stores supported weight matrices more compactly. The 8-bit trial uses bitsandbytes LLM.int8. The 4-bit trial uses NormalFloat 4 (NF4) with bfloat16 computation. The embeddings, output head and other excluded modules can remain larger. Neither setting changes the number of learned channels. The calibration split in Section 8 ranks channels for pruning. These two weight-loading methods do not fit scales from that dataset.

```bash
for v in direct-E4B direct-E2B distill-E4B distill-E2B recovered; do
  for b in 8 4; do
    python lab.py quant runs/merged-$v/model --bits $b --out runs/q$b-$v
    python lab.py eval runs/q$b-$v/model --split development --out runs/dev-q$b-$v
    python lab.py compare runs/check-$v runs/dev-q$b-$v
  done
done
```

Only include variants that passed the previous check. Never quantize the 8-bit copy to produce the 4-bit one. For the compression-only control, replace the source with `models/E2B`, `models/E4B` or `models/12B`, use a unique output name and compare with its own original.

**Verify.** Inspect `manifest.json` for the list of converted modules. Confirm the new model reloads offline. Compare actual file sizes, memory and speed. The first outputs are Transformers directories containing SafeTensors weights. A browser, mobile or GGUF export requires a separate compatibility test on the selected runtime.

## 10. Validate against the frozen baseline

Before running the test set, write down the selected variants, target metrics, hardware and permitted changes. Finish model selection on development cases. Use a single independent scoring round for the selected versions. If the team tunes on these results, reserve a fresh test set for the next claim.

### Run the original models and selected candidates

The example below compares both E2B branches with the recovered 12B descendant. Modify the list to reflect the variants that actually passed development. Add E4B variants when available. Keep the same model names, candidate paths and saved prompt.

```bash
python lab.py audit
for m in 12B E4B E2B; do
  python lab.py eval models/$m --split test --out runs/test-$m
done
for v in direct-E2B distill-E2B recovered; do
  python lab.py eval runs/merged-$v/model --split test --out runs/test-$v
  for b in 8 4; do
    python lab.py eval runs/q$b-$v/model --split test --out runs/test-q$b-$v
  done
  python lab.py compare runs/test-$v runs/test-q8-$v runs/test-q4-$v
done
python lab.py compare runs/test-12B runs/test-E4B runs/test-E2B \
  runs/test-direct-E2B runs/test-distill-E2B runs/test-recovered
python lab.py compare runs/test-12B runs/test-q4-direct-E2B \
  runs/test-q4-distill-E2B runs/test-q4-recovered
```

### Read the report

| Measure | What to calculate or inspect |
|---|---|
| Complete accuracy | All criteria, decision, reason, clarification and evidence correct, divided by all requests. Invalid answers count as failures. |
| Eligibility precision | Correct approvals divided by all approvals. If there are no approvals, precision is undefined. |
| Recall | Correct approvals divided by all actually eligible cases. This exposes a model that rejects almost everyone. |
| Pair accuracy | Both members must be fully correct. Separate expected changes from stable outcomes in the review. |
| Retention | Cases correct for both models divided by correct cases for the reference. List losses and gains separately. |

**Decision.** Aim for at least 95% complete accuracy and 95% eligibility precision. Check the underlying counts and protected cases before drawing conclusions. A model matching the overall score can still lose a critical decision. A 100-case pilot cannot prove population-level equivalence. Report any unresolved loss explicitly.

## 11. Reproduce the result and diagnose failures

Use `report.json` for quality and `predictions.jsonl` for individual errors. The first argument to `compare` is always the reference. If 12B answers 96 requests correctly and the student retains 93 of them, retention is 93 / 96 = 96.9%. Even if the student fixes three other errors and also scores 96%, it still lost three correct answers. This example illustrates the calculation.

### Measure the deployment trade-off

Record the machine, model bytes, loading time, peak process memory, peak GPU allocation and median and 95th percentile generation times. The runner performs one unscored warm-up. Times cover generation after tokenization. They exclude network and browser delays. Repeat the frozen workload in fresh output directories on the same device. Repeats measure runtime variability and do not increase the number of independent cases.

For each selected model, compare its native parent, its compressed version and the 12B reference. Show the original incorrect predictions even if the separate application verifier blocks them. If the only improvement comes from the checker, credit the checker. An SLM is ready for a device trial only after the intended device and its actual budget are known.

### What to do when a check fails

| Observation | Corrective action |
|---|---|
| A module or tensor shape differs | Confirm the revision and run the structure scan again. Never force a mismatched adapter onto a different base. |
| Loss falls but decisions get worse | Decode the answer boundary, inspect the data and compare with the disabled adapter. Revert before changing settings. |
| Mask and pruned results diverge | Compare retained indices, width, saved configuration and first-token scores. Inspect rounding before accepting the slice. |
| A 4-bit kernel rejects a shape | Record the exact failing layer. Restore the parent, use supported dimensions or a compatible backend, then repeat the control. |
| Source hashes or prompts differ | Rebuild matched runs. Do not interpret a changed task as a model improvement. |

### What has been checked

The supplied inventories use the real model configurations and tokenizers. All 240 draft rows were encoded with each tokenizer. The CPU tests used tiny, randomly initialized Gemma networks to check adapter updates, disabling, save and reload, merge, decision-loss plumbing, slicing and quantized reloads. No original trained weights were benchmarked here. The full GPU trials and reviewer-approved test run remain open.

**Primary references.** [Gemma 4 12B](https://huggingface.co/google/gemma-4-12B-it), [E4B](https://huggingface.co/google/gemma-4-E4B-it), [E2B](https://huggingface.co/google/gemma-4-E2B-it), [PEFT LoRA](https://huggingface.co/docs/peft/en/developer_guides/lora), [PyTorch distillation](https://docs.pytorch.org/tutorials/beginner/knowledge_distillation_tutorial.html), [Minitron pruning research](https://arxiv.org/abs/2408.11796) and [bitsandbytes](https://huggingface.co/docs/transformers/en/quantization/bitsandbytes). The pruning fraction, adapter settings and four-outcome teaching method are experimental choices for this lab.


## 12. Optional controls before the final test

Run these controls during development, before freezing the candidates in Section 10. They answer questions that the main comparison leaves open. Choose only the controls that serve your decision and keep the original runs.

### Does a specialized 12B teacher help?

A separate adapter on 12B lets us compare a general teacher with a specialized teacher. Use a versioned output directory. Do not silently replace the teacher file used for the first distillation run.

```bash
python lab.py fit models/12B --out runs/direct-12B
python lab.py eval models/12B --adapter runs/direct-12B/adapter \
  --split development --out runs/dev-direct-12B
python lab.py compare runs/base-12B runs/dev-direct-12B
python lab.py teach models/12B --adapter runs/direct-12B/adapter \
  --out runs/teacher-adapted
for m in E4B E2B; do
  python lab.py fit models/$m --soft runs/teacher-adapted/teacher.json \
    --out runs/student-alt-$m
  python lab.py eval models/$m --adapter runs/student-alt-$m/adapter \
    --split development --out runs/dev-alt-$m
  python lab.py compare runs/dev-distill-$m runs/dev-alt-$m
done
```

A teacher trained on the same rows can become overconfident. Report the fraction of teacher signals accepted in each run. For a stronger follow-up, train the teacher on disjoint families and generate its preferences on unseen training families, keeping the student’s inputs fixed across controls.

### Would compression alone have been enough?

```bash
for m in 12B E4B E2B; do
  for b in 8 4; do
    python lab.py quant models/$m --bits $b --out runs/plain-$m-$b
    python lab.py eval runs/plain-$m-$b/model --split development \
      --out runs/dev-plain-$m-$b
  done
  python lab.py compare runs/base-$m runs/dev-plain-$m-8 runs/dev-plain-$m-4
done
```

If the unadapted compressed parent meets the task requirements, keep it in the final comparison. An adapter must earn its additional complexity by improving an identified behavior. A 4-bit 12B model still has approximately 12 billion parameters.

**Archive the decision.** Save the source revision, environment freeze, verified split hashes, parent, teacher, target modules, retained indices and raw results. Include one recovered case, one unresolved error if present, and the device measurements behind the decision.

