"""Rules the interface must keep. They were measured once by hand; this test stops them slipping back.

Every rule here is about reach and honesty, never about the look:
a control that can be used with a mouse can be used with a keyboard, a button that shows only an icon
says its name out loud, a dialog says what it is, and a failed read is never shown as "you have no data".
"""

import re

import pytest

from lab.paths import ROOT

PAGES = sorted((ROOT / "web" / "src").glob("*.tsx"))
SOURCE = {f.name: f.read_text("utf8") for f in PAGES if not f.name.endswith(".test.tsx")}
# Guards that ask "close without saving?" inside a dialog. A dialog inside a dialog is worse for a
# keyboard user than the browser's own question, so these four stay until the editors are rebuilt.
NATIVE_QUESTIONS = {"Files.tsx": 1, "Reader.tsx": 1, "Wizard.tsx": 1}


def opening_tags(text: str, name: str = "<Button"):
    """Each opening tag, whole, with braces, strings and template literals kept together."""
    i = 0
    while (i := text.find(name, i)) != -1:
        depth, j, quote = 0, i + len(name), ""
        while j < len(text):
            c = text[j]
            if quote:
                if c == quote and text[j - 1] != "\\":
                    quote = ""
            elif c in "\"'`":
                quote = c
            elif c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
            elif c == ">" and depth == 0:
                break
            j += 1
        yield text[i:j]
        i = j + 1


def test_the_interface_was_found():
    assert len(SOURCE) > 20, "the pages of the app are not where this test looks"


@pytest.mark.parametrize("page", sorted(SOURCE))
def test_a_button_with_only_an_icon_says_its_name(page):
    """`title` is not read out by every screen reader and never appears on a touch screen."""
    nameless = [t[:120] for t in opening_tags(SOURCE[page])
                if 'size="icon' in t and "aria-label" not in t]
    assert not nameless, f"{page}: add aria-label to {len(nameless)}: {nameless[:2]}"


@pytest.mark.parametrize("page", sorted(SOURCE))
def test_every_dialog_says_what_it_is(page):
    """A dialog needs a title and a line that says what it is for, or it opens into nothing."""
    text = SOURCE[page]
    opened = text.count("<Dialog open")
    assert text.count("<DialogTitle") >= opened, f"{page}: a dialog has no title"
    assert text.count("<DialogDescription") >= opened, f"{page}: a dialog has no description"


@pytest.mark.parametrize("page", sorted(SOURCE))
def test_choosing_a_file_can_be_done_with_the_keyboard(page):
    """A hidden input inside a label cannot be reached by Tab. It needs a real button that clicks it."""
    for tag in opening_tags(SOURCE[page], "<label"):
        assert "<input" not in tag, page  # the tag itself never holds the input
    for match in re.finditer(r"<label[^>]*>(.{0,400}?)</label>", SOURCE[page], re.S):
        inside = match.group(1)
        if 'type="file"' in inside:
            assert "hidden" not in inside and "display:none" not in inside, (
                f"{page}: a file input is hidden inside a label, so the keyboard cannot reach it. "
                "Use a button that clicks a hidden input, as Files.tsx does.")


@pytest.mark.parametrize("page", sorted(SOURCE))
def test_the_browser_question_box_is_not_used_for_anything_new(page):
    """The lab has its own confirmation dialog. Only the four unsaved-changes guards may use the browser's."""
    assert SOURCE[page].count("window.confirm") <= NATIVE_QUESTIONS.get(page, 0), (
        f"{page}: use the Confirm dialog from parts.tsx")


@pytest.mark.parametrize("page", sorted(SOURCE))
def test_nothing_clickable_is_a_plain_box(page):
    """A div or a span with onClick cannot be focused or pressed with a keyboard."""
    for tag_name in ("<div", "<span", "<li", "<tr"):
        for tag in opening_tags(SOURCE[page], tag_name):
            if "onClick" in tag:
                assert "role=" in tag and "tabIndex" in tag, f"{page}: {tag[:110]}"


def test_a_failed_read_is_never_shown_as_an_empty_list():
    """App.tsx holds the shared reads. A silent catch there breaks pages far away from it."""
    app = SOURCE["App.tsx"]
    reads = re.findall(r"get<[^\n]*?catch\(\(\) => undefined\)", app)
    assert not reads, f"App.tsx swallows a failed read: {reads[:1]}"
    assert 'aria-live="polite"' in app, "nothing announces that the page changed"
    assert "<main" in app and 'href="#main"' in app, "the pages have no landmark or no skip link"


def test_the_help_is_reachable_from_the_places_people_get_stuck():
    assert "openHelp" in SOURCE["App.tsx"], "the header has no way into the help"
    assert "openHelp" in SOURCE["parts.tsx"], "the gate has no way into the help"
    assert "openHelp" in SOURCE["Home.tsx"], "the start screen has no way into the help"


def test_every_capability_in_a_list_can_be_looked_up():
    """A list of capabilities with no explanation is the gap the owner asked to close."""
    assert "<Lookup" in SOURCE["parts.tsx"], "Toggles no longer offers an explanation per item"
    assert "Explain" in SOURCE["Explain.tsx"] and "catalogue/" in SOURCE["Explain.tsx"]


def test_the_server_says_which_copy_of_the_code_it_is_running():
    """A page reloads itself when a file changes; this server does not. When the two drift the
    server answers a newer page with older data, which reads as a damaged experiment rather than
    as a server needing a restart. The page asks, so it can say which it is."""
    from fastapi.testclient import TestClient

    from lab.api import app

    found = TestClient(app).get("/api/build").json()
    assert found["build"].isdigit() and int(found["build"]) > 0
    assert found["files"] > 10, "the lab has more Python than that"
    assert found["since"] >= 0


def test_the_server_does_not_print_a_line_for_every_request():
    """A line per request buries everything worth reading.

    The pages ask for news every few seconds, so with the access log on the terminal fills with
    200 OK and a real error scrolls past before anybody sees it. Warnings, errors and the startup
    lines stay; only the per-request chatter goes.
    """
    from lab import launch

    args, _ = launch.commands("api", open_browser=False)[launch.API]
    assert "--no-access-log" in args, "the terminal floods without this"
    assert "--log-level" not in args, "errors and warnings must still be printed"
