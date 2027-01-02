/* The scorecard: the one list of measurements every stage of an experiment reports.

   It lives here rather than inside one page because two pages are entitled to it. Stages opens it
   because choosing what to measure is part of designing a stage. Measurements opens it because that
   is the page a person lands on when they want to know what a number means, and sending them to
   another tab to change it is the thing the owner asked us to stop doing.

   `Explains` is the information icon for one measure, and every word it shows comes from that
   measure's card in library/measures/. Nothing is written for the screen. Every method here has to say
   what it is, how it works, what it needs, what it produces, why it helps, what it costs and where
   it fails, and a measure is held to that too, because a number nobody can recalculate is not
   evidence. The screen, the exported table and the written report all read the one card. */
import { useEffect, useState } from "react"
import { Plus, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Badge } from "@/components/ui/badge"
import { Textarea } from "@/components/ui/textarea"
import { Input } from "@/components/ui/input"
import { Pick } from "./Pick"
import { Label, Problem, Tip } from "./parts"
import { EMPTY_EXPLAINED, get, reads, say, send, type Explained, type Line, type Measurable, type MeasureCard, type View } from "./types"

/* What a line is for. The wording is the lab's, and it is the same in the editor, on the stage and
   in the report. */
export const ROLES: Record<Line["role"], [string, string]> = {
  goal: ["What success is", "The experiment is judged by it. At least one line has to be a goal."],
  guard: ["Must not get worse", "It is not what you are trying to improve, but it may not fall."],
  info: ["Worth knowing", "Recorded and reported. Nothing is judged by it."],
}

/* What counts as good enough on this line, in words rather than a bare number. */
export const limit = (l: { target?: number | null; lower?: boolean; unit?: string }) =>
  l.target == null ? "Reported, with no limit" : `${l.lower ? "At most" : "At least"} ${reads(l.target, l.unit ?? "percent")}`

/* Who produced the number. A measure taken by an AI judge has to pass an exam before its marks are
   used, which is why this is said out loud and not left to be assumed. */
const MADE_BY: Record<string, string> = { code: "Worked out by code", judge: "Marked by an AI judge", person: "Marked by a person" }

export function Explains({ card, name }: { card: MeasureCard | null | undefined; name: string }) {
  if (!card) return <Tip title={name}>
    <p>This line measures one part of an answer, or one topic of the questions, rather than a measure the lab offers.</p>
    <p>It is counted exactly as <strong>Fully correct</strong> is counted, over that part or that topic alone. The lab has no card for it, because the part and the topic are yours and not the lab's, and nothing is invented for this dialog.</p>
    <p>Nobody has written what it means yet. Open <strong>Change what is measured</strong> and say how it is worked out, where it misleads and what it costs: those words are then shown here, in the exported table and in the report.</p>
  </Tip>
  return <Tip title={name}>
    <p>{card.answers}</p>
    {card.mine && <p className="quiet">Written by this experiment, for this experiment.</p>}
    <p><strong>How it is worked out.</strong> {card.formula}</p>
    <p><strong>An example.</strong> {card.example}</p>
    <p><strong>Why it is taken.</strong> {card.why}</p>
    <p><strong>Where it misleads.</strong> {card.caution}</p>
    <p><strong>What it costs.</strong> {card.cost}</p>
    {card.needs && <p><strong>What it needs.</strong> {card.needs}</p>}
    <p className="quiet">{MADE_BY[card.by] ?? card.by}. {card.better === "lower" ? "Lower is better." : "Higher is better."}</p>
  </Tip>
}

/* The five things a measure has to say about itself, in the order a reader needs them: the same
   five the lab's own measures answer on their cards, asked here in the same words. */
const WORDS: [keyof Explained, string, string][] = [
  ["formula", "How it is worked out", "Plain words first, then the arithmetic. What is counted, and divided by what."],
  ["example", "An example", "The same arithmetic on small real numbers, so a reader can check the words by following them."],
  ["why", "Why it is taken", "What this number tells you that the others do not."],
  ["cost", "What it costs", "Extra model calls, extra time, or nothing."],
  ["caution", "Where it misleads", "The trap. Every measure has one."],
]
const written = (l: Line) => WORDS.some(([k]) => (l.explains?.[k] ?? "").trim())

export function Scorecard({ view, lines, close, done }: { view: View; lines: Line[]; close: () => void; done: (v: View) => void }) {
  const key = view.experiment.id, [rows, set] = useState<Line[]>(lines), [found, setFound] = useState<{ choices: Measurable[]; proposal: Line[] }>(), [error, setError] = useState(""), [pick, setPick] = useState("")
  useEffect(() => { get<{ choices: Measurable[]; proposal: Line[] }>(`experiments/${key}/scorecard`).then(setFound).catch(e => setError(say(e))) }, [key])
  const change = (i: number, part: Partial<Line>) => set(rows.map((r, n) => n === i ? { ...r, ...part } : r)), unit = (l: Line) => choices.find(c => c.metric === l.metric)?.unit ?? l.unit ?? "percent"
  const card = (l: Line) => choices.find(c => c.metric === l.metric)?.card ?? l.card
  const choices = found?.choices ?? [], groups = [...new Set(choices.map(c => c.group))]
  const chosen = choices.find(x => x.metric === pick)
  const add = () => { const c = chosen; if (!c) return; let id = c.metric.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40), n = 2; const base = id; while (rows.some(r => r.id === id)) id = `${base}-${n++}`; set([...rows, { id, name: c.name, what: c.what, metric: c.metric, role: "goal", target: null, lower: c.lower }]); setPick("") }
  const save = async () => { setError(""); try { done(await send<View>("PATCH", "experiments/" + key, { scorecard: rows.map(({ unit: _, ...r }) => r) })); close() } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>Scorecard</DialogTitle><DialogDescription>What you measure in every stage and what would be good enough. Decide this before you open the final test.</DialogDescription>
    {view.experiment.plan_lock && <p className="notice">The final test was already opened. You can still change the scorecard, and the report will say that you did.</p>}
    {!rows.length && <div className="stEmpty"><strong>Nothing is measured yet</strong><p>The lab can propose a list from the way your answers are marked and the topics in your questions. You can change every line.</p><div><Button disabled={!found} onClick={() => set(found!.proposal)}>Propose a scorecard</Button></div></div>}
    {rows.map((r, i) => { const u = unit(r), share = u === "percent"; return <fieldset className="lineEdit" key={r.id}><legend>{r.name || "Without a name"}<Explains card={card(r)} name={r.name || "this measure"} /></legend><div className="fields"><Label text="Name"><Input value={r.name} maxLength={120} onChange={e => change(i, { name: e.target.value })} /></Label>
        <Label text="What it is for" tip={<ul>{Object.values(ROLES).map(([n, t]) => <li key={n}><b>{n}:</b> {t}</li>)}</ul>}><Pick value={r.role} onChange={e => change(i, { role: e.target.value as Line["role"] })}>{Object.entries(ROLES).map(([k, [n]]) => <option key={k} value={k}>{n}</option>)}</Pick></Label>
        <Label text={`Good enough: ${r.lower ? "at most" : "at least"} (${u})`}><Input type="number" step="any" min={0} max={share ? 100 : undefined} value={r.target == null ? "" : share ? +(r.target * 100).toFixed(4) : r.target} placeholder="No limit" onChange={e => change(i, { target: e.target.value === "" ? null : share ? +e.target.value / 100 : +e.target.value })} /></Label></div>
      <Label text="In plain words"><Input value={r.what} maxLength={600} onChange={e => change(i, { what: e.target.value })} /></Label>
      {/* A number nobody can recalculate is not evidence, whoever defined it. The lab's own
          measures carry this on their card; a line measuring one part of an answer or one topic of
          the questions has no card, so this is where it is written. Open for every line, because
          whoever wrote the line knows what the number means in this experiment. */}
      <details className="lineWords" open={written(r)}><summary>What this number means {written(r) ? <span className="mint">written</span> : <span className="quiet">not written yet</span>}</summary>
        <p className="quiet">{card(r) && !card(r)?.mine
          ? "The lab explains this measure already. Anything written here is shown instead of its words, for this experiment only."
          : "This line has no card of its own, so these are the only words a reader will have for it. Write them as you would for somebody who was not here."}</p>
        {WORDS.map(([k, name, hint]) => <Label key={k} text={name} wide>
          <Textarea aria-label={`${name} for ${r.name || "this measure"}`} placeholder={hint} value={r.explains?.[k] ?? ""}
            onChange={e => change(i, { explains: { ...(r.explains ?? EMPTY_EXPLAINED), [k]: e.target.value } })} /></Label>)}
      </details>
      <div><Button size="sm" variant="ghost" onClick={() => set(rows.filter((_, n) => n !== i))}><Trash2 />Remove {r.name}</Button></div></fieldset> })}
    <div className="row wrap"><Pick aria-label="Another measurement" value={pick} onChange={e => setPick(e.target.value)}><option value="">Another measurement…</option>{groups.map(g => <optgroup key={g} label={g}>{choices.filter(c => c.group === g).map(c => <option key={c.metric} value={c.metric}>{c.name}: {c.what}</option>)}</optgroup>)}</Pick><Button size="sm" variant="secondary" disabled={!pick} onClick={add}><Plus />Add it</Button>{chosen && <Explains card={chosen.card} name={chosen.name} />}</div>
    {/* Read it before it goes on, not after a run has been spent on it. */}
    {chosen?.card && <p className="quiet">{chosen.name}: {chosen.card.formula}</p>}
    <Problem text={error} /><div className="row"><Button disabled={rows.some(r => !r.name.trim())} onClick={save}>Save the scorecard</Button><Button variant="secondary" onClick={close}>Cancel</Button></div></DialogContent></Dialog>
}

/* The scorecard as it stands, for a page that shows it rather than changes it. Every line says what
   it is for, what counts as good enough, and opens its full card. */
export function ScorecardList({ lines, cards }: { lines: Line[]; cards?: Record<string, MeasureCard | null | undefined> }) {
  return <ul className="plain sgMeasures">{lines.map(l => <li key={l.id}>
    <b>{l.name}</b> <Explains card={cards?.[l.id] ?? l.card} name={l.name} /> <Badge variant="outline">{ROLES[l.role][0]}</Badge> <Badge variant="outline">{limit(l)}</Badge>
    <small>{l.what || l.card?.answers || "No description was written for this line."}</small></li>)}</ul>
}
