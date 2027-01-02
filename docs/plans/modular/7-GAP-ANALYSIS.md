# Gap analysis, 31 December 2026

Written for the owner and the next engineer. Checked against the requirements in
[AGENTS.md](../../../AGENTS.md) after building the capability designer, closing the shelf, and
bringing in the owner's own use case as EXP-002.

Every claim below names what backs it. "Not built" means not built, not "planned".

## What the owner asked for, and where it stands

| What was asked | State | What backs it |
|---|---|---|
| An experiment starts with nothing of the lab's, like a new video project | **Done** | `capabilities.specs` returns only what an experiment was handed. `test_a_new_experiment_is_offered_nothing_of_the_labs` |
| Handing a method to an experiment is explicit and recorded | **Done** | `workspace.extend` writes the kind into that experiment's `allowed`. `test_choosing_a_shared_method_writes_the_handover_into_the_experiment` |
| Define a capability that is not on any list | **Done** | 15 shapes, from `catalogue.TEMPLATES`. `test_a_capability_can_be_defined_from_nothing_with_its_own_properties` |
| Start from one of the described methods, properties filled in | **Done** | `designs.from_catalogue` reads the catalogue's own `customize`, `needs` and documentation. `test_a_described_method_becomes_a_capability_of_one_experiment` |
| Custom properties, of the engineer's own naming | **Done** | `Property`, four kinds, any number up to 40 |
| Any number of data sources, any shape | **Done** | `Slot` with `many`; "Other data" is parsed for the code written for it |
| It runs without writing Python | **Partly** | Two of the fifteen shapes run from the definition alone. The rest get a starter file. See the gap below |
| Share a capability with every experiment, by choice | **Done** | `templates/<id>.yaml`, written only by `hand_over`. `test_a_capability_is_shared_only_when_its_owner_hands_it_over` |
| Take a shared capability back | **Done** | Deleting the file removes it from the shared set without a restart |
| Documentation and an information icon for every method | **Partly** | The form asks for all nine fields requirement 3.4 names, and the 555 described methods each have them. The icon shows a *described* method; it does not yet show a *defined* one |
| The base categories laid out | **Partly** | 13 families, 10 places, 15 shapes, all from the catalogue, and the Methods page browses them. There is no screen that walks a camp down into the methods inside it |
| The owner's use case, four stages | **Partly** | EXP-002 exists with all 22 of the owner's files, 7 capabilities and a written plan. No model has been run |

## The real gaps, named

1. **Eleven of the fifteen shapes still need Python.** The lab runs `context-provider` and `measure`
   from the definition. `engine`, `verifier`, `controller`, `decoder`, `activation-hook`, `trainer`,
   `learner`, `data-maker`, `module`, `model-operation`, `runtime` and `packager` get a starter file
   with the properties and files wired, and the logic left to write. That is honest, and it is not
   "no code". A `verifier` driven by declared checks, and a `decoder` driven by a declared grammar,
   are the two most worth doing next, because together they cover most of the verification family.

2. **Nothing has been run on a model.** Every number in this document and in EXP-002 is about code
   checked against reviewed answers. The rule engine matches 220 of 220 reviewed cases and the
   checker passes its 32-answer exam, but Gemma has answered nothing. Stage 1 of EXP-002 cannot be
   read until the plain 12B has run the 100 held-out cases. Running it needs the owner's word,
   because it loads a 23 GB model.

3. **A defined capability has no information icon yet.** Its documentation is collected and stored;
   the dialog that shows a described method does not yet read a defined one. requirement 3.4 asks for one click.

4. **requirement 1.4, leaving the lab, is still half built.** Export to GGUF and ONNX works and a compressed copy
   can be compared with its original. Packaging a model *with* its graph, its rules, its checker and
   their code, re-tested after packaging, does not exist.

5. **requirement 3.1, versioned packages with an SDK, is not built,** and was never approved. A design is data in
   one experiment's file, not a package with a version.

6. **The lab's eight built-in techniques are shaped around one use case.** `lab/techniques/core.py`
   calls `case.vocabulary_text()`, `case.graph_lines()`, `case.rules_text()` and so on, which only
   EXP-000's own plug-in provides. It sits in shared code but serves one experiment. It should move
   into that experiment, or the methods it names should be expressed as designs.

7. **Two of the lab's shared kinds do not fit the owner's data.** The shared `rules` kind wants the
   lab's rule format and the shared `verification` kind wants the lab's checks format; the owner's
   policies are a table and the owner's checker has an exam of its own. EXP-002 covers both with
   capabilities of its own, which is the right answer, but it means the shared kinds are narrower
   than their names suggest.

8. **Semantic parsing cannot be used in EXP-002.** It needs a `vocabulary` file; the owner's
   vocabulary is inside `ontology.json`. Splitting it out, or widening the kind, is open.

## The gate, answered

1. **Goal.** requirement 2.1, requirement 2.2, requirement 2.3, requirement 3.2 and requirement 3.5. An experiment now defines its own capabilities, is handed
   shared ones only on the record, and starts from nothing.
2. **Drift.** The eight gaps above, with nothing left out.
3. **Modular.** A design is data, not a change to the app. Adding a method to the catalogue makes it
   usable with no code change. No use case is named in shared code; `tests/test_isolation.py`
   enforces it, and EXP-002's own logic lives in EXP-002's folder.
4. **Scope.** An experiment sees what it defined and what it was handed, and nothing else. Proved
   from three directions: the terminal, the API, and the interface, in `tests/test_isolation.py`.
5. **Cost.** A design costs one SHA-256 of its own text per read, cached until it changes. A
   `context-provider` run is one pass over the named files, capped by the engineer's own limit. The
   rule engine is one table lookup per case and no model call. Not yet measured against a budget.
6. **Flow.** Designs are read on demand and re-read when they change; one bad design or template is
   reported and takes nothing else down. Starter files are written once and refuse to overwrite.
7. **Real use.** EXP-002 is a use case nobody planned for, with data in shapes the lab does not
   have kinds for, and it needed two capabilities of its own. It survived; two of the lab's shared
   kinds did not fit, which is gap 7. Packaging is untested, which is gap 4.
8. **Truth.** 220 of 220 reviewed cases and 32 of 32 exam answers are results that can be re-run
   with `./start.sh check`. No model result is claimed, because no model has been run.
