import { useEffect, useRef, useState } from "react"
import { ArrowRight, CloudUpload, FileUp, GraduationCap, LibraryBig, Play, Save, SlidersHorizontal, Trash2, UserRound } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { useLab, usePoll } from "./session"
import { CopyButton, Label, Problem, Tip, Toggles } from "./parts"
import { Drop, Review } from "./Files"
import { JobRow } from "./Tests"
import { Optimizations } from "./Details"
import { FormatPicker, useFormats } from "./Formats"
import { CloudRun, useCloud } from "./Cloud"
import { get, live, modelsOf, precision, runtimeOf, say, send, size, type Field, type Held, type Job, type Report, type View } from "./types"

type Values = Record<string, unknown>
type Saved = { name: string; pipeline: string; values: Values }

export function Control({ f, values, set, view, upload }: { f: Field; values: Values; set: (v: unknown) => void; view: View; upload: () => void }) {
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
      {f.kind === "data" && <Button type="button" size="icon-sm" variant="secondary" title={"Add " + type?.toLowerCase()} onClick={upload} aria-label={"Add " + type?.toLowerCase()}><FileUp /></Button>}</div>{note && <small className="fieldNote">{note}</small>}</Label>
  }
  return <Label text={text} tip={f.help}><input aria-label={f.label} value={String(value ?? "")} placeholder={f.hint} onChange={e => set(e.target.value)} /></Label>
}

export function Pipelines() {
  const { catalog, models, settings, view: v, setView, prefill, go, openSettings, refresh: refreshLab } = useLab(), view = v!, key = view.experiment.id
  const [id, setId] = useState(prefill?.pipeline ?? "qlora"), [values, setValues] = useState<Values>(prefill?.values ?? {})
  const [jobs, setJobs] = useState<Job[]>([]), [error, setError] = useState(""), [note, setNote] = useState(""), [json, setJson] = useState<string>(), [saved, setSaved] = useState<Saved[]>([]), [name, setName] = useState(""), [vary, setVary] = useState({ field: "", text: "" })
  const [adding, setAdding] = useState<string>(), [held, setHeld] = useState<Held>(), [command, setCommand] = useState(""), [renting, rent] = useState(false), cloud = useCloud()
  const form = useRef<HTMLDivElement>(null)
  const [trouble, setTrouble] = useState("")
  const refresh = () => { get<Job[]>("jobs?experiment=" + key).then(j => { setJobs(j); setTrouble("") }).catch(e => setTrouble("The jobs could not be read. " + say(e))) }
  usePoll(refresh, 3000, [key], ["jobs"])
  const active = jobs.filter(j => live(j.status)).length
  useEffect(() => { refreshLab(); get<View>("experiments/" + key).then(setView).catch(e => setTrouble(say(e))) }, [active])
  useEffect(() => { get<Saved[]>(`experiments/${key}/configs`).then(setSaved).catch(e => setTrouble("The saved settings could not be read. " + say(e))) }, [key])
  useEffect(() => { if (prefill) { setId(prefill.pipeline); setValues(prefill.values); setTimeout(() => form.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60) } }, [prefill])
  /* One model for the whole page. It is the one in use elsewhere, until another is chosen at the top. A model that was
     asked for but is not here is never replaced in silence, because the work would then run on the wrong one. */
  const ready = modelsOf(view, models).filter(m => m.ready)
  const chosen = values.model ? ready.find(m => m.id === values.model) : [settings.targets[0]?.model, ...ready.map(m => m.id)].filter(x => x !== values.teacher).map(x => ready.find(m => m.id === x)).find(Boolean)
  const p = catalog?.pipelines.find(x => x.id === id), picks = id === "format" || id === "handover", formats = useFormats(picks ? chosen?.id : undefined)
  if (!catalog || !p) return <div className="page"><h1>Pipelines</h1>
    {trouble ? <><Problem text={trouble} /><div><Button variant="secondary" onClick={() => { refreshLab(); refresh() }}>Try again</Button></div></> : <p>Reading the pipelines…</p>}</div>
  const full = Object.fromEntries(p.fields.map(f => [f.name, f.name === "model" ? chosen?.id ?? null : f.name === "precision" && f.options?.includes("gguf") && chosen?.fixed ? chosen.fixed : values[f.name] ?? (picks && ((f.name === "iters" && values.format !== "autoround") || (f.name === "rows" && values.format !== "exl3")) ? null : f.default) ?? null]))
  const mineOnly = Object.fromEntries(Object.entries(values).filter(([k, x]) => p.fields.some(f => f.name === k) && x != null))
  const say_ = (e: unknown) => { setNote(""); setError(say(e)) }
  function set(field: string, value: unknown) {
    setCommand("")
    setValues(old => { const next = { ...old, [field]: value }; if (field === "model") { delete next.adapter; delete next.optimizations; if (p!.fields.some(f => f.name === "precision" && f.options?.includes("gguf"))) next.precision = models.find(m => m.id === value)?.fixed ?? "bf16" } return next })
  }
  function choose(next: string) { setId(next); setVary({ field: "", text: "" }); setError(""); setNote(""); setCommand(""); setJson(undefined); setValues(old => old.model ? { model: old.model } : {}) }
  /* One job per value of a setting. Everything else stays the same, so a difference has one cause. */
  const several = [...new Set(vary.field ? vary.text.split(/[\s,;]+/).filter(Boolean) : [])], numeric = p.fields.some(f => f.name === vary.field && f.kind === "number")
  const tries = several.map(v => ({ ...full, [vary.field]: numeric ? Number(v) : v, out: full.out ? `${full.out}-${vary.field}-${v.replace(/[^a-zA-Z0-9]/g, "_")}` : "" }))
  const body = { experiment: key, jobs: (tries.length ? tries : [full]).map(values => ({ pipeline: id, values })) }
  async function start(cloud?: number) { setError(""); try { await send("POST", "jobs", cloud ? { ...body, jobs: body.jobs.map(j => ({ ...j, cloud })) } : body); setNote(tries.length > 1 ? `${tries.length} jobs were added to the queue below.` : "Added to the queue below."); refresh(); setValues(old => ({ ...old, out: "" })); setVary({ field: "", text: "" }) } catch (e) { say_(e) } }
  async function check() { setError(""); try { const [args] = await send<string[][]>("POST", "jobs/check", body); setCommand(`./start.sh ${args[1] === "lab.formats" ? "compress" : "pipeline"} ` + args.slice(2).join(" ")); setNote(tries.length > 1 ? `These settings are valid. ${tries.length} jobs would run one after another. The command shows the first.` : "These settings are valid.") } catch (e) { say_(e) } }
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
  const works = p.fields.some(f => f.name === "model"), blocked = works && p.needs && chosen && !chosen.can.includes(p.needs) ? chosen.cannot?.[p.needs] ?? "This model does not support it." : ""
  const stopped = works && (!chosen || !!blocked)
  return <div className="page wide"><h1>Pipelines</h1><p>Work on the models of {view.experiment.name}. Every result is a new copy inside this experiment. Originals never change.</p>
    {!ready.length && <section className="panelTop"><p>None of the models of this experiment is on this computer yet, so nothing can run. <button className="link" onClick={() => go("Models", "get")}>Get one</button></p></section>}
    {ready.length > 0 && <section className="panelTop"><Label text="Model you are working on" tip="Every pipeline on this page uses this model. It is only read. The result is always a new copy."><select aria-label="Model you are working on" value={chosen?.id ?? ""} onChange={e => set("model", e.target.value)}>{!chosen && <option value="">Choose…</option>}{ready.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</select></Label>
      {!chosen && <Problem text={`${values.model ?? "This model"} is not a model of this experiment. Choose one.`} />}</section>}
    {chosen && <section className="panelTop"><div className="row spread wrap"><h3><SlidersHorizontal />Optimizations<Tip title="Optimizations">What this model already has, what can be added and what does not fit it, worked out from its own files. Click one to read about it and to fill in the form below. Nothing starts by itself.</Tip></h3><Button size="sm" variant="secondary" onClick={() => go("Library")}><LibraryBig />Library</Button></div><Optimizations key={chosen.id} model={chosen} /></section>}
    <div className="pipeline" ref={form}><nav className="side">{["Train", "Shrink", "Look inside"].map(g => <div key={g}><small>{g}</small>{catalog.pipelines.filter(x => x.group === g).map(x => <button key={x.id} className={x.id === id ? "on" : ""} onClick={() => choose(x.id)}>{x.name}</button>)}</div>)}</nav>
      <section><h3>{p.name}<Tip title={p.name}><p>{p.steps}</p><p><b>Makes:</b> {p.makes}</p></Tip></h3><p>{p.summary}</p>
        {(p.presets.length > 0 || own.length > 0) && <div><h4>Starting points</h4><div className="options compact">{p.presets.map(x => <button key={x.name} onClick={() => setValues(old => ({ ...old, ...x.values }))}><strong>{x.name}</strong><span>{x.note}</span></button>)}{own.map(x => <div className="own" key={x.name}><button onClick={() => setValues(old => ({ ...old, ...x.values }))}><strong>{x.name}</strong><span>Saved by you</span></button><Button size="icon-xs" variant="ghost" title={"Delete " + x.name} onClick={() => send<Saved[]>("DELETE", `experiments/${key}/configs/${id}/${x.name}`).then(setSaved).catch(say_)} aria-label={"Delete " + x.name}><Trash2 /></Button></div>)}</div></div>}
        <Tabs value={json === undefined ? "Form" : "JSON"} onValueChange={t => { setError(""); setJson(t === "JSON" ? JSON.stringify(full, null, 2) : undefined) }} className="tabbed"><TabsList>{["Form", "JSON"].map(t => <TabsTrigger key={t} value={t}>{t}</TabsTrigger>)}</TabsList>
          <TabsContent value="Form" className="stack">{roles.length === 2 && <div className="roles"><div><GraduationCap /><strong>Teacher</strong>{control(roles.find(f => f.name === "teacher")!)}</div><ArrowRight /><div><UserRound /><strong>Student</strong><p>{chosen?.name ?? "Not chosen"}, the model at the top of this page</p></div></div>}
            {picks && <><FormatPicker {...formats} format={String(values.format ?? "")} variation={String(values.variation ?? "")} set={v => { setCommand(""); setValues(old => ({ ...old, ...v })) }} making={id === "format"} switchTo={next => { const keep = { model: chosen?.id, format: values.format, variation: values.variation }; choose(next); setValues(keep) }} /></>}
            <div className="fields">{basic.filter(f => !roles.includes(f) && f.name !== "model").map(control)}</div>{advanced.length > 0 && <details><summary>Advanced settings ({advanced.length})</summary><div className="fields">{advanced.map(control)}</div></details>}
            {p.group === "Train" && p.fields.some(f => f.name === "out") && <details><summary>Try several values of one setting</summary><p className="small">Starts one job for each value and changes nothing else. Each finished job shows its best validation loss, so you can see which value worked. Then test the best ones on your questions, because a low loss is not yet a right answer.</p>
              <div className="fields"><Label text="Setting"><select aria-label="Setting to vary" value={vary.field} onChange={e => setVary({ ...vary, field: e.target.value })}><option value="">None</option>{fitting.filter(f => f.kind === "number" || f.kind === "choice").map(f => <option key={f.name} value={f.name}>{f.label}</option>)}</select></Label>
                {vary.field && <Label text="Values" tip="Separate them with commas. A learning rate is usually tried in steps of two or three times, such as 0.0001, 0.0002, 0.0005."><input aria-label="Values to try" value={vary.text} placeholder={fitting.find(f => f.name === vary.field)?.options?.join(", ") ?? "for example 0.0001, 0.0002"} onChange={e => setVary({ ...vary, text: e.target.value })} /></Label>}</div>{several.length > 1 && !!full.out && <p className="small">{several.length} jobs, saved as {tries.slice(0, 3).map(t => t.out).join(", ")}{tries.length > 3 && " and so on"}.</p>}</details>}
            {adding && (held ? <Review view={view} held={held} setHeld={setHeld} done={(v, added) => { setView(v); const f = p.fields.find(x => x.name === adding), hit = added.find(a => f?.accepts?.includes(a.kind)); if (hit) set(adding, hit.id); setAdding(undefined) }} /> : <Drop view={view} text="Add the data for this run" onHeld={h => receive(h)} />)}</TabsContent>
          <TabsContent value="JSON" className="stack"><p>Every setting of this pipeline. Paste settings from an agent or another experiment here. The form follows.</p><Textarea className="code tall" aria-label="Settings as JSON" spellCheck={false} value={json ?? ""} onChange={e => paste(e.target.value)} /><div className="row"><CopyButton label="Copy" text={json ?? ""} /></div></TabsContent></Tabs>
        {works && (blocked ? <p className="alert" role="alert">{chosen!.name} cannot be used for this. {blocked}</p> : chosen && <p className="small">Works on <b>{chosen.name}</b> ({size(chosen.bytes)}), which stays as it is. The result appears in {view.experiment.name}.</p>)}
        <Problem text={error} />{note && <p className="complete">{note}</p>}{command && <div className="codeBlock"><div className="row spread"><small>The same in a terminal</small><CopyButton size="xs" text={command} /></div><pre>{command}</pre></div>}
        <div className="row wrap"><Button disabled={stopped} onClick={() => start()}><Play />{tries.length > 1 ? `Start ${tries.length} jobs` : active ? "Add to queue" : "Start"}</Button><Button variant="secondary" disabled={stopped} onClick={check}>Check settings</Button>{cloud?.on && cloud.pipelines.includes(id) && <Button variant="secondary" disabled={stopped} onClick={() => rent(true)}><CloudUpload />Run in the cloud</Button>}
          <span className="row saveAs"><input aria-label="Name for these settings" placeholder="Name to save as" value={name} onChange={e => setName(e.target.value)} /><Button variant="secondary" disabled={!name.trim()} onClick={async () => { try { const { out: _, ...keep } = mineOnly; await send("POST", `experiments/${key}/configs`, { name: name.trim().replace(/\s+/g, "-"), pipeline: id, values: keep }); setSaved(await get<Saved[]>(`experiments/${key}/configs`)); setName("") } catch (e) { say_(e) } }}><Save />Save settings</Button></span></div>{cloud && !cloud.on && cloud.pipelines.includes(id) && <p className="small">Too big for this graphics card? <button className="link" onClick={() => openSettings("Cloud")}>Rent a computer for one run</button></p>}
        {renting && <CloudRun pipeline={id} jobs={body.jobs.map(j => j.values)} experiment={key} onClose={() => rent(false)} onDone={start} />}</section></div>
    <h2>Work in this experiment</h2><section>{jobs.length ? jobs.map(j => <JobRow key={j.id} job={j} refresh={refresh} />) : <p>Nothing has run yet. Jobs wait in a queue and run one at a time, because each one needs the graphics card.</p>}</section></div>
}
