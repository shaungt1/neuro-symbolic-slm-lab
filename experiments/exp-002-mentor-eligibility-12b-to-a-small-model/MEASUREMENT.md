# How this experiment is measured

**Written for:** the owner, and anyone reading a result from this experiment.
**Settled:** 1 January 2027, before any model had been run on the final test.

Written down first on purpose. A measure chosen after seeing a result is not a measure, it is an
explanation, and the difference is the whole of whether this is science.

---

## The two targets

From the owner's paper, unchanged:

| Target | What it means |
|---|---|
| **95% fully right** | decision, reason **and** evidence all correct on the same case |
| **95% eligibility precision** | of the answers saying *eligible*, 95 in 100 are right |

Everything else on the scorecard is reported, not targeted. A number with no target is still a
result; a target invented afterwards is not.

---

## What counts as the baseline, and what is measured against what

This is the part that decides whether a retention number means anything.

| Stage | What it establishes | Held against |
|---|---|---|
| 2 — raw models | What 12B, E4B and E2B can already do, unchanged | nothing; it is the floor |
| 3 — capabilities, no training | What the software adds without touching a weight | Stage 2 |
| **4 — the adapted 12B** | **The reference ceiling.** One shared adapter, every capability on | Stage 3 |
| 5 — E4B and E2B adapted directly | The *adapt a small model* arm | **Stage 4** |
| 6 — the adapted 12B shrunk | The *shrink a large model* arm: prune, then 8-bit, then 4-bit | **Stage 4** |
| 7 — the final test | Every candidate frozen, run once, on the held-out 100 | Stage 2 |

**Stage 4 is the baseline for every quantized or pruned model.** Retention is measured against it
and against nothing else. Measuring a 4-bit model against the raw 12B would mix two changes —
what the capabilities added and what the shrinking cost — and no number from that tells you
which one moved.

Stage 6 runs pruning and quantizing as **two separate changes** for the same reason: so the loss
from each can be told apart instead of blamed on the other.

---

## The three rules this experiment will not break

From the owner's paper, and each one is a way of lying to yourself if ignored.

**1. What the software did is never added to what the model did.** Four lines are reported beside
the model's score and never inside it: what the lookup supplied, what the rule engine decided from
the same facts, what the checker caught, and what the checker wrongly blocked. A record the lookup
never supplied cannot be cited, so a miss there is a retrieval fault and is never counted against
the model.

**2. The raw answer is kept before anything corrects it.** A correction made by software is not a
success for the model. The stored prediction is what the model wrote.

**3. The final test is opened once.** No threshold, prompt or checkpoint is chosen from it. That
is what the 20 development and 20 calibration cases are for, and the lab locks the plan the first
time the final test is opened.

---

## The six capabilities, and the number that judges each

The five groups of twenty are the measurement, as the paper states: *"The five dataset groups are
not six independent tests."* Every number below comes from the same saved predictions.

| # | Capability | Judged by | Reads |
|---|---|---|---|
| 1 | Semantic parsing and context | *1. Semantic parsing* and *Every field read correctly* | `group:context`, `request_understood` |
| 2 | Knowledge graph and ontology | *2. Knowledge graph and ontology* | `group:links` |
| 3 | Multi-hop reasoning | *3. Multi-hop reasoning* | `group:policy` |
| 4 | Symbolic rule reasoning | *4. Symbolic rule reasoning* | `decision` — right answer **and** right reason |
| 5 | Symbolic verification | *5. Symbolic verification* | `evidence` — exactly the facts it depends on |
| 6 | Counterfactual reasoning | *should change* and *should hold* | `pairs_change`, `pairs_stable`, whole pairs only |
| — | Abstention | *Abstention* | `group:uncertainty` |

Capability 6 is scored on **whole pairs**: a pair passes only when both halves are right. A model
that always changes its answer on the second turn fails, and so does one that never does.

---

## The rest of the scorecard, and why each is there

**Classification.** Eligibility precision, recall and F1, so neither precision nor recall can be
bought with the other. F1 across all four decisions, because clarify and insufficient are rare and
would otherwise disappear into the average. MCC, because the decisions are imbalanced — 51
eligible to 4 insufficient — and accuracy alone flatters a model that ignores the rare ones.

**Critical errors, counted not averaged.** Approving someone who should not be approved is the
costliest mistake this experiment can make, so it is a count, not a rate inside an average.

**Can the answer be read at all.** Valid format, right-content-wrong-format, broke down, hit the
length limit. Without these a zero is ambiguous: a model that cannot produce JSON and a model that
is wrong look identical.

**Does it say the same thing twice.** Repeat agreement: of several answers to the *same question
inside one run*, how often two of them agree. It needs a method that answers more than once, so it
is blank on every run so far, and it is a property of that run — it is not evidence that a score
would come out the same in a second run.

**Is a difference between two runs real at all.** This is the separate question, and repeat
agreement does not answer it. The instrument for it is running the same test twice with the same
settings and comparing the two with `./start.sh verdict TEST1 TEST2`. Until that has been done
once, every gap between two runs in this experiment — including E2B against E4B — is a gap of
unknown size: 20 questions means one question is worth five points, so a five-point difference
could be one answer. **No claim that a change helped may rest on a gap of 20 questions until a
repeat of the same test has shown how far a score moves on its own.**

**What shrinking costs.** Kept from the baseline is the retention number. Beside it: drift, size on
disk, peak GPU memory, computer memory, load time, writing speed, typical and slowest response.
A smaller model that is too slow to use has not succeeded.

---

## What is known so far

| | |
|---|---|
| Instrument proven | rules 220/220 · checker 32/32 · every cited record retrievable across 220 cases |
| Scorecard | 37 lines, 2 of them targets |
| Runs finished | raw E2B, raw E4B and raw 12B, 20 development questions each |
| Not yet done | no test has been repeated, so nobody knows how far a score moves on its own |

**On the headline measure there is nothing yet to explain.** Both raw runs scored 0 of 20 fully
right, and the lab's own 95% range on 0 of 20 is **0% to 16%** (`./start.sh benchmark compare`).
The target is 95%; a set of 20 could not demonstrate 95% even if every answer were right, which is
what the 100-case final test is for.

### Raw E2B against raw E4B, with the uncertainty on every number

The lab now decides, in one place, whether a difference is larger than the 95% range on either side
(`measures.established`), and the Measurements panel, the exported table and the written report all
state the same verdict. Of the 37 measures:

**Established (3 in behaviour, 7 in size and speed):**

| Measure | E2B | E4B | |
|---|---|---|---|
| Eligibility recall | 1.000 | 0.333 | worse |
| Refused when it should not | 0.000 | 0.667 | worse |
| Valid format | 0 of 20 | 13 of 20 | better |

Plus size on disk, peak GPU memory, computer memory, load time, writing speed, typical response and
slowest response — all single measurements with no rate uncertainty.

**Moved, but not established (7).** Eligibility precision, eligibility F1, macro F1, MCC, approved
when it should not, the decision alone, the evidence. Their ranges overlap. **None of these is
evidence of anything, in either direction.**

**Did not move (20).**

So the honest reading is narrow: the larger raw model refuses far more and finds fewer of the
eligible cases, and it is the only one of the two that produces readable JSON. Everything else
between them is noise at 20 questions. An earlier note in this file said E4B was worse on every part
of the answer. That was overstated, and this replaces it.

### Raw 12B

**All three raw models answer 0 of 20 fully right.** Range 0% to 16% for each. Nothing separates
them on the measure the experiment is actually about.

| | E2B | E4B | 12B | |
|---|---|---|---|---|
| The evidence | 0.050 | 0.000 | **0.650** | established, and large |
| The decision alone | 0.550 | 0.300 | 0.300 | not established |
| The reason | 0.100 | 0.100 | 0.150 | not established |
| Eligibility recall | 1.000 | 0.333 | 0.000 | |
| Refused when it should not | 0.000 | 0.667 | 1.000 | |
| Valid format | 0 of 20 | 13 of 20 | 0 of 20 | |
| Seconds a question | 16.9 | 13.3 | **460.2** | |
| Word pieces a second | 9.96 | 7.37 | **0.375** | |

**Why the 12B scores worst on the decision, found by reading its answers.** In **11 of 20** cases it
writes `"decision": "eligible, match"` — the decision and the reason merged into one field instead
of the two the task asks for. E2B and E4B never do this, 0 of 20 each. On those same cases its
reasoning is right: the correct member, the correct policy clause, the correct event and company,
and the correct evidence refs. **This is an instruction-following fault, not a reasoning fault**, and
it is what costs the decision and recall scores. It is also why the evidence score is the one
established gain in the whole comparison: the 12B is the only model that reliably cites the right
records.

**What it costs to run it this way.** 23.9 GB of weights against a 12.9 GB card, so the lab offloads
the remainder to RAM: 9.2 GB on the GPU, 15.9 GB of computer memory, 0.375 word pieces a second,
460 seconds for a typical question and 720 for the slowest. About **27× slower a question than E2B**.
Any stage that asks the raw 12B a hundred questions at BF16 would take most of a day.

**What this says about the next stage.** The defect is a format habit that a check around the model
is built to catch, and EXP-002 already owns such a check (*5. Symbolic verification*). Stage 3 tests
exactly that, and it is now the stage with a specific, named thing to prove rather than a general
hope. It should be run on the 12B before anything is trained, and the answer checker's repair should
be measured beside the model's own score, never folded into it.

The nine lines that produced nothing each say what would fill it, in the words of its own card in
`library/measures/`. None of them is missing; each is waiting for the stage that fills it.

Two of the nine cannot be filled by this experiment as it stands:

- **Repeat agreement** needs the shared capability *Majority vote* (`self_consistency`), which has
  not been handed to EXP-002. Its allowed list is: constrained_output, counterfactual,
  knowledge_graph, multi_hop, ontology, semantic_parsing. Only the owner adds to that list.
- **Drift from the original** is not something a scored test can give at all; it is measured on the
  Visualizer page.

---

## What would make a result from this experiment worthless

Written down so it can be checked against, not hoped for.

- A measure added or a target changed after seeing a score.
- A number from the final test used to choose anything.
- The checker's or the lookup's result folded into the model's score.
- A corrected answer counted as the model's.
- A retention number measured against anything other than stage 4.
- A score from a question set whose answers nobody has confirmed, reported without saying so.
- A claim that one model beat another on 20 questions, made before a repeat of the same test has
  shown how far a score moves with nothing changed at all.
