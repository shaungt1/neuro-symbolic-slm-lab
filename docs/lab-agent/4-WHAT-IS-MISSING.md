# 4. What has no address yet

"Everything should be accessible with APIs" was the request. This is the list of what is not, from the two maps and from every command of `./start.sh`.

## 4.1 The screen

662 of the 1,158 controls change only what you see. 590 open or close something, choose a tab, filter a list, or edit a row of a form that is not saved yet. 72 open another page, often with something filled in.

These places exist only in the browser. No program can read or set them:

| What is kept in the browser | Where |
|---|---|
| The open page, the open experiment, the model in the Visualizer | `App.tsx` |
| The open tab, capability, stage and step of a stage | `Experiments.tsx`, `Capabilities.tsx`, `Stages.tsx` |
| The open conversation, the open question list, and the models and settings chosen for a chat | `Chat.tsx`, `Bulk.tsx`, `App.tsx` |
| A pipeline or a test that is being set up and not started | `Pipelines.tsx`, `TestSetup.tsx`, `Tests.tsx` |
| A changed layer plan in the Visualizer that is not saved | `Visualizer.tsx` |
| Everything typed into a form before **Save** | every form |
| Filters of the library and the data list | `Library.tsx`, `LibraryUse.tsx`, `Files.tsx` |
| The name you sign answers with | `Files.tsx`, `TestDetail.tsx` |

**What closes it:** one new part, the screen line. The page tells the agent where you are. The agent can ask the page to open a place, point at a part, or fill a form that you then read and save. It never presses a button that changes something: for that it uses the address, which asks you first. The details are in [6.5](6-DESIGN.md).

## 4.2 Addresses without an explanation

92 addresses have none. The ones that change, remove, start or send something matter most, because a wrong guess does harm there. There are 31 of those, all marked "**no**" in [3. Every address](3-EVERY-ADDRESS.md):

| Area | What has to be explained |
|---|---|
| Data of an experiment | Adding checked uploads, writing, changing and removing a file, scripts, bringing in a table, returning a review sheet |
| Question lists | Making one from a set, its settings, run, stop, remove |
| The library | Saving, using and removing cards, the inbox, importing |
| Pipelines and tests | Stopping a job, saved settings, naming a test |
| Models | Notes, the viewer, asking about the checks, searching Hugging Face |
| The assistant | Asking it |

The way to write them exists: text beside the code, and a test that fails when a finished area has an address without words (`lab/apiguide.py`, `tests/test_apiguide.py`).

## 4.3 Requests that accept anything

Six addresses take a form that is not described: changing a file, writing a script, running a script, reading the files again, and writing down or changing an attempt. An agent cannot see which fields exist, and a wrong field is found late or not at all. Each needs a described form, like the others have.

## 4.4 Commands that have no address

Every command of `./start.sh`, compared with the addresses:

| Command | In the lab by address? | For the agent |
|---|---|---|
| `quality`, `explore`, `verdict`, `grade`, `pipeline`, `folders`, `originals`, `compress`, `passport`, `search`, `download`, `import` | Yes, as an address or as a pipeline | Nothing to do |
| `experiment list, create, show, add, capability, design, brief, reseal, backup, kinds` | Yes | Nothing to do |
| `experiment restore` | Yes | Only for the person |
| `experiment plugin` (writes the program that asks and marks) | **No** | Add an address, with the level "code" |
| `benchmark run`, `answers`, `compare` | Yes | Nothing to do |
| `benchmark rescore` (marks old answers again after the marking changed) | **No** | Add it as a pipeline |
| `library audit, check, add, plan, import, brief, inbox` | Yes | Nothing to do |
| `library note, tried, done` | Partly: only a verdict can be written on a card | Add one address for a note on a card |
| `catalogue find, show, list` | Yes | Nothing to do |
| `judge` and its exam | Yes | Nothing to do |
| `data` (prepares the data of the first experiments) | No | Not needed. It belongs to single experiments |
| `cloud check` and a run on a rented computer | Yes | The check asks. Starting one stays with the person |
| `status` | Partly: jobs, loaded models and the computer have addresses | Nothing to do |
| `check` (all tests), `screens`, `byhand`, `manual`, `audit`, `parts` | No | Not for the onboard agent. They look after the program itself, which is the work of an agent in the editor |
| `setup`, `all`, `api`, `ui`, `stop` | No, on purpose | The agent must not be able to stop or replace the program it runs in |

## 4.5 Things no part of the lab does yet

| Missing | Why the agent needs it |
|---|---|
| Undo | Removed files, chats and library cards go to a trash folder. Notes, scripts, saved pipeline settings and question lists are deleted for good, and a changed experiment has no earlier version to return to |
| A list of who did what | The history of an experiment is put together from its records. It does not say whether a person or an agent did it |
| Search inside one experiment | `/api/search` looks through all experiments. The agent may see only the open one |
| A short form of an experiment for reading | The full answer holds everything a page shows. The agent needs a few lines first and the rest on request |
| Templates for pipelines and whole pieces of work | See [8](8-BUILDING-AND-TEMPLATES.md) |

## 4.6 A fault that was found on the way

**An experiment that holds its own code cannot be brought back from its saved zip.** Export puts the files of `extensions/`, `plugins/` and `scripts/` into the zip. Bringing it back refuses every `.py` file, and with it the whole zip. This was tried with a new experiment in a throwaway folder: export worked, and bringing it back answered "`.py` files are not accepted". It should be fixed on its own, before the agent relies on backups. The safe way is to bring it back with the code switched off until you have looked at it.

## 4.7 Gap check of this part

| Question | Answer |
|---|---|
| Is every control on the list? | Every control that the older audit of the lab knows is on it, except two that are not controls: a progress bar and a shared building block. The new map also has links and the yes-buttons of questions |
| Is every address that changes something reached by a control? | Yes, when a page uses it. Eight addresses are used by no page. They are named in [3. Every address](3-EVERY-ADDRESS.md) |
| Can the map be wrong? | In two known ways. When one helper does two things, such as "stop" and "start again", both addresses are listed for both buttons. And nine controls could not be followed by the program and were read by hand. They are marked |
| Does the map stay true? | Only when the program is run again after a change. No test asks for it yet. That belongs to step 2 of the [order of work](9-ORDER-AND-GAP-CHECK.md) |
| What was not tried? | No button was pressed for this map. It says what the code does, not that each button works |
