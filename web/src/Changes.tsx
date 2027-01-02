/* What a pipeline changed: this model beside the one it was made from, layer by layer. */
import { useEffect, useRef, useState } from "react"
import { ArrowRight, GitCompareArrows, Layers3, Play, Square, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Switch } from "@/components/ui/switch"
import { Pick } from "./Pick"
import { useLab } from "./session"
import { Label, Problem, Tip } from "./parts"
import { enc, get, million, modelsOf, plural, say, size, when, type Difference, type DiffRow, type Model, type Moved } from "./types"

const made: Record<string, string> = { prune: "removing weak channels", "drop-layers": "removing layers", arrange: "building a design", silence: "switching parts off", merge: "merging an adapter", quantize: "compressing it for PyTorch", gguf: "compressing it for llama.cpp", format: "compressing it", full: "training every weight", lora: "LoRA training", qlora: "QLoRA training", dora: "DoRA training", dpo: "preference training", distill: "learning from a larger model", average: "averaging models" }
export const share = (n: number) => n === 0 ? "0%" : n < .0001 ? "under 0.01%" : (n * 100).toFixed(n < .01 ? 2 : 1) + "%"
/* One line in everyday words about what happened to a layer. */
export function happened(r: DiffRow, m: Moved | undefined, adapter: boolean): string[] {
  const out: string[] = [], cut = (r.before.channels ?? 0) - (r.after.channels ?? 0)
  if (r.donor) out.push(`Taken from ${r.donor}, layer ${r.before.index}`)
  else if (r.before.index !== r.after.index) out.push(`Now in place ${r.after.index}`)
  if (r.off.length) out.push((r.off.includes("layer") ? "The whole layer" : r.off.map(x => x === "mlp" ? "Feed-forward" : "Attention").join(" and ")) + " switched off")
  if (r.silenced) out.push(`${r.silenced.toLocaleString()} channels silenced, as a rehearsal`)
  else if (r.before.channels && r.after.channels && cut > 0) out.push(`${cut.toLocaleString()} of ${r.before.channels.toLocaleString()} channels removed`)
  if (r.before.bits && r.after.bits && Math.abs(r.before.bits - r.after.bits) > .4) out.push(`${r.before.bits} → ${r.after.bits} bits for each number`)
  if (adapter && !r.touched) out.push("The adapter leaves it alone")
  else if (m?.whole != null && !r.off.length && !r.silenced) out.push(m.whole === 0 ? cut > 0 ? "The rest is the same" : "Exactly the same numbers" : `Its numbers moved by ${share(m.whole)}`)
  return out
}

export function Changes({ model, moved, setMoved, adapter, setAdapter, close, open }: { model: Model; moved: Record<number, Moved>; setMoved: (f: (old: Record<number, Moved>) => Record<number, Moved>) => void; adapter: string; setAdapter: (a: string) => void; close: () => void; open: (index: number) => void }) {
  const { models, view, visualize } = useLab(), [data, setData] = useState<Difference>(), [error, setError] = useState(""), [running, setRunning] = useState(false), [only, setOnly] = useState(false)
  const stop = useRef(false), adapters = model.adapters.filter(a => !view || view.adapters.includes(a)), name = (id: string) => models.find(m => m.id === id)?.name ?? id, query = adapter ? "?adapter=" + enc(adapter) : "", children = modelsOf(view, models).filter(m => m.parent === model.id && m.readable)
  const possible = !!adapter || (!!model.parent && !model.original)
  useEffect(() => {
    if (!possible) return
    let old = false; setData(undefined); setError("")
    get<Difference>(`models/${model.id}/difference${query}`).then(d => { if (!old) { setData(d); if (!d.measurable) read(d) } }).catch(e => { if (!old) setError(say(e)) })
    return () => { old = true; stop.current = true }
  }, [model.id, adapter])
  /* One layer after another, so the list fills while you watch and Stop works at once. */
  async function read(d: Difference) {
    const mine = { now: true }; stop.current = false; setRunning(true); setError("")
    try {
      for (const r of d.rows) {
        if (stop.current) break
        if (moved[r.after.index]) continue
        const m = r.touched ? await get<Moved>(`models/${model.id}/difference/${r.after.index}${query}`) : { layer: r.after.index, whole: 0, attention: 0, mlp: 0, tensors: [] }
        if (stop.current) break
        setMoved(old => ({ ...old, [r.after.index]: m }))
      }
    } catch (e) { setError(say(e)) } finally { if (mine.now) setRunning(false) }
  }
  const known = Object.values(moved), most = Math.max(1e-9, ...known.flatMap(m => [m.attention ?? 0, m.mlp ?? 0])), done = data?.rows.filter(r => moved[r.after.index]).length ?? 0
  const bar = (n: number | null | undefined, what: string) => n == null ? <span className="muted">{data?.measurable ? "–" : "…"}</span> : <span className="moveBar" title={`${what} moved by ${share(n)}`}><i><b style={{ width: Math.max(n ? 2 : 0, 100 * n / most) + "%" }} /></i><code>{share(n)}</code></span>
  const rows = data ? [...data.rows.map(r => ({ at: r.donor ? r.after.index : r.before.index, row: r })), ...data.removed.map(s => ({ at: s.index, gone: s, row: undefined }))].sort((a, b) => a.at - b.at) : []
  const same = (r?: DiffRow) => !!r && happened(r, moved[r.after.index], !!adapter).every(x => /^Exactly|^The adapter leaves/.test(x))
  const fact = (title: string, a: number, b: number, show: (n: number) => string) => <div key={title}><dt>{title}</dt><dd>{show(a)} {a !== b ? <><ArrowRight className="stInline" /> <strong>{show(b)}</strong> <small>({b > a ? "+" : "−"}{Math.abs(100 * (b - a) / (a || 1)).toFixed(1)}%)</small></> : <small>the same</small>}</dd></div>
  return <div className="changes" role="region" aria-label="What changed"><div className="row spread"><h2><GitCompareArrows />What changed</h2><Button size="sm" variant="ghost" onClick={close}><X />Back to the drawing</Button></div>
    {adapters.length > 0 && <Label text="Compare"><Pick value={adapter} onChange={e => setAdapter(e.target.value)}><option value="">{model.original ? "Choose an adapter…" : `${model.name} with the model it was made from`}</option>{adapters.map(a => <option key={a} value={a}>{model.name} without and with the adapter {a}</option>)}</Pick></Label>}
    {!possible ? <div className="stEmpty"><strong>{model.name} is an original</strong><p>Nothing was changed in it. Open a model that was made from it, and you see here which layers were removed, how far their numbers moved, and what it saved.</p>{children.length ? <div className="row wrap">{children.map(m => <Button key={m.id} size="sm" variant="secondary" onClick={() => visualize(m.id)}><Layers3 />{m.name}</Button>)}</div> : <p>No model was made from it here yet. Plan one on the Build tab.</p>}</div> :
      !data ? !error && <p>Comparing the two models…</p> : <>
        <p>{adapter ? <><b>{adapter}</b> is an adapter: a small add-on{data.method && made[data.method] ? `, made by ${made[data.method]}` : ""}{data.detail && ` (${data.detail})`}. This shows what it does to {name(data.base)} while it is attached.</> : <><b>{model.name}</b> was made from <b>{name(data.base)}</b>{data.method && ` by ${made[data.method] ?? data.method}`}{data.created && `, ${when(data.created)}`}.</>}{data.reason && ` Reason: ${data.reason}`}</p>
        <dl className="stFacts">{fact("Layers", data.before.layers, data.after.layers, String)}{fact("Numbers in the model", data.before.parameters, data.after.parameters, million)}{fact("Size on disk", data.before.bytes, data.after.bytes, size)}</dl>
        {data.measurable ? <p className="notice">{data.measurable}. The structure and the size of every layer are compared below. How far the numbers moved cannot be read from this file, so test both models on the same questions to see what compressing did to the answers.</p> :
          <div className="row wrap" role="status">{running ? <><Button size="sm" variant="outline" onClick={() => { stop.current = true; setRunning(false) }}><Square />Stop</Button><span className="small">Reading both models from disk: {done} of {data.rows.length} layers</span></> : done < data.rows.length ? <Button size="sm" onClick={() => read(data)}><Play />{done ? "Continue" : "Measure how far the numbers moved"}</Button> : <span className="small">All {data.rows.length} layers were compared.</span>}</div>}
        <label className="row toggle"><Switch checked={only} onCheckedChange={v => setOnly(v)} /><span>Show only the layers that changed</span></label>
        <div className="table stTable"><table><thead><tr><th scope="col">Layer</th><th scope="col">What happened</th><th scope="col">Attention<Tip title="How far it moved">The size of the change, compared with the size of the numbers before. 0% means exactly the same. A large change is not good or bad by itself: only a test on your questions shows that.</Tip></th><th scope="col">Feed-forward</th><th scope="col">Size</th></tr></thead><tbody>
          {rows.filter(x => !only || !same(x.row)).map(({ at, row: r, ...x }) => r ? <tr key={"r" + r.after.index}><th scope="row"><button className="link" onClick={() => open(r.after.index)}>Layer {at}</button></th><td>{happened(r, moved[r.after.index], !!adapter).join(". ") || (data.measurable ? "The same structure" : "Not compared yet")}</td><td>{bar(moved[r.after.index]?.attention, "Attention")}</td><td>{bar(moved[r.after.index]?.mlp, "Feed-forward")}</td><td>{r.before.bytes === r.after.bytes ? size(r.after.bytes) : `${size(r.before.bytes)} → ${size(r.after.bytes)}`}</td></tr> :
            <tr key={"g" + at} className="goneRow"><th scope="row">Layer {at}</th><td>Removed</td><td /><td /><td>{size("gone" in x ? x.gone!.bytes : 0)} → 0</td></tr>)}</tbody></table></div></>}
    <Problem text={error} /></div>
}
