/* Drawings for the Tests pages: what a goal does, how sure a score is, and every answer as one square. */
import { Slider } from "@/components/ui/slider"
import { useState, type ReactNode } from "react"
import { Check, CircleDashed, X } from "lucide-react"
import { percent, type Test } from "./types"
import { MARKED, mark, wilson } from "./testing"

const ON = "#3f9c8c", NEW = "#60e2c5", BLUE = "#6f8fd0", LINE = "#8c98a8"
const box = (x: number, y: number, w: number, fill: string, text: string) => <g key={`${x},${y}`}><rect x={x} y={y} width={w} height={26} rx={6} fill={fill} /><text x={x + w / 2} y={y + 17} fontSize={10.5} textAnchor="middle" fill="#071a16">{text}</text></g>
const sheet = <g fill="none" stroke={LINE} strokeWidth={1.6}><rect x={10} y={16} width={48} height={62} rx={5} /><path d="M19 30h30M19 42h30M19 54h30M19 66h20" /></g>
const arrow = (x: number, y: number, x2: number, y2: number) => <path key={`${x},${y},${x2},${y2}`} d={`M${x} ${y}L${x2} ${y2}`} stroke={LINE} strokeWidth={1.5} markerEnd="url(#tsTip)" />
const meter = (y: number, share: number, fill: string) => <g key={y}><rect x={180} y={y} width={50} height={8} rx={4} fill="#26303b" /><rect x={180} y={y} width={50 * share} height={8} rx={4} fill={fill} /></g>
const art: Record<string, [ReactNode, string]> = {
  one: [<>{sheet}{arrow(64, 47, 84, 47)}{box(90, 34, 58, ON, "model")}{arrow(152, 47, 172, 47)}{meter(43, .7, ON)}</>, "Questions go to one model, and a score comes out."],
  change: [<>{sheet}{arrow(64, 42, 84, 30)}{arrow(64, 52, 84, 66)}{box(90, 16, 58, ON, "before")}{box(90, 54, 58, NEW, "after")}{arrow(152, 29, 172, 29)}{arrow(152, 67, 172, 67)}{meter(25, .62, ON)}{meter(63, .8, NEW)}</>, "The same questions go to the model before and after the change, and give two scores."],
  many: [<>{sheet}{arrow(64, 40, 84, 20)}{arrow(64, 47, 84, 47)}{arrow(64, 54, 84, 74)}{box(90, 4, 58, ON, "model A")}{box(90, 34, 58, NEW, "model B")}{box(90, 64, 58, BLUE, "model C")}{[17, 47, 77].map(y => arrow(152, y, 172, y))}{meter(13, .6, ON)}{meter(43, .8, NEW)}{meter(73, .7, BLUE)}</>, "The same questions go to three models, and give three scores."],
  parts: [<>{sheet}{arrow(64, 42, 84, 30)}{arrow(64, 52, 84, 66)}{box(90, 16, 42, ON, "model")}{box(90, 54, 42, ON, "model")}{arrow(136, 29, 172, 29)}{arrow(165, 67, 174, 67)}<rect x={136} y={54} width={26} height={26} rx={6} fill={NEW} /><path d="M149 61v12M143 67h12" stroke="#071a16" strokeWidth={2} />{meter(25, .5, ON)}{meter(63, .8, NEW)}</>, "One model answers plain, and once more with something added. Both get a score."],
  software: [<>{sheet}{arrow(64, 42, 84, 30)}{arrow(64, 52, 84, 66)}{box(90, 16, 58, ON, "model")}<rect x={90} y={54} width={58} height={26} rx={6} fill="none" stroke={BLUE} strokeWidth={1.6} /><text x={119} y={71} fontSize={10.5} textAnchor="middle" fill="#dfe5ec">program</text>{arrow(152, 29, 172, 29)}{arrow(152, 67, 172, 67)}{meter(25, .8, ON)}{meter(63, .8, BLUE)}</>, "The same questions go to a model and to an ordinary program, and give two scores."],
  outside: [<>{sheet}{arrow(64, 47, 88, 47)}<path d="M104 62a12 12 0 0 1-1-24 17 17 0 0 1 32-3 14 14 0 0 1 3 27z" fill="none" stroke={LINE} strokeWidth={1.8} />{arrow(152, 47, 172, 47)}{meter(43, .75, ON)}</>, "The questions leave as a file, a model elsewhere answers them, and the lab marks the answers."],
}
export const GOAL_PICTURES = Object.keys(art)
export function GoalPicture({ kind }: { kind: string }) {
  const found = art[kind]
  return found ? <svg className="tsPicture" viewBox="0 0 240 94" role="img" aria-label={found[1]}><defs><marker id="tsTip" viewBox="0 0 8 8" refX={6} refY={4} markerWidth={6} markerHeight={6} orient="auto"><path d="M1 1l5 3-5 3" fill="none" stroke={LINE} strokeWidth={1.4} /></marker></defs>{found[0]}</svg> : null
}

/* A score with its likely range on a scale from 0 to 100%. `than` draws the score of the reference as a dashed line. */
export function Gauge({ value, range, than, small }: { value: number; range?: [number, number] | null; than?: number | null; small?: boolean }) {
  const words = `${percent(value)} right.${range ? ` The true share is probably between ${percent(range[0])} and ${percent(range[1])}.` : ""}${than != null ? ` The reference has ${percent(than)}.` : ""}`
  return <div className={"tsGauge" + (small ? " small" : "")} role="img" aria-label={words} title={words}><div>{range && <span className="range" style={{ left: range[0] * 100 + "%", width: Math.max(.8, (range[1] - range[0]) * 100) + "%" }} />}{than != null && <span className="than" style={{ left: than * 100 + "%" }} />}<span className="dot" style={{ left: value * 100 + "%" }} /></div>
    {!small && <p aria-hidden><span>0%</span><span>25%</span><span>50%</span><span>75%</span><span>100%</span></p>}</div>
}

const signs = { right: Check, wrong: X, open: CircleDashed }
type Row = NonNullable<Test["rows"]>[number]
/* Every answer is one square with a sign, so that nothing depends on the colour alone. A click opens the answer. */
export function Squares({ rows, open }: { rows: Row[]; open: (id: string) => void }) {
  const [over, hover] = useState<Row>(), many = rows.length > 400, shown = many ? rows.slice(0, 400) : rows
  return <div className="tsSquares"><ul>{shown.map((r, i) => { const m = mark(r), Icon = signs[m]; return <li key={r.id}><button className={"is-" + m} aria-label={`Question ${i + 1}, ${MARKED[m]}: ${(r.prompt ?? r.id).slice(0, 90)}`} onMouseEnter={() => hover(r)} onFocus={() => hover(r)} onClick={() => open(r.id)}><Icon /></button></li> })}</ul>
    <p className="small">{over ? <><b>{MARKED[mark(over)]}:</b> {(over.prompt ?? over.id).slice(0, 140)}</> : "Each square is one question. Point at it to read the question, or click it to see every step of the answer."}{many && ` The first 400 of ${rows.length} are drawn here.`}</p></div>
}

/* Try it: how the number of questions changes what a score is worth. */
export function Certainty() {
  const [n, setN] = useState(40), [share, setShare] = useState(70), hits = Math.round(n * share / 100), range = wilson(hits, n)
  return <figure className="tsTry"><figcaption><b>Try it: how sure is a score?</b> Move the two sliders and watch the light bar.</figcaption>
    <div className="fields"><label><span>Number of questions: <b>{n}</b></span><Slider aria-label="Number of questions" min={10} max={1000} step={10} value={[n]} onValueChange={([v]) => setN(v)} /></label><label><span>Right answers: <b>{hits} of {n}</b></span><Slider aria-label="Share of the answers that are right, in percent" min={0} max={100} value={[share]} onValueChange={([v]) => setShare(v)} /></label></div>
    <Gauge value={hits / n} range={range} /><p aria-live="polite">{percent(hits / n)} right. With endlessly many questions of this kind, the share would probably be between <b>{percent(range[0])}</b> and <b>{percent(range[1])}</b>.</p></figure>
}
