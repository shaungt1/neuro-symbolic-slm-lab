import { useEffect, useState } from "react"
import { ArrowUp, Check, Copy, Folder, FolderPlus, HardDrive, Lock, LockOpen, RefreshCw, ShieldAlert, ShieldCheck, Unplug } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Pick } from "./Pick"
import { useLab, usePoll } from "./session"
import { Confirm, CopyButton, Label, Problem, Tip } from "./parts"
import { JobRow } from "./Tests"
import { enc, get, live, plural, say, send, size, type Job, type Model } from "./types"

type Place = { path: string; main: boolean; connected: boolean; downloads: boolean; free: number | null; total: number | null; models: number }
type Places = { folders: Place[]; suggestions: { name: string; path: string }[] }

/* Folders on any drive. The lab reads models there and leaves the files alone. */
export function Folders() {
  const { refresh } = useLab()
  const [data, setData] = useState<Places>(), [path, setPath] = useState(""), [picking, pick] = useState(false), [error, setError] = useState(""), [note, setNote] = useState(""), [busy, setBusy] = useState(false), [gone, forget] = useState<Place>()
  const read = () => get<Places>("folders").then(setData).catch(e => setError(say(e)))
  useEffect(() => { read() }, [])
  async function act(work: () => Promise<string>) { setBusy(true); setError(""); setNote(""); try { setNote(await work()); await read(); refresh() } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  const early = (stopped: string[]) => stopped.length ? " Looking took too long, so some folders were skipped. Add a folder closer to the models." : ""
  const add = (p: string) => act(async () => { const r = await send<{ found: number; stopped: string[] }>("POST", "folders", { path: p }); setPath(""); return `Added. The lab now knows ${plural(r.found, "model")} in your folders.` + early(r.stopped) })
  return <><section><div className="row spread wrap"><h3><HardDrive />Where your models are<Tip title="Model folders">Keep models on any drive and use them here. The lab only reads them. If a drive is not connected, its models stay in the list and work again when it is back.</Tip></h3><Button size="sm" variant="secondary" disabled={busy} onClick={() => act(async () => { const r = await send<{ models: number; stopped: string[] }>("POST", "refresh"); return `Looked again. ${plural(r.models, "model")} in your folders.` + early(r.stopped) })}><RefreshCw />{busy ? "Looking…" : "Refresh"}</Button></div>
    {data?.folders.map(f => <div className="selection" key={f.path}><div className="row spread wrap"><strong className="row">{f.connected ? <Folder /> : <Unplug />}{f.main ? "The lab's own folder" : f.path.split(/[\\/]/).filter(Boolean).at(-1)}</strong><span className="row">{f.downloads && <span className="tag">downloads go here</span>}{!f.connected && <span className="tag s-no">not connected</span>}</span></div>
      <div className="row"><code>{f.path}</code><CopyButton size="xs" text={f.path} /></div><p>{plural(f.models, "model")}{f.free != null && ` · ${size(f.free)} free of ${size(f.total)}`}</p>
      <div className="row wrap">{!f.downloads && f.connected && <Button size="sm" variant="secondary" disabled={busy} onClick={() => act(async () => { await send("PUT", "folders/downloads", { path: f.main ? "" : f.path }); return "New downloads go there now." })}><Check />Put new downloads here</Button>}{!f.main && <Button size="sm" variant="ghost" disabled={busy} onClick={() => forget(f)}>Remove from the lab</Button>}</div></div>)}
    <Problem text={error} />{note && <p className="complete">{note}</p>}</section>
    <section><h3><FolderPlus />Add a folder</h3><p>Places on this computer where the lab should also look for models. Adding one reads what is already there; it moves nothing and changes nothing inside it.</p>{data?.suggestions.map(s => <div className="fileRow" key={s.path}><div><strong>{s.name}</strong><small>{s.path}</small></div><Button size="sm" variant="secondary" disabled={busy} onClick={() => add(s.path)}>Add</Button></div>)}
      <form className="plainForm" onSubmit={e => { e.preventDefault(); if (path.trim()) add(path) }}><Label text="Full path" tip="The lab looks in this folder and the folders inside it for GGUF files, for model folders with safetensors weights, and for Ollama, LM Studio and Hugging Face folders."><div className="row"><Input aria-label="Full path" value={path} placeholder="D:\AI models" onChange={e => setPath(e.target.value)} /><Button type="button" variant="secondary" onClick={() => pick(true)}>Browse</Button><Button type="submit" disabled={busy || !path.trim()}>Add</Button></div></Label></form></section>
    {picking && <Picker start={path} close={() => pick(false)} choose={p => { setPath(p); pick(false) }} />}
    {gone && <Confirm title="Stop using this folder?" text={`${gone.path} and every file in it stay as they are. Its models leave the list, and experiments that use them will say that they are missing.`} action="Remove from the lab" onClose={() => forget(undefined)} onDone={() => act(async () => { await send("DELETE", "folders", { path: gone.path }); return "Removed from the lab. The files are still there." })} />}</>
}

function Picker({ start, close, choose }: { start: string; close: () => void; choose: (p: string) => void }) {
  const [at, setAt] = useState<{ path: string; parent: string | null; folders: { name: string; path: string }[] }>(), [error, setError] = useState("")
  const open = (p: string) => { setError(""); get<NonNullable<typeof at>>("folders/browse?path=" + enc(p)).then(setAt).catch(e => { setError(say(e)); if (!at) get<NonNullable<typeof at>>("folders/browse").then(setAt).catch(() => undefined) }) }
  useEffect(() => open(start), [])
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent><DialogTitle>Choose a folder</DialogTitle><DialogDescription>{at?.path || "Drives on this computer"}</DialogDescription>
    <div className="folderList">{at?.parent != null && <button onClick={() => open(at.parent!)}><ArrowUp />Up one level</button>}{at?.folders.map(f => <button key={f.path} onClick={() => open(f.path)}><Folder />{f.name}</button>)}{at && !at.folders.length && <p className="small">No folders in here.</p>}</div><Problem text={error} />
    <div className="row spread"><Button variant="secondary" onClick={close}>Cancel</Button><Button disabled={!at?.path} onClick={() => choose(at!.path)}>Use this folder</Button></div></DialogContent></Dialog>
}

const guards = {
  open: [LockOpen, "Not protected yet", "The lab never writes to an original. Protecting it also stops other programs from changing it by accident, and lets the lab prove that it is still the same."],
  locked: [ShieldCheck, "Protected", "Every file has a recorded checksum and is read-only."],
  watched: [ShieldCheck, "Recorded", "Every file has a recorded checksum. The files are not read-only, because another program manages them or you unlocked them."],
  changed: [ShieldAlert, "Changed", "Its files are not what they were. The lab refuses to work from it until you download it again, or accept the files as they are now."],
} as const
/* Originals are the reference for every comparison, so the lab can lock them and notice a change. */
export function Protection({ model }: { model: Model }) {
  const { refresh, view, openPipeline } = useLab()
  const [error, setError] = useState(""), [jobs, setJobs] = useState<Job[]>([]), [sure, ask] = useState(false)
  const read = () => { get<Job[]>("jobs").then(j => setJobs(j.filter(x => x.pipeline === "protect" && x.values.model === model.id).slice(0, 2))).catch(() => undefined) }
  usePoll(read, 3000, [model.id], ["jobs"])
  const running = jobs.some(j => live(j.status))
  useEffect(refresh, [running])
  if (!model.original || !model.guard) return null
  const [Icon, name, text] = guards[model.guard], start = async (values = {}) => { setError(""); try { await send("POST", "jobs", { jobs: [{ pipeline: "protect", values: { model: model.id, ...values } }] }); read() } catch (e) { setError(say(e)) } }
  return <section><h3 className={"guard-" + model.guard}><Icon />{name}</h3><p>{text}</p>
    <div className="row wrap"><Button size="sm" disabled={running} onClick={() => start()}><Lock />{model.guard === "open" ? "Protect it" : "Check every byte again"}</Button>{model.guard === "locked" && <Button size="sm" variant="secondary" disabled={running} onClick={() => start({ unlock: true })}><LockOpen />Unlock</Button>}{model.guard === "changed" && <Button size="sm" variant="secondary" disabled={running} onClick={() => ask(true)}>Accept these files</Button>}
      {view && model.fixed !== "gguf" && <Button size="sm" variant="secondary" onClick={() => openPipeline("copy", { model: model.id })}><Copy />Make a full copy in {view.experiment.id}</Button>}</div><Problem text={error} />{jobs.map(j => <JobRow key={j.id} job={j} refresh={read} />)}
    {sure && <Confirm title="Accept the files as they are now?" text={`The old record of ${model.name} is dropped. Results you made from it before may no longer be comparable.`} action="Accept" onClose={() => ask(false)} onDone={() => start({ accept: true })} />}</section>
}

/* Copying, comparing and removing the first copy is one job, so it can be watched and stopped. */
export function MoveModel({ model }: { model: Model }) {
  const { refresh } = useLab()
  const [places, setPlaces] = useState<Place[]>([]), [to, setTo] = useState(""), [sure, ask] = useState(false), [error, setError] = useState(""), [jobs, setJobs] = useState<Job[]>([])
  const read = () => { get<Job[]>("jobs").then(j => setJobs(j.filter(x => x.pipeline === "move" && x.values.model === model.id).slice(0, 3))).catch(() => undefined) }
  usePoll(read, 3000, [model.id], ["jobs"])
  const running = jobs.some(j => live(j.status))
  useEffect(() => { refresh(); get<Places>("folders").then(d => setPlaces(d.folders)).catch(e => setError(say(e))) }, [running])
  const here = places.filter(p => model.folder ? !p.main && model.folder.startsWith(p.path) : p.main)[0]?.path
  const free = places.filter(p => p.connected && p.path !== here)
  const start = async () => { setError(""); try { await send("POST", "jobs", { jobs: [{ pipeline: "move", values: { model: model.id, to } }] }); read() } catch (e) { setError(say(e)) } }
  return <section><h3><HardDrive />Where it is kept</h3><div className="row"><code>{model.folder ?? here ?? "The lab's own folder"}</code></div>
    {model.experiment ? <p>It belongs to {model.experiment} and stays in that experiment's folder.</p> : model.source === "Ollama" ? <p>Ollama manages this file. The lab only reads it.</p> : free.length ? <><Label text="Move it to" tip="Every file is copied and compared byte by byte. Only when all of them match is the first copy removed. Experiments keep using the model under the same name."><div className="row"><Pick aria-label="Move it to" value={to} onChange={e => setTo(e.target.value)}><option value="">Choose a folder…</option>{free.map(p => <option key={p.path} value={p.path}>{p.main ? "The lab's own folder" : p.path} · {size(p.free)} free</option>)}</Pick><Button disabled={!to || running} onClick={() => ask(true)}>Move</Button></div></Label></> : <p>To move it to another drive, first add a folder there on the Folders tab of the Models page.</p>}<Problem text={error} />
    {jobs.map(j => <JobRow key={j.id} job={j} refresh={read} />)}
    {sure && <Confirm title={`Move ${model.name}?`} text={`${size(model.bytes)} will be copied to ${to} and compared. The copy at the old place is removed only when every byte matches. No model can be used while this runs.`} action="Move" onClose={() => ask(false)} onDone={start} />}</section>
}
