"""Building an experiment by hand, step by step, and the proof that every part of one can be.

    ./start.sh byhand              write docs/guides/BY-HAND.md again
    ./start.sh byhand --check      fail when that file is out of date, or a step points at a form,
                                   an address or a field that is not there
    ./start.sh byhand --like KEY   write the same steps with one experiment's own values filled in,
                                   into that experiment's own folder
    ./start.sh byhand --rebuild KEY   carry the steps out: build a copy of that experiment through
                                   the addresses the forms call, say what did not survive, and
                                   remove the copy again

Why this is generated and not written once. The owner's test of the lab is this: take an experiment
that exists, sit down in front of an empty one, and build the same thing again by hand, without an
agent, without editing a file. That only holds if every part of an experiment has a form behind it.
A hand-written guide would be true on the day it was written. This one is checked against the code
each time: every address it names must be served, every page it names must exist, and every field
of an experiment and of a stage must be filled in by one of its steps. A field nobody can reach
fails the check instead of quietly becoming a thing only an agent can set.

`--like` writes the same steps with one experiment's own answers in them. That file goes into the
experiment's own folder and never into the shared documentation, because an experiment's subject is
its own and no part of it belongs to the lab.

`--rebuild` stops asserting and does it. It walks the steps against a real experiment, writing only
through the addresses a form calls, and then holds the copy against the original field for field. A
design that cannot be built again shows up as something the forms refused or something that did not
survive. The copy is removed when it finishes. Nothing measured is copied: a result, a model, a
test, a note and an attempt stay where they were earned, and only the design is compared.

Two things a copy cannot carry, and both are right. A file's id is made from its name the first time
it joins and then frozen, so the same file can have a different id in a copy; and a capability's id
is made from what it is called. Both are chosen again from a drop-down or a tick box on the screen,
and `--rebuild` chooses them again the same way — by which file it is and by what the capability is
called, never by an id.
"""

import argparse
import json

from . import capabilities, library, resources, store
from .paths import ROOT

FILE = ROOT / "docs" / "guides" / "BY-HAND.md"

# Made for you, or written by the lab itself. No step fills these in and none should. The reason is
# given against each one in the guide, so that nothing here looks like a field somebody cannot reach.
AUTOMATIC = {
    "experiment": {"id", "created", "updated", "resources", "entries", "plan_lock", "allowed"},
    "stage": {"id", "jobs", "done"},
}
# Why, where the field's own description does not already say it.
BECAUSE = {
    "experiment.resources": "every file added in step 3 is written in here, with its checksum and where it came from.",
    "experiment.allowed": "kept up to date as capabilities are added in step 5, so that nothing of the lab's is ever "
                          "offered to an experiment in silence. It can be narrowed from a terminal with "
                          "`./start.sh experiment capability --only`, which is not needed to build one by hand.",
    "experiment.entries": "the notes written in step 12, each with its date and who wrote it.",
    "experiment.plan_lock": "written the moment the final test set is first opened, so that any later change to the "
                            "objective is shown in the report.",
    "stage.jobs": "the pipelines and tests a stage has actually run, written as they start.",
    "stage.done": "when a stage was finished, written by *Finish this stage*.",
}
# Where each screen lives, in the words on the screen itself.
SCREENS = {
    "home": "Home",
    "overview": "the experiment, Overview",
    "stages": "the experiment, Stages",
    "models": "the experiment, What it works with, Models",
    "data": "the experiment, What it works with, Data",
    "documents": "the experiment, What it works with, Documents",
    "capabilities": "the experiment, What it works with, Capabilities",
    "tools": "the experiment, What it works with, Tools",
    "scripts": "the experiment, What it works with, Code",
    "measures": "the experiment, What it found, Measurements",
    "tests": "the experiment, What it found, Tests",
    "notes": "the experiment, What it found, Notes",
    "report": "the experiment, What it found, Report",
    "history": "the experiment, What it found, History",
}


def step(number, title, where, why, how, fills=(), routes=(), pages=(), controls=(), after=""):
    """One thing somebody does, with what backs it up: the words on the controls it names, the
    addresses behind them, the pages they live on, and the fields of the experiment it fills in."""
    return dict(number=number, title=title, where=where, why=why, how=list(how),
                fills=list(fills), routes=list(routes), pages=list(pages),
                controls=list(controls), after=after)


# The whole path, in the order the work is done. Numbers are plain and nested.
STEPS = [
    step("1", "Make the experiment", "home",
         "An experiment is a folder of its own. Nothing it holds is shared with another unless you share it on purpose, "
         "so the first press decides where everything else will live.",
         ["Press **New experiment** on the Home page. A form opens and walks through eight questions.",
          "**Name.** What you will call it. It can be changed at any time; the folder keeps its first name so nothing that points at the experiment breaks.",
          "**What kind of work it is.** Capability, optimization, comparison, measure, train or open. It sets the icon and the wording, nothing else.",
          "**Which models it works with.** Tick each base model. They are only ever read. Anything done to one makes a new copy inside this experiment.",
          "**Capabilities to start with.** You can skip this. They are better added later, with their files connected, in step 5.",
          "**Optimizations you intend to try.** A list of intentions. Nothing runs until you start it.",
          "**Files you already have.** Drop them in, or leave it and add them in step 3. Either way you say what each one is afterwards.",
          "**How an answer is marked,** and the score you are aiming for.",
          "**Keep everything on this computer.** Switch it on for data that must not reach an outside service. "
          "With it on, the connected assistant is refused anything from this experiment.",
          "Press **Done**. The folder, and the tabs, are there from that moment, and **Open the experiment** takes you in."],
         fills=["experiment.name", "experiment.goal", "experiment.description", "experiment.models",
                "experiment.optimizations", "experiment.local_only", "experiment.wanted",
                "experiment.task", "experiment.success", "experiment.status"],
         routes=["POST /api/experiments", "POST /api/experiments/{key}/uploads", "GET /api/kinds"],
         pages=["Home.tsx", "Wizard.tsx"],
         controls=["New experiment", "Keep everything on this computer", "Done", "Open the experiment"]),
    step("2", "Say what it is trying to prove", "overview",
         "A measurement only means something against something said beforehand. Writing the objective, the question and the "
         "expectation first is what stops a number being explained away afterwards.",
         ["Open the experiment and press **Edit the objective** on the Overview.",
          "**Name of the experiment**, **What kind of experiment is it?** and **How far along is it?** — draft while it is being set up, active once it is running.",
          "**Which measurement decides it?** The one number the question is settled on. Everything else is still measured and reported.",
          "**Lowest result that still counts** and **Result you are aiming at**, both in per cent. Decide them now, not after seeing a number.",
          "**Most you will accept losing**, in per cent. Leave it empty unless this experiment makes a model smaller or faster; "
          "then it is the line past which the saving is not worth it.",
          "**In a sentence or two, what is this experiment?** — the line shown at the top of every one of its pages.",
          "**What do you want to find out?** — one question, with an answer that can be measured.",
          "**What do you expect to happen?** — written before anything runs.",
          "**The objective in full** — what is being done to the model, why, by which methods, and what would count as having "
          "answered the question. Markdown works: headings, lists, tables, links and code. This is the part somebody actually reads.",
          "Press **Save the objective**.",
          "Then, still on the Overview: **Add a constraint** for each thing the experiment has to work inside — the card you have, "
          "a deadline, a rule you cannot break. **Add a trade-off** for each thing it is giving up, and for what."],
         fills=["experiment.objective", "experiment.question", "experiment.expectation", "experiment.name",
                "experiment.goal", "experiment.status", "experiment.description",
                "experiment.success", "experiment.constraints", "experiment.tradeoffs",
                "experiment.local_only"],
         routes=["PATCH /api/experiments/{key}"],
         pages=["Experiments.tsx"],
         controls=["Edit the objective", "The objective in full", "Most you will accept losing, in %",
                   "Lowest result that still counts, in %", "Result you are aiming at, in %",
                   "Save the objective", "Add a constraint", "Add a trade-off"]),
    step("3", "Put the files in", "data",
         "Everything a capability reads and every question a model is asked is a file of this experiment. "
         "Nothing is taken on trust: each file is checked against the shape its kind declares before it counts.",
         ["Open **What it works with**, then **Data**. Press **Add data** and choose the files, or drag them onto the page.",
          "For each one, say **what kind of file it is**. The kinds, what each is for and which columns each needs are in the table below.",
          "A question set also needs **which set it belongs to**: development to build against, test for the final exam, "
          "calibration for typical prompts, demo for examples. Opening the test set locks the objective.",
          "Press **Check before adding**. The file is read and checked on the spot. If a column is missing, an id repeats, or a "
          "question is in two sets at once, it is refused and the reason names the row.",
          "Press **Check the data** at any time afterwards to have every file looked at again together: ids, duplicates across "
          "sets, answers in one form, families that stay in one file, and pairs that really do differ by one fact.",
          "Papers, notes and pictures go on **Documents** instead. They are there for a person to read and never enter a prompt "
          "unless you connect one to a capability that reads documents."],
         fills=[],
         routes=["POST /api/experiments/{key}/uploads", "POST /api/experiments/{key}/uploads/{token}",
                 "POST /api/experiments/{key}/files", "PATCH /api/experiments/{key}/files/{rid}",
                 "DELETE /api/experiments/{key}/files/{rid}", "GET /api/experiments/{key}/quality",
                 "GET /api/formats"],
         pages=["Files.tsx", "Import.tsx", "DataEdit.tsx"],
         controls=["Add data", "Check before adding", "Check the data", "Data of this experiment"],
         after="kinds"),
    step("4", "Say how a question is asked and how an answer is marked", "data",
         "The same answer can be right or wrong depending on what counts. This is decided once, here, for every stage, "
         "every test and every question asked in Chat.",
         ["Still on **Data**, below the files, is **Prompts and instructions**.",
          "**Instructions given with every question** — what the model is told it is doing and what shape the answer must take. "
          "An instruction is data, not a setting: two runs with different instructions are not comparable, which is why it is "
          "recorded with every test and shown beside its score. Settle it on the calibration questions before measuring anything.",
          "Below that is **How an answer is marked right or wrong**.",
          "**An answer counts as right when** — one of a few words, JSON fields, contains, exact, or a number.",
          "For marked words: **Allowed answers**, separated by commas.",
          "For JSON: **Fields that must match** and **Field that names the decision**.",
          "For either: **The answer that matters most** — the one whose precision and recall are shown on their own.",
          "For a number: **Allowed difference** — how close counts as right.",
          "Changing any of this changes what every score in the experiment means, including ones already recorded."],
         fills=["experiment.task"],
         routes=["PATCH /api/experiments/{key}"],
         pages=["Experiments.tsx"],
         controls=["Instructions given with every question", "An answer counts as right when",
                   "Allowed answers", "Fields that must match", "Field that names the decision",
                   "The answer that matters most", "Allowed difference"]),
    step("5", "Add the capabilities", "capabilities",
         "A capability is what gives a model something it does not have on its own. Each one is switched on and off "
         "by itself, in Chat and in a test, which is the only way to measure what it actually adds.",
         ["On the **Capabilities** tab, press **Add a capability**. Choose a group, then a method, or press "
          "**Create your own** to define one from a kind of work instead of from the list.",
          "The form has seven parts and you can go back to any of them:",
          "**What it is** — its name, what it should do here, and what you expect it to change. Write the expectation before you test it.",
          "**Files it reads** — connect one of this experiment's files to each thing the method needs. You can make one or bring one from the same row.",
          "**Properties** — the choices the method offers, with its own wording and limits.",
          "**Your own additions** — fields, rules, steps and files the method did not ask for. For each one, say whether the model "
          "reads it or whether it is only a note for people.",
          "**Training** — switch on *Also teach it to the model* to have it trained in as well as run around the model. "
          "Capabilities that share a stage share one training run, so they end up in one add-on.",
          "**What to keep apart** — what must never be combined with it. The lab refuses a stage that breaks one.",
          "**Check and save** — every part, listed, with what is still empty.",
          "Repeat for each capability. To measure a model as it is, add none.",
          "Press **See what they do to a question** to run only their code on a practice question and read what the model would be given. "
          "It shows the code works. It does not show that it helps a model.",
          "If this experiment asks and marks through its own Python rather than through step 4, choose it under "
          "**What asks the questions and marks the answers**, on this tab. Write that file in step 6 first."],
         fills=["experiment.capabilities", "experiment.plugin"],
         routes=["GET /api/framework", "GET /api/framework/recommend",
                 "POST /api/experiments/{key}/capabilities/new",
                 "PATCH /api/experiments/{key}/capabilities/{ident}",
                 "DELETE /api/experiments/{key}/capabilities/{ident}",
                 "POST /api/experiments/{key}/capabilities", "GET /api/experiments/{key}/cards",
                 "GET /api/experiments/{key}/trial/{rid}", "PATCH /api/experiments/{key}"],
         pages=["Capabilities.tsx", "CapabilityForm.tsx", "Methods.tsx"],
         controls=["Add a capability", "Create your own", "See what they do to a question",
                   "What asks the questions and marks the answers", "Also teach it to the model",
                   "Add a limit"],
         after="capability-kinds"),
    step("6", "Write this experiment's own code, if it needs any", "scripts",
         "Anything the lab does not already do belongs to the experiment that needs it, where no other experiment "
         "can see it, name it or copy it.",
         ["Open **Code**. It shows the Python this experiment holds, in four folders, and nothing of any other experiment.",
          "`extensions/` holds a capability of this experiment's own. It is loaded only for this experiment and read again whenever the file changes.",
          "`plugins/` holds the way this experiment asks its questions and marks the answers. Name it in step 5.",
          "`scripts/` holds a program that works on this experiment's files. It runs on its own, cannot import the lab, and the lab "
          "reads its exit code, how long it took and which files it changed. `docs/guides/SCRIPTS.md` has the detail.",
          "`tests/` holds a test of either. `./start.sh check` runs it with everything else.",
          "Add a file with **Choose Python files to add to this experiment**, then open it, change it and press **Run it again** to try it.",
          "A method of your own that needs no code at all is quicker: use **Create your own** in step 5. Two shapes run with no code; "
          "the rest get a starter program written for you to fill in."],
         fills=["experiment.designs"],
         routes=["GET /api/experiments/{key}/scripts", "GET /api/experiments/{key}/scripts/{name}",
                 "PUT /api/experiments/{key}/scripts/{name}", "DELETE /api/experiments/{key}/scripts/{name}",
                 "POST /api/experiments/{key}/scripts/{name}/run", "GET /api/shapes",
                 "POST /api/experiments/{key}/designs", "PATCH /api/experiments/{key}/designs/{ident}",
                 "DELETE /api/experiments/{key}/designs/{ident}",
                 "POST /api/experiments/{key}/designs/{ident}/starter"],
         pages=["Scripts.tsx", "Designer.tsx"],
         controls=["This experiment's own code", "Choose Python files to add to this experiment", "Run it again"]),
    step("7", "Build the scorecard", "measures",
         "A scorecard is what the experiment will be judged by, written down before anything is measured. "
         "Without it, whichever number came out well becomes the headline.",
         ["Open **What it found**, then **Measurements**. **The scorecard of this experiment** is at the top.",
          "Press **Change what is measured**, then **Another measurement…** for each line you want.",
          "For each line: **which measure**, what it is for here, and whether it is a **goal** with a score it has to reach or "
          "a line kept **for information** that carries none.",
          "Say whether **lower is better**. Time, memory and wrong answers are better low.",
          "Every measure explains itself: the **i** beside it opens how it is worked out, a worked example with real "
          "numbers, why it is taken, what it costs and where it misleads you. A line can carry your own words instead, "
          "if this experiment means something particular by it.",
          "**Propose a scorecard** fills it from what the experiment already holds, for you to read and change.",
          "Press **Save the scorecard**."],
         fills=["experiment.scorecard"],
         routes=["GET /api/experiments/{key}/measures", "GET /api/experiments/{key}/scorecard",
                 "PATCH /api/experiments/{key}"],
         pages=["Measures.tsx", "Scorecard.tsx"],
         controls=["The scorecard of this experiment", "Change what is measured", "Another measurement…",
                   "Propose a scorecard", "Save the scorecard"],
         after="measures"),
    step("8", "Lay out the stages", "stages",
         "The work is done in stages, in order. A stage changes one thing and asks the same questions, which is the "
         "only way the number it produces can be held against the stage before it.",
         ["Open **Stages** and press **Add one**. A stage is named from its place in the list and can be renamed.",
          "For each stage, fill in:",
          "**What this stage is for** — why it exists and what it will settle. One or two sentences.",
          "**Which models it runs** — one, unless the stage exists to compare models. A stage with several says so, and shows "
          "that it has no single score, because each measurement is taken once per model.",
          "**Is the model itself changed?** — *No, test it as it is* for a baseline; *Yes, make a changed copy* for a stage that trains, prunes or converts.",
          "**What is done, in this order** — the pipelines it runs and what each makes: an adapter, a smaller model, a converted file.",
          "**At what precision** — full quality, half the memory, or four bits. Go down that ladder in order and never skip a rung.",
          "**What is put around the model** — which capabilities are switched on for this stage. None for a plain baseline.",
          "**Which questions it practises on** and **which it is finally tested on** — development while building, the test set once, at the end.",
          "**Which earlier stage is its result read against?** — the stage this one is a change from.",
          "**What it has to work inside** and **which rules it keeps** — anything particular to this stage.",
          "**Its own instruction**, if this stage must word the question differently from the experiment's.",
          "Use **Move up** and **Move down** to put them in the order the work is really done."],
         fills=["experiment.stages", "stage.name", "stage.goal", "stage.models", "stage.unchanged",
                "stage.changes", "stage.precision", "stage.capabilities", "stage.practice",
                "stage.final", "stage.constraints", "stage.rules", "stage.instructions",
                "stage.compare", "stage.makes"],
         routes=["GET /api/experiments/{key}/stages", "POST /api/experiments/{key}/stages",
                 "PATCH /api/experiments/{key}/stages/{ident}",
                 "DELETE /api/experiments/{key}/stages/{ident}",
                 "POST /api/experiments/{key}/stages/{ident}/move"],
         pages=["Stages.tsx", "StageCapabilities.tsx"],
         controls=["Add one", "Is the model itself changed?", "No, test it as it is", "Yes, make a changed copy",
                   "What is put around the model", "Which earlier stage is its result read against?",
                   "Move up", "Move down", "Full quality (16 bit)"]),
    step("9", "Prove the instruments before the first model is asked anything", "stages",
         "A bent ruler makes every later number meaningless. Rules, checkers and retrieval are code, so they can be held "
         "against the confirmed answers without a model and without a graphics card.",
         ["Make the first stage one that asks nothing of a model.",
          "Run this experiment's own tests from **Code**, or `./start.sh check`, and write what they said into the stage.",
          "Press **Check the data** on the Data tab and read what it found.",
          "Press **See what they do to a question** on the Capabilities tab, which runs only the capability's code.",
          "Write each of these down in the stage with **Write one down**, saying what it found.",
          "Only then move on. A number from a stage whose instruments were never checked is not evidence of anything."],
         fills=["stage.tried"],
         routes=["GET /api/experiments/{key}/quality", "GET /api/experiments/{key}/trial/{rid}",
                 "GET /api/experiments/{key}/capabilities/{ident}/exam",
                 "POST /api/experiments/{key}/stages/{ident}/tried"],
         pages=["Stages.tsx", "Capabilities.tsx", "Files.tsx"],
         controls=["Write one down", "What are you trying"]),
    step("10", "Run a stage", "stages",
         "Running is the one thing that costs time and a graphics card, so it is always started by hand and never by "
         "opening a page.",
         ["Open the stage. **Before you start this** lists what it is waiting for; nothing starts until that is empty.",
          "Press the start it offers. It offers only what that stage says it does: a test, a pipeline, or both.",
          "A test asks the stage's questions of the stage's models with the stage's capabilities on. It streams while it runs, "
          "it can be stopped, and what it has done so far is kept.",
          "A pipeline trains, shrinks or converts. It makes a new model inside this experiment and never touches the original.",
          "Leaving the page does not stop it. Coming back shows it where it was.",
          "When it finishes, the test appears under **Tests** and every number it produced under **Measurements**."],
         fills=[],
         routes=["GET /api/experiments/{key}/stages/{ident}/plan/{action}",
                 "POST /api/experiments/{key}/stages/{ident}/start/{action}",
                 "GET /api/jobs", "POST /api/jobs", "GET /api/tests", "GET /api/tests/{run}"],
         pages=["Stages.tsx", "TestSetup.tsx", "TestWork.tsx", "PipelineSetup.tsx", "PipelineWork.tsx"],
         controls=["Before you start this", "This cannot start yet", "Work of this stage"]),
    step("11", "Read what came of it", "measures",
         "A number on its own is not a result. What makes it one is the margin of error around it, and whether the "
         "questions the two runs disagreed on really moved.",
         ["**Every measurement so far** shows every number this experiment has produced, run beside run, with the margin of error on each.",
          "Where two runs answered the same questions, the lab counts the answers one fixed against the ones it broke and says "
          "whether that difference is more than luck. Where they cannot be paired it compares the margins instead. It says which of the two it did.",
          "**Exactly how each run was made** shows the settings, the instruction and the hashes, so a run can be repeated.",
          "**Tests** shows what was asked, what was answered and what it scored, and compares any two runs question by question.",
          "On the stage, **What came of this stage** lists the models it made, the work it ran, the tests it finished, what it "
          "scored and what it is still waiting for. None of it is a tick you set."],
         fills=[],
         routes=["GET /api/experiments/{key}/measures", "GET /api/tests/compare", "GET /api/tests/verdict",
                 "GET /api/tests/{run}/measures", "GET /api/tests/export"],
         pages=["Measures.tsx", "Tests.tsx", "TestCompare.tsx", "TestResults.tsx", "Stages.tsx"],
         controls=["Every measurement so far", "Exactly how each run was made", "What came of this stage",
                   "See these numbers beside every other run"]),
    step("12", "Write down what you tried and what you found", "stages",
         "The things that did not work are the record. Without them the next person repeats them.",
         ["On the stage, press **Write one down**. Say what you tried, on which model, with which settings, what it found, "
          "and whether it was kept or dropped.",
          "Write the stage's result when it has one, or what went wrong when it has not.",
          "Press **Finish this stage** only when it has really finished. **Reopen this stage** undoes that.",
          "Use **Notes** for anything about the whole experiment. Press **Add a note**: it is dated, keeps who wrote it, and can "
          "say which stage or capability it is about. A new note is added to the record and never replaces the one before it.",
          "Write **the conclusion** once the question has an answer, and press **Save the conclusion**. Both are printed in the report."],
         fills=["stage.tried", "stage.result", "stage.failed", "experiment.notes", "experiment.conclusion"],
         routes=["POST /api/experiments/{key}/stages/{ident}/tried",
                 "PATCH /api/experiments/{key}/stages/{ident}/tried/{attempt}",
                 "DELETE /api/experiments/{key}/stages/{ident}/tried/{attempt}",
                 "POST /api/experiments/{key}/stages/{ident}/finish",
                 "POST /api/experiments/{key}/stages/{ident}/reopen",
                 "GET /api/experiments/{key}/notes", "POST /api/experiments/{key}/notes",
                 "PATCH /api/experiments/{key}/notes/{ident}", "DELETE /api/experiments/{key}/notes/{ident}",
                 "PATCH /api/experiments/{key}"],
         pages=["Stages.tsx", "Experiments.tsx"],
         controls=["Write one down", "Finish this stage", "Reopen this stage", "Add a note",
                   "Save the conclusion"]),
    step("13", "Take it out of the lab", "report",
         "A result nobody else can open is not a result, and a model that only runs here was not the point.",
         ["**Report of this experiment** puts the whole thing together as one document: the question, the models, the data, every "
          "stage and every measured number with its margin of error. It is built from the records, so it never says more than was measured.",
          "**Download it as a file** keeps that document. **Export as a zip** writes the experiment out as a folder: the settings, "
          "the files, the tests and the answers.",
          "A pipeline on the **Tools** tab packages a model together with everything it needs — rules, graphs, solvers and code — "
          "to run outside this lab, and tests it again after packaging.",
          "Set **How far along is it?** to concluded when the question has its answer."],
         fills=["experiment.conclusion", "experiment.status"],
         routes=["GET /api/experiments/{key}/report", "GET /api/experiments/{key}/export",
                 "GET /api/experiments/{key}/brief", "GET /api/pipelines"],
         pages=["Experiments.tsx", "Pipelines.tsx", "Tools.tsx"],
         controls=["Report of this experiment", "Download it as a file", "Export as a zip"]),
    step("14", "Set the next one up the same way", "home",
         "Everything above is a design, and a design is worth keeping. This is the shortcut, and it exists so that nothing "
         "in an experiment is trapped in it.",
         ["On the Home page, **Start from another experiment** makes a new one set up like one you already have. Tick which parts "
          "travel: what is measured, what it has to work inside, what it gives up, how answers are marked, and the stages as shapes.",
          "On an Overview, **Bring a design from another experiment** adds those parts to the experiment you are in instead of "
          "making a new one. It adds; it never replaces.",
          "A copied stage comes across empty. Nothing measured travels: no result, no model, no file and no note. Carrying a "
          "number over would publish one that was never measured here.",
          "Files, capabilities and code do not travel this way. Add them as in steps 3, 5 and 6 — which is the point of those "
          "steps being possible by hand at all.",
          "A capability you want every experiment to have gets a switch on its own card. With it on, it is offered under "
          "**From your experiments** in any experiment. Nobody else flips that switch."],
         fills=[],
         routes=["GET /api/reuse", "POST /api/experiments/from", "POST /api/experiments/{key}/from",
                 "GET /api/pool", "POST /api/experiments/{key}/pool/{ident}",
                 "PUT /api/experiments/{key}/capabilities/{ident}/shared", "DELETE /api/pool/{ident}"],
         pages=["Home.tsx", "Again.tsx", "Capabilities.tsx", "CapabilityForm.tsx"],
         controls=["Start from another experiment", "Bring a design from another experiment",
                   "From your experiments"]),
]


def tabs():
    """The tab ids the interface really has, read out of the page rather than believed."""
    text = (ROOT / "web" / "src" / "Experiments.tsx").read_text("utf8")
    body = text.split("const tabs = [", 1)[1].split("] as const", 1)[0]
    return {line.split('"')[1] for line in body.splitlines() if line.strip().startswith('["')}


def served():
    """Every address the lab serves, as METHOD /path."""
    from .apiguide import schema

    spec = schema()
    return {f"{m.upper()} {p}" for p, ways in spec["paths"].items()
            for m in ways if m in ("get", "post", "patch", "put", "delete")}


def gaps():
    """Everything a step claims that the code does not back up. Empty means the path is whole."""
    out, have, known, seen = [], served(), tabs() | {"home"}, set()
    for s in STEPS:
        if s["where"] not in known:
            out.append(f"step {s['number']} is on a screen that does not exist: {s['where']}")
        for r in s["routes"]:
            if r not in have:
                out.append(f"step {s['number']} names an address the lab does not serve: {r}")
        text = ""
        for p in s["pages"]:
            if not (ROOT / "web" / "src" / p).exists():
                out.append(f"step {s['number']} names a page that is not there: web/src/{p}")
            else:
                text += (ROOT / "web" / "src" / p).read_text("utf8")
        for c in s["controls"]:
            if c not in text:
                out.append(f'step {s["number"]} tells somebody to use "{c}", and no page of that step says it')
        for f in s["fills"]:
            seen.add(f)
    for what, model in (("experiment", store.Experiment), ("stage", store.Stage)):
        for name in model.model_fields:
            if name in AUTOMATIC[what] or f"{what}.{name}" in seen:
                continue
            out.append(f"no step fills in {what}.{name}, so nobody can set it by hand")
    for name in sorted(seen):
        what, _, field = name.partition(".")
        model = dict(experiment=store.Experiment, stage=store.Stage).get(what)
        if model is None or field not in model.model_fields:
            out.append(f"a step fills in {name}, which is not a field of an experiment or a stage")
    return out


def settable(e):
    """Anything one experiment holds that its own forms could not produce. Empty means it could.

    `gaps()` proves that every *field* of an experiment can be reached. This proves the harder
    thing for one experiment in particular: that the values in it are values its forms offer. A
    capability settled by hand-editing a file would pass the first check and fail this one.
    """
    from . import framework, pipelines, stages

    out = []
    offered = {k["kind"]: k for k in framework.listing(e)}
    # The same list the Training part of the form offers: every way of training the lab has, not
    # only the ones a method suggests, because the form lets any of them be chosen.
    ways = {p for p in stages.CHANGES if pipelines.BY_ID[p]["group"] == "Train"}
    for c in e.capabilities:
        spec = capabilities.spec_for(c.kind, e)
        if not spec:
            out.append(f"{c.name}: no method of this kind is offered to this experiment ({c.kind})")
            continue
        names = {s["name"] for s in spec["settings"]}
        for k in c.settings:
            if k not in names:
                out.append(f"{c.name}: the form offers no property called {k}")
        roles = {n["role"] for n in spec["needs"]}
        for r in c.uses:
            if r not in roles:
                out.append(f"{c.name}: the form asks for no file called {r}")
        if c.training:
            if not offered.get(c.kind, {}).get("trainable"):
                out.append(f"{c.name}: it is trained, and the form does not offer training for this method")
            elif c.training.pipeline not in ways:
                out.append(f"{c.name}: trained with {c.training.pipeline}, which the lab does not offer")
    held = {r.id for r in e.resources}
    for c in e.capabilities:
        for role, rid in c.uses.items():
            if rid not in held:
                out.append(f"{c.name}: reads a file this experiment does not hold ({role} → {rid})")
    for s in e.stages:
        for k in s.capabilities:
            if k not in {c.id for c in e.capabilities}:
                out.append(f"{s.name}: switches on a capability this experiment does not have ({k})")
        for m in s.models:
            if m not in e.models and not any(m == x for x in e.models):
                out.append(f"{s.name}: names a model this experiment does not start from ({m})")
    return out


def kinds_table():
    """Every kind of file an experiment can hold, read from the one table that defines them."""
    rows = ["| What to choose | Where it lands | File types | Needs a set | What it is for |",
            "|---|---|---|---|---|"]
    for k, v in resources.KINDS.items():
        rows.append(f"| **{v['name']}** | `{v['folder']}/` | {', '.join(v['extensions'])} | "
                    f"{'yes' if v.get('split') else 'no'} | {v['what']} |")
    return rows


def capability_table():
    """Every kind of capability the lab can run, with what it reads and where it works."""
    rows = ["| Method | Where it works | What it reads | What it does |", "|---|---|---|---|"]
    for k in sorted(capabilities.KINDS.values(), key=lambda k: (k["where"], k["name"])):
        needs = ", ".join(resources.KINDS[n["kind"]]["name"] for n in k["needs"]) or "nothing"
        rows.append(f"| **{k['name']}** | {capabilities.PLACES[k['where']][0]} | {needs} | {k['summary']} |")
    return rows


def measures_table():
    """Every measure a scorecard line can be, from the library that defines them."""
    held, _ = library.cards("measures")
    ready = [c for c in held.values() if c.status == "ready"]
    rows = [f"There are {len(ready)} of them. Each one explains itself behind the **i** beside it: how it is worked "
            "out, a worked example with real numbers, why it is taken, what it costs and where it misleads you.", "",
            "| Measure | Group | Better | What it asks |", "|---|---|---|---|"]
    for c in sorted(ready, key=lambda c: (c.group, c.name)):
        rows.append(f"| **{c.name}** | {c.group} | {c.better} | {c.answers} |")
    return rows


AFTER = {"kinds": ("The kinds of file, and what each one is for", kinds_table),
         "capability-kinds": ("Every method the lab can run as it stands", capability_table),
         "measures": ("Every measure a scorecard line can be", measures_table)}


def anchor(s):
    """The link a heading of this guide gets, the way Markdown makes it."""
    words = f"{s['number']}-{s['title']}".lower()
    return "".join(c for c in words.replace(" ", "-") if c.isalnum() or c == "-")


def document():
    """The guide, to read."""
    bad = gaps()
    lines = [
        "# Setting up an experiment by hand, step by step",
        "",
        "Generated by `./start.sh byhand`. Do not edit it by hand.",
        "",
        "This is the whole path from an empty lab to a finished experiment, in the order the work is done, "
        "using nothing but the forms on the screen. No file is edited, no command is needed and no agent is involved.",
        "",
        "It is generated because the owner's test of this lab is that an experiment can be built again by hand, "
        "exactly. That only holds if every part of an experiment has a form behind it, so the check below is run "
        "each time this file is written: every address named here must be served, every page named must exist, and "
        f"**every one of the {len(store.Experiment.model_fields)} fields of an experiment and "
        f"{len(store.Stage.model_fields)} fields of a stage** must be filled in by one of these steps or be one the "
        "lab writes itself.",
        "",
        f"**{'Nothing is missing' if not bad else str(len(bad)) + ' things are missing'}.**",
        "",
    ]
    if bad:
        lines += [*(f"- {b}" for b in bad), ""]
    lines += ["## The steps", "",
              "| | What you do | Where |", "|---|---|---|"]
    for s in STEPS:
        lines.append(f"| {s['number']} | [{s['title']}](#{anchor(s)}) | {SCREENS[s['where']]} |")
    lines.append("")
    lines += [f"To copy a design instead of typing it again, step {STEPS[-1]['number']} is the shortcut. Everything "
              "before it is the long way, and the long way is the one that has to work: a design can only be copied "
              "between experiments because each of its parts can be made in one.", "", "---", ""]
    for s in STEPS:
        lines += [f"## {s['number']}. {s['title']}", "",
                  f"**Where.** {SCREENS[s['where']]}", "",
                  f"**Why it is here.** {s['why']}", ""]
        for how in s["how"]:
            lines.append(f"- {how}")
        lines.append("")
        if s["fills"]:
            lines += [f"**What this fills in.** {', '.join('`' + f + '`' for f in s['fills'])}", ""]
        if s["routes"]:
            lines += ["**The addresses behind it.** " + ", ".join(f"`{r}`" for r in s["routes"]), ""]
        if s["pages"]:
            lines += ["**The pages.** " + ", ".join(f"`web/src/{p}`" for p in s["pages"]), ""]
        if s["after"]:
            title, build = AFTER[s["after"]]
            lines += [f"### {title}", "", *build(), ""]
    lines += ["---", "",
              "## What the lab fills in by itself",
              "",
              "No step sets these and none should. They are here so that nothing looks missing.",
              ""]
    for what in ("experiment", "stage"):
        model = dict(experiment=store.Experiment, stage=store.Stage)[what]
        for name in sorted(AUTOMATIC[what]):
            said = BECAUSE.get(f"{what}.{name}") or model.model_fields[name].description
            lines.append(f"- `{what}.{name}` — {said}")
    lines.append("")
    return "\n".join(lines) + "\n"


def values(e, name):
    """One field of a loaded experiment, as the words somebody would type into the form."""
    got = getattr(e, name, None)
    if got is None or got == [] or got == "":
        return None
    if isinstance(got, str):
        return got
    if isinstance(got, bool):
        return "yes" if got else "no"
    if isinstance(got, list) and got and isinstance(got[0], str):
        return ", ".join(got)
    return got


def recipe(key):
    """The same steps with one experiment's own answers in them, for its own folder."""
    e = store.load(key)
    lines = [f"# Setting this experiment up again by hand: {e.name}",
             "",
             f"Generated by `./start.sh byhand --like {e.id}`. Do not edit it by hand.",
             "",
             "The steps are the ones in `docs/guides/BY-HAND.md`. What is added here is this experiment's own answers, "
             "field by field, so that the same thing can be built again in an empty experiment without looking anything up.",
             "",
             "It lives in this experiment's own folder and never in the shared documentation, because what an "
             "experiment is about belongs to that experiment alone.",
             ""]
    # The claim that this can be done has to be checked against this experiment, not only against
    # the shape of an experiment. A value put in by editing a file would read fine here and could
    # not be typed back in, so every value is held against what its own form offers.
    if trouble := settable(e):
        lines += ["**Some of this cannot be typed back in.** Until these are sorted out, setting the experiment up "
                  "again by hand will not give the same thing:", "", *(f"- {x}" for x in trouble), ""]
    else:
        lines += ["**Everything below can be typed in.** Checked against the forms themselves: every property, every "
                  "connected file and every way of training named here is one the form offers, every file a "
                  "capability reads is one this experiment holds, and every capability and model a stage switches on "
                  "belongs to this experiment.", ""]
    # Which step each list of this experiment's own things belongs under, so the whole thing reads
    # as one walk through the steps rather than as a definition followed by appendices.
    own = {"3": files_of, "5": capabilities_of, "7": scorecard_of}
    for s in STEPS:
        mine = [f for f in s["fills"] if f.startswith("experiment.")]
        if not mine and not any(f.startswith("stage.") for f in s["fills"]) and s["number"] not in own:
            continue
        lines += [f"## {s['number']}. {s['title']}", "", f"**Where.** {SCREENS[s['where']]}", ""]
        for f in mine:
            got = values(e, f.split(".", 1)[1])
            if got is None:
                lines.append(f"- `{f}` — **nothing written yet**")
            elif isinstance(got, str):
                # Quoted, because what somebody wrote can itself contain headings and lists, and a
                # heading of theirs must not become a heading of this document.
                if "\n" in got:
                    lines += [f"- `{f}` —", "", *("  > " + x if x else "  >" for x in got.splitlines()), ""]
                else:
                    lines.append(f"- `{f}` — {got}")
            else:
                lines.append(f"- `{f}` —\n\n```json\n{json.dumps(jsonable(got), indent=1, ensure_ascii=False)}\n```\n")
        if any(f.startswith("stage.") for f in s["fills"]):
            lines += ["", "For each stage, in this order:", ""]
            for n, one in enumerate(e.stages, 1):
                lines.append(f"{n}. **{one.name}** — models {', '.join(one.models) or 'none'} · "
                             f"{'left as it is' if one.unchanged else 'changed'} · {one.precision} · "
                             f"practises on {one.practice or 'nothing'}, finally tested on {one.final or 'nothing'} · "
                             f"capabilities {', '.join(one.capabilities) or 'none'}")
                if one.goal:
                    lines.append(f"   - What it is for: {one.goal}")
                if one.result:
                    lines.append(f"   - What came of it: {one.result}")
                if one.tried:
                    kept = sum(1 for a in one.tried if a.outcome == "kept")
                    lines.append(f"   - {len(one.tried)} written down as tried, {kept} of them kept")
        if build := own.get(s["number"]):
            lines += build(e)
        lines.append("")
    return "\n".join(lines) + "\n", {s.id: s for s in e.stages}


def files_of(e):
    """Every file this experiment holds, as the choice to make for each on the Data tab."""
    out = ["**Add each of these, choosing the kind named here.** Papers and notes go on Documents instead.", "",
           "| What to choose | The file | What it is | Where it came from |", "|---|---|---|---|"]
    for r in e.resources:
        kind = resources.KINDS.get(r.kind, {}).get("name", r.kind)
        out.append(f"| {kind}{' · ' + r.split if r.split else ''} | `{r.path}` | {r.name} | {r.source or '—'} |")
    return out


def capabilities_of(e):
    """Every capability, with the answers to fill into each of the seven parts of its form."""
    out = [f"**{len(e.capabilities)} to add.** For each, press *Add a capability*, choose the method named, "
           "then fill in the parts below.", ""]
    for c in e.capabilities:
        about = capabilities.KINDS.get(c.kind, {})
        out += [f"### {c.name}", "",
                f"- Method: **{about.get('name', c.kind)}** (`{c.kind}`)",
                f"- What it should do here: {c.description or '—'}",
                f"- What you expect it to change: {c.expected or '—'}",
                f"- Where to find it: {', '.join(c.families) or '—'}"]
        if c.uses:
            out.append("- Files it reads: " + ", ".join(f"*{k}* → `{v}`" for k, v in c.uses.items()))
        if c.settings:
            out.append("- Properties: " + ", ".join(f"{k} = `{v}`" for k, v in c.settings.items()))
        if c.extras:
            out.append(f"- Your own additions, {len(c.extras)} of them:")
            for x in c.extras:
                out.append(f"  - *{x.type}*, {'the model reads it' if x.to == 'model' else 'a note for people'} — "
                           f"**{x.name}**: {x.value}")
        if c.training:
            out.append("- Also taught to the model, with **" + c.training.pipeline + "**: "
                       + ", ".join(f"{k} = `{v}`" for k, v in (c.training.values or {}).items()))
            if c.training.why:
                out.append(f"  - Why: {c.training.why}")
        for limit in c.limits:
            out.append(f"- Kept apart: {limit.says} {limit.about} {', '.join(limit.values)} — {limit.why}")
        out.append("")
    return out


def scorecard_of(e):
    """Every line of the scorecard, as the choices to make for each."""
    goals = [x for x in e.scorecard if x.role == "goal"]
    out = [f"**{len(e.scorecard)} {'line' if len(e.scorecard) == 1 else 'lines'}, {len(goals)} of them "
           f"{'a goal' if len(goals) == 1 else 'goals'}.** Add each one with *Another measurement…*.", "",
           "| Line | Measure | Goal or information | Has to reach | Lower is better |", "|---|---|---|---|---|"]
    for line in e.scorecard:
        out.append(f"| {line.name} | `{line.metric}` | {line.role} | "
                   f"{line.target if line.target is not None else '—'} | {'yes' if line.lower else 'no'} |")
    return out


def jsonable(got):
    """Pydantic parts written out the way the form takes them."""
    if isinstance(got, list):
        return [jsonable(x) for x in got]
    if hasattr(got, "model_dump"):
        return got.model_dump()
    return got


def rebuild(source, keep=False):
    """Build a copy of one experiment by walking these steps, and say what did not survive.

    This is the owner's own test, carried out rather than asserted: sit in front of an empty
    experiment and build the same thing again, using nothing but what the forms offer. Every write
    here goes through the address a form calls, so anything refused here cannot be done on the
    screen either.

    What it does not copy, on purpose: anything that was measured. A result, a model, a test, a note
    and an attempt all stay where they were earned. What is compared is the design.

    Returns (the id of the copy, what is the same, what differs, what the forms refused). Unless
    `keep`, the copy is removed again, and only the copy — nothing else is ever deleted.
    """
    import shutil

    from fastapi.testclient import TestClient

    from .api import app

    client = TestClient(app)
    old = store.load(source)
    refused, made = [], None

    def sent(how, path, body=None, **more):
        answer = getattr(client, how)(path, **(dict(json=body) if body is not None else {}), **more)
        if answer.status_code != 200:
            refused.append(f"{how.upper()} {path}: {answer.text[:200]}")
        return answer

    try:
        # Step 1, then step 2: what it is and what it is trying to prove.
        made = sent("post", "/api/experiments", dict(
            name=f"Built by hand from {old.id}", goal=old.goal, description=old.description,
            question=old.question, expectation=old.expectation, models=old.models,
            optimizations=old.optimizations, task=old.task.model_dump(),
            success=old.success.model_dump(), wanted=[w.model_dump() for w in old.wanted],
            local_only=old.local_only)).json()["experiment"]["id"]
        sent("patch", f"/api/experiments/{made}", dict(
            objective=old.objective, status=old.status,
            constraints=[x.model_dump() for x in old.constraints],
            tradeoffs=[x.model_dump() for x in old.tradeoffs]))

        # Step 3: the files, through the path the Data tab uses. The bytes are sent, each one is
        # said to be of a kind, and the lab checks it before it joins.
        home, token, chosen = store.folder(source), "", []
        for res in old.resources:
            whole = home / res.path
            if not whole.exists():
                refused.append(f"{res.path} is registered and is not on disk")
                continue
            answer = sent("post", f"/api/experiments/{made}/uploads?name={whole.name}"
                          + (f"&token={token}" if token else ""), content=whole.read_bytes())
            if answer.status_code != 200:
                continue
            token = answer.json().get("token") or token
            taken = {c["id"] for c in chosen}
            ident = next((f["id"] for f in answer.json().get("files") or [] if f["id"] not in taken), None)
            if ident is None:
                refused.append(f"{res.path} was sent and nothing was offered to add")
                continue
            chosen.append(dict(id=ident, kind=res.kind, split=res.split, title=res.name, about=[]))
        if chosen:
            sent("post", f"/api/experiments/{made}/uploads/{token}",
                 dict(files=chosen, source=old.resources[0].source, vouched="the owner"))

        # Step 4: how a question is asked and an answer marked.
        sent("patch", f"/api/experiments/{made}", dict(task=old.task.model_dump(), plugin=old.plugin))

        # Step 5: the capabilities. A file is chosen by which file it is, not by an id, because an
        # id is made from a file's name the first time it joins and then frozen, so the same file
        # can carry a different id in a copy. On the screen that choice is a drop-down.
        where, instead = {r.id: r.path for r in old.resources}, {}
        for c in old.capabilities:
            if sent("post", f"/api/experiments/{made}/capabilities", dict(kind=c.kind, name=c.name)).status_code != 200:
                continue
            ident = store.load(made).capabilities[-1].id
            instead[c.id] = ident  # A copy makes its own, from the name; a stage has to point at the new one.
            by_path = {r.path: r.id for r in store.load(made).resources}
            body = c.model_dump(exclude={"id", "kind"})
            body["uses"] = {role: by_path.get(where.get(rid), rid) for role, rid in c.uses.items()}
            sent("patch", f"/api/experiments/{made}/capabilities/{ident}", body)

        # Step 7: the scorecard.
        sent("patch", f"/api/experiments/{made}", dict(scorecard=[x.model_dump() for x in old.scorecard]))

        # Step 8: the stages, added first so that one can be read against another.
        mapping = {}
        for s in old.stages:
            if sent("post", f"/api/experiments/{made}/stages", dict(start="empty", name=s.name)).status_code == 200:
                mapping[s.id] = store.load(made).stages[-1].id
        for s in old.stages:
            if s.id not in mapping:
                continue
            body = s.model_dump(exclude={"id", "jobs", "done", "tried", "result", "failed", "makes"})
            body["compare"] = mapping.get(s.compare) if s.compare else None
            # Which capabilities this stage switches on. On the screen they are tick boxes of this
            # experiment's own capabilities, so they are chosen again rather than carried by id.
            body["capabilities"] = [instead.get(k, k) for k in s.capabilities]
            sent("patch", f"/api/experiments/{made}/stages/{mapping[s.id]}", body)

        return (made, *compared(old, store.load(made)), refused)
    finally:
        if made and not keep:
            shutil.rmtree(store.folder(made), ignore_errors=True)


def compared(old, new):
    """(what is the same, what differs) between two experiments, by what defines the design."""
    same, differs = [], []
    here = {r.id: r.path for r in old.resources}
    there = {r.id: r.path for r in new.resources}

    def shown(c, paths):
        """A capability with its files named by which file they are, not by an id a copy cannot keep,
        and without its own id, which is made from its name and is referenced by nothing else."""
        got = c.model_dump(exclude={"id"})
        got["uses"] = {role: paths.get(rid, rid) for role, rid in c.uses.items()}
        return got

    named = ({c.id: c.name for c in old.capabilities}, {c.id: c.name for c in new.capabilities})

    def shaped(s, names):
        """A stage without the ids a copy cannot keep: its own, the stage it is read against, and
        the capabilities it switches on, which are compared by what they are called instead."""
        got = {k: v for k, v in s.model_dump().items()
               if k not in ("id", "jobs", "done", "tried", "result", "failed", "makes", "compare")}
        got["capabilities"] = [names.get(k, k) for k in s.capabilities]
        return got

    rows = [(f, getattr(old, f), getattr(new, f)) for f in
            ("goal", "description", "question", "expectation", "objective", "local_only", "status",
             "models", "optimizations")]
    rows += [
        ("allowed", sorted(old.allowed), sorted(new.allowed)),
        ("how answers are marked", old.task.model_dump(), new.task.model_dump()),
        ("what counts as success", old.success.model_dump(), new.success.model_dump()),
        ("what it works inside", [x.model_dump() for x in old.constraints], [x.model_dump() for x in new.constraints]),
        ("what it gives up", [x.model_dump() for x in old.tradeoffs], [x.model_dump() for x in new.tradeoffs]),
        ("what is still wanted", [x.model_dump() for x in old.wanted], [x.model_dump() for x in new.wanted]),
        ("the scorecard", [x.model_dump() for x in old.scorecard], [x.model_dump() for x in new.scorecard]),
        ("the capabilities", [shown(c, here) for c in old.capabilities], [shown(c, there) for c in new.capabilities]),
        ("the files and their kinds", sorted((r.kind, r.path, r.split) for r in old.resources),
         sorted((r.kind, r.path, r.split) for r in new.resources)),
        ("the contents of every file", sorted(r.sha256 for r in old.resources), sorted(r.sha256 for r in new.resources)),
        ("the stages", [shaped(s, named[0]) for s in old.stages], [shaped(s, named[1]) for s in new.stages]),
    ]
    for name, a, b in rows:
        (same if a == b else differs).append(name)
    return same, differs


def main():
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--check", action="store_true", help="fail when the guide is out of date or a step is not backed up")
    p.add_argument("--like", metavar="KEY", help="write one experiment's own answers into its own folder")
    p.add_argument("--rebuild", metavar="KEY", help="build a copy of one experiment through the forms and say what did not survive")
    p.add_argument("--keep", action="store_true", help="with --rebuild, leave the copy in place to look at")
    args = p.parse_args()
    if args.rebuild:
        made, same, differs, refused = rebuild(args.rebuild, keep=args.keep)
        print(f"Built {made} from {args.rebuild} through the addresses the forms call.\n")
        print(f"The same, field for field ({len(same)}): {', '.join(same)}")
        print(f"Different ({len(differs) or 'nothing'})" + (f": {', '.join(differs)}" if differs else ""))
        if refused:
            print(f"\n{len(refused)} things the forms could not do:")
            for r in refused:
                print("  -", r)
        else:
            print("\nNothing was refused.")
        print(f"\n{made} " + ("is still there." if args.keep else "has been removed."))
        return 1 if refused else 0
    if args.like:
        text, _ = recipe(args.like)
        where = store.folder(args.like) / "SET-UP-AGAIN.md"
        where.write_text(text, "utf8")
        print(f"Written: {where}")
        return 0
    bad = gaps()
    want = document()
    if args.check:
        if FILE.read_text("utf8") != want:
            print(f"{FILE.relative_to(ROOT)} is out of date. Run ./start.sh byhand")
            return 1
        if bad:
            print("\n".join(bad))
            return 1
        print(f"{len(STEPS)} steps, every address served, every field reachable.")
        return 0
    FILE.write_text(want, "utf8")
    for b in bad:
        print(b)
    print(f"{len(STEPS)} steps written to {FILE.relative_to(ROOT)}. "
          f"{len(bad)} things a person cannot do by hand." if bad else
          f"{len(STEPS)} steps written to {FILE.relative_to(ROOT)}. Every part of an experiment can be built by hand.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
