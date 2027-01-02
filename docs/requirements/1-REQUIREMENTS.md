# 1. What this application should be

**Draft for the owner's approval, 31 December 2026.** Once approved, this is the source of truth for what gets built: if an older plan disagrees, this page wins. [AGENTS.md](../../AGENTS.md) stays the rulebook for how agents work. It says what is wanted and whether it is possible. What exists today is in [2. Gap analysis](2-GAP-ANALYSIS.md).

## Summary

> **A workbench for language models: DaVinci Resolve, but the material is a model.** An AI engineer opens a model, sees every layer, changes it, adds abilities to it, and proves with numbers whether each change helped. Every project is a self-contained experiment made of stages. The same tools work from the screen, the terminal, code and an AI agent, on a desktop or on a rented computer.

- **Almost everything you asked for is possible.** The real limits are in [section 7](#7-what-cannot-be-done). The most important one: a tool can apply any change, but only a test can say whether it helped.
- **You do not need a template for each of the 555 techniques.** They connect to a model in only **eight ways**. Build eight good sockets, and any technique can be plugged in with your own code, data and settings.
- **Most neuro-symbolic techniques never touch the model.** Of the 442 in our catalogue, 276 work completely outside it. The app must say this for each one.
- **Your six capabilities need no six training runs.** They need two kinds of outside code, one test method and at most one shared adapter.
- **Live editing works like video editing.** Switching parts on and off can be instant, like a preview. A smaller file has to be made, like a render.

See also: [gap analysis of every screen](3-SCREEN-GAP-ANALYSIS.md).

Contents: [words](#1-words) · [requirements](#2-the-requirements) · [the flow](#3-the-right-flow-for-an-experiment) · [eight sockets](#4-the-eight-sockets) · [choosing a technique](#5-choosing-a-technique) · [your six capabilities](#6-your-six-capabilities) · [limits](#7-what-cannot-be-done) · [your own code](#8-adding-your-own-code) · [what the big labs use](#9-what-anthropic-openai-and-others-use) · [decisions](#10-decisions-for-the-owner)

## 1. Words

| Word here | Meaning | In DaVinci Resolve |
|---|---|---|
| **Experiment** | One project with its own ID, data, code, models and results | Project |
| **Stage** | One step of the experiment, with a question, one change and a result | Scene on the timeline |
| **Block** | One tool that does one thing, with a declared input and output | Effect or transition |
| **Socket** | The place where a block connects to a model | Where an effect can be dropped |
| **Toolbox** | Blocks that every experiment may use | Effects library |
| **Rehearsal** | A change you try live, without saving a model | Preview |
| **Build** | Making the changed model as a new file | Render |
| **Release** | The finished model with everything it needs | Deliver |

## 2. The requirements

**From:** *You* means you asked for it. *Added* means I suggest it, because a scientific tool is weaker without it.
**Possible:** *Yes*, or *Limit* with the limit named.

### Platform and computers

| No. | Requirement | From | Possible |
|---|---|---|---|
| 1 | Runs on the desktop with its own graphics cards | You | Yes |
| 2 | The same app runs in Docker, at home or on a rented server | You | Limit: on a server it needs a login and an encrypted connection first |
| 3 | Shows processors, memory, graphics cards and drives, and which program can use which | You | Yes |
| 4 | You decide what a job may use: which card, how much memory, and which model parts sit on the card, in memory or on the drive | You | Yes |
| 5 | You choose the program that serves the model, including your own llama.cpp build, and compare builds on the same questions | You | Yes |
| 6 | A rented computer appears as one more place where a job can run | You | Yes. The highest price is agreed first |
| 7 | Long work can be stopped, continues after a crash, and never blocks the screen | Added | Yes |
| 8 | Nothing leaves the computer unless you choose it | Added | Yes |

### Experiments and stages

| No. | Requirement | From | Possible |
|---|---|---|---|
| 9 | An experiment is self-contained. Its data, code, models and results belong to its ID only | You | Yes |
| 10 | An experiment has stages. Each has a question, a plan, inputs, one change, a result and a decision | You | Yes |
| 11 | Everything you add can be tied to the experiment and, if you want, to one stage | You | Yes |
| 12 | Plans and progress are visible: planned, running, worked, did not work | You | Yes |
| 13 | Any stage can be compared with any other, and always with the unchanged model | You | Yes |
| 14 | Global tools are separate from what an experiment owns. An experiment that uses one records its exact version | You | Yes |
| 15 | A finished stage can be run again with the same data, code, model and settings | Added | Limit: some graphics card work gives tiny differences between runs |
| 16 | A stage can branch, to try two ways from the same point | Added | Yes |
| 17 | A whole experiment can be saved to a file and brought back | Added | Yes |

### The model bench

| No. | Requirement | From | Possible |
|---|---|---|---|
| 18 | Load any open model. Gemma first | You | Limit: its weights must be available and fit your memory |
| 19 | See every layer, its parts, sizes and settings | You | Yes |
| 20 | Switch off, weaken, strengthen or steer parts live, and see the answer change | You | Limit: on original PyTorch models. A finished GGUF file allows very little |
| 21 | Prune, remove, move, merge or compress into a new copy. The original never changes | You | Yes |
| 22 | Rehearse a change before building it | Added | Yes, for most changes |
| 23 | Work down to one attention head, channel, expert or tensor | You | Limit: the model's structure decides which cuts are possible |
| 24 | Look inside: what each layer would answer, what it pays attention to, which part caused an answer | Added | Limit: named "features" need extra files. For Gemma 4 E2B and E4B, I found a [published set](https://huggingface.co/decoderesearch/gemma-4-saes) that covers three layers each. I found none for the 12B |
| 25 | Attach several adapters, switch them, and set their strength | Added | Yes |
| 26 | Train a damaged model back after a cut, then check it | Added | Yes. How much returns must be measured |

### Blocks and capabilities

| No. | Requirement | From | Possible |
|---|---|---|---|
| 27 | Eight sockets cover every technique ([section 4](#4-the-eight-sockets)) | Added | Yes |
| 28 | Each capability says how it is applied, and whether it changes the model or works outside it | You | Yes |
| 29 | A catalogue to choose from: first the broad group, then the detail | You | Yes |
| 30 | No ready-made template for every technique. You shape a block for your use case | You | Yes |
| 31 | Your own properties, and one or many data sets for each capability | You | Yes |
| 32 | Your own code from the code folder, in every socket | You | Yes |
| 33 | Your own code from the screen: write, paste or upload Python | You | Limit: safe on your own computer. On a server it must run in a closed container |
| 34 | A block is tested on its own example before it can be used | Added | Yes |
| 35 | Blocks can be chained on screen, output to input | Added | Yes, when the types match |
| 36 | The same knowledge can be tried in several places, such as in the prompt, as a check, or trained in | Added | Yes |
| 37 | What works outside the model is labelled and well described | You | Yes |
| 38 | A block starts private. You can share it with every experiment | You | Yes |

### Data

| No. | Requirement | From | Possible |
|---|---|---|---|
| 39 | Any number of files: CSV, Excel, JSON, databases, graphs, documents | You | Yes |
| 40 | Data jobs as visible steps: source, build, split, check, review | You | Yes |
| 41 | Checks for leaks, doubles, contradictions and unreviewed answers | Added | Yes |
| 42 | One fingerprint over a whole data package: sources, code and result | Added | Yes |

### Measuring

| No. | Requirement | From | Possible |
|---|---|---|---|
| 43 | Targets for the model (right answers, speed, size) and for the goal of the use case, set before the test | You | Yes |
| 44 | The unchanged model is tested first, on the same questions | Added | Yes |
| 45 | Every score shows its uncertainty, and says when there are too few questions | Added | Yes |
| 46 | Your own measures and marking | You | Yes |
| 47 | Each step is scored separately, so a lookup mistake is not blamed on the model | Added | Yes |
| 48 | A check for side effects: did general skills get worse? | Added | Yes |
| 49 | Charts, tables to download, and a printable report | You | Yes |
| 50 | Wrong answers are grouped by cause | Added | Limit: an AI can suggest the cause, a person confirms it |

### Working in it

| No. | Requirement | From | Possible |
|---|---|---|---|
| 51 | The same work from the screen, the terminal, a Python kit (SDK) and an agent | You | Yes |
| 52 | A code editor in the app | You | Yes |
| 53 | A terminal in the app | You | Limit: at home only. On a server it would give a visitor the whole machine |
| 54 | A guide that recommends the next step and says why | You | Limit: advice, not a promise |
| 55 | One history: what changed, when, and by whom or which agent | Added | Yes |

### Leaving the lab

| No. | Requirement | From | Possible |
|---|---|---|---|
| 56 | Package the model with its outside parts, and test the package again | Added | Limit: some changes run only in some serving programs |
| 57 | Model card, licences and parts list | Added | Yes |

## 3. The right flow for an experiment

```mermaid
flowchart LR
  A["1. Goal"] --> B["2. Targets"] --> C["3. Data"] --> D["4. Unchanged<br/>model"]
  D --> E["5. Find the<br/>cause"] --> F["6. Choose<br/>one change"] --> G["7. Rehearse"] --> H["8. Build<br/>and check"] --> I["9. Test and<br/>decide"]
  I -- "next stage" --> E
  I -- "good enough" --> J["10. Release"]
```

| Step | You decide | What must be ready |
|---|---|---|
| 1. Goal | What should the model do, for whom, and what must never happen? | One right and one wrong example |
| 2. Targets | How good is good enough? What must not get worse? How large and slow may it be? | Numbers, written before any test |
| 3. Data | Which facts, rules and questions? Who checked the answers? | Separate questions for development, training and the final test |
| 4. Unchanged model | How well does it do already? | A test of the plain model. **Everything later is compared with this** |
| 5. Find the cause | Did it misunderstand, lack a fact, break a rule or use the wrong format? | Wrong answers, grouped |
| 6. Choose one change | Which socket fits the cause? Start outside the model, because that is quick and easy to undo | One block with its data and settings |
| 7. Rehearse | Does it do anything on a few examples? | No new model file yet |
| 8. Build and check | Make the copy, if the change needs one | A copy that loads and still works |
| 9. Test and decide | Keep it, drop it, or ask more questions? | Same questions as step 4 |
| 10. Release | Where will it run? | The package gives the same answers outside the lab |

**A stage is one trip through steps 5 to 9.** For example: stage 1 plain large model, stage 2 with outside rules, stage 3 a small model with an adapter, stage 4 the small model compressed.

**Which change fits which cause:**

| The model... | Try first | If that is not enough |
|---|---|---|
| lacks a fact | Give it the fact (step block) | Do not train facts in. They change |
| misunderstands the request | Clear definitions and examples | Train an adapter |
| breaks a rule | Let code apply the rule | Train on cases just below, at and above each limit |
| writes the wrong format | Limit what it may write (word filter) | Train an adapter |
| is right by luck | Matched pairs, to prove it | Train on such pairs |
| is too large or slow | Compress | Prune and train back, or teach a smaller model |

## 4. The eight sockets

**Is there one way to add semantic parsing, or fifty?** The catalogue lists 42 techniques for turning language into symbols. They differ inside, but 39 of them have the same shape: **text in, structured record out**. So the app needs one socket for them, and your code decides what happens inside.

That holds for the whole catalogue. All 555 techniques sort into 15 shapes, and those shapes connect in eight ways:

| Socket | Goes in | Comes out | How it is applied | Changes the model? | Techniques |
|---|---|---|---|---|---|
| **1. Step** | A question with what is known so far | The same, with something added or checked | Code before, between or after the model's answers | No | 268 |
| **2. Word filter** | The text so far and the possible next words | Which words are allowed or preferred | Runs at every word while the model writes | No, but it changes what it can say | 32 |
| **3. Layer part** | The signals inside the model | Changed signals, or a reading | A new part or a hook inside a layer | Yes, or while it runs | 64 |
| **4. Trainer** | A model and examples | An adapter or a new model | Training: LoRA, QLoRA, distillation, preferences | Yes | 57 |
| **5. Model operation** | A model | A new model | Prune, merge, compress, rearrange | Yes | 28 |
| **6. Data job** | Files, or a model | Files: examples, a graph, rules | Runs before training or testing | No, but it feeds training | 64 |
| **7. Measure** | Answers and what is right | Numbers | Runs after a test | No | 21 |
| **8. Runner** | A model | A running model, or a package | The program that serves it, such as llama.cpp | No | 21 |

```mermaid
flowchart LR
  Q["Question"] --> S1["1. Step<br/>facts, parsing"] --> M
  subgraph M["The model"]
    L["3. Layer part"] --> W["2. Word filter"]
  end
  M --> S2["1. Step<br/>rules, checks"] --> A["Answer"] --> ME["7. Measure"]
  D["6. Data job"] --> T["4. Trainer"] --> M
  O["5. Model operation"] --> M
  R["8. Runner"] --- M
```

**What every block declares**, whatever its socket: name, input, output, properties, files it reads, whether it changes the model, what it costs, one example with the expected result, and where it cannot be used. The app builds the form, the checks and the documentation from that.

**One input and one output is enough** when each is a record with named fields, not a single value. A block that needs three data sets lists three files. A block with several rounds, such as "check and ask again", is a step that may call the model.

**How far this can be trusted.** The counts come from [our own catalogue](../reference/README.md). It was written by AI from papers and documentation, and no expert has reviewed it. The grouping shows that the sockets are enough on paper. The proof is building your six capabilities with them.

## 5. Choosing a technique

Ten plain questions replace a list of 442 neuro-symbolic techniques. Behind each stands a searchable group.

| What should the model gain? | Techniques | Usually applied |
|---|---|---|
| **Understand** the request and turn it into fields, queries or logic | 42 | Outside, as a step |
| **Know** facts and how they relate: graphs, ontologies, memory | 40 | Outside, as a step |
| **Decide** by rules, logic, calculation or probability | 78 | Outside, as a step |
| **Think in steps**: plan, search, use tools, try again | 45 | Outside, around the model |
| **Be checked** against records, rules or tests | 41 | Outside, after the answer |
| **Write only what is allowed**: a format, a grammar, a vocabulary | 34 | While it writes |
| **Learn** a behavior from examples or rules | 43 | Training |
| **Have it built in**: new layers, memory, steering | 52 | Inside the model |
| **Discover** rules, graphs or formulas from data | 35 | Data job |
| **Handle the real world**: planning, time, space, physics | 32 | Mostly outside |

Two more groups are not neuro-symbolic: 35 **general methods**, such as worked examples or voting, and 78 **optimizations**.

**How deep do the 442 reach?** Sorted by the deepest place each one can act:

| Deepest place | Techniques |
|---|---|
| Changes weights or layers | 102 |
| Reads or shifts signals inside | 12 |
| Limits the next word | 34 |
| Changes only training goals or data | 18 |
| **Stays outside the model** | **276** |

**Maturity matters more than number:** 179 of the 555 are marked as research. The app should show that before you choose one.

## 6. Your six capabilities

Taken from [your guide](../Applied-Neurosymbolic-Techniques.md). All six use the same examples, and your guide already says that they need no six training jobs.

| Capability | Goes in → comes out | Outside the model | Inside the model | Socket |
|---|---|---|---|---|
| **1. Semantic parsing and context** | Conversation → fields, or one question back | Definitions in the prompt, a fixed answer format | Adapter, if the same mistake returns | Step, word filter, trainer |
| **2. Knowledge graph and ontology** | The chosen person or thing → only its own records | Code looks up the facts and checks the links | Nothing. **Do not train facts in** | Step |
| **3. Multi-hop reasoning** | Records → decision with the chain of records | Code follows the same links and compares | Adapter, with near-identical right and wrong cases | Step, trainer |
| **4. Symbolic rules** | Fields and facts → decision with reason | A rule engine decides | Adapter, so the model follows a rule it is given | Step, trainer |
| **5. Symbolic verification** | Answer and records → pass or fail, with reason | Always outside, or it would check itself | Failures can become new training examples | Step |
| **6. Counterfactual pairs** | Two cases that differ in one fact → did the answer change correctly? | It is mainly a **test** | Such pairs are also good training data | Measure, data job |

**In what order:** plain model, then the outside parts one at a time, then one adapter for the mistakes that remain, then the smaller model, then compression.

**The hard question your experiment asks** is whether the small model learned the behavior or the software did the work. So the model's own first answer is always saved and scored before any code corrects it.

## 7. What cannot be done

| Wish | Why not | What to do instead |
|---|---|---|
| Know in advance that a technique will help | No theory predicts it for your model and data | Test cheaply and early |
| Plug in reasoning like a video effect, with no data | The app can connect it. It still needs your facts, rules or examples | Start from what you have, and let the app list what is missing |
| Open models such as Claude or GPT | Their weights are not available | Test and wrap them from outside |
| Shrink a model live on screen | A smaller shape is a different file | Rehearse live, then build |
| Edit a finished GGUF file like an original | It is packed for running, not for changing | Edit the original, then convert |
| Delete layers from Gemma 4 E2B or E4B | Their layers share information | Switch layers off, prune channels, or use the 12B, where it is possible |
| Use every change in every serving program | A new layer has no code in llama.cpp | Choose the target program before you build |
| Prove that a model always obeys a rule | Training only makes it more likely | Let outside code enforce rules that must hold |
| Guarantee that uploaded code is harmless | No scan can prove it | Run only code you trust, or use a closed container |

### Your idea: weights on the solid state drive

**It is possible, and a good experiment, but for most models it will not be only a tad slower.**

- A dense model such as Gemma 4 12B reads almost **all** of its weights for **every** word. Whatever is not in memory comes from the drive each time.
- Your 4-bit 12B file is 6.87 GB. I measured **0.79 GB/s** on your C: drive, in one simple read of 3 GB while the computer was in use. If all weights came from the drive, that means **about 9 seconds for each word piece**. At 3.5 GB/s it would still be about 2 seconds.
- **It fits mixture-of-experts models far better**, because they use only some experts for each word. In a [trial for llama.cpp](https://github.com/ggml-org/llama.cpp/discussions/23324) on a Mac, a 30B model of this kind went from 38 to 29 word pieces per second and saved about 8 GB, or to 12 per second and saved about 21 GB. The author also ran it on a Mac with 16 GB, at 13 per second. It is an experiment, not part of the normal llama.cpp as far as I found.
- Apple's paper [LLM in a flash](https://arxiv.org/abs/2312.11514) ran models up to twice the size of the memory, by loading only the parts that would be active.
- **You also have 96 GB of normal memory.** Use it before the drive.

What the lab needs for this: choose your own llama.cpp build, set what sits where, and test both builds on the same questions for speed **and** answers. That is requirements 4 and 5.

## 8. Adding your own code

**Yes, you can upload a Python file and use it, as long as it says which socket it fits.** This is how [ComfyUI](https://docs.comfy.org/custom-nodes/backend/server_overview) works: each custom node is a Python class that declares its inputs, outputs and the function to call.

An example of how a block could look. **This is a proposal, not something that works today:**

```python
from lab.blocks import Step, Field, File

class PolicyRules(Step):
    """Applies a policy table to the facts. Does not change the model."""
    takes = {"role": str, "years": int, "service": str}
    gives = {"decision": str, "reason": str}
    files = {"policy": File("table")}
    missing = Field("What to do when a fact is missing", choices=["ask", "refuse"])

    def run(self, case):
        ...
```

| Step | What happens |
|---|---|
| 1. Add | Put the file in the experiment's folder, or write, paste or upload it on screen |
| 2. Read | The app reads what the block declares and builds its form |
| 3. Check | The block runs its own example in a separate process, with a time and memory limit |
| 4. Tie | You choose the stage. The experiment records the exact version |
| 5. Use | It appears beside the built-in tools, in this experiment only |
| 6. Share | If you want, it goes to the toolbox for every experiment |

**One folder for each experiment, one layout for all:**

```text
experiments/EXP-002/
├── experiment.yaml     goal, targets, stages, and what belongs to which stage
├── blocks/             your code
├── data/ knowledge/ documents/ prompts/
├── models/ adapters/   what this experiment made
├── tests/              results, by stage
└── release/
```

**What about a service or a whole class library?** If it answers over an address, a small step block calls it. If it is a library, the block imports it. The app never needs to understand the inside.

## 9. What Anthropic, OpenAI and others use

Their complete internal tools are not public. This is what they have published, with the state I found on 31 December 2026.

| Tool | What it does | For us |
|---|---|---|
| [Garçon](https://transformer-circuits.pub/2021/garcon/index.html), Anthropic, internal | Attach a probe at any named point of a model, then read or change the signals there | **The idea behind socket 3.** The code is not released |
| [circuit-tracer](https://github.com/decoderesearch/circuit-tracer), from Anthropic's published method, MIT | Shows which inner features led to an answer, and changes them | Later. It needs special files for the layers, and its own list has them for Gemma 2 and 3, not for Gemma 4 |
| [SAELens](https://github.com/decoderesearch/SAELens), MIT | Trains and loads files that give names to what a layer reacts to | Can load the published files for Gemma 4 E2B and E4B |
| [Neuronpedia](https://github.com/hijohnnylin/neuronpedia), Apache 2.0 | A site to look at features and circuits, and to steer a model | Learn from its screens. It lists Gemma 4 E2B and E4B |
| [Petri](https://www.anthropic.com/research/donating-open-source-petri) and [Bloom](https://www.anthropic.com/news/bloom), started by Anthropic, MIT | An AI tests how a model behaves in many situations | Later, for unwanted behavior |
| [Transformer Debugger](https://github.com/openai/transformer-debugger), OpenAI, MIT | Asks why a model wrote word A and not B, and steps into the layers | **Copy the question, not the code.** Its library is for GPT-2 models |
| [Circuit sparsity](https://github.com/openai/circuit_sparsity), OpenAI, Apache 2.0 | Studies specially trained, very sparse models | Research only |
| [Tinker](https://tinker-docs.thinkingmachines.ai/tinker/), Thinking Machines | A few small training commands, with your own training goal | The idea for socket 4. It is a paid service |
| [TransformerLens](https://github.com/TransformerLensOrg/TransformerLens), MIT | Read and change signals at every point of many models | **Best candidate to adopt.** Its own list marks Gemma 4 E2B and E4B as verified, 12B not |
| [Inspect](https://inspect.aisi.org.uk/), UK AI Security Institute, MIT | Tests built from data set, solver and scorer, with extensions and closed containers | Adopt its test format, or import its results |
| [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness), MIT | Standard benchmarks | Adopt it for side effects (requirement 48) |
| [mergekit](https://github.com/arcee-ai/mergekit), LGPL 3.0 | Merges models and stacks layers | Offer it as a model operation |
| [ComfyUI](https://github.com/Comfy-Org/ComfyUI), GPL 3.0 | A visual board of blocks, with your own Python blocks | **The best example of what you describe.** Copy the idea, because its licence is strict |
| [Monaco](https://github.com/microsoft/monaco-editor) and [xterm.js](https://github.com/xtermjs/xterm.js), MIT | The editor of VS Code, and a terminal, for web pages | Adopt both for requirements 52 and 53 |
| [Transformer Lab](https://github.com/transformerlab/transformerlab-app), AGPL 3.0 | The closest product: load, train, test and extend models in one app | **Do not build on it.** It was archived on 13 December 2026 and is no longer maintained |

**What this comparison teaches:**

1. Research tools look inside very well, but do not manage experiments, data or releases.
2. Training tools train very well, but do not show why something worked.
3. I found none that joins model surgery, neuro-symbolic parts and proof in one place. That is the reason for this application.
4. The successful extensible ones have **one small contract for custom code**, not a long list of features.

## 10. Decisions for the owner

| No. | Question | My suggestion |
|---|---|---|
| 1 | Is this the definition you want? | Correct it first. Everything else depends on it |
| 2 | Eight sockets instead of ready-made techniques? | Yes, and prove them with your six capabilities |
| 3 | You said earlier that the app will stay on this computer. Now you also want the cloud. Which first? | Desktop first. Then the same app in Docker at home, then on a server with a login |
| 4 | May code be added from the screen? | Yes, on your own computer |
| 5 | A terminal in the app? | Later. VS Code does this well today |
| 6 | Which old plans go to the archive once this is approved? | All of `docs/plans` and the checklist and roadmap in `docs/vision` |

**How this fits the rules in [AGENTS.md](../../AGENTS.md).** Its requirements every requirement still hold. This page makes them concrete and adds stages, Docker, choice of hardware and serving program, code from the screen, and a guide.
