# Data guide

This is what the lab needs from you, where each file goes, and how to check it. Nothing here needs a model or a GPU.

## The order of work

1. Edit the fact tables and policies, or keep the ones that are there.
2. Write the questions for a split.
3. Write what each question means.
4. Run `./start.sh data keys SPLIT`. The lab derives the expected answers from the tables.
5. Have a person check every answer, then run `./start.sh data approve SPLIT --reviewer "Name"`.
6. Run `./start.sh data check`. It must end without `FAILED`.
7. For training, run `./start.sh data render train --out my-train`. This writes `datasets/my-train.jsonl`, which then appears in the Pipelines page.

The four demo cases show every file format. Their answers are drafts that no person has approved, so benchmarks refuse them unless you tick "Allow answers no one has reviewed".

## Files

### Facts: `data/facts/`

| File | Columns |
|---|---|
| `members.csv` | `org,member,name,role,available,years,history_complete` |
| `companies.csv` | `org,company,name,industry` |
| `expansions.csv` | `org,event,leader,company,market` |

- Identifiers use lowercase letters, numbers, `-` and `_`. They only have to be unique inside one organization.
- `available` is `true`, `false` or `unknown`. `history_complete` is `true` or `false`.
- `leader` and `company` must exist in the other two tables.
- Every value is required. Write `unknown` where the format allows it. Never leave a blank.

### Rules: `data/rules/`

`policies.json` holds each organization's allowed roles and minimum years for each kind of help. `vocabulary.json` holds the allowed words and their meanings.

The allowed values for mode, industry and market are also part of the answer format in [mentor.py](../lab/usecases/mentor.py) (`Criteria`). Adding a new industry or market means changing both places.

### Questions: `data/cases/SPLIT.jsonl`

One JSON object per line. `turns` holds the member's messages in order, up to eight.

```json
{"id":"train-001","org":"itla","member":"robert","turns":["Can Robert mentor me on taking a software company into France?"]}
```

### Meanings: `data/intents/SPLIT.jsonl`

One line per question, with the same `id`. Use `null` when the member left something open.

```json
{"id":"train-001","mode":"mentoring","industry":"software","market":"FR","family":"robert-france"}
```

| Optional field | Use |
|---|---|
| `family` | The base situation. All wordings of one situation share a family and must stay in one split. |
| `pair_id` | Joins exactly two cases that differ in one thing. |
| `pair_expects` | `change` if the answer should differ between the two, `stable` if it should not. |

### Answers: `data/keys/SPLIT.jsonl`

Written by `data keys`. Do not write these by hand. Each key stores a fingerprint of the source tables. If a table changes, old keys stop loading until you derive and review them again. Approved keys are never overwritten.

### Changed facts: `data/snapshots/NAME/`

To test "same question, one fact changed", copy `facts/` and `rules/policies.json` into a named snapshot, change one value, and add `"snapshot_id":"NAME"` to the case.

## Splits

| Split | Used for | Suggested first size |
|---|---|---|
| `train` | Fine-tuning and distillation | 100 |
| `development` | Choosing settings | 20 |
| `calibration` | Ranking channels for pruning, guiding GGUF quantization | 20 |
| `test` | One final score | 100, as 50 pairs |

The sizes come from the [engineering manual](Gemma-4-Model-Engineering.md). `data check` fails if a question, id or family appears in two splits. The lab refuses to turn `test` or `demo` into training data.

Aim for a mix of outcomes. If most training rows are rejections, a model can learn to reject everyone.

## Any other use case

For plain question and answer pairs, skip everything above. Put a file in `datasets/` with one object per line:

```json
{"prompt":"What are the annual dues?","answer":"120 USD"}
```

It is available both for training and as a benchmark set, scored by exact match. Keep training and test rows in separate files, because the lab cannot tell them apart here.

`datasets/` is not stored in Git. Files in `data/` are.
