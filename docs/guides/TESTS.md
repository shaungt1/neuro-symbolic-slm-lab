# Tests: how they work

<!-- Written by ./start.sh manual from lab/testguide.py and library/measures/. Change those, not this file. -->

A **test** asks a model a list of questions, compares every answer with the right answer, and counts. Its score is a number you can compare: with the original model, with another model, or with the same model after a change.

Chat shows you one answer. A test shows you whether the model is right often enough.

### The pages

| Page | What you do there |
|---|---|
| **Set up** | Say what you want to find out, choose the model and the questions, look at the check, and start. |
| **Running** | See every question being asked and marked. You can stop a test and start it again. |
| **Results** | Every test that was made. Open one to see its score, each question and answer, and every step behind it. |
| **Compare** | Put two or more tests next to each other and see what was gained, what was lost, and whether it means anything. |
| **How it works** | This text. |

### What happens in a test

1. The lab checks the settings and that the question file was not changed.
2. It writes down the exact version of the model, the questions, the settings and the program, so that the test can be repeated.
3. It loads the model and lets it give one short answer that does not count, so that the first question is not slower than the others.
4. It asks one question at a time. If capabilities are switched on, they add their part, such as facts or a check.
5. It marks each answer and saves it at once. If the computer stops, the finished answers are still there.
6. It adds up the score from the saved answers and removes the model from the graphics card.

The questions are asked one at a time, never side by side. That way the numbers for speed can be compared.

### How to read a score

A score always has two parts: the share of right answers, and the **likely range** around it.

Suppose a model gets 16 of 20 questions right. That is 80%. But with other questions of the same kind it could have been 13 or 18. The likely range says this: the true share is probably between 58% and 92%. With 200 questions and the same 80%, the range is 74% to 85%.

- **Two ranges that overlap a lot**: the test cannot tell the models apart.
- **Two ranges that do not touch**: the difference is almost certainly real.
- **Something in between**: compare the tests question by question, on the page Compare. That is more exact than comparing two ranges.

### How a comparison decides

Questions that both models get right, or both get wrong, say nothing about the difference. Only the questions where they **differ** count. If the second model gained 9 and lost 1, that is hard to explain by luck. If it gained 5 and lost 4, it is like tossing a coin.

The lab works out how often luck alone would give a split at least that uneven. Below 5% is usually taken as a real difference. This is the exact McNemar test.

If the change has a card in the library, the card also names **targets** that were written before the test, for example “at least half the memory, and at most 2 points worse”. The lab then says one of three things:

| Verdict | Meaning |
|---|---|
| **Supported** | Every target is met, even at the unlucky end of its likely range. |
| **Rejected** | At least one target was clearly missed. |
| **Not enough evidence** | Neither is certain. The lab estimates how many questions would settle it. |

### Rules that keep a test honest

1. Test the plain model first, then change one thing at a time.
2. Never train on questions that you test with.
3. Keep the final test closed until the end, and run it once.
4. Confirm the right answers before you trust a score. A wrong right answer makes a good model look bad.
5. Read the wrong answers. Sometimes the marking is too strict, and not the model wrong.

## What do you want to find out?

### Find out how good one model is

The model answers every question of a set, and the lab counts how many answers are right.

**Use it when.** You have a new model and want a first number. This is also the starting line that every later change has to beat.

**What will run.** One test for each question set you choose.

**How to read the result.** Look at the share of right answers together with its likely range. Then open the wrong answers and read a few of them. They show what to work on.

**Be careful.** One number says nothing about whether a change helped. For that you need a second test on the same questions.

**Example.** A model answers 40 practice questions and gets 28 right. That is 70%. With only 40 questions the true share probably lies between 55% and 82%.

### Find out whether a change helped

The model before the change and the model after it answer the same questions. The lab compares them question by question.

**Use it when.** You quantized, pruned, trained or merged a model, and want to know what you gained or lost.

**What will run.** Two tests for each question set: one for the model before, one for the model after.

**How to read the result.** Look at which questions were gained and which were lost. The lab says how likely such a difference is when both models are in truth equally good.

**Be careful.** Change only one thing between the two models. When two things changed, nobody can say which one made the difference.

**Example.** A quantized copy is four times smaller. It loses 2 questions and gains 1. That difference is too small to mean anything, so the smaller model did not get measurably worse.

### Find out which model is best

Several models answer the same questions, one after another, under the same conditions.

**Use it when.** You have to choose between models or between versions of a model.

**What will run.** One test for each model and each question set.

**How to read the result.** Compare all of them with one reference, for example the model you use today. Look at size and speed as well: the best score is not always worth a model that is three times larger.

**Be careful.** The more models you compare, the easier it is for one of them to win by luck. Test the winner once more on questions that you did not use for the choice.

**Example.** Three models score 71%, 74% and 75%. Their likely ranges overlap, so the test cannot name a winner. The smallest one may be the sensible choice.

### Find out what each capability adds

One model answers the same questions several times: plain, and with the capabilities of this experiment switched on in different combinations.

**Use it when.** You added something to the model, such as a knowledge graph, rules or an answer check, and want to know which part does the work.

**What will run.** One test for each combination. You see the list before you start.

**How to read the result.** Compare every combination with the plain model. A capability that scores no better than the plain model adds nothing by itself.

**Be careful.** Many combinations take long. Start with the plain model and everything together. Take it apart only when the two differ.

**Example.** Plain 52%, with the graph 69%, with the graph and the rules 70%. The graph does the work, and the rules add nothing measurable on these questions.

### Find out whether you need a model at all

Ordinary software without any AI answers the same questions as the model.

**Use it when.** The task follows fixed rules, and a small program might do it as well.

**What will run.** One test for the model and one for each program you choose.

**How to read the result.** If the program scores as well as the model, the model is not needed for this task. The program is faster, cheaper and always gives the same answer.

**Be careful.** The program can only answer what its rules cover. Look at the questions that it got wrong before you decide.

**Example.** The rules alone answer 91% and the model 88%. For these questions the rules are the better product.

### Mark the answers of a model that runs somewhere else

You take the questions along as a file, let another model answer them, and bring the answers back. The lab marks them like its own.

**Use it when.** The model runs in the cloud or on another computer, and the lab cannot start it.

**What will run.** Nothing runs here. The lab only marks the answers that you bring.

**How to read the result.** The result stands in the same list as your own tests, and can be compared with them. It is labelled as brought in.

**Be careful.** The lab cannot know how the answers were made, so there are no numbers for speed or memory. The file with the questions does not contain the right answers.

**Example.** You want to know how far your small model is from a large one in the cloud. Both answer the same 100 questions.

### The combinations of capabilities

| Combination | What it shows |
|---|---|
| Plain model | The model on its own, with nothing added. Everything else is compared with this one, so it should always be there. |
| Each capability alone | One test for each capability, with only that one switched on. It shows what each one adds by itself. |
| Added one after another | First one capability, then two, and so on. It shows where the score rises, and where another one brings nothing more. |
| All of them together | One test with every capability you chose. This is the complete setup, as you would use it. |
| All except one | One test for each capability, with only that one switched off. If the score stays the same without it, you may not need it. |

## How an answer is marked

Each question set says how its answers are marked. You choose that when you add the questions, on the Data tab of the experiment.

| Marking | Who decides | What it means | Example |
|---|---|---|---|
| The same text | Code | The answer has to be the same text as the right answer. Capital letters, spaces and a full stop at the end do not matter. | Right answer: Paris. The answer “paris” is right. “It is Paris” is wrong. |
| Contains the right answer | Code | The right answer has to appear somewhere in the text. | Right answer: Paris. “It is Paris” is right. So is “not Paris”, so read a few answers before you trust this one. |
| A number | Code | The last number in the answer has to match. A tolerance can be set for numbers that may be slightly off. | Right answer: 1200. “First 3, then 1,200 euros” is right. |
| One of a few answers | Code | The answer has to name the right one of a fixed list. Naming two of them counts as wrong. | Allowed: yes, no. “The answer is yes” is understood as yes. “Yes or no” is wrong. |
| Fields of structured data (JSON) | Code | The answer has to be data that software can read, and the fields that count have to match. | The field date is right and the field amount is wrong, so the answer is wrong. The report shows each field on its own. |
| The same meaning | Code, then a judge or a person | The answer may use other words. If the words are the same, code decides. Otherwise a person or an AI judge has to. | Right answer: Paris. “The capital of France” stays open until someone marks it. |
| By hand | A person | A person marks every answer. This is for style, helpfulness and everything else that has no single right answer. | You read each answer and press Right or Wrong. |

A model that thinks before it answers is marked only on what it says after its thinking. If it never finished thinking, that counts as no answer, and no answer is wrong.

## What is measured

A test measures more than right and wrong. Each measure answers one question. Which ones you see depends on your questions: precision and recall, for example, need answers that are one of a few labels.

### Answers

| Measure | The question it answers | Better | Be careful |
|---|---|---|---|
| Fully correct | How many answers are completely right? | higher |  |
| Correct, ignoring format | Is the content right even when the format is not? | higher |  |
| Valid format | Can software read the answer? | higher | A perfect format can hold a wrong answer. |
| Words in common (F1) | How much of the expected wording is in the answer? | higher | Counts words, not meaning. A right answer in other words scores low, and a wrong one with the same words scores high. |
| Failed | How often did the model break down instead of answering? | lower |  |
| Cut off | How many answers hit the length limit? | lower | Raise the limit before you compare models. A cut-off answer is marked wrong. |
| Only thinking, no answer | How often did the model stop inside its thinking? | lower | Happens with models that think first. Raise the length limit. |

### Against the original

| Measure | The question it answers | Better | Be careful |
|---|---|---|---|
| Kept from the first test | Of the answers the original got right, how many are still right? | higher | Read the list of lost questions. An average can hide them. |
| Drift from the original (KL) | How far did the word probabilities move? | lower | Shows how much changed, not whether it got worse. 0 is identical. |
| Same next word | How often is the next word unchanged? | higher |  |

### Labels

| Measure | The question it answers | Better | Be careful |
|---|---|---|---|
| Precision | When the model says yes, how often is that right? | higher |  |
| Recall | Of all the real yes cases, how many were found? | higher |  |
| F1 | One number for precision and recall together. | higher | Can hide which of the two is bad. Read both. |
| False positives | How many real no cases were called yes? | lower |  |
| False negatives | How many real yes cases were called no? | lower |  |
| Average precision of all labels | Is precision good for every label, also the rare ones? | higher |  |
| Average recall of all labels | Is every label found, also the rare ones? | higher |  |
| Average F1 of all labels | Is the model good at every label, and not only at the common ones? | higher |  |
| Correlation with the truth (MCC) | Does it beat guessing, when one label is much more common? | higher | 0 is guessing, 1 is perfect, below 0 is worse than guessing. |
| Intent recognised | Did the model understand what the person wants? | higher |  |

### Speed and size

| Measure | The question it answers | Better | Be careful |
|---|---|---|---|
| Writing speed | How fast does it write? | higher |  |
| Time to a full answer | How long does a typical question take? | lower |  |
| Time in slow cases | How long do the slowest 5 in 100 take at least? | lower |  |
| Time to the first word | How long until something appears? | lower |  |
| Loading time | How long until the model is ready? | lower |  |
| GPU memory | Does it fit on the graphics card? | lower |  |
| Normal memory | How much of the computer's memory does it take? | lower |  |
| Size on disk | How big is it? | lower |  |
| Length of the answers | How much does it write per question? | lower | Shorter is faster, not better. Read some answers. |

### Rules and facts

| Measure | The question it answers | Better | Be careful |
|---|---|---|---|
| Request understood | Were all fields read correctly from the question? | higher |  |
| Decision and reason | Is the decision right, and for the right reason? | higher |  |
| Evidence | Does the answer cite exactly the facts it depends on? | higher |  |
| Decision by the rule engine | Is the decision right when code applies the rules to what the model understood? | higher |  |
| Wrong answers caught | How many wrong answers did the checks stop? | higher |  |
| Right answers blocked | How many right answers did the checks stop by mistake? | lower |  |
| Pairs that should change | When one fact changes the outcome, are both answers right? | higher |  |
| Pairs that should stay | When a change does not matter, do both answers stay right? | higher |  |

### Can the judge be trusted

| Measure | The question it answers | Better | Be careful |
|---|---|---|---|
| Right answers the judge accepts | Of the answers a person called right, how many did the judge accept? | higher |  |
| Wrong answers the judge rejects | Of the answers a person called wrong, how many did the judge reject? | higher |  |
| Agreement beyond chance (kappa) | Do judge and person agree more than by luck? | higher |  |

### Reliability

| Measure | The question it answers | Better | Be careful |
|---|---|---|---|
| Same answer when asked again | Does the model give the same answer to the same question? | higher | A model can repeat the same mistake every time |
| Is its confidence honest | When the model is 80% sure, is it right 80% of the time? | lower | With few questions this looks worse than it is. Use at least 100 |
| General skill | Did unrelated skills survive the change? | higher | Models may have seen public questions in training. Use it to compare before and after a change |


## Marks by an AI judge

Code can mark a date, a number or a name. It cannot decide whether a sentence means the same in other words. For that there is the **judge**: an AI that reads the question, the right answer, the model's answer and one written rule. It is not told which model wrote the answer, or how you marked it.

**Its marks count only after an exam.** You mark some answers yourself, and the judge marks the same ones. It passes when

- you marked at least 20 answers, with at least 5 right and 5 wrong ones,
- it accepts at least 80% of the answers you called right, and rejects at least 80% of those you called wrong,
- it agrees with you clearly more often than luck would (kappa of at least 0.6), and
- it makes no mistake on control answers that are wrong on purpose.

Until then its marks are only suggestions and change no score. Your own mark always wins. When the judge runs in the cloud, the lab tells you what leaves this computer before anything is sent. In an experiment that is marked local only, only a judge on this computer can be used.


## Where everything is kept

Every test is a folder in its experiment: `experiments/<id>/tests/<test>/`.

| File | What is in it |
|---|---|
| `manifest.json` | How the test was made: model and its version, settings, questions, program version, computer. |
| `predictions.jsonl` | Each question, the exact text the model got, its answer, the mark, the time and the steps. One line for each question. |
| `summary.json` | The totals. The app works them out again from the answers each time, so a report cannot differ from them. |
| `grades.json` | Marks that a person gave. They count over the automatic ones, and both are kept. |
| `judgements.json` | Marks of AI judges, and the marks that were used for their exam. |

**Table** on the page Results gives you every test with every measure as a file for Excel, a notebook or a database. An opened test offers the same for its answers.


## The same from the terminal

```bash
./start.sh benchmark run --experiment EXP-001 --model MODEL --set QUESTIONS    # one test
./start.sh benchmark answers TEST --wrong                                      # read the wrong answers
./start.sh benchmark compare TEST1 TEST2                                       # a report as text
./start.sh verdict TEST1 TEST2                                                 # did the change work?
./start.sh judge --help                                                        # marks by an AI judge
```

Step 4 of **Set up** shows the exact command for what you chose. While the app is open, start tests from the app, so that they wait their turn for the graphics card.


## Words

| Word | Meaning |
|---|---|
| Question set | A list of questions with their right answers. It belongs to one experiment. |
| Practice questions | Questions that you use again and again while you build. Because you look at them often, a good score on them proves little. |
| Final test | Questions that you keep back until the end. Starting one fixes the plan of the experiment, and the report shows every later change. |
| Demonstration questions | A few questions that show how something works. They prove nothing. |
| Right answers (score) | The share of answers that are completely right, also called accuracy. Answers that nobody has marked yet are left out. |
| Likely range | Where the true share probably lies, if you could ask endlessly many questions of the same kind. Also called the 95% confidence interval. Few questions give a wide range. |
| Reference | The test that the others are compared with, usually the plain or original model. Also called the baseline. |
| Gained and lost | Gained: the reference was wrong and this one is right. Lost: the reference was right and this one is wrong. |
| Chance | How often a split at least this uneven would appear if both models were equally good (the p-value of McNemar's exact test). Below 5% is usually taken as a real difference. |
| Capability | Something that is added to the model in this experiment, such as facts from a knowledge graph, rules, or a check of the answer. |
| Add-on (adapter) | A small file with trained changes that is used together with a model. |
| Token | A piece of a word. Models read and write in tokens. A short English word is usually one token. |
| Temperature | How much chance plays a part when the model writes. At 0 it always takes the most likely word, so the test can be repeated. |
| Judge | An AI that marks answers that code cannot mark. Its marks count only after it has agreed with your own marks in an exam. |
| Draft | A test whose right answers nobody has confirmed yet. Its score is labelled as a draft everywhere. |

The formulas and where they come from are in [SCORING.md](../SCORING.md).
