// @vitest-environment jsdom
import { choose, offered } from "./choosing"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { act, cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import App from "./App"
import { csv } from "./Reader"
import { combinations } from "./Tests"

const model = (id: string, name: string, experiment: string | null = null) => ({ id, name, ready: true, adapters: [], can: ["chat", "test", "switch"], experiment, original: !experiment, tags: [], bytes: 1, repo: "x/" + id, layers: 2 })
const models = [model("e4b", "Gemma 4 E4B"), model("12b", "Gemma 4 12B"), model("made", "Made in one", "EXP-001")]
const view = (id: string, name: string, own: string[]) => ({
  experiment: { id, name, goal: "test", status: "active", question: "", expectation: "", created: "2026-01-01", updated: "2026-01-01", models: own, optimizations: [], plugin: null, allowed: [], designs: [], task: { instructions: "", scoring: "contains", labels: [], fields: [], label_field: "", positive: "", tolerance: 0 }, success: { metric: "accuracy", floor: 0.89, target: 0.98, max_loss: null }, constraints: [], tradeoffs: [], capabilities: [], resources: [], notes: "", conclusion: "", local_only: false, plan_lock: null },
  folder: "x", steps: [], techniques: [{ id: "terms", name: "Terms of " + id, summary: "" }], problems: {}, scopes: [], sets: [], graphs: [], made: [], adapters: [], controls: [], counts: { chats: 0, tests: 0, studies: 0 }, plan_changed: false,
  offers: [], own: [], own_problems: [], lab_problems: [], plugins: { own: ["my_task"], shared: [] },
  shared: [{ id: "rules", name: "Your own rules", place: "Around the model" }, { id: "examples", name: "Worked examples", place: "Around the model" }],
})
const views: Record<string, unknown> = { "EXP-001": view("EXP-001", "First", ["12b"]), "EXP-002": view("EXP-002", "Second", ["e4b"]) }
const summary = (id: string, name: string) => ({ id, name, goal: "test", status: "active", question: "", updated: "", models: 1, files: 0, capabilities: 1, chats: 0, tests: 0 })

class Socket {
  static last: Socket; static all: Socket[] = []
  readyState = 1; sent: Record<string, unknown>[] = []
  onopen?: () => void; onmessage?: (e: { data: string }) => void; onclose?: () => void
  constructor(public url: string) { Socket.last = this; Socket.all.push(this) }
  close() { this.readyState = 3 }
  send(text: string) { this.sent.push(JSON.parse(text)) }
  say(event: object) { act(() => this.onmessage!({ data: JSON.stringify(event) })) }
}
beforeEach(() => {
  localStorage.clear(); sessionStorage.clear(); Socket.all = []
  vi.stubGlobal("WebSocket", Socket)
  vi.stubGlobal("ResizeObserver", class { observe() { } unobserve() { } disconnect() { } })
  vi.stubGlobal("fetch", async (url: string) => {
    const path = url.replace("/api/", "")
    // What the define-your-own form picks from. It comes from the lab, so the page never lists shapes itself.
    const shapes = { shapes: [{ id: "context-provider", text: "Puts your files into the prompt.", runs: true, stage: "prompt", place: "context" }, { id: "engine", text: "A solver works out the answer.", runs: false, stage: "verification", place: "loop" }], families: [{ id: "logic", name: "Logic and solvers" }], places: [{ id: "context", name: "Context" }], properties: ["text", "number", "choice", "flag"], stages: ["prompt", "verification"], files: [{ id: "rules", name: "Decision rules" }] }
    // What one experiment can lend another. The lab says which parts travel; the page never
    // decides that for itself, so the list comes from here in the test too.
    const reuse = {
      parts: [
        { id: "objective", name: "What it is for", what: "The objective, the question, what is expected to happen, and what kind of experiment it is." },
        { id: "success", name: "What counts as success", what: "The measure that settles it, the lowest result that still counts, and the result being aimed at." },
        { id: "scorecard", name: "What is measured", what: "Every line of the scorecard, with what each is for and what would be good enough." },
        { id: "constraints", name: "What it has to work inside", what: "The constraints, word for word." },
        { id: "tradeoffs", name: "What it is giving up", what: "The trade-offs, word for word." },
        { id: "task", name: "How answers are marked", what: "The way every question is asked and every answer is marked." },
        { id: "stages", name: "The shape of the stages", what: "Each stage's name, what it is for, what it works inside and its rules." },
      ],
      experiments: [{ id: "EXP-001", name: "First", status: "active", has: ["objective", "scorecard", "stages"] }],
    }
    const found = path === "models" ? { models, loaded: [] } : path === "shapes" ? shapes : path === "reuse" ? reuse : path === "experiments" ? [summary("EXP-001", "First"), summary("EXP-002", "Second")] : views[path.replace("experiments/", "")] ?? null
    return { ok: found !== null, json: async () => found }
  })
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({ scale() { }, beginPath() { }, arc() { }, fill() { } } as unknown as CanvasRenderingContext2D)
  // Newer browsers return a promise from scrollIntoView. The page must survive a streamed answer.
  Element.prototype.scrollIntoView = (() => Promise.resolve()) as unknown as typeof Element.prototype.scrollIntoView
  Element.prototype.hasPointerCapture = () => false
})
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks() })

/* The tabs of an experiment sit under four groups. Opening one means pressing its group first,
   which is what a person does; a tab of another group is not on the screen until you do. */
const openTab = async (group: RegExp, tab: RegExp) => {
  fireEvent.click(await screen.findByRole("tab", { name: group }))
  fireEvent.click(await screen.findByRole("tab", { name: tab }))
}

it("compares models without an experiment and sends cancellation over the same socket", async () => {
  render(<App />)
  await screen.findAllByText("API connected")
  fireEvent.click(screen.getByRole("button", { name: /Chat with a model/ }))
  fireEvent.click(await screen.findByRole("button", { name: /Gemma 4 E4B/ }))
  fireEvent.click(await screen.findByText("Check a fact"))
  fireEvent.click(screen.getByRole("switch", { name: "Compare" }))
  fireEvent.click(screen.getByText("Done"))
  fireEvent.click(screen.getByRole("button", { name: "Send" }))
  const ws = Socket.last
  act(() => ws.onopen!())
  ws.say({ type: "start", id: "x-0", index: 0 }); ws.say({ type: "delta", index: 0, text: "**Par" }); ws.say({ type: "delta", index: 0, text: "is**" })
  expect((await screen.findByText("Paris", { selector: "strong" }))).toBeTruthy()
  const req = ws.sent[0] as { expected: string; experiment: null; targets: { model: string }[]; techniques: string[] }
  expect(req.expected).toBe("Paris")
  expect(req.experiment).toBeNull()
  expect(req.targets.map(t => t.model)).toEqual(["e4b", "12b"])
  expect(req.techniques).toEqual([])
  fireEvent.click(screen.getByRole("button", { name: "Stop" }))
  expect(ws.sent[1].op).toBe("cancel")
})

it("loads one experiment at a time and shows nothing of the others", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Chat", key: "EXP-001" }))
  render(<App />)
  await waitFor(() => expect(screen.getByRole("button", { name: /^Loaded experiment/ }).textContent).toContain("First"))
  const names = async () => {
    fireEvent.click(await screen.findByRole("button", { name: /^Choose a model/ }))
    fireEvent.click(await screen.findByRole("button", { name: /Precision, adapter/ }))
    /* The kit's select keeps its choices in a layer it opens, so they are read by opening it.
       That is what a person does, and it is the only way to see them. */
    fireEvent.click(await screen.findByRole("combobox", { name: "Model model" }))
    const found = (await screen.findAllByRole("option")).map(o => o.textContent ?? "")
    fireEvent.keyDown(document.activeElement ?? document.body, { key: "Escape" })
    fireEvent.click(screen.getByText("Done"))
    return found
  }
  fireEvent.click(screen.getByRole("button", { name: /Capabilities/ }))
  expect(screen.getByText("Terms of EXP-001")).toBeTruthy()
  fireEvent.click(screen.getByText("Done"))
  expect(await names()).toEqual(["Gemma 4 12B", "Made in one"])

  fireEvent.click(screen.getByRole("button", { name: /^Loaded experiment/ }))
  fireEvent.click(await screen.findByRole("button", { name: /EXP-002/ }))
  await waitFor(() => expect(screen.getByRole("button", { name: /^Loaded experiment/ }).textContent).toContain("Second"))
  expect(localStorage.getItem("lab.experiment")).toBe("EXP-002")
  expect(await names()).toEqual(["Gemma 4 E4B"])
  fireEvent.click(screen.getByRole("button", { name: /Capabilities/ }))
  expect(screen.queryByText("Terms of EXP-001")).toBeNull()
  expect(screen.getByText("Terms of EXP-002")).toBeTruthy()
})

it("starts without a menu and offers experiment pages only inside an experiment", async () => {
  render(<App />)
  await screen.findByRole("button", { name: /Create an experiment/ })
  expect(document.querySelector("header nav button")).toBeNull()
  fireEvent.click(await screen.findByRole("button", { name: /Load a model/ }))
  await screen.findByRole("heading", { name: "Models" })
  expect(screen.queryByRole("button", { name: "Pipelines" })).toBeNull()
})

it("asks a question list in the background and shows the marks the lab gave", async () => {
  let running: object | null = null
  const posted: [string, unknown][] = [], plain = fetch
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    if (init?.method !== "POST") return plain(url)
    posted.push([url, JSON.parse(String(init.body))]); running = { done: 0, total: 1 }; views["bulk/ab"] = run([])
    return { ok: true, json: async () => ({ status: "running" }) }
  })
  const run = (answers: object[]) => ({
    id: "ab", name: "list.csv", experiment: null, created: "2026-01-01", count: 1, heads: ["q", "a"], columns: { prompt: "q", answer: "a" }, method: "contains", labels: [], tolerance: 0, control: answers.length ? "r1" : "", methods: { contains: "" },
    rows: [{ id: "1", prompt: "Capital of France?", context: "", answer: "Paris", accept: [], reject: [], intent: "" }], answers, running: answers.length ? null : running, error: null,
    runs: answers.length ? [{ id: "r1", target: { model: "e4b", precision: "bf16", adapter: null }, techniques: [], system: "", sampling: { temperature: 0, limit: 99 } }] : [],
    summary: answers.length ? [{ id: "r1", answered: 1, failed: 0, right: 1, wrong: 0, unclear: 0, accuracy: 1, range: [.2, 1], ms: 5, tokens_s: 9, cut: 0, checks: {}, classes: null, versus: null }] : [],
  })
  views["bulk/ab"] = run([])
  views["bulk"] = [{ id: "ab", name: "list.csv", created: "2026-01-01", count: 1, method: "contains", models: [] }]
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Chat" }))
  render(<App />)
  fireEvent.click(await screen.findByRole("button", { name: "Question list" }))
  fireEvent.click(await screen.findByRole("button", { name: /list.csv/ }))
  fireEvent.click(await screen.findByRole("button", { name: /^Ask 1 / }))
  await screen.findByRole("button", { name: "Stop" })
  const news = Socket.all.find(s => s.url.endsWith("/api/events"))!
  news.say({ type: "hello" })
  expect(posted[0][0]).toBe("/api/bulk/ab/run")
  expect(posted[0][1]).toMatchObject({ op: "bulk", bulk: "ab", experiment: null, variants: [[]] })
  views["bulk/ab"] = run([{ run: "r1", row: "1", status: "completed", answer: "It is Paris.", result: "right", why: "Contains: Paris", scored_by: "code", checks: [] }])
  news.say({ type: "bulk", key: "ab", running: false, error: null })
  expect(await screen.findByText("It is Paris.")).toBeTruthy()
  expect(screen.getByText("100%")).toBeTruthy()
})

it("builds every test combination once", () => {
  expect(combinations(["plain", "alone", "all", "without"], ["a", "b"])).toEqual([[], ["a"], ["b"], ["a", "b"]])
  expect(combinations(["ladder"], ["a", "b", "c"])).toEqual([["a"], ["a", "b"], ["a", "b", "c"]])
  expect(combinations(["plain", "all"], [])).toEqual([[]])
})

it("reads quoted tables", () => {
  expect(csv('id,text\n1,"a, ""b""\nc"\n')).toEqual([["id", "text"], ["1", 'a, "b"\nc']])
})

it("lets an experiment choose its own code for asking and grading", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await openTab(/What it works with/, /Capabilities/)
  fireEvent.mouseDown(await screen.findByRole("tab", { name: /Programs of this experiment/ }), { button: 0 })
  // The folder the experiment's own Python goes in, and the plug-in it may choose.
  expect(await screen.findByText("x")).toBeTruthy()
  const chooser = await screen.findByLabelText("What asks the questions and marks the answers")
  expect(chooser.textContent).toBe("The lab's own task, from this experiment's files")
  fireEvent.keyDown(chooser, { key: "Enter" })
  expect((await screen.findAllByRole("option")).map(o => o.textContent)).toEqual(["The lab's own task, from this experiment's files", "plugins/my_task.py, of this experiment only"])
})

it("keeps the lab usable when one page has a fault", async () => {
  vi.spyOn(console, "error").mockImplementation(() => undefined)
  const odd = views["EXP-001"] as { experiment: { capabilities: unknown[] } }, before = odd.experiment.capabilities
  odd.experiment.capabilities = [{ id: "odd", kind: "odd", name: "My odd one", description: "", expected: "", settings: {}, uses: {} }]
  // A card that says it runs on something, and leaves out what.
  views["EXP-001/cards"] = { cards: { odd: { id: "odd", why: [], files: [], models: [], stages: [], about: { families: [] } } }, pool: [] }
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  try {
    render(<App />)
    await openTab(/What it works with/, /Capabilities/)
    expect(await screen.findByText("This page could not be shown")).toBeTruthy()
    await openTab(/What it found/, /Notes/)
    // Notes still works: its box for adding to the record is there and usable.
    expect(await screen.findByRole("textbox", { name: /What you want to remember/ })).toBeTruthy()
  } finally { odd.experiment.capabilities = before; delete views["EXP-001/cards"] }
})

it("offers only the models of the open experiment, and says whose they are", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Chat", key: "EXP-002" }))
  render(<App />)
  await waitFor(() => expect(screen.getByRole("button", { name: /^Loaded experiment/ }).textContent).toContain("Second"))
  fireEvent.click(await screen.findByRole("button", { name: /^Choose a model/ }))
  expect(await screen.findByText("Models of Second")).toBeTruthy()
  const box = screen.getByText("Models of Second").closest(".menu2") as HTMLElement
  expect([...box.querySelectorAll(".choiceList strong")].map(x => x.textContent)).toEqual(["Gemma 4 E4B"])
  // No other experiment can be entered from here.
  expect(box.textContent).not.toContain("First")
})

it("draws the layers of a model and keeps the page standing", async () => {
  const tensor = (name: string, part: string) => ({ name, part, dtype: "BF16", shape: [4, 4], parameters: 16, bytes: 32 })
  const layer = (index: number) => ({ index, type: null, parameters: 32, bytes: 64, tensors: [tensor(`model.layers.${index}.self_attn.o_proj.weight`, "Attention"), tensor(`model.layers.${index}.mlp.down_proj.weight`, "Feed-forward")] })
  views["models/12b/layers"] = { model: "12b", runtime: "pytorch", layers: [layer(0), layer(1)], parts: [], config: { vocab_size: 9, num_attention_heads: 2 }, lineage: ["12b"] }
  views["models/12b/scans"] = {}; views["models/12b/studies"] = []
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Visualizer", key: "EXP-001", visual: "12b" }))
  vi.stubGlobal("innerWidth", 1440)
  render(<App />)
  expect(await screen.findByRole("tree", {}, { timeout: 5000 })).toBeTruthy()
  expect(screen.getAllByRole("treeitem").length).toBeGreaterThanOrEqual(2)
  await act(() => new Promise(done => setTimeout(done, 300)))
  expect(screen.queryByText("This page could not be shown")).toBeNull()
})

it("uses the one model at the top of Pipelines for every pipeline", async () => {
  const field = (name: string, kind: string) => ({ name, label: name === "model" ? "Model" : name, kind, help: "", required: name === "model" })
  const pipe = (id: string, name: string, needs: string) => ({ id, name, group: "Shrink", needs, summary: "", steps: "", makes: "", presets: [], fields: [field("model", "model"), field("out", "text")] })
  const old = fetch, posted: { jobs: { pipeline: string; values: Record<string, unknown> }[] }[] = []
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    if (url === "/api/pipelines/review") return { ok: true, json: async () => ({ stop: null, checks: [{ state: "ok", title: "Space", text: "There is enough space." }], steps: ["Load the model"], makes: "", kind: "adapter", command: null }) }
    if (init?.method === "POST") { posted.push(JSON.parse(String(init.body))); return { ok: true, json: async () => ({}) } }
    if (url === "/api/catalog" || url === "/api/pipelines") return { ok: true, json: async () => ({ optimizations: [], pipelines: [pipe("qlora", "Learn", "chat"), pipe("prune", "Cut", "prune")] }) }
    return url.includes("/jobs") || url.includes("/configs") || url.includes("/optimizations") ? { ok: true, json: async () => [] } : old(url)
  })
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Pipelines", key: "EXP-001" }))
  render(<App />)
  const top = () => screen.getByLabelText("Model you are working on")
  await screen.findByLabelText("Model you are working on")
  expect((await offered(top())).map(o => o.textContent)).toEqual(["Gemma 4 12B", "Made in one"])
  fireEvent.keyDown(screen.getByRole("listbox"), { key: "Escape" })
  // Nowhere else on the page can a model be chosen.
  expect(screen.queryByLabelText("Model")).toBeNull()
  await choose(top(), "Made in one")
  // What this model cannot do stays visible, says why, and cannot be chosen.
  expect(screen.getByText("Not possible with Made in one. This model does not support it.")).toBeTruthy()
  expect((screen.getByRole("button", { name: "Choose: Cut" }) as HTMLButtonElement).disabled).toBe(true)
  // Four steps: the work, its settings, a name that says what was done, and the check before the start.
  fireEvent.click(screen.getByRole("button", { name: "Choose: Learn" }))
  fireEvent.click(screen.getByRole("button", { name: "Continue" }))
  fireEvent.click(screen.getByRole("button", { name: "Continue" }))
  expect((screen.getByLabelText("Name of the result") as HTMLInputElement).value).toBe("made-trained")
  fireEvent.click(screen.getByRole("button", { name: "Continue" }))
  expect(await screen.findByText(/There is enough space/)).toBeTruthy()
  expect(posted).toHaveLength(0)
  fireEvent.click(screen.getByRole("button", { name: "Start" }))
  await waitFor(() => expect(posted[0].jobs[0]).toMatchObject({ pipeline: "qlora", values: { model: "made", out: "made-trained" } }))
  // The same model is still chosen for the next piece of work.
  expect(top().textContent).toBe("Made in one")
})

it("says on the page what every tab is for, instead of hiding it from sighted readers", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  // The heading of the open tab is a real heading, not one marked sr-only.
  const head = await screen.findByRole("heading", { level: 2, name: "Overview" })
  expect(head.className).not.toContain("sr-only")
  // And it is followed by a lead-in that says what the tab is for and when to use it.
  expect(screen.getByText(/What this experiment is trying to prove/)).toBeTruthy()
  expect(screen.getByText(/before anything is measured/)).toBeTruthy()
  // Every group and every tab inside one carries its own, so nothing opens unexplained. The group
  // is the heading of the page; the tab within it is a heading under that.
  await openTab(/What it found/, /Measurements/)
  const band = await screen.findByRole("heading", { level: 2, name: "What it found" })
  expect(band.className).not.toContain("sr-only")
  expect(screen.getByText(/with the margin of error on each number/)).toBeTruthy()
  const next = await screen.findByRole("heading", { level: 3, name: "Measurements" })
  expect(next.className).not.toContain("sr-only")
  expect(screen.getByText(/in the order the runs were made/)).toBeTruthy()
})

it("gives the overview the experiment's objective, not a checklist to tick", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  // The objective is named for what it is. "The plan" was a second noun for the same thing.
  expect(await screen.findByRole("heading", { name: /Experiment objective/ })).toBeTruthy()
  expect(screen.queryByRole("heading", { name: /^The plan$/ })).toBeNull()
  expect(screen.queryByRole("heading", { name: /Still to find or make/ })).toBeNull()
  // Nothing on the overview is marked done by hand, so no readiness checklist sits in front
  // of the tab that actually owns the work.
  expect(screen.queryByText(/still missing/)).toBeNull()
  // The owner removed the list of things that would stop the next run: it was a to-do list on
  // a page that is meant to be read, and the tab that owns each thing already says it.
  expect(screen.queryByText(/would stop the next run/)).toBeNull()
  // Every panel carries a lead-in, not just a heading and an icon.
  expect(screen.getByText(/what it does to the model, why it is worth doing/)).toBeTruthy()
  // And it counts what the experiment holds, each count opening the tab that owns it.
  expect(await screen.findByRole("heading", { name: /What is in this experiment/ })).toBeTruthy()
  fireEvent.click(screen.getByRole("button", { name: "Open the Models tab of this experiment" }))
  expect(await screen.findByRole("heading", { name: /Models it starts from/ })).toBeTruthy()
})

it("writes the objective out in rows, with the state of the experiment as chips above them", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await screen.findByRole("heading", { name: /Experiment objective/ })
  // Full statements down the page, each with a name beside it. The owner rejected the earlier
  // version for cutting these into four narrow columns of fragments.
  const rows = document.querySelectorAll(".ovFacts .ovRow")
  expect(rows.length).toBe(3)
  expect(screen.getByText("What this experiment is")).toBeTruthy()
  expect(screen.getByText("What it wants to find out")).toBeTruthy()
  expect(screen.getByText("What is expected to happen")).toBeTruthy()
  // The short facts that used to take a column each are chips above the statements instead.
  expect(document.querySelectorAll(".ovChips [data-slot=badge]").length).toBeGreaterThanOrEqual(5)
  // Where the experiment is, is a path on this computer, not a sentence about one.
  expect(document.querySelector(".ovPath")?.textContent).toBe("x")
})

it("draws the score that counts as success, and says what falling short of it means", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await screen.findByRole("heading", { name: /Experiment objective/ })
  expect(screen.getByRole("heading", { name: /What would count as success/ })).toBeTruthy()
  // Success is a band drawn on a scale, not a bare number in a column.
  expect(document.querySelector(".ovKpiTrack")).toBeTruthy()
})

it("shows the stages as a map in order, and constraints and trade-offs of their own", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  expect(await screen.findByRole("heading", { name: /The stages of this experiment, in order/ })).toBeTruthy()
  // The two things an experiment has to state about itself before its results can be judged.
  expect(screen.getByRole("heading", { name: /Constraints this experiment works under/ })).toBeTruthy()
  expect(screen.getByRole("heading", { name: /Trade-offs this experiment accepts/ })).toBeTruthy()
})

it("keeps the instruction sent with every question beside the data, never on the overview", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await screen.findByRole("heading", { name: /Experiment objective/ })
  expect(screen.queryByLabelText("Instructions given with every question")).toBeNull()
  expect(screen.queryByRole("heading", { name: /Asking and marking/ })).toBeNull()
  await openTab(/What it works with/, /^Data/)
  expect(await screen.findByLabelText("Instructions given with every question")).toBeTruthy()
  expect(screen.getByRole("heading", { name: /How an answer is marked right or wrong/ })).toBeTruthy()
})

it("never asks the owner to confirm answers they loaded themselves", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await openTab(/What it works with/, /^Data/)
  await screen.findByRole("heading", { name: /Data of this experiment/ })
  // Loading a file is the confirmation. The page used to nag about it at the top of the tab.
  expect(screen.queryByText(/are not confirmed/)).toBeNull()
  expect(screen.queryByRole("button", { name: /Confirm the answers/ })).toBeNull()
})

it("offers a way to make a knowledge graph, not only to upload one", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await openTab(/What it works with/, /^Data/)
  // The owner could load a graph but had no way to author one. Both now start here.
  expect(await screen.findByRole("button", { name: /Draw a knowledge graph/ })).toBeTruthy()
  expect(screen.getByRole("button", { name: /Make a graph for each question/ })).toBeTruthy()
})

/* The thirteen tabs of an experiment did not fit in one row. The row scrolls sideways with its
   scrollbar hidden, so on a laptop the last of them were off the edge with nothing on the page to
   say they were there. They sit under four groups now. This holds the top row to four, because the
   fault was the number of them and nothing stops it coming back. */
it("offers four ways into an experiment, not thirteen in a row that scrolls off the screen", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await screen.findByRole("heading", { level: 2, name: "Overview" })
  const top = screen.getAllByRole("tablist")[0]
  const bands = within(top).getAllByRole("tab").map(b => b.textContent?.replace(/\d+$/, "") ?? "")
  expect(bands).toEqual(["Overview", "Stages", "What it works with", "What it found"])
  // Overview has nothing under it, so it offers no second row: a row of one button chooses nothing.
  expect(screen.getAllByRole("tablist")).toHaveLength(1)
  // A group with several does, and every one of them is reachable from it.
  fireEvent.click(await screen.findByRole("tab", { name: /What it works with/ }))
  const parts = within(screen.getAllByRole("tablist")[1]).getAllByRole("tab").map(b => b.textContent?.replace(/\d+$/, "") ?? "")
  expect(parts).toEqual(["Models", "Data", "Documents", "Capabilities", "Tools", "Code"])
})

/* The owner asked to be able to keep adding notes. One box of text cannot be added to: whatever
   you write second replaces the first. These three hold the record to what was asked for. */
it("adds a note to the record instead of replacing what is already written", async () => {
  const sent: { url: string; body: unknown }[] = []
  const realFetch = window.fetch
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    if (init?.method === "POST" && String(url).endsWith("/notes")) {
      sent.push({ url: String(url), body: JSON.parse(String(init.body)) })
      return { ok: true, status: 200, headers: { get: () => "application/json" }, json: async () => ({ id: "note-2", at: "2027-01-01T10:00:00+00:00", text: "x", by: "", about: [] }) }
    }
    return realFetch(url as string, init)
  })
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await openTab(/What it found/, /Notes/)
  const box = await screen.findByRole("textbox", { name: /What you want to remember/ })
  fireEvent.change(box, { target: { value: "The graph lifts recall and costs 400 ms." } })
  fireEvent.click(screen.getByRole("button", { name: /Add this note/ }))
  await vi.waitFor(() => expect(sent).toHaveLength(1))
  // It is added, not sent as a replacement for everything written before.
  expect(sent[0].url).toMatch(/\/experiments\/EXP-001\/notes$/)
  expect(sent[0].body).toMatchObject({ text: "The graph lifts recall and costs 400 ms." })
})

it("lets a note say which stage or capability it is about", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await openTab(/What it found/, /Notes/)
  fireEvent.click(await screen.findByText(/What is this note about\?/))
  // The things of this experiment, named the way they are named everywhere else.
  expect(await screen.findByText("The objective")).toBeTruthy()
  expect(screen.getByText("The measurements")).toBeTruthy()
})

it("writes the conclusion separately from the record, because it is rewritten and notes are not", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  await openTab(/What it found/, /Notes/)
  expect(await screen.findByRole("heading", { name: "Conclusion" })).toBeTruthy()
  expect(screen.getByText(/a conclusion written early is a prediction with the wrong name on it/)).toBeTruthy()
  expect(screen.getByRole("button", { name: /Write it/ })).toBeTruthy()
})

/* "If I go to set up experiment 3 or 4, I will have the same ability to edit and manipulate any of
   these things that we were using." Everything written into an experiment can be used again. */
it("offers to set up a new experiment the way an existing one is set up", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Start" }))
  render(<App />)
  fireEvent.click(await screen.findByRole("button", { name: /Start from another experiment/ }))
  expect(await screen.findByRole("dialog")).toBeTruthy()
  // It says which experiment to take from, and what each part would bring.
  expect(screen.getByRole("combobox", { name: /Take the design from/ })).toBeTruthy()
  expect(screen.getByText("What is measured")).toBeTruthy()
  expect(screen.getByText(/Every line of the scorecard/)).toBeTruthy()
  // And it is explicit that nothing measured comes with it, which is the part that could mislead.
  fireEvent.click(screen.getByRole("button", { name: /Explain What travels and what does not/ }))
  expect(await screen.findByText(/publishing one that was never measured here/)).toBeTruthy()
})

/* "State survives a browser refresh." Proven by unmounting the whole application and rendering it
   again, which is what a refresh does to the page: anything not written down is gone. */
it("brings you back to where you were after a refresh, not to the first tab", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  const first = render(<App />)
  await openTab(/What it works with/, /^Code/)
  const chosen = () => screen.getAllByRole("tab").filter(t => t.getAttribute("aria-selected") === "true").map(t => t.textContent?.replace(/\d+$/, ""))
  expect(chosen()).toEqual(["What it works with", "Code"])
  first.unmount()

  // The page is thrown away and built again. Only what was written down comes back.
  render(<App />)
  await screen.findByRole("heading", { level: 2, name: "What it works with" })
  expect(chosen()).toEqual(["What it works with", "Code"])
})

/* Renaming a model was supported by the lab and missing from the page: the address took a title,
   the list of models applied it, and there was nowhere to type one. */
it("lets a model be renamed, and says the name is the lab's and not the folder's", async () => {
  const sent: { url: string; body: Record<string, unknown> }[] = []
  const real = window.fetch
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    if (init?.method === "PUT" && String(url).includes("/notes")) {
      sent.push({ url: String(url), body: JSON.parse(String(init.body)) })
      return { ok: true, status: 200, headers: { get: () => "application/json" }, json: async () => ({}) }
    }
    return real(url as string, init)
  })
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Models" }))
  render(<App />)
  // Open a model from the list, then its notes. The rename lives with the model, not with a list.
  fireEvent.click((await screen.findAllByRole("button", { name: /^Open/ }))[0])
  fireEvent.click(await screen.findByRole("tab", { name: /^Notes/ }))
  const name = await screen.findByRole("textbox", { name: "Name" })
  fireEvent.change(name, { target: { value: "The 12B we actually use" } })
  fireEvent.click(screen.getByRole("button", { name: /^Save/ }))
  await vi.waitFor(() => expect(sent).toHaveLength(1))
  expect(sent[0].body.title).toBe("The 12B we actually use")
})
