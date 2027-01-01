// @vitest-environment jsdom
import { expect, it } from "vitest"
import { change, earlier, moved, share, type Cell, type Tracked } from "./Measures"

type Row = Tracked["lines"][0]
const line = (over: Partial<Row> = {}): Row => ({
  id: "accuracy", name: "Fully right", what: "", metric: "accuracy", role: "goal", target: 0.95,
  lower: false, unit: "percent", cells: {}, measured: 0, needs: "", ...over,
})
const test = (id: string): Tracked["tests"][0] => ({
  id, name: id, model: "m", precision: "bf16", stage: null, stage_name: "", set: "Practice",
  split: "development", created: "2027-01-01T00:00:00+00:00", draft: false, capabilities: [],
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
  expect(change(line(), 0.6, 0.5)).toBe("up 10% — better")
  expect(moved(line(), 0.6, 0.5)).toBe("complete")
})

it("calls a rise on a line where less is better worse", () => {
  const l = line({ id: "false_approvals", lower: true })
  expect(change(l, 0.6, 0.5)).toBe("up 10% — worse")
  expect(moved(l, 0.6, 0.5)).toBe("failed")
})

it("calls a fall on a line where less is better better", () => {
  const l = line({ id: "response_ms", unit: "ms", lower: true })
  expect(change(l, 400, 900)).toContain("better")
  expect(change(l, 400, 900)).toContain("down")
})

it("says plainly when nothing moved", () => {
  expect(change(line(), 0.5, 0.5)).toBe("same as the run before")
  expect(moved(line(), 0.5, 0.5)).toBe("")
})

it("treats a difference too small to mean anything as no difference", () => {
  expect(change(line(), 0.50002, 0.5)).toBe("same as the run before")
  expect(change(line({ unit: "ms", lower: true }), 400.001, 400)).toBe("same as the run before")
})
