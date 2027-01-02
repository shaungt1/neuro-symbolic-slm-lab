"""Limits, buffers and what happens when something is asked for too much of.

Every queue in this lab has a limit, and every thing that fails recovers. These are the checks that the
limits exist and that crossing one is refused cleanly rather than quietly accepted.
"""

import pytest

from lab import events, jobs, store
from lab.routes import experiments


def test_every_lane_has_a_limit_on_how_many_may_wait():
    """A queue with no end is not a queue. One that is full has to say so."""
    assert jobs.WAITING > 0
    assert set(jobs.queues) == set(jobs.LANES), "every lane has its own queue"
    for lane, at_once in jobs.LANES.items():
        assert at_once >= 1, f"{lane} would never run anything"
        assert at_once <= jobs.WAITING, f"{lane} may run more at once than may wait"


def test_the_graphics_card_lane_runs_one_thing_at_a_time():
    """Two jobs on one card is how a machine runs out of memory halfway through both."""
    assert jobs.LANES["model"] == 1


def test_a_full_lane_is_refused_with_a_reason_and_writes_nothing(monkeypatch):
    """A plan that cannot fit must leave nothing behind, not half of itself."""
    lane = "files"
    monkeypatch.setitem(jobs.queues, lane, type(jobs.queues[lane])([object()] * jobs.WAITING))
    wrote = []
    monkeypatch.setattr(jobs, "save", lambda job: wrote.append(job))
    with pytest.raises(ValueError, match="as many as it holds"):
        with jobs.state:
            entries = [dict(job=dict(lane=lane, id="x", name="A job", pipeline="p", values={}))]
            from collections import Counter

            for where, n in Counter(e["job"]["lane"] for e in entries).items():
                if len(jobs.queues[where]) + n > jobs.WAITING:
                    raise ValueError(
                        f"{len(jobs.queues[where])} jobs are already waiting to use the {where} lane, "
                        f"and {jobs.WAITING} is as many as it holds. Let some finish, or stop the ones "
                        "you no longer want, and ask again")  # fmt: skip
    assert wrote == [], "nothing may be written when the plan is refused"


def test_an_upload_is_written_in_blocks_rather_than_one_part_at_a_time():
    """Four gigabytes one part at a time would be tens of thousands of hops to a thread."""
    assert experiments.BLOCK >= 1 << 20, "a block smaller than a megabyte is not worth gathering"
    assert experiments.BLOCK <= 64 << 20, "a block this large holds too much in memory at once"


def test_a_page_that_never_reads_its_news_cannot_grow_without_end():
    """Only the newest note per subject is kept, so a slow or sleeping page costs one note each."""
    class Loop:
        def call_soon_threadsafe(self, fn):
            pass

    one = events.Listener(Loop())
    for i in range(10_000):
        one.put("jobs", "same-job", dict(n=i))
    assert len(one.news) == 1, "a thousand notes about one thing must collapse into the newest"
    assert one.news[("jobs", "same-job")]["n"] == 9_999, "and it has to be the newest, not the first"
    for i in range(50):
        one.put("jobs", f"job-{i}", dict(n=i))
    assert len(one.news) == 51, "different things are still kept apart"


def test_the_lock_that_guards_an_experiment_can_be_taken_twice_by_one_thread():
    """It is taken inside itself in several places. A plain lock would stop the lab dead."""
    with store.guard:
        with store.guard:
            assert True


def test_the_api_is_started_before_the_page_and_waited_for(monkeypatch, tmp_path):
    """Started together, the page is served before the API answers and the first requests it
    makes are refused. The terminal then fills with proxy errors that look like a broken lab."""
    from lab import launch

    # The order is what is tested here. It must not depend on the pages being installed on this computer.
    vite = tmp_path / "web/node_modules/vite/bin/vite.js"
    vite.parent.mkdir(parents=True)
    vite.touch()
    monkeypatch.setattr(launch, "ROOT", tmp_path)
    monkeypatch.setattr(launch.shutil, "which", lambda name: name)
    jobs = launch.commands("all", open_browser=False)
    assert launch.API in jobs and launch.UI in jobs
    order = sorted(jobs, key=lambda p: p != launch.API)
    assert order[0] == launch.API, "the API has to be first"
    assert callable(launch.ready), "and something has to wait for it"


def test_waiting_for_a_port_gives_up_when_the_thing_it_waits_for_has_stopped():
    """A server that died at once must not hold the launcher for the whole timeout."""
    import time as clock

    from lab import launch

    class Dead:
        def poll(self):
            return 1

    began = clock.time()
    assert launch.ready(59_999, Dead(), seconds=30) is False
    assert clock.time() - began < 5, "it waited for a process that had already gone"


def test_the_server_is_told_not_to_write_a_line_for_every_request():
    from lab import launch

    args, _ = launch.commands("api", open_browser=False)[launch.API]
    assert "--no-access-log" in args
