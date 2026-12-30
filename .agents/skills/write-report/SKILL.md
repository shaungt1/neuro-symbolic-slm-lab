---
name: write-report
description: Write up the results of an experiment. Use when someone asks for a report, a summary or a conclusion.
---

# Write a report

1. Read `experiment.yaml` for the question, the expectation and the target. Get numbers from `./start.sh benchmark compare ...`, never from memory. `./start.sh verdict ID1 ID2` gives the verdict on one change.
2. Write in this order: the question, the answer in one sentence, the main numbers with their uncertainty, what each change gained and lost, examples of wrong answers, limits, next step.
3. State how many questions there were, whether a person checked the answers, and whether an AI judge marked any and how it did in its exam, and which models, settings and capabilities were used.
4. Say it plainly when the difference is too small to be sure, or when the expectation was wrong.
5. Give it to the person as a draft. They decide on the conclusion.
