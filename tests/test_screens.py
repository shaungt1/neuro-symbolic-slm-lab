"""Every section of a screen has to say what it is for. Checked on the source, not by reading it."""

import json
import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web" / "src"
# The screens of the experiment section. Each is one tab or a part of one.
# Every screen of the application, not a chosen few. It was fifteen until 1 January 2027, which
# meant the rule held on the experiment section and nowhere else; the other fifty-three screens had
# thirty-four sections between them that said nothing about themselves.
SCREENS = sorted(p.stem for p in (Path(__file__).resolve().parents[1] / "web" / "src").glob("*.tsx")
                 if not re.search(r"\.test$|^(?:parts|cards|types|session|access|strict|design|guides|news|manual|testing|choosing)$", p.stem))
# A section is an h3. An h4 is a part of one, and is covered by whatever explains the section it
# sits in, so requiring an icon on every one of those produces noise rather than understanding.
HEAD = re.compile(r"<(h3)[^>]*>(.*?)</\1>(.{0,120})", re.S)
# A screen may build its sections from one component instead of writing the same three parts out
# by hand every time. <Panel> is that component: it takes the title, the lead-in sentence under
# it and the text of the information icon as props. Looking only for an h3 would see one generic
# heading inside Panel and none of the real ones, so the checks below would pass while saying
# nothing. Each Panel is read here as the section it renders.
PANEL = re.compile(r"<Panel\b")
# One prop of a Panel, either a quoted string or a braced expression.
PROP = r'{}=(?:"([^"]*)"|\{{)'


def tag(src, at):
    """The source of one JSX tag that starts at `at`, to its own closing angle bracket.

    Counted rather than matched, because every one of these tags holds braces, and inside them
    more tags with angle brackets of their own.
    """
    depth, quote, i = 0, "", at
    while i < len(src):
        c = src[i]
        if quote:
            quote = "" if c == quote else quote
        elif c in "\"'":
            quote = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
        elif c == ">" and depth == 0:
            return src[at:i + 1]
        i += 1
    return src[at:]


def prop(text, name):
    """The value of one prop: the string itself, or everything inside its braces."""
    m = re.search(PROP.format(name), text)
    if not m:
        return ""
    if m.group(1) is not None:
        return m.group(1)
    start = text.index("{", m.end() - 1)
    depth, i = 0, start
    while i < len(text):
        depth += (text[i] == "{") - (text[i] == "}")
        if not depth:
            return text[start + 1:i]
        i += 1
    return text[start + 1:]


def sections(name):
    """(heading, what follows it) for every section of one screen, written out or built by Panel.

    A Panel is rewritten into the same shape an h3 has, so that every check below reads the two
    kinds the same way: its title becomes the heading, the text of its information icon is put
    where a <Tip> would sit, and its lead-in sentence becomes what follows.
    """
    src = (WEB / f"{name}.tsx").read_text("utf8", errors="replace")
    # A heading made only of braces is Panel's own definition, not a section of the screen. Its
    # real titles are at the places that use it, which is where they are read from below.
    found = [(m.group(2), m.group(3)) for m in HEAD.finditer(src) if words(m.group(2))]
    for m in PANEL.finditer(src):
        text = tag(src, m.start())
        title, info, lead = (forwarded(prop(text, p)) for p in ("title", "info", "lead"))
        if title:  # A Panel handed its title by a caller is checked where that caller writes it.
            found.append((f"{title}<Tip>{info}</Tip>", f"<p>{lead}</p>"))
    return found


def forwarded(value):
    """Empty for a prop that only passes a variable on, so it is not mistaken for written text."""
    return "" if re.fullmatch(r"[\w.?]+", value.strip()) else value


def explained(head, after):
    """A heading explains itself with an information icon, a catalogue link, or a sentence under it."""
    return "<Tip" in head or "<Lookup" in head or "<p" in after or "className=\"quiet\"" in after


def words(head):
    return re.sub(r"<[^>]+>|\{[^}]*\}", "", head).strip()


@pytest.mark.parametrize("screen", SCREENS)
def test_every_section_of_a_screen_says_what_it_is_for(screen):
    """A heading on its own tells a person the name of a thing and nothing about it.

    Every section has to carry either an information icon, a link into the catalogue of methods,
    or a sentence directly under it. Which of the three does not matter; having none does.
    """
    bare = [words(h) for h, after in sections(screen) if words(h) and not explained(h, after)]
    assert not bare, f"{screen}.tsx has sections with no explanation: {bare}"


@pytest.mark.parametrize("screen", SCREENS)
def test_an_explanation_is_long_enough_to_be_worth_reading(screen):
    """An information icon holding three words is worse than none: it looks answered and is not."""
    thin = []
    for head, _ in sections(screen):
        if "<Tip" not in head:
            continue
        inside = head[head.index("<Tip"):]
        text = re.sub(r"<[^>]+>", " ", inside)
        text = re.sub(r"\s+", " ", text).strip()
        if len(text.split()) < 12:
            thin.append((words(head)[:40], len(text.split())))
    assert not thin, f"{screen}.tsx explains these in too few words: {thin}"


# The banned shape is a letter joined to a digit standing in for the name of a thing: a
# requirement, a phase, a rule. Two forms of it, and no others, because a letter beside a digit is
# also a great many innocent things — F1 is a statistic, M19 is a line in a drawing, S3 is a place
# to keep files — and a rule that fails on those would be wrong and would be turned off.
CODES = (
    # The one that was actually used across this project, and the one the owner named.
    re.compile(r"(?<![\w-])R(?:1[0-9]|[1-9])(?![\w-])"),
    # And the same idea under another letter, opening a list item or a heading: "- **A1. ..." or
    # "### P2)". That is the shape, whatever letter it starts with.
    re.compile(r"^\s*(?:[-*+]\s*|#{1,6}\s*)?\*{0,2}[A-Z](?:1[0-9]|[1-9])[.):]\s"),
)
ROOT = Path(__file__).resolve().parents[1]
# Where a reader of this project looks: the application, the lab, its tests, the shared library,
# the requirements and the plans. Not the virtual environment, not downloaded tools, not a lock file.
SWEPT = ("web/src", "lab", "tests", "library", "plan", "docs", ".agents", "templates")
KINDS = ("*.md", "*.py", "*.tsx", "*.ts", "*.css", "*.yaml", "*.yml")


def test_nothing_is_labelled_with_a_letter_joined_to_a_digit():
    """The owner banned this on 1 January 2027, and a ban nobody checks comes back within a month.

    Requirements are numbered plainly and nested — 1.1, 2.3, 5.2 — in AGENTS.md. A code such as the
    ones this looks for is unreadable to anybody who has not memorised the list, which is everybody
    the first time they read it. Saying what the requirement is instead costs a few words and needs
    no key.
    """
    found = []
    for folder in SWEPT:
        for kind in KINDS:
            for path in sorted((ROOT / folder).rglob(kind)):
                if "node_modules" in path.parts or "__pycache__" in path.parts:
                    continue
                for n, line in enumerate(path.read_text("utf8", errors="ignore").splitlines(), 1):
                    if any(c.search(line) for c in CODES) and "DeepSeek" not in line:
                        found.append(f"{path.relative_to(ROOT)}:{n} {line.strip()[:70]}")
    assert not found, "A letter joined to a digit is banned as a label. Say what the thing is:\n" + "\n".join(found[:40])


def test_the_map_of_the_interface_is_up_to_date():
    """The map is generated, so it is only worth having if it matches the code it describes."""
    from lab import audit

    rows = audit.survey()
    assert (audit.OUT / "MAP.md").read_text("utf8") == audit.document(rows), "Run ./start.sh screens"
    held = json.loads((audit.OUT / "fields.json").read_text("utf8"))
    assert held == json.loads(json.dumps(rows)), "Run ./start.sh screens"


# What the interface gets wrong, of the kinds the map can see. It stood at 136 on 1 January 2027 and
# is nought now. The number only goes down: it is written here rather than left to a person to
# notice, because the whole point of the map is that a fault cannot be added quietly and explained
# away later. A new hand-written field, or one nobody can name, now fails the build.
CEILING = 0


def test_the_interface_has_no_more_faults_than_it_had():
    """Every control is named, bound and does something; what is left is hand-written controls.

    A hand-written `<input>` or `<select>` is not broken, and this is not pedantry: the kit's
    carries the focus ring, the disabled state, the invalid state and the theme with it, so a
    hand-written one has to be given all of those again by hand and usually is not. That is why the
    project's own rule is to use the kit where the kit has one.
    """
    from lab import audit

    found = audit.faults(audit.survey())
    assert len(found) <= CEILING, (
        f"{len(found)} faults, and there were {CEILING}. Lower CEILING when you fix some; never raise it.\n"
        + "\n".join(f"{f['file']}:{f['line']} <{f['kind']}> {f['says']} — {f['fault']}" for f in found[:20]))
