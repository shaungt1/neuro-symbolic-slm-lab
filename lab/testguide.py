"""The explanation of the tests, in plain words. The Tests page and docs/guides/TESTS.md show this same text.

./start.sh manual writes the file. What a measure means comes from its card in library/measures/, so it is written only once.
"""

from . import judges, library
from .paths import ROOT

FILE = ROOT / "docs" / "guides" / "TESTS.md"
HEAD = "<!-- Written by ./start.sh manual from lab/testguide.py and library/measures/. Change those, not this file. -->"

# What a person can want to know. `needs` names something the experiment must have: capabilities, or software to compare with.
GOALS = [
    dict(
        id="good", name="Find out how good one model is", picture="one", needs="",
        what="The model answers every question of a set, and the lab counts how many answers are right.",
        when="You have a new model and want a first number. This is also the starting line that every later change has to beat.",
        runs="One test for each question set you choose.",
        read="Look at the share of right answers together with its likely range. Then open the wrong answers and read a few of them. They show what to work on.",
        limits="One number says nothing about whether a change helped. For that you need a second test on the same questions.",
        example="A model answers 40 practice questions and gets 28 right. That is 70%. With only 40 questions the true share probably lies between 55% and 82%.",
    ),
    dict(
        id="change", name="Find out whether a change helped", picture="change", needs="",
        what="The model before the change and the model after it answer the same questions. The lab compares them question by question.",
        when="You quantized, pruned, trained or merged a model, and want to know what you gained or lost.",
        runs="Two tests for each question set: one for the model before, one for the model after.",
        read="Look at which questions were gained and which were lost. The lab says how likely such a difference is when both models are in truth equally good.",
        limits="Change only one thing between the two models. When two things changed, nobody can say which one made the difference.",
        example="A quantized copy is four times smaller. It loses 2 questions and gains 1. That difference is too small to mean anything, so the smaller model did not get measurably worse.",
    ),
    dict(
        id="best", name="Find out which model is best", picture="many", needs="",
        what="Several models answer the same questions, one after another, under the same conditions.",
        when="You have to choose between models or between versions of a model.",
        runs="One test for each model and each question set.",
        read="Compare all of them with one reference, for example the model you use today. Look at size and speed as well: the best score is not always worth a model that is three times larger.",
        limits="The more models you compare, the easier it is for one of them to win by luck. Test the winner once more on questions that you did not use for the choice.",
        example="Three models score 71%, 74% and 75%. Because they answered the same questions, the lab compares them question by question rather than score by score: if the one on 75% is right on almost everything the others are, and on a handful more besides, the difference is real even though the scores look close. If the three simply disagree in both directions, it is not, and the smallest model may be the sensible choice.",
    ),
    dict(
        id="adds", name="Find out what each capability adds", picture="parts", needs="capabilities",
        what="One model answers the same questions several times: plain, and with the capabilities of this experiment switched on in different combinations.",
        when="You added something to the model, such as a knowledge graph, rules or an answer check, and want to know which part does the work.",
        runs="One test for each combination. You see the list before you start.",
        read="Compare every combination with the plain model. A capability that scores no better than the plain model adds nothing by itself.",
        limits="Many combinations take long. Start with the plain model and everything together. Take it apart only when the two differ.",
        example="Plain 52%, with the graph 69%, with the graph and the rules 70%. The graph does the work, and the rules add nothing measurable on these questions.",
    ),
    dict(
        id="need", name="Find out whether you need a model at all", picture="software", needs="controls",
        what="Ordinary software without any AI answers the same questions as the model.",
        when="The task follows fixed rules, and a small program might do it as well.",
        runs="One test for the model and one for each program you choose.",
        read="If the program scores as well as the model, the model is not needed for this task. The program is faster, cheaper and always gives the same answer.",
        limits="The program can only answer what its rules cover. Look at the questions that it got wrong before you decide.",
        example="The rules alone answer 91% and the model 88%. For these questions the rules are the better product.",
    ),
    dict(
        id="outside", name="Mark the answers of a model that runs somewhere else", picture="outside", needs="",
        what="You take the questions along as a file, let another model answer them, and bring the answers back. The lab marks them like its own.",
        when="The model runs in the cloud or on another computer, and the lab cannot start it.",
        runs="Nothing runs here. The lab only marks the answers that you bring.",
        read="The result stands in the same list as your own tests, and can be compared with them. It is labelled as brought in.",
        limits="The lab cannot know how the answers were made, so there are no numbers for speed or memory. The file with the questions does not contain the right answers.",
        example="You want to know how far your small model is from a large one in the cloud. Both answer the same 100 questions.",
    ),
]  # fmt: skip

PLANS = [
    dict(id="plain", name="Plain model", what="The model on its own, with nothing added. Everything else is compared with this one, so it should always be there."),
    dict(id="alone", name="Each capability alone", what="One test for each capability, with only that one switched on. It shows what each one adds by itself."),
    dict(id="ladder", name="Added one after another", what="First one capability, then two, and so on. It shows where the score rises, and where another one brings nothing more."),
    dict(id="all", name="All of them together", what="One test with every capability you chose. This is the complete setup, as you would use it."),
    dict(id="without", name="All except one", what="One test for each capability, with only that one switched off. If the score stays the same without it, you may not need it."),
]  # fmt: skip

MARKS = [
    dict(id="exact", name="The same text", by="code", what="The answer has to be the same text as the right answer. Capital letters, spaces and a full stop at the end do not matter.",
         example="Right answer: Paris. The answer \u201cparis\u201d is right. \u201cIt is Paris\u201d is wrong."),
    dict(id="contains", name="Contains the right answer", by="code", what="The right answer has to appear somewhere in the text.",
         example="Right answer: Paris. \u201cIt is Paris\u201d is right. So is \u201cnot Paris\u201d, so read a few answers before you trust this one."),
    dict(id="number", name="A number", by="code", what="The last number in the answer has to match. A tolerance can be set for numbers that may be slightly off.",
         example="Right answer: 1200. \u201cFirst 3, then 1,200 euros\u201d is right."),
    dict(id="label", name="One of a few answers", by="code", what="The answer has to name the right one of a fixed list. Naming two of them counts as wrong.",
         example="Allowed: yes, no. \u201cThe answer is yes\u201d is understood as yes. \u201cYes or no\u201d is wrong."),
    dict(id="json", name="Fields of structured data (JSON)", by="code", what="The answer has to be data that software can read, and the fields that count have to match.",
         example="The field date is right and the field amount is wrong, so the answer is wrong. The report shows each field on its own."),
    dict(id="meaning", name="The same meaning", by="judge", what="The answer may use other words. If the words are the same, code decides. Otherwise a person or an AI judge has to.",
         example="Right answer: Paris. \u201cThe capital of France\u201d stays open until someone marks it."),
    dict(id="manual", name="By hand", by="person", what="A person marks every answer. This is for style, helpfulness and everything else that has no single right answer.",
         example="You read each answer and press Right or Wrong."),
]  # fmt: skip

STEPS = [
    "The lab checks the settings and that the question file was not changed.",
    "It writes down the exact version of the model, the questions, the settings and the program, so that the test can be repeated.",
    "It loads the model and lets it give one short answer that does not count, so that the first question is not slower than the others.",
    "It asks one question at a time. If capabilities are switched on, they add their part, such as facts or a check.",
    "It marks each answer and saves it at once. If the computer stops, the finished answers are still there.",
    "It adds up the score from the saved answers and removes the model from the graphics card.",
]

WORDS = [
    ("Question set", "A list of questions with their right answers. It belongs to one experiment."),
    ("Practice questions", "Questions that you use again and again while you build. Because you look at them often, a good score on them proves little."),
    ("Final test", "Questions that you keep back until the end. Starting one fixes the plan of the experiment, and the report shows every later change."),
    ("Demonstration questions", "A few questions that show how something works. They prove nothing."),
    ("Right answers (score)", "The share of answers that are completely right, also called accuracy. Answers that nobody has marked yet are left out."),
    ("Likely range", "Where the true share probably lies, if you could ask endlessly many questions of the same kind. Also called the 95% confidence interval. Few questions give a wide range."),
    ("Reference", "The test that the others are compared with, usually the plain or original model. Also called the baseline."),
    ("Gained and lost", "Gained: the reference was wrong and this one is right. Lost: the reference was right and this one is wrong."),
    ("Chance", "How often a split at least this uneven would appear if both models were equally good (the p-value of McNemar's exact test). Below 5% is usually taken as a real difference."),
    ("Capability", "Something that is added to the model in this experiment, such as facts from a knowledge graph, rules, or a check of the answer."),
    ("Add-on (adapter)", "A small file with trained changes that is used together with a model."),
    ("Token", "A piece of a word. Models read and write in tokens. A short English word is usually one token."),
    ("Temperature", "How much chance plays a part when the model writes. At 0 it always takes the most likely word, so the test can be repeated."),
    ("Judge", "An AI that marks answers that code cannot mark. Its marks count only after it has agreed with your own marks in an exam."),
    ("Draft", "A test whose right answers nobody has confirmed yet. Its score is labelled as a draft everywhere."),
]

INTRO = f"""A **test** asks a model a list of questions, compares every answer with the right answer, and counts. Its score is a number you can compare: with the original model, with another model, or with the same model after a change.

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

{chr(10).join(f"{n}. {s}" for n, s in enumerate(STEPS, 1))}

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

If the change has a card in the library, the card also names **targets** that were written before the test, for example \u201cat least half the memory, and at most 2 points worse\u201d. The lab then says one of three things:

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
"""

FILES = """Every test is a folder in its experiment: `experiments/<id>/tests/<test>/`.

| File | What is in it |
|---|---|
| `manifest.json` | How the test was made: model and its version, settings, questions, program version, computer. |
| `predictions.jsonl` | Each question, the exact text the model got, its answer, the mark, the time and the steps. One line for each question. |
| `summary.json` | The totals. The app works them out again from the answers each time, so a report cannot differ from them. |
| `grades.json` | Marks that a person gave. They count over the automatic ones, and both are kept. |
| `judgements.json` | Marks of AI judges, and the marks that were used for their exam. |

**Table** on the page Results gives you every test with every measure as a file for Excel, a notebook or a database. An opened test offers the same for its answers.
"""

TERMINAL = """```bash
./start.sh benchmark run --experiment EXP-001 --model MODEL --set QUESTIONS    # one test
./start.sh benchmark answers TEST --wrong                                      # read the wrong answers
./start.sh benchmark compare TEST1 TEST2                                       # a report as text
./start.sh verdict TEST1 TEST2                                                 # did the change work?
./start.sh judge --help                                                        # marks by an AI judge
```

Step 4 of **Set up** shows the exact command for what you chose. While the app is open, start tests from the app, so that they wait their turn for the graphics card.
"""


def judging():
    e = judges.EXAM
    return (
        "Code can mark a date, a number or a name. It cannot decide whether a sentence means the same in other words. For that there is the **judge**: "
        "an AI that reads the question, the right answer, the model's answer and one written rule. It is not told which model wrote the answer, or how you marked it.\n\n"
        "**Its marks count only after an exam.** You mark some answers yourself, and the judge marks the same ones. It passes when\n\n"
        f"- you marked at least {e['marks']} answers, with at least {e['each']} right and {e['each']} wrong ones,\n"
        f"- it accepts at least {e['sensitivity']:.0%} of the answers you called right, and rejects at least {e['specificity']:.0%} of those you called wrong,\n"
        f"- it agrees with you clearly more often than luck would (kappa of at least {e['agreement']}), and\n"
        "- it makes no mistake on control answers that are wrong on purpose.\n\n"
        "Until then its marks are only suggestions and change no score. Your own mark always wins. When the judge runs in the cloud, the lab tells you what leaves "
        "this computer before anything is sent. In an experiment that is marked local only, only a judge on this computer can be used.\n"
    )


def chapter(goal):
    """One goal as Markdown."""
    parts = (("when", "Use it when"), ("runs", "What will run"), ("read", "How to read the result"), ("limits", "Be careful"), ("example", "Example"))
    return "\n\n".join([goal["what"], *(f"**{title}.** {goal[key]}" for key, title in parts)])


def groups():
    """The measures of the library, in its own order: {group: [card]}."""
    out = {}
    for card in library.cards("measures")[0].values():
        if card.status == "ready":
            out.setdefault(card.group, []).append(card)
    return out


def measured():
    out = ["A test measures more than right and wrong. Each measure answers one question. Which ones you see depends on your questions: "
           "precision and recall, for example, need answers that are one of a few labels.", ""]  # fmt: skip
    for group, cards in groups().items():
        out += [f"### {group}", "", "| Measure | The question it answers | Better | Be careful |", "|---|---|---|---|"]
        out += [f"| {c.name} | {c.answers} | {c.better} | {' '.join(c.caution.split()).replace('|', '/')} |" for c in cards]
        out.append("")
    return "\n".join(out)


def marking():
    return "\n".join(
        ["Each question set says how its answers are marked. You choose that when you add the questions, on the Data tab of the experiment.", "",
         "| Marking | Who decides | What it means | Example |", "|---|---|---|---|",
         *(f"| {m['name']} | {dict(code='Code', judge='Code, then a judge or a person', person='A person')[m['by']]} | {m['what']} | {m['example']} |" for m in MARKS), "",
         "A model that thinks before it answers is marked only on what it says after its thinking. If it never finished thinking, that counts as no answer, and no answer is wrong."]
    )  # fmt: skip


def chapters():
    """Everything to read, in order: (id, title, Markdown)."""
    return [
        ("page", "How tests work", INTRO),
        ("marking", "How an answer is marked", marking()),
        ("measures", "What is measured", measured()),
        ("judge", "Marks by an AI judge", judging()),
        ("files", "Where everything is kept", FILES),
        ("terminal", "The same from the terminal", TERMINAL),
    ]


def explained():
    return dict(goals=[dict(g, chapter=chapter(g)) for g in GOALS], plans=PLANS, marks=MARKS, steps=STEPS,
                words=[dict(word=w, means=m) for w, m in WORDS],
                chapters=[dict(id=i, name=n, text=t) for i, n, t in chapters()])  # fmt: skip


def document():
    (_, _, intro), *rest = chapters()
    out = ["# Tests: how they work", "", HEAD, "", intro, "## What do you want to find out?", ""]
    for g in GOALS:
        out += [f"### {g['name']}", "", chapter(g), ""]
    out += ["### The combinations of capabilities", "", "| Combination | What it shows |", "|---|---|", *(f"| {p['name']} | {p['what']} |" for p in PLANS), ""]
    for _, name, text in rest:
        out += [f"## {name}", "", text, ""]
    out += ["## Words", "", "| Word | Meaning |", "|---|---|", *(f"| {w} | {m} |" for w, m in WORDS), "",
            "The formulas and where they come from are in [SCORING.md](../SCORING.md).", ""]  # fmt: skip
    return "\n".join(out)
