// @vitest-environment jsdom
/* The chat outlives its page: it is read back from the lab, and an answer that is still being written is joined. What
   surrounds it explains itself, and never takes the reply of a model for a right answer by itself. */
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { faults } from "./access"
import { still } from "./App"
import { Chat } from "./Chat"
import { Provider, type Event, type Lab } from "./session"
import { plain, type Model, type Settings, type View } from "./types"

vi.mock("./Wave", () => ({ Wave: () => null }))  // A drawing. This test browser has no canvas.
const model = { id: "small", name: "Small model", ready: true, can: ["chat", "train", "convert"], cannot: { quantize: "It is already compressed" }, adapters: ["tone"], experiment: null, original: true, tags: [], kind: "torch", parent: null } as unknown as Model
const settings = { targets: [plain(model)], parallel: true, system: "", graph: null, org: "", member: "", techniques: [], temperature: 0, seed: 42, limit: 512, top_p: null, top_k: null, min_p: null, repetition_penalty: null, stop: [] } as unknown as Settings
const view = { experiment: { id: "EXP-009", name: "Mine", question: "Does it help?", updated: "1", capabilities: [], resources: [{ id: "old" }], models: ["small"] }, techniques: [], scopes: [], graphs: [], sets: [], adapters: [] } as unknown as View
const run = (answer: string, status = "complete") => ({ id: "r" + answer, index: 0, created: "2026-12-30T10:00:00Z", answer, status, trace: [], metrics: {}, target: plain(model), request: { op: "chat", targets: [plain(model)] } })
const A = "a".repeat(32), stage = { id: "s1", name: "Measure it", goal: "Know where we stand.", state: "started", steps: [{ id: "x", name: "Choose the questions", done: false, why: "Without them nothing can be measured." }], ready: [], done: null, result: "" }
const words = (b: Blob) => new Promise<string>(done => { const r = new FileReader(); r.onload = () => done(String(r.result)); r.readAsText(b) })
const sent: [string, string, string][] = []
let chats: Record<string, unknown>, writing: unknown, talked: { req: Record<string, unknown>; on: (e: Event) => void; closed: () => void }[]
const go = vi.fn(), openPipeline = vi.fn(), setView = vi.fn(), update = vi.fn(), visualize = vi.fn()

beforeEach(() => {
  sessionStorage.clear(); vi.clearAllMocks(); sent.length = 0; talked = []; chats = {}; writing = null
  vi.stubGlobal("requestAnimationFrame", (f: () => void) => { f(); return 0 }); vi.stubGlobal("cancelAnimationFrame", () => undefined)
  vi.stubGlobal("ResizeObserver", class { observe() { /* nothing */ } unobserve() { /* nothing */ } disconnect() { /* nothing */ } })
  Element.prototype.scrollIntoView = () => undefined as never
  vi.stubGlobal("fetch", vi.fn(async (url: string, how?: RequestInit) => {
    sent.push([how?.method ?? "GET", url, how?.body instanceof Blob ? await words(how.body) : String(how?.body ?? "")])
    const ident = /chats\/([a-f0-9]{32})/.exec(url)?.[1]
    const ok = !ident || ident in chats
    const answer = !ok ? { detail: "Not found" } : ident ? chats[ident] : url.includes("chats/writing") ? writing : url.includes("/chats") ? [{ id: A, title: "Who leads Atlas?", updated: "2026-12-30T10:00:00Z", created: "2026-12-30T10:00:00Z", models: ["small"], questions: 2 }]
      : url.includes("/stages") ? { stages: [stage], changes: [], starts: [], scorecard: [] } : url.includes("/files") ? { ...view, experiment: { ...view.experiment, resources: [{ id: "old" }, { id: "from-a-chat" }] } } : /bulk\?name|bulk\/b1/.test(url) ? { id: "b1", name: "From a chat", created: "2026-12-30T10:00:00Z", rows: [], columns: {}, headers: [], method: "contains", methods: {}, labels: [], tolerance: 0, answers: [], runs: [], summary: [], control: null } : []
    return { ok, status: ok ? 200 : 404, headers: { get: () => "application/json" }, json: async () => answer }
  }))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const show = (more: object = {}) => render(<Provider value={{ online: true, busy: false, models: [model], loaded: [], experiments: [], view, setView, settings, update, visualize, go, openPipeline, cancel: vi.fn(), catalog: { optimizations: [], pipelines: [] }, talk: (req: never, on: never, closed: never) => talked.push({ req, on, closed }), ...more } as unknown as Lab}><Chat shown /></Provider>)
const turns = [{ prompt: "Who leads Atlas?", expected: "Maya", results: [run("It is Leo.")] }, { prompt: "And Nova?", expected: null, results: [run("Sam.")] }]
const keep = () => sessionStorage.setItem("lab.at.chat.open.EXP-009", A)

it("reads the chat of this tab back after a refresh, and goes on with it", async () => {
  chats[A] = { id: A, turns, writing: null }; keep(); show()
  expect(await screen.findByText("It is Leo.")).toBeTruthy()
  expect(faults(document.body)).toEqual([])
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "Thanks" } }); fireEvent.click(screen.getByRole("button", { name: "Send" }))
  expect(talked[0].req).toMatchObject({ op: "chat", conversation: A, turn: 2, prompt: "Thanks" })
  expect((talked[0].req.history as unknown[]).length).toBe(4)
})
it("joins an answer that is still being written", async () => {
  chats[A] = { id: A, turns: [turns[0]], writing: { id: "w1", request: { op: "chat", prompt: "And Nova?", conversation: A, turn: 1, targets: [plain(model)] } } }; keep(); show()
  await waitFor(() => expect(talked[0]?.req).toEqual({ op: "follow", id: "w1" }))
  talked[0].on({ type: "start", index: 0, id: "r9" } as Event); talked[0].on({ type: "delta", index: 0, text: "Half an ans" } as Event)
  expect(await screen.findByText("Half an ans")).toBeTruthy()
  expect(screen.getByText("And Nova?")).toBeTruthy()
})
it("finds a running answer by itself when the tab has no chat", async () => {
  writing = { id: "w1", request: { conversation: A } }; chats[A] = { id: A, turns, writing: null }; show()
  expect(await screen.findByText("It is Leo.")).toBeTruthy()
})
it("gives the question back when the lab could not ask it", async () => {
  show()
  fireEvent.change(screen.getByLabelText("Prompt"), { target: { value: "Hello" } }); fireEvent.click(screen.getByRole("button", { name: "Send" }))
  expect((screen.getByLabelText("Prompt") as HTMLTextAreaElement).value).toBe("")
  talked[0].closed()
  await waitFor(() => expect((screen.getByLabelText("Prompt") as HTMLTextAreaElement).value).toBe("Hello"))
  expect(sessionStorage.getItem("lab.at.chat.open.EXP-009")).toBe("")
})
it("says so when a kept chat is gone", async () => {
  keep(); show()
  expect((await screen.findByRole("alert")).textContent).toContain("This chat could not be opened")
  expect(screen.getByText("What should we test?")).toBeTruthy()
})
it("opens an earlier chat", async () => {
  chats[A] = { id: A, turns, writing: null }; show()
  fireEvent.click(screen.getByRole("button", { name: "Earlier chats" }))
  const box = await screen.findByRole("dialog")
  fireEvent.click(await within(box).findByText("Who leads Atlas?"))
  expect(await screen.findByText("It is Leo.")).toBeTruthy()
  expect(sent.every(([, url]) => !/chats/.test(url) || url.includes("experiment=EXP-009"))).toBe(true)
})
it("shows the plan and what comes next", async () => {
  show()
  fireEvent.click(await screen.findByRole("button", { name: "1. Measure it" }))
  const box = screen.getByRole("dialog")
  expect(box.textContent).toContain("Does it help?"); expect(box.textContent).toContain("What comes next: Choose the questions. Without them nothing can be measured.")
  expect(faults(document.body)).toEqual([])
  fireEvent.click(within(box).getByRole("button", { name: /Open this stage/ }))
  expect(go).toHaveBeenCalledWith("Experiment", "stages")
})
it("leads from the chat to the work on the model, and says why something cannot be done", async () => {
  show()
  fireEvent.click(screen.getByRole("button", { name: "Change" }))
  const box = screen.getByRole("dialog")
  expect(box.textContent).toContain("It is already compressed.")
  expect(within(box).queryByRole("button", { name: /For PyTorch/ })).toBeNull()
  expect(faults(document.body)).toEqual([])
  fireEvent.click(within(box).getByRole("button", { name: /Set up the training/ }))
  expect(openPipeline).toHaveBeenCalledWith("qlora", { model: "small" })
})
it("asks for an experiment before it offers work that needs one", () => {
  show({ view: undefined })
  fireEvent.click(screen.getByRole("button", { name: "Change" }))
  expect(screen.getAllByText(/Open an experiment first\./).length).toBeGreaterThan(2)
  expect(screen.queryByRole("button", { name: /Set up the training/ })).toBeNull()
})
it("makes a question list, with right answers only from the person", async () => {
  chats[A] = { id: A, turns, writing: null }; keep(); show(); await screen.findByText("It is Leo.")
  fireEvent.click(screen.getByRole("button", { name: /^Make test questions or training examples/ }))
  const box = screen.getByRole("dialog")
  expect(faults(document.body)).toEqual([])
  expect((within(box).getByLabelText("Question 2", { selector: "textarea" }) as HTMLTextAreaElement).value).toBe("And Nova?")
  fireEvent.click(within(box).getByRole("button", { name: "Make a list of 2 questions" }))
  await waitFor(() => expect(sent.some(([how]) => how === "POST")).toBe(true))
  const [, url, body] = sent.find(([how]) => how === "POST")!
  expect(url).toContain("experiment=EXP-009")
  expect(body.trim().split("\n").map(l => JSON.parse(l))).toEqual([{ prompt: "Who leads Atlas?", answer: "Maya" }, { prompt: "And Nova?" }])
  await waitFor(() => expect(sessionStorage.getItem("lab.at.chat.list.EXP-009")).toBe("b1"))
  expect(sessionStorage.getItem("lab.at.chat.mode.EXP-009")).toBe("list")
})
it("does not save training examples without a right answer, and hands them to the training", async () => {
  chats[A] = { id: A, turns, writing: null }; keep(); show(); await screen.findByText("It is Leo.")
  fireEvent.click(screen.getByRole("button", { name: /^Make test questions or training examples/ }))
  fireEvent.click(screen.getByRole("radio", { name: /Examples for training/ }))
  const save = screen.getByRole("button", { name: "Save 2 examples" }) as HTMLButtonElement
  expect(save.disabled).toBe(true); expect(screen.getByText(/1 example has no right answer yet/)).toBeTruthy()
  fireEvent.click(screen.getAllByText("I have checked this reply, and it is right")[1]); fireEvent.click(save)
  fireEvent.click(await screen.findByRole("button", { name: /Set up the training/ }))
  expect(openPipeline).toHaveBeenCalledWith("qlora", { model: "small", data: "from-a-chat" })
})
it("brings back the chosen settings, without what is gone", () => {
  const before = { ...settings, limit: 90, techniques: ["gone"], graph: "gone", targets: [{ ...plain(model), adapter: "tone" }, { ...plain(model), model: "removed" }] }
  expect(still(before, [model], { ...view, adapters: ["tone"] } as View)).toMatchObject({ limit: 90, techniques: [], graph: null, targets: [{ model: "small", adapter: "tone" }] })
  expect(still(before, [model], view)!.targets[0].adapter).toBeNull()
  expect(still({ ...before, targets: [before.targets[1]] }, [model], view)).toBeUndefined()
})
