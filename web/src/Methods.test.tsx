// @vitest-environment jsdom
/* The Methods page: the catalogue has to be browsable, not only searchable, and it must never
   look like a list of things this lab can run. */
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { MethodsPage } from "./Methods"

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
  templates: ["engine", "context-provider"],
  counts: {
    total: 555, neuro_symbolic: 442, universal: 35, optimizations: 78, on_the_model: 157, sources: 1151,
    by_family: { logic: 45, knowledge: 40 }, by_maturity: { established: 157, emerging: 138, research: 173 },
  },
}
const asked: string[] = []

beforeEach(() => {
  asked.length = 0
  vi.stubGlobal("fetch", vi.fn(async (url: string) => {
    asked.push(url)
    return { ok: true, headers: { get: () => "application/json" }, json: async () => (url.includes("catalogue/") ? entry : listing) }
  }))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

it("shows how many methods there are and what they are made up of", async () => {
  render(<MethodsPage />)
  expect(await screen.findByText(/555 described/)).toBeTruthy()
  expect(screen.getByText(/442 neuro-symbolic/)).toBeTruthy()
  // The figure that matters to an engineer: how many change the model itself.
  expect(screen.getByText(/157 of the neuro-symbolic ones change the model itself/)).toBeTruthy()
})

it("says plainly that nothing on the page is built or proven here", async () => {
  render(<MethodsPage />)
  expect(await screen.findByText(/Nothing here is built or proven in this lab/)).toBeTruthy()
  expect(screen.getByText(/has not\s+been reviewed by a person in this field/)).toBeTruthy()
})

/* Each axis is a labelled group, so a screen reader says which question the tiles answer. */
const axis = (name: RegExp) => within(screen.getByRole("group", { name }))
const KIND = /What kind of method it is/, WHERE = /Where it acts on the model/

it("offers both axes as tiles, with a count on each kind of method", async () => {
  render(<MethodsPage />)
  expect(await screen.findByRole("group", { name: KIND })).toBeTruthy()
  expect(screen.getByRole("group", { name: WHERE })).toBeTruthy()
  expect(screen.getByRole("group", { name: /What shape the part has/ })).toBeTruthy()
  const logic = axis(KIND).getByRole("button", { name: /Logic and solvers/ })
  expect(logic.querySelector("small")?.textContent).toBe("45")
})

it("filtering by a tile asks the lab for that filter and marks the tile as pressed", async () => {
  render(<MethodsPage />)
  await screen.findByRole("group", { name: KIND })
  const logic = axis(KIND).getByRole("button", { name: /Logic and solvers/ })
  fireEvent.click(logic)
  await waitFor(() => expect(asked.some(u => u.includes("family=logic"))).toBe(true))
  expect(logic.getAttribute("aria-pressed")).toBe("true")
  fireEvent.click(axis(WHERE).getByRole("button", { name: /^Weights/ }))
  await waitFor(() => expect(asked.some(u => u.includes("place=weights"))).toBe(true))
})

it("a method opens its full description in place", async () => {
  render(<MethodsPage />)
  fireEvent.click(await screen.findByRole("button", { name: /Abductive reasoning/ }))
  expect(await screen.findByText(entry.what)).toBeTruthy()
  expect(screen.getByText(entry.limits)).toBeTruthy()
  expect(screen.getByText(entry.cost)).toBeTruthy()
})

it("the filters can be cleared again", async () => {
  render(<MethodsPage />)
  await screen.findByRole("group", { name: KIND })
  fireEvent.click(axis(KIND).getByRole("button", { name: /Logic and solvers/ }))
  fireEvent.click(await screen.findByRole("button", { name: /Clear the filters/ }))
  await waitFor(() =>
    expect(axis(KIND).getByRole("button", { name: /Logic and solvers/ }).getAttribute("aria-pressed")).toBe("false"))
})

it("searching asks the lab for the words, not the browser for a filter", async () => {
  render(<MethodsPage />)
  const box = await screen.findByLabelText("Search every method")
  fireEvent.change(box, { target: { value: "abductive" } })
  await waitFor(() => expect(asked.some(u => u.includes("find=abductive"))).toBe(true))
})

it("opens an explanation when its icon is clicked", async () => {
  render(<MethodsPage />)
  fireEvent.click(await screen.findByRole("button", { name: "Explain How settled it is" }))
  expect(await screen.findByText(/says nothing about whether it suits your use case/)).toBeTruthy()
})
