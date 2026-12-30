import { useEffect, useState } from "react"
import { Boxes, ChartLine, Scissors } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useLab } from "./session"
import { Problem, Tip } from "./parts"
import { get, percent, plural, say, when, type Job, type Model } from "./types"

type Point = { x: number; loss: number }
type Curves = { train: Point[]; validation: Point[]; averaged: number }

/* How training is going, drawn from the job's own log while it runs. */
export function Curve({ job }: { job: Job }) {
  const [data, setData] = useState<Curves>(), [over, hover] = useState<number>()
  useEffect(() => { get<Curves>(`jobs/${job.id}/curve`).then(setData).catch(() => undefined) }, [job.id, job.status, job.progress])
  if (!data || data.train.length < 2) return null
  const { train, validation } = data, all = [...train, ...validation].map(p => p.loss), high = Math.max(...all) * 1.05, low = Math.max(0, Math.min(...all) - (high - Math.min(...all)) * .1)
  const W = 720, H = 200, left = 46, bottom = 24, first = train[0].x, last = Math.max(train[train.length - 1].x, validation[validation.length - 1]?.x ?? 0)
  const x = (v: number) => left + 8 + (v - first) / Math.max(1, last - first) * (W - left - 24), y = (v: number) => 10 + (high - v) / Math.max(1e-9, high - low) * (H - 10 - bottom)
  const line = (p: Point[]) => p.map((q, i) => `${i ? "L" : "M"}${x(q.x).toFixed(1)} ${y(q.loss).toFixed(1)}`).join("")
  const near = (p: Point[], at: number) => p.reduce((a, b) => Math.abs(b.x - at) < Math.abs(a.x - at) ? b : a), at = over == null ? undefined : near(train, over), check = at && validation.length ? near(validation, at.x) : undefined
  const best = validation.length > 1 ? validation.reduce((a, b) => b.loss < a.loss ? b : a) : undefined, worse = best && validation[validation.length - 1].loss > best.loss * 1.02
  return <div className="curve"><div className="row spread wrap"><h4><ChartLine />Training curve<Tip title="Training curve">The loss says how surprised the model is by the right answers. Lower is better. The training line should fall. When the validation line rises while the training line still falls, the model is memorizing: use fewer epochs, or turn on Keep the best epoch.</Tip></h4>
    {validation.length > 0 && <span className="legend"><i className="s1" />Training<i className="s2" />Validation, after each epoch</span>}</div>
    <svg viewBox={`0 0 ${W} ${H}`} role="img" aria-label={`Training loss from ${train[0].loss} to ${train[train.length - 1].loss}. The log has every number.`} onMouseLeave={() => hover(undefined)} onMouseMove={e => { const box = e.currentTarget.getBoundingClientRect(); hover(first + ((e.clientX - box.left) / box.width * W - left - 8) / (W - left - 24) * (last - first)) }}>
      {[0, .5, 1].map(v => { const n = low + (high - low) * v; return <g key={v}><line x1={left} x2={W} y1={y(n)} y2={y(n)} /><text x={left - 8} y={y(n) + 4} textAnchor="end">{n.toFixed(2)}</text></g> })}
      <text x={x(first)} y={H - 6}>{first}</text><text x={x(last)} y={H - 6} textAnchor="end">{last} examples</text>
      {at && <line className="cross" x1={x(at.x)} x2={x(at.x)} y1={10} y2={H - bottom} />}<path className="s1" d={line(train)} /><path className="s2" d={line(validation)} />{validation.map(p => <circle key={p.x} className="s2" cx={x(p.x)} cy={y(p.loss)} r={4} />)}{at && <circle className="s1" cx={x(at.x)} cy={y(at.loss)} r={4} />}</svg>
    <p className="small">{at ? <>After {at.x} examples: training {at.loss.toFixed(3)}{check && <>, nearest validation {check.loss.toFixed(3)}</>}.</> : worse ? <span className="note">The validation loss was lowest after {best!.x} examples and has gone up since. That is a sign of memorizing.</span> : <>Now {train[train.length - 1].loss.toFixed(3)}, at the start {train[0].loss.toFixed(3)}.{data.averaged > 1 && ` Each point is the average of ${data.averaged} steps.`}</>}</p></div>
}

type Used = { words: number; texts: number; data: string; when: string; layers: { layer: number; chosen: number[]; weight: number[] }[] }

/* Which experts a model uses for your texts. One row per layer, one square per expert. */
export function Experts({ model }: { model: Model }) {
  const { openPipeline, view } = useLab()
  const [data, setData] = useState<Used | null>(), [error, setError] = useState(""), [over, hover] = useState<[number, number]>()
  useEffect(() => { get<Used | null>(`models/${model.id}/experts`).then(setData).catch(e => setError(say(e))) }, [model.id])
  const count = model.experts, can = model.can.includes("trim_experts")
  const needed = (share: number) => Math.max(...data!.layers.map(l => { let sum = 0; return [...l.weight].sort((a, b) => b - a).findIndex(w => (sum += w) >= share) + 1 }))
  const row = over && data?.layers[over[0]], idle = data?.layers.reduce((n, l) => n + l.chosen.filter(c => c === 0).length, 0) ?? 0, keep = data ? needed(.95) : 0
  return <section><div className="row spread wrap"><h3><Boxes />Experts<Tip title="Experts">Every layer holds {count} small networks, and a router picks a few of them for each word. All of them take up memory, so experts your texts never use can be removed. The picture only speaks for the texts it was measured with.</Tip></h3>
    {can && view && <div className="row"><Button size="sm" variant="secondary" onClick={() => openPipeline("look", { model: model.id })}>{data ? "Measure again" : "Measure them"}</Button>{data && keep < count && <Button size="sm" onClick={() => openPipeline("trim-experts", { model: model.id, experts: keep })}><Scissors />Remove unused ones</Button>}</div>}</div>
    <Problem text={error} />{data === null && <p>{can ? view ? "Not measured yet. You need calibration prompts: texts like the ones the model will see." : "Load an experiment to measure them. The texts come from there." : "The experts of a compressed copy cannot be measured. Use the original."}</p>}
    {data && <><p>{plural(data.words, "word piece")} from {plural(data.texts, "text")} in {data.data}, {when(data.when)}. {idle ? `${idle} of ${count * data.layers.length} experts were never chosen.` : "Every expert was chosen at least once."} Keeping {keep} in every layer holds at least 95% of the work in each of them.</p>
      <div className="experts" onMouseLeave={() => hover(undefined)}>{data.layers.map((l, r) => <div key={l.layer}><code>{l.layer}</code><span style={{ gridTemplateColumns: `repeat(${l.weight.length}, minmax(4px, 1fr))` }}>{l.weight.map((w, i) => <i key={i} className={l.chosen[i] === 0 ? "idle" : ""} style={l.chosen[i] ? { background: `rgb(96 226 197 / ${(.08 + .92 * Math.min(1, w * l.weight.length / 3)).toFixed(2)})` } : undefined} onMouseEnter={() => hover([r, i])} />)}</span></div>)}</div>
      <div className="row spread wrap small"><span>{row ? <>Layer {row.layer}, expert {over![1]}: chosen for {percent(row.chosen[over![1]])} of the words, {percent(row.weight[over![1]])} of the work.</> : "Rows are layers, squares are experts. Point at a square for its numbers."}</span><span className="legend"><i className="idle" />Never chosen<i style={{ background: "rgb(96 226 197 / .08)" }} />Little<i style={{ background: "rgb(96 226 197 / .39)" }} />Even share<i style={{ background: "rgb(96 226 197)" }} />Three times that</span></div>
      <details><summary>As a table</summary><div className="table"><table><thead><tr><th>Layer</th><th>Most used</th><th>Its share</th><th>Never chosen</th><th>Needed for 95%</th></tr></thead><tbody>{data.layers.map(l => { const top = l.weight.indexOf(Math.max(...l.weight)); let sum = 0; return <tr key={l.layer}><td>{l.layer}</td><td>{top}</td><td>{percent(l.weight[top])}</td><td>{l.chosen.filter(c => c === 0).length}</td><td>{[...l.weight].sort((a, b) => b - a).findIndex(w => (sum += w) >= .95) + 1}</td></tr> })}</tbody></table></div></details></>}
  </section>
}
