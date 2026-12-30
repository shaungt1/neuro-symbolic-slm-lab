import { expect, it } from "vitest"
import { BOX, begin, changed, duplicate, insert, inside, kept, move, named, nearest, original, preview, read, redo, remove, restore, spot, step, structural, switches, text, toggle, undo } from "./design"

const ids = (...x: string[]) => new Set(x)

it("writes the same text the lab reads", () => {
  let d = original(8)
  expect(text(d)).toBe("0-7")
  expect(changed(d, 8)).toBe(false)
  d = remove(d, ids("o3", "o4"))
  expect(text(d)).toBe("0-2,5-7")
  expect(kept(d)).toHaveLength(6)
  expect(text(restore(d, ids("o3")))).toBe("0-3,5-7")
  d = insert(d, "other", [5], 1)
  expect(text(d)).toBe("0,other@5,1-2,5-7")
  expect(text(duplicate(original(4), ids("o1", "o2")))).toBe("0-2,1-3")
})

it("numbers switched-off parts in the new order", () => {
  let d = toggle(remove(original(6), ids("o1")), ids("o4"), "mlp")
  expect(switches(d)).toEqual(["mlp:3"])
  expect(preview(d)).toEqual(["layer:1", "mlp:4"])
  d = toggle(d, ids("o4"), "layer")
  expect(switches(d)).toEqual(["layer:3"])
  expect(switches(toggle(d, ids("o4"), "layer"))).toEqual(["mlp:3"])
  expect(structural(toggle(original(6), ids("o2"), "attention"), 6)).toBe(false)
})

it("moves a group and cannot preview a new order", () => {
  const d = move(original(6), ids("o4", "o5"), 1)
  expect(text(d)).toBe("0,4-5,1-3")
  expect(preview(d)).toBeNull()
  expect(text(move(original(6), ids("o1"), 4))).toBe("0,2-3,1,4-5")
  expect(text(move(original(6), ids("o1"), 1))).toBe("0-5")
})

it("opens a saved design again, with ghosts where layers were", () => {
  const d = read("0-1,4,3,other@2,5", ["mlp:2"], 6)
  expect(text(d)).toBe("0-1,4,3,other@2,5")
  expect(d.filter(i => i.gone).map(i => i.index)).toEqual([2])
  expect(switches(d)).toEqual(["mlp:2"])
  expect(() => read("0-9", [], 6)).toThrow("0 to 5")
  expect(() => read("a;b", [], 6)).toThrow("Cannot read")
})

it("takes every step back and forward", () => {
  let h = begin(original(3))
  h = step(h, remove(h.now, ids("o1")))
  h = step(h, h.now)
  expect(h.past).toHaveLength(1)
  expect(text(undo(h).now)).toBe("0-2")
  expect(text(redo(undo(h)).now)).toBe("0,2")
})

it("finds the place under the pointer in rows that run back and forth", () => {
  for (const at of [0, 3, 5, 6, 11]) {
    const { x, y, back } = spot(at, 6)
    const w = BOX.width + BOX.x
    expect(nearest(back ? x + w * .4 : x - w * .4, y, 6, 12)).toBe(at)
    expect(nearest(back ? x - w * .4 : x + w * .4, y, 6, 12)).toBe(at + 1)
  }
})

it("sorts the tensors of a layer into their places", () => {
  const t = (name: string) => ({ name, shape: [2, 2], dtype: "BF16", bytes: 8, parameters: 4, part: "" })
  const llama = inside(["input_layernorm.weight", "self_attn.q_proj.weight", "self_attn.o_proj.weight", "post_attention_layernorm.weight", "mlp.gate_proj.weight", "mlp.down_proj.weight"].map(t))
  expect(llama.map(n => n.id)).toEqual(["norm1", "q", "o", "norm3", "gate", "down"])
  const gemma = inside(["post_attention_layernorm.weight", "pre_feedforward_layernorm.weight", "per_layer_projection.weight"].map(t))
  expect(gemma.map(n => n.id)).toEqual(["norm2", "norm3", "extra"])
  expect(inside(["blk.3.attn_k.weight", "blk.3.ffn_norm.weight", "blk.3.ffn_gate.weight"].map(t)).map(n => n.id)).toEqual(["k", "norm3", "gate"])
})

it("never offers a name that is taken", () => {
  const m = { id: "e2b-cut", adapters: ["e2b-lora"] } as never
  expect(named("e2b", "cut", [m])).toBe("e2b-cut-2")
  expect(named("e2b", "lora", [m], ["e2b-lora-2"])).toBe("e2b-lora-3")
})
