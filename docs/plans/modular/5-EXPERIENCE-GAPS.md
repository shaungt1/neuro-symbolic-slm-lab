# Plan 5: the experience, gap by gap

**What was asked for, what the app actually did, what changed, and what is still open.** 30 December 2026.

The owner asked for a professional, intuitive interface with information icons, dialogs that explain, basic
documentation in the app, and a design that stays as it is. This document answers that request one point at a
time. Every gap below was found by reading the code, not by guessing, and each one names the file and line it
was found in. The numbers were counted by a program over `web/src`.

**The look did not change.** No colour, font, radius or spacing was altered. The Chat page kept its layout.
Everything added uses the components and the classes that were already there.

Contents: [what was measured](#what-was-measured) · [the eight points](#the-eight-points) ·
[what is still open](#what-is-still-open) · [how drift is caught now](#how-drift-is-caught-now)

## What was measured

Counted on 30 December 2026 over the 30 page files in `web/src`, before any change:

| What | Before | After |
|---|---|---|
| Dialogs with both a title and a description | 21 of 21 | 24 of 24 |
| Buttons showing only an icon, with no name a screen reader can read | 39 of 40 named by `title` alone | 0 |
| Controls that a mouse can use and a keyboard cannot | 3 file controls, 1 chart | 0 file controls, 1 chart |
| Reads that fail in silence | 37 | 29, and none of the shared ones in `App.tsx` |
| Pages with a landmark for assistive software | 1 of 13 | 13 of 13, with a skip link |
| Places that announce a change out loud | 0 | 1, used on every page change |
| Documentation inside the app | none | Help in the header, the gate and the start screen |
| Methods a capability list can explain | 0 | 555, one click from every list |

## The eight points

### 1. Professional

**The gap.** The app was already written with care: sentence-case headings everywhere, no clickable boxes
pretending to be buttons, a real explanation component used 63 times. What made it feel unfinished was
failure: a read that failed showed the same screen as a read that was still running, and a read that failed
silently showed an empty list, so the app said "you have no data" when it meant "I could not ask".

Worst cases found: [App.tsx](../../../web/src/App.tsx) discarded five shared reads, which broke the Pipelines
page far away from it; `Experiments.tsx` turned a failed history read into "No chats yet"; a delete whose
failure was thrown away.

**Changed.** The shared reads now say what went wrong. The history, the library and the pipelines tell you
that a read failed, and offer "Try again". Loading and failure now look different everywhere they were the
same screen.

### 2. Intuitive, and easy to use

**The gap.** Nothing in the app said what the app was. There was no help, no guide, no first steps: a search
across every page for help text found nothing. A new user who arrived before the API was running was told, on
the start screen, to run `./start.sh all` in a terminal.

**Changed.** A question mark in the header opens **How this lab works**: the first steps in order, what each
of the eight pages is for and the rule that goes with it, and the rules of the lab. The same help is now one
click away from the two places a new user actually gets stuck: the "Open an experiment first" gate, and the
start screen when the API is not running.

### 3. Basic functionality documentation

**The gap.** The documentation existed, but only in the repository: `AGENTS.md`, `docs/ARCHITECTURE.md`,
`docs/SCORING.md`. Someone who only has the app in front of them could read none of it.

**Changed.** The first steps, the pages and the rules are in the app, in plain words. What is still only in
the repository is listed under [what is still open](#what-is-still-open).

### 4. Information icons and dialogs

**The gap.** This was the request that started the work, and it was the largest hole. Lists of things a user
has to choose between had no explanation per item: capabilities, optimizations, model abilities, question-set
purposes, format targets, method status, job status. The app could show you fourteen capability names and tell
you nothing about any of them.

**Changed.** Every capability and optimization in a list now carries an information icon. It opens the
description of that method: what it is, how it works, what it needs, what it produces, why it helps, an
example, what can be customized, the cost, how it reaches production, when not to use it, and the sources.
The same icon sits on every library card. From Help, the whole catalogue of **555 methods** can be searched by
word or by family, and any entry read without leaving the dialog.

**Every one of those dialogs says what it is reading from:** reference text written by AI from papers and
documentation, not reviewed by a person in that field, with invented examples, and nothing in it proven in
this lab. The owner's rule is that nothing is invented and every file says where it came from; a dialog that
quietly looked authoritative would break that rule.

### 5. Accessible

**The gap.** Measured, not assumed: 39 of 40 icon-only buttons were named only by `title`, which is not spoken
by every screen reader and never appears on a touch screen. Three file controls could not be reached by the
keyboard at all, because the input was hidden inside a label. Twelve of thirteen pages had no landmark. Nothing
announced that the page had changed, or that a job had finished. One of the two charts on the Scoring page was
mouse-only, while its twin thirteen lines below did it correctly.

**Changed.** Every icon-only button says its name. The three file controls are real buttons that click a
hidden input, which is the pattern the app already used elsewhere. Every page sits in a `<main>` landmark with
a skip link as the first thing in the tab order. Page changes are announced. The chart that was mouse-only can
now be reached with the Tab key, and its caption says so.

### 6. Simple

**The gap.** Two confirmation designs lived side by side: the lab's own dialog in seven places and the
browser's grey box in four, one of which deleted data. Four different ways to go back from a detail view.

**Changed.** Deleting a list of answers now uses the lab's own dialog, which says what goes with it and that
it cannot be undone. The three remaining browser boxes are "close without saving?" guards inside a dialog, and
they stay for now: a dialog inside a dialog is worse for a keyboard user than the browser's own question.

### 7. Good design, kept

**The gap.** None. The design is the part of this app that was already right.

**Changed.** Nothing. Every addition reuses the existing components, colours and classes. The two new pieces
of CSS use the same variables as the rest of the file, and the information icon follows the existing one in
size and behaviour.

### 8. The catalogue as an internal skill

**The gap.** The research behind the catalogue would have been lost in a document nobody could search.

**Changed.** It is now data the app and the agents read: `docs/reference/capabilities.yaml`, the command
`./start.sh catalogue find WORDS`, the API `/api/catalogue`, a generated table for agents, and the
[choose-capabilities](../../../.agents/skills/choose-capabilities/SKILL.md) skill, which says how to pick a
method for a use case and what to check before proposing one.

## What is still open

Found and not yet fixed. None of these is invented; each was read in the code.

| Open | Where | Why it matters |
|---|---|---|
| 53 named fields have no explanation | throughout, for example the three scoring fields in `Experiments.tsx` | The component supports it; each one is a single property |
| 29 reads still fail in silence | `Visualizer.tsx`, `Folders.tsx`, `Tests.tsx`, `Scoring.tsx`, `Models.tsx`, `Insight.tsx` and others | A page can look empty when it is broken |
| No per-page help | every page heading | Help is global only. It belongs in each page's title row |
| The training curve and the experts grid are mouse-only | `Insight.tsx` | Both have a table as a fallback, which is why they are not blocking |
| Raw JSON as the only view | `Experiments.tsx`, `Models.tsx` | Fine for an engineer reading a trace, wrong as the only presentation |
| Everything at one level | the experiment overview, the nine tabs of a model, the six operations in the Visualizer toolbar | The app already has a basic and advanced pattern; it needs extending |
| Two words for one thing | "Keys" means API keys and keyboard shortcuts | One of them should be renamed |
| Mixed spelling | "Colour" beside "Optimizations" | Pick one and keep it |
| An incomplete tab pattern | `Picker.tsx` | Announced as tabs, arrow keys do nothing |
| Three browser question boxes | `Files.tsx`, `Reader.tsx`, `Wizard.tsx` | They need the editors rebuilt, not a quick swap |

## How drift is caught now

A test fails if any of this comes back:

- a button that shows only an icon and has no name,
- a dialog without a title or without a description,
- a file input hidden inside a label, where a keyboard cannot reach it,
- a clickable box that cannot be focused,
- a new use of the browser's question box,
- a shared read in `App.tsx` that fails in silence,
- the help disappearing from the header, the gate or the start screen,
- a capability list losing its explanation,
- the agents' method table drifting from the catalogue data.

It is `tests/test_interface.py`, and it runs in `./start.sh check` with everything else.
