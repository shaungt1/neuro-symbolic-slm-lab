// @vitest-environment jsdom
import { expect, it } from "vitest"
import { change, earlier, moved, overlaps, share, type Cell, type Tracked } from "./Measures"

type Row = Tracked["lines"][0]
const line = (over: Partial<Row> = {}): Row => ({
  id: "accuracy", name: "Fully right", what: "", metric: "accuracy", role: "goal", target: 0.95,
  lower: false, unit: "percent", cells: {}, measured: 0, needs: "", group: "Labels", ...over,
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

/* Comparing runs side by side only works if the thing on the left is a run that measured the same
   line. A blank column is stepped over; the first run has nothing behind it. */
it("finds nothing to compare the first run with", () => {
  expect(earlier(line({ cells: { a: cell(0.1) } }), [test("a"), test("b")], 0)).toBeUndefined()
})

it("compares a run with the one before it", () => {
  const l = line({ cells: { a: cell(0.1), b: cell(0.3) } })
  expect(earlier(l, [test("a"), test("b")], 1)).toEqual(cell(0.1))
})

it("steps over a run that did not measure this line", () => {
  const l = line({ cells: { a: cell(0.1), c: cell(0.3) } })
  expect(earlier(l, [test("a"), test("b"), test("c")], 2)).toEqual(cell(0.1))
})

/* On a line where less is better, a number going down is good news. The word says which it is,
   because the arrow alone has fooled every reader of every dashboard ever built. */
it("calls a rise on a goal line better", () => {
  expect(change(line(), cell(0.6), cell(0.5))).toBe("up 10% — better")
  expect(moved(line(), cell(0.6), cell(0.5))).toBe("complete")
})

it("calls a rise on a line where less is better worse", () => {
  const l = line({ id: "false_approvals", lower: true })
  expect(change(l, cell(0.6), cell(0.5))).toBe("up 10% — worse")
  expect(moved(l, cell(0.6), cell(0.5))).toBe("failed")
})

it("calls a fall on a line where less is better better", () => {
  const l = line({ id: "response_ms", unit: "ms", lower: true })
  expect(change(l, cell(400), cell(900))).toContain("better")
  expect(change(l, cell(400), cell(900))).toContain("down")
})

it("says plainly when nothing moved", () => {
  expect(change(line(), cell(0.5), cell(0.5))).toBe("same as the run before")
  expect(moved(line(), cell(0.5), cell(0.5))).toBe("")
})

it("treats a difference too small to mean anything as no difference", () => {
  expect(change(line(), cell(0.50002), cell(0.5))).toBe("same as the run before")
  expect(change(line({ unit: "ms", lower: true }), cell(400.001), cell(400))).toBe("same as the run before")
})

/* The part that decides whether this panel is science or decoration. Two numbers whose 95% ranges
   overlap are not a difference; calling one of them better is reading a result out of noise.
   These are the real numbers from EXP-002's first two runs. */
const ranged = (value: number, low: number, high: number): Cell => ({ value, range: [low, high] })

it("refuses to call a winner when the two ranges overlap", () => {
  const l = line({ id: "f1", name: "Eligibility F1" })
  const e2b = ranged(0.72, 0.4706, 0.8824), e4b = ranged(0.4, 0, 0.6957)
  expect(overlaps(e4b, e2b)).toBe(true)
  expect(change(l, e4b, e2b)).toBe("down 32%, but the ranges overlap: not established")
  expect(moved(l, e4b, e2b)).toBe("")  // And the colour claims nothing either.
})

it("calls a winner when the ranges are clear of each other", () => {
  const l = line()
  const before = ranged(0.2, 0.1, 0.3), after = ranged(0.8, 0.7, 0.9)
  expect(overlaps(after, before)).toBe(false)
  expect(change(l, after, before)).toBe("up 60% — better")
  expect(moved(l, after, before)).toBe("complete")
})

it("treats ranges that touch at one end as overlapping", () => {
  expect(overlaps(ranged(0.5, 0.4, 0.6), ranged(0.3, 0.2, 0.4))).toBe(true)
})

it("says nothing about uncertainty where a measure has none to report", () => {
  const l = line({ id: "gpu_mb", unit: "MB", lower: true })
  expect(overlaps(cell(4419), cell(8947))).toBe(false)  // No range: nothing to overlap.
  expect(change(l, cell(4419), cell(8947))).toContain("better")
})

it("checks the size of the move before it checks the direction", () => {
  /* Identical ranges and an identical value: "same", never "not established", because nothing
     moved in the first place and a reader should not be told to doubt a non-event. */
  expect(change(line(), ranged(0.5, 0.3, 0.7), ranged(0.5, 0.3, 0.7))).toBe("same as the run before")
})
