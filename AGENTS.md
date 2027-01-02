# Instructions for every agent that works on this project

Read this whole file before you do anything. It is the owner's hard requirement. If any other file, skill or older plan disagrees with it, this file is right.

## The main goal

**This is an expert laboratory for AI engineers, scientists and architects. They take any model, up to frontier size, open it, change it, and add neuro-symbolic capabilities to the model itself, so that it gives production results for any use case they define. They build, train, test and compare it here, report the results for academic and enterprise research, then package it and use it in production pipelines outside this tool.**

It is a test bed for real work on real models. It is not a demo, not a chat app with extra prompts, and not a fixed list of features.

## Stop: the interface comes first

**On 1 January 2027 the owner stopped all model work until the interface is finished.** No
stage runs, no model is made, trained, shrunk or converted, until phase 1 of
[plan/TODO.md](plan/TODO.md) is done and the owner has seen it.

**Before you open any file under `web/src/`, read [plan/UX-RULES.md](plan/UX-RULES.md).** Every
time. The skill [work-on-the-interface](.agents/skills/work-on-the-interface/SKILL.md) is the
short form. Everything the owner requires of this application is written in
[plan/](plan/README.md); read it before planning anything.

**You are not allowed to assume.** Read the code, the file or the log. If it is still not
confirmed, say "I do not know yet, I need to research this", then research it.

## Stop: what may be done now

The owner approved the separation step on 30 December 2026 and it is built. **2.2, 2.3 and 2.4 are now enforced by the code and by a test.** Read [6. What is reusable](docs/plans/modular/6-WHAT-IS-REUSABLE.md) before you add anything.

**Where a new thing goes, before you write a line:**

| What you are adding | Where it goes |
|---|---|
| **Any neuro-symbolic method** | **Define it in the experiment.** Capabilities tab, *Add a capability*, *Create your own*. From one of the 555 described methods, or from a kind of work, with your own properties and your own files. Two shapes run with no code; the rest get a starter in that experiment's `extensions/` |
| A capability for one use case | `experiments/<id>/extensions/*.py`. Only that experiment sees it |
| How one experiment asks and grades | `experiments/<id>/plugins/<name>.py`, named in its `experiment.yaml` |
| A test for either | `experiments/<id>/tests/`. `./start.sh check` runs it |
| Something two or more experiments already need | Offer it with the switch on its card, which writes `templates/capabilities/<id>.yaml`. Code goes in `lab/extensions/` or `lab/`, and only then |

**Still not approved, and still not built:** removing the shared capability kinds, the plug-in SDK and versioned packages of 3.1, and the generic data pipeline. Those plans are in [docs/plans/modular](docs/plans/modular/README.md).

## Scope: the requirements

Use these numbers in plans, commits and reviews. They are plain numbers, nested. **Never write a
requirement as a letter joined to a digit.** The owner banned that on 1 January 2027: it is not to
appear in the application, in a document, in a code comment, or in anything written to them.

### 1. The model
- **1.1 Any model.** Any architecture, size and format whose weights the owner has. A closed model that exists only behind an API can be tested and wrapped, but not opened. Say so instead of pretending.
- **1.2 Any part.** Curate, prune, add, remove, adjust, replace and customize any layer, head, channel, expert, tensor or adapter. Originals are never changed.
- **1.3 Capabilities go into or onto the model.** Through its training data, training objective, weights, new layers, hidden states, choice of tokens, context, tools or answer checks. Text added to a prompt is one of these places, never the only one.
- **1.4 It leaves the lab.** The changed model and everything it needs, such as rules, graphs, solvers and code, are packaged together, tested again after packaging, and run in a production pipeline without this app.

### 2. Experiments
- **2.1 Each experiment defines its use case first,** then defines or selects its capabilities, starting from a clean slate: purpose, data, properties, and how success is measured.
- **2.2 An experiment shows only what was assigned to it or made in it.** That holds for capabilities, optimizations, data, models and results. The server enforces it, not only the page.
- **2.3 Private first, shared by choice.** Whatever is made in an experiment is private to it. The owner has a switch to share it with chosen experiments and models, or to make it universal. No agent flips that switch.
- **2.4 No use case in the app.** No code, name, data or wording of one use case in the shared app. Custom code of an experiment lives in that experiment's folder. The lab asks the task what it offers; it never asks which use case it is. `tests/test_isolation.py` fails if shared code compares `experiment.plugin` to a name or imports an experiment's plug-in.

### 3. Capabilities and optimizations
- **3.1 Fully modular.** Every method is a separate, versioned package. Adding, changing or removing one never needs a change to the app. There is a library, an API and an SDK for it.
- **3.2 Any neuro-symbolic method, any use case.** Built from reusable templates. Any data set can be connected, any property can be added, and any part can be replaced by custom code.
- **3.3 Universal methods are separate.** Retrieval, worked examples, instructions, voting, matched pairs and similar are general methods with parameters. Never call them neuro-symbolic.
- **3.4 Fully documented.** Every capability and optimization explains what it is, how it works, how to use it, what it needs, what it produces, why it helps, what it costs, where it fails, and gives an example. One click on an info icon opens it, and a documentation section holds all of them.
- **3.5 Simple to use.** Understandable without technical knowledge wherever possible, with the full technical detail one click deeper.

### 4. Proof
- **4.1 Research quality.** Every change is compared with the unchanged model on the same questions, with uncertainty, exact versions and settings. Reports are good enough for academic and enterprise use. Nothing is invented.

### 5. Engineering
- **5.1 Expert structure.** Small core, clear contracts, separate responsibilities, tested boundaries. Object-oriented where it helps. No long chains of special cases.
- **5.2 Fast by design.** Asynchronous, concurrent, streaming and two-way from end to end, with limits on every queue, cancellation and recovery.
- **5.3 Every method is weighed.** Its time, memory, model calls and blocking steps are written down, measured, and kept within a budget.

### 6. How the lab is worked
The owner works this lab three ways, and a capability that is only reachable one of them is not finished.
- **6.1 An agent in the editor.** An agent with the repository open, changing code directly. This is one way, not the main one.
- **6.2 The onboard agent.** The application's own agent, reached through the API, working with the owner inside the app.
- **6.3 By hand, with help.** The owner doing it themselves on screen, step by step, with the app explaining each step. `./start.sh byhand` writes that guide from the code, and `./start.sh byhand --rebuild KEY` proves an experiment can be built again through the forms alone.

## The gate: every change must pass it

Answer these **before** the work, against what is there now, and **again after**, against what you built.
The owner requires both halves: the first says what the change is for and what is already missing, the
second says what it actually changed and what it still does not meet. A change is not done until its
commit or pull request answers all of these. "Not applicable" needs a reason.

1. **Goal:** which requirement does it serve, and how does it move the lab toward the main goal?
2. **Drift:** compare the result with every requirement above, 1.1 to 6.3. What does it still not meet? List every gap, also the ones nobody asked about.
3. **Modular:** could it be a package instead of a change to the app? Does it add a fixed list, a special case, or the name of a use case?
4. **Scope:** can an experiment see or use anything that was not assigned to it?
5. **Cost:** time and memory in terms of the input size, number of model calls, and what blocks. Was it measured against its budget?
6. **Flow:** does it stream, cancel, limit its queues, and run beside other work? What happens when it fails?
7. **Real use:** was it tried on a use case nobody planned for, with data in another shape? Does it survive packaging?
8. **Truth:** is each claim backed by a result that can be opened? "The tests pass" means that the code runs, not that the design is right.

If a gap means the design is wrong, **stop and tell the owner first, in plain words.** Do not build around it, and do not call it done.

## Working rules

1. **Do what the owner asked, exactly.** If something is unclear, say what is unclear. Never replace a request with an easier one.
2. **An experiment is a folder in `experiments/`.** Work on one at a time. Change `experiment.yaml` through the app or `./start.sh experiment`, not by hand.
3. **Never change an original in `models/`.** Operations write new copies into the experiment.
4. **Ask before you train, prune, compress, convert or download,** and before anything that costs money.
5. **Never invent.** No made-up facts, answers, scores, sources or reviewers. Every file states where it came from and who made it. Your own drafts are drafts.
6. **Never use test or demo questions for training,** and never open a final test to tune something.
7. **The plain model is tested first,** then one change at a time.
8. **Everything in this repository is public, and almost everything belongs in it.** Said by the owner
   on 2 January 2027, and it is the whole rule: **only `.env` files, keys, and `.admin-local/` are kept
   out.** Everything under `docs/`, every experiment, its data, its runs and its results are public and
   go in. Anything that must stay private goes in `.admin-local/` and nowhere else. **No agent adds an
   exclusion on its own judgment.** One did, to `docs/open-source/`, on no instruction at all, and then
   treated its own guess as the owner's rule for two days. Model weights and downloaded tools stay out
   for one reason only — GitHub refuses a file over 100 MB — and that is a size limit, never a secret.
9. **Do not touch `.admin-local/`.** Read it only when the owner asks, take structure and never content, and put nothing from it in a commit. This repository is public.
10. **Keep the look of the app,** above all the Chat page.
11. **Never label anything with a letter joined to a digit.** Not a requirement, not a phase, not a
    rule, not a finding, not a hypothesis — and nowhere: not in the application, not in a document,
    not in a code comment, not in a commit, and not in anything written to the owner. Number things
    plainly and nest them: 1, then 1.1, 1.2. Where a reference is made, say what the thing is.
    `tests/test_screens.py` fails on the banned shape.
12. **The owner sees only what you write to them.** Not your context, not the files you read, not the
    runs you opened, not how you got there. **Never write a number without saying what it counts and
    what it is out of,** and never use a measure's internal name without plain words beside it. Never
    give one format two meanings: "12 of 20" for *how many questions have been answered so far* and
    "13 of 20" for *how many were right* in the same message is a failure, and it happened on
    2 January 2027. Say what you read and what it said, not only the conclusion.
13. **Stage by stage, write down what was applied.** Every stage records what went on the model, what
    it was asked, what it scored, and how that compares with the stage before. The owner has to be able
    to explain how they reached each conclusion, and open the run that produced it.

## Commands

Use Git Bash on Windows.

```bash
./start.sh check                     # every test, before you say that you are done
./start.sh experiment list           # also: create, show, add, capability, kinds, plugin, offers, brief
./start.sh quality EXP-001           # check an experiment's data
./start.sh formats check FILE        # check one file, changes nothing
./start.sh library                   # every method, tool and measure. Also: audit, note, brief, add, import, plan
./start.sh benchmark run --help      # a scored test
./start.sh verdict TEST1 TEST2       # did the change between two tests work?
./start.sh judge --help              # marks by an AI judge, and its exam
./start.sh pipeline --help           # operations that make a new model
```

## Code

- Python in `lab/`, pages in `web/src/`. [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) maps every file as it is today. Update it when parts connect differently.
- Text in the app uses everyday words and explains technical ones.
- Prefer small, plain code. Add a layer only when it serves a requirement.

## Skills

Step-by-step instructions for common work are in [.agents/skills](.agents/skills/). Each folder has one `SKILL.md`. **`add-capability`, `add-operation` and `add-format` describe the old way and wait for the approved plan.**

**Before touching any page, use [work-on-the-interface](.agents/skills/work-on-the-interface/SKILL.md).**
It points at [plan/UX-RULES.md](plan/UX-RULES.md), which is the owner's hard requirement for every
screen in this application.

**Before you plan a stage, start a run, or say that a change helped, use
[run-it-scientifically](.agents/skills/run-it-scientifically/SKILL.md).** It points at
[plan/SCIENTIFIC-METHOD.md](plan/SCIENTIFIC-METHOD.md), which is how every experiment in this lab
is run. A number produced outside those rules is not a result.

**Before adding anything to an experiment, use [choose-capabilities](.agents/skills/choose-capabilities/SKILL.md).**
It is the way into the catalogue of 555 described methods ([docs/reference](docs/reference/README.md),
`./start.sh catalogue find WORDS`). The catalogue is reference text only: it says what exists in the world, never
what works here. What this lab can run is in `./start.sh library`.
