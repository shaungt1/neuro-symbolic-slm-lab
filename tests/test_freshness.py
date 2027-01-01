"""The caches added for speed, and the thing that matters about every one: they notice a change.

A slow page is a nuisance. A page showing yesterday's data is a wrong result, so each of these
proves the cache lets go when the thing behind it moves.
"""

import json
import time

from lab import capabilities, models, store, tasks, workspace


def tick(path):
    """Move a file's timestamp on, so a change is visible however coarse the clock is."""
    later = time.time_ns() + 2_000_000_000
    import os

    os.utime(path, ns=(later, later))


def test_a_new_experiment_is_seen_without_a_restart(fresh):
    before = set(store.folders())
    assert fresh in before
    made = workspace.create(name="Made after the first look", goal="open")
    assert made.id in store.folders(), "a new experiment must appear at once"
    assert set(store.folders()) - before == {made.id}


def test_an_experiment_that_is_gone_is_no_longer_offered(fresh):
    import shutil

    home = store.folder(fresh)
    assert fresh in store.folders()
    shutil.rmtree(home)
    assert fresh not in store.folders(), "a removed experiment must not linger"


def test_a_changed_design_is_noticed_even_though_the_file_is_only_looked_at(fresh):
    """made_here stats the file rather than reading it. It still has to see a real change."""
    assert capabilities.made_here(fresh) == ([], None)
    e = store.load(fresh)
    from lab import designs

    e.designs = [designs.blank("context-provider", "A method of its own")]
    store.save(e)
    tick(store.folder(fresh) / "experiment.yaml")
    mine, fingerprint = capabilities.made_here(fresh)
    assert [d.name for d in mine] == ["A method of its own"]
    assert fingerprint, "a design has to have a fingerprint"

    again = capabilities.made_here(fresh)
    assert again[1] == fingerprint, "asking twice without a change gives the same answer"


def test_a_file_that_changed_is_read_again(fresh):
    rows = [dict(prompt=f"Question {i}?", answer=str(i), id=f"q{i}") for i in range(3)]
    data = "".join(json.dumps(r) + "\n" for r in rows).encode()
    held = workspace.attach(fresh, "set.jsonl", data, "questions", split="development")

    task = tasks.ExperimentTask(store.load(fresh))
    assert len(task.read(held.id)) == 3

    path = store.locate(store.load(fresh), store.load(fresh).resource(held.id))
    rows.append(dict(prompt="One more?", answer="3", id="q3"))
    path.write_text("".join(json.dumps(r) + "\n" for r in rows), encoding="utf8", newline="\n")
    tick(path)

    again = tasks.ExperimentTask(store.load(fresh))
    assert len(again.read(held.id)) == 4, "a file edited outside the lab must be read again"


def test_the_same_file_read_twice_is_not_parsed_twice(fresh):
    rows = [dict(prompt=f"Question {i}?", answer=str(i), id=f"q{i}") for i in range(3)]
    data = "".join(json.dumps(r) + "\n" for r in rows).encode()
    held = workspace.attach(fresh, "set.jsonl", data, "questions", split="development")
    task = tasks.ExperimentTask(store.load(fresh))
    first = task.read(held.id)
    assert task.read(held.id) is first, "the second read comes back from what was already parsed"


def test_what_is_kept_from_reading_files_has_an_end(fresh):
    """Otherwise one experiment with many large files would hold all of them in memory for good."""
    assert tasks.KEEP > 0
    for i in range(tasks.KEEP + 12):
        # Each file needs its own questions: a question may only be in one set, which is checked.
        data = (json.dumps(dict(prompt=f"Question {i}?", answer=str(i), id=f"q{i}")) + "\n").encode()
        held = workspace.attach(fresh, f"set{i}.jsonl", data, "questions", split="development")
        tasks.ExperimentTask(store.load(fresh)).read(held.id)
    assert len(tasks._PARSED) <= tasks.KEEP, "it has to stop growing"


def test_the_model_list_is_read_fresh_every_time():
    """It was cached once, on the time of each model folder, and that was wrong twice over: a
    model on another drive sits under no folder this could watch, and protecting one changes its
    files rather than the folder holding them. Reading it each time is the honest trade."""
    first = models.registry()
    assert models.registry() is not first, "a cached model list has been wrong here before"
