# Mentor eligibility, 12B to a small model

`EXP-002`. Everything in this folder belongs to this experiment alone. Nothing here is shared with
another experiment unless you say so.

| Folder | What goes in it |
|---|---|
| `data/` | Question sets, tables and training rows. Added through the app or ./start.sh experiment add. |
| `knowledge/` | Graphs, rules, vocabularies, ontologies and answer formats. |
| `documents/` | Papers, notes and anything a capability reads as text. |
| `extensions/` | This experiment's own capabilities, in Python. No other experiment can see them. |
| `plugins/` | How this experiment asks and grades, when files cannot say it. Choose one on the Capabilities tab. |
| `tests/` | This experiment's own tests. ./start.sh check runs them with the rest. |

`experiment.yaml` is the definition: the question, the models, the capabilities and every file that
has been checked in. Change it through the app or `./start.sh experiment`, never by hand.

## Writing code for this experiment

A capability of your own goes in `extensions/<id>.py`. A worked example and the full method list are
in [docs/EXTENDING.md](../../docs/EXTENDING.md). The file is read again whenever you change it, and
one that will not load is named on this experiment's page instead of being dropped.

If files cannot describe how this experiment asks or grades, write `plugins/<name>.py`, end it with
`TASK = YourClass`, and choose it on the Capabilities tab.

Put a test beside either one in `tests/`.
