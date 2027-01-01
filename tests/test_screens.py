"""Every section of a screen has to say what it is for. Checked on the source, not by reading it."""

import re
from pathlib import Path

import pytest

WEB = Path(__file__).resolve().parents[1] / "web" / "src"
# The screens of the experiment section. Each is one tab or a part of one.
SCREENS = ["Experiments", "Files", "Stages", "Designer", "Tools", "Scripts", "Measures", "Import", "History", "Preview",
           "Capabilities", "CapabilityForm", "StageCapabilities", "DataEdit", "GraphEdit"]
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
