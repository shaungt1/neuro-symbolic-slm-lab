# Manifests in every folder

The owner's design, 2027-01-01. **Nothing of this is built today** — checked: there is not a
single manifest file anywhere in the repository.

---

## The rule

Every top-level folder holds a manifest. Every experiment-owned subfolder holds its own
manifest. The manifest in the parent lists what is inside and which experiment owns it; the
manifest in the child describes that child.

A model is not stored in a database. It is a directory on disk, so the directory must carry
its own description, and the description must be machine-readable.

## The folders

All of these exist today, and all of them need one:

`adapters/` · `datasets/` · `docs/` · `experiments/` · `lab/` · `library/` · `models/` ·
`runs/` · `templates/` · `tests/` · `tools/` · `web/`

## The shape, using `models/` as the worked example

```
models/
  manifest.json          <- the parent manifest
  base/                  <- the untouched originals
    manifest.json
    12b/ e2b/ e4b/ qwen3-0-6b/
  EXP-002/               <- one folder per experiment, named by its id
    manifest.json
    12b-int8-s3/
      manifest.json      <- this model's own description
```

The parent `models/manifest.json` lists the base models and then every experiment that owns
models here:

```json
{
  "kind": "models",
  "updated": "2027-01-01T00:00:00Z",
  "base": ["12b", "e2b", "e4b", "qwen3-0-6b"],
  "experiments": {
    "EXP-002": {
      "folder": "EXP-002",
      "made": ["12b-int8-s3"]
    }
  }
}
```

A made model's own manifest says where it came from and how:

```json
{
  "kind": "model",
  "id": "12b-int8-s3",
  "name": "Gemma 4 12B at 8-bit",
  "experiment": "EXP-002",
  "stage": "stage-3-...",
  "parent": "12b",
  "method": "quantize",
  "precision": "int8",
  "settings": { },
  "made": "2027-01-01T00:00:00Z",
  "bytes": 0,
  "shared": false
}
```

## What must happen when a stage makes a model

One operation, not two, and it is not optional:

1. Write the model into `models/<EXPERIMENT-ID>/<model-id>/`.
2. Write that model's own manifest beside it.
3. Add it to `models/<EXPERIMENT-ID>/manifest.json`.
4. Add it to `models/manifest.json`.

The interface reads these manifests. That is how the Models tab knows what exists, where it
is, and what it can load — instead of guessing from a scan.

## Scope

- A model in `models/<EXPERIMENT-ID>/` belongs to that experiment. No other experiment is
  offered it and the lab refuses to load it elsewhere.
- `shared: false` is the default. The owner flips it, never an agent.
- Anything made universal moves to a shared pool folder, which also carries a manifest, and
  the experiment's manifest records that it went.

## Renaming

`name` in the model's own manifest is the display name. Changing it in the interface writes
that field, and every view reads the name from there — so one rename applies everywhere.
This is what makes the owner's rename requirement possible at all.
