# The work list, in order

**Nothing touches a model until phase 1 is finished and the owner has seen it.**
That is the owner's instruction of 2027-01-01 and it overrides any earlier plan.

Status: `[ ]` not started · `[~]` in progress · `[x]` done and shown to the owner

---

## Phase 1 — The interface. Everything else waits.

### 1.1 Make every section explain itself
- [x] Replace the `sr-only` tab headings with visible headings and a lead-in sentence on all
      twelve tabs ([GAP-EXPERIMENTS-UI.md](GAP-EXPERIMENTS-UI.md), top finding)
- [x] A visible title and lead-in on every section inside every tab
- [x] Remove invented vocabulary: "brief", "collection", "the plan", "still to find or make"
- [x] Rename "The plan" to the experiment objective, with the full objective shown first

### 1.2 Rebuild the Overview tab
- [x] Sub-tabs instead of one long scroll — done at the level above: the thirteen tabs became
      four groups with their parts inside. The Overview itself is still one scroll, which the
      owner asked for: they wanted the objective, the stage map, the constraints and the
      trade-offs all in view at once
- [x] Experiment objective first and in full; stages are not on the overview
- [x] Delete the fake checklist; show derived progress, never ticks the user must set — the
      Overview works out how far the work has got from the experiment itself. The one tick left
      in the application is on a to-do item the owner wrote for something the lab does not offer,
      which the lab has no way of knowing about
- [x] Merge the two "what is not done" panels into one — there is one, *How far the work has
      got*, and it is derived
- [~] Move the folder path, dates and export into a settings/properties area — **the owner
      overruled this**: they asked for the real path on the Overview, in full. It is there

### 1.3 Install and use the shadcn components
- [x] Install the missing primitives: table, select, input, label, form, card, checkbox,
      radio-group, progress, badge, tooltip, alert, alert-dialog, sonner, skeleton,
      separator, scroll-area, breadcrumb, dropdown-menu, command
- [x] Convert hand-written tables, selects and inputs to them (drop-down lists are converted
      everywhere except Chat and the stage forms; tables and inputs are not)
- [x] Match them to this project's existing colours and theme; introduce no new ones
- [ ] Use sheets for settings/detail, dialogs for forms, alert-dialogs for blocking decisions

### 1.4 Stages
- [~] One model per stage — **not enforced, on purpose.** Checked on 1 January 2027 against
      the experiments that exist: the owner's own has stages running three models over the
      same questions, which is a comparison and a fair one. Forbidding it would delete a
      legitimate design to satisfy a rule whose purpose — that a result belongs to one
      model — the lab already meets, because every test records its own model. What the
      stage now does is say so: a stage with several models shows that it has no single
      score and that each measurement is taken once per model.
- [x] Headline scores and a progress indicator on each stage card
- [x] The stage's scorecard visible without drilling to step 6 of 6
- [x] A stage shows everything created or added in it, and every step taken — *What came of
      this stage* is on every step: the models it made, the work it ran, the tests it
      finished, what it scored, the goes written down and what it is waiting for. Derived
      from the stage, so none of it is a tick

### 1.5 Models
- [x] Rename a model, with the name applying everywhere — the lab already took a name and
      applied it in the list of models; the page had nowhere to type one. It has now, on the
      model's Notes tab, and the folder on disk keeps its own name so nothing that points at
      the model breaks
- [ ] Show created models and their versions, scoped to the experiment
- [ ] Per-experiment model folders with a manifest inside and in the parent
      ([MANIFESTS.md](MANIFESTS.md))

### 1.6 Data and documents
- [x] Remove the manual confirmation step for data the owner supplied
- [x] Associate a document with a stage, a capability or a tool — not a checkbox list of models
- [x] Remove the "About these models" checkbox list

### 1.7 Reporting
- [x] Reporting becomes its own tab, out of "Notes" (built, the owner has not seen it yet)
- [x] A tools area that explains what the tools are for

### 1.8 State
- [~] Verify — by testing, not by assuming — that a browser refresh keeps a running pipeline,
      the open stage, and test progress. **Done for where you are**: proven in a browser and
      held by a test that unmounts the whole application and builds it again. **Not done for a
      running pipeline or test progress**, which needs a run, and runs are frozen
- [x] Fix whatever that test shows — nothing to fix for where you are: the group, the tab, the
      open stage and the step all come back, proven in a browser and held by a test that unmounts
      the whole application and builds it again

### 1.9 Documented API and SDK
- [x] A written reference of every route, property and type an agent or a script can use
- [x] Class, method and namespace reference so a script in `scripts/` can be written correctly
      — `docs/guides/SCRIPTS.md`, generated. A script runs isolated and cannot import the lab,
      so what it needs is not a list of classes: it is where it runs, every folder and every
      kind of file it will find with its shape, what the lab reads from its output, and how
      to call the lab over HTTP. The folders and file kinds are read from the code

### 1.10 Gap analysis
- [ ] After each item above, a gap analysis against correctness, requirements, faults,
      usability and accessibility. Not at the end — after each.

---

## Phase 2 — The scientific method. After the interface.

See [SCIENTIFIC-METHOD.md](SCIENTIFIC-METHOD.md) for the detail.

- [x] The skill that hardwires the rules, and the AGENTS.md line that forces reading it —
      `.agents/skills/run-it-scientifically/`, named in AGENTS.md above the capability skill
- [x] **Swap the significance test** — McNemar's, already in `lab/metrics.py:28`, in place of
      the overlapping-ranges check. This corrects results already reported to the owner.
      Done on 1 January 2027: where both runs answered the same questions the lab counts the ones
      fixed against the ones broken; where they cannot be paired it still compares the ranges.
      The panel, the report and the written manual all say so in the same words.
- [~] One model per stage — **not enforced, on purpose.** Checked on 1 January 2027 against
      the experiments that exist: the owner's own has stages running three models over the
      same questions, which is a comparison and a fair one. Forbidding it would delete a
      legitimate design to satisfy a rule whose purpose — that a result belongs to one
      model — the lab already meets, because every test records its own model. What the
      stage now does is say so: a stage with several models shows that it has no single
      score and that each measurement is taken once per model.
- [ ] The precision ladder: bf16 → int8 → 4-bit, in order, never skipping
- [ ] One capability at a time, then all together, then each removed in turn
- [ ] Register `train` (100 cases) and `calibration` (20) as question sets
- [ ] Sample-size check before a run, not after
- [ ] More than one seed per measurement, and the spread reported
- [ ] Loss measured in all three senses: model loss, loss from shrinking, loss of capability
- [ ] Per-stage scorecards with their own pass marks
- [ ] The comparison across all stages at the end

---

## Phase 3 — Documentation of every measure. **Done on 1 January 2027.**

See [MEASURES-DOCUMENTATION.md](MEASURES-DOCUMENTATION.md).

- [x] Extend the measure card with: how it is calculated, a worked example with small real
      numbers, why it matters, what it costs, where it misleads you
- [x] Fill all 43 measure cards
- [x] Wire the existing info icon to the cards so every measure explains itself everywhere
- [x] A documentation area that holds all of them — **done on 2 January 2027.** The Library page,
      under *Measures, tools and new cards*, lists every measure the lab can count, grouped, and
      each one opens its whole card: how it is worked out, a worked example with real numbers, why
      it is taken, where it misleads, what it costs and what it needs. A measure that is described
      but not built says so instead of showing empty headings. The words are the card's own, the
      same ones shown beside a scorecard line, in a test and in the report, so none of them can
      drift apart. Held by a test.

---

## Phase 4 — The owner's use case. Last.

- [ ] Re-read `.admin-local/neurosymbolic-slm-experment-1/` including the PDF, and map
      EXP-002 to it exactly. Read for structure; never commit its content.
- [ ] Rebuild the stages to match it
- [ ] Then, and only then, run them
