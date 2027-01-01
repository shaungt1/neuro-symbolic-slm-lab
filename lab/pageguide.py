"""The guide of every page: what it is for, its parts, how to do things, and the words.

One file in lab/guides/ describes one page. The app shows it behind the information button of that page, as a
picture, as text and as a walkthrough that points at the real buttons. ./start.sh manual writes the same text to
docs/guides/HANDBOOK.md. To describe a new page, add a file. No code changes.
"""

from functools import lru_cache
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field

from .paths import ROOT

HOME = Path(__file__).parent / "guides"
FILE = ROOT / "docs" / "guides" / "HANDBOOK.md"


class Part(BaseModel):
    model_config = ConfigDict(extra="forbid")


class Box(Part):
    """One box of the picture that shows how the page works."""

    name: str = Field(max_length=40)
    icon: Literal["question", "collect", "model", "graph", "change", "test", "save"]
    what: str


class Piece(Part):
    """One part of the page. `at` names the place the walkthrough points at: a data-guide mark, or "tab:" and a name."""

    name: str
    at: str
    what: str
    how: str


class Task(Part):
    name: str
    steps: list[str] = Field(min_length=2)


class Word(Part):
    word: str
    means: str


class Kept(Part):
    what: str
    where: str


class Guide(Part):
    page: str
    name: str
    section: str
    purpose: str
    when: str
    flow: list[Box] = Field(min_length=3, max_length=5)
    parts: list[Piece] = Field(min_length=2)
    tasks: list[Task] = Field(min_length=1)
    rules: list[str] = Field(min_length=1)
    words: list[Word]
    files: list[Kept] = []
    more: list[str] = []


@lru_cache(maxsize=1)
def guides():
    """Every guide, in the order of the menu."""
    return tuple(Guide.model_validate(yaml.safe_load(f.read_text("utf8"))) for f in sorted(HOME.glob("*.yaml")))


def chapter(g):
    out = [f"## {g.name}", "", f"*{g.section}*", "", g.purpose, "", g.when, "", "### How it works", ""]
    out += [f"{n}. **{b.name}.** {b.what}" for n, b in enumerate(g.flow, 1)]
    out += ["", "### The parts of the page", "", "| Part | What it is | How to use it |", "|---|---|---|"]
    out += [f"| {p.name} | {p.what} | {p.how} |" for p in g.parts]
    out += ["", "### Step by step", ""]
    for t in g.tasks:
        out += [f"**{t.name}**", "", *(f"{n}. {s}" for n, s in enumerate(t.steps, 1)), ""]
    out += ["### Good to know", "", *(f"- {r}" for r in g.rules), ""]
    if g.words:
        out += ["### Words", "", "| Word | Meaning |", "|---|---|", *(f"| {w.word} | {w.means} |" for w in g.words), ""]
    if g.files:
        out += ["### Where it is kept", "", "| What | Where |", "|---|---|", *(f"| {k.what} | `{k.where}` |" for k in g.files), ""]
    if g.more:
        out += ["### Read more", "", *(f"- [{m.split('/')[-1]}](../{m.removeprefix('docs/')})" for m in g.more), ""]
    return "\n".join(out)


def document():
    out = ["# Handbook: every page of the lab", "", "<!-- Written by ./start.sh manual from lab/guides/. Change those files, not this one. -->", "",
           "This is the same text that the app shows when you press the information button at the top of a page.", "",
           "| Page | What it is for |", "|---|---|"]  # fmt: skip
    out += [f"| [{g.name}](#{g.name.lower().replace(' ', '-')}) | {g.purpose} |" for g in guides()]
    return "\n".join([*out, "", *(chapter(g) for g in guides())])
