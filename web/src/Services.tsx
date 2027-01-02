/* Turns the design and the selection into real jobs. Each step starts from what the step before it made. */
import { useEffect, useMemo, useState, type Dispatch, type ReactNode, type SetStateAction } from "react"
import { ArrowDown, FlaskConical, GraduationCap, Hammer, Minimize2, Play, Plus, Scissors, SlidersHorizontal, Target, X, type LucideIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Pick } from "./Pick"
import { useLab, usePoll } from "./session"
import { CopyButton, Label, Problem, Tip } from "./parts"
import { JobRow } from "./Tests"
import { named, type Item, terminal } from "./design"
import { get, live, million, percent, size, plural, say, send, type Cut, type Estimate, type Job, type Model, type Scan, type View } from "./types"

export type Work = { pipeline: string; values: Record<string, unknown> }
export type Choice = {
  build: boolean; prune: boolean; fraction: number; mask: boolean; calibration: string; pruneOnly: boolean
  train: boolean; method: string; data: string; epochs: number; trainOnly: boolean
  shrink: boolean; format: string; protect: number; test: boolean; set: string; reason: string
}
export const start: Choice = { build: true, prune: false, fraction: .05, mask: true, calibration: "", pruneOnly: false, train: false, method: "qlora", data: "", epochs: 1, trainOnly: false, shrink: false, format: "Q4_K_M", protect: 0, test: false, set: "", reason: "" }

/* The list of jobs for these choices. Kept apart from the page, so it can be tested. */
export function plan(model: Model, c: Choice, design: string, off: string[], structural: boolean, selected: number[], scan: Scan, items: Item[], models: Model[]): Work[] {
  const jobs: Work[] = [], used: string[] = [], movable = model.can.includes("remove_layers"), name = (end: string) => { const n = named(model.id, end, models, used); used.push(n); return n }
  let now = model.id, precision = model.fixed ?? "bf16"
  const why = c.reason.trim()
  if (c.build && structural) {
    const out = name(movable ? "design" : "off")
    jobs.push(movable ? { pipeline: "arrange", values: { model: now, design, ...(off.length ? { off: off.join() } : {}), out, reason: why } } : { pipeline: "silence", values: { model: now, off: off.join(), out, reason: why } }); now = out
  }
  const only = selected.length ? [...selected].sort((a, b) => a - b).join() : ""
  if (c.prune) {
    const out = name(c.mask ? "rehearsal" : "pruned")
    jobs.push({ pipeline: "prune", values: { model: now, fraction: c.fraction, importance: c.calibration ? "activation" : "weight", ...(c.calibration ? { data: c.calibration } : {}), mask: c.mask, ...(c.pruneOnly && only ? { only } : {}), out, reason: why } }); now = out
  }
  let adapter = ""
  if (c.train) {
    adapter = name(c.method)
    jobs.push({ pipeline: c.method, values: { model: now, data: c.data, epochs: c.epochs, ...(c.trainOnly && only ? { only } : {}), out: adapter, reason: why } })
    if (c.shrink) { const out = name("merged"); jobs.push({ pipeline: "merge", values: { model: now, adapter, out, reason: why } }); now = out; adapter = "" }
  }
  if (c.shrink) {
    /* Scans use the numbers of the original. The protected layers are named by their place in the new model. */
    const rows = items.filter(i => !i.gone), worst = rows.map((i, at) => ({ at, r: i.from ? undefined : scan["layer:" + i.index] })).filter(x => x.r).sort((a, b) => a.r!.agreement - b.r!.agreement).slice(0, c.protect).map(x => x.at).sort((a, b) => a - b)
    const torch = ["nf4", "int8"].includes(c.format), out = name(c.format.toLowerCase().replaceAll("_", "-"))
    jobs.push({ pipeline: torch ? "quantize" : "gguf", values: { model: now, ...(torch ? { precision: c.format } : { quant: c.format, ...(c.calibration ? { data: c.calibration } : {}) }), ...(worst.length ? { keep: worst.join() } : {}), out, reason: why } }); now = out; precision = torch ? c.format : "gguf"
  }
  if (c.test) jobs.push({ pipeline: "benchmark", values: { model: now, precision, ...(adapter ? { adapter } : {}), set: c.set, "allow-draft": true, label: now } })
  return jobs
}

/* One possible step. It is either not in the plan yet, or in the plan with its settings, or impossible with the reason. */
const Card = ({ icon: Icon, title, text, on, set, off: why, children }: { icon: LucideIcon; title: string; text: string; on: boolean; set: (v: boolean) => void; off?: string | null; children?: ReactNode }) => <section className={"service step" + (on && !why ? " on" : why ? " shut" : "")} aria-label={title}><div className="row"><span className="serviceIcon"><Icon /></span><span className="grow"><strong>{title}</strong><small>{text}</small>{why && <small className="whyNot">Not possible now: {why}</small>}</span>{!why && <Button size="sm" variant={on ? "ghost" : "secondary"} aria-label={(on ? "Take out: " : "Add: ") + title} onClick={() => set(!on)}>{on ? <><X />Take out</> : <><Plus />Add</>}</Button>}</div>{on && !why && children && <div className="serviceBody">{children}</div>}</section>

export function Services({ choice: c, choose: set, model, design, off, structural, estimate, selected, scan, items }: { choice: Choice; choose: Dispatch<SetStateAction<Choice>>; model: Model; design: string; off: string[]; structural: boolean; estimate?: Estimate; selected: number[]; scan: Scan; items: Item[] }) {
  const { view, setView, models, catalog, experiments, load, create, refresh, openPipeline, busy } = useLab()
  const [cut, setCut] = useState<Cut | string>(), [error, setError] = useState(""), [note, setNote] = useState(""), [commands, setCommands] = useState<string[]>([]), [jobs, setJobs] = useState<Job[]>([]), [working, setWorking] = useState(false)
  const key = view?.experiment.id, put = (part: Partial<Choice>) => { set(old => ({ ...old, ...part })); setCommands([]); setNote("") }
  const read = () => { if (key) get<Job[]>("jobs?experiment=" + key).then(setJobs).catch(() => undefined) }
  usePoll(read, 3000, [key], ["jobs"])
  const active = jobs.filter(j => live(j.status)).length
  useEffect(refresh, [active])
  /* What the cut would remove, worked out by the same rule that makes it. */
  useEffect(() => { if (!c.prune) return; let old = false; setCut(undefined); const t = setTimeout(() => get<Cut>(`models/${model.id}/cut?fraction=${c.fraction}`).then(x => { if (!old) setCut(x) }).catch(e => { if (!old) setCut(say(e)) }), 200); return () => { old = true; clearTimeout(t) } }, [c.prune, c.fraction, model.id])
  const work = useMemo(() => plan(model, c, design, off, structural, selected, scan, items, models), [model, c, design, off.join(), structural, selected.join(), scan, items, models])
  if (!view) return <div className="stack"><p>Jobs save their results inside an experiment, so you always know why a model exists. The original stays as it is.</p><div className="options">{experiments.map(e => <button key={e.id} disabled={busy} onClick={() => load(e.id)}><strong>{e.name}</strong><span>{e.id}</span></button>)}</div><Button onClick={create}>New experiment</Button><p className="small">Your design stays as it is when you open one.</p></div>
  const can = (x: string) => model.can.includes(x) ? null : (model.cannot?.[x] ?? "This file is already compressed. Start from the original") + "."
  const files = (kinds: string[]) => view.experiment.resources.filter(r => kinds.includes(r.kind)), calibration = files(["calibration", "training"]), training = files(["training"])
  const quants = catalog?.pipelines.find(p => p.id === "gguf")?.fields.find(f => f.name === "quant"), picked = selected.length ? plural(selected.length, "selected layer") : "", known = Object.keys(scan).filter(k => k.startsWith("layer:")).length
  const missing = !work.length ? "Add a step, or change something in the drawing first" : c.prune && typeof cut === "string" ? cut : estimate?.blocked && c.build && structural ? estimate.blocked : work.some(w => ["arrange", "silence", "prune"].includes(w.pipeline)) && !c.reason.trim() ? "Write down why you are making this" : c.train && !c.data ? "Choose training examples" : c.test && !c.set ? "Choose a question set" : ""
  const last = work.at(-1)
  async function go(real: boolean) {
    setError(""); setNote(""); setWorking(true)
    try {
      const body = { experiment: key, jobs: work }
      const lines = await send<string[][]>("POST", "jobs/check", body); setCommands(lines.map(terminal))
      if (!real) return setNote("Every step is valid.")
      if (model.original && !view!.experiment.models.includes(model.id)) setView(await send<View>("PATCH", "experiments/" + key, { models: [...view!.experiment.models, model.id] }))
      await send("POST", "jobs", body); setNote(`${plural(work.length, "step")} started. ${last && last.pipeline !== "benchmark" ? last.values.out + " appears" : "The new model appears"} in ${view!.experiment.name} when it is ready.`); read()
    } catch (e) { setError(say(e)) } finally { setWorking(false) }
  }
  return <div className="stack"><p>These are the steps that make a new model. Add the ones you want. They run from top to bottom, and each one starts from the result of the one before. {model.name} itself is never changed.</p>
    <Card icon={Hammer} title="Apply the changes of the drawing" text={model.can.includes("remove_layers") ? `${items.filter(i => !i.gone).length} layers${off.length ? `, ${plural(off.length, "part")} off` : ""}` : `Save ${plural(off.length, "part")} as switched off`} on={c.build} set={build => put({ build })} off={!structural ? "you have not changed the drawing yet. Select a layer, then remove it, move it or switch it off." : estimate?.blocked} />
    <Card icon={Scissors} title="Prune: remove weak channels" text="Makes every layer narrower. Smaller and faster, and it can lose knowledge" on={c.prune} set={prune => put({ prune })} off={can("prune")}>
      <div className="fields"><Label text="Share to remove, in percent"><Input type="number" min={1} max={90} value={Math.round(c.fraction * 100)} onChange={e => put({ fraction: Math.max(1, Math.min(90, +e.target.value || 1)) / 100 })} /></Label>
        <Label text="Prompts to watch" tip="The lab watches which channels these prompts use and protects them. Without prompts it goes by the size of the numbers, which broke a 12B model at 5% in an earlier check here."><Pick value={c.calibration} onChange={e => put({ calibration: e.target.value })}><option value="">None, by size only</option>{calibration.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}</Pick></Label></div>
      {cut && (typeof cut === "string" ? <p className="failed" role="alert">{cut}</p> : <p className="effect">Every layer goes from {cut.before.toLocaleString()} to <b>{cut.after.toLocaleString()} channels</b>, so {(cut.before - cut.after).toLocaleString()} leave each of the {cut.layers} layers. {c.mask || c.pruneOnly ? "Rehearsed only: the file keeps its size. A real cut would save" : "The model gets smaller by"} {size(cut.bytes)}, or {percent(cut.share)} of its {million(cut.parameters / cut.share)} numbers.</p>)}
      {!c.calibration && <p className="notice">{calibration.length ? "Choose prompts above. Without them the lab does not know which channels your questions use." : "This experiment has no calibration prompts. Without them the lab goes by the size of the numbers alone and can cut what your questions need. Add typical prompts on the Data tab first."}</p>}
      <label className="row toggle"><Switch checked={c.mask || c.pruneOnly} disabled={c.pruneOnly} onCheckedChange={v => put({ mask: v })} /><span>Rehearse first<small>Silences the channels and keeps the size, to see what the cut would do.</small></span></label>
      <label className="row toggle"><Switch checked={c.pruneOnly && !!picked} disabled={!picked} onCheckedChange={v => put({ pruneOnly: v, ...(v ? { mask: true } : {}) })} /><span>Only in the {picked || "selected layers"}<small>{picked ? "As a rehearsal, because a saved model has one width for all layers." : "Select layers in the drawing to use this."}</small></span></label></Card>
    <Card icon={GraduationCap} title="Fine-tune: teach it with examples" text="Learns your task, or repairs what a cut damaged" on={c.train} set={train => put({ train })} off={can("train")}>
      <div className="fields"><Label text="Method" tip="QLoRA needs the least memory. LoRA is a little more exact. DoRA also learns the strength of each group and is slower."><Pick value={c.method} onChange={e => put({ method: e.target.value })}><option value="qlora">QLoRA</option><option value="lora">LoRA</option><option value="dora">DoRA</option></Pick></Label>
        <Label text="Training examples"><Pick value={c.data} onChange={e => put({ data: e.target.value })}><option value="">{training.length ? "Choose…" : "None in this experiment"}</option>{training.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}</Pick></Label><Label text="Passes over the data"><Input type="number" min={1} max={100} value={c.epochs} onChange={e => put({ epochs: Math.max(1, +e.target.value || 1) })} /></Label></div>
      <label className="row toggle"><Switch checked={c.trainOnly && !!picked} disabled={!picked} onCheckedChange={v => put({ trainOnly: v })} /><span>Only the {picked || "selected layers"}<small>{picked ? "The other layers stay exactly as they are." : "Select layers in the drawing to use this."}</small></span></label></Card>
    <Card icon={Minimize2} title="Quantize: store numbers with fewer bits" text="The same structure in a much smaller file. Small rounding errors" on={c.shrink} set={shrink => put({ shrink })} off={can("convert")}>
      <div className="fields"><Label text="Format" tip={quants?.notes?.[c.format] ?? "Runs in PyTorch"}><Pick value={c.format} onChange={e => put({ format: e.target.value })}><optgroup label="GGUF, for llama.cpp">{quants?.options?.map(o => <option key={o} value={o}>{o}</option>)}</optgroup><optgroup label="PyTorch"><option value="nf4">4-bit NF4</option><option value="int8">8-bit</option></optgroup></Pick></Label>
        <Label text="Most important layers to protect" tip="These layers keep 8 bits in a GGUF, or 16 bits for PyTorch. Your scan decides which ones matter most."><Input type="number" min={0} max={known} disabled={!known} value={known ? c.protect : 0} onChange={e => put({ protect: Math.max(0, Math.min(known, +e.target.value || 0)) })} /></Label></div>{!known && <p className="small">Try every layer on the Measure tab first, then the lab can protect the important ones.</p>}{c.train && <p className="small">The adapter is merged into the model before it is compressed.</p>}</Card>
    <Card icon={Target} title="Test the new model" text="Asks it your questions and scores the answers" on={c.test} set={test => put({ test })} off={view.sets.length ? null : "This experiment has no question set yet."}>
      <Label text="Question set"><Pick value={c.set} onChange={e => put({ set: e.target.value })}><option value="">Choose…</option>{view.sets.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</Pick></Label><p className="small">Test the original with the same set too. A score means little without that comparison.</p></Card>
    <Label text="Why are you making this?" tip="Saved with every result."><Input aria-label="Reason" value={c.reason} onChange={e => put({ reason: e.target.value })} placeholder="For example: remove the 3 layers that change the least" /></Label>
    {work.length > 0 && <div className="planSteps">{work.map((w, i) => <div key={i}>{i > 0 && <ArrowDown />}<span><b>{catalog?.pipelines.find(p => p.id === w.pipeline)?.name ?? w.pipeline}</b><code>{String(w.values.out ?? w.values.model)}</code></span></div>)}</div>}
    <Problem text={error} />{note && <p className="complete">{note}</p>}
    <div className="row wrap"><Button disabled={!!missing || working} title={missing} onClick={() => go(true)}><Play />Start {work.length > 1 ? plural(work.length, "step") : ""}</Button><Button variant="secondary" disabled={!!missing || working} onClick={() => go(false)}>Check only</Button>{last && work.length === 1 && last.pipeline !== "benchmark" && <Button variant="ghost" onClick={() => openPipeline(last.pipeline, last.values)}><SlidersHorizontal />Every setting</Button>}</div>{missing && <p className="small">{missing}.</p>}
    {commands.length > 0 && <div className="codeBlock"><div className="row spread"><small>The same in a terminal</small><CopyButton size="xs" text={commands.join("\n")} /></div><pre>{commands.join("\n")}</pre></div>}
    <h4><FlaskConical />Running and finished work<Tip title="Running work">Steps run one at a time, because each needs the graphics card. If a step fails, the steps that need its result are skipped.</Tip></h4>{jobs.slice(0, 8).map(j => <JobRow key={j.id} job={j} refresh={read} />)}{!jobs.length && <p className="small">Nothing has run yet.</p>}</div>
}
