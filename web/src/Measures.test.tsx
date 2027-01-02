// @vitest-environment jsdom
import { expect, it } from "vitest"
import { change, moved, share, type Cell, type Tracked } from "./Measures"

type Row = Tracked["lines"][0]
const line = (over: Partial<Row> = {}): Row => ({
  id: "accuracy", name: "Fully right", what: "", metric: "accuracy", role: "goal", target: 0.95,
  lower: false, unit: "percent", cells: {}, measured: 0, needs: "", group: "Labels", card: null, ...over,
})
const test = (id: string): Tracked["tests"][0] => ({
  id, name: id, model: "m", precision: "bf16", stage: null, stage_name: "", set: "Practice",
  split: "development", created: "2027-01-01T00:00:00+00:00", draft: false, capabilities: [],
  adapter: null, optimizations: [], off: [], seed: 42, temperature: 0, limit: 384, questions: 20,
  commit: "c3f40e3517", uncommitted: false, python: "3.12.10", gpu: "RTX 4070",
  packages: { torch: "2.10.0+cu128", transformers: "5.27.1" }, where: { "cuda:0": 4348 },
  prompt_hash: "93d50b06", case_hash: "fe9da489", lock_hash: "ad6dd55f",

})
const cell = (value: number): Cell => ({ value })

/* A rate already has a natural full bar. Seconds and gigabytes do not, so the widest bar in the
   row is whatever this experiment has actually seen — otherwise a bar would mean nothing at all. */
it("fills a rate bar to the rate itself", () => {
  expect(share(line(), cell(0.42))).toBeCloseTo(0.42)
})

it("never lets a rate over one spill past the end of its bar", () => {
  expect(share(line(), cell(1.4))).toBe(1)
  expect(share(line(), cell(-0.2))).toBe(0)
})

it("measures anything that is not a rate against the largest this experiment has seen", () => {
  const l = line({ unit: "ms", lower: true, cells: { a: cell(400), b: cell(1600) } })
  expect(share(l, cell(400))).toBeCloseTo(0.25)
  expect(share(l, cell(1600))).toBe(1)
})

it("draws no bar at all when every number in the row is nought", () => {
  const l = line({ unit: "ms", cells: { a: cell(0) } })
  expect(share(l, cell(0))).toBe(0)
})

/* On a line where less is better, a number going down is good news. The word says which it is,
   because the arrow alone has fooled every reader of every dashboard ever built. */
it("calls a rise on a goal line better", () => {
  expect(change(line(), { value: 0.6, was: 0.5, established: true })).toBe("up 10% — better")
  expect(moved(line(), { value: 0.6, was: 0.5, established: true })).toBe("complete")
})

it("calls a rise on a line where less is better worse", () => {
  const l = line({ id: "false_approvals", lower: true })
  expect(change(l, { value: 0.6, was: 0.5, established: true })).toBe("up 10% — worse")
  expect(moved(l, { value: 0.6, was: 0.5, established: true })).toBe("failed")
})

it("calls a fall on a line where less is better better", () => {
  const l = line({ id: "response_ms", unit: "ms", lower: true })
  expect(change(l, { value: 400, was: 900, established: true })).toBe("down 500 ms — better")
})

it("says nothing at all about the first run, which has nothing behind it", () => {
  expect(change(line(), cell(0.6))).toBe("")
  expect(moved(line(), cell(0.6))).toBe("")
})

/* Whether a difference is established is the lab's judgement, sent with the cell. The page words
   it and never second-guesses it: that is what keeps the page, the exported table and the written
   report from giving three answers about the same pair of numbers. */
it("refuses to call a winner when the lab says the difference is not established", () => {
  /* The real numbers from EXP-002's first two runs: Eligibility F1 0.72 [0.47, 0.88] then
     0.40 [0.00, 0.70]. These two cannot be paired here, so the ranges decide and they overlap. */
  const l = line({ id: "f1", name: "Eligibility F1" })
  const c: Cell = { value: 0.4, range: [0, 0.6957], was: 0.72, established: false }
  expect(change(l, c)).toBe("down 32%, but it could be the run going differently: not established")
  expect(moved(l, c)).toBe("")  // And the colour claims nothing either.
})

it("calls a winner when the lab says the difference is established", () => {
  const c: Cell = { value: 0.8, range: [0.7, 0.9], was: 0.2, established: true }
  expect(change(line(), c)).toBe("up 60% — better")
  expect(moved(line(), c)).toBe("complete")
})

it("says nothing is to be judged when the lab says there is nothing to judge", () => {
  const c: Cell = { value: 0.5, was: 0.5, established: null }
  expect(change(line(), c)).toBe("same as the run before")
  expect(moved(line(), c)).toBe("")
})

it("treats a difference too small for its own unit to show as no difference", () => {
  expect(change(line(), { value: 0.50002, was: 0.5, established: true })).toBe("same as the run before")
  expect(change(line({ unit: "ms", lower: true }), { value: 400.001, was: 400, established: true })).toBe("same as the run before")
})

it("reports a measure that has no uncertainty to report, such as peak memory", () => {
  const l = line({ id: "gpu_mb", unit: "MB", lower: true })
  expect(change(l, { value: 4419, was: 8947, established: true })).toBe("down 4528 MB — better")
})
