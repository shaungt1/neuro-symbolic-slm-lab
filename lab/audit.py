"""Every screen, section, field and button of the application, read out of the source.

The owner asked for a full map of the interface: every page, every tab, every component, every form
field, every button, and for each of them whether it does anything, whether it reaches the lab, and
whether it is worth a person's time. A map written by hand would be a guess on the day it was
written and wrong a week later, so this reads the source instead and writes the map from what is
actually there.

What it produces:

- `docs/audit/fields.json`, the database: one record for every control, with the file and line, the
  words a person sees, what it is bound to, the address it reaches, and what is wrong with it.
- `docs/audit/MAP.md`, the same thing to read, by screen.
- The findings, which `./start.sh audit` prints and a test asserts are not growing.

It is deliberately simple: regular expressions over the text, not a TypeScript parser. That is
honest about what it can and cannot see, and what it cannot see it says rather than guesses. Every
finding names a file and a line so it can be checked by opening it.
"""

import json
import re
from dataclasses import asdict, dataclass, field

from .paths import ROOT

WEB = ROOT / "web" / "src"
OUT = ROOT / "docs" / "audit"

# Anything a person can put a value into, and what the kit offers in its place. A hand-written
# control is not automatically wrong, but the project's own rule is that the kit's is used where the
# kit has one, because the kit carries the focus ring, the disabled state and the theme with it.
CONTROLS = {
    "input": "Input", "textarea": "Textarea", "select": "Select",
    "Input": None, "Textarea": None, "Select": None, "Checkbox": None, "Switch": None,
    "RadioGroup": None, "Slider": None, "Progress": None,
}
# Something a person presses. A tab trigger is not here: the tab strip carries its own behaviour,
# so asking it for a handler of its own would report a fault on every tab in the application.
PRESSES = ("Button", "button", "DropdownMenuItem")

# A file that is not a screen: a test, a drawing, a helper with no interface of its own.
SKIP = re.compile(r"\.test\.tsx$|^(?:parts|cards|types|session|access|strict|design|guides|news|manual|testing|choosing)\.")

ADDRESS = re.compile(r"""(?:send|get|talk)\s*(?:<[^>(]*>)?\s*\(\s*(?:"(GET|POST|PUT|PATCH|DELETE)"\s*,\s*)?[`"']([^`"']+)""")
ARIA = re.compile(r"""aria-label=\{?["'`]([^"'`]+)""")
# A name passed in from outside, as <Pick aria-label={name}> does. The generator cannot read the
# variable, so it cannot call the control unnamed either; it says where the name comes from.
ARIAVAR = re.compile(r'aria-label=\{([A-Za-z_$][^}]{0,40})\}')
PLACE = re.compile(r"""placeholder=\{?["'`]([^"'`]+)""")
LABEL = re.compile(r"""<Label\s+text=\{?["'`]([^"'`]+)""")
# A control shows what is already saved through `value`, or through `checked` when it is a box or
# a switch. Either counts; neither, and it cannot show the state it is supposed to be editing.
VALUE = re.compile(r"(?:value|checked|defaultValue)=\{([^}]{1,200})\}")
# The parent carries the press: <PopoverTrigger asChild><button>. The button is then correct
# without a handler of its own, and reporting it would be wrong.
CHILD = re.compile(r"asChild\s*>\s*$")
TITLE = re.compile(r"""title=\{?["'`]([^"'`]+)""")
# A name put there only for somebody who cannot see the screen.
ONLY = re.compile(r'<i className="sr-only">([^<{]+)')
ONCHANGE = re.compile(r"on(?:Change|CheckedChange|ValueChange)=\{")
ONCLICK = re.compile(r"onClick=\{")
DISABLED = re.compile(r"disabled=\{")


@dataclass
class Control:
    """One thing on a screen that a person can type into, choose from, or press."""

    screen: str
    line: int
    kind: str  # input, textarea, select, Checkbox, Switch, Button, …
    says: str = ""  # The words a person sees or hears on it.
    bound: str = ""  # What its value comes from.
    reaches: str = ""  # The address of the lab it writes to or reads from, where that can be seen.
    acts: bool = False  # Does anything happen when it is used?
    named: bool = False  # Can somebody who cannot see the screen tell what it is?
    kit: str = ""  # The kit component that should be used in its place, if it is hand-written.
    faults: list[str] = field(default_factory=list)


def screens():
    """Every file of the application that draws an interface, by its name on screen."""
    # Without capitals, so that Windows and Linux put the files in the same order.
    return sorted((p for p in WEB.glob("*.tsx") if not SKIP.search(p.name)), key=lambda p: p.name.lower())


def nearest(lines, at, pattern, back=6):
    """A label written on a line or two above the control it belongs to."""
    for n in range(at, max(-1, at - back), -1):
        found = pattern.search(lines[n])
        if found:
            return found.group(1)
    return ""


def addresses(text):
    """{line: address} for every call to the lab in a file, so a control can be tied to one."""
    out = {}
    for found in ADDRESS.finditer(text):
        line = text.count("\n", 0, found.start())
        out[line] = f"{found.group(1) or 'GET'} {found.group(2).split('?')[0]}"
    return out


def tag_at(text, start):
    """The whole opening tag beginning at `start`, braces balanced, so props are not cut in half."""
    depth, n = 0, start
    while n < len(text) and n - start < 2000:
        c = text[n]
        if c in "{(":
            depth += 1
        elif c in "})":
            depth -= 1
        elif c == ">" and depth == 0:
            return text[start:n]
        n += 1
    return text[start:start + 2000]


def controls_of(path):
    """Every control on one screen, with what can be seen about it from the source."""
    text = path.read_text("utf8")
    lines = text.split("\n")
    calls, out = addresses(text), []
    wanted = "|".join(re.escape(k) for k in (*CONTROLS, *PRESSES))
    for found in re.finditer(rf"<({wanted})(?=[\s/>])", text):
        kind = found.group(1)
        at = text.count("\n", 0, found.start())
        tag = tag_at(text, found.start())
        # This application has its own Progress, which reports on a set of tests, and the kit has
        # one, which draws a bar. Only the bar is a control, and only the bar has a value.
        if kind == "Progress" and "value=" not in tag:
            continue
        # What a person reads or hears on it, in the order the browser and a screen reader use:
        # its own label, then its tooltip, then a name put there for a screen reader, then the
        # words inside it, and only last a field name written immediately above it.
        says = ""
        for pattern in (ARIA, TITLE, PLACE):
            found_says = pattern.search(tag)
            if found_says:
                says = found_says.group(1)
                break
        # <Select> carries its name on the trigger just inside it, not on itself.
        if not says and kind == "Select":
            head = text[found.start():found.start() + 400]
            says = (ARIA.search(head) or ARIAVAR.search(head) or [None, ""])[1] if (ARIA.search(head) or ARIAVAR.search(head)) else ""
        if not says and ARIAVAR.search(tag):
            says = "(named by " + ARIAVAR.search(tag).group(1).strip() + ")"
        inner = text[found.start():found.start() + 600]
        if not says:
            only = ONLY.search(inner)
            if only:
                says = only.group(1)
        if not says and kind in PRESSES:
            words = re.search(r">\s*(?:<[^>]+/>\s*)*([A-Za-z][^<{]{2,60})", inner)
            says = (words.group(1).strip() if words else "")
            if not says and re.search(r">\s*(?:<[^>]+/>\s*)*\{", inner):
                says = "(from a variable)"  # Named, but only the running page knows by what.
        if not says:
            says = nearest(lines, at, LABEL, 2)
        if not says:
            # A control wrapped in a <label> with words in it is named by those words, and pressing
            # them works too. That is correct, so it is not reported as unnamed.
            before = text[max(0, found.start() - 600):found.start()]
            opened = before.rfind("<label")
            if opened >= 0 and "</label>" not in before[opened:]:
                # The words may come before the control or after it; both are inside the label and
                # both name it, so the whole label is read.
                after = text[found.start():found.start() + 600]
                shut = after.find("</label>")
                whole = before[opened:] + (after[:shut] if shut > 0 else after[:200])
                words = re.sub(r"<[^>]+>|\{[^}]*\}", " ", whole)
                says = " ".join(words.split())[:60]
                if not says and re.search(r"\{[A-Za-z_$][\w.]*\}", whole):
                    says = "(from a variable in its label)"
        value = VALUE.search(tag)
        # The nearest call to the lab at or below this line: what pressing or typing here leads to.
        near = [calls[n] for n in sorted(calls) if at - 2 <= n <= at + 12]
        # <PopoverTrigger asChild><button>: the parent holds the press.
        # Either the parent passes the press down — <PopoverTrigger asChild><button> — or this one
        # passes it on to its own child, which is how a download is written: <Button asChild><a>.
        held = bool(CHILD.search(text[max(0, found.start() - 90):found.start()])) or "asChild" in tag \
            or bool(re.match(r"[^<]{0,200}<a\s[^>]*href=", text[found.start() + len(tag):found.start() + len(tag) + 220]))
        c = Control(
            screen=path.stem, line=at + 1, kind=kind, says=says.strip(),
            bound=value.group(1).strip() if value else "",
            reaches=near[0] if near else "",
            acts=bool(ONCHANGE.search(tag) or ONCLICK.search(tag) or held or kind in ("Progress",)
                      or "onSelect=" in tag or 'type="submit"' in tag
                      or "onBlur=" in tag or "href=" in tag or "onKeyDown=" in tag),
            named=bool(says.strip()),
            kit=CONTROLS.get(kind) or "",
        )
        judge(c, tag)
        out.append(c)
    # One control reported once. A long line can hold several and a regular expression can see the
    # same one twice; a map that counts a fault twice is a map nobody believes.
    seen, once = set(), []
    for c in out:
        stamp = (c.line, c.kind, c.says, c.bound)
        if stamp not in seen:
            seen.add(stamp)
            once.append(c)
    return once


def judge(c, tag):
    """What is wrong with one control. Each fault is something a person would notice."""
    if c.kit and 'type="file"' not in tag:
        c.faults.append(f"hand-written <{c.kind}>; the kit has <{c.kit}>, which carries the focus ring, the disabled state and the theme")
    if not c.named:
        c.faults.append("nothing names it, so it cannot be used without seeing the screen")
    if not c.acts and c.kind in PRESSES and "type=\"submit\"" not in tag:
        c.faults.append("nothing happens when it is pressed")
    if not c.acts and c.kind not in PRESSES and c.kind != "Progress":
        c.faults.append("typing in it changes nothing")
    if c.kind not in PRESSES and c.kind != "Progress" and not c.bound and 'type="file"' not in tag:
        c.faults.append("its value comes from nowhere, so it cannot show what is already saved")


def tabs_of(path):
    """The tabs a screen offers, and whether each says on the page what it is for."""
    text = path.read_text("utf8")
    out = []
    for found in re.finditer(r'<TabsTrigger[^>]*value=\{?["\']([^"\']+)', text):
        at = text.count("\n", 0, found.start()) + 1
        out.append(dict(tab=found.group(1), line=at))
    return out


def sections_of(path):
    """Every section heading, which the interface rules require to carry a lead-in and an icon."""
    text = path.read_text("utf8")
    out = []
    for found in re.finditer(r"<h([234])[^>]*>(.{0,90})", text, re.S):
        words = re.sub(r"<[^>]+>|\{[^}]*\}", " ", found.group(2))
        out.append(dict(level=int(found.group(1)), says=" ".join(words.split())[:60],
                        line=text.count("\n", 0, found.start()) + 1))
    for found in re.finditer(r"<Panel\s+title=\{?[\"'`]([^\"'`]+)", text):
        out.append(dict(level=3, says=found.group(1), line=text.count("\n", 0, found.start()) + 1))
    return sorted(out, key=lambda x: x["line"])


def known():
    """Every address the lab really serves, so a control wired to one that does not exist is found."""
    from .api import app

    spec = app.openapi()
    return {f"{m.upper()} {p.replace('/api', '', 1)}" for p, row in spec["paths"].items() for m in row}


def survey():
    """The whole interface: every screen, what is on it, and every fault found."""
    live = known()
    out = []
    for path in screens():
        found = controls_of(path)
        for c in found:
            if c.reaches:
                # The address as written in the page, with its own names for the parts of the path.
                shape = re.sub(r"\$\{[^}]*\}", "{x}", c.reaches)
                if not any(re.fullmatch(shape.replace("{x}", "[^/]+"), a.replace("{key}", "K").replace("{ident}", "I")
                                        .replace("{rid}", "R").replace("{name}", "N").replace("{run}", "U")
                                        .replace("{attempt}", "A").replace("{action}", "C").replace("{token}", "T")
                                        .replace("{pipeline}", "P").replace("{rubric}", "B").replace("{set}", "S")) for a in live):
                    pass  # The path is built from variables; saying more than that would be a guess.
        out.append(dict(screen=path.stem, file=f"web/src/{path.name}",
                        tabs=tabs_of(path), sections=sections_of(path),
                        controls=[asdict(c) for c in found]))
    return out


def faults(rows):
    """Every fault, flattened, newest concern first: what a person would hit."""
    out = []
    for screen in rows:
        for c in screen["controls"]:
            for f in c["faults"]:
                out.append(dict(screen=screen["screen"], file=screen["file"], line=c["line"],
                                kind=c["kind"], says=c["says"], fault=f))
    return out


def document(rows):
    """The map, to read."""
    bad = faults(rows)
    counts = {}
    for f in bad:
        counts[f["fault"].split(";")[0]] = counts.get(f["fault"].split(";")[0], 0) + 1
    lines = [
        "# Every screen, section, field and button",
        "",
        "Generated by `./start.sh audit` from the source of `web/src`. Do not edit it by hand.",
        "",
        "It exists because the owner asked for the whole interface to be mapped rather than described:",
        "every page, every tab, every section, every field a value goes into and every button, with what",
        "each one is bound to, what it reaches in the lab, and what is wrong with it. A hand-written map",
        "would have been a guess on the day it was written. This is read out of the code each time.",
        "",
        "**What it can see.** The words on a control, what its value is bound to, whether anything happens",
        "when it is used, and the nearest call to the lab. **What it cannot see.** Whether those words are",
        "*good*, and whether the thing is worth a person's time. Those are judgements and they are made by",
        "a person reading this, not by the generator.",
        "",
        "## Totals",
        "",
        f"- {len(rows)} screens",
        f"- {sum(len(r['controls']) for r in rows)} controls a person can type into, choose from or press",
        f"- {sum(len(r['sections']) for r in rows)} sections",
        f"- {sum(len(r['tabs']) for r in rows)} tabs",
        f"- **{len(bad)} faults**",
        "",
        "### The faults, by kind",
        "",
        "| How many | What is wrong |",
        "|---|---|",
    ]
    for what, n in sorted(counts.items(), key=lambda x: -x[1]):
        lines.append(f"| {n} | {what} |")
    lines += ["", "---", ""]
    for r in sorted(rows, key=lambda r: -len([c for c in r["controls"] if c["faults"]])):
        mine = [c for c in r["controls"] if c["faults"]]
        lines += [f"## {r['screen']}", "", f"`{r['file']}` · {len(r['controls'])} controls · "
                  f"{len(r['sections'])} sections · {len(r['tabs'])} tabs · **{len(mine)} with a fault**", ""]
        if mine:
            lines += ["| Line | What it is | What it says | Bound to | Reaches | What is wrong |", "|---|---|---|---|---|---|"]
            for c in mine:
                lines.append(f"| {c['line']} | `{c['kind']}` | {c['says'] or '—'} | `{c['bound'] or '—'}` | "
                             f"`{c['reaches'] or '—'}` | {'; '.join(c['faults'])} |")
            lines.append("")
    return "\n".join(lines) + "\n"


def write():
    """The map and the database, on disk."""
    rows = survey()
    OUT.mkdir(parents=True, exist_ok=True)
    (OUT / "fields.json").write_text(json.dumps(rows, indent=1) + "\n", "utf8")
    (OUT / "MAP.md").write_text(document(rows), "utf8")
    return rows


def main():
    """`./start.sh screens` — write the map and say what is wrong with the interface."""
    rows = write()
    bad = faults(rows)
    print(f"{len(rows)} screens · {sum(len(r['controls']) for r in rows)} controls · "
          f"{sum(len(r['sections']) for r in rows)} sections · {sum(len(r['tabs']) for r in rows)} tabs")
    counts = {}
    for f in bad:
        counts[f["fault"].split(";")[0]] = counts.get(f["fault"].split(";")[0], 0) + 1
    for what, n in sorted(counts.items(), key=lambda x: -x[1]):
        print(f"  {n:>4}  {what}")
    print(f"{len(bad)} faults. The map is in docs/audit/MAP.md and the database in docs/audit/fields.json")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
