---
name: add-to-library
description: Turn a paper, link, idea, notes, a package or a whole table into cards of the lab's library (capabilities, optimizations, training methods, tools, benchmarks, measures, rubrics, model families). Use when something new should be added, remembered or categorized.
---

# Add to the library

Read `docs/LIBRARY.md` once. It explains the shelves, the statuses and the table columns.

## Unstructured material: a link, a paper, notes

1. Look first: `./start.sh library | grep -i WORD`. If a card exists, improve that one.
2. Read the source itself, not only its summary. If you cannot open it, put it into the inbox and say so: `./start.sh library note --link URL "why it matters"`.
3. Get the template, the allowed names and the rules: `./start.sh library brief`.
4. Write one card per method or tool into a temporary file.
5. `./start.sh library check FILE`, correct what it says, then `./start.sh library add FILE --by "AI draft by MODEL"`. Add `--from ITEM` when it came from the inbox.

How to derive each part:

| Part | Take it from | If it is missing |
|---|---|---|
| `id` | The usual name, small letters and `_`. Never an invented product name | |
| `goal` | What the user of a model notices. Not how it works | Ask, or leave it in the inbox |
| `improves` | The measure the source reports. Choose a smaller amount than the source claims, because models here are small | Leave it out, status `idea` |
| `protects` | What this kind of method usually damages. Look at a similar card | Leave it out, status `idea` |
| `controls` | The same model without it. If it adds text, also the same amount of unrelated text | |
| `works_with` | What the code really supports. Check `lab/families.py`, not the paper | `any` only for prompt methods |
| `run` | A building block that can do it today: `./start.sh library brief` lists them | Leave it out, status `idea` |
| `sources` | The page you opened | Never from memory |

For a tool: look up the licence and the last release on PyPI or its repository today, and write today's date in `checked`.

## Structured material: Excel, CSV, JSON, YAML

1. Rename the columns to the ones in `docs/LIBRARY.md`. Do not change the contents.
2. `./start.sh library import FILE` shows what each row becomes. Nothing is saved yet.
3. Show the owner that preview when there are more than ten rows. Then add `--apply --by "NAME"`.

## Never

- Never write `trial`, `proven` or `tried` yourself. Results come from tests: `./start.sh library tried ID --model M --result works --what "..." --evidence test:TEST_ID`.
- Never put a number, quote or link into a card that you did not see in the source.
- Never install a package or download a model or data set to fill in a card. Ask first.
