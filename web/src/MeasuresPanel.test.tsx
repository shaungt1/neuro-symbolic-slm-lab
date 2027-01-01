// @vitest-environment jsdom
/* The panel itself, rendered. The pure helpers are covered in Measures.test.tsx; this is the part
   a person actually reads, so it is checked the way they read it: a row per measure, a column per
   run, the change said in words, a dash that explains itself, and nothing that reads as a nought. */
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, render, screen, waitFor, within } from "@testing-library/react"
import { faults } from "./access"
import { MeasuresTab } from "./Measures"
import type { View } from "./types"

const view = { experiment: { id: "EXP-009", name: "Mine" } } as unknown as View
const open = vi.fn()

const test_ = (id: string, model: string, at: string, over: object = {}) => ({
  id, name: `${model} + bf16`, model, precision: "bf16", stage: "s1", stage_name: "Stage 2 — the raw models",
  set: "Practice", split: "development", created: at, draft: false, capabilities: [], ...over,
})
const line = (id: string, name: string, over: object = {}) => ({
  id, name, what: `What ${name} is for.`, metric: id, role: "goal", target: 0.95, lower: false,
  unit: "percent", cells: {}, measured: 0, needs: "", ...over,
})

let answer: object
beforeEach(() => {
  vi.clearAllMocks()
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: true, status: 200, headers: { get: () => "application/json" }, json: async () => answer })))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const two = {
  tests: [test_("t1", "e2b", "2027-01-01T04:49:00Z"), test_("t2", "e4b", "2027-01-01T05:10:00Z", { draft: true })],
  lines: [
    line("f1", "Eligibility F1", { cells: { t1: { value: 0.72, hits: 9, total: 20 }, t2: { value: 0.4 } }, measured: 2 }),
    line("false_positives", "Approved when it should not", { lower: true, target: 0, cells: { t1: { value: 0.636 }, t2: { value: 0.273 } }, measured: 2 }),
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
  render(<MeasuresTab view={view} open={open} />)
  const one = await band("Eligibility F1")
  const names = one.getAllByRole("columnheader").map(h => h.textContent ?? "")
  expect(names[0]).toContain("Measure")
  expect(names.findIndex(n => n.includes("e2b"))).toBeLessThan(names.findIndex(n => n.includes("e4b")))
  expect(names[names.length - 1]).toContain("Good enough")
})

it("says in words whether the number moved the right way, not only which way", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} />)
  await screen.findAllByText(/Eligibility F1/)
  // F1 fell from 0.72 to 0.40, and higher is better: worse.
  expect(screen.getByText(/down 32% — worse/)).toBeTruthy()
  // Wrongly approved fell from 0.636 to 0.273, and lower is better: better. Same direction, other verdict.
  expect(screen.getByText(/down 36.3% — better/)).toBeTruthy()
})

it("marks a run whose answers nobody has confirmed", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} />)
  const one = await band("Eligibility F1")
  expect(one.getByRole("columnheader", { name: /e4b/ }).textContent).toContain("draft")
  expect(one.getByRole("columnheader", { name: /e2b/ }).textContent).not.toContain("draft")
})

it("shows a run that did not measure a line as a dash, not a nought", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} />)
  const one = await band("Better than guessing")
  const row = one.getAllByRole("row").find(r => within(r).queryByText("Better than guessing"))!
  const cells = within(row).getAllByRole("cell")
  expect(cells[0].textContent).toContain("26.3%")  // The run that measured it.
  expect(cells[1].textContent).toBe("—")          // The run that did not. Never 0%.
})

it("lists a measure nothing has produced, with what would fill it", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} />)
  expect(await screen.findByText("Same answer when asked again")).toBeTruthy()
  expect(screen.getByText(/majority vote switched on/)).toBeTruthy()
  // And it is kept out of the table, where an unfillable row would be noise on every run.
  const tables = await screen.findAllByRole("table")
  expect(tables.some(t => within(t).queryByText("Same answer when asked again"))).toBe(false)
})

it("shows every measure, blanks included, when a person asks for them", async () => {
  answer = two
  render(<MeasuresTab view={view} open={open} />)
  const toggle = await screen.findByRole("button", { name: /only what has a number/ })
  toggle.click()
  await waitFor(() => expect(screen.getByRole("button", { name: /Showing every measure/ })).toBeTruthy())
  const row = screen.getAllByRole("row").find(r => within(r).queryByText("Same answer when asked again"))!
  expect(within(row).queryByText("0%")).toBeNull()
  expect(within(row).getAllByText("—").length).toBe(2)  // One dash for each run, and no noughts.
})

it("sends a person to the Stages tab when the scorecard is empty", async () => {
  answer = { tests: [], lines: [], empty: [] }
  render(<MeasuresTab view={view} open={open} />)
  const button = await screen.findByRole("button", { name: /Set up the scorecard/ })
  button.click()
  expect(open).toHaveBeenCalledWith("stages")
})

it("tells a person the scorecard is ready but nothing has run yet", async () => {
  answer = { tests: [], lines: [line("f1", "Eligibility F1")], empty: [{ name: "Eligibility F1", needs: "" }] }
  render(<MeasuresTab view={view} open={open} />)
  expect(await screen.findByText(/No finished test yet/)).toBeTruthy()
  expect(screen.getByText(/1 measurement/)).toBeTruthy()
})

it("says what went wrong instead of showing an empty table", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, status: 500, headers: { get: () => "application/json" }, json: async () => ({ detail: "The test folder is unreadable" }) })))
  render(<MeasuresTab view={view} open={open} />)
  expect(await screen.findByText(/The test folder is unreadable/)).toBeTruthy()
})

it("is readable by somebody who cannot see the colours or the bars", async () => {
  answer = two
  const { container } = render(<MeasuresTab view={view} open={open} />)
  await screen.findAllByText(/Eligibility F1/)
  expect(faults(container)).toEqual([])
})
