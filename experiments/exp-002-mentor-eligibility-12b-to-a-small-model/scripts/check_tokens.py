"""Encode synthetic fixtures without approval changes, weights or inference.
Use the model kit environment. The imported lab.py must be your trusted local copy.
"""

from pathlib import Path
import csv, os, json, sys

root = Path(__file__).resolve().parent
kit = Path(sys.argv[1]).resolve()
for name in ["contract.py", "models.lock.json", "prompt.txt"]:
    if (root / name).read_bytes() != (kit / name).read_bytes():
        raise ValueError(name + " mismatch")
sys.path.insert(0, str(kit))
os.chdir(kit)
import lab

writer = csv.writer(sys.stdout, lineterminator="\n")
writer.writerow(
    [
        "model",
        "revision",
        "split",
        "rows",
        "max_input_tokens",
        "max_answer_tokens",
        "max_combined_tokens",
    ]
)
for m, pin in lab.PINS.items():
    tok = lab.load_tok(kit / "models" / m)
    for split in ["demo", "train", "development", "calibration", "test"]:
        lengths = []
        for line in (
            (root / "build" / "runner" / (split + ".jsonl"))
            .read_text(encoding="utf8")
            .splitlines()
        ):
            r = json.loads(line)
            if (
                r["approved"] is not False
                or not lab.score(lab.compact(r["gold"]), r)["pass"]
            ):
                raise ValueError(r["id"])
            x, y, *_ = lab.encode(tok, r)
            lengths.append((len(x), len(y), len(x) + len(y)))
        writer.writerow([m, pin, split, len(lengths), *map(max, zip(*lengths))])
