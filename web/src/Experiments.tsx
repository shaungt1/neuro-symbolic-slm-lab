import { useEffect, useState, type ReactNode } from "react"
import { ArrowDown, ArrowRight, BookCheck, Bot, Boxes, Download, Eye, FileText, Gauge, Layers3, ListChecks, Lock, MessageSquareText, NotebookPen, Pencil, Plus, Route, Scale, Send, Sparkles, Target, Trash2, Wrench, X } from "lucide-react"
import { Badge } from "@/components/ui/badge"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Progress } from "@/components/ui/progress"
import { Separator } from "@/components/ui/separator"
import { Switch } from "@/components/ui/switch"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { BringItOver } from "./Again"
import { Pick } from "./Pick"
import { useKept, useLab } from "./session"
import { Confirm, CopyButton, Label, ListInput, Problem, Tip, useDraft, Safe } from "./parts"
import { DataTab, DocumentsTab, Review } from "./Files"
import { Markdown } from "./Markdown"
import { Tests } from "./Tests"
import { looks } from "./Home"
import { Planned } from "./Wizard"
import { CapabilitiesTab } from "./Capabilities"
import { StagesTab, StageStrip } from "./Stages"
import { ScriptsTab } from "./Scripts"
import { MeasuresTab } from "./Measures"
import { ToolsTab } from "./Tools"
import { HistoryTab } from "./History"
import { attached, attachment, display, get, plural, say, send, size, type Capability, type CapabilityKind, type Experiment, type Held, type Item, type Kinds, type Note, type NoteLog, type Payload, type Run, type Summary, type Turn, type View, when } from "./types"

/* The four things a person comes to an experiment to do, and what sits under each.

   There were thirteen tabs in one row. They did not fit: the row scrolls sideways with its
   scrollbar hidden, so on a laptop the last few were off the edge of the screen with nothing on the
   page to say they existed. Thirteen equal choices is also not how anybody thinks about an
   experiment. These four are: what it is trying to prove, the work, what the work draws on, and
   what came out of it. Nothing was removed; everything is one press further in, under a heading
   that says which of the four it belongs to. */
const GROUPS = [
  ["overview", "Overview", "What this experiment is trying to prove",
    "The objective, what it has to work inside, what it is giving up, and how an answer will be judged. Start here, and write the expectation down before anything is measured: saying it first is what stops a result being explained away afterwards."],
  ["stages", "Stages", "The work, one step at a time",
    "The work is done in stages, in order. A stage takes one model, changes one thing about it or nothing at all, asks the same questions, and keeps its result so it can be held against the stage before it."],
  ["parts", "What it works with", "The models, data and methods the stages draw on",
    "Everything a stage can use: the models, the questions and records, the papers, the capabilities put around a model, the programs that work on files, and this experiment's own code. All of it belongs to this experiment alone and is offered to no other unless you share it on purpose."],
  ["found", "What it found", "Every result, and the write-up",
    "What has actually been measured, in the order it was measured, with the margin of error on each number — and the notes and the whole write-up built from them. Nothing here says more than was measured."],
] as const

/* In the order in which the work is done. Each tab carries a short label for its button, the group
   it belongs to, and a lead-in that is SHOWN on the page, because somebody opening this tab for the
   first time has no other way of knowing what it is for or when they would use it. */
const tabs = [
  ["overview", "Overview", "What this experiment is trying to prove",
    "Everything this experiment is trying to find out, and how an answer will be judged. Start here: write the objective, the question and what you expect to happen, before anything is measured. Saying the expectation first is what stops a result being explained away afterwards."],
  ["stages", "Stages", "The work, one step at a time",
    "The work is done in stages, in order. A stage takes one model, changes one thing about it or nothing at all, asks the same questions, and keeps its result so it can be held against the stage before it. Work down the list from the top."],
  ["models", "Models", "The models it starts from and the ones it made",
    "The untouched models this experiment works with, and every model it has produced. Originals are only ever read and are never changed. Anything done to one makes a new copy that belongs to this experiment alone and is offered to no other."],
  ["data", "Data", "Questions, answers, records and rules",
    "The questions this experiment asks, the confirmed answers it marks against, and the records, rules and graphs its capabilities read. Everything here belongs to this experiment only. Add a file, say what kind it is, and the stages and capabilities can then use it."],
  ["documents", "Documents", "Papers and notes that explain the experiment",
    "Papers, notes and pictures kept so that a person can read them and understand the experiment. They do not enter a prompt unless you connect one to a capability that reads documents."],
  ["capabilities", "Capabilities", "What is added to the model or put around it",
    "A capability gives the model something it does not have on its own: facts from a graph, rules it has to follow, or a check on its answer. Each one is switched on and off by itself, in Chat and in tests, so you can measure exactly what it adds. To measure a model as it is, you need none."],
  ["tools", "Tools", "Programs that work on this experiment's files",
    "Programs that do something to this experiment's own files: build a graph from records, convert a file, export a model for use outside the lab. A tool changes files. It never changes a result."],
  ["scripts", "Code", "Python this experiment keeps and runs itself",
    "Python that belongs to this experiment and that no other experiment can see, name or copy. Use it for anything the lab does not already do. A capability goes in extensions/, and the way this experiment asks and grades goes in plugins/."],
  ["measures", "Measurements", "Every number so far, run beside run",
    "Every measurement this experiment has produced, in the order the runs were made, with the margin of error on each. This is where you see whether a change really moved a number or whether the run simply went well."],
  ["tests", "Tests", "Every scored test, and how two compare",
    "Every scored test this experiment has run: what was asked, what the model answered, what it scored, and how any two runs compare question by question. A test is read-only once it has finished."],
  ["notes", "Notes", "Your own notes and the conclusion",
    "What you want to remember about this experiment, and the conclusion you draw once its question has an answer. Both are printed in the report."],
  ["report", "Report", "The whole experiment as one document",
    "Everything this experiment holds, put together as one document to read, print or send: the question, the models, the data, every stage and every measured number. It is built from the records, so it never says more than was measured."],

  ["history", "History", "Everything that happened, in order",
    "Everything that has happened in this experiment, newest first, together with every chat held while one of its models was loaded. Nothing here is edited; it is the record."],] as const

/* Which of the four each tab sits under. Overview and Stages are groups of one: they are the two
   things somebody does most, so neither is put behind another press. */
const UNDER: Record<string, string> = {
  overview: "overview", stages: "stages",
  models: "parts", data: "parts", documents: "parts", capabilities: "parts", tools: "parts", scripts: "parts",
  measures: "found", tests: "found", report: "found", notes: "found", history: "found",
}
/* The order within a group, which is the order the work is done in. */
const INSIDE = (group: string) => tabs.filter(([id]) => UNDER[id] === group)

/* The loaded experiment: what it is about, its files, what it adds and what it found. */
export function Profile() {
  const { view, setView, go, refresh, tab: first, models } = useLab(), shown = view!
  const [kept, setTab] = useKept(shown.experiment.id + ".tab", "overview"), [help, setHelp] = useState(false)
  useEffect(() => { if (first) setTab(first === "chats" ? "history" : first) }, [first])
  const tab = tabs.some(t => t[0] === kept) ? kept : "overview", group = UNDER[tab] ?? "overview"
  const done = (v: View) => { setView(v); refresh() }, e = shown.experiment, [Icon, look] = looks[e.goal] ?? looks.open
  return <div className="page wide">{/* One line, because it sits on top of every tab. What the experiment is about is the first thing on the Overview. */}
    <div className={"profileHead row look-" + look}><span className="expIcon"><Icon /></span><div><small className="mint">{e.id} · {e.status}</small><h1>{e.name}</h1></div>
      <div className="row"><Button variant="secondary" onClick={() => go("Visualizer")}><Layers3 />Visualize</Button><Button onClick={() => go("Chat")}>Open Chat<ArrowRight /></Button></div></div>
    {/* Four groups across the top, then whatever sits inside the one you are in. Going straight to
        a tab from somewhere else — a count on the Overview, a button on another page — selects its
        group as well, so nobody can be sent to a tab that is not on screen. */}
    <Tabs value={group} onValueChange={g => setTab(INSIDE(g)[0][0])} className="tabbed expBands">
      <TabsList>{GROUPS.map(([id, name, what]) => { const n = INSIDE(id).reduce((sum, [x]) => sum + count(shown, x), 0)
        return <TabsTrigger key={id} value={id} title={what}>{name}{n > 0 && <small>{n}</small>}</TabsTrigger> })}</TabsList>
      {/* Shown, not hidden. A heading marked sr-only left every tab with nothing on screen to
          say what it was for, which is the single thing people asked about most. */}
      {GROUPS.map(([id, name, what, lead]) => <TabsContent key={id + "-head"} value={id} className="tabIntro" forceMount={undefined}>
        <div className="row wrap"><h2>{name}</h2><p className="lede">{what}</p></div><p>{lead}</p></TabsContent>)}
    </Tabs>
    {/* A group of more than one offers its own row. A group of one has nothing to choose, so it
        shows none: a row of a single button is a control that cannot do anything. */}
    <Tabs value={tab} onValueChange={setTab} className="tabbed expParts">
      {INSIDE(group).length > 1 && <TabsList aria-label={"Parts of " + (GROUPS.find(g => g[0] === group)?.[1] ?? "")}>
        {INSIDE(group).map(([id, name, what]) => { const n = count(shown, id)
          return <TabsTrigger key={id} value={id} title={what}>{name}{n > 0 && <small>{n}</small>}</TabsTrigger> })}</TabsList>}
      {INSIDE(group).length > 1 && tabs.map(([id, name, what, lead]) => <TabsContent key={id + "-head"} value={id} className="tabIntro" forceMount={undefined}>
        <div className="row wrap"><h3>{name}</h3><p className="lede">{what}</p></div><p>{lead}</p></TabsContent>)}
      <TabsContent value="overview"><Safe><Overview view={shown} done={done} open={setTab} /></Safe></TabsContent>
      <TabsContent value="stages"><Safe><StagesTab view={shown} done={done} open={setTab} /></Safe></TabsContent>
      <TabsContent value="models"><ModelsTab view={shown} done={done} open={setTab} /></TabsContent>
      {/* The instruction sent with every question lives here, beside the data it is sent with,
          and not on the Overview: it is data, not a summary of the experiment. */}
      <TabsContent value="data"><DataTab view={shown} done={done} open={setTab} /><Safe><PromptsAndMarking view={shown} done={done} help={() => setHelp(true)} /></Safe></TabsContent>
      <TabsContent value="tools"><Safe><ToolsTab view={shown} done={done} open={setTab} help={() => setHelp(true)} /></Safe></TabsContent>
      <TabsContent value="scripts"><Safe><ScriptsTab view={shown} done={done} /></Safe></TabsContent>
      <TabsContent value="documents"><DocumentsTab view={shown} done={done} /></TabsContent>
      <TabsContent value="capabilities"><Safe><CapabilitiesTab view={shown} done={done} open={setTab} /></Safe></TabsContent>
      <TabsContent value="tests"><Tests view={shown} /></TabsContent>
      <TabsContent value="measures"><Safe><MeasuresTab view={shown} open={setTab} done={done} /></Safe></TabsContent>
      <TabsContent value="history"><HistoryTab view={shown} open={setTab} chats={<Chats view={shown} />} /></TabsContent>
      <TabsContent value="notes"><Notes view={shown} done={done} /></TabsContent>
      <TabsContent value="report"><Report view={shown} /></TabsContent></Tabs>
    {help && <Helper view={shown} done={done} close={() => setHelp(false)} />}</div>
}
const count = (v: View, tab: string) => ({ stages: v.experiment.stages?.length ?? 0, models: v.experiment.models.length + v.made.length, data: v.experiment.resources.filter(r => r.kind !== "document").length, documents: v.experiment.resources.filter(r => r.kind === "document").length, capabilities: v.experiment.capabilities.length, tests: v.counts.tests, measures: v.counts.tests, history: 0 })[tab] ?? 0

/* Every panel in this section is built from this one, so that none of them can be shipped
   without the three things the owner requires: a title somebody can understand, a lead-in
   that says what the panel is and what it is for, and an information icon holding the
   detail. A bare heading with an icon beside it is not a panel. */
/* A section of the Overview. The icon is required, not optional: every one of these has carried
   one since the page was built, and leaving it optional meant the next one added could quietly
   be the odd one out. The lead-in and the information dialog are required for the same reason —
   a section that does not say what it is for is a defect under the interface rules. */
function Panel({ icon, title, lead, info, tools, children }: { icon: ReactNode; title: string; lead: string; info: ReactNode; tools?: ReactNode; children?: ReactNode }) {
  return <section><div className="row spread wrap pnHead"><div className="pnTitle"><h3>{icon}{title}<Tip title={title}>{info}</Tip></h3><p className="pnLead">{lead}</p></div>{tools}</div>{children}</section>
}

/* --- Overview: what this experiment is for, and where the work stands.

   It is the first page anybody opens and it is read by people who were not here when the
   experiment was set up, so it is written for them. Everything on it runs across the page in
   full sentences and rows; nothing is cut into a grid of fragments, because a fragment only
   makes sense to somebody who already knows the answer.

   Nothing here is ticked off by hand and nothing here is a to-do list. Every number is worked
   out from the experiment itself, and a thing is marked done in the tab that owns it. */

const METRICS: Record<string, string> = {
  accuracy: "of answers correct", precision: "precision", recall: "recall",
  f1: "F1 score", macro_f1: "F1 score, averaged over the answers",
}

/* The score that counts as success, drawn to scale.

   It is a band and not a single number on purpose: the owner writes down the lowest result
   that still counts as the change having worked, and the result being aimed at, before
   anything is run. One number invites a disappointing result to be explained away afterwards;
   two make the judgement in advance and leave it on the page. */
function SuccessBand({ success }: { success: Experiment["success"] }) {
  const floor = success.floor == null ? null : Math.round(success.floor * 100)
  const target = success.target == null ? null : Math.round(success.target * 100)
  /* Shown beside the band, not inside it: it is not a score to reach but a distance from the
     unchanged model, and an experiment that takes nothing away never sets one. */
  const loss = success.max_loss == null ? null : Math.round(success.max_loss * 100)
  const allowance = loss == null ? null
    : <p className="small">Up to <strong>{loss}%</strong> of this measurement may be lost against the unchanged model and the change still counts as having worked.</p>
  if (floor == null && target == null) {
    return <><p className="quiet">No score has been set as success yet. Decide it before the first run: afterwards, any result can be called a good one.</p>{allowance}</>
  }
  const low = Math.min(floor ?? target!, target ?? floor!), high = Math.max(floor ?? target!, target ?? floor!)
  const range = low === high ? `${low}%` : `${low}–${high}%`
  return <div className="ovKpi">
    <div className="ovKpiFigure"><strong>{range}</strong><small>{METRICS[success.metric] ?? success.metric}</small></div>
    <div className="ovKpiScale">
      <div className="ovKpiTrack" role="img" aria-label={`Success is ${range} ${METRICS[success.metric] ?? success.metric}, on a scale from nought to a hundred per cent`}>
        <span className="ovKpiBand" style={{ left: low + "%", width: Math.max(high - low, 1) + "%" }} />
        <span className="ovKpiMark" style={{ left: high + "%" }} /></div>
      <div className="row spread"><small>0%</small><small>100%</small></div>
    </div>
    <p>{low === high
      ? `A run counts as a success at ${low}% or better, and as a failure below it.`
      : `${high}% is the result being aimed at. Anything from ${low}% up still counts as the change having worked and is worth reporting; below ${low}% it has not worked.`}</p>
    {allowance}
  </div>
}

/* The stages in the order they run, so the shape of the whole experiment can be read in one
   look without opening the Stages tab. It shows what is there; it is not where stages are
   made or changed, and clicking anything on it opens the stage that owns the work. */
function StageMap({ view, open }: { view: View; open: (tab: string) => void }) {
  const { models } = useLab(), stages = view.experiment.stages ?? []
  return <Panel icon={<Route />} title="The stages of this experiment, in order" lead="The whole experiment at a glance: every stage, the model it works on, and which ones are finished. Each one runs after the one before it."
    info={<><p>An experiment is done in stages so that only one thing changes at a time. Each stage takes one model, does one thing to it or nothing at all, asks the same questions, and keeps its result, so that its result can be held against the stage before it.</p>
      <p>This map only shows what is already there. Stages are planned, written and run on the Stages tab, and a stage is marked finished there and nowhere else. Select any stage here to open it.</p></>}
    tools={!stages.length && <Button size="sm" variant="secondary" onClick={() => open("stages")}>Plan the first stage<ArrowRight /></Button>}>
    {!stages.length
      ? <p className="quiet">No stage has been planned yet, so there is nothing to show. An experiment normally starts with a stage that measures one model exactly as it is, changing nothing, to give every later stage something to be compared against.</p>
      : <ol className="ovMap">{stages.map((s, i) => <li key={s.id}>
        <button onClick={() => open("stages")} title={s.goal || "No objective written for this stage yet."}>
          <span className="ovMapNo">{i + 1}</span>
          <span className="ovMapBody"><strong>{s.name}</strong>
            <small>{s.goal || "No objective written for it yet."}</small>
            <span className="row wrap ovMapTags">
              <Badge variant={s.done ? "default" : "secondary"}>{s.done ? "Finished " + when(s.done.at) : "Not run yet"}</Badge>
              {s.models.length
                ? s.models.map(m => <Badge key={m} variant="outline">{models.find(x => x.id === m)?.name ?? m}</Badge>)
                : <Badge variant="outline">No model chosen</Badge>}
            </span></span></button>
        {i < stages.length - 1 && <ArrowDown className="ovMapArrow" aria-hidden />}</li>)}</ol>}
  </Panel>
}

/* Two things an experiment has to say about itself before anybody can judge its results: what
   it could not change, and what it chose to give up. Both are free text in the owner's own
   words, because no fixed list of either would survive the next experiment. */
function DesignList({ title, lead, info, icon, placeholder, empty, add, rows, onChange }: {
  title: string; lead: string; info: ReactNode; icon: ReactNode; placeholder: string; empty: string
  add: string; rows: Item[]; onChange: (rows: Item[]) => void
}) {
  const put = (i: number, part: Partial<Item>) => onChange(rows.map((r, n) => n === i ? { ...r, ...part } : r))
  return <Panel icon={icon} title={title} lead={lead} info={info}
    tools={<Button size="sm" variant="secondary" onClick={() => onChange([...rows, { name: "", note: "" }])}><Plus />{add}</Button>}>
    {!rows.length ? <p className="quiet">{empty}</p>
      : <ul className="plain ovItems">{rows.map((r, i) => <li key={i}>
        <div className="ovItemFields">
          <Label text="In a few words"><Input value={r.name} placeholder={placeholder} onChange={x => put(i, { name: x.target.value })} /></Label>
          <Label text="Why it matters, and what it does to the results" wide><Textarea value={r.note} onChange={x => put(i, { note: x.target.value })} /></Label>
        </div>
        <Button size="icon-sm" variant="ghost" title={"Delete " + (r.name || "this line")} aria-label={"Delete " + (r.name || "this line")}
          onClick={() => onChange(rows.filter((_, n) => n !== i))}><Trash2 /></Button></li>)}</ul>}
  </Panel>
}

/* Which documents explain this objective. A document loaded into an experiment already belongs
   to it, so this does not ask anybody to confirm that; it records which part of the experiment
   the document is about, which is the thing the lab cannot work out for itself. */
function ObjectiveDocuments({ view, done }: { view: View; done: (v: View) => void }) {
  const e = view.experiment, papers = e.resources.filter(r => r.kind === "document")
  const here = papers.filter(r => attached(r.about).some(a => a.kind === "objective"))
  const [picking, pick] = useState(false), [error, setError] = useState("")
  async function toggle(id: string, on: boolean) {
    setError("")
    const r = papers.find(x => x.id === id)!
    const about = on ? [...r.about, attachment("objective")] : r.about.filter(a => a !== attachment("objective"))
    try { done(await send<View>("PATCH", `experiments/${e.id}/files/${id}`, { about })) } catch (x) { setError(say(x)) }
  }
  return <div className="ovDocs">
    <div className="row spread wrap"><h4>Documents that describe this objective</h4>
      <Button size="sm" variant="ghost" disabled={!papers.length} onClick={() => pick(true)}><FileText />Choose documents</Button></div>
    <p className="quiet">The papers, specifications and notes somebody should read to understand what this experiment is doing and why. They are read by people; they do not enter a prompt.</p>
    {!papers.length ? <p className="quiet">This experiment holds no documents yet. Add them on the Documents tab and you can point any of them at this objective.</p>
      : !here.length ? <p className="quiet">None of this experiment's {plural(papers.length, "document")} has been marked as describing the objective yet.</p>
        : <ul className="plain ovDocList">{here.map(r => <li key={r.id}>
          <a href={`/api/experiments/${e.id}/files/${r.id}/raw`} target="_blank" rel="noreferrer"><FileText aria-hidden /><span><strong>{r.name}</strong><small>{size(r.bytes)}{r.note ? " · " + r.note : ""}</small></span></a>
          <Button size="icon-sm" variant="ghost" title={"Unlink " + r.name} aria-label={"Unlink " + r.name} onClick={() => toggle(r.id, false)}><X /></Button></li>)}</ul>}
    <Problem text={error} />
    {picking && <Dialog open onOpenChange={v => !v && pick(false)}><DialogContent className="reader">
      <DialogTitle>Which documents describe this objective?</DialogTitle>
      <DialogDescription>Every document this experiment holds. Tick the ones somebody should read to understand what the experiment is doing and why.</DialogDescription>
      <ul className="plain ovPickList">{papers.map(r => { const on = attached(r.about).some(a => a.kind === "objective"); return <li key={r.id}>
        <label className="row"><Checkbox checked={on} onCheckedChange={v => toggle(r.id, v === true)} aria-label={r.name} />
          <span><strong>{r.name}</strong><small>{size(r.bytes)}</small></span></label></li> })}</ul>
      <Problem text={error} />
      <div className="row"><Button onClick={() => pick(false)}>Done</Button></div></DialogContent></Dialog>}
  </div>
}

function Overview({ view, done, open }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const { kinds } = useLab()
  const e = view.experiment, [d, set, dirty, undo] = useDraft<Experiment>(e)
  const [error, setError] = useState(""), [edit, setEdit] = useState(false)
  const goal = kinds?.goals.find(g => g.id === e.goal)?.name ?? e.goal
  const pc = (v: number | null) => v == null ? "" : String(Math.round(v * 100))
  const frac = (s: string) => s === "" ? null : Math.min(100, Math.max(0, +s)) / 100
  async function save() {
    setError("")
    try {
      done(await send<View>("PATCH", "experiments/" + e.id, {
        name: d.name, description: d.description, goal: d.goal, status: d.status, question: d.question,
        expectation: d.expectation, objective: d.objective, success: d.success, local_only: d.local_only,
        constraints: d.constraints, tradeoffs: d.tradeoffs,
      }))
      setEdit(false)
    } catch (x) { setError(say(x)) }
  }
  /* One fact, as a row running the full width of the page. The owner asked for rows and for
     whole statements: a three-word fragment in a narrow column says nothing to a stranger. */
  const said = (label: string, text: string, missing: string) =>
    <div className="ovRow"><dt>{label}</dt><dd className={text ? "" : "quiet"}>{text || missing}</dd></div>
  return <>
    <Panel icon={<Target />} title="Experiment objective" lead={`What ${e.name} is for, what it does to the model, why it is worth doing, and the score that would settle it.`}
      tools={!edit && <div className="row"><BringItOver view={view} done={done} /><Button size="sm" variant="secondary" onClick={() => setEdit(true)}><Pencil />Edit the objective</Button></div>}
      info={<><p>The whole point of the experiment, written down before anything is measured: what is being done to the model, the question it is meant to answer, what you expect to happen, and the score that would count as having succeeded.</p>
        <p>Writing the expectation down first is what stops a result being explained away afterwards. Once the final test has been opened this is locked, and any change made to it after that is written into the report.</p>
        <p>Everything on this page belongs to this experiment alone and is offered to no other.</p></>}>
      {view.plan_changed && <p className="failed" role="alert">This objective was changed after the final test was opened on {when(e.plan_lock!.at)}. The write-up says so.</p>}
      {edit ? <>
        <div className="fields ovFields">
          <Label text="Name of the experiment"><Input aria-label="Name of the experiment" value={d.name} onChange={x => set({ name: x.target.value })} /></Label>
          <Label text="What kind of experiment is it?" tip={kinds?.goals.find(g => g.id === d.goal)?.text}>
            <Pick value={d.goal} onChange={x => set({ goal: x.target.value })}>{kinds?.goals.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}</Pick></Label>
          <Label text="How far along is it?" tip={<><p><strong>Draft.</strong> Being set up. Nothing has been measured yet.</p><p><strong>Active.</strong> Being worked on now.</p><p><strong>Concluded.</strong> The question has an answer. Kept for reading and comparing.</p><p><strong>Archived.</strong> Finished and out of the way.</p></>}>
            <Pick value={d.status} onChange={x => set({ status: x.target.value })}>{["draft", "active", "concluded", "archived"].map(s => <option key={s} value={s}>{s[0].toUpperCase() + s.slice(1)}</option>)}</Pick></Label>
          <Label text="Which measurement decides it?" tip="The one number the question is settled on. Everything else is still measured and reported; this is the one success is judged by.">
            <Pick value={d.success.metric} onChange={x => set({ success: { ...d.success, metric: x.target.value } })}>{Object.entries(METRICS).map(([k, t]) => <option key={k} value={k}>{k === "accuracy" ? "Share of answers correct" : t[0].toUpperCase() + t.slice(1)}</option>)}</Pick></Label>
          <Label text="Lowest result that still counts, in %" tip="Below this the change did not work. Decide it now, not after you have seen a number.">
            <Input type="number" min={0} max={100} value={pc(d.success.floor)} onChange={x => set({ success: { ...d.success, floor: frac(x.target.value) } })} /></Label>
          <Label text="Result you are aiming at, in %" tip="The result that would make this a clear success. It must not be below the lowest result that still counts.">
            <Input type="number" min={0} max={100} value={pc(d.success.target)} onChange={x => set({ success: { ...d.success, target: frac(x.target.value) } })} /></Label>
          <Label text="Most you will accept losing, in %" tip="Only for an experiment that takes something away: a smaller model, fewer bits, a capability switched off. It is how far below the unchanged model the changed one may score and still count as having worked. Leave it empty when nothing may be lost.">
            <Input type="number" min={0} max={100} value={pc(d.success.max_loss)} onChange={x => set({ success: { ...d.success, max_loss: frac(x.target.value) } })} /></Label>
        </div>
        <Label text="In a sentence or two, what is this experiment?" tip="This is the line shown at the top of every page of this experiment, so write it for somebody who has never seen it before." wide>
          <Textarea aria-label="In a sentence or two, what is this experiment?" value={d.description} onChange={x => set({ description: x.target.value })} /></Label>
        <Label text="What do you want to find out?" tip="The question the experiment exists to answer, written so that a result could actually answer it yes or no." wide>
          <Textarea value={d.question} onChange={x => set({ question: x.target.value })} /></Label>
        <Label text="What do you expect to happen?" tip="Your prediction, written down before the first run. This is the sentence that stops a surprising result being rewritten afterwards as the thing you expected all along." wide>
          <Textarea value={d.expectation} onChange={x => set({ expectation: x.target.value })} /></Label>
        <Label text="The objective in full" tip="Markdown: headings, lists, tables, links and code all work. Write what is being done to the model, why, by which methods, and what would count as having answered the question. This is the part somebody actually reads." wide>
          <Textarea aria-label="The objective in full" className="tall" value={d.objective ?? ""} placeholder={"## What this experiment does\n\nWe take … and …\n\n## Why it is worth doing\n\n## How we will know it worked"} onChange={x => set({ objective: x.target.value })} /></Label>
        <label className="row toggle"><Switch checked={d.local_only} onCheckedChange={v => set({ local_only: v })} /><span><strong>Keep everything on this computer</strong><small>The assistant cannot send anything from this experiment to an outside service.</small></span></label>
        <div className="row"><Button onClick={save}>Save the objective</Button><Button variant="secondary" onClick={() => { undo(); setEdit(false); setError("") }}>Cancel</Button></div>
      </> : <>
        {/* The state of the experiment at a glance. Each chip says what it is as well as what it
            holds, because a chip reading "Add a capability" beside one reading "Active" looks like
            something to press, and it is a category. Nothing in this row is a control. */}
        <div className="row wrap ovChips">
          <Badge variant={e.status === "concluded" ? "default" : "secondary"} title="How far this experiment has got">{e.status[0].toUpperCase() + e.status.slice(1)}</Badge>
          <Badge variant="outline" title="What kind of experiment this is">Kind: {goal}</Badge>
          <Badge variant="outline" title="Its number in this lab">{e.id}</Badge>
          <Badge variant="outline" title="How many steps the work is done in">{plural((e.stages ?? []).length, "stage")}</Badge>
          <Badge variant="outline" title="The models it starts from and the ones it has made">{plural(e.models.length + view.made.length, "model")}</Badge>
          <Badge variant="outline" title="Whether anything in this experiment may leave this computer">{e.local_only && <Lock aria-hidden />}{e.local_only ? "Stays on this computer" : "May be sent to an outside service"}</Badge>
        </div>
        <dl className="ovFacts">
          {said("What this experiment is", e.description, "Not written yet. Press Edit the objective and say, in a sentence or two, what this experiment is.")}
          {said("What it wants to find out", e.question, "No question written yet. An experiment without a question cannot be answered, only described.")}
          {said("What is expected to happen", e.expectation, "No expectation written yet. Write it before you measure anything, or the result can be explained away afterwards.")}
        </dl>
        <Separator />
        <div className="ovSplit">
          <div><h4>What would count as success</h4>
            <p className="quiet">Decided before the first run, and judged on one measurement.</p>
            <SuccessBand success={e.success} /></div>
          <div><h4>Where this experiment lives</h4>
            <p className="quiet">An ordinary folder on this computer. Everything the experiment owns is inside it.</p>
            <code className="ovPath" title={view.folder}>{view.folder}</code>
            <div className="row wrap"><CopyButton label="Copy the path" text={view.folder} />
              <Button size="sm" variant="secondary" asChild><a href={`/api/experiments/${e.id}/export`} download><Download />Export as a zip</a></Button></div>
            <p className="small">Created {when(e.created)}. Last changed {when(e.updated)}. The zip leaves out model weights, because they are very large.</p></div>
        </div>
        <Separator />
        {e.objective
          ? <div className="ovProse"><Markdown text={e.objective} /></div>
          : <p className="quiet">The objective has not been written out in full yet. Press <b>Edit the objective</b> and describe what is being done to the model, why it is worth doing, by which methods, and how you will know whether it worked. Headings, lists and tables all work.</p>}
        <ObjectiveDocuments view={view} done={done} />
      </>}
      <Problem text={error} />
    </Panel>

    <WhereItStands view={view} open={open} />
    <StageMap view={view} open={open} />

    <DesignList icon={<Lock />} add="Add a constraint" title="Constraints this experiment works under" rows={d.constraints ?? []} onChange={constraints => set({ constraints })}
      lead="What cannot be changed, whatever the result says: the hardware, the data you are allowed to use, the time you have, the licence on a model."
      placeholder="One 24 GB card"
      empty="No constraints written down yet. A reader who does not know what you were stuck with will read every result as though it could have been done some other way."
      info={<><p>A constraint is something the experiment has no control over and has to work inside. The machine it runs on, the size of model that will fit, the data that may legally be used, the deadline, the licence terms of a model.</p>
        <p>Writing them down is not bookkeeping. A result is only believable next to the limits it was produced under, and somebody reading the report a year from now has no other way of knowing them.</p></>} />

    <DesignList icon={<Scale />} add="Add a trade-off" title="Trade-offs this experiment accepts" rows={d.tradeoffs ?? []} onChange={tradeoffs => set({ tradeoffs })}
      lead="What is being given up to get something else, decided in the open and in advance: accuracy for size, recall for precision, a faster answer for one that can be checked."
      placeholder="Accuracy, for a model that fits on one card"
      empty="No trade-offs written down yet. Every real experiment makes some; one that claims none has usually not noticed them."
      info={<><p>A trade-off is a choice where getting more of one thing costs you another. Shrinking a model buys speed and memory and costs accuracy. Making a checker strict buys precision and costs recall. Adding a solver buys a provable answer and costs time on every question.</p>
        <p>Naming them in advance is what separates a measurement from an argument. If the cost is written down first, the result is read as the price you agreed to pay; if it is not, it is read as a failure discovered afterwards.</p></>} />

    <Holdings view={view} open={open} />
    {dirty && !edit && <div className="saveBar row spread"><span>You have changes that are not saved.</span><div className="row"><Button variant="secondary" onClick={undo}>Undo</Button><Button onClick={save}>Save</Button></div></div>}</>
}

/* What the experiment holds, one kind to a row. Read from the experiment, never typed in, so
   it cannot drift away from what is actually there. Rows and not tiles, because a number needs
   the sentence beside it: "7 capabilities" on its own tells a stranger nothing. */
function counts(v: View) {
  const e = v.experiment, stages = e.stages ?? [], finished = stages.filter(s => s.done).length
  const files = e.resources.filter(r => r.kind !== "document"), papers = e.resources.filter(r => r.kind === "document")
  const questions = files.filter(r => r.kind === "questions"), asked = questions.reduce((n, r) => n + (r.count ?? 0), 0)
  return [
    { tab: "stages", n: stages.length, name: "Stages", note: finished ? `${finished} of them finished` : "none finished yet", what: "The steps of the work, in order. Each one takes a model, changes one thing about it or nothing at all, and keeps its result." },
    { tab: "models", n: e.models.length + v.made.length, name: "Models", note: v.made.length ? `${e.models.length} it started from, ${v.made.length} made here` : `${e.models.length} it started from, none made here yet`, what: "The untouched models this experiment works with, and every model it has produced itself. An original is only ever read." },
    { tab: "data", n: files.length, name: "Data files", note: asked ? `${asked} questions across ${plural(questions.length, "set")}` : "no question set yet", what: "The questions it asks, the confirmed answers it marks against, and the records, rules and graphs its capabilities read." },
    { tab: "documents", n: papers.length, name: "Documents", note: papers.length ? "papers and notes for a person to read" : "none added yet", what: "Papers, notes and pictures kept so a person can understand the experiment. They do not enter a prompt." },
    { tab: "capabilities", n: e.capabilities.length, name: "Capabilities", note: e.capabilities.length ? "defined in this experiment" : "none defined yet", what: "What is added to a model or put around it. Each one can be switched on and off by itself, so you can measure exactly what it adds." },
    { tab: "tests", n: v.counts.tests, name: "Scored tests", note: v.counts.tests ? "finished runs" : "nothing run yet", what: "Every scored test this experiment has run, with what was asked, what the model answered and what it scored." },
    { tab: "history", n: v.counts.chats, name: "Chats", note: v.counts.chats ? "kept with the settings they were held under" : "none yet", what: "Every conversation held while one of this experiment's models was loaded." },
  ]
}

function Holdings({ view, open }: { view: View; open: (tab: string) => void }) {
  return <Panel icon={<Boxes />} title="What is in this experiment" lead="Everything this experiment holds, counted. None of it belongs to any other experiment, and nothing from any other experiment appears here. Select a row to work on it."
    info={<><p>A count of each kind of thing this experiment owns, so the size and shape of it can be read without opening eleven tabs.</p>
      <p>These numbers are read from the experiment itself and are never typed in or ticked off. Add or remove something in the tab that owns it and the number here follows by itself.</p></>}>
    <Table>
      <TableHeader><TableRow><TableHead className="ovNum">How many</TableHead><TableHead>What it is</TableHead><TableHead>What that means here</TableHead></TableRow></TableHeader>
      {/* The button is the only control on the row. Making the whole row clickable as well
          would put one control inside another, which a keyboard cannot untangle and a screen
          reader reads twice. */}
      <TableBody>{counts(view).map(c => <TableRow key={c.tab} className="ovClickable">
        <TableCell className="ovNum"><b>{c.n}</b></TableCell>
        <TableCell><button onClick={() => open(c.tab)} aria-label={`Open the ${c.name} tab of this experiment`}>{c.name}</button><small>{c.note}</small></TableCell>
        <TableCell className="ovWhat">{c.what}</TableCell></TableRow>)}</TableBody>
    </Table>
  </Panel>
}

/* How far the work has got. Everything on it is worked out from the experiment: the owner
   asked for exactly one place where a thing is marked done, and that place is the tab that
   owns the thing, never a summary page sitting in front of it. */
function WhereItStands({ view, open }: { view: View; open: (tab: string) => void }) {
  const e = view.experiment, stages = e.stages ?? [], finished = stages.filter(s => s.done).length
  const next = stages.find(s => !s.done), share = stages.length ? Math.round((finished / stages.length) * 100) : 0
  return <Panel icon={<Gauge />} title="How far the work has got" lead="How many stages have finished, and which one runs next. Worked out from the experiment itself, so it is always current."
    info={<><p>The state of this experiment today, so you can see what it is waiting on without opening every tab.</p>
      <p>Nothing on this panel is set by hand and there is nothing here to tick off. A stage is marked finished inside the stage, and this panel only repeats what the stage already says. It changes the moment the stage does.</p></>}>
    <div className="ovProgress">
      <div className="row spread wrap"><strong>{finished} of {plural(stages.length, "stage")} finished</strong><small>{share}%</small></div>
      <Progress value={share} aria-label={`${finished} of ${stages.length} stages finished`} />
      <p>{!stages.length
        ? "No stage has been planned yet. An experiment is done in stages, and the first one normally measures a model exactly as it is so that every later stage has something to be held against."
        : next ? <>Next to run: <b>{next.name}</b>. {next.goal || "No objective has been written for it yet."}</>
          : "Every stage has finished. The result is on the Measurements tab and the whole experiment as one document is on the Report tab."}</p>
      <div className="row wrap"><Button size="sm" variant="secondary" onClick={() => open("stages")}>{stages.length ? "Open the stages" : "Plan the first stage"}<ArrowRight /></Button>
        {view.counts.tests > 0 && <Button size="sm" variant="ghost" onClick={() => open("measures")}>See every measurement<ArrowRight /></Button>}</div>
    </div>
  </Panel>
}

/* How every question of this experiment is asked, and how every answer is marked. It sits
   beside the data because an instruction IS data: it is sent with every question, it decides
   what the model is even being asked, and a score means nothing without it. */
export function PromptsAndMarking({ view, done, help }: { view: View; done: (v: View) => void; help: () => void }) {
  const { kinds } = useLab()
  const e = view.experiment, [d, set, dirty, undo] = useDraft<Experiment>(e), [error, setError] = useState("")
  const task = (part: Partial<Experiment["task"]>) => set({ task: { ...d.task, ...part } })
  async function save() { setError(""); try { done(await send<View>("PATCH", "experiments/" + e.id, { task: d.task })) } catch (x) { setError(say(x)) } }
  if (e.plugin) return <Panel icon={<MessageSquareText />} title="Prompts and marking" lead={`This experiment asks and marks with its own code, in plugins/${e.plugin}.py.`}
    info={<p>When an experiment has its own plug-in, the instruction sent with each question and the way each answer is marked both come from that Python file rather than from this page. Change it on the Code tab.</p>}>
    <p>The instruction sent with every question, and the way every answer is marked, both come from <code>plugins/{e.plugin}.py</code> in this experiment's own folder.</p></Panel>
  return <>
    <Panel icon={<MessageSquareText />} title="Prompts and instructions" lead="The instruction sent with every question of this experiment. It is part of the data: change it and the model is being asked something different."
      info={<><p>Whatever you write here is put in front of every test question and every question asked in Chat, for every model and every stage of this experiment. It is how you tell the model what job it is doing and what shape the answer must take.</p>
        <p>An instruction is data, not a setting. Two runs with different instructions are not comparable, which is why the instruction is recorded with every test and shown beside its score.</p>
        <p>Settle it on the calibration questions before you measure anything. Changing it after a stage has run means that stage measured a different question.</p></>}>
      <Label text="Instructions given with every question"><Textarea className="tall" value={d.task.instructions} onChange={x => task({ instructions: x.target.value })} placeholder="For example: Answer with yes, no or ask." /></Label>
    </Panel>
    <Panel icon={<ListChecks />} title="How an answer is marked right or wrong" lead="The rule that turns an answer into a score. Every number anywhere in this experiment comes from it."
      info={<><p>The lab compares what the model wrote with the confirmed answer, in the way you choose here. Everything else — accuracy, precision, recall and the rest — is counted from that one decision, question by question.</p>
        <p>Changing it changes what every score in this experiment means, including scores already recorded. Decide it before you run anything.</p></>}>
      <div className="fields"><Label text="An answer counts as right when" tip={kinds?.scoring[d.task.scoring]}><Pick value={d.task.scoring} onChange={x => task({ scoring: x.target.value })}>{Object.entries(kinds?.scoring ?? {}).map(([k, t]) => <option key={k} value={k}>{t.replace(/\.$/, "")}</option>)}</Pick></Label>
        {d.task.scoring === "label" && <Label text="Allowed answers" tip="Separate them with commas. Precision, recall and F1 are worked out for each one."><ListInput value={d.task.labels} onChange={labels => task({ labels })} /></Label>}
        {d.task.scoring === "json" && <><Label text="Fields that must match" tip="Leave this empty to compare every field of the right answer."><ListInput value={d.task.fields} onChange={fields => task({ fields })} /></Label><Label text="Field that names the decision" tip="Precision, recall and F1 are worked out for its values."><Input value={d.task.label_field} onChange={x => task({ label_field: x.target.value })} /></Label></>}
        {["label", "json"].includes(d.task.scoring) && <Label text="The answer that matters most" tip="For example yes. Its precision and recall are shown on their own."><Input value={d.task.positive} onChange={x => task({ positive: x.target.value })} /></Label>}
        {d.task.scoring === "number" && <Label text="Allowed difference" tip="A number answer counts as right when it is this close to the confirmed one."><Input type="number" min={0} step="any" value={d.task.tolerance} onChange={x => task({ tolerance: +x.target.value })} /></Label>}</div>
    </Panel>
    <Panel icon={<Bot />} title="Ask the assistant to draft data" lead="Hand an assistant a full description of the data this experiment needs, and check whatever it writes before any of it joins."
      info={<><p>The lab can write out everything this experiment needs — its objective, the exact file formats, and the rules a good file has to follow — as one document. Give that document to any assistant or any person, and bring the files back on this tab.</p>
        <p>Nothing an assistant writes joins the experiment until you have looked at it. It goes through the same check as a file you upload yourself.</p>
        <p>If this experiment is marked as staying on this computer, nothing is sent anywhere.</p></>}>
      <div className="row wrap"><Button size="sm" onClick={help}><Sparkles />Draft data with the assistant</Button>
        <CopyButton label="Copy the description of what is needed" text={() => get<string>(`experiments/${e.id}/brief`)} />
        <Button size="sm" variant="secondary" asChild><a href={"data:text/markdown;charset=utf-8,"} onClick={async x => { x.preventDefault(); const text = await get<string>(`experiments/${e.id}/brief`), a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" })); a.download = e.id + "-data-needed.md"; a.click(); URL.revokeObjectURL(a.href) }}><Download />Download it as a file</a></Button></div>
    </Panel>
    <Problem text={error} />
    {dirty && <div className="saveBar row spread"><span>You have changes that are not saved.</span><div className="row"><Button variant="secondary" onClick={undo}>Undo</Button><Button onClick={save}>Save</Button></div></div>}</>
}

/* A conversation that ends in files, which go through the same review as any upload. */
function Helper({ view, done, close }: { view: View; done: (v: View) => void; close: () => void }) {
  const { assistant, openSettings } = useLab()
  const [turns, setTurns] = useState<Turn[]>([]), [text, write] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState(""), [held, setHeld] = useState<Held>(), [attached, attach] = useState<string[]>([])
  const e = view.experiment, readable = e.resources.filter(r => /\.(md|txt|csv|json|jsonl|yaml|yml|docx|pdf|html)$/i.test(r.path))
  async function ask() {
    const next: Turn[] = [...turns, { role: "user", content: text }]
    setTurns(next); write(""); setBusy(true); setError("")
    try { const r = await send<{ text: string; cut: boolean; upload: Held | null }>("POST", "assistant/ask", { experiment: e.id, turns: next, attached }); setTurns([...next, { role: "assistant", content: r.text + (r.cut ? "\n\n*The answer was cut off. Ask it to continue.*" : "") }]); if (r.upload) setHeld(r.upload) } catch (x) { setError(say(x)); setTurns(turns); write(next.at(-1)!.content) } finally { setBusy(false) }
  }
  return <Dialog open onOpenChange={v => !v && !busy && close()}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>Draft data with the assistant</DialogTitle><DialogDescription>{assistant?.connected ? `${assistant.name}${assistant.model ? " · " + assistant.model : ""}. ${assistant.leaves ? "Your message, the description of the data you need and the files you tick are sent to this service." : "Everything stays on this computer."}` : "No assistant is connected. Everything can also be done by hand."}</DialogDescription>
    {!assistant?.connected ? <Button onClick={() => { close(); openSettings("Assistant") }}>Connect an assistant</Button> : <>
      <div className="helper">{!turns.length && <p>It already knows what data this experiment needs. Tell it what the experiment is about, or ask it to interview you. What it writes is a draft: you check every file before it joins.</p>}{turns.map((t, i) => <div key={i} className={t.role}>{t.role === "user" ? t.content : <Markdown text={t.content} />}</div>)}{busy && <p>Working…</p>}</div>
      {held && <Review view={view} held={held} setHeld={setHeld} done={done} from={`${assistant.name} ${assistant.model ?? ""}`.trim() + ", not checked"} />}
      {readable.length > 0 && <details><summary>Files it may read ({attached.length})</summary><div className="checks">{readable.map(r => <label className="row" key={r.id}><Checkbox checked={attached.includes(r.id)} onCheckedChange={v => attach((v === true) ? [...attached, r.id] : attached.filter(a => a !== r.id))} />{r.name}</label>)}</div></details>}
      <Problem text={error} /><div className="row"><Textarea aria-label="Message to the assistant" value={text} onChange={x => write(x.target.value)} /><Button disabled={busy || !text.trim()} onClick={ask}><Send />Send</Button></div></>}</DialogContent></Dialog>
}

/* Add or remove one entry of a list of choices. */
const flip = (l: string[], x: string) => l.includes(x) ? l.filter(y => y !== x) : [...l, x]

/* --- Which models belong to it */
function ModelsTab({ view, done, open }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const { models, go, visualize } = useLab(), [error, setError] = useState(""), [adding, add] = useState(false), [asking, ask] = useState<string>(), e = view.experiment, stages = e.stages ?? []
  const change = async (list: string[]) => { setError(""); try { done(await send<View>("PATCH", "experiments/" + e.id, { models: list })) } catch (x) { setError(say(x)) } }
  const made = models.filter(m => m.experiment === e.id), used = e.models.map(id => models.find(m => m.id === id) ?? id), rest = models.filter(m => !m.experiment && !e.models.includes(m.id)), name = (id?: string | null) => models.find(m => m.id === id)?.name ?? id
  const where = (id: string) => stages.filter(s => s.models.includes(id)).map(s => s.name), from = (id: string) => stages.find(s => s.makes?.some(m => m.model === id || m.adapter === id))?.name
  /* The numbers of the stages, because the names of nine stages in a row cannot be read. The names are in the title. */
  const usedIn = (id: string) => { const at = stages.flatMap((s, i) => s.models.includes(id) ? [i + 1] : []); return at.length ? `Used in ${at.length === 1 ? "stage" : "stages"} ${at.join(", ")} of ${stages.length}` : "Not used in a stage yet" }
  return <><section><div className="row spread wrap"><div><h3>Models it starts from<Tip title="Models it starts from">
    <p>The untouched models this experiment works with. They belong to the whole lab, are only ever read, and are never changed by anything done here.</p>
    <p>Anything done to one makes a new copy that belongs to this experiment alone. Add the models your stages need; a stage can only start from one that is listed here.</p></Tip></h3><p>Originals are only read. Whatever is done to one makes a new copy, which is listed below.</p></div><Button size="sm" onClick={() => add(true)}><Plus />Add a model</Button></div><Problem text={error} />
      {!used.length && <div className="stEmpty"><strong>No model chosen yet</strong><p>Choose the model you want to study or change.</p></div>}
      {used.map(m => typeof m === "string" ? <div className="fileRow" key={m}><div><strong>{m}</strong><small className="note">This model is not known on this computer.</small></div><Button size="sm" variant="ghost" onClick={() => ask(m)}>Remove</Button></div> :
        <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>{size(m.bytes)} · {m.ready ? "on this computer" : "not downloaded yet"}{m.layers ? ` · ${m.layers} layers` : ""}</small><small title={where(m.id).join("\n")}>{usedIn(m.id)}</small></div><Button size="sm" variant="secondary" disabled={!m.ready} onClick={() => visualize(m.id)}><Layers3 />Look inside</Button><Button size="sm" variant="ghost" onClick={() => ask(m.id)} aria-label={`Remove ${m.name} from this experiment`} title="The model itself is not deleted. It stops being one this experiment works with.">Remove</Button></div>)}</section>
    <section><h3>Models it made<Tip title="Models it made">
    <p>Every model and adapter this experiment produced, each saying what it was made from and by which operation.</p>
    <p>They belong to this experiment. No other experiment is offered them, and the lab refuses to use one from somewhere else.</p></Tip></h3>{!made.length && !view.adapters.length && <><p>None yet. A stage that trains, shrinks or rebuilds a model puts its result here.</p><div><Button size="sm" variant="secondary" onClick={() => open("stages")}>Open the stages<ArrowRight /></Button></div></>}
      {made.map(m => <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>Made from {name(m.parent) ?? "an original"}{m.method && " by " + m.method} · {size(m.bytes)}</small>{(m.reason || from(m.id)) && <small>{[from(m.id) && "Stage: " + from(m.id), m.reason].filter(Boolean).join(" · ")}</small>}</div><Button size="sm" variant="secondary" disabled={!m.ready} onClick={() => visualize(m.id)}><Layers3 />Look inside</Button></div>)}
      {view.adapters.map(a => <div className="fileRow" key={a}><div><strong>{a}</strong><small>An add-on (adapter). It is loaded together with {name(models.find(m => m.adapters.includes(a))?.id) ?? "its model"} and changes how that model answers.{from(a) && " Stage: " + from(a)}</small></div></div>)}</section>
    {adding && <Dialog open onOpenChange={add}><DialogContent className="reader sm:max-w-2xl"><DialogTitle>Add a model to this experiment</DialogTitle><DialogDescription>The experiment only points to the original. Nothing is copied, changed or started.</DialogDescription>
      {rest.map(m => <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>{size(m.bytes)} · {m.ready ? "on this computer" : "not downloaded yet"}{m.note && " · " + m.note}</small></div><Button size="sm" variant="secondary" aria-label={`Add ${m.name}`} onClick={() => { add(false); change([...e.models, m.id]) }}><Plus />Add</Button></div>)}{!rest.length && <p>Every original on this computer is already part of this experiment.</p>}
      <div><Button size="sm" variant="ghost" onClick={() => go("Models")}>Download another model</Button></div></DialogContent></Dialog>}
    {asking && <Confirm title={`Remove ${name(asking)} from this experiment?`} text={where(asking).length ? `It is still used in: ${where(asking).join(", ")}. Those stages cannot run until you choose another model there. The model itself stays on this computer.` : "The model itself stays on this computer. You can add it again at any time."} action="Remove it" onClose={() => ask(undefined)} onDone={() => change(e.models.filter(m => m !== asking))} />}</>
}

/* --- Everything asked in Chat while it was loaded */
function Chats({ view }: { view: View }) {
  const { models } = useLab()
  const [runs, setRuns] = useState<Run[]>(), key = view.experiment.id
  const [trouble, setTrouble] = useState("")
  const read = () => { get<Run[]>("runs?experiment=" + key).then(r => { setRuns(r); setTrouble("") }).catch(e => setTrouble(say(e))) }
  useEffect(read, [key])
  if (trouble) return <section><Problem text={"The history could not be read. " + trouble} /><div><Button size="sm" variant="secondary" onClick={read}>Try again</Button></div></section>
  if (!runs) return <section><p>Reading the history…</p></section>
  if (!runs.length) return <section><p>No chats yet. Load the experiment and ask something in Chat. Every answer is kept here with its settings.</p></section>
  return <>{runs?.map(r => { const q = r.request as Payload; return <section key={r.id}><div className="row spread wrap"><strong>{display({ ...r.target, optimizations: r.target.optimizations ?? [], off: r.target.off ?? [] }, models)}</strong><span className={"state " + r.status}>{r.status}</span></div><p>{when(r.created)}{!!q.techniques?.length && " · with " + q.techniques.join(", ")}</p><b>{q.prompt}</b><Markdown text={r.answer || "No answer"} />
    <details><summary>Trace, facts and metrics</summary><pre>{JSON.stringify(r, null, 2)}</pre></details><div className="row wrap"><CopyButton label="Copy the answer" text={r.answer} /><CopyButton label="Copy the full record" text={JSON.stringify(r, null, 2)} /><Button size="sm" variant="ghost" onClick={() => send("DELETE", `runs/${r.id}?experiment=${key}`).then(read).catch(() => undefined)}><Trash2 />Move to trash</Button></div></section> })}</>
}

/* The running record, and the conclusion.

   A note used to be one box of text for the whole experiment. Whatever you wrote second replaced
   what you wrote first unless you remembered to keep both, and nothing said when either was
   written. So a note is an entry now: it keeps its time, it keeps who wrote it, and it can say
   which stage or capability it is about. Adding one never touches the ones already there. */
function Notes({ view, done }: { view: View; done: (v: View) => void }) {
  const e = view.experiment, key = e.id
  const [log, setLog] = useState<NoteLog>(), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  const [text, setText] = useState(""), [about, setAbout] = useState<string[]>([]), [editing, setEditing] = useState("")
  const [draft, setDraft] = useState(""), [asking, ask] = useState<Note>()
  const read = () => get<NoteLog>(`experiments/${key}/notes`).then(x => { setLog(x); setError("") }).catch(x => setError(say(x)))
  useEffect(() => { read() }, [key])
  const act = async (work: () => Promise<unknown>) => { setBusy(true); setError(""); try { await work(); await read(); done(await get<View>("experiments/" + key)) } catch (x) { setError(say(x)) } finally { setBusy(false) } }

  /* Everything a note can be about, in the words the owner sees elsewhere for the same thing. */
  const things: [string, string][] = [
    ["objective", "The objective"], ["measures", "The measurements"],
    ...(e.stages ?? []).map(s => [attachment("stage", s.id), "Stage: " + s.name] as [string, string]),
    ...e.capabilities.map(c => [attachment("capability", c.id), "Capability: " + c.name] as [string, string]),
    ...e.models.map(m => [attachment("model", m), "Model: " + m] as [string, string]),
  ]
  const named = (x: string) => things.find(([id]) => id === x)?.[1] ?? x
  const flip = (id: string) => setAbout(about.includes(id) ? about.filter(a => a !== id) : [...about, id])

  return <><Problem text={error} />
    <Panel icon={<NotebookPen />} title="Write a note" lead="Add to the record as you work. Every note keeps the day it was written, so the record reads in order afterwards."
      info={<><p>Notes are a record, not a single page that gets rewritten. Adding one never changes the ones already there, and nothing here is edited by the lab.</p>
        <p>Saying what a note is about puts it on that thing as well as here, so somebody opening a stage sees what was written about that stage without reading the whole record.</p>
        <p>Headings, lists and tables work. Everything written here is printed in the report.</p></>}>
      <Textarea aria-label="What you want to remember" className="tall" placeholder="What you tried, what happened, what you think it means. One thought is enough." value={text} onChange={x => setText(x.target.value)} />
      {things.length > 0 && <details className="ovAbout"><summary>What is this note about? {about.length > 0 && <span className="mint">{about.map(named).join(", ")}</span>}</summary>
        <div className="flAttaches">{things.map(([id, name]) => <label className="row flAttach" key={id}>
          <Checkbox checked={about.includes(id)} onCheckedChange={() => flip(id)} /><strong>{name}</strong></label>)}</div></details>}
      <div className="row"><Button disabled={!text.trim() || busy} onClick={() => act(async () => { await send("POST", `experiments/${key}/notes`, { text: text.trim(), about }); setText(""); setAbout([]) })}><Plus />Add this note</Button>
        {text.trim() && <Button variant="secondary" disabled={busy} onClick={() => { setText(""); setAbout([]) }}>Clear</Button>}</div>
    </Panel>

    <Panel icon={<BookCheck />} title="Conclusion" lead="What this experiment found, once its question has an answer. Written last, and compared with what you said you expected."
      info={<><p>The conclusion is one statement, not a record: it is rewritten until it is right, and it is the part of the report a reader looks at first.</p>
        <p>Write it against the expectation on the Overview. A conclusion that does not say whether the expectation held has not answered the question the experiment asked.</p></>}
      tools={<Button size="sm" variant="secondary" onClick={() => { setDraft(e.conclusion); setEditing("conclusion") }}><Pencil />{e.conclusion ? "Change it" : "Write it"}</Button>}>
      {editing === "conclusion"
        ? <><Textarea aria-label="Conclusion" className="tall" value={draft} onChange={x => setDraft(x.target.value)} />
          <div className="row"><Button disabled={busy} onClick={() => act(async () => { await send("PATCH", "experiments/" + key, { conclusion: draft }); setEditing("") })}>Save the conclusion</Button>
            <Button variant="secondary" onClick={() => setEditing("")}>Cancel</Button></div></>
        : e.conclusion ? <Markdown text={e.conclusion} />
          : <p className="quiet">Not written yet. Write it when the experiment has an answer, not before: a conclusion written early is a prediction with the wrong name on it.</p>}
    </Panel>

    <Panel icon={<NotebookPen />} title="The record, newest first" lead="Every note written in this experiment, in the order it was written."
      info={<><p>Nothing here is changed or removed by the lab. A note you no longer agree with is still evidence of what you thought at the time, which is usually worth keeping; remove it only if it was a mistake.</p>
        <p>Each note shows what it is about. Those things show it too, so the record and the thing it concerns cannot drift apart.</p></>}>
      {!log ? <p role="status">Reading the record…</p>
        : !(log.entries ?? []).length && !log.before ? <p className="quiet">Nothing written yet. The box above adds the first entry.</p>
          : <ul className="plain ovNotes">
            {(log.entries ?? []).map(n => <li key={n.id}>
              <div className="row spread wrap"><small>{when(n.at)}{n.by && ` · ${n.by}`}</small>
                <div className="row">{n.about.map(a => <Badge variant="outline" key={a}>{named(a)}</Badge>)}
                  <Button size="icon-xs" variant="ghost" aria-label={`Remove the note of ${when(n.at)}`} onClick={() => ask(n)}><Trash2 /></Button></div></div>
              <Markdown text={n.text} /></li>)}
            {log.before && <li><small>Written before this experiment kept a record</small><Markdown text={log.before} /></li>}
          </ul>}
    </Panel>
    {asking && <Confirm title="Remove this note?" text="The rest of the record is untouched. This cannot be undone." action="Remove the note"
      onClose={() => ask(undefined)} onDone={() => act(() => send("DELETE", `experiments/${key}/notes/${asking.id}`))} />}</>
}

/* The write-up, built from what this experiment holds and nothing else. It is generated rather
   than written, so it can be regenerated after any change and still be true; and it ends by
   saying what it cannot show, because a stated gap is usable and a hidden one is not. */
function Report({ view }: { view: View }) {
  const key = view.experiment.id
  const [text, setText] = useState(""), [busy, setBusy] = useState(false), [error, setError] = useState("")
  async function make() {
    setBusy(true); setError("")
    try { setText((await get<{ text: string }>(`experiments/${key}/report`)).text) }
    catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
  return <section>
    <div className="row spread wrap"><h3>Report of this experiment<Tip title="Report of this experiment">
      <p>Everything this experiment holds, as one document: the question, what was expected, the models and their exact versions, the data and who confirmed it, every stage with its objective and what it was held against, every go that was kept or dropped, and every measured number with the range it is probably in.</p>
      <p>It is built from the records, never composed. Where there is no answer it says so, and it ends with a list of what it cannot show. Make it again whenever anything changes.</p></Tip></h3>
      <div className="row wrap">
        <Button size="sm" variant="secondary" disabled={busy} onClick={make}><FileText />{busy ? "Building…" : text ? "Build it again" : "Build the report"}</Button>
        {text && <><CopyButton text={text} /><Button size="sm" variant="secondary" asChild>
          <a href={`/api/experiments/${key}/report?download=true`} download><Download />Download</a></Button></>}
      </div></div>
    <Problem text={error} />
    {!text && !busy && <div className="stEmpty"><strong>No report has been built yet</strong><p>It is put together when you ask for it, from what the experiment holds at that moment. Build it again after anything changes.</p></div>}
    {text && <Markdown text={text} />}
  </section>
}
