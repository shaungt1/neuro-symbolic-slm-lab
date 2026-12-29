// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { act, cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import App from "./App"
import { csv } from "./Reader"
import { combinations } from "./Tests"

const model = (id: string, name: string, experiment: string | null = null) => ({ id, name, ready: true, adapters: [], can: ["chat", "test", "switch"], experiment, original: !experiment, tags: [], bytes: 1, repo: "x/" + id, layers: 2 })
const models = [model("e4b", "Gemma 4 E4B"), model("12b", "Gemma 4 12B"), model("made", "Made in one", "EXP-001")]
const view = (id: string, name: string, own: string[]) => ({
  experiment: { id, name, goal: "test", status: "active", question: "", expectation: "", created: "2026-01-01", updated: "2026-01-01", models: own, optimizations: [], plugin: null, task: { instructions: "", scoring: "contains", labels: [], fields: [], label_field: "", positive: "", tolerance: 0 }, success: {}, capabilities: [], resources: [], notes: "", conclusion: "", local_only: false, plan_lock: null },
  folder: "x", steps: [], techniques: [{ id: "terms", name: "Terms of " + id, summary: "" }], problems: {}, scopes: [], sets: [], graphs: [], made: [], adapters: [], controls: [], counts: { chats: 0, tests: 0, studies: 0 }, plan_changed: false,
})
const views: Record<string, unknown> = { "EXP-001": view("EXP-001", "First", ["12b"]), "EXP-002": view("EXP-002", "Second", ["e4b"]) }
const summary = (id: string, name: string) => ({ id, name, goal: "test", status: "active", question: "", updated: "", models: 1, files: 0, capabilities: 1, chats: 0, tests: 0 })

class Socket {
  static last: Socket
  readyState = 1; sent: Record<string, unknown>[] = []
  onopen?: () => void; onmessage?: (e: { data: string }) => void; onclose?: () => void
  constructor() { Socket.last = this }
  send(text: string) { this.sent.push(JSON.parse(text)) }
  say(event: object) { act(() => this.onmessage!({ data: JSON.stringify(event) })) }
}
beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal("WebSocket", Socket)
  vi.stubGlobal("ResizeObserver", class { observe() { } unobserve() { } disconnect() { } })
  vi.stubGlobal("fetch", async (url: string) => {
    const path = url.replace("/api/", ""), found = path === "models" ? { models, loaded: [] } : path === "experiments" ? [summary("EXP-001", "First"), summary("EXP-002", "Second")] : views[path.replace("experiments/", "")] ?? null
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
  fireEvent.click(screen.getByRole("button", { name: "Chat" }))
  fireEvent.click(screen.getByText("Check a fact"))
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
  localStorage.setItem("lab.experiment", "EXP-001")
  render(<App />)
  await waitFor(() => expect(screen.getByLabelText("Loaded experiment").textContent).toContain("First"))
  fireEvent.click(screen.getByRole("button", { name: /Capabilities/ }))
  expect(screen.getByText("Terms of EXP-001")).toBeTruthy()
  fireEvent.click(screen.getByText("Done"))
  fireEvent.click(screen.getByRole("button", { name: /Gemma 4 12B/ }))
  const names = () => [...(screen.getByLabelText("Model model") as HTMLSelectElement).options].map(o => o.text)
  expect(names()).toEqual(["Gemma 4 12B", "Made in one"])
  fireEvent.click(screen.getByText("Done"))

  fireEvent.click(screen.getByLabelText("Loaded experiment"))
  fireEvent.click(await screen.findByRole("button", { name: /EXP-002/ }))
  await waitFor(() => expect(screen.getByLabelText("Loaded experiment").textContent).toContain("Second"))
  expect(localStorage.getItem("lab.experiment")).toBe("EXP-002")
  fireEvent.click(screen.getByRole("button", { name: /Gemma 4 E4B/ }))
  expect(names()).toEqual(["Gemma 4 E4B"])
  fireEvent.click(screen.getByText("Done"))
  fireEvent.click(screen.getByRole("button", { name: /Capabilities/ }))
  expect(screen.queryByText("Terms of EXP-001")).toBeNull()
  expect(screen.getByText("Terms of EXP-002")).toBeTruthy()
})

it("asks for an experiment before pages that belong to one", async () => {
  render(<App />)
  await screen.findAllByText("API connected")
  fireEvent.click(screen.getByRole("button", { name: "Pipelines" }))
  await screen.findByText("Load an experiment first")
})

it("builds every test combination once", () => {
  expect(combinations(["plain", "alone", "all", "without"], ["a", "b"])).toEqual([[], ["a"], ["b"], ["a", "b"]])
  expect(combinations(["ladder"], ["a", "b", "c"])).toEqual([["a"], ["a", "b"], ["a", "b", "c"]])
  expect(combinations(["plain", "all"], [])).toEqual([[]])
})

it("reads quoted tables", () => {
  expect(csv('id,text\n1,"a, ""b""\nc"\n')).toEqual([["id", "text"], ["1", 'a, "b"\nc']])
})
