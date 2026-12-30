import { useEffect, useRef, useState } from "react"
import { ArrowRight, FileUp, GraduationCap, LibraryBig, Play, Save, SlidersHorizontal, Trash2, UserRound } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { useLab, usePoll } from "./session"
import { CopyButton, Label, Problem, Tip, Toggles } from "./parts"
import { Drop, Review } from "./Files"
import { JobRow } from "./Tests"
import { Optimizations } from "./Details"
import { FormatPicker, useFormats } from "./Formats"
import { get, live, modelsOf, precision, runtimeOf, say, send, size, type Field, type Held, type Job, type Report, type View } from "./types"

type Values = Record<string, unknown>
type Saved = { name: string; pipeline: string; values: Values }

function Control({ f, values, set, view, upload }: { f: Field; values: Values; set: (v: unknown) => void; view: View; upload: () => void }) {
  const { models, catalog, kinds } = useLab()
  const mine = modelsOf(view, models), model = models.find(m => m.id === values.model), value = values[f.name] ?? f.default ?? null
  const text = f.label + (f.required ? " *" : "")
  if (f.kind === "flag") return <div className="field"><span className="row toggle"><label className="row"><input type="checkbox" checked={!!value} onChange={e => set(e.target.checked)} />{f.label}</label><Tip title={f.label}>{f.help}</Tip></span></div>
  if (f.kind === "techniques" || f.kind === "optimizations") {
    const runtime = runtimeOf({ precision: model?.fixed ?? "bf16" } as never)
    const items = f.kind === "techniques" ? view.techniques.filter(t => !t.runtime || t.runtime === runtime) : catalog!.optimizations.filter(o => o.runtime === runtime)
    return <Label text={f.label} tip={f.help} wide>{items.length ? <Toggles items={items} value={(value as string[]) ?? []} onChange={set} /> : <p className="small">None for this experiment and model.</p>}</Label>
  }
  if (f.kind === "number") return <Label text={text} tip={<>{f.help}<br /><small>From {f.min} to {f.max}. Normally {String(f.default)}.</small></>}><input aria-label={f.label} type="number" step={f.step ?? "any"} min={f.min} max={f.max} value={String(value ?? "")} onChange={e => set(e.target.value === "" ? null : +e.target.value)} /></Label>
  const need = catalog!.pipelines.find(p => p.fields.includes(f))?.needs
  const options =
    f.kind === "model" ? mine.filter(m => m.ready && (f.name !== "model" || !need || m.can.includes(need))).map(m => ({ id: m.id, name: m.name })) :
      f.kind === "adapter" ? (model?.adapters ?? []).filter(a => view.adapters.includes(a)).map(id => ({ id, name: id })) :
        f.kind === "data" ? view.experiment.resources.filter(r => f.accepts!.includes(r.kind)).map(r => ({ id: r.id, name: `${r.name}${r.count ? ` (${r.count})` : ""}` })) :
          f.kind === "set" ? view.sets.map(s => ({ id: s.id, name: s.name })) :
            f.kind === "choice" ? f.options!.filter(o => !(f.name === "precision" && f.options!.includes("gguf") && (model?.fixed ? o !== model.fixed : o === "gguf"))).map(id => ({ id, name: id === "" ? "None" : ["bf16", "nf4", "int8", "gguf"].includes(id) ? precision(id) : id })) : undefined
  if (options) {
    const note = f.notes?.[String(value ?? "")], type = kinds?.resources.find(k => k.id === f.accepts?.[0])?.name
    return <Label text={text} tip={<>{f.help}{f.notes && <ul>{Object.entries(f.notes).map(([k, n]) => <li key={k}><b>{k}</b> {n}</li>)}</ul>}</>}><div className="row"><select aria-label={f.label} value={String(value ?? "")} onChange={e => set(e.target.value || null)}>{(f.default === undefined || !options.some(o => o.id === String(value ?? ""))) && <option value="">{options.length ? f.required ? "Choose…" : "None" : f.kind === "data" ? `No ${type?.toLowerCase()} yet` : f.kind === "model" ? "No model here can do this" : "None"}</option>}{options.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}</select>
      {f.kind === "data" && <Button type="button" size="icon-sm" variant="secondary" title={"Add " + type?.toLowerCase()} onClick={upload}><FileUp /></Button>}</div>{note && <small className="fieldNote">{note}</small>}</Label>
  }
  return <Label text={text} tip={f.help}><input aria-label={f.label} value={String(value ?? "")} placeholder={f.hint} onChange={e => set(e.target.value)} /></Label>
}

export function Pipelines() {
  const { catalog, models, view: v, setView, prefill, go, refresh: refreshLab } = useLab(), view = v!, key = view.experiment.id
  const [id, setId] = useState(prefill?.pipeline ?? "qlora"), [values, setValues] = useState<Values>(prefill?.values ?? {})
  const [jobs, setJobs] = useState<Job[]>([]), [error, setError] = useState(""), [note, setNote] = useState(""), [json, setJson] = useState<string>(), [saved, setSaved] = useState<Saved[]>([]), [name, setName] = useState("")
  const [adding, setAdding] = useState<string>(), [held, setHeld] = useState<Held>(), [command, setCommand] = useState("")
  const form = useRef<HTMLDivElement>(null)
  const refresh = () => { get<Job[]>("jobs?experiment=" + key).then(setJobs).catch(() => undefined) }
  usePoll(refresh, 3000, [key], ["jobs"])
  const active = jobs.filter(j => live(j.status)).length
  useEffect(() => { refreshLab(); get<View>("experiments/" + key).then(setView).catch(() => undefined) }, [active])
  useEffect(() => { get<Saved[]>(`experiments/${key}/configs`).then(setSaved).catch(() => undefined) }, [key])
  useEffect(() => { if (prefill) { setId(prefill.pipeline); setValues(prefill.values); setTimeout(() => form.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60) } }, [prefill])
  const p = catalog?.pipelines.find(x => x.id === id), picks = id === "format" || id === "handover", formats = useFormats(picks ? (values.model as string) || undefined : undefined)
  if (!catalog || !p) return <div className="page"><h1>Pipelines</h1><p>Waiting for the lab's API.</p></div>
  const full = Object.fromEntries(p.fields.map(f => [f.name, values[f.name] ?? (picks && ((f.name === "iters" && values.format !== "autoround") || (f.name === "rows" && values.format !== "exl3")) ? null : f.default) ?? null]))
  const mineOnly = Object.fromEntries(Object.entries(values).filter(([k, x]) => p.fields.some(f => f.name === k) && x != null))
  const say_ = (e: unknown) => { setNote(""); setError(say(e)) }
  function set(field: string, value: unknown) {
    setCommand("")
    setValues(old => { const next = { ...old, [field]: value }; if (field === "model") { delete next.adapter; delete next.optimizations; if (p!.fields.some(f => f.name === "precision" && f.options?.includes("gguf"))) next.precision = models.find(m => m.id === value)?.fixed ?? "bf16" } return next })
  }
  function choose(next: string) { setId(next); setError(""); setNote(""); setCommand(""); setJson(undefined); setValues(old => old.model ? { model: old.model } : {}) }
  const body = { experiment: key, jobs: [{ pipeline: id, values: full }] }
  async function start() { setError(""); try { await send("POST", "jobs", body); setNote("Added to the queue below."); refresh(); setValues(old => ({ ...old, out: "" })) } catch (e) { say_(e) } }
  async function check() { setError(""); try { const [args] = await send<string[][]>("POST", "jobs/check", body); setCommand(`./start.sh ${args[1] === "lab.formats" ? "compress" : "pipeline"} ` + args.slice(2).join(" ")); setNote("These settings are valid.") } catch (e) { say_(e) } }
  /* A file added from a field is meant for that field. It is checked as that type, whatever it looks like. */
  async function receive(h: Held) {
    const accepts = p!.fields.find(f => f.name === adding)!.accepts!
    const files = await Promise.all(h.files.map(async f => {
      if (f.refused || accepts.includes(f.kind)) return f
      try { return { ...f, kind: accepts[0], report: await get<Report>(`uploads/${h.token}/${f.id}?kind=${accepts[0]}`) } } catch { return f }
    }))
    setHeld({ ...h, files })
  }
  function paste(text: string) {
    setJson(text)
    try {
      const found = JSON.parse(text)
      if (!found || typeof found !== "object" || Array.isArray(found)) throw Error("Write one JSON object")
      const unknown = Object.keys(found).filter(k => !p!.fields.some(f => f.name === k))
      if (unknown.length) throw Error("Unknown setting: " + unknown.join(", "))
      setValues(found); setError("")
    } catch (e) { say_(e) }
  }
  const own = saved.filter(s => s.pipeline === id), way = picks ? formats.data?.formats.find(f => f.id === values.format)?.variations.find(v => v.id === values.variation) : undefined
  /* A setting that this format does not know is not shown. */
  const fitting = p.fields.filter(f => !picks || !(["format", "variation"].includes(f.name) || (f.name === "data" && !way?.calibration) || (f.name === "iters" && values.format !== "autoround") || (f.name === "rows" && values.format !== "exl3")))
  const basic = fitting.filter(f => !f.advanced), advanced = fitting.filter(f => f.advanced)
  const roles = id === "distill" ? basic.filter(f => f.kind === "model") : []
  const control = (f: Field) => <Control key={id + f.name} f={f} values={{ ...full }} set={x => set(f.name, x)} view={view} upload={() => setAdding(adding === f.name ? undefined : f.name)} />
  const other = models.find(m => m.id === values.model)
  const ready = modelsOf(view, models).filter(m => m.ready), shown = ready.find(m => m.id === (values.model ?? values.teacher)) ?? ready[0]
  return <div className="page wide"><h1>Pipelines</h1><p>Work on the models of {view.experiment.name}. Every result is a new copy inside this experiment. Originals never change.</p>
    {!shown && <section className="panelTop"><p>None of the models of this experiment is on this computer yet, so nothing can run. <button className="link" onClick={() => go("Models", "get")}>Get one</button></p></section>}
    {shown && <section className="panelTop"><div className="row spread wrap"><h3><SlidersHorizontal />Optimizations<Tip title="Optimizations">What this model already has, what can be added and what does not fit it, worked out from its own files. Click one to read about it and to fill in the form below. Nothing starts by itself.</Tip></h3><div className="row wrap"><select aria-label="Model to look at" value={shown.id} onChange={e => set("model", e.target.value)}>{ready.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</select><Button size="sm" variant="secondary" onClick={() => go("Library")}><LibraryBig />Library</Button></div></div><Optimizations key={shown.id} model={shown} /></section>}
    <div className="pipeline" ref={form}><nav className="side">{["Train", "Shrink", "Look inside"].map(g => <div key={g}><small>{g}</small>{catalog.pipelines.filter(x => x.group === g).map(x => <button key={x.id} className={x.id === id ? "on" : ""} onClick={() => choose(x.id)}>{x.name}</button>)}</div>)}</nav>
      <section><h3>{p.name}<Tip title={p.name}><p>{p.steps}</p><p><b>Makes:</b> {p.makes}</p>{p.needs && <p>Only models that support this are listed.</p>}</Tip></h3><p>{p.summary}</p>
        {(p.presets.length > 0 || own.length > 0) && <div><h4>Starting points</h4><div className="options compact">{p.presets.map(x => <button key={x.name} onClick={() => setValues(old => ({ ...old, ...x.values }))}><strong>{x.name}</strong><span>{x.note}</span></button>)}{own.map(x => <div className="own" key={x.name}><button onClick={() => setValues(old => ({ ...old, ...x.values }))}><strong>{x.name}</strong><span>Saved by you</span></button><Button size="icon-xs" variant="ghost" title={"Delete " + x.name} onClick={() => send<Saved[]>("DELETE", `experiments/${key}/configs/${id}/${x.name}`).then(setSaved).catch(say_)}><Trash2 /></Button></div>)}</div></div>}
        <Tabs value={json === undefined ? "Form" : "JSON"} onValueChange={t => { setError(""); setJson(t === "JSON" ? JSON.stringify(full, null, 2) : undefined) }} className="tabbed"><TabsList>{["Form", "JSON"].map(t => <TabsTrigger key={t} value={t}>{t}</TabsTrigger>)}</TabsList>
          <TabsContent value="Form" className="stack">{roles.length === 2 && <div className="roles"><div><GraduationCap /><strong>Teacher</strong>{control(roles.find(f => f.name === "teacher")!)}</div><ArrowRight /><div><UserRound /><strong>Student</strong>{control(roles.find(f => f.name === "model")!)}</div></div>}
            {picks && <><div className="fields">{control(p.fields.find(f => f.name === "model")!)}</div><FormatPicker {...formats} format={String(values.format ?? "")} variation={String(values.variation ?? "")} set={v => { setCommand(""); setValues(old => ({ ...old, ...v })) }} making={id === "format"} switchTo={next => { const keep = { model: values.model, format: values.format, variation: values.variation }; choose(next); setValues(keep) }} /></>}
            <div className="fields">{basic.filter(f => !roles.includes(f) && !(picks && f.name === "model")).map(control)}</div>{advanced.length > 0 && <details><summary>Advanced settings ({advanced.length})</summary><div className="fields">{advanced.map(control)}</div></details>}
            {adding && (held ? <Review view={view} held={held} setHeld={setHeld} done={(v, added) => { setView(v); const f = p.fields.find(x => x.name === adding), hit = added.find(a => f?.accepts?.includes(a.kind)); if (hit) set(adding, hit.id); setAdding(undefined) }} /> : <Drop view={view} text="Add the data for this run" onHeld={h => receive(h)} />)}</TabsContent>
          <TabsContent value="JSON" className="stack"><p>Every setting of this pipeline. Paste settings from an agent or another experiment here. The form follows.</p><Textarea className="code tall" aria-label="Settings as JSON" spellCheck={false} value={json ?? ""} onChange={e => paste(e.target.value)} /><div className="row"><CopyButton label="Copy" text={json ?? ""} /></div></TabsContent></Tabs>
        {other && p.group === "Shrink" && <p className="small">{other.name} is {size(other.bytes)} now.</p>}
        <Problem text={error} />{note && <p className="complete">{note}</p>}{command && <div className="codeBlock"><div className="row spread"><small>The same in a terminal</small><CopyButton size="xs" text={command} /></div><pre>{command}</pre></div>}
        <div className="row wrap"><Button onClick={start}><Play />{active ? "Add to queue" : "Start"}</Button><Button variant="secondary" onClick={check}>Check settings</Button>
          <span className="row saveAs"><input aria-label="Name for these settings" placeholder="Name to save as" value={name} onChange={e => setName(e.target.value)} /><Button variant="secondary" disabled={!name.trim()} onClick={async () => { try { const { out: _, ...keep } = mineOnly; await send("POST", `experiments/${key}/configs`, { name: name.trim().replace(/\s+/g, "-"), pipeline: id, values: keep }); setSaved(await get<Saved[]>(`experiments/${key}/configs`)); setName("") } catch (e) { say_(e) } }}><Save />Save settings</Button></span></div></section></div>
    <h2>Work in this experiment</h2><section>{jobs.length ? jobs.map(j => <JobRow key={j.id} job={j} refresh={refresh} />) : <p>Nothing has run yet. Jobs wait in a queue and run one at a time, because each one needs the graphics card.</p>}</section></div>
}
