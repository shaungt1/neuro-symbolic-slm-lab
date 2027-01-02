/* The code an experiment keeps for itself: dropped in, listed, run, and its output shown.

   The code is written in an editor on this machine, not here. This page takes a file that already
   exists, puts it in the experiment's own scripts folder, and runs it on request. When it
   finishes, the lab reads the experiment's files again, so whatever the script wrote is usable
   straight away and nobody has to remember to say so.

   This is the third kind of code an experiment can hold. A capability in extensions/ and a
   grading plug-in in plugins/ are called by the lab. A script here is called by you. */
import { useEffect, useRef, useState } from "react"
import { FileCode2, FileUp, Play, RotateCcw, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Confirm, CopyButton, Label, Problem, Tip } from "./parts"
import { enc, get, plural, say, send, when, type View } from "./types"

type Script = { name: string; says: string; bytes: number; changed: string; lines: number }
type Ran = {
  name: string; code: number | null; stopped: boolean; ok: boolean; seconds: number
  output: string; problem: string
  resealed: { id: string; name: string; state: string; was?: number; now?: number; why?: string }[]
  view?: View
}

const OK = /^[A-Za-z0-9][A-Za-z0-9._-]{0,60}\.py$/

export function ScriptsTab({ view, done }: { view: View; done: (v: View) => void }) {
  const key = view.experiment.id
  const [list, setList] = useState<Script[]>(), [folder, setFolder] = useState("")
  const [open, setOpen] = useState<string>(), [text, setText] = useState("")
  const [args, setArgs] = useState(""), [ran, setRan] = useState<Ran>(), [busy, setBusy] = useState(false)
  const [error, setError] = useState(""), [ask, setAsk] = useState(""), [added, setAdded] = useState<string[]>([])

  const refresh = () => get<{ scripts: Script[]; folder: string }>(`experiments/${key}/scripts`)
    .then(f => { setList(f.scripts); setFolder(f.folder) }).catch(e => setError(say(e)))
  useEffect(() => { refresh() }, [key])

  async function take(files: FileList | null) {
    if (!files?.length) return
    setError(""); setAdded([])
    const refused: string[] = [], took: string[] = []
    for (const f of Array.from(files)) {
      if (!OK.test(f.name)) { refused.push(`${f.name} is not a Python file the lab can keep`); continue }
      try { await send("PUT", `experiments/${key}/scripts/${enc(f.name)}`, { text: await f.text() }); took.push(f.name) }
      catch (e) { refused.push(`${f.name}: ${say(e)}`) }
    }
    setAdded(took)
    if (refused.length) setError(refused.join(". "))
    refresh()
  }

  async function read(name: string) {
    setError(""); setRan(undefined)
    try { const f = await get<{ text: string }>(`experiments/${key}/scripts/${enc(name)}`); setOpen(name); setText(f.text) }
    catch (e) { setError(say(e)) }
  }

  async function run(name: string) {
    setError(""); setBusy(true); setRan(undefined); setOpen(name)
    try {
      const out = await send<Ran>("POST", `experiments/${key}/scripts/${enc(name)}/run`,
        { args: args.split(" ").map(a => a.trim()).filter(Boolean) })
      setRan(out)
      if (out.view) done(out.view)   // its files were read again, so the rest of the page is current
      refresh()
    } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }

  return <>
    <section>
      <div className="row spread wrap">
        <div><h3>This experiment's own code<Tip title="This experiment's own code">
          <p>Scripts that belong to this experiment and to nothing else. No other experiment can see them, name them or run them.</p>
          <p>Write them in your own editor, in the folder below, or drop them here. A script runs with this experiment's folder as its working directory, so it writes into its own experiment. When it finishes the lab reads the files again and anything it produced is ready to use.</p>
          <p>For code the lab calls rather than you, use <code>extensions/</code> for a capability and <code>plugins/</code> for how this experiment asks and grades. Both are on the Capabilities tab.</p></Tip></h3>
          <p>Python files in the <code>scripts</code> folder of this experiment. Press Run it to start one; what it prints appears below.</p></div>
        {folder && <CopyButton label="Copy the folder" text={folder} />}
      </div>
      <DropCode take={take} some={!!list?.length} />
      {added.length > 0 && <p className="mint">Added: {added.join(", ")}.</p>}
      <Problem text={error} />
      {list?.map(s => <div className="fileRow" key={s.name}>
        <button onClick={() => read(s.name)}><strong className="scName"><FileCode2 aria-hidden />{s.name}</strong>
          <small>{s.says || "No sentence at the top of this file saying what it is for."}</small>
          <small>{plural(s.lines, "line")} · changed {when(s.changed)}</small></button>
        <Button size="sm" variant="secondary" disabled={busy} onClick={() => run(s.name)}><Play />{busy && open === s.name ? "Running…" : "Run it"}</Button>
        <Button size="sm" variant="ghost" onClick={() => read(s.name)}>Look at it</Button>
        <Button size="icon-sm" variant="ghost" title={"Remove " + s.name} aria-label={"Remove " + s.name}
          onClick={() => setAsk(s.name)}><Trash2 /></Button>
      </div>)}
      {list && !list.length && <p className="quiet">None yet. A script is useful when this experiment needs something no other one does: building a file from its own records, converting a format the lab has never seen, or checking something only this use case cares about.</p>}
      <Label text="Anything to pass a script when you run it" tip="Given to the script as its arguments, separated by spaces. For example --check, to make a script report what it would do without doing it.">
        <Input aria-label="Arguments" value={args} placeholder="--check" onChange={e => setArgs(e.target.value)} /></Label>
    </section>

    {open !== undefined && text && <section>
      <div className="row spread wrap"><h3>{open}</h3>
        <p className="quiet">Shown as it is on disk. Change it in your own editor and drop it here again, or just save it in the folder above.</p></div>
      <pre className="log">{text}</pre>
    </section>}

    {ran && <section>
      <h3>{ran.ok ? `${ran.name} ran` : ran.stopped ? `${ran.name} was stopped` : `${ran.name} did not finish`}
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
      <div className="row"><Button size="sm" variant="secondary" onClick={() => run(ran.name)}><RotateCcw />Run it again</Button></div>
    </section>}

    {ask && <Confirm title={`Remove ${ask}?`} text="The file is deleted from this experiment's scripts folder. Nothing it produced earlier is touched."
      action="Remove" onClose={() => setAsk("")}
      onDone={async () => { try { await send("DELETE", `experiments/${key}/scripts/${enc(ask)}`); if (open === ask) { setOpen(undefined); setText("") } refresh() } catch (e) { setError(say(e)) } }} />}
  </>
}

/* The same drop zone the Data tab uses, for .py files. A file already written in an editor on
   this machine is put in the experiment's own folder; nothing is written here. */
function DropCode({ take, some }: { take: (f: FileList | null) => void; some: boolean }) {
  const input = useRef<HTMLInputElement>(null), [over, setOver] = useState(false)
  return <button type="button" className={"drop" + (over ? " over" : "")}
    onClick={() => input.current?.click()}
    onDragOver={e => { e.preventDefault(); setOver(true) }}
    onDragLeave={() => setOver(false)}
    onDrop={e => { e.preventDefault(); setOver(false); take(e.dataTransfer.files) }}>
    <FileUp aria-hidden />
    <strong>{some ? "Drop more code here, or choose it" : "Drop a Python file here, or choose one"}</strong>
    <small>Files ending in .py. They are copied into this experiment's scripts folder and belong to it alone.</small>
    <input ref={input} type="file" multiple accept=".py,text/x-python" className="sr-only"
      aria-label="Choose Python files to add to this experiment"
      onChange={e => { take(e.target.files); e.target.value = "" }} />
  </button>
}
