"""Keys for outside services, encrypted on this computer.

They are in keys.db, a small SQLite file in the private folder of your account (paths.KEYS), and never in the
project folder, because that one is published with Git. Older versions used runs/keys.db: a key found there is moved.
Windows encrypts each key for your Windows account (DPAPI), so a copy of the file is useless elsewhere.
Keys in the project's .env file are used too, and are never copied. A full key never leaves this module
except to the service it belongs to: pages, logs and answers only ever get its last four characters.
"""

import ctypes
import os
import sqlite3
import sys
from contextlib import closing
from pathlib import Path

from . import store
from .paths import KEYS, ROOT, STATE

VENDORS = dict(
    claude=dict(name="Claude", env="ANTHROPIC_API_KEY"),
    openai=dict(name="ChatGPT", env="OPENAI_API_KEY"),
    gemini=dict(name="Gemini", env="GEMINI_API_KEY"),
    grok=dict(name="Grok", env="XAI_API_KEY"),
    openrouter=dict(name="OpenRouter", env="OPENROUTER_API_KEY"),
    groq=dict(name="Groq", env="GROQ_API_KEY"),
    mistral=dict(name="Mistral", env="MISTRAL_API_KEY"),
    together=dict(name="Together", env="TOGETHER_API_KEY"),
    other=dict(name="Another service", env=""),
    huggingface=dict(name="Hugging Face (downloads)", env="HF_TOKEN"),
)
ENV = Path(os.environ.get("LAB_ENV_FILE") or ROOT / ".env")
SCOPE = b"neuroslm-lab"  # Another program of the same person cannot open a key by accident.


class Blob(ctypes.Structure):
    _fields_ = [("size", ctypes.c_uint32), ("data", ctypes.POINTER(ctypes.c_char))]


def windows(name, data):
    def blob(raw):
        return Blob(len(raw), ctypes.cast(ctypes.create_string_buffer(raw, len(raw)), ctypes.POINTER(ctypes.c_char)))

    out, entropy, source = Blob(), blob(SCOPE), blob(data)
    # 1: never ask with a window.
    done = getattr(ctypes.windll.crypt32, name)(
        ctypes.byref(source), None, ctypes.byref(entropy), None, None, 1, ctypes.byref(out)
    )
    if not done:
        raise ValueError("Windows could not open this key. It was saved by another account. Add it again")
    try:
        return ctypes.string_at(out.data, out.size)
    finally:
        free = ctypes.windll.kernel32.LocalFree
        free.argtypes = [ctypes.c_void_p]
        free(ctypes.cast(out.data, ctypes.c_void_p))


def lock(text):
    if sys.platform != "win32":
        raise ValueError("Saving keys works on Windows only. Put the key in the .env file of this project instead")
    return windows("CryptProtectData", text.encode())


def unlock(data):
    return windows("CryptUnprotectData", data).decode()


def database():
    KEYS.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(KEYS / "keys.db", timeout=10)
    db.row_factory = sqlite3.Row
    db.execute("pragma secure_delete=on")  # A removed key is overwritten, not only unlinked.
    db.execute("""create table if not exists keys (id integer primary key, vendor text, label text, secret blob,
                  hint text, url text, added text, used text, state text, preferred integer default 0)""")
    db.execute("create table if not exists choice (name text primary key, value text)")
    adopt(db)
    return db


COLUMNS = "vendor, label, secret, hint, url, added, used, state, preferred"


def adopt(db):
    """Move keys out of the project folder, where older versions saved them. The old file itself stays, empty.

    A key is written to the new place before it is cleared from the old one, so stopping halfway loses nothing."""
    old = STATE / "keys.db"
    if KEYS == STATE or not old.is_file():
        return
    try:
        with closing(sqlite3.connect(f"{old.as_uri()}?mode=ro", uri=True, timeout=10)) as source:
            rows = source.execute(f"select {COLUMNS} from keys order by id").fetchall()
            chosen = source.execute("select name, value from choice").fetchall()
    except sqlite3.DatabaseError:
        return  # Not a file this lab wrote, or one without tables.
    with db:
        db.executemany("insert or ignore into choice values (?,?)", chosen)
        for row in rows:
            if db.execute("select 1 from keys where secret=?", (row[2],)).fetchone():
                continue
            first = not db.execute("select 1 from keys where vendor=? and preferred", (row[0],)).fetchone()
            db.execute(f"insert into keys ({COLUMNS}) values (?,?,?,?,?,?,?,?,?)", (*row[:-1], int(row[-1] and first)))
    if rows:
        with closing(sqlite3.connect(old, timeout=10)) as source, source:
            source.execute("pragma secure_delete=on")
            source.executemany("delete from keys where secret=?", [(row[2],) for row in rows])


def dotenv():
    """Keys written in the .env file, by variable name."""
    out = {}
    if ENV.is_file():
        for line in ENV.read_text("utf8", errors="replace").splitlines():
            name, eq, value = line.strip().removeprefix("export ").partition("=")
            if eq and not name.startswith("#"):
                out[name.strip()] = value.strip().strip("\"'")
    return out


def listing():
    with closing(database()) as db:
        rows = [dict(r) for r in db.execute("select id, vendor, label, hint, url, added, used, state, preferred "
                                            "from keys order by vendor, preferred desc, id")]  # fmt: skip
    found = dotenv()
    for vendor, v in VENDORS.items():
        if key := found.get(v["env"]):
            rows.append(dict(id=f"env:{vendor}", vendor=vendor, label="From the .env file", hint=key[-4:], url="",
                             added="", used="", state="", preferred=0))  # fmt: skip
    return dict(keys=rows, vendors={k: v["name"] for k, v in VENDORS.items()}, can_save=sys.platform == "win32")


def add(vendor, key, label="", url=""):
    key = key.strip()
    if vendor not in VENDORS:
        raise ValueError("Unknown service")
    if len(key) < 8 or any(c.isspace() for c in key):
        raise ValueError("This does not look like a key. Copy it again, without spaces")
    if vendor == "other" and not url.startswith(("https://", "http://")):
        raise ValueError("Another service needs its address, such as https://example.com/v1")
    with closing(database()) as db, db:
        for row in db.execute("select id, secret from keys where vendor=?", (vendor,)):
            try:
                same = unlock(row["secret"]) == key
            except ValueError:
                same = False
            if same:
                raise ValueError("This key is already saved")
        first = not db.execute("select 1 from keys where vendor=?", (vendor,)).fetchone()
        db.execute("insert into keys (vendor, label, secret, hint, url, added, used, state, preferred) "
                   "values (?,?,?,?,?,?,'','',?)", (vendor, label.strip()[:80] or VENDORS[vendor]["name"], lock(key),
                                                    key[-4:], url.strip().rstrip("/"), store.now(), first))  # fmt: skip
    return listing()


def change(ident, label=None, preferred=False):
    with closing(database()) as db, db:
        row = db.execute("select vendor from keys where id=?", (ident,)).fetchone()
        if not row:
            raise KeyError(ident)
        if label:
            db.execute("update keys set label=? where id=?", (label.strip()[:80], ident))
        if preferred:
            db.execute("update keys set preferred=(id=?) where vendor=?", (ident, row["vendor"]))
    return listing()


def remove(ident):
    with closing(database()) as db, db:
        if not db.execute("delete from keys where id=?", (ident,)).rowcount:
            raise KeyError(ident)
    return listing()


def note(ident, state):
    """What the service last said about a key."""
    if isinstance(ident, int):
        with closing(database()) as db, db:
            db.execute("update keys set used=?, state=? where id=?", (store.now(), state, ident))


def choose(vendor):
    """Every usable key of a service, best first: the preferred one, those that work, then the .env file."""
    out = []
    with closing(database()) as db:
        rows = db.execute("select id, secret, url, state from keys where vendor=? "
                          "order by state='refused', preferred desc, id", (vendor,)).fetchall()  # fmt: skip
    for r in rows:
        try:
            out.append(dict(id=r["id"], key=unlock(r["secret"]), url=r["url"]))
        except ValueError:
            note(r["id"], "refused")
    if key := dotenv().get(VENDORS.get(vendor, {}).get("env") or "-"):
        out.append(dict(id=f"env:{vendor}", key=key, url=""))
    return out


def token():
    """The Hugging Face key for downloads, if there is one."""
    return os.environ.get("HF_TOKEN") or next((k["key"] for k in choose("huggingface")), "")


def last(value=None):
    """Remember which assistant was used, so it can be connected again with one click."""
    with closing(database()) as db, db:
        if value is not None:
            db.execute("insert or replace into choice values ('assistant', ?)", (value,))
        row = db.execute("select value from choice where name='assistant'").fetchone()
    return row and row["value"]
