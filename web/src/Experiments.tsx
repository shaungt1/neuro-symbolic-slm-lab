import { useEffect, useState, type ReactNode } from "react"
import { ArrowRight, Bot, Eye, CheckCircle2, Circle, Download, FileText, FolderOpen, Layers3, Plus, Send, Sparkles, Trash2, Wrench } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { useKept, useLab } from "./session"
import { Confirm, CopyButton, Label, ListInput, Problem, Tip, useDraft, Safe } from "./parts"
import { DataTab, DocumentsTab, Review } from "./Files"
import { Markdown } from "./Markdown"
import { Tests } from "./Tests"
import { looks } from "./Home"
import { Planned } from "./Wizard"
import { Designed, Shared } from "./Designer"
import { StagesTab, StageStrip } from "./Stages"
import { ScriptsTab } from "./Scripts"
import { MeasuresTab } from "./Measures"
import { ToolsTab } from "./Tools"
import { HistoryTab } from "./History"
import { Preview } from "./Preview"
import { Lookup } from "./Explain"
import { display, get, plural, say, send, size, when, type Capability, type CapabilityKind, type Experiment, type Held, type Kinds, type Payload, type Run, type Summary, type Turn, type View } from "./types"

/* In the order in which the work is done. Each tab carries a short label for its button and a
   lead-in that is SHOWN on the page, because somebody opening this tab for the first time has
   no other way of knowing what it is for or when they would use it. */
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
  ["tests", "Tests", "Every scored test, and how two compare",
    "Every scored test this experiment has run: what was asked, what the model answered, what it scored, and how any two runs compare question by question. A test is read-only once it has finished."],
  ["measures", "Measurements", "Every number so far, run beside run",
    "Every measurement this experiment has produced, in the order the runs were made, with the margin of error on each. This is where you see whether a change really moved a number or whether the run simply went well."],
  ["history", "History", "Everything that happened, in order",
    "Everything that has happened in this experiment, oldest first, together with every chat held while one of its models was loaded. Nothing here is edited; it is the record."],
  ["notes", "Notes", "Your notes, the conclusion and the write-up",
    "Your own notes, the conclusion you draw once the question has an answer, and the full write-up built from everything the experiment holds."],
] as const

/* The loaded experiment: what it is about, its files, what it adds and what it found. */
export function Profile() {
  const { view, setView, go, refresh, tab: first, models } = useLab(), shown = view!
  const [kept, setTab] = useKept(shown.experiment.id + ".tab", "overview"), [help, setHelp] = useState(false)
  useEffect(() => { if (first) setTab(first === "chats" ? "history" : first) }, [first])
  const tab = tabs.some(t => t[0] === kept) ? kept : "overview"
  const done = (v: View) => { setView(v); refresh() }, e = shown.experiment, [Icon, look] = looks[e.goal] ?? looks.open
  return <div className="page wide"><div className={"profileHead look-" + look}><span className="expIcon"><Icon /></span><div><small className="mint">{e.id} · {e.status}</small><h1>{e.name}</h1>{(e.description || e.question) && <p>{e.description || e.question}</p>}</div>
      <div className="row wrap"><Button variant="secondary" onClick={() => go("Visualizer")}><Layers3 />Visualize</Button><Button onClick={() => go("Chat")}>Open Chat<ArrowRight /></Button></div></div>
    <Tabs value={tab} onValueChange={setTab} className="tabbed"><TabsList>{tabs.map(([id, name, what]) => { const n = count(shown, id); return <TabsTrigger key={id} value={id} title={what}>{name}{n > 0 && <small>{n}</small>}</TabsTrigger> })}</TabsList>
      {/* Shown, not hidden. A heading marked sr-only left every tab with nothing on screen to
          say what it was for, which is the single thing people asked about most. */}
      {tabs.map(([id, name, what, lead]) => <TabsContent key={id + "-head"} value={id} className="tabIntro" forceMount={undefined}>
        <h2>{name}</h2><p className="lede">{what}</p><p>{lead}</p></TabsContent>)}
      <TabsContent value="overview"><Overview view={shown} done={done} open={setTab} help={() => setHelp(true)} /></TabsContent>
      <TabsContent value="stages"><Safe><StagesTab view={shown} done={done} open={setTab} /></Safe></TabsContent>
      <TabsContent value="models"><ModelsTab view={shown} done={done} open={setTab} /></TabsContent>
      <TabsContent value="data"><DataTab view={shown} done={done} open={setTab} /></TabsContent>
      <TabsContent value="tools"><Safe><ToolsTab view={shown} done={done} open={setTab} help={() => setHelp(true)} /></Safe></TabsContent>
      <TabsContent value="scripts"><Safe><ScriptsTab view={shown} done={done} /></Safe></TabsContent>
      <TabsContent value="documents"><DocumentsTab view={shown} done={done} /></TabsContent>
      <TabsContent value="capabilities"><Safe><Capabilities view={shown} done={done} open={setTab} /></Safe></TabsContent>
      <TabsContent value="tests"><Tests view={shown} /></TabsContent>
      <TabsContent value="measures"><Safe><MeasuresTab view={shown} open={setTab} /></Safe></TabsContent>
      <TabsContent value="history"><HistoryTab view={shown} open={setTab} chats={<Chats view={shown} />} /></TabsContent>
      <TabsContent value="notes"><Notes view={shown} done={done} /></TabsContent></Tabs>
    {help && <Helper view={shown} done={done} close={() => setHelp(false)} />}</div>
}
const count = (v: View, tab: string) => ({ stages: v.experiment.stages?.length ?? 0, models: v.experiment.models.length + v.made.length, data: v.experiment.resources.filter(r => r.kind !== "document").length, documents: v.experiment.resources.filter(r => r.kind === "document").length, capabilities: v.experiment.capabilities.length, tests: v.counts.tests, measures: v.counts.tests, history: 0 })[tab] ?? 0

/* --- Overview */
function Overview({ view, done, open, help }: { view: View; done: (v: View) => void; open: (tab: string) => void; help: () => void }) {
  const { kinds } = useLab()
  const e = view.experiment, [d, set, dirty, undo] = useDraft<Experiment>(e), [error, setError] = useState("")
  const task = (part: Partial<Experiment["task"]>) => set({ task: { ...d.task, ...part } })
  const open_ = view.steps.filter(s => !s.done && !s.optional).length
  async function save() { setError(""); try { done(await send<View>("PATCH", "experiments/" + e.id, { name: d.name, description: d.description, wanted: d.wanted, goal: d.goal, status: d.status, question: d.question, expectation: d.expectation, task: d.task, success: d.success, local_only: d.local_only })) } catch (x) { setError(say(x)) } }
  return <><StageStrip view={view} open={open} /><section><h3>{open_ ? `${plural(open_, "thing")} still missing` : "Ready to test"}<Tip title="What is missing">Worked out from the goal and the capabilities you chose. Optional steps never block anything.</Tip></h3>
    <div className="steps-list">{view.steps.map(s => <button key={s.label} className={s.done ? "done" : s.optional ? "optional" : ""} onClick={() => open(s.tab)}>{s.done ? <CheckCircle2 /> : <Circle />}<span><strong>{s.label}{s.optional && !s.done && <small>optional</small>}</strong><small>{s.why}</small></span><ArrowRight /></button>)}</div></section>
    <section><h3>The plan<Tip title="The plan">
    <p>What this experiment is trying to find out, what you expect to happen, and how an answer will be judged. Write it before you run anything.</p>
    <p>Saying the expectation first is what stops a result being explained after the fact. The final test locks this, so any later change to it shows in the report.</p></Tip></h3>{view.plan_changed && <p className="failed">The plan was changed after the final test was opened on {when(e.plan_lock!.at)}. The report says so.</p>}
      <div className="fields"><Label text="Name"><input aria-label="Name" value={d.name} onChange={x => set({ name: x.target.value })} /></Label>
        <Label text="Goal" tip={kinds?.goals.find(g => g.id === d.goal)?.text}><select value={d.goal} onChange={x => set({ goal: x.target.value })}>{kinds?.goals.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}</select></Label>
        <Label text="Status" tip={<><p><strong>draft</strong> being set up. Nothing has been measured yet.</p><p><strong>active</strong> being worked on now.</p><p><strong>concluded</strong> the question has an answer. Kept for reading and comparing.</p><p><strong>archived</strong> finished and out of the way.</p></>}><select value={d.status} onChange={x => set({ status: x.target.value })}>{["draft", "active", "concluded", "archived"].map(s => <option key={s}>{s}</option>)}</select></Label>
        <Label text="Target score in percent" tip="The share of right answers that would count as success."><input type="number" min={0} max={100} value={d.success.target == null ? "" : Math.round(d.success.target * 100)} onChange={x => set({ success: { ...d.success, target: x.target.value === "" ? null : +x.target.value / 100 } })} /></Label></div>
      <Label text="What is it about?"><Textarea aria-label="Description" value={d.description} onChange={x => set({ description: x.target.value })} /></Label><Label text="What do you want to find out?"><Textarea value={d.question} onChange={x => set({ question: x.target.value })} /></Label><Label text="What do you expect?"><Textarea value={d.expectation} onChange={x => set({ expectation: x.target.value })} /></Label>
      <label className="row toggle"><input type="checkbox" checked={d.local_only} onChange={x => set({ local_only: x.target.checked })} /><span><strong>Keep everything on this computer</strong><small>The assistant cannot send anything from this experiment to an outside service.</small></span></label></section>
    <section><h3>Still to find or make<Tip title="Still to find or make">
    <p>Things this experiment needs and does not have yet: data to prepare, a file to be sent, a decision to take.</p>
    <p>Write them here and they appear in the brief you hand to whoever prepares the data, so nothing is carried in somebody's head.</p></Tip></h3><Planned kind="other" all value={d.wanted ?? []} onChange={wanted => set({ wanted })} hint="A model, file, format or anything else" /></section>
    <section><h3>Asking and marking<Tip title="Asking and marking">Every test question is asked with these instructions, and every answer is marked in this way. Changing it changes what a score means.</Tip></h3>
      {e.plugin ? <p>This experiment has its own code for asking and grading: <code>plugins/{e.plugin}.py</code>, in its own folder. Change it on the Capabilities tab.</p> : <><Label text="Instructions given with every question"><Textarea value={d.task.instructions} onChange={x => task({ instructions: x.target.value })} placeholder="For example: Answer with yes, no or ask." /></Label>
        <div className="fields"><Label text="An answer is right when" tip={kinds?.scoring[d.task.scoring]}><select value={d.task.scoring} onChange={x => task({ scoring: x.target.value })}>{Object.entries(kinds?.scoring ?? {}).map(([k, t]) => <option key={k} value={k}>{t.replace(/\.$/, "")}</option>)}</select></Label>
          {d.task.scoring === "label" && <Label text="Allowed answers" tip="Separate them with commas. Precision, recall and F1 are worked out for each one."><ListInput value={d.task.labels} onChange={labels => task({ labels })} /></Label>}
          {d.task.scoring === "json" && <><Label text="Fields that must match" tip="Leave this empty to compare every field of the right answer."><ListInput value={d.task.fields} onChange={fields => task({ fields })} /></Label><Label text="Field that names the decision" tip="Precision, recall and F1 are worked out for its values."><input value={d.task.label_field} onChange={x => task({ label_field: x.target.value })} /></Label></>}
          {["label", "json"].includes(d.task.scoring) && <Label text="The answer that matters most" tip="For example eligible. Its precision and recall are shown on their own."><input value={d.task.positive} onChange={x => task({ positive: x.target.value })} /></Label>}
          {d.task.scoring === "number" && <Label text="Allowed difference"><input type="number" min={0} step="any" value={d.task.tolerance} onChange={x => task({ tolerance: +x.target.value })} /></Label>}</div></>}</section>
    {dirty && <div className="saveBar row spread"><span>You have changes that are not saved.</span><div className="row"><Button variant="secondary" onClick={undo}>Undo</Button><Button onClick={save}>Save</Button></div></div>}<Problem text={error} />
    <section><h3><Bot />Get the data prepared<Tip title="Data brief">A complete description of what this experiment needs: the goal, the exact file formats and the rules for good data. Give it to any AI or person. Bring the files back as a zip on the Data tab.</Tip></h3>
      <div className="row wrap"><Button size="sm" onClick={help}><Sparkles />Draft it with the assistant</Button><CopyButton label="Copy the data brief" text={() => get<string>(`experiments/${e.id}/brief`)} /><Button size="sm" variant="secondary" asChild><a href={"data:text/markdown;charset=utf-8,"} onClick={async x => { x.preventDefault(); const text = await get<string>(`experiments/${e.id}/brief`), a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" })); a.download = e.id + "-brief.md"; a.click(); URL.revokeObjectURL(a.href) }}><Download />Download the brief</a></Button></div></section>
    <section><h3><FolderOpen />Folder on this computer<Tip title="Folder on this computer">An experiment is an ordinary folder. You can open it in the file explorer, copy it or back it up. Change its files through the lab, so that the lab can check them.</Tip></h3><code>{view.folder}</code><p>Created {when(e.created)}. Changed {when(e.updated)}. <code>experiment.yaml</code> in this folder describes everything. The other folders hold its files, models, tests and chats.</p><div className="row"><CopyButton label="Copy the path" text={view.folder} /><Button size="sm" variant="secondary" asChild><a href={`/api/experiments/${e.id}/export`} download><Download />Export as zip</a></Button></div><p className="small">The zip leaves out model weights, because they are very large.</p></section></>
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
  return <Dialog open onOpenChange={v => !v && !busy && close()}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>Draft data with the assistant</DialogTitle><DialogDescription>{assistant?.connected ? `${assistant.name}${assistant.model ? " · " + assistant.model : ""}. ${assistant.leaves ? "Your message, the data brief and the files you tick are sent to this service." : "Everything stays on this computer."}` : "No assistant is connected. Everything can also be done by hand."}</DialogDescription>
    {!assistant?.connected ? <Button onClick={() => { close(); openSettings("Assistant") }}>Connect an assistant</Button> : <>
      <div className="helper">{!turns.length && <p>It already has the data brief. Tell it what the experiment is about, or ask it to interview you. What it writes is a draft: you check every file before it joins.</p>}{turns.map((t, i) => <div key={i} className={t.role}>{t.role === "user" ? t.content : <Markdown text={t.content} />}</div>)}{busy && <p>Working…</p>}</div>
      {held && <Review view={view} held={held} setHeld={setHeld} done={done} from={`${assistant.name} ${assistant.model ?? ""}`.trim() + ", not checked"} />}
      {readable.length > 0 && <details><summary>Files it may read ({attached.length})</summary><div className="checks">{readable.map(r => <label className="row" key={r.id}><input type="checkbox" checked={attached.includes(r.id)} onChange={x => attach(x.target.checked ? [...attached, r.id] : attached.filter(a => a !== r.id))} />{r.name}</label>)}</div></details>}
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
  return <><section><div className="row spread wrap"><div><h3>Models it starts from<Tip title="Models it starts from">
    <p>The untouched models this experiment works with. They belong to the whole lab, are only ever read, and are never changed by anything done here.</p>
    <p>Anything done to one makes a new copy that belongs to this experiment alone. Add the models your stages need; a stage can only start from one that is listed here.</p></Tip></h3><p>Originals are only read. Whatever is done to one makes a new copy, which is listed below.</p></div><Button size="sm" onClick={() => add(true)}><Plus />Add a model</Button></div><Problem text={error} />
      {!used.length && <div className="stEmpty"><strong>No model chosen yet</strong><p>Choose the model you want to study or change.</p></div>}
      {used.map(m => typeof m === "string" ? <div className="fileRow" key={m}><div><strong>{m}</strong><small className="note">This model is not known on this computer.</small></div><Button size="sm" variant="ghost" onClick={() => ask(m)}>Take out</Button></div> :
        <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>{size(m.bytes)} · {m.ready ? "on this computer" : "not downloaded yet"}{m.layers ? ` · ${m.layers} layers` : ""}</small><small>{where(m.id).length ? "Used in: " + where(m.id).join(", ") : "Not used in a stage yet"}</small></div><Button size="sm" variant="secondary" disabled={!m.ready} onClick={() => visualize(m.id)}><Layers3 />Look inside</Button><Button size="sm" variant="ghost" onClick={() => ask(m.id)} aria-label={`Take ${m.name} out of this experiment`}>Take out</Button></div>)}</section>
    <section><h3>Models it made<Tip title="Models it made">
    <p>Every model and adapter this experiment produced, each saying what it was made from and by which operation.</p>
    <p>They belong to this experiment. No other experiment is offered them, and the lab refuses to use one from somewhere else.</p></Tip></h3>{!made.length && !view.adapters.length && <><p>None yet. A stage that trains, shrinks or rebuilds a model puts its result here.</p><div><Button size="sm" variant="secondary" onClick={() => open("stages")}>Open the stages<ArrowRight /></Button></div></>}
      {made.map(m => <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>Made from {name(m.parent) ?? "an original"}{m.method && " by " + m.method} · {size(m.bytes)}</small>{(m.reason || from(m.id)) && <small>{[from(m.id) && "Stage: " + from(m.id), m.reason].filter(Boolean).join(" · ")}</small>}</div><Button size="sm" variant="secondary" disabled={!m.ready} onClick={() => visualize(m.id)}><Layers3 />Look inside</Button></div>)}
      {view.adapters.map(a => <div className="fileRow" key={a}><div><strong>{a}</strong><small>An add-on (adapter). It is loaded together with {name(models.find(m => m.adapters.includes(a))?.id) ?? "its model"} and changes how that model answers.{from(a) && " Stage: " + from(a)}</small></div></div>)}</section>
    {adding && <Dialog open onOpenChange={add}><DialogContent className="reader sm:max-w-2xl"><DialogTitle>Add a model to this experiment</DialogTitle><DialogDescription>The experiment only points to the original. Nothing is copied, changed or started.</DialogDescription>
      {rest.map(m => <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>{size(m.bytes)} · {m.ready ? "on this computer" : "not downloaded yet"}{m.note && " · " + m.note}</small></div><Button size="sm" variant="secondary" aria-label={`Add ${m.name}`} onClick={() => { add(false); change([...e.models, m.id]) }}><Plus />Add</Button></div>)}{!rest.length && <p>Every original on this computer is already part of this experiment.</p>}
      <div><Button size="sm" variant="ghost" onClick={() => go("Models")}>Download another model</Button></div></DialogContent></Dialog>}
    {asking && <Confirm title={`Take ${name(asking)} out of this experiment?`} text={where(asking).length ? `It is still used in: ${where(asking).join(", ")}. Those stages cannot run until you choose another model there. The model itself stays on this computer.` : "The model itself stays on this computer. You can add it again at any time."} action="Take it out" onClose={() => ask(undefined)} onDone={() => change(e.models.filter(m => m !== asking))} />}</>
}

/* --- What it adds to a model */
function Capabilities({ view, done, open }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const { kinds, experiments, openPipeline, view: loaded } = useLab()
  const [d, set, dirty, undo] = useDraft({ caps: view.experiment.capabilities }), [error, setError] = useState(""), [add, setAdd] = useState(false), [previewing, preview] = useState(false), key = view.experiment.id
  const change = (id: string, part: Partial<Capability>) => set({ caps: d.caps.map(c => c.id === id ? { ...c, ...part } : c) })
  const act = async (work: () => Promise<View>) => { setError(""); try { done(await work()) } catch (e) { setError(say(e)) } }
  const save = () => act(() => send<View>("PATCH", "experiments/" + key, { capabilities: d.caps }))
  /* An older server, or a page held open through an update, may not send these yet. The tab still
     has to open, so each list falls back to empty instead of blanking the page. */
  const offers = view.offers ?? [], own = view.own ?? [], shared = view.shared ?? []
  const plugins = view.plugins ?? { own: [], shared: [] }, allowed = view.experiment.allowed ?? []
  const broken = [...(view.own_problems ?? []), ...(view.lab_problems ?? [])]
  return <><div className="row spread wrap tabHead"><p>Each capability is switched on or off by itself in Chat and in tests, so you can see what it adds.</p><div className="row wrap">{d.caps.length > 0 && <Button size="sm" variant="secondary" disabled={dirty} title={dirty ? "Save your changes first" : ""} onClick={() => preview(true)}><Eye />Preview what they do</Button>}<Button size="sm" disabled={dirty} title={dirty ? "Save your changes first" : ""} onClick={() => setAdd(true)}><Plus />Add a capability</Button></div></div><Problem text={error} />
    {!d.caps.length && !view.experiment.plugin && <section><div className="stEmpty"><strong>No capability yet</strong><p>A capability gives the model something it does not have by itself: facts from a graph, rules it must follow, or a check of its answer. To measure a model as it is, you need none.</p><div><Button onClick={() => setAdd(true)}><Plus />Add a capability</Button></div></div></section>}
    {d.caps.map(c => { const k = offers.find(x => x.id === c.kind), lent = shared.find(x => x.id === c.kind)
      if (!k) return <section key={c.id}><h3>{c.name}</h3><p className="failed" role="alert">This capability does not work now, because its method is missing here: {c.kind}. {lent ? "It is one of the lab's shared methods, and this experiment does not have it at the moment." : "The program that defines it is not in the extensions folder of this experiment, or it could not be loaded."}</p><div className="row wrap">{lent && <Button size="sm" onClick={() => act(() => send<View>("PATCH", "experiments/" + key, { allowed: [...allowed, c.kind] }))}>Give this experiment the method {lent.name}</Button>}<Button size="sm" variant="secondary" onClick={() => set({ caps: d.caps.filter(x => x.id !== c.id) })}><Trash2 />Remove {c.name}</Button></div></section>
      return <section key={c.id}><div className="row spread wrap"><h3>{c.name}<Tip title={k.name}><p>{k.how}</p><p><b>{k.place}.</b> {kinds?.places.find(p => p.id === k.where)?.text}</p><p><b>How to prove it helps:</b> {k.proof}</p>{k.runtime && <p>Works with {k.runtime === "gguf" ? "GGUF" : "PyTorch"} models only.</p>}</Tip></h3><div className="row"><span className={"tag" + (view.problems[c.id] ? " s-planned" : "")}>{view.problems[c.id] ? "not ready" : k.status === "ready" ? "ready" : k.status === "code" ? "needs code" : "by training"}</span><Button size="icon-sm" variant="ghost" title={"Remove " + c.name} onClick={() => set({ caps: d.caps.filter(x => x.id !== c.id) })} aria-label={"Remove " + c.name}><Trash2 /></Button></div></div>
      {view.problems[c.id]?.map(p => <p className="failed" key={p}>Missing: {p}</p>)}
      <div className="fields"><Label text="Name"><input value={c.name} onChange={x => change(c.id, { name: x.target.value })} /></Label>
        {k.needs.filter(n => n.kind !== "questions").map(n => { const files = view.experiment.resources.filter(r => r.kind === n.kind), type = kinds?.resources.find(r => r.id === n.kind)?.name ?? n.kind; return <Label key={n.role} text={type + (n.required ? " (needed)" : " (optional)")} tip={n.why}>{files.length || c.uses[n.role] ? <select aria-label={type} value={c.uses[n.role] ?? ""} onChange={x => { const { [n.role]: _, ...rest } = c.uses; change(c.id, { uses: x.target.value ? { ...rest, [n.role]: x.target.value } : rest }) }}><option value="">Choose…</option>{files.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}</select> : <Button size="sm" variant="secondary" onClick={() => open(n.kind === "document" ? "documents" : "data")}>Add this file first</Button>}</Label> })}
        {k.settings.map(s => { const put = (v: unknown) => change(c.id, { settings: { ...c.settings, [s.name]: v } }), now = c.settings[s.name] ?? s.default ?? ""; return <Label key={s.name} text={s.label} wide={s.kind === "longtext"}>{s.kind === "choice" && s.options ? <select value={String(now)} onChange={x => put(x.target.value)}>{s.options.map(o => <option key={o}>{o}</option>)}</select> : s.kind === "longtext" ? <Textarea value={String(now)} onChange={x => put(x.target.value)} /> : <input type={s.kind === "number" ? "number" : "text"} min={s.min} max={s.max} value={String(now)} onChange={x => put(s.kind === "number" ? +x.target.value : x.target.value)} />}</Label> })}</div>
      <Label text="What it should do here"><Textarea value={c.description} placeholder={k.summary} onChange={x => change(c.id, { description: x.target.value })} /></Label><Label text="What you expect it to change"><input value={c.expected} onChange={x => change(c.id, { expected: x.target.value })} /></Label>
      {k.pipelines.length > 0 && loaded?.experiment.id === key && <div className="row"><Button size="sm" variant="secondary" onClick={() => openPipeline(k.pipelines[0])}><Wrench />Train it under Pipelines</Button></div>}</section> })}
    <section className="private">
      <h3>This experiment's own code<Tip title="This experiment's own code">
        <p>Python kept in this experiment's folder. No other experiment can see it, name it or copy it.</p>
        <p>A capability goes in <code>extensions/</code>, and the way this experiment asks and grades goes in <code>plugins/</code>. Both are read again whenever you change the file.</p>
        <p>Move a file to the lab's own <code>lab/extensions/</code> only once a second experiment needs the same thing.</p></Tip></h3>
      <p className="quiet">{view.folder}</p>
      {own.map(id => { const k = offers.find(x => x.id === id); return <div className="fileRow" key={id}><div><strong>extensions/{id}.py</strong><small>{k?.summary ?? "A capability only this experiment can use."}</small></div><span className="tag">private capability</span></div> })}
      {!own.length && <p>No capability of its own yet. Put one in <code>extensions/</code> and it appears here. The README in the folder says how.</p>}
      <Label text="How it asks and grades" tip="The lab's own task reads this experiment's files. Choose a plug-in only when files cannot say how to ask or grade: records of your own, your own answer format or your own rules.">
        <select aria-label="How it asks and grades" value={view.experiment.plugin ?? ""}
          onChange={x => act(() => send<View>("PATCH", "experiments/" + key, { plugin: x.target.value }))}>
          <option value="">The lab's own task, from this experiment's files</option>
          {plugins.own.map(n => <option key={n} value={n}>plugins/{n}.py — this experiment's own</option>)}
          {plugins.shared.map(n => <option key={n} value={n}>{n} — shared by every experiment</option>)}
        </select></Label>
      {!plugins.own.length && !plugins.shared.length && <p className="quiet">To add one, write <code>plugins/&lt;name&gt;.py</code> in the folder above, ending with <code>TASK = YourClass</code>, then choose it here.</p>}
      {broken.map(p => <p className="failed" key={p}>This file would not load, so its capability is missing: {p}</p>)}
    </section>
    <Designed view={view} done={done} />
    <Shared reload={async () => done(await get<View>("experiments/" + key))} />
    <section><details><summary><b>Shared methods this experiment may use</b> ({allowed.length} of {shared.length})</summary><h3>Shared methods handed to this experiment<Tip title="Shared methods handed to this experiment">
      <p>An experiment starts with none of the lab's shared methods, the same way the lab starts with none of the experiment's. Nothing is offered here until you put it here, and what you put here is written into this experiment's own file.</p>
      <p>Adding a capability from the shared set hands its method over at the same time, so the two can never disagree. Taking one away changes the list only: a capability already added keeps working.</p></Tip></h3>
      <p>{allowed.length ? `${allowed.length} of the lab's ${shared.length} shared methods are available here.` : `None of the lab's ${shared.length} shared methods yet. This experiment is offered only what it defined itself.`} Click one to hand it over or take it back.</p>
      <div className="options">{shared.map(s => { const on = allowed.includes(s.id); return <button key={s.id} className={on ? "on" : ""} aria-pressed={on}
        onClick={() => act(() => send<View>("PATCH", "experiments/" + key, { allowed: flip(allowed, s.id) }))}><strong>{s.name}</strong><span>{s.place}</span></button> })}</div>
    </details></section>
    {view.experiment.plugin && <section><h3>Built into this experiment<Tip title="Built into this experiment">
    <p>Capabilities that come with the plug-in this experiment uses for asking and grading, rather than ones added here.</p>
    <p>They cannot be removed one by one. Change the plug-in above and this list changes with it.</p></Tip></h3>{view.techniques.map(t => <div className="fileRow" key={t.id}><div><strong>{t.name}</strong><small>{t.summary}</small></div>{t.runtime && <span className="tag">{t.runtime === "gguf" ? "GGUF models" : "PyTorch"}</span>}</div>)}</section>}
    {dirty && <div className="saveBar row spread"><span>You have changes that are not saved.</span><div className="row"><Button variant="secondary" onClick={undo}>Undo</Button><Button onClick={save}>Save</Button></div></div>}
    {previewing && <Dialog open onOpenChange={preview}><DialogContent className="reader sm:max-w-5xl"><DialogTitle>Preview the capabilities</DialogTitle><DialogDescription>What each one adds to a question, and whether its program works.</DialogDescription><Preview view={view} /></DialogContent></Dialog>}
    {add && <AddCapability own={offers.filter(k => own.includes(k.id) || (view.experiment.designs ?? []).some(x => x.id === k.id))} files={view.experiment.resources.map(r => r.kind)} close={() => setAdd(false)} pick={kind => { setAdd(false); act(() => send<View>("POST", `experiments/${key}/capabilities`, { kind })) }}>
      <Borrow others={experiments.filter(e => e.id !== key && e.capabilities > 0)} take={(source, capability) => { setAdd(false); act(() => send<View>("POST", `experiments/${key}/capabilities`, { source, capability })) }} /></AddCapability>}</>
}

/* Every method that can be added, its own first, with what each one needs and whether that is already here. */
function AddCapability({ own, files, close, pick, children }: { own: CapabilityKind[]; files: string[]; close: () => void; pick: (kind: string) => void; children: ReactNode }) {
  const { kinds } = useLab(), [all, set] = useState<Kinds>(), [error, setError] = useState("")
  useEffect(() => { get<Kinds>("kinds").then(set).catch(e => setError(say(e))) }, [])
  const file = (id: string) => kinds?.resources.find(r => r.id === id)?.name ?? id
  const card = (k: CapabilityKind) => <div className="own" key={k.id}><button onClick={() => pick(k.id)}><strong>{k.name}{k.status !== "ready" && <span className="tag s-planned">{k.status === "code" ? "needs code" : "by training"}</span>}</strong><span>{k.summary}</span>
    <small>{k.needs.length ? "Needs: " + k.needs.map(n => `${file(n.kind)}${n.required ? "" : " (optional)"}${files.includes(n.kind) ? ", which you have" : ""}`).join("; ") : "Needs no file"}</small></button><Lookup name={k.name} /></div>
  const rest = (all?.capabilities ?? []).filter(k => !own.some(o => o.id === k.id))
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>Add a capability</DialogTitle><DialogDescription>Choose a method. It is added to this experiment only. You connect its files and settings next, and nothing runs yet.</DialogDescription><Problem text={error} />
    {!all && !error && <p role="status">Reading the methods…</p>}
    {own.length > 0 && <div><h3>Made in this experiment<Tip title="Made in this experiment">
    <p>Capabilities defined here, either from one of the described methods or from nothing at all. They belong to this experiment alone.</p>
    <p>Pick one to add it. The "i" beside a capability says what it is, what it needs and how to prove it helped.</p></Tip></h3><div className="options">{own.map(card)}</div></div>}
    {kinds?.places.filter(p => rest.some(k => k.where === p.id)).map(p => <div key={p.id}><h3>{p.name}</h3><p className="quiet">{p.text}</p><div className="options">{rest.filter(k => k.where === p.id).map(card)}</div></div>)}
    {children}</DialogContent></Dialog>
}

function Borrow({ others, take }: { others: Summary[]; take: (source: string, capability: string) => void }) {
  const [from, setFrom] = useState(""), [caps, setCaps] = useState<Capability[]>([])
  useEffect(() => { setCaps([]); if (from) get<View>("experiments/" + from).then(v => setCaps(v.experiment.capabilities)).catch(() => undefined) }, [from])
  if (!others.length) return null
  return <div><h4>Copy one from another experiment<Tip title="Copying">The capability and its files are copied. Afterwards the two experiments stay separate.</Tip></h4><div className="row wrap"><select aria-label="Other experiment" value={from} onChange={e => setFrom(e.target.value)}><option value="">Choose an experiment…</option>{others.map(e => <option key={e.id} value={e.id}>{e.id} {e.name}</option>)}</select>{caps.map(c => <Button key={c.id} size="sm" variant="secondary" onClick={() => take(from, c.id)}><Plus />{c.name}</Button>)}</div></div>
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

function Notes({ view, done }: { view: View; done: (v: View) => void }) {
  const e = view.experiment, [d, set, dirty, undo] = useDraft({ notes: e.notes, conclusion: e.conclusion }), [edit, setEdit] = useState(false), [error, setError] = useState("")
  const field = (k: "notes" | "conclusion", name: string, hint: string) => <section><h3>{name}</h3>{edit ? <Textarea aria-label={name} className="tall" value={d[k]} onChange={x => set({ [k]: x.target.value })} /> : d[k] ? <Markdown text={d[k]} /> : <p>{hint}</p>}</section>
  return <><div className="row tabHead">{edit ? <><Button size="sm" disabled={!dirty} onClick={async () => { try { done(await send<View>("PATCH", "experiments/" + e.id, d)); setEdit(false); setError("") } catch (x) { setError(say(x)) } }}>Save</Button><Button size="sm" variant="secondary" onClick={() => { undo(); setEdit(false) }}>Cancel</Button></> : <Button size="sm" variant="secondary" onClick={() => setEdit(true)}>Edit</Button>}</div><Problem text={error} />
    {field("conclusion", "Conclusion", "Written when the experiment is finished: what was found, compared with what was expected.")}{field("notes", "Notes", "Anything worth remembering. Markdown works.")}
    <Report view={view} /></>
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
    <div className="row spread wrap"><h3>The write-up<Tip title="The write-up">
      <p>Everything this experiment holds, as one document: the question, what was expected, the models and their exact versions, the data and who confirmed it, every stage with its objective and what it was held against, every go that was kept or dropped, and every measured number with the range it is probably in.</p>
      <p>It is built from the records, never composed. Where there is no answer it says so, and it ends with a list of what it cannot show. Make it again whenever anything changes.</p></Tip></h3>
      <div className="row wrap">
        <Button size="sm" variant="secondary" disabled={busy} onClick={make}><FileText />{busy ? "Building…" : text ? "Build it again" : "Build the write-up"}</Button>
        {text && <><CopyButton text={text} /><Button size="sm" variant="secondary" asChild>
          <a href={`/api/experiments/${key}/report?download=true`} download><Download />Download</a></Button></>}
      </div></div>
    <Problem text={error} />
    {!text && !busy && <p className="quiet">Nothing is written until you ask for it, so it can never be out of date without you knowing.</p>}
    {text && <Markdown text={text} />}
  </section>
}
