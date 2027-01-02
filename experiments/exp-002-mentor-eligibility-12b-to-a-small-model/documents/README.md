# Gemma 4 Mentor Lab | Synthetic association data

Start with the [data and knowledge graph specification](Gemma-4-Data-and-Knowledge-Graph.md). In the fictional association, Sarah led a software expansion into France and a manufacturing expansion into Germany. Can the model explain why the second event does not establish software experience in Germany?

Open [the blind review sheet](build/review/blind.csv) and look for `demo-03` and `demo-04`. Trace the facts in [ITLA’s relationships](build/graphs/itla/relationships.csv), then check the [answer casebook](build/checks/casebook.csv). The SQLite database and graphs are prebuilt. No network service is required.

## Run locally

Use Python 3.12 in this directory. On Windows Git Bash activate `.venv/Scripts/activate` instead.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python check_records.py
python -m unittest -v test_data.py
python manage.py show --case demo-04
```

## Review before training

The four demonstrations are available now. The 240 additional cases are synthetic drafts. Section 8 explains the independent review and release process. Keep test answers away from developers when running a blinded comparison. The supplied model kit is a separate ZIP in `companion/` so it cannot overwrite your work. Use the reviewed splits from this package instead of the earlier draft generator. No model weights or trained adapters are included.

The [token measurements](verification/token_counts.csv) describe encoding only. To reuse your own graph, compare its edge and ontology format with Section 2 before loading any files. Keep the original project untouched until that mapping is confirmed.

