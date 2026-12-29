import { useEffect, useState } from "react"
import { Bot, Cpu, HardDrive, MemoryStick, MonitorCog, RefreshCw, RotateCcw, Unplug } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useLab, usePoll } from "./session"
import { CopyButton, Label, Problem, Tip } from "./parts"
import { get, plural, say, send, size, type Assistant, type Machine } from "./types"

const gb = (mb: number) => (mb / 1024).toFixed(0) + " GB"
const Meter = ({ used, total }: { used: number; total: number }) => <div className="progress"><b style={{ width: Math.min(100, 100 * used / total) + "%" }} /></div>

export function SettingsDialog({ tab, close }: { tab: string; close: () => void }) {
  const { load, view, refresh, busy, experiments } = useLab()
  const [now, setTab] = useState(tab), [m, setM] = useState<Machine>(), [error, setError] = useState(""), [note, setNote] = useState("")
  usePoll(() => { get<Machine>("machine").then(setM).catch(e => setError(say(e))) }, 5000, [])
  async function act(work: () => Promise<string>) { setError(""); setNote(""); try { setNote(await work()) } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>Settings</DialogTitle><DialogDescription>This computer, where files are kept, the assistant and the session.</DialogDescription>
    <Tabs value={now} onValueChange={t => { setTab(t); setNote(""); setError("") }} className="tabbed"><TabsList>{["This computer", "Storage", "Assistant", "Session"].map(t => <TabsTrigger key={t} value={t}>{t}</TabsTrigger>)}</TabsList>
      <TabsContent value="This computer" className="stack">{m ? <><div className="machine">{m.gpus.map(g => <div key={g.index}><strong><Cpu />{g.name}</strong><span>{gb(g.used_mb)} of {gb(g.total_mb)} in use · {g.load}% busy</span><Meter used={g.used_mb} total={g.total_mb} />{g.uses.length ? <div className="chips">{g.uses.map(u => <span className="chip" key={u}>{u}</span>)}</div> : <small>Not used by the lab</small>}</div>)}
        <div><strong><MemoryStick />Memory</strong><span>{gb(m.ram_mb - m.ram_free_mb)} of {gb(m.ram_mb)} in use</span><Meter used={m.ram_mb - m.ram_free_mb} total={m.ram_mb} /></div><div><strong><MonitorCog />Processor</strong><span>{m.cpu}</span><small>{m.cores} cores, {m.threads} threads · {m.system}</small></div></div>
        <div className="chips">{Object.entries(m.software).map(([k, v]) => <span className="chip" key={k}>{k} {v.replace(/^version: /, "")}</span>)}</div></> : !error && <p>Reading this computer…</p>}</TabsContent>
      <TabsContent value="Storage" className="stack">{m?.places.map(p => <div className="selection" key={p.name}><strong className="row"><HardDrive />{p.name}</strong><p>{p.what}</p><div className="row"><code>{p.path}</code><CopyButton size="xs" text={p.path} /></div></div>)}{m && <><p>{size(m.disk.free)} free of {size(m.disk.total)}.</p><Meter used={m.disk.total - m.disk.free} total={m.disk.total} /></>}<p className="small">To keep models on another drive, add a folder on the Models page. To move a whole place, set LAB_MODELS, LAB_EXPERIMENTS or LAB_STATE before starting the lab. Everything stays on this computer.</p></TabsContent>
      <TabsContent value="Assistant" className="stack"><Connect /></TabsContent>
      <TabsContent value="Session" className="stack"><div className="selection"><strong>Refresh local files</strong><p>Looks for models, experiments and files that were added or changed outside the lab. Use it after copying something in by hand.</p><div><Button size="sm" variant="secondary" onClick={() => act(async () => { const r = await send<{ records: number }>("POST", "refresh"); refresh(); if (view) await load(view.experiment.id); return `Read ${plural(experiments.length, "experiment")} and ${plural(r.records, "saved record")}.` })}><RefreshCw />Refresh</Button></div></div>
        <div className="selection"><strong>Reset the session</strong><p>Takes every model out of memory, clears the chat on screen and puts all settings back to normal. Saved chats, tests and files stay.</p><div><Button size="sm" disabled={busy} onClick={() => act(async () => { await send("POST", "reset"); await load(null); if (view) await load(view.experiment.id); refresh(); return "Done. The session is fresh." })}><RotateCcw />Reset</Button></div></div></TabsContent></Tabs>
    <Problem text={error} />{note && <p className="complete">{note}</p>}</DialogContent></Dialog>
}

function Connect() {
  const { assistant, setAssistant, models } = useLab()
  const [on, setOn] = useState(!!assistant?.connected), [form, set] = useState({ provider: "claude", key: "", model: "", url: "" }), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  useEffect(() => { if (assistant?.connected) setOn(true) }, [assistant?.connected])
  if (!assistant) return <p>Waiting for the lab's API.</p>
  const spec = assistant.providers[form.provider]
  async function call(work: () => Promise<Assistant>) { setBusy(true); setError(""); try { setAssistant(await work()); set(f => ({ ...f, key: "" })) } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  return <><label className="row spread"><span className="row"><Bot /><strong>Use an assistant</strong><Tip title="Assistant">Optional. It helps to plan an experiment and drafts question sets, rules and graphs in the right format. Every file it drafts waits for your review. Without it you can do all of this by hand, or give the data brief to any other AI.</Tip></span><Switch checked={on} onCheckedChange={v => { setOn(v); if (!v && assistant.connected) call(() => send("DELETE", "assistant")) }} /></label>
    {on && (assistant.connected ? <div className="selection"><strong>{assistant.name}{assistant.model && " · " + assistant.model}</strong><p>{assistant.leaves ? "The data brief, your messages and the files you tick are sent to this service. Experiments marked to stay on this computer are refused." : "Everything stays on this computer."}</p><div><Button size="sm" variant="secondary" disabled={busy} onClick={() => call(() => send("DELETE", "assistant"))}><Unplug />Disconnect and forget the key</Button></div></div> :
      <form className="plainForm stack" autoComplete="off" onSubmit={e => { e.preventDefault(); call(() => send("POST", "assistant", form)) }}><div className="fields"><Label text="Which one"><select aria-label="Assistant" value={form.provider} onChange={e => set({ provider: e.target.value, key: "", model: "", url: "" })}>{Object.entries(assistant.providers).map(([k, p]) => <option key={k} value={k}>{p.name}</option>)}</select></Label>
        {spec.key && <Label text="API key" tip="Kept in the lab's memory only, until you disconnect or close the lab. It is never written to a file or a log."><input aria-label="API key" type="password" autoComplete="off" value={form.key} onChange={e => set({ ...form, key: e.target.value })} /></Label>}
        {form.provider === "local" && <Label text="Address" tip="Any program on this computer that speaks the OpenAI format, such as Ollama or LM Studio."><input value={form.url} placeholder={spec.url ?? ""} onChange={e => set({ ...form, url: e.target.value })} /></Label>}
        <Label text="Model" tip="Leave this empty to see which ones are offered.">{form.provider === "lab" ? <select value={form.model} onChange={e => set({ ...form, model: e.target.value })}><option value="">Choose…</option>{models.filter(m => m.ready && m.can.includes("chat")).map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</select> : <input value={form.model} placeholder={spec.model || "Name of the model"} onChange={e => set({ ...form, model: e.target.value })} />}</Label></div>
        {form.provider === "claude" && <p className="small">Claude Opus 5.6 needs an account with 30-day data retention.</p>}<div><Button disabled={busy || (spec.key && !form.key)} type="submit">{busy ? "Connecting…" : "Connect"}</Button></div></form>)}<Problem text={error} /></>
}
