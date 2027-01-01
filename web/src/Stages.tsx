/* The stages of an experiment: a list, and one page for each stage that leads through it step by step.
   What is missing, what would run and what came of it all comes from the lab. This page only shows it and asks. */
import { useEffect, useRef, useState, type ReactNode } from "react"
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Check, CheckCircle2, Circle, Copy, Database, FlaskConical, ListChecks, LoaderCircle, Lock, Pencil, Play, Plus, Ruler, Scale, Trash2, Undo2, Wand2 } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Separator } from "@/components/ui/separator"
import { Textarea } from "@/components/ui/textarea"
import { useKept, useLab, usePoll } from "./session"
import { Confirm, Label, Problem, Tip, useDraft } from "./parts"
import { Pick } from "./Pick"
import { StageCapabilities } from "./StageCapabilities"
import { Control } from "./Pipelines"
import { JobRow } from "./Tests"
import { get, live, modelsOf, plural, reads, say, send, size, when, type Board, type Change, type Item, type Line, type Measurable, type Stage, type StagePlan, type View } from "./types"

const STATES = { planned: "Planned", started: "Started", running: "Running now", tested: "Tested", done: "Finished" }
const ROLES = { goal: ["Goal", "What you want to reach."], guard: ["Must not get worse", "A limit that has to hold, whatever else improves."], info: ["For information", "Shown, but it decides nothing."] } as const
const MINE = ["model", "adapter", "out", "reason", "stage", "label"]
const flip = (l: string[], x: string) => l.includes(x) ? l.filter(y => y !== x) : [...l, x]

export function useBoard(key: string) {
  const [board, set] = useState<Board>(), [error, setError] = useState("")
  const take = (b: Board) => { if (Array.isArray(b?.stages)) set(b) }
  const read = () => { get<Board>(`experiments/${key}/stages`).then(b => { take(b); setError("") }).catch(e => setError(say(e))) }
  usePoll(read, 5000, [key], ["jobs", "tests", "models", "experiments"])
  return { board, set: take, error, read }
}

/* How far every stage is. The words say it, the color only helps. */
export function StageStrip({ view, open }: { view: View; open: (tab: string) => void }) {
  const { board } = useBoard(view.experiment.id), [, choose] = useKept(view.experiment.id + ".stage", "")
  if (!board) return null
  return <section aria-labelledby="strip"><div className="row spread wrap"><h3 id="strip"><FlaskConical />Stages<Tip title="Stages">An experiment is done in stages. Each one starts from a model, changes something or nothing, asks the same questions and keeps its result.</Tip></h3><Button size="sm" variant="secondary" onClick={() => { choose(""); open("stages") }}>{board.stages.length ? "Open the stages" : "Plan the first stage"}<ArrowRight /></Button></div>
    {board.stages.length ? <ol className="stStrip">{board.stages.map((s, i) => <li key={s.id}><button onClick={() => { choose(s.id); open("stages") }}><span className="stNum">{i + 1}</span><strong>{s.name}</strong><small className={"at-" + s.state}>{STATES[s.state]}</small></button></li>)}</ol> : <p>No stage yet. Begin by measuring the model as it is. Everything later is compared with that.</p>}</section>
}

export function StagesTab({ view, done, open }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const key = view.experiment.id, { board, set, error, read } = useBoard(key), [at, choose] = useKept(key + ".stage", "")
  const [adding, add] = useState(false), [card, edit] = useState(false), [asking, ask] = useState<Stage>(), [trouble, setTrouble] = useState("")
  const act = async (work: () => Promise<Board>) => { setTrouble(""); try { set(await work()); done(await get<View>("experiments/" + key)) } catch (e) { setTrouble(say(e)) } }
  if (!board) return <section>{error ? <><Problem text={"The stages could not be read. " + error} /><div><Button size="sm" variant="secondary" onClick={read}>Try again</Button></div></> : <p role="status"><LoaderCircle className="spin stInline" /> Reading the stages…</p>}</section>
  const one = board.stages.find(s => s.id === at)
  if (one) return <StagePage key={one.id} view={view} board={board} stage={one} set={set} reload={read} back={() => choose("")} go={choose} open={open} done={done} edit={() => edit(true)}>{card && <Scorecard view={view} lines={board.scorecard} close={() => edit(false)} done={v => { done(v); read() }} />}</StagePage>
  return <><section><div className="row spread wrap"><div><h3><FlaskConical />Stages of this experiment<Tip title="Stages of this experiment">
    <p>An experiment is done in steps, in order. A stage says which model it starts from, what is done to that model or that nothing is, which questions it has to answer, and what it is compared against.</p>
    <p>Work down the list. Each stage shows the next thing it needs, and keeps every go at it, kept or dropped, so nobody covers the same ground twice.</p>
    <p>Finishing a stage locks its settings and keeps a fingerprint of the data and models it used, so a result can always be traced back to exactly what produced it.</p></Tip></h3><p>One stage is one step of the work. It says which model it starts from, what is done to that model, which questions it has to answer and what came of it. Do them from top to bottom.</p></div><Button onClick={() => add(true)}><Plus />Add a stage</Button></div><Problem text={trouble} />
      {!board.stages.length ? <div className="stEmpty"><strong>There is no stage yet</strong><p>Most experiments begin with the stage <b>Measure the model as it is</b>. Nothing is changed in it. It shows what the model can already do, so that you can see later whether a change helped.</p><div><Button onClick={() => add(true)}><Plus />Plan the first stage</Button></div></div> :
        <ol className="stageList">{board.stages.map((s, i) => { const next = s.steps.find(x => !x.done); return <li key={s.id}><button className="stageCard" onClick={() => choose(s.id)}><span className="stNum">{i + 1}</span><span className="grow"><strong>{s.name}</strong><span>{s.goal || "No goal written yet"}</span><small>{s.done ? s.result : next ? `Next: ${next.name}. ${next.why}` : "Every step is filled in."}</small></span><span className={"tag at-" + s.state}>{STATES[s.state]}</span><ArrowRight aria-hidden /></button>
          <div className="row"><Button size="icon-sm" variant="ghost" disabled={i === 0} aria-label={`Move ${s.name} up`} title="Move up" onClick={() => act(() => send("POST", `experiments/${key}/stages/${s.id}/move`, { by: -1 }))}><ArrowUp /></Button><Button size="icon-sm" variant="ghost" disabled={i === board.stages.length - 1} aria-label={`Move ${s.name} down`} title="Move down" onClick={() => act(() => send("POST", `experiments/${key}/stages/${s.id}/move`, { by: 1 }))}><ArrowDown /></Button>
            <Button size="icon-sm" variant="ghost" aria-label={`Copy ${s.name}`} title="Copy this stage with its settings, without its results" onClick={() => act(() => send("POST", `experiments/${key}/stages`, { copy_of: s.id }))}><Copy /></Button><Button size="icon-sm" variant="ghost" disabled={!!s.done} aria-label={`Remove ${s.name}`} title={s.done ? "Finished. Open it and reopen it first" : "Remove"} onClick={() => ask(s)}><Trash2 /></Button></div></li> })}</ol>}</section>
    <section><div className="row spread wrap"><div><h3><Ruler />Scorecard<Tip title="Scorecard">The same list of measurements for every stage, so the stages can be compared. Decide what is good enough before you see a result. Otherwise it is easy to be happy with whatever comes out.</Tip></h3><p>What is measured in every stage, and what would be good enough.</p></div><Button size="sm" variant="secondary" onClick={() => edit(true)}><Pencil />{board.scorecard.length ? "Change the scorecard" : "Set up the scorecard"}</Button></div>
      {board.scorecard.length ? <div className="table stTable"><table><thead><tr><th scope="col">Measurement</th><th scope="col">What it is for</th><th scope="col">Good enough</th></tr></thead><tbody>{board.scorecard.map(l => <tr key={l.id}><th scope="row">{l.name}<small>{l.what}</small></th><td>{ROLES[l.role][0]}</td><td>{limit(l)}</td></tr>)}</tbody></table></div> : <p>Nothing is measured yet. The lab can propose a list that fits the answers of this experiment.</p>}</section>
    {adding && <AddStage board={board} close={() => add(false)} make={async body => { const b = await send<Board & { added: string }>("POST", `experiments/${key}/stages`, body); set(b); add(false); choose(b.added); done(await get<View>("experiments/" + key)) }} />}
    {card && <Scorecard view={view} lines={board.scorecard} close={() => edit(false)} done={v => { done(v); read() }} />}
    {asking && <Confirm title={`Remove the stage ${asking.name}?`} text="Its settings and notes are removed. Models, adapters and tests that it made stay in the experiment." action="Remove the stage" onClose={() => ask(undefined)} onDone={() => act(() => send("DELETE", `experiments/${key}/stages/${asking.id}`))} />}</>
}
const limit = (l: Line) => l.target == null ? "No limit set" : `${reads(l.target, l.unit)} ${l.lower ? "or less" : "or more"}`

function AddStage({ board, close, make }: { board: Board; close: () => void; make: (body: { start: string; name: string }) => Promise<void> }) {
  const [start, choose] = useState(board.stages.length ? "train" : "baseline"), [name, setName] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-2xl"><DialogTitle>Add a stage</DialogTitle><DialogDescription>Choose what the stage is for. It fills in what it can, and you can change everything afterwards. Nothing runs yet.</DialogDescription>
    <form className="stack stPlainForm" onSubmit={async e => { e.preventDefault(); setBusy(true); setError(""); try { await make({ start, name }) } catch (x) { setError(say(x)); setBusy(false) } }}>
      <fieldset className="stPicks"><legend>What do you want to do?</legend>{board.starts.map(s => <label key={s.id} className={"stPick" + (start === s.id ? " on" : "")}><input type="radio" name="start" checked={start === s.id} onChange={() => choose(s.id)} /><span><strong>{s.name}</strong><small>{s.text}</small></span></label>)}</fieldset>
      <Label text="Name of the stage (optional)"><input value={name} maxLength={120} placeholder={board.starts.find(s => s.id === start)?.name} onChange={e => setName(e.target.value)} /></Label>
      <Problem text={error} /><div className="row"><Button type="submit" disabled={busy}>Add the stage</Button><Button type="button" variant="secondary" onClick={close}>Cancel</Button></div></form></DialogContent></Dialog>
}

/* --- One stage, step by step */

type Draft = Pick<Stage, "name" | "goal" | "models" | "compare" | "unchanged" | "changes" | "precision" | "capabilities" | "practice" | "final">
const drafted = (s: Stage): Draft => ({ name: s.name, goal: s.goal, models: s.models, compare: s.compare, unchanged: s.unchanged, changes: s.changes, precision: s.precision, capabilities: s.capabilities, practice: s.practice, final: s.final })

function StagePage({ view, board, stage: s, set, reload, back, go, open, done, edit, children }: { view: View; board: Board; stage: Stage; set: (b: Board) => void; reload: () => void; back: () => void; go: (id: string) => void; open: (tab: string) => void; done: (v: View) => void; edit: () => void; children: ReactNode }) {
  const key = view.experiment.id, url = `experiments/${key}/stages/${s.id}`, index = board.stages.indexOf(s)
  const [d, put, dirty, undo] = useDraft<Draft>(drafted(s)), [step, setStep] = useKept(`${key}.${s.id}.step`, "goal"), [error, setError] = useState(""), [busy, setBusy] = useState(false), [leaving, leave] = useState<() => void>()
  const head = useRef<HTMLHeadingElement>(null), at = Math.max(0, s.steps.findIndex(x => x.id === step)), locked = !!s.done
  const move = (id: string) => { setStep(id); setTimeout(() => head.current?.focus(), 0) }
  const act = async (work: () => Promise<Board>) => { setError(""); setBusy(true); try { set(await work()); return true } catch (e) { setError(say(e)); return false } finally { setBusy(false) } }
  const save = () => dirty ? act(() => send("PATCH", url, d)) : Promise.resolve(true)
  const away = (work: () => void) => dirty ? leave(() => work) : work()
  const shown = { goal: <Goal d={d} put={put} board={board} stage={s} />, model: <Start d={d} put={put} view={view} open={open} />, change: <What d={d} put={put} view={view} board={board} open={open} />, data: <Questions d={d} put={put} view={view} board={board} open={open} edit={edit} />, run: <Run view={view} stage={s} dirty={dirty} set={set} reload={reload} />, result: <Result view={view} stage={s} act={act} done={done} /> }[step] ?? null
  const settings = at < 4
  return <><div role="navigation" aria-label="Where you are" className="stCrumbs"><Button size="sm" variant="ghost" onClick={() => away(back)}><ArrowLeft />All stages</Button>{index > 0 && <Button size="sm" variant="ghost" onClick={() => away(() => go(board.stages[index - 1].id))}>Previous stage</Button>}{index < board.stages.length - 1 && <Button size="sm" variant="ghost" onClick={() => away(() => go(board.stages[index + 1].id))}>Next stage</Button>}</div>
    <div className="stageHead"><small className="mint">Stage {index + 1} of {board.stages.length}</small><h2>{s.name}</h2><span className={"tag at-" + s.state}>{STATES[s.state]}</span></div>
    {locked && <p className="notice"><Lock className="stInline" /> This stage is finished, so its settings are locked. Copy it to try something else, or reopen it on the last step.</p>}
    {s.moved.length > 0 && <p className="notice" role="alert">Since this stage was finished, a file it used was changed or removed: {s.moved.join(", ")}. Its result belongs to the earlier version.</p>}
    <div className="stGuided"><ol className="stRail" aria-label="Steps of this stage">{s.steps.map((x, i) => <li key={x.id}><button aria-current={x.id === step ? "step" : undefined} onClick={() => move(x.id)}>{x.done ? <CheckCircle2 aria-hidden /> : <Circle aria-hidden />}<span><strong>{i + 1}. {x.name}</strong><small>{x.done ? "Filled in" : "Open"}</small></span></button></li>)}</ol>
      <section className="stepBody"><h3 ref={head} tabIndex={-1}>{at + 1}. {s.steps[at].name}</h3><p>{s.steps[at].why}</p>
        <fieldset className="stBare" disabled={locked && settings}>{shown}</fieldset><Problem text={error} />
        <div className="row spread wrap stepFoot"><Button variant="secondary" disabled={at === 0} onClick={() => move(s.steps[at - 1].id)}><ArrowLeft />Back</Button><div className="row">{dirty && <><small className="note">Not saved yet</small><Button variant="ghost" onClick={undo}><Undo2 />Undo</Button></>}
          {at < s.steps.length - 1 && <Button disabled={busy} onClick={async () => { if (await save()) move(s.steps[at + 1].id) }}>{dirty ? "Save and continue" : "Continue"}<ArrowRight /></Button>}</div></div></section></div>
    {leaving && <Confirm title="Leave without saving?" text="This stage has changes that are not saved. They are lost when you leave." action="Leave without saving" onClose={() => leave(undefined)} onDone={leaving} />}{children}</>
}

type Part = { d: Draft; put: (p: Partial<Draft>) => void }

function Goal({ d, put, board, stage }: Part & { board: Board; stage: Stage }) {
  return <div className="stack"><Label text="Name"><input value={d.name} maxLength={120} onChange={e => put({ name: e.target.value })} /></Label>
    <Label text="What do you want to know after this stage?"><Textarea value={d.goal} placeholder="For example: does training on our examples raise the share of fully right answers without more wrong approvals?" onChange={e => put({ goal: e.target.value })} /></Label>
    <Label text="Compare the result with" tip="The scorecard then shows the final test of that stage beside this one. Usually this is the stage in which the unchanged model was measured."><select value={d.compare ?? ""} onChange={e => put({ compare: e.target.value || null })}><option value="">Nothing. This is the starting point</option>{board.stages.filter(s => s.id !== stage.id).map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</select></Label></div>
}

function Start({ d, put, view, open }: Part & { view: View; open: (tab: string) => void }) {
  const { models } = useLab(), mine = modelsOf(view, models)
  return <div className="stack"><fieldset className="stPicks"><legend>Models this stage works on</legend><p>With more than one, the same is done to each of them, so you can compare them fairly.</p>
    {mine.map(m => <label key={m.id} className={"stPick" + (d.models.includes(m.id) ? " on" : "")}><input type="checkbox" checked={d.models.includes(m.id)} onChange={() => put({ models: flip(d.models, m.id) })} /><span><strong>{m.name}</strong><small>{m.experiment ? `Made in this experiment${m.parent ? " from " + m.parent : ""}${m.method ? " by " + m.method : ""}` : "An original. It is only read, never changed"} · {size(m.bytes)}{!m.ready && " · not on this computer yet"}</small></span></label>)}
    {!mine.length && <p className="note">This experiment has no model yet.</p>}</fieldset><div><Button size="sm" variant="secondary" onClick={() => open("models")}>Choose other models for this experiment</Button></div></div>
}

function What({ d, put, view, board, open }: Part & { view: View; board: Board; open: (tab: string) => void }) {
  const { catalog, models } = useLab(), [adding, add] = useState(false), known = catalog?.pipelines ?? []
  const change = (i: number, part: Partial<Change>) => put({ changes: d.changes.map((c, n) => n === i ? { ...c, ...part } : c) })
  const step = (i: number, by: number) => { const l = [...d.changes]; l.splice(i + by, 0, l.splice(i, 1)[0]); put({ changes: l }) }
  const caps = view.experiment.capabilities, first = models.find(m => m.id === d.models[0])
  return <div className="stack"><fieldset className="stPicks two"><legend>Is the model itself changed?</legend>
    <label className={"stPick" + (d.unchanged ? " on" : "")}><input type="radio" name="touch" checked={d.unchanged} onChange={() => put({ unchanged: true, changes: [] })} /><span><strong>No, test it as it is</strong><small>For a starting point, or to see what help around the model adds.</small></span></label>
    <label className={"stPick" + (!d.unchanged ? " on" : "")}><input type="radio" name="touch" checked={!d.unchanged} onChange={() => put({ unchanged: false })} /><span><strong>Yes, make a changed copy</strong><small>Train it, remove parts, or make it smaller. The original stays as it is.</small></span></label></fieldset>
    {!d.unchanged && <div className="stack"><h4>What is done, in this order</h4>{!d.changes.length && <p>Nothing chosen yet.</p>}
      {d.changes.map((c, i) => { const p = known.find(x => x.id === c.pipeline); if (!p) return <p className="failed" key={i}>{c.pipeline} is not available in this lab.</p>
        const fields = p.fields.filter(f => !MINE.includes(f.name)), basic = fields.filter(f => !f.advanced), more = fields.filter(f => f.advanced), reason = p.fields.find(f => f.name === "reason")
        const control = (f: typeof fields[0]) => <Control key={f.name} f={f} values={{ ...c.values, model: d.models[0] }} view={view} set={v => change(i, { values: { ...c.values, [f.name]: v } })} upload={() => open("data")} />
        return <div className="changeCard" key={i}><div className="row spread wrap"><h4><span className="stNum">{i + 1}</span>{p.name}</h4><div className="row"><Button size="icon-sm" variant="ghost" disabled={i === 0} aria-label={`Do ${p.name} earlier`} title="Earlier" onClick={() => step(i, -1)}><ArrowUp /></Button><Button size="icon-sm" variant="ghost" disabled={i === d.changes.length - 1} aria-label={`Do ${p.name} later`} title="Later" onClick={() => step(i, 1)}><ArrowDown /></Button><Button size="icon-sm" variant="ghost" aria-label={`Remove ${p.name}`} title="Remove" onClick={() => put({ changes: d.changes.filter((_, n) => n !== i) })}><Trash2 /></Button></div></div>
          <p>{p.summary}</p><dl className="stFacts"><div><dt>What happens</dt><dd>{p.steps}</dd></div><div><dt>What you get</dt><dd>{p.makes}</dd></div></dl>
          {basic.length > 0 && <div className="fields">{basic.map(control)}</div>}{more.length > 0 && <details><summary>More settings ({more.length}). The normal values are filled in</summary><div className="fields">{more.map(control)}</div></details>}
          <Label text={"Why you do this" + (reason?.required ? " (needed)" : "")} tip="Kept with the new model, so that anyone can see later why it exists."><input value={c.why} maxLength={600} onChange={e => change(i, { why: e.target.value })} /></Label></div> })}
      <div><Button size="sm" variant="secondary" onClick={() => add(true)}><Plus />{d.changes.length ? "Add another step" : "Choose what is done"}</Button></div></div>}
    <fieldset className="stPicks"><legend>Help around the model</legend><p>Capabilities of this experiment that supply facts, guide the answer or check it. The model is always tested <b>alone</b> as well, so you see what the help adds.</p>
      {caps.map(c => { const open_ = view.problems[c.id]; return <label key={c.id} className={"stPick" + (d.capabilities.includes(c.id) ? " on" : "")}><input type="checkbox" checked={d.capabilities.includes(c.id)} onChange={() => put({ capabilities: flip(d.capabilities, c.id) })} /><span><strong>{c.name}</strong><small>{c.description || view.offers.find(k => k.id === c.kind)?.summary}</small>{open_ && <small className="note">Not ready: {open_.join("; ")}</small>}</span></label> })}
      {!caps.length && <p>This experiment has no capability yet. That is fine for a stage without help.</p>}<div><Button type="button" size="sm" variant="ghost" onClick={() => open("capabilities")}>Open the capabilities</Button></div></fieldset>
    <Label text="How the model is loaded for the tests" tip="A smaller form needs less memory and may answer slightly worse. A copy that is already compressed keeps its own form."><select value={d.precision} onChange={e => put({ precision: e.target.value })}><option value="bf16">Full quality (16 bit)</option><option value="int8">Half the memory (8 bit)</option><option value="nf4">A quarter of the memory (4 bit)</option></select></Label>
    {adding && <Dialog open onOpenChange={add}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>What is done to the model?</DialogTitle><DialogDescription>Choose one. You fill in its settings next. Nothing starts now.</DialogDescription>
      {(["Train", "Shrink"] as const).map(g => <div key={g}><h4>{g === "Train" ? "Teach it something" : "Make it smaller or remove parts"}</h4><div className="stChoices">{known.filter(p => p.group === g && board.changes.includes(p.id)).map(p => { const no = first && p.needs && !d.changes.length && !first.can.includes(p.needs); return <button key={p.id} disabled={!!no} onClick={() => { put({ changes: [...d.changes, { pipeline: p.id, values: {}, why: "" }] }); add(false) }}><strong>{p.name}</strong><span>{p.summary}</span><small>{no ? `Not possible with ${first.name}. ${first.cannot?.[p.needs!] ?? ""}` : "Gives: " + p.makes}</small></button> })}</div></div>)}</DialogContent></Dialog>}</div>
}

function Questions({ d, put, view, board, open, edit }: Part & { view: View; board: Board; open: (tab: string) => void; edit: () => void }) {
  const sets = view.experiment.resources.filter(r => r.kind === "questions")
  const pick = (field: "practice" | "final", title: string, text: string, fit: typeof sets) => <fieldset className="stPicks"><legend>{title}</legend><p>{text}</p>
    <label className={"stPick" + (!d[field] ? " on" : "")}><input type="radio" name={field} checked={!d[field]} onChange={() => put({ [field]: null })} /><span><strong>None</strong></span></label>
    {fit.map(r => <label key={r.id} className={"stPick" + (d[field] === r.id ? " on" : "")}><input type="radio" name={field} checked={d[field] === r.id} onChange={() => put({ [field]: r.id })} /><span><strong>{r.name}</strong><small>{plural(r.count ?? 0, "question")} · {r.reviewed_by ? "answers confirmed by " + r.reviewed_by : "answers not confirmed yet"}{r.note && " · " + r.note}</small></span></label>)}
    {!fit.length && <p className="note">There is no such set yet.</p>}</fieldset>
  return <div className="stack">{pick("practice", "Practice questions", "Ask these as often as you like while you work on the stage. You may read the answers and learn from the mistakes.", sets.filter(r => r.split !== "test"))}
    {pick("final", "Final test", "Kept closed until the stage is ready. A model must never be trained or tuned with these. Otherwise the score says nothing.", sets.filter(r => r.split === "test"))}
    <div><Button size="sm" variant="secondary" onClick={() => open("data")}><Database />Open the data</Button></div>
    <div><div className="row spread wrap"><h4>What is measured</h4><Button size="sm" variant="secondary" onClick={edit}><Pencil />{board.scorecard.length ? "Change the scorecard" : "Set up the scorecard"}</Button></div>{board.scorecard.length ? <ul className="plain">{board.scorecard.map(l => <li key={l.id}><b>{l.name}</b>: {limit(l)}. {l.what}</li>)}</ul> : <p className="note">The scorecard is empty. The final test cannot start without it.</p>}</div></div>
}

const ACTIONS = [["make", "Make the changed model", "Runs the work you chose. It can take minutes or hours and uses the graphics card."], ["practice", "Test with the practice questions", "The model answers the practice questions. Repeat this until you are satisfied."], ["final", "Open the final test", "The model answers the questions it was never tuned on. This is the result that counts."]] as const

function Run({ view, stage: s, dirty, set, reload }: { view: View; stage: Stage; dirty: boolean; set: (b: Board) => void; reload: () => void }) {
  const [plan, show] = useState<StagePlan>(), [busy, setBusy] = useState(""), [error, setError] = useState(""), [told, tell] = useState(""), url = `experiments/${view.experiment.id}/stages/${s.id}`
  const look = async (a: string) => { setBusy(a); setError(""); tell(""); try { show(await get<StagePlan>(`${url}/plan/${a}`)) } catch (e) { setError(say(e)) } finally { setBusy("") } }
  const start = async () => { setBusy("start"); setError(""); try { set(await send<Board>("POST", `${url}/start/${plan!.action}`)); tell(`${plural(plan!.items.length, "job")} started. You can leave this page. The work goes on.`); show(undefined) } catch (e) { setError(say(e)) } finally { setBusy("") } }
  const named = ACTIONS.find(a => a[0] === plan?.action)
  return <div className="stack">{dirty && <p className="notice">Save your changes first. A run uses the saved settings.</p>}
    <ol className="stActions">{ACTIONS.filter(a => a[0] !== "make" || !s.unchanged).map(([id, name, text]) => <li key={id}><div><strong>{name}</strong><p>{text}</p>{id === "make" && s.ready.length > 0 && <small className="complete">Made: {s.ready.map(m => m.adapter ? `${m.model} with ${m.adapter}` : m.model).join(", ")}</small>}</div><Button variant="secondary" disabled={dirty || !!busy} onClick={() => look(id)}>{busy === id ? <LoaderCircle className="spin" /> : <ListChecks />}Show what would happen</Button></li>)}</ol>
    <div role="status">{told && <p className="complete">{told}</p>}</div>{!plan && <Problem text={error} />}
    <div><h4>Work of this stage</h4>{s.runs.length ? s.runs.map(j => <JobRow key={j.id} job={j} refresh={reload} />) : <p>Nothing was started yet.</p>}</div>
    {plan && named && <Dialog open onOpenChange={v => !v && show(undefined)}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>{named[1]}</DialogTitle><DialogDescription>Read what would happen. It starts only when you press the button at the bottom.</DialogDescription>
      {plan.stops.length > 0 && <div className="stStops" role="alert"><strong>This cannot start yet</strong><ul>{plan.stops.map(x => <li key={x}>{x}</li>)}</ul></div>}
      {plan.items.length > 0 && <><h4>{plan.items.length === 1 ? "One step" : `${plan.items.length} steps, one after another`}{plan.questions > 0 && `. ${plan.items.length === 1 ? "It" : "Each"} asks ${plural(plan.questions, "question")}`}</h4><ol className="stPlanned">{plan.items.map((x, i) => <li key={i}><strong>{x.title}</strong><p>{x.does}</p><p><b>You get:</b> {x.gives}</p><details><summary>Exact settings</summary><dl className="stFacts">{Object.entries(x.values).map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{Array.isArray(v) ? v.join(", ") : String(v)}</dd></div>)}</dl></details></li>)}</ol></>}
      {plan.notes.length > 0 && <><h4>Before you start this</h4><p className="quiet">Things worth knowing about this run before it begins.</p><ul className="plain">{plan.notes.map(n => <li key={n}>{n}</li>)}</ul></>}
      <Problem text={error} /><div className="row"><Button disabled={!!plan.stops.length || !plan.items.length || !!busy} onClick={start}>{busy ? <LoaderCircle className="spin" /> : <Play />}Start now</Button><Button variant="secondary" onClick={() => show(undefined)}>{plan.stops.length ? "Close" : "Not now"}</Button></div></DialogContent></Dialog>}</div>
}

/* Every go at this stage, kept or not. A stage takes several, and the ones that failed are the
   ones worth keeping: they are how somebody later sees that the ground was already covered. */
const OUTCOMES: Record<string, [string, string]> = {
  open: ["Still open", "Tried, and what it did is not settled yet."],
  kept: ["Kept", "It worked, and it stayed in."],
  dropped: ["Dropped", "It did not work, or it was not worth what it cost."],
}

function Tries({ view, stage: s, act }: { view: View; stage: Stage; act: (w: () => Promise<Board>) => Promise<boolean> }) {
  const url = `experiments/${view.experiment.id}/stages/${s.id}/tried`
  const [what, setWhat] = useState(""), [adding, setAdding] = useState(false)
  const tried = s.tried ?? []
  return <section className="stBare">
    <div className="row spread wrap"><h4>What has been tried here
      <Tip title="What has been tried here">
        <p>One line for each go at this stage, whether it worked or not.</p>
        <p>The ones that did not work matter most. Knowing that a setting was already tried, on which model, and what it did, is what stops the same ground being covered twice, and it is what a write-up has to be able to show.</p>
        <p>Write it when you start and fill in what it found afterwards. Nothing here is removed unless you remove it.</p></Tip></h4>
      {!adding && <Button size="sm" variant="secondary" onClick={() => setAdding(true)}><Plus />Write one down</Button>}</div>

    {adding && <div className="stack">
      <Label text="What are you trying?"><input aria-label="What are you trying" autoFocus value={what}
        placeholder="For example: adapter rank 32 instead of 8" onChange={e => setWhat(e.target.value)} /></Label>
      <div className="row"><Button size="sm" disabled={!what.trim()}
        onClick={async () => { if (await act(() => send("POST", url, { what: what.trim() }))) { setWhat(""); setAdding(false) } }}>Add it</Button>
        <Button size="sm" variant="secondary" onClick={() => { setWhat(""); setAdding(false) }}>Cancel</Button></div></div>}

    {!tried.length && !adding && <p className="quiet">Nothing written down yet. The first thing you try here is worth a line, even before you know whether it works.</p>}

    <ol className="runList">{tried.map(a => <li key={a.id}>
      <strong>{a.what}</strong>
      <span className={"tag" + (a.outcome === "kept" ? " f-ready" : a.outcome === "dropped" ? " s-planned" : "")}
        title={OUTCOMES[a.outcome]?.[1]}>{OUTCOMES[a.outcome]?.[0] ?? a.outcome}</span>
      <small>{[a.model, a.pipeline, when(a.at)].filter(Boolean).join(" · ")}</small>
      <label className="grow"><span className="sr-only">What {a.what} found</span>
        <input aria-label={"What " + a.what + " found"} defaultValue={a.found} placeholder="What did it do? Numbers if you have them."
          onBlur={e => e.target.value !== a.found && act(() => send("PATCH", `${url}/${a.id}`, { found: e.target.value }))} /></label>
      <select aria-label={"How " + a.what + " ended"} value={a.outcome}
        onChange={e => act(() => send("PATCH", `${url}/${a.id}`, { outcome: e.target.value }))}>
        {Object.entries(OUTCOMES).map(([id, [name]]) => <option key={id} value={id}>{name}</option>)}</select>
      <Button size="icon-sm" variant="ghost" aria-label={"Remove " + a.what} title="Take this off the record"
        onClick={() => act(() => send("DELETE", `${url}/${a.id}`))}><Trash2 /></Button>
    </li>)}</ol>
  </section>
}

function Result({ view, stage: s, act, done }: { view: View; stage: Stage; act: (w: () => Promise<Board>) => Promise<boolean>; done: (v: View) => void }) {
  const [text, put] = useDraft({ result: s.result, failed: s.failed }), { columns, rows } = s.results, url = `experiments/${view.experiment.id}/stages/${s.id}`
  const finish = async (path: string, body?: unknown) => { if (await act(() => send("POST", `${url}/${path}`, body))) done(await get<View>("experiments/" + view.experiment.id)) }
  return <div className="stack">{columns.length ? rows.length ? <div className="table stTable"><table><caption>Scorecard. A dash means that this test cannot say it.</caption><thead><tr><th scope="col">Measurement</th>{columns.map(c => <th scope="col" key={c.id}>{c.before ? "Compared with: " : ""}{c.name}<small>{c.split === "test" ? "Final test" : "Practice"}: {c.set}. {c.help.length ? "With " + c.help.join(", ") : "The model alone"}. {when(c.created)}{c.draft && ". Draft, the answers are not confirmed"}</small></th>)}<th scope="col">Good enough</th></tr></thead>
      <tbody>{rows.map(r => <tr key={r.id}><th scope="row">{r.name}<small>{ROLES[r.role][0]}. {r.what}</small></th>{r.cells.map((c, i) => <td key={i}>{reads(c?.value, r.unit)}{c?.total != null && c.hits != null && <small>{c.hits} of {c.total}</small>}{c?.ok != null && <small className={c.ok ? "complete" : "failed"}>{c.ok ? "Good enough" : "Not good enough"}</small>}</td>)}<td>{limit(r)}</td></tr>)}</tbody></table></div> : <p className="note">There are tests, but the scorecard is empty. Set it up on step 4.</p> : <p>No finished test yet. Results appear here by themselves.</p>}
    <Tries view={view} stage={s} act={act} />
    <fieldset className="stBare" disabled={!!s.done}><Label text="What did you learn?"><Textarea value={text.result} placeholder="One or two sentences are enough. Say what the numbers mean for your goal." onChange={e => put({ result: e.target.value })} /></Label><Label text="What did not work?" tip="Write it down, so that nobody tries it a second time."><Textarea value={text.failed} onChange={e => put({ failed: e.target.value })} /></Label></fieldset>
    <div className="row wrap">{s.done ? <><Button variant="secondary" onClick={() => finish("reopen")}><Undo2 />Reopen this stage</Button><small>Finished {when(s.done.at)}</small></> : <><Button disabled={!text.result.trim() || s.runs.some(j => live(j.status))} onClick={() => finish("finish", text)}><Check />Finish this stage</Button><small>Locks the settings and keeps a fingerprint of the data and models used.</small></>}</div></div>
}

/* --- The scorecard */

function Scorecard({ view, lines, close, done }: { view: View; lines: Line[]; close: () => void; done: (v: View) => void }) {
  const key = view.experiment.id, [rows, set] = useState<Line[]>(lines), [found, setFound] = useState<{ choices: Measurable[]; proposal: Line[] }>(), [error, setError] = useState(""), [pick, setPick] = useState("")
  useEffect(() => { get<{ choices: Measurable[]; proposal: Line[] }>(`experiments/${key}/scorecard`).then(setFound).catch(e => setError(say(e))) }, [key])
  const change = (i: number, part: Partial<Line>) => set(rows.map((r, n) => n === i ? { ...r, ...part } : r)), unit = (l: Line) => found?.choices.find(c => c.metric === l.metric)?.unit ?? l.unit ?? "percent"
  const groups = [...new Set(found?.choices.map(c => c.group))]
  const add = () => { const c = found?.choices.find(x => x.metric === pick); if (!c) return; let id = c.metric.toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "").slice(0, 40), n = 2; const base = id; while (rows.some(r => r.id === id)) id = `${base}-${n++}`; set([...rows, { id, name: c.name, what: c.what, metric: c.metric, role: "goal", target: null, lower: c.lower }]); setPick("") }
  const save = async () => { setError(""); try { done(await send<View>("PATCH", "experiments/" + key, { scorecard: rows.map(({ unit: _, ...r }) => r) })); close() } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>Scorecard</DialogTitle><DialogDescription>What you measure in every stage and what would be good enough. Decide this before you open the final test.</DialogDescription>
    {view.experiment.plan_lock && <p className="notice">The final test was already opened. You can still change the scorecard, and the report will say that you did.</p>}
    {!rows.length && <div className="stEmpty"><strong>Nothing is measured yet</strong><p>The lab can propose a list from the way your answers are marked and the topics in your questions. You can change every line.</p><div><Button disabled={!found} onClick={() => set(found!.proposal)}>Propose a scorecard</Button></div></div>}
    {rows.map((r, i) => { const u = unit(r), share = u === "percent"; return <fieldset className="lineEdit" key={r.id}><legend>{r.name || "Without a name"}</legend><div className="fields"><Label text="Name"><input value={r.name} maxLength={120} onChange={e => change(i, { name: e.target.value })} /></Label>
        <Label text="What it is for" tip={<ul>{Object.values(ROLES).map(([n, t]) => <li key={n}><b>{n}:</b> {t}</li>)}</ul>}><select value={r.role} onChange={e => change(i, { role: e.target.value as Line["role"] })}>{Object.entries(ROLES).map(([k, [n]]) => <option key={k} value={k}>{n}</option>)}</select></Label>
        <Label text={`Good enough: ${r.lower ? "at most" : "at least"} (${u})`}><input type="number" step="any" min={0} max={share ? 100 : undefined} value={r.target == null ? "" : share ? +(r.target * 100).toFixed(4) : r.target} placeholder="No limit" onChange={e => change(i, { target: e.target.value === "" ? null : share ? +e.target.value / 100 : +e.target.value })} /></Label></div>
      <Label text="In plain words"><input value={r.what} maxLength={600} onChange={e => change(i, { what: e.target.value })} /></Label><div><Button size="sm" variant="ghost" onClick={() => set(rows.filter((_, n) => n !== i))}><Trash2 />Remove {r.name}</Button></div></fieldset> })}
    <div className="row wrap"><select aria-label="Another measurement" value={pick} onChange={e => setPick(e.target.value)}><option value="">Another measurement…</option>{groups.map(g => <optgroup key={g} label={g}>{found!.choices.filter(c => c.group === g).map(c => <option key={c.metric} value={c.metric}>{c.name}: {c.what}</option>)}</optgroup>)}</select><Button size="sm" variant="secondary" disabled={!pick} onClick={add}><Plus />Add it</Button></div>
    <Problem text={error} /><div className="row"><Button disabled={rows.some(r => !r.name.trim())} onClick={save}>Save the scorecard</Button><Button variant="secondary" onClick={close}>Cancel</Button></div></DialogContent></Dialog>
}
