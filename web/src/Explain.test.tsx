// @vitest-environment jsdom
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { Explain, Lookup, MethodBrowser } from "./Explain"
import { Toggles } from "./parts"

const entry = {
  id: "text-to-sql", name: "Text to SQL", family: "translate", family_name: "Language and symbols",
  simple: "It turns a question into a database query.", what: "A parser.", how: "Step by step.",
  needs: "A schema.", gives: "A query.", why: "Databases are exact.", example: "Sales last May.",
  cost: "One call.", ships: "A prompt and a schema.", limits: "Not for free text.",
  customize: ["dialect, which SQL", "schema, which tables", "retries, how many"],
  attaches: ["context"], place_names: ["Context"], template: "translator", maturity: "established",
  related: [{ id: "text-to-graph-query", name: "Text to graph query" }],
  sources: [{ title: "Spider", url: "https://example.org/spider" }],
}
const listing = {
  found: 1, methods: [{ id: entry.id, name: entry.name, family: entry.family, simple: entry.simple, attaches: entry.attaches, template: entry.template, maturity: entry.maturity }],
  families: { translate: "Language and symbols" }, places: { context: "Context" }, templates: ["translator"],
  counts: { total: 555, neuro_symbolic: 442, universal: 35, optimizations: 78, on_the_model: 157, sources: 1151 },
}

beforeEach(() => {
  vi.stubGlobal("fetch", vi.fn(async (url: string) => ({
    ok: true, headers: { get: () => "application/json" },
    json: async () => (url.includes("catalogue/") ? entry : listing),
  })))
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })

it("the information icon opens the whole description of one method", async () => {
  render(<Explain ident="text-to-sql" name="Text to SQL" />)
  fireEvent.click(screen.getByRole("button", { name: "What is Text to SQL?" }))
  expect(await screen.findByText(entry.simple)).toBeTruthy()
  for (const text of ["What it is", "How it works", "What it needs", "Cost", "When not to use it", "How to customize it"])
    expect(screen.getByText(text)).toBeTruthy()
  // Every dialog says what the catalogue is, so nobody reads an entry as a measured result.
  expect(screen.getByText(/Nothing here has been proven in this lab/)).toBeTruthy()
  expect(screen.getByText(/invented/)).toBeTruthy()
  expect(screen.getByRole("link", { name: "Spider" }).getAttribute("href")).toBe("https://example.org/spider")
})

it("tells the reader how mature a method is, in words", async () => {
  render(<Explain ident="text-to-sql" name="Text to SQL" />)
  fireEvent.click(screen.getByRole("button", { name: "What is Text to SQL?" }))
  expect(await screen.findByText(/Established: maintained tools and real use/)).toBeTruthy()
})

it("the browser searches and opens an entry without leaving the dialog", async () => {
  render(<MethodBrowser close={() => undefined} />)
  expect(await screen.findByText(/555 described methods/)).toBeTruthy()
  fireEvent.change(screen.getByLabelText("Search the methods"), { target: { value: "sql" } })
  const row = await screen.findByRole("button", { name: /Text to SQL/ })
  fireEvent.click(row)
  expect(await screen.findByText("What it is")).toBeTruthy()
  await waitFor(() => expect((fetch as unknown as { mock: { calls: string[][] } }).mock.calls.some(c => c[0].includes("find=sql"))).toBe(true))
})

it("every capability in a list has its own way to look the method up", () => {
  render(<Toggles items={[{ id: "rules", name: "Decision rules", summary: "Your policy as steps" }]} value={[]} onChange={() => undefined} />)
  expect(screen.getByRole("button", { name: "Look up Decision rules in the catalogue of methods" })).toBeTruthy()
  expect(screen.getByRole("checkbox", { name: /Decision rules/ })).toBeTruthy()
})

it("a lookup opens the browser with the name already searched", async () => {
  render(<Lookup name="LoRA" />)
  fireEvent.click(screen.getByRole("button", { name: /Look up LoRA/ }))
  await waitFor(() => expect((fetch as unknown as { mock: { calls: string[][] } }).mock.calls.some(c => c[0].includes("find=LoRA"))).toBe(true))
})

it("says so when the catalogue cannot be read, instead of showing nothing", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => ({ ok: false, json: async () => ({ detail: "No method has the id x." }) })))
  render(<Explain ident="x" name="x" />)
  fireEvent.click(screen.getByRole("button", { name: "What is x?" }))
  expect(await screen.findByRole("alert")).toHaveProperty("textContent", "No method has the id x.")
})

it("explains a choice that is not a method, instead of opening the catalogue", async () => {
  render(<Toggles items={[{ id: "plain", name: "Plain model", summary: "Nothing added", help: "Run this first." }]} value={[]} onChange={() => undefined} />)
  fireEvent.click(screen.getByRole("button", { name: "Explain Plain model" }))
  expect(await screen.findByText("Run this first.")).toBeTruthy()
  expect(screen.queryByRole("button", { name: /Look up/ })).toBeNull()
})
