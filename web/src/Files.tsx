import { useEffect, useMemo, useRef, useState, type ReactNode } from "react"
import { AlertTriangle, BookOpen, CheckCircle2, ClipboardCheck, Download, FileUp, Info, LoaderCircle, MoreHorizontal, Network, PenLine, ShieldCheck, TableProperties, Trash2, Upload, UserCheck, Wrench } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Textarea } from "@/components/ui/textarea"
import { useKept, useLab } from "./session"
import { Confirm, CopyButton, Label, Problem, Tip, useDraft } from "./parts"
import { DocumentGrid, Reader, fileUrl } from "./Reader"
import { Marking, Match } from "./Import"
import { Pick } from "./Pick"
import { FileEditor, editable } from "./DataEdit"
import { GraphEditor, GraphFromRecords } from "./GraphEdit"

export const LOOSE = "Not in a group"

/* Files under the names their owner gave them. A collection with nothing in it is left out, and
   anything in no collection is gathered at the end rather than hidden. */
export function grouped(files: Resource[], named: { name: string }[] = []): [string, Resource[]][] {
  const out = new Map<string, Resource[]>()
  for (const c of named) out.set(c.name, [])
  for (const f of files) {
    const where = f.collection || LOOSE
    out.set(where, [...(out.get(where) ?? []), f])
  }
  return [...out].filter(([, v]) => v.length)
}
import { attached, attachment, enc, get, plural, PURPOSE, say, send, size, upload, when, type About, type Finding, type Held, type Report, type Kinds, type Resource, type ResourceKind, type View } from "./types"

/* The exact shape of one kind of file, with an example to copy. */
export function Shape({ kind }: { kind: ResourceKind }) {
  return <div className="shape"><p>{kind.what}</p><p><b>File:</b> {kind.extensions.join(", ")}. {kind.shape}</p>
    {kind.fields.length > 0 && <div className="table"><table><thead><tr><th>Field</th><th>Type</th><th>Meaning</th></tr></thead><tbody>{kind.fields.map(f => <tr key={f.name}><td><code>{f.name}</code>{f.required && <small className="mint">needed</small>}</td><td>{f.type}</td><td>{f.text}</td></tr>)}</tbody></table></div>}
    {kind.example && <div className="codeBlock"><div className="row spread"><small>Example</small><CopyButton size="xs" text={kind.example} /></div><pre>{kind.example}</pre></div>}
    {kind.rules.length > 0 && <ul>{kind.rules.map(r => <li key={r}>{r}</li>)}</ul>}</div>
}

/* Who confirms answers on this computer. Only a convenience, so it is not typed twice. */
const signer = () => { try { return localStorage.getItem("lab.signer") ?? "The owner" } catch { return "The owner" } }
const sign = (name: string) => { try { localStorage.setItem("lab.signer", name.trim()) } catch { /* It is asked again. */ } }

/* Files wait here until a person confirms what each one is. */
export function Review({ view, held, setHeld, done, about = [], from = "" }: { view: View; held: Held; setHeld: (h?: Held) => void; done: (v: View, added: Resource[]) => void; about?: string[]; from?: string }) {
  const { kinds } = useLab()
  const [match, setMatch] = useState<string>(), [source, setSource] = useState(held.source ?? ""), [maker, setMaker] = useState(held.made_by ?? from), [failed, setFailed] = useState<Record<string, string>>({}), [error, setError] = useState(""), [skip, setSkip] = useState<string[]>([])
  /* Data the owner loads is confirmed by the act of loading it. Answers an assistant wrote are a
     draft until the owner says otherwise, so for those nothing is chosen in their name. */
  const [mine, vouch] = useState(!from), [who, setWho] = useState(signer), asks = held.files.some(f => ["questions", "training", "preferences", "calibration", "examples"].includes(f.kind) && !f.refused)
  const key = view.experiment.id, good = held.files.filter(f => !f.refused && !f.report?.errors.length && !skip.includes(f.id))
  const change = (id: string, part: Partial<Held["files"][0]>) => setHeld({ ...held, files: held.files.map(f => f.id === id ? { ...f, ...part } : f) })
  async function kindOf(id: string, kind: string) {
    try { change(id, { kind, report: await get<Report>(`uploads/${held.token}/${id}?kind=${kind}`) }) } catch (e) { setError(say(e)) }
  }
  async function add() {
    setError("")
    try {
      const r = await send<{ added: Resource[]; failed: { id: string; error: string }[]; view: View }>("POST", `experiments/${key}/uploads/${held.token}`, { files: good.map(f => ({ id: f.id, kind: f.kind, split: f.split, title: f.title, about: f.kind === "document" ? about : [] })), source, made_by: maker, vouched: asks && mine ? who.trim() : "" })
      if (asks && mine) sign(who)
      setFailed(Object.fromEntries(r.failed.map(f => [f.id, f.error])))
      setHeld(r.failed.length ? { ...held, files: held.files.filter(f => r.failed.some(x => x.id === f.id)) } : undefined)
      done(r.view, r.added)
    } catch (e) { setError(say(e)) }
  }
  return <section className="review"><h3><ClipboardCheck />Check before adding<Tip title="Check before adding">
    <p>The lab reads each file and guesses what it is. Nothing joins this experiment until you press Add, so this is the moment to correct it.</p>
    <p>Get the type right: it decides how the file is checked, what can use it, and how its answers are marked. A question set also needs to say what it is for, because a set used for practice must never be the one used for the final score.</p></Tip></h3><p>The lab guessed what each file is. Correct it here. Nothing joins {key} until you press Add.</p>
    {held.files.map(f => <div className="held" key={f.id}><div className="row wrap"><Input aria-label="Name" value={f.title} disabled={!!f.refused} onChange={e => change(f.id, { title: e.target.value })} />
      <Pick aria-label="Type" value={f.kind} disabled={!!f.refused} onChange={e => kindOf(f.id, e.target.value)}>{kinds?.resources.map(k => <option key={k.id} value={k.id}>{k.name}</option>)}</Pick>
      {f.kind === "questions" && <Pick aria-label="Purpose" title={kinds?.splits[f.split]} value={f.split} onChange={e => change(f.id, { split: e.target.value })}>{Object.keys(kinds?.splits ?? {}).map(s => <option key={s} value={s}>{s}</option>)}</Pick>}
      <Button size="icon-sm" variant="ghost" title="Leave this file out" onClick={() => setSkip(s => s.includes(f.id) ? s.filter(x => x !== f.id) : [...s, f.id])} aria-label="Leave this file out">{skip.includes(f.id) ? <Upload /> : <Trash2 />}</Button></div>
      <small>{f.path}{f.report?.count != null && ` · ${plural(f.report.count, "item")}`}{skip.includes(f.id) && " · left out"}</small>
      {(f.refused || failed[f.id]) && <p className="failed">{f.refused || failed[f.id]}</p>}
      {f.report?.errors.map(e => <p className="failed" key={e}>{e}</p>)}{f.report?.notes.map(n => <p className="note" key={n}>{n}</p>)}
      {f.marking && <p className="small">Its answers are marked in their own way: {kinds?.scoring[f.marking.scoring ?? "exact"]} You can change that later under the three dots.</p>}
      {!f.refused && !f.marking && /\.(csv|tsv|xlsx|jsonl?)$/i.test(f.path) && (f.kind === "table" || f.kind === "other" || f.kind === "document" || !!f.report?.errors.length) && <div className="row wrap"><Button size="sm" variant="secondary" onClick={() => setMatch(f.id)}><TableProperties />Match the columns</Button><small>Turns a table with other column names into questions or training examples.</small></div>}
      {f.report?.preview && <details><summary>Preview</summary><pre>{f.report.preview}</pre></details>}</div>)}
    <div className="fields"><Label text="Where the facts come from" tip="Shown beside the files for ever, so nobody has to wonder what they are."><Input value={source} placeholder="For example our 2026 member handbook" onChange={e => setSource(e.target.value)} /></Label><Label text="Who or what made them" tip="A person, or the AI that drafted them."><Input value={maker} onChange={e => setMaker(e.target.value)} /></Label></div>
    {asks && (from
      ? <fieldset className="stPicks two"><legend>An assistant wrote these answers. Are they right?</legend>
        <p>You loaded these from an assistant rather than writing them yourself, so the lab will not put your name to them until you say so.</p>
        <RadioGroup className="stPicks two" aria-label="Are the answers an assistant wrote right?" value={mine ? "read-and-right" : "not-yet"} onValueChange={v => vouch(v === "read-and-right")}>
        <label className={"stPick" + (mine ? " on" : "")}><RadioGroupItem value="read-and-right" /><span><strong>Yes, I have read them and they are right</strong><small>They are recorded as confirmed by you, and scores from them count.</small></span></label>
        <label className={"stPick" + (!mine ? " on" : "")}><RadioGroupItem value="not-yet" /><span><strong>Not yet</strong><small>They join the experiment, and every score from them is marked a draft until somebody confirms them.</small></span></label></RadioGroup>
        {mine && <Label text="Confirmed by"><Input value={who} maxLength={120} onChange={e => setWho(e.target.value)} /></Label>}</fieldset>
      : <p className="note">You are loading these yourself, so their answers are recorded as confirmed by {who}. Nobody is asked to confirm data they supplied.</p>)}
    {!!held.left && <p className="note">{plural(held.left, "row")} could not be used. {held.left_out?.slice(0, 3).join(". ")}.</p>}{match && <Match view={view} source={{ token: held.token, file: match }} close={() => setMatch(undefined)} done={setHeld} />}
    <Problem text={error} /><div className="row"><Button disabled={!good.length || (asks && mine && !who.trim())} onClick={add}>Add {plural(good.length, "file")}</Button><Button variant="secondary" onClick={() => setHeld(undefined)}>Cancel</Button></div></section>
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
    <div className="fields"><Label text="Type"><Pick aria-label="Type" value={kind} onChange={e => setKind(e.target.value)}>{offered?.map(k => <option key={k.id} value={k.id}>{k.name}</option>)}</Pick></Label>
      <Label text="Name"><Input aria-label="Name" value={name} onChange={e => setName(e.target.value)} placeholder={kind === "document" ? "notes.md" : "A short name"} /></Label>
      {spec?.split && <Label text="Purpose" tip={kinds?.splits[split]}><Pick value={split} onChange={e => setSplit(e.target.value)}>{Object.keys(kinds!.splits).map(s => <option key={s}>{s}</option>)}</Pick></Label>}</div>
    <Textarea className="code" aria-label="Contents" value={text} onChange={e => setText(e.target.value)} />
    <div className="row wrap"><Button disabled={!name.trim() || !text.trim()} onClick={save}>Save</Button>{spec?.example && <Button variant="secondary" onClick={() => setText(spec.example)}>Start from the example</Button>}</div><Problem text={error} />
    {spec && <details><summary>What this file must look like</summary><Shape kind={spec} /></details>}</DialogContent></Dialog>
}

const icons = { problem: AlertTriangle, note: Info, ok: CheckCircle2 }
export function Quality({ view }: { view: View }) {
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

export function Build({ view, done }: { view: View; done: (v: View) => void }) {
  const tables = view.experiment.resources.filter(r => r.kind === "table"), meaning = view.experiment.resources.filter(r => r.kind === "ontology")
  const [form, set] = useState({ things: "", links: "", ontology: "", name: "" }), [error, setError] = useState("")
  const pick = (k: "things" | "links" | "ontology", rows: Resource[], none: string) => <Pick aria-label={k} value={form[k]} onChange={e => set({ ...form, [k]: e.target.value })}><option value="">{none}</option>{rows.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}</Pick>
  return <section><div className="stack">{tables.length < 2 && <p className="note">This needs two files of the type Table. This experiment has {tables.length}. Add them on the Data tab first.</p>}<p>One table lists the things (id, label, kind, and a description if you have one). The other lists the links (source, relation, target).</p>
    <div className="fields"><Label text="Things">{pick("things", tables, "Choose…")}</Label><Label text="Links">{pick("links", tables, "Choose…")}</Label><Label text="Check against" tip="An ontology says which kinds of things exist and what each link may join. The graph is refused if it breaks these rules.">{pick("ontology", meaning, "Nothing")}</Label><Label text="Name of the graph"><Input value={form.name} onChange={e => set({ ...form, name: e.target.value })} /></Label></div>
    <Problem text={error} /><Button size="sm" disabled={!form.things || !form.links || !form.name} onClick={async () => { setError(""); try { done(await send<View>("POST", `experiments/${view.experiment.id}/graphs`, { ...form, ontology: form.ontology || null })) } catch (e) { setError(say(e)) } }}><Network />Build the graph</Button></div></section>
}

type SheetResult = { agree: number; total: number; accepted: boolean; names: string[]; missing: string[]; rows: { id: string; prompt: string; stored: string | null; said: string; state: string; note: string }[] }
function Checking({ file, view, done, close }: { file: Resource; view: View; done: (v: View) => void; close: () => void }) {
  const [name, setName] = useState(file.reviewed_by || signer()), [found, setFound] = useState<SheetResult>(), [error, setError] = useState("")
  const url = `experiments/${view.experiment.id}/files/${enc(file.id)}`
  const sheet = useRef<HTMLInputElement>(null)
  async function back(f?: File) { if (!f) return; setError(""); try { setFound(await upload<SheetResult>(url + "/sheet", f)); done(await get<View>("experiments/" + view.experiment.id)) } catch (e) { setError(say(e)) } }
  async function mark(by: string) { try { if (by) sign(by); done(await send<View>("PATCH", url, { reviewed_by: by })); close() } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>Are the answers right?</DialogTitle><DialogDescription>A score is only as good as its answers. {file.reviewed_by ? `Confirmed by ${file.reviewed_by} on ${when(file.reviewed_at)}.` : `Nobody has confirmed the answers in ${file.name} yet, so its scores are marked as a draft.`}</DialogDescription>
    <div className="selection"><strong>You provided them, or you know that they are right</strong><p>Your word is enough. The name and the date are kept with the file.</p><div className="row wrap"><Input aria-label="Your name" placeholder="Your name" value={name} onChange={e => setName(e.target.value)} /><Button size="sm" disabled={!name.trim()} onClick={() => mark(name.trim())}><UserCheck />The answers are right</Button>{file.reviewed_by && <Button size="sm" variant="secondary" onClick={() => mark("")}>Take this back</Button>}</div></div>
    <div className="selection"><strong>Optional: let someone else answer them too</strong><p>This is stronger evidence for a publication. Download a sheet with the questions in mixed order and no answers. Someone who knows the subject fills it in. Bring it back and the lab compares the two.</p>
      <div className="row wrap"><Button size="sm" variant="secondary" asChild><a href={"/api/" + url + "/sheet"} download><Download />Download the sheet</a></Button><Button size="sm" variant="secondary" onClick={() => sheet.current?.click()}><Upload />Bring it back</Button>
      <input ref={sheet} type="file" accept=".csv" hidden aria-label="Choose the filled-in sheet" onChange={e => { back(e.target.files?.[0]); e.target.value = "" }} /></div>
      {found && <><p className={found.accepted ? "complete" : "note"}>{found.agree} of {found.total} answers agree. {found.accepted ? `The set is now marked as checked by ${found.names.join(", ")}.` : !found.names.length ? "Fill in the name column." : "Settle the differences below, then use a new sheet."}</p>
        {found.rows.length > 0 && <div className="table"><table><thead><tr><th>Question</th><th>Stored</th><th>Reader</th></tr></thead><tbody>{found.rows.map(r => <tr key={r.id}><td>{r.prompt}<small>{r.id}{r.note && " · " + r.note}</small></td><td>{r.stored ?? "—"}</td><td>{r.said || r.state}</td></tr>)}</tbody></table></div>}</>}</div>
    <Problem text={error} /></DialogContent></Dialog>
}

function Actions({ file, view, done, read }: { file: Resource; view: View; done: (v: View) => void; read?: () => void }) {
  const [ask, setAsk] = useState(false), [error, setError] = useState("")
  const url = `experiments/${view.experiment.id}/files/${enc(file.id)}`
  const act = async (work: () => Promise<View>) => { setError(""); try { done(await work()) } catch (e) { setError(say(e)) } }
  return <><Popover><PopoverTrigger asChild><Button size="icon-sm" variant="ghost" title={"More for " + file.name} aria-label={"More for " + file.name}><MoreHorizontal /></Button></PopoverTrigger><PopoverContent align="end" className="stack flMenu">
    <Label text="Name"><Input aria-label="File name" defaultValue={file.name} onBlur={e => e.target.value.trim() && e.target.value !== file.name && act(() => send("PATCH", url, { name: e.target.value }))} /></Label>
    <Label text="Note"><Input aria-label="Note" defaultValue={file.note} onBlur={e => e.target.value !== file.note && act(() => send("PATCH", url, { note: e.target.value }))} /></Label>
    <Label text="Group" tip="Your own name for files that belong together. Type a new name to start a group, or leave it empty to belong to none.">
      <Input aria-label="Group" list="collectionsHere" placeholder="None"
        defaultValue={file.collection ?? ""}
        onBlur={e => e.target.value.trim() !== (file.collection ?? "") && act(() => send("PATCH", url, { collection: e.target.value.trim() }))} />
    </Label>
    <datalist id="collectionsHere">{(view.collections ?? []).map(c => <option key={c.name} value={c.name} />)}</datalist>
    {file.kind === "questions" && <Records file={file} view={view} save={records => act(() => send("PATCH", url, { records }))} />}
    <Attaches file={file} view={view} save={about => act(() => send("PATCH", url, { about }))} />
    <Problem text={error} /><div className="row wrap">{file.kind === "questions" && <Marking view={view} file={file} save={marking => act(() => send("PATCH", url, { marking }))} />}{read && <Button size="sm" variant="secondary" onClick={read}>Open</Button>}<Button size="sm" variant="secondary" asChild><a href={fileUrl(view.experiment.id, file) + "/raw?download=true"} download><Download />Download</a></Button><Button size="sm" variant="outline" onClick={() => setAsk(true)}><Trash2 />Remove</Button></div></PopoverContent></Popover>
    {ask && <Confirm title={`Remove ${file.name}?`} text="It moves to the trash folder inside this experiment, so you can still get it back by hand." action="Remove" onClose={() => setAsk(false)} onDone={() => act(() => send("DELETE", url))} />}
    {error && <Dialog open onOpenChange={() => setError("")}><DialogContent><DialogTitle>Nothing was changed</DialogTitle><DialogDescription>{error}</DialogDescription></DialogContent></Dialog>}</>
}

/* The records a set of questions was written from.

   A capability that has to look something up needs the facts as rows, not as the sentence the
   question wraps them in. Naming the file here is what lets a program find the row that belongs
   to a question, by the id they share, instead of reading it back out of the text. */
function Records({ file, view, save }: { file: Resource; view: View; save: (r: { file: string; field: string } | null) => void }) {
  const tables = view.experiment.resources.filter(r => r.id !== file.id && ["table", "other"].includes(r.kind))
  const now = file.records ?? null
  return <Label text="Records behind the questions" wide
    tip="A file whose rows carry the same ids as these questions: the members, the policies, the events a question is about. A capability reads the row for the question it is answering. Leave it empty when the question already says everything that is needed to answer it.">
    <div className="stack">
      <Pick value={now?.file ?? ""} aria-label="Records behind the questions"
        onChange={e => save(e.target.value ? { file: e.target.value, field: now?.field ?? "" } : null)}>
        <option value="">None. Each question says everything it needs</option>
        {tables.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}
      </Pick>
      {!tables.length && <small className="note">This experiment holds no table or other data file yet, so there is nothing to point at.</small>}
      {now && <Label text="The part of a row that may be used" tip="Leave it empty to hand the whole row over. Name a field when only part of a row belongs to the question, so that nothing else leaks into the answer.">
        <Input aria-label="The part of a row that may be used" defaultValue={now.field}
          onBlur={e => e.target.value !== now.field && save({ file: now.file, field: e.target.value.trim() })} /></Label>}
    </div></Label>
}

/* What a file is about, as parts of this same experiment.

   It used to offer a row of model tick-boxes and nothing else, which asked the wrong question:
   a specification is about the stage that follows it or the capability it describes, and a
   paper is rarely about a model at all. Every part of the experiment is offered here, and the
   answer travels with the file, so the Overview and a stage can both show what explains them. */
function Attaches({ file, view, save }: { file: Resource; view: View; save: (about: string[]) => void }) {
  const { models } = useLab()
  const e = view.experiment, now = attached(file.about)
  const on = (kind: string, id = "") => now.some(a => a.kind === kind && a.id === id)
  const put = (kind: string, id: string, yes: boolean) => {
    const one = attachment(kind, id)
    save(yes ? [...file.about, one] : file.about.filter(x => attachment(...Object.values(attached([x])[0]) as [string, string]) !== one))
  }
  const box = (kind: string, id: string, label: string, note?: string) => <label className="row flAttach" key={kind + ":" + id}>
    <Checkbox checked={on(kind, id)} onCheckedChange={v => put(kind, id, v === true)} aria-label={label} />
    <span><strong>{label}</strong>{note && <small>{note}</small>}</span></label>
  const group = (title: string, rows: ReactNode[]) => rows.length > 0 && <div className="flAttachGroup" key={title}><small>{title}</small>{rows}</div>
  return <Label text="What this file is about" wide
    tip="Where this file belongs in the experiment. A file pointed at the objective is listed on the Overview, one pointed at a stage on that stage, and so on. It is only a label: nothing is sent to a model because of it, and a file that is about nothing still belongs to this experiment.">
    <div className="flAttaches">
      {group("The experiment itself", [
        box("objective", "", "Its objective", "Listed on the Overview, under the objective."),
        box("measures", "", "Its measurements", "Explains how something here is measured or judged."),
        box("notes", "", "Its notes and write-up", "Read alongside the conclusion."),
      ])}
      {group("Stages", (e.stages ?? []).map(s => box("stage", s.id, s.name, s.goal || undefined)))}
      {group("Capabilities", e.capabilities.map(c => box("capability", c.id, c.name, c.description || undefined)))}
      {group("Models", models.filter(m => m.original || m.experiment === e.id).map(m => box("model", m.id, m.name)))}
      {group("Other files of this experiment", e.resources.filter(r => r.id !== file.id && r.kind !== "document").map(r => box("data", r.id, r.name)))}
    </div></Label>
}

/* One file, wherever it is listed. The same row under a collection and under a type, so that
   changing how they are grouped never changes what you can do to one. */
function Row({ f, view, done, kinds, setAbout, setOpen, setCheck, setEdit, byType }: {
  f: Resource; view: View; done: (v: View) => void; kinds?: Kinds
  setAbout: (id: string) => void; setOpen: (id: string) => void; setCheck: (id: string) => void; setEdit: (id: string) => void; byType?: boolean
}) {
  return <div className="fileRow">
    <button onClick={() => setAbout(f.id)}><strong>{f.name}</strong>
      <small>{[f.count != null ? plural(f.count, "item") : size(f.bytes), f.made_by && "made by " + f.made_by].filter(Boolean).join(" · ")}</small>
      {(f.note || f.source) && <small>{f.note || f.source}</small>}</button>
    {byType && f.collection && <span className="tag" title="The group you put it in">{f.collection}</span>}
    {f.split && <span className="tag" title={kinds?.splits[f.split]}>{PURPOSE[f.split] ?? f.split}</span>}
    {f.kind === "questions" && (f.reviewed_by
      ? <span className="tag f-ready"><CheckCircle2 aria-hidden />Answers confirmed</span>
      : <Button size="sm" variant="secondary" title="Nobody's name is on these answers yet, so scores from them are marked drafts. Put your name to them when you have read them. Data you load yourself is confirmed by the act of loading it and never asks." onClick={() => setCheck(f.id)}>Put your name to the answers</Button>)}
    <Button size="sm" variant="ghost" onClick={() => setOpen(f.id)}>Read</Button>
    {(f.kind === "graph" || f.kind === "graphs" || editable(f)) && <Button size="sm" variant="secondary" onClick={() => setEdit(f.id)}>Edit</Button>}
    <Actions file={f} view={view} done={done} read={() => setOpen(f.id)} />
  </div>
}

export function DataTab({ view, done, open: tab }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const { kinds } = useLab()
  const [held, setHeld] = useState<Held>(), [write, setWrite] = useState<string>(), [open, setOpen] = useState<string>(), [check, setCheck] = useState<string>(), [about, setAbout] = useState<string>(), [adding, add] = useState(false), [shapes, setShapes] = useState(false)
  /* Editing a file in the page. `edit` holds the id of the one being edited; "new" means one
     that does not exist yet, and "records" the tool that builds a graph for every question. */
  const [edit, setEdit] = useState<string>(), [made, makeGraph] = useState<"new" | "records">()
  const files = view.experiment.resources.filter(r => r.kind !== "document"), one = (id?: string) => files.find(f => f.id === id), file = one(open), checking = one(check), told = one(about), editing = one(edit)
  const sets = files.filter(f => f.kind === "questions"), waiting = sets.filter(f => !f.reviewed_by)
  /* Grouped by the owner's own collections when there are any, because those are the names they
     think in. By type otherwise, which is what the lab knows before anyone has said anything. */
  const [by, setBy] = useKept("dataGroupedBy", (view.collections ?? []).length ? "collection" : "kind")
  const groups = useMemo(() => grouped(files, view.collections), [files, view.collections])
  return <><section><div className="row spread wrap"><div><h3>Data of this experiment<Tip title="Data of this experiment">
    <p>Every file this experiment holds, and no other experiment's. Click one to see where it came from, what is in it, and which capabilities and tests use it.</p>
    <p>The dots beside a file rename it, describe it, put it in a group, confirm its answers, or take it away. Show them by your own groups, or by type to see them under what the lab does with each.</p></Tip></h3><p>Only files of this experiment are listed. Click one to see where it came from, what is in it and what uses it.</p></div><div className="row wrap"><Button onClick={() => add(true)}><FileUp />Add data</Button><Button variant="secondary" onClick={() => makeGraph("new")}><Network />Draw a knowledge graph</Button><Button variant="secondary" onClick={() => makeGraph("records")}><Network />Make a graph for each question</Button><Button variant="secondary" onClick={() => tab("tools")}><Wrench />Data tools</Button></div></div>

    {(view.collections ?? []).length > 0 && <div className="row wrap flShow"><span>Show the {plural(files.length, "file")}</span><div className="segmented" role="group" aria-label="How the files are grouped">{([["collection", "By your groups", "Under the names you gave them"], ["kind", "By type", "Under what the lab does with each"]] as const).map(([id, name, what]) =>
      <button key={id} className={by === id ? "on" : ""} aria-pressed={by === id} title={what} onClick={() => setBy(id)}>{name}</button>)}</div></div>}
    {by === "collection" && groups.map(([name, mine]) => <div key={name} className="flGroup"><h4>{name} <small>{mine.length}</small></h4>
      {name === LOOSE && <p className="quiet">Use the dots beside a file to put it in a group.</p>}
      {mine.map(f => <Row key={f.id} f={f} view={view} done={done} kinds={kinds} setAbout={setAbout} setOpen={setOpen} setCheck={setCheck} setEdit={setEdit} />)}</div>)}
    {by === "kind" && kinds?.resources.filter(k => k.id !== "document").map(k => { const mine = files.filter(f => f.kind === k.id); return mine.length > 0 && <div key={k.id} className="flGroup"><h4>{k.name} <small>{mine.length}</small></h4><p className="quiet">{k.what}</p>
      {mine.map(f => <Row key={f.id} f={f} view={view} done={done} kinds={kinds} setAbout={setAbout} setOpen={setOpen} setCheck={setCheck} setEdit={setEdit} byType />)}</div> })}
    {!files.length && <div className="stEmpty"><strong>There is no data yet</strong><p>Add questions with the right answers first. Every score comes from them. You can also hand a description of what is needed, from the Tools tab, to another person or AI, and bring back what they make.</p><div><Button onClick={() => add(true)}><FileUp />Add data</Button></div></div>}</section>
    {sets.length > 0 && <section><h3>Which questions are used for what<Tip title="Why more than one set">A model that has seen a question while it was trained or tuned can answer it from memory. So the questions are kept apart: some to work with, and some that stay closed until the end.</Tip></h3>
      <div className="table stTable"><table><thead><tr><th scope="col">Purpose</th><th scope="col">What it is for</th><th scope="col">In this experiment</th></tr></thead><tbody>{Object.entries(kinds?.splits ?? {}).map(([id, text]) => { const mine = sets.filter(f => f.split === id); return <tr key={id}><th scope="row">{PURPOSE[id] ?? id}</th><td>{text}</td><td>{mine.length ? mine.map(f => `${f.name} (${plural(f.count ?? 0, "question")})`).join(", ") : "None"}</td></tr> })}</tbody></table></div></section>}
    {adding && <Dialog open onOpenChange={v => { if (!v) { add(false); setHeld(undefined) } }}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>Add data to {view.experiment.name}</DialogTitle><DialogDescription>{held ? "Step 2 of 2. Say what each file is. Nothing is added until you press the button at the bottom." : "Step 1 of 2. Bring your files as JSON, JSONL, CSV, Excel, YAML or one zip. They stay on this computer and are only added to this experiment."}</DialogDescription>
      {held ? <Review view={view} held={held} setHeld={h => { setHeld(h); if (!h) add(false) }} done={done} /> : <><Drop view={view} onHeld={setHeld} /><div className="row wrap"><Button size="sm" variant="secondary" onClick={() => { add(false); setWrite("questions") }}><PenLine />Type it in instead</Button><Button size="sm" variant="ghost" onClick={() => setShapes(!shapes)} aria-expanded={shapes}>What must a file look like?</Button></div>
        {shapes && kinds?.resources.filter(k => k.id !== "document").map(k => <details key={k.id}><summary>{k.name}</summary><Shape kind={k} /></details>)}</>}</DialogContent></Dialog>}
    {told && <AboutFile file={told} view={view} done={done} close={() => setAbout(undefined)} read={() => { setAbout(undefined); setOpen(told.id) }} confirm={() => { setAbout(undefined); setCheck(told.id) }} open={t => { setAbout(undefined); tab(t) }} />}
    {file && <Reader file={file} experiment={view.experiment.id} close={() => setOpen(undefined)} saved={done} />}{checking && <Checking file={checking} view={view} done={done} close={() => setCheck(undefined)} />}
    {editing && (editing.kind === "graph" || editing.kind === "graphs"
      ? <GraphEditor view={view} file={editing.id} close={() => setEdit(undefined)} done={v => { done(v); setEdit(undefined) }} start="draw" />
      : <FileEditor view={view} file={editing} kind={editing.kind} close={() => setEdit(undefined)} done={v => { done(v); setEdit(undefined) }} />)}
    {made === "new" && <GraphEditor view={view} close={() => makeGraph(undefined)} done={v => { done(v); makeGraph(undefined) }} start="draw" />}
    {made === "records" && <GraphFromRecords view={view} close={() => makeGraph(undefined)} done={v => { done(v); makeGraph(undefined) }} />}
    {write && <Write view={view} start={write} done={done} close={() => setWrite(undefined)} />}</>
}

/* Everything about one file in one place. */
function AboutFile({ file, view, done, close, read, confirm, open }: { file: Resource; view: View; done: (v: View) => void; close: () => void; read: () => void; confirm: () => void; open: (tab: string) => void }) {
  const { kinds } = useLab(), [a, set] = useState<About>(), [leaving, leave] = useState(false), [error, setError] = useState(""), [d, put, dirty] = useDraft({ name: file.name, note: file.note, source: file.source, split: file.split }), url = `experiments/${view.experiment.id}/files/${enc(file.id)}`
  useEffect(() => { get<About>(url + "/about").then(set).catch(e => setError(say(e))) }, [url, file.added, view.experiment.updated])
  const save = async () => { setError(""); try { const { split, ...rest } = d; done(await send<View>("PATCH", url, split === file.split ? rest : d)) } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && (dirty ? leave(true) : close())}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>{file.name}</DialogTitle><DialogDescription>{a ? `${a.kind}. ${a.what}` : "Reading the file…"}</DialogDescription><Problem text={error} />
    <dl className="stFacts"><div><dt>How much</dt><dd>{a?.facts.map(([k, n]) => `${n} ${k.toLowerCase()}`).join(", ") || size(file.bytes)}</dd></div><div><dt>Added</dt><dd>{when(file.added)}</dd></div><div><dt>Made by</dt><dd>{file.made_by || "Not written down"}</dd></div>
      {file.kind === "questions" && <div><dt>Answers</dt><dd>{file.reviewed_by ? `Confirmed by ${file.reviewed_by} on ${when(file.reviewed_at)}` : "Not confirmed yet"} <Button size="xs" variant="secondary" onClick={confirm}>{file.reviewed_by ? "Change" : "Confirm"}</Button></dd></div>}
      <div><dt>Since it was added</dt><dd>{a ? a.unchanged ? "Unchanged" : "Changed outside the lab. Check it in before you use it" : "…"}</dd></div><div><dt>Used by</dt><dd>{a?.uses.length ? a.uses.map((u, i) => <button key={i} className="linkish" onClick={() => open(u.tab)}>{u.where}: {u.name}</button>) : a ? "Nothing yet" : "…"}</dd></div></dl>
    <div className="fields"><Label text="Name"><Input value={d.name} onChange={e => put({ name: e.target.value })} /></Label>{file.kind === "questions" && <Label text="Purpose" tip={kinds?.splits[d.split ?? ""]}><Pick value={d.split ?? ""} onChange={e => put({ split: e.target.value })}>{Object.keys(kinds?.splits ?? {}).map(s => <option key={s} value={s}>{PURPOSE[s] ?? s}</option>)}</Pick></Label>}<Label text="Where the facts come from"><Input value={d.source} onChange={e => put({ source: e.target.value })} /></Label></div>
    <Label text="What this file is, in your own words"><Textarea value={d.note} placeholder="For example: cases we wrote ourselves, two versions of each, to see whether one changed fact changes the decision." onChange={e => put({ note: e.target.value })} /></Label>
    <div className="row wrap">{dirty && <Button size="sm" onClick={save}>Save the description</Button>}<Button size="sm" variant="secondary" onClick={read}><BookOpen />Read the file</Button></div>
    {a?.problem && <p className="failed">Its contents could not be described: {a.problem}</p>}{a?.closed && <p className="notice">This is the final test, and it has not been used yet. Its contents are not shown here, because looking at them would spoil it.</p>}
    {!!a?.columns.length && <><h4>What is in it</h4><div className="table stTable"><table><thead><tr><th scope="col">Field</th><th scope="col">Filled in</th><th scope="col">Different values</th>{!a.closed && <th scope="col">What it contains</th>}</tr></thead><tbody>{a.columns.map(c => <tr key={c.name}><th scope="row">{c.name}<small>{c.means}</small></th><td>{c.filled} of {c.rows}</td><td>{c.different}</td>{!a.closed && <td>{c.counted ? c.values.map(([v, n]) => `${v} (${n})`).join(", ") : c.values.map(([v]) => <small key={v}>For example: {v}</small>)}</td>}</tr>)}</tbody></table></div></>}
    <details><summary>Technical details</summary><p><code>{a?.path}</code></p><p>Fingerprint (SHA-256): <code>{a?.fingerprint}</code></p></details>
    {leaving && <Confirm title="Close without saving?" text="The description of this file has changes that are not saved. They are lost when you close it." action="Close without saving" onClose={() => leave(false)} onDone={close} />}</DialogContent></Dialog>
}

export function DocumentsTab({ view, done }: { view: View; done: (v: View) => void }) {
  const { models } = useLab()
  const [held, setHeld] = useState<Held>(), [write, setWrite] = useState(false)
  const key = view.experiment.id, files = view.experiment.resources.filter(r => r.kind === "document").map(r => ({ ...r, experiment: key }))
  return <><section><div className="row spread wrap"><h3>Supporting documents<Tip title="Supporting documents">Papers, notes and pictures that explain this experiment. They never enter a prompt unless you connect one to the Document lookup capability. Use the dots under a document to say which models it is about.</Tip></h3><Button size="sm" variant="secondary" onClick={() => setWrite(true)}><PenLine />Write a note</Button></div>
    <DocumentGrid files={files} names={Object.fromEntries(models.map(m => [m.id, m.name]))} saved={done} tools={f => <Actions file={f} view={view} done={done} />} />
    {!held && <Drop view={view} onHeld={h => setHeld({ ...h, files: h.files.map(f => ({ ...f, kind: "document", report: { kind: "document", count: null, errors: [], notes: [], preview: f.report?.preview ?? "" } })) })} text={files.length ? "Add more documents" : "Drop documents here, or choose them"} />}</section>
    {held && <Review view={view} held={held} setHeld={setHeld} done={done} />}
    {write && <Write view={view} start="document" only={["document"]} done={done} close={() => setWrite(false)} />}</>
}

export function ModelDocuments({ model, name }: { model: string; name: string }) {
  const [files, setFiles] = useState<(Resource & { experiment: string })[]>(), { view } = useLab()
  useEffect(() => { get<typeof files>(`models/${model}/documents`).then(setFiles).catch(() => setFiles([])) }, [model, view?.experiment.updated])
  const mine = files?.filter(f => !view || f.experiment === view.experiment.id), elsewhere = files && mine ? files.length - mine.length : 0
  return <section><h3>Documents about {name}<Tip title="Documents about this model">
    <p>Papers and notes that somebody marked as being about this model, from the dots beside a document on the Documents tab.</p>
    <p>They are here to be read. A document only reaches a model in a prompt if a capability is connected to it.</p></Tip></h3>{mine && <DocumentGrid files={mine} />}{mine?.length === 0 && <p>None in {view ? view.experiment.name : "any experiment"}. Add a document to an experiment, then tick this model under the three dots.</p>}
    {elsewhere > 0 && <p className="small">{plural(elsewhere, "document")} about this model in other experiments. Load that experiment to read them.</p>}</section>
}
