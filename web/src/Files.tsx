import { useEffect, useRef, useState } from "react"
import { AlertTriangle, CheckCircle2, ClipboardCheck, Download, FileUp, Info, LoaderCircle, MoreHorizontal, Network, PenLine, ShieldCheck, TableProperties, Trash2, Upload, UserCheck } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Textarea } from "@/components/ui/textarea"
import { useLab } from "./session"
import { Confirm, CopyButton, Label, Problem, Tip } from "./parts"
import { DocumentGrid, Reader, fileUrl } from "./Reader"
import { DataProfile, Marking, Match, PublicSet } from "./Import"
import { enc, get, plural, say, send, size, upload, when, type Finding, type Held, type Report, type Resource, type ResourceKind, type View } from "./types"

/* The exact shape of one kind of file, with an example to copy. */
export function Shape({ kind }: { kind: ResourceKind }) {
  return <div className="shape"><p>{kind.what}</p><p><b>File:</b> {kind.extensions.join(", ")}. {kind.shape}</p>
    {kind.fields.length > 0 && <div className="table"><table><thead><tr><th>Field</th><th>Type</th><th>Meaning</th></tr></thead><tbody>{kind.fields.map(f => <tr key={f.name}><td><code>{f.name}</code>{f.required && <small className="mint">needed</small>}</td><td>{f.type}</td><td>{f.text}</td></tr>)}</tbody></table></div>}
    {kind.example && <div className="codeBlock"><div className="row spread"><small>Example</small><CopyButton size="xs" text={kind.example} /></div><pre>{kind.example}</pre></div>}
    {kind.rules.length > 0 && <ul>{kind.rules.map(r => <li key={r}>{r}</li>)}</ul>}</div>
}

/* Files wait here until a person confirms what each one is. */
export function Review({ view, held, setHeld, done, about = [], from = "" }: { view: View; held: Held; setHeld: (h?: Held) => void; done: (v: View, added: Resource[]) => void; about?: string[]; from?: string }) {
  const { kinds } = useLab()
  const [match, setMatch] = useState<string>(), [source, setSource] = useState(held.source ?? ""), [maker, setMaker] = useState(held.made_by ?? from), [failed, setFailed] = useState<Record<string, string>>({}), [error, setError] = useState(""), [skip, setSkip] = useState<string[]>([])
  const key = view.experiment.id, good = held.files.filter(f => !f.refused && !f.report?.errors.length && !skip.includes(f.id))
  const change = (id: string, part: Partial<Held["files"][0]>) => setHeld({ ...held, files: held.files.map(f => f.id === id ? { ...f, ...part } : f) })
  async function kindOf(id: string, kind: string) {
    try { change(id, { kind, report: await get<Report>(`uploads/${held.token}/${id}?kind=${kind}`) }) } catch (e) { setError(say(e)) }
  }
  async function add() {
    setError("")
    try {
      const r = await send<{ added: Resource[]; failed: { id: string; error: string }[]; view: View }>("POST", `experiments/${key}/uploads/${held.token}`, { files: good.map(f => ({ id: f.id, kind: f.kind, split: f.split, title: f.title, about: f.kind === "document" ? about : [] })), source, made_by: maker })
      setFailed(Object.fromEntries(r.failed.map(f => [f.id, f.error])))
      setHeld(r.failed.length ? { ...held, files: held.files.filter(f => r.failed.some(x => x.id === f.id)) } : undefined)
      done(r.view, r.added)
    } catch (e) { setError(say(e)) }
  }
  return <section className="review"><h3><ClipboardCheck />Check before adding</h3><p>The lab guessed what each file is. Correct it here. Nothing joins {key} until you press Add.</p>
    {held.files.map(f => <div className="held" key={f.id}><div className="row wrap"><input aria-label="Name" value={f.title} disabled={!!f.refused} onChange={e => change(f.id, { title: e.target.value })} />
      <select aria-label="Type" value={f.kind} disabled={!!f.refused} onChange={e => kindOf(f.id, e.target.value)}>{kinds?.resources.map(k => <option key={k.id} value={k.id}>{k.name}</option>)}</select>
      {f.kind === "questions" && <select aria-label="Purpose" title={kinds?.splits[f.split]} value={f.split} onChange={e => change(f.id, { split: e.target.value })}>{Object.keys(kinds?.splits ?? {}).map(s => <option key={s} value={s}>{s}</option>)}</select>}
      <Button size="icon-sm" variant="ghost" title="Leave this file out" onClick={() => setSkip(s => s.includes(f.id) ? s.filter(x => x !== f.id) : [...s, f.id])} aria-label="Leave this file out">{skip.includes(f.id) ? <Upload /> : <Trash2 />}</Button></div>
      <small>{f.path}{f.report?.count != null && ` · ${plural(f.report.count, "item")}`}{skip.includes(f.id) && " · left out"}</small>
      {(f.refused || failed[f.id]) && <p className="failed">{f.refused || failed[f.id]}</p>}
      {f.report?.errors.map(e => <p className="failed" key={e}>{e}</p>)}{f.report?.notes.map(n => <p className="note" key={n}>{n}</p>)}
      {f.marking && <p className="small">Its answers are marked in their own way: {kinds?.scoring[f.marking.scoring ?? "exact"]} You can change that later under the three dots.</p>}
      {!f.refused && !f.marking && /\.(csv|tsv|xlsx|jsonl?)$/i.test(f.path) && (f.kind === "table" || f.kind === "other" || f.kind === "document" || !!f.report?.errors.length) && <div className="row wrap"><Button size="sm" variant="secondary" onClick={() => setMatch(f.id)}><TableProperties />Match the columns</Button><small>Turns a table with other column names into questions or training examples.</small></div>}
      {f.report?.preview && <details><summary>Preview</summary><pre>{f.report.preview}</pre></details>}</div>)}
    <div className="fields"><Label text="Where the facts come from" tip="Shown beside the files for ever, so nobody has to wonder what they are."><input value={source} placeholder="For example our 2026 member handbook" onChange={e => setSource(e.target.value)} /></Label><Label text="Who or what made them" tip="A person, or the AI that drafted them."><input value={maker} onChange={e => setMaker(e.target.value)} /></Label></div>
    {!!held.left && <p className="note">{plural(held.left, "row")} could not be used. {held.left_out?.slice(0, 3).join(". ")}.</p>}{match && <Match view={view} source={{ token: held.token, file: match }} close={() => setMatch(undefined)} done={setHeld} />}
    <Problem text={error} /><div className="row"><Button disabled={!good.length} onClick={add}>Add {plural(good.length, "file")}</Button><Button variant="secondary" onClick={() => setHeld(undefined)}>Cancel</Button></div></section>
}

export function Drop({ view, onHeld, text = "Drop files here, or choose them" }: { view: View; onHeld: (h: Held) => void; text?: string }) {
  const input = useRef<HTMLInputElement>(null), [over, setOver] = useState(false), [state, setState] = useState(""), [error, setError] = useState("")
  async function take(files: FileList | null) {
    if (!files?.length) return
    setError("")
    let held: Held | undefined
    try {
      for (const f of files) { setState("Reading " + f.name); held = await upload<Held>(`experiments/${view.experiment.id}/uploads?name=${enc(f.name)}${held ? "&token=" + held.token : ""}`, f) }
      if (held) onHeld(held)
    } catch (e) { setError(say(e)) } finally { setState(""); if (input.current) input.current.value = "" }
  }
  return <><button type="button" className={"drop" + (over ? " over" : "")} onClick={() => input.current?.click()} onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={e => { e.preventDefault(); setOver(false); take(e.dataTransfer.files) }}>
    {state ? <LoaderCircle className="spin" /> : <FileUp />}<span>{state || text}</span><small>Single files or one zip. Programs and weight files are refused.</small></button>
    <input ref={input} type="file" multiple hidden aria-label="Choose files" onChange={e => take(e.target.files)} /><Problem text={error} /></>
}

export function Write({ view, done, close, start = "questions", only }: { view: View; done: (v: View) => void; close: () => void; start?: string; only?: string[] }) {
  const { kinds } = useLab()
  const [kind, setKind] = useState(start), [name, setName] = useState(""), [split, setSplit] = useState("development"), [text, setText] = useState(""), [error, setError] = useState("")
  const spec = kinds?.resources.find(k => k.id === kind), offered = kinds?.resources.filter(k => !only || only.includes(k.id))
  async function save() { try { done(await send<View>("POST", `experiments/${view.experiment.id}/files`, { name, kind, text, split: spec?.split ? split : null })); close() } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && (!text || window.confirm("Close without saving?")) && close()}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>Write a file</DialogTitle><DialogDescription>It is checked, then saved in {view.folder}</DialogDescription>
    <div className="fields"><Label text="Type"><select aria-label="Type" value={kind} onChange={e => setKind(e.target.value)}>{offered?.map(k => <option key={k.id} value={k.id}>{k.name}</option>)}</select></Label>
      <Label text="Name"><input aria-label="Name" value={name} onChange={e => setName(e.target.value)} placeholder={kind === "document" ? "notes.md" : "A short name"} /></Label>
      {spec?.split && <Label text="Purpose" tip={kinds?.splits[split]}><select value={split} onChange={e => setSplit(e.target.value)}>{Object.keys(kinds!.splits).map(s => <option key={s}>{s}</option>)}</select></Label>}</div>
    <Textarea className="code" aria-label="Contents" value={text} onChange={e => setText(e.target.value)} />
    <div className="row wrap"><Button disabled={!name.trim() || !text.trim()} onClick={save}>Save</Button>{spec?.example && <Button variant="secondary" onClick={() => setText(spec.example)}>Start from the example</Button>}</div><Problem text={error} />
    {spec && <details><summary>What this file must look like</summary><Shape kind={spec} /></details>}</DialogContent></Dialog>
}

const icons = { problem: AlertTriangle, note: Info, ok: CheckCircle2 }
function Quality({ view }: { view: View }) {
  const [found, setFound] = useState<Finding[]>(), [busy, setBusy] = useState(false), [error, setError] = useState("")
  const { models } = useLab()
  const [counts, setCounts] = useState<{ model: string; rows: { file: string; name: string; rows: number; prompt: number; answer: number; longest: string }[] }>()
  const key = view.experiment.id, torch = models.filter(m => m.ready && m.can.includes("train") && view.experiment.models.includes(m.id))
  async function attempt(work: () => Promise<void>) { setBusy(true); setError(""); try { await work() } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  return <section><div className="row spread wrap"><h3><ShieldCheck />Check the data<Tip title="Check the data">Looks for the mistakes that make a score meaningless: changed files, answers that disagree with your rules, unfair pairs, lopsided answers, marking that accepts wrong answers, and graphs that break their ontology. No model is used.</Tip></h3>
    <div className="row wrap"><Button size="sm" variant="secondary" disabled={busy} onClick={() => attempt(async () => setFound((await get<{ findings: Finding[] }>(`experiments/${key}/quality`)).findings))}>{busy ? <LoaderCircle className="spin" /> : <ShieldCheck />}Run the checks</Button>
      {torch.length > 0 && <Button size="sm" variant="secondary" disabled={busy} onClick={() => attempt(async () => setCounts(await get(`experiments/${key}/lengths?model=${torch[0].id}`)))}>Count tokens</Button>}</div></div>
    <Problem text={error} />{found && !found.length && <p>There is nothing to check yet. Add a question set first.</p>}
    {found?.map((f, i) => { const Icon = icons[f.level as keyof typeof icons]; return <div className={"finding " + f.level} key={i}><Icon /><div><strong>{f.title}</strong><p>{f.detail}</p>{f.items.length > 0 && <details open={f.level === "problem"}><summary>{plural(f.items.length, "entry").replace("entrys", "entries")}</summary><ul>{f.items.map(x => <li key={x}>{x}</li>)}</ul></details>}</div></div> })}
    {counts && <div className="table"><table><thead><tr><th>File</th><th>Rows</th><th>Longest prompt</th><th>Longest answer</th></tr></thead><tbody>{counts.rows.map(r => <tr key={r.file}><td>{r.name}</td><td>{r.rows}</td><td>{r.prompt} tokens<small>{r.longest}</small></td><td>{r.answer} tokens</td></tr>)}</tbody></table><p className="small">Counted with the tokenizer of {counts.model}, without capabilities. Set the answer limit and the training length above these numbers.</p></div>}</section>
}

function Build({ view, done }: { view: View; done: (v: View) => void }) {
  const tables = view.experiment.resources.filter(r => r.kind === "table"), meaning = view.experiment.resources.filter(r => r.kind === "ontology")
  const [form, set] = useState({ things: "", links: "", ontology: "", name: "" }), [error, setError] = useState("")
  if (tables.length < 2) return null
  const pick = (k: "things" | "links" | "ontology", rows: Resource[], none: string) => <select aria-label={k} value={form[k]} onChange={e => set({ ...form, [k]: e.target.value })}><option value="">{none}</option>{rows.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}</select>
  return <section><details><summary><b>Build a graph from two tables</b></summary><div className="stack"><p>One table lists the things (id, label, kind, and a description if you have one). The other lists the links (source, relation, target).</p>
    <div className="fields"><Label text="Things">{pick("things", tables, "Choose…")}</Label><Label text="Links">{pick("links", tables, "Choose…")}</Label><Label text="Check against" tip="An ontology says which kinds of things exist and what each link may join. The graph is refused if it breaks these rules.">{pick("ontology", meaning, "Nothing")}</Label><Label text="Name of the graph"><input value={form.name} onChange={e => set({ ...form, name: e.target.value })} /></Label></div>
    <Problem text={error} /><Button size="sm" disabled={!form.things || !form.links || !form.name} onClick={async () => { setError(""); try { done(await send<View>("POST", `experiments/${view.experiment.id}/graphs`, { ...form, ontology: form.ontology || null })) } catch (e) { setError(say(e)) } }}><Network />Build</Button></div></details></section>
}

type SheetResult = { agree: number; total: number; accepted: boolean; names: string[]; missing: string[]; rows: { id: string; prompt: string; stored: string | null; said: string; state: string; note: string }[] }
function Checking({ file, view, done, close }: { file: Resource; view: View; done: (v: View) => void; close: () => void }) {
  const [name, setName] = useState(file.reviewed_by), [found, setFound] = useState<SheetResult>(), [error, setError] = useState("")
  const url = `experiments/${view.experiment.id}/files/${enc(file.id)}`
  const sheet = useRef<HTMLInputElement>(null)
  async function back(f?: File) { if (!f) return; setError(""); try { setFound(await upload<SheetResult>(url + "/sheet", f)); done(await get<View>("experiments/" + view.experiment.id)) } catch (e) { setError(say(e)) } }
  async function mark(by: string) { try { done(await send<View>("PATCH", url, { reviewed_by: by })); close() } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>Have the answers checked</DialogTitle><DialogDescription>A score is only as good as its answers. {file.reviewed_by ? `Checked by ${file.reviewed_by} on ${when(file.reviewed_at)}.` : "Nobody has checked this set yet."}</DialogDescription>
    <div className="selection"><strong>The strong way: without seeing the answers</strong><p>Download a sheet with the questions in mixed order and no answers. Someone who knows the subject fills it in. Bring it back and the lab compares the two.</p>
      <div className="row wrap"><Button size="sm" variant="secondary" asChild><a href={"/api/" + url + "/sheet"} download><Download />Download the sheet</a></Button><Button size="sm" variant="secondary" onClick={() => sheet.current?.click()}><Upload />Bring it back</Button>
      <input ref={sheet} type="file" accept=".csv" hidden aria-label="Choose the filled-in sheet" onChange={e => { back(e.target.files?.[0]); e.target.value = "" }} /></div>
      {found && <><p className={found.accepted ? "complete" : "note"}>{found.agree} of {found.total} answers agree. {found.accepted ? `The set is now marked as checked by ${found.names.join(", ")}.` : !found.names.length ? "Fill in the name column." : "Settle the differences below, then use a new sheet."}</p>
        {found.rows.length > 0 && <div className="table"><table><thead><tr><th>Question</th><th>Stored</th><th>Reader</th></tr></thead><tbody>{found.rows.map(r => <tr key={r.id}><td>{r.prompt}<small>{r.id}{r.note && " · " + r.note}</small></td><td>{r.stored ?? "—"}</td><td>{r.said || r.state}</td></tr>)}</tbody></table></div>}</>}</div>
    <div className="selection"><strong>The quick way: read them yourself</strong><p>Open the file, read every question and answer, then sign with your name.</p><div className="row"><input aria-label="Your name" placeholder="Your name" value={name} onChange={e => setName(e.target.value)} /><Button size="sm" disabled={!name.trim()} onClick={() => mark(name)}><UserCheck />I checked them all</Button>{file.reviewed_by && <Button size="sm" variant="secondary" onClick={() => mark("")}>Undo</Button>}</div></div>
    <Problem text={error} /></DialogContent></Dialog>
}

function Actions({ file, view, done, read }: { file: Resource; view: View; done: (v: View) => void; read?: () => void }) {
  const { models } = useLab()
  const [ask, setAsk] = useState(false), [error, setError] = useState("")
  const url = `experiments/${view.experiment.id}/files/${enc(file.id)}`
  const act = async (work: () => Promise<View>) => { setError(""); try { done(await work()) } catch (e) { setError(say(e)) } }
  return <><Popover><PopoverTrigger asChild><Button size="icon-sm" variant="ghost" title={"More for " + file.name} aria-label={"More for " + file.name}><MoreHorizontal /></Button></PopoverTrigger><PopoverContent align="end" className="stack">
    <Label text="Name"><input aria-label="File name" defaultValue={file.name} onBlur={e => e.target.value.trim() && e.target.value !== file.name && act(() => send("PATCH", url, { name: e.target.value }))} /></Label>
    <Label text="Note"><input aria-label="Note" defaultValue={file.note} onBlur={e => e.target.value !== file.note && act(() => send("PATCH", url, { note: e.target.value }))} /></Label>
    {file.kind === "document" && <Label text="About these models" tip="The document also appears on the page of every model you tick."><div className="checks">{models.filter(m => m.original || m.experiment === view.experiment.id).map(m => <label className="row" key={m.id}><input type="checkbox" checked={file.about.includes(m.id)} onChange={e => act(() => send("PATCH", url, { about: e.target.checked ? [...file.about, m.id] : file.about.filter(x => x !== m.id) }))} />{m.name}</label>)}</div></Label>}
    <Problem text={error} /><div className="row wrap">{file.kind === "questions" && <Marking view={view} file={file} save={marking => act(() => send("PATCH", url, { marking }))} />}{read && <Button size="sm" variant="secondary" onClick={read}>Open</Button>}<Button size="sm" variant="secondary" asChild><a href={fileUrl(view.experiment.id, file) + "/raw?download=true"} download><Download />Download</a></Button><Button size="sm" variant="outline" onClick={() => setAsk(true)}><Trash2 />Remove</Button></div></PopoverContent></Popover>
    {ask && <Confirm title={`Remove ${file.name}?`} text="It moves to the trash folder inside this experiment, so you can still get it back by hand." action="Remove" onClose={() => setAsk(false)} onDone={() => act(() => send("DELETE", url))} />}
    {error && <Dialog open onOpenChange={() => setError("")}><DialogContent><DialogTitle>Not removed</DialogTitle><DialogDescription>{error}</DialogDescription></DialogContent></Dialog>}</>
}

export function DataTab({ view, done }: { view: View; done: (v: View) => void }) {
  const { kinds } = useLab()
  const [held, setHeld] = useState<Held>(), [write, setWrite] = useState<string>(), [open, setOpen] = useState<string>(), [check, setCheck] = useState<string>()
  const files = view.experiment.resources.filter(r => r.kind !== "document"), file = files.find(f => f.id === open), checking = files.find(f => f.id === check)
  return <><section><div className="row spread wrap"><h3>Data in this experiment</h3><Button size="sm" variant="secondary" onClick={() => setWrite("questions")}><PenLine />Write a file</Button></div>
    {held ? null : <Drop view={view} onHeld={setHeld} />}
    {kinds?.resources.filter(k => k.id !== "document").map(k => { const mine = files.filter(f => f.kind === k.id); return mine.length > 0 && <div key={k.id}><h4>{k.name}<Tip title={k.name}><Shape kind={k} /></Tip></h4>
      {mine.map(f => <div className="fileRow" key={f.id}><button onClick={() => setOpen(f.id)}><strong>{f.name}</strong><small>{f.path} · {f.count != null ? plural(f.count, "item") : size(f.bytes)}{f.made_by && " · made by " + f.made_by}</small>{(f.source || f.note) && <small>{[f.note, f.source].filter(Boolean).join(" ")}</small>}</button>
        {f.marking && <span className="tag" title={kinds.scoring[f.marking.scoring]}>own marking</span>}{f.split && <span className="tag" title={kinds.splits[f.split]}>{f.split}</span>}{f.kind === "questions" && <Button size="xs" variant="ghost" className={f.reviewed_by ? "complete" : "note"} onClick={() => setCheck(f.id)}>{f.reviewed_by ? "Checked by " + f.reviewed_by : "Not checked"}</Button>}<Actions file={f} view={view} done={done} read={() => setOpen(f.id)} /></div>)}</div> })}
    {!files.length && <p>No data yet. Drop files above, write one here, or give the data brief on the Overview tab to someone else.</p>}</section>
    {held && <Review view={view} held={held} setHeld={setHeld} done={done} />}
    {!held && <PublicSet view={view} onHeld={setHeld} />}<Quality view={view} /><DataProfile view={view} /><Build view={view} done={done} />
    <section><h3>What each file must look like</h3>{kinds?.resources.filter(k => k.id !== "document").map(k => <details key={k.id}><summary>{k.name}</summary><Shape kind={k} /><Button size="sm" variant="secondary" onClick={() => setWrite(k.id)}><PenLine />Write one</Button></details>)}</section>
    {file && <Reader file={file} experiment={view.experiment.id} close={() => setOpen(undefined)} saved={done} />}{checking && <Checking file={checking} view={view} done={done} close={() => setCheck(undefined)} />}
    {write && <Write view={view} start={write} done={done} close={() => setWrite(undefined)} />}</>
}

export function DocumentsTab({ view, done }: { view: View; done: (v: View) => void }) {
  const { models } = useLab()
  const [held, setHeld] = useState<Held>(), [write, setWrite] = useState(false)
  const key = view.experiment.id, files = view.experiment.resources.filter(r => r.kind === "document").map(r => ({ ...r, experiment: key }))
  return <><section><div className="row spread wrap"><h3>Supporting documents<Tip title="Supporting documents">Papers, briefs, notes and pictures that explain this experiment. They never enter a prompt unless you connect one to the Document lookup capability. Use the dots under a document to say which models it is about.</Tip></h3><Button size="sm" variant="secondary" onClick={() => setWrite(true)}><PenLine />Write a note</Button></div>
    <DocumentGrid files={files} names={Object.fromEntries(models.map(m => [m.id, m.name]))} saved={done} tools={f => <Actions file={f} view={view} done={done} />} />
    {!held && <Drop view={view} onHeld={h => setHeld({ ...h, files: h.files.map(f => ({ ...f, kind: "document", report: { kind: "document", count: null, errors: [], notes: [], preview: f.report?.preview ?? "" } })) })} text={files.length ? "Add more documents" : "Drop documents here, or choose them"} />}</section>
    {held && <Review view={view} held={held} setHeld={setHeld} done={done} />}
    {write && <Write view={view} start="document" only={["document"]} done={done} close={() => setWrite(false)} />}</>
}

export function ModelDocuments({ model, name }: { model: string; name: string }) {
  const [files, setFiles] = useState<(Resource & { experiment: string })[]>(), { view } = useLab()
  useEffect(() => { get<typeof files>(`models/${model}/documents`).then(setFiles).catch(() => setFiles([])) }, [model, view?.experiment.updated])
  const mine = files?.filter(f => !view || f.experiment === view.experiment.id), elsewhere = files && mine ? files.length - mine.length : 0
  return <section><h3>Documents about {name}</h3>{mine && <DocumentGrid files={mine} />}{mine?.length === 0 && <p>None in {view ? view.experiment.name : "any experiment"}. Add a document to an experiment, then tick this model under the three dots.</p>}
    {elsewhere > 0 && <p className="small">{plural(elsewhere, "document")} about this model in other experiments. Load that experiment to read them.</p>}</section>
}
