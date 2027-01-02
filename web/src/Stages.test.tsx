// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { StagesTab } from "./Stages"
import { ToolsTab } from "./Tools"
import { Context, type Lab } from "./session"
import { reads, type Stage, type View } from "./types"

const names = [["goal", "What this stage is for"], ["model", "Which model it works on"], ["change", "What is applied to it"], ["data", "What it is asked and what is measured"], ["run", "Run it"], ["result", "What came of it"]]
const stage = (id: string, more = {}): Stage => ({ id, name: "Stage " + id, goal: "Find out", constraints: [], rules: [], instructions: "", models: ["small"], compare: null, unchanged: true, changes: [], precision: "bf16", capabilities: [], practice: "p", final: null, result: "", failed: "", tried: [], makes: [], done: null, state: "planned", steps: names.map(([id, name]) => ({ id, name, done: false, why: "" })), runs: [], ready: [], waiting: [], moved: [], results: { columns: [], rows: [] }, ...more })
const line = { id: "right", name: "Fully right", what: "All parts", metric: "accuracy", role: "goal", target: 0.98, lower: false, unit: "percent" }
const view = { experiment: { id: "EXP-009", name: "Nine", models: ["small"], capabilities: [], resources: [{ id: "p", kind: "questions", name: "Practice set", split: "development", count: 4, reviewed_by: "", note: "" }], plan_lock: null }, problems: {}, offers: [], own: [], plugins: { own: [], shared: [] }, folder: "x", adapters: [], sets: [], techniques: [] } as unknown as View
const model = { id: "small", name: "Small", ready: true, bytes: 1e9, can: [], experiment: null }
let board: { stages: Stage[]; changes: string[]; starts: { id: string; name: string; text: string; goal: string }[]; scorecard: unknown[] }, plan: Record<string, unknown>, asked: { method: string; path: string; body: unknown }[]

beforeEach(() => {
  sessionStorage.clear(); asked = []
  vi.stubGlobal("ResizeObserver", class { observe() { } unobserve() { } disconnect() { } })
  board = { stages: [stage("one"), stage("two")], changes: [], starts: [{ id: "baseline", name: "Measure the model as it is", text: "Nothing is changed.", goal: "Find out what the unchanged model can already do." }], scorecard: [line] }
  plan = { action: "practice", stops: [], notes: ["A note"], questions: 4, items: [{ title: "Ask Small", does: "Alone.", gives: "A test.", pipeline: "benchmark", values: { model: "small" } }] }
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/experiments/EXP-009", "").replace("/api/", ""), method = init?.method ?? "GET"
    asked.push({ method, path, body: init?.body && JSON.parse(String(init.body)) })
    return { ok: true, json: async () => path.includes("/plan/") ? plan : path.startsWith("/stages") ? board : view }
  })
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const show = (page = <StagesTab view={view} done={() => undefined} open={() => undefined} />) => render(<Context.Provider value={{ models: [model], experiments: [], kinds: { splits: {}, resources: [] }, catalog: { pipelines: [], optimizations: [] } } as unknown as Lab}>{page}</Context.Provider>)

it("leads through a stage and comes back to the same step after a refresh", async () => {
  show(); fireEvent.click(await screen.findByRole("button", { name: /^2Stage two/ }))
  const steps = await screen.findByRole("list", { name: "Steps of this stage" })
  expect(within(steps).getByRole("button", { name: /1\. What this stage is for/ }).getAttribute("aria-current")).toBe("step")
  fireEvent.change(screen.getByLabelText("Name of this stage"), { target: { value: "Another name" } })
  fireEvent.click(screen.getByRole("button", { name: /Save and continue/ }))
  await waitFor(() => expect(asked.some(a => a.method === "PATCH" && a.path === "/stages/two" && (a.body as Stage).name === "Another name")).toBe(true))
  await waitFor(() => expect(screen.getByRole("button", { name: /2\. Which model it works on/ }).getAttribute("aria-current")).toBe("step"))
  cleanup(); show()
  expect((await screen.findByRole("button", { name: /2\. Which model it works on/ })).getAttribute("aria-current")).toBe("step")
})

it("shows everything that would run, and starts nothing before the last button", async () => {
  sessionStorage.setItem("lab.at.EXP-009.stage", "one"); sessionStorage.setItem("lab.at.EXP-009.one.step", "run")
  show(); fireEvent.click((await screen.findAllByRole("button", { name: /Show what would happen/ }))[0])
  const dialog = await screen.findByRole("dialog")
  expect(within(dialog).getByText("Ask Small")).toBeTruthy()
  expect(asked.some(a => a.method === "POST")).toBe(false)
  fireEvent.click(within(dialog).getByRole("button", { name: /Start now/ }))
  await waitFor(() => expect(asked.filter(a => a.method === "POST").map(a => a.path)).toEqual(["/stages/one/start/practice"]))
})

it("says why something cannot start", async () => {
  plan = { ...plan, stops: ["Choose the final test."], items: [] }
  sessionStorage.setItem("lab.at.EXP-009.stage", "one"); sessionStorage.setItem("lab.at.EXP-009.one.step", "run")
  show(); fireEvent.click((await screen.findAllByRole("button", { name: /Show what would happen/ }))[1])
  expect(within(await screen.findByRole("alert")).getByText("Choose the final test.")).toBeTruthy()
  expect((screen.getByRole("button", { name: /Start now/ }) as HTMLButtonElement).disabled).toBe(true)
})

it("never shows a missing measurement as a zero", () => {
  expect([reads(null), reads(0), reads(0.985), reads(1234.4, "ms")]).toEqual(["—", "0%", "98.5%", "1234 ms"])
})

it("says of every tool what it needs, and closes the ones that cannot work yet", async () => {
  show(<ToolsTab view={view} done={() => undefined} open={() => undefined} help={() => undefined} />)
  expect(screen.getByRole("heading", { name: "Only in this experiment" })).toBeTruthy()
  expect((screen.getByRole("button", { name: "Open: Check the data" }) as HTMLButtonElement).disabled).toBe(false)
  expect((screen.getByRole("button", { name: "Open: Build a knowledge graph" }) as HTMLButtonElement).disabled).toBe(true)
  expect(screen.getByText(/Needs two tables. This experiment has 0/)).toBeTruthy()
})

it("keeps every go at a stage, and the dropped ones most of all", async () => {
  board.stages[1] = stage("two", {
    tried: [
      { id: "r32", at: "2027-01-01T10:00:00", what: "Adapter rank 32", model: "small", pipeline: "lora", values: {}, found: "No better, twice as slow.", outcome: "dropped", tests: [] },
      { id: "r8", at: "2027-01-01T11:00:00", what: "Adapter rank 8", model: "small", pipeline: "lora", values: {}, found: "", outcome: "open", tests: [] },
    ],
  })
  show()
  fireEvent.click(await screen.findByRole("button", { name: /^2Stage two/ }))
  fireEvent.click(within(await screen.findByRole("list", { name: "Steps of this stage" })).getByRole("button", { name: /What came of it/ }))

  expect(await screen.findByText("Adapter rank 32")).toBeTruthy()
  // The one that failed is marked as such, and is still on the page.
  expect(screen.getByTitle("It did not work, or it was not worth what it cost.").textContent).toBe("Dropped")
  expect(screen.getByRole("combobox", { name: "How Adapter rank 32 ended" }).textContent).toBe("Dropped")
  expect((screen.getByLabelText("What Adapter rank 32 found") as HTMLInputElement).value).toBe("No better, twice as slow.")
  expect(screen.getByText("Adapter rank 8")).toBeTruthy()
})

it("writes down a new go, and what an earlier one found", async () => {
  board.stages[1] = stage("two", {
    tried: [{ id: "r8", at: "2027-01-01T11:00:00", what: "Adapter rank 8", model: "", pipeline: "", values: {}, found: "", outcome: "open", tests: [] }],
  })
  show()
  fireEvent.click(await screen.findByRole("button", { name: /^2Stage two/ }))
  fireEvent.click(within(await screen.findByRole("list", { name: "Steps of this stage" })).getByRole("button", { name: /What came of it/ }))

  fireEvent.click(await screen.findByRole("button", { name: "Write one down" }))
  fireEvent.change(screen.getByLabelText("What are you trying"), { target: { value: "Pruned 10% of channels" } })
  fireEvent.click(screen.getByRole("button", { name: "Add it" }))
  await waitFor(() => expect(asked.some(a => a.method === "POST" && a.path.endsWith("/tried")
    && (a.body as { what: string }).what === "Pruned 10% of channels")).toBe(true))

  const found = screen.getByLabelText("What Adapter rank 8 found")
  fireEvent.blur(found, { target: { value: "Lost 4 points." } })
  await waitFor(() => expect(asked.some(a => a.method === "PATCH" && a.path.endsWith("/tried/r8")
    && (a.body as { found: string }).found === "Lost 4 points.")).toBe(true))
})

it("makes the next stage on one press, counting from one, and opens it", async () => {
  show()
  // The button says which stage it would make, so nobody has to count the list first.
  const add = await screen.findByRole("button", { name: /Add stage 3/ })
  fireEvent.click(add)
  // No dialog stands in front of it asking what kind of stage it is: that is chosen inside.
  expect(screen.queryByRole("dialog")).toBeNull()
  await waitFor(() => expect(asked.some(a => a.method === "POST" && a.path === "/stages")).toBe(true))
})

it("names the first stage of an empty experiment stage one, never stage zero", async () => {
  board = { ...board, stages: [] }
  show()
  expect(await screen.findByRole("button", { name: /Add stage 1/ })).toBeTruthy()
  expect(screen.queryByRole("button", { name: /stage 0/i })).toBeNull()
})

it("asks a stage what it works inside and what rules it keeps, beside its objective", async () => {
  sessionStorage.setItem("lab.at.EXP-009.stage", "one"); sessionStorage.setItem("lab.at.EXP-009.one.step", "goal")
  show()
  expect(await screen.findByLabelText("What do you want to know by the end of this stage?")).toBeTruthy()
  expect(screen.getByRole("heading", { name: /What this stage has to work inside/ })).toBeTruthy()
  expect(screen.getByRole("heading", { name: /Rules this stage keeps/ })).toBeTruthy()
  // Neither is a fixed list: a stage writes its own in its own words.
  fireEvent.click(within(screen.getByRole("heading", { name: /Rules this stage keeps/ }).parentElement!.parentElement!).getByRole("button", { name: /Add one/ }))
  expect(screen.getAllByLabelText("In a few words").length).toBeGreaterThan(0)
})

it("does not flood a stage that uses no capability with every capability there is", async () => {
  sessionStorage.setItem("lab.at.EXP-009.stage", "one"); sessionStorage.setItem("lab.at.EXP-009.one.step", "change")
  show()
  /* Read the state a screen reader would read, not the property of one particular element. The
     switch is the kit's, so it is a button that reports aria-checked rather than an input. */
  const toggle = await screen.findByRole("switch", { name: /Put capabilities around the model in this stage/ })
  expect(toggle.getAttribute("aria-checked")).toBe("false")
  expect(screen.getByText(/the model is asked exactly as it is/)).toBeTruthy()
})

it("says what each set of questions is for, because the name alone does not", async () => {
  sessionStorage.setItem("lab.at.EXP-009.stage", "one"); sessionStorage.setItem("lab.at.EXP-009.one.step", "data")
  show()
  expect(await screen.findByText(/Read the answers, learn from the mistakes/)).toBeTruthy()
  // And a stage may say something of its own to the model, which the rest of the lab may not.
  expect(screen.getByRole("textbox", { name: /Anything extra said to the model in this stage only/ })).toBeTruthy()
})

/* "A stage shows everything created or added in it." It used to take opening step five to see
   what a stage had run and step six to see what it measured. */
it("says on every step of a stage what came of it, without opening the step that owns it", async () => {
  sessionStorage.setItem("lab.at.EXP-009.stage", "one"); sessionStorage.setItem("lab.at.EXP-009.one.step", "goal")
  show()
  // On the first step, not the fifth or the sixth.
  expect(await screen.findByRole("heading", { name: /What came of this stage/ })).toBeTruthy()
  // A stage that has produced nothing says so, rather than showing an empty panel.
  expect(screen.getByText(/has not been run, so it has made nothing and measured nothing/)).toBeTruthy()
})
