---
name: diagnose-failures
description: Find out why a model got questions wrong in a test, group the mistakes by cause and suggest the next experiment. Use after a scored test, or when somebody asks why a score is low or dropped.
---

# Find out why answers are wrong

1. Read the wrong answers: `./start.sh benchmark answers TEST --wrong`. With a second test, also run `./start.sh benchmark compare BEFORE AFTER`. It lists lost and fixed questions.
2. Read at least 20 wrong answers, or all of them. Give each exactly one cause:

   | Cause | How you recognize it | What usually helps |
   |---|---|---|
   | The marking is wrong | The answer is right, but in other words or another form | Another way of marking for this set, `accept`, or a judge |
   | The right answer is wrong | The source says something else | A person corrects the data. Then test again |
   | The question is unclear | You cannot answer it either | Rewrite it |
   | Wrong format | Right content, but not valid | Fixed answer format, worked examples |
   | Cut off | "It was cut off", or it never stopped thinking | A higher length limit |
   | Missing knowledge | A fact it could not know | Knowledge graph, document lookup |
   | Misread | It uses another person, number or condition | Semantic parsing, shorter context |
   | Wrong reasoning | Right facts, wrong conclusion | Step by step, rule engine, check and try again |
   | Unsteady | Majority vote shows different answers each time | Majority vote |

3. Look at the first two causes first. They are mistakes of the test, not of the model. **Never change a right answer so that a model passes.** Show the person the source and let them decide.
4. Compare by topic. One weak topic needs other help than mistakes everywhere.
5. Report: a table of causes with counts and question ids, two example answers per cause, and **one** suggested experiment that changes one thing. Say which measure should improve.

Do not start tests or change data in this skill. Do not use questions of a final test to improve anything.
