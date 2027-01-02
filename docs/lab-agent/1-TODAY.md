# 1. What exists today

Read from the code on 2 January 2027. File names are given so that each line can be checked.

## 1.1 The assistant

It is in [lab/assistant.py](../../lab/assistant.py).

| What | Today | What an agent needs |
|---|---|---|
| Services | Claude, ChatGPT, Gemini, Grok, OpenRouter, Groq, Mistral, Together, any address in the OpenAI format, a local server, a model in this lab | The same list |
| Keys | Saved and encrypted. Several for each service. When one is refused or used up, the next one is tried | The same |
| What it can do | Write text and draft files. A drafted file waits for review like an upload | Use the addresses of the lab, one action at a time |
| What it knows | The written summary of one experiment, and the documents you attach | The lab itself, the page you are on, the methods, the guides |
| While it works | You wait. The whole answer comes at the end | You see the words and every step as they happen, and can stop |
| Conversation | Not saved | Saved, searchable, can be continued after a restart |
| Experiments that must stay on this computer | Outside services are refused | The same, and for every action |

The assistant is used in five places: drafting files in a conversation, filling in the form of a capability or a graph, explaining the check of a smaller model, writing library cards, and judging answers. They all stay as they are. The agent is a new part beside them.

## 1.2 What can be built on

Much of what an agent needs is already there and is kept up to date by tests.

| Part | What it gives the agent |
|---|---|
| `/openapi.json` | A description of all 204 addresses for programs, made from the code |
| [docs/guides/API.md](../guides/API.md) | The same in words, for the finished areas |
| `/api/guides` | For each page: what it is for, its parts, its usual tasks, its words. These are the guides you see in the app |
| [docs/guides/BY-HAND.md](../guides/BY-HAND.md) | The 14 steps that build an experiment, each checked against the code |
| `/api/framework` | Every kind of capability that can be added, with its settings |
| `/api/catalogue` | 555 described methods. Reference only: it says what exists in the world, not what works here |
| `/api/library` | Methods, tools, measures and rubrics that the lab can use, and what happened when they were tried |
| `/api/experiments/{key}/brief` | One experiment as plain text |
| `POST` addresses that only check | Jobs, tests, pipelines, cards and designs can be checked before anything starts |
| [.agents/skills](../../.agents/skills) | Written instructions for 16 kinds of work, for agents in the editor |
| `data-guide` names | Names on parts of the pages that the guided tour already points at. The agent can point the same way |
| [lab/live.py](../../lab/live.py) | A way to follow an answer while it is written, and to find it again after a refresh |

## 1.3 Gap check of this part

| Gap | Where it is closed |
|---|---|
| The assistant has no actions | [6.3](6-DESIGN.md) |
| It does not know the page you are on | [6.5](6-DESIGN.md) |
| Its answer is not shown while it is written | [6.4](6-DESIGN.md) |
| Conversations are not kept | [6.7](6-DESIGN.md) |
| The skills in `.agents/skills` are written for an agent that can open files. The onboard agent cannot | [7.4](7-PROMPTS.md): one short role for each kind of work, written for addresses |
| The guides explain pages, not the reasons behind a choice, such as when to prune and when to quantize | The library cards and the written manuals hold that. The agent looks them up, see [6.6](6-DESIGN.md) |
