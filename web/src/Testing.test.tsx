// @vitest-environment jsdom
import { expect, it } from "vitest"
import { outcomes, plainly } from "./TestCompare"
import { progressOf } from "./TestWork"
import { blank, differs, pair, planned, wilson, wording, type Draft } from "./testing"
import type { Model, View } from "./types"

const model = (id: string, more = {}) => ({ id, name: id.toUpperCase(), ready: true, can: ["test"], adapters: [], experiment: "E", ...more }) as unknown as Model
const at = (m: string, precision = "bf16") => ({ model: m, precision, adapter: null })
const plan = (d: Partial<Draft>) => planned({ ...blank, sets: ["s"], ...d }, [{ id: "graph", name: "Graph", summary: "" }, { id: "grammar", name: "Grammar", summary: "", runtime: "gguf" }])

it("makes one test for each model, question set and combination", () => {
  const made = plan({ goal: "change", models: [at("a"), at("b")], sets: ["s", "t"] })
  expect(made.map(v => [v.set, v.model])).toEqual([["s", "a"], ["s", "b"], ["t", "a"], ["t", "b"]])
  expect(made.every(v => !v.techniques.length)).toBe(true)
})
it("leaves a capability out of a test on a model that cannot use it", () => {
  expect(plan({ goal: "adds", models: [at("a")], plans: ["plain", "all"] }).map(v => v.techniques)).toEqual([[], ["graph"]])
  expect(plan({ goal: "adds", models: [at("g", "gguf")], plans: ["all"] }).map(v => v.techniques)).toEqual([["graph", "grammar"]])
})
it("adds ordinary programs only when that is the question", () => {
  expect(plan({ goal: "need", models: [at("a")], controls: ["rules"] }).map(v => v.model)).toEqual(["rules", "a"])
  expect(plan({ goal: "good", models: [at("a")], controls: ["rules"] }).map(v => v.model)).toEqual(["a"])
})
it("never plans the same test twice, and none for an empty choice", () => {
  expect(plan({ goal: "best", models: [at("a"), at("a"), at("")] })).toHaveLength(1)
})
it("proposes the newest version and the model it was made from", () => {
  const view = { experiment: { id: "E", models: [] } } as unknown as View
  expect(pair(view, [model("old"), model("new", { parent: "old" })]).map(p => p.model)).toEqual(["old", "new"])
})
it("names every difference, so an unfair comparison is seen before it runs", () => {
  expect(differs(at("a"), at("a"))).toEqual([])
  expect(differs(at("a"), at("a", "nf4"))).toEqual(["how the numbers are stored"])
  expect(differs(at("a"), { ...at("b"), adapter: "x" })).toEqual(["the model", "the add-on"])
})
it("works out the same range as the server", () => {
  expect(wilson(28, 40).map(x => +x.toFixed(4))).toEqual([.5457, .8193])
  expect(wilson(16, 20).map(x => +x.toFixed(4))).toEqual([.584, .9193])
})
it("reads the progress that the program writes", () => {
  const lines = progressOf("Loading m bf16\n1/3 q one right 1.5s \n2/3 q2 WRONG 0.5s It failed\n3/3 q3 to grade 2.0s \nTest abc")
  expect(lines.map(l => [l.n, l.of, l.id, l.mark, l.seconds])).toEqual([[1, 3, "q one", "right", 1.5], [2, 3, "q2", "wrong", .5], [3, 3, "q3", "open", 2]])
})
it("counts only questions that both tests have a mark for", () => {
  const c = (a: boolean | null, b: boolean | null) => ({ id: "", prompt: "", expected: null, results: [a, b], answers: [] })
  expect(outcomes([c(true, true), c(true, false), c(false, true), c(false, false), c(null, true)], 1)).toEqual({ both: 1, lost: 1, gained: 1, neither: 1 })
})
it("never calls a difference real when luck explains it", () => {
  const o = (gained: number, lost: number) => ({ both: 20, neither: 5, gained, lost })
  expect(plainly(o(9, 1), .021, "B").state).toBe("better")
  expect(plainly(o(1, 9), .021, "B").state).toBe("worse")
  expect(plainly(o(5, 4), 1, "B").state).toBe("open")
  expect(plainly(o(0, 0), 1, "B").text).toContain("exactly the same")
  expect(plainly({ both: 0, neither: 0, gained: 0, lost: 0 }, 1, "B").text).toContain("cannot be compared")
})
it("calls a test by your name for it, and always says what was tested", () => {
  const t = { model: "a", name: "First (a + nf4)", label: "First", techniques: ["graph"], technique_names: ["Graph"], target: { model: "a", precision: "nf4", adapter: null, optimizations: [], off: [] } }
  expect(wording(t, [model("a")])).toEqual({ title: "First", what: "A, loaded as 4-bit NF4", added: "Graph" })
  expect(wording({ model: "Far away", name: "Mine (Far away (answers brought in))", label: "Mine", techniques: [], target: null }, []).what).toBe("Far away (answers brought in)")
})
