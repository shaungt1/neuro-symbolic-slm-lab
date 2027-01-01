/* What an experiment adds to a model. Each capability is one card. The card opens into everything about it:
   what it does, what runs it, which files it reads, how it is set, and how well its own part works.
   What a method is, and which program runs it, always comes from the lab. Nothing here is a list of methods. */
import { useCallback, useEffect, useState, type ReactNode } from "react"
import { ArrowRight, Bot, Boxes, CheckCircle2, ChevronRight, CircleAlert, Code2, Eye, FileCode2, FileInput, FlaskConical, GraduationCap, Info, Layers3, ListChecks, Lock, MessageSquareText, Pencil, Plus, Puzzle, Route, SlidersHorizontal, Trash2, Waypoints, XCircle } from "lucide-react"
import { Input } from "@/components/ui/input"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { FileEditor, editable } from "./DataEdit"
import { Editor } from "./Designer"
import { GraphEditor } from "./GraphEdit"
import { Confirm, Label, Problem, Tip } from "./parts"
import { Preview } from "./Preview"
import { Reader } from "./Reader"
import { AddCapability, CapabilityForm } from "./CapabilityForm"
import { useKept, useLab } from "./session"
import { enc, get, plural, say, send, type Block, type CapCard, type CapCards, type Capability, type Design, type Framework, type KindCard, type Resource, type View } from "./types"
import { Pick } from "./Pick"

const BLOCKS = { input: FileInput, code: Code2, model: Bot, output: MessageSquareText }
const SAYS = { input: "Goes in", code: "Exact code", model: "The model", output: "Comes out" }

/* A picture of the work, from left to right. The colour and the small word say who does each step. */
export function Flow({ steps, label }: { steps: Block[]; label: string }) {
  return <ol className="capFlow" aria-label={label}>{steps.map((s, i) => { const Icon = BLOCKS[s.role]; return <li key={i} className={"capStep r-" + s.role}>
    <div><small><Icon aria-hidden />{SAYS[s.role]}</small><strong>{s.title}</strong><p>{s.text}</p></div>{i < steps.length - 1 && <ArrowRight className="capArrow" aria-hidden />}</li> })}</ol>
}

/* The same picture for one capability of this experiment, with its real files, program and models. */
function flowOf(card: CapCard, models: string[], frame?: Framework): Block[] {
  const about = card.about
  if (!about) return []
  const method = frame?.methods.find(m => m.id === about.method)?.name ?? about.method, program: Block = { role: "code", title: about.provider.name, text: about.provider.file ? `${method}. ${about.provider.file}` : about.provider.text }
  const files: Block[] = card.files.length ? [{ role: "input", title: card.files.length === 1 ? "Your file" : "Your files", text: card.files.map(f => f.name).join(", ") }] : []
  const ask: Block = { role: "input", title: "The question", text: "Asked as it is" }, model: Block = { role: "model", title: "The model", text: models.length ? models.join(", ") : "The model of the stage that uses this" }, answer: Block = { role: "output", title: "The answer", text: "Written by the model" }
  if (about.place === "before") return [ask, ...files, program, model, answer]
  if (about.place === "inside") return [...files, program, { role: "output", title: "A new model or add-on", text: "The original is never changed" }, model, answer]
  if (about.place === "during") return [ask, ...files, model, program, answer]
  return [model, answer, ...files, program, { role: "output", title: about.place === "test" ? "The score" : "The verdict of the code", text: about.place === "test" ? "Counted beside the plain score" : "Kept apart from the model's own answer" }]
}

/* Everything the lab says about one method: the idea, a picture, a good and a bad result, and where it fails. */
export function KindText({ about, frame }: { about: KindCard; frame?: Framework }) {
  const x = about.explain, method = frame?.methods.find(m => m.id === about.method), place = frame?.places.find(p => p.id === about.place), template = frame?.templates.find(t => t.id === about.template), approach = frame?.approaches.find(a => a.id === about.approach)
  return <div className="capExplain"><p className="simple">{x.idea}</p>
    {x.picture.length > 0 && <div><h4>How it works, step by step</h4><Flow steps={x.picture} label={"How " + about.name + " works"} /></div>}
    {(x.good || x.bad) && <div className="stBeside"><div className="capGood"><strong><CheckCircle2 aria-hidden />When it works</strong><p>{x.good}</p></div><div className="capBad"><strong><XCircle aria-hidden />Without it, or when it goes wrong</strong><p>{x.bad}</p></div></div>}
    <dl><div><dt>Where it acts</dt><dd>{place?.name}. {place?.text} {about.effect}</dd></div>
      <div><dt>How it is applied</dt><dd>{method?.name}. {template?.text} {about.how}</dd></div>
      <div><dt>What kind of work</dt><dd>{approach?.name}. {approach?.text}</dd></div>
      <div><dt>What runs it</dt><dd><code>{about.provider.name}</code>{about.provider.file && <> in <code>{about.provider.file}</code></>}. {about.provider.text}{about.runtime && ` Works with ${about.runtime === "gguf" ? "GGUF" : "PyTorch"} models only.`}</dd></div>
      <div><dt>What it reads</dt><dd>{about.needs.length ? <ul>{about.needs.map(n => <li key={n.role}><b>{n.name ?? n.kind}</b>{n.either ? " (one of these is enough)" : n.required ? "" : " (optional)"}: {n.why}</li>)}</ul> : "No file."}</dd></div>
      {x.fails && <div><dt>Where it fails</dt><dd>{x.fails}</dd></div>}{x.cost && <div><dt>What it costs</dt><dd>{x.cost}</dd></div>}
      {about.proof && <div><dt>How to prove that it helps</dt><dd>{about.proof}</dd></div>}
      {about.limits.length > 0 && <div><dt>What to keep apart</dt><dd><ul>{about.limits.map((l, i) => <li key={i}>{l.why || `${l.says} ${l.values.join(", ")}`}</li>)}</ul></dd></div>}</dl></div>
}

export function KindInfo({ about, frame, close, children }: { about: KindCard; frame?: Framework; close: () => void; children?: ReactNode }) {
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-5xl"><DialogTitle>{about.name}</DialogTitle><DialogDescription>{about.summary}</DialogDescription><KindText about={about} frame={frame} /><div className="row">{children}<Button variant="secondary" onClick={close}>Close</Button></div></DialogContent></Dialog>
}

/* The facts of a capability as small labels. Every label says what it is about when you point at it. */
export function Chips({ about, card, frame, c }: { about: KindCard; card?: CapCard; frame?: Framework; c?: Capability }) {
  const { models } = useLab(), method = frame?.methods.find(m => m.id === about.method), place = frame?.places.find(p => p.id === about.place), way = c?.training && frame?.trains.find(t => t.id === c.training!.pipeline)
  return <div className="chipRow capChips">
    <span className="chip" title="How it is applied"><Route aria-hidden />{method?.name ?? about.method}</span>
    <span className={"chip" + (about.place === "inside" ? " capIn" : "")} title="Where it acts"><Layers3 aria-hidden />{place?.name ?? about.place}</span>
    <span className={"chip" + (about.provider.runs ? "" : " warn")} title={"What runs it. " + about.provider.text}><FileCode2 aria-hidden />{about.provider.name}</span>
    <span className="chip" title={about.provider.text}>{about.provider.scope === "own" ? <Lock aria-hidden /> : <Puzzle aria-hidden />}{about.provider.scope === "own" ? "Program of this experiment only" : "Program shared by every experiment"}</span>
    {card ? card.files.map(f => <span className="chip" key={f.role} title={"A file it reads, as " + f.role}><FileInput aria-hidden />{f.name}{f.count != null && ` (${f.count})`}</span>) : about.needs.filter(n => n.required || n.either).map(n => <span className="chip" key={n.role} title={n.why}><FileInput aria-hidden />Reads: {n.name ?? n.kind}</span>)}
    {way && <span className="chip capIn" title="It is also taught to the model by training"><GraduationCap aria-hidden />Also trained: {way.name}</span>}
    {card?.models.map(m => <span className="chip" key={m} title="The model of a stage that uses it"><Bot aria-hidden />{models.find(x => x.id === m)?.name ?? m}</span>)}
    {card && <span className="chip" title={card.stages.map(s => s.name).join(", ") || "Add it to a stage to use it"}><ListChecks aria-hidden />{card.stages.length ? "In " + plural(card.stages.length, "stage") : "In no stage yet"}</span>}</div>
}

const mood = (s: CapCard["state"]) => s === "tested" ? "f-ready" : s === "ready" ? "f-ready" : s === "blocked" || s === "code" ? "s-planned" : ""
export const State = ({ card }: { card: CapCard }) => <span className={"tag " + mood(card.state)} title={card.state_text}>{card.state_name}</span>

/* What the pages about capabilities all read: the cards of this experiment and the words of the lab. */
export function useCards(view: View) {
  const key = view.experiment.id, [data, set] = useState<CapCards>(), [frame, setFrame] = useState<Framework>(), [error, setError] = useState("")
  const load = useCallback(() => { let on = true
    get<CapCards>(`experiments/${key}/cards`).then(d => on && (set(d), setError(""))).catch(e => on && setError(say(e)))
    get<Framework>("framework?experiment=" + key).then(d => on && setFrame(d)).catch(e => on && setError(say(e)))
    return () => { on = false } }, [key])
  useEffect(load, [load, view.experiment.updated])
  return { cards: data?.cards ?? {}, pool: data?.pool ?? [], frame, error, load, take: set, ready: !!data && !!frame }
}

/* One capability, closed. The whole card opens it. Its own switch says who else may use it. */
export function CapabilityCard({ c, card, frame, open, tools }: { c: Capability; card?: CapCard; frame?: Framework; open: () => void; tools?: ReactNode }) {
  const about = card?.about, own = about?.provider.scope === "own"
  return <article className={"capCard" + (own ? " own" : "")}>
    <div className="row spread"><small>{own && <Puzzle aria-hidden />}{about ? about.name === c.name ? frame?.families.find(f => f.id === about.families[0])?.name : about.name : "Its method is missing"}</small>{card && <State card={card} />}</div>
    <h4><button onClick={open}>{c.name}<ChevronRight aria-hidden /></button></h4>
    <p>{c.description || about?.summary}</p>{about && <Chips about={about} card={card} frame={frame} c={c} />}
    {card?.why.map(w => <p className="failed small" key={w}>{w}</p>)}{tools}</article>
}

type Exam = { rows: { id: string; change: string; expected: string; got: string; why: string; right: boolean }[]; accepted: number; good: number; stopped: number; broken: number; named: number }
function ExamView({ view, c }: { view: View; c: Capability }) {
  const [found, set] = useState<Exam>(), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  const run = async () => { setBusy(true); setError(""); try { set(await get(`experiments/${view.experiment.id}/capabilities/${enc(c.id)}/exam`)) } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  return <div className="stack"><h4>Does the checker know right from wrong?</h4><p className="quiet">It gets answers with known faults. It must stop those, name the fault, and let the right answers pass. No model is used.</p><div><Button size="sm" variant="secondary" disabled={busy} onClick={run}><FlaskConical />{busy ? "Checking…" : "Give it the answers with known faults"}</Button></div><Problem text={error} />
    {found && <><p>It accepted <b>{found.accepted} of {found.good}</b> right answers, stopped <b>{found.stopped} of {found.broken}</b> wrong ones, and named the fault of <b>{found.named}</b>.</p>
      <div className="table short"><Table><TableHeader><TableRow><TableHead scope="col">Question</TableHead><TableHead scope="col">What was changed</TableHead><TableHead scope="col">Should say</TableHead><TableHead scope="col">Said</TableHead></TableRow></TableHeader><TableBody>{found.rows.map((r, i) => <TableRow key={i}><TableCell>{r.id}</TableCell><TableCell>{r.change ? words(r.change) : "Nothing, this one is right"}</TableCell><TableCell>{r.expected}</TableCell><TableCell className={r.right ? "complete" : "failed"}>{r.got}{r.why && <small>{r.why}</small>}</TableCell></TableRow>)}</TableBody></Table></div></>}</div>
}

type Decision = { outcome: Record<string, unknown>; rule: string } | null
type WhatIf = { id: string; questions: number; turns: { role: string; content: string }[] | string[]; records: unknown; before: Decision; after: Decision; changed: boolean; rules: string }
const flat = (x: unknown, at = ""): [string, unknown][] => x && typeof x === "object" ? Object.entries(x).flatMap(([k, v]) => flat(v, at ? at + "." + k : k)) : [[at, x]]
const words = (k: string) => { if (/^\d+$/.test(k)) return "Entry " + (+k + 1); const t = k.replace(/_/g, " "); return t.charAt(0).toUpperCase() + t.slice(1) }
/* The facts record by record. What there is one of comes first, then the lists. */
const records = (x: unknown) => { const groups = new Map<string, [string, unknown][]>(); for (const [path, v] of flat(x)) { const at = path.split(".").slice(0, -1), name = at.length ? at.map(p => /^\d+$/.test(p) ? String(+p + 1) : words(p)).join(" ") : "Facts"; groups.set(name, [...groups.get(name) ?? [], [path, v]]) } return [...groups].sort(([a], [b]) => +/\d/.test(a) - +/\d/.test(b)) }
const typed = (was: unknown, text: string): unknown => typeof was === "number" && text.trim() && !isNaN(+text) ? +text : typeof was === "boolean" ? text === "true" : was === null && !text ? null : text
function WhatIfView({ view, c }: { view: View; c: Capability }) {
  const sets = view.experiment.resources.filter(r => r.kind === "questions" && r.split !== "test" && r.records), [from, choose] = useState(sets[0]?.id ?? ""), [n, go] = useState(0), [edits, edit] = useState<Record<string, unknown>>({}), [found, set] = useState<WhatIf>(), [error, setError] = useState("")
  useEffect(() => { if (!from) return; let on = true; const t = setTimeout(() => send<WhatIf>("POST", `experiments/${view.experiment.id}/capabilities/${enc(c.id)}/what-if`, { questions: from, number: n, changes: Object.entries(edits).map(([path, value]) => ({ path, value })) }).then(r => { if (on) { set(r); setError("") } }).catch(e => on && setError(say(e))), 250); return () => { on = false; clearTimeout(t) } }, [from, n, edits])
  const show = (d: Decision) => d ? <><strong>{Object.entries(d.outcome).map(([k, v]) => `${words(k)}: ${Array.isArray(v) ? v.join(", ") : v ?? "nothing"}`).join(" · ")}</strong><p className="quiet">Because of: {d.rule}</p></> : <p>No decision</p>
  if (!sets.length) return <p className="quiet">To try another fact, connect the records behind a question set on the Data tab.</p>
  return <div className="stack"><h4>What if one fact were different?</h4><p className="quiet">Change a value and the rules decide again at once. Nothing is saved, and no model is used.</p><div className="row wrap"><Pick aria-label="Questions" value={from} onChange={e => { choose(e.target.value); go(0); edit({}) }}>{sets.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</Pick><Button size="sm" variant="secondary" disabled={!n} onClick={() => { go(n - 1); edit({}) }}>Previous</Button><small>Question {n + 1}{found && ` of ${found.questions}`}</small><Button size="sm" variant="secondary" disabled={!found || n >= found.questions - 1} onClick={() => { go(n + 1); edit({}) }}>Next</Button>{Object.keys(edits).length > 0 && <Button size="sm" variant="ghost" onClick={() => edit({})}>Put the facts back</Button>}</div><Problem text={error} />
    {found && <><div className="stBeside"><div className="capGood"><small>With the facts as they are</small>{show(found.before)}</div><div className={found.changed ? "capBad" : "capGood"}><small>{Object.keys(edits).length ? found.changed ? "With your change: another decision" : "With your change: the same decision" : "Change a fact below"}</small>{show(found.after)}</div></div>
      <div className="capFacts">{records(found.records).map(([name, rows]) => <fieldset key={name}><legend>{name}</legend><div className="fields">{rows.map(([path, v]) => { const was = edits[path] === undefined ? v : edits[path], field = words(path.split(".").at(-1)!); return <Label key={path} text={field}>{typeof v === "boolean" ? <span className="row"><Switch aria-label={`${field} of ${name}`} checked={was === true} onCheckedChange={on => edit({ ...edits, [path]: on })} /><small>{was ? "Yes" : "No"}</small></span> : <Input aria-label={`${field} of ${name}`} className={path in edits ? "changed" : ""} value={String(was ?? "")} placeholder={v === null ? "Not known" : ""} onChange={e => edit({ ...edits, [path]: typed(v, e.target.value) })} />}</Label> })}</div></fieldset>)}</div>
      <details><summary>The rules in words</summary><pre className="plainText">{found.rules}</pre></details></>}</div>
}

/* A file of a capability, opened with the editor that fits it. */
export function OpenFile({ view, file, close, done }: { view: View; file: Resource; close: () => void; done: (v: View) => void }) {
  if (["graph", "graphs"].includes(file.kind)) return <GraphEditor view={view} file={file.id} close={close} done={done} />
  return editable(file) ? <FileEditor view={view} file={file} kind={file.kind} close={close} done={done} /> : <Reader file={file} experiment={view.experiment.id} close={close} saved={done} />
}

const AskShare = ({ name, close, yes }: { name: string; close: () => void; yes: () => void }) => <Confirm title={`Let every experiment use ${name}?`} text="Its name, description, settings, added parts and limits become available to your other experiments. Files, records and results stay in this experiment. You can switch it off again at any time." action="Let every experiment use it" onClose={close} onDone={yes} />

/* One capability, open. */
export function CapabilityView({ view, c, card, frame, close, done, shared }: { view: View; c: Capability; card: CapCard; frame?: Framework; close: () => void; done: (v: View) => void; shared: (on: boolean) => void }) {
  const [changing, change] = useState(""), [file, openFile] = useState(""), [asking, ask] = useState<"" | "remove" | "share">(""), [method, editMethod] = useState<Design>(), [error, setError] = useState(""), [wrote, setWrote] = useState("")
  const { models } = useLab(), key = view.experiment.id, about = card.about, held = view.experiment.resources.find(r => r.id === file), design = (view.experiment.designs ?? []).find(d => d.id === c.kind)
  const act = async (work: () => Promise<View>, after?: () => void) => { setError(""); try { done(await work()); after?.() } catch (e) { setError(say(e)) } }
  const starter = () => act(async () => { const r = await send<{ wrote: string; view: View }>("POST", `experiments/${key}/designs/${c.kind}/starter`); setWrote(r.wrote); return r.view })
  const label = (s: KindCard["settings"][0]) => { const v = c.settings[s.name] ?? s.default; return v === true ? "Yes" : v === false ? "No" : v == null || v === "" ? "Not set" : String(v) }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className={"reader capView sm:max-w-5xl" + (about?.provider.scope === "own" ? " own" : "")}><DialogTitle>{c.name}</DialogTitle><DialogDescription>{c.description || about?.summary || "The method of this capability is missing."}</DialogDescription>
    <div className="row wrap"><State card={card} /><span className="quiet">{card.state_text}</span><span className="grow" /><Button size="sm" disabled={!about} onClick={() => change("what")}><Pencil />Change it</Button><Button size="sm" variant="ghost" onClick={() => ask("remove")}><Trash2 />Remove</Button></div>
    {card.why.map(w => <p className="failed" role="alert" key={w}>{w}</p>)}<Problem text={error} />{wrote && <p className="mint">A starter was written: <code>{wrote}</code>. Open it, and write the method where it says so.</p>}
    {about && <Tabs defaultValue="glance"><TabsList><TabsTrigger value="glance"><Waypoints />At a glance</TabsTrigger><TabsTrigger value="how"><Info />How it works</TabsTrigger><TabsTrigger value="set"><SlidersHorizontal />Properties</TabsTrigger><TabsTrigger value="try"><FlaskConical />Try it</TabsTrigger></TabsList>
      <TabsContent value="glance" className="stack"><h4>What happens in this experiment</h4><Flow steps={flowOf(card, card.models.map(m => models.find(x => x.id === m)?.name ?? m), frame)} label={"What " + c.name + " does here"} />
        {c.training && <><h4>It is also taught to the model</h4><Flow label="How it is taught" steps={[{ role: "input", title: "Your examples", text: Object.values(c.training.values).map(v => view.experiment.resources.find(r => r.id === v)?.name).filter(Boolean).join(", ") || "Training examples of this experiment" }, { role: "code", title: frame?.trains.find(t => t.id === c.training!.pipeline)?.name ?? c.training.pipeline, text: "One training run for every capability of a stage that is trained" }, { role: "output", title: "One add-on for the model", text: "The original model stays as it is" }]} /></>}
        <Chips about={about} card={card} frame={frame} c={c} />
        <h4>The files it reads</h4>{card.files.length ? card.files.map(f => <div className="fileRow" key={f.role}><div><strong>{f.name}</strong><small>{about.needs.find(n => n.role === f.role)?.why ?? f.role}{f.count != null && ` · ${plural(f.count, "item")}`}</small></div><Button size="sm" variant="secondary" onClick={() => openFile(f.id)}><Pencil />Open and change</Button></div>) : <p className="quiet">{about.needs.length ? "None is connected yet." : "This method needs no file."}</p>}
        {c.expected && <><h4>What you expect it to change</h4><p>{c.expected}</p></>}
        <h4>Who may use it</h4><div className="row capShare"><Switch aria-label="Every experiment may use it" checked={card.shared} onCheckedChange={v => v ? ask("share") : shared(false)} /><div><strong>{card.shared ? "Every experiment may use it" : "Only this experiment may use it"}</strong><p className="quiet">{card.shared ? "It is offered when somebody adds a capability elsewhere. Your files stay here." : "Switch this on to offer its method, settings and wording to your other experiments. Your files stay here."}</p></div></div>
        {(design || card.state === "code") && <><h4>The method itself</h4><p className="quiet">This method belongs to this experiment. {about.provider.runs ? "" : "It still needs a program."}</p><div className="row wrap">{design && <Button size="sm" variant="secondary" onClick={() => editMethod(design)}><Pencil />Change the method</Button>}{!about.provider.runs && design && <Button size="sm" variant="secondary" onClick={starter}><FileCode2 />Write a starter program</Button>}</div></>}</TabsContent>
      <TabsContent value="how"><KindText about={about} frame={frame} /></TabsContent>
      <TabsContent value="set" className="stack"><div className="row spread"><p className="quiet">Everything that can be set. Each part opens where you can change it.</p><Button size="sm" variant="secondary" onClick={() => change("set")}><Pencil />Change the properties</Button></div>
        {about.settings.length > 0 ? <dl className="capFactsList">{about.settings.map(s => <div key={s.name}><dt>{s.label}</dt><dd>{label(s)}</dd></div>)}</dl> : <p>This method has no settings of its own.</p>}
        <h4>Added by you</h4>{c.extras?.length ? <dl className="capFactsList">{c.extras.map(x => <div key={x.id}><dt>{x.name} <small>{x.type}</small></dt><dd>{x.type === "resource" ? view.experiment.resources.find(r => r.id === x.value)?.name ?? "No file yet" : x.value}<small>{x.to === "model" ? "The model reads this" : "A note. The model does not see it"}</small></dd></div>)}</dl> : <p className="quiet">Nothing yet. You can add fields, files, rules, steps and measurements of your own.</p>}
        <h4>What to keep apart</h4>{[...about.limits, ...(c.limits ?? [])].length ? <ul className="capLimits">{[...about.limits, ...(c.limits ?? [])].map((l, i) => <li key={i}><CircleAlert aria-hidden />{said(l, frame, view)}</li>)}</ul> : <p className="quiet">Nothing is ruled out.</p>}</TabsContent>
      <TabsContent value="try" className="stack">{about.method === "checking" && <ExamView view={view} c={c} />}{about.method === "rule-engine" && <WhatIfView view={view} c={c} />}<h4>What it does to your practice questions</h4><Preview view={view} only={c.id} /></TabsContent></Tabs>}
    {held && <OpenFile view={view} file={held} close={() => openFile("")} done={done} />}
    {changing && about && frame && <CapabilityForm view={view} frame={frame} start={c} ident={c.id} at={changing} close={() => change("")} done={v => { done(v); change("") }} saw={done} />}
    {method && <Editor view={view} design={method} close={() => editMethod(undefined)} done={v => { done(v); editMethod(undefined) }} />}
    {asking === "remove" && <Confirm title={`Remove ${c.name}?`} text={`It is taken out of this experiment${card.stages.length ? ` and out of ${card.stages.map(s => s.name).join(", ")}` : ""}. Its files stay.`} action="Remove it" onClose={() => ask("")} onDone={() => act(() => send<View>("DELETE", `experiments/${key}/capabilities/${enc(c.id)}`), close)} />}
    {asking === "share" && <AskShare name={c.name} close={() => ask("")} yes={() => shared(true)} />}</DialogContent></Dialog>
}

/* A limit in a whole sentence. */
export function said(l: { about: string; says: string; values: string[]; why: string }, frame: Framework | undefined, view: View) {
  const names = l.values.map(v => frame?.trains.find(t => t.id === v)?.name ?? view.experiment.capabilities.find(c => c.id === v)?.name ?? frame?.kinds.find(k => k.kind === v)?.name ?? v).join(", ")
  const what = l.about === "training" ? { never: "Never train it with ", only: "Train it only with ", needs: "It needs training with " } : l.about === "model" ? { never: "Never use it with ", only: "Use it only with ", needs: "It needs " } : { never: "Never use it together with ", only: "Use it only together with ", needs: "It needs " }
  return l.about === "written" ? l.why : `${what[l.says as "only"]}${names}. ${l.why}`.trim()
}

/* --- The tab */
export function CapabilitiesTab({ view, done }: { view: View; done: (v: View) => void; open: (tab: string) => void }) {
  const { cards, pool, frame, error, take, ready } = useCards(view), caps = view.experiment.capabilities, key = view.experiment.id
  const [part, setPart] = useKept(key + ".capabilities", "applied"), [open, show] = useKept(key + ".capability", ""), [adding, add] = useState(false), [trying, tryAll] = useState(false), [failed, fail] = useState("")
  const one = caps.find(c => c.id === open)
  const [offered, offer] = useState<Capability>()
  const share = async (id: string, on: boolean) => { fail(""); try { take(await send<CapCards>("PUT", `experiments/${key}/capabilities/${enc(id)}/shared`, { on })) } catch (e) { fail(say(e)) } }
  const waiting = caps.filter(c => cards[c.id] && ["blocked", "code"].includes(cards[c.id].state)).length
  return <><Tabs value={part} onValueChange={setPart}><TabsList><TabsTrigger value="applied">Added to this experiment <small>{caps.length}</small></TabsTrigger><TabsTrigger value="code">Programs of this experiment</TabsTrigger></TabsList>
    <TabsContent value="applied"><section><div className="row spread wrap"><div><h3><Puzzle />What this experiment adds to a model<Tip title="What this experiment adds to a model">
      <p>A capability gives the model something it does not have by itself: facts from a graph, rules it must follow, or a check of its answer. It belongs to this experiment until you switch on that others may use it.</p>
      <p>Open a card to see what runs it, which files it reads and how well its own part works. Then put it into a stage, where it is tested with and without it.</p></Tip></h3><p className="quiet">{caps.length ? `Open a card to see everything about it or to change it.${waiting ? ` ${plural(waiting, "card")} still need${waiting === 1 ? "s" : ""} something.` : ""}` : "Nothing is added yet."}</p></div>
      <div className="row wrap">{caps.length > 0 && <Button variant="secondary" onClick={() => tryAll(true)}><Eye />See what they do to a question</Button>}<Button disabled={!frame} onClick={() => add(true)}><Plus />Add a capability</Button></div></div>
      <Problem text={error || failed} />
      {!caps.length && <div className="stEmpty"><strong>No capability yet</strong><p>To measure a model as it is, you need none. To improve it, add what it is missing: facts, rules, steps, training or a check.</p><div><Button disabled={!frame} onClick={() => add(true)}><Plus />Add a capability</Button></div></div>}
      {!ready && !error && caps.length > 0 && <p role="status">Reading what runs each one…</p>}
      <div className="capGrid">{caps.map(c => <CapabilityCard key={c.id} c={c} card={cards[c.id]} frame={frame} open={() => show(c.id)} tools={cards[c.id] && <div className="capWho"><Switch size="sm" aria-label={`Every experiment may use ${c.name}`} checked={cards[c.id].shared} onCheckedChange={on => on ? offer(c) : share(c.id, false)} /><small>{cards[c.id].shared ? "Every experiment may use it" : "Only this experiment may use it"}</small></div>} />)}</div></section></TabsContent>
    <TabsContent value="code"><Programs view={view} done={done} /></TabsContent></Tabs>
    {one && cards[one.id] && <CapabilityView key={one.id} view={view} c={one} card={cards[one.id]} frame={frame} close={() => show("")} done={done} shared={on => share(one.id, on)} />}
    {offered && <AskShare name={offered.name} close={() => offer(undefined)} yes={() => share(offered.id, true)} />}
    {adding && frame && <AddCapability view={view} frame={frame} pool={pool} saw={done} close={() => add(false)} done={(v, id) => { done(v); add(false); setPart("applied"); show(id) }} />}
    {trying && <Dialog open onOpenChange={tryAll}><DialogContent className="reader sm:max-w-5xl"><DialogTitle>What the capabilities do to a question</DialogTitle><DialogDescription>No model runs here. The programs of the capabilities run on your practice questions, and you see what the model would be given.</DialogDescription><Preview view={view} /></DialogContent></Dialog>}</>
}

/* Code that only this experiment has, and the way it asks and grades. */
function Programs({ view, done }: { view: View; done: (v: View) => void }) {
  const [error, setError] = useState(""), [method, edit] = useState<Design>(), [gone, remove] = useState<Design>()
  const key = view.experiment.id, own = view.own ?? [], plugins = view.plugins ?? { own: [], shared: [] }, designs = view.experiment.designs ?? [], broken = [...(view.own_problems ?? []), ...(view.lab_problems ?? [])]
  const act = async (work: () => Promise<View>) => { setError(""); try { done(await work()) } catch (e) { setError(say(e)) } }
  return <><section className="private"><h3><FileCode2 />Methods and programs that only this experiment has<Tip title="Methods and programs of this experiment">
      <p>A method you made here is a form, a program, or both. No other experiment can see it, name it or copy it.</p>
      <p>Programs are in the folder <code>extensions/</code> of this experiment and are read again whenever you change the file. Move one to <code>lab/extensions/</code> only when a second experiment needs the same thing.</p></Tip></h3><p className="quiet">{view.folder}</p><Problem text={error} />
      {designs.map(d => <div className="fileRow" key={d.id}><div><strong>{d.name}</strong><small>{d.simple || d.what || "No description yet"}</small></div><Button size="sm" variant="secondary" onClick={() => edit(d)}><Pencil />Change the method</Button><Button size="icon-sm" variant="ghost" aria-label={"Remove " + d.name} onClick={() => remove(d)}><Trash2 /></Button></div>)}
      {own.filter(id => !designs.some(d => d.id === id)).map(id => <div className="fileRow" key={id}><div><strong>extensions/{id}.py</strong><small>{view.offers?.find(o => o.id === id)?.summary ?? "A program of this experiment"}</small></div></div>)}
      {!designs.length && !own.length && <p>None. Every capability here runs on a program of the lab, so nothing has to be written or kept up to date.</p>}{broken.map(p => <p className="failed" key={p}>This program could not be loaded: {p}</p>)}</section>
    <section><h3><Boxes />How this experiment asks and grades<Tip title="How this experiment asks and grades">The lab's own task reads the files of this experiment and fits nearly every use case. Choose a program only when files cannot say how to ask or how to grade.</Tip></h3>
      <Label text="What asks the questions and marks the answers"><Pick value={view.experiment.plugin ?? ""} onChange={e => act(() => send<View>("PATCH", "experiments/" + key, { plugin: e.target.value }))}><option value="">The lab's own task, from this experiment's files</option>{plugins.own.map(n => <option key={n} value={n}>plugins/{n}.py, of this experiment only</option>)}{plugins.shared.map(n => <option key={n} value={n}>{n}, shared by every experiment</option>)}</Pick></Label>
      {view.experiment.plugin && view.techniques.map(t => <div className="fileRow" key={t.id}><div><strong>{t.name}</strong><small>{t.summary}</small></div><span className="tag">comes with this program</span></div>)}</section>
    {method && <Editor view={view} design={method} close={() => edit(undefined)} done={v => { done(v); edit(undefined) }} />}
    {gone && <Confirm title={`Remove ${gone.name}?`} text="The form of this method goes. A program already written for it stays in the extensions folder, and so does every file it reads." action="Remove it" onClose={() => remove(undefined)} onDone={() => act(() => send<View>("DELETE", `experiments/${key}/designs/${gone.id}`))} />}</>
}
