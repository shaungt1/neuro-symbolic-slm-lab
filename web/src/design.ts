/* A changed model on paper: which layers it has, in which order, and which parts are switched off.
   Nothing here talks to the lab, so every rule can be tested by itself. */
import type { LayerReport, Model } from "./types"

export type Part = "layer" | "attention" | "mlp"
/* `from` is another model the layer comes from. A removed layer stays in the list, so it can come back. */
export type Item = { uid: string; from: string | null; index: number; gone: boolean; off: Part[] }
export type History = { past: Item[][]; now: Item[]; future: Item[][] }

let made = 0
const fresh = () => "n" + ++made
export const original = (count: number): Item[] => Array.from({ length: count }, (_, i) => ({ uid: "o" + i, from: null, index: i, gone: false, off: [] }))
export const kept = (items: Item[]) => items.filter(i => !i.gone)

/* The same short text the lab uses: 0-11,13,12,other@5 */
export function text(items: Item[]) {
  const out: string[] = [], rows = kept(items)
  for (let i = 0; i < rows.length;) {
    let j = i
    while (j + 1 < rows.length && rows[j + 1].from === rows[i].from && rows[j + 1].index === rows[j].index + 1) j++
    const who = rows[i].from ? rows[i].from + "@" : ""
    out.push(who + rows[i].index + (j > i ? "-" + rows[j].index : ""))
    i = j + 1
  }
  return out.join(",")
}

export function read(design: string, off: string[], count: number): Item[] {
  const rows: Item[] = [], used = new Set<number>()
  for (const bit of design.split(",").map(x => x.trim()).filter(Boolean)) {
    const m = /^(?:([\w.-]+)@)?(\d+)(?:-(\d+))?$/.exec(bit)
    if (!m) throw Error("Cannot read this design: " + bit)
    for (let i = +m[2]; i <= +(m[3] ?? m[2]); i++) {
      const own = !m[1] && !used.has(i)
      if (!m[1] && i >= count) throw Error(`This model has layers 0 to ${count - 1}`)
      if (own) used.add(i)
      rows.push({ uid: own ? "o" + i : fresh(), from: m[1] ?? null, index: i, gone: false, off: [] })
    }
  }
  for (const x of off) { const [part, at] = x.split(":"); rows[+at]?.off.push(part as Part) }
  /* What was left out goes back to its old place as a ghost. */
  for (let i = 0; i < count; i++) if (!used.has(i)) {
    const before = rows.findIndex(r => !r.from && r.uid[0] === "o" && r.index > i)
    rows.splice(before < 0 ? rows.length : before, 0, { uid: "o" + i, from: null, index: i, gone: true, off: [] })
  }
  return rows
}

/* Switched-off parts, numbered in the new order. A whole layer includes its parts. */
export const switches = (items: Item[]) => kept(items).flatMap((x, at) => x.off.includes("layer") ? ["layer:" + at] : x.off.map(p => `${p}:${at}`))
export const moved = (items: Item[]) => { const own = kept(items).filter(i => !i.from).map(i => i.index); return own.some((x, i) => i > 0 && own[i - 1] >= x) }
export const structural = (items: Item[], count: number) => { const k = kept(items); return k.length !== count || k.some((x, i) => x.from || x.index !== i) }
export const changed = (items: Item[], count: number) => structural(items, count) || items.some(i => i.off.length)

/* Chat and tests can preview a design without making it, as long as layers are only left out or switched off. */
export function preview(items: Item[]): string[] | null {
  if (moved(items) || items.some(i => i.from && !i.gone)) return null
  return items.flatMap(x => x.from ? [] : x.gone || x.off.includes("layer") ? ["layer:" + x.index] : x.off.map(p => `${p}:${x.index}`)).sort((a, b) => +a.split(":")[1] - +b.split(":")[1])
}

const each = (items: Item[], ids: Set<string>, f: (i: Item) => Item) => items.map(i => ids.has(i.uid) ? f(i) : i)
export const remove = (items: Item[], ids: Set<string>) => each(items.filter(i => !(ids.has(i.uid) && i.uid[0] === "n")), ids, i => ({ ...i, gone: true, off: [] }))
export const restore = (items: Item[], ids: Set<string>) => each(items, ids, i => ({ ...i, gone: false, off: [] }))
export function toggle(items: Item[], ids: Set<string>, part: Part) {
  const all = items.filter(i => ids.has(i.uid) && !i.gone).every(i => i.off.includes(part))
  return each(items, ids, i => i.gone ? i : { ...i, off: all ? i.off.filter(p => p !== part) : [...new Set([...i.off, part])] })
}
/* `at` counts places in the full list, ghosts included. */
export function move(items: Item[], ids: Set<string>, at: number) {
  const taken = items.filter(i => ids.has(i.uid)), before = items.slice(0, at).filter(i => !ids.has(i.uid)).length, rest = items.filter(i => !ids.has(i.uid))
  return [...rest.slice(0, before), ...taken, ...rest.slice(before)]
}
export const insert = (items: Item[], from: string | null, indexes: number[], at: number) => [...items.slice(0, at), ...indexes.map(index => ({ uid: fresh(), from, index, gone: false, off: [] as Part[] })), ...items.slice(at)]
export function duplicate(items: Item[], ids: Set<string>) {
  const last = items.reduce((n, i, at) => ids.has(i.uid) ? at : n, -1), taken = items.filter(i => ids.has(i.uid) && !i.gone)
  return [...items.slice(0, last + 1), ...taken.map(i => ({ ...i, uid: fresh(), off: [...i.off] })), ...items.slice(last + 1)]
}

export const begin = (items: Item[]): History => ({ past: [], now: items, future: [] })
export function step(h: History, next: Item[]): History {
  return JSON.stringify(next) === JSON.stringify(h.now) ? h : { past: [...h.past.slice(-99), h.now], now: next, future: [] }
}
export const undo = (h: History): History => h.past.length ? { past: h.past.slice(0, -1), now: h.past.at(-1)!, future: [h.now, ...h.future] } : h
export const redo = (h: History): History => h.future.length ? { past: [...h.past, h.now], now: h.future[0], future: h.future.slice(1) } : h

/* --- Where things are drawn. Rows run back and forth, so every line to the next layer is short. */
export const BOX = { width: 128, height: 112, x: 40, y: 58 }
export function spot(at: number, columns: number) {
  const row = Math.floor(at / columns), n = at % columns
  return { x: (row % 2 ? columns - 1 - n : n) * (BOX.width + BOX.x), y: row * (BOX.height + BOX.y), back: row % 2 === 1, row }
}
/* The place in the list where something dropped here belongs. */
export function nearest(x: number, y: number, columns: number, count: number) {
  const row = Math.max(0, Math.round(y / (BOX.height + BOX.y))), col = x / (BOX.width + BOX.x)
  const n = row % 2 ? columns - 1 - col : col
  return Math.max(0, Math.min(count, row * columns + Math.max(0, Math.min(columns, Math.round(n + .5)))))
}

/* --- What is inside one layer, as a small graph. Works from tensor names, for PyTorch and GGUF files. */
type Tensor = LayerReport["layers"][0]["tensors"][0]
export type Inside = { id: string; name: string; lane: "attention" | "mlp" | "flow" | "extra"; column: number; row: number; tensors: Tensor[]; what: string }
const slots: [string, string, RegExp, Inside["lane"], number, number, string][] = [
  ["norm1", "Norm", /input_layernorm|attn_norm\b/, "attention", 1, 1, "Brings the numbers to a steady size before attention reads them."],
  ["q", "Query", /q_proj|q_norm|attn_q\b|attn_q_norm/, "attention", 2, 0, "What this word is looking for."],
  ["k", "Key", /k_proj|k_norm|attn_k\b|attn_k_norm/, "attention", 2, 1, "What each earlier word offers."],
  ["v", "Value", /v_proj|attn_v\b/, "attention", 2, 2, "What is taken from an earlier word that matches."],
  ["o", "Output", /o_proj|attn_output\b/, "attention", 4, 1, "Mixes what all attention heads found."],
  ["norm2", "Norm", /post_attention_layernorm|post_attention_norm|attn_post_norm/, "attention", 5, 1, "Steadies the result of attention."],
  ["norm3", "Norm", /pre_feedforward_layernorm|ffn_norm\b/, "mlp", 7, 1, "Brings the numbers to a steady size before the feed-forward part."],
  ["gate", "Gate", /gate_proj|ffn_gate(?!_inp)/, "mlp", 8, 0, "Decides how far each channel opens."],
  ["up", "Up", /up_proj|ffn_up/, "mlp", 8, 2, "Spreads the numbers over many more channels."],
  ["down", "Down", /down_proj|ffn_down/, "mlp", 10, 1, "Brings the channels back to the model's width."],
  ["norm4", "Norm", /post_feedforward_layernorm|post_ffw_norm|ffn_post_norm/, "mlp", 11, 1, "Steadies the result of the feed-forward part."],
  ["router", "Router", /(?:mlp|moe)\.gate\.|router|ffn_gate_inp/, "mlp", 8, 1, "Chooses which experts work on this word."],
]
export function inside(tensors: Tensor[]): Inside[] {
  const out = new Map<string, Inside>(), llama = !tensors.some(t => /pre_feedforward|ffn_norm|attn_norm/.test(t.name))
  for (const t of tensors) {
    /* In Llama-style models this norm stands before the feed-forward part, whatever its name says. */
    const early = llama && /post_attention_layernorm/.test(t.name)
    const s = early ? slots[6] : slots.find(([, , rule]) => rule.test(t.name)) ?? ["extra", "Extra input", /./, "extra", 12, 3, "Parts that only this family has, such as the per-layer input."] as (typeof slots)[0]
    const node = out.get(s[0]) ?? { id: s[0], name: s[1], lane: s[3], column: s[4], row: s[5], tensors: [], what: s[6] }
    node.tensors.push(t); out.set(s[0], node)
  }
  return [...out.values()]
}

/* --- Colours for the layers. Each view answers one question. */
export const shade = (n: number) => (n >= .98 ? "h0" : n >= .9 ? "h1" : n >= .7 ? "h2" : "h3")
export const bitsOf = (dtype: string) => { const m = /(?:^I?Q|^BF|^F|^I|^U)(\d+)/i.exec(dtype); return m ? +m[1] : 16 }
/* A short name that is still free. */
export function named(base: string, end: string, models: Model[], used: string[] = []) {
  const taken = new Set([...models.flatMap(m => [m.id, ...m.adapters]), ...used]), stem = (base.replace(/[^\w-]+/g, "-").slice(0, 40) + "-" + end)
  let name = stem, n = 2
  while (taken.has(name)) name = `${stem}-${n++}`
  return name
}
/* What the lab would run, as a command that can be pasted into a terminal. The lab answers ["-m", "lab.operations", ...]. */
export function terminal(args: string[]) {
  const tool = ({ "lab.benchmark": "benchmark", "lab.formats": "compress" } as Record<string, string>)[args[1]] ?? "pipeline"
  return ["./start.sh", tool, ...args.slice(2).map(a => /^[\w\-=.,:/+@]+$/.test(a) ? a : `'${a.replaceAll("'", "'\\''")}'`)].join(" ")
}
