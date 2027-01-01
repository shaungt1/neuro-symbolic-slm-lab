/* Everything in a model as a list you can open step by step: layer, part, head or channel. Works with the arrow keys. */
import { useRef, useState, type KeyboardEvent } from "react"
import { ChevronRight, LoaderCircle } from "lucide-react"
import { ranked, times, type Unit } from "./Units"
import type { LayerReport, Units } from "./types"
import type { Item } from "./design"

type Row = { id: string; level: number; name: string; note?: string; tone?: string; open?: boolean; dim?: boolean; act?: () => void; more?: () => void; selected?: boolean }
const LIST = 12

export function Tree({ items, layer, units, need, paint, picked, inner, focus, choose, open, unit, heads }: {
  items: Item[]; layer: (i?: Item) => LayerReport["layers"][0] | undefined; units: (i: Item) => Units | "wait" | undefined; need?: (i: Item) => void; paint: (i: Item) => [string, string]
  picked: Set<string>; inner?: string; focus?: Unit; choose: (uid: string) => void; open: (uid: string, part: string) => void; unit: (uid: string, u: Unit) => void; heads: number
}) {
  const [shown, setShown] = useState<Set<string>>(new Set()), [at, setAt] = useState(""), box = useRef<HTMLDivElement>(null)
  const flip = (id: string, load?: () => void) => { if (!shown.has(id)) load?.(); setShown(old => { const s = new Set(old); if (!s.delete(id)) s.add(id); return s }) }
  const rows: Row[] = []
  for (const i of items) {
    const [tone, note] = paint(i), id = i.uid, l = layer(i)
    rows.push({ id, level: 1, name: "Layer " + i.index + (i.from ? " of " + i.from : ""), note: i.gone ? "removed" : note, tone, dim: i.gone, open: shown.has(id), selected: picked.has(id) || inner === id, act: () => choose(id), more: () => flip(id) })
    if (!shown.has(id)) continue
    const found = units(i), load = () => need?.(i)
    for (const part of ["attention", "mlp"] as const) {
      const pid = id + "/" + part, mlp = part === "mlp", known = found && found !== "wait" ? found : undefined, some = mlp ? known?.channels : known?.heads
      const width = l?.tensors.find(t => /mlp\.down_proj\.weight$|ffn_down\.weight$/.test(t.name))?.shape[1]
      rows.push({ id: pid, level: 2, name: mlp ? "Feed-forward" : "Attention", note: mlp ? width ? width.toLocaleString() + " channels" : "" : heads ? heads + " heads" : "", open: need ? shown.has(pid) : undefined, dim: i.off.includes("layer") || i.off.includes(part), act: () => open(id, mlp ? "down" : "o"), more: need ? () => flip(pid, load) : undefined })
      if (!need || !shown.has(pid)) continue
      if (!some) { rows.push({ id: pid + "/wait", level: 3, name: found === "wait" ? "Reading…" : "Cannot be listed for this layer", dim: true }); continue }
      const leaf = (n: number, group: string, level: number): Row => ({ id: `${pid}/${group}/${n}`, level, name: (mlp ? "Channel " : "Head ") + n.toLocaleString(), note: times(some.scores[n]), selected: inner === id && focus?.kind === (mlp ? "channel" : "head") && focus.at === n, act: () => unit(id, { kind: mlp ? "channel" : "head", at: n }) })
      if (!mlp) { some.scores.forEach((_, n) => rows.push(leaf(n, "all", 3))); continue }
      const order = ranked(some.scores)
      for (const [group, name, list] of [["top", `Strongest ${LIST}`, order.slice(0, LIST)], ["low", `Weakest ${LIST}`, order.slice(-LIST).reverse()]] as const) {
        const gid = pid + "/" + group
        rows.push({ id: gid, level: 3, name, open: shown.has(gid), act: () => flip(gid), more: () => flip(gid) })
        if (shown.has(gid)) list.forEach(n => rows.push(leaf(n, group, 4)))
      }
    }
  }
  const here = rows.some(r => r.id === at) ? at : rows[0]?.id, go = (id?: string) => { if (!id) return; setAt(id); box.current?.querySelector<HTMLElement>(`[data-row="${CSS.escape(id)}"]`)?.focus() }
  const press = (e: KeyboardEvent, r: Row) => {
    const n = rows.indexOf(r), keys: Record<string, () => void> = {
      ArrowDown: () => go(rows[n + 1]?.id), ArrowUp: () => go(rows[n - 1]?.id), Home: () => go(rows[0].id), End: () => go(rows.at(-1)!.id), Enter: () => r.act?.(), " ": () => r.act?.(),
      ArrowRight: () => r.open === false ? r.more?.() : r.open ? go(rows[n + 1]?.id) : undefined,
      ArrowLeft: () => r.open ? r.more?.() : go([...rows.slice(0, n)].reverse().find(x => x.level < r.level)?.id),
    }
    if (keys[e.key]) { e.preventDefault(); e.stopPropagation(); keys[e.key]() }
  }
  return <div className="modelTree" role="tree" aria-label="Everything in this model" ref={box}>{rows.map(r => <div key={r.id} data-row={r.id} role="treeitem" aria-level={r.level} aria-expanded={r.open} aria-selected={!!r.selected} tabIndex={r.id === here ? 0 : -1} className={(r.selected ? "on " : "") + (r.dim ? "dim" : "")} style={{ paddingLeft: 4 + (r.level - 1) * 13 }} onKeyDown={e => press(e, r)} onClick={() => { setAt(r.id); r.act?.() }}>
    <span role="presentation" tabIndex={-1} className={"twist" + (r.open ? " open" : "")} aria-hidden onClick={e => { e.stopPropagation(); setAt(r.id); r.more?.() }}>{r.open !== undefined && <ChevronRight />}</span>{r.tone && <i className={"swatch " + r.tone} />}<span>{r.name}</span><small>{r.name === "Reading…" ? <LoaderCircle className="spin" /> : r.note}</small></div>)}</div>
}
