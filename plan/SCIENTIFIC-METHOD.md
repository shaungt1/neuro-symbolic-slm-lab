# How an experiment is run. No step may be skipped.

These rules apply to every experiment and every stage, whatever the use case.

---

## One model per stage

A stage is **one model, one change, one question.** Never two models, never two changes.

Two models in one stage means the stage cannot say which model produced which result without
the reader doing the work the stage was supposed to do. Two changes means a moved number has
two possible causes and therefore no cause.

`Stage.models` currently allows up to eight ([lab/store.py:165](../lab/store.py#L165)) and the
interface encourages more than one ([Stages.tsx:104](../web/src/Stages.tsx#L104)). Both are
wrong and both change.

---

## The precision ladder. In order. Never jump.

**bf16 → int8 → 4-bit → lower.** Each step measured against the step before it, on the same
questions, with the same prompt.

Jumping from 16-bit to 4-bit gives one number and no idea what caused it. Going one step at a
time is what lets you say "at 8-bit we kept the decision and lost 4% of the evidence
citations", which is the only useful form of that sentence.

---

## The order of work in any experiment

1. **Prove the instrument first.** The rules, the checker and the retrieval are shown correct
   before any model is asked anything. A bent ruler makes every later number meaningless.
2. **Settle the prompt on calibration questions only.** Never on the final test.
3. **Measure the unchanged model.** This is the floor everything else is held against.
4. **One capability at a time**, each against that floor.
5. **All capabilities together.**
6. **Each capability removed in turn**, to find interference between them.
7. **Then change the model** — adapt, then shrink — one step at a time.
8. **The final test, once.**
9. **Package it and test it again outside the lab.**

---

## Before a run starts

- **The sample-size check runs first.** `lab/metrics.py:22` (`needed`) and
  `lab/explore.py:112` (`smallest`) exist for this. Running first and counting questions
  afterwards is how you end up unable to establish anything.

  Measured for this lab, comparing two models on the same questions:

  | Questions | Answers that must change before the result counts |
  |---|---|
  | 20 | 5 — a quarter of them |
  | 50 | 6 — 12% |
  | 100 | 6 — 6% |
  | 220 | 6 — 3% |

- **The pass marks are written down before the run**, and locked. A target set after seeing a
  result is not a target.
- **More than one seed.** A single run at one seed is one sample presented as a fact. The seed
  is currently hard-set to 42 ([lab/benchmark.py:611](../lab/benchmark.py#L611)).
- **The leak check passes** — no test question appears in training data.

---

## Deciding whether a difference is real

**Use McNemar's test.** It is already in this lab —
[lab/metrics.py:28](../lab/metrics.py#L28), exact and two-sided — and already wired into
`./start.sh benchmark compare`.

It is **not** wired into the scorecard, the stage results, the Measurements panel or the
report. Those use a check of whether two 95% ranges overlap, which is the weaker and wrong
test for paired data, and which has already caused results to be reported to the owner as
*not established* when they may well be significant. Fixing this is in
[TODO.md](TODO.md) phase 2 and it corrects the record.

Report the confidence interval on the **difference** (`metrics.paired`), not two separate
intervals side by side.

---

## Loss. Measure it in all three senses.

None of these is currently a scorecard line.

### 1. Model loss
Training loss and validation loss, and perplexity. Training loss is computed during a LoRA run
and never shown. Perplexity exists only as "added loss per word piece" inside the format
checks ([lab/formats/checks.py:20](../lab/formats/checks.py#L20)), which has pass marks
(0.05 fine, 0.2 high) but is not a measure of any model.

### 2. Loss from shrinking
What each precision step costs: answers that flipped right-to-wrong and wrong-to-right,
added loss per word piece, drift from the original. The ingredients exist
(`kept_answers`, `drift`, `metrics.paired`); none is reported per precision step.

### 3. Loss of capability
Each capability's own score as the model shrinks. This is what the owner's experiment is
actually about and it is measured nowhere.

---

## What must never happen

- Test or demonstration questions used for training.
- The final test opened to tune something.
- A result reported without its uncertainty.
- A winner named that the evidence does not support. "Not established" is a valid answer and
  refusing to choose is the correct behaviour.
- A number invented, estimated or predicted and presented as measured.
