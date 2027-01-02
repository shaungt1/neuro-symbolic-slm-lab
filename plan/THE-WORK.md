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
- [~] **1.6 Every form, section and tab tested and verified.**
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
- [ ] **2.4 Reproduce the owner's experiment from scratch through the forms alone,** one to one,
      with nothing hand-written. Prove it by doing it, not by asserting it.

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
- [ ] **3.3 Run it**, and show the outcomes of what was applied to the model. **Blocked by the
      owner's own instruction**: AGENTS.md stops every run until the interface is finished and
      they have seen it. Their word, in this session, is what unblocks it.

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
- **Still open: colour contrast has not been measured** anywhere.
