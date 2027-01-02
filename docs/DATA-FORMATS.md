# Data formats

Every file you can add to an experiment, and exactly what must be in it. This page is made from `lab/resources.py`. After changing that file, run `python -m lab.resources docs`.

## Question sets have a purpose

- **development:** Use while building. Look at it as often as you like.
- **test:** The final exam. Opening it locks the plan. Never build against it.
- **demo:** A few examples to see how things work. Never counts as proof.
- **calibration:** Prompts that show typical use. Pruning and quantization watch them.

## Question set (`questions`)

Questions with the right answers. Every score comes from one of these.

**File:** .jsonl, .json, .csv. One JSON object per line. CSV with the same column names also works.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `prompt` | text | Yes | The question, exactly as the model should see it. |
| `answer` | text or JSON | No | The right answer. Leave it out to grade by hand. |
| `id` | text | No | A short name that never changes. Made for you if missing. |
| `accept` | list of text | No | Other answers that are also right. In a table, separate them with / or ; |
| `context` | text | No | Background shown with this question. |
| `facts` | JSON object | No | Known values the rules can check, such as {"years": 7}. |
| `group` | text | No | A topic or difficulty, so scores can be split by it. |
| `family` | text | No | Questions about the same story share a family. A family stays in one file. |
| `pair` | text | No | The same value on two questions that differ by one fact. |
| `pair_expects` | change or stable | No | Whether that one fact should change the answer. |
| `source` | text | No | Where the answer can be looked up, such as handbook.pdf, page 4. The model never sees it. |
| `history` | list of turns | No | What was said before the question, as a list of {"role": "user" or "assistant", "content": "…"}. Use it when the answer depends on an earlier turn, such as a correction. The question itself goes in prompt, not here. |
| `records` | JSON object | No | The records this question is about, for programs to read. The model is never shown them by itself, and they never hold the right answer. |

Example:

```json
{"id": "q-001", "prompt": "Can a two-year member mentor?", "answer": "no", "facts": {"years": 2}, "group": "limits", "pair": "years-1", "pair_expects": "change"}
{"id": "q-002", "prompt": "Can a seven-year member mentor?", "answer": "yes", "facts": {"years": 7}, "group": "limits", "pair": "years-1", "pair_expects": "change"}
```

Rules:

- Every id is different.
- No question appears in more than one set, in any wording that only changes case or spacing.
- The answer uses the same form every time. Do not mix "yes" and "Yes, they can".
- Include hard and borderline questions, and some that should be refused or asked back.
- 20 questions show a rough direction. 100 or more are needed to tell close models apart.
- A conversation belongs in history, one turn per entry. Joining the turns into one prompt with a line break asks the model something else: it never sees a correction arrive after an answer.

## Training examples (`training`)

Examples that teach the model. Needed for LoRA, QLoRA, DoRA, full tuning and distillation.

**File:** .jsonl, .json, .csv. One JSON object per line. CSV with the same column names also works.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `prompt` | text | Yes | What the model receives, with everything it will have in real use. |
| `answer` | text or JSON | Yes | Exactly what it should reply. |
| `family` | text | No | The story this example belongs to. Never shared with a question set. |
| `source` | text | No | Where the answer can be looked up. The model never sees it. |

Example:

```json
{"prompt": "Can a two-year member mentor?", "answer": "no"}
{"prompt": "Can a seven-year member mentor?", "answer": "yes"}
```

Rules:

- Never include a question from a test set, or one that only changes its names.
- Write the answer in the exact form you want back.
- A person checks the answers before training.

## Better and worse answers (`preferences`)

Two answers to the same question, one better than the other. Needed for learning from preferences.

**File:** .jsonl, .json, .csv. One JSON object per line. CSV with the same column names also works.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `prompt` | text | Yes | What the model receives. |
| `chosen` | text or JSON | Yes | The better answer. |
| `rejected` | text or JSON | Yes | The worse answer. A real mistake of your model teaches the most. |
| `family` | text | No | The story this row belongs to. Never shared with a question set. |
| `source` | text | No | Who decided which one is better, or where that can be looked up. |

Example:

```json
{"prompt": "Can a two-year member mentor?", "chosen": "No. Mentors need five years.", "rejected": "Yes, every member can mentor."}
{"prompt": "Who approves a mentor?", "chosen": "The board.", "rejected": "Probably someone in the office."}
```

Rules:

- The two answers differ in what matters. If the better one is always longer, the model only learns to write more.
- Never include a question from a test set.
- A person decides which answer is better.
- Take the worse answers from the model you will train.

## Calibration prompts (`calibration`)

Typical prompts, without answers. Pruning and quantization watch which parts they use.

**File:** .jsonl, .json, .csv. One JSON object per line.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `prompt` | text | Yes | A realistic prompt. |

Example:

```json
{"prompt": "Can a two-year member mentor?"}
{"prompt": "Who approves a new mentor?"}
```

Rules:

- Use prompts like the real work, not general text.
- Keep them out of the test set.
- 50 to 200 varied prompts are a sensible start.

## Worked examples (`examples`)

A few solved examples placed in the prompt to show the model the pattern.

**File:** .jsonl, .json, .csv. One JSON object per line.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `prompt` | text | Yes | An example question. |
| `answer` | text or JSON | Yes | Its ideal answer. |

Example:

```json
{"prompt": "Can a two-year member mentor?", "answer": "no"}
```

Rules:

- Two to six are usually enough.
- Never reuse a development or test question.

## Knowledge graph (`graph`)

Things and the links between them, as facts the model can use.

**File:** .json, .graphml, .csv. One JSON object with nodes and edges. GraphML also works, and so does a CSV of links with the columns source, relation, target.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `nodes[].id` | text | Yes | A unique name. |
| `nodes[].label` | text | Yes | What people call it. |
| `nodes[].kind` | text | Yes | Its type, such as Member or Policy. |
| `nodes[].description` | text | No | The fact stated in words. The label is used if missing. |
| `edges[].source` | node id | Yes | Where the link starts. |
| `edges[].relation` | text | Yes | What the link means, such as "belongs to". |
| `edges[].target` | node id | Yes | Where the link ends. |

Example:

```json
{
  "nodes": [
    {
      "id": "maya",
      "label": "Maya",
      "kind": "Member",
      "description": "Maya Chen, member for 7 years"
    },
    {
      "id": "board",
      "label": "Board",
      "kind": "Group",
      "description": "The governing board"
    }
  ],
  "edges": [
    {
      "source": "maya",
      "relation": "participates in",
      "target": "board"
    }
  ]
}
```

Rules:

- Every link joins two nodes that exist.
- Use one spelling for each relation.
- Links have a direction. Write them the way the sentence reads.

## Graph for each question (`graphs`)

One small graph for every question, when each question has records of its own.

**File:** .json. One JSON object. Each name is the id of a question, and its value is a graph with nodes and edges.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `<question id>.nodes` | list of things | Yes | As in a knowledge graph. |
| `<question id>.edges` | list of links | Yes | As in a knowledge graph. |

Example:

```json
{
  "case-1": {
    "nodes": [
      {
        "id": "sarah",
        "label": "Sarah",
        "kind": "Member"
      },
      {
        "id": "growth",
        "label": "Growth group",
        "kind": "Group"
      }
    ],
    "edges": [
      {
        "source": "sarah",
        "relation": "participates in",
        "target": "growth"
      }
    ]
  }
}
```

Rules:

- Use the ids of your question set, letter for letter.
- Use this only when questions have records of their own. One shared graph is simpler.

## Ontology (`ontology`)

The kinds of things in a graph and which links may join them. Graphs are checked against it.

**File:** .json, .yaml, .yml. One JSON object with kinds and relations.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `kinds.<name>.meaning` | text | No | What this kind of thing is. |
| `kinds.<name>.fields` | list of text | No | Values every thing of this kind must have. |
| `relations.<name>` | two kinds | Yes | Where the link starts and where it ends. |

Example:

```json
{
  "kinds": {
    "Member": {
      "meaning": "A person who belongs to the association",
      "fields": [
        "description"
      ]
    },
    "Group": {
      "meaning": "A team inside the association"
    }
  },
  "relations": {
    "participates in": [
      "Member",
      "Group"
    ]
  }
}
```

Rules:

- Use the same names as the graph, letter for letter.
- Give two links different names when they mean different things.

## Decision rules (`rules`)

The policy as an ordered list. The first rule that applies decides.

**File:** .json, .yaml, .yml. One JSON object. Each condition has a field, a test and a value.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `rules[].id` | text | Yes | A unique name. |
| `rules[].when` | list of conditions | Yes | All must hold. Empty means always. |
| `rules[].when[].field` | text | Yes | A value from the question's facts or the model's answer. |
| `rules[].when[].is` | test | Yes | One of: ==, !=, <, <=, >, >=, in, not in, contains, missing, present, has, has none. |
| `rules[].when[].value` | any | No | What to compare with. Not needed for missing or present. |
| `rules[].when[].value_from` | text | No | Compare with another value instead, such as policy.{mode}.min_years. |
| `rules[].when[].where` | list of conditions | No | For has and has none: what must hold for one and the same item of a list. |
| `rules[].when[].as` | text | No | A name for the item that was found, so that cite can use it. |
| `rules[].cite` | list of text | No | The records this rule relied on, such as member.ref. |
| `cite_as` | text | No | The field of the answer that lists those records. Normally evidence. |
| `joins` | list | No | Puts a record of one list inside an item of another: list, field, to, on, as. |
| `rules[].then` | JSON object | Yes | The outcome, using the same field names as the answer. |
| `rules[].text` | text | No | The rule in plain words. |
| `otherwise` | JSON object | Yes | The outcome when no rule applies. |

Example:

```json
{
  "rules": [
    {
      "id": "unknown",
      "when": [
        {
          "field": "years",
          "is": "missing"
        }
      ],
      "then": {
        "decision": "ask"
      },
      "text": "We do not know how long they have been a member"
    },
    {
      "id": "too-new",
      "when": [
        {
          "field": "years",
          "is": "<",
          "value": 5
        }
      ],
      "then": {
        "decision": "no"
      },
      "text": "Fewer than five years"
    }
  ],
  "otherwise": {
    "decision": "yes"
  }
}
```

Rules:

- Order matters. Put exceptions first.
- Have questions on both sides of every limit, and exactly on it.

## Vocabulary (`vocabulary`)

What each field in a request means, so different wording leads to the same value.

**File:** .json, .yaml, .yml. One JSON object.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `fields.<name>.description` | text | Yes | What the field means and how to fill it. |
| `fields.<name>.values` | JSON object | No | Each allowed value and its meaning. |
| `fields.<name>.words` | JSON object | No | For each value, the words people use for it. Code reads a request with them. |
| `order` | list of text | No | Which open field to ask about first. |

Example:

```json
{
  "fields": {
    "mode": {
      "description": "The kind of help requested. Use null when it is unclear.",
      "values": {
        "mentoring": "Ongoing help over months",
        "consultation": "One conversation"
      }
    }
  }
}
```

Rules:

- Describe values by meaning, not only by keywords.
- Say what to do when it is unclear.

## Answer format (`schema`)

A JSON Schema. The model can only write answers that fit it (GGUF models).

**File:** .json. A JSON Schema whose top level is an object.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `type` | "object" | Yes | Always object. |
| `properties` | JSON object | Yes | Each field of the answer. |
| `required` | list of text | No | Fields that must be present. |

Example:

```json
{
  "type": "object",
  "properties": {
    "decision": {
      "enum": [
        "yes",
        "no",
        "ask"
      ]
    },
    "reason": {
      "type": "string"
    }
  },
  "required": [
    "decision",
    "reason"
  ],
  "additionalProperties": false
}
```

Rules:

- List every allowed value with enum where you can.
- Set additionalProperties to false.

## Answer checks (`checks`)

Tests that code runs on every answer. They never change the answer.

**File:** .json, .yaml, .yml. One JSON object with a list of checks.

| Field | Type | Needed | Meaning |
|---|---|---|---|
| `checks[].name` | text | Yes | What is checked, in words. |
| `checks[].type` | check type | Yes | json, required, allowed, matches, contains, not_contains, max_words, in_graph, follows_rules, schema, request, in_records, no_repeats or evidence. |
| `checks[].field` | text | No | The answer field to look at. The whole answer if missing. |
| `checks[].value` | any | No | Allowed values, the pattern, the text or the number. |
| `checks[].fault` | text | No | A short name for what is wrong when this check fails, such as evidence. The exam compares it. |
| `checks[].under` | text | No | Where the answer holds what the request asked for, when it is a group of fields. |

Example:

```json
{
  "checks": [
    {
      "name": "Answer is JSON",
      "type": "json"
    },
    {
      "name": "Has a decision",
      "type": "required",
      "value": [
        "decision"
      ]
    },
    {
      "name": "Decision is allowed",
      "type": "allowed",
      "field": "decision",
      "value": [
        "yes",
        "no",
        "ask"
      ]
    }
  ]
}
```

Rules:

- Test the checks with good answers and deliberately broken ones.

## Prompt (`prompt`)

Instructions or a saved prompt.

**File:** .txt, .md. Plain text or Markdown.

Example:

```text
Answer with yes, no or ask. Give one short reason.
```

## Data table (`table`)

Source records. A place to keep the facts your questions and graph came from.

**File:** .csv. CSV with a header row, saved as UTF-8.

Example:

```text
id,name,years
maya,Maya Chen,7
```

Rules:

- One row per thing, one fact per column.

## Document (`document`)

Papers, briefs and notes. Text and Markdown can also be searched by a capability.

**File:** .md, .txt, .pdf, .docx, .pptx, .xlsx, .html, .png, .jpg, .jpeg, .webp, .json, .yaml, .yml, .csv, .sql, .sqlite, .zip. Any document.

## Other data (`other`)

Data in a form of its own, read by code you wrote for one experiment. The lab keeps it and shows it, but does not check what is inside.

**File:** .json, .jsonl, .yaml, .yml, .csv, .txt, .sql. Any text data.

## Sending several files at once

Put the files in one `.zip`. Add a `package.json` beside them so nothing has to be guessed:

```json
{
  "files": [
    {
      "path": "development.jsonl",
      "kind": "questions",
      "split": "development",
      "name": "Development questions"
    },
    {
      "path": "graph.json",
      "kind": "graph",
      "name": "Association graph"
    }
  ]
}
```

`split` is only for question sets: `development`, `test`, `demo`, `calibration`.
Without `package.json`, the lab guesses each type from its contents and asks you to confirm.
Programs and weight files are refused.
