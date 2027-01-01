"""An experiment's own scripts: keeping them, running them, and what a script may not reach."""

import json

import pytest

from lab import scripts, store, workspace


@pytest.fixture
def key(fresh):
    return fresh


@pytest.fixture
def other(fresh):
    """A second experiment, to show that one experiment's scripts are invisible to another."""
    from lab import workspace as w

    return w.create(name="Another experiment", goal="open").id


HELLO = '''"""Say one thing. The rest of this sentence is not the first line."""\nprint("it ran")\n'''


def put(key, name, text):
    scripts.write(key, name, text)
    return name


def test_a_script_is_listed_with_what_it_says_it_is_for(key):
    put(key, "build.py", HELLO)
    found = scripts.listing(key)
    assert [s["name"] for s in found] == ["build.py"]
    assert found[0]["says"] == "Say one thing. The rest of this sentence is not the first line."
    assert found[0]["lines"] >= 2 and found[0]["bytes"] > 0


def test_a_script_with_no_docstring_is_still_listed(key):
    put(key, "bare.py", "print(1)\n")
    assert scripts.listing(key)[0]["says"] == ""


@pytest.mark.parametrize("name", [
    "../outside.py",            # climbing out of the folder
    "sub/dir.py",               # into a folder of its own
    ".hidden.py",               # starting with a dot
    "notpython.txt",            # not a script at all
    "",                         # nothing
    "a" * 80 + ".py",           # longer than a name may be
])
def test_a_name_that_could_reach_outside_the_experiment_is_refused(key, name):
    with pytest.raises(ValueError):
        scripts.path_of(key, name)


def test_one_experiment_s_scripts_are_not_another_s(key, other):
    put(key, "mine.py", HELLO)
    assert [s["name"] for s in scripts.listing(key)] == ["mine.py"]
    assert scripts.listing(other) == []


def test_a_script_can_be_written_read_and_taken_away(key):
    put(key, "work.py", HELLO)
    assert scripts.read(key, "work.py") == HELLO
    scripts.write(key, "work.py", "print(2)\n")
    assert scripts.read(key, "work.py") == "print(2)\n"
    assert scripts.remove(key, "work.py") == []
    with pytest.raises(ValueError):
        scripts.read(key, "work.py")


def test_running_a_script_reports_what_it_printed_and_whether_it_worked(key):
    put(key, "ok.py", HELLO)
    found = scripts.run(key, "ok.py")
    assert found["ok"] and found["code"] == 0 and not found["stopped"]
    assert "it ran" in found["output"] and found["problem"] == ""
    assert found["seconds"] >= 0


def test_a_script_that_fails_says_so_and_keeps_its_message(key):
    put(key, "bad.py", "raise SystemExit('this went wrong')\n")
    found = scripts.run(key, "bad.py")
    assert not found["ok"] and found["code"] != 0
    assert "this went wrong" in found["problem"]


def test_a_script_is_given_the_arguments_it_is_run_with(key):
    put(key, "args.py", "import sys\nprint('|'.join(sys.argv[1:]))\n")
    assert "--check|two" in scripts.run(key, "args.py", ("--check", "two"))["output"]


def test_a_script_that_never_finishes_is_stopped_and_reported(key):
    put(key, "slow.py", "import time\ntime.sleep(30)\n")
    found = scripts.run(key, "slow.py", seconds=1)
    assert found["stopped"] and not found["ok"]
    assert "Stopped after 1 seconds" in found["problem"]


def test_a_script_runs_in_its_own_experiment_and_what_it_writes_is_read_again(key):
    """The whole point: a script rewrites a data file, and the lab takes the result without being told."""
    rows = [dict(prompt=f"Question {i}?", answer=str(i), id=f"q{i}") for i in range(3)]
    data = "".join(json.dumps(r) + "\n" for r in rows).encode()
    held = workspace.attach(key, "set.jsonl", data, "questions", split="development")
    name = store.load(key).resource(held.id).path.split("/")[-1]

    put(key, "grow.py", "import json, pathlib\n"
        f"p = pathlib.Path('data/{name}')\n"
        "rows = [json.loads(l) for l in p.read_text('utf8').splitlines() if l.strip()]\n"
        "rows.append(dict(prompt='One more?', answer='3', id='q3'))\n"
        "p.write_text(''.join(json.dumps(r) + chr(10) for r in rows), encoding='utf8', newline=chr(10))\n"
        "print('wrote', len(rows))\n")

    found = scripts.run(key, "grow.py")
    assert found["ok"], found["problem"]
    assert "wrote 4" in found["output"]
    assert [r["id"] for r in found["resealed"]] == [held.id]
    assert found["resealed"][0]["was"] == 3 and found["resealed"][0]["now"] == 4
    assert store.load(key).resource(held.id).count == 4
