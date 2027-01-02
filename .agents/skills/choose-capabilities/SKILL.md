---
name: choose-capabilities
description: Find the methods that fit a use case, from the catalogue of 555 described methods. Use before adding anything to an experiment, and when the owner asks what could be done for a subject, a weakness or a production target.
---

# Choose capabilities for a use case

The catalogue describes **555 methods**: 442 neuro-symbolic, 35 universal, 78 optimizations. It is a
**reading list, not working code**. Nothing in it is built, measured or proven in this lab, and no entry is
evidence that a method will help here.

Read [AGENTS.md](../../../AGENTS.md) first. It decides what may be built at all.

## The tools

```bash
python -m lab.catalogue find "unit"                 # search names, plain words and definitions
python -m lab.catalogue list --family logic         # one family
python -m lab.catalogue list --place decoding       # everything that acts in one place
python -m lab.catalogue list --maturity established # only methods with maintained tools
python -m lab.catalogue show text-to-sql            # one entry in full
python -m lab.catalogue counts                      # how the catalogue is made up
```

[every-method.md](every-method.md) is the same list as one table, for reading and grepping.
The full text of every entry is in [the catalogue document](../../../docs/plans/modular/2-CAPABILITY-CATALOGUE.md),
and the data behind both is [docs/reference/capabilities.yaml](../../../docs/reference/capabilities.yaml).

## The eight steps

1. **Write down the use case in one sentence**, with the thing that must never happen. "Never call an unsafe
   beam safe." Without that sentence nothing below can be judged.
2. **Test the plain model first** and keep the result. Every candidate is measured against it (AGENTS.md, requirement 2.2).
3. **Name the weakness**, not the method. Wrong facts, wrong form, wrong arithmetic, broken rules, no
   explanation, too slow, too big, unstable across rephrasings. One weakness at a time.
4. **Pick the places** the fix may touch: training data, training goal, weights, layers, hidden states,
   decoding, context, loop, output, measuring. The production target rules some out. GGUF allows a grammar
   but no new layer, so check `./start.sh passport card MODEL` and the model's family before you choose.
5. **Shortlist by place and family**, five candidates at most. Prefer `established` over `emerging` over
   `research`, and prefer a method whose `ships` field matches the production target.
6. **Try the universal methods as the baseline.** Document lookup, worked examples, its own instructions,
   majority vote and matched pairs are cheap, work with any model and often close most of the gap. A
   neuro-symbolic method has to beat them, not the plain model alone.
7. **Read the whole entry** of each candidate before proposing it, above all **Cost**, **When not to use it**
   and **What it needs**. If the data it needs does not exist, say so instead of proposing it.
8. **Propose one change at a time** with its cost, what it needs, how it will be measured and what would make
   you drop it. Then follow `add-capability`, which connects a part to one experiment.

## Rules that are easy to break

- **A catalogue entry is not a library card.** Only `./start.sh library` lists what this lab can run. If a
  method is not in the library, building it is a separate, approved piece of work.
- **Every example in the catalogue is invented**, including the medical, legal and safety ones. Never repeat
  an example value as a fact, a result or advice.
- **State of the method is a judgement**, not a measurement, and `research` usually means no maintained code.
- **Nothing becomes shared or universal on its own.** A part belongs to one experiment until the owner says
  otherwise.
- **Never use test or demo questions for training**, and never open a final test to tune a capability
  (AGENTS.md, requirement 2.1).
- **Ask before you train, prune, compress, convert or download** (AGENTS.md, working rules).
- **Do not touch `.admin-local/`.**

## When nothing fits

Say so. A missing method is normal: the catalogue is not complete and nobody's is. Write the use case, the
weakness and the places it would touch, and propose a new part on one of the fifteen templates
(`python -m lab.catalogue list --template verifier` shows what each template already covers). A new method
does not need a change to the app.
