/* The code an experiment keeps for itself: listed, read, written and run, with what it printed.

   This is the third kind of code an experiment can hold. A capability goes in extensions/ and the
   lab calls it; the way an experiment asks and grades goes in plugins/ and the lab calls that too.
   A script is the one you call yourself: it builds a file, converts something, or checks something
   only this experiment cares about. When it finishes, the lab reads the experiment's files again,
   so whatever it wrote is usable straight away and nobody has to remember to say so. */
import { useEffect, useState } from "react"
import { FileCode2, Play, Plus, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Confirm, Label, Problem, Tip } from "./parts"
import { enc, get, plural, say, send, when, type View } from "./types"

type Script = { name: string; says: string; bytes: number; changed: string; lines: number }
type Ran = {
  name: string; code: number | null; stopped: boolean; ok: boolean; seconds: number
  output: string; problem: string
  resealed: { id: string; name: string; state: string; was?: number; now?: number; why?: string }[]
  view?: View
}

const START = `"""Say in one line what this script is for. This list shows that sentence.

Anything it writes into this experiment's folder is read again by the lab as soon as it finishes.
"""

print("Hello from this experiment")
`

export function ScriptsTab({ view, done }: { view: View; done: (v: View) => void }) {
  const key = view.experiment.id
  const [list, setList] = useState<Script[]>(), [folder, setFolder] = useState("")
  const [open, setOpen] = useState<string>(), [text, setText] = useState(""), [saved, setSaved] = useState("")
  const [args, setArgs] = useState(""), [ran, setRan] = useState<Ran>(), [busy, setBusy] = useState(false)
  const [error, setError] = useState(""), [adding, setAdding] = useState(false), [ask, setAsk] = useState("")

  const refresh = () => get<{ scripts: Script[]; folder: string }>(`experiments/${key}/scripts`)
    .then(f => { setList(f.scripts); setFolder(f.folder) }).catch(e => setError(say(e)))
  useEffect(() => { refresh() }, [key])

  async function read(name: string) {
    setError(""); setRan(undefined)
    try {
      const f = await get<{ text: string }>(`experiments/${key}/scripts/${enc(name)}`)
      setOpen(name); setText(f.text); setSaved(f.text)
    } catch (e) { setError(say(e)) }
  }

  async function save() {
    setError("")
    try { await send("PUT", `experiments/${key}/scripts/${enc(open!)}`, { text }); setSaved(text); refresh() }
    catch (e) { setError(say(e)) }
  }

  async function run() {
    setError(""); setBusy(true); setRan(undefined)
    try {
      const out = await send<Ran>("POST", `experiments/${key}/scripts/${enc(open!)}/run`,
        { args: args.split(" ").map(a => a.trim()).filter(Boolean) })
      setRan(out)
      if (out.view) done(out.view)   // its files were read again, so the rest of the page is current
      refresh()
    } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }

  async function make(name: string) {
    setError("")
    try { await send("PUT", `experiments/${key}/scripts/${enc(name)}`, { text: START }); setAdding(false); await refresh(); read(name) }
    catch (e) { setError(say(e)) }
  }

  const dirty = open !== undefined && text !== saved
  return <>
    <section>
      <div className="row spread wrap">
        <div><h3>This experiment's own code<Tip title="This experiment's own code">
          <p>Scripts that belong to this experiment and to nothing else. No other experiment can see them, name them or run them.</p>
          <p>A script runs with this experiment's folder as its working directory, so it writes into its own experiment. When it finishes the lab reads the files again, and anything the script produced is ready to use.</p>
          <p>For code the lab calls rather than you, use <code>extensions/</code> for a capability and <code>plugins/</code> for how this experiment asks and grades. Both are on the Capabilities tab.</p></Tip></h3>
          <p className="quiet">{folder}</p></div>
        <Button size="sm" onClick={() => setAdding(true)}><Plus />New script</Button>
      </div>
      <Problem text={error} />
      {list && !list.length && <div className="stEmpty"><strong>No script yet</strong>
        <p>A script is useful when this experiment needs something no other experiment does: building one of its files from its own records, converting a format the lab has never seen, or checking something only this use case cares about.</p>
        <div><Button onClick={() => setAdding(true)}><Plus />New script</Button></div></div>}
      {list?.map(s => <div className="fileRow" key={s.name}>
        <button onClick={() => read(s.name)}><strong><FileCode2 aria-hidden /> {s.name}</strong>
          <small>{s.says || "No sentence at the top of this file saying what it is for."}</small>
          <small>{plural(s.lines, "line")} · changed {when(s.changed)}</small></button>
        <Button size="sm" variant="secondary" onClick={() => read(s.name)}>Open</Button>
        <Button size="icon-sm" variant="ghost" title={"Remove " + s.name} aria-label={"Remove " + s.name}
          onClick={() => setAsk(s.name)}><Trash2 /></Button>
      </div>)}
    </section>

    {open !== undefined && <section>
      <div className="row spread wrap"><h3>{open}</h3>
        <div className="row wrap">
          {dirty && <Button size="sm" variant="secondary" onClick={() => setText(saved)}>Undo</Button>}
          <Button size="sm" variant="secondary" disabled={!dirty} onClick={save}>Save</Button>
          <Button size="sm" disabled={busy || dirty} title={dirty ? "Save your changes first" : ""} onClick={run}><Play />{busy ? "Running…" : "Run it"}</Button>
        </div></div>
      <Label text="Anything to pass it" tip="Given to the script as its arguments, separated by spaces. For example --check.">
        <input aria-label="Arguments" value={args} placeholder="--check" onChange={e => setArgs(e.target.value)} /></Label>
      <Textarea aria-label={"The code of " + open} className="code" rows={18} value={text} onChange={e => setText(e.target.value)} />
      {dirty && <p className="note">There are changes here that are not saved. Save them before running, so that what runs is what you see.</p>}
    </section>}

    {ran && <section>
      <h3>{ran.ok ? "It ran" : ran.stopped ? "It was stopped" : "It did not finish"}
        <Tip title="What a run reports">Everything the script printed, anything it wrote to the error stream, how long it took, and which of this experiment's files the lab read again afterwards.</Tip></h3>
      <p className={ran.ok ? "" : "failed"}>
        {ran.ok ? `Finished in ${ran.seconds} seconds.` : ran.stopped ? `Stopped after ${ran.seconds} seconds.` : `Ended with code ${ran.code} after ${ran.seconds} seconds.`}
      </p>
      {ran.output && <><h4>What it printed</h4><pre className="log">{ran.output}</pre></>}
      {ran.problem && <><h4>What went wrong</h4><pre className="log failed">{ran.problem}</pre></>}
      <h4>Files read again afterwards</h4>
      {ran.resealed.length
        ? <ul className="runList">{ran.resealed.map(r => <li key={r.id}><strong>{r.name}</strong>
            <small>{r.state === "resealed" ? `${r.was} items became ${r.now}` : r.state === "refused" ? `Refused, and the old record kept: ${r.why}` : r.why || r.state}</small></li>)}</ul>
        : <p className="quiet">None changed. This script wrote nothing that this experiment holds.</p>}
    </section>}

    {adding && <NewScript close={() => setAdding(false)} make={make} />}
    {ask && <Confirm title={`Remove ${ask}?`} text="The file is deleted from this experiment's scripts folder. Nothing it produced earlier is touched."
      action="Remove" onClose={() => setAsk("")}
      onDone={async () => { try { await send("DELETE", `experiments/${key}/scripts/${enc(ask)}`); if (open === ask) setOpen(undefined); refresh() } catch (e) { setError(say(e)) } }} />}
  </>
}

function NewScript({ close, make }: { close: () => void; make: (name: string) => void }) {
  const [name, setName] = useState("")
  const ok = /^[A-Za-z0-9][A-Za-z0-9._-]{0,60}$/.test(name)
  return <section className="review">
    <h3>A new script</h3>
    <p>It is added to this experiment and to nothing else. Letters, digits, dashes and underscores; <code>.py</code> is added for you.</p>
    <Label text="Name"><input aria-label="Name of the script" value={name} placeholder="rebuild_questions" onChange={e => setName(e.target.value)} /></Label>
    {name && !ok && <p className="failed">That name cannot be used. Use letters, digits, dashes and underscores only.</p>}
    <div className="row"><Button disabled={!ok} onClick={() => make(name + ".py")}>Add it</Button>
      <Button variant="secondary" onClick={close}>Cancel</Button></div>
  </section>
}
