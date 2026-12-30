# Reference data

Material that is **described, not built**. Nothing here runs, and nothing here is evidence about this lab.

## The capability catalogue

[capabilities.yaml](capabilities.yaml) holds one entry for every method that can be added to a language
model: **555 of them**, of which 442 are neuro-symbolic, 35 are universal methods and 78 are optimizations.

Each entry has the fields an information dialog needs: one plain sentence, the definition, how it works, what
it needs, what it produces, why it helps, an example, three to eight things you can customize, where it
touches the model, which template it fits, its cost, how it reaches production, when not to use it, how mature
it is, and its sources.

| Use | How |
|---|---|
| Read one method | `./start.sh catalogue show text-to-sql` |
| Search | `./start.sh catalogue find "unit"` |
| A family, place, template or maturity | `./start.sh catalogue list --family logic` |
| The make-up of the catalogue | `./start.sh catalogue counts` |
| All of it, as a document for people | [docs/plans/modular/2-CAPABILITY-CATALOGUE.md](../plans/modular/2-CAPABILITY-CATALOGUE.md) |
| All of it, as one table for agents | [.agents/skills/choose-capabilities/every-method.md](../../.agents/skills/choose-capabilities/every-method.md) |

The table for agents is generated: `python -m lab.catalogue index`. A test fails if it drifts from the data.

**How to pick a method for a use case:** the [choose-capabilities](../../.agents/skills/choose-capabilities/SKILL.md)
skill. It is the only correct entry point, because choosing badly wastes far more time than reading does.

### What this catalogue is not

- **Not the library.** `./start.sh library` lists what this lab can actually run, with code behind each card
  and a way to prove it. A catalogue entry becomes a card only when somebody builds it.
- **Not complete.** New methods appear constantly and most can be combined. A method that is missing can still
  be added as a part.
- **Not reviewed by a person in the field.** Entries were researched and written by AI agents on
  30 December 2026 from papers and official documentation, mostly from titles and abstracts.
- **Not measured.** Costs, parameter ranges and the maturity label are judgement. **Every example and every
  number in an example is invented** and must never be repeated as a result or as advice.

The document for people states all of this at the top, in a table, so nobody reads an entry without it.
