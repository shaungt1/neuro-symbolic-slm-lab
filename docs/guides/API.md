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

## Not described yet

These 168 addresses work, but their fields are not written down here yet. `/openapi.json` shows their names and kinds.

- `GET /api/kinds`
- `GET /api/experiments`
- `POST /api/experiments`
- `GET /api/experiments/{key}`
- `PATCH /api/experiments/{key}`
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
- `GET /api/experiments/{key}/brief`
- `GET /api/experiments/{key}/report`
- `GET /api/experiments/{key}/export`
- `GET /api/runs`
- `GET /api/studies`
- `DELETE /api/runs/{run}`
- `GET /api/search`
- `GET /api/experiments/{key}/stages`
- `POST /api/experiments/{key}/stages`
- `PATCH /api/experiments/{key}/stages/{ident}`
- `DELETE /api/experiments/{key}/stages/{ident}`
- `POST /api/experiments/{key}/stages/{ident}/move`
- `GET /api/experiments/{key}/stages/{ident}/plan/{action}`
- `POST /api/experiments/{key}/stages/{ident}/start/{action}`
- `POST /api/experiments/{key}/stages/{ident}/tried`
- `PATCH /api/experiments/{key}/stages/{ident}/tried/{attempt}`
- `DELETE /api/experiments/{key}/stages/{ident}/tried/{attempt}`
- `POST /api/experiments/{key}/stages/{ident}/finish`
- `POST /api/experiments/{key}/stages/{ident}/reopen`
- `GET /api/experiments/{key}/measures`
- `GET /api/experiments/{key}/scorecard`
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
