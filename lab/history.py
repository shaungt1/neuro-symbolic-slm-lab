"""What happened in one experiment, newest first. Put together from the records themselves, so nothing is logged twice."""

from . import benchmark, index, jobs, store


def events(key):
    e, out = store.load(key), []

    def add(at, kind, title, detail="", state="", link=None):
        if at:
            out.append(dict(at=at, kind=kind, title=title, detail=detail, state=state, link=link))

    add(e.created, "experiment", "The experiment was created", e.question[:200])
    for r in e.resources:
        add(r.added, "data", f"{r.name} was added", " · ".join(filter(None, [r.source, r.made_by])), link=r.id)
        add(r.reviewed_at, "data", f"The answers in {r.name} were confirmed", r.reviewed_by, link=r.id)
    named = {s.id: s.name for s in e.stages}
    of_job = {j: s.name for s in e.stages for j in s.jobs}
    for j in jobs.listing(key, everywhere=False, limit=500):
        if j["pipeline"] == "benchmark":
            continue  # The test itself is listed.
        made = j["values"].get("out")
        add(j["created"], "model", f"{j['name']}: {j['values'].get('model', '')}" + (f" to {made}" if made else ""),
            j.get("error") or of_job.get(j["id"], ""), j["status"], j["id"])  # fmt: skip
    for t in benchmark.listing(key):
        score = (t.get("summary") or {}).get("accuracy")
        add(t["created"], "test", benchmark.name_of(t), " · ".join(filter(None, [
            t.get("set_name"), named.get(t.get("stage")), f"{score:.0%} right" if score is not None else ""])), t["status"], t["id"])  # fmt: skip
    for r in index.listing("run", key, limit=500):
        add(r["created"], "chat", (r["request"].get("prompt") or "A chat")[:160], r["target"]["model"], r["status"], r["id"])
    for s in e.stages:
        # Every go at a stage, kept or not. One that was dropped belongs here most of all: it is
        # how somebody later sees that the ground was already covered, and what it cost.
        for a in s.tried:
            done = {"kept": "done", "dropped": "failed"}.get(a.outcome, "")
            add(a.at, "stage", f"{s.name}: {a.what[:140]}",
                " · ".join(filter(None, [a.model, a.pipeline, a.found[:200]])), done, s.id)  # fmt: skip
        if s.done:
            add(s.done["at"], "stage", f"{s.name} was finished", s.result[:300], "done", s.id)
    if e.plan_lock:
        add(e.plan_lock["at"], "stage", "The final test was opened", "The plan is locked since then.")
    return sorted(out, key=lambda x: x["at"], reverse=True)


