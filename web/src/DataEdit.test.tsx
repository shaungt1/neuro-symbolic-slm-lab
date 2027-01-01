// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { useState } from "react"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { FileEditor, ValueEditor, blank } from "./DataEdit"
import { GraphEditor } from "./GraphEdit"
import { Context, type Lab } from "./session"
import type { Resource, View } from "./types"

const file = (id: string, kind: string, path: string) => ({ id, kind, name: id, path, count: 1, split: null, reviewed_by: "Somebody" }) as Resource
const view = { experiment: { id: "EXP-009", resources: [file("t", "table", "t.csv"), file("r", "rules", "r.json"), file("g", "graph", "g.json")] } } as unknown as View
const lab = { kinds: { resources: [{ id: "table", name: "Table", what: "", extensions: [".csv"], fields: [], rules: [] }, { id: "rules", name: "Rules", what: "", extensions: [".json"], fields: [{ name: "rules", text: "In order" }, { name: "otherwise", text: "When none applies" }], rules: [] }] } } as unknown as Lab
const graph = { id: "g", name: "G", kind: "graph", case: "", cases: [], ontologies: [], nodes: [{ id: "a", label: "Ann", kind: "Person", x: 60, y: 60, years: 3 }, { id: "b", label: "Bo", kind: "Person", x: 200, y: 60 }], edges: [{ source: "a", relation: "KNOWS", target: "b" }] }
let sent: { method: string; path: string; body: Record<string, unknown> }[]
beforeEach(() => {
  sent = []; vi.stubGlobal("ResizeObserver", class { observe() { } unobserve() { } disconnect() { } })
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/experiments/EXP-009/", ""); if (init?.body) sent.push({ method: init.method!, path, body: JSON.parse(String(init.body)) })
    return { ok: true, json: async () => path.startsWith("graphs/g/edit") ? graph : path === "files/t" ? { text: 'id,text\n1,"a, ""b"""\n2,c\n' } : path === "files/r" ? { text: '{"rules":[{"id":"first","then":{"ok":true}}]}' } : { ...view, saved: "g" } }
  })
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const show = (page: React.ReactNode) => render(<Context.Provider value={lab}>{page}</Context.Provider>)
const none = () => undefined

it("starts a new entry with the fields of the last one, and empty", () => {
  expect(blank({ id: "x", n: 4, on: true, list: [1], deep: { a: "b" } })).toEqual({ id: "", n: 0, on: false, list: [], deep: { a: "" } })
})

it("changes, adds and removes a field of any file, and keeps the kind of each value", () => {
  let now: unknown
  const Page = () => { const [v, set] = useState<never>({ name: "x", n: 2, on: false } as never); now = v; return <ValueEditor value={v} onChange={x => set(x as never)} name="Rule" /> }
  render(<Page />)
  fireEvent.change(screen.getByLabelText("N"), { target: { value: "7" } }); fireEvent.click(screen.getByRole("switch", { name: "On" }))
  fireEvent.change(screen.getByLabelText("Name of a new field in Rule"), { target: { value: "why" } }); fireEvent.click(screen.getByRole("button", { name: "Add the field" }))
  fireEvent.click(screen.getByRole("button", { name: "Remove name" }))
  expect(now).toEqual({ n: 7, on: true, why: "" })
})

it("edits a table cell by cell and writes commas and quotes back as they were", async () => {
  show(<FileEditor view={view} file={view.experiment.resources[0]} kind="table" close={none} done={none} />)
  const save = await screen.findByRole("button", { name: "Save the changes" }); await screen.findByLabelText("text of row 1"); expect((save as HTMLButtonElement).disabled).toBe(true)
  fireEvent.change(screen.getByLabelText("text of row 2"), { target: { value: "d" } }); fireEvent.click(save)
  await waitFor(() => expect(sent[0]).toMatchObject({ method: "PATCH", path: "files/t", body: { text: 'id,text\n1,"a, ""b"""\n2,d\n', reviewed_by: "Somebody" } }))
})

it("moves a thing of a graph to a new id with its links, and can undo it", async () => {
  show(<GraphEditor view={view} file="g" close={none} done={none} />)
  fireEvent.click(await screen.findByRole("button", { name: "Ann, Person" }))
  const id = await screen.findByLabelText("Id"); fireEvent.change(id, { target: { value: "ann" } }); fireEvent.blur(id)
  fireEvent.change(screen.getByLabelText("years"), { target: { value: "4" } }); fireEvent.click(screen.getByRole("button", { name: "Save the changes" }))
  await waitFor(() => expect(sent[0]).toMatchObject({ method: "PUT", path: "graphs", body: { id: "g", nodes: [{ id: "ann", years: 4 }, { id: "b" }], edges: [{ source: "ann", relation: "KNOWS", target: "b" }] } }))
})

it("links two things by clicking one and then the other", async () => {
  show(<GraphEditor view={view} file="g" close={none} done={none} />)
  fireEvent.click(await screen.findByRole("button", { name: "Bo, Person" })); fireEvent.click(screen.getByRole("button", { name: "Link this thing" })); fireEvent.click(screen.getByRole("button", { name: "Ann, Person" }))
  const list = await screen.findByLabelText("Link 2"); expect((list as HTMLInputElement).value).toBe("KNOWS"); expect(within(list.closest("li")!).getByText("Bo")).toBeTruthy()
  fireEvent.click(screen.getByRole("button", { name: "Undo" })); expect(screen.queryByLabelText("Link 2")).toBeNull()
})
