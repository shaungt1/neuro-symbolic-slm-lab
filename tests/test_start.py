"""The one script a person types. Everything it accepts has to be findable without reading it."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "start.sh"


def source():
    return SCRIPT.read_text("utf8")


def accepted():
    """Every word the first case statement answers to, which is every command that exists."""
    body = source()
    start = body.index('case "$1" in')
    end = body.index("esac", start)
    words = set()
    for line in body[start:end].splitlines():
        if m := re.match(r"\s*([0-9a-z|_-]+)\)", line):
            words.update(w for w in m.group(1).split("|") if w)
    return words - {"*"}


def documented():
    """Every command the help text names, read from its left column.

    A help line is "  name, other ARG   what it does". The left column is everything before the
    run of spaces; the names in it are separated by commas, and anything in capitals or dots is a
    placeholder for an argument rather than a command.
    """
    body = source()
    text = body[body.index("usage() {"):body.index("TEXT\n}")]
    words = set()
    for line in text.splitlines():
        if not line.startswith("  ") or not (m := re.match(r"^  (\S.*?)\s{2,}\S", line)):
            continue
        for part in m.group(1).split(","):
            first = part.strip().split(" ")[0]
            if first and first == first.lower() and first not in ("...",):
                words.add(first)
    return words


def test_every_command_it_accepts_is_in_the_help():
    """A command nobody can find is a command nobody has. This is how the two drifted apart before."""
    missing = sorted(accepted() - documented() - {"9", "help", "-h", "--help"})
    assert not missing, f"./start.sh answers to these and the help never mentions them: {missing}"


def test_the_help_does_not_promise_a_command_that_does_not_exist():
    extra = sorted(documented() - accepted())
    assert not extra, f"the help names these and the script does not answer to them: {extra}"


def test_the_numbered_menu_covers_the_numbers_the_script_takes():
    body = source()
    menu = body[body.index("NeuroSLM Lab\\n"):body.index("Choose an option")]
    for n in sorted(w for w in accepted() if w.isdigit()):
        assert f" {n} " in menu, f"{n} works but the menu never offers it"


@pytest.mark.skipif(sys.platform == "win32" and not Path("C:/Program Files/Git/bin/bash.exe").exists(),
                    reason="needs bash")  # fmt: skip
def test_the_script_is_valid_and_help_runs_without_starting_anything():
    bash = "C:/Program Files/Git/bin/bash.exe" if sys.platform == "win32" else "bash"
    assert subprocess.run([bash, "-n", str(SCRIPT)], capture_output=True).returncode == 0, "start.sh does not parse"
    done = subprocess.run([bash, str(SCRIPT), "help"], capture_output=True, text=True, cwd=ROOT, timeout=60)
    assert done.returncode == 0 and "NeuroSLM Lab" in done.stdout
    assert "experiment" in done.stdout and "pipeline" in done.stdout


@pytest.mark.skipif(sys.platform == "win32" and not Path("C:/Program Files/Git/bin/bash.exe").exists(),
                    reason="needs bash")  # fmt: skip
def test_an_unknown_command_says_so_and_shows_the_help():
    bash = "C:/Program Files/Git/bin/bash.exe" if sys.platform == "win32" else "bash"
    done = subprocess.run([bash, str(SCRIPT), "wibble"], capture_output=True, text=True, cwd=ROOT, timeout=60)
    assert done.returncode == 2
    assert "no command called 'wibble'" in done.stderr and "NeuroSLM Lab" in done.stderr
