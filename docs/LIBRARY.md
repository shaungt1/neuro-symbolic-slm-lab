# The library

The library is the lab's memory. It keeps one card for everything that can be done to a model, for every way to measure it, and for every tool around it. You find it on the **Library** page, and as plain files in [library/](../library/).

## The page

The page has three shelves, because people come with three different questions.

| On the page | The question it answers | What you can do there |
|---|---|---|
| **Ready to use** | I want to change or improve a model | Choose what you want to reach, open a method, and press its button. The button adds the method to your experiment, or opens it in Pipelines with your model filled in |
| **Look it up** | I am looking for an idea, or want to know what something means | Read one of 555 methods described in research. Entries that this lab can run are marked and lead to their card. Any entry can be built in your own experiment |
| **Measures, tools and new cards** | What does a number mean? How do I add something? | Read about measures, tools and model families. Sort the inbox, add cards, see what needs upkeep |

**Look it up** is a book, not a list of things that run. It comes from [docs/reference](reference/README.md), was researched by AI, and no person in the field has reviewed it.

## The files

| Shelf | Holds | Example |
|---|---|---|
| `methods` | Capabilities, optimizations, training, architecture, running | Knowledge graph, 4-bit compression, QLoRA |
| `tools` | Packages, programs, public benchmarks, data sets | scikit-learn, IFEval |
| `measures` | What can be measured, and what to be careful about | Fully correct, false positives |
| `rubrics` | What a judge looks for in a written answer | Says only what the evidence supports |
| `families` | What is known about each family of models | Gemma 4, Qwen 3 |

## How a method grows

```mermaid
flowchart LR
  Raw["Link, note,<br/>paper, table"] --> Inbox
  Inbox --> Idea["idea<br/>name and goal"]
  Idea --> Draft["draft<br/>complete card"]
  Draft --> Trial["trial<br/>can be used here"]
  Trial -- "a test here showed it works" --> Proven["proven"]
  Trial -. "not worth it" .-> Retired["retired"]
```

A card can only be **proven** when it points to a test of this lab, a file of this project or a published source. Writing "proven" into a card is not enough: the lab refuses to save it without that evidence.

## Four ways to add something

All four end at the same check, so a card is equally trustworthy whoever wrote it.

| Way | Where | Good for |
|---|---|---|
| **By hand** | Library → Add your own → Write a card, or A table | You know what you want, or you have a list |
| **AI in this app** | Library → Measures, tools and new cards → Inbox → Draft with your assistant | One article or idea |
| **Any other AI** | Library → Add your own → With another AI. Copy the instructions, paste the answer | ChatGPT or Claude in your browser, with long material |
| **Agent in your code editor** | Ask it to follow the skill `add-to-library` or `curate-library` | Many items, daily upkeep, new code |

What each one gets is the same: the template, the allowed names, the list of what already exists, and the rules. `./start.sh library brief` prints it.

**Unstructured material** (a link, a PDF, a Word file, notes) goes to the inbox first. Nothing is lost, and nothing half-finished gets into the library. The inbox stays on this computer.

**Structured material** (Excel, CSV, TSV, JSON, YAML) is imported directly. You see first what each row will become. Complete rows become drafts, thin rows become ideas, rows without a goal go to the inbox, and names the library already has are skipped.

| Column | Write | Example |
|---|---|---|
| `name` | The usual name | Majority vote |
| `kind` | capability, optimization, training, architecture, runtime. For tools: package, program, benchmark, dataset, service | capability |
| `goal` | What gets better, in one sentence | More reliable answers |
| `how` | How it works, in one or two sentences | Asks several times and keeps the most common answer |
| `changes` | weights, file, prompt, answer, runtime or test | answer |
| `makes` | model, adapter, switch or file | switch |
| `improves` | Measure and amount, separated by semicolons | accuracy 5 points; size_gb 50% |
| `protects` | Measure and the largest loss you accept | valid_format 2 points |
| `needs` | File types an experiment must have | graph; questions |
| `controls` | What to compare it with | The same model without it |
| `undo` | How to go back | Switch it off |
| `sources` | Links | https://arxiv.org/abs/2203.11171 |

## The parts of a method card

The complete template with an explanation on every line is [library/templates/method.yaml](../library/templates/method.yaml).

- **run** points to the code: `capability:…`, `pipeline:…` or `optimization:…`. A card without it is a description.
- **preset** holds the starting values. This is how a new method is made without code. "Think step by step" is the building block *Your own instructions* with a text in `preset`.
- **works_with** names model families, file formats and abilities. From this the Library page works out which methods fit a model, and says why the others do not.
- **improves** and **protects** are the targets of a test. A loss of exactly zero cannot be proven, so it is not accepted.
- **controls** lists the fair comparisons.
- **described_by** is the name of the entry in the [reference book](reference/README.md) that explains the idea behind this method. It gives the card its example, cost and limits, and marks that entry as something that runs here. The check refuses a name that is not in the book. Leave it out when no entry is really about the same method.
- **tried** is filled by the lab when you record a result.

## Recipes on tool cards

The card of a public question set can carry a `recipe`. It says which part to take, which column is the question, which one the answer, and how answers are marked. With it, the set can be added on the Data tab in two clicks. See [public-benchmarks.yaml](../library/tools/public-benchmarks.yaml) for examples. To write one, start from the guess of `./start.sh import look OWNER/NAME`.

## A round of upkeep

`./start.sh library audit` lists what needs attention: broken cards first, then cards worth a look, then next steps. The Upkeep tab shows the same list. The skill `curate-library` does one round: read the list, take one item, write or correct one card, check, commit. An agent can repeat it for as long as you want.

```bash
./start.sh library                              # every card
./start.sh library audit                        # the work list
./start.sh library work --most 5                # the connected assistant drafts cards for the inbox
./start.sh library note --link https://… "why"  # into the inbox
./start.sh library import table.xlsx            # a preview. Add --apply to save
./start.sh library check my-card.yaml           # changes nothing
./start.sh library add my-card.yaml --by "Name"
./start.sh library plan rules --model e2b --experiment EXP-001
```

### Every day, by itself

`./start.sh library work` takes what waits in the inbox and lets the assistant you connected in Settings write drafts. The lab has to be running. Each item is at least one request to that assistant, so `--most` limits the cost. **Nothing enters the library by itself.** You accept or refuse each draft under Library → Inbox.

To run it every morning, give this command to the Windows Task Scheduler, or ask an agent in your code editor to repeat the skill `curate-library`. The agent can also correct old cards, and commits one change at a time.

## Cards for one experiment only

An experiment can keep cards of its own in its `library/` folder: `./start.sh library add card.yaml --experiment EXP-001`. Use this for something private or very specific. The shared library is in Git, so keep personal and confidential things out of it.
