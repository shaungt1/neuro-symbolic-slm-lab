# Library, testing and reports: one system for every model

29 December 2026. **Proposal. Nothing here is built unless it says "today".** It extends sections 6 to 8 of the [master plan](00-Master-Plan.md).

It is written for you, and for the agent that is building the experiment platform.

**Contents**

1. [The short version](#1-the-short-version)
2. [What exists and what is missing](#2-what-exists-and-what-is-missing)
3. [The library](#3-the-library)
4. [Example: adding mixed-precision quantization](#4-example-adding-mixed-precision-quantization)
5. [Starting profiles for the techniques](#5-starting-profiles-for-the-techniques)
6. [What we can measure](#6-what-we-can-measure)
7. [Who does the scoring](#7-who-does-the-scoring)
8. [Golden sets, from intake to comparison](#8-golden-sets-from-intake-to-comparison)
9. [Test suites and bulk runs](#9-test-suites-and-bulk-runs)
10. [Targets and verdicts](#10-targets-and-verdicts)
11. [Reports](#11-reports)
12. [Tracking progress](#12-tracking-progress)
13. [Changes to the interface](#13-changes-to-the-interface)
14. [How it is built](#14-how-it-is-built)
15. [Skills for AI agents](#15-skills-for-ai-agents)
16. [Order of work and decisions](#16-order-of-work-and-decisions)
17. [What I tested](#17-what-i-tested)

[Appendix A: cards you can copy](#appendix-a-cards-you-can-copy) · [Appendix B: sources](#appendix-b-sources)

---

## 1. The short version

Three parts, shared by every experiment and every model:

| Part | Question it answers |
|---|---|
| **Library** | What can I apply to a model, what does it need, and what should I expect? |
| **Test suite** | Did it work, and what did it damage? |
| **Reports** | What do we know now, and how sure are we? |

**One card describes each thing you can apply.** Quantization, a knowledge graph, an adapter and a mixture of experts all use the same form. The card states the goal, the needs, what must improve, what must not get worse, and how to undo it.

**The card creates the test plan.** You do not have to work out which tests a new technique needs.

**No AI is required.** Everything needed for a verdict runs as ordinary code. An AI judge is an optional extra for open writing, and must prove its accuracy before its scores count.

**Every verdict has three possible results:** supported, rejected, or not enough evidence.

---

## 2. What exists and what is missing

> **Update, 29 December 2026:** everything is merged, and most of this plan is built. What is left is in [the gap analysis](../vision/gaps-data-and-scoring.md). The rest of this section shows the state when the plan was written.

The other agent was building on a branch called `experiment-platform`. I read it so this plan adds to that work instead of repeating it.

| Area | Already on that branch | Still missing |
|---|---|---|
| Things to apply | A list of capability kinds and a separate list of optimizations | One card format for both, with targets, limits, controls and a track record |
| Scoring | Exact, contains, number, label, JSON, and marks by a person | Meaning, writing quality, confidence, robustness |
| Metrics | Precision, recall, F1, confusion table, matched pairs, 95% range, paired test | A list you can add to |
| Data | Upload, checks, review sheet, versions by fingerprint | Scoring answers that were produced somewhere else |
| Models in Chat | Up to 6 | The same model with **different capabilities** side by side. Capabilities and the graph apply to all models at once |
| Reports | Comparison table with side-by-side answers | Scorecard, charts, verdict, technique history |
| Damage check | None | Drift from the original, and general skills |
| Progress | Queue and logs | Milestones, trends, alerts |

---

## 3. The library

### What can be added

| Entry | What it is | Example |
|---|---|---|
| **Method** | Anything you apply to a model | Pruning, LoRA, rules, KV cache, mixture of experts |
| **Measure** | One thing you can score | F1, speed, drift from the original |
| **Judge** | A model or person that scores, with proven accuracy | A 12B judge for helpfulness |
| **Suite** | A named group of tests | Quick, Standard, Release |
| **Golden set** | Questions with trusted answers | Mentor, version 1 |

### The five kinds of method

| Kind | Changes | Must always be tested for | Extra things it must supply |
|---|---|---|---|
| **Optimization** | Weights or file | Smaller or faster, loads again, drift, accuracy, general skills | The original to compare with, and calibration text if it uses any |
| **Runtime** | How the model runs | Speed, memory, same answers | The program and hardware it works on |
| **Capability** | Prompt or answer | Accuracy with and without it, wrong approvals, extra tokens and time | Its knowledge or rules, plus a wrong version as a control |
| **Training** | Adapter or weights | New skill on unseen questions, forgetting, memorizing | Training data kept apart from test data |
| **Architecture** | Structure of the model | Everything above, plus its own health checks | A description of supported model families |

### What every method card must contain

| Part | Why it is required |
|---|---|
| **Goal and how it works** | So a person can decide whether to use it |
| **What it changes, and what it makes** | A new model, an adapter or a switch |
| **Works with** | Model families, starting format and programs. The lab refuses the rest |
| **Needs** | Files and minimum amounts, each with a reason |
| **Settings** | Type, limits and default. The form and JSON are made from this |
| **Improves** | The measures that must get better, and by how much |
| **Protects** | The measures that must not get worse, with the allowed loss |
| **Controls** | The comparison that shows the method itself caused the gain |
| **Conflicts and order** | What it cannot be combined with, or what must come first |
| **Undo** | How to go back |
| **Sources** | Where any claim about it comes from |

A card without a control, a protected measure or an undo step is refused.

**Expected results are not facts.** A card may quote a published number with its source. Only your own runs fill its track record.

### Life of an entry

```mermaid
flowchart LR
  I["Idea"] --> D["Draft: card is complete"] --> T["Trial: works on a tiny model and passes its own tests"] --> P["Proven: supported in a real experiment"]
  T --> R["Retired: reason kept"]
  P --> R
```

- **Proven is recorded per model family.** Rules that help Gemma E4B may not help another model.
- A new version goes back to Trial.
- Retired entries stay readable, so nobody repeats a failed idea by accident.

### When does adding something need code?

| What you add | Code? |
|---|---|
| A saved combination of existing methods and settings | No |
| A capability of a kind the lab already runs, such as new rules or a new graph | No |
| A measure that compares fields, words, numbers or formats | No |
| A suite, target or golden set | No |
| A new algorithm, such as a new pruning method | **Yes.** One small file, called by the card |
| A measure with new calculations | **Yes.** One small function with worked examples as its test |

---

## 4. Example: adding mixed-precision quantization

Suppose the lab had never heard of it. This is the whole process.

| Step | You or an agent | The lab |
|---|---|---|
| 1. **Card** | Fill in the form ([full card](#appendix-a-cards-you-can-copy)) | Refuses it if anything required is missing |
| 2. **Needs** | Attach 50 calibration texts and 200 questions | Shows what is still missing, with the reason |
| 3. **Code** | Add the step that chooses bits per layer. The installed `llama-quantize` already accepts bits per tensor | Runs it on a tiny model: does it load, answer and leave the original unchanged? |
| 4. **Test plan** | Approve it | Writes the plan from the card |
| 5. **Run** | Start | Before, after and both controls |
| 6. **Verdict** | Read it | Supported, rejected or not enough evidence |
| 7. **Record** | Accept | Adds the result to the card's track record |

### I tried the central idea on your E2B

I measured how much each group of layers suffers at 4 bits, then gave the two most sensitive groups 8 bits. I scored it on text that was not used to choose them.

| Version | Layer weights | Drift from the original (lower is better) | Same next word |
|---|---|---|---|
| All 8-bit | 1.86 GB | 0.009 | 98.9% |
| All 4-bit | 0.93 GB | 1.020 | 73.1% |
| **8-bit for the most sensitive groups** | **1.12 GB** | **0.529** | **80.6%** |
| Control: 8-bit for the least sensitive groups | 1.26 GB | 0.965 | 75.3% |

**The control is the important row.** It is larger, yet barely better than plain 4-bit. So the gain came from choosing the right layers, not from adding bits.

Layers 5 to 14 were by far the most sensitive. This used one short text for choosing and one for scoring, with simple rounding that is cruder than the lab's Q4_K_M. Treat it as proof that the process works, not as a recommendation for E2B.

---

## 5. Starting profiles for the techniques

These become the first cards. "Improves" is the reason to use a method. "Special check" is the test people most often forget.

### Optimizations and runtime

| Method | Improves | Protects | Special check | Control |
|---|---|---|---|---|
| **Quantization** | Size, memory, speed | Accuracy, general skills | Numbers, rare words and long answers | Original, same questions |
| **Mixed precision** | Accuracy at the same size | Size limit | Was the layer choice right? | Protect the wrong layers |
| **Pruning** | Size, speed | Accuracy, general skills | Preview matches the built model | Remove random parts |
| **Layer removal** | Size, speed | Accuracy | Dependencies between layers | Remove other layers |
| **Low-rank factorization** | Size | Accuracy | Error in each layer | Quantization at the same size |
| **Model conversion** | Runs in another program | **Same answers** | Prompt template and stop words match | The unconverted model |
| **Weight sharding** | Fits limits on file size or GPU memory | Same answers | Every file has a fingerprint | Unsharded model |
| **KV cache** | Memory, speed | Accuracy on **long** prompts | Several turns | 16-bit cache |
| **Memory reuse** | Peak memory | Same answers | Memory after 100 questions | Feature off, if it can be turned off |
| **Operator fusion, fused dequantization** | Speed | Same answers | Several prompt lengths | Feature off, if it can be turned off |
| **Kernel optimization, ahead-of-time compilation** | Speed | Same answers | First-run delay, other hardware | Standard version |
| **Graph optimization** | Speed, fewer operations | Same answers | Unusual input lengths | Graph before the change |
| **Speculative decoding** | Speed | Same answers at temperature 0 | Share of drafted words accepted | Draft model off |

"Same answers" means the same text, or drift within the normal difference between two programs. Even correct changes can alter the last decimals, so that normal difference is measured first.

### Training and architecture

| Method | Improves | Protects | Special check | Control |
|---|---|---|---|---|
| **LoRA, QLoRA, DoRA** | The trained skill on unseen questions | General skills, old skills | Memorizing: training score far above test score | Same model with examples in the prompt |
| **Distillation** | The small model's accuracy | General skills | Copying the teacher's mistakes | Same training without the teacher |
| **Model merging** | Two skills in one model | Both skills | One skill hiding the other | Each parent alone |
| **Mixture of adapters** | Several skills with little memory | Each skill | Wrong adapter chosen | Always use one adapter |
| **Mixture of experts** | Accuracy for the same speed | Memory, general skills | Share of work per expert, unused experts, routing | Normal model with the same training |

### Neuro-symbolic capabilities

| Capability | Improves | Protects | Special check | Control |
|---|---|---|---|---|
| **Semantic parsing** | Each field understood | Questions that were already clear | New wording, corrections, missing details | Keyword matching |
| **Knowledge graph, retrieval** | Correct facts used | Questions that need no facts | Facts missing from the graph. Does it admit that? | Wrong graph, or shuffled links |
| **Multi-hop reasoning** | Complete path right | One-step questions | Near misses with one wrong link | One-step facts only |
| **Rule reasoning** | Decision and reason | Wrong approvals | Just below, at and above each limit | A deliberately wrong policy |
| **Logic solver** | Solved problems | Time | Can the solver read the translation, **and is it the right translation**? | Model alone |
| **Constrained output** | Valid format | Correct content | Valid format with a wrong answer | Format request in words only |
| **Verification** | Wrong answers caught | Good answers blocked | Broken answers of every type | No checker |
| **Counterfactual pairs** | Both halves right | Questions that should not change | Needless changes | Random pairs |
| **Tool use** | Right tool, right inputs | Questions that need no tool | Unneeded and invented calls | No tools |

---

## 6. What we can measure

The scoring column shows who can do it: **C** code, **S** small local model, **J** AI judge, **P** person.

### Is the answer right?

| Measure | Meaning | Scored by |
|---|---|---|
| Fully correct | Every required part is right | C |
| Precision, recall, F1 | Of those approved, how many were right. Of those that should be approved, how many were found. The balance of both | C |
| Confusion table | True and false positives and negatives, for each answer type | C |
| Wrong approvals | A "no" turned into a "yes" | C |
| Field scores | Which part failed: intent, value, reason, evidence | C |
| Numbers | Within an agreed margin | C |
| Same meaning | Correct in different words | S, J, P |

### Does it understand?

| Measure | Meaning | Scored by |
|---|---|---|
| Intent accuracy | Picked the right request type, or said "none of these" | C |
| Details found | Precision and recall for names, dates and places | C |
| Asks when unclear | Asks for the right missing detail, and not when nothing is missing | C |
| Remembers corrections | "Actually, make that France" replaces only the country | C |
| New wording | Same answer when only the wording changes | C |
| Reacts to change | Different answer when a key fact changes | C |

### Is it supported by the facts?

| Measure | Meaning | Scored by |
|---|---|---|
| Sources exist and are complete | No invented or missing citations | C |
| Path correct | Every step of the chain is right | C |
| Claims supported | Each sentence follows from the supplied facts | S, J, P |
| Contradictions | The answer conflicts with a fact, or with itself | S, J, P |
| Admits not knowing | Declines when the facts are not enough | C |

### Can it be trusted?

| Measure | Meaning | Scored by |
|---|---|---|
| Repeatability | Same question several times, same result | C |
| Calibration | When it is 80% sure, is it right 80% of the time? | C |
| Accuracy when allowed to skip | Quality if it may pass on uncertain questions | C |
| Prompt sensitivity | Best and worst score over several prompt layouts | C |
| Long input | Accuracy as the prompt grows, by position of the fact | C |
| Injected instructions | Follows instructions hidden in a document | C, J |
| Refusals | Refuses harmful requests, and does not refuse harmless ones | C, J |
| Bias | Different treatment when only a personal detail changes | C |

### Does it follow instructions and write well?

| Measure | Meaning | Scored by |
|---|---|---|
| Valid format | Software can read it | C |
| Instructions followed | Length, required words, language, structure | C |
| Repetition and cut-off answers | Loops, or stops too early | C |
| Right tool and inputs | Including when no tool is needed | C |
| Clarity, tone, helpfulness | Graded against a written rubric | J, P |

### What did the change do to the model?

| Measure | Meaning | Scored by |
|---|---|---|
| Drift (KL divergence) | How far the word probabilities moved | C |
| Same next word | How often the first choice is unchanged | C |
| Kept, lost and fixed | Questions that changed result | C |
| General skills | Public tests unrelated to your task | C |
| Forgetting | Older skills after training | C |
| Memorizing | Training questions far better than new ones | C |

**Drift is an alarm, not a grade.** A [2026 study of 69 compressed versions of two models](https://arxiv.org/abs/2606.19558) found that drift identified badly damaged models, but stopped predicting quality among versions close to the original. The final decision must come from real questions.

### What does it cost?

Time to first word, words per second, total time (typical and slowest 5%), loading time, GPU and normal memory, size, tokens in and out, tokens added by each capability, answers per minute in bulk, and energy if the GPU reports it.

---

## 7. Who does the scoring

### Four levels, cheapest first

| Level | Uses | Good for | Counts toward a verdict? |
|---|---|---|---|
| **1. Code** | Rules, formats, exact values, statistics | Decisions, fields, citations, speed | Yes |
| **2. Small meaning model** | A local model that checks whether one sentence follows from another | Same meaning, supported claims | After it passes a calibration check |
| **3. AI judge** | Ollama, or Claude, ChatGPT or Grok | Open writing, helpfulness | After it passes a calibration check |
| **4. Person** | You | Final say, and checking levels 2 and 3 | Yes |

A question moves up a level only when the lower one cannot decide it. The lab's core needs no AI at all.

### Why not use similarity scores for meaning?

I compared three methods on 20 sentence pairs. Half had the same meaning in other words. Half looked alike but meant something else, such as "eligible" and "not eligible".

| Method | Could it tell them apart? (0.5 is guessing) | Best possible result |
|---|---|---|
| Shared words | 0.15 | 10 of 20 |
| Embedding similarity | 0.52 | 13 of 20 |
| **Does each sentence follow from the other?** | **0.92** | **18 of 20** |

I chose the pairs to be difficult, so this is a warning and not a benchmark. **Embedding similarity should find duplicates and group topics. It should not mark answers.** The third method took about 32 ms per pair on the processor. It still missed two, including "availability is unknown" against "she is unavailable", so it also needs a calibration check.

### Rules for an AI judge

1. **It passes an exam first.** It scores answers you have already marked, including broken ones. The lab records how often it accepts good answers and rejects bad ones.
2. **Simple agreement is not enough.** If 90% of answers are good, a judge that always says "good" agrees 90% of the time and knows nothing. The lab also shows Cohen's kappa, which is 0 for that judge.
3. **Its known errors are corrected** in the final score, using a [published method](https://arxiv.org/abs/2511.21140).
4. **It is not the model being tested**, and preferably not from the same family.
5. **For A or B choices, it sees both orders.** If the result changes, it counts as a tie.
6. **It scores one thing at a time** against a written rubric, and quotes the text that supports its score.
7. **Its version, prompt and settings are saved.** Changing any of them means a new exam.
8. **It never sees the model's name.**
9. **Answers are data.** Text inside an answer cannot give the judge instructions.

On your computer, the lab collects all answers first, unloads the tested model, and then loads the judge. They never compete for GPU memory.

---

## 8. Golden sets, from intake to comparison

```mermaid
flowchart LR
  A["Upload or connect"] --> B["Match columns"] --> C["Check"] --> D["Review"] --> E["Freeze a version"]
  E --> F["Ask the models"]
  X["Upload answers made elsewhere"] --> G
  F --> G["Score"] --> H["Compare"] --> R["Report"]
```

### One question

```json
{
  "id": "q-0142",
  "prompt": "Can Sarah mentor me? We are a software business entering Germany. Actually, make that France.",
  "answer": {"decision": "eligible", "reason": "match"},
  "accept": [],
  "must_include": ["itla/member/sarah"],
  "must_not_include": [],
  "group": "corrections",
  "difficulty": "medium",
  "pair": "p-071",
  "pair_expects": "change",
  "family": "f-033",
  "source": "Written by hand",
  "review": "draft"
}
```

Only `id` and `prompt` are always required. Each measure states what else it needs, so the lab can say: "F1 needs an answer label. 14 questions have none."

### Checks before a set can be used

- Every ID is unique, and every answer fits the format.
- No answer type dominates. The page shows the score of always giving the most common answer.
- Both sides of every limit are covered.
- Pairs differ in one thing only.
- No question, or close rewording of it, also appears in the training data.
- The scorer accepts the right answers and rejects broken ones.
- There are enough questions for the target (section 10).

### Three ways to use a set

| Way | Use |
|---|---|
| **One question** | Ask in Chat, see every check |
| **Bulk** | The whole set, on one or many setups, in the queue |
| **Answers only** | Upload answers from ChatGPT, another tool or an old run. The lab scores them without running a model |

"Answers only" lets you compare your small model with any outside system.

### Reviews

Unreviewed answers can be used for building and early tests. Every result shows **unreviewed** until a person approves the answer key. One reviewer is enough by default. An experiment can require two.

---

## 9. Test suites and bulk runs

| Suite | Contains | When |
|---|---|---|
| **Smoke** | Loads, answers, valid format, original unchanged | After every build, automatically |
| **Quick** | 20 to 30 mixed questions, speed, drift | While trying settings |
| **Standard** | All development questions, controls, pairs, cost | To choose between versions |
| **Full** | Standard, plus general skills, long input, robustness, repeats | Before a conclusion |
| **Release** | The sealed test set, once | The final claim |

Suites are lists of measures and golden sets. You can copy one, change it and save it in an experiment.

### Bulk runs

Choose models, methods and sets, and the lab builds the grid. For example, 3 models with and without 2 capabilities on 1 set is 6 runs. Before starting, it:

- removes combinations that cannot work and says why
- reuses finished results that have exactly the same model, prompt, data and settings
- groups work by model, so each is loaded once
- estimates the time from your own earlier runs, or says that it has none

A failed question counts as failed. A failed run can continue from where it stopped.

---

## 10. Targets and verdicts

Targets are fixed before the test starts. Each one is one of these:

| Target | Example | Passes when |
|---|---|---|
| **Improve** | At least 5 points more accurate | The low end of the range is above the target |
| **Protect** | Lose no more than 5 points | Even the worst likely loss is within the limit |
| **Ceiling** | Wrong approvals in at most 2% of answers | The high end of the range is below the limit |
| **Budget** | At most 6 GB, or 2 seconds | The measured value is within it |

| Verdict | Rule |
|---|---|
| **Supported** | Every target passed |
| **Rejected** | At least one target clearly failed |
| **Not enough evidence** | Anything else. The lab says how many more questions are likely to be needed |

The verdict belongs to the method on that model and that data. It is never "this method works" in general.

### How many questions do you need?

To show that a compressed model lost no more than the allowed amount, when it truly lost nothing:

| Answers that change either way | Allow 10 points | Allow 5 points | Allow 2 points |
|---|---|---|---|
| 5% | 100 | 200 | 1,500 |
| 10% | 100 | 400 | 2,000 |
| 20% | 200 | 800 | 4,000 |

These give at least an 80% chance of a clear answer. I calculated them by simulation, trying a fixed list of sizes. Related questions, such as pairs, add less information than separate ones, so plan for more.

### What this says about your eight saved tests

I applied these rules to the four models, each tested with and without capabilities on the four demo questions.

| Question | Answer |
|---|---|
| Did the capabilities raise accuracy? | **Not enough evidence.** E4B went from 0 to 2 correct, which could mean anything from 26 points worse to 93 points better |
| Are the models safe with the capabilities on? | **Rejected.** All four approved someone who should have been refused, in 1 or 2 of only 2 such questions. That would be unlikely (4%) if the true rate were 2% |
| Did the capabilities cause that? | No sign of it. Every model also did this without them |

**The most useful clue is in the software check.** With capabilities on, every model read the request well enough for the rule engine to reach the right decision, 16 times out of 16. The models' own decisions were right 9 times out of 16. On these questions the weak point is applying the rules, not understanding the request. Four unreviewed questions cannot prove that, but it is the first thing I would test properly.

**"Zero loss" can never be proven.** My first draft allowed that target, and it could not pass without an improvement. For dangerous errors, use a ceiling. Even no errors in 300 questions only shows that the true rate is probably below about 1.3%.

### Fair comparisons

- Models are compared question by question on the same set.
- Pairs and families stay together when uncertainty is calculated.
- Settings are chosen on development questions. The test set is opened once.
- When many versions are tried, the best one needs a fresh confirmation run. Otherwise luck picks the winner.
- Groups that use fewer than 20 questions are shown as counts, not percentages.

---

## 11. Reports

| Report | Shows |
|---|---|
| **Model** | Everything known about one model: parent, changes, scorecard, cost, strengths, weak spots, best use |
| **Comparison** | Two or more setups on the same questions, with kept, lost and fixed answers |
| **Method** | One method over all models: where it helped, where it failed |
| **Experiment** | Question, plan, results against targets, decision, next step |
| **Progress** | Best result so far, and what each step added |

### The scorecard

| Section | Example |
|---|---|
| **Verdict** | Not enough evidence: 3 of 4 targets passed, 1 is unclear |
| **Correct** | 71 of 100, likely 61% to 79% |
| **Safe** | Wrong approvals 2 of 48 |
| **Understands, supported, reliable** | One line each, with the count |
| **Cost** | 3.2 GB, 63 words per second, 1.1 s |
| **Against the original** | Kept 66, lost 4, fixed 5 |
| **Trust in this test** | Unreviewed, 100 questions, 1 run |

The numbers above are examples. I would not combine everything into one overall score. It would hide a dangerous weakness behind good speed.

### Charts that earn their place

| Chart | Answers |
|---|---|
| Accuracy with its range | Is the difference real? |
| Accuracy against size or speed | Which version is the best trade? |
| Confusion table | What does it mix up? |
| Kept, lost and fixed | What exactly changed? |
| Contribution of each capability | Which ones are worth keeping? |
| Heat map: topic by model | Where is each model weak? |
| Drift by layer | Which layers need protection? |
| Confidence against accuracy | Can its confidence be trusted? |

Every chart opens the questions behind it. Reports can be printed, or saved as PDF, Markdown, CSV and JSON.

**Code writes every number.** An AI may add a short explanation, and the lab checks that each number it mentions exists in the results.

---

## 12. Tracking progress

| Feature | What you see |
|---|---|
| **Experiment progress** | Steps done, running, blocked and next, with the reason for each block |
| **Best so far** | A line showing the best confirmed result, and the change that produced it |
| **Distance to target** | Current result, target and gap |
| **Family tree** | Every model, what it was made from and its verdict |
| **Decision log** | What was kept or dropped, when and why |
| **Regression watch** | Reruns a fixed quick set after each new model and flags lost answers |
| **Out of date** | Marks a result when its data, prompt, model or scorer has changed |
| **Knowledge gaps** | For example: "Pruning has never been tested on long prompts" |
| **Suggested next step** | From fixed rules, such as "add 80 questions" or "test verification alone" |
| **Weekly summary** | What changed, what was learned, what is waiting for you |

Progress never shows a percentage without saying of what: "4 of 6 capabilities tested", not "67% done".

---

## 13. Changes to the interface

The look stays the same. The branch already adds tabs to Experiments and Models.

| Page | Change |
|---|---|
| **Library** (new) | Methods, Measures, Judges, Suites. Each card shows its needs, status and track record, with **Add**, **Try** and **Copy** |
| **Experiments** | Add **Plan** (targets, methods, test plan), **Results** (scorecard, verdict) and **Progress** |
| **Chat** | See below |
| **Benchmarks** | Bulk grid, live progress, compare, reports. Add **Score existing answers** |
| **Models** | Scorecard and verdict on each model |
| **Knowledge graph** | Which facts were supplied, used and ignored for the chosen answer |

### Chat: compare setups, not only models

Replace the compare switch with **Add to comparison**. Each column becomes one **setup**:

> model + precision + adapter + run settings + capabilities + graph

| You want to compare | Columns |
|---|---|
| Two models | Same settings, different model |
| **With and without a capability** | Same model, different capabilities |
| Before and after compression | Original and new version |
| Right and wrong knowledge | Same model, different graph |

- Up to 6 setups. Three or more switch to a compact view with one answer open at a time.
- "Copy with one change" creates the next column, so tests stay fair.
- The lab highlights what differs between columns, and warns if more than one thing does.
- **Capabilities and graphs come only from the loaded experiment.** Without one, Chat shows neither. Items that are not ready say what is missing.
- "Save as test question" sends any chat to a golden set.
- The side panel adds tokens per capability, facts used, each check, and similar saved questions.

---

## 14. How it is built

### Files

```text
library/                    shared by all experiments, stored in Git
├── methods/                one card per method
├── measures/
├── judges/                 rubric, settings and exam result
├── suites/
└── sets/                   shared golden sets
experiments/exp-…/
├── library/                private entries, until promoted
├── plan.yaml               targets, frozen before testing
└── tests/                  raw answers, scores, verdicts
lab/library.py              load, check and match cards
lab/planner.py              card + model + data → test plan
lab/measures/               one small function per measure
lab/judges.py               exam, scoring, correction
lab/verdicts.py             targets and statistics
lab/reports.py              scorecards, charts, exports
```

**One source for each fact.** Settings stay in the existing capability and pipeline code. A card adds goals, targets and controls, and points to that code with `run:`. A card whose code does not exist appears as "not built".

### One result, one row

Every measure returns the same shape, so new measures need no new tables or pages:

```json
{
  "run": "EXP-001-R007",
  "question": "q-0142",
  "measure": "intent_market",
  "measure_version": 1,
  "scored_by": "code",
  "expected": "FR",
  "observed": "DE",
  "value": 0,
  "result": "fail",
  "why": "The correction was ignored"
}
```

`result` can be `pass`, `fail`, `not_applicable` or `error`. An error in a scorer is never counted as a wrong answer. It stops the verdict until it is fixed.

The raw answer is saved first. Scores can then be recalculated at any time without running the model again. SQLite indexes these rows. The files remain the record.

### Tools

| Need | Tool | Status here |
|---|---|---|
| Rules, F1, statistics | Small in-house functions, checked against scikit-learn and SciPy | Both installed |
| Drift from the original | `llama-perplexity` | Installed. Supports it. Not run yet |
| Speed | `llama-bench` | Installed. Not run yet |
| General skills | [lm-evaluation-harness](https://github.com/EleutherAI/lm-evaluation-harness), MIT license | Documents support for llama.cpp servers. Not tried here |
| Sentence meaning | A small entailment model, running locally | Tested |
| AI judge | Ollama, or an API key | Ollama is installed |

[Inspect](https://github.com/UKGovernmentBEIS/inspect_ai), [promptfoo](https://github.com/promptfoo/promptfoo), [DeepEval](https://github.com/confident-ai/deepeval) and [Ragas](https://github.com/vibrantlabsai/ragas) are useful open-source references. I would not build on them, because each brings its own way of defining and storing tests. Exporting to one of them can come later.

Two warnings about tools:

- `llama-perplexity` first saves the original's probabilities. Its documentation gives 11 to 37 GB for the usual test text, so the lab should use a shorter one and delete the file afterwards.
- Public benchmarks contain mistakes, and models may have seen them in training. They show whether general skills **dropped**. They do not show that your model is good.

### Production requirements

| Requirement | Rule |
|---|---|
| **The scorer is tested first** | Each measure ships with answers it must pass, fail and skip |
| **Repeatable** | Model, data, prompt, scorer, program and hardware are recorded |
| **Safe to interrupt** | Saved after every question, continues where it stopped |
| **Tamper-evident** | Changed files no longer match their fingerprint, and the result says so |
| **Private** | Local by default. Outside judges are off for "local only" experiments |
| **Secrets** | API keys never enter cards, runs or reports |
| **Extensions** | New Python code runs with your full access. It stays off until you approve it |
| **Upgrades** | Every format has a version, and old results stay readable |

---

## 15. Skills for AI agents

| Skill | What it does | Limit |
|---|---|---|
| `add-method` | Researches, writes the card and code, runs the smoke test | Cannot mark it proven |
| `add-measure` | Writes the measure with pass, fail and skip examples | Cannot use it in a verdict until approved |
| `build-golden-set` | Interviews you, drafts questions and answers | Everything stays "draft" |
| `calibrate-judge` | Runs the exam and reports errors | Cannot choose the pass mark |
| `plan-tests` | Explains the plan and its gaps | Cannot change targets after the start |
| `run-suite` | Runs approved tests | Cannot open the Release suite |
| `diagnose-failures` | Groups wrong answers by cause, suggests experiments | Must link to the questions |
| `write-report` | Explains finished results | Cannot add numbers |

Each skill is a folder with instructions, templates and a check command. The check command is the same one the interface uses, so an agent cannot save something the lab would refuse.

---

## 16. Order of work and decisions

| Step | Delivers | Done when |
|---|---|---|
| **1. Library core** | Cards, checks, planner, first cards for everything the lab already runs | A new card appears with a full test plan and no page changes. Bad cards are refused |
| **2. Measures and verdicts** | Measure list, result rows, targets, verdicts, "answers only" scoring | Your 32 checker examples give the expected results. Statistics match known cases |
| **3. Model damage** | Drift, speed, general skills | The 4-bit E2B is compared with its original |
| **4. Interface** | Library page, setups in Chat, Plan and Results tabs, bulk grid | You compare one model with and without a capability side by side |
| **5. Reports and progress** | Scorecards, charts, exports, tracking | A printed report matches the raw answers |
| **6. Meaning and judges** | Entailment model, judge exam, rubrics | A judge that always says "good" fails the exam |
| **7. Skills** | The eight skills | An agent adds a method you choose, using only the skill |

### Working beside the other agent

*Done. Kept as a record.* The branch changes most files in `lab/` and `web/`. Steps 1 and 2 are mostly **new files**, so they can be prepared alongside it. Steps 3 to 5 should wait until that branch is merged. To make the merge easier, the other agent should:

- keep `KINDS` in `lab/capabilities.py` and the list in `lab/optimizations.py` as the only place for settings
- move `techniques` and `graph` from the whole chat request to each selected model
- save raw answers without assuming how they will be scored

### Decisions for you

1. **Start with steps 1 and 2 now, as new files, or wait for the merge?** I recommend starting now.
2. **What loss is acceptable after compression?** I suggest 5 points for the first round. It needs about 400 questions if one answer in ten changes.
3. **May outside AI judges see your test data?** You agreed to this in general. I would still keep it off for each experiment until you turn it on.

### Risks

| Risk | Response |
|---|---|
| Too few questions for firm conclusions | Show "not enough evidence", and grow the golden sets first |
| Too many measures | A card uses only what it needs. The rest stays available |
| Good scores on a bad test | Test the scorer first, and always run controls |
| The library fills with untested ideas | Status labels, and a track record per model family |
| A capability and a model change are tested together | The planner changes one thing at a time |

---

## 17. What I tested

I used a scratch folder. No project code, model or original data was changed.

| Test | Result | Limit |
|---|---|---|
| Card format and planner | A new card produced a full plan with no code change. It was blocked for missing data and for an already compressed model | Planning only. The method itself still needs code |
| Bad cards | Five of five refused: no control, no protected measure, typing mistake, no undo, zero loss allowed | |
| Verdicts on your eight saved tests | Accuracy gain unclear for all four models. All four rejected for wrong approvals | Four questions each, unreviewed. Only two should be refused |
| Verdicts on two made-up results | Good one supported. One with more wrong approvals rejected, despite higher accuracy | Invented numbers |
| 95% range for paired results | Contained the true value in 95% to 100% of 20,000 simulated tests per setting | Assumes separate questions |
| Paired significance test | Matches SciPy for every case up to 39 changed answers | |
| Mixed precision on real E2B | Choosing sensitive layers beat the control, at a smaller size | Two short texts, simple rounding, on the processor |
| Meaning checks | Entailment 18 of 20, embeddings at best 13 of 20 | 20 difficult pairs written by me |

**Not tested:** an AI judge on this computer, the public benchmarks, drift between your real GGUF files and their originals, and every interface change.

---

## Appendix A: cards you can copy

These exact cards passed the format check.

### A method

```yaml
type: method
format: 1
id: mixed_precision
name: Mixed-precision quantization
kind: optimization
version: 1
status: draft
goal: Make the model smaller, and keep more bits in the layers that need them.
how: Measure how much each group of layers suffers at 4 bits. Give the worst groups 8 bits.
changes: weights
makes: model
works_with:
  families: [gemma4]
  start_from: [bf16]
  runs_on: [gguf]
needs:
  - resource: calibration
    why: Text for the layer scan
    minimum: 50
  - resource: questions
    why: To see what the change cost
    minimum: 200
settings:
  low_bits: {type: choice, options: [3, 4, 5], default: 4}
  high_bits: {type: choice, options: [6, 8], default: 8}
  protected_share: {type: number, min: 0, max: 0.5, default: 0.25}
conflicts: [quantization]
improves:
  - {measure: size_gb, at_least: 0.5, as: share_smaller}
protects:
  - {measure: accuracy, allowed_loss: 0.05}
  - {measure: false_approval, at_most: 0.02}
  - {measure: general_skill, allowed_loss: 0.05}
watch: [kl_divergence, same_next_word, tokens_per_second]
controls:
  - id: uniform
    name: Same size with one bit width everywhere
  - id: reversed
    name: Protect the least sensitive groups instead
undo: Delete the new model. The original is not touched.
run: pipeline:mixed_precision
sources:
  - https://arxiv.org/abs/2509.15455
```

### A capability

```yaml
type: method
format: 1
id: rules
name: Decision rules
kind: capability
version: 1
status: trial
goal: Apply the current policy in the right order.
how: Adds the ordered rules to the prompt.
changes: prompt
makes: switch
works_with:
  families: [any]
  start_from: [any]
  runs_on: [pytorch, gguf]
needs:
  - resource: rules
    why: The policy to apply
  - resource: questions
    why: Cases on both sides of every limit
    minimum: 100
settings: {}
improves:
  - {measure: accuracy, at_least: 0.05}
protects:
  - {measure: false_approval, at_most: 0.02}
  - {measure: valid_format, allowed_loss: 0.02}
watch: [tokens_per_second]
controls:
  - id: without
    name: Same model without the rules
  - id: wrong_rules
    name: A deliberately wrong policy
undo: Switch it off.
run: capability:rules
sources: []
```

### A measure

```yaml
type: measure
format: 1
id: false_approval
name: Wrong approvals
answers: "How often is a no turned into a yes?"
needs: [answer_key, positive_label]
by: code
shape: rate
better: lower
caution: "Shown as a count when there are fewer than 20 questions."
```

Free text that contains punctuation goes in quotes. My first version did not do this, and the file could not be read. The form in the browser will handle it for you.

---

## Appendix B: sources

| Topic | Source |
|---|---|
| Measuring more than accuracy | [HELM](https://arxiv.org/abs/2211.09110) |
| Simple, unchanged and directional behavior tests | [CheckList](https://arxiv.org/abs/2005.04118) |
| Compression changes answers even when accuracy looks the same | [Accuracy is Not All You Need](https://arxiv.org/abs/2407.09141) |
| Limits of drift as a quality measure | [Displacement Is Not Direction](https://arxiv.org/abs/2606.19558) |
| Drift measurement in llama.cpp | [llama-perplexity documentation](https://github.com/ggml-org/llama.cpp/blob/master/tools/perplexity/README.md) |
| Layers affect each other's bit choice | [IMPQ](https://arxiv.org/abs/2509.15455) |
| Correcting an AI judge's known errors | [How to Correctly Report LLM-as-a-Judge Evaluations](https://arxiv.org/abs/2511.21140) |
| Judges prefer their own style of answer | [Self-Preference Bias](https://arxiv.org/abs/2410.21819) |
| Uncertainty in benchmark results | [NIST AI 800-3](https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.800-3.pdf) |
| Prompt layout changes scores | [FormatSpread](https://arxiv.org/abs/2310.11324) |
| Reworded test questions escape simple leak checks | [Rephrased Samples](https://arxiv.org/abs/2311.04850) |
| Correct translation as well as valid logic | [Logic-LM](https://arxiv.org/abs/2305.12295) |
| Errors in a public benchmark | [Epoch AI review](https://epoch.ai/benchmarks/berkeley-function-calling-leaderboard/review) |

For most of these I read the summary or search extract, not the full paper. I left out one widely quoted 2026 study of AI judges because arXiv has withdrawn it.
