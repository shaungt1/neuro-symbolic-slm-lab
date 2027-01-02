# Plan 1: the modular system

**Proposal. Nothing here is built.** 30 December 2026. R-numbers refer to the requirements in [AGENTS.md](../../../AGENTS.md).

**What this plan answers:** how can one app support any capability, for any use case, on any model, without knowing any of them in advance?

**The short answer:** the app stops containing methods. It becomes a small core that loads, connects, runs, documents and packages **parts**. A part is a separate package made from one of 15 **templates**. An experiment starts empty, defines its use case, and builds its own **capabilities** from parts, its own data, its own properties and, where needed, its own code.

Contents: [in plain words](#1-in-plain-words) · [how it looks to use](#2-how-it-looks-to-use) · [into the model](#3-one-capability-several-places) · [templates](#4-the-15-templates) · [a part](#5-what-a-part-is) · [any data, any property](#6-any-data-and-any-property) · [who sees what](#7-who-sees-what) · [running](#8-running-streaming-concurrent-two-way) · [cost of every method](#9-every-method-is-weighed) · [any model](#10-any-model-any-part) · [production](#11-leaving-the-lab) · [documentation](#12-documentation-one-click-away) · [library, API, SDK](#13-library-api-and-sdk) · [code structure](#14-code-structure) · [patterns](#15-patterns-chosen-and-rejected) · [what was tried](#16-what-was-tried-for-this-plan) · [examples](#17-three-unlike-use-cases) · [limits](#18-honest-limits)

---

## 1. In plain words

| Word | Meaning | Comparison |
|---|---|---|
| **Use case** | What the model has to do, for whom, and what counts as right | The job description |
| **Capability** | One thing the model must be able to do in this use case, with its purpose, data, properties and proof | A skill in that job |
| **Part** | A reusable piece of code that does one step, with declared inputs, outputs and settings | A machine in a workshop |
| **Template** | The fixed shape that a kind of part must have, so that parts fit together | A plug and socket standard |
| **Recipe** | A capability that is filled in as far as possible without your data. Every method in the [catalogue](2-CAPABILITY-CATALOGUE.md) can become one | A recipe without the ingredients |
| **Property** | Any extra detail your use case needs, such as a tolerance, a date or a confidence | A field you add to a form |
| **Release** | The changed model with everything it needs, ready to run elsewhere | The finished product in its box |

```mermaid
flowchart LR
  subgraph Lib["Library (outside every experiment)"]
    T["15 templates"]
    U["Universal parts"]
    R["Recipes"]
  end
  subgraph E["Experiment 45: starts empty"]
    UC["1. Use case"] --> C["2. Capabilities"]
    D["Its data"] --> C
    P["Its own private parts"] --> C
    C --> X["3. Test against<br/>the unchanged model"]
    X --> Rel["4. Release"]
  end
  U -- "you add it" --> C
  R -- "you add it" --> C
  T -- "you fill it in" --> P
  P -. "only when you<br/>switch sharing on" .-> U
  Rel --> Prod["Production,<br/>without this app"]
```

**What the core knows:** parts, connections, permissions, runs and releases. **What it never knows:** knowledge graphs, rules, mentors, turbines, or any other method or subject.

## 2. How it looks to use

No technical knowledge is needed for the first path. Everything technical sits behind **Show details**.

**A new experiment is empty.** It asks for the use case first:

```text
┌ New experiment ─────────────────────────────────────────────────────────────┐
│ What should the model do?      [ Say whether a steel beam is safe, and why ] │
│ Who relies on the answer?      [ Structural engineers                      ] │
│ What does a right answer look like?   [ Add examples ]  [ Add a file ]       │
│ What must never happen?        [ Call an unsafe beam safe                  ] │
│ Which model?                   [ Choose ]                                    │
│                                                       [ Create experiment ]  │
└──────────────────────────────────────────────────────────────────────────────┘
```

**Then you add capabilities.** There are three ways, and all end in the same form:

| Way | For whom | What happens |
|---|---|---|
| **Describe it** | Anyone | You write what the model should be able to do. The lab, or an AI if you allow one, suggests templates and recipes and says why. You choose |
| **Pick a recipe** | Anyone | You search the library. The form opens with everything filled in except your data |
| **Build it** | Engineers | You pick a template, get a ready folder with code, example and test, and write the part |

```text
┌ Experiment 45 · Capability: Check the beam ─────────────────── (i) ─ private ┐
│ Purpose     The load must be calculated, not guessed                          │
│ Data        beams.xlsx  →  length [Span, m]  load [q, kN/m]   ⚠ "Hall" unused │
│ Properties  safety factor 1.5 · steel grade S235 · [ + Add a property ]       │
│ Parts       Translate → Calculate (yours) → Check → Ask again                 │
│ Where       ● Beside the model  ○ While it writes  ○ Trained into it  ○ Layer │
│ Proof       40 questions · plain model first                                  │
│ Cost        +1 to 3 model calls, 2 ms calculation         [ Try one question ]│
└───────────────────────────────────────────────────────────────────────────────┘
```

**If you open experiment 45, you see experiment 45.** Its capabilities, optimizations, data, models and results. The library is a separate page, and nothing from it appears in the experiment until you press **Add**.

## 3. One capability, several places

This is the most important change. Today almost everything is text added to a prompt. **The goal is to add capabilities to the model itself (requirement 1.3).** So a capability keeps its knowledge in one form, such as a graph, rules or a calculation, and you choose where it acts. The same knowledge can act in several places, and the lab compares them.

| Place | What happens to the model | Example with the same set of safety rules |
|---|---|---|
| **Data** | It learns from examples made or chosen by the knowledge | Rules generate and label 5,000 training questions |
| **Objective** | Breaking the knowledge costs it during training | An answer that breaks a rule gets a low reward |
| **Weights** | The result is stored in an adapter or merged | The trained adapter, versioned with the rules it came from |
| **Architecture** | It gets a new layer, head or memory | A layer that reads the rule graph |
| **Hidden states** | Its inner signals are read or shifted while it runs | A detector that warns when a rule is about to be ignored |
| **Decoding** | Certain next words become impossible or less likely | Only permitted actions can be written |
| **Context** | It reads different things | The rules that apply to this question |
| **Loop** | It works with other programs in several steps | It writes the case down formally, a rule engine answers |
| **Output** | Its answer is checked, repaired or decided | The rule engine confirms or rejects the answer |
| **Evaluation** | Nothing. It is only measured | Pairs of cases on both sides of every rule |

```mermaid
flowchart LR
  K["One source of knowledge<br/>graph, rules, solver, formulas"] --> Teach["<b>Teach it</b><br/>data, objective → weights"]
  K --> Build["<b>Build it in</b><br/>new layer, hidden states"]
  K --> Steer["<b>Steer it</b><br/>decoding"]
  K --> Work["<b>Work beside it</b><br/>context, loop, output"]
  Teach --> M(["The model"])
  Build --> M
  Steer --> M
  Work --> M
  M --> Same["Same questions,<br/>same measures"]
```

**Rule of thumb the lab will show:** begin beside the model, because it is quick, reversible and proves whether the knowledge is right. Move it into the model when you need speed, independence from outside programs, or behaviour that holds without instructions. Knowledge that changes every day stays outside.

## 4. The 15 templates

A template fixes only how a part connects. What happens inside is free. The idea that a small set of building patterns describes most systems that join learning and reasoning comes from research: van Bekkum and others describe [15+ patterns and a set of elementary ones](https://arxiv.org/abs/2102.11965).

| Template | Takes in | Gives out | Must provide | Acts on |
|---|---|---|---|---|
| **Context provider** | A question | Evidence, instructions | `find()` | context |
| **Translator** | Text | A query, logic, a program, or back to text | `translate()` | loop |
| **Engine** | A formal statement | A result with its trace | `solve()` | loop, output |
| **Decoder** | The text so far | Which next tokens may follow, or their scores | `start()`, `allow()`, `accept()` | decoding |
| **Verifier** | An answer | Pass, fail or unknown, with reasons | `check()` | output, objective |
| **Controller** | A task and other parts | An answer after several steps | `steer()` | loop |
| **Trainer** | Data and an objective | An adapter or weights | `loss()` or `reward()`, `fit()` | objective, weights |
| **Data maker** | Knowledge | Training or test examples, with their origin | `make()` | data |
| **Module** | Hidden states | Changed hidden states | `build()`, `forward()` | architecture |
| **Activation hook** | Hidden states | A reading, or a shift | `watch()` | hidden states |
| **Learner** | Data or a model | Rules, a graph, a formula, a program | `learn()` | data |
| **Measure** | Answers and what is right | Numbers with uncertainty | `measure()` | evaluation |
| **Model operation** | A model | A changed model | `plan()`, `apply()`, `verify()` | weights, architecture |
| **Runtime** | A model | A running model | `load()`, `generate()`, `limits()` | how it runs |
| **Packager** | A model and parts | A release for one target | `pack()`, `prove()` | leaving the lab |

- **Optimizations use the same system** (requirement 3.4). Pruning, quantization, merging and adapters are *model operations* and *trainers*. Speed settings are *runtimes*. They are packages too, with the same documentation, permissions and tests.
- **Scoring uses it too.** A use case with its own way of scoring gets its own *measure*, in its own folder.
- **Universal methods** (requirement 3.3) are ordinary parts marked `kind: universal`: retrieval, worked examples, instructions, voting, matched pairs. They take parameters and are never listed as neuro-symbolic.
- **A new template** can be added as a package as well. The core reads the list, it does not contain it.

## 5. What a part is

A folder. That is all.

```text
load-check/
  part.yaml        what it is, needs, gives, costs, and its documentation
  part.py          the code
  examples/        input and expected output. They are also its first tests
  tests/           its own tests
```

```yaml
id: load-check
version: 1.0.0
template: engine
kind: neuro-symbolic            # or universal, or optimization
core: ">=1,<2"                  # which contract version it was written for
takes:
  case: { type: record, fields: { load: "kN/m", length: "m", modulus: "mm3" } }
gives:
  result: { type: record, fields: { stress: "MPa" } }
settings:                       # JSON Schema. The form in the app is made from it
  safety_factor: { type: number, default: 1.5, minimum: 1, title: Safety factor }
open_properties: true           # accepts properties it does not know, and hands them on
places: [loop, output]
runs: { where: worker, needs: [], network: false, deadline: 2s }
cost: { time: "O(1) for each case", memory: "O(1)", model_calls: 0, blocks: nothing }
ships: { as: python, targets: [service] }
about:                          # the documentation. All fields are required, see section 12
  simple: Calculates how strongly a beam is loaded.
  # what, how, needs, gives, why, example, customize, limits, sources
```

```python
from lab.sdk import Engine, Result

class LoadCheck(Engine):
    async def solve(self, case, ctx):
        stress = case.load * case.length**2 / 8 * 1e6 / case.modulus
        ctx.trace("bending stress", stress)
        return Result(stress=stress * self.settings.safety_factor)
```

- **The core reads `part.yaml` without running any code.** So it can show, search and check a part before it trusts it.
- **Every part passes the same contract test** before it can be used: examples give the expected output, settings outside the limits are refused, it stops when told to, it respects its deadline, and its documentation is complete.
- **Versions are exact.** An experiment writes down the version and fingerprint of every part it used. An update never changes an old result.

### A capability

A capability belongs to one experiment. It connects parts to data:

```yaml
name: Check the beam
purpose: The load must be calculated, not guessed.
never: Call an unsafe beam safe.
data:
  cases:
    from: data/beams.xlsx
    connect: { load: q, length: { from: Span, unit: ft }, modulus: Wy }
properties:
  steel_grade: { type: text, values: [S235, S355], default: S235 }
  inspected_on: { type: date }
parts:
  ask:    { use: propose-check-repeat@1.2.0, settings: { rounds: 3 } }
  calc:   { use: load-check@1.0.0, from: here }        # private, lives in this experiment
  check:  { use: limit-check@1.0.0, settings: { rule: "stress <= grade_limit(steel_grade)" } }
wires: [ "cases -> ask.task", "ask.proposal -> calc.case", "calc.result -> check.value", "check.verdict -> ask.feedback" ]
place: [loop]
proof: { questions: beam-questions, against: plain model, target: { unsafe_called_safe: 0 } }
```

You normally never see this file. The form writes it. It exists so that an engineer, an agent and Git can work with the same thing.

**Loops live only inside controllers**, with a highest number of rounds. In the file above, `ask` is a controller that owns `calc` and `check`. The connections between ordinary parts never form a circle, so a run cannot block itself.

## 6. Any data and any property

**Any data.** A part says which fields it needs. You connect your columns to them. The lab proposes connections, converts units, dates and number styles, and shows a few converted rows before you accept.

| Step | What the lab does |
|---|---|
| 1. Read | CSV, Excel, JSON, Parquet, databases, RDF graphs, documents, images, time series. A reader is a part too, so a new format is a package |
| 2. Describe | Finds columns, types, units, gaps and how many values each has |
| 3. Connect | Your column to the part's field, with a conversion if needed. Saved in the experiment, so new data runs through the same connection |
| 4. Check | Every row against the part's schema. Bad rows are listed, never dropped silently |
| 5. Report | **Columns and properties that nobody reads are named.** Today they are ignored without a word |

The connection file follows the idea of the W3C standards for [describing tables](https://www.w3.org/TR/2015/REC-tabular-metadata-20151217/) and [mapping them](https://www.w3.org/TR/csv2rdf/), written as plain YAML.

**Built-in value types:** text, number with unit, date, record, table, graph, rules, program, proof, probability, time series, document, image, tensor, dataset, model, answer, verdict. **A package can add its own type** with a schema, a checker and a preview, for example a pipe network or a molecule.

**Any property.** You can add any property to a capability, a graph link, a rule or a data row. Storing it is easy. The honest question is who uses it. There are three ways, and the lab shows which one applies:

| A property has an effect when | Example | Who can do it |
|---|---|---|
| A part already reads it | `confidence` on a link, with a graph part that supports it | Anyone |
| You use it in an expression | `temperature_rise > 1.1 * pressure_rise` | Anyone who can write a formula |
| Your own code uses it | A wear model for a bearing | An engineer or an agent |

If none applies, the lab says: "Nothing uses this property yet."

**Extending a part without copying it.** An experiment can inherit from a part and change only what differs. The original stays as it is, and every other experiment keeps using it:

```python
class TimedGraph(KnowledgeGraph):                 # private to this experiment
    def keep(self, link, question):               # one step of the original, replaced
        return link.valid_from <= question.date < link.valid_to
```

## 7. Who sees what

| Setting | Who sees and uses it | Who sets it |
|---|---|---|
| **Private** (always the start) | Only the experiment it was made in | Automatic |
| **Shared** | The experiments and models you name | You |
| **Universal** | Every experiment can add it from the library. It is still not active anywhere until added | You |

- **The switch is on every part, recipe, optimization, data set and measure.** It shows who uses it now, before you change it.
- **Only you flip it.** An agent can ask. The server refuses the change without your confirmation in the app.
- **The server enforces it.** Every request names an experiment, and the server answers only with what is assigned to it. A page cannot show, and a script cannot run, anything else. Today the server is looser than the page.
- **Sharing gives an exact version.** If the owner improves a part, others keep the old one until they choose the new one.
- **Making it universal runs a check first:** complete documentation, passed contract test, no data of the experiment inside, no use-case names in the code.
- **Taking it back:** experiments that already use it keep their copy, so old results stay reproducible. Nobody new can add it.

## 8. Running: streaming, concurrent, two-way

```mermaid
flowchart TB
  Page["Pages, SDK, agents"] <-- "one two-way connection" --> Gate["Server: checks permission,<br/>plans the run"]
  Gate <--> Run["Run controller<br/>one group of tasks for each run"]
  Run <-- "limited queues" --> IO["Waiting work<br/>files, databases, services"]
  Run <-- "limited queues" --> CPU["Worker processes<br/>solvers, private code"]
  Run <-- "limited queues" --> GPU["One model process for each card<br/>batches requests from all runs"]
  GPU --- In["Decoders, hooks and layers<br/>run here, next to the model"]
```

| Question | Answer |
|---|---|
| **What runs at the same time?** | Everything that does not wait for something else. Questions, parts and experiments share the machine through queues |
| **Who gets the graphics card?** | A queue with priorities: a person waiting in Chat first, then tests, then training. Work starts only if its measured memory fits. Nobody gets "A model is busy" |
| **How do questions share a model?** | They are batched. A request joins a running batch as soon as another one finishes, where the runtime supports it |
| **How does it stream?** | Every part can receive and send piece by piece. A checker can stop a bad answer after its first wrong step instead of at the end |
| **What does two-way mean?** | While it runs, a page, a person or another part can send something in: stop, change a setting, answer a question, correct a step |
| **What if someone is slow?** | Every queue has a limit. A full queue makes the sender wait, so memory cannot fill up. A slow page gets only the newest state and never slows the model |
| **What if a part fails?** | Each part says: stop the run, skip with a note, try again, or use another part. The default is stop, with the reason |
| **What if it hangs?** | Every step has a deadline. A worker process that does not answer is ended and replaced. The server keeps running |
| **What if the computer stops?** | Every finished step is saved under a key made from the part version, settings and input. A restart continues after the last finished step |

**How it is built:** [task groups](https://docs.python.org/3/library/asyncio-task.html) stop the remaining tasks when one fails, and [queues with a highest size](https://docs.python.org/3/library/asyncio-queue.html) make a fast sender wait. Both are part of Python. No extra framework is needed.

**Messages on the two-way connection:** `start`, `event`, `token`, `ask`, `answer`, `change`, `stop`, `done`, `error`. Each carries the run, the part and a running number, so a page that lost the connection continues where it stopped.

**Where code runs, and what that protects:**

| Where | For | Protects against |
|---|---|---|
| In the model process | Decoders, hooks and layers. They need the hidden states or act on every token | Nothing. Only parts you reviewed |
| In a worker process (default) | Private parts, solvers, everything else | Crashes, hanging, too much memory. **Not against code that means harm** |
| In a container | Code from strangers | Also harmful code. Needs Docker |

## 9. Every method is weighed

**No part is accepted without its cost card (requirement 5.3).** The card has the theory and a measurement:

| Field | Example |
|---|---|
| Time and memory by input size | `O(k)` for a question with k linked facts, after an index of `O(nodes + links)` |
| Model calls | 1 to 3 |
| What blocks | Solver, highest 2 s |
| Worst case, and what limits it | Exponential. Ends at the deadline with "unknown" |
| Measured on this machine | Median, 95th percentile and highest memory, at three input sizes |

The lab measures at three sizes and compares the growth with the claim. If the claim says "linear" and the time grows ten times faster, the check fails.

**The families, and the design that follows from their cost:**

| Family | Cost driver | What the design does about it |
|---|---|---|
| Graph lookup | Scanning all links: `O(nodes + links)` for every question | Build an index once. A lookup then costs only the links it touches |
| All paths between two things | Grows exponentially with length | Shortest paths first, with a limit on paths and time |
| Simple rules, Datalog without functions | Polynomial in the data for fixed rules | Safe to run on every answer |
| SAT, integer programs, answer sets | NP-hard or worse | Deadline, keep the best result so far, allow "unknown" |
| First-order proofs | May never end | Always a deadline. "No proof found" is not "false" |
| Constrained decoding | Runs for every token over the whole vocabulary | Prepare the allowed tokens for each state in advance, only look up at run time |
| Search over reasoning steps | Model calls: `O(width x depth)` | A budget in calls, shown before the start |
| Voting | `n` full answers | Batch them, stop early when the result is certain |
| New layers | Memory and time on every token | Measured against the unchanged model before training |
| Training | Steps x tokens | Trial with a few steps first, then an estimate from the measurement |

**Budgets to start with** (proposals, to be set by you):

| What | Budget |
|---|---|
| Work of the core for one message between parts | under 0.1 ms, 95th percentile |
| A decoder, for each token | under 5% of the model's time for that token |
| Stop pressed until work ends | under 1 s for everything that is not one long calculation on the card |
| Opening an experiment | under 0.5 s with 1,000 experiments on disk |

## 10. Any model, any part

Today the tools expect layers named like Llama's. A model built differently is refused. The proposal replaces names with structure:

1. **Open:** the lab reads the model as a tree of modules and finds its layers by structure: long lists of equal blocks.
2. **Select:** you choose by clicking, or with a rule: `layers 10 to 20`, `every attention output`, `experts used less than 1%`.
3. **Change:** remove, replace, wrap, insert, split, freeze, resize, prune, share, or attach an adapter. Each change is a *model operation*. A new kind of layer is a *module*.
4. **Verify:** shapes, a run of the changed model, unchanged parts still identical, and saving and loading gives the same answers.
5. **Heal and prove:** many cuts need training afterwards. The lab says so and compares with the original.

Knowledge about a family, such as "this one shares information between layers", becomes a small package instead of code in the core.

**A trial for this plan** used one generic tool on five tiny models with random weights: Llama, GPT-2, Mixtral, Mamba and T5. In all five it found the layers without knowing their names, inserted a new kind of layer without changing any answer, showed that the new layer can learn, and removed a layer. **Three of those five, GPT-2, Mamba and T5, cannot be changed with today's tools.**

**Limits that no design removes:** closed models cannot be opened. Models larger than your memory need rented computers. Some structures cannot lose a layer without retraining.

## 11. Leaving the lab

**Today only weights leave the lab.** Rules, graphs, checks and prompts stay behind, so a tested result cannot be repeated outside. That breaks requirement 1.4.

A **release** is one folder or container with everything:

```text
beam-check-1.0.0/
  model/            weights, adapters, and code of new layers
  parts/            the exact parts and versions that were tested
  knowledge/        rules, graphs, formulas, with their origin
  run/              a small runner, without the lab, with an OpenAI-compatible address
  proof/            test results, the questions that may be shared, model card, parts list
  release.yaml      versions, fingerprints, licences, target
```

**Before a release is called done, it runs outside the lab on the same questions, and the answers must match within the limits you set.**

**What can go where.** Production runtimes differ, so the lab says it while you design, not at the end:

| Place | Transformers | vLLM | llama.cpp (GGUF) |
|---|---|---|---|
| Weights, merged | Yes | Yes | Yes |
| Adapter | Yes | Yes | Yes |
| New layer | Yes, [with its own code](https://huggingface.co/docs/transformers/v5.13.1/custom_models) | Yes, [as a plug-in model](https://docs.vllm.ai/en/latest/design/plugin_system/) | No, unless someone writes it in C++ for llama.cpp |
| Hidden states | Yes, with hooks | Only inside a plug-in model | Only adding a fixed direction |
| Decoding | Yes, any | Yes, [loaded at the start](https://docs.vllm.ai/en/latest/features/custom_logitsprocs/), with settings for each request | Grammar or JSON Schema |
| Context, loop, output | In the runner beside it | In the runner beside it | In the runner beside it |

Packagers are parts as well. The first ones would be: a plain folder, a container, and the open [ModelPack](https://github.com/modelpack/model-spec) format for company registries. [MLflow](https://mlflow.org/docs/latest/python_api/mlflow.pyfunc.html) can follow if you use it.

## 12. Documentation, one click away

Every part, recipe, capability and optimization has the same page. **A part with an empty field is refused**, so documentation cannot fall behind.

| Field | Question it answers |
|---|---|
| In plain words | What is it, for someone who is not technical? |
| What it is | The exact definition |
| How it works | Which steps happen? |
| What it needs | Which data, knowledge, engine or access? |
| What it produces | What comes out? |
| Why it helps | Which weakness of a model does it address? |
| Example | What goes in and what comes out in a real case? |
| How to customize it | Which settings and properties can change? |
| Where it acts | Which of the ten places? |
| What it costs | Time, memory, model calls |
| How it goes to production | What is shipped, and where does it run? |
| When not to use it | Where does it fail? |
| Sources | Papers and official documentation |
| Proof in this lab | Which experiments used it, with which verdict? |

- **The info icon** (i) next to every name opens the plain words first, with the rest below.
- **The documentation page** holds all of them, with search and filters: family, place, template, cost, runs in production where.
- **The same text** is used by the app, the API and agents. It is written once, in the part.
- [Plan 2](2-CAPABILITY-CATALOGUE.md) already contains these pages for every method in the catalogue, in this structure.

## 13. Library, API and SDK

**Library:** a folder with one folder for each universal part and recipe. It can also read parts from a Git repository or an installed Python package, through Python's own [plug-in mechanism](https://packaging.python.org/guides/creating-and-discovering-plugins/).

**SDK**, in Python, for engineers and agents:

```python
from lab.sdk import Lab

lab = Lab()
exp = lab.experiments.create("Beam safety", does="Say whether a steel beam is safe, and why",
                             never=["Call an unsafe beam safe"])
exp.parts.new("load-check", template="engine")          # private folder with code, example and test
cap = exp.capabilities.new("Check the beam", purpose="The load must be calculated, not guessed")
cap.connect("cases", "data/beams.xlsx", load="q", length=("Span", "ft"), modulus="Wy")
cap.use(calc="load-check", ask="propose-check-repeat")

async for event in exp.run(cap, questions="beam-questions", against="plain"):
    print(event)                                         # streams. exp.stop(), event.reply(...) go the other way

exp.release(cap, target="container").prove()
```

**API**, used by the pages, the SDK and other programs:

| Address | Does |
|---|---|
| `GET /experiments/{id}` | Everything assigned to it, and nothing else |
| `POST /experiments/{id}/capabilities` | Add one, from a description, a recipe or a template |
| `POST /experiments/{id}/parts` | New private part from a template, or add one from the library |
| `POST /experiments/{id}/parts/{part}/check` | Run its contract test and its cost measurement |
| `PUT /experiments/{id}/parts/{part}/sharing` | The switch. Needs the owner's confirmation |
| `GET /library/parts`, `/library/recipes`, `/library/templates` | What can be added |
| `GET /library/parts/{part}/about` | Its documentation, for the info icon |
| `POST /experiments/{id}/data/connect` | Propose and check a connection |
| `WS /runs` | Start, follow, steer and stop runs |
| `POST /experiments/{id}/releases` | Package and prove |

**Command line:** `./start.sh part new|check|cost|share`, `./start.sh capability new|try`, `./start.sh release`. **Agents** use the same commands, so they cannot do more than the API allows.

## 14. Code structure

```mermaid
flowchart TB
  UI["web/ pages"] --> API["lab/api<br/>checks and passes on"]
  SDK["lab/sdk<br/>for engineers and agents"] --> APP
  API --> APP["lab/app<br/>use cases, capabilities, sharing, releases"]
  APP --> CORE["lab/core<br/>contracts, types, permissions, run controller"]
  STORE["lab/store<br/>files, index, fingerprints"] -. "implements" .-> CORE
  WORK["lab/workers<br/>processes, model process"] -. "implements" .-> CORE
  PARTS["library/parts and<br/>experiments/*/parts"] -. "implement templates of" .-> SDK
```

**The one rule:** arrows point toward the core, never away from it. The core imports no method, no page, no database and no model library. A test with [Import Linter](https://import-linter.readthedocs.io/en/stable/contract_types/) fails when someone breaks this. A second test searches the shared code for words from the experiments.

| Object | Responsibility |
|---|---|
| `Template` | The contract of one kind of part |
| `Part` | One implementation, with its settings |
| `PartStore` | Finds parts, reads `part.yaml`, checks fingerprints |
| `Access` | The only place that decides who may see and use what |
| `Connection` | Your data to the fields of a part |
| `Capability` | Purpose, data, properties, parts, place, proof |
| `Planner` | Checks types, permissions, costs and target **before** anything starts |
| `RunController` | Starts, streams, limits, stops and continues a run |
| `ModelHost` | One process for each graphics card, with batching and memory planning |
| `Release` | Packs and proves |

**On disk:**

```text
library/parts/<id>/<version>/      universal parts
library/recipes/                   recipes, from the catalogue
experiments/exp-045-beam-safety/
  use-case.yaml                    what, for whom, what is right, what must never happen
  capabilities/  parts/  data/     its own, private
  models/  tests/  releases/
  versions.lock                    exact versions and fingerprints
```

Files stay the truth. The database is only an index and can be rebuilt. That already works today and stays.

## 15. Patterns, chosen and rejected

| Chosen | Why here |
|---|---|
| **Small core with plug-ins** | Methods change every month, the way they connect does not |
| **[Ports and adapters](https://en.wikipedia.org/wiki/Hexagonal_architecture_(software))** | Models, stores and runtimes can be exchanged without touching the logic |
| **Strategy and template method** | One contract, many methods. An experiment overrides one step instead of copying everything |
| **Description separate from code** | The app can show, check and refuse a part before running it |
| **Composition of parts** | New capabilities come from new combinations |
| **Producer and consumer with limits** | Streaming without filling the memory |
| **Structured concurrency** | No forgotten tasks. When a run ends, everything in it ends |
| **Worker processes with a versioned protocol** | A crash in a part [does not take the lab with it](https://github.com/hashicorp/go-plugin) |
| **Fingerprints as names** | Finished steps can be reused, and a result says exactly what made it |

| Rejected | Why |
|---|---|
| Separate services in a cluster | One engineer, one computer. More to break, nothing gained |
| An existing agent or pipeline framework as the core | They cover context, loop and output well, for example [Haystack](https://docs.haystack.deepset.ai/docs/pipeline-loops) with typed connections. They do not reach the weights, layers and hidden states. One can still be wrapped as a part |
| One universal logic for all methods | Research such as [ULLER](https://arxiv.org/abs/2405.00532) and [DeepLog](https://arxiv.org/abs/2508.13697) works on this. It covers logic-based methods, not all capabilities. It fits well as one engine among others |
| Loading Python files directly into the server | That is what we have. One broken file stops the app |
| Everything as settings, no code | A settings file that can express everything is a bad programming language |

## 16. What was tried for this plan

Throwaway scripts outside the app, on this computer, with made-up data and no real model:

| Trial | Result |
|---|---|
| Two unlike use cases on one core of about 60 lines: turbine sensor data from a German CSV with other units, and a beam checked by calculation with a person approving | Both ran. No line of the core mentions either |
| A private part used by another experiment | Refused |
| A column nobody uses | Named |
| A part that hangs | Stopped at its deadline of 0.2 s |
| Handing over one message | 0.05 µs as a direct call, 0.9 µs through a limited queue, 36 µs to another process and back |
| Stopping 100 running parts | 0.7 ms |
| Today's graph lookup with 100,000 things and 300,000 links | 367 ms for every question |
| The same lookup with an index | 0.2 ms for every question, after building the index once in 375 ms |
| All paths between two things, up to 7 links | 435 ms, and about six times more for every further link |

**What this decides:** a worker process costs 36 µs, so it can be the default for everything except work on every token. Decoders, hooks and layers belong in the model process.

**What it does not show:** speed or quality with a real model. The scripted model in the beam trial only gave three fixed answers.

## 17. Three unlike use cases

| | Turbine failures | Drug interactions | Tender documents |
|---|---|---|---|
| **Use case** | Warn before a bearing fails | Say whether two drugs may be combined | Find duties and deadlines in contracts |
| **Data** | Sensor readings over time | A graph with evidence levels | Text and tables |
| **Extra properties** | Unit, sampling rate, wear factor | Dose, evidence level, patient group | Clause number, party, valid from |
| **Parts** | Pattern finder, **own wear model**, probability engine | Graph lookup, rule engine, verifier | Extractor, **own duty rules**, date engine |
| **Beside the model** | It explains the calculated risk | It reads the linked facts | It writes duties as records |
| **Into the model** | Trained to name the failure type from signal patterns | Training questions made from the graph, reward from the rules | Adapter for extraction, output limited to valid records |
| **Own measure** | Warning time before failure, false alarms | Dangerous combinations missed: must be 0 | Duties found, wrong duties |
| **Same for all** | Templates, connections, runs, tests, documentation, release | the same | the same |

## 18. Honest limits

- **"Any use case" means that any can be defined and extended here.** It does not mean that every method helps every use case, or that a model can learn everything. The tests decide.
- **A brand-new kind of method still needs someone to write it**, you or an agent. The system makes that a private folder instead of a change to the app.
- **Templates can turn out to be wrong.** They need a trial with very different use cases before their contract is fixed. [Plan 3](3-REPAIR-PLAN.md) has that as its first step.
- **New layers and hooks tie a release to certain runtimes.** The lab shows it in advance but cannot remove it.
