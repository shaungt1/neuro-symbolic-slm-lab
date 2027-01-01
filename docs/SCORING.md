# Scoring

How to make, read and compare a test, step by step, is in [Tests: how they work](guides/TESTS.md). This document is about the rules behind it.

How the lab decides whether an answer is right, how sure a score is, and whether a change worked.

## 1. One answer: right or wrong

Every question set belongs to an experiment, and the experiment says how answers are scored.

A question set can also have its own marking, see [DATA.md](DATA.md).

| Scoring | Use it for | Who decides |
|---|---|---|
| Exact, ignoring case or format, number, label, JSON fields and others | Anything with one right answer | Code. Always the same, free and fast |
| Same meaning | Free text where the wording may differ | Code if the words match, otherwise a judge or a person |
| By hand | Style, helpfulness, anything without a right answer | A person |

Use code wherever it can decide. Try the rule on one answer first:

```bash
./start.sh grade --answer "It is 1,200 dollars" --right 1200 --method number
```

A model that thinks first is marked only on what it says after its thinking. If it never finished thinking, that counts as no answer.

## 2. A judge

An AI can mark answers that code cannot. It gets the question, the right answer, the model's answer and one rule from `library/rubrics/`. It does not learn which model wrote the answer, or how you marked it.

**Its marks count only after an exam.** You mark some answers yourself. The judge marks the same ones. It passes with:

- at least 20 answers marked by you, with at least 5 right and 5 wrong
- at least 80% of your right answers accepted, and at least 80% of your wrong ones rejected
- agreement beyond luck (Cohen's kappa) of at least 0.6
- no mistake on the control answers, which are obviously wrong on purpose

Until then its marks are shown as suggestions and change no score. A changed rule or another model needs a new exam. Your own mark always wins.

A judge that passed still makes mistakes. The test page shows its score corrected for the errors it made in the exam, with a wider range.

Four ways to get marks:

1. **By hand** on the Tests page, **Answers**.
2. **The connected assistant**, with **Judge with …** on the same page. It says first what leaves the computer.
3. **Any other AI**: **Copy for another AI**, then **Paste its marks**.
4. **A coding agent in this project**: skill `judge-answers`.

## 3. A test: how sure is the number?

Every share has a likely range (95%). With few questions the range is wide: 16 right of 20 is 80%, but the true value may well be anywhere from 58% to 92%. **Every measure** on a test lists what could be measured, such as precision, recall, F1, false positives, false negatives, valid format, speed and memory. What a measure means and where it misleads is on its card in the library.

## 4. A change: did it work?

Compare two tests on the same questions. The verdict uses the targets on the library card of the method. They were written before the test, so nobody can move them afterwards.

| Verdict | Meaning |
|---|---|
| Supported | Every target holds, even at the unlucky end of its range |
| Rejected | At least one target clearly failed |
| Not enough evidence | Anything else. Add questions, or accept that the effect is small |

```bash
./start.sh verdict FIRST_TEST SECOND_TEST --method METHOD_ID
```

**Write this on the library card** adds the two tests as evidence. It is only possible if the questions are the same, only that one thing changed, and a person checked the right answers. A verdict is about one model and one question set. It does not say that a method always works.

The comparison also shows:

- **By topic**: the score for each topic of the question set. An average can hide that one topic got worse.
- **Is it worth it?**: the score against size, speed or memory. The best models are at the top left.
- **Table** and **Answers as a table**: everything as CSV for Excel or a statistics program.
- **Save in the experiment**: the whole comparison as a document of the experiment.

## 5. A model that does not run here

**Mark the answers of a model that runs somewhere else** on the Tests page gives you the questions as a file. Let any model answer them, fill in the column `answer`, and bring the file back. It is scored like every other test and labelled as brought in. The right answers are not in the file.

## Where the formulas come from

| Used for | Method |
|---|---|
| Range of a share | Wilson |
| Change on the same questions | Bonett and Price for paired shares |
| Change on different answers | Newcombe |
| Range of F1, medians and similar | Resampling the questions (bootstrap) |
| Is an uneven split just luck? | Exact McNemar test |
| Agreement beyond luck | Cohen's kappa |
| Score of an imperfect judge | [arXiv 2511.21140](https://arxiv.org/abs/2511.21140), formulas 5 to 8 |

The code is in [metrics.py](../lab/metrics.py). [test_scoring.py](../tests/test_scoring.py) compares it with SciPy and scikit-learn.
