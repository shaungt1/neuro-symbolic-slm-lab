import { useRef, useState } from "react"
import { AnimatePresence, motion } from "motion/react"
import { ArrowLeft, ArrowRight, BookOpen, Boxes, Check, CircleDashed, ClipboardList, FileUp, FlaskConical, FolderInput, Gauge, Minimize2, Plus, Puzzle, X, type LucideIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Textarea } from "@/components/ui/textarea"
import { useLab } from "./session"
import { Label, Problem, Tip } from "./parts"
import { Review } from "./Files"
import { Lookup, MethodBrowser } from "./Explain"
import { looks } from "./Home"
import { enc, plural, say, send, size, upload, type CapabilityKind, type Held, type View, type Wanted } from "./types"

export const Kind = ({ kind, on, click }: { kind: CapabilityKind; on?: boolean; click: () => void }) =>
  <button className={on ? "on" : ""} onClick={click}><strong>{kind.name}{kind.status !== "ready" && <span className={"tag " + (kind.status === "code" ? "s-planned" : "")}>{kind.status === "code" ? "needs code" : "by training"}</span>}</strong><span>{kind.summary}</span></button>

/* Something the lists do not offer. It is written into the experiment and stays on its to-do list. */
export function Planned({ kind, value, onChange, hint, all }: { kind: string; value: Wanted[]; onChange: (v: Wanted[]) => void; hint: string; all?: boolean }) {
  const [name, setName] = useState(""), [note, setNote] = useState(""), mine = value.filter(w => all || w.kind === kind)
  const add = () => { if (!name.trim()) return; onChange([...value, { kind, name: name.trim(), note: note.trim(), done: false }]); setName(""); setNote("") }
  const enter = (e: { key: string; preventDefault: () => void }) => { if (e.key === "Enter") { e.preventDefault(); add() } }
  return <div className="planned"><h4>Something else<Tip title="Something else">Write down what is missing from the list. It stays on this experiment's to-do list and in the description you hand to other people or agents, until you mark it as done.</Tip></h4>
    {mine.map((w, i) => <div className="fileRow" key={w.kind + w.name + i}><div><strong>{w.name}</strong><small>{all && w.kind !== "other" ? w.kind + (w.note && " · ") : ""}{w.note}</small></div>
      {all && <label className="row toggle"><Checkbox aria-label={`${w.name} is sorted out`} checked={w.done} onCheckedChange={v => onChange(value.map(x => x === w ? { ...w, done: v === true } : x))} />Done</label>}
      <Button size="icon-xs" variant="ghost" title={"Remove " + w.name} onClick={() => onChange(value.filter(x => x !== w))} aria-label={"Remove " + w.name}><X /></Button></div>)}
    <div className="row wrap"><Input aria-label={"Another " + kind} placeholder={hint} value={name} onChange={e => setName(e.target.value)} onKeyDown={enter} /><Input aria-label="Note" placeholder="Why, or where to find it" value={note} onChange={e => setNote(e.target.value)} onKeyDown={enter} /><Button variant="secondary" disabled={!name.trim()} onClick={add}><Plus />Add</Button></div></div>
}

const steps: [string, LucideIcon, string][] = [
  ["Goal", FlaskConical, "What it is about, and what you want to find out."], ["Models", Boxes, "The base models it works with. They are never changed."],
  ["Capabilities", Puzzle, "What the model should be able to do that it cannot do now."], ["Optimizations", Minimize2, "What you want to try to make it smaller, faster or better."],
  ["Data and files", FolderInput, "Everything you already have: questions, answers, rules, documents."], ["Marking", Gauge, "When an answer counts as right."], ["Summary", ClipboardList, "What is ready and what is still missing."]]

/* The intake. It collects what defines an experiment, in the order you need it. Only the name is required. */
export function Wizard({ close, made }: { close: () => void; made: (v: View) => void }) {
  const { kinds, models, catalog } = useLab()
  const [browsing, browse] = useState(false)
  const [step, setStep] = useState(0), [error, setError] = useState(""), [busy, setBusy] = useState(""), [files, setFiles] = useState<File[]>([]), [ready, setReady] = useState<{ view: View; held: Held }>(), [over, setOver] = useState(false)
  const [form, set] = useState({ name: "", description: "", goal: "open", question: "", expectation: "", models: [] as string[], capabilities: [] as string[], optimizations: [] as string[], wanted: [] as Wanted[], scoring: "contains", instructions: "", target: "", local_only: false })
  const input = useRef<HTMLInputElement>(null), put = (part: Partial<typeof form>) => set(f => ({ ...f, ...part }))
  const flip = (l: string[], x: string) => l.includes(x) ? l.filter(y => y !== x) : [...l, x]
  const originals = models.filter(m => !m.experiment), chosen = kinds?.capabilities.filter(c => form.capabilities.includes(c.id)) ?? []
  const needs = [...new Set(["questions", ...(form.goal === "train" ? ["training"] : []), ...(form.goal === "optimize" || form.optimizations.includes("pruning") ? ["calibration"] : []), ...chosen.flatMap(c => c.needs.filter(n => n.required).map(n => n.kind))])]
  const take = (list: FileList | null) => { if (list) setFiles(old => [...old, ...[...list].filter(f => !old.some(o => o.name === f.name && o.size === f.size))]) }
  const touched = form.name || form.description || files.length
  async function create() {
    setError("")
    const { scoring, target, instructions, ...rest } = form
    let view: View
    setBusy("Creating the experiment")
    try { view = await send<View>("POST", "experiments", { ...rest, task: { scoring, instructions }, success: target === "" ? {} : { target: +target / 100 } }) } catch (e) { setBusy(""); return setError(say(e)) }
    let held: Held | undefined; const failed: string[] = []
    for (const f of files) {
      setBusy("Reading " + f.name)
      try { held = await upload<Held>(`experiments/${view.experiment.id}/uploads?name=${enc(f.name)}${held ? "&token=" + held.token : ""}`, f) } catch (e) { failed.push(`${f.name}: ${say(e)}`) }
    }
    setBusy("")
    if (failed.length) setError(failed.join(". "))
    if (held) setReady({ view, held }); else if (!failed.length) made(view); else setReady({ view, held: { token: "", files: [] } })
  }
  if (ready) return <Dialog open onOpenChange={v => !v && made(ready.view)}><DialogContent className="sm:max-w-4xl"><DialogTitle>{ready.view.experiment.id} is created</DialogTitle><DialogDescription>Say what each file is. You can also do this later on the Data tab.</DialogDescription><Problem text={error} />
    {ready.held.files.length > 0 && <Review view={ready.view} held={ready.held} setHeld={h => h ? setReady({ ...ready, held: h }) : made(ready.view)} done={view => made(view)} />}
    <div className="row spread"><span /><Button variant="secondary" onClick={() => made(ready.view)}>Open the experiment</Button></div></DialogContent></Dialog>
  const last = steps.length - 1, planned = (kind: string, hint: string) => <Planned kind={kind} hint={hint} value={form.wanted} onChange={wanted => put({ wanted })} />
  return <Dialog open onOpenChange={v => !v && !busy && (!touched || window.confirm("Close without creating it?")) && close()}><DialogContent className="wizard sm:max-w-5xl"><DialogTitle>New experiment</DialogTitle><DialogDescription>{steps[step][2]} Only the name is required.</DialogDescription>
    <div className="wizardBody"><div className="wizardSteps">{steps.map(([name, Icon], i) => <button key={name} aria-label={name} aria-current={i === step} className={(i === step ? "on" : "") + (i < step ? " past" : "")} disabled={!form.name.trim() && i > 0} onClick={() => setStep(i)}><span>{i < step ? <Check /> : <Icon />}</span>{name}</button>)}</div>
      <AnimatePresence mode="wait" initial={false}><motion.div key={step} className="stack wizardPage" initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -10 }} transition={{ duration: .16 }}>
        {step === 0 && <><Label text="Name"><Input autoFocus aria-label="Experiment name" value={form.name} onChange={e => put({ name: e.target.value })} placeholder="What will you call it?" /></Label>
          <Label text="What is it about?" tip="A short description for you, for other people and for agents. It appears on the start screen and in the description of the data you need."><Textarea aria-label="Description" value={form.description} onChange={e => put({ description: e.target.value })} /></Label>
          <div className="options">{kinds?.goals.map(g => { const [Icon, look] = looks[g.id] ?? looks.open; return <button key={g.id} className={"goal look-" + look + (form.goal === g.id ? " on" : "")} onClick={() => put({ goal: g.id })}><strong><span className="row"><Icon />{g.name}</span></strong><span>{g.text}</span></button> })}</div>
          <Label text="What do you want to find out?" tip="One sentence. It is kept with the experiment, so later you can tell whether the test answered it."><Textarea aria-label="Question" value={form.question} onChange={e => put({ question: e.target.value })} /></Label>
          <Label text="What do you expect to happen?" tip="Write this before you see any result. It keeps you honest when the numbers arrive."><Textarea aria-label="Expectation" value={form.expectation} onChange={e => put({ expectation: e.target.value })} /></Label></>}
        {step === 1 && <><p>Tick every base model this experiment works with. The experiment reads them and never writes to them. Everything it makes is a new copy in its own folder.</p>
          <div className="options">{originals.map(m => <button key={m.id} aria-pressed={form.models.includes(m.id)} className={form.models.includes(m.id) ? "on" : ""} onClick={() => put({ models: flip(form.models, m.id) })}><strong>{m.name}</strong><span>{m.ready ? `${size(m.bytes)}${m.layers ? ` · ${m.layers} layers` : ""}${m.fixed ? ` · ${m.quant || m.fixed}` : ""}` : m.problem ?? "Not on this computer. Load it later under Models."}</span></button>)}</div>{planned("model", "Another model, such as Qwen3 4B")}</>}
        {step === 2 && <><div className="row spread wrap"><p>Skip this if you only want to test or compare. The <b>i</b> on each one explains what it is.</p>
          <Button variant="secondary" onClick={() => browse(true)}><BookOpen />Browse every known method</Button></div>
          {kinds?.places.map(p => <div key={p.id}><h4>{p.name}<Tip title={p.name}>{p.text}</Tip></h4><div className="options">{kinds.capabilities.filter(c => c.where === p.id).map(c =>
            <div className="own" key={c.id}><Kind kind={c} on={form.capabilities.includes(c.id)} click={() => put({ capabilities: flip(form.capabilities, c.id) })} /><Lookup name={c.name} /></div>)}</div></div>)}
          {planned("capability", "Another capability")}</>}
        {step === 3 && <><p>This is a list of intentions. Nothing runs until you start it yourself.</p><div className="options">{catalog?.optimizations.map(o =>
          <div className="own" key={o.id}><button aria-pressed={form.optimizations.includes(o.id)} className={form.optimizations.includes(o.id) ? "on" : ""} onClick={() => put({ optimizations: flip(form.optimizations, o.id) })}><strong>{o.name}</strong><span>{o.summary}</span></button><Lookup name={o.name} /></div>)}</div>
          {planned("optimization", "Another optimization or file format")}</>}
        {step === 4 && <><button type="button" className={"drop" + (over ? " over" : "")} onClick={() => input.current?.click()} onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={e => { e.preventDefault(); setOver(false); take(e.dataTransfer.files) }}><FileUp /><span>Drop what you have, or choose files</span><small>Single files or a zip. After the experiment is created, you say what each one is and it is checked.</small></button>
          <input ref={input} type="file" multiple hidden aria-label="Choose files" onChange={e => { take(e.target.files); e.target.value = "" }} />
          {files.map(f => <div className="fileRow" key={f.name + f.size}><div><strong>{f.name}</strong><small>{size(f.size)}</small></div><Button size="icon-xs" variant="ghost" title={"Leave out " + f.name} onClick={() => setFiles(files.filter(x => x !== f))} aria-label={"Leave out " + f.name}><X /></Button></div>)}
          <h4>What your choices need</h4>{needs.map(id => kinds?.resources.find(k => k.id === id)).map(k => k && <div className="need" key={k.id}><CircleDashed /><div><strong>{k.name}</strong><p>{k.what}</p><small>{k.fields.filter(f => f.required).map(f => f.name).join(", ") || k.extensions.join(", ")}</small></div></div>)}{planned("data", "Data you still have to find or make")}</>}
        {step === 5 && <><div className="options">{Object.entries(kinds?.scoring ?? {}).map(([id, text]) => <button key={id} className={form.scoring === id ? "on" : ""} onClick={() => put({ scoring: id })}><strong>{id === "label" ? "One of a few words" : id === "json" ? "JSON fields" : id[0].toUpperCase() + id.slice(1)}</strong><span>When {text}</span></button>)}</div>
          <Label text="Instructions given with every question (optional)"><Textarea aria-label="Instructions" value={form.instructions} placeholder="For example: Answer with yes, no or ask." onChange={e => put({ instructions: e.target.value })} /></Label>
          <div className="fields"><Label text="Target score in percent (optional)" tip="The share of right answers that would count as success. Decide it before you see results."><Input aria-label="Target" type="number" min={0} max={100} value={form.target} onChange={e => put({ target: e.target.value })} /></Label></div>
          <label className="row toggle"><Switch checked={form.local_only} onCheckedChange={v => put({ local_only: v })} /><span><strong>Keep everything on this computer</strong><small>The assistant cannot send anything from this experiment to an outside service.</small></span></label></>}
        {step === last && <div className="summary">{([["Question", form.question, "Not written yet"], ["Models", form.models.map(id => models.find(m => m.id === id)?.name ?? id).join(", "), "None chosen yet"], ["Capabilities", chosen.map(c => c.name).join(", "), "None. A plain test needs none"], ["Optimizations", form.optimizations.map(id => catalog?.optimizations.find(o => o.id === id)?.name ?? id).join(", "), "None planned"], ["Files", files.length ? plural(files.length, "file") + " to check after this" : "", "None yet. " + needs.map(id => kinds?.resources.find(k => k.id === id)?.name).filter(Boolean).join(", ") + " can follow later"], ["Target", form.target && form.target + "%", "Not set"], ["Still to find", form.wanted.map(w => w.name).join(", "), "Nothing"]] as const).map(([k, v, none]) => <div key={k} className={v ? "has" : ""}>{v ? <Check /> : <CircleDashed />}<strong>{k}</strong><span>{v || none}</span></div>)}</div>}
      </motion.div></AnimatePresence></div>
    {browsing && <MethodBrowser close={() => browse(false)} />}
    <Problem text={error} /><div className="row spread"><Button variant="secondary" disabled={!step || !!busy} onClick={() => setStep(step - 1)}><ArrowLeft />Back</Button><div className="row">{busy && <small className="muted">{busy}…</small>}<Button variant={step < last ? "secondary" : "default"} disabled={!form.name.trim() || !!busy} onClick={create}>{step < last ? "Create now" : "Create experiment"}</Button>{step < last && <Button disabled={!form.name.trim()} onClick={() => setStep(step + 1)}>Next<ArrowRight /></Button>}</div></div></DialogContent></Dialog>
}
