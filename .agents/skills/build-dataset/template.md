# Turning a document into questions

Copy this table, fill it in, and save it as CSV or Excel. `./start.sh import look FILE` shows what it becomes. The names match the lab's own format, so nothing has to be matched.

| id | prompt | answer | accept | group | family | pair | pair_expects | source |
|---|---|---|---|---|---|---|---|---|
| dues-01 | What are the annual dues? | 120 USD | $120 | money | dues | | | handbook.pdf, page 4 |
| mentor-01 | Can a member with 4 years mentor? | no | | limits | mentor | years-5 | change | handbook.pdf, page 7 |
| mentor-02 | Can a member with 5 years mentor? | yes | | limits | mentor | years-5 | change | handbook.pdf, page 7 |
| park-01 | Where can visitors park? | unknown | | not stated | park | | | not in the handbook |

## Steps

1. **List the statements.** Go through the document and write one line per fact or rule, with its page. Do not add what is not there.
2. **One question per statement**, in words a user would choose. Do not copy the sentence.
3. **For every limit three questions**: just below, exactly on it, just above.
4. **For every rule with several conditions** one question where only one condition fails.
5. **Pairs**: the same question with one fact changed. Give both the same `pair`, and write `change` or `stable`.
6. **Questions the document does not answer**, about one in ten. The right answer is the word your experiment uses for this, such as `unknown`.
7. **Mix the answers**, so that always saying the same thing scores badly.
8. **Reworded questions** get the same `family`. A family stays in one file, never in both training and test.

## Before you hand it over

- Look up every answer again at its `source`. Correct the answer, not the source.
- `./start.sh explore EXP-NNN` shows near copies, leaks, thin topics and private text.
- Say that the answers are a draft until a person has checked them.
