---
name: add-format
description: Add a quantization format or tool, or make and check a quantized copy. Use when a model must run in a format that the lab does not list, or when a quantized file must be checked.
---

# Add a format

Read [docs/FORMATS.md](../../../docs/FORMATS.md) first. Run `./start.sh compress list` to see what already exists.

## Use a format that is listed

1. Ask before you install, make or convert. A tool can take several GB, and the owner decides the order.
2. `./start.sh compress install --format FORMAT` puts the tool in its own environment.
3. `./start.sh compress make --model MODEL --format FORMAT --variation NAME --data FILE --out NEW_NAME --experiment EXP-002`
4. `make` checks the copy by itself. `./start.sh compress verify --model NEW_NAME` does it again. Report every row, also those marked `look` and `BAD`.
5. Run the scored tests of the experiment. The checks do not replace them.

For a format marked `elsewhere`, run `./start.sh compress handover ...` and give the folder to the owner.

## Add a new one

1. Read the tool's own pages. Write down the version, the system it needs, its variations and the models it names. Keep the links.
2. Add one `entry` to `FORMATS` in `lab/formats/catalog.py`, and its ID to the right rows of `TARGETS`. If you did not check something, write "not checked".
3. For a tool that runs here, add its exact packages to `TOOLS`. Never install it in the lab's own environment.
4. Write one maker and one reader in `lab/formats/runner.py`. The maker reads `job["source"]` and writes only to `job["dest"]`. The reader returns the scores for every next word. A tool without the usual Transformers interface also needs a talker, so that Chat and tests can use the copy.
5. For a tool that runs elsewhere, add its script to `SCRIPTS` in `lab/formats/elsewhere.py`.
6. Try it with a very small model, never with one of the owner's. Read the tool's warnings. A tool can skip layers and still end without an error.
7. Run `verify` on the result. Only then add its numbers to `RESULTS` in the catalog.
8. Add the format and its result to `docs/FORMATS.md`. Run `./start.sh check`.
