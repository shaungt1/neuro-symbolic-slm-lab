"""Compress a model to any format, and check the result.

./start.sh compress list --model e2b
./start.sh compress install --format openvino
./start.sh compress make --model e2b --format openvino --variation int8 --out e2b-ov --experiment EXP-002
./start.sh compress verify --model e2b-ov
./start.sh compress handover --model e2b --format rkllm --variation w8a8 --out e2b-rk --experiment EXP-002
"""

import argparse
import contextlib
import json
import subprocess
import sys
from pathlib import Path

from . import install, listing, work


def parser():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    a = sub.add_parser("list", help="what can be made, and where")
    a.add_argument("--model", help="also say whether the tool names this kind of model")
    a.add_argument("--json", action="store_true")
    a = sub.add_parser("install", help="install one tool in its own environment (several GB)")
    a.add_argument("--format", required=True)
    for name, text in (("make", "make a compressed copy and check it"),
                       ("handover", "a folder for a job on another computer")):  # fmt: skip
        a = sub.add_parser(name, help=text)
        for need in ("--model", "--format", "--variation", "--out", "--experiment"):
            a.add_argument(need, required=True)
        a.add_argument("--data", type=Path, help="example texts: .jsonl with prompt or text, or a text file")
        if name == "make":
            a.add_argument("--reason", default="")
            a.add_argument("--device", help="cpu or cuda:0")
            a.add_argument("--iters", type=int, help="AutoRound: tuning steps per layer")
            a.add_argument("--rows", type=int, help="EXL3: calibration rows")
        else:
            a.add_argument("--with-model", action="store_true", help="put a copy of the model in the folder")
    a = sub.add_parser("verify", help="check a compressed copy against its original")
    a.add_argument("--model", required=True, help="the copy. With --folder: the original")
    a.add_argument("--folder", type=Path, help="a result from another computer, compared with --model")
    a.add_argument("--format", help="with --folder")
    a.add_argument("--variation", help="with --folder")
    a.add_argument("--experiment", help="not needed, the copy knows where it belongs")
    a.add_argument("--data", type=Path, help="your own texts instead of the lab's six short ones")
    a.add_argument("--quick", action="store_true", help="read files only, do not run the model")
    a.add_argument("--json", action="store_true", help="only the rows, for a program or an agent")
    return p


def show(o):
    from ..models import locate

    rows = listing(locate(o.model) if o.model else None)
    if o.json:
        return print(json.dumps(rows, indent=1))
    for r in rows:
        print(f"{r['id']:20}{r['state']:12}{r['name']}. {r['why']}")
        print(" " * 32 + "Variations: " + ", ".join(v["id"] for v in r["variations"]))
        if r["family"]:
            print(" " * 32 + f"This model ({r['family']['model_type']}): {r['family']['note']}")


def main():
    sys.stdout.reconfigure(encoding="utf8", errors="replace")
    o = parser().parse_args()
    if o.action == "list":
        show(o)
    elif o.action == "install":
        install(o.format, lambda line: print(line, flush=True))
    elif o.action == "make":
        options = {k: getattr(o, k) for k in ("device", "iters", "rows") if getattr(o, k) is not None}
        work.build(o.format, o.variation, o.model, o.out, o.experiment, o.data, o.reason, options)
    elif o.action == "handover":
        work.elsewhere(o.format, o.variation, o.model, o.out, o.experiment, o.data, o.with_model)
    else:
        with contextlib.redirect_stdout(sys.stderr if o.json else sys.stdout):
            if o.folder:
                rows = work.compare(o.model, o.folder, o.format, o.variation, o.data, o.quick)
            else:
                rows = work.check(o.model, o.data, o.quick)
        if o.json:
            print(json.dumps(rows, indent=1))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, subprocess.CalledProcessError) as e:
        raise SystemExit(f"Stopped: {e}") from e
