/* The Library: three shelves. What runs here (LibraryUse.tsx), the reference book (Methods.tsx), and the background. */
import { useEffect, useMemo, useState, type ReactNode } from "react"
import { BookOpen, Bot, Check, ExternalLink, FileUp, Inbox, ListChecks, Plus, Ruler, Sparkles, Wrench } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Pick } from "./Pick"
import { About } from "./About"
import { Editor, Results, look, text, type Measure, type Shelf, type Tool } from "./cards"
import { MethodPage, Ready } from "./LibraryUse"
import { Book } from "./Methods"
import { useKept, useLab } from "./session"
import { CopyButton, Label, Problem, Tip } from "./parts"
import { enc, get, plural, say, send, type Methods as Catalogue } from "./types"
import "./library.css"

type Draft = { name: string; kind: string; id: string; text: string; problems: string[]; exists: boolean }
type Item = { id: string; title: string; text: string; link: string; added: string; state: string; drafts: Draft[]; drafted_by?: string }
type Task = { level: "broken" | "look" | "next"; card: string; what: string; do: string }

/* Three shelves, because people come here with three different questions. */
const SHELVES = [
  { id: "use", icon: Wrench, name: "Ready to use", ask: "I want to change or improve a model.", what: "Methods that are built into this lab. Open one, and a button adds it to your experiment or opens it in Pipelines." },
  { id: "book", icon: BookOpen, name: "Look it up", ask: "I am looking for an idea, or want to know what something means.", what: "A reference book of methods from research. Reading it changes nothing. You can build a method from it in your experiment." },
  { id: "background", icon: Ruler, name: "Measures, tools and new cards", ask: "I want to know what a number means, or add something.", what: "What a test can count, which tools and public tests exist, what is known about each kind of model, and where you add your own." },
] as const

function Overview() {
  return <About title="What the Library is for" label="What is this page?" intro="The Library is the knowledge of this lab about changing and testing language models. It has three shelves, and only the first one holds things that run."
    parts={[
      { name: "Ready to use", text: <>Everything this lab can do to a model today. Each method has a card. The card says how the method works, what it needs, what must not get worse, and how to test it fairly. Its main button really does something: it adds the method to your experiment, or opens it in Pipelines with your model filled in.</> },
      { name: "Look it up", text: <>A reference book about methods that are described in research and practice. Use it to find ideas, or to understand a word. Nothing in it runs by itself. Entries that this lab can already run are marked, and lead to the first shelf. Any other entry can be turned into a capability of your experiment. Some of those work at once, and the others give you a file to write the code in.</> },
      { name: "Measures, tools and new cards", text: <>The background: what every number of a test means and when it misleads, the programs and public tests that were looked at, what is special about each family of models, and the place where you add your own methods.</> },
      { name: "What a card is", text: <>One file with a fixed form that describes one method, tool or measure. Because the form is fixed, the lab can check it: a card cannot call itself proven without a result that can be opened.</> },
      { name: "What this page never does", text: <>It does not change a model. That happens in Pipelines, or through the capabilities of your experiment, and only after you start it.</> },
    ]} />
}

export function Library() {
  const { models, view, assistant, openSettings, tab: asked } = useLab()
  const key = view?.experiment.id, ready = models.filter(m => m.ready)
  const [data, setData] = useState<Shelf>(), [model, setModel] = useState(""), [open, setOpen] = useState<string>(), [error, setError] = useState(""), [items, setItems] = useState<Item[]>([]), [adding, add] = useState(false)
  const [shelf, setShelf] = useKept("library.shelf", "use"), [part, setPart] = useKept("library.part", "measures"), [total, count] = useState<number>()
  useEffect(() => { if (asked && SHELVES.some(s => s.id === asked)) { setShelf(asked); setOpen(undefined) } }, [asked])
  const read = () => {
    get<Shelf>(`library?${key ? "experiment=" + key : ""}${model ? "&model=" + enc(model) : ""}`).then(d => { setData(d); setError("") }).catch(e => setError(say(e)))
    get<Item[]>("library/inbox").then(setItems).catch(e => setError("The inbox could not be read. " + say(e)))
  }
  useEffect(read, [key, model])
  useEffect(() => { get<Catalogue>("catalogue?limit=1").then(c => count(c.counts?.total)).catch(() => undefined) }, [])
  if (!data) return <div className="page wide"><h1>Library</h1>
    {error ? <><Problem text={error} /><div><Button variant="secondary" onClick={read}>Try again</Button></div></> : <p role="status">Reading the library…</p>}</div>
  const method = data.methods.find(m => m.id === open)
  const show = (id: string) => { setOpen(id); document.getElementById("main")?.scrollTo?.(0, 0) }
  if (method) return <MethodPage key={method.id} method={method} data={data} model={model} close={() => setOpen(undefined)} changed={read} openOther={show} />
  const size = { use: data.methods.filter(m => m.status !== "idea" && m.status !== "retired").length, book: total, background: data.measures.length + data.tools.length }
  const unit = { use: "methods you can run", book: "methods explained", background: "measures and tools" }
  return <div className="page wide library"><div className="row spread wrap"><h1>Library</h1><div className="row"><Overview /><Button data-guide="library.add" onClick={() => add(true)}><Plus />Add your own</Button></div></div>
    <p>Everything you can do to a model, and how to prove that it helped. Choose what you came for.</p><Problem text={error} />
    <Tabs value={shelf} onValueChange={setShelf}><TabsList className="shelves" aria-label="Shelves of the library" data-guide="library.shelves">{SHELVES.map(s => <TabsTrigger key={s.id} value={s.id} className="shelf"><s.icon aria-hidden /><span><strong>{s.name}</strong><em>{s.ask}</em><small>{s.what}</small>{size[s.id] !== undefined && <b>{size[s.id]} {unit[s.id]}</b>}</span></TabsTrigger>)}</TabsList>
      <TabsContent value="use"><Ready data={data} model={model} setModel={setModel} models={ready} open={show} look_up={() => setShelf("book")} /></TabsContent>
      <TabsContent value="book"><Book openCard={show} /></TabsContent>
      <TabsContent value="background"><Tabs value={part} onValueChange={setPart} className="tabbed"><TabsList><TabsTrigger value="measures">Measures</TabsTrigger><TabsTrigger value="tools">Tools and benchmarks</TabsTrigger><TabsTrigger value="families">Model families</TabsTrigger><TabsTrigger value="inbox">Inbox{items.length > 0 && ` (${items.length})`}</TabsTrigger><TabsTrigger value="upkeep">Upkeep</TabsTrigger></TabsList><h2 className="sr-only">Background</h2>
        <TabsContent value="measures"><p>A measure is one thing a test can count, such as how many answers are fully right. Each line says which question the number answers, and when it can mislead you. The Tests page shows these numbers for your own tests.</p><Measures data={data} /></TabsContent>
        <TabsContent value="tools"><p>Programs and public question sets that were looked at for this lab, with their licence and the reason for the decision. This is a list to read. Nothing in it is installed or downloaded when you open it.</p><Tools tools={data.tools} /></TabsContent>
        <TabsContent value="families"><p>Models of one family are built in the same way, so what works or fails for one often does for the others. Read the entry of your model before you remove layers, compress it or train it.</p>{data.families.map(f => <section key={f.id}><h3>{f.name}</h3><p>{f.layout}</p><p>{f.chat}</p>{f.watch.length > 0 && <><h4>Be careful with this</h4><ul className="plainList">{f.watch.map(w => <li key={w}>{w}.</li>)}</ul></>}<Results rows={f.tried} /></section>)}</TabsContent>
        <TabsContent value="inbox"><InboxTab items={items} changed={read} add={() => add(true)} connected={assistant?.connected ? `${assistant.name} · ${assistant.model}` : ""} connect={() => openSettings("Assistant")} /></TabsContent>
        <TabsContent value="upkeep"><Upkeep problems={data.problems} open={show} known={id => data.methods.some(m => m.id === id)} /></TabsContent></Tabs></TabsContent></Tabs>
    {adding && <Add close={() => add(false)} done={where => { add(false); read(); if (where === "methods") setShelf("use"); else if (where) { setShelf("background"); setPart(where) } }} />}</div>
}

function Tools({ tools }: { tools: Tool[] }) {
  const [find, setFind] = useState(""), [use, setUse] = useState(""), [status, setStatus] = useState("")
  const uses = useMemo(() => [...new Set(tools.flatMap(t => t.use_for))].sort(), [tools]), q = find.trim().toLowerCase()
  const rows = tools.filter(t => (!use || t.use_for.includes(use)) && (!status || t.status === status) && (!q || [t.name, t.what, t.why, ...t.use_for].join(" ").toLowerCase().includes(q)))
  return <section><div className="fields"><Label text="Find"><Input aria-label="Find a tool" value={find} onChange={e => setFind(e.target.value)} /></Label><Label text="For"><Pick aria-label="For" value={use} onChange={e => setUse(e.target.value)}><option value="">Everything</option>{uses.map(u => <option key={u}>{u}</option>)}</Pick></Label>
      <Label text="Status" tip="Used: part of the lab. Optional: installed when needed. Candidate: worth trying, not part of the lab. Avoid: looked at, and there is a reason against it."><Pick aria-label="Tool status" value={status} onChange={e => setStatus(e.target.value)}><option value="">All</option>{["used", "optional", "candidate", "avoid"].map(s => <option key={s}>{s}</option>)}</Pick></Label></div>
    <p className="small">{plural(rows.length, "entry").replace("entrys", "entries")}. Nothing here is installed or downloaded by itself.</p>
    <div className="table"><table><thead><tr><th>Name</th><th>What it does</th><th>Licence</th><th>Last release</th><th /></tr></thead><tbody>{rows.map(t => <tr key={t.id}><td><a href={t.link} target="_blank" rel="noreferrer">{t.name}</a><small>{t.kind}</small></td><td>{t.what}<small>{t.why}</small></td><td>{t.licence}</td><td>{t.released || "—"}</td><td><span className={look(t.status)}>{t.status}</span></td></tr>)}</tbody></table></div></section>
}

/* Every measure the lab can count, in one place, each one explaining itself in full.
   The owner asked for a documentation section holding all of them rather than only the handful an
   experiment happens to use. The words are the card's own, the same ones the information icon shows
   on a scorecard, in a test and in the report, so none of them can drift apart. */
function Measures({ data }: { data: Shelf }) {
  const groups = [...new Set(data.measures.map(m => m.group))]
  const ready = data.measures.filter(m => m.status !== "planned")
  return <><p className="quiet">{plural(ready.length, "measure")} the lab can count today, in {plural(groups.length, "group")}. Open one to read how it is worked out, a worked example with real numbers, why it is taken, what it costs and where it misleads you. A measure cannot be marked ready without all five.</p>
    {groups.map(g => <section key={g}><h3>{g}</h3>{data.measures.filter(m => m.group === g).map(m => <MeasureRow key={m.id} m={m} />)}</section>)}
    <section><h3>What a judge looks for<Tip title="Judged by an AI or a person">For qualities that code cannot see. An AI judge has to pass an exam against your own marks before its marks count.</Tip></h3>{data.rubrics.map(r => <div key={r.id}><h4>{r.name}</h4><p>{r.question}</p><p><strong>Passes</strong> {r.passes}</p><p><strong>Fails</strong> {r.fails}</p></div>)}</section></>
}

/* One measure, closed to a line and open to its whole card. Closed by default, because a reader
   scanning forty-three of them wants the names first; nothing is hidden behind a second page. */
function MeasureRow({ m }: { m: Measure }) {
  const planned = m.status === "planned"
  const said: [string, string][] = [["How it is worked out", m.formula], ["An example", m.example],
    ["Why it is taken", m.why], ["Where it misleads", m.caution], ["What it costs", m.cost],
    ["What it needs", m.needs]]
  return <details className="fileRow measureRow">
    <summary><div><strong>{m.name}</strong><small>{m.answers}</small></div>
      <span className={look(planned ? "idea" : "used")}>{planned ? "not built" : m.better + " is better"}</span></summary>
    {planned
      ? <p className="quiet">Described but not built yet. Nothing in the lab counts this, and no test reports it.</p>
      : said.filter(([, v]) => v).map(([k, v]) => <p key={k}><strong>{k}.</strong> {v}</p>)}
  </details>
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
    {(["broken", "look", "next"] as const).map(level => { const mine = rows?.filter(r => r.level === level) ?? []; return mine.length > 0 && <section key={level}><h3>{names[level]} ({mine.length})<Tip title={names[level]}>{
      level === "broken" ? "Cards the lab cannot use as they stand: something they name does not exist, or they claim a status their own contents do not support. Nothing here runs until it is fixed."
      : level === "look" ? "Cards that work but say less than they should — a method with no test written for it, or a measure with no caution. They are usable; they are just not yet worth trusting in a report."
      : "Nothing is wrong with these. They are the next things worth doing if you want the library to say more than it does today."
    }</Tip></h3>{mine.map((r, n) => <div className="fileRow" key={n}><div>{known(r.card) ? <button className="link" onClick={() => open(r.card)}>{r.card}</button> : <strong>{r.card}</strong>}<small>{r.what}. {r.do}.</small></div></div>)}</section> })}</>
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
      <TabsContent value="raw" className="stack"><Label text="Text"><Textarea aria-label="Text" placeholder="An idea, notes, or the text of an article" value={form.text} onChange={e => set({ ...form, text: e.target.value })} /></Label><div className="fields"><Label text="Link (optional)"><Input aria-label="Link" placeholder="https://" value={form.link} onChange={e => set({ ...form, link: e.target.value })} /></Label><Label text="Title (optional)"><Input aria-label="Title" value={form.title} onChange={e => set({ ...form, title: e.target.value })} /></Label></div>
        <div className="row wrap"><Button disabled={busy || !(form.text.trim() || form.link.trim())} onClick={() => act(async () => { await send("POST", "library/inbox", form); done("inbox") })}><Inbox />Put into the inbox</Button><label className="fileButton"><FileUp />Or choose a PDF, Word or text file<input type="file" accept=".pdf,.docx,.md,.txt,.html,.json,.yaml,.yml,.csv" onChange={e => { const f = e.target.files?.[0]; if (f) act(async () => { await post("library/inbox/file?name=" + enc(f.name), f); done("inbox") }) }} /></label></div></TabsContent>
      <TabsContent value="many" className="stack"><p>One row per method or tool. Excel, CSV, TSV, JSON and YAML work. Useful columns: name, kind, goal, how, changes, makes, improves, protects, needs, controls, undo, sources. A target is written like <code>accuracy 5 points; size_gb 50%</code>. Complete rows become drafts, thin rows become ideas, and rows without a goal go to the inbox.</p><label className="fileButton"><FileUp />{file?.name ?? "Choose a table"}<input type="file" accept=".xlsx,.csv,.tsv,.json,.jsonl,.yaml,.yml" onChange={e => { const f = e.target.files?.[0]; if (f) table(f, false) }} /></label>
        {found && <><strong>{found.summary}</strong><div className="table short"><table><tbody>{found.rows.map(r => <tr key={r.row}><td>{r.row}</td><td>{r.name}<small>{r.why}</small></td><td><span className={look(r.becomes === "problem" ? "avoid" : r.becomes === "draft" || r.becomes === "tool" ? "used" : "idea")}>{r.becomes}</span></td></tr>)}</tbody></table></div><div><Button disabled={busy || !found.rows.some(r => ["draft", "idea", "tool", "inbox"].includes(r.becomes))} onClick={() => table(file!, true)}><Check />Bring these in</Button></div></>}</TabsContent>
      <TabsContent value="ai" className="stack"><p>Copy the instructions into ChatGPT, Claude or any other AI, together with your material. They hold the template, the allowed names and a list of what the library already has. Then paste the answer here.</p><div><CopyButton label="Copy the instructions" text={() => text("library/brief")} /></div><Textarea aria-label="Answer" placeholder="Paste the whole answer here" value={paste} onChange={e => setPaste(e.target.value)} /><div><Button disabled={busy || !paste.trim()} onClick={() => act(async () => { const r = await send<{ drafts: Draft[] }>("POST", "library/check", { text: paste }); if (!r.drafts.length) throw Error("There is no card in this text"); setDrafts(r.drafts) })}>Check this answer</Button></div>{drafts?.map((d, n) => <DraftRow key={n} draft={d} by="AI draft" saved={() => done()} />)}</TabsContent>
      <TabsContent value="hand" className="stack"><p>Start from a template. Every line says what belongs there.</p><div className="row wrap">{kinds.map(([k, n]) => <Button key={k} variant="secondary" onClick={() => act(async () => setEdit(await text("library/templates/" + k)))}>{n}</Button>)}</div></TabsContent></Tabs><Problem text={error} /></DialogContent></Dialog>
}
