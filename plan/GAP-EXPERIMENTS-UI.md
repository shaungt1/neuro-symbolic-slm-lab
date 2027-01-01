# Gap analysis: the experiment section of the interface

Every finding below was confirmed by reading the code, with the file and line. Nothing here is
assumed. Where a tab has not yet been read line by line, it says so instead of guessing.

Audited on 2027-01-01 against [UX-RULES.md](UX-RULES.md).

---

## The finding that explains most of the confusion

**Every tab has a written title and description, and both are hidden from sighted users.**

[Experiments.tsx:37-38](../web/src/Experiments.tsx#L37)

```tsx
<TabsContent key={id + "-head"} value={id} className="tabHeading">
  <h2 className="sr-only">{name}. {what}</h2></TabsContent>
```

`sr-only` means screen-reader only. The text exists — "Tests. Scored tests and comparisons",
"Measurements. Every measurement so far, run beside run", and ten more
([Experiments.tsx:25](../web/src/Experiments.tsx#L25)) — and **nobody looking at the screen
can read any of it.** This is the direct cause of "I have no idea what any of these sections
are for." Every tab opens with no heading and no explanation.

It is also not even good accessibility: a visible heading is read by a screen reader too.
Hiding it helps nobody.

**Severity: highest. Fix first. It costs one line and repairs all twelve tabs.**

---

## Overview tab

### 1. Stages appear before anything about the experiment
[Experiments.tsx:62](../web/src/Experiments.tsx#L62) — `<StageStrip>` is the first element
rendered. The user opens the overview of an experiment and the first thing on screen is a
list of stages. The objective, question and expectation are in the **third** section down.

**Required:** the experiment objective first, in full. Stages are their own tab and do not
belong at the top of the overview at all.

### 2. "X things still missing" looks like a checklist the user must tick, and is not
[Experiments.tsx:62-63](../web/src/Experiments.tsx#L62)

The items render with `CheckCircle2` / `Circle` icons — visually identical to checkboxes —
but `onClick` navigates to a tab. They are computed by the server
(`workspace.readiness`, [routes/experiments.py:113](../lab/routes/experiments.py#L113)), not
set by hand.

So the state is already automatic, and the interface lies about it. The user reasonably
believes they must remember to tick these, and is angry about a burden that does not exist.

**Required:** do not draw derived state as checkboxes. Show progress, not ticks. This panel
should not be the second thing on the overview.

### 3. Two panels do the same job
- "things still missing" — a list of derived readiness items ([Experiments.tsx:63](../web/src/Experiments.tsx#L63))
- "Still to find or make" — a separate free-text list of wanted items ([Experiments.tsx:73-75](../web/src/Experiments.tsx#L73))

Two panels, both about "what is not done", in different formats, in the same tab, with no
relationship between them. Redundant by the rules.

### 4. "The plan" is the wrong name for the wrong thing
[Experiments.tsx:64](../web/src/Experiments.tsx#L64). It holds the name, goal, status,
target score, description, question and expectation — i.e. the **experiment objective**. The
experiment is the container; this card is its statement of intent. Calling it "the plan"
invents a second noun for something that already has a name.

**Required:** rename to the experiment objective, show it first, in full, and make every
field editable there.

### 5. "Still to find or make" means nothing
[Experiments.tsx:73](../web/src/Experiments.tsx#L73). No lead-in. The tip text talks about a
"brief you hand to whoever prepares the data" — introducing a term the user has never agreed
to. These are uncompleted objectives; say that.

### 6. "Get the data prepared" / "Data brief" / "Download the brief"
[Experiments.tsx:84-85](../web/src/Experiments.tsx#L84). "Brief" is invented vocabulary and
is never defined. The tip ("A complete description of what this experiment needs") does not
explain what the thing is, what it is for, or why you would download it rather than
downloading the experiment. No lead-in sentence on the section at all.

### 7. The folder path belongs in settings, not the overview
[Experiments.tsx:86](../web/src/Experiments.tsx#L86). "Folder on this computer" with the path,
the created/changed dates and the export button. These are properties of the experiment, not
an overview of it.

### 8. No sub-tabs
The overview is one long scroll of six unrelated sections. The rules require partitioning.

---

## Models tab

### 9. No way to rename a model
[Experiments.tsx:111-131](../web/src/Experiments.tsx#L111). Models it starts from and Models
it made are both read-only lists. There is no rename anywhere, and the owner requires that a
model made in a stage can be named, with the name applying everywhere.

### 10. "Models it made" is correct but currently empty, and says so unhelpfully
[Experiments.tsx:124](../web/src/Experiments.tsx#L124) — `models.filter(m => m.experiment === e.id)`.
The panel does exist and does scope to the experiment. It is empty because **no model has ever
been created** — every stage has `makes: []`. The empty state ("None yet") plus a button
called "Open the stages" reads as though the feature is missing.

### 11. No per-experiment model folder and no manifest
The owner requires: a model created in a stage is written into a folder identified by the
experiment, with a manifest in that folder and in the parent, listing what exists, where it
came from and which experiment owns it. **Not built.** `models/` currently holds only the
four downloaded originals with no manifest at either level.

### 12. No versions shown
No version history for a model, and no way to see what a stage changed.

---

## Documents tab

### 13. A checkbox list of models inside a document's detail
[Files.tsx:166](../web/src/Files.tsx#L166) — "About these models", one checkbox per model.
The document is already inside the experiment; the experiment already knows its models. The
tip says it makes the document appear on the model's page, which is not what the label says,
and the value of that is never explained.

**Required:** a document should be associable with the things that matter — a **stage**, a
**capability**, a **tool** — not with a checkbox list of models.

### 14. "Collection" is invented vocabulary
Appears in the documents area with no definition, after the overview has already called
something else "the plan". Two undefined nouns for two different things.

---

## Data tab

### 15. The user is asked to confirm answers they supplied
Question sets carry "answers not confirmed" and the interface asks the owner to confirm them,
with a yellow warning bar. Every test run so far is therefore stamped *draft*.

The owner's standing rule is that data they supply is confirmed by their supplying it. A
manual confirmation step for the owner's own data is an invented burden.

**Required:** remove the manual step for owner-supplied data. Keep a confirmed/unconfirmed
distinction only where the data came from somewhere else (an assistant draft, an import).

---

## Notes tab

### 16. The write-up is buried in "Notes"
[Experiments.tsx:230-262](../web/src/Experiments.tsx#L230). The report builder — the thing
that produces the research output of the entire experiment — is the third section inside a tab
called "Notes", below a conclusion box and a notes box.

**Required:** reporting is its own tab. The owner asked for a reporting area and there is
none.

### 17. "Notes" has no lead-in
No title explaining whose notes they are or what they are for. Two text boxes and an Edit
button.

---

## Capabilities tab

### 18. No lead-in, and the first thing is a bare sentence
[Experiments.tsx:145](../web/src/Experiments.tsx#L145) — the tab opens with one line of text
in a row with two buttons. No heading (it is `sr-only`), no explanation of what a capability
is before the user is asked to add one.

### 19. Shared methods hidden behind a `<details>` summary
[Experiments.tsx:176](../web/src/Experiments.tsx#L176). An important scope control — which of
the lab's shared methods this experiment may use — is collapsed behind a disclosure triangle
with a count, under two other panels.

---

## Not yet audited line by line

These need the same treatment and have not yet been read in full. No findings are claimed for
them yet:

- **Stages** — read, and the known findings are in [TODO.md](TODO.md): one model per stage,
  no scores on the stage list, the scorecard buried on step 6 of 6, no progress indicator.
- **Tools** — the owner asks what the tools tab is for, whether app tools belong beside data
  tools, and notes there is no reporting tool.
- **Code (Scripts)** — no lead-in; no SDK, class list, method or namespace documentation, so
  a script cannot be written to fit the lab.
- **Tests** — sub-sections (Running, Results, Compare) with no explanation of any of them.
- **Measurements** — the owner does not know what it is for; needs a lead-in and a purpose
  statement.
- **History** — unclear what it collects and whether it is scoped per stage.

---

## Structural gaps across the whole section

| Gap | Status |
|---|---|
| Visible headings and lead-ins on every tab | **Missing everywhere** (`sr-only`) |
| Sub-tabs to partition long pages | Missing |
| Progress indicators instead of manual ticks | Missing |
| Reporting as its own area | Missing |
| Rename a model, anywhere | Missing |
| Per-experiment model folders with manifests | Missing |
| Manifests in every top-level folder | Missing |
| State that survives a browser refresh | Unverified — must be tested, not assumed |
| Documented API + SDK for every property | Partly: routes exist, no written reference |
| shadcn components for tables, selects, inputs, cards, progress, badges, sheets, toasts | Missing — 12 of ~50 installed, `badge` used nowhere |
