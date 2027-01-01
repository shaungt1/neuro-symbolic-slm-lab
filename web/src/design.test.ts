import { expect, it } from "vitest"
import { plan, start } from "./Services"
import type { Model, Scan } from "./types"
import { BOX, begin, changed, duplicate, insert, inside, kept, move, named, nearest, original, preview, read, redo, remove, restore, spot, step, structural, switches, text, toggle, undo, terminal } from "./design"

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

it("turns choices into jobs that each start from the one before", () => {
  const model = { id: "small", ready: true, adapters: [], can: ["remove_layers"] } as unknown as Model, items = remove(original(4), ids("o1"))
  const scan = { "layer:0": { agreement: .9 }, "layer:2": { agreement: .2 }, "layer:3": { agreement: .6 } } as unknown as Scan
  const jobs = plan(model, { ...start, prune: true, mask: false, train: true, data: "d", shrink: true, protect: 1, test: true, set: "s" }, text(items), [], true, [], scan, items, [model])
  expect(jobs.map(j => j.pipeline)).toEqual(["arrange", "prune", "qlora", "merge", "gguf", "benchmark"])
  expect(jobs[0].values).toMatchObject({ model: "small", design: "0,2-3" })
  expect(jobs[1].values.model).toBe(jobs[0].values.out)
  expect(jobs[3].values).toMatchObject({ model: jobs[1].values.out, adapter: jobs[2].values.out })
  expect(jobs[4].values).toMatchObject({ model: jobs[3].values.out, keep: "1" })  // Layer 2 is now the second one.
  expect(jobs[5].values).toMatchObject({ model: jobs[4].values.out, precision: "gguf" })
  expect(new Set(jobs.map(j => j.values.out)).size).toBe(6)
})

it("only switches off when the model cannot be rebuilt", () => {
  const model = { id: "shared", ready: true, adapters: [], can: [] } as unknown as Model
  expect(plan(model, start, "", ["layer:3"], true, [], {}, original(4), [model])).toMatchObject([{ pipeline: "silence", values: { off: "layer:3" } }])
})

it("writes a command that can be pasted into a terminal", () => {
  expect(terminal(["-m", "lab.operations", "prune", "--model=e2b", "--reason=it's $mall"])).toBe("./start.sh pipeline prune --model=e2b '--reason=it'\\''s $mall'")
  expect(terminal(["-m", "lab.benchmark", "--set=a"])).toBe("./start.sh benchmark --set=a")
})
