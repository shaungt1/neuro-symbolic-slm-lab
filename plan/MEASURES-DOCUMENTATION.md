# Every measure must explain itself

Requirement **R12** says every capability and optimization explains what it is, how it works,
how to use it, what it needs, what it produces, why it helps, what it costs, where it fails,
and gives an example — one click on an info icon, plus a documentation area holding all of
them.

**R12 does not currently cover measures.** That is the gap. There are 43 measures in
`library/measures/` and not one of them explains how it is calculated or why it matters.

---

## What a measure card holds today

Six fields ([library/measures/labels.yaml](../library/measures/labels.yaml)):

```yaml
id: precision
name: Precision
group: Labels
answers: When the model says yes, how often is that right?
by: code
shape: rate
better: higher
needs: A label chosen as the positive one on the Overview page
```

Plus `caution` and `unit` on some cards. That tells you what it answers. It does not tell you
what it is, how it is worked out, or when it lies to you.

---

## What every card must also hold

| Field | What goes in it |
|---|---|
| `formula` | How it is calculated, in plain words, then the arithmetic |
| `example` | A worked calculation with small real numbers |
| `why` | Why this measure matters in an experiment like this one |
| `cost` | What it costs to measure — extra model calls, extra time, nothing |
| `caution` | Where it misleads you. The trap. Every card gets one |

### A filled example

```yaml
id: precision
name: Precision
group: Labels
answers: When the model says yes, how often is that right?
by: code
shape: rate
better: higher
needs: A label chosen as the positive one
formula: >-
  Of every answer where the model said the positive label, the share where that was correct.
  Right positives divided by all positives the model claimed.
example: >-
  The model says "eligible" 16 times. 9 of those people really are eligible, 7 are not.
  Precision is 9 / 16 = 0.563, and its 95% range is 0.33 to 0.77, because 16 answers is
  not many.
why: >-
  It is the cost of a wrong yes. In an eligibility decision, a low precision means people
  are being recommended who should not have been, which is the expensive mistake.
cost: Nothing. It is read off answers already graded.
caution: >-
  Precision can be bought by refusing more often. A model that says "eligible" twice and is
  right both times scores 1.000 and is useless. Never read it without recall beside it.
```

---

## How it reaches the screen

The info icon already exists and is already a shadcn popover —
[parts.tsx:14](../web/src/parts.tsx#L14), `Tip`, with an `Info` lucide icon and an
`aria-label`. It takes hand-written children. It is not fed from the cards.

So the work is:

1. Add the five fields to the card schema in `lab/library.py`.
2. Fill all 43 cards.
3. Serve them through the existing library route.
4. Feed `Tip` from the card wherever a measure name appears: the scorecard editor, the stage
   results table, the Measurements panel, the report.
5. A documentation area listing every measure in full, grouped as the cards are grouped.

One source. The screen, the export and the documentation area read the same card, so they
cannot disagree.

---

## The same treatment is owed to

- Every capability kind
- Every optimization and pipeline
- Every tool
- Every stage step
- Every property on every form

R12 already requires it for capabilities and optimizations. Check each against the standard
above rather than assuming it is met because a `summary` field is filled in.
