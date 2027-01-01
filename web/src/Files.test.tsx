// @vitest-environment jsdom
import { expect, it, vi } from "vitest"
import { LOOSE, grouped } from "./Files"
import type { Resource } from "./types"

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

/* Sharing used to be a one-way door: a capability could be handed to the whole lab and nothing
   on any page showed what had been handed over or took one back. */
it("shows what was handed to every experiment, and offers to take it back", async () => {
  const { cleanup, fireEvent, render, screen, waitFor, within } = await import("@testing-library/react")
  const { Shared } = await import("./Designer")
  const design = {
    id: "mentor-rules", name: "Mentor policy rules", shape: "engine", family: "logic", place: "loop",
    stage: "verification", source: "", simple: "Decides from a policy table.", what: "", how: "", why: "",
    example: "", limits: "", cost: "", proof: "", properties: [], slots: [], measures: [], shared: true,
  }
  const asked: string[] = []
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    asked.push(`${init?.method ?? "GET"} ${url}`)
    return { ok: true, json: async () => ({ designs: asked.some(a => a.startsWith("DELETE")) ? [] : [design], problems: [] }) }
  })
  try {
    render(<Shared reload={() => undefined} />)
    expect(await screen.findByText("Mentor policy rules")).toBeTruthy()
    fireEvent.click(screen.getByRole("button", { name: "Take it back" }))
    // A question follows. Its own button is the one that does it, and while it is open the rest
    // of the page is inert, so the question is where to look.
    const question = await screen.findByRole("dialog")
    expect(question.textContent).toContain("keeps working")
    fireEvent.click(within(question).getByRole("button", { name: "Take it back" }))
    await waitFor(() => expect(asked.some(a => a === "DELETE /api/shared/mentor-rules")).toBe(true))
  } finally { cleanup(); vi.unstubAllGlobals() }
})
