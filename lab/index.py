"""A SQLite index over the saved JSON files, so long lists open quickly and can be searched.

The files are the record. runs/lab.db can be deleted at any time and is rebuilt from them.
"""

import json
import re
import sqlite3
from contextlib import closing

from . import store
from .paths import STATE

VERSION = 1
RUN = re.compile(r"[a-f0-9]{32}-\d")
IDENT = re.compile(r"[a-f0-9]{32}")


def connect():
    STATE.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(STATE / "lab.db", timeout=20)
    db.execute("pragma journal_mode=wal")
    if db.execute("pragma user_version").fetchone()[0] != VERSION:
        db.executescript(
            f"""drop table if exists records;
            create table records (path text primary key, stamp integer, kind text, experiment text,
                id text, created text, title text, data text);
            create index by_kind on records (kind, experiment, created desc);
            pragma user_version={VERSION};"""
        )
    return db


def sources():
    """Every file that belongs in the index: (path, kind, experiment)."""
    places = [(STATE, None), *((home, key) for key, home in store.folders().items())]
    for home, key in places:
        if key:
            yield home / "experiment.yaml", "experiment", key
        runs = home / "runs" if key else home
        yield from ((f, "run", key) for f in runs.glob("*.json") if RUN.fullmatch(f.stem))
        yield from ((f, "study", key) for f in (home / "surgery").glob("*.json") if IDENT.fullmatch(f.stem))
        tests = home / "tests" if key else home / "benchmarks"
        yield from ((f, "test", key) for f in tests.glob("*/manifest.json"))


def read(path, kind, key):
    if kind == "experiment":
        e = store.load(key)
        words = [e.name, e.question, e.expectation, e.notes, e.conclusion, *(r.name for r in e.resources)]
        return e.id, e.created, e.name, dict(text="\n".join(words), goal=e.goal, status=e.status)
    data = json.loads(path.read_bytes())
    if kind == "run":
        prompt = data["request"].get("prompt", "")
        return data["id"], data["created"], prompt[:200], data
    if kind == "test":
        return data["id"], data["created"], data.get("label") or data["model"], dict(folder=str(path.parent))
    return data["id"], data["created"], f"{data['op']} {data['target']['model']}", data


def sync(db):
    known = dict(db.execute("select path, stamp from records"))
    seen = set()
    for path, kind, key in sources():
        name = str(path)
        try:
            now = path.stat()
            stamp = now.st_mtime_ns + now.st_size  # Two changes within one tick of the clock carry the same date.
        except OSError:
            continue
        seen.add(name)
        if known.get(name) == stamp:
            continue
        try:
            ident, created, title, data = read(path, kind, key)
        except (ValueError, KeyError, TypeError, OSError):
            continue  # Half written or damaged. The file is left alone and tried again next time.
        db.execute("replace into records values (?,?,?,?,?,?,?,?)",
                   (name, stamp, kind, key, ident, created, title, json.dumps(data)))  # fmt: skip
    gone = [(p,) for p in known if p not in seen]
    db.executemany("delete from records where path=?", gone)
    db.commit()


def listing(kind, experiment=None, everywhere=False, limit=100):
    """Newest first. Without an experiment this returns only what belongs to none."""
    with closing(connect()) as db:
        sync(db)
        where, args = "kind=?", [kind]
        if not everywhere:
            where += " and experiment is ?"
            args.append(experiment)
        rows = db.execute(f"select experiment, data from records where {where} order by created desc limit ?",
                          (*args, limit)).fetchall()  # fmt: skip
    return [dict(json.loads(data), experiment=key) for key, data in rows]


def headlines(experiment, limit):
    """What a list of chats shows of each answer, newest first. The long texts are not read."""
    names = ("id", "created", "prompt", "conversation", "model")
    with closing(connect()) as db:
        sync(db)
        rows = db.execute("""select id, created, title, json_extract(data, '$.request.conversation'),
            json_extract(data, '$.target.model') from records where kind='run' and experiment is ?
            order by created desc limit ?""", (experiment, limit)).fetchall()
    return [dict(zip(names, r)) for r in rows]


def conversation(ident, experiment):
    """Every answer of one conversation, oldest first. An answer from before conversations had names is found by the
    first part of its own ID."""
    with closing(connect()) as db:
        sync(db)
        rows = db.execute("""select data from records where kind='run' and experiment is ?
            and (json_extract(data, '$.request.conversation')=? or substr(id, 1, 33)=?) order by created""",
                          (experiment, ident, ident + "-")).fetchall()  # fmt: skip
    return [json.loads(data) for (data,) in rows]


def studies(model):
    """Every saved measurement of one model, newest first, whichever experiment made it."""
    return [s for s in listing("study", everywhere=True, limit=400) if s["target"]["model"] == model]


def counts():
    with closing(connect()) as db:
        sync(db)
        rows = db.execute("select experiment, kind, count(*) from records group by 1, 2").fetchall()
    out = {}
    for key, kind, n in rows:
        out.setdefault(key, {})[kind] = n
    return out


def search(words, limit=40):
    """Records that contain every word."""
    terms = [w for w in words.split() if w][:8]
    if not terms:
        return []
    clause = " and ".join("(title like ? escape '\\' or data like ? escape '\\')" for _ in terms)
    args = []
    for w in terms:
        safe = re.sub(r"([\\%_])", r"\\\1", w)
        args += [f"%{safe}%"] * 2
    with closing(connect()) as db:
        sync(db)
        rows = db.execute(f"select kind, experiment, id, created, title from records where {clause} "
                          "order by created desc limit ?", (*args, limit)).fetchall()  # fmt: skip
    return [dict(zip(("kind", "experiment", "id", "created", "title"), r)) for r in rows]


def rebuild():
    with closing(connect()) as db:
        db.execute("delete from records")
        sync(db)
        return db.execute("select count(*) from records").fetchone()[0]
