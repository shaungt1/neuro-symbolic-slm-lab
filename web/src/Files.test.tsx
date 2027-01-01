// @vitest-environment jsdom
import { expect, it } from "vitest"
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
