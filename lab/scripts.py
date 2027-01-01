"""An experiment's own code: the scripts it keeps, and running one of them.

An experiment may need code that belongs to nobody else — to build a file from its own records, to
convert something the lab has never seen, to check something only this use case cares about. The
lab already loads an experiment's capabilities and plug-ins from its folder. This adds the third
kind: a script that is run on purpose, writes into the experiment, and is read again afterwards.

Everything here is held inside one experiment's `scripts/` folder. A name with a slash, a name
starting with a dot, and any path that climbs out of that folder are all refused, so a script can
never name a file belonging to the lab or to another experiment.

Running one is deliberate and never automatic: nothing in this module is called while a page
loads, a test runs or an experiment is opened.
"""

from __future__ import annotations

import os
import re
import subprocess
import sys
import time

from . import store, workspace

FOLDER = "scripts"
NAME = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._-]{0,63}\.py$")
LIMIT = 600  # Seconds a script may run before it is stopped.
OUTPUT = 200_000  # Characters of output kept. A script that prints more is telling nobody anything.


def home(key):
    """This experiment's script folder, made if it is not there yet."""
    where = store.folder(key) / FOLDER
    where.mkdir(parents=True, exist_ok=True)
    return where


def path_of(key, name):
    """The one file that name may mean, or an error saying why it may not mean anything."""
    if not NAME.match(name or ""):
        raise ValueError("A script is named like rebuild_questions.py: letters, digits, dot, dash "
                         "or underscore, ending in .py")  # fmt: skip
    where = home(key)
    found = (where / name).resolve()
    if found.parent != where.resolve():
        raise ValueError(f"{name} would sit outside this experiment's scripts folder")
    return found


def says(text):
    """The first sentence of a script's docstring: what it is for, in its own words."""
    body = text.lstrip()
    for quote in ('"""', "'''"):
        if body.startswith(quote):
            said = body[3 : body.find(quote, 3)] if body.find(quote, 3) > 0 else ""
            return " ".join(said.strip().splitlines()[0].split())
    return ""


def listing(key):
    """Every script this experiment holds, newest change first."""
    out = []
    for file in sorted(home(key).glob("*.py")):
        text = file.read_text("utf8", errors="replace")
        stat = file.stat()
        out.append(dict(name=file.name, says=says(text), bytes=stat.st_size,
                        changed=time.strftime("%Y-%m-%dT%H:%M:%S", time.gmtime(stat.st_mtime)),
                        lines=text.count("\n") + 1))  # fmt: skip
    return sorted(out, key=lambda s: s["changed"], reverse=True)


def read(key, name):
    found = path_of(key, name)
    if not found.exists():
        raise ValueError(f"{name} is not in this experiment")
    return found.read_text("utf8", errors="replace")


def write(key, name, text):
    """Add a script or replace one. The text is kept exactly as it is given."""
    if len(text) > 400_000:
        raise ValueError("That script is too long to keep here")
    found = path_of(key, name)
    store.write(found, text if text.endswith("\n") else text + "\n")
    return dict(name=found.name, says=says(text), bytes=found.stat().st_size)


def remove(key, name):
    found = path_of(key, name)
    if not found.exists():
        raise ValueError(f"{name} is not in this experiment")
    found.unlink()
    return listing(key)


def run(key, name, args=(), seconds=LIMIT):
    """Run one script from the experiment's own folder and report exactly what happened.

    It runs with the experiment folder as its working directory, so a script writes into its own
    experiment and nowhere else by accident. Afterwards the lab reads the experiment's files again,
    because the point of most of these scripts is to produce one.
    """
    found = path_of(key, name)
    if not found.exists():
        raise ValueError(f"{name} is not in this experiment")
    if any(not isinstance(a, str) or "\x00" in a for a in args):
        raise ValueError("An argument must be text")

    started = time.time()
    where = store.folder(key)
    # -I keeps the script from importing whatever happens to sit in the current directory, and
    # PYTHONIOENCODING keeps its output readable whatever the console of this machine prefers.
    env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUTF8="1")
    try:
        done = subprocess.run([sys.executable, "-I", str(found), *args], cwd=where, env=env,
                              capture_output=True, text=True, encoding="utf8", errors="replace",
                              timeout=max(1, min(int(seconds), LIMIT)))  # fmt: skip
        code, out, err, stopped = done.returncode, done.stdout, done.stderr, False
    except subprocess.TimeoutExpired as e:
        code, stopped = None, True
        out = (e.stdout if isinstance(e.stdout, str) else (e.stdout or b"").decode("utf8", "replace")) or ""
        err = (e.stderr if isinstance(e.stderr, str) else (e.stderr or b"").decode("utf8", "replace")) or ""
        err += f"\nStopped after {seconds} seconds."

    # A script that writes a data file leaves the lab's record of it out of date until it is read
    # again, so that happens here rather than being left for someone to remember.
    resealed = [r for r in workspace.reseal(key) if r["state"] != "unchanged"]
    return dict(
        name=name, args=list(args), code=code, stopped=stopped,
        ok=code == 0 and not stopped,
        seconds=round(time.time() - started, 2),
        output=out[-OUTPUT:], problem=err[-OUTPUT:], resealed=resealed,
    )  # fmt: skip
