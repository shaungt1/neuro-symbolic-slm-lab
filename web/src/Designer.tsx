/* The form of a method that an experiment made itself: its words, its properties and the files it reads.
   Nothing here is a list written down. Shapes, groups and places come from the lab. */
import { useEffect, useState } from "react"
import { ArrowLeft, ArrowRight, Check, Pencil, Plus, X } from "lucide-react"
import { Input } from "@/components/ui/input"
import { Checkbox } from "@/components/ui/checkbox"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Textarea } from "@/components/ui/textarea"
import { Label, Problem } from "./parts"
import { get, say, send, type Design, type Property, type Shapes, type Slot, type View } from "./types"
import { Pick } from "./Pick"

const STEPS = ["Start", "What it is", "Properties", "Files it reads", "Ready"] as const

/* --- The form itself: documentation, your own properties, your own files */

export function Editor({ view, design, close, done }: { view: View; design: Design; close: () => void; done: (v: View) => void }) {
  const [shapes, setShapes] = useState<Shapes>(), [step, setStep] = useState(1), [error, setError] = useState("")
  const [busy, setBusy] = useState(false), [d, set] = useState<Design>(design)
  const key = view.experiment.id, put = (part: Partial<Design>) => set(x => ({ ...x, ...part }))
  useEffect(() => { get<Shapes>("shapes").then(setShapes).catch(e => setError(say(e))) }, [])
  const runs = shapes?.shapes.find(s => s.id === d.shape)?.runs
  async function save() {
    setError(""); setBusy(true)
    const { id, source, shared, ...rest } = d
    try { done(await send<View>("PATCH", `experiments/${key}/designs/${id}`, rest)) } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
  const property = (i: number, part: Partial<Property>) => put({ properties: d.properties.map((p, n) => n === i ? { ...p, ...part } : p) })
  const slot = (i: number, part: Partial<Slot>) => put({ slots: d.slots.map((s, n) => n === i ? { ...s, ...part } : s) })
  const addProperty = () => put({ properties: [...d.properties, { name: "option_" + (d.properties.length + 1), label: "", kind: "text", value: "", options: [], low: null, high: null, help: "" }] })
  const addSlot = () => put({ slots: [...d.slots, { role: "data_" + (d.slots.length + 1), label: "", kind: "other", many: false, required: true, why: "" }] })
  return <Dialog open onOpenChange={v => !v && !busy && close()}><DialogContent className="wizard sm:max-w-5xl">
    <DialogTitle>{d.name || d.id}</DialogTitle>
    <DialogDescription>A capability of {key} alone. {runs ? "The lab runs this shape from the definition itself." : "This shape needs code; the lab writes the starter for it."}</DialogDescription>
    <div className="wizardBody"><div className="wizardSteps">{STEPS.map((s, i) => i === 0 ? null :
      <button key={s} aria-current={i === step} className={(i === step ? "on" : "") + (i < step ? " past" : "")} onClick={() => setStep(i)}>
        <span>{i < step ? <Check /> : <Pencil />}</span>{s}</button>)}</div>
      <div className="stack wizardPage">
        {step === 1 && <>
          <div className="fields"><Label text="Name"><Input aria-label="Name" value={d.name} onChange={e => put({ name: e.target.value })} /></Label>
            <Label text="Shape" tip={shapes?.shapes.find(s => s.id === d.shape)?.text}><Pick aria-label="Shape" value={d.shape} onChange={e => put({ shape: e.target.value })}>{shapes?.shapes.map(s => <option key={s.id} value={s.id}>{s.id}{s.runs ? " — no code needed" : ""}</option>)}</Pick></Label>
            <Label text="Kind of method" tip="Which camp of neuro-symbolic work it belongs to. It only groups the method; it changes nothing about how it runs."><Pick aria-label="Family" value={d.family} onChange={e => put({ family: e.target.value })}>{shapes?.families.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}</Pick></Label>
            <Label text="Where it acts on the model" tip="What it actually touches. Weights, Layers and Hidden states change the model itself; Context, Loop and Output work around it."><Pick aria-label="Place" value={d.place} onChange={e => put({ place: e.target.value })}>{shapes?.places.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</Pick></Label>
            <Label text="When it runs" tip="Which part of a run it takes part in."><Pick aria-label="Stage" value={d.stage} onChange={e => put({ stage: e.target.value })}>{shapes?.stages.map(s => <option key={s}>{s}</option>)}</Pick></Label></div>
          <Label text="In one sentence, for anyone" tip="What the information icon shows first. Write it so a person who is not an engineer understands it."><Textarea aria-label="Simple" value={d.simple} onChange={e => put({ simple: e.target.value })} /></Label>
          <Label text="What it is, technically"><Textarea aria-label="What" value={d.what} onChange={e => put({ what: e.target.value })} /></Label>
          <Label text="How it works"><Textarea aria-label="How" value={d.how} onChange={e => put({ how: e.target.value })} /></Label>
          <div className="fields"><Label text="Why it helps"><Textarea aria-label="Why" value={d.why} onChange={e => put({ why: e.target.value })} /></Label>
            <Label text="Where it fails" tip="Be specific. An engineer reading this later needs to know when not to use it."><Textarea aria-label="Limits" value={d.limits} onChange={e => put({ limits: e.target.value })} /></Label>
            <Label text="What it costs" tip="Its time, memory and model calls. Every method in this lab has to have these written down and measured against a budget."><Textarea aria-label="Cost" value={d.cost} onChange={e => put({ cost: e.target.value })} /></Label>
            <Label text="What would prove it worked" tip="Decide this before you run anything, so a result cannot be read whichever way suits."><Textarea aria-label="Proof" value={d.proof} onChange={e => put({ proof: e.target.value })} /></Label></div>
          <Label text="A worked example"><Textarea aria-label="Example" value={d.example} onChange={e => put({ example: e.target.value })} /></Label></>}
        {step === 2 && <><p>The choices you want to be able to make about this capability. Every one becomes a field on the capability itself, so the same method can be used differently in two places.</p>
          {d.properties.map((p, i) => <div className="need" key={i}><div className="stack">
            <div className="fields"><Label text="Name in code"><Input aria-label={"Property name " + (i + 1)} value={p.name} onChange={e => property(i, { name: e.target.value })} /></Label>
              <Label text="Label on screen"><Input aria-label={"Property label " + (i + 1)} value={p.label} onChange={e => property(i, { label: e.target.value })} /></Label>
              <Label text="Kind"><Pick aria-label={"Property kind " + (i + 1)} value={p.kind} onChange={e => property(i, { kind: e.target.value as Property["kind"] })}>{shapes?.properties.map(k => <option key={k}>{k}</option>)}</Pick></Label>
              {p.kind === "choice"
                ? <Label text="Options, separated by commas"><Input aria-label={"Property options " + (i + 1)} value={p.options.join(", ")} onChange={e => property(i, { options: e.target.value.split(",").map(x => x.trim()).filter(Boolean) })} /></Label>
                : <Label text="Value it starts with"><Input aria-label={"Property value " + (i + 1)} value={String(p.value ?? "")} onChange={e => property(i, { value: p.kind === "number" ? (e.target.value === "" ? null : +e.target.value) : p.kind === "flag" ? e.target.value === "true" : e.target.value })} /></Label>}</div>
            <Label text="What it means"><Input aria-label={"Property help " + (i + 1)} value={p.help} onChange={e => property(i, { help: e.target.value })} /></Label></div>
            <Button size="icon-xs" variant="ghost" title="Remove this property" aria-label={"Remove property " + (i + 1)} onClick={() => put({ properties: d.properties.filter((_, n) => n !== i) })}><X /></Button></div>)}
          <Button size="sm" variant="secondary" onClick={addProperty}><Plus />Add a property</Button>
          {!d.properties.length && <p className="quiet">None yet. A capability with no properties works; it just cannot be adjusted.</p>}</>}
        {step === 3 && <><p>The files this capability reads, from this experiment's own data. Each one becomes a slot you point at a file. Tick <b>several</b> when it should accept any number of sources.</p>
          {d.slots.map((s, i) => <div className="need" key={i}><div className="stack">
            <div className="fields"><Label text="Name in code"><Input aria-label={"File role " + (i + 1)} value={s.role} onChange={e => slot(i, { role: e.target.value })} /></Label>
              <Label text="Label on screen"><Input aria-label={"File label " + (i + 1)} value={s.label} onChange={e => slot(i, { label: e.target.value })} /></Label>
              <Label text="Shape of the file" tip="What the lab checks it against. Choose Other data for a shape of your own; your code reads it."><Pick aria-label={"File kind " + (i + 1)} value={s.kind} onChange={e => slot(i, { kind: e.target.value })}>{shapes?.files.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}</Pick></Label></div>
            <Label text="Why it needs it"><Input aria-label={"File why " + (i + 1)} value={s.why} onChange={e => slot(i, { why: e.target.value })} /></Label>
            <div className="row"><label className="row toggle"><Checkbox checked={s.many} onCheckedChange={on => slot(i, { many: on === true })} />Several sources</label>
              <label className="row toggle"><Checkbox checked={s.required} onCheckedChange={on => slot(i, { required: on === true })} />Required</label></div></div>
            <Button size="icon-xs" variant="ghost" title="Remove this file" aria-label={"Remove file " + (i + 1)} onClick={() => put({ slots: d.slots.filter((_, n) => n !== i) })}><X /></Button></div>)}
          <Button size="sm" variant="secondary" onClick={addSlot}><Plus />Add a file it reads</Button>
          <Label text="What it measures" tip="The numbers you want out of it, separated by commas. They go into the report."><Input aria-label="Measures" value={d.measures.join(", ")} onChange={e => put({ measures: e.target.value.split(",").map(x => x.trim()).filter(Boolean) })} /></Label></>}
        {step === 4 && <div className="summary">
          {([["Name", d.name], ["Shape", d.shape + (runs ? " — the lab runs it from this definition" : " — needs code, starter written for you")],
             ["Where it acts", shapes?.places.find(p => p.id === d.place)?.name ?? d.place], ["Properties", d.properties.map(p => p.label || p.name).join(", ")],
             ["Files it reads", d.slots.map(s => `${s.label || s.role}${s.many ? " (several)" : ""}`).join(", ")],
             ["Measures", d.measures.join(", ")], ["Explained", [d.simple && "in one sentence", d.how && "how it works", d.limits && "where it fails", d.example && "an example"].filter(Boolean).join(", ")],
             ["Started from", d.source || "nothing — you defined it"]] as const).map(([k, v]) =>
            <div key={k} className={v ? "has" : ""}>{v ? <Check /> : <X />}<strong>{k}</strong><span>{v || "nothing yet"}</span></div>)}</div>}
      </div></div>
    <Problem text={error} />
    <div className="row spread"><Button variant="secondary" disabled={step <= 1 || busy} onClick={() => setStep(step - 1)}><ArrowLeft />Back</Button>
      <div className="row"><Button variant={step < 4 ? "secondary" : "default"} disabled={busy} onClick={save}>Save</Button>
        {step < 4 && <Button disabled={busy} onClick={() => setStep(step + 1)}>Next<ArrowRight /></Button>}</div></div>
  </DialogContent></Dialog>
}
