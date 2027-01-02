/* Below a layer: its attention heads and its feed-forward channels, the closest thing a model has to neurons. */
import { useEffect, useMemo, useRef, useState } from "react"
import { Scissors } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Slider } from "@/components/ui/slider"
import { Label, Tip } from "./parts"
import { plural, type Units } from "./types"

export type Unit = { kind: "head" | "channel"; at: number }
export const times = (n: number) => (n < .1 ? n.toFixed(2) : n.toFixed(1)) + "×"
/* Channel numbers from the strongest to the weakest. */
export const ranked = (scores: number[]) => scores.map((_, i) => i).sort((a, b) => scores[b] - scores[a])
/* The weakest share, and how much of the layer's strength it holds. */
export function weakest(scores: number[], share: number) {
  const order = ranked(scores), count = Math.round(scores.length * share), out = order.slice(order.length - count), all = scores.reduce((n, x) => n + x, 0) || 1
  return { out: new Set(out), holds: out.reduce((n, i) => n + scores[i], 0) / all }
}
const ramp = ["#1a2836", "#27435f", "#33638f", "#4688c0", "#70b2ea", "#b8dcff"]
const level = (score: number) => Math.min(ramp.length - 1, Math.floor(score / 2 * (ramp.length - 1) + .5))

function Heads({ units, focus, pick }: { units: NonNullable<Units["heads"]>; focus?: number; pick: (at: number) => void }) {
  const most = Math.max(...units.scores, 1)
  return <section className="unitBlock"><h4>{units.count} attention heads<Tip title="Attention heads">Each head looks for one kind of link between words, for example which earlier word a pronoun means. The bar shows how strongly the head can change the text, from the size of its numbers. 1× is the average head of this layer.</Tip></h4>
    <ul className="headBars">{units.scores.map((s, i) => <li key={i}><button className={focus === i ? "on" : ""} aria-pressed={focus === i} onClick={() => pick(i)}><span>Head {i}</span><i><b style={{ width: 100 * s / most + "%" }} /></i><code>{times(s)}</code></button></li>)}</ul></section>
}

/* Every channel is one small square. The same facts are in the lists below it, for people who cannot see the map. */
function Channels({ units, focus, pick, cut }: { units: NonNullable<Units["channels"]>; focus?: number; pick: (at: number) => void; cut?: (share: number) => void }) {
  const box = useRef<HTMLCanvasElement>(null), [sorted, setSorted] = useState(true), [share, setShare] = useState(5), [find, setFind] = useState("")
  const { scores, count } = units, order = useMemo(() => ranked(scores), [scores]), going = useMemo(() => weakest(scores, share / 100), [scores, share]), quiet = useMemo(() => new Set(units.silenced), [units])
  const wide = 96, high = Math.ceil(count / wide), shown = sorted ? order : undefined, at = (place: number) => shown ? shown[place] : place
  useEffect(() => {
    const c = box.current?.getContext("2d"); if (!c) return
    const p = 4; c.canvas.width = wide * p; c.canvas.height = high * p; c.fillStyle = "#0c1117"; c.fillRect(0, 0, wide * p, high * p)
    for (let n = 0; n < count; n++) { const i = at(n); c.fillStyle = quiet.has(i) ? "#59616d" : going.out.has(i) ? "#c4574f" : ramp[level(scores[i])]; c.fillRect(n % wide * p, Math.floor(n / wide) * p, p - 1, p - 1) }
    if (focus !== undefined) { const n = shown ? shown.indexOf(focus) : focus; c.strokeStyle = "#60e2c5"; c.lineWidth = 2; c.strokeRect(n % wide * p - 2, Math.floor(n / wide) * p - 2, p + 3, p + 3) }
  }, [scores, sorted, going, focus])
  const chosen = focus !== undefined && focus < count ? focus : undefined
  const row = (i: number) => <li key={i}><button className={focus === i ? "on" : ""} aria-pressed={focus === i} onClick={() => pick(i)}>Channel {i.toLocaleString()}<code>{times(scores[i])}</code></button></li>
  return <section className="unitBlock"><h4>{count.toLocaleString()} channels<Tip title="Channels">A channel is the closest thing a model has to a neuron. The feed-forward part spreads the text over all of them, opens some and closes others, and adds up what they hold. When you prune, whole channels are removed.</Tip></h4>
    <div className="row spread wrap"><p className="small">Each square is one channel. Brighter means stronger. 1× is the average of this layer.</p><div className="segmented" role="group" aria-label="Order of the channels"><button className={sorted ? "on" : ""} aria-pressed={sorted} onClick={() => setSorted(true)}>Strongest first</button><button className={sorted ? "" : "on"} aria-pressed={!sorted} onClick={() => setSorted(false)}>By number</button></div></div>
    <canvas ref={box} className="channelMap" role="img" aria-label={`Map of ${count} channels. The strongest is channel ${order[0]}, the weakest is channel ${order.at(-1)}.`} onClick={e => { const r = e.currentTarget.getBoundingClientRect(), n = Math.floor((e.clientY - r.top) / r.height * high) * wide + Math.floor((e.clientX - r.left) / r.width * wide); if (n < count) pick(at(n)) }} />
    <div className="keys flat"><span><i className="swatch" style={{ background: ramp[0] }} />weak</span><span><i className="swatch" style={{ background: ramp[5] }} />strong</span>{going.out.size > 0 && <span><i className="swatch" style={{ background: "#c4574f" }} />would be cut</span>}{quiet.size > 0 && <span><i className="swatch" style={{ background: "#59616d" }} />silenced by a rehearsal</span>}</div>
    <form className="row" onSubmit={e => { e.preventDefault(); if (find !== "" && +find < count) pick(+find) }}><Input className="tiny" type="number" min={0} max={count - 1} aria-label="Channel number to find" placeholder="Number" value={find} onChange={e => setFind(e.target.value)} /><Button size="sm" variant="secondary" type="submit" disabled={find === ""}>Find channel</Button></form>
    {chosen !== undefined && <div className="effect" role="status"><strong>Channel {chosen.toLocaleString()}</strong><p>{times(scores[chosen])} the average. Number {(order.indexOf(chosen) + 1).toLocaleString()} of {count.toLocaleString()} by strength.{quiet.has(chosen) ? " A rehearsal silenced it, so it does nothing in this model." : going.out.has(chosen) ? ` A cut of ${share}% would remove it.` : ` A cut of ${share}% would keep it.`}</p></div>}
    <Label text={`Try a cut: the weakest ${share}%`}><Slider aria-label="Share of the channels to cut, in percent" min={0} max={60} value={[share]} onValueChange={([v]) => setShare(v)} /></Label>
    <p className="small">{share ? `${plural(going.out.size, "channel")} of this layer would go. Together they hold ${(going.holds * 100).toFixed(1)}% of its strength.` : "Nothing would be cut."}</p>
    {cut && share > 0 && <div><Button size="sm" variant="secondary" onClick={() => cut(share / 100)}><Scissors />Plan this cut for the whole model</Button></div>}
    <p className="notice">This order comes from the size of the numbers alone. It does not know your questions. A weak channel can still matter for your work, so rank by your own prompts and rehearse the cut before you make it. The Build tab offers both.</p>
    <details><summary>The ten strongest and the ten weakest</summary><div className="unitLists"><div><h5>Strongest</h5><ul>{order.slice(0, 10).map(row)}</ul></div><div><h5>Weakest</h5><ul>{order.slice(-10).reverse().map(row)}</ul></div></div></details></section>
}

export function UnitsView({ units, only, focus, pick, cut }: { units: Units; only?: "attention" | "mlp"; focus?: Unit; pick: (u: Unit) => void; cut?: (share: number) => void }) {
  return <>{units.heads && only !== "mlp" && <Heads units={units.heads} focus={focus?.kind === "head" ? focus.at : undefined} pick={at => pick({ kind: "head", at })} />}
    {units.channels && only !== "attention" && <Channels units={units.channels} focus={focus?.kind === "channel" ? focus.at : undefined} pick={at => pick({ kind: "channel", at })} cut={cut} />}
    {!units.channels && only !== "attention" && <p className="small">This layer has no plain feed-forward part, for example because it is built from experts. The lab cannot list its channels.</p>}</>
}
