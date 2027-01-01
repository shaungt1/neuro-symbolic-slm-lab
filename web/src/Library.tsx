import { useEffect, useMemo, useState, type ReactNode } from "react"
import { ArrowLeft, ArrowRight, BookOpen, Bot, Check, ExternalLink, FileUp, Inbox, ListChecks, Pencil, Plus, Search, Sparkles, Trash2, Workflow } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Lookup, MethodBrowser } from "./Explain"
import { useLab } from "./session"
import { Confirm, CopyButton, Label, Problem, Tip } from "./parts"
import { enc, get, plural, say, send, type View } from "./types"

type Fit = { state: "yes" | "needs" | "no"; stop: string[]; lacks: string[]; tried: Tried[] }
type Tried = { family: string; model: string; result: "works" | "mixed" | "fails"; what: string; evidence: string; date: string }
type Method = {
  id: string; name: string; kind: string; status: string; version: number; made_by: string; tags: string[]; goal: string; how: string; run: string; preset: Record<string, string | number | boolean>
  check: string; controls: { name: string; why: string }[]; undo: string; sources: string[]; conflicts: string[]; tried: Tried[]; targets: { kind: "improve" | "protect"; measure: string; text: string }[]; watches: string[]
  need_names: { kind: string; name: string; why: string; minimum: number; required: boolean }[]; fields: { name: string; label: string; advice: string }[]; problems: string[]; blocked: string | null; gaps: string[]; owner: string | null; fit?: Fit
}
type Tool = { id: string; name: string; kind: string; use_for: string[]; what: string; status: string; why: string; licence: string; link: string; released: string; checked: string }
type Measure = { id: string; name: string; group: string; answers: string; better: string; needs: string; caution: string; status: string }
type Rubric = { id: string; name: string; question: string; passes: string; fails: string }
type Family = { id: string; name: string; layout: string; chat: string; watch: string[]; tried: Tried[] }
type Shelf = { methods: Method[]; tools: Tool[]; measures: Measure[]; rubrics: Rubric[]; families: Family[]; problems: { file: string; problem: string }[]; kinds: Record<string, string>; status: Record<string, string> }
type Draft = { name: string; kind: string; id: string; text: string; problems: string[]; exists: boolean }
type Item = { id: string; title: string; text: string; link: string; added: string; state: string; drafts: Draft[]; drafted_by?: string }
type Task = { level: "broken" | "look" | "next"; card: string; what: string; do: string }

const plural2: Record<string, string> = { capability: "Capabilities", optimization: "Optimizations", training: "Training", architecture: "Architecture", runtime: "Running" }
const results = { works: "worked", mixed: "unclear", fails: "failed" }
const look = (s: string) => "tag" + (s === "proven" || s === "used" || s === "works" ? "" : s === "fails" || s === "avoid" || s === "retired" ? " s-no" : " s-planned")
const web = (x: string) => x.startsWith("https://")
const text = (path: string) => fetch("/api/" + path).then(async r => { if (!r.ok) throw Error((await r.json().catch(() => null))?.detail ?? "Not found"); return r.text() })

export function Library() {
  const { models, view, assistant, openSettings } = useLab()
  const key = view?.experiment.id, ready = models.filter(m => m.ready)
  const [data, setData] = useState<Shelf>(), [model, setModel] = useState(""), [open, setOpen] = useState<string>(), [tab, setTab] = useState("methods"), [error, setError] = useState(""), [items, setItems] = useState<Item[]>([]), [adding, add] = useState(false)
  const read = () => {
    get<Shelf>(`library?${key ? "experiment=" + key : ""}${model ? "&model=" + enc(model) : ""}`).then(d => { setData(d); setError("") }).catch(e => setError(say(e)))
    get<Item[]>("library/inbox").then(setItems).catch(e => setError("The inbox could not be read. " + say(e)))
  }
  useEffect(read, [key, model])
  if (!data) return <div className="page wide"><h1>Library</h1>
    {error ? <><Problem text={error} /><div><Button variant="secondary" onClick={read}>Try again</Button></div></> : <p>Reading the library…</p>}</div>
  const method = data.methods.find(m => m.id === open)
  if (method) return <MethodPage key={method.id} method={method} data={data} model={model} close={() => setOpen(undefined)} changed={read} openOther={setOpen} />
  return <div className="page wide"><div className="row spread wrap"><h1>Library</h1><Button data-guide="library.add" onClick={() => add(true)}><Plus />Add</Button></div><p>What this lab can run today: every way to change a model, how to prove that it worked, and the tools for it. Each card says what it needs, what must not get worse, and what happened when it was tried. To look up methods from research that are not built here, open the page Methods.</p><Problem text={error} />
    <Tabs value={tab} onValueChange={setTab} className="tabbed"><TabsList><TabsTrigger value="methods">Methods you can run</TabsTrigger><TabsTrigger value="tools">Tools and benchmarks</TabsTrigger><TabsTrigger value="measures">Measures</TabsTrigger><TabsTrigger value="families">Model families</TabsTrigger><TabsTrigger value="inbox">Inbox{items.length > 0 && ` (${items.length})`}</TabsTrigger><TabsTrigger value="upkeep">Upkeep</TabsTrigger></TabsList><h2 className="sr-only">Cards and lists</h2>
      <TabsContent value="methods"><Methods data={data} model={model} setModel={setModel} models={ready} open={setOpen} /></TabsContent>
      <TabsContent value="tools"><Tools tools={data.tools} /></TabsContent>
      <TabsContent value="measures"><Measures data={data} /></TabsContent>
      <TabsContent value="families">{data.families.map(f => <section key={f.id}><h3>{f.name}</h3><p>{f.layout}</p><p>{f.chat}</p>{f.watch.length > 0 && <ul className="plainList">{f.watch.map(w => <li key={w}>{w}.</li>)}</ul>}<Results rows={f.tried} /></section>)}</TabsContent>
      <TabsContent value="inbox"><InboxTab items={items} changed={read} add={() => add(true)} connected={assistant?.connected ? `${assistant.name} · ${assistant.model}` : ""} connect={() => openSettings("Assistant")} /></TabsContent>
      <TabsContent value="upkeep"><Upkeep problems={data.problems} open={setOpen} known={id => data.methods.some(m => m.id === id)} /></TabsContent></Tabs>
    {adding && <Add close={() => add(false)} done={where => { add(false); read(); if (where) setTab(where) }} />}</div>
}

function Methods({ data, model, setModel, models, open }: { data: Shelf; model: string; setModel: (m: string) => void; models: { id: string; name: string }[]; open: (id: string) => void }) {
  const [find, setFind] = useState(""), [kind, setKind] = useState(""), [status, setStatus] = useState("")
  const [browsing, browse] = useState(false)
  const q = find.trim().toLowerCase()
  const rows = data.methods.filter(m => (!kind || m.kind === kind) && (!status || m.status === status) && (!q || [m.name, m.goal, m.how, ...m.tags].join(" ").toLowerCase().includes(q)))
  return <><section><div className="fields"><Label text="Find"><div className="row"><Search /><input aria-label="Find a method" placeholder="facts, smaller, rules…" value={find} onChange={e => setFind(e.target.value)} /></div></Label>
      <div data-guide="library.fit"><Label text="Which ones fit this model" tip="Choose a model to see what can be used on it now, what is missing, and why the rest does not work."><select aria-label="Model" value={model} onChange={e => setModel(e.target.value)}><option value="">Any model</option>{models.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</select></Label></div>
      <div data-guide="library.status"><Label text="Status" tip={<>{Object.entries(data.status).map(([k, v]) => <p key={k}><strong>{k}</strong> {v}.</p>)}</>}><select aria-label="Status" value={status} onChange={e => setStatus(e.target.value)}><option value="">All</option>{Object.keys(data.status).map(s => <option key={s}>{s}</option>)}</select></Label></div></div>
    <div className="chips"><button className={"chip pick" + (kind ? "" : " on")} onClick={() => setKind("")}>All {data.methods.length}</button>{Object.keys(data.kinds).map(k => <button key={k} title={data.kinds[k]} className={"chip pick" + (kind === k ? " on" : "")} onClick={() => setKind(kind === k ? "" : k)}>{plural2[k]} {data.methods.filter(m => m.kind === k).length}</button>)}</div></section>
    <div className="row wrap"><Button size="sm" variant="secondary" onClick={() => browse(true)}><BookOpen />Browse every known method</Button>
      <small className="quiet">The catalogue describes methods that exist in the world. The cards above are what this lab can run.</small></div>
    {browsing && <MethodBrowser start={find} close={() => browse(false)} />}
    {!rows.length && <section><p>Nothing found here. The catalogue above may still describe it.</p></section>}
    <div className="catalogue">{rows.map(m => <button key={m.id} className="card" onClick={() => open(m.id)}><span className="row spread"><small>{m.kind}</small><span className={look(m.status)}>{m.status}</span></span><strong>{m.name}</strong><span>{m.goal}</span>{m.fit && <span className={"fit " + m.fit.state}>{m.fit.state === "yes" ? "Can be used now" : m.fit.state === "needs" ? "Needs: " + m.fit.lacks.join(". ") : m.fit.stop[0]}</span>}</button>)}</div></>
}

function Results({ rows }: { rows: Tried[] }) {
  const { go } = useLab()
  if (!rows.length) return null
  return <><h4>What happened when it was tried</h4>{rows.map(t => <div className="fileRow" key={t.model + t.evidence + t.what}><div><strong>{t.model}</strong><small>{t.what}. {t.date}. {web(t.evidence) ? <a href={t.evidence} target="_blank" rel="noreferrer">Source</a> : t.evidence.startsWith("test:") ? <button className="link" onClick={() => go("Tests")}>From a test in this lab</button> : "Written down in " + t.evidence}</small></div><span className={look(t.result)}>{results[t.result]}</span></div>)}</>
}

type Plan = { fit: Fit; steps: { name: string; what: string }[]; questions: { have: number; advised: number | null }; also: string[] }
function MethodPage({ method: m, data, model, close, changed, openOther }: { method: Method; data: Shelf; model: string; close: () => void; changed: () => void; openOther: (id: string) => void }) {
  const { view, setView, openPipeline, go, models } = useLab()
  const [error, setError] = useState(""), [note, setNote] = useState(""), [edit, setEdit] = useState<string>(), [busy, setBusy] = useState(false), [gone, remove] = useState(false), [plan, setPlan] = useState<Plan>(), [on, setOn] = useState(model || view?.experiment.models.find(id => models.some(x => x.id === id && x.ready)) || "")
  const key = view?.experiment.id, [area, target] = m.run.split(":"), inside = view?.experiment.capabilities.some(c => c.name === m.name)
  const act = async (work: () => Promise<string>) => { setBusy(true); setError(""); setNote(""); try { setNote(await work()) } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  useEffect(() => { setPlan(undefined); if (key && on) get<Plan>(`library/plan?method=${m.id}&model=${enc(on)}&experiment=${key}`).then(setPlan).catch(() => undefined) }, [key, on, m.version])
  const scope = m.owner ? "?experiment=" + m.owner : ""
  return <div className="page wide"><Button size="sm" variant="ghost" onClick={close}><ArrowLeft />Library</Button><div className="row spread wrap"><h1 className="row">{m.name}<Lookup name={m.name} /></h1><span className={look(m.status)}>{m.status}</span></div>
    <p>{m.goal}</p><h2 className="sr-only">About this method</h2><Problem text={error || m.problems.join(". ")} />{note && <p className="complete">{note}</p>}
    <div className="row wrap">{area === "capability" && !m.blocked && (inside ? <Button variant="secondary" onClick={() => go(inside || key ? "Experiment" : "Start")}><Check />In {key} already</Button> : key ? <Button disabled={busy} onClick={() => act(async () => { await send("POST", "library/use", { method: m.id, experiment: key }); setView(await get<View>("experiments/" + key)); const files = m.need_names.filter(n => n.required && n.kind !== "questions").map(n => n.name.toLowerCase()); return `Added to ${view!.experiment.name}. ${files.length ? "Check on the Experiments page that it has its files (" + files.join(", ") + "). Then switch" : "Switch"} it on in Chat or in a test.` })}><Plus />Add to {key}</Button> : <Button variant="secondary" onClick={() => go(inside || key ? "Experiment" : "Start")}>Load an experiment to use it</Button>)}
      {area === "pipeline" && (key ? <Button onClick={() => openPipeline(target, { ...m.preset, ...(on ? { model: on } : {}) })}><Workflow />Open in Pipelines</Button> : <Button variant="secondary" onClick={() => go(inside || key ? "Experiment" : "Start")}>Load an experiment to use it</Button>)}
      <Button variant="secondary" onClick={() => act(async () => { setEdit(await text(`library/cards/methods/${m.id}${scope}`)); return "" })}><Pencil />Edit card</Button><CopyButton label="Copy card" text={() => text(`library/cards/methods/${m.id}${scope}`)} />{!m.tried.length && <Button variant="ghost" aria-label="Remove this card" onClick={() => remove(true)}><Trash2 /></Button>}</div>
    {m.blocked && <section><h3>Not usable yet</h3><p>{m.blocked}.{m.gaps.length > 0 && ` The card still needs: ${m.gaps.join(", ")}.`}</p></section>}
    <section><h3>How it works</h3><p>{m.how || "Not written down yet."}</p>{m.fields.some(f => f.advice) && <><h4>Good values to start with</h4>{m.fields.filter(f => f.advice).map(f => <p key={f.name}><strong>{f.label}</strong> {f.advice}</p>)}</>}{Object.entries(m.preset).map(([k, v]) => <div key={k}><h4>It adds this text</h4><pre>{String(v)}</pre></div>)}{m.undo && <p><strong>To undo it</strong> {m.undo}</p>}
      {m.sources.length > 0 && <div className="row wrap">{m.sources.map(s => <a key={s} className="row" href={web(s) ? s : undefined} target="_blank" rel="noreferrer">{s.replace(/^https:\/\//, "")}<ExternalLink /></a>)}</div>}<div className="chips">{m.tags.map(t => <span className="chip" key={t}>{t}</span>)}<span className="chip">version {m.version}</span>{m.made_by && <span className="chip">{m.made_by}</span>}{m.owner && <span className="chip">only in {m.owner}</span>}</div></section>
    {(m.targets.length > 0 || m.need_names.length > 0) && <section><h3>When it counts as a success<Tip title="Targets">A test compares two runs that differ only in this method. Every line must hold, with enough questions that luck is ruled out. You can change the numbers on the card.</Tip></h3>
      {m.targets.map(t => <div className="fileRow" key={t.kind + t.measure}><div><strong>{t.text}</strong><small>{t.kind === "improve" ? "What must get better" : "What must not get worse"}</small></div></div>)}{m.watches.length > 0 && <p>Also look at: {m.watches.join(", ")}.</p>}
      {m.need_names.length > 0 && <><h4>Files it needs</h4>{m.need_names.map(n => <p key={n.kind + n.why}><strong>{n.name}{n.minimum > 1 && `, at least ${n.minimum}`}</strong> {n.why}</p>)}</>}</section>}
    {m.controls.length > 0 && <section><h3><ListChecks />How to test it fairly</h3>{key ? <Label text="On which model"><select aria-label="On which model" value={on} onChange={e => setOn(e.target.value)}><option value="">Choose…</option>{models.filter(x => x.ready).map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</select></Label> : <p className="small">Load an experiment to see this plan for your own model and questions.</p>}
      <ol className="steps2">{(plan?.steps ?? [...m.controls.map(c => ({ name: "Compare with", what: c.name + (c.why ? ". " + c.why : "") })), ...(m.check ? [{ name: "Often forgotten", what: m.check }] : [])]).map((s, i) => <li key={i}><strong>{s.name}</strong> {s.what}</li>)}</ol>
      {plan && <>{plan.fit.stop.map(s => <p className="failed" key={s}>{s}.</p>)}{plan.fit.lacks.map(s => <p className="note" key={s}>Missing: {s}</p>)}{plan.questions.advised && <p>You have {plural(plan.questions.have, "development question")}. About {plan.questions.advised.toLocaleString()} are needed to prove that nothing got worse by more than this card allows. With fewer, the result will often be "not enough evidence".</p>}<div><Button size="sm" onClick={() => go("Tests")}>Go to the tests<ArrowRight /></Button></div></>}</section>}
    {m.tried.length > 0 && <section><h3 className="sr-only">Results so far</h3><Results rows={m.tried} /></section>}
    {m.conflicts.length > 0 && <section><p>Do not combine it with {m.conflicts.map(c => <button className="link" key={c} onClick={() => openOther(c)}>{data.methods.find(x => x.id === c)?.name ?? c}</button>)}.</p></section>}
    {edit !== undefined && <Editor title={"Edit " + m.name} start={edit} experiment={m.owner} close={() => setEdit(undefined)} saved={() => { setEdit(undefined); changed() }} />}
    {gone && <Confirm title={`Remove ${m.name}?`} text="The card goes to runs/trash. Nothing else changes." action="Remove" onClose={() => remove(false)} onDone={() => act(async () => { await send("DELETE", `library/cards/methods/${m.id}${scope}`); close(); changed(); return "" })} />}</div>
}

function Editor({ title, start, close, saved, experiment, item, by }: { title: string; start: string; close: () => void; saved: () => void; experiment?: string | null; item?: string; by?: string }) {
  const [body, setBody] = useState(start), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  async function save() { setBusy(true); setError(""); try { await send("POST", "library/cards", { text: body, experiment: experiment ?? null, item: item ?? "", by: by ?? "" }); saved() } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>{title}</DialogTitle><DialogDescription>The lab checks every name and number in the card before it saves. A changed card gets a new version.</DialogDescription>
    <Textarea aria-label="Card" className="codeEdit" spellCheck={false} value={body} onChange={e => setBody(e.target.value)} /><Problem text={error} /><div className="row spread"><Button variant="secondary" onClick={close}>Cancel</Button><Button disabled={busy || !body.trim()} onClick={save}><Check />Check and save</Button></div></DialogContent></Dialog>
}

function Tools({ tools }: { tools: Tool[] }) {
  const [find, setFind] = useState(""), [use, setUse] = useState(""), [status, setStatus] = useState("")
  const uses = useMemo(() => [...new Set(tools.flatMap(t => t.use_for))].sort(), [tools]), q = find.trim().toLowerCase()
  const rows = tools.filter(t => (!use || t.use_for.includes(use)) && (!status || t.status === status) && (!q || [t.name, t.what, t.why, ...t.use_for].join(" ").toLowerCase().includes(q)))
  return <section><div className="fields"><Label text="Find"><input aria-label="Find a tool" value={find} onChange={e => setFind(e.target.value)} /></Label><Label text="For"><select aria-label="For" value={use} onChange={e => setUse(e.target.value)}><option value="">Everything</option>{uses.map(u => <option key={u}>{u}</option>)}</select></Label>
      <Label text="Status" tip="Used: part of the lab. Optional: installed when needed. Candidate: worth trying, not part of the lab. Avoid: looked at, and there is a reason against it."><select aria-label="Tool status" value={status} onChange={e => setStatus(e.target.value)}><option value="">All</option>{["used", "optional", "candidate", "avoid"].map(s => <option key={s}>{s}</option>)}</select></Label></div>
    <p className="small">{plural(rows.length, "entry").replace("entrys", "entries")}. Nothing here is installed or downloaded by itself.</p>
    <div className="table"><table><thead><tr><th>Name</th><th>What it does</th><th>Licence</th><th>Last release</th><th /></tr></thead><tbody>{rows.map(t => <tr key={t.id}><td><a href={t.link} target="_blank" rel="noreferrer">{t.name}</a><small>{t.kind}</small></td><td>{t.what}<small>{t.why}</small></td><td>{t.licence}</td><td>{t.released || "—"}</td><td><span className={look(t.status)}>{t.status}</span></td></tr>)}</tbody></table></div></section>
}

function Measures({ data }: { data: Shelf }) {
  const groups = [...new Set(data.measures.map(m => m.group))]
  return <>{groups.map(g => <section key={g}><h3>{g}</h3>{data.measures.filter(m => m.group === g).map(m => <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>{m.answers}{m.needs && " Needs: " + m.needs + "."}{m.caution && " Careful: " + m.caution}</small></div><span className={look(m.status === "planned" ? "idea" : "used")}>{m.status === "planned" ? "not built" : m.better + " is better"}</span></div>)}</section>)}
    <section><h3>What a judge looks for<Tip title="Judged by an AI or a person">For qualities that code cannot see. An AI judge has to pass an exam against your own marks before its marks count.</Tip></h3>{data.rubrics.map(r => <div key={r.id}><h4>{r.name}</h4><p>{r.question}</p><p><strong>Passes</strong> {r.passes}</p><p><strong>Fails</strong> {r.fails}</p></div>)}</section></>
}

/* One draft card: what is wrong with it, and the choice to keep it. */
function DraftRow({ draft: d, item, by, saved }: { draft: Draft; item?: string; by?: string; saved: () => void }) {
  const [open, setOpen] = useState(false)
  return <div className="fileRow"><div><strong>{d.name}</strong><small>{d.exists ? "The library already has this one. Saving makes a new version. " : ""}{d.problems.length ? "To correct: " + d.problems.join(". ") : "Complete and checked."}</small></div><Button size="sm" variant={d.problems.length ? "secondary" : "default"} onClick={() => setOpen(true)}>{d.problems.length ? "Correct" : "Look and save"}</Button>
    {open && <Editor title={d.name} start={d.text} item={item} by={by} close={() => setOpen(false)} saved={() => { setOpen(false); saved() }} />}</div>
}

function InboxTab({ items, changed, add, connected, connect }: { items: Item[]; changed: () => void; add: () => void; connected: string; connect: () => void }) {
  return <><section><h3><Inbox />Raw material<Tip title="Inbox">Links, ideas, papers and notes. They wait here until someone turns them into cards. This list stays on this computer and is not put into Git.</Tip></h3><p>Throw anything in here first, and sort it out later. There are four ways to turn it into cards: write the card yourself, let the assistant in this app do it, give the instructions to any other AI and paste its answer, or ask the agent in your code editor to work through the inbox.</p>
      <div className="row wrap"><Button size="sm" onClick={add}><Plus />Add</Button>{!connected && <Button size="sm" variant="secondary" onClick={connect}><Bot />Connect an assistant</Button>}<CopyButton label="Copy the task for your code editor" text="Follow .agents/skills/curate-library/SKILL.md and work through the library inbox." /></div></section>
    {!items.length && <section><p>The inbox is empty.</p></section>}{items.map(i => <Raw key={i.id} item={i} changed={changed} connected={connected} />)}</>
}

function Raw({ item: i, changed, connected }: { item: Item; changed: () => void; connected: string }) {
  const [error, setError] = useState(""), [busy, setBusy] = useState(false), [paste, setPaste] = useState<string>()
  const act = async (work: () => Promise<unknown>) => { setBusy(true); setError(""); try { await work(); setPaste(undefined); changed() } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  return <section><div className="row spread wrap"><h3>{i.title}</h3><span className="tag s-planned">{i.state === "drafted" ? "has drafts" : "new"}</span></div>{i.link && <a className="row" href={i.link} target="_blank" rel="noreferrer">{i.link}<ExternalLink /></a>}{i.text && <details><summary>Show the text ({i.text.length.toLocaleString()} characters)</summary><pre>{i.text.slice(0, 6000)}{i.text.length > 6000 && "…"}</pre></details>}
    {i.drafts.map((d, n) => <DraftRow key={n} draft={d} item={i.id} by={i.drafted_by} saved={changed} />)}<Problem text={error} />
    {paste !== undefined && <><Textarea aria-label="Answer of the AI" placeholder="Paste the whole answer here" value={paste} onChange={e => setPaste(e.target.value)} /><div><Button size="sm" disabled={busy || !paste.trim()} onClick={() => act(() => send("POST", `library/inbox/${i.id}/answer`, { text: paste }))}>Check this answer</Button></div></>}
    <div className="row wrap">{connected && <Button size="sm" disabled={busy} title={"Sends this text to " + connected} onClick={() => act(() => send("POST", `library/inbox/${i.id}/draft`))}><Sparkles />{busy ? "Working…" : "Draft with " + connected}</Button>}<CopyButton label="Copy for another AI" text={() => text("library/brief?item=" + i.id)} /><Button size="sm" variant="secondary" onClick={() => setPaste(paste === undefined ? "" : undefined)}>Paste an answer</Button><Button size="sm" variant="ghost" disabled={busy} onClick={() => act(() => send("PATCH", "library/inbox/" + i.id, { state: "dropped" }))}>Not useful</Button></div></section>
}

function Upkeep({ problems, open, known }: { problems: Shelf["problems"]; open: (id: string) => void; known: (id: string) => boolean }) {
  const [rows, setRows] = useState<Task[]>(), [error, setError] = useState("")
  useEffect(() => { get<Task[]>("library/audit").then(setRows).catch(e => setError(say(e))) }, [problems.length])
  const names = { broken: "Broken", look: "Worth a look", next: "Next steps" }
  return <><section><h3><ListChecks />Keeping the library in order<Tip title="Upkeep">Worked out again each time you open this tab. The same list comes from ./start.sh library audit, so an agent can work through it every day.</Tip></h3><p>{rows ? rows.some(r => r.level === "broken") ? "Something needs a correction." : `Nothing is broken. ${plural(rows.length, "thing")} could be done next.` : "Checking…"}</p><Problem text={error} /></section>
    {(["broken", "look", "next"] as const).map(level => { const mine = rows?.filter(r => r.level === level) ?? []; return mine.length > 0 && <section key={level}><h3>{names[level]} ({mine.length})</h3>{mine.map((r, n) => <div className="fileRow" key={n}><div>{known(r.card) ? <button className="link" onClick={() => open(r.card)}>{r.card}</button> : <strong>{r.card}</strong>}<small>{r.what}. {r.do}.</small></div></div>)}</section> })}</>
}

type Row = { row: number; name: string; becomes: string; why: string; id: string }
const kinds: [string, string][] = [["method", "A method"], ["tool", "A tool, package or benchmark"], ["rubric", "Something a judge looks for"], ["family", "A model family"]]
function Add({ close, done }: { close: () => void; done: (tab?: string) => void }) {
  const [form, set] = useState({ text: "", link: "", title: "" }), [error, setError] = useState(""), [busy, setBusy] = useState(false), [file, setFile] = useState<File>(), [found, setFound] = useState<{ rows: Row[]; summary: string }>(), [drafts, setDrafts] = useState<Draft[]>(), [paste, setPaste] = useState(""), [edit, setEdit] = useState<string>()
  const act = async (work: () => Promise<unknown>) => { setBusy(true); setError(""); try { await work() } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  const post = async <T,>(path: string, f: File) => { const r = await fetch("/api/" + path, { method: "POST", body: f }); const body = await r.json(); if (!r.ok) throw Error(body.detail); return body as T }
  const table = (f: File, apply: boolean) => act(async () => { setFile(f); setFound(await post(`library/import?name=${enc(f.name)}&apply=${apply}`, f)); if (apply) done("methods") })
  const Tab = ({ value, children }: { value: string; children: ReactNode }) => <TabsTrigger value={value}>{children}</TabsTrigger>
  if (edit !== undefined) return <Editor title="New card" start={edit} close={close} saved={() => done()} />
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>Add to the library</DialogTitle><DialogDescription>Something raw goes to the inbox. Something finished is checked and saved.</DialogDescription>
    <Tabs defaultValue="raw" className="tabbed" onValueChange={() => setError("")}><TabsList><Tab value="raw">Idea, link or document</Tab><Tab value="many">A table</Tab><Tab value="ai">With another AI</Tab><Tab value="hand">Write a card</Tab></TabsList>
      <TabsContent value="raw" className="stack"><Label text="Text"><Textarea aria-label="Text" placeholder="An idea, notes, or the text of an article" value={form.text} onChange={e => set({ ...form, text: e.target.value })} /></Label><div className="fields"><Label text="Link (optional)"><input aria-label="Link" placeholder="https://" value={form.link} onChange={e => set({ ...form, link: e.target.value })} /></Label><Label text="Title (optional)"><input aria-label="Title" value={form.title} onChange={e => set({ ...form, title: e.target.value })} /></Label></div>
        <div className="row wrap"><Button disabled={busy || !(form.text.trim() || form.link.trim())} onClick={() => act(async () => { await send("POST", "library/inbox", form); done("inbox") })}><Inbox />Put into the inbox</Button><label className="fileButton"><FileUp />Or choose a PDF, Word or text file<input type="file" accept=".pdf,.docx,.md,.txt,.html,.json,.yaml,.yml,.csv" onChange={e => { const f = e.target.files?.[0]; if (f) act(async () => { await post("library/inbox/file?name=" + enc(f.name), f); done("inbox") }) }} /></label></div></TabsContent>
      <TabsContent value="many" className="stack"><p>One row per method or tool. Excel, CSV, TSV, JSON and YAML work. Useful columns: name, kind, goal, how, changes, makes, improves, protects, needs, controls, undo, sources. A target is written like <code>accuracy 5 points; size_gb 50%</code>. Complete rows become drafts, thin rows become ideas, and rows without a goal go to the inbox.</p><label className="fileButton"><FileUp />{file?.name ?? "Choose a table"}<input type="file" accept=".xlsx,.csv,.tsv,.json,.jsonl,.yaml,.yml" onChange={e => { const f = e.target.files?.[0]; if (f) table(f, false) }} /></label>
        {found && <><strong>{found.summary}</strong><div className="table short"><table><tbody>{found.rows.map(r => <tr key={r.row}><td>{r.row}</td><td>{r.name}<small>{r.why}</small></td><td><span className={look(r.becomes === "problem" ? "avoid" : r.becomes === "draft" || r.becomes === "tool" ? "used" : "idea")}>{r.becomes}</span></td></tr>)}</tbody></table></div><div><Button disabled={busy || !found.rows.some(r => ["draft", "idea", "tool", "inbox"].includes(r.becomes))} onClick={() => table(file!, true)}><Check />Bring these in</Button></div></>}</TabsContent>
      <TabsContent value="ai" className="stack"><p>Copy the instructions into ChatGPT, Claude or any other AI, together with your material. They hold the template, the allowed names and a list of what the library already has. Then paste the answer here.</p><div><CopyButton label="Copy the instructions" text={() => text("library/brief")} /></div><Textarea aria-label="Answer" placeholder="Paste the whole answer here" value={paste} onChange={e => setPaste(e.target.value)} /><div><Button disabled={busy || !paste.trim()} onClick={() => act(async () => { const r = await send<{ drafts: Draft[] }>("POST", "library/check", { text: paste }); if (!r.drafts.length) throw Error("There is no card in this text"); setDrafts(r.drafts) })}>Check this answer</Button></div>{drafts?.map((d, n) => <DraftRow key={n} draft={d} by="AI draft" saved={() => done()} />)}</TabsContent>
      <TabsContent value="hand" className="stack"><p>Start from a template. Every line says what belongs there.</p><div className="row wrap">{kinds.map(([k, n]) => <Button key={k} variant="secondary" onClick={() => act(async () => setEdit(await text("library/templates/" + k)))}>{n}</Button>)}</div></TabsContent></Tabs><Problem text={error} /></DialogContent></Dialog>
}
