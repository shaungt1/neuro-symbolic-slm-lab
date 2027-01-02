# The work the owner ordered, in three phases

Given on 1 January 2027, in the owner's own words, and not to be replaced with anything easier.
Track it here. **A gap analysis before and after every phase, and before and after every section,
view and component touched.** Not at the end — each time.

Status: `[ ]` not started · `[~]` in progress · `[x]` done and shown to the owner

---

## What the application is for, in the owner's words

> I want to set up experiments. Each experiment has stages. Those stages I can apply things to a
> model. Simple as that. I want to be able to set up my entire scientific experiment, document it,
> state it, find constraints, find trade-offs, all that shit I need to be able to do with the help
> of me or myself or AI or whatever.

> My use case explicitly needs to have everything that's in it to be made modular and reusable so
> other experiments can use it as well, and that it's easily defined.

> I should be able to walk in, have a clear vision of my experiment, be able to see everything
> clearly, have the best user experience possible with robust browser UI components, according to
> views that don't drown me out, that are ultimate user experiences and that facilitate not
> drowning me out in a bunch of bullshit that doesn't need to be there, simplifying the task of
> what I'm supposed to do, using universal forms and provisions and tools that I can use to adapt
> to any scenario I need to, or something that I can click to add whatever kind of provision I
> need and customize it wherever I need myself.

> Neuro-symbolic AI is just some capabilities. That doesn't even cover all the capabilities that
> can be applied to a large language model.

---

## Phase 1 — Map the whole interface, then fix it

> You will go through every single facet of this application, and it better work. It better have
> fucking purpose. It better facilitate something. Every click, every form filled, every single
> one of them.

- [x] **1.1 The map.** A compiled folder and database tracing every page, component, tab, section,
      form, field within a form and button click. Generated from the source by `./start.sh audit`,
      never written by hand, so it cannot go stale or become a guess.
      → `docs/audit/MAP.md` and `docs/audit/fields.json`
- [~] **1.2 The questions, asked of every field.** Does it meet the interface rules? Does it serve
      a requirement? Does it supply value? Does it do something? Does it do what we want? Has it
      got an API behind it, and is it hooked up correctly? Does it articulate what its section is
      supposed to articulate? Is it hooked to the right thing? Is it a waste of the user's time?
- [~] **1.3 Fix what the map shows.** Remove waste, redundancy and anything that does nothing.
      Wire up everything that should work.
- [x] **1.4 Kit components everywhere.** Use the component library on every level, correctly.
      Roughly 100 hand-written inputs, 9 selects and 30 tables counted on 1 January 2027.
- [ ] **1.5 Animation and iconography** present and working.
- [~] **1.6 Every form, section and tab tested and verified.** 216 page tests and 1271 tests of
      the lab, all passing. Two fields were found with no control at all and both are now wired:
      *Most you will accept losing* on the Overview, and every measure on the Library page opening
      its whole card.
- [x] **1.7 Views that do not drown the owner.** Fourteen flat tabs on one experiment is the
      opposite of a clear vision.

## Phase 2 — Everything reusable, and the experiment reproducible

> If I go to set up experiment 3 or 4, I will have the same ability to edit and manipulate any of
> these things that we were using. I should be able to pick them, select them, edit them, rename
> them, facilitate them as many times as I need to, and use all the same things. I should be able
> to identically set up in a manual process experiment 2 exactly.

- [~] **2.1 Anything made in an experiment can be picked, selected, edited, renamed and reused** in
      another experiment, by the owner's choice. Today only capabilities have that switch.
- [~] **2.2 Constraints, trade-offs, rules and measures are definable and reusable.** Today they
      are free text in one experiment and invisible to every other.
- [ ] **2.3 A universal way to add any kind of provision** and customize it, not only a capability.
- [x] **2.4 Reproduce the owner's experiment from scratch through the forms alone,** one to one,
      with nothing hand-written. **Done, and carried out rather than asserted.**
      `./start.sh byhand --rebuild KEY` builds a copy of a real experiment by walking the fourteen
      steps, writing only through the addresses the forms call, then holds the copy against the
      original field for field and removes it again. Run against the owner's own on 2 January 2027:
      **twenty of twenty the same, nothing refused** — including all 37 scorecard lines, all 7
      capabilities with their properties, files and additions, all 9 stages, and the contents of all
      50 files by checksum. Nothing measured is copied, on purpose. `tests/test_byhand.py` runs the
      same proof on an experiment built in the test, so the mechanism is checked on every run.
      Two ids a copy cannot keep, both rightly: a file's, made from its name the first time it joins
      and then frozen, and a capability's, made from what it is called. Both are chosen again on the
      screen from a drop-down and a tick box, and the rebuild chooses them the same way.

      The written guide, and the check that it is true rather than plausible:
      `./start.sh byhand` writes [docs/guides/BY-HAND.md](../docs/guides/BY-HAND.md): fourteen
      steps from an empty lab to a finished experiment, using nothing but the forms. It is
      generated, and writing it checks four things against the code — every address it names is
      served, every page it names exists, every control it tells somebody to press says those
      words on that page, and **every one of the 29 fields of an experiment and 20 fields of a
      stage** is either filled in by one of the steps or is one the lab writes itself, with a
      reason given. `tests/test_byhand.py` fails if any of that stops being true.
      `./start.sh byhand --like EXP-002` writes the same fourteen steps with that experiment's own
      answers in them — every file and its kind, every capability with its method, properties,
      connected files and additions, every scorecard line, every stage — into
      `SET-UP-AGAIN.md` in its own folder, which is gitignored, because what an experiment is
      about belongs to that experiment.

## Phase 3 — Finish the plans, then run the experiment

> Remind me about the plans you left in the documents folder so you can finish those and get my
> experiment that I want done, that I need done correctly, that I need run, finished and complete.
> So I could measure it and I could see the outcomes of what we've applied to the model.

- [~] **3.1 Remind the owner of every plan left in the documents folders,** and finish them.
      Every plan is listed below. `plan/TODO.md` went from 1 done to 24 done, 5 part done and 19
      open, each one checked in the code or the browser before it was ticked.
- [~] **3.2 Set up the owner's experiment correctly.** Its own brief says its nine stages follow
      an agent's plan and not the owner's PDF, which describes five. Not rewritten: that would
      delete their work on the strength of a summary of a document this computer cannot open.
      What was done instead is three notes in the experiment's own record, attributed and dated,
      naming the conflict, the missing third model and the four scorecard targets still to set.
- [~] **3.3 Run it**, and show the outcomes of what was applied to the model. **Started on
      2 January 2027 on the owner's instruction.** Inference only; training, pruning and quantizing
      are not started, because working rule 4 says to ask first and nobody has been asked.

      **Thirteen scored runs, all on the 20 development cases.** The six comparisons the owner named
      are five done and one running: each of the three models with nothing on, and each with all six
      capabilities on, the 12B of that pair being the one still going at full precision. Six more
      runs put one capability at a time on E4B, which is what stage 4's own goal asks for and what
      the lab refuses to attribute without.

      **What they found.** No model answers this task unaided — nought fully right, all three. All
      six capabilities together take E4B from nought of twenty to thirteen, fixing thirteen of the
      same questions and breaking none, which McNemar's test puts at p = 0.0002; they cost five
      times the prompt and no extra time at all. None of the six does it alone: the best single one
      gets three of twenty. The rule engine is the only one that reaches the reason and the
      evidence; multi-hop gives the best decision for the fewest extra words; semantic parsing makes
      every answer readable and is what makes the rest scoreable. E2B gained nothing.

      **Stages 1, 3 and 4 have results and their attempts written down with the tests linked.**
      Stage 2 has two questions left. Stages 5 to 9 cannot start until the owner answers five
      things, which are in the experiment's own record and in *What is left, and who decides it*
      below.

---

## Standing rules for this work

- **Never assume.** Research, search, read the code. If it is still not confirmed, say so and go
  and find out.
- **Do not step on the other agent's work.** The capability form is theirs. Agree who owns a file
  before editing it.
- **No letter joined to a digit** as a label, anywhere. Plain nested numbers.
- **A gap analysis before and after every phase and every component touched**, covering
  correctness, requirements, faults, usability and accessibility.

---

## What is done, and what it proved

**1.1 The map.** `./start.sh screens` reads the interface out of the source and writes
`docs/audit/MAP.md` and `docs/audit/fields.json`: 69 screens, 898 controls, 255 sections, 41 tabs.
It found 136 controls that were hand-written where the kit has one and 34 sections that said
nothing about themselves. Both are nought now, and two tests hold them there.

**1.4 Kit components.** Every hand-written control moved: 84 text fields to Input, 20 on/off
controls to Checkbox or Switch, 9 radio cards to RadioGroup, 4 sliders to a new Slider, 9
drop-downs to the kit's select. A few lines of CSS keep the look unchanged.

**1.7 Views.** Thirteen tabs in a row that scrolled off the screen became four groups with their
parts inside: Overview, Stages, What it works with, What it found.

**Notes** became a record you add to, with its own addresses, instead of one box that the next
thing you write replaces. A note can say which stage or capability it is about, and that stage
shows it.

**Two real bugs found by looking rather than by testing.** The objective, the constraints and the
trade-offs could not be saved at all: the page looked as though it worked and the server refused
the fields by name. And two notes written in the same second came back in the wrong order. Both
are fixed and both now have a test.

**2.1 and 2.2, in part.** An experiment can now be set up the way another one is:
`POST /api/experiments/from`, or *Start from another experiment* on the home page. What travels is
the design — what is measured, what it works inside, what it gives up, how answers are marked, and
the stages as shapes. Nothing measured travels. An experiment that already exists can borrow parts
of another's design from its own Overview.

## The plans left in the documents folders, on 1 January 2027

Nothing in `docs/` carries an unfinished tick box. They are proposals and analyses, not work lists.
The two that are work lists are in `plan/`.

| Where | What it is | State |
|---|---|---|
| `plan/TODO.md` | The interface work list | 24 done, 5 part done, 19 open |
| `plan/THE-WORK.md` | This file: the three phases | see above |
| `plan/UX-RULES.md` | The rules every screen is held to | in force, and partly checked by `tests/test_screens.py` |
| `plan/SCIENTIFIC-METHOD.md` | How an experiment is run | the significance test is now corrected; the rest is open |
| `plan/MEASURES-DOCUMENTATION.md` | Every measure explains itself | done |
| `plan/MANIFESTS.md` | A manifest in every model folder | open |
| `plan/GAP-EXPERIMENTS-UI.md` | The gap analysis the interface work came from | its top finding is fixed |
| `docs/requirements/` | What the application should be, and how far it is | analysis, no tick boxes |
| `docs/plans/` | Nine proposals, from the master plan to an inference engine | proposals, no tick boxes |
| `docs/plans/modular/` | Eight documents on the modular system, incl. the 555-method catalogue | reference |
| `docs/open-source/` | The owner's own folder, uncommitted | theirs |
| `docs/audit/` | The generated map of every screen and field | regenerated by `./start.sh screens` |

---

## Gap analysis, 1 January 2027

Against correctness, the requirements, faults, usability and accessibility, as the interface rules
ask. Every gap found, including the ones nobody asked about.

### Correctness

- **Fixed: the objective, the constraints and the trade-offs could not be saved.** The list of
  what a person may change was written by hand and nobody had added them. The form looked as
  though it worked. Now every field of an experiment is in one of two lists and a test fails the
  moment a new one is in neither.
- **Fixed: two notes written in the same second came back in the wrong order.**
- **Fixed: the test for whether a difference is real.** Two runs over the same questions are now
  judged by the questions one got right and the other got wrong, in each direction, rather than by
  whether two ranges overlap. This changes verdicts: a run that fixes nine answers and breaks one
  is now called an improvement, which the overlapping-ranges check denied. **Checked against every
  recorded result in this lab: nothing already reported changes.** The one experiment with both
  finished tests and a scorecard has three tests against thirty-seven lines, and no verdict among
  them flips; the other has eight finished tests and no scorecard, so nothing was being judged.
  The correction changes what future comparisons can establish, not what has been said.
  The report now also names which test decided each verdict, because the two are not equally
  strong and a reader who cannot tell which was used cannot weigh it.
- **Fixed: two wrong numbers in the measure documentation**, found by checking the arithmetic
  against the lab's own functions rather than trusting what had been typed. A measure card claimed
  a model answering one label every time scores nought on the correlation measure; it in fact has
  no value at all. Another had chance agreement 0.517 where it is 0.521.
- **Still open: more than one seed per measurement.** Every run uses seed 42. A single run at one
  seed is one sample presented as a fact.
- **Still open: the sample-size check before a run** rather than after.
- **Still open: the confidence interval on the difference**, rather than two intervals side by side.
- **Still open: loss is not a scorecard line** in any of its three senses — the model's own loss,
  what each precision step costs, and what each capability loses as the model shrinks.

### The requirements

- **Met now: every method explains itself.** All 43 measures say how they are worked out, with a
  worked example, why they are taken, what they cost and where they mislead. A measure the lab has
  no card for can be explained by the experiment that defined it.
- **Met now: private first, shared by choice, in both directions.** A design can be taken from one
  experiment into another, by the owner, part by part.
- **Met now: any field an agent can drive is described.** Every address of an experiment, its
  stages, its attempts, its scorecard and its record, field by field, with a worked example that a
  test sends.
- **Still short: fully modular.** A measure and a capability can be defined in an experiment and
  shared. A tool, an operation and a format still cannot.
- **Still short: every method is weighed.** Every measure now states its cost. None measures it.
- **Still short: a model leaves the lab.** Packaging exists; nothing tests the package by running
  it outside the lab.

### Faults

- Every control on every screen is named, is bound to what it edits, and does something. Checked
  by a generated map of all 901 of them, and held at nought faults by a test.
- The reuse dialog, the record and the stage notes each say what went wrong in words and leave the
  page usable. Verified against a server running older code, which is the worst realistic case.
- **Still open: what happens to a running pipeline when the page is refreshed** is unverified,
  because verifying it needs a run.

### Usability

- Thirteen tabs in a row that scrolled off the screen became four groups.
- Every section of every screen says what it is for; 34 said nothing this morning.
- A stage says what came of it on every step, not only on the step that owns it.
- A stage running several models says it has no single score, rather than implying one.
- **Still open: the Overview is one long scroll.** The owner asked for the objective, the stage
  map, the constraints and the trade-offs all in view, so this is their call to change.

### Accessibility

- Every control has a name a screen reader can read. The two that did not are fixed.
- The choice cards are a real radio group now, so the arrow keys work and the group has one tab
  stop instead of one per card.
- Motion is off for anybody who asks the operating system for less of it, through the whole
  application and through the stylesheet.
- **Still open: nothing has been checked with an actual screen reader**, only by role and name.
- **Colour contrast is now measured**, not guessed: every colour that words are read in passes
  WCAG AA, and the one thing that fails is the resting outline of an unfocused input. Measured
  2 January 2027 and held by `tests/test_contrast.py`; the numbers and the decision it needs are
  further down this file.

---

## Gap analysis, 2 January 2027

The owner asked on 2 January for three things: that every component is right, that their experiment
is complete and scored, and that everything in it can be set up by hand in a new experiment, with a
guide to do it by. This is what was found, what was fixed, and what is still not done.

### What was fixed, and what finding made it necessary

| What was wrong | How it was found | What was done |
|---|---|---|
| *Most you will accept losing* had no control on any screen. It is the one criterion that matters for an experiment that makes a model smaller, and this one does. | Writing the by-hand guide: every field of an experiment has to be reachable, and the check said this one was not. | A field on the Overview, beside the floor and the target, and a line in the report. |
| All 29 fields of an experiment had no description, so `PATCH /api/experiments/{key}` documented none of them. The interface rules require every property to have an API behind it that is documented where an agent can read it. | Same check. Comments beside the fields said the right things but never reached the reference. | Every field described where it is stored, which is where the API reference reads from. The same for the two fields of a stage that had none. |
| The 43 measure cards were only ever shown a handful at a time, inside an experiment. | `plan/TODO.md`, the last open item of phase 3. | Every measure, grouped, on the Library page, each opening its whole card. A measure that is described but not built says so rather than showing empty headings. |
| The experiment's objective, what it has to work inside and what it gives up were all empty — the three things the owner named first. | Reading the experiment. | Written from what the experiment itself records, marked as a draft assembled by an agent, to be replaced with their own words. |
| Its notes said four stages, two capabilities written as code, and that no model had been run. All three had stopped being true. | Reading the experiment against its own files. | Four dated entries correcting each, added to the record. The old block is kept as written, because it is the record of what the plan was. |

### What the runs found

Eleven scored runs are finished and a twelfth is running, all inference, all on the same 20
development cases. Nothing has been trained, pruned or quantized yet.

**How an answer is marked, read from `lab/grading.py` rather than inferred:** `task.fields` is
`['decision', 'reason', 'evidence']`, and an answer is right only when all three match the expected
answer. The layout check is a measure the verification capability reports. **It has never gated a
score.** This paragraph exists because the plan previously said the opposite.

**A grading fault found on 2 January 2027 changed the headline result.** `lab/tasks.py` set a test's
score as `total = ok and not error`, and `parse_json` returned `"Wrapped in a code fence"` in the same
value it uses for `"The answer is not valid JSON"`. A fence is not a reason an answer could not be
read — the parser strips it and reads the JSON inside — but the string is truthy, so **every model
that fenced its answer scored nought however right it was.** The 12B fences every answer: it got 18 of
20 completely right and was reported as 0 of 20. Every run below has been re-marked from its saved
answers with `./start.sh benchmark rescore`, and each keeps the summary it had before.

| Run | Decision | Reason | Records | Fully right | Words per question |
|---|---|---|---|---|---|
| 12B, nothing on | 6 | 3 | 13 | 0 | 471 |
| **12B, all six** | 18 | 18 | 19 | **18** | 2,362 |
| E4B, nothing on | 6 | 2 | 0 | 0 | 467 |
| E4B, semantic parsing | 10 | 2 | 0 | 0 | 636 |
| E4B, knowledge graph | 13 | 2 | 0 | 0 | 1,228 |
| E4B, multi-hop | 15 | 3 | 0 | 0 | 791 |
| E4B, symbolic rules | 12 | 12 | 4 | 3 | 1,104 |
| E4B, verification | 6 | 2 | 0 | 0 | 467 |
| E4B, counterfactual | 6 | 2 | 0 | 0 | 467 |
| **E4B, all six** | 15 | 15 | 15 | **14** | 2,358 |
| E2B, nothing on | 11 | 2 | 1 | 0 | 467 |
| E2B, all six | 10 | 10 | 1 | 1 | 2,358 |

**The six tests the owner asked for, paired on the same 20 questions, by `lab/metrics.py`:**

| Model | Unaided | With the six | Fixed | Broken | Chance of a fluke | Difference, 95% range |
|---|---|---|---|---|---|---|
| **Gemma 4 12B** | 0 of 20 | **18 of 20** | 18 | 0 | 0.0000076 | +90 points (61 to 100) |
| **E4B** | 0 of 20 | **14 of 20** | 14 | 0 | 0.00012 | +70 points (40 to 87) |
| **E2B** | 0 of 20 | 1 of 20 | 1 | 0 | 1.0 | +5 points (−11 to +20) |

Not one question that a model previously got right was broken by adding the capabilities, on any of
the three. **E2B shows no effect**: one question changed, which is indistinguishable from chance.

- **No model answers this task unaided.** Three unchanged models, nought fully-correct answers each.
- **The capabilities work, and they work best on the largest model.** 0 to 18 of 20 on the 12B, 0 to
  14 on E4B, and nothing measurable on E2B. The owner's stated hope was to get better performance out
  of the 12B with capabilities added; on the development cases that has happened.
- **The cited records were never the binding constraint they looked like.** They sit at nought or
  near it on the runs that score nothing, and at 19 of 20 on the run that scores 18, so the low
  figures travel with the failure rather than causing it. A day was spent treating them as the cause,
  on three different readings of the same summary files, before the grading fault above was found.
- **No single capability fixes the records.** The knowledge graph supplies the person's own records
  and still scores nought alone. Only all six together reach 15. Whatever makes the citation come out
  right is an interaction between them, which is the experiment's own finding and cannot be
  attributed to one method.
- **Only the symbolic rules do anything alone** — the only capability that produces fully-right
  answers by itself, 3, and the only one that lifts the reason, from 2 to 12.
- **Verification and counterfactual reasoning do not touch the question, and the word count proves
  it** — 467 words per question, identical to the plain model to the digit. One checks a finished
  answer, the other scores pairs afterwards. They are instruments, not prompt changes.
- **The marking of the records stays an exact set.** Settled on 2 January 2027 by reading the
  experiment's own instruction, which states precisely what to cite, and confirming the gold answers
  follow it. E4B with all six reaches 15 of 20 under that rule, so the bar is achievable and
  relaxing it would lower a bar one configuration has already cleared while making every recorded
  number incomparable.
- **The verification capability had never run past its first check on two of the three models.** Its
  first check is the layout; on the 12B and E2B that fails on all 20 cases, and the capability was
  set to stop there, so the request, rules, repeat and record checks never ran once. Now set to run
  them all. No score moves — it reports every fault instead of the first.
- **The lab refused to say which capability did it,** because six changed at once. That is the
  scientific method working, and it is why the one-at-a-time runs above exist.

### What it would cost to finish, measured rather than guessed

Per 100-case run, from the median time a case actually took:

| | Unchanged | With the six capabilities |
|---|---|---|
| Gemma 4 12B | 12.8 hours | not measured; its prompt grows fivefold |
| E4B | 0.4 hours | about 1.7 hours |
| E2B | 0.5 hours | 0.4 hours |

The 12B does not fit on either card — 23 GB of weights, cards of 12 GB and 8 GB — so part of it is
streamed in per forward pass at 0.375 tokens a second. Everything about that model is thirty times
slower than the small ones for that one reason.

Stages 3, 4 and 8 each need a full set of runs. Stage 5 could not start as configured, for the same
arithmetic: LoRA holds the model at full precision on the card. It was switched to QLoRA, which the
plan allows, and it ran. What it produced is below.

### Stage 5: the first adapter this lab has trained, and it did not help

Measured 2 January 2027 on the same 20 development questions as everything above. A question counts
only when the decision, the reason and the cited records are all right.

| 12B, all six capabilities | Fully right, out of 20 |
|---|---|
| No adapter (the stage 4 baseline) | **18** |
| With the new QLoRA adapter | 17 |

Both runs used bf16 and the same questions, so the adapter is the only difference between them.

**What was trained.** QLoRA on a frozen four-bit copy of Gemma 4 12B, a trainable adapter on every
attention projection, rank 16, 3 epochs, learning rate 0.0001, accumulation 4, dropout 0.05, seed 42,
on 100 training examples — 90 trained on and 10 held back. No development question and no final-test
question was used. Training loss 3.3951 to about 0.003; validation loss on the ten held-back examples
0.2368, then 0.0569, then 0.0290, third epoch kept. The adapter is 82 MB and records the base model's
exact revision. Peak use of the 12 GB card during training: 11,934 MB of 12,282 MB — it fits.

**Paired, question by question:** the adapter fixed nothing the baseline got wrong and lost one
question the baseline got right. Difference **−5 points out of 100, likely range −20 to +11**,
McNemar's exact two-sided p = 1.0. Twenty questions cannot separate a five-point loss from no change;
about 150 would. `./start.sh verdict` reports "not enough evidence, 0 of 2 targets met".

**The question it lost, case-o9804-1:** the adapted model cited the matching event and its company in
its own evidence and then answered "ineligible, experience", contradicting that citation. The
unadapted model answered "eligible, match" and was right. Everything else held: valid answer format
20 of 20 in both runs, the checker still blocks all 3 wrong answers and none of the 17 right ones.

**Two things this stage settles.** The reference ceiling for the experiment is *not* the adapted
model — it is the unadapted 12B with all six capabilities, at 18 of 20. And a validation loss of
0.0290 did not predict the test result, which is the concrete case against trusting a loss curve on
ten held-back examples: it said the adapter had learned something; the development questions say it
learned nothing that transfers.

**Open, and not guessed at:** whether 100 training examples is too few for a rule with this much
structure, or whether the six capabilities already supply the rule so nothing is left for the weights
to learn. Both are plausible, neither has evidence. Settling it means more training data with
everything else frozen, which is a new stage.
### Stage 6: the same six capabilities help one small model and harm the other

Measured 2 January 2027 on the same 20 development questions. Two adapters trained — one per small
model, identical settings to stage 5 — and four scored tests run.

| Fully right, out of 20 | No adapter | With its adapter |
|---|---|---|
| E4B, nothing else | 0 | 2 |
| E4B, all six capabilities | **14** | 13 |
| E2B, nothing else | 0 | **7** |
| E2B, all six capabilities | 1 | 0 |

**Start from each small model with its adapter and nothing else, then switch all six capabilities on:**

| | Before | After | Fixed | Broken | Chance of a fluke | Difference, 95% range |
|---|---|---|---|---|---|---|
| **E4B + adapter** | 2 of 20 | **13 of 20** | 12 | 1 | 0.0034 | **+55 points** (+23 to +77) |
| **E2B + adapter** | 7 of 20 | **0 of 20** | 0 | 7 | 0.0156 | **−35 points** (−55 to −9) |

Neither is chance. **The capabilities are not a setting that is better or worse — they are a change
whose sign depends on the model.**

**Why E2B breaks, read out of its answers rather than inferred.** The six capabilities make the
prompt five times longer: 9,340 word pieces across the 20 questions becomes 47,154. Under that prompt
E2B stops writing valid JSON — **only 9 of its 20 answers could be read at all**, against 20 of 20
with the adapter alone. The fault is specific and visible in the text: it writes `"industry":software`
where the format requires `"industry":"software"`. Not silence, not a cut-off answer, not a code
fence. A model given more instruction than it can hold while also holding a format.

**And the adapter is the only thing that has ever made E2B work.** It had never produced one
fully-correct answer: 0 of 20 unchanged, 1 of 20 with all six (indistinguishable from chance). With
21 MB of trained adapter and nothing else it answers **7 of 20** and breaks nothing it previously had
right — fixed 7, broken 0, p = 0.0156, +35 points (+9 to +55). E2B's best configuration in this
experiment is its adapter with the capabilities **off**.

**Where the three models stand**, same 20 questions, best configuration each:

| | Fully right | Best configuration |
|---|---|---|
| Gemma 4 12B | **18 of 20** | six capabilities, no adapter |
| E4B | **14 of 20** | six capabilities, no adapter (13 of 20 with its adapter too) |
| E2B | **7 of 20** | its adapter alone, no capabilities — up from 1 of 20 |

**On the adapters themselves.** E4B's validation loss rose on the third pass — 0.0521 then 0.0620 —
and "keep the best epoch" kept epoch 2. That is the first time in this experiment that held-back
examples have changed which weights were saved, and it is exactly the warning the 12B never gave in
stage 5, where the loss fell to 0.029 and predicted nothing. The same settings and the same data gave
the warning on one model and not the other.

**Cost, measured.** Training peaked at 8,613 MB for E4B and 6,173 MB for E2B, both inside the
12,282 MB card. Testing: E4B with adapter 16.0 s a question at 8,982 MB, with adapter and six 13.6 s
at 9,317 MB; E2B with adapter 10.6 s at 4,440 MB, with adapter and six 11.8 s at 4,658 MB. All four
fit the card; none touched main memory, unlike the 12B.

**The obvious next experiment, and it has not been run.** Stage 4 found the symbolic rules were the
only capability that did anything alone. Nobody has tested whether a *shorter* set — the rules alone,
or the rules plus the graph — lets E2B keep both the rule and its answer format. That is a
one-capability-at-a-time run on E2B with its adapter, about 11 seconds a question on this card, and
it would turn "the capabilities break the smallest model" into "this much capability is what the
smallest model can carry". It is a new question rather than part of stage 6, so it is written down
and not smuggled into a finished stage.

### Stage 7: the shrunk 12B keeps its score, and runs thirteen times faster

Measured 2 January 2027. The same 12B, the same six capabilities, the same 20 development questions
as the 18-of-20 baseline, at three precisions. **Nothing pruned and no new model file written**, so
precision is the only thing that differs between the three runs.

| 12B, six capabilities | Fully right | Median a question | Peak on the card | Main memory |
|---|---|---|---|---|
| Full precision (bf16) | **18 of 20** | 267.3 s | does not fit — streamed | 22,793 MB |
| 8-bit (int8) | **18 of 20** | 116.0 s | 13,682 MB — ~400 MB over | 5,272 MB |
| 4-bit (nf4) | 17 of 20 | **20.0 s** | 8,518 MB — fits whole | 1,702 MB |

Paired against full precision, question by question:

| | Fixed | Broken | Chance of a fluke | Difference, 95% range |
|---|---|---|---|---|
| **8-bit** | 0 | 0 | 1.0 | **+0 points** (−13 to +13) |
| **4-bit** | 1 | 2 | 1.0 | −5 points (−24 to +15) |

**8-bit changed not one of the twenty answers.** 4-bit's −5 points cannot be told apart from no change
at this sample size. **The owner's stated aim — that the 12B keeps its performance once shrunk — holds
on this evidence.**

**The speed is the bigger finding.** At full precision the 12B needs 22,711 MB of weights against a
12,282 MB card, so it is streamed from main memory a layer at a time: 267 seconds a question. At
4-bit it needs 7,268 MB, fits whole, and takes 20 seconds — **13.4× faster at no measurable cost in
correctness.** What that unlocks: **the 100-question final test on the 12B goes from about 7.4 hours
to about 33 minutes.** Stage 8 was in practice gated on this measurement and nobody had written that
down.

**8-bit is the odd one, and it is the card's fault rather than the method's.** It scores identically
to full precision and is still slow, because its peak of 13,682 MB sits about 400 MB above the card
and spills into shared memory. On a larger card 8-bit would be the obvious choice — same score, half
the memory. On this one the useful shrink is 4-bit. Any report must say which, because "8-bit was
slow" read without the card's size is a false statement about 8-bit.

The two questions 4-bit lost are both from one family, `case-o3616-0` and `case-o3616-1`, and it
gained `case-o7628-1`. One family moving is what 20 questions cannot resolve; written down to be
looked at again on the 100.

### Stage 7 cannot be run as its goal is written — this one is the owner's

Its goal reads *"prune or distil the **adapted** large model, recover, then quantize at 8-bit and
4-bit."* Asked what it would really do, the stage plans to prune the **original** 12B, quantize once,
and never recover. Three mismatches, and the first is a gap in the lab rather than a forgotten
setting:

1. **A stage starts from the models named on it**, and this one names `12b`. There is no field
   anywhere in a stage meaning "start from what the previous stage made", so *"the adapted large
   model"* is not expressible. Stage 5 produced an adapter rather than a whole model, so there is
   nothing to name even if that field existed.
2. **No recovery-training step** between pruning and quantizing, though the goal asks for one.
3. **One quantized model**, where the goal names two precisions.

Nothing was built around this. Two ways out: merge stage 5's adapter into a new 23 GB copy so it
becomes a nameable model — works today, costs 23 GB of disk, leaves the gap in place for every future
experiment — or give a stage a way to name a previous stage's output, which is a change to the lab
and fixes it for everyone. **The second is the real fix.**

It is also worth saying the reason for pruning the *adapted* model has weakened since the stage was
written: stage 5 measured that adapter at −5 points (likely −20 to +11) against the unadapted model.
It is not a ceiling worth protecting. The strongest thing to shrink is the unadapted 12B with six
capabilities at 18 of 20, which is exactly what the runs above used.


### Still not done

- **2.3, a universal way to add any kind of provision.** Capabilities have it. Constraints,
  trade-offs and rules are free text, and a tool, an operation and a format still cannot be defined
  inside an experiment.
- **Sheets for settings, dialogs for forms, alert-dialogs for blocking decisions.** Dialogs and
  alert-dialogs are in use; sheets are not.
- **Models made inside an experiment, with their versions and a manifest.** `plan/MANIFESTS.md`.
- **More than one seed per measurement.** Every run so far is seed 42 at temperature nought, so
  nothing separates the change from the run.
- **A sample-size check before a run.** Twenty development cases cannot separate two close models;
  the lab says so on the card but does not stop anyone.
- **Nothing checked with a real screen reader.** Colour contrast is measured as of 2 January 2027
  and held by a test; one finding from it is still the owner's to decide.

---

## Gap analysis against the requirements, 2 January 2027

Requirement by requirement, 1.1 to 5.3, each answer read out of the code rather than remembered.
The owner asked for every gap, including the ones nobody asked about.

### 1. The model

- **1.1 Any model. Met** for any model whose weights are on this computer in the usual format. Four
  are loaded and run today, from 0.6B to 12B. A model that exists only behind an API can be wrapped
  and tested and not opened, and the lab says so rather than pretending.
- **1.2 Any part. One named part has nothing.** Layers can be removed, reordered, repeated and
  silenced; channels pruned; experts trimmed and recombined; adapters trained, averaged and written
  in; tensors quantized and converted. **Attention heads have no operation at all** — no pipeline
  prunes them, nothing switches one off, and the Visualizer cannot show them. Of the six parts the
  requirement names, that is the only one missing, and it is the usual first thing an architecture
  paper touches.
- **1.3 Capabilities go into or onto the model. Five of the nine places are reached.** The
  requirement names nine: the training data, the training objective, the weights, new layers, the
  hidden states, the choice of tokens, the context, tools, and the answer checks. Read against the
  nineteen kinds and the pipelines on 2 January:

  | Where a capability can go | State |
  |---|---|
  | Training data | **Met.** A capability can be trained in from the experiment's own examples, through LoRA, QLoRA, DoRA or distillation. |
  | Training objective | **Nothing.** No method changes the loss. A logical constraint cannot take part in the learning, only be shown to the model or checked afterwards. |
  | Weights | **Met.** Pruned, quantized, merged, averaged, layers removed and rearranged. |
  | New layers | **Partly.** A mixture-of-experts model can be built from the feed-forward blocks of two to four models, and layers can be repeated. Nothing adds a new *kind* of layer. |
  | Hidden states | **Declared, not built.** The `steering` kind exists and its state is `code`, which means the lab cannot run it. |
  | Choice of tokens | **Met.** A fixed answer format is enforced during generation. |
  | Context | **Met,** and this is where most of the nineteen sit: graphs, ontologies, rules, documents, worked examples, instructions, multi-step chains. |
  | Tools | **Declared, not built.** The `tool_use` kind exists with state `code`. |
  | Answer checks | **Met.** A rule engine that decides, an answer checker, and a retry. |

  **This corrects what the same file said in the analysis above it**, where 1.3 was called met on the
  strength of each kind declaring whether it works around or inside the model. That field answers a
  different question. Counted by the nine places the requirement actually names, the lab reaches
  five, reaches one partly, and has three that are named in the interface and cannot run.

  The gap that matters most is the training objective. It is the difference between showing a model
  a rule and training it against one: a logical constraint can be added to the loss, so that the
  model is optimized against breaking the rule as well as against getting the words wrong. That is
  the line of work the research frameworks in this field exist for. Every neuro-symbolic capability
  in this lab today is either handed to the model through its prompt or applied to its answer
  afterwards. Nothing here puts a rule into the loss, and until something does, the lab cannot test
  the strongest form of the claim it was built to test.
- **1.4 It leaves the lab. Half met.** A model can be packaged with everything it needs, and a
  handover folder can be prepared for another machine. **Nothing has ever tested a package by
  running it outside the lab.** Stage 9 of the owner's experiment exists precisely for that and has
  never run, so the requirement is unproven rather than unmet.

### 2. Experiments

- **2.1 Use case first. Met.**
- **2.2 Only what was assigned. Met, and enforced by the server** — 35 tests in
  `tests/test_isolation.py` fail if shared code compares an experiment's plug-in to a name or
  imports one.
- **2.3 Private first, shared by choice. Met,** in both directions, part by part, by the owner.
- **2.4 No use case in the app. Met.** Checked again today: the by-hand guide, which is generated
  from the code and committed, contains none of the owner's subject words.

### 3. Capabilities and optimizations

- **3.1 Fully modular, versioned packages, an SDK. Not built, and not approved.** A method is a kind
  registered in code plus a configuration held by the experiment. There is no package format, no
  version on a method and no SDK. AGENTS.md says so itself; this is the largest open requirement in
  the lab.
- **3.2 Any method, any use case. Largely met.** Nineteen kinds, each with its own properties and
  files, plus methods an experiment defines for itself from a kind of work. **A tool, a pipeline and
  a file format still cannot be defined inside an experiment** — only a capability can.
- **3.3 Universal methods are separate. Met.** Retrieval, worked examples, voting and matched pairs
  are in their own families and are never called neuro-symbolic.
- **3.4 Fully documented. Met.** Every kind says what it is, how it works, what it needs, what it
  produces, what it costs, where it fails, why it helps, and shows what goes in and comes out. Every
  one of the 44 measures says how it is worked out, with a worked example in real numbers. All of
  them are in one place as of today.
- **3.5 Simple to use. Partly.** Everyday words, the technical detail one press deeper, every
  section saying what it is for. **Nothing has been put in front of anybody who did not build it.**

### 4. Proof

- **4.1 Research quality. Met for what is measured, and thin on repetition.** Every run records its
  code version, whether the working copy was dirty, the graphics card, the seed, the sampling, and
  three hashes that fix the prompt, the questions and the settings. A difference is judged by
  counting the questions two runs disagreed on. Every number carries a 95% range. **What is missing
  is repetition: every run so far is one seed at temperature nought, so nothing separates the change
  from the run.** And the lab says on a card that twenty questions show only a direction; it does
  not stop anybody running twenty and reporting it.

### 5. Engineering

- **5.1 Expert structure. Met.** Small modules with clear edges, checked by the isolation tests.
- **5.2 Fast by design. Met but for one thing.** Streaming both ways over a socket, a Stop that
  reaches the work, and a page that comes back where it was. **The event queue has no limit**, so a
  page that stops reading while work streams will grow it without bound. **Recovery of a running
  job across a refresh is still unverified**, because verifying it needs a long run.
- **5.3 Every method is weighed. Closer today, still short.** Time, memory, graphics memory, load
  time and answer length are measured per run. **Prompt size was recorded by every run and reported
  nowhere until today**, which mattered: it is the whole of what a capability that works around the
  model costs, and the owner's six capabilities make each question five times larger. It is now a
  measure, with a card, and it can go on a scorecard. **Model calls are still not counted, and there
  is no budget anywhere** — no method declares a limit and nothing refuses one for exceeding it.

---

## What was waiting on the owner, and how each was settled, 2 January 2027

The owner gave full authorization on 2 January 2027 and asked to be told what was done rather than
asked what to do. Each decision below is in the experiment's own record, with its reasoning, so it
can be read back and reversed.

1. **May it train, and with what. Authorized.** Stage 5 could not run as configured either way: its
   capabilities are set to LoRA, which holds the model at full precision on the card, and 23 GB does
   not go into 12 GB. It moves to QLoRA, which fits and which the plan allows, at the cost of a
   slightly lower ceiling because the adapter trains against a four-bit copy. Stage 6 trains E4B,
   15 GB, which by the same arithmetic does not fit either; that is arithmetic from the file size and
   is measured before stage 6 runs, not assumed.
2. **How the cited records are marked. Settled: the exact set stays.** Not by preference but by
   reading the experiment's own instruction, which states precisely what to cite, and confirming the
   gold answers follow it exactly. E4B with all six capabilities reaches 15 of 20 under that rule, so
   it is achievable rather than unreasonable, and a model citing extra records is failing a precise
   instruction. Relaxing it would have lowered a bar one configuration has already cleared and made
   every recorded number incomparable.
3. **The shape of the answer. Settled: the instruction and the schema stay as they are.** The
   instruction names the required shape exactly. A model that does not produce it has failed a stated
   requirement, and recording that is a true measurement, not an instrument fault. What was a fault is
   that the verification capability stopped at that first failure and so never ran its other four
   checks on two of the three models. It now runs them all. No score moves.
4. **The eleven conversations. Cancelled: there was nothing wrong with them.** Commit 0ba8711 claims
   their turns were "joined into one prompt with a line break". That claim is wrong, and the rebuild
   it implied — about fourteen hours of graphics card time to re-run three baselines — is not needed.
   Checked end to end: the data carries a `history` field on eleven rows of the final set;
   `lab/tasks.py:63` returns `[*history, {role: user, …}]`, so earlier turns are separate messages;
   and the real tokenizer template renders two consecutive user turns as two distinct turns rather
   than merging them. The commit's own diff contains nothing but a test. The design is coherent too:
   the history holds the earlier *request*, not an answer, which is what "a later correction replaces
   just that field" means — `case-o1315-0` asks about France and expects eligible, `case-o1315-1`
   says "Actually, make that Germany" and expects ineligible with only the market replaced.
5. **The three numbers. Set.** Target 98%, the owner's stated preference, replacing the 95% in the
   record which they called off the cuff. Floor 65%, which is what E4B already reaches with the six
   capabilities and no training, so nothing trained, shrunk or packaged may score below what the lab
   has already achieved untrained. Allowance 5% on any one measure against the unchanged model. The
   floor and the allowance were unset, which meant a stage could produce numbers that no rule could
   turn into a pass or a fail.

## What is still not done in the application

- **Requirement 3.1 — versioned packages and an SDK.** Not built and not approved. The largest open
  requirement in the lab.
- **Requirement 1.3 — the training objective, the hidden states and tools.** Three of the nine
  places a capability can go. Two of them are named in the interface with the state `code`, which
  means the lab shows them and cannot run them.
- **Requirement 1.2 — attention heads.** The one part named in the requirement with no operation.
- **Requirement 5.3 — a budget.** Prompt size, time and memory are measured now. Model calls are
  not counted, and nothing anywhere declares or enforces a limit.
- **2.3 — a universal way to add any kind of provision.** A capability can be defined inside an
  experiment. A tool, a pipeline and a file format cannot.
- **Sheets for settings and detail.** Dialogs and alert-dialogs are in use; sheets are used only by
  the page guide.
- **More than one seed per measurement,** and a sample-size check before a run rather than a note on
  a card afterwards.
- **Colour contrast is now measured, and one thing fails.** `tests/test_contrast.py` computes every
  pair from the palette in `web/src/style.css`, and its arithmetic was checked against the published
  WCAG reference values (#767676 on white is 4.54, #595959 is 7.00) before any of its numbers were
  believed. **Every colour that words are read in passes AA comfortably** — the weakest is the quiet
  grey at 6.88:1 against a needed 4.5, body text is 15.9, the mint accent 11.3, and the focus ring
  10.1 against both surfaces, so a keyboard user can always see where they are. **What fails is the
  resting outline of an unfocused input:** `--line` at #232932 is 1.23:1 and #29313c is 1.39:1, where
  WCAG 1.4.11 asks 3:1 for the visual information that identifies a control, and the fill behind it
  is about 1.1:1 so it does not identify the field either. Reaching 3:1 on this background needs a
  border near #5f6b7a — visibly lighter, on every input in the application. **This one is the owner's
  call, not an agent's:** working rule 10 says to keep the look of the app, and raising it changes how
  every field looks. The number is held by a test so it cannot change by accident.
- **A real screen reader.** Still not done, and not something arithmetic can stand in for.
