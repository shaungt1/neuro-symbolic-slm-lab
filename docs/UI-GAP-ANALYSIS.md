# UI gap analysis

**Written for:** the owner, and any agent working on this repository.
**Date:** 31 December 2026. **Method:** every finding below was read from the source or
reproduced in a browser against the running app. Nothing here is inferred.

The app has **10 pages**. This document walks every one, says what it is for, what is wrong
with it, and what it needs before anyone outside this machine should see it.

---

## The one-sentence verdict

**The app was built feature-first instead of task-first.** Every screen answers "what can the
code do here" rather than "what is the person trying to do". That is why controls carry names
from inside the code — *Brief*, *Jobs*, *Build and design*, *What to switch on* — and why
there is no path through the app that matches how an experiment is actually run.

---

## Cross-cutting defects

These are not page problems. They are the same problem repeated on every page.

### 1. There is no experiment spine
An experiment is a flat bag: models, files, capabilities, test runs. There are no **stages**,
so there is no ordering, no per-stage objective, no "compared against", and nowhere to record
**what was tried and failed**. Every other complaint hangs off this one.

### 2. Information is attached to categories, not to things
A tooltip explains what a *data table* is in general. It never explains **this** table — where
it came from, what its columns mean, how many rows, what it is used by. Every item in the app
needs its own information panel, built from the item itself.

### 3. Controls are named for the mechanism, not the outcome
Verified offenders: `Benchmarks`, `Library`, `Methods`, `Jobs`, `Build and design`, `Brief`,
`Check the data`, `Count tokens`, `Not checked`, `Take questions from a public test set`,
`About these models`, `What to switch on`, `Model that does not run here`, `Prune channels`.

### 4. Dead ends — the app asks for something and gives no way to supply it
The clearest case is **"Not checked"**. The lab demands a human review, never says what to
review, shows nothing to review, and offers no button to record that it was done. It then
**disables the Start button on the Tests page** because of it. A user cannot get out of this
state through the interface.

### 5. Silent omission instead of an error
`Experiments.tsx` renders a capability with `k && <section>`. When a capability's kind is not
in `offers`, it renders **nothing at all** — the count says 7, the page shows fewer, and no
message explains it.

### 6. Experiment isolation is enforced on the server but leaked in the UI
The Tests page defaults to **Show every experiment**, so one experiment's results appear under
another's. The server is correct; the default is wrong.

### 7. Bug: duplicate React keys built from question text
Reproduced live in the browser:
`Encountered two children with the same key … "Is Omar Quinn a candidate for an ongoing men…"`
Two questions sharing an opening phrase collide. React then **duplicates or silently drops**
list items. This is why unfamiliar questions appear in the chat list.

### 8. Upload accepts anything and categorises last
A bare drop zone takes any file, then the categorisation controls sit at the bottom of a long
page. It must be: drop → **modal** → kind, category, purpose, split → the lab reads the fields
and builds the information panel.

### 9. No accessibility pass
No audit against WCAG 2.2 has been done. Checkbox groups without fieldset/legend, icon buttons
whose only label is a `title`, and colour-only state are present throughout.

---

## Page 1 — Start

**What it is:** four action cards and the experiment list.

| Gap | Detail |
|---|---|
| Stale-server failure is unreadable | When the server is behind the page, every card's title becomes a raw pydantic error. There is no version handshake between page and server. |
| No empty state worth the name | "Only a name is needed to begin" undersells and misleads — a name alone produces an experiment that can do nothing. |

**Needs:** a build handshake with a plain "your server is out of date, restart it" banner.

---

## Page 2 — Experiment

Tabs: Overview · Models · Data · Documents · Capabilities · Tests · Chats · Notes

### Overview
- "One thing still missing — have a person check the answers" with **no way to do it** (finding 4).
- `Draft with an assistant`, `Download the brief`, `Copy the data brief` — three controls, no
  explanation of what a brief is. **A brief is a document the lab generates describing the data
  it wants, to hand to whoever prepares it.** Nothing in the UI says so.
- Stages are displayed and are **not clickable**. No stage object exists underneath.

### Models
- Precision choice (`bf16`/`nf4`/`int8`) is offered with no guidance on consequence.
- "Model that does not run here" is shown with no explanation of why or what to do.

### Data
- **Graph building lives here.** It is a tool, not data, and belongs in its own section.
- **"Take questions from a public test set"** sits among the owner's private data. Wrong place,
  unexplained, and it invites contaminating an experiment's data with a public benchmark.
- **"Write a file"** — an authoring tool inside a data list.
- `Check the data` and `Count tokens` are **bulk** buttons at the bottom. Checking is a
  per-dataset act and belongs in each row's menu.
- `What is in the data` renders every dataset as one wall of progress bars. It should be per
  dataset, inside that dataset's own view.
- Every dataset shows `Not checked` with no instructions and no sign-off (finding 4).
- No per-dataset: description, provenance, field list, row count, rename, category, or schema.
- The field table shown on the eye icon describes the **kind** (`questions`), not the file.

### Documents
- `About these models` with checkboxes appears on an uploaded document with no explanation of
  what associating a document with a model means or does.
- No CRUD beyond download/remove. No description, no version, no "what is this for".

### Capabilities
- Renders correctly on a current server; the reported black screen does **not** reproduce.
- Capability file pickers exist but are **unset** — capabilities are added and wired to nothing,
  with no warning that they will do nothing when run.
- Silent omission (finding 5).

### Tests
- Defaults to **Show every experiment** (finding 6).
- See Page 7 — it is the same component as the Benchmarks page.

### Chats
- Not scoped or organised. See "What the chat must become" below.

---

## Page 3 — Models

| Gap | Detail |
|---|---|
| No stated purpose | The page never says what it is for or how it relates to an experiment. |
| `Jobs` | A column of running work named after the internal queue. |
| No provenance | Nothing shows which model was made from which, by what operation, with what settings. |

---

## Page 4 — Visualizer

**The data needed is already in the API and unused.** `/api/models/{id}/layers` returns, for
e2b: `hidden_size: 1536`, `intermediate_size: 6144`, `num_attention_heads: 8`,
`num_hidden_layers: 35`, and for every tensor its `shape`, `dtype`, `bytes`, `parameters` and
`part`. The UI renders flat boxes and uses almost none of it.

| Gap | Detail |
|---|---|
| **No model tree** | No hierarchy of model → block → attention/MLP → head/channel → neuron. Only a flat grid of tensor boxes. |
| **No neurons** | `hidden_size` and `intermediate_size` are the neuron counts. Never surfaced. |
| **No views** | One view only. No size view, no importance view, no diff-against-original view. |
| **Nothing says what matters** | "Prune channels" asks the user to pick channels with no importance score, no link to the calibration cases, and no consequence preview. This is the single most dangerous control in the app. |
| `Build and design` | Names an internal mode. Builds and designs *what* is never stated. |
| Non-responsive checkboxes | Reported by the owner; needs reproduction with a console trace. |
| No metrics on the model | Size, parameter count, what was removed, and the last benchmark result are not shown beside the model being edited. |

**Needs:** a real tree with expand/collapse to neuron level; a size view and an importance view
driven by the experiment's calibration cases; a before/after diff against the original; and
pruning that proposes a selection with a reason and a predicted cost.

---

## Page 5 — Knowledge graph

| Gap | Detail |
|---|---|
| No authoring | Viewing only. Building a graph happens on the Data tab instead. |
| Not tied to cases | The owner's data has a **graph snapshot per case** (220 files). The page has no concept of a per-case graph. |

---

## Page 6 — Pipelines

**This is the page that should carry "make a selection in the UI, send it through a pipeline".**

| Gap | Detail |
|---|---|
| No link from a selection | A layer selection in the Visualizer cannot be sent to a pipeline. The two pages do not connect. |
| No link to a stage | A pipeline run is not attached to any stage or objective. |
| No plain-language catalogue | 27 pipelines with no grouping into *train / shrink / convert / merge* and no statement of what each produces. |
| No cost or time estimate | Nothing says how long a run takes or how much memory it needs before it starts. |

---

## Page 7 — Benchmarks

**Verified: the Benchmarks page and the experiment's Tests tab are the same React component**
(`App.tsx:152` renders `<Tests build />`). One screen, two names, two locations in the
navigation, no statement anywhere that they are the same thing.

| Gap | Detail |
|---|---|
| **One question set only** | `Question set` is a single `<select>`. Several sets cannot be run together. |
| **"What to switch on"** | A vague heading over the genuinely good `PLANS` control (plain / each alone / ladder / all / all-except-one), whose help text is never visible until hovered. |
| **Capabilities buried** | Hidden behind a collapsed `<details>` labelled "Capabilities to include (N)". |
| **Start is disabled** | All three of the owner's sets are `reviewed: false`, so the run is blocked behind the unresolvable "Not checked" state (finding 4). |
| No test management | No rename, no delete, no re-run with changes, no duplicate-and-edit. |
| Results are not explained | "Every measure (30)" dumps 30 metrics with no grouping and no definition of each. |

---

## Page 8 — Library

**What it is:** 22 cards describing operations, measures and targets. **Its own audit reports
of every single card: "Was never tested here."**

| Gap | Detail |
|---|---|
| Purpose never stated | The page does not say what a card is, when to use one, or how it differs from a Method. |
| Not reachable from work | No path from a card to applying it in an experiment. |
| Evidence is empty | Every card is untested, which is not shown prominently. |

---

## Page 9 — Methods

**What it is:** a browser over the 555-method reference catalogue.

| Gap | Detail |
|---|---|
| Confused with Library | Two pages of "things you can add", never distinguished. |
| **No category-first browse** | Filters by family/place/template/maturity exist. Walking down from a top-level category into the methods inside it does not. |
| Reference, not capability | Nothing marks clearly that these are descriptions of what exists in the world, not things this lab can run. |

---

## Page 10 — Chat

### What the chat must become

Organised into four bands, all scoped to the open experiment:

1. **Planning** — the experiment's purpose, objective, stages. Drafting and revising them.
2. **The experiment and its steps** — what has been done, what each stage produced, what failed.
3. **The model under test** — talk to any model the experiment has made or holds; promote a
   conversation into a bulk test; help build the question set for it.
4. **Tools and changes** — choose what to do to a model (fine-tune, LoRA, DoRA, prune, quantize,
   merge), make the selection here, and hand it to a pipeline to execute.

| Gap today | Detail |
|---|---|
| Not the first tab | It is seventh. |
| Not scoped | Shows material the user does not recognise as theirs (worsened by finding 7). |
| No bands | One undifferentiated stream. |
| No handoff | A conversation cannot become a test, a question set, or a pipeline run. |

---

## What "ready for enterprise" requires

1. **The experiment spine** — stages with full CRUD, each with objective, subject, change,
   comparison, result and failure notes.
2. **An information layer** — every control renamed for its outcome; every item carrying its own
   explanation with an example; one information pattern used everywhere.
3. **Separated concerns** — data, data tools, graph tools and public question sets in distinct
   places.
4. **No dead ends** — anything the app asks for must be doable in the app, "Not checked" first.
5. **Honest state** — nothing silently omitted; a version handshake; errors that name the fix.
6. **A real visualizer** — tree to neuron level, several views, importance-driven pruning.
7. **Connected flow** — selection → pipeline → new model → test → stage result, as one path.
8. **An accessibility pass** against WCAG 2.2.
