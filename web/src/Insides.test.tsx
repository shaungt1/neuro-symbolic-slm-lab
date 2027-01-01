import { expect, it } from "vitest"
import { ranked, weakest } from "./Units"
import { happened, share } from "./Changes"
import type { DiffRow, Side } from "./types"

const side = (x: Partial<Side> = {}): Side => ({ index: 3, bytes: 10, parameters: 10, bits: 16, channels: 6144, type: null, ...x })
const row = (after: Partial<Side> = {}, x: Partial<DiffRow> = {}): DiffRow => ({ before: side(), after: side(after), donor: null, off: [], silenced: 0, touched: true, ...x })
const moved = (whole: number) => ({ layer: 3, whole, attention: whole, mlp: whole, tensors: [] })

it("marks the weakest channels, and says how much they hold", () => {
  expect(ranked([1, 3, 2])).toEqual([1, 2, 0])
  const cut = weakest([1, 3, 2, 4], .5)
  expect([...cut.out].sort()).toEqual([0, 2])
  expect(cut.holds).toBeCloseTo(.3)
  expect(weakest([1, 2], 0).out.size).toBe(0)
})
it("says in words what happened to a layer", () => {
  expect(happened(row(), moved(0), false)).toEqual(["Exactly the same numbers"])
  expect(happened(row({ channels: 5888 }), moved(0), false)).toEqual(["256 of 6,144 channels removed", "The rest is the same"])
  expect(happened(row({ index: 1 }), undefined, false)).toEqual(["Now in place 1"])
  expect(happened(row({}, { off: ["attention"] }), moved(.5), false)).toEqual(["Attention switched off"])
  expect(happened(row({ bits: 4.5 }), undefined, false)[0]).toContain("16 → 4.5 bits")
  expect(happened(row({}, { touched: false }), moved(0), true)).toEqual(["The adapter leaves it alone"])
  expect(happened(row(), moved(.0042), false)[0]).toBe("Its numbers moved by 0.42%")
})
it("never shows a small change as none", () => { expect(share(0)).toBe("0%"); expect(share(.00001)).toBe("under 0.01%"); expect(share(.25)).toBe("25.0%") })
