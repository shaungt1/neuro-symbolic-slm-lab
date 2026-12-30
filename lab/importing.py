"""Turn a table with any column names into a file of this lab: a spreadsheet, an export, or a public test set.

A recipe says which column is what. The lab guesses one, a person corrects it, and the result waits for review like
every other upload. Public sets come from Hugging Face a few pages at a time, so nothing big is downloaded.

python -m lab.importing look  OWNER/NAME | table.xlsx [--split CONFIG/SPLIT]
python -m lab.importing add   EXP-001 set_gsm8k --take 100
python -m lab.importing add   EXP-001 table.xlsx --set prompt=Question --set answer=Solution --source "..." --made-by "..."
"""

import argparse
import json
import random
import re
import string
from datetime import date
from pathlib import Path, PurePosixPath
from urllib.parse import quote

from . import hub, intake, library, resources, store, workspace

ROWS = "https://datasets-server.huggingface.co"
PAGE, PAGES = 100, 10  # The most rows in one request, and the most requests for one sample.
LETTERS = string.ascii_uppercase
TARGETS = ("questions", "training", "calibration", "examples")
# What other people call these columns, most likely first.
NAMES = dict(
    prompt=("prompt", "question", "input", "query", "instruction", "text", "sentence", "problem", "request", "user", "message"),
    answer=("answer", "expected_answer", "right_answer", "correct_answer", "best_answer", "expected", "output", "response",
            "completion", "label", "target", "gold", "solution", "intent", "category", "class", "answerkey"),
    context=("context", "passage", "background", "article", "document", "story"),
    id=("id", "uid", "key", "question_id", "nr", "number"),
    group=("group", "topic", "category", "subject", "type", "level", "difficulty", "tag"),
    options=("options", "choices", "answers"),
)  # fmt: skip


# --- One value out of a row


def dig(row, path):
    """`choices.text.0` finds the first text of the choices. None if there is no such place."""
    if path in row:
        return row[path]
    here = row
    for step in path.split("."):
        if isinstance(here, dict):
            here = here.get(step)
        elif isinstance(here, list) and step.isdigit() and int(step) < len(here):
            here = here[int(step)]
        elif isinstance(here, list) and all(isinstance(x, dict) for x in here):
            here = [x.get(step) for x in here]
        else:
            return None
    return here


def words(value):
    if isinstance(value, list):
        return "\n".join(words(v) for v in value)
    if isinstance(value, bool):
        return "yes" if value else "no"
    return "" if value is None else value if isinstance(value, str) else json.dumps(value, ensure_ascii=False)


def fill(pattern, row, extra):
    """A column name, or a sentence with columns in {curly brackets}."""
    if "{" not in pattern:
        return words(extra.get(pattern, dig(row, pattern)))
    return re.sub(r"\{([^{}\n]+)\}", lambda m: words(extra.get(m[1], dig(row, m[1]))), pattern)


def options_of(row, path):
    """The choices of a multiple-choice question as plain text."""
    found = dig(row, path)
    if isinstance(found, dict):  # Some sets keep the texts and their letters side by side.
        found = found.get("text") or list(found.values())
    if isinstance(found, str):
        found = [x.strip() for x in re.split(r"\s*[|;\n]\s*", found) if x.strip()]
    return [re.sub(r"^\(?[A-Z][).:]\s+", "", words(x)) for x in found or []][: len(LETTERS)]


def letter_of(answer, options, marks=()):
    """The letter of the right choice, given as its mark in the set, a letter, a position from 0, or the text itself."""
    text = words(answer).strip()
    if text and text in marks:
        return LETTERS[marks.index(text)]
    if isinstance(answer, int) and not isinstance(answer, bool) or text.isdigit() and text not in options:
        return LETTERS[int(text)] if int(text) < len(options) else ""
    if re.fullmatch(r"\(?[A-Za-z][).]?", text) and LETTERS.index(text.strip("().").upper()) < len(options):
        return text.strip("().").upper()
    same = [resources.same(o) for o in options]
    return LETTERS[same.index(resources.same(text))] if resources.same(text) in same else ""


def convert(rows, recipe, names=None):
    """Rows of the lab, and what went wrong with the others. `names` turns class numbers into their names."""
    r, names, out, wrong = library.Recipe(**recipe), names or {}, [], []
    for n, row in enumerate(rows, 1):
        row = {k: names[k][v] if k in names and isinstance(v, int) and 0 <= v < len(names[k]) else v for k, v in row.items()}
        extra, options = {}, options_of(row, r.options) if r.options else []
        chosen = dig(row, r.options) if r.options else None
        marks = [words(m) for m in chosen.get("label") or []] if isinstance(chosen, dict) else []
        extra["choices"] = "\n".join(f"{LETTERS[i]}. {o}" for i, o in enumerate(options))
        new = dict(prompt=fill(r.prompt, row, extra).strip())
        if not new["prompt"]:
            wrong.append(f"Row {n}: the question is empty")
            continue
        if len(new["prompt"]) < r.shortest:
            wrong.append(f"Row {n}: shorter than {r.shortest} characters")
            continue
        if r.options and "{choices}" not in r.prompt:
            new["prompt"] += "\n\n" + extra["choices"]
        if r.answer and r.to != "calibration":
            raw = dig(row, r.answer) if "{" not in r.answer else fill(r.answer, row, extra)
            if isinstance(raw, str) and r.after and r.after in raw:
                raw = raw.rsplit(r.after, 1)[1].strip()
            if isinstance(raw, dict) and not options:
                new["answer"] = raw
            else:
                said = letter_of(raw, options, marks) if options else words(raw).strip()
                new["answer"] = r.replace.get(said, said) or r.if_empty
            if not new["answer"]:
                wrong.append(f"Row {n}: there is no right answer" if not options else
                             f"Row {n}: {words(raw)[:40] or 'nothing'} is none of the choices")  # fmt: skip
                continue
        for field in ("context", "group", "id"):
            if name := getattr(r, field):
                if value := fill(name, row, extra).strip():
                    new[field] = value
        if "prompt" in row:  # Already in the format of the lab, so its other columns mean the same here.
            new |= {k: words(row[k]).strip() for k in ("family", "pair", "pair_expects", "source") if row.get(k)}
        if r.accept and (more := dig(row, r.accept)):
            more = more if isinstance(more, list) else resources.several(words(more))
            new["accept"] = [a for a in dict.fromkeys(map(words, more)) if a and a != new.get("answer")]
        out.append(new)
    # Repeats would be refused later, one by one. Here they are only counted.
    seen, ids, kept = set(), set(), []
    for new in out:
        key = resources.same(new["prompt"]) + "|" + resources.same(new.get("context", ""))
        if key in seen:
            wrong.append(f"Left out a repeated question: {new['prompt'][:60]}")
            continue
        seen.add(key)
        if new.get("id") in ids:
            new.pop("id", None)
        ids.add(new.get("id"))
        kept.append({k: v for k, v in new.items() if v or k == "answer"})
    return kept, wrong


# --- Guessing


def guess(rows, names=None):
    """The most likely recipe for a table, from its column names and what is in them."""
    columns = list(dict.fromkeys(k for row in rows[:50] for k in row))
    plain, used, found = {re.sub(r"\W+", "_", c.lower()).strip("_"): c for c in columns}, set(), {}
    for role in ("id", "options", "prompt", "answer", "context", "group"):
        for name in NAMES[role]:
            column = plain.get(name)
            if column and column not in used and (role != "options" or isinstance(rows[0].get(column), list | dict)):
                found[role] = column
                used.add(column)
                break
    if "accept" in plain:
        found["accept"] = plain["accept"]
    if "prompt" not in found:  # The column with the longest texts is most likely the question.
        texts = {c: sum(len(words(r.get(c))) for r in rows[:50]) for c in columns if c not in used}
        found["prompt"] = max(texts, key=texts.get) if texts else columns[0]
    recipe = dict(found, to="questions", scoring="exact")
    kept, _ = convert(rows[:200], recipe, names)
    answers = [a for a in (k.get("answer") for k in kept) if isinstance(a, str) and a]
    kinds = sorted(set(answers))
    if answers and all("####" in words(dig(r, found["answer"])) for r in rows[:20]):
        recipe |= dict(after="####", scoring="number")
    elif found.get("options"):
        recipe |= dict(scoring="label", labels=list(LETTERS[: max(len(options_of(r, found["options"])) for r in rows[:200])]))
    elif any(isinstance(k.get("answer"), dict) for k in kept):
        recipe |= dict(scoring="json")
    elif names and found.get("answer") in names and len(names[found["answer"]]) <= 200:
        recipe |= dict(scoring="label", labels=names[found["answer"]])
    elif answers and all(re.fullmatch(r"-?[\d.,]+", a) for a in answers):
        recipe |= dict(scoring="number")
    elif len(answers) >= 10 and len(kinds) <= max(2, min(20, len(answers) / 5)):
        recipe |= dict(scoring="label", labels=kinds)
    elif answers and sum(map(len, answers)) / len(answers) > 60:
        recipe |= dict(scoring="meaning")
    if "answer" not in found:
        recipe |= dict(scoring="manual")
    return recipe


# --- Public sets


def ask(path):
    out = hub.curl(f"{ROWS}/{path}", "--max-time", "40")
    if out.returncode == 22:
        raise ValueError("Hugging Face cannot show the rows of this set. It may not exist, need an accepted licence, or be "
                         "stored in a form without a preview. Download it by hand and upload the file")  # fmt: skip
    if out.returncode:
        raise ValueError("Hugging Face could not be reached. Check the internet connection")
    return json.loads(out.stdout)


def named(repo):
    if not re.fullmatch(hub.REPO, repo):
        raise ValueError("Write the set as owner/name, for example openai/gsm8k")
    return quote(repo, safe="/")


def parts(repo):
    """The parts a public set has, such as main/test."""
    return [dict(config=s["config"], split=s["split"]) for s in ask(f"splits?dataset={named(repo)}")["splits"]]


def page(repo, config, split, offset=0, length=PAGE):
    return ask(f"rows?dataset={named(repo)}&config={quote(config)}&split={quote(split)}&offset={offset}&length={length}")


def about(repo):
    d = hub.get(f"/api/datasets/{named(repo)}")
    licence = (d.get("cardData") or {}).get("license") or "not stated"
    return dict(licence=", ".join(licence) if isinstance(licence, list) else licence, version=str(d.get("sha") or "")[:12])


def names_of(found):
    """Names of the classes, for columns that hold only a number."""
    return {f["name"]: f["type"]["names"] for f in found["features"] if isinstance(f["type"], dict) and "names" in f["type"]}


def sample(repo, config, split, take, seed=1):
    """A random part of a public set. Rows come from pages spread over the whole set, because many sets are sorted."""
    first = page(repo, config, split)
    total, names = first["num_rows_total"], names_of(first)
    pages = list(range(0, total, PAGE))
    luck = random.Random(seed)
    if len(pages) > PAGES:
        pages = sorted(luck.sample(pages, PAGES))
    rows = []
    for offset in pages:
        got = first if offset == 0 else page(repo, config, split, offset)
        rows += [r["row"] for r in got["rows"] if not r.get("truncated_cells")]
    luck.shuffle(rows)
    return rows, names, total


# --- Where the rows come from: a waiting upload, or a public set


def recipe_of(repo):
    """The recipe on the library card of a known set."""
    for t in library.cards("tools")[0].values():
        if t.recipe and t.link.rstrip("/").endswith("/" + repo):
            return t.recipe
    return None


def rows_from(source, take=PAGE):
    """Rows and what is known about them. `source` names either a waiting file or a public set."""
    if source.get("token"):
        folder, held = workspace.held(source["token"])
        row = held.get(source.get("file") or "")
        if not row or row["refused"]:
            raise ValueError("This file is not waiting any more. Upload it again")
        rows = intake.rows_of(row["path"], (folder / row["id"]).read_bytes())
        return rows, {}, len(rows), row["path"], ""
    repo = source.get("repo", "").strip().removeprefix("https://huggingface.co/datasets/").strip("/")
    config, split = source.get("config") or "", source.get("split") or ""
    if not config or not split:
        raise ValueError("Choose a part of the set")
    if take <= PAGE and not source.get("spread"):
        got = page(repo, config, split)
        rows, names, total = [r["row"] for r in got["rows"]], names_of(got), got["num_rows_total"]
    else:
        rows, names, total = sample(repo, config, split, take, source.get("seed", 1))
    return rows, names, total, repo, f"{config}/{split}"


def look(source):
    """The columns with an example of each, and a first guess."""
    known, extra = None, {}
    if repo := source.get("repo", "").strip().removeprefix("https://huggingface.co/datasets/").strip("/"):
        known, extra = recipe_of(repo), dict(about(repo), parts=parts(repo))
        if not source.get("split"):
            want = next((p for p in extra["parts"] if known and (p["config"], p["split"]) == (known.config, known.split)), None)
            want = want or min(extra["parts"], key=lambda p: ("test" not in p["split"], "valid" not in p["split"]))
            source = source | want
        source = source | dict(repo=repo)
    rows, names, total, name, part = rows_from(source)
    if not rows:
        raise ValueError("There are no rows here")
    if known and (known.config, known.split) == (source["config"], source["split"]):
        recipe = known.model_dump()
    else:
        recipe = library.Recipe(**guess(rows, names)).model_dump()
    return dict(extra, source=source, name=name, part=part, total=total, columns=columns_of(rows, names), recipe=recipe,
                known=known is not None, **preview(rows, recipe, names))  # fmt: skip


def columns_of(rows, names):
    return [dict(name=k, example=words(next((r[k] for r in rows if r.get(k) not in (None, "", [])), ""))[:240],
                 classes=len(names.get(k, []))) for k in dict.fromkeys(k for r in rows for k in r)]  # fmt: skip


def preview(rows, recipe, names):
    kept, wrong = convert(rows, recipe, names)
    return dict(rows=kept[:3], usable=len(kept), looked=len(rows), problems=wrong[:8])


def attempt(source, recipe):
    """What the first rows become with this recipe. Nothing is saved."""
    rows, names, *_ = rows_from(source)
    return preview(rows, recipe, names)


def bring(key, source, recipe, take=100, title="", split="development"):
    """Convert, and hold the result for review. Nothing joins the experiment yet."""
    recipe = library.Recipe(**recipe).model_dump()
    public = bool(source.get("repo"))
    rows, names, total, name, part = rows_from(source | dict(spread=True), take)
    kept, wrong = convert(rows, recipe, names)
    if public:
        kept = kept[:take]
    if not kept:
        raise ValueError("No row could be used. " + ". ".join(wrong[:3]))
    for row in kept:
        if public and row.get("id"):
            row["id"] = re.sub(r"\s+", "-", str(row["id"]))
    stem = title.strip() or PurePosixPath(name).stem
    file = re.sub(r"[^\w. -]+", "-", stem)[:80] + ".jsonl"
    body = "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in kept).encode()
    held = workspace.receive(key, "" if public else source["token"], file, body)
    index = workspace.STATE / "uploads" / held["token"] / "index.json"
    new = held["files"][-1]
    new |= dict(kind=recipe["to"], split=split, title=stem, report=resources.inspect(recipe["to"], file, body))
    if not public:  # The table it was made from is no longer needed here.
        held["files"] = [f for f in held["files"] if f["id"] != source["file"]]
    if public:
        facts = about(name)
        where = (f"{len(kept)} random rows of {total:,} from {part} of huggingface.co/datasets/{name}, version {facts['version']}, "
                 f"licence {facts['licence']}, taken on {date.today()}")  # fmt: skip
        held |= dict(source=where, made_by=f"The authors of {name}")
    if recipe["scoring"] == "label" and not recipe["labels"]:
        recipe["labels"] = names.get(recipe["answer"]) or sorted({str(r["answer"]) for r in kept})
    recipe["instructions"] = recipe["instructions"].replace("{labels}", ", ".join(recipe["labels"]))
    task = {k: recipe[k] for k in ("scoring", "labels", "instructions")} if recipe["to"] == "questions" else None
    if task:
        new["marking"] = task
    store.write(index, json.dumps(held["files"]))
    return dict(held, left_out=wrong[:20], left=len(wrong), task=task)


def changed(recipe, pairs):
    """A recipe with some parts replaced, given as name=value. Values that are not text are written as JSON."""
    for pair in pairs:
        name, eq, value = pair.partition("=")
        if not eq or name not in library.Recipe.model_fields:
            raise ValueError(f"Write --set as name=value. Names: {', '.join(library.Recipe.model_fields)}")
        recipe[name] = value if isinstance(recipe[name], str) else json.loads(value)
    return library.Recipe(**recipe).model_dump()


def from_file(path, pairs):
    """The first look at a table on this computer. Nothing is copied."""
    rows = intake.rows_of(path.name, path.read_bytes())
    if not rows:
        raise ValueError("There are no rows here")
    known = {intake.heading(k): k for r in rows for k in r}
    recipe = changed(library.Recipe(**guess(rows)).model_dump(), pairs)
    for name in ("prompt", "answer", "id", "group", "options", "accept", "context"):  # Written as in the table, or as the lab keeps it: both are fine.
        if name in recipe and isinstance(recipe[name], str):
            text = re.sub(r"{(.+?)}", lambda m: "{" + known.get(intake.heading(m[1]), m[1]) + "}", recipe[name])
            recipe[name] = known.get(intake.heading(text), text) if "{" not in text else text
    return dict(name=path.name, total=len(rows), columns=columns_of(rows, {}), recipe=recipe, **preview(rows, recipe, {}))


def command(args):
    file = Path(args.what)
    local = file.is_file()
    if args.action == "look" and local:
        return print(json.dumps(from_file(file, args.set), indent=2, ensure_ascii=False))
    if args.action == "add" and local:
        if not (args.source and args.made_by):
            raise ValueError("Say where the table comes from with --source, and who made it with --made-by")
        recipe = from_file(file, args.set)["recipe"]
        waiting = workspace.receive(args.experiment, "", file.name, file.read_bytes())
        source = dict(token=waiting["token"], file=waiting["files"][-1]["id"])
        held = bring(args.experiment, source, recipe, split=args.purpose) | dict(source=args.source, made_by=args.made_by)
    else:
        card = library.cards("tools")[0].get(args.what)
        repo = card.link.split("/datasets/")[1] if card and "/datasets/" in card.link else args.what
        config, _, split = args.split.rpartition("/")
        seen = look(dict(repo=repo, config=config, split=split))
        seen["recipe"] = changed(seen["recipe"], args.set)
        if args.action == "look":
            return print(json.dumps(seen | attempt(seen["source"], seen["recipe"]), indent=2, ensure_ascii=False))
        held = bring(args.experiment, seen["source"], seen["recipe"], args.take, split=args.purpose)
    f = held["files"][-1]
    done = workspace.commit(args.experiment, held["token"], [f], held["source"], held["made_by"])
    if done["failed"]:
        raise ValueError(done["failed"][0]["error"])
    print(f"Added {f['report']['count']} rows as {done['added'][0].id}. {held['left']} rows could not be used.")
    print(*(f"  {w}" for w in held["left_out"]), sep="\n", end="\n" if held["left_out"] else "")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawTextHelpFormatter)
    sub = p.add_subparsers(dest="action", required=True)
    a, b = sub.add_parser("look"), sub.add_parser("add")
    b.add_argument("experiment")
    for x in (a, b):
        x.add_argument("what", help="a card such as set_gsm8k, OWNER/NAME of a public set, or a table on this computer")
        x.add_argument("--split", default="", help="part of a public set, as config/split")
        x.add_argument("--set", action="append", default=[], metavar="NAME=VALUE", help="correct the guessed recipe")
    b.add_argument("--take", type=int, default=100, help="how many random rows of a public set")
    b.add_argument("--purpose", default="development", choices=list(resources.SPLITS))
    b.add_argument("--source", default="", help="where your table comes from")
    b.add_argument("--made-by", default="", help="who made your table")
    try:
        command(p.parse_args())
    except (ValueError, KeyError) as e:
        raise SystemExit(f"Stopped: {e}") from e
