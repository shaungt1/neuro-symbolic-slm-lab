# Preparing data

Each experiment keeps its own data. This page explains how to make data you can trust. The exact contents of every file type are in [DATA-FORMATS.md](DATA-FORMATS.md).

## What an experiment needs

| You want to | You need |
|---|---|
| Test any model | A question set with answers |
| Add facts, rules or a fixed answer format | The file for that capability. The page names it |
| Train | Training examples, plus different questions for testing |
| Prune, or guide compression | Calibration prompts. No answers needed |

A small question set looks like this, one JSON object per line:

```json
{"id":"q1","prompt":"What are the annual dues?","answer":"120 USD"}
```

## The order of work

1. **Decide what counts as right.** Write one right answer and one wrong one.
2. **Write the facts and rules first.** Everything else depends on them. The lab can build a graph from two tables.
3. **Write questions** that cover every possible outcome, and cases just below, at and just above each limit.
4. **Add pairs** that differ in exactly one fact. They show whether the model noticed the fact or guessed.
5. **Check the data** on the Data tab, and fix every problem it lists.
6. **Have a person check the answers.** Use the sheet that hides the expected ones.
7. **Keep a final test** that you do not open until the end.

```bash
./start.sh formats check my-questions.jsonl    # checks a file and changes nothing
./start.sh quality EXP-002                     # checks a whole experiment
./start.sh explore EXP-002                     # what is in the data, and what repeats or leaks
```

## Five ways to get data in

All of them end in the same waiting area and pass the same checks. Nothing joins an experiment before you confirm it.

| Way | Where | Good for |
|---|---|---|
| **By hand** | Data tab: write a file in the page, or drop files or a zip | You already have the right format |
| **Your own table** | Data tab: drop a CSV, TSV, Excel or JSON file, then press **Match the columns** | A list with any column names, in any language |
| **AI in this app** | The assistant drafts files from your documents, PDFs included | Turning text into questions, rules or facts |
| **Any other AI, or a person** | Overview: download the brief, then upload the zip that comes back | ChatGPT or Claude in your browser, a colleague |
| **Agent in your code editor** | Ask it to follow the skill `build-dataset` | Many files, or steps that need code |

### Match the columns

The lab guesses which column holds the question and which one the answer, and shows what the first rows become. Correct it if needed. A question can also be put together from several columns: `{passage} Question: {question}`. Rows without a question or an answer are left out, and the lab says which ones.

```bash
./start.sh import look table.xlsx
./start.sh import add EXP-002 table.xlsx --set prompt=Question --set answer=Solution \
    --source "Where it comes from" --made-by "Who made it"
```

### Public question sets

**Take questions from a public test set** on the Data tab offers well-known sets, such as GSM8K for arithmetic or RuleTaker for rules. You can also name any other public set on Hugging Face. The lab fetches at most 1,000 random rows, never the whole set, and writes down the version, the licence and the date.

```bash
./start.sh library tools                          # sets the lab already knows how to read
./start.sh import look openai/gsm8k               # columns, first rows and a guess
./start.sh import add EXP-002 set_gsm8k --take 100
```

**Be careful with public questions.** Models may have seen them in training. A high score can then mean remembering, not skill. They are good for comparing the same model before and after a change. They do not replace questions of your own.

### Each question set can have its own marking

An experiment has one way of marking. A question set can have a different one, for example a number for GSM8K and a label for BoolQ. Import sets this for you, and the set shows it as a tag on the Data tab. To change it, press **…** beside the file, then **How it is marked**. Existing tests keep the marking they were made with.

## What the lab finds in your data

**What is in the data** on the Data tab needs no AI and lists:

- how many rows, how long the questions are, which answers occur and how often, and the topics
- **leaks**: a question in the test that is the same, or nearly the same, as one in the training examples
- the same question with two different answers
- e-mail addresses, phone numbers, keys and other text that looks private
- topics with too few questions to say anything
- how large a gain this set can show at all

"Nearly the same" compares words. It finds a changed number or name. It does not find a question that was completely reworded, so give those the same `family`.

## Rules that keep a score honest

- Training and test questions must be about different names and facts. The lab refuses a question that is in two sets and points out near copies, but it cannot recognize one that was completely reworded. Give rewordings the same `family`, and it can.
- Unknown is not the same as false. Say which one you mean.
- Do not put a hint about the answer in a question or its id.
- Aim for a mix of outcomes. If most answers are "no", a model that always says "no" looks good.
- Use fictional people. Data in `experiments/` is stored in Git.
- Always say where a file came from and who made it.

As a first size, 20 to 30 development questions, 100 final test questions and 100 training examples are enough to learn something. Small sets give wide uncertainty, and the scores page shows how wide.

## Getting help with it

- **Another person or AI:** download the brief from the experiment's Overview. It contains the goal, the formats and the rules above. Upload the zip that comes back.
- **The assistant in the lab:** connect one in Settings. It can draft files. You check them before they are added.

## The data of EXP-000

EXP-000 has its own Python code and keeps the older layout with `facts/`, `rules/`, `cases/`, `intents/` and `keys/` inside its `data/` folder. Its answers are worked out from the tables by code:

```bash
./start.sh data check                              # validate everything
./start.sh data keys SPLIT                         # work out draft answers
./start.sh data approve SPLIT --reviewer "Name"    # after a person checked them
./start.sh data render train --out my-train        # make training examples
```

Everything in it is fictional. The four demo questions have draft answers that no person has approved.
