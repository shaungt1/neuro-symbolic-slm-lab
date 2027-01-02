---
name: work-on-the-interface
description: The rules every page of this lab must meet, and the questions to ask of every component. Use before changing, adding or reviewing anything under web/src, and before any gap analysis of the interface.
---

# Working on the interface

**Read [plan/UX-RULES.md](../../../plan/UX-RULES.md) in full before you open a file under
`web/src/`.** Every time you start work on a page, not once per session. It holds the owner's
requirements; this file is only the short form.

## Before you change anything

1. Read the component as it is. Do not work from memory of it.
2. Read [plan/GAP-EXPERIMENTS-UI.md](../../../plan/GAP-EXPERIMENTS-UI.md) for findings already
   recorded against it.
3. Ask the six questions of it, and answer each from the code:
   - Does it make sense to a stranger?
   - Does it serve usability and accessibility?
   - Do its parts make sense *for this application*?
   - Is each part needed?
   - Is any of it redundant?
   - Does it create extra work, steps or clicks?

## The rules you will most often break

- **A visible title and a lead-in sentence on every section.** A heading marked `sr-only` is a
  defect, not accessibility — a visible heading is read aloud too.
- **No invented words.** If the owner has not used the word, do not introduce it.
- **Never draw derived state as a checkbox.** If the system can work it out, show progress and
  never ask a human to tick it.
- **Never ask a human to confirm data they supplied.**
- **One panel per job.** Two panels tracking the same state is redundancy.
- **Flow top to bottom, left to right, in the order the work is done.**
- **Partition with tabs and sub-tabs** rather than stacking unrelated cards.
- **Use the kit.** A hand-written `<table>`, `<select>` or `<input>` where shadcn has one is a
  defect. The component table in UX-RULES says which component is for which job.
- **State survives a refresh.** Verify by testing; never assume.

## When you are finished

You are not finished when it renders. Run a gap analysis over what you changed:

1. Correctness — does it do what it claims, proven how?
2. Requirements — which of the requirements in AGENTS.md it serves, which it still does not meet.
3. Faults — empty, slow, failing, server down.
4. Usability — can a first-time viewer use it with no explanation?
5. Accessibility — labels, roles, focus order, keyboard, contrast, screen reader.

List every gap, including ones nobody asked about. "The tests pass" is not a gap analysis.

Then run `./start.sh check` and `npx tsc --noEmit -p web`.

## Not allowed

- Assuming. Read the file, the code, the log. Otherwise say you do not know yet and research it.
- Model work while the interface is unfinished. That is the owner's standing instruction.
