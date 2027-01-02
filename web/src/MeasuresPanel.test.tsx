// @vitest-environment jsdom
/* The panel itself, rendered. The pure helpers are covered in Measures.test.tsx; this is the part
   a person actually reads, so it is checked the way they read it: a row per measure, a column per
   run, the change said in words, a dash that explains itself, and nothing that reads as a nought. */
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, render, screen, waitFor, within } from "@testing-library/react"
import { faults } from "./access"
import { MeasuresTab } from "./Measures"
import type { View } from "./types"

/* The lab's news channel, so a test can say "a run finished" instead of waiting for the slow look. */
const heard: ((n: { type: string; key: string }) => void)[] = []
vi.mock("./news", () => ({
  connected: () => true,
  listen: (f: (n: { type: string; key: string }) => void) => { heard.push(f); return () => heard.splice(heard.indexOf(f), 1) },
}))

const view = { experiment: { id: "EXP-009", name: "Mine" } } as unknown as View
const open = vi.fn()

const test_ = (id: string, model: string, at: string, over: object = {}) => ({
  id, name: `${model} + bf16`, model, precision: "bf16", stage: "s1", stage_name: "Stage 2 — the raw models",
  set: "Practice", split: "development", created: at, draft: false, capabilities: [],
  adapter: null, optimizations: [], off: [], seed: 42, temperature: 0, limit: 384, questions: 20,
  commit: "c3f40e3517", uncommitted: false, python: "3.12.10", gpu: "RTX 4070",
  packages: { torch: "2.10.0+cu128", transformers: "5.27.1" }, where: { "cuda:0": 4348 },
  prompt_hash: "93d50b06", case_hash: "fe9da489", lock_hash: "ad6dd55f",
 ...over,
})
const line = (id: string, name: string, over: object = {}) => ({
  id, name, what: `What ${name} is for.`, metric: id, role: "goal", target: 0.95, lower: false,
  unit: "percent", cells: {}, measured: 0, needs: "", group: "Labels", ...over,
})

let answer: object
beforeEach(() => {
  vi.clearAllMocks(); heard.length = 0
  /* The panel reads the measurements; the scorecard dialog it can open reads what may be measured.
     Two addresses, so the mock answers each with its own shape rather than one with both. */
  vi.stubGlobal("fetch", vi.fn(async (url: string) => ({
    ok: true, status: 200, headers: { get: () => "application/json" },
    json: async () => String(url).endsWith("/scorecard") ? { choices: [], proposal: [] } : answer,
  })))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const two = {
  tests: [test_("t1", "e2b", "2027-01-01T04:49:00Z"), test_("t2", "e4b", "2027-01-01T05:10:00Z", { draft: true })],
  lines: [
    line("f1", "Late parcels F1", { cells: { t1: { value: 0.72, hits: 9, total: 20 }, t2: { value: 0.4, was: 0.72, established: true } }, measured: 2 }),
    line("false_positives", "Called late when it was not", { lower: true, target: 0, cells: { t1: { value: 0.636 }, t2: { value: 0.273, was: 0.636, established: true } }, measured: 2 }),
    // Measured in the first run and not the second: this is where a dash appears inside the table.
    line("mcc", "Better than guessing", { target: null, cells: { t1: { value: 0.263 } }, measured: 1 }),
    line("repeat_agreement", "Same answer when asked again", { target: null, needs: "A test with the majority vote switched on" }),
  ],
  empty: [{ name: "Same answer when asked again", needs: "A test with the majority vote switched on" }],
}

/* Each band of the scorecard is its own table, so the run names repeat. Checks that are about the
   columns are scoped to one table, the way a person reads one band at a time. */
const band = async (name: string) => within((await screen.findAllByRole("table")).find(
  t => [...t.querySelectorAll("tbody th")].some(h => (h.textContent ?? "").startsWith(name)))!)

it("puts every run in its own column, oldest first", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const one = await band("Late parcels F1")
  const names = one.getAllByRole("columnheader").map(h => h.textContent ?? "")
  expect(names[0]).toContain("Measure")
  expect(names.findIndex(n => n.includes("e2b"))).toBeLessThan(names.findIndex(n => n.includes("e4b")))
  expect(names[names.length - 1]).toContain("Good enough")
})

it("says in words whether the number moved the right way, not only which way", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  await screen.findAllByText(/Late parcels F1/)
  // F1 fell from 0.72 to 0.40, and higher is better: worse.
  expect(screen.getByText(/down 32% — worse/)).toBeTruthy()
  // Wrongly approved fell from 0.636 to 0.273, and lower is better: better. Same direction, other verdict.
  expect(screen.getByText(/down 36.3% — better/)).toBeTruthy()
})

it("marks a run whose answers nobody has confirmed", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const one = await band("Late parcels F1")
  expect(one.getByRole("columnheader", { name: /e4b/ }).textContent).toContain("draft")
  expect(one.getByRole("columnheader", { name: /e2b/ }).textContent).not.toContain("draft")
})

it("shows a run that did not measure a line as a dash, not a nought", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const one = await band("Better than guessing")
  const row = one.getAllByRole("row").find(r => within(r).queryByText("Better than guessing"))!
  const cells = within(row).getAllByRole("cell")
  expect(cells[0].textContent).toContain("26.3%")  // The run that measured it.
  expect(cells[1].textContent).toBe("—")          // The run that did not. Never 0%.
})

it("lists a measure nothing has produced, with what would fill it", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  // Once on the scorecard at the top of the page, once in the list of measures with no number yet.
  expect((await screen.findAllByText("Same answer when asked again")).length).toBe(2)
  expect(screen.getByText(/majority vote switched on/)).toBeTruthy()
  // And it is kept out of the table, where an unfillable row would be noise on every run.
  const tables = await screen.findAllByRole("table")
  expect(tables.some(t => within(t).queryByText("Same answer when asked again"))).toBe(false)
})

it("shows every measure, blanks included, when a person asks for them", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const toggle = await screen.findByRole("button", { name: /only what has a number/ })
  toggle.click()
  await waitFor(() => expect(screen.getByRole("button", { name: /Showing every measure/ })).toBeTruthy())
  const row = screen.getAllByRole("row").find(r => within(r).queryByText("Same answer when asked again"))!
  expect(within(row).queryByText("0%")).toBeNull()
  expect(within(row).getAllByText("—").length).toBe(2)  // One dash for each run, and no noughts.
})

/* The owner opened this tab and could not tell what it was for. The cause was that with nothing run
   yet it showed an empty table and a button pointing at another tab: it never said what a
   measurement is here, and it would not let them set one up. Both are fixed on this page now. */
it("lets a person choose what is measured without leaving this tab", async () => {
  answer = { tests: [], lines: [], empty: [] }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  expect(await screen.findByText(/The scorecard is empty/)).toBeTruthy()
  ;(await screen.findByRole("button", { name: /Choose what is measured/ })).click()
  expect(await screen.findByRole("dialog")).toBeTruthy()
  expect(screen.getByText(/What you measure in every stage/)).toBeTruthy()
  expect(open).not.toHaveBeenCalled()  // Nothing sends a person somewhere else to do this.
})

it("tells a person the scorecard is ready but nothing has run yet", async () => {
  answer = { tests: [], lines: [line("f1", "Late parcels F1")], empty: [{ name: "Late parcels F1", needs: "" }] }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  expect(await screen.findByText(/No finished test yet/)).toBeTruthy()
  expect(screen.getAllByText(/1 measurement/).length).toBeGreaterThan(0)
})

/* Every measure explains itself: one press says how the number is worked out, on real arithmetic, and where it
   misleads. The words are the measure's own card and none of them is written by this page. */
it("explains a measure from its own card, with the arithmetic and the trap", async () => {
  answer = {
    tests: [], empty: [],
    lines: [{
      ...line("precision", "Precision"),
      card: {
        name: "Precision", group: "Labels", answers: "When the model says yes, how often is that right?",
        by: "code", shape: "rate", better: "higher", unit: "", needs: "A positive label",
        formula: "Right positives divided by all the positives the model claimed.",
        example: "9 right out of 16 claimed is 0.563.",
        why: "It is the price of a wrong yes.",
        cost: "Nothing. It is counted from answers already marked.",
        caution: "Precision can be bought by saying yes less often.",
      },
    }],
  }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const icon = (await screen.findAllByRole("button", { name: "Explain Precision" }))[0]
  icon.click()
  expect(await screen.findByText(/Right positives divided by all the positives/)).toBeTruthy()
  expect(screen.getByText(/9 right out of 16 claimed/)).toBeTruthy()
  expect(screen.getByText(/bought by saying yes less often/)).toBeTruthy()
  expect(screen.getByText(/Worked out by code/)).toBeTruthy()
})

/* A line that measures one part of an answer or one topic of the questions has no card, because the
   part and the topic are the experiment's and the lab invents neither. It says so rather than
   opening an empty dialog. */
it("says plainly when a line has no card of its own", async () => {
  answer = { tests: [], empty: [], lines: [{ ...line("field:decision", "Part: decision"), card: null }] }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const icon = (await screen.findAllByRole("button", { name: "Explain Part: decision" }))[0]
  icon.click()
  expect(await screen.findByText(/nothing is invented for this dialog/)).toBeTruthy()
})

it("says what went wrong instead of showing an empty table", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, status: 500, headers: { get: () => "application/json" }, json: async () => ({ detail: "The test folder is unreadable" }) })))
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  expect(await screen.findByText(/The test folder is unreadable/)).toBeTruthy()
})

it("is readable by somebody who cannot see the colours or the bars", async () => {
  answer = two
  const { container } = render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  await screen.findAllByText(/Late parcels F1/)
  expect(faults(container)).toEqual([])
})

/* The three things that make this a research instrument rather than a dashboard: it refuses a
   verdict it cannot support, it records exactly how each run was made, and it hands the whole
   thing over in a shape a report can use. */
const withRanges = {
  ...two,
  lines: [
    line("f1", "Late parcels F1", {
      cells: {
        t1: { value: 0.72, range: [0.4706, 0.8824], hits: 9, total: 20 },
        t2: { value: 0.4, range: [0, 0.6957], was: 0.72, established: false },
      },
      measured: 2,
    }),
    line("accuracy", "Fully right", {
      cells: {
        t1: { value: 0.2, range: [0.1, 0.3] },
        t2: { value: 0.8, range: [0.7, 0.9], was: 0.2, established: true },
      }, measured: 2,
    }),
  ],
  empty: [],
}

it("refuses to call a winner in the table when the move could be the run going differently", async () => {
  answer = withRanges
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  await screen.findAllByText("Late parcels F1")
  expect(screen.getByText(/down 32%, but it could be the run going differently: not established/)).toBeTruthy()
  expect(screen.queryByText(/down 32% — worse/)).toBeNull()
})

it("still calls a winner when the ranges are clear of each other", async () => {
  answer = withRanges
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  await screen.findAllByText("Fully right")
  expect(screen.getByText(/up 60% — better/)).toBeTruthy()
})

it("shows exactly how each run was made, without working any of it out", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const heading = await screen.findByText(/Exactly how each run was made/)
  const table = heading.closest("section")!.querySelector("table")!
  const body = table.textContent ?? ""
  for (const fact of ["seed 42", "temperature 0", "c3f40e3517", "RTX 4070", "2.10.0+cu128", "93d50b06", "20 questions"])
    expect(body).toContain(fact)
  expect(body).toContain("answers unconfirmed")  // The E4B run, which nobody has checked.
})

it("groups lines under the heading their own measure card gives", async () => {
  answer = { ...two, lines: two.lines.map((l, i) => ({ ...l, group: i === 0 ? "Labels" : "Reliability" })) }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  expect(await screen.findByRole("heading", { name: "Labels" })).toBeTruthy()
  expect(screen.getByRole("heading", { name: "Reliability" })).toBeTruthy()
})

it("offers the whole result in a shape a report can use", async () => {
  answer = withRanges
  const written: string[] = []
  Object.assign(navigator, { clipboard: { writeText: async (t: string) => { written.push(t) } } })
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const button = await screen.findByRole("button", { name: /Copy for a report/ })
  button.click()
  await waitFor(() => expect(written.length).toBe(1))
  const [head, ...rows] = written[0].split("\n")
  expect(head.split(",")).toContain("range_low")
  expect(head.split(",")).toContain("commit")
  expect(head.split(",")).toContain("answers_confirmed")
  expect(rows.length).toBe(4)  // Two measures x two runs: one row each, never a wide grid.
  expect(rows[0]).toContain("0.4706")   // Its uncertainty travels with the number.
  expect(rows[0]).toContain("c3f40e3517")
  expect(rows.every(r => r.split(",").length === head.split(",").length)).toBe(true)
})

/* The table keeps itself current. A run that finishes while this tab is open becomes a new
   column on its own, because the lab announces the change and the panel reads itself again. */
it("shows a run that finished while the tab was open, without anybody pressing anything", async () => {
  answer = { tests: [], lines: [line("f1", "Late parcels F1")], empty: [{ name: "Late parcels F1", needs: "" }] }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  expect(await screen.findByText(/No finished test yet/)).toBeTruthy()
  answer = two
  heard.forEach(f => f({ type: "experiments", key: "EXP-009" }))  // The lab: a test of this experiment changed.
  await waitFor(() => expect(screen.queryByText(/No finished test yet/)).toBeNull())
  expect(screen.getAllByText("Late parcels F1").length).toBeGreaterThan(0)
})

it("ignores news that has nothing to do with a measurement", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  await screen.findAllByText("Late parcels F1")
  const before = (globalThis.fetch as unknown as { mock: { calls: unknown[] } }).mock.calls.length
  heard.forEach(f => f({ type: "chats", key: "EXP-009" }))
  await new Promise(r => setTimeout(r, 300))
  expect((globalThis.fetch as unknown as { mock: { calls: unknown[] } }).mock.calls.length).toBe(before)
})

/* The goals, drawn. A reader opening this tab asks one thing first: did the number this experiment
   is judged on move, and by more than its own uncertainty. A table of columns cannot answer that
   without arithmetic, so the goals are drawn above it — and only the goals, because drawing every
   line would bury the ones that decide anything. */
it("draws every goal that more than one run measured, and nothing else", async () => {
  answer = {
    ...two,
    lines: [
      line("f1", "Late parcels F1", { cells: { t1: { value: 0.72, range: [0.5, 0.87] }, t2: { value: 0.4, range: [0.22, 0.61], was: 0.72, established: true } }, measured: 2 }),
      line("mcc", "Better than guessing", { role: "info", cells: { t1: { value: 0.26 }, t2: { value: 0.31 } }, measured: 2 }),
      line("recall", "Finds the late ones", { cells: { t1: { value: 0.5 } }, measured: 1 }),
    ],
  }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const drawings = (await screen.findAllByRole("img")).filter(d => (d.getAttribute("aria-label") ?? "").includes("every run"))
  expect(drawings).toHaveLength(1)
  // What it says out loud is every run and every number, so nothing is carried by the picture alone.
  const said = drawings[0].getAttribute("aria-label") ?? ""
  expect(said).toContain("Late parcels F1")
  expect(said).toContain("e2b, alone: 72%, likely 50% to 87%")
  expect(said).toContain("e4b, alone: 40%, likely 22% to 61%")
  // A line kept for information is not drawn, and neither is a goal with one run: one point is not
  // a comparison and the table already says what it is.
  expect(said).not.toContain("Better than guessing")
  expect(screen.queryByText("Finds the late ones", { selector: "h5" })).toBeNull()
  expect(faults(document.body)).toEqual([])
})

it("says in words what the drawing means, and does not let the picture carry the verdict", async () => {
  answer = {
    ...two,
    lines: [line("f1", "Late parcels F1", { cells: { t1: { value: 0.72, range: [0.5, 0.87] }, t2: { value: 0.4, range: [0.22, 0.61] } }, measured: 2 })],
  }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  const caption = (await screen.findAllByText(/The dot is what was measured/))[0]
  expect(caption.textContent).toContain("The dashed line is 95%")  // The target, named rather than left as a dashed line alone.
  expect(caption.textContent).toContain("read the verdict in the table")
})

it("draws nothing at all when only one run has finished", async () => {
  answer = { ...two, tests: [test_("t1", "e2b", "2027-01-01T04:49:00Z")] }
  render(<MeasuresTab view={view} open={open} done={() => undefined} />)
  await screen.findAllByRole("table")
  expect(screen.queryAllByRole("img").filter(d => (d.getAttribute("aria-label") ?? "").includes("every run"))).toHaveLength(0)
})
