// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import App from "./App"
import { csv } from "./Reader"
import { combinations } from "./Tests"

const model = (id: string, name: string, experiment: string | null = null) => ({ id, name, ready: true, adapters: [], can: ["chat", "test", "switch"], experiment, original: !experiment, tags: [], bytes: 1, repo: "x/" + id, layers: 2 })
const models = [model("e4b", "Gemma 4 E4B"), model("12b", "Gemma 4 12B"), model("made", "Made in one", "EXP-001")]
const view = (id: string, name: string, own: string[]) => ({
  experiment: { id, name, goal: "test", status: "active", question: "", expectation: "", created: "2026-01-01", updated: "2026-01-01", models: own, optimizations: [], plugin: null, allowed: [], designs: [], task: { instructions: "", scoring: "contains", labels: [], fields: [], label_field: "", positive: "", tolerance: 0 }, success: {}, capabilities: [], resources: [], notes: "", conclusion: "", local_only: false, plan_lock: null },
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
    const found = path === "models" ? { models, loaded: [] } : path === "shapes" ? shapes : path === "experiments" ? [summary("EXP-001", "First"), summary("EXP-002", "Second")] : views[path.replace("experiments/", "")] ?? null
    return { ok: found !== null, json: async () => found }
  })
  vi.spyOn(HTMLCanvasElement.prototype, "getContext").mockReturnValue({ scale() { }, beginPath() { }, arc() { }, fill() { } } as unknown as CanvasRenderingContext2D)
  // Newer browsers return a promise from scrollIntoView. The page must survive a streamed answer.
  Element.prototype.scrollIntoView = (() => Promise.resolve()) as unknown as typeof Element.prototype.scrollIntoView
  Element.prototype.hasPointerCapture = () => false
})
afterEach(() => { cleanup(); vi.unstubAllGlobals(); vi.restoreAllMocks() })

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
    const found = [...(await screen.findByLabelText("Model model") as HTMLSelectElement).options].map(o => o.text)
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

it("lets an experiment choose its own code and which shared methods it offers", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  fireEvent.click(await screen.findByRole("tab", { name: /Capabilities/ }))
  // The folder the experiment's own Python goes in, and the plug-in it may choose.
  expect(await screen.findByText("x")).toBeTruthy()
  const chooser = await screen.findByLabelText("How it asks and grades") as HTMLSelectElement
  expect([...chooser.options].map(o => o.value)).toEqual(["", "my_task"])
  expect(chooser.value).toBe("")
  // An experiment starts with none of the lab's shared methods. Nothing is offered in silence.
  expect(screen.getByText(/None of the lab's 2 shared methods yet/)).toBeTruthy()
  expect(screen.getByRole("button", { name: /Your own rules/ }).getAttribute("aria-pressed")).toBe("false")
  // And it can define a capability of its own, from a described method or from nothing.
  expect(screen.getByRole("button", { name: /Define a capability/ })).toBeTruthy()
})

it("walks through defining a capability of an experiment's own", async () => {
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  render(<App />)
  fireEvent.click(await screen.findByRole("tab", { name: /Capabilities/ }))
  fireEvent.click(await screen.findByRole("button", { name: /Define a capability/ }))
  // Both ways in: one of the described methods, or a bare shape when none of them fits.
  expect(await screen.findByRole("button", { name: /Browse every described method/ })).toBeTruthy()
  expect(await screen.findByRole("button", { name: /context-provider/ })).toBeTruthy()
  // The shape says whether the lab can run it without any code being written.
  expect(screen.getByText(/no code needed/)).toBeTruthy()
})

it("keeps the lab usable when one page has a fault", async () => {
  vi.spyOn(console, "error").mockImplementation(() => undefined)
  const odd = views["EXP-001"] as { experiment: { capabilities: unknown[] }; offers: unknown[] }, before = { caps: odd.experiment.capabilities, offers: odd.offers }
  const kind = { id: "odd", name: "Odd", where: "around", place: "", how: "", summary: "", proof: "", needs: [], pipelines: [], status: "ready" }
  odd.experiment.capabilities = [{ id: "odd", kind: "odd", name: "My odd one", description: "", expected: "", settings: {}, uses: {} }]
  sessionStorage.setItem("lab.place", JSON.stringify({ page: "Experiment", key: "EXP-001" }))
  try {
    // A choice without options is a field to type in.
    odd.offers = [{ ...kind, settings: [{ name: "order", label: "Order", kind: "choice" }] }]
    render(<App />)
    fireEvent.click(await screen.findByRole("tab", { name: /Capabilities/ }))
    expect((await screen.findByLabelText("Order")).tagName).toBe("INPUT")
    cleanup()
    // Anything worse says so, and the other tabs still open.
    odd.offers = [{ ...kind, settings: undefined }]
    render(<App />)
    fireEvent.click(await screen.findByRole("tab", { name: /Capabilities/ }))
    expect(await screen.findByText("This page could not be shown")).toBeTruthy()
    fireEvent.click(screen.getByRole("tab", { name: /Notes/ }))
    expect(await screen.findByRole("button", { name: "Edit" })).toBeTruthy()
  } finally { odd.experiment.capabilities = before.caps; odd.offers = before.offers }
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
  const top = await screen.findByLabelText("Model you are working on") as HTMLSelectElement
  expect([...top.options].map(o => o.text)).toEqual(["Gemma 4 12B", "Made in one"])
  // Nowhere else on the page can a model be chosen.
  expect(screen.queryByLabelText("Model")).toBeNull()
  fireEvent.change(top, { target: { value: "made" } })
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
  expect((screen.getByLabelText("Model you are working on") as HTMLSelectElement).value).toBe("made")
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
  // Every other tab carries its own, so no tab opens with nothing to explain it.
  fireEvent.click(screen.getByRole("tab", { name: /Measurements/ }))
  const next = await screen.findByRole("heading", { level: 2, name: "Measurements" })
  expect(next.className).not.toContain("sr-only")
  expect(screen.getByText(/with the margin of error on each/)).toBeTruthy()
})
