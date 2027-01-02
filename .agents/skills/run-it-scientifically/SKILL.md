---
name: run-it-scientifically
description: The rules every experiment and every stage of this lab is run by, and the checks that must pass before a number means anything. Use before planning a stage, before starting any run, before reporting a result, and before saying that a change helped.
---

# Running it scientifically

**Read [plan/SCIENTIFIC-METHOD.md](../../../plan/SCIENTIFIC-METHOD.md) in full before you plan a
stage or start a run.** Every time. This file is the short form; that one is the requirement, and
where they differ it is right.

A number produced outside these rules is not a result. It is a number, and putting it in front of
the owner as a result is the worst thing an agent can do here.

## The five that are absolute

1. **One change per stage.** A moved number with two possible causes has no cause, and nothing you
   do afterwards recovers it. Several models in one stage is allowed — that is a comparison — but
   it then has no single score, and every measurement is taken once per model.
2. **Never tune on the final test.** Settle the prompt and the settings on calibration or
   development questions. The final test is opened once, and what it says is the result.
3. **Never train on test or demonstration questions.** Check it, do not assume it.
4. **Never invent a number.** Not a score, not a range, not a source, not a reviewer. If it was not
   measured, say it was not measured.
5. **"Not established" is a valid answer.** Refusing to name a winner the evidence does not support
   is correct behaviour, not a failure to deliver.

## Before a run

- **Count the questions first.** `lab/metrics.py` `needed` says how many answers have to change
  before a difference can be established at a given size. Twenty questions need a quarter of them
  to change. Running first and counting afterwards is how you end up unable to say anything.
- **Write the pass marks down and lock them.** A target set after seeing a result is not a target.
- **Prove the instrument before the model.** The rules, the checker and the retrieval are shown
  correct before any model is asked anything. A bent ruler makes every later number meaningless.
- **The precision ladder in order: bf16, then int8, then 4-bit.** Never jump. One step at a time is
  what lets you say which step cost what.

## The order of work

Unchanged model first, as the floor. Then one capability at a time against it. Then all of them
together. Then each removed in turn, to find interference. Only then change the model itself —
adapt, then shrink — one step at a time. Then the final test, once. Then package it and test it
again outside the lab.

## Deciding whether a difference is real

One function decides it for the whole lab: `established` in [lab/measures.py](../../../lab/measures.py).
Do not write another, and do not judge it by eye in a report.

- **Where both runs answered the same questions**, it counts the questions one got right and the
  other got wrong, in each direction — McNemar's exact test. Those are the only questions carrying
  evidence about which model is better.
- **Where they cannot be paired**, it compares the two 95% ranges, which is the cautious reading
  and will stay silent about some real differences.

## When you report

- Every number carries its uncertainty and the exact settings and versions that produced it.
- Say what the result does **not** show. A stated gap is usable; a hidden one is not.
- Quote the measure's own card for how a number is worked out and where it misleads. Do not
  paraphrase it: `library/measures/` holds the words, and the screen, the exported table and the
  report all read the same ones.

## Before you say a change helped

Ask, in order: was the unchanged model measured on the same questions? Was only one thing changed?
Did `established` say the difference is real? Does the measure's own caution apply here? Would the
same sentence survive somebody reading the per-question answers?

If any answer is no, the honest sentence is "it moved, and that is all we can say".
