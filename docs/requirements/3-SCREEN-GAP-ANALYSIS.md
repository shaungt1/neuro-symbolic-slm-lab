# Gap analysis of the screens

**31 December 2026. Draft for the owner's approval.** It compares every page with what the owner asked for after using the app. Findings come from opening each page in a browser and from reading its code. Except for the repairs in section 1, nothing here is built.

Contents: [repaired](#1-repaired-today) · [main causes](#2-the-main-causes) · [every page](#3-every-page) · [stages](#4-stages) · [scorecard](#5-the-scorecard) · [layout](#6-the-proposed-layout) · [order](#7-the-order-of-work)

## 1. Repaired today

| Fault | Cause | Now |
|---|---|---|
| The Capabilities tab was blank | A capability had a choice without options. The page failed, and the whole app went with it | The tab opens. A page with a fault now shows a message, and the rest keeps working |
| The info icons on Methods did nothing | They were pictures with a hover text, not buttons | They open when clicked |
| The info icons on Benchmarks explained nothing | Beside "Plain model" and the other choices they opened the list of 555 methods | Each one explains its own choice, with an example |
| Experiments opened slowly | The same file was read dozens of times for each page | 1.6 seconds became 0.2 for the experiment that was measured |

## 2. The main causes

Most complaints come from these six points.

1. **A stage is only a note.** It has no model, data, changes or results, so there is nothing to open.
2. **The menu follows the lab's parts, not the work.** Changing a model, testing it and reading about methods are mixed.
3. **The model is chosen again on every page,** and on the Pipelines page twice.
4. **Several pages show more than the experiment owns.** This breaks requirement 2.2.
5. **The app uses its own words without explaining them:** trial, card, design, protect, plain model.
6. **There is no history.** Jobs, tests, chats and changes are stored, but no page shows them together.

## 3. Every page

**Works** = usable as asked. **Partly** = works, with the gap named. **Missing** = not there.

### Experiment: Overview

| Asked for | Today | What it should become |
|---|---|---|
| Checklist, plan, assistant | Works | Keep |
| Stage cards open something | Missing | Each card opens its stage page |
| Target | Partly: one number for the whole experiment | A target for each measure, for example 98%, that can be changed at any time |
| "Where it lives" | Partly: a folder path without explanation | "Folder on this computer", with an Open button |
| Profile filled from documents | Missing | An assistant reads the documents and proposes each field with its source. The owner accepts or changes it. The same as a form, and as a skill for an agent outside the app |
| Full history | Missing | One timeline: files, jobs, new models, tests, chats, changed settings |
| Report section | Partly: a report exists for each test only | One report for the experiment, by stage |

### Experiment: Models

| Asked for | Today | What it should become |
|---|---|---|
| Models used and models made | Partly: in one list | A family tree: original, what was done, result, score |
| Select quickly | Partly: selecting also loads the details | Select at once, load details afterwards |
| "Optimizations to try" | In the way | Move it to the page where models are changed |
| Snapshots | Partly: originals are never changed and copies record their parent | Show the parent, its fingerprint and the exact settings. Add "Back to this version" |

### Experiment: Data

| Asked for | Today | What it should become |
|---|---|---|
| Files handed over count as checked | Missing: every file says "Not checked" | Ask once when adding: "These answers are correct". Then the label is "Provided by the owner". A check by a second person stays possible, and is never demanded |
| Clear names and purpose | Partly | What it is, why it is here, and which stage and capability use it |
| Readable instead of raw JSON | Partly: tables and lists can be read, nested records are raw | A case as a page: question, facts, right answer |
| Sources | Partly: one line of text | A source with its link or file, date, and what came from it |
| Build a graph from two tables | In the way | Its own tool, under Knowledge graph |
| Why only three question sets | Not explained | The app offers sets marked test, development or demo. Training and calibration sets are kept out of tests on purpose. Say so there |

### Experiment: Capabilities

| Asked for | Today | What it should become |
|---|---|---|
| It opens | Works, since today | |
| What it is applied to | Missing | State it plainly: trained into the model, a change to its layers, or help around it |
| A trial before use | Missing | "Try it on one case" shows exactly what the model receives and what comes back. This would have shown a capability that adds the same facts to every question |
| Limits as notices | Partly: some reasons appear in tooltips | Show the notice where the choice is made: closed models cannot be opened, this does not fit the card, a compressed file cannot be changed, an adapter fits only its own base model |

### Chat

| Asked for | Today | What it should become |
|---|---|---|
| Survives a refresh | Missing: a refresh stops the answer and empties the page. Finished answers stay under Chats | The answer runs on the server. The page connects again and continues |
| Suggestions only from this experiment | Works: they are the first three questions of its own set | Say where they come from, and leave out near duplicates |
| A suggestion can be answered | Missing: only the question is filled in, not the facts that belong to it | Fill in the complete case |
| Only this experiment's models | Missing: the menu lists every experiment | Its own and shared models only |

### Visualizer

| Asked for | Today | What it should become |
|---|---|---|
| What is a box | Not explained | One box is **one layer**. It holds an attention part, which decides which earlier words matter, and a feed-forward part, whose channels are the closest thing to neurons |
| The five colour modes | Partly: a legend without a purpose | See the table below |
| See what a pipeline changed | Missing | Original and changed model side by side, colored by the size of the change. For an adapter, the change in each layer can be computed |
| A layered view | Missing | From model to layer to part to channel, with the important ones raised |
| "Designs" | Not explained | A **plan** for a new model: which layers, in which order. Nothing changes until it is built |
| "Jobs" | Not explained | Work that this page started. Rename it "Running work" |
| Only this experiment's models | Missing, the same menu as in Chat | Its own and shared models only |

| Mode | Shows | Use it to | Needs |
|---|---|---|---|
| Type | Which layers see the whole conversation and which see only recent words | Understand the build | Nothing |
| Importance | How much the answers change without this layer | Decide what to remove, and what to protect | A measurement with your prompts |
| Size | How much memory each layer takes | See where cutting saves most | Nothing |
| Trace | How much each layer changes one text | See where the work is done for one question | One trace |
| Bits | How precisely each layer is stored | Check a compressed copy | Nothing |

### Knowledge graph

| Asked for | Today | What it should become |
|---|---|---|
| Large and deep view | Partly | Full screen, search, filter by kind of link, step outward from one thing |
| Capabilities and data sets beside it | Missing | Two tabs with one-line descriptions: who uses this graph, and what it was made from |
| Prove it helps | Missing | For one question: which facts this graph adds |

### Pipelines

| Asked for | Today | What it should become |
|---|---|---|
| One model for everything | Missing: a choice at the side and another in each form | One model at the top of the page. No second list |
| Correct terms | Partly | See the table below |
| "Most important layers to protect" | Partly | "Keep these layers precise": the layers that the Importance measurement ranked highest are compressed less |
| "Measure the experts" | Partly | Only for models built from experts, which are parts that take turns. Hide it for other models |
| Formats | Partly | For each one: which program opens it, its size, and what is lost |
| Where results go | Missing in the form | "The new model will appear in this experiment, stage N", with a notice when it is ready |

| Group | Means | Choices |
|---|---|---|
| Supervised fine-tuning | Learning from questions with right answers | Full: every weight changes. LoRA: a small add-on is trained. QLoRA: the same with a compressed base, to save memory. DoRA: a variant of LoRA |
| Preference training | Learning from a better and a worse answer | DPO |
| Distillation | A small model learns from a large one | With answers, or also with the certainty of the large model |
| Make smaller | Removing or compressing parts | Pruning, removing layers, quantization |
| Combine | Making one model from several | Merge an adapter, average, experts |

### Benchmarks

It is a scored test of an experiment's models on its own questions. The page does not say so.

| On the page | Means | What it should become |
|---|---|---|
| Info icons | Opened the list of 555 methods | Repaired today |
| Plain model | The model without help around it | "The model alone" |
| Each capability alone | One test for each capability | Move all four to a second page, "Which capability helps?" |
| Add them one by one | The first, then the first two, and so on | The same |
| All together | Everything on | The same |
| All except one | Everything, with one left out each time | The same |
| Show every experiment | Tests of other experiments | Remove. Comparing experiments belongs on the Start page |
| Accuracy and speed | Shown after a test | Show at the top, with the target and the previous stage |

### Library and Methods

| Page | What it is | Problem | What it should become |
|---|---|---|---|
| Library | 56 methods that this lab knows, with their state | "Trial" means that it can run but is not proven here. "Card" means its description. Its model list belongs to another experiment | One page, **Reference**, outside the experiments. First what can run here |
| Methods | 555 methods described as reading material. **None runs from this page** | The five boxes at the top are filters and look like settings | The second part of Reference, clearly marked "to read" |
| Info icons | On Methods they did nothing when clicked | They were pictures with a hover text, not buttons | Repaired. They open like everywhere else |

## 4. Stages

A stage becomes a real thing with its own page. **Proposed content:**

| Part | Example |
|---|---|
| Goal | "Find out what the unchanged model can do" |
| Start from | An original, or the result of an earlier stage |
| What is done to the model | Nothing, or a list of pipelines with their settings |
| Help around the model | None, or chosen capabilities. **Scored apart from the model alone** |
| Data | Which set trains, which one tunes, which one tests |
| Scorecard | The measures and targets |
| Result | The new model, the tests, the change since the previous stage |
| State | Planned, ready, running, done, or what is missing |
| Snapshot | Fingerprints of the model, data and settings when it finished |

*Go* on a stage runs what is set up. A stage that is done cannot be changed, only copied.

## 5. The scorecard

First written for one experiment, then made general. A measure needs only these fields, so that no use case enters the app:

| Field | Example |
|---|---|
| Name and plain meaning | "Fully right": every required field is right |
| What it reads | Answer fields, groups, pairs, speed or memory |
| Which questions count | All, one group, or only cases with a certain right answer |
| How it is counted | All fields equal, precision, recall, both of a pair, median |
| Role | **Goal**, **guard** (must not get worse) or **information** |
| Target | 98%, or none |

**What a target of 98% needs.** On 100 questions, 98 right answers mean that the true score probably lies between 93% and 99.4%. To show with 95% confidence that a model is above 98%, it needs 149 questions without an error, or 313 with at most two. So 98% can be the target now, but 100 questions cannot prove it.

## 6. The proposed layout

**Inside an experiment,** with one model and one stage shown at the top of every page:

| Menu | Holds |
|---|---|
| **Overview** | Goal, stages, scorecard so far, next step |
| **Stages** | One page for each stage |
| **Data** | Data sets, documents, sources, knowledge graphs |
| **Capabilities** | What this experiment adds, each with a trial |
| **Change the model** | Look inside, train, make smaller, combine |
| **Test and compare** | Chat, scored tests, compare stages, which capability helps |
| **History and report** | Timeline, snapshots, report |

**Outside:** Start with all experiments, shared models, Reference, Settings. The look of the app stays, above all the Chat page.

## 7. The order of work

| Step | Work | Why in this order |
|---|---|---|
| 1 | Correct what is sent to the model and what is scored | Otherwise every later number is wrong |
| 2 | Stages with their own page, and the scorecard | The owner's main request, and the base for history and report |
| 3 | One model at the top, and strict limits to the experiment | Prevents work on the wrong model |
| 4 | Chat that survives a refresh | Work is lost today |
| 5 | Data page: provided by the owner, readable cases, sources, use | |
| 6 | New menu, plain words, notices, one Reference page | Easier once stages exist |
| 7 | Compare a changed model with its original, layer by layer | |
| 8 | History, snapshots, full report | |
| 9 | Larger knowledge graph with its tabs | |
| 10 | An assistant and a skill that fill the profile from documents | Needs the final fields |

## 8. What is built, checked on 31 December 2026

The experiment section was built and then compared with this document again.

| Wish | State | Where |
|---|---|---|
| Stages with their own page, clickable everywhere | Built | Stages tab, strip on the Overview |
| See what would happen before anything runs | Built | Step 5 of a stage. It lists every job, its settings, and what still stops it |
| Scorecard, the same for every stage | Built | Stages tab. The lab proposes lines from the answers and topics of the experiment |
| Finished stages stay as they are | Built | Settings are locked, fingerprints are kept, and a changed file is reported |
| Tools have a place of their own | Built | Tools tab. Programs of the experiment are apart from shared tools |
| "If I hand you data, it is checked" | Built | One choice when files are added, or one click beside the file |
| What is this file, where is it from, what uses it | Built | Click a file on the Data tab |
| Optimizations do not belong on the Models tab | Built | They are chosen in a stage |
| A capability is never left out in silence | Built | It says what is missing and offers the repair |
| What does a capability really add? | Built | Preview, without a model and without a score |
| History | Built | History tab, with the chats |
| Place on the page is kept after a refresh | Built for the experiment page | Tab, stage and step |

**Still missing in the experiment section**

| Gap | Note |
|---|---|
| No stage has been run with a real model yet | The jobs were checked by the same code that starts them. Running one needs the owner's word |
| Results are not made into a report for all stages | The report of a single comparison exists on the Tests page |
| Restoring an earlier state | A finished stage keeps fingerprints, not copies of the files |
| Knowledge graph with its own tabs | Building one is a tool now. The graph page itself is unchanged |
| Filling the profile from documents | Not started. The fields are final now, so it can be |
| Main menu | Still nine entries. Shared pages are not yet apart from the pages of the experiment |
