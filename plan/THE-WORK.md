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

- [ ] **3.1 Remind the owner of every plan left in the documents folders,** and finish them.
- [ ] **3.2 Set up the owner's experiment correctly,** with its objective, constraints, trade-offs
      and rules written into every stage.
- [ ] **3.3 Run it**, and show the outcomes of what was applied to the model.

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
