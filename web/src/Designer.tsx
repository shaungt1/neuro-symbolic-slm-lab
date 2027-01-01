/* Defining a capability. The lab ships a handful as code, which can never cover neuro-symbolic work:
   a method is a shape with choices, not a fixed thing. Here an engineer starts from one of the
   described methods, which fills in its properties and its documentation, or from nothing at all by
   choosing a shape. Either way the result belongs to this experiment and to no other.

   Nothing on this page is a list written here. The shapes, families, places and file kinds all come
   from the lab, so a method added to the catalogue appears without a change to this file. */
import { useEffect, useState } from "react"
import { ArrowLeft, ArrowRight, BookOpen, Check, FileCode2, Pencil, Plus, Share2, Trash2, Wand2, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Textarea } from "@/components/ui/textarea"
import { Confirm, Label, Problem, Tip } from "./parts"
import { Lookup, MethodBrowser } from "./Explain"
import { get, say, send, type Design, type Property, type Shapes, type Slot, type View } from "./types"

const STEPS = ["Start", "What it is", "Properties", "Files it reads", "Ready"] as const

/* Every capability this experiment defined, and the way in to define another. */
/* Everything a defined capability says about itself, on one "i". A described method opens its
   catalogue entry; a capability defined here has no catalogue entry, and these nine fields were
   written when it was defined. Until now they were collected, stored, and shown nowhere. */
const SAYS: [keyof Design, string][] = [
  ["simple", "In one sentence"],
  ["what", "What it is"],
  ["how", "How it works"],
  ["why", "Why it helps"],
  ["example", "An example"],
  ["limits", "When not to use it"],
  ["cost", "What it costs"],
  ["proof", "How to prove it helped"],
]

function Explains({ design }: { design: Design }) {
  const said = SAYS.filter(([k]) => String(design[k] ?? "").trim())
  return <Tip title={design.name}>
    <p className="quiet">{design.shape}{design.family && ` · ${design.family}`}{design.place && ` · ${design.place}`}
      {design.source && ` · from the described method ${design.source}`}</p>
    {said.map(([k, name]) => <p key={k}><b>{name}.</b> {String(design[k])}</p>)}
    {design.properties.length > 0 && <p><b>What you can set.</b> {design.properties.map(x => x.label).join(", ")}</p>}
    {design.slots.length > 0 && <p><b>Files it reads.</b> {design.slots.map(x => `${x.label}${x.required ? "" : " (optional)"}`).join(", ")}</p>}
    {design.measures.length > 0 && <p><b>Measured by.</b> {design.measures.join(", ")}</p>}
    {!said.length && <p>Nothing was written about this one yet. Open it and fill in what it is for, so that the next person does not have to read the code.</p>}
  </Tip>
}

/* What this lab has been handed, by anybody, to give to every experiment.

   Sharing was a one-way door: the button that hands a capability over has been there for a
   while, and nothing showed what had been handed over or took one back. R7 asks for a switch,
   and a switch that only goes one way is a button. */
export function Shared({ reload }: { reload: () => void }) {
  const [held, setHeld] = useState<{ designs: Design[]; problems: string[] }>()
  const [error, setError] = useState(""), [asking, ask] = useState<Design | null>(null)
  const look = () => get<{ designs: Design[]; problems: string[] }>("shared").then(setHeld).catch(e => setError(say(e)))
  useEffect(() => { look() }, [])
  async function takeBack(d: Design) {
    setError("")
    try {
      await send("DELETE", `shared/${encodeURIComponent(d.id)}`)
      await look()
      reload()   // what the lab offers has changed, so the page's own lists are out of date
    } catch (e) { setError(say(e)) }
  }
  const mine = held?.designs ?? []
  return <section><h3>Handed to every experiment<Tip title="Handed to every experiment">
    <p>Capabilities that somebody made in one experiment and then handed to the whole lab. From then on any experiment may be given one, though none is given it until somebody asks.</p>
    <p>Taking one back removes it from what the lab offers. An experiment already holding it keeps working, because what it holds is its own.</p></Tip></h3>
    <Problem text={error} />
    {held && !mine.length && <p className="quiet">Nothing has been handed to the whole lab. A capability made in an experiment stays in that experiment until somebody shares it.</p>}
    {mine.map(d => <div className="fileRow" key={d.id}>
      <div><strong>{d.name}<Explains design={d} /></strong><small>{d.simple || d.what || d.shape} · {d.shape}</small></div>
      <span className="tag">every experiment</span>
      <Button size="xs" variant="secondary" onClick={() => ask(d)}>Take it back</Button>
    </div>)}
    {held?.problems.map(p => <p className="failed" key={p}>A shared capability would not load: {p}</p>)}
    {asking && <Confirm title={`Take ${asking.name} back?`}
      text="The lab stops offering it to experiments. Any experiment already holding it keeps working, and nothing it made is touched."
      action="Take it back" onClose={() => ask(null)} onDone={() => takeBack(asking)} />}
  </section>
}

export function Designed({ view, done }: { view: View; done: (v: View) => void }) {
  const [making, make] = useState(false), [editing, edit] = useState<Design | null>(null)
  const [error, setError] = useState(""), [wrote, setWrote] = useState("")
  /* The lab asks its own questions, so a confirmation looks and reads like the rest of the app. */
  const [asking, ask] = useState<{ title: string; text: string; action: string; go: () => void } | null>(null)
  const key = view.experiment.id, designs = view.experiment.designs ?? [], offers = view.offers ?? []
  const act = async (work: () => Promise<View>) => { setError(""); try { done(await work()) } catch (e) { setError(say(e)) } }
  async function starter(d: Design) {
    setError(""); setWrote("")
    try {
      const r = await send<{ wrote: string; view: View }>("POST", `experiments/${key}/designs/${d.id}/starter`)
      setWrote(r.wrote); done(r.view)
    } catch (e) { setError(say(e)) }
  }
  async function share(d: Design) {
    setError(""); setWrote("")
    try {
      const r = await send<{ wrote: string; view: View }>("POST", `experiments/${key}/designs/${d.id}/share`)
      setWrote(r.wrote); done(r.view)
    } catch (e) { setError(say(e)) }
  }
  return <section className="private">
    <div className="row spread wrap"><h3>Capabilities this experiment defined<Tip title="Capabilities this experiment defined">
      <p>A method you built here, from one of the described methods or from nothing. It belongs to this experiment alone: no other experiment is offered it, names it or copies it.</p>
      <p>Some shapes the lab runs from the definition itself, with no code. For the rest it writes a starter file into this experiment's <code>extensions/</code> folder, with your properties and files already wired, for the logic to be written in.</p></Tip></h3>
      <Button size="sm" onClick={() => make(true)}><Wand2 />Define a capability</Button></div>
    <Problem text={error} />
    {wrote && <p className="mint">Written: <code>{wrote}</code>. Open it and fill in the method.</p>}
    {designs.map(d => { const spec = offers.find(o => o.id === d.id); return <div className="fileRow" key={d.id}>
      <div><strong>{d.name}<Explains design={d} /></strong><small>{d.simple || d.what || d.shape} · {d.shape}{d.source && " · from " + d.source}</small></div>
      <span className={"tag" + (spec?.status === "ready" ? "" : " s-planned")}>{spec?.status === "ready" ? "runs from its definition" : "needs code"}</span>
      {spec?.status !== "ready" && !(view.own ?? []).includes(d.id) &&
        <Button size="xs" variant="secondary" onClick={() => starter(d)}><FileCode2 />Write the starter</Button>}
      <Button size="xs" variant="secondary" title={"Hand " + d.name + " to every experiment"}
        onClick={() => ask({
          title: "Hand " + d.name + " to every experiment?",
          text: "It stops being this experiment's alone. Any experiment may then be handed it, though "
            + "none is given it without a record in its own file. You can take it back later.",
          action: "Share it", go: () => share(d),
        })}><Share2 />Share with every experiment</Button>
      <Button size="icon-xs" variant="ghost" title={"Edit " + d.name} aria-label={"Edit " + d.name} onClick={() => edit(d)}><Pencil /></Button>
      <Button size="icon-xs" variant="ghost" title={"Remove " + d.name} aria-label={"Remove " + d.name}
        onClick={() => ask({
          title: "Remove " + d.name + "?",
          text: "The definition goes. Any file already written for it in this experiment's extensions "
            + "folder stays, and so does every file it reads.",
          action: "Remove it",
          go: () => act(() => send<View>("DELETE", `experiments/${key}/designs/${d.id}`)),
        })}><Trash2 /></Button>
    </div> })}
    {asking && <Confirm title={asking.title} text={asking.text} action={asking.action}
      onDone={asking.go} onClose={() => ask(null)} />}
    {!designs.length && <p>None yet. <b>Define a capability</b> starts from one of the described methods, or from a bare shape when none of them is what you want.</p>}
    {making && <Designer view={view} close={() => make(false)} done={v => { done(v); make(false) }} />}
    {editing && <Editor view={view} design={editing} close={() => edit(null)} done={v => { done(v); edit(null) }} />}
  </section>
}

/* --- Step one: where the capability comes from */

function Designer({ view, close, done }: { view: View; close: () => void; done: (v: View) => void }) {
  const [shapes, setShapes] = useState<Shapes>(), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  const [browsing, browse] = useState(false), [chosen, choose] = useState(""), [name, setName] = useState("")
  const key = view.experiment.id
  useEffect(() => { get<Shapes>("shapes").then(setShapes).catch(e => setError(say(e))) }, [])
  async function start(body: { source?: string; shape?: string; name?: string }) {
    setError(""); setBusy(true)
    try { done(await send<View>("POST", `experiments/${key}/designs`, body)) } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
  return <Dialog open onOpenChange={v => !v && !busy && close()}><DialogContent className="sm:max-w-4xl">
    <DialogTitle>Define a capability</DialogTitle>
    <DialogDescription>It belongs to {key} alone. Start from a method that has been described, or define your own.</DialogDescription>
    <Problem text={error} />
    <section><h3>From a described method<Tip title="From a described method">Its properties, what it needs, and every word of its documentation are filled in from the catalogue. You then change what you like. Nothing is invented.</Tip></h3>
      <p>The catalogue describes methods from published work. Picking one here turns it into a real capability of this experiment, with its properties ready to adjust.</p>
      <div className="row wrap"><Button variant="secondary" onClick={() => browse(true)}><BookOpen />Browse every described method</Button>
        <input aria-label="Method id" placeholder="Or type its id, such as intent-slot-parsing" value={chosen} onChange={e => choose(e.target.value.trim())} />
        <Button disabled={!chosen || busy} onClick={() => start({ source: chosen })}><Plus />Use it</Button></div></section>
    <section><h3>Or define your own<Tip title="Or define your own">No catalogue covers every method. Choose the shape that fits what you have in mind; the shape decides what the lab can do with it on its own.</Tip></h3>
      <Label text="What will you call it?"><input aria-label="Name" value={name} onChange={e => setName(e.target.value)} placeholder="For example: Plant safety rules" /></Label>
      <div className="options">{shapes?.shapes.map(s => <button key={s.id} aria-pressed={false} disabled={busy}
        onClick={() => start({ shape: s.id, name: name || undefined })}>
        <strong>{s.id}{s.runs && <span className="tag">no code needed</span>}</strong><span>{s.text}</span></button>)}</div>
      {!shapes && !error && <p className="quiet">Loading the shapes…</p>}</section>
    {browsing && <MethodBrowser close={() => browse(false)} onPick={id => { browse(false); start({ source: id }) }} />}
    <div className="row spread"><Button variant="secondary" disabled={busy} onClick={close}>Cancel</Button>{busy && <small className="muted">Adding…</small>}</div>
  </DialogContent></Dialog>
}

/* --- The form itself: documentation, your own properties, your own files */

function Editor({ view, design, close, done }: { view: View; design: Design; close: () => void; done: (v: View) => void }) {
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
          <div className="fields"><Label text="Name"><input aria-label="Name" value={d.name} onChange={e => put({ name: e.target.value })} /></Label>
            <Label text="Shape" tip={shapes?.shapes.find(s => s.id === d.shape)?.text}><select aria-label="Shape" value={d.shape} onChange={e => put({ shape: e.target.value })}>{shapes?.shapes.map(s => <option key={s.id} value={s.id}>{s.id}{s.runs ? " — no code needed" : ""}</option>)}</select></Label>
            <Label text="Kind of method" tip="Which camp of neuro-symbolic work it belongs to. It only groups the method; it changes nothing about how it runs."><select aria-label="Family" value={d.family} onChange={e => put({ family: e.target.value })}>{shapes?.families.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}</select></Label>
            <Label text="Where it acts on the model" tip="What it actually touches. Weights, Layers and Hidden states change the model itself; Context, Loop and Output work around it."><select aria-label="Place" value={d.place} onChange={e => put({ place: e.target.value })}>{shapes?.places.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></Label>
            <Label text="When it runs" tip="Which part of a run it takes part in."><select aria-label="Stage" value={d.stage} onChange={e => put({ stage: e.target.value })}>{shapes?.stages.map(s => <option key={s}>{s}</option>)}</select></Label></div>
          <Label text="In one sentence, for anyone" tip="What the information icon shows first. Write it so a person who is not an engineer understands it."><Textarea aria-label="Simple" value={d.simple} onChange={e => put({ simple: e.target.value })} /></Label>
          <Label text="What it is, technically"><Textarea aria-label="What" value={d.what} onChange={e => put({ what: e.target.value })} /></Label>
          <Label text="How it works"><Textarea aria-label="How" value={d.how} onChange={e => put({ how: e.target.value })} /></Label>
          <div className="fields"><Label text="Why it helps"><Textarea aria-label="Why" value={d.why} onChange={e => put({ why: e.target.value })} /></Label>
            <Label text="Where it fails" tip="Be specific. An engineer reading this later needs to know when not to use it."><Textarea aria-label="Limits" value={d.limits} onChange={e => put({ limits: e.target.value })} /></Label>
            <Label text="What it costs" tip="Its time, memory and model calls. R17 asks for this to be written down and measured."><Textarea aria-label="Cost" value={d.cost} onChange={e => put({ cost: e.target.value })} /></Label>
            <Label text="What would prove it worked" tip="Decide this before you run anything, so a result cannot be read whichever way suits."><Textarea aria-label="Proof" value={d.proof} onChange={e => put({ proof: e.target.value })} /></Label></div>
          <Label text="A worked example"><Textarea aria-label="Example" value={d.example} onChange={e => put({ example: e.target.value })} /></Label></>}
        {step === 2 && <><p>The choices you want to be able to make about this capability. Every one becomes a field on the capability itself, so the same method can be used differently in two places.</p>
          {d.properties.map((p, i) => <div className="need" key={i}><div className="stack">
            <div className="fields"><Label text="Name in code"><input aria-label={"Property name " + (i + 1)} value={p.name} onChange={e => property(i, { name: e.target.value })} /></Label>
              <Label text="Label on screen"><input aria-label={"Property label " + (i + 1)} value={p.label} onChange={e => property(i, { label: e.target.value })} /></Label>
              <Label text="Kind"><select aria-label={"Property kind " + (i + 1)} value={p.kind} onChange={e => property(i, { kind: e.target.value as Property["kind"] })}>{shapes?.properties.map(k => <option key={k}>{k}</option>)}</select></Label>
              {p.kind === "choice"
                ? <Label text="Options, separated by commas"><input aria-label={"Property options " + (i + 1)} value={p.options.join(", ")} onChange={e => property(i, { options: e.target.value.split(",").map(x => x.trim()).filter(Boolean) })} /></Label>
                : <Label text="Value it starts with"><input aria-label={"Property value " + (i + 1)} value={String(p.value ?? "")} onChange={e => property(i, { value: p.kind === "number" ? (e.target.value === "" ? null : +e.target.value) : p.kind === "flag" ? e.target.value === "true" : e.target.value })} /></Label>}</div>
            <Label text="What it means"><input aria-label={"Property help " + (i + 1)} value={p.help} onChange={e => property(i, { help: e.target.value })} /></Label></div>
            <Button size="icon-xs" variant="ghost" title="Remove this property" aria-label={"Remove property " + (i + 1)} onClick={() => put({ properties: d.properties.filter((_, n) => n !== i) })}><X /></Button></div>)}
          <Button size="sm" variant="secondary" onClick={addProperty}><Plus />Add a property</Button>
          {!d.properties.length && <p className="quiet">None yet. A capability with no properties works; it just cannot be adjusted.</p>}</>}
        {step === 3 && <><p>The files this capability reads, from this experiment's own data. Each one becomes a slot you point at a file. Tick <b>several</b> when it should accept any number of sources.</p>
          {d.slots.map((s, i) => <div className="need" key={i}><div className="stack">
            <div className="fields"><Label text="Name in code"><input aria-label={"File role " + (i + 1)} value={s.role} onChange={e => slot(i, { role: e.target.value })} /></Label>
              <Label text="Label on screen"><input aria-label={"File label " + (i + 1)} value={s.label} onChange={e => slot(i, { label: e.target.value })} /></Label>
              <Label text="Shape of the file" tip="What the lab checks it against. Choose Other data for a shape of your own; your code reads it."><select aria-label={"File kind " + (i + 1)} value={s.kind} onChange={e => slot(i, { kind: e.target.value })}>{shapes?.files.map(f => <option key={f.id} value={f.id}>{f.name}</option>)}</select></Label></div>
            <Label text="Why it needs it"><input aria-label={"File why " + (i + 1)} value={s.why} onChange={e => slot(i, { why: e.target.value })} /></Label>
            <div className="row"><label className="row toggle"><input type="checkbox" checked={s.many} onChange={e => slot(i, { many: e.target.checked })} />Several sources</label>
              <label className="row toggle"><input type="checkbox" checked={s.required} onChange={e => slot(i, { required: e.target.checked })} />Required</label></div></div>
            <Button size="icon-xs" variant="ghost" title="Remove this file" aria-label={"Remove file " + (i + 1)} onClick={() => put({ slots: d.slots.filter((_, n) => n !== i) })}><X /></Button></div>)}
          <Button size="sm" variant="secondary" onClick={addSlot}><Plus />Add a file it reads</Button>
          <Label text="What it measures" tip="The numbers you want out of it, separated by commas. They go into the report."><input aria-label="Measures" value={d.measures.join(", ")} onChange={e => put({ measures: e.target.value.split(",").map(x => x.trim()).filter(Boolean) })} /></Label></>}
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

export { Lookup }
