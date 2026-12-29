# Proposal: reports written by a language model

**Status:** proposed, not built. Today the lab produces a fixed Markdown report that you can copy, print or save as PDF.

## Goal

After a comparison, get one readable page: what changed, what got worse, and what to try next. A person still makes the decision.

## The rule that matters

**Code calculates. The model only explains.** The report writer receives finished numbers and may not produce new ones. Every number in its text is checked against the source. A report that fails the check is not shown as finished.

## How it would work

1. `benchmark.compare` produces the comparison, as it does now.
2. A template is filled with the table, warnings and case lists. This part never uses a model.
3. A model receives that data and writes three short sections: summary, regressions, next experiment.
4. A checker finds every number and case id in the text and confirms that each appears in the data.
5. Failed checks trigger one retry. After that, the plain report is shown with a note.
6. The result is saved beside the benchmark with the model name and prompt version.

This is the same pattern as the mentor use case: a model writes, and symbolic code verifies.

## Which model writes

| Option | For | Against |
|---|---|---|
| Local 12B GGUF | Private and free, already installed | Weaker writing, and it must never grade its own results |
| Hosted model | Better analysis | Results leave this computer, and it costs money |

Start with the local model. Add a hosted one only as an explicit choice for each report.

## Stages

1. **Explain one comparison.** One button on the report. Done when 20 reports contain no unsupported number.
2. **Error grouping.** Sort failed cases into misread request, wrong rule, wrong evidence and bad format. Code can already do this from the scores, so no model is needed.
3. **Scheduled runs.** Benchmark each new variant and draft a report automatically.
4. **PDF file export** with charts, instead of the browser's print window.

## Risks

- **Overclaiming from small samples.** The template must always state the number of cases, and the prompt must forbid general claims below an agreed size.
- **Confident wrong causes.** Suggestions should be worded as experiments to run, not explanations.
- **Self-praise.** The model being reported on must not write the report.

## Decision needed

Whether results may ever be sent to a hosted model. Stages 1 to 4 do not depend on it.
