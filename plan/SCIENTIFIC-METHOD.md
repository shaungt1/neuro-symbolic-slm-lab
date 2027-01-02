# How an experiment is run. No step may be skipped.

These rules apply to every experiment and every stage, whatever the use case.

---

## One change per stage. One model, unless the stage exists to compare models.

A stage is **one change and one question.** Never two changes: a moved number with two possible
causes has no cause, and no amount of care afterwards recovers it. That half of the rule is
absolute.

The other half was written as "never two models" and that went too far. Checked on 1 January 2027
against the experiments that exist: the owner's own has stages running three models over the same
questions with the same settings, which is a comparison and a fair one. The worry behind the rule
— that a result could not be attributed to a model — does not apply here, because every test the
lab records carries its own model.

So the rule as it stands:

- **One model**, when the stage measures what a change did. Its result is then one number and
  belongs to that model.
- **Several models**, when the stage exists to compare them. It then has **no single score**: every
  measurement is taken once per model, and reading one number out of three is the mistake. The
  stage says this on the page when it holds more than one.

`Stage.models` allows up to eight and is deliberately not narrowed.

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

**Done on 1 January 2027.** It is now what the scorecard, the stage results, the Measurements
panel and the report all use, through one function —
[lab/measures.py](../lab/measures.py) `established` — so the three cannot disagree. Where both
runs answered the same questions, the questions one got right and the other got wrong are counted
in each direction, and those are the only questions that carry evidence about which model is
better. Where they cannot be paired — a measure with no answer per question, or two different
question sets — the two likely ranges are compared instead, which is the cautious reading and
will stay silent about some real differences.

This corrects the record. It was the overlapping-ranges check before, which is the weaker and
wrong test for paired answers: 31 of 40 against 39 of 40 have ranges that overlap comfortably,
while nine questions fixed against one broken could hardly be chance. Results already reported to
the owner as *not established* may read differently now.

Still open: report the confidence interval on the **difference** (`metrics.paired`), rather than
two separate intervals side by side.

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
