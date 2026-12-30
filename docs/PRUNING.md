# Pruning rules and process

Pruning permanently removes part of a copy of a model. These rules keep every removal explainable and reversible.

## Rules

1. **Never prune an original.** Every run writes a new variant. The lab refuses to overwrite one.
2. **Write the reason first.** The pipeline does not start without one.
3. **Measure before and after** on the same development questions with the same settings.
4. **Rehearse the cut.** Tick "Rehearsal" to silence the channels without removing them. If that already breaks the answers, do not make the cut.
5. **Change one thing at a time.** One cut, or one recovery training run, then a benchmark.
6. **Keep the last good parent** until the smaller model has passed.
7. **Quantize last.** Prune and recover at BF16, then quantize the result.
8. **Do not use the test split** to choose what to cut.

## What can be removed

| Part | Allowed | Why |
|---|---|---|
| Feed-forward channels | All models | The same channel is cut from three matching matrices, so shapes stay consistent |
| Whole layers | 12B, and other models whose layers do not share data | E4B and E2B share attention results and per-layer embeddings between layers. Use **Save switched-off parts** there |
| Attention heads, vocabulary, hidden width | No | Not implemented. Each changes shapes across the whole model |

Removing 10% of channels removes far less than 10% of the model. On E2B it removed 2.8% of all parameters, because the lookup tables are untouched.

The new width is rounded to a multiple of 256, because quantized formats pack rows in blocks of that size.

E2B's later layers are twice as wide as its early ones. They keep that ratio, so a 10% cut takes 512 channels from the narrow layers and 1,024 from the wide ones.

## How channels are ranked

- **Activation (default):** how strongly each channel fires on your calibration questions, times its output norm. Needs a calibration file. The measurement runs on a 4-bit copy when a GPU is available. The cut is always made on the BF16 weights.
- **Weight:** the product of the three matrix norms. Needs no data, but it is blind to how the model is used. **Do not use it on the 12B.**

Measured on 12B with 5% of channels silenced, on two prompts not used for ranking:

| Ranking | Distance from the original (KL divergence, 0 is identical) | Same next token |
|---|---|---|
| Weight | 21.4 | 0.3% |
| Activation, 8 calibration prompts | 0.146 | 87.6% |

The weight-ranked 12B produced only random text. Every tensor in the file was correct, and the pipeline reported success. Always benchmark a cut before you build on it.

A quiet channel can still matter for a rare question. Ranking suggests a cut. The benchmark decides.

## What is recorded

| File in the variant's folder | Contents |
|---|---|
| `model.json` | Parent, reason, settings, ranking method, parameters before and after, data fingerprint |
| `pruning.json` | For each layer: the exact channel numbers removed and the share of the ranking score they held |
| `notes.json` | Your tags and comments, edited on the model's page |

Open the variant on the **Models** page to see removals per layer. Results are saved inside the loaded experiment.

## Try it live first

Open the model in the **Visualizer**. Click layers to switch them off or remove them, press **Measure** to see how much the answers change, and chat with the result. Nothing is saved until you start a job on the **Jobs** tab.

## Process

1. Test the parent on your development questions.
2. Run **Prune channels** at 5%, ranked by activation, with Rehearsal ticked. Benchmark it.
3. Run the same cut without Rehearsal. The answers should match the rehearsal closely.
4. Compare all three on the Benchmarks page. Read the "lost" list first. A better average can hide a lost case.
5. If it lost cases, train a recovery adapter with **QLoRA**, merge it, and benchmark again.
6. Tag it `keep` or `rejected`, and write why in the note.

Go deeper only after a cut has been recovered and measured. If a cut fails, the parent is still there. Delete the failed variant's folder when you no longer need the record.
