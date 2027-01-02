// @vitest-environment jsdom
/* The reference book on the Library page: it can be searched and narrowed down, every filter explains itself, it never
   looks like a list of things that run, and what does run leads to its card. */
import { choose } from "./choosing"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { faults } from "./access"
import { Book } from "./Methods"
import { Provider, type Lab } from "./session"

const entry = {
  id: "abductive-reasoning", name: "Abductive reasoning", family: "logic", family_name: "Logic and solvers",
  simple: "It guesses the best explanation for what was observed.", what: "A search for causes.",
  how: "It scores each candidate explanation.", needs: "A set of rules and the observations.",
  gives: "A ranked list of explanations.", why: "Diagnosis needs a reason, not a label.",
  example: "A turbine trips and the best explanation is a blocked filter.", cost: "One solver call per question.",
  ships: "A solver beside the model.", limits: "Not when every cause is equally likely.",
  customize: ["depth, how far back to search", "scoring, which explanation wins"],
  attaches: ["loop", "weights"], place_names: ["Loop", "Weights"], template: "engine", maturity: "research",
  related: [], sources: [{ title: "A paper", url: "https://example.org/paper" }],
}
const listing = {
  found: 1,
  methods: [{ id: entry.id, name: entry.name, family: entry.family, simple: entry.simple, attaches: entry.attaches, template: entry.template, maturity: entry.maturity }],
  families: { logic: "Logic and solvers", knowledge: "Knowledge" },
  places: { loop: "Loop", weights: "Weights", context: "Context" },
  templates: ["engine", "context-provider"], shapes: { engine: "Works something out exactly", "context-provider": "Adds text to the prompt" },
  texts: { family: { logic: "Rules and solvers that prove a result.", knowledge: "Facts and links." }, place: { weights: "The stored numbers." }, template: { engine: "A program works it out." } },
  inside: ["weights"], here: { "abductive-reasoning": [{ id: "guess", name: "Best guess" }] },
  counts: {
    total: 555, neuro_symbolic: 442, universal: 35, optimizations: 78, on_the_model: 157, sources: 1151,
    by_family: { logic: 45, knowledge: 40 }, by_maturity: { established: 157, emerging: 138, research: 173 },
  },
}
const asked: string[] = []

beforeEach(() => {
  asked.length = 0
  vi.stubGlobal("fetch", vi.fn(async (url: string, how?: RequestInit) => {
    asked.push((how?.method ?? "GET") + " " + url)
    return { ok: true, headers: { get: () => "application/json" }, json: async () => (url.includes("catalogue/") ? entry : listing) }
  }))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const openCard = vi.fn(), go = vi.fn(), setView = vi.fn()
const show = (view?: unknown) => render(<Provider value={{ view, go, setView } as unknown as Lab}><Book openCard={openCard} /></Provider>)
const mine = { experiment: { id: "EXP-009", name: "Mine" } }

it("says how many methods are explained and that this is text to read", async () => {
  show()
  expect(await screen.findByText(/555 methods are explained here: 442 neuro-symbolic/)).toBeTruthy()
  expect(screen.getByText(/157 of the neuro-symbolic ones change the model itself/)).toBeTruthy()
  expect(screen.getByText(/not a list of things that are switched on/)).toBeTruthy()
  expect(screen.getByText(/has not been reviewed by a person in this field/)).toBeTruthy()
})
it("asks the lab for the words and the filters, and can clear them again", async () => {
  show()
  const logic = await screen.findByLabelText("What idea is behind it?"), before = logic.textContent
  await choose(logic, "Logic and solvers (45)")
  expect(logic.textContent).toBe("Logic and solvers (45)")
  fireEvent.change(screen.getByLabelText("Search every method"), { target: { value: "abductive" } })
  await waitFor(() => expect(asked.some(u => u.includes("find=abductive") && u.includes("family=logic"))).toBe(true))
  fireEvent.click(screen.getByLabelText("Only what already runs in this lab"))
  await waitFor(() => expect(asked.some(u => u.includes("here=true"))).toBe(true))
  fireEvent.click(screen.getByRole("button", { name: /Clear the filters/ }))
  expect(logic.textContent).toBe(before)
})
it("explains every value of a filter", async () => {
  show()
  await screen.findByLabelText("What idea is behind it?")
  fireEvent.click(screen.getByRole("button", { name: "Explain What idea is behind it?" }))
  expect(await screen.findByText("Rules and solvers that prove a result.")).toBeTruthy()
})
it("opens the whole description, and leads to the card when the lab can run it", async () => {
  show()
  fireEvent.click(await screen.findByRole("button", { name: /Abductive reasoning/ }))
  expect(await screen.findByText(entry.limits)).toBeTruthy()
  expect(screen.getByText("Runs in this lab")).toBeTruthy()
  fireEvent.click(screen.getByRole("button", { name: /open the card Best guess/ }))
  expect(openCard).toHaveBeenCalledWith("guess")
  expect(faults(document.body)).toEqual([])
})
it("builds a method in the open experiment only after it said what will happen", async () => {
  show(mine)
  fireEvent.click(await screen.findByRole("button", { name: /Abductive reasoning/ }))
  fireEvent.click(await screen.findByRole("button", { name: /Build it in EXP-009/ }))
  expect(await screen.findByText(/No model is changed, and nothing is switched on/)).toBeTruthy()
  expect(screen.getByText(/This kind also needs some code/)).toBeTruthy()
  expect(asked.some(u => u.startsWith("POST"))).toBe(false)
  fireEvent.click(screen.getByRole("button", { name: "Build it" }))
  await waitFor(() => expect(go).toHaveBeenCalledWith("Experiment", "capabilities"))
  expect(asked).toContain("POST /api/experiments/EXP-009/designs")
})
