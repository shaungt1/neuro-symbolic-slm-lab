# The lab for agents and scripts

<!-- Written by ./start.sh manual from the routes in lab/routes/. Change the words there, not this file. -->

This is for an agent or a script that works with the lab while it is running. The lab listens on this computer only,
at `http://127.0.0.1:8000`, or at the port in `LAB_API_PORT`. Everything goes in and comes out as JSON.

- `{key}` is the id of an experiment, such as `EXP-001`.
- A field that is not in the table of a request is refused, so a spelling mistake in what you send is never lost in silence.
- **422** means that something in the request is wrong, and `detail` says what. **404** means that it is not there. **409** means that it cannot be done now.
- "The experiment" as an answer is everything its page shows. The definition itself is under `experiment`.
- Use these addresses, or `./start.sh experiment`, and do not edit `experiment.yaml` by hand. Every change is checked before it is kept.
- The running lab gives the same description to programs at `/openapi.json`.

## Capabilities

What an experiment adds to a model. Look at what is offered, add one, change it, and see whether it is ready.

### Read what can be added

`GET /api/framework`

Families, templates and methods, and every kind that can be added, with what runs it.

`kinds` is the list to choose from. In each, `needs` are the files it reads, `settings` what can be set, and `provider`
which program runs it. `trains` are the ways to teach a capability to a model, with their settings.

| In the address | What it is |
|---|---|
| `experiment` | The id of an experiment. Its own methods are then offered too. |

### Find a method that could run an idea

`GET /api/framework/recommend`

Up to five kinds that the lab can run, the best first. `why` says why each was named. They are compared by
words and by the three ids. No model is asked.

| In the address | What it is |
|---|---|
| `template` | The id of a template: what sort of work it does. |
| `method` | The id of a method: how it is applied. |
| `family` | The id of a family. |
| `words` | The idea in your own words. |
| `experiment` | The id of an experiment. Its own methods are then offered too. |

### See the state of every capability

`GET /api/experiments/{key}/cards`

Each capability of an experiment as a card: what runs it, its files, models and stages, and whether it is ready.

`state` is `blocked` when something is missing, `code` when no program runs it yet, `training` when it is done in a
stage, `ready`, or `tested` when a finished test used it. `why` names what is missing. `pool` is what other experiments offer.

### Add a capability

`POST /api/experiments/{key}/capabilities/new`

Adds it to this experiment only. Nothing runs. It is refused whole when a file, a setting or a limit does not fit.

Gives back the experiment, and the id of the new capability as `added`.

| Field | Kind | What it is |
|---|---|---|
| `kind` | text | The id of a kind from the framework. Empty makes a method of this experiment's own. |
| `template` | text | Only without a kind: the id of a template, which decides what sort of method is made. |
| `name` (needed) | text | What a person calls it. |
| `description` | text | What it does in this experiment. |
| `expected` | text | What should be better with it. Written before it is measured. |
| `settings` | object | The settings of its method, by name. `settings` of its kind in the framework lists them. |
| `uses` | object | The files it reads: the role, then the id of a file of this experiment. `needs` of its kind lists the roles. |
| `families` | list of text | The ids of its families. Empty means those of its method. |
| `extras` | list of Extra | Parts you added that its method does not ask for. |
| `limits` | list of Limit | What it must not, or must, be combined with. |
| `training` | Change or nothing | How it is also taught to the model. Capabilities of one stage share one training run. |

```json
{
 "description": "Works out from the records whether the rules allow it.",
 "kind": "symbolic_executor",
 "limits": [
  {
   "about": "written",
   "why": "The rules are those of this year."
  }
 ],
 "name": "Who may drive",
 "uses": {
  "rules": "rules"
 }
}
```

| Field of Extra | Kind | What it is |
|---|---|---|
| `id` (needed) | text | A short name of your choice, used once in this capability. |
| `type` (needed) | `field` or `resource` or `rule` or `step` or `metric` | What kind of part it is: a fact, a file, a rule, a step or a measurement. |
| `name` (needed) | text | What a person calls it. |
| `value` | text | Its text. For a resource, the id of a file of this experiment. For a metric, the measurement. |
| `to` | `model` or `note` | `model` writes it into every question, so the model reads it. `note` only records it. |

| Field of Limit | Kind | What it is |
|---|---|---|
| `about` (needed) | `training` or `model` or `capability` or `written` | What the limit is about. `written` is a limit in your own words, which a person reads and no code checks. |
| `says` | `only` or `never` or `needs` | `only` with these, `never` with these, or `needs` these. Only another capability can be needed. |
| `values` | list of text | The ids it names: pipelines, models or capabilities. A written limit has none. |
| `why` | text | The reason. It is shown when the limit stops something. |

| Field of Change | Kind | What it is |
|---|---|---|
| `pipeline` (needed) | text | The id of the pipeline, such as `qlora`. |
| `values` | object | Its settings by name. A setting that is left out keeps its default. |
| `why` | text | Why this was chosen. |

### Change a capability

`PATCH /api/experiments/{key}/capabilities/{ident}`

Send only what changes. A list or an object that is sent replaces the old one as a whole.

What it runs on cannot be swapped: add a new one and remove this one. When the owner shared it, the pool follows.
Gives back the experiment.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a capability of this experiment. |

| Field | Kind | What it is |
|---|---|---|
| `name` | text | What a person calls it. |
| `description` | text | What it does in this experiment. |
| `expected` | text | What should be better with it. Written before it is measured. |
| `settings` | object | The settings of its method, by name. `settings` of its kind in the framework lists them. |
| `uses` | object | The files it reads: the role, then the id of a file of this experiment. `needs` of its kind lists the roles. |
| `families` | list of text | The ids of its families. Empty means those of its method. |
| `extras` | list of Extra | Parts you added that its method does not ask for. |
| `limits` | list of Limit | What it must not, or must, be combined with. |
| `training` | Change or nothing | How it is also taught to the model. Capabilities of one stage share one training run. |

| Field of Extra | Kind | What it is |
|---|---|---|
| `id` (needed) | text | A short name of your choice, used once in this capability. |
| `type` (needed) | `field` or `resource` or `rule` or `step` or `metric` | What kind of part it is: a fact, a file, a rule, a step or a measurement. |
| `name` (needed) | text | What a person calls it. |
| `value` | text | Its text. For a resource, the id of a file of this experiment. For a metric, the measurement. |
| `to` | `model` or `note` | `model` writes it into every question, so the model reads it. `note` only records it. |

| Field of Limit | Kind | What it is |
|---|---|---|
| `about` (needed) | `training` or `model` or `capability` or `written` | What the limit is about. `written` is a limit in your own words, which a person reads and no code checks. |
| `says` | `only` or `never` or `needs` | `only` with these, `never` with these, or `needs` these. Only another capability can be needed. |
| `values` | list of text | The ids it names: pipelines, models or capabilities. A written limit has none. |
| `why` | text | The reason. It is shown when the limit stops something. |

| Field of Change | Kind | What it is |
|---|---|---|
| `pipeline` (needed) | text | The id of the pipeline, such as `qlora`. |
| `values` | object | Its settings by name. A setting that is left out keeps its default. |
| `why` | text | Why this was chosen. |

### Remove a capability

`DELETE /api/experiments/{key}/capabilities/{ident}`

Takes it out of the experiment and out of its open stages. Its files stay. It is refused while a finished stage
uses it, or while another capability can only work with it. Gives back the experiment.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a capability of this experiment. |

### Add one with default settings, or copy one

`POST /api/experiments/{key}/capabilities`

A new one from the list, or a copy from another experiment. To fill in everything at once, use *Add a capability*.

Gives back the experiment.

| Field | Kind | What it is |
|---|---|---|
| `kind` | text | The id of a kind from the framework, for a new one with its default settings. |
| `name` | text | What a person calls it. Empty takes the name of its kind. |
| `source` | text | For a copy: the id of the experiment it comes from. |
| `capability` | text | For a copy: its id there. |

## Trying a capability without a model

These run only the code of a capability. They show that it works. They do not show that it helps a model.

### See what the capabilities add to a question

`GET /api/experiments/{key}/trial/{rid}`

Runs the code of every capability over the whole set, and shows one question with and without them.

`alone` and `sent` are the two versions of that question. In `capabilities`, `verdict` says in words whether each one works,
and `alone` counts how often its code is right by itself, where that can be told. A capability that cannot run is under `idle`.

| In the address | What it is |
|---|---|
| `rid` (needed) | The id of a question set. A final test is refused. |
| `number` | Which question to show, counted from 0. |

### Test the checker itself

`GET /api/experiments/{key}/capabilities/{ident}/exam`

Gives a capability that checks answers a file of answers with known faults. It must stop those and accept the right ones.

`accepted` of `good` right answers passed, `stopped` of `broken` wrong ones were caught, and `named` of them for the right
reason. `rows` holds each one. Questions of a final test are never used.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a capability of this experiment. |

### Ask what would change the decision

`POST /api/experiments/{key}/capabilities/{ident}/what-if`

Lets the rules decide one question twice: with the records as they are, and with some facts changed.

Needs a capability in which rules decide. Nothing is saved. `before` and `after` are the two decisions, and `changed`
says whether they differ.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a capability of this experiment. |

| Field | Kind | What it is |
|---|---|---|
| `questions` (needed) | text | The id of a question set that has records behind it. A final test is refused. |
| `number` | whole number | Which question, counted from 0. |
| `changes` | list of Fact | The facts to change. Only a value that is already there can be changed. |

```json
{
 "changes": [
  {
   "path": "driver.years",
   "value": 1
  }
 ],
 "number": 0,
 "questions": "practice"
}
```

| Field of Fact | Kind | What it is |
|---|---|---|
| `path` (needed) | text | Where the value stands in the records, with dots, such as `driver.years` or `trips.0.town`. |
| `value` | anything | The value it gets for this one try. |

## Capabilities for every experiment

The pool holds capabilities that the owner switched on for every experiment. An agent reads the pool and takes from it. Only the owner puts something in or takes it back.

### List what every experiment may use

`GET /api/pool`

Every capability the owner switched on for every experiment, with its settings and where it came from. It holds no files.

### Take a capability from the pool

`POST /api/experiments/{key}/pool/{ident}`

Copies it into this experiment. Connect files of this experiment afterwards, with a change to `uses`.

Gives back the experiment, and the id of the copy as `added`.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of an entry of the pool. `GET /api/pool` lists them. |

### Share a capability or take it back

`PUT /api/experiments/{key}/capabilities/{ident}/shared`

The switch on a card. **Only the owner uses it. An agent never does.**

Its method, wording, settings and limits are offered. Files, records and results stay in the experiment. Gives back the cards.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a capability of this experiment. |

| Field | Kind | What it is |
|---|---|---|
| `on` (needed) | true or false | true offers it to every experiment. false takes it back. |

### Take an entry out of the pool

`DELETE /api/pool/{ident}`

**Only the owner does this. An agent never does.** Experiments that already took it keep their copy. Gives back what is left.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of an entry of the pool. `GET /api/pool` lists them. |

## Knowledge graphs

Draw a graph, change one, or make one for every question from the records behind it.

### Read a graph

`GET /api/experiments/{key}/graphs/{name}`

Its `nodes` and `edges`, ready to be drawn.

| In the address | What it is |
|---|---|
| `name` (needed) | The id of a graph. `graphs` of the experiment lists them. |
| `case` | Which question, when there is a graph for each. Empty opens the first. |

### Open a graph to change it

`GET /api/experiments/{key}/graphs/{rid}/edit`

Its `nodes` and `edges` as they are stored, the questions in `cases`, and what the ontologies of this experiment allow.

| In the address | What it is |
|---|---|
| `rid` (needed) | The id of a graph file of this experiment. |
| `case` | Which question, when the file holds a graph for each. Empty opens the first. |

### Save a graph

`PUT /api/experiments/{key}/graphs`

Writes a new graph, or the changed form of one. The whole graph is sent. The old file goes to the trash folder.

A graph with a fault is refused, and every fault is named. Gives back the experiment, and the id of the file as `saved`.

| Field | Kind | What it is |
|---|---|---|
| `nodes` (needed) | list of object | The things. Each needs `id`, `label` and `kind`, and may hold more. |
| `edges` (needed) | list of object | The links. Each needs `source`, `relation` and `target`. The two ends are ids of things. |
| `id` | text | The file to change. Empty makes a new one. |
| `case` | text | Which question, when the file holds a graph for each. |
| `name` | text | The name of a new graph. |
| `ontology` | text | The id of an ontology file. The graph is refused when it does not fit. |

```json
{
 "edges": [
  {
   "relation": "DROVE_TO",
   "source": "anna",
   "target": "ly"
  }
 ],
 "name": "Towns",
 "nodes": [
  {
   "id": "anna",
   "kind": "Driver",
   "label": "Anna"
  },
  {
   "id": "ly",
   "kind": "Town",
   "label": "Lyon"
  }
 ]
}
```

### Propose how records become graphs

`GET /api/experiments/{key}/files/{rid}/graph-map`

A first map, worked out from the records: a value that names a row elsewhere becomes a link. Read it and correct it.

`things` and `links` can be sent to *Make a graph for every question*. `fields` lists what each part of a record holds.

| In the address | What it is |
|---|---|
| `rid` (needed) | The id of a question set that has records behind it. |

### Make a graph for every question

`POST /api/experiments/{key}/graphs/generate`

Builds one graph for each question from the records behind it, and keeps them in one new file.

Gives back the experiment, the id of the file as `saved`, and how many graphs it holds as `graphs_made`.

| Field | Kind | What it is |
|---|---|---|
| `questions` (needed) | list of text | The ids of question sets that have records behind them. |
| `things` (needed) | list of Thing | Which parts of a record become things. |
| `links` | list of Link | Which things are linked. |
| `name` | text | The name of the new file. |
| `ontology` | text | The id of an ontology file. A graph that does not fit is refused. |
| `preview` | true or false | true gives back the graph of the first question and saves nothing. |

```json
{
 "links": [
  {
   "left": "town",
   "relation": "WENT_TO",
   "right": "ref",
   "source": "Trip",
   "target": "Town"
  }
 ],
 "preview": true,
 "questions": [
  "practice"
 ],
 "things": [
  {
   "id": "ref",
   "kind": "Trip",
   "label": "ref",
   "place": "trips"
  },
  {
   "id": "ref",
   "kind": "Town",
   "label": "name",
   "place": "towns"
  }
 ]
}
```

| Field of Thing | Kind | What it is |
|---|---|---|
| `place` (needed) | text | The part of a record that holds these things. |
| `kind` (needed) | text | What they are called in the graph, such as `Town`. |
| `id` (needed) | text | The field that names each one. Two rows with the same value are one thing. |
| `label` (needed) | text | The field that is shown. |

| Field of Link | Kind | What it is |
|---|---|---|
| `source` (needed) | text | The kind of thing the link starts at. |
| `relation` (needed) | text | The name of the link. |
| `target` (needed) | text | The kind of thing it goes to. |
| `left` | text | A field of the first thing. The link is made where it equals `right`. Empty links all of them. |
| `right` | text | The field of the second thing. Empty means the same field as `left`. |

### Build a graph from two tables

`POST /api/experiments/{key}/graphs`

Joins a table of things and a table of links into one new graph file. Gives back the experiment.

| Field | Kind | What it is |
|---|---|---|
| `things` (needed) | text | The id of a table with the columns id, label and kind. |
| `links` (needed) | text | The id of a table with the columns source, relation and target. |
| `ontology` | text or nothing | The id of an ontology file. The graph is refused when it does not fit. |
| `name` (needed) | text | The name of the new graph. |

## Methods of your own

A design is a method that one experiment defined for itself. Two shapes run with no code. The others get a Python file to fill in.

### Read what a design is made of

`GET /api/shapes`

What an engineer picks from when defining a capability: the shape, the family, the place.

`runs` says whether the lab can run a shape without any code.

### Start a design

`POST /api/experiments/{key}/designs`

Begin a capability of this experiment's own, pre-filled or empty. Nothing else can see it.

The new design is the last one under `experiment.designs` in the answer. Add a capability with its id as `kind` to use it.

| Field | Kind | What it is |
|---|---|---|
| `source` | text | The id of a described method, from `GET /api/catalogue`. It fills in the design. |
| `shape` | text | Instead of a source: the shape of an empty design. |
| `name` | text | The name of an empty design. |

```json
{
 "name": "House style",
 "shape": "context-provider"
}
```

### Change a design

`PATCH /api/experiments/{key}/designs/{ident}`

Edit one. Send only what changes. Its id never changes, because capabilities already added point at it by id.

Gives back the experiment.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a design of this experiment. |

| Field | Kind | What it is |
|---|---|---|
| `name` | text | What a person calls it. |
| `shape` | text | What sort of thing it is. `shapes` lists them, and says which run with no code. |
| `family` | text | The family of methods it belongs to. `families` of the shapes lists them. |
| `place` | text | Where on the model it acts. `places` of the shapes lists them. |
| `stage` | text | When it runs. `stages` of the shapes lists them. |
| `source` | text | The described method it started from. |
| `simple` | text | What it is, for somebody without technical knowledge. |
| `what` | text | What it is, exactly. |
| `how` | text | How it works, step by step. |
| `why` | text | Why it should help. |
| `example` | text | One example. |
| `limits` | text | Where it fails. |
| `cost` | text | What it costs in time, memory and model calls. |
| `proof` | text | How you would know that it helps. |
| `properties` | list of Property | The choices somebody can make about it. Each becomes a setting. |
| `slots` | list of Slot | The files it reads. |
| `measures` | list of text | The names of the numbers you want out of it. |

| Field of Property | Kind | What it is |
|---|---|---|
| `name` (needed) | text | Its name in the code: small letters, digits and underscores. |
| `label` (needed) | text | What the form calls it. |
| `kind` | `text` or `number` or `choice` or `flag` | What it holds. A `flag` is on or off. |
| `value` | anything | The value it starts with. |
| `options` | list of text | What can be chosen. A `choice` needs at least one. |
| `low` | number or nothing | The smallest number allowed. |
| `high` | number or nothing | The largest number allowed. |
| `help` | text | One or two sentences that explain it. |

| Field of Slot | Kind | What it is |
|---|---|---|
| `role` (needed) | text | Its name in the code, and in `uses` of a capability. |
| `label` (needed) | text | What the form calls it. |
| `kind` (needed) | text | The kind of file. `files` of the shapes lists them. |
| `many` | true or false | Several files can be given at once. |
| `required` | true or false | The capability is not ready without it. |
| `why` | text | What the file is for. |

### Remove a design

`DELETE /api/experiments/{key}/designs/{ident}`

Refused while a capability uses it. A program already written for it stays. Gives back the experiment.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a design of this experiment. |

### Write the program to fill in

`POST /api/experiments/{key}/designs/{ident}/starter`

Write the Python file for a shape the lab cannot run on its own, ready to be filled in.

A file that is already there is never written over. `wrote` is where it is, and `view` is the experiment.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a design of this experiment. |

### List the shared designs

`GET /api/shared`

Every capability an owner handed to the whole lab, and any template that would not load.

### Share a design

`POST /api/experiments/{key}/designs/{ident}/share`

Hand a capability this experiment defined to every experiment. **Only the owner does this. An agent never does.**

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a design of this experiment. |

### Take a shared design back

`DELETE /api/shared/{ident}`

Take a shared capability back out of the lab. Experiments that hold one keep working. **Only the owner does this. An agent never does.**

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of a shared design. |

## Drafts by the connected assistant

The assistant fills in a form for a person to read. Nothing is saved.

### Ask the assistant for a draft

`POST /api/experiments/{key}/draft`

Sends your words to the assistant that is connected in the settings, which can cost money. Nothing is saved.

A draft is not checked knowledge. Read it, correct it, and then save it with the address for that kind of thing.

| Field | Kind | What it is |
|---|---|---|
| `what` (needed) | `capability` or `graph` or `file` | What to draft. |
| `words` (needed) | text | What you want, or the text a graph is drawn from. |
| `attached` | list of text | The ids of documents of this experiment that the assistant reads. |
| `kind` | text | Only for a file: the kind of file, such as `rules` or `ontology`. |
| `ontology` | text | Only for a graph: the id of an ontology file. Only its kinds and links are used. |

## An experiment itself

Make one, read it, and change what it is for. Everything else in this reference hangs off an experiment.

### Every experiment in this lab

`GET /api/experiments`

One row for each, with its name, what it is for, how far it has got, and what it holds.

### Make an experiment

`POST /api/experiments`

Makes the folder, writes its definition, and returns everything its page shows.

Only `name` is needed; everything else can be filled in afterwards through `PATCH`.

| Field | Kind | What it is |
|---|---|---|
| `name` (needed) | text | What to call it. The only thing needed to begin. |
| `goal` | text | What kind of experiment it is: `measure`, `compare`, `capability`, `optimize`, `train`, or `open` for undecided. `GET /api/kinds` gives what each means. |
| `description` | text | What this experiment is, in a sentence or two. |
| `question` | text | What it wants to find out, written as a question. |
| `expectation` | text | What you expect to happen, written before anything is measured. |
| `models` | list of text | The ids of the untouched models it starts from. They are never changed. |
| `optimizations` | list of text | The ids of the ways of making a model smaller or faster it means to try. |
| `capabilities` | list of text | The ids of ready capabilities to add. Its own are defined afterwards. |
| `task` | object | How every question is asked and how every answer is marked. |
| `success` | object | What counts as success: `metric`, `floor`, `target`, `max_loss`. |
| `wanted` | list of object | Things it needs that the lab does not offer yet, each with `kind`, `name` and `note`. |
| `local_only` | true or false | True keeps everything in this experiment on this computer. |

```json
{
 "expectation": "It matches on decisions and loses on free text.",
 "goal": "optimize",
 "local_only": true,
 "name": "Small model with a rule engine",
 "question": "Can a 4B model with rules match a 12B model on its own?"
}
```

### One experiment, and everything its page shows

`GET /api/experiments/{key}`

The definition itself is under `experiment`. The rest is what the lab worked out about it:
the models it can reach, the capabilities offered to it, what is missing, and what it made.

### Change what an experiment is

`PATCH /api/experiments/{key}`

Send only the parts you are changing; everything left out stays as it is. A field that is
not in the table below is refused by name, so a spelling mistake is never lost in silence.

Files, notes and attempts are not here: each is added one at a time through its own address.

| Field | Kind | What it is |
|---|---|---|
| `name` | text | What to call it. It can be changed at any time; the folder keeps its first name so nothing pointing at the experiment breaks. |
| `goal` | `measure` or `compare` or `capability` or `optimize` or `train` or `open` | What kind of work this is. It sets the icon and the wording and nothing else. `GET /api/kinds` says what each means. |
| `status` | `draft` or `active` or `concluded` or `archived` | How far along it is: `draft` while being set up, `active` while being worked on, `concluded` once the question has an answer, `archived` when it is out of the way. |
| `description` | text | What this experiment is, in a sentence or two. It is the line shown at the top of every one of its pages, so it is written for somebody who has never seen it. |
| `question` | text | What it wants to find out, written so that a result could answer it yes or no. |
| `expectation` | text | What is expected to happen, written before anything is measured. This is the sentence that stops a surprising result being rewritten afterwards as the thing that was expected all along. |
| `objective` | text | The objective in full, in Markdown: what is being done to the model, why, by which methods, and what would count as having answered the question. The three fields above are the short form that fits on a card; this is the part somebody actually reads. |
| `models` | list of text | The ids of the untouched models it starts from. They are only ever read; anything done to one makes a new copy inside this experiment. |
| `optimizations` | list of text | The ids of the ways of making a model smaller or faster this experiment means to try. A list of intentions: nothing runs until it is started. |
| `plugin` | text or nothing | The file in this experiment's `plugins/` folder that says how it asks its questions and marks the answers. Empty means the lab's own task, which reads this experiment's files. |
| `allowed` | list of text | The shared capability kinds handed over to this experiment. Kept up to date as capabilities are added, so nothing of the lab's is ever offered to an experiment in silence. Kinds in the experiment's own `extensions/` folder are always its own and are never listed here. |
| `task` | Task | How every question is asked and how every answer is marked. Every number anywhere in this experiment comes from it. |
| `success` | Success | What would count as success, decided before the first run: which measurement settles it, the lowest result that still counts, the result being aimed at, and how much may be lost. |
| `constraints` | list of lab__store__Item | What this experiment cannot do anything about: the hardware it runs on, the data it may use, the time it has. A reader who does not know these reads every result as though it could have been done any other way. |
| `tradeoffs` | list of lab__store__Item | What is being given up to get something else, decided in advance and in the open: accuracy for size, recall for precision, a slower answer for a checkable one. |
| `designs` | list of lab__designs__Design | Capability kinds this experiment defined for itself, from a described method or from nothing. They are its own, exactly like the Python in its `extensions/` folder, and no other experiment sees one until its owner shares it. |
| `capabilities` | list of Capability | What this experiment puts around a model or teaches into it, each with its own settings and the files it reads. Each one is switched on and off by itself, which is the only way to measure what it adds. |
| `wanted` | list of Wanted | Things this experiment needs that the lab does not offer yet. They stay on the page until they are done, so nothing is quietly forgotten. |
| `stages` | list of Stage | The work, in the order it is done. A stage takes a model, changes one thing about it or nothing at all, asks the same questions, and keeps its result so it can be held against the stage before it. |
| `scorecard` | list of Line | What this experiment will be judged by, written down before anything is measured. Without it, whichever number came out well becomes the headline. |
| `notes` | text | The old single block of notes. Kept so nothing written before is lost, and shown as the first entry of the record. Nothing writes to it any more; use `entries`. |
| `conclusion` | text | The answer to the question, written once there is one. Printed in the report. |
| `local_only` | true or false | True keeps everything in this experiment on this computer: the connected assistant is refused anything from it. |

| Field of Task | Kind | What it is |
|---|---|---|
| `instructions` | text | What the model is told before every question of this experiment, in Chat and in every test. It is data, not a setting: two runs with different instructions are not comparable, so it is recorded with every test and shown beside its score. |
| `scoring` | `exact` or `contains` or `number` or `label` or `json` or `meaning` or `manual` | When an answer counts as right. `exact`: word for word. `contains`: the confirmed answer appears in it. `number`: within `tolerance`. `label`: one of `labels`. `json`: the fields in `fields` all match. `meaning`: judged by an AI or a person. `manual`: marked by hand. `GET /api/kinds` gives the wording for each. |
| `labels` | list of text | For `label` marking: every answer the model may give. Precision, recall and F1 are worked out for each one. |
| `fields` | list of text | For `json` marking: the fields that have to match. Empty compares every field of the confirmed answer. |
| `label_field` | text | For `json` marking: which field carries the decision. Precision, recall and F1 are worked out for its values. |
| `positive` | text | The one answer that matters most, such as `eligible`. Its precision and recall are reported on their own. |
| `tolerance` | number | For `number` marking: how far from the confirmed number still counts as right. |

| Field of Success | Kind | What it is |
|---|---|---|
| `metric` | `accuracy` or `precision` or `recall` or `f1` or `macro_f1` | The one measurement the question is settled on. Everything on the scorecard is still measured and reported; this is the one success is judged by. |
| `floor` | number or nothing | The lowest result that still counts as the change having worked, as a share. Below it, it has not worked. Empty means nothing has been decided, which is the thing this field exists to prevent. |
| `target` | number or nothing | The result being aimed at, as a share. It cannot be below the floor. |
| `max_loss` | number or nothing | The most of this measurement the experiment is willing to lose against the unchanged model, as a share. Only meaningful where something is taken away — a smaller model, fewer bits, a capability switched off. 0.02 means a changed model may score two points below the one it was made from and still count as having worked. Empty means nothing may be lost. |

| Field of lab__store__Item | Kind | What it is |
|---|---|---|
| `name` (needed) | text | The constraint or the trade-off itself, in a few words. |
| `note` | text | Why it holds, or what it costs. Optional. |

| Field of lab__designs__Design | Kind | What it is |
|---|---|---|
| `id` (needed) | text | Its id. It never changes, because capabilities point at it. |
| `name` (needed) | text | What a person calls it. |
| `shape` (needed) | text | What sort of thing it is. `shapes` lists them, and says which run with no code. |
| `family` | text | The family of methods it belongs to. `families` of the shapes lists them. |
| `place` | text | Where on the model it acts. `places` of the shapes lists them. |
| `stage` | text | When it runs. `stages` of the shapes lists them. |
| `source` | text | The described method it started from. |
| `simple` | text | What it is, for somebody without technical knowledge. |
| `what` | text | What it is, exactly. |
| `how` | text | How it works, step by step. |
| `why` | text | Why it should help. |
| `example` | text | One example. |
| `limits` | text | Where it fails. |
| `cost` | text | What it costs in time, memory and model calls. |
| `proof` | text | How you would know that it helps. |
| `properties` | list of Property | The choices somebody can make about it. Each becomes a setting. |
| `slots` | list of Slot | The files it reads. |
| `measures` | list of text | The names of the numbers you want out of it. |
| `shared` | true or false | The owner handed it to every experiment. |

| Field of Capability | Kind | What it is |
|---|---|---|
| `id` (needed) | text | Its id in this experiment. It never changes. |
| `kind` (needed) | text | The method that runs it. It never changes. |
| `name` (needed) | text | What a person calls it. |
| `description` | text | What it does in this experiment. |
| `expected` | text | What should be better with it. Written before it is measured. |
| `settings` | object | The settings of its method, by name. `settings` of its kind in the framework lists them. |
| `uses` | object | The files it reads: the role, then the id of a file of this experiment. `needs` of its kind lists the roles. |
| `families` | list of text | The ids of its families. Empty means those of its method. |
| `extras` | list of Extra | Parts you added that its method does not ask for. |
| `limits` | list of Limit | What it must not, or must, be combined with. |
| `training` | Change or nothing | How it is also taught to the model. Capabilities of one stage share one training run. |

| Field of Wanted | Kind | What it is |
|---|---|---|
| `kind` | `model` or `data` or `capability` or `optimization` or `other` | What sort of thing is missing, so the page can point at where it would go. |
| `name` (needed) | text | What is needed, in a few words. |
| `note` | text | Why it is needed, or where to find it. Optional. |
| `done` | true or false | True once it has been sorted out. Nobody but the owner sets this. |

| Field of Stage | Kind | What it is |
|---|---|---|
| `id` (needed) | text | Made from the name when the stage is added, and never changed afterwards, so that tests and models made in it keep pointing at it. |
| `name` (needed) | text | What this stage is called. Shown everywhere it appears. |
| `goal` | text | The objective of this stage: what you want to know by the end of it. |
| `constraints` | list of lab__store__Item | What this stage has to work inside, each with a `name` and a `note`. |
| `rules` | list of lab__store__Item | Rules this stage holds itself to while it runs, each with a `name` and a `note`. |
| `instructions` | text | Anything said to the model in this stage only, after the experiment's own instruction. Usually empty: two stages that say different things are not measuring the same question. |
| `models` | list of text | The id of the model this stage works on. One, so that a result belongs to one model. |
| `compare` | text or nothing | The id of the stage this one's result is read against. Empty means it stands alone. |
| `unchanged` | true or false | True means the model is measured exactly as it is. Said on purpose, so that nothing-yet and nothing-at-all stay apart. |
| `changes` | list of Change | What is done to the model itself, in order. Each names a `pipeline` and its `values`. |
| `precision` | `bf16` or `int8` or `nf4` | How the model is loaded for the tests. bf16 is the original; int8 and nf4 use less memory and can change answers. |
| `capabilities` | list of text | The ids of the capabilities switched on in this stage. Empty means the model is asked on its own. |
| `practice` | text or nothing | The id of the question set it practises on. Its answers may be read as often as you like. |
| `final` | text or nothing | The id of the question set of its final test. Opened once, and never used for tuning. |
| `makes` | list of Made | What this stage produced. Written by the lab, not by a person. |
| `jobs` | list of text | The ids of the work this stage started. Written by the lab. |
| `result` | text | What was learnt: what the numbers mean for what this stage set out to do. |
| `failed` | text | What was tried and did not work, in summary, so nobody tries it a second time. |
| `tried` | list of Attempt | Every go at this stage, kept or dropped. Added one at a time through its own address. |
| `done` | object or nothing | When the stage was finished, with the fingerprints of that moment, so it is clear what the experiment looked like then. Written by *Finish this stage*. |

| Field of Line | Kind | What it is |
|---|---|---|
| `id` (needed) | text | Made from the name when the line is added, and never changed, so that recorded numbers keep pointing at it. |
| `name` (needed) | text | What this line is called on the page, in the exported table and in the report. |
| `what` | text | What this line is for in this experiment, in a sentence. Why it is on the card at all. |
| `metric` (needed) | text | A measure of the lab, such as `accuracy`; or one part of an answer, such as `field:reason`; or one topic of the questions, such as `group:limits`. `GET /api/experiments/{key}/measures` lists what this experiment can count. |
| `role` | `goal` or `guard` or `info` | `goal` carries a score it has to reach and decides whether the experiment worked. `guard` is a line that must not get worse. `info` is reported and decides nothing. |
| `target` | number or nothing | The score this line has to reach, as a share. A goal without one cannot be passed or failed. Empty for a line kept for information. |
| `lower` | true or false | True when less is better, as with time, memory and wrong answers. |
| `explains` | Explained | What this line means in the experiment's own words. Filled in for a line the lab has no card for, and it may also be written for one that has: the experiment's words are shown first, because whoever wrote them knows what the number means here. |

| Field of Property | Kind | What it is |
|---|---|---|
| `name` (needed) | text | Its name in the code: small letters, digits and underscores. |
| `label` (needed) | text | What the form calls it. |
| `kind` | `text` or `number` or `choice` or `flag` | What it holds. A `flag` is on or off. |
| `value` | anything | The value it starts with. |
| `options` | list of text | What can be chosen. A `choice` needs at least one. |
| `low` | number or nothing | The smallest number allowed. |
| `high` | number or nothing | The largest number allowed. |
| `help` | text | One or two sentences that explain it. |

| Field of Slot | Kind | What it is |
|---|---|---|
| `role` (needed) | text | Its name in the code, and in `uses` of a capability. |
| `label` (needed) | text | What the form calls it. |
| `kind` (needed) | text | The kind of file. `files` of the shapes lists them. |
| `many` | true or false | Several files can be given at once. |
| `required` | true or false | The capability is not ready without it. |
| `why` | text | What the file is for. |

| Field of Extra | Kind | What it is |
|---|---|---|
| `id` (needed) | text | A short name of your choice, used once in this capability. |
| `type` (needed) | `field` or `resource` or `rule` or `step` or `metric` | What kind of part it is: a fact, a file, a rule, a step or a measurement. |
| `name` (needed) | text | What a person calls it. |
| `value` | text | Its text. For a resource, the id of a file of this experiment. For a metric, the measurement. |
| `to` | `model` or `note` | `model` writes it into every question, so the model reads it. `note` only records it. |

| Field of Limit | Kind | What it is |
|---|---|---|
| `about` (needed) | `training` or `model` or `capability` or `written` | What the limit is about. `written` is a limit in your own words, which a person reads and no code checks. |
| `says` | `only` or `never` or `needs` | `only` with these, `never` with these, or `needs` these. Only another capability can be needed. |
| `values` | list of text | The ids it names: pipelines, models or capabilities. A written limit has none. |
| `why` | text | The reason. It is shown when the limit stops something. |

| Field of Change | Kind | What it is |
|---|---|---|
| `pipeline` (needed) | text | The id of the pipeline, such as `qlora`. |
| `values` | object | Its settings by name. A setting that is left out keeps its default. |
| `why` | text | Why this was chosen. |

| Field of Made | Kind | What it is |
|---|---|---|
| `source` (needed) | text | The id of the model it is made from. That model is only read and is never changed. |
| `model` (needed) | text | The id the new model will have inside this experiment. Given before the work starts, so that what a stage is going to make can be read before it runs. |
| `adapter` | text or nothing | The name of the add-on the work will train, when it trains one rather than making a whole model. |

| Field of Attempt | Kind | What it is |
|---|---|---|
| `id` (needed) | text | Given by the lab when the attempt is written down. |
| `at` (needed) | text | When it was written down. |
| `what` (needed) | text | What was tried, in words. |
| `model` | text | The id of the model it was tried on, if it was one. |
| `pipeline` | text | The id of the operation used, if any. |
| `values` | object | The settings it was tried with, by name. |
| `found` | text | What happened, measured or observed. |
| `outcome` | `open` or `kept` or `dropped` | `open` while it is being judged, then `kept` or `dropped`. A dropped attempt is never deleted by the lab. |
| `tests` | list of text | The ids of the scored tests that belong to this attempt. |

| Field of Explained | Kind | What it is |
|---|---|---|
| `formula` | text | How it is worked out: plain words first, then the arithmetic. |
| `example` | text | The same arithmetic on small real numbers, so a reader can follow it. |
| `why` | text | Why this number is worth taking in this experiment. |
| `cost` | text | What taking it costs: extra model calls, extra time, or nothing. |
| `caution` | text | Where it misleads. Every measure has somewhere. |

### The experiment as plain text, for a person or an agent to read

`GET /api/experiments/{key}/brief`

Everything that defines it in one page: what it is for, its models, its data, its
capabilities, its stages and what is still missing. Written to be pasted into a conversation.

## The stages of an experiment

The work, in order. A stage takes one model, changes one thing about it or nothing at all, asks the same questions, and keeps its result so it can be held against the stage before it.

### Every stage, with what it needs and what came of it

`GET /api/experiments/{key}/stages`

`stages` holds them in order, each with its six steps and whether each is filled in.
`starts` are the kinds a new stage can begin from, and `scorecard` is what every stage measures.

### Add a stage

`POST /api/experiments/{key}/stages`

Adds it at the end and returns the whole board, with `added` naming the new stage's id.
A stage with no name is named from its position, counted from one and never from nought.

| Field | Kind | What it is |
|---|---|---|
| `start` | text | What to start from. `GET /api/experiments/{key}/stages` lists the kinds under `starts`; `empty` decides nothing for you. |
| `name` | text | What to call it. Empty names it from its position, counted from one. |
| `copy_of` | text or nothing | The id of a stage to copy, with its settings and without its results. |

```json
{
 "name": "Stage 1",
 "start": "empty"
}
```

### Change one stage

`PATCH /api/experiments/{key}/stages/{ident}`

Send only the parts you are changing. Changing which model it works on, or what is applied
to it, clears what the stage had already made, because that is no longer its result.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |

| Field | Kind | What it is |
|---|---|---|
| `name` | text | What this stage is called. Shown everywhere it appears. |
| `goal` | text | The objective of this stage: what you want to know by the end of it. |
| `constraints` | list of lab__store__Item | What this stage has to work inside, each with a `name` and a `note`. |
| `rules` | list of lab__store__Item | Rules this stage holds itself to while it runs, each with a `name` and a `note`. |
| `instructions` | text | Anything said to the model in this stage only, after the experiment's own instruction. Usually empty: two stages that say different things are not measuring the same question. |
| `models` | list of text | The id of the model this stage works on. One, so that a result belongs to one model. |
| `compare` | text or nothing | The id of the stage this one's result is read against. Empty means it stands alone. |
| `unchanged` | true or false | True means the model is measured exactly as it is. Said on purpose, so that nothing-yet and nothing-at-all stay apart. |
| `changes` | list of Change | What is done to the model itself, in order. Each names a `pipeline` and its `values`. |
| `precision` | `bf16` or `int8` or `nf4` | How the model is loaded for the tests. bf16 is the original; int8 and nf4 use less memory and can change answers. |
| `capabilities` | list of text | The ids of the capabilities switched on in this stage. Empty means the model is asked on its own. |
| `practice` | text or nothing | The id of the question set it practises on. Its answers may be read as often as you like. |
| `final` | text or nothing | The id of the question set of its final test. Opened once, and never used for tuning. |
| `result` | text | What was learnt: what the numbers mean for what this stage set out to do. |
| `failed` | text | What was tried and did not work, in summary, so nobody tries it a second time. |
| `tried` | list of Attempt | Every go at this stage, kept or dropped. Added one at a time through its own address. |

| Field of lab__store__Item | Kind | What it is |
|---|---|---|
| `name` (needed) | text | The constraint or the trade-off itself, in a few words. |
| `note` | text | Why it holds, or what it costs. Optional. |

| Field of Change | Kind | What it is |
|---|---|---|
| `pipeline` (needed) | text | The id of the pipeline, such as `qlora`. |
| `values` | object | Its settings by name. A setting that is left out keeps its default. |
| `why` | text | Why this was chosen. |

| Field of Attempt | Kind | What it is |
|---|---|---|
| `id` (needed) | text | Given by the lab when the attempt is written down. |
| `at` (needed) | text | When it was written down. |
| `what` (needed) | text | What was tried, in words. |
| `model` | text | The id of the model it was tried on, if it was one. |
| `pipeline` | text | The id of the operation used, if any. |
| `values` | object | The settings it was tried with, by name. |
| `found` | text | What happened, measured or observed. |
| `outcome` | `open` or `kept` or `dropped` | `open` while it is being judged, then `kept` or `dropped`. A dropped attempt is never deleted by the lab. |
| `tests` | list of text | The ids of the scored tests that belong to this attempt. |

### Move a stage earlier or later

`POST /api/experiments/{key}/stages/{ident}/move`

Stages run in the order they are listed in, so this is how that order is changed.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |

| Field | Kind | What it is |
|---|---|---|
| `by` (needed) | `-1` or `1` | -1 moves the stage one place earlier, 1 one place later. |

### Remove a stage

`DELETE /api/experiments/{key}/stages/{ident}`

Its settings and notes go. Models, adapters and tests it made stay in the experiment.
A finished stage is refused until it is reopened.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |

### Plan Stage

`GET /api/experiments/{key}/stages/{ident}/plan/{action}`

What would run, step by step, and what still stops it. Nothing is started.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |
| `action` (needed) | What to do: `make` builds the changed model, `practice` asks the practice questions, `final` opens the final test once. |

### Start the work of a stage

`POST /api/experiments/{key}/stages/{ident}/start/{action}`

Starts what `plan` described, and returns at once: the work goes on after the answer.
Read `GET /api/experiments/{key}/stages` for how it is getting on. `final` can be opened once.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |
| `action` (needed) | What to do: `make` builds the changed model, `practice` asks the practice questions, `final` opens the final test once. |

### Finish a stage

`POST /api/experiments/{key}/stages/{ident}/finish`

Locks its settings and keeps a fingerprint of the data and models it used, so its result can
always be traced back to exactly what produced it.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |

| Field | Kind | What it is |
|---|---|---|
| `result` (needed) | text | What was learnt. What the numbers mean for what this stage set out to do. |
| `failed` | text | What did not work, so that nobody tries it a second time. |

### Reopen a finished stage

`POST /api/experiments/{key}/stages/{ident}/reopen`

Unlocks its settings. What it already measured stays, and the report says it was reopened.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |

## What a stage tried

Every go at a stage, kept or dropped. The ones that were dropped are the point: they are how somebody later sees that the ground was already covered, and what it cost.

### Write down something tried in a stage

`POST /api/experiments/{key}/stages/{ident}/tried`

Write down one thing tried in this stage, whether it worked or not.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |

### Change what an attempt says

`PATCH /api/experiments/{key}/stages/{ident}/tried/{attempt}`

`what` was tried, `found` what came of it, and `outcome` is `open`, `kept` or `dropped`.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |
| `attempt` (needed) | The id of the attempt, as the stage gives it. |

### Remove an attempt

`DELETE /api/experiments/{key}/stages/{ident}/tried/{attempt}`

Only the person who wrote it decides this. An attempt that did not work is usually the most
useful line in a stage, because it is what stops the same ground being covered twice.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the stage, as the board gives it. |
| `attempt` (needed) | The id of the attempt, as the stage gives it. |

## What is measured

One scorecard for the whole experiment, so that one stage can be held against another, and every number any finished test has produced against it.

### Scorecard Choices

`GET /api/experiments/{key}/scorecard`

What can be measured here, and a proposal that fits the answers of this experiment.

### Measures Of

`GET /api/experiments/{key}/measures`

Every finished test of this experiment against every line of its scorecard, oldest first.

## Setting one experiment up like another

Everything written into an experiment can be used again in the next one. The design travels: what it measures, what it works inside, what it gives up, how answers are marked, and the shape of its stages. Nothing measured travels, and nothing belonging to the other experiment does: no model, no file, no result, no note.

### What can be set up again from another experiment

`GET /api/reuse`

`parts` is everything that travels, each with what it is and what it brings. `experiments`
lists every experiment that holds any of them, and which ones it holds.

### Make an experiment set up like another one

`POST /api/experiments/from`

The design travels: what it measures, what it works inside, what it gives up, how answers
are marked, and the shape of its stages. Nothing measured travels, and nothing belonging to the
other experiment travels: no model, no file, no result, no note. Everything copied is then
ordinary content of the new experiment and can be renamed, changed or removed.

| Field | Kind | What it is |
|---|---|---|
| `name` (needed) | text | What to call the new experiment. |
| `source` (needed) | text | The id of the experiment whose design to copy. |
| `parts` (needed) | list of text | What to bring over. `GET /api/reuse` lists them under `parts`. |
| `local_only` | true or false or nothing | True keeps everything in the new experiment on this computer. |

```json
{
 "name": "The same question on a smaller model",
 "parts": [
  "objective",
  "success",
  "scorecard",
  "constraints",
  "task",
  "stages"
 ],
 "source": "EXP-001"
}
```

### Bring part of another experiment's design into this one

`POST /api/experiments/{key}/from`

Lists are added to, never replaced, because whoever does this has usually written something
already. A line that ends up there twice is theirs to remove.

| Field | Kind | What it is |
|---|---|---|
| `source` (needed) | text | The id of the experiment whose design to copy from. |
| `parts` (needed) | list of text | What to bring over. `GET /api/reuse` lists them under `parts`. |

```json
{
 "parts": [
  "scorecard",
  "constraints"
 ],
 "source": "EXP-001"
}
```

## The record of an experiment

Notes written while the work is going on. Each entry keeps its time and can say which stage, capability or measure it is about, so it can be read there as well as here. Nothing already written is changed by adding one.

### The running record of an experiment

`GET /api/experiments/{key}/notes`

Every note, newest first, under `entries`. `before` holds the single block of text an
experiment kept before notes became a record, which is read-only.

### Write a note

`POST /api/experiments/{key}/notes`

Adds one entry and touches nothing already written. Returns the entry, with its id and time.

| Field | Kind | What it is |
|---|---|---|
| `text` (needed) | text | What the note says. Headings, lists and tables work. |
| `by` | text | Who wrote it. Empty means the owner. |
| `about` | list of text | What it concerns: "stage:two", "capability:rules", "measures", "objective". Empty means the experiment as a whole. |

```json
{
 "about": [
  "stage:two"
 ],
 "by": "Owner",
 "text": "The graph lifts recall but costs 400 ms a question."
}
```

### Change one note

`PATCH /api/experiments/{key}/notes/{ident}`

Changes what one note says, who wrote it, or what it is about. Its time does not move.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the note, as the record gives it. |

| Field | Kind | What it is |
|---|---|---|
| `text` | text or nothing | What it says, replaced. |
| `by` | text or nothing | Who wrote it, replaced. |
| `about` | list of text or nothing | What it concerns, replaced entirely. |

### Remove one note

`DELETE /api/experiments/{key}/notes/{ident}`

Removes one entry. The rest are untouched.

| In the address | What it is |
|---|---|
| `ident` (needed) | The id of the note, as the record gives it. |

## Not described yet

These 149 addresses work, but their fields are not written down here yet. `/openapi.json` shows their names and kinds.

- `GET /api/kinds`
- `POST /api/experiments/{key}/uploads`
- `GET /api/uploads/{token}/{file}`
- `POST /api/experiments/{key}/uploads/{token}`
- `POST /api/experiments/{key}/files`
- `PATCH /api/experiments/{key}/files/{rid}`
- `DELETE /api/experiments/{key}/files/{rid}`
- `GET /api/experiments/{key}/files/{rid}`
- `GET /api/experiments/{key}/scripts`
- `GET /api/experiments/{key}/scripts/{name}`
- `PUT /api/experiments/{key}/scripts/{name}`
- `DELETE /api/experiments/{key}/scripts/{name}`
- `POST /api/experiments/{key}/scripts/{name}/run`
- `POST /api/experiments/{key}/reseal`
- `GET /api/experiments/{key}/files/{rid}/raw`
- `GET /api/experiments/{key}/files/{rid}/thumbnail`
- `POST /api/imports/look`
- `POST /api/imports/try`
- `POST /api/experiments/{key}/imports`
- `GET /api/experiments/{key}/quality`
- `GET /api/experiments/{key}/explore`
- `GET /api/experiments/{key}/lengths`
- `GET /api/experiments/{key}/files/{rid}/sheet`
- `POST /api/experiments/{key}/files/{rid}/sheet`
- `POST /api/experiments/restore`
- `GET /api/experiments/{key}/report`
- `GET /api/experiments/{key}/export`
- `GET /api/runs`
- `GET /api/studies`
- `DELETE /api/runs/{run}`
- `GET /api/search`
- `GET /api/experiments/{key}/history`
- `GET /api/experiments/{key}/files/{rid}/about`
- `GET /api/models`
- `GET /api/models/{model}/card`
- `GET /api/models/{model}/parts`
- `GET /api/formats`
- `GET /api/models/{model}/experts`
- `GET /api/models/{model}/checks`
- `PUT /api/models/{model}/checks/{row}`
- `POST /api/models/{model}/checks/ask`
- `GET /api/models/{model}/layers`
- `GET /api/models/{model}/layers/{index}`
- `GET /api/models/{model}/layers/{index}/units`
- `GET /api/models/{model}/cut`
- `GET /api/models/{model}/difference`
- `GET /api/models/{model}/difference/{index}`
- `POST /api/models/{model}/design`
- `GET /api/models/{model}/donors`
- `GET /api/models/{model}/scans`
- `GET /api/models/{model}/optimizations`
- `GET /api/models/{model}/documents`
- `PUT /api/models/{model}/notes`
- `GET /api/folders`
- `POST /api/folders`
- `DELETE /api/folders`
- `PUT /api/folders/downloads`
- `GET /api/folders/browse`
- `GET /api/viewer`
- `POST /api/viewer`
- `GET /api/hub/search`
- `GET /api/hub/details`
- `GET /api/pipelines`
- `GET /api/jobs`
- `POST /api/jobs`
- `POST /api/jobs/check`
- `POST /api/pipelines/review`
- `GET /api/pipelines/manual`
- `GET /api/jobs/{job}/log`
- `GET /api/jobs/{job}/curve`
- `POST /api/jobs/{job}/again`
- `DELETE /api/jobs/{job}`
- `GET /api/experiments/{key}/configs`
- `POST /api/experiments/{key}/configs`
- `DELETE /api/experiments/{key}/configs/{pipeline}/{name}`
- `GET /api/tests`
- `GET /api/tests/manual`
- `POST /api/tests/review`
- `GET /api/experiments/{key}/questions/{rid}`
- `GET /api/tests/compare`
- `GET /api/tests/verdict`
- `POST /api/tests/verdict`
- `GET /api/tests/export`
- `GET /api/tests/{run}/export`
- `GET /api/tests/{run}`
- `PUT /api/tests/{run}/name`
- `POST /api/tests/{run}/again`
- `GET /api/tests/{run}/measures`
- `GET /api/tests/{run}/judge/{rubric}`
- `POST /api/tests/{run}/judge/{rubric}`
- `GET /api/tests/{run}/judge/{rubric}/sheet`
- `POST /api/tests/{run}/judge/{rubric}/marks`
- `GET /api/experiments/{key}/answers/{rid}`
- `POST /api/experiments/{key}/answers/{rid}`
- `POST /api/grade`
- `PUT /api/tests/{run}/grade`
- `GET /api/bulk`
- `POST /api/bulk`
- `POST /api/bulk/set`
- `GET /api/bulk/{ident}`
- `PUT /api/bulk/{ident}`
- `DELETE /api/bulk/{ident}`
- `POST /api/bulk/{ident}/keep`
- `PUT /api/bulk/{ident}/mark`
- `POST /api/bulk/{ident}/run`
- `DELETE /api/bulk/{ident}/run`
- `GET /api/bulk/{ident}/export`
- `GET /api/library`
- `GET /api/library/audit`
- `GET /api/library/cards/{kind}/{ident}`
- `DELETE /api/library/cards/{kind}/{ident}`
- `GET /api/library/templates/{kind}`
- `POST /api/library/check`
- `POST /api/library/cards`
- `POST /api/library/use`
- `GET /api/library/plan`
- `GET /api/library/inbox`
- `POST /api/library/inbox`
- `POST /api/library/inbox/file`
- `GET /api/library/brief`
- `POST /api/library/inbox/{item}/draft`
- `POST /api/library/inbox/{item}/answer`
- `PATCH /api/library/inbox/{item}`
- `POST /api/library/import`
- `GET /api/catalogue`
- `GET /api/catalogue/{ident}`
- `GET /api/devices`
- `GET /api/machine`
- `GET /api/build`
- `POST /api/refresh`
- `POST /api/reset`
- `GET /api/assistant`
- `POST /api/assistant`
- `DELETE /api/assistant`
- `POST /api/assistant/models`
- `GET /api/keys`
- `POST /api/keys`
- `PATCH /api/keys/{ident}`
- `DELETE /api/keys/{ident}`
- `POST /api/assistant/ask`
- `GET /api/cloud`
- `PUT /api/cloud`
- `POST /api/cloud/check`
- `POST /api/cloud/plan`
- `GET /api/guides`
- `GET /api/chats`
- `GET /api/chats/writing`
- `GET /api/chats/{ident}`
- `DELETE /api/chats/{ident}`
