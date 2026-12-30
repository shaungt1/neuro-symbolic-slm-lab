import { useEffect, useState } from "react"
import { ArrowRight, Bot, CheckCircle2, Circle, Download, FolderOpen, Layers3, Plus, Send, Sparkles, Trash2, Wrench } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { useLab } from "./session"
import { CopyButton, Label, ListInput, Problem, Tip, useDraft } from "./parts"
import { DataTab, DocumentsTab, Review } from "./Files"
import { Markdown } from "./Markdown"
import { Tests } from "./Tests"
import { looks } from "./Home"
import { Kind, Planned } from "./Wizard"
import { Lookup } from "./Explain"
import { display, get, plural, say, send, size, when, type Capability, type Experiment, type Held, type Payload, type Run, type Summary, type Turn, type View } from "./types"

const tabs = [["overview", "Overview"], ["models", "Models"], ["data", "Data"], ["documents", "Documents"], ["capabilities", "Capabilities"], ["tests", "Tests"], ["chats", "Chats"], ["notes", "Notes"]] as const

/* The loaded experiment: what it is about, its files, what it adds and what it found. */
export function Profile() {
  const { view, setView, go, refresh, tab: first, models } = useLab(), shown = view!
  const [tab, setTab] = useState(first ?? "overview")
  const done = (v: View) => { setView(v); refresh() }, e = shown.experiment, [Icon, look] = looks[e.goal] ?? looks.open
  return <div className="page wide"><div className={"profileHead look-" + look}><span className="expIcon"><Icon /></span><div><small className="mint">{e.id} · {e.status}</small><h1>{e.name}</h1>{(e.description || e.question) && <p>{e.description || e.question}</p>}</div>
      <div className="row wrap"><Button variant="secondary" onClick={() => go("Visualizer")}><Layers3 />Visualize</Button><Button onClick={() => go("Chat")}>Open Chat<ArrowRight /></Button></div></div>
    <Tabs value={tab} onValueChange={setTab} className="tabbed"><TabsList>{tabs.map(([id, name]) => { const n = count(shown, id); return <TabsTrigger key={id} value={id}>{name}{n > 0 && <small>{n}</small>}</TabsTrigger> })}</TabsList>
      <TabsContent value="overview"><Overview view={shown} done={done} open={setTab} /></TabsContent>
      <TabsContent value="models"><ModelsTab view={shown} done={done} /></TabsContent>
      <TabsContent value="data"><DataTab view={shown} done={done} /></TabsContent>
      <TabsContent value="documents"><DocumentsTab view={shown} done={done} /></TabsContent>
      <TabsContent value="capabilities"><Capabilities view={shown} done={done} open={setTab} /></TabsContent>
      <TabsContent value="tests"><Tests view={shown} /></TabsContent>
      <TabsContent value="chats"><Chats view={shown} /></TabsContent>
      <TabsContent value="notes"><Notes view={shown} done={done} /></TabsContent></Tabs></div>
}
const count = (v: View, tab: string) => ({ models: v.experiment.models.length + v.made.length, data: v.experiment.resources.filter(r => r.kind !== "document").length, documents: v.experiment.resources.filter(r => r.kind === "document").length, capabilities: v.experiment.capabilities.length, tests: v.counts.tests, chats: v.counts.chats })[tab] ?? 0

/* --- Overview */
function Overview({ view, done, open }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const { kinds } = useLab()
  const e = view.experiment, [d, set, dirty, undo] = useDraft<Experiment>(e), [error, setError] = useState(""), [help, setHelp] = useState(false)
  const task = (part: Partial<Experiment["task"]>) => set({ task: { ...d.task, ...part } })
  const open_ = view.steps.filter(s => !s.done && !s.optional).length
  async function save() { setError(""); try { done(await send<View>("PATCH", "experiments/" + e.id, { name: d.name, description: d.description, wanted: d.wanted, goal: d.goal, status: d.status, question: d.question, expectation: d.expectation, task: d.task, success: d.success, local_only: d.local_only })) } catch (x) { setError(say(x)) } }
  return <><section><h3>{open_ ? `${plural(open_, "thing")} still missing` : "Ready to test"}<Tip title="What is missing">Worked out from the goal and the capabilities you chose. Optional steps never block anything.</Tip></h3>
    <div className="steps-list">{view.steps.map(s => <button key={s.label} className={s.done ? "done" : s.optional ? "optional" : ""} onClick={() => open(s.tab)}>{s.done ? <CheckCircle2 /> : <Circle />}<span><strong>{s.label}{s.optional && !s.done && <small>optional</small>}</strong><small>{s.why}</small></span><ArrowRight /></button>)}</div></section>
    <section><h3>The plan</h3>{view.plan_changed && <p className="failed">The plan was changed after the final test was opened on {when(e.plan_lock!.at)}. The report says so.</p>}
      <div className="fields"><Label text="Name"><input aria-label="Name" value={d.name} onChange={x => set({ name: x.target.value })} /></Label>
        <Label text="Goal" tip={kinds?.goals.find(g => g.id === d.goal)?.text}><select value={d.goal} onChange={x => set({ goal: x.target.value })}>{kinds?.goals.map(g => <option key={g.id} value={g.id}>{g.name}</option>)}</select></Label>
        <Label text="Status" tip={<><p><strong>draft</strong> being set up. Nothing has been measured yet.</p><p><strong>active</strong> being worked on now.</p><p><strong>concluded</strong> the question has an answer. Kept for reading and comparing.</p><p><strong>archived</strong> finished and out of the way.</p></>}><select value={d.status} onChange={x => set({ status: x.target.value })}>{["draft", "active", "concluded", "archived"].map(s => <option key={s}>{s}</option>)}</select></Label>
        <Label text="Target score in percent" tip="The share of right answers that would count as success."><input type="number" min={0} max={100} value={d.success.target == null ? "" : Math.round(d.success.target * 100)} onChange={x => set({ success: { ...d.success, target: x.target.value === "" ? null : +x.target.value / 100 } })} /></Label></div>
      <Label text="What is it about?"><Textarea aria-label="Description" value={d.description} onChange={x => set({ description: x.target.value })} /></Label><Label text="What do you want to find out?"><Textarea value={d.question} onChange={x => set({ question: x.target.value })} /></Label><Label text="What do you expect?"><Textarea value={d.expectation} onChange={x => set({ expectation: x.target.value })} /></Label>
      <label className="row toggle"><input type="checkbox" checked={d.local_only} onChange={x => set({ local_only: x.target.checked })} /><span><strong>Keep everything on this computer</strong><small>The assistant cannot send anything from this experiment to an outside service.</small></span></label></section>
    <section><h3>Still to find or make</h3><Planned kind="other" all value={d.wanted ?? []} onChange={wanted => set({ wanted })} hint="A model, file, format or anything else" /></section>
    <section><h3>Asking and marking<Tip title="Asking and marking">Every test question is asked with these instructions, and every answer is marked in this way. Changing it changes what a score means.</Tip></h3>
      {e.plugin ? <p>This experiment has its own code for asking and grading: <code>plugins/{e.plugin}.py</code>, in its own folder. Change it on the Capabilities tab.</p> : <><Label text="Instructions given with every question"><Textarea value={d.task.instructions} onChange={x => task({ instructions: x.target.value })} placeholder="For example: Answer with yes, no or ask." /></Label>
        <div className="fields"><Label text="An answer is right when" tip={kinds?.scoring[d.task.scoring]}><select value={d.task.scoring} onChange={x => task({ scoring: x.target.value })}>{Object.entries(kinds?.scoring ?? {}).map(([k, t]) => <option key={k} value={k}>{t.replace(/\.$/, "")}</option>)}</select></Label>
          {d.task.scoring === "label" && <Label text="Allowed answers" tip="Separate them with commas. Precision, recall and F1 are worked out for each one."><ListInput value={d.task.labels} onChange={labels => task({ labels })} /></Label>}
          {d.task.scoring === "json" && <><Label text="Fields that must match" tip="Leave this empty to compare every field of the right answer."><ListInput value={d.task.fields} onChange={fields => task({ fields })} /></Label><Label text="Field that names the decision" tip="Precision, recall and F1 are worked out for its values."><input value={d.task.label_field} onChange={x => task({ label_field: x.target.value })} /></Label></>}
          {["label", "json"].includes(d.task.scoring) && <Label text="The answer that matters most" tip="For example eligible. Its precision and recall are shown on their own."><input value={d.task.positive} onChange={x => task({ positive: x.target.value })} /></Label>}
          {d.task.scoring === "number" && <Label text="Allowed difference"><input type="number" min={0} step="any" value={d.task.tolerance} onChange={x => task({ tolerance: +x.target.value })} /></Label>}</div></>}</section>
    {dirty && <div className="saveBar row spread"><span>You have changes that are not saved.</span><div className="row"><Button variant="secondary" onClick={undo}>Undo</Button><Button onClick={save}>Save</Button></div></div>}<Problem text={error} />
    <section><h3><Bot />Get the data prepared<Tip title="Data brief">A complete description of what this experiment needs: the goal, the exact file formats and the rules for good data. Give it to any AI or person. Bring the files back as a zip on the Data tab.</Tip></h3>
      <div className="row wrap"><Button size="sm" onClick={() => setHelp(true)}><Sparkles />Draft it with the assistant</Button><CopyButton label="Copy the data brief" text={() => get<string>(`experiments/${e.id}/brief`)} /><Button size="sm" variant="secondary" asChild><a href={"data:text/markdown;charset=utf-8,"} onClick={async x => { x.preventDefault(); const text = await get<string>(`experiments/${e.id}/brief`), a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" })); a.download = e.id + "-brief.md"; a.click(); URL.revokeObjectURL(a.href) }}><Download />Download the brief</a></Button></div></section>
    <section><h3><FolderOpen />Where it lives</h3><code>{view.folder}</code><p>Created {when(e.created)}. Changed {when(e.updated)}. <code>experiment.yaml</code> in this folder describes everything. The other folders hold its files, models, tests and chats.</p><div className="row"><CopyButton label="Copy the path" text={view.folder} /><Button size="sm" variant="secondary" asChild><a href={`/api/experiments/${e.id}/export`} download><Download />Export as zip</a></Button></div><p className="small">The zip leaves out model weights, because they are very large.</p></section>
    {help && <Helper view={view} done={done} close={() => setHelp(false)} />}</>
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
function ModelsTab({ view, done }: { view: View; done: (v: View) => void }) {
  const { models, go, openPipeline, catalog, view: loaded } = useLab()
  const [error, setError] = useState(""), e = view.experiment
  const change = async (body: Partial<Experiment>) => { setError(""); try { done(await send<View>("PATCH", "experiments/" + e.id, body)) } catch (x) { setError(say(x)) } }
  const made = models.filter(m => m.experiment === e.id)
  return <><section><div className="row spread"><h3>Originals it works with<Tip title="Originals">These files are shared by every experiment and never change. An experiment only points to them.</Tip></h3><Button size="sm" variant="secondary" onClick={() => go("Models")}>Download or inspect models</Button></div><Problem text={error} />
    <div className="options">{models.filter(m => !m.experiment).map(m => <button key={m.id} className={e.models.includes(m.id) ? "on" : ""} aria-pressed={e.models.includes(m.id)} onClick={() => change({ models: flip(e.models, m.id) })}><strong>{m.name}</strong><span>{size(m.bytes)} · {m.ready ? "on this computer" : "not downloaded"}</span></button>)}</div></section>
    <section><h3>Models and adapters it made</h3>{!made.length && !view.adapters.length && <p>None yet. Pruning, compressing and training save their results here.</p>}{made.map(m => <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>{size(m.bytes)} · from {m.parent ?? "an original"}{m.method && " · " + m.method}{m.reason && " · " + m.reason}</small></div></div>)}{view.adapters.map(a => <div className="fileRow" key={a}><div><strong>{a}</strong><small>Adapter</small></div></div>)}</section>
    <section><h3>Optimizations to try<Tip title="Optimizations">A list of intentions for this experiment. Nothing runs until you start it under Pipelines.</Tip></h3><div className="options">{catalog?.optimizations.map(o => <button key={o.id} className={e.optimizations.includes(o.id) ? "on" : ""} onClick={() => change({ optimizations: flip(e.optimizations, o.id) })}><strong>{o.name}</strong><span>{o.summary}</span></button>)}</div>{loaded?.experiment.id === e.id && <Button size="sm" variant="secondary" onClick={() => openPipeline("gguf")}><Wrench />Open Pipelines</Button>}</section></>
}

/* --- What it adds to a model */
function Capabilities({ view, done, open }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const { kinds, experiments, openPipeline, view: loaded } = useLab()
  const [d, set, dirty, undo] = useDraft({ caps: view.experiment.capabilities }), [error, setError] = useState(""), [add, setAdd] = useState(false), key = view.experiment.id
  const change = (id: string, part: Partial<Capability>) => set({ caps: d.caps.map(c => c.id === id ? { ...c, ...part } : c) })
  const act = async (work: () => Promise<View>) => { setError(""); try { done(await work()) } catch (e) { setError(say(e)) } }
  const save = () => act(() => send<View>("PATCH", "experiments/" + key, { capabilities: d.caps }))
  /* An older server, or a page held open through an update, may not send these yet. The tab still
     has to open, so each list falls back to empty instead of blanking the page. */
  const offers = view.offers ?? [], own = view.own ?? [], shared = view.shared ?? []
  const plugins = view.plugins ?? { own: [], shared: [] }, allowed = view.experiment.allowed ?? []
  const broken = [...(view.own_problems ?? []), ...(view.lab_problems ?? [])]
  return <><div className="row spread wrap tabHead"><p>Each capability is switched on or off by itself in Chat and in tests, so you can see what it adds.</p><Button size="sm" disabled={dirty} title={dirty ? "Save your changes first" : ""} onClick={() => setAdd(true)}><Plus />Add a capability</Button></div><Problem text={error} />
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
    <section><h3>Methods this experiment offers<Tip title="Methods this experiment offers">
      <p>Which of the lab's shared methods appear when you add a capability here. Narrow it so that whoever works on this experiment sees the few that fit it, instead of all {shared.length}.</p>
      <p>This changes the list only. A capability already added keeps working. The experiment's own methods are always offered and are never on this list.</p></Tip></h3>
      <p>{allowed.length ? `${allowed.length} of ${shared.length} shared methods.` : `All ${shared.length} shared methods.`} Click one to add or remove it.</p>
      <div className="options">{shared.map(s => { const on = !allowed.length || allowed.includes(s.id); return <button key={s.id} className={on ? "on" : ""} aria-pressed={on}
        onClick={() => { const next = allowed.length ? flip(allowed, s.id) : shared.filter(x => x.id !== s.id).map(x => x.id)
          /* An empty list means every shared method, so turning the last one off would switch them all back on. */
          if (!next.length) return setError("Keep at least one, or use the button below to offer them all again.")
          act(() => send<View>("PATCH", "experiments/" + key, { allowed: next })) }}><strong>{s.name}</strong><span>{s.place}</span></button> })}</div>
      {allowed.length > 0 && <div className="row"><Button size="sm" variant="secondary" onClick={() => act(() => send<View>("PATCH", "experiments/" + key, { allowed: [] }))}>Offer all {shared.length} again</Button></div>}
    </section>
    {view.experiment.plugin && <section><h3>Built into this experiment</h3>{view.techniques.map(t => <div className="fileRow" key={t.id}><div><strong>{t.name}</strong><small>{t.summary}</small></div>{t.runtime && <span className="tag">{t.runtime === "gguf" ? "GGUF models" : "PyTorch"}</span>}</div>)}</section>}
    {!d.caps.length && !view.experiment.plugin && <section><p>No capability yet. A plain test needs none.</p></section>}
    {d.caps.map(c => { const k = offers.find(x => x.id === c.kind); return k && <section key={c.id}><div className="row spread wrap"><h3>{c.name}<Tip title={k.name}><p>{k.how}</p><p><b>{k.place}.</b> {kinds!.places.find(p => p.id === k.where)?.text}</p><p><b>How to prove it helps:</b> {k.proof}</p>{k.runtime && <p>Works with {k.runtime === "gguf" ? "GGUF" : "PyTorch"} models only.</p>}</Tip></h3><div className="row"><span className={"tag" + (view.problems[c.id] ? " s-planned" : "")}>{view.problems[c.id] ? "not ready" : k.status === "ready" ? "ready" : k.status === "code" ? "needs code" : "by training"}</span><Button size="icon-sm" variant="ghost" title={"Remove " + c.name} onClick={() => set({ caps: d.caps.filter(x => x.id !== c.id) })} aria-label={"Remove " + c.name}><Trash2 /></Button></div></div>
      {view.problems[c.id]?.map(p => <p className="failed" key={p}>Missing: {p}</p>)}
      <div className="fields"><Label text="Name"><input value={c.name} onChange={x => change(c.id, { name: x.target.value })} /></Label>
        {k.needs.filter(n => n.kind !== "questions").map(n => { const files = view.experiment.resources.filter(r => r.kind === n.kind), type = kinds!.resources.find(r => r.id === n.kind)!.name; return <Label key={n.role} text={type + (n.required ? " (needed)" : " (optional)")} tip={n.why}>{files.length || c.uses[n.role] ? <select aria-label={type} value={c.uses[n.role] ?? ""} onChange={x => { const { [n.role]: _, ...rest } = c.uses; change(c.id, { uses: x.target.value ? { ...rest, [n.role]: x.target.value } : rest }) }}><option value="">Choose…</option>{files.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}</select> : <Button size="sm" variant="secondary" onClick={() => open(n.kind === "document" ? "documents" : "data")}>Add this file first</Button>}</Label> })}
        {k.settings.map(s => { const put = (v: unknown) => change(c.id, { settings: { ...c.settings, [s.name]: v } }), now = c.settings[s.name] ?? s.default ?? ""; return <Label key={s.name} text={s.label} wide={s.kind === "longtext"}>{s.kind === "choice" ? <select value={String(now)} onChange={x => put(x.target.value)}>{s.options!.map(o => <option key={o}>{o}</option>)}</select> : s.kind === "longtext" ? <Textarea value={String(now)} onChange={x => put(x.target.value)} /> : <input type={s.kind === "number" ? "number" : "text"} min={s.min} max={s.max} value={String(now)} onChange={x => put(s.kind === "number" ? +x.target.value : x.target.value)} />}</Label> })}</div>
      <Label text="What it should do here"><Textarea value={c.description} placeholder={k.summary} onChange={x => change(c.id, { description: x.target.value })} /></Label><Label text="What you expect it to change"><input value={c.expected} onChange={x => change(c.id, { expected: x.target.value })} /></Label>
      {k.pipelines.length > 0 && loaded?.experiment.id === key && <div className="row"><Button size="sm" variant="secondary" onClick={() => openPipeline(k.pipelines[0])}><Wrench />Train it under Pipelines</Button></div>}</section> })}
    {dirty && <div className="saveBar row spread"><span>You have changes that are not saved.</span><div className="row"><Button variant="secondary" onClick={undo}>Undo</Button><Button onClick={save}>Save</Button></div></div>}
    {add && <Dialog open onOpenChange={setAdd}><DialogContent className="sm:max-w-3xl"><DialogTitle>Add a capability</DialogTitle><DialogDescription>Choose a kind. You connect its files and settings afterwards.</DialogDescription>
      {kinds?.places.filter(p => offers.some(c => c.where === p.id)).map(p => <div key={p.id}><h4>{p.name}<Tip title={p.name}>{p.text}</Tip></h4><div className="options">{offers.filter(c => c.where === p.id).map(k => <div className="own" key={k.id}><Kind kind={k} click={() => { setAdd(false); act(() => send<View>("POST", `experiments/${key}/capabilities`, { kind: k.id })) }} /><Lookup name={k.name} /></div>)}</div></div>)}
      <Borrow others={experiments.filter(e => e.id !== key && e.capabilities > 0)} take={(source, capability) => { setAdd(false); act(() => send<View>("POST", `experiments/${key}/capabilities`, { source, capability })) }} /></DialogContent></Dialog>}</>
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
    {field("conclusion", "Conclusion", "Written when the experiment is finished: what was found, compared with what was expected.")}{field("notes", "Notes", "Anything worth remembering. Markdown works.")}</>
}
