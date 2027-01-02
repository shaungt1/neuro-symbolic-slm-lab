// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen } from "@testing-library/react"
import { afterEach, expect, it, vi } from "vitest"
import { DataTab, LOOSE, Review, grouped } from "./Files"
import { Context, type Lab } from "./session"
import { attached, attachment, type Held, type Resource, type View } from "./types"

afterEach(() => { cleanup(); vi.unstubAllGlobals() })

const file = (id: string, collection = ""): Resource => ({
  id, kind: "table", name: id, path: `data/${id}.csv`, bytes: 1, added: "", split: null,
  count: 1, source: "", made_by: "", reviewed_by: "", reviewed_at: "", note: "", about: [], collection,
})

it("puts each file under the name its owner gave it", () => {
  const found = grouped([file("a", "Source tables"), file("b", "Source tables"), file("c", "Knowledge")],
    [{ name: "Source tables" }, { name: "Knowledge" }])
  expect(found.map(([name, files]) => [name, files.map(f => f.id)]))
    .toEqual([["Source tables", ["a", "b"]], ["Knowledge", ["c"]]])
})

it("gathers what is in no collection rather than hiding it", () => {
  const found = grouped([file("a", "Knowledge"), file("loose")], [{ name: "Knowledge" }])
  expect(found.map(([name]) => name)).toEqual(["Knowledge", LOOSE])
  expect(found[1][1].map(f => f.id)).toEqual(["loose"])
})

it("leaves out a collection that holds nothing", () => {
  expect(grouped([file("a", "Kept")], [{ name: "Kept" }, { name: "Emptied" }]).map(([n]) => n)).toEqual(["Kept"])
})

it("is every file in one group when none has a collection", () => {
  const found = grouped([file("a"), file("b")], [])
  expect(found).toHaveLength(1)
  expect(found[0][0]).toBe(LOOSE)
})

it("reads what a file is about, and still reads the older form as a model", () => {
  // The field held nothing but model names before it could hold anything else, so a value
  // with no colon has to keep meaning the same thing or every stored document changes meaning.
  expect(attached(["objective", "stage:s1", "capability:case_graph", "gemma-3-12b-it"])).toEqual([
    { kind: "objective", id: "" },
    { kind: "stage", id: "s1" },
    { kind: "capability", id: "case_graph" },
    { kind: "model", id: "gemma-3-12b-it" },
  ])
})

it("writes what a file is about in the one form the rest of the lab reads", () => {
  expect(attachment("objective")).toBe("objective")
  expect(attachment("stage", "s1")).toBe("stage:s1")
  // Round trip: whatever is written can be read back as the same thing.
  const written = [attachment("measures"), attachment("model", "small"), attachment("data", "members")]
  expect(attached(written).map(a => attachment(a.kind, a.id))).toEqual(written)
})

const lab = { models: [], kinds: { splits: {}, resources: [], places: [] }, assistant: undefined } as unknown as Lab
const viewOf = (resources: Resource[]) => ({ experiment: { id: "EXP-009", name: "Nine", updated: "1", models: [], capabilities: [], stages: [], resources }, collections: [] }) as unknown as View

it("never confirms answers of an assistant in the owner's name", async () => {
  const sent: Record<string, unknown>[] = []
  vi.stubGlobal("fetch", async (_: string, init?: RequestInit) => { sent.push(JSON.parse(String(init?.body))); return { ok: true, json: async () => ({ added: [], failed: [], view: viewOf([]) }) } })
  const held: Held = { token: "t", files: [{ id: "f", path: "q.jsonl", title: "Q", kind: "questions", split: "development", report: { kind: "questions", count: 1, errors: [], notes: [], preview: "" } }] }
  const page = (from?: string) => render(<Context.Provider value={lab}><Review view={viewOf([])} held={held} setHeld={() => undefined} done={() => undefined} from={from} /></Context.Provider>)
  const { unmount } = page("An assistant, not checked")
  /* The state a screen reader reads, not a property of one element: the choice is the kit's radio
     group now, so it reports aria-checked rather than carrying a `checked` property. */
  expect(screen.getByRole("radio", { name: /Not yet/ }).getAttribute("aria-checked")).toBe("true")
  fireEvent.click(screen.getByRole("button", { name: /^Add/ })); await vi.waitFor(() => expect(sent).toHaveLength(1)); expect(sent[0].vouched).toBe(""); unmount()
  page()  // What the owner loads is confirmed by loading it.
  fireEvent.click(screen.getByRole("button", { name: /^Add/ })); await vi.waitFor(() => expect(sent).toHaveLength(2)); expect(sent[1].vouched).toBe("The owner")
})

it("offers only files with rows as records, and every kind of graph to be changed", async () => {
  vi.stubGlobal("ResizeObserver", class { observe() { } unobserve() { } disconnect() { } })
  vi.stubGlobal("fetch", async () => ({ ok: true, json: async () => ({}) }))
  const kinds = { q: "questions", rows: "table", one: "graph", many: "graphs" }
  const files = Object.entries(kinds).map(([id, kind]) => ({ ...file(id), kind, path: `data/${id}.json` }) as Resource)
  render(<Context.Provider value={lab}><DataTab view={{ ...viewOf(files), collections: [{ name: "Mine", files: 0 }] }} done={() => undefined} open={() => undefined} /></Context.Provider>)
  expect(screen.getAllByRole("button", { name: "Edit" })).toHaveLength(4)
  fireEvent.click(screen.getByRole("button", { name: "More for q" }))
  fireEvent.keyDown(await screen.findByRole("combobox", { name: "Records behind the questions" }), { key: "Enter" })
  expect((await screen.findAllByRole("option")).map(o => o.textContent)).toEqual(["None. Each question says everything it needs", "rows"])
})
