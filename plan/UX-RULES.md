# The UX rules. Read this before touching any page.

These are the owner's requirements, written down so they are not lost between sessions.
They are not advice. A change that breaks one of them is not finished.

**Read this file before you open any file under `web/src/`.** Every time. Not once a session.

---

## The one test that matters

> Is there enough information here for a human seeing this for the first time, who has no
> access to the conversation that built it, no idea what the agent has read, scanned or
> built, and no idea what the experiment is about?

The user knows nothing. Build for the first-time viewer. If a label needs the conversation
to make sense, the label is wrong.

---

## The six questions. Ask every one of them, of every component.

You are not allowed to skip these, and you are not allowed to answer them by assumption.
Read the code, then answer.

1. **Does this component make sense?** Would a stranger know what it is for?
2. **Does it serve the user's experience and accessibility correctly?**
3. **Do the parts inside it make sense for this application?** Not in general — here.
4. **Is each part needed?**
5. **Is any of it redundant?** Does something else already do this?
6. **Does it create extra work, extra steps or extra clicks?** If yes, remove or automate it.

---

## Hard rules

### Words

- **Every section has a visible title and a lead-in sentence** that says what the section is
  for and when you would use it. No exceptions. A heading hidden from sighted users is a bug,
  not an accessibility feature.
- **No vague subheaders.** "Still to find or make", "Get the data prepared", "The plan",
  "Things still missing" are all failures. Write a sentence that says what it is.
- **Never label anything with a letter joined to a digit.** No requirement, phase, rule, finding
  or field is ever called by a code of that shape, anywhere in this application or in anything
  written about it. Plain nested numbers, or say what the thing is. A code is unreadable to anybody
  who has not memorised the list, which is everybody the first time.
- **No invented vocabulary.** No "brief", no "collection", no "spine". If a word is not
  already in the user's own vocabulary for this domain, do not introduce it. When a technical
  term is unavoidable, explain it on the spot.
- **Use strong, specific wording.** "The plan" is weak. "What this experiment is trying to
  prove" says something.
- Name things what they are. The container is the **experiment**. Its statement of intent is
  the **experiment objective**.

### Flow

- **Top to bottom, left to right, in the order the work is actually done.**
- **The overview is an overview.** High-level information about the experiment, read-only at a
  glance, with the full objective first. It is not a place to interact with missing items,
  and it is not a list of stages.
- **Separate concerns into tabs and sub-tabs.** Do not stack unrelated cards on one page.
  Properties and file paths belong in a settings area, not the overview.
- **Concentric, not fragmented.** Things about one idea live together. If the same idea is
  served by two panels in two places, that is a defect; merge them.
- **One panel, never two, for the same job.** A list of items and a grid of cards that both
  track the same state is redundancy, and it is a defect even if both work.

### Interaction

- **Never make a human tick a box the system can derive.** If a stage is finished, the
  system knows. Progress comes from state, not from the user remembering to mark it.
- **Never ask a human to confirm something they supplied.** Data the owner loads is
  confirmed by the act of loading it.
- **Never split one task across two tabs** such that the user must remember what they did on
  the other one.
- **Every property is editable in the page**, and every property has an API behind it, and
  that API is documented where an agent can read it.
- **State survives a browser refresh.** A triggered pipeline, an open stage, a running test:
  reloading the page must not lose any of it. State is managed per component and updates
  without the user acting.

### Scope

- **Everything in an experiment belongs to that experiment.** Models, data, documents,
  capabilities, code, results. Nothing is offered to it that was not assigned to it, and
  nothing it makes is offered elsewhere unless the owner shares it on purpose.
- A document loaded into an experiment is that experiment's. Do not ask the user to associate
  it with things it is already associated with.

### Components

Use the right shadcn component for the job, not a hand-rolled element with a CSS class.
Match the project's existing colours and theme; do not introduce new ones.

| Job | Component |
|---|---|
| A decision that blocks the page until answered | `alert-dialog` |
| A form or detail view opened over the page | `dialog` |
| A side panel for settings or detail that keeps context | `sheet` |
| A short explanation attached to a control | `popover` (the existing `Tip`) or `tooltip` |
| Tabular data | `table` |
| Choosing one of several values | `select` |
| Free text entry | `input`, `textarea`, `form` with `label` |
| On/off | `switch` or `checkbox` |
| One of a small exclusive set | `radio-group` |
| Progress through a stage or job | `progress` |
| Status, state, counts | `badge` |
| Grouping related content in a panel | `card` |
| Long lists | `scroll-area` |
| Loading | `skeleton` |
| Transient confirmation of an action | `sonner` / toast |
| Where you are in a hierarchy | `breadcrumb` |
| Divide sections visually | `separator` |
| Collapse secondary detail | `accordion`, `collapsible` |
| Search or jump to a thing | `command` |

A component is installed because something needs it, not to tick a list. But a hand-written
`<select>` or `<table>` where the kit has one is a defect.

---

## After every piece of work

A change is not done when it renders. It is done after a gap analysis that answers:

1. **Correctness** — does it do what it claims? Proven how?
2. **Requirements** — which requirement in AGENTS.md does it serve, and which does it still not meet?
3. **Faults** — what happens when it fails, is empty, is slow, or the server is down?
4. **Usability** — can a first-time viewer use it without being told anything?
5. **Accessibility** — labels, roles, focus order, keyboard, contrast, screen reader.

"The tests pass" is not a gap analysis. List every gap found, including ones nobody asked
about.

---

## Standing prohibitions

- **Do not assume.** Read the code, the file, the log. If it is still not confirmed, say "I
  do not know yet, I need to research this", and research it.
- Do not replace the owner's request with an easier one.
- Do not invent a number, a result, a source or a behaviour.
- Do not move on to model work while the interface is unfinished.
