/* "Set up": four steps from "what do I want" to a job in the queue. Every setting explains itself on the page. */
import { useEffect, useRef, useState, type ReactNode } from "react"
import { ArrowLeft, ArrowRight, BookOpen, CheckCircle2, Circle, CircleAlert, CloudUpload, GraduationCap, Info, OctagonX, Play, Save, Trash2, UserRound } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Switch } from "@/components/ui/switch"
import { Textarea } from "@/components/ui/textarea"
import { Pick } from "./Pick"
import { CloudRun, useCloud } from "./Cloud"
import { Optimizations } from "./Details"
import { Control } from "./Control"
import { named, terminal } from "./design"
import { Drop, Review as FileReview } from "./Files"
import { FormatPicker, useFormats } from "./Formats"
import { Explained } from "./PipelineManual"
import { Picture } from "./Pictures"
import { Confirm, CopyButton, Label, Problem, Tip } from "./parts"
import { useLab } from "./session"
import { done, refusal, taskOf, type Manual, type Values } from "./manual"
import { get, modelsOf, say, send, size, type Field, type Held, type Model, type Report, type View } from "./types"

export type Draft = { id?: string; values: Values; step: number }
type Saved = { name: string; pipeline: string; values: Values }
type Look = { stop: string | null; checks: { state: "ok" | "note" | "stop"; title: string; text: string }[]; steps: string[]; makes: string; kind: string; command: string[] | null }
const STEPS = ["Choose the work", "Settings", "Name and reason", "Check and start"]
const marks = { ok: ["Good", CheckCircle2], note: ["Note", CircleAlert], stop: ["Stop", OctagonX] } as const
const gives: Record<string, string> = { model: "a new model", adapter: "a small add-on for this model", report: "a report, and no new model", folder: "a folder with files" }

/* One setting with its explanation in sight. A choice with few answers shows them all, each with what it means. */
function Setting({ f, children, value, set }: { f: Field; children: ReactNode; value: unknown; set: (v: unknown) => void }) {
  if (f.kind === "flag") return <label className={"stPick" + (value ? " on" : "")}><Switch checked={!!value} onCheckedChange={v => set(v)} /><span><strong>{f.label}</strong><small>{f.help}</small></span></label>
  return <div className="plSetting">{children}<p className="small">{f.help}{f.kind === "number" && ` Allowed: ${f.min} to ${f.max}. Normal: ${String(f.default)}.`}</p></div>
}

export function Setup({ view, manual, model, draft, put, started }: { view: View; manual: Manual; model?: Model; draft: Draft; put: (d: Draft) => void; started: (n: number) => void }) {
  const { catalog, models, setView, openSettings } = useLab(), key = view.experiment.id, { id, values, step } = draft
  const [error, setError] = useState(""), [note, setNote] = useState(""), [saved, setSaved] = useState<Saved[]>([]), [name, setName] = useState(""), [removing, remove] = useState<Saved>()
  const [vary, setVary] = useState({ field: "", text: "" }), [json, setJson] = useState<string>(), [adding, setAdding] = useState<string>(), [held, setHeld] = useState<Held>()
  const [look, setLook] = useState<Look>(), [blind, setBlind] = useState(""), [busy, setBusy] = useState(false), [renting, rent] = useState(false), [reading, read] = useState<string>(), cloud = useCloud()
  const head = useRef<HTMLHeadingElement>(null), moved = useRef(false)
  const p = catalog!.pipelines.find(x => x.id === id), task = taskOf(manual, id), picks = id === "format" || id === "handover", formats = useFormats(picks ? model?.id : undefined)
  const way = picks ? formats.data?.formats.find(f => f.id === values.format)?.variations.find(v => v.id === values.variation) : undefined
  const refuse = (which?: string) => refusal(catalog!.pipelines.find(x => x.id === which), model, modelsOf(view, models), view.adapters)
  const names = !p || p.fields.some(f => f.name === "out"), steps = names ? [0, 1, 2, 3] : [0, 1, 3], blocked = refuse(id)
  useEffect(() => { get<Saved[]>(`experiments/${key}/configs`).then(s => setSaved(Array.isArray(s) ? s : [])).catch(e => setError("The saved settings could not be read. " + say(e))) }, [key])
  useEffect(() => { if (moved.current) { head.current?.focus({ preventScroll: true }); head.current?.scrollIntoView({ block: "nearest" }) } }, [step, id])

  const own = new Set(p?.fields.map(f => f.name))
  const proposed = p && names && model ? named(model.id, done(p.id, { ...Object.fromEntries(p.fields.map(f => [f.name, f.default])), ...Object.fromEntries(Object.entries(values).filter(([, v]) => v != null)) }, way?.bits), models).slice(0, 64) : ""
  const full: Values = Object.fromEntries((p?.fields ?? []).map(f => [f.name, f.name === "model" ? model?.id ?? null : f.name === "out" ? values.out || proposed :
    f.name === "precision" && f.options?.includes("gguf") && model?.fixed ? model.fixed : values[f.name] ?? (picks && ((f.name === "iters" && values.format !== "autoround") || (f.name === "rows" && values.format !== "exl3")) ? null : f.default) ?? null]))
  /* One job for each value of a setting. Everything else stays the same, so a difference has one cause. */
  const several = [...new Set(vary.field ? vary.text.split(/[\s,;]+/).filter(Boolean) : [])], numeric = p?.fields.some(f => f.name === vary.field && f.kind === "number")
  const tries: Values[] = several.map(v => ({ ...full, [vary.field]: numeric ? Number(v) : v, out: `${full.out}-${vary.field}-${v.replace(/[^a-zA-Z0-9]/g, "_")}` }))
  const jobs = (tries.length ? tries : [full]).map(values => ({ pipeline: id!, values }))
  const stamp = JSON.stringify(jobs)
  useEffect(() => {
    if (step !== 3 || !p || !model) return
    let here = true
    setLook(undefined); setBlind("")
    send<Look>("POST", "pipelines/review", { experiment: key, pipeline: id, values: jobs[0].values }).then(r => here && (r?.checks ? setLook(r) : setBlind("No answer"))).catch(e => here && setBlind(say(e)))
    return () => { here = false }
  }, [step, stamp])

  const move = (to: number) => { moved.current = true; setError(""); setNote(""); put({ ...draft, step: to }) }
  const set = (field: string, value: unknown) => put({ ...draft, values: { ...values, [field]: value } })
  const choose = (next?: string, keep: Values = {}) => { moved.current = true; setVary({ field: "", text: "" }); setJson(undefined); setError(""); setNote(""); put({ id: next, values: keep, step: 0 }) }
  const next = () => move(steps[steps.indexOf(step) + 1]), back = () => step === 0 ? choose() : move(steps[steps.indexOf(step) - 1])
  const missing = (p?.fields ?? []).filter(f => f.required && !["model", "out", "reason"].includes(f.name) && (full[f.name] == null || full[f.name] === ""))
  const noReason = !!p?.fields.some(f => f.name === "reason" && f.required) && !String(full.reason ?? "").trim()

  async function start(price?: number) {
    setError(""); setBusy(true)
    try { await send("POST", "jobs", { experiment: key, jobs: price ? jobs.map(j => ({ ...j, cloud: price })) : jobs }); setVary({ field: "", text: "" }); put({ id: undefined, values: {}, step: 0 }); started(jobs.length) } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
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
      const unknown = Object.keys(found).filter(k => !own.has(k))
      if (unknown.length) throw Error("Unknown setting: " + unknown.join(", "))
      const { model: _, ...rest } = found
      put({ ...draft, values: rest }); setError("")
    } catch (e) { setError(say(e)) }
  }
  const keepSettings = async () => { try { const { out: _, reason: __, ...keep } = Object.fromEntries(Object.entries(values).filter(([k, v]) => own.has(k) && v != null)); await send("POST", `experiments/${key}/configs`, { name: name.trim().replace(/\s+/g, "-"), pipeline: id, values: keep }); setSaved(await get<Saved[]>(`experiments/${key}/configs`)); setNote(`Saved as ${name.trim()}. It appears under Starting points the next time you choose this work.`); setName("") } catch (e) { setError(say(e)) } }

  const control = (f: Field) => <Setting key={f.name} f={f} value={full[f.name]} set={v => set(f.name, v)}><Control bare f={f} values={full} set={v => set(f.name, v)} view={view} upload={() => setAdding(adding === f.name ? undefined : f.name)} /></Setting>
  /* A setting that this format does not know is not shown. */
  const fitting = (p?.fields ?? []).filter(f => !["model", "out", "reason"].includes(f.name) && (!picks || !(["format", "variation"].includes(f.name) || (f.name === "data" && !way?.calibration) || (f.name === "iters" && values.format !== "autoround") || (f.name === "rows" && values.format !== "exl3"))))
  const teacher = fitting.find(f => f.name === "teacher"), basic = fitting.filter(f => !f.advanced && f !== teacher), more = fitting.filter(f => f.advanced), ready = saved.filter(s => s.pipeline === id)
  const info = (w: string, text = "How it works, in detail") => <Button size="sm" variant="ghost" onClick={() => read(w)}><BookOpen />{text}</Button>

  const choosing = !id || !p || !task
  const groups = [...new Set(manual.tasks.map(t => t.group))]
  const first = choosing ? <div className="stack">{groups.map(g => <div key={g} className="plGroup"><h3>{g}</h3><ul className="plTasks">{manual.tasks.filter(t => t.group === g).map(t => {
    const able = t.ways.filter(w => !refuse(w.id)), no = able.length ? "" : refuse(t.ways[0].id)
    return <li key={t.id} className={no ? "shut" : ""}><Picture kind={t.picture} words={false} /><h4>{t.name}</h4><p>{t.what}</p>{no && <p className="plNo"><Info />Not possible with {model!.name}. {no}</p>}
      <div className="row wrap"><Button size="sm" disabled={!!no} aria-label={"Choose: " + t.name} onClick={() => choose(able[0].id)}>Choose<ArrowRight /></Button>{manual.chapters[t.ways[0].id] && <Button size="sm" variant="ghost" aria-label={"How it works: " + t.name} onClick={() => read(t.ways[0].id)}><BookOpen />How it works</Button>}</div></li>
  })}</ul></div>)}
    {model && <details><summary>What does {model.name} already have, and what would suit it?</summary><p className="small">Worked out from the files of this model. Open an entry to read about it. Nothing starts by itself.</p><Optimizations key={model.id} model={model} /></details>}</div> :
    <div className="stack"><p>{task.what}</p><Picture kind={task.picture} />
      {task.ways.length > 1 && <fieldset className="stPicks"><legend>How do you want to do it?</legend>
        <RadioGroup className="stPicks two" aria-label="How do you want to do it?" value={id}
          onValueChange={v => choose(v, picks && ["format", "handover"].includes(v) ? { format: values.format, variation: values.variation } : {})}>
        {task.ways.map(w => { const no = refuse(w.id); return <label key={w.id} className={"stPick" + (w.id === id ? " on" : "")}><RadioGroupItem value={w.id} disabled={!!no} /><span><strong>{w.name}</strong><small>{w.note}</small>{no && <small className="note">{no}</small>}</span></label> })}</RadioGroup></fieldset>}
      {manual.about[id] && <dl className="plWords">{["use", "avoid", "helps", "costs"].map(k => <div key={k}><dt>{manual.parts.find(x => x.id === k)!.name}</dt><dd>{manual.about[id][k]}</dd></div>)}</dl>}
      <div>{info(id)}</div></div>

  const second = p && <div className="stack">
    {(p.presets.length > 0 || ready.length > 0) && <div><h3 className="h4">Starting points</h3><p className="small">A starting point fills in the settings below. You can change every one of them afterwards.</p><div className="options compact">{p.presets.map(x => <button key={x.name} onClick={() => { put({ ...draft, values: { ...values, ...x.values } }); setNote(x.name + " filled in the settings.") }}><strong>{x.name}</strong><span>{x.note}</span></button>)}{ready.map(x => <div className="own" key={x.name}><button onClick={() => { put({ ...draft, values: { ...values, ...x.values } }); setNote(x.name + " filled in the settings.") }}><strong>{x.name}</strong><span>Saved by you</span></button><Button size="icon-xs" variant="ghost" title={"Delete " + x.name} aria-label={"Delete " + x.name} onClick={() => remove(x)}><Trash2 /></Button></div>)}</div></div>}
    {teacher && <div className="roles"><div><GraduationCap /><strong>Teacher</strong>{control(teacher)}</div><ArrowRight /><div><UserRound /><strong>Student</strong><p>{model?.name ?? "Not chosen"}, the model you are working on</p></div></div>}
    {picks && <FormatPicker {...formats} format={String(values.format ?? "")} variation={String(values.variation ?? "")} set={v => put({ ...draft, values: { ...values, ...v } })} making={id === "format"} switchTo={to => put({ ...draft, id: to, values: { format: values.format, variation: values.variation } })} />}
    {basic.length > 0 && <div className="plSettings">{basic.map(control)}</div>}
    {!fitting.length && !picks && <p>This work has no settings. Go on to the next step.</p>}
    {adding && (held ? <FileReview view={view} held={held} setHeld={setHeld} done={(v, added) => { setView(v); const f = p.fields.find(x => x.name === adding), hit = added.find(a => f?.accepts?.includes(a.kind)); if (hit) set(adding, hit.id); setAdding(undefined) }} /> : <Drop view={view} text="Add the data for this run" onHeld={h => receive(h)} />)}
    {more.length > 0 && <details><summary>More settings ({more.length}). The normal values are right for most work.</summary><div className="plSettings">{more.map(control)}</div></details>}
    {p.group === "Train" && names && <details><summary>Try several values of one setting</summary><p className="small">Starts one run for each value and changes nothing else. Each finished run shows its best validation loss, which is how far it is from the right answers. Then test the best ones on your questions, because a low loss is not yet a right answer.</p>
      <div className="fields"><Label text="Setting"><Pick aria-label="Setting to vary" value={vary.field} onChange={e => setVary({ ...vary, field: e.target.value })}><option value="">None</option>{fitting.filter(f => f.kind === "number" || f.kind === "choice").map(f => <option key={f.name} value={f.name}>{f.label}</option>)}</Pick></Label>
        {vary.field && <Label text="Values, separated by commas"><Input aria-label="Values to try" value={vary.text} placeholder={fitting.find(f => f.name === vary.field)?.options?.join(", ") ?? "for example 0.0001, 0.0002"} onChange={e => setVary({ ...vary, text: e.target.value })} /></Label>}</div></details>}
    <details onToggle={e => { if ((e.target as HTMLDetailsElement).open) setJson(JSON.stringify(full, null, 2)) }}><summary>All settings as text (JSON), for experts and agents</summary><p className="small">Copy the settings, or paste settings from somewhere else. The form above follows.</p><Textarea className="code tall" aria-label="Settings as JSON" spellCheck={false} value={json ?? ""} onChange={e => paste(e.target.value)} /><div className="row"><CopyButton label="Copy" text={json ?? ""} /></div></details>
    <details><summary>Save these settings for another time</summary><p className="small">They appear as a starting point of this work, in this experiment.</p><div className="row wrap"><Input aria-label="Name for these settings" placeholder="For example: careful training" value={name} onChange={e => setName(e.target.value)} /><Button variant="secondary" disabled={!name.trim()} onClick={keepSettings}><Save />Save settings</Button></div></details>
    {missing.length > 0 && <p className="notice">Still to fill in: {missing.map(f => f.label).join(", ")}.</p>}</div>

  const third = p && <div className="stack"><Label text="Name of the result"><Input aria-label="Name of the result" value={String(values.out ?? proposed)} maxLength={64} onChange={e => set("out", e.target.value.replace(/\s+/g, "-"))} /></Label>
    <p className="small">The lab proposes a name that says which model it came from and what was done. Use letters, numbers, - and _. {values.out != null && values.out !== proposed && <button className="link" onClick={() => set("out", undefined)}>Use the proposed name again</button>}</p>
    {tries.length > 1 && <p className="notice">{tries.length} runs will start. They are called {tries.slice(0, 3).map(t => String(t.out)).join(", ")}{tries.length > 3 && " and so on"}.</p>}
    <Label text={"Why are you making this?" + (noReason || p.fields.some(f => f.name === "reason" && f.required) ? " (needed)" : " (you can leave this empty)")}><Textarea aria-label="Why are you making this?" value={String(values.reason ?? "")} placeholder="For example: does it still give the right answers when it is half the size?" onChange={e => set("reason", e.target.value)} /></Label>
    <p className="small">The reason is saved with the result and shown in Model versions, so that everyone knows later why this version exists.</p></div>

  const fourth = p && <div className="stack"><dl className="stFacts">{[["Work", task!.name + (task!.ways.length > 1 ? ": " + task!.ways.find(w => w.id === id)!.name : "")], ["Starts from", `${model?.name ?? "no model"}${model ? `, ${size(model.bytes)}. It is only read.` : ""}`], ...(names ? [["Makes", jobs.length > 1 ? jobs.length + " results" : String(full.out)]] : []), ["Goes into", view.experiment.name]].map(([k, v]) => <div key={k}><dt>{k}</dt><dd>{v}</dd></div>)}</dl>
    <div aria-live="polite">{look ? <><h3 className="h4">The check before the start<Tip title="The check before the start">Everything the lab can tell before the work begins: whether the model fits in memory, whether the files it needs are here, and how long it is likely to take. It is a warning, not a guarantee \u2014 it cannot know what happens once the work is running.</Tip></h3><p>What the lab knows about this run before anything starts.</p><ul className="plChecks">{look.checks.map(c => { const [word, Icon] = marks[c.state]; return <li key={c.title} className={"is-" + c.state}><Icon /><div><strong><span>{word}: </span>{c.title}</strong><p>{c.text}</p></div></li> })}</ul>
      <h3 className="h4">What will happen</h3><ol className="plSteps">{look.steps.map(s => <li key={s}>{s}</li>)}</ol><p>You get {gives[look.kind] ?? "a result"}. {look.makes}</p></> :
      blind ? <p className="notice">The check before the start is not available: {blind}. If you have not restarted the lab since its last update, stop it and start it again. You can still start the work, and the lab then refuses what is not allowed.</p> : <p>Checking the settings, the drive and the memory…</p>}</div>
    {look?.command && <details><summary>The same as a command for the terminal</summary><div className="codeBlock"><div className="row spread"><small>{jobs.length > 1 ? "The first of " + jobs.length + " runs" : "Git Bash"}</small><CopyButton size="xs" text={terminal(look.command)} /></div><pre>{terminal(look.command)}</pre></div></details>}
    <p>After you press Start, the work continues in the background. You follow it under <b>Running work</b>.</p>
    <div className="row wrap"><Button disabled={busy || !model || !!blocked || !!look?.stop || (!look && !blind)} onClick={() => start()}><Play />{jobs.length > 1 ? `Start ${jobs.length} runs` : "Start"}</Button>{cloud?.on && cloud.pipelines.includes(id!) && <Button variant="secondary" disabled={!model || !!blocked} onClick={() => rent(true)}><CloudUpload />Run it on a rented computer</Button>}</div>
    {cloud && !cloud.on && cloud.pipelines.includes(id!) && <p className="small">Too large for your graphics card? <button className="link" onClick={() => openSettings("Cloud")}>Rent a computer for one run</button></p>}
    {renting && <CloudRun pipeline={id!} jobs={jobs.map(j => j.values)} experiment={key} onClose={() => rent(false)} onDone={start} />}</div>

  const at = choosing ? 0 : step, why = ["What do you want to do with the model? Each card says what it does.", "The normal values are filled in. Each setting says what it changes.", "Give the result a name that you will understand later.", "Look at the check, then start. Nothing runs before that."][at]
  const holds = at === 0 ? !!blocked : at === 1 ? missing.length > 0 : at === 2 ? !full.out || noReason : false
  return <div className="stGuided"><ol className="stRail" aria-label="Steps">{steps.map((s, i) => <li key={s}><button disabled={choosing && s > 0 || (s > 1 && missing.length > 0) || (s === 3 && names && noReason) || (s > 0 && !!blocked)} aria-current={s === at ? "step" : undefined} onClick={() => move(s)}>{s < at ? <CheckCircle2 aria-hidden /> : <Circle aria-hidden />}<span><strong>{i + 1}. {STEPS[s]}</strong><small>{s === 0 && !choosing ? task!.name : s < at ? "Done" : s === at ? "You are here" : "Later"}</small></span></button></li>)}</ol>
    <section className="stepBody"><h2 ref={head} tabIndex={-1}>{steps.indexOf(at) + 1}. {at === 0 && !choosing ? task!.name : STEPS[at]}</h2><p>{at === 0 && !choosing ? "Read what it does, then go on to the settings." : why}</p>
      {blocked && !choosing && <p className="alert" role="alert">{model!.name} cannot be used for this. {blocked}</p>}
      {[first, second, third, fourth][at]}<Problem text={error} />{note && <p className="complete" role="status">{note}</p>}
      {!choosing && <div className="row spread wrap stepFoot"><Button variant="secondary" onClick={back}><ArrowLeft />{at === 0 ? "Choose other work" : "Back"}</Button>{at !== 3 && <Button disabled={holds} onClick={next}>Continue<ArrowRight /></Button>}</div>}</section>
    {reading && <Explained manual={manual} id={reading} close={() => read(undefined)} />}
    {removing && <Confirm title={`Delete the saved settings ${removing.name}?`} text="Only these settings are deleted. Models that were made with them stay." action="Delete" onClose={() => remove(undefined)} onDone={() => send<Saved[]>("DELETE", `experiments/${key}/configs/${id}/${removing.name}`).then(setSaved).catch(e => setError(say(e)))} />}</div>
}
