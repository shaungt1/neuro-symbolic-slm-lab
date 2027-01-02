# 6. How it works

## 6.1 The idea in one picture

```mermaid
flowchart LR
  You["You, in the panel"] -->|a message| Loop["The agent\n(in the lab)"]
  Loop -->|question and actions| Service["Claude, ChatGPT, Gemini\nor a local model"]
  Service -->|"wants to do something"| Loop
  Loop --> Guard{"The guard:\nlevel, experiment, limits"}
  Guard -->|look| Lab["The same addresses\nthe pages use"]
  Guard -->|everything else| Ask["A question to you"]
  Ask -->|Yes| Lab
  Ask -->|No| Loop
  Lab -->|result| Loop
  Loop -->|"open, point, fill in"| Screen["The page"]
  Lab --> Log["The record"]
```

The agent has no way of its own into the lab. It uses the same addresses as the pages, so everything the lab checks for you, it also checks for the agent.

## 6.2 The parts to build

| Part | File | What it does | Note |
|---|---|---|---|
| The loop | `lab/agent/loop.py` | Sends the conversation, receives wishes, gives back results, until the answer is ready | One conversation is one worker |
| The services | `lab/agent/services.py` | Translates to and from each service | One small class for each format |
| The tools | `lab/agent/tools.py` | Makes the tools from `/openapi.json` and `levels.json` | No list written by hand |
| The guard | `lab/agent/guard.py` | The only way to an address. Checks level, experiment, limits and your yes | Works without any model, so it can be tested fully |
| The screen line | `lab/agent/screen.py`, `web/src/Agent.tsx` | Knows the open page, opens places, points, fills in forms | See 6.5 |
| The record | `lab/agent/record.py` | Writes every action, keeps the version before it | See [5.8](5-SECURITY.md) |
| The words | `lab/agent/prompts/` | The texts of [7. Prompts](7-PROMPTS.md), as files | Can be read on the page |
| The addresses | `lab/routes/agent.py` | What the panel uses | See 6.8 |

Nothing in these files names a use case, a page or a pipeline. When an address or a pipeline is added to the lab, the agent has it after the next start, as soon as it has an explanation and a level.

## 6.3 The tools

If all 204 addresses were given to the model as tools, the description alone would have about 196,000 characters, in every request. The services also advise against it: OpenAI asks for [fewer than 20 tools at the start](https://developers.openai.com/api/docs/guides/function-calling), and Google says to [search for tools from about 20 to 30](https://aistudio.google.com/docs/function-calling).

So the agent has 14 tools. Two of them reach all the others.

| Tool | What it does | Level |
|---|---|---|
| `where_am_i` | The open page, tab, experiment, model and what is chosen | look |
| `read_guide` | The guide of a page, or a chapter of a manual | look |
| `search_knowledge` | Searches guides, library, catalogue and manuals, and says from which each answer is | look |
| `read_experiment` | A short form first, one part on request | look |
| `read_file` | A file of the open experiment, in pieces. Not a final test | look |
| `list_models` | The models this experiment may use, and what can be done with each | look |
| `read_work` | Jobs, tests and their results | look |
| `find_actions` | Searches all addresses by words and gives back name, explanation, form and level | look |
| `do_action` | Uses one address by its name, with values | The level of the address |
| `check_action` | The same values, only checked, where the lab can check | look |
| `show_on_screen` | Opens a place or points at a part | look |
| `fill_form` | Puts values into an open form. You read and save it | look |
| `ask_person` | A question with choices, shown as buttons | look |
| `follow_recipe` | The next step of a recipe | The level of the step |

How one wish is handled:

1. The values are checked against the form of the address. If something is wrong, nothing runs, and the agent gets the reason in words.
2. The guard looks at the level, the open experiment, the fields that stay with you, and the limits.
3. If a yes is needed, the work waits. You can take as long as you want. Nothing is held open at the service while you think.
4. The address runs. Its answer goes back, shortened when it is long, with the way to read the rest.
5. Readings can run side by side. Everything that changes something runs one after the other.

**Why the lab searches for tools itself.** Claude, newer GPT models and Gemini each have their own tool search, and each works differently. One search in the lab works with all of them and also with a local model. The ones of the services can be added later when a measurement shows that they are better.

## 6.4 The services

The formats differ. This is from the documentation of the services, read on 2 January 2027, and not yet tried:

| Service | Format | What must be right |
|---|---|---|
| Claude | Messages, with the official package that is already installed | The history is only added to and never changed, because the thinking parts are checked. All results of one round go back together. A refused or cut-off answer must run no tool. A forced tool is not possible |
| ChatGPT | Responses | The newest models [need this format for tools](https://developers.openai.com/api/docs/guides/function-calling). The lab uses the older Chat Completions today, so this is a new part |
| Gemini | The OpenAI format that the lab uses today | Google calls it [beta](https://aistudio.google.com/docs/openai). Each wish carries a [signature](https://ai.google.dev/gemini-api/docs/generate-content/thought-signatures) that must be sent back unchanged, or the request fails. If the trial fails, Google's own format is used |
| Others and local servers | Chat Completions | Not every model can use tools. It gets them only after it has passed the exam in [9.3](9-ORDER-AND-GAP-CHECK.md). Without it, it answers questions and points at pages |
| A model in this lab | Inside the lab | The same. It also uses the graphics card, so it cannot answer while a job runs |

**Words appear while they are written.** This uses the way chat answers already work (`lab/live.py`), which can be found again after a refresh. It needs its own copy, because today only one answer can run at a time, and the agent must be able to talk while a model works. The news connection (`/api/events`) is not right for it: it keeps only the newest message of each kind, so words would be lost.

**When something breaks:** a refused key leads to the next saved key, as today. A lost connection is tried twice. After that the agent says what was done and keeps the conversation. An action is never repeated by itself, because it could have worked.

## 6.5 The screen line

This is the only part of "everything by API" that has to be made new.

**From the page to the agent.** The page says where you are: page, tab, experiment, model, the open form and its fields, and what is chosen. What you type is not sent until you ask something. Fields for keys are never part of it.

**From the agent to the page.** Four orders, and no more:

| Order | Example |
|---|---|
| Open | The tab Stages of the open experiment |
| Point | A frame around the button **Check the data**, with one sentence |
| Fill in | The form of a pipeline, with the values marked as "filled in by the agent" |
| Close what it opened | The dialog it opened itself |

There is no order "press". A button that changes something is an address, and that goes through the guard.

**What has to change in the pages.** 42 parts already have a name that the guided tour points at (`data-guide`). Every form and every button that changes something gets such a name too. Forms that are only kept in the browser get one common way to receive values. Pipelines already have one: `openPipeline(name, values)`. A test fails when a new form has no name, as the lab already does for other rules of the pages.

## 6.6 What it knows

Nothing about the lab is taught to the model. It looks it up, so it is as new as the code.

| Question | Where it looks |
|---|---|
| How do I do this here? | The guides of the pages and the 14 steps of building an experiment |
| What does this word mean? | The word lists of the guides |
| Which method fits? | First the library, which says what was tried and where. Then the catalogue, always with the sentence that it was not tried here |
| What can this model do? | The model list, which gives the reason when something is not possible |
| What did we find? | The tests, notes and stages of the open experiment |

Every request starts with the same short text about the lab, so that the service can reuse it and it costs less. What changes, such as the open page, comes at the end.

## 6.7 Conversations and memory

- A conversation belongs to one experiment, or to none. It is kept in the private folder of your account, not in the project.
- It survives a refresh and a restart. An open question is still there afterwards.
- When it becomes very long, the older part is replaced by a summary. The record keeps every action in full.
- There is no hidden memory. When you say "remember this", the agent proposes a note in the experiment. You can read, change and remove it like every note.

## 6.8 The new addresses

| Address | What it does |
|---|---|
| `GET /api/agent/chats` | The conversations of the open experiment |
| `POST /api/agent/chats` | Begins one |
| `GET /api/agent/chats/{id}` | Reads one, with all steps |
| `DELETE /api/agent/chats/{id}` | Moves it to the trash |
| `/api/agent/live` | Sends a message, receives words, steps and questions. Stops |
| `POST /api/agent/questions/{id}` | Your yes or no to one action |
| `GET /api/agent/record` | Everything it did |
| `POST /api/agent/record/{id}/back` | Takes one change back |
| `GET`, `PUT /api/agent/settings` | Limits and permissions. Only for you |
| `GET /api/agent/words` | The prompts and tools it uses, to read |
| `GET`, `PUT /api/agent/recipes`, `POST …/follow` | See [8.4](8-BUILDING-AND-TEMPLATES.md) |

All of them have the level "owner", so the agent can neither answer its own questions nor raise its own limits.

## 6.9 On the screen

The rules of [plan/UX-RULES.md](../../plan/UX-RULES.md) apply. Nothing on the existing pages moves, above all not on the Chat page. Chat is for the models you test. The agent is the helper beside them, and looks different, so that nobody mixes them up.

**The button.** "Ask the lab" in the bar at the top, beside the settings. It opens a panel on the right. The page stays visible and usable.

**The panel, from top to bottom:**

1. **Title:** "Ask the lab". Below it: "Tell me what you want to do. I can explain, show you where it is, and prepare it. I ask before I change anything."
2. **One line of facts:** the open experiment, the service, and what was spent in this chat. An information button explains each.
3. **The conversation.** Each step is one line: "Read the guide of Pipelines". One click shows the values and the answer.
4. **A question, when there is one.** See below.
5. **The field for your message,** with **Send** and **Stop**.

**When no service is connected,** the panel explains in two sentences what one is, and has a button to the settings.

**A question looks like this:**

> **Make the stage "Smaller copy"?**
> It is added as stage 3 of this experiment. Nothing is started.
> *Name:* Smaller copy · *Model:* the model of stage 1 · *What changes:* 4-bit numbers
> **Yes, make it** · **No** · **Change something** · *Show everything that is sent*

A question for a start also has the time, the memory and the disk space. A question for sending has the receiver and the content. A question for removing says whether it can be taken back.

**In the settings,** a new section "The lab agent": what it may do without asking, its limits, its record, and the words it works with. Each has an information dialog in whole sentences.

## 6.10 Cost, speed and limits

- **Money, as an example and not a measurement.** One message that needs 6 rounds, each with 15,000 reused, 3,000 new and 700 written tokens, costs about 0.17 dollars with Claude Opus 5.6 (4 dollars for a million tokens read, 20 for a million written, 0.20 for a million reused). The first round of a chat costs a little more. The real cost is counted and shown.
- **Time.** Most of it is the writing of the model. The guard and the search work in memory on 204 entries.
- **Memory.** A conversation is held in memory only while it runs.
- **Beside other work.** With an outside service the agent does not touch the graphics card, and jobs go on.
- **Queues.** One running answer for each conversation, and at most three conversations at the same time. A fourth is told to wait.

## 6.11 Gap check of this part

| Question | Answer |
|---|---|
| Can it act on everything you can? | On every address that has an explanation, except the 25 that stay with you. On the screen: open, point and fill in |
| Does it need a change when a page is added? | Only names for the new parts, which a test asks for |
| Is a use case written into it? | No |
| Is it a package of its own? | Yes, one folder. Without it, the lab works as before |
| Does it stream, stop and recover? | Yes by design: 6.4 and 6.7. To be proven by the tests in [9.3](9-ORDER-AND-GAP-CHECK.md) |
| What is not certain yet? | Whether Gemini works well through the OpenAI format. Which local models are good enough. Whether the search finds the right action among 204. Each has a trial in [9.2](9-ORDER-AND-GAP-CHECK.md) |
| Can an agent in the editor use the same? | It already can use the addresses. Recipes and the record can serve both. A connection in the MCP format, which other programs understand, could be made from the same tools later. It is not part of this proposal |
