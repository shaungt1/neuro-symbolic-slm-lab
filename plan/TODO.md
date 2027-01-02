# The work list, in order

**Nothing touches a model until phase 1 is finished and the owner has seen it.**
That is the owner's instruction of 2027-01-01 and it overrides any earlier plan.

Status: `[ ]` not started · `[~]` in progress · `[x]` done and shown to the owner

---

## Phase 1 — The interface. Everything else waits.

### 1.1 Make every section explain itself
- [ ] Replace the `sr-only` tab headings with visible headings and a lead-in sentence on all
      twelve tabs ([GAP-EXPERIMENTS-UI.md](GAP-EXPERIMENTS-UI.md), top finding)
- [ ] A visible title and lead-in on every section inside every tab
- [ ] Remove invented vocabulary: "brief", "collection", "the plan", "still to find or make"
- [ ] Rename "The plan" to the experiment objective, with the full objective shown first

### 1.2 Rebuild the Overview tab
- [ ] Sub-tabs instead of one long scroll
- [ ] Experiment objective first and in full; stages are not on the overview
- [ ] Delete the fake checklist; show derived progress, never ticks the user must set
- [ ] Merge the two "what is not done" panels into one
- [ ] Move the folder path, dates and export into a settings/properties area

### 1.3 Install and use the shadcn components
- [ ] Install the missing primitives: table, select, input, label, form, card, checkbox,
      radio-group, progress, badge, tooltip, alert, alert-dialog, sonner, skeleton,
      separator, scroll-area, breadcrumb, dropdown-menu, command
- [ ] Convert hand-written tables, selects and inputs to them (drop-down lists are converted
      everywhere except Chat and the stage forms; tables and inputs are not)
- [ ] Match them to this project's existing colours and theme; introduce no new ones
- [ ] Use sheets for settings/detail, dialogs for forms, alert-dialogs for blocking decisions

### 1.4 Stages
- [ ] One model per stage, enforced
- [ ] Headline scores and a progress indicator on each stage card
- [ ] The stage's scorecard visible without drilling to step 6 of 6
- [ ] A stage shows everything created or added in it, and every step taken

### 1.5 Models
- [ ] Rename a model, with the name applying everywhere
- [ ] Show created models and their versions, scoped to the experiment
- [ ] Per-experiment model folders with a manifest inside and in the parent
      ([MANIFESTS.md](MANIFESTS.md))

### 1.6 Data and documents
- [ ] Remove the manual confirmation step for data the owner supplied
- [ ] Associate a document with a stage, a capability or a tool — not a checkbox list of models
- [ ] Remove the "About these models" checkbox list

### 1.7 Reporting
- [x] Reporting becomes its own tab, out of "Notes" (built, the owner has not seen it yet)
- [ ] A tools area that explains what the tools are for

### 1.8 State
- [ ] Verify — by testing, not by assuming — that a browser refresh keeps a running pipeline,
      the open stage, and test progress
- [ ] Fix whatever that test shows

### 1.9 Documented API and SDK
- [ ] A written reference of every route, property and type an agent or a script can use
- [ ] Class, method and namespace reference so a script in `scripts/` can be written correctly

### 1.10 Gap analysis
- [ ] After each item above, a gap analysis against correctness, requirements, faults,
      usability and accessibility. Not at the end — after each.

---

## Phase 2 — The scientific method. After the interface.

See [SCIENTIFIC-METHOD.md](SCIENTIFIC-METHOD.md) for the detail.

- [ ] The skill that hardwires the rules, and the AGENTS.md line that forces reading it
- [ ] **Swap the significance test** — McNemar's, already in `lab/metrics.py:28`, in place of
      the overlapping-ranges check. This corrects results already reported to the owner.
- [ ] One model per stage, everywhere
- [ ] The precision ladder: bf16 → int8 → 4-bit, in order, never skipping
- [ ] One capability at a time, then all together, then each removed in turn
- [ ] Register `train` (100 cases) and `calibration` (20) as question sets
- [ ] Sample-size check before a run, not after
- [ ] More than one seed per measurement, and the spread reported
- [ ] Loss measured in all three senses: model loss, loss from shrinking, loss of capability
- [ ] Per-stage scorecards with their own pass marks
- [ ] The comparison across all stages at the end

---

## Phase 3 — Documentation of every measure. After phase 2.

See [MEASURES-DOCUMENTATION.md](MEASURES-DOCUMENTATION.md).

- [ ] Extend the measure card with: how it is calculated, a worked example with small real
      numbers, why it matters, what it costs, where it misleads you
- [ ] Fill all 43 measure cards
- [ ] Wire the existing info icon to the cards so every measure explains itself everywhere
- [ ] A documentation area that holds all of them

---

## Phase 4 — The owner's use case. Last.

- [ ] Re-read `.admin-local/neurosymbolic-slm-experment-1/` including the PDF, and map
      EXP-002 to it exactly. Read for structure; never commit its content.
- [ ] Rebuild the stages to match it
- [ ] Then, and only then, run them
