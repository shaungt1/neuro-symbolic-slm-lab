// @vitest-environment jsdom
/* The Library: three shelves for three questions, cards that say what their button does before it is pressed, and an
   information dialog that explains the page itself. */
import { choose } from "./choosing"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { faults } from "./access"
import { Library } from "./Library"
import { Provider, type Lab } from "./session"

const method = (more: object) => ({
  id: "facts", name: "Fact lookup", kind: "capability", status: "trial", version: 2, made_by: "", tags: ["facts"], goal: "Answer from your facts.", how: "Finds the facts and adds them to the prompt", run: "capability:facts", preset: {},
  check: "", controls: [{ name: "The same model without it", why: "Shows whether it helped" }], undo: "Switch it off.", sources: [], conflicts: [], changes: "prompt", makes: "switch", described_by: "graph-rag", tried: [], watches: [],
  targets: [{ kind: "improve", measure: "accuracy", text: "Fully correct: better by at least 10 points" }], need_names: [{ kind: "graph", name: "Knowledge graph", why: "The things and links", minimum: 1, required: true }],
  fields: [], problems: [], blocked: null, gaps: [], owner: null, ...more,
})
const data = {
  methods: [method({}), method({ id: "lora", name: "Small add-on", kind: "training", run: "pipeline:lora", makes: "adapter", changes: "weights", preset: { rank: 8 }, goal: "Teach a skill." }), method({ id: "later", name: "Not built", status: "idea", run: "", blocked: "Nobody has built it", described_by: undefined })],
  tools: [], measures: [{ id: "accuracy", name: "Fully correct", group: "Answers", answers: "How many answers are right?", by: "code", shape: "rate", better: "higher", unit: "", status: "used",
    needs: "A question set with expected answers", formula: "Right answers divided by questions asked.", example: "31 of 40 is 0.775.", why: "It asks what a user of a model asks.", cost: "Nothing beyond the run.", caution: "A high score on tuned questions says nothing." },
  { id: "drift", name: "Drift", group: "Stability", answers: "How far the answers moved?", by: "code", shape: "rate", better: "lower", unit: "", status: "planned",
    needs: "", formula: "", example: "", why: "", cost: "", caution: "" }], rubrics: [], families: [], problems: [], kinds: {}, status: {},
}
const sent: [string, string, unknown][] = []
const go = vi.fn(), openPipeline = vi.fn(), setView = vi.fn()
const view = { experiment: { id: "EXP-009", name: "Mine", capabilities: [], models: ["small"] } }
const show = (more: object = {}) => render(<Provider value={{ view, go, openPipeline, setView, openSettings: vi.fn(), models: [{ id: "small", name: "Small model", ready: true }], catalog: { optimizations: [] }, ...more } as unknown as Lab}><Library /></Provider>)

beforeEach(() => {
  sent.length = 0; sessionStorage.clear(); vi.clearAllMocks()
  vi.stubGlobal("fetch", vi.fn(async (url: string, how?: RequestInit) => {
    sent.push([how?.method ?? "GET", url, how?.body && JSON.parse(String(how.body))])
    const answer = url.includes("library/inbox") || url.includes("audit") ? [] : url.includes("library/plan") ? { fit: { state: "needs", stop: [], lacks: ["Knowledge graph"], tried: [] }, steps: [{ name: "Before", what: "Test it as it is" }], questions: { have: 5, advised: 100 }, also: [] }
      : url.includes("catalogue") ? { methods: [], counts: { total: 555 }, families: {}, places: {}, templates: [], shapes: {}, texts: {}, here: {}, inside: [] } : url.includes("library?") ? data : view
    return { ok: true, headers: { get: () => "application/json" }, json: async () => answer }
  }))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

it("offers three shelves, and the first one holds only what runs", async () => {
  show()
  expect((await screen.findAllByRole("tab")).map(t => t.querySelector("strong")?.textContent)).toEqual(["Ready to use", "Look it up", "Measures, tools and new cards"])
  expect(screen.getByText("Fact lookup")).toBeTruthy()
  expect(screen.queryByText("Not built")).toBeNull()
  expect(screen.getByText(/1 idea that is not built yet is left out/)).toBeTruthy()
  await choose(screen.getByLabelText("Show"), "Also ideas that are not built")
  expect(screen.getByText("Not built")).toBeTruthy()
  expect(faults(document.body)).toEqual([])
})
it("narrows the shelf down to what somebody wants to reach", async () => {
  show()
  fireEvent.click((await screen.findByRole("group", { name: "What do you want to reach?" })).querySelectorAll("button")[1])
  expect(screen.queryByText("Fact lookup")).toBeNull()
  expect(screen.getByText("Small add-on")).toBeTruthy()
})
it("explains the page in a dialog", async () => {
  show()
  fireEvent.click(await screen.findByRole("button", { name: "What is this page?" }))
  expect(screen.getByRole("dialog").textContent).toContain("It does not change a model.")
})
it("says what the button of a card does, adds the method, and says what to do next", async () => {
  show()
  fireEvent.click(await screen.findByText("Fact lookup"))
  expect(screen.getByText(/It is switched off at first, so nothing changes until you switch it on/)).toBeTruthy()
  expect(await screen.findByText("Still missing: Knowledge graph.")).toBeTruthy()
  expect(faults(document.body)).toEqual([])
  fireEvent.click(screen.getByRole("button", { name: "Add to EXP-009" }))
  expect(await screen.findByText(/Added to Mine. It needs knowledge graph/)).toBeTruthy()
  expect(sent.some(([how, url, body]) => how === "POST" && url.includes("library/use") && (body as { method: string }).method === "facts")).toBe(true)
})
it("opens training in Pipelines with the method and the model filled in", async () => {
  show()
  fireEvent.click(await screen.findByText("Small add-on"))
  fireEvent.click(screen.getByRole("button", { name: "Open in Pipelines" }))
  expect(openPipeline).toHaveBeenCalledWith("lora", { rank: 8, model: "small" })
})
it("asks for an experiment first when none is open", async () => {
  show({ view: undefined })
  fireEvent.click(await screen.findByText("Fact lookup"))
  fireEvent.click(screen.getByRole("button", { name: "Open an experiment first" }))
  expect(go).toHaveBeenCalledWith("Start")
})
it("opens the reference book when another page asks for it", async () => {
  show({ tab: "book" })
  await waitFor(() => expect(screen.getByRole("tab", { name: /Look it up/ }).getAttribute("aria-selected")).toBe("true"))
})

/* The owner asked for a place holding every measure, not only the ones an experiment happens to
   use, and for each one to explain itself in full. A measure the lab cannot count yet says so
   rather than showing empty headings. */
it("holds every measure the lab can count, each explaining itself in full", async () => {
  show()
  fireEvent.click((await screen.findAllByRole("tab")).find(t => t.textContent?.includes("Measures"))!)
  expect(screen.getByText(/1 measure the lab can count today/)).toBeTruthy()
  const row = screen.getByText("Fully correct").closest("details")!
  expect(row.textContent).toContain("How many answers are right?")
  fireEvent.click(row.querySelector("summary")!)
  for (const said of ["How it is worked out.", "An example.", "Why it is taken.", "Where it misleads.", "What it costs.", "What it needs."]) {
    expect(row.textContent).toContain(said)
  }
  const soon = screen.getByText("Drift").closest("details")!
  fireEvent.click(soon.querySelector("summary")!)
  expect(soon.textContent).toContain("Described but not built yet")
  expect(soon.textContent).not.toContain("How it is worked out.")
  expect(faults(document.body)).toEqual([])
})
