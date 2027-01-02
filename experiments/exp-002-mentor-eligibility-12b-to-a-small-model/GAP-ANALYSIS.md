# EXP-002 — gap analysis, round 4

**Written for:** the owner. Kept inside the experiment because it names private data.
**Date:** 1 January 2027. Every tab opened in a browser on current code; nothing carried over.

`./start.sh quality EXP-002` → **0 problems.** 94 front-end tests, full Python suite exit 0.

---

## Is it independent? Yes, and it is checked in one place

`lab/scope.py` is the only thing that decides what an experiment may use. Tested directly:

| Asked | Answer |
|---|---|
| May EXP-002 use `12b-q4km` (made by EXP-000)? | **Refused — belongs to EXP-000** |
| May EXP-002 use `e2b-graph2` (made by EXP-000)? | **Refused — belongs to EXP-000** |
| May EXP-002 use `12b`, `e4b`, `e2b` (originals)? | Allowed — an original belongs to everybody |
| May EXP-000 use its own `12b-q4km`? | Allowed |

| Experiment | Capability kinds offered | Sees EXP-002's own? | Scripts | Files | Stages |
|---|---|---|---|---|---|
| EXP-000 | 0 | none | none | 13 | 0 |
| EXP-001 | 1 (handed to it) | none | none | 5 | 0 |
| **EXP-002** | 9 | its own 3 | 3 | 39 | 9 |

---

## Every tab, five ways

**C** correctness · **R** requirements · **F** faults · **U** usability · **X** UX and accessibility

| Tab | C | R | F | U | X | What is left |
|---|---|---|---|---|---|---|
| Overview | ok | ok | ok | ok | ok | — |
| **Stages** | ok | ok | ok | ok | ok | results fill in only once something runs |
| Models | ok | ok | ok | ok | ok | — (provenance is shown: "Made from X by Y", with the reason and the stage) |
| Data | ok | ok | ok | ok | ok | — |
| Documents | ok | ok | **fixed** | ok | **fixed** | a button inside a button; now none anywhere |
| Capabilities | ok | ok | ok | ok | ok | — |
| Tools | ok | ok | ok | ok | ok | — |
| **Code** | ok | ok | ok | ok | ok | no terminal; one named script at a time |
| Tests | ok | ok | ok | ok | ok | — |
| History | ok | ok | ok | ok | ok | — |
| Notes | ok | ok | ok | ok | ok | — |

Checked on every tab: zero nested buttons, zero console errors, every list keyed so no row can be
dropped (the page tests now fail if one is not).

---

## The nine stages — all fully planned

Every stage has its objective, its models, its capabilities, its questions, what changes, and what
it is compared against. The only steps left on any of them are **Run** and **Result**, which need
a model.

| Stage | Models | Changes | Compared with |
|---|---|---|---|
| 0 Prove the instrument | all three | nothing (said so) | — |
| 1 Settle the prompt on calibration | all three | nothing | — |
| 2 What the raw models can already do | all three | nothing | — |
| 3 Capabilities, no training | all three | nothing | Stage 2 |
| 4 Adapt the 12B, one shared adapter | 12b | **Fine-tune (LoRA)** on the reviewed training cases | Stage 3 |
| 5 Adapt E4B and E2B directly | e4b, e2b | **Fine-tune (LoRA)**, same data | Stage 4 |
| 6 Shrink the adapted 12B | 12b | **Prune channels**, then **Quantize** at 8-bit and 4-bit | Stage 4 |
| 7 The final test, run once | all three | nothing | Stage 2 |
| 8 Package and re-test outside the lab | all three | nothing to the model | — |

Stage 6 carries two changes on purpose, so the loss from pruning and the loss from quantizing can
be told apart rather than blamed on each other.

---

## The scorecard — 23 lines

**Two targets at 95%:** Fully right · Right when it says eligible.

**Five capability slices**, one per group of 20: semantic parsing (`context`), graph and ontology
(`links`), symbolic rules (`policy`), abstention (`uncertainty`), counterfactual (`stability`).

**Whole pairs:** pairs that should change · pairs that should hold.

**Each part alone:** decision · reason · evidence.

**Reported and never added to the model's score**, as the paper requires: what the lookup
supplied · the rule engine's own decision · wrong answers the checker caught · right answers it
blocked.

**Shrinking:** kept from the baseline · size on disk · peak GPU memory · writing speed · time in
the slow cases.

---

## Still open, honestly

1. **Nothing has been run on a model.** Stage 0 is complete as evidence — rules 220/220, checker
   32/32, retrieval proven across 220 cases. Stages 1–8 are planned and waiting.
2. **No terminal.** A named script with its output is built, and that is the useful part of one.
3. **No WCAG 2.2 audit of the whole app.** One real fault was found and fixed on one tab by
   driving it; that is not the same as an audit.

## Two things I had listed as missing and which are already built

Checked rather than assumed, and both were wrong on my earlier list:

- **Model provenance is shown.** A made model reads "Made from Gemma 4 12B by gguf", with the
  reason and the stage it came from. EXP-002 simply has no made models yet, so its section is
  empty, which is not the same as the feature being absent.
- **Stage results join by themselves.** Each stage already returns a scorecard table: a column for
  every finished test of that stage, the test of the stage it is compared with placed first, and a
  row for each of the 23 lines. Verified on stage 3: 23 rows, 0 columns, because nothing has run.
  The moment a test finishes it appears there with nothing to wire up.
