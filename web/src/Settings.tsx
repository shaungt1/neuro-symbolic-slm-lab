import { useEffect, useState } from "react"
import { Bot, Check, Cpu, HardDrive, KeyRound, MemoryStick, MonitorCog, Plus, RefreshCw, RotateCcw, Trash2, Unplug } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Pick } from "./Pick"
import { useLab, usePoll } from "./session"
import { Confirm, CopyButton, Label, Problem, Tip } from "./parts"
import { CloudTab } from "./Cloud"
import { get, plural, say, send, size, type Assistant, type Keys, type Machine, type SavedKey } from "./types"

const gb = (mb: number) => (mb / 1024).toFixed(0) + " GB"
const Meter = ({ used, total }: { used: number; total: number }) => <div className="progress"><b style={{ width: Math.min(100, 100 * used / total) + "%" }} /></div>

export function SettingsDialog({ tab, close }: { tab: string; close: () => void }) {
  const { load, view, refresh, busy, experiments } = useLab()
  const [now, setTab] = useState(tab), [m, setM] = useState<Machine>(), [error, setError] = useState(""), [note, setNote] = useState("")
  usePoll(() => { get<Machine>("machine").then(setM).catch(e => setError(say(e))) }, 5000, [])
  async function act(work: () => Promise<string>) { setError(""); setNote(""); try { setNote(await work()) } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>Settings</DialogTitle><DialogDescription>This computer, where files are kept, the assistant, your keys, the cloud and the session.</DialogDescription>
    <Tabs value={now.replace(" ", "-")} onValueChange={t => { setTab(t.replace("-", " ")); setNote(""); setError("") }} className="tabbed"><TabsList>{["This computer", "Storage", "Assistant", "Keys", "Cloud", "Session"].map(t => <TabsTrigger key={t} value={t.replace(" ", "-")}>{t}</TabsTrigger>)}</TabsList>
      <TabsContent value="This-computer" className="stack">{m ? <><div className="machine">{m.gpus.map(g => <div key={g.index}><strong><Cpu />{g.name}</strong><span>{gb(g.used_mb)} of {gb(g.total_mb)} in use · {g.load}% busy</span><Meter used={g.used_mb} total={g.total_mb} />{g.uses.length ? <div className="chips">{g.uses.map(u => <span className="chip" key={u}>{u}</span>)}</div> : <small>Not used by the lab</small>}</div>)}
        <div><strong><MemoryStick />Memory</strong><span>{gb(m.ram_mb - m.ram_free_mb)} of {gb(m.ram_mb)} in use</span><Meter used={m.ram_mb - m.ram_free_mb} total={m.ram_mb} /></div><div><strong><MonitorCog />Processor</strong><span>{m.cpu}</span><small>{m.cores} cores, {m.threads} threads · {m.system}</small></div></div>
        <div className="chips">{Object.entries(m.software).map(([k, v]) => <span className="chip" key={k}>{k} {v.replace(/^version: /, "")}</span>)}</div></> : !error && <p>Reading this computer…</p>}</TabsContent>
      <TabsContent value="Storage" className="stack">{m?.places.map(p => <div className="selection" key={p.name}><strong className="row"><HardDrive />{p.name}</strong><p>{p.what}</p><div className="row"><code>{p.path}</code><CopyButton size="xs" text={p.path} /></div></div>)}{m && <><p>{size(m.disk.free)} free of {size(m.disk.total)}.</p><Meter used={m.disk.total - m.disk.free} total={m.disk.total} /></>}<p className="small">To keep models on another drive, add a folder on the Models page. To move a whole place, set LAB_MODELS, LAB_EXPERIMENTS or LAB_STATE before starting the lab. Everything stays on this computer.</p></TabsContent>
      <TabsContent value="Assistant" className="stack"><Connect keys={() => setTab("Keys")} /></TabsContent>
      <TabsContent value="Keys" className="stack"><KeyRing /></TabsContent>
      <TabsContent value="Cloud" className="stack"><CloudTab /></TabsContent>
      <TabsContent value="Session" className="stack"><div className="selection"><strong>Refresh local files</strong><p>Looks for models, experiments and files that were added or changed outside the lab. Use it after copying something in by hand.</p><div><Button size="sm" variant="secondary" onClick={() => act(async () => { const r = await send<{ records: number }>("POST", "refresh"); refresh(); if (view) await load(view.experiment.id); return `Read ${plural(experiments.length, "experiment")} and ${plural(r.records, "saved record")}.` })}><RefreshCw />Refresh</Button></div></div>
        <div className="selection"><strong>Reset the session</strong><p>Takes every model out of memory, clears the chat on screen and puts all settings back to normal. Saved chats, tests and files stay.</p><div><Button size="sm" disabled={busy} onClick={() => act(async () => { await send("POST", "reset"); await load(null); if (view) await load(view.experiment.id); refresh(); return "Done. The session is fresh." })}><RotateCcw />Reset</Button></div></div></TabsContent></Tabs>
    <Problem text={error} />{note && <p className="complete">{note}</p>}</DialogContent></Dialog>
}

/* A key goes to the server once. After that only its last four characters come back. */
function KeyRing() {
  const { setAssistant } = useLab()
  const blank = { vendor: "claude", key: "", label: "", url: "" }
  const [data, setData] = useState<Keys>(), [form, set] = useState(blank), [error, setError] = useState(""), [busy, setBusy] = useState(false), [gone, remove] = useState<SavedKey>()
  useEffect(() => { get<Keys>("keys").then(setData).catch(e => setError(say(e))) }, [])
  async function act(work: () => Promise<Keys>) { setBusy(true); setError(""); try { setData(await work()); setAssistant(await get<Assistant>("assistant")); return true } catch (e) { setError(say(e)); return false } finally { setBusy(false) } }
  if (!data) return <Problem text={error} />
  const vendors = Object.entries(data.vendors)
  return <><p>Save as many keys as you like for each service. Windows encrypts them for your account, and only the last four characters are ever shown. If a key is refused or its limit is used up, the lab tries the next one.<Tip title="Where they are kept">In runs/keys.db on this computer. The file is never put into Git, and it cannot be opened on another computer or by another Windows account. Keys in the project's .env file are used too, without copying them.</Tip></p>
    <form className="plainForm stack" autoComplete="off" onSubmit={e => { e.preventDefault(); act(() => send("POST", "keys", form)).then(ok => ok && set({ ...blank, vendor: form.vendor })) }}><div className="fields"><Label text="Service"><Pick aria-label="Service" value={form.vendor} onChange={e => set({ ...form, vendor: e.target.value })}>{vendors.map(([k, n]) => <option key={k} value={k}>{n}</option>)}</Pick></Label>
      <Label text="Key"><Input aria-label="Key" type="password" autoComplete="off" value={form.key} onChange={e => set({ ...form, key: e.target.value })} /></Label><Label text="Name (optional)" tip="Helps you tell several keys apart, such as Work or Private."><Input aria-label="Name of the key" value={form.label} onChange={e => set({ ...form, label: e.target.value })} /></Label>
      {form.vendor === "other" && <Label text="Address" tip="Any service that speaks the OpenAI format."><Input aria-label="Address of the service" placeholder="https://example.com/v1" value={form.url} onChange={e => set({ ...form, url: e.target.value })} /></Label>}</div><div><Button type="submit" disabled={busy || !form.key || !data.can_save}><Plus />Save key</Button></div>{!data.can_save && <p className="small">Saving works on Windows. On this system, put keys in the project's .env file.</p>}</form><Problem text={error} />
    {vendors.filter(([v]) => data.keys.some(k => k.vendor === v)).map(([v, name]) => <div className="selection" key={v}><strong className="row"><KeyRound />{name}</strong>{data.keys.filter(k => k.vendor === v).map(k => <div className="row spread wrap" key={k.id}><span className="row wrap"><span>{k.label}</span><code>…{k.hint}</code>{!!k.preferred && <span className="tag">used first</span>}{k.state && <span className={"tag" + (k.state === "works" ? "" : " s-no")}>{k.state}</span>}</span>
      {typeof k.id === "number" && <span className="row">{!k.preferred && <Button size="sm" variant="ghost" disabled={busy} onClick={() => act(() => send("PATCH", "keys/" + k.id, { preferred: true }))}><Check />Use first</Button>}<Button size="sm" variant="ghost" aria-label={"Remove " + k.label} disabled={busy} onClick={() => remove(k)}><Trash2 /></Button></span>}</div>)}</div>)}
    {gone && <Confirm title={`Remove ${gone.label}?`} text={`The key ending in ${gone.hint} is deleted from this computer. It keeps working at the service until you revoke it there.`} action="Remove" onClose={() => remove(undefined)} onDone={() => act(() => send("DELETE", "keys/" + gone.id))} />}</>
}

function Connect({ keys }: { keys: () => void }) {
  const { assistant, setAssistant, models } = useLab()
  const [on, setOn] = useState(!!assistant?.connected), [form, set] = useState({ provider: "claude", key: "", model: "", url: "" }), [offered, offer] = useState<string[]>([]), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  useEffect(() => { if (assistant?.connected) setOn(true) }, [assistant?.connected])
  if (!assistant) return <p>Reading the assistant settings…</p>
  const spec = assistant.providers[form.provider]
  async function call(work: () => Promise<Assistant>) { setBusy(true); setError(""); try { setAssistant(await work()); set(f => ({ ...f, key: "" })) } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  const last = assistant.last, ready = form.provider === "lab" || form.provider === "local" || !!form.key || spec.saved
  async function look() { setBusy(true); setError(""); try { offer((await send<{ models: string[] }>("POST", "assistant/models", { ...form, model: "" })).models) } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  return <><label className="row spread"><span className="row"><Bot /><strong>Use an assistant</strong><Tip title="Assistant">Optional. It helps to plan an experiment and drafts question sets, rules and graphs in the right format. Every file it drafts waits for your review. Without it you can do all of this by hand, or give the description of the data you need to any other AI.</Tip></span><Switch checked={on} onCheckedChange={v => { setOn(v); if (!v && assistant.connected) call(() => send("DELETE", "assistant")) }} /></label>
    {on && (assistant.connected ? <div className="selection"><strong>{assistant.name}{assistant.model && " · " + assistant.model}</strong><p>{assistant.leaves ? "The description of the data you need, your messages and the files you tick are sent to this service. Experiments marked to stay on this computer are refused." : "Everything stays on this computer."}</p><div><Button size="sm" variant="secondary" disabled={busy} onClick={() => call(() => send("DELETE", "assistant"))}><Unplug />Disconnect</Button></div></div> :
      <form className="plainForm stack" autoComplete="off" onSubmit={e => { e.preventDefault(); call(() => send("POST", "assistant", form)) }}>{last && (!assistant.providers[last.provider]?.key || assistant.providers[last.provider].saved) && <div className="row spread wrap"><span>Last used: {assistant.providers[last.provider]?.name} · {last.model}</span><Button type="button" size="sm" variant="secondary" disabled={busy} onClick={() => call(() => send("POST", "assistant", last))}>Connect again</Button></div>}<div className="fields"><Label text="Which one"><Pick aria-label="Assistant" value={form.provider} onChange={e => { offer([]); set({ provider: e.target.value, key: "", model: "", url: "" }) }}>{Object.entries(assistant.providers).map(([k, p]) => <option key={k} value={k}>{p.name}</option>)}</Pick></Label>
        {spec.key && <Label text={spec.saved ? "Key (uses your saved key)" : "API key"} tip="A key typed here is used until you disconnect or close the lab, and is not saved. Save keys for good on the Keys tab."><Input aria-label="API key" type="password" autoComplete="off" placeholder={spec.saved ? "Saved" : ""} value={form.key} onChange={e => set({ ...form, key: e.target.value })} /></Label>}
        {(form.provider === "local" || form.provider === "other") && <Label text="Address" tip="Any program or service that speaks the OpenAI format, such as Ollama or LM Studio on this computer."><Input value={form.url} placeholder={spec.url ?? ""} onChange={e => set({ ...form, url: e.target.value })} /></Label>}
        <Label text="Model" tip="Press Show models to see what this service offers for your key.">{form.provider === "lab" ? <Pick value={form.model} onChange={e => set({ ...form, model: e.target.value })}><option value="">Choose…</option>{models.filter(m => m.ready && m.can.includes("chat")).map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</Pick> : offered.length ? <Pick aria-label="Model" value={form.model} onChange={e => set({ ...form, model: e.target.value })}><option value="">Choose…</option>{offered.map(m => <option key={m}>{m}</option>)}</Pick> : <Input aria-label="Model" value={form.model} placeholder={spec.model || "Name of the model"} onChange={e => set({ ...form, model: e.target.value })} />}</Label></div>
        {form.provider === "claude" && <p className="small">Claude Opus 5.6 needs an account with 30-day data retention.</p>}<div className="row wrap"><Button disabled={busy || !ready} type="submit">{busy ? "Working…" : "Connect"}</Button>{form.provider !== "lab" && <Button type="button" variant="secondary" disabled={busy || !ready} onClick={look}>Show models</Button>}{spec.key && <Button type="button" variant="ghost" onClick={keys}><KeyRound />Manage keys</Button>}</div></form>)}<Problem text={error} /></>
}
