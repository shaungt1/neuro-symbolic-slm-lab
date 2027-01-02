/* The stages of an experiment: a list, and one page for each stage that leads through it step by step.
   What is missing, what would run and what came of it all comes from the lab. This page only shows it and asks. */
import { useEffect, useRef, useState, type ReactNode } from "react"
import { ArrowDown, ArrowLeft, ArrowRight, ArrowUp, Check, CheckCircle2, Circle, Copy, Database, FlaskConical, ListChecks, LoaderCircle, Lock, Pencil, Play, Plus, Ruler, Scale, Trash2, Undo2, Wand2 } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Separator } from "@/components/ui/separator"
import { Switch } from "@/components/ui/switch"
import { Textarea } from "@/components/ui/textarea"
import { useKept, useLab, usePoll } from "./session"
import { Confirm, Label, Problem, Tip, useDraft } from "./parts"
import { Markdown } from "./Markdown"
import { Pick } from "./Pick"
import { StageCapabilities } from "./StageCapabilities"
import { Explains, ROLES, Scorecard, ScorecardList, limit } from "./Scorecard"
import { Control } from "./Pipelines"
import { JobRow } from "./Tests"
import { attachment, get, live, modelsOf, plural, reads, say, send, size, type Board, type Change, type Item, type Line, type Measurable, type Note, type NoteLog, type Stage, type StagePlan, type View, when } from "./types"

const STATES = { planned: "Planned", started: "Started", running: "Running now", tested: "Tested", done: "Finished" }
/* The scores to put on a stage's card: the measures the experiment is judged by, as the newest run
   of this stage measured them. Nothing is worked out here — the value, whether it meets its target
   and the order all come from the lab, so the card and the table inside the stage cannot disagree.
   A stage with no finished run gets nothing rather than a nought, because a nought is a result and
   the absence of one is not. At most three, so a card stays a card. */
function headline(s: Stage) {
  const last = s.results.columns.length - 1
  if (last < 0) return []
  return s.results.rows.filter(r => r.role === "goal").map(r => {
    const c = r.cells[last]
    return c && c.value != null ? { name: r.name, value: reads(c.value, r.unit), ok: c.ok } : null
  }).filter(x => x !== null).slice(0, 3)
}

// A radio group has to have a value, so "nothing chosen" needs a word of its own.
const NONE = "none-of-them"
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
  /* One press makes the next stage, calls it Stage N and opens it. The kind of stage is chosen
     inside it, where the choice can be seen and changed, rather than in a dialog in front of it. */
  async function newStage() {
    setTrouble(""); add(true)
    try {
      const b = await send<Board & { added: string }>("POST", `experiments/${key}/stages`, { start: "empty" })
      set(b); choose(b.added); done(await get<View>("experiments/" + key))
    } catch (e) { setTrouble(say(e)) } finally { add(false) }
  }
  if (!board) return <section>{error ? <><Problem text={"The stages could not be read. " + error} /><div><Button size="sm" variant="secondary" onClick={read}>Try again</Button></div></> : <p role="status"><LoaderCircle className="spin stInline" /> Reading the stages…</p>}</section>
  const one = board.stages.find(s => s.id === at)
  if (one) return <StagePage key={one.id} view={view} board={board} stage={one} set={set} reload={read} back={() => choose("")} go={choose} open={open} done={done} edit={() => edit(true)}>{card && <Scorecard view={view} lines={board.scorecard} close={() => edit(false)} done={v => { done(v); read() }} />}</StagePage>
  return <><section><div className="row spread wrap"><div><h3><FlaskConical />Stages of this experiment<Tip title="Stages of this experiment">
    <p>An experiment is done in steps, in order. A stage says which model it starts from, what is done to that model or that nothing is, which questions it has to answer, and what it is compared against.</p>
    <p>Work down the list. Each stage shows the next thing it needs, and keeps every go at it, kept or dropped, so nobody covers the same ground twice.</p>
    <p>Finishing a stage locks its settings and keeps a fingerprint of the data and models it used, so a result can always be traced back to exactly what produced it.</p></Tip></h3><p>One stage is one step of the work. It says which model it starts from, what is done to that model, which questions it has to answer and what came of it. Do them from top to bottom.</p></div>{board.stages.length > 0 && <Button disabled={adding} onClick={newStage}><Plus />Add stage {board.stages.length + 1}</Button>}</div><Problem text={trouble} />
      {!board.stages.length ? <div className="stEmpty"><strong>There is no stage yet</strong><p>Stage 1 of most experiments measures one model exactly as it is, changing nothing about it. That is what every later stage is held against: without it you can show that a model scored well, but not that anything you did caused it.</p><div><Button disabled={adding} onClick={newStage}><Plus />Add stage 1</Button></div></div> :
        <ol className="stageList">{board.stages.map((s, i) => { const next = s.steps.find(x => !x.done), filled = s.steps.filter(x => x.done).length; return <li key={s.id}><button className="stageCard" onClick={() => choose(s.id)}><span className="stNum">{i + 1}</span><span className="grow"><strong>{s.name}</strong><span>{s.goal || "No objective written yet. Open this stage and say what it is for."}</span>
          {/* What a person wants from a list of stages is how far each one got and what it scored.
              Both are derived: the steps the stage has filled in, and the newest run of the
              measures the experiment is judged by. Never a tick somebody has to remember to set. */}
          <span className="stScores">{headline(s).map(h => <Badge key={h.name} variant="outline" className={h.ok === null ? "" : h.ok ? "met" : "missed"}>{h.name} {h.value}</Badge>)}</span>
          <small>{s.done ? s.result : next ? `Step ${filled + 1} of ${s.steps.length}: ${next.name}. ${next.why}` : "Every step is filled in."}</small></span>
          <span className="stWhere"><span className={"tag at-" + s.state}>{STATES[s.state]}</span><Progress value={Math.round(filled / Math.max(1, s.steps.length) * 100)} aria-label={`${filled} of ${s.steps.length} steps of ${s.name} are filled in`} /></span><ArrowRight aria-hidden /></button>
          <div className="row"><Button size="icon-sm" variant="ghost" disabled={i === 0} aria-label={`Move ${s.name} up`} title="Move up" onClick={() => act(() => send("POST", `experiments/${key}/stages/${s.id}/move`, { by: -1 }))}><ArrowUp /></Button><Button size="icon-sm" variant="ghost" disabled={i === board.stages.length - 1} aria-label={`Move ${s.name} down`} title="Move down" onClick={() => act(() => send("POST", `experiments/${key}/stages/${s.id}/move`, { by: 1 }))}><ArrowDown /></Button>
            <Button size="icon-sm" variant="ghost" aria-label={`Copy ${s.name}`} title="Copy this stage with its settings, without its results" onClick={() => act(() => send("POST", `experiments/${key}/stages`, { copy_of: s.id }))}><Copy /></Button><Button size="icon-sm" variant="ghost" disabled={!!s.done} aria-label={`Remove ${s.name}`} title={s.done ? "Finished. Open it and reopen it first" : "Remove"} onClick={() => ask(s)}><Trash2 /></Button></div></li> })}</ol>}</section>
    <section><div className="row spread wrap"><div><h3><Ruler />What every stage measures<Tip title="What every stage measures">
      <p>One list of measurements, used by every stage, which is what lets one stage be held against another.</p>
      <p>It is read and changed on the Measurements tab, where each line also explains how its number is worked out and where it misleads. It is not repeated here: the same list in two places is the same list until one of them is forgotten.</p></Tip></h3>
      <p>{board.scorecard.length
        ? `${plural(board.scorecard.length, "measurement")}, the same in every stage. ${board.scorecard.filter(l => l.role === "goal").length} of them decide whether this experiment worked.`
        : "Nothing is measured yet. Until something is, a stage can be run but its result cannot be judged."}</p></div>
      <Button size="sm" variant="secondary" onClick={() => open("measures")}><Ruler />{board.scorecard.length ? "Open Measurements to change it" : "Open Measurements to set it up"}</Button></div>
      {board.scorecard.length > 0 && <ScorecardList lines={board.scorecard} />}</section>
    {asking && <Confirm title={`Remove the stage ${asking.name}?`} text="Its settings and notes are removed. Models, adapters and tests that it made stay in the experiment." action="Remove the stage" onClose={() => ask(undefined)} onDone={() => act(() => send("DELETE", `experiments/${key}/stages/${asking.id}`))} />}</>
}


/* --- One stage, step by step */

type Draft = Pick<Stage, "name" | "goal" | "constraints" | "rules" | "instructions" | "models" | "compare" | "unchanged" | "changes" | "precision" | "capabilities" | "practice" | "final">
const drafted = (s: Stage): Draft => ({ name: s.name, goal: s.goal, constraints: s.constraints ?? [], rules: s.rules ?? [], instructions: s.instructions ?? "", models: s.models, compare: s.compare, unchanged: s.unchanged, changes: s.changes, precision: s.precision, capabilities: s.capabilities, practice: s.practice, final: s.final })

/* What has been written about this stage, wherever it was written. A note points itself at a
   stage from the Notes tab; this is where that points to. Writing one here saves the walk. */
function StageNotes({ view, stage }: { view: View; stage: Stage }) {
  const key = view.experiment.id, at = attachment("stage", stage.id)
  const [log, setLog] = useState<Note[]>(), [text, setText] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState("")
  // An answer without a record in it leaves the list empty rather than breaking the stage page.
  const read = () => get<NoteLog>(`experiments/${key}/notes`).then(x => setLog((x?.entries ?? []).filter(n => n.about.includes(at)))).catch(e => setError(say(e)))
  useEffect(() => { read() }, [key, stage.id])
  const add = async () => {
    setBusy(true); setError("")
    try { await send("POST", `experiments/${key}/notes`, { text: text.trim(), about: [at] }); setText(""); await read() }
    catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
  return <section><div className="row spread wrap"><div><h4>Notes about this stage<Tip title="Notes about this stage">
    <p>Every note written about this stage, wherever it was written: here, or on the Notes tab by pointing a note at this stage. They are the same record seen from two places, so the two cannot drift apart.</p>
    <p>A note keeps the day it was written and is never changed by the lab. Use it for what you tried and what you made of it, while you still remember; the result box on the last step is for the conclusion of the whole stage.</p></Tip></h4>
    <p>What has been written about this stage as the work went on.</p></div></div>
    <Problem text={error} />
    {log === undefined ? <p role="status">Reading the notes…</p>
      : log.length === 0 ? <p className="quiet">Nothing written about this stage yet.</p>
        : <ul className="plain ovNotes">{log.map(n => <li key={n.id}><small>{when(n.at)}{n.by && ` · ${n.by}`}</small><Markdown text={n.text} /></li>)}</ul>}
    <div className="row wrap"><Input aria-label="A note about this stage" placeholder="What you tried here, and what came of it" value={text}
      onChange={e => setText(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && text.trim()) add() }} />
      <Button size="sm" variant="secondary" disabled={!text.trim() || busy} onClick={add}><Plus />Add a note</Button></div></section>
}

/* Everything this stage has produced and everything it is waiting for, on every step.

   It used to take opening step five to see what a stage had run and step six to see what it
   measured, so the one question somebody has about a stage they come back to — what came of it —
   was the hardest one to answer. All of it is derived from the stage; nothing here is a tick. */
function WhatCameOfIt({ stage: s, open }: { stage: Stage; open: (tab: string) => void }) {
  const live = s.runs.filter(j => j.status === "running" || j.status === "queued")
  const tests = s.results.columns.length, scored = headline(s)
  const nothing = !s.ready.length && !s.runs.length && !tests && !s.tried.length
  return <section className="stMade"><div className="row spread wrap"><div><h4>What came of this stage<Tip title="What came of this stage">
    <p>Everything this stage has produced, worked out from the stage itself: the models it made, the work it has run, the tests it has finished and every go at it that was written down.</p>
    <p>Nothing here is marked by hand. A stage that has produced nothing says so, which is a fact about the stage and not a gap in the page.</p></Tip></h4>
    <p>The models it made, the work it ran, and what it measured. All of it read from the stage.</p></div></div>
    {nothing ? <p className="quiet">Nothing yet. This stage has not been run, so it has made nothing and measured nothing.</p>
      : <dl className="stFacts">
        {s.ready.length > 0 && <div><dt>Models it made</dt><dd>{s.ready.map(m => m.adapter ? `${m.model} with ${m.adapter}` : m.model).join(", ")}</dd></div>}
        {s.runs.length > 0 && <div><dt>Work it has run</dt><dd>{plural(s.runs.length, "job")}{live.length > 0 && `, ${live.length} running now`}</dd></div>}
        {tests > 0 && <div><dt>Tests it has finished</dt><dd>{plural(tests, "test")}</dd></div>}
        {scored.length > 0 && <div><dt>What it scored</dt><dd>{scored.map(h => `${h.name} ${h.value}`).join(" · ")}</dd></div>}
        {s.tried.length > 0 && <div><dt>Goes written down</dt><dd>{plural(s.tried.length, "attempt")}, {s.tried.filter(a => a.outcome === "dropped").length} dropped</dd></div>}
        {s.waiting.length > 0 && <div><dt>Waiting for</dt><dd>{s.waiting.join(", ")}</dd></div>}
      </dl>}
    {tests > 0 && <div className="row"><Button size="sm" variant="ghost" onClick={() => open("measures")}><Ruler />See these numbers beside every other run</Button></div>}
  </section>
}

function StagePage({ view, board, stage: s, set, reload, back, go, open, done, edit, children }: { view: View; board: Board; stage: Stage; set: (b: Board) => void; reload: () => void; back: () => void; go: (id: string) => void; open: (tab: string) => void; done: (v: View) => void; edit: () => void; children: ReactNode }) {
  const key = view.experiment.id, url = `experiments/${key}/stages/${s.id}`, index = board.stages.indexOf(s)
  const [d, put, dirty, undo] = useDraft<Draft>(drafted(s)), [step, setStep] = useKept(`${key}.${s.id}.step`, "goal"), [error, setError] = useState(""), [busy, setBusy] = useState(false), [leaving, leave] = useState<() => void>()
  const head = useRef<HTMLHeadingElement>(null), at = Math.max(0, s.steps.findIndex(x => x.id === step)), locked = !!s.done
  const move = (id: string) => { setStep(id); setTimeout(() => head.current?.focus(), 0) }
  const act = async (work: () => Promise<Board>) => { setError(""); setBusy(true); try { set(await work()); return true } catch (e) { setError(say(e)); return false } finally { setBusy(false) } }
  const save = () => dirty ? act(() => send("PATCH", url, d)) : Promise.resolve(true)
  const away = (work: () => void) => dirty ? leave(() => work) : work()
  const shown = { goal: <Purpose d={d} put={put} board={board} stage={s} />, model: <Start d={d} put={put} view={view} open={open} />, change: <What d={d} put={put} view={view} board={board} open={open} stage={s} done={done} />, data: <Questions d={d} put={put} view={view} board={board} open={open} edit={edit} />, run: <Run view={view} stage={s} dirty={dirty} set={set} reload={reload} />, result: <Result view={view} stage={s} act={act} done={done} /> }[step] ?? null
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
    <WhatCameOfIt stage={s} open={open} />
    <StageNotes view={view} stage={s} />
    {leaving && <Confirm title="Leave without saving?" text="This stage has changes that are not saved. They are lost when you leave." action="Leave without saving" onClose={() => leave(undefined)} onDone={leaving} />}{children}</>
}

type Part = { d: Draft; put: (p: Partial<Draft>) => void }

/* Lines of free text the owner writes about one stage: what it has to work inside, and the
   rules it holds itself to. The same shape as the experiment's own, one step further down. */
function Lines({ title, lead, icon, placeholder, empty, rows, onChange }: {
  title: string; lead: string; icon: ReactNode; placeholder: string; empty: string
  rows: Item[]; onChange: (rows: Item[]) => void
}) {
  const put = (i: number, part: Partial<Item>) => onChange(rows.map((r, n) => n === i ? { ...r, ...part } : r))
  return <div className="sgLines"><div className="row spread wrap"><h4>{icon}{title}</h4>
    <Button type="button" size="sm" variant="secondary" onClick={() => onChange([...rows, { name: "", note: "" }])}><Plus />Add one</Button></div>
    <p className="quiet">{lead}</p>
    {!rows.length ? <p className="quiet">{empty}</p>
      : <ul className="plain sgLineList">{rows.map((r, i) => <li key={i}>
        <div className="sgLineFields">
          <Label text="In a few words"><Input value={r.name} placeholder={placeholder} onChange={e => put(i, { name: e.target.value })} /></Label>
          <Label text="What it means for this stage" wide><Textarea value={r.note} onChange={e => put(i, { note: e.target.value })} /></Label></div>
        <Button type="button" size="icon-sm" variant="ghost" title={"Delete " + (r.name || "this line")} aria-label={"Delete " + (r.name || "this line")}
          onClick={() => onChange(rows.filter((_, n) => n !== i))}><Trash2 /></Button></li>)}</ul>}
  </div>
}

/* Step one. What this stage is for, before anything is chosen to do it with: its name, what it
   should tell you by the end, what it cannot change, the rules it keeps, and which earlier
   stage its result is read against. */
function Purpose({ d, put, board, stage }: Part & { board: Board; stage: Stage }) {
  const kind = (k: Board["starts"][number]) => put({ name: d.name, goal: k.goal || d.goal, unchanged: k.id === "baseline" || k.id === "help", changes: k.id === "baseline" || k.id === "help" ? [] : d.changes })
  return <div className="stack">
    <div className="fields">
      <Label text="Name of this stage" tip="It is called Stage 1, Stage 2 and so on until you give it a name. Name it for what it does, so the list of stages reads as the plan of the experiment.">
        <Input value={d.name} maxLength={120} onChange={e => put({ name: e.target.value })} /></Label>
      <Label text="Which earlier stage is its result read against?" tip="The scorecard then shows that stage's final test beside this one, question by question. It is usually the stage where the model was measured with nothing done to it.">
        <Pick value={d.compare ?? ""} onChange={e => put({ compare: e.target.value || null })} aria-label="Which earlier stage is its result read against?">
          <option value="">Nothing. This stage is the starting point</option>
          {board.stages.filter(s => s.id !== stage.id).map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</Pick></Label>
    </div>
    <Label text="What do you want to know by the end of this stage?" wide
      tip="The objective of this one step, not of the whole experiment. Write it so that the result could answer it: a sentence you could be wrong about is an objective, and one you could not is a description.">
      <Textarea className="tall" value={d.goal} placeholder="For example: does training on our own examples raise the share of fully right answers without approving more people who should have been refused?" onChange={e => put({ goal: e.target.value })} /></Label>

    {board.starts.length > 0 && <details className="sgKinds"><summary><Wand2 className="stInline" aria-hidden /> Fill this in from a common kind of stage</summary>
      <p className="quiet">Each of these writes an objective and sets whether the model itself is changed. Everything it writes can be changed afterwards, and nothing runs.</p>
      <div className="stChoices">{board.starts.filter(k => k.id !== "empty").map(k => <button type="button" key={k.id} onClick={() => kind(k)}><strong>{k.name}</strong><span>{k.text}</span></button>)}</div></details>}

    <Separator />
    <Lines icon={<Lock className="stInline" aria-hidden />} title="What this stage has to work inside" rows={d.constraints ?? []} onChange={constraints => put({ constraints })}
      lead="Anything this one step cannot change: the card it has to fit on, the data it is allowed to use, how long it may take. The limits of the whole experiment are on the Overview; these are the ones that apply here only."
      placeholder="Must fit in 24 GB"
      empty="Nothing written down yet. Whoever reads this result later has no other way of knowing what you were working inside." />
    <Lines icon={<Scale className="stInline" aria-hidden />} title="Rules this stage keeps" rows={d.rules ?? []} onChange={rules => put({ rules })}
      lead="What you hold yourself to while you run it, so that the result means what it says: the final test opened once and not before the end, no training on questions it will be scored on, one thing changed at a time."
      placeholder="Open the final test once only"
      empty="No rules written down yet. The rules are what separate a measurement from a demonstration, and they are worth stating even when they seem obvious." />
  </div>
}

/* Step two. Which model this stage starts from. The two kinds are kept apart on purpose: a
   model the experiment was given is read and never altered, while a model an earlier stage
   produced carries everything that was done to it, and reading a result means knowing which
   of the two you are looking at. */
function Start({ d, put, view, open }: Part & { view: View; open: (tab: string) => void }) {
  const { models } = useLab(), mine = modelsOf(view, models)
  const core = mine.filter(m => !m.experiment), made = mine.filter(m => m.experiment)
  const group = (rows: typeof mine, title: string, lead: string) => rows.length > 0 && <fieldset className="stPicks" key={title}><legend>{title}</legend><p>{lead}</p>
    {rows.map(m => <label key={m.id} className={"stPick" + (d.models.includes(m.id) ? " on" : "")}>
      <Checkbox checked={d.models.includes(m.id)} onCheckedChange={() => put({ models: flip(d.models, m.id) })} />
      <span><strong>{m.name}</strong>
        <small>{m.experiment ? `Made in ${m.experiment}${m.parent ? " from " + m.parent : ""}${m.method ? " by " + m.method : ""}` : "Read only. Anything done to it makes a copy and leaves this one alone"} · {size(m.bytes)}</small>
        {!m.ready && <small className="note">Not on this computer yet. It is fetched before the stage runs.</small>}</span></label>)}</fieldset>
  return <div className="stack">
    <p>One model to a stage is the usual way, because then whatever the result shows belongs to that model. Choosing more than one does the same work to each of them and scores them side by side, which is worth doing only when the comparison between them is the point of the stage.</p>
    {!mine.length
      ? <div className="stEmpty"><strong>This experiment has no model yet</strong><p>A stage has nothing to work on until the experiment has been given at least one model. Models are chosen on the Models tab, and an original is only ever read.</p><div><Button onClick={() => open("models")}>Open the models</Button></div></div>
      : <>{group(core, "Models this experiment started from", "Given to the experiment and never changed by it. Anything done to one of these makes a copy that belongs to this experiment.")}
        {group(made, "Models made in an experiment", "Produced by an earlier stage. Each one carries everything that was done to it, which is what makes it worth testing on its own.")}
        {!made.length && <p className="quiet">No stage has produced a model yet, so there is nothing here but the models this experiment started from.</p>}
        {/* Several models in one stage is a comparison, and a fair one as long as everything else
            about the stage is the same for all of them. What it is not is one result: there is no
            single number for a stage that ran three models, and reading one out of three is the
            mistake this says out loud rather than forbids. */}
        {d.models.length > 1 && <p className="notice">This stage runs {plural(d.models.length, "model")} over the same questions, with the same settings. That is a comparison between them, not one result: every measurement on the scorecard is taken once for each model, and the stage has no single score. To measure what a change did to one model, give that model a stage of its own and hold it against the stage before it.</p>}
        <div className="row wrap">{d.models.length > 1 && <Badge variant="secondary">{plural(d.models.length, "model")} compared in this stage</Badge>}
          <Button size="sm" variant="secondary" onClick={() => open("models")}>Give this experiment other models</Button></div></>}
  </div>
}

function What({ d, put, view, board, open, stage, done }: Part & { view: View; board: Board; open: (tab: string) => void; stage: Stage; done: (v: View) => void }) {
  const { catalog, models } = useLab(), [adding, add] = useState(false), known = catalog?.pipelines ?? []
  /* A stage that uses none should not be shown every capability the experiment owns. The
     switch starts on only when this stage already uses one. */
  const [wanted, want] = useState(d.capabilities.length > 0)
  const change = (i: number, part: Partial<Change>) => put({ changes: d.changes.map((c, n) => n === i ? { ...c, ...part } : c) })
  const step = (i: number, by: number) => { const l = [...d.changes]; l.splice(i + by, 0, l.splice(i, 1)[0]); put({ changes: l }) }
  const first = models.find(m => m.id === d.models[0])
  return <div className="stack"><fieldset className="stPicks"><legend>Is the model itself changed?</legend>
    <RadioGroup className="stPicks two" aria-label="Is the model itself changed?" value={d.unchanged ? "as-it-is" : "a-changed-copy"}
      onValueChange={v => put(v === "as-it-is" ? { unchanged: true, changes: [] } : { unchanged: false })}>
    <label className={"stPick" + (d.unchanged ? " on" : "")}><RadioGroupItem value="as-it-is" /><span><strong>No, test it as it is</strong><small>For a starting point, or to see what help around the model adds.</small></span></label>
    <label className={"stPick" + (!d.unchanged ? " on" : "")}><RadioGroupItem value="a-changed-copy" /><span><strong>Yes, make a changed copy</strong><small>Train it, remove parts, or make it smaller. The original stays as it is.</small></span></label></RadioGroup></fieldset>
    {!d.unchanged && <div className="stack"><h4>What is done, in this order</h4>{!d.changes.length && <p>Nothing chosen yet.</p>}
      {d.changes.map((c, i) => { const p = known.find(x => x.id === c.pipeline); if (!p) return <p className="failed" key={i}>{c.pipeline} is not available in this lab.</p>
        const fields = p.fields.filter(f => !MINE.includes(f.name)), basic = fields.filter(f => !f.advanced), more = fields.filter(f => f.advanced), reason = p.fields.find(f => f.name === "reason")
        const control = (f: typeof fields[0]) => <Control key={f.name} f={f} values={{ ...c.values, model: d.models[0] }} view={view} set={v => change(i, { values: { ...c.values, [f.name]: v } })} upload={() => open("data")} />
        return <div className="changeCard" key={i}><div className="row spread wrap"><h4><span className="stNum">{i + 1}</span>{p.name}</h4><div className="row"><Button size="icon-sm" variant="ghost" disabled={i === 0} aria-label={`Do ${p.name} earlier`} title="Earlier" onClick={() => step(i, -1)}><ArrowUp /></Button><Button size="icon-sm" variant="ghost" disabled={i === d.changes.length - 1} aria-label={`Do ${p.name} later`} title="Later" onClick={() => step(i, 1)}><ArrowDown /></Button><Button size="icon-sm" variant="ghost" aria-label={`Remove ${p.name}`} title="Remove" onClick={() => put({ changes: d.changes.filter((_, n) => n !== i) })}><Trash2 /></Button></div></div>
          <p>{p.summary}</p><dl className="stFacts"><div><dt>What happens</dt><dd>{p.steps}</dd></div><div><dt>What you get</dt><dd>{p.makes}</dd></div></dl>
          {basic.length > 0 && <div className="fields">{basic.map(control)}</div>}{more.length > 0 && <details><summary>More settings ({more.length}). The normal values are filled in</summary><div className="fields">{more.map(control)}</div></details>}
          <Label text={"Why you do this" + (reason?.required ? " (needed)" : "")} tip="Kept with the new model, so that anyone can see later why it exists."><Input value={c.why} maxLength={600} onChange={e => change(i, { why: e.target.value })} /></Label></div> })}
      <div><Button size="sm" variant="secondary" onClick={() => add(true)}><Plus />{d.changes.length ? "Add another step" : "Choose what is done"}</Button></div></div>}
    <Separator />
    <div className="sgCaps"><h4>What is put around the model</h4>
      <p className="quiet">Capabilities of this experiment that supply facts, shape the answer or check it afterwards. The weights are untouched, so each one can be switched on and off by itself. Drag one in, or press its plus. The model is always asked <b>alone</b> as well, so the score shows what the capability added rather than what the pair of them managed together.</p>
      {/* The switch sits above what it shows and hides, so it stays under the pointer when it
          is pressed instead of being pushed down the page by the cards it just revealed. */}
      <label className="row toggle"><Switch aria-label="Put capabilities around the model in this stage" checked={wanted} onCheckedChange={v => { want(v); if (!v) put({ capabilities: [] }) }} />
        <span><strong>Put capabilities around the model in this stage</strong><small>Off, the model is asked on its own and nothing is added to the question. Turning it off again takes every capability out of this stage.</small></span></label>
      {!wanted ? <p className="quiet">This stage uses none, so the model is asked exactly as it is. That is what a stage measuring a model on its own should do. Turn the switch on to put something around it.</p>
        : <StageCapabilities view={view} stage={stage} value={d.capabilities} onChange={capabilities => put({ capabilities })} done={done} open={open}
            changes={d.changes} useTraining={change => put({ unchanged: false, changes: [...d.changes, change] })} />}</div>
    <Label text="How the model is loaded for the tests" tip="A smaller form needs less memory and may answer slightly worse. A copy that is already compressed keeps its own form."><Pick value={d.precision} onChange={e => put({ precision: e.target.value })}><option value="bf16">Full quality (16 bit)</option><option value="int8">Half the memory (8 bit)</option><option value="nf4">A quarter of the memory (4 bit)</option></Pick></Label>
    {adding && <Dialog open onOpenChange={add}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>What is done to the model?</DialogTitle><DialogDescription>Choose one. You fill in its settings next. Nothing starts now.</DialogDescription>
      {(["Train", "Shrink"] as const).map(g => <div key={g}><h4>{g === "Train" ? "Teach it something" : "Make it smaller or remove parts"}</h4><div className="stChoices">{known.filter(p => p.group === g && board.changes.includes(p.id)).map(p => { const no = first && p.needs && !d.changes.length && !first.can.includes(p.needs); return <button key={p.id} disabled={!!no} onClick={() => { put({ changes: [...d.changes, { pipeline: p.id, values: {}, why: "" }] }); add(false) }}><strong>{p.name}</strong><span>{p.summary}</span><small>{no ? `Not possible with ${first.name}. ${first.cannot?.[p.needs!] ?? ""}` : "Gives: " + p.makes}</small></button> })}</div></div>)}</DialogContent></Dialog>}</div>
}

/* What each split of questions is for, said on the page. "Test cases" on its own tells a
   reader nothing: every set in the lab is test cases of some sort, and which sort decides
   whether a score from it may be reported at all. */
const SPLITS: Record<string, string> = {
  development: "For working with. Read the answers, learn from the mistakes, change things and ask again.",
  demo: "A handful to look at by hand, to see what the answers actually look like.",
  calibration: "For settling the instruction and the marking before anything is measured.",
  test: "Held back. A model must never be trained or tuned on these, or its score means nothing.",
}

function Questions({ d, put, view, board, open, edit }: Part & { view: View; board: Board; open: (tab: string) => void; edit: () => void }) {
  const sets = view.experiment.resources.filter(r => r.kind === "questions")
  const describe = (r: typeof sets[number]) => [
    plural(r.count ?? 0, "question"),
    r.split ? SPLITS[r.split] ?? r.split : "No kind set, so the lab cannot tell what it may be used for",
    r.reviewed_by ? "answers confirmed by " + r.reviewed_by : "answers not confirmed by anybody yet",
  ].join(" · ") + (r.note ? " · " + r.note : "")
  /* One question set of this kind, or none. The kit's radio group carries the arrow keys, the
     single tab stop and the group's own name for a screen reader; a row of bare radios carried
     none of that and had to be given each of them by hand. NONE stands for "asks nothing of this
     kind", because a radio group needs a value and an empty string is not one. */
  const pick = (field: "practice" | "final", title: string, text: string, fit: typeof sets) => <fieldset className="stPicks"><legend>{title}</legend><p>{text}</p>
    <RadioGroup className="stPicks" aria-label={title} value={d[field] || NONE} onValueChange={v => put({ [field]: v === NONE ? null : v })}>
    <label className={"stPick" + (!d[field] ? " on" : "")}><RadioGroupItem value={NONE} /><span><strong>None</strong><small>This stage asks nothing of this kind.</small></span></label>
    {fit.map(r => <label key={r.id} className={"stPick" + (d[field] === r.id ? " on" : "")}><RadioGroupItem value={r.id} /><span><strong>{r.name}</strong><small>{describe(r)}</small></span></label>)}
    </RadioGroup>
    {!fit.length && <p className="note">This experiment has no question set of that kind. Add one on the Data tab and say which kind it is.</p>}</fieldset>
  return <div className="stack">
    {pick("practice", "Questions to work with", "Asked as often as you like while you work on this stage. You may read the answers and change what you are doing because of them, which is exactly why a score from these may never be reported as the result.", sets.filter(r => r.split !== "test"))}
    {pick("final", "The final test", "Opened once, at the end, when the stage is finished being worked on. Nothing in this set may have been used to train or tune anything the stage produced.", sets.filter(r => r.split === "test"))}
    <div><Button size="sm" variant="secondary" onClick={() => open("data")}><Database />Open the data of this experiment</Button></div>

    <Separator />
    <Label text="Anything extra said to the model in this stage only" wide
      tip="Added after the instruction the whole experiment sends, which is on the Data tab. Leave it empty unless the stage is about the wording: two stages that say different things to the model are not measuring the same question, so whatever is written here is recorded with the result and shown beside the score.">
      <Textarea value={d.instructions ?? ""} placeholder="Usually empty. Every stage asking the same thing is what makes two stages comparable." onChange={e => put({ instructions: e.target.value })} /></Label>
    {(d.instructions ?? "").trim() !== "" && <p className="notice">This stage says something to the model that the others do not. Its result is still worth having, but it does not compare cleanly with a stage that asks the plain question.</p>}

    <Separator />
    <div><div className="row spread wrap"><h4>What is measured</h4><Button size="sm" variant="secondary" onClick={edit}><Pencil />{board.scorecard.length ? "Change what is measured" : "Choose what is measured"}</Button></div>
      <p className="quiet">The same measurements are taken in every stage of this experiment, which is what lets one stage be held against another. Change them here and they change everywhere.</p>
      {board.scorecard.length
        ? <ScorecardList lines={board.scorecard} />
        : <p className="note">Nothing is measured yet, and the final test cannot be opened until something is. Press the button above: the lab can propose a list that fits the kind of answers this experiment asks for.</p>}</div></div>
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
      <Label text="What are you trying?"><Input aria-label="What are you trying" autoFocus value={what}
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
        <Input aria-label={"What " + a.what + " found"} defaultValue={a.found} placeholder="What did it do? Numbers if you have them."
          onBlur={e => e.target.value !== a.found && act(() => send("PATCH", `${url}/${a.id}`, { found: e.target.value }))} /></label>
      <Pick aria-label={"How " + a.what + " ended"} value={a.outcome}
        onChange={e => act(() => send("PATCH", `${url}/${a.id}`, { outcome: e.target.value }))}>
        {Object.entries(OUTCOMES).map(([id, [name]]) => <option key={id} value={id}>{name}</option>)}</Pick>
      <Button size="icon-sm" variant="ghost" aria-label={"Remove " + a.what} title="Take this off the record"
        onClick={() => act(() => send("DELETE", `${url}/${a.id}`))}><Trash2 /></Button>
    </li>)}</ol>
  </section>
}

function Result({ view, stage: s, act, done }: { view: View; stage: Stage; act: (w: () => Promise<Board>) => Promise<boolean>; done: (v: View) => void }) {
  const [text, put] = useDraft({ result: s.result, failed: s.failed }), { columns, rows } = s.results, url = `experiments/${view.experiment.id}/stages/${s.id}`
  const finish = async (path: string, body?: unknown) => { if (await act(() => send("POST", `${url}/${path}`, body))) done(await get<View>("experiments/" + view.experiment.id)) }
  return <div className="stack">{columns.length ? rows.length ? <div className="table stTable"><table><caption>Scorecard. A dash means that this test cannot say it.</caption><thead><tr><th scope="col">Measurement</th>{columns.map(c => <th scope="col" key={c.id}>{c.before ? "Compared with: " : ""}{c.name}<small>{c.split === "test" ? "Final test" : "Practice"}: {c.set}. {c.help.length ? "With " + c.help.join(", ") : "The model alone"}. {when(c.created)}{c.draft && ". Draft, the answers are not confirmed"}</small></th>)}<th scope="col">Good enough</th></tr></thead>
      <tbody>{rows.map(r => <tr key={r.id}><th scope="row">{r.name}<Explains card={r.card} name={r.name} /><small>{ROLES[r.role][0]}. {r.what}</small></th>{r.cells.map((c, i) => <td key={i}>{reads(c?.value, r.unit)}{c?.total != null && c.hits != null && <small>{c.hits} of {c.total}</small>}{c?.ok != null && <small className={c.ok ? "complete" : "failed"}>{c.ok ? "Good enough" : "Not good enough"}</small>}</td>)}<td>{limit(r)}</td></tr>)}</tbody></table></div> : <p className="note">There are tests, but the scorecard is empty. Set it up on step 4.</p> : <p>No finished test yet. Results appear here by themselves.</p>}
    <Tries view={view} stage={s} act={act} />
    <fieldset className="stBare" disabled={!!s.done}><Label text="What did you learn?"><Textarea value={text.result} placeholder="One or two sentences are enough. Say what the numbers mean for what this stage set out to do." onChange={e => put({ result: e.target.value })} /></Label><Label text="What did not work?" tip="Write it down, so that nobody tries it a second time."><Textarea value={text.failed} onChange={e => put({ failed: e.target.value })} /></Label></fieldset>
    <div className="row wrap">{s.done ? <><Button variant="secondary" onClick={() => finish("reopen")}><Undo2 />Reopen this stage</Button><small>Finished {when(s.done.at)}</small></> : <><Button disabled={!text.result.trim() || s.runs.some(j => live(j.status))} onClick={() => finish("finish", text)}><Check />Finish this stage</Button><small>Locks the settings and keeps a fingerprint of the data and models used.</small></>}</div></div>
}

