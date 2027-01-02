import { useEffect, useState } from "react"
import { Check, Cloud as CloudIcon, CloudUpload, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Pick } from "./Pick"
import { CopyButton, Label, Problem, useDraft } from "./parts"
import { get, plural, say, send, size, type CloudCheck, type CloudPlan, type CloudSettings } from "./types"

/* One copy of the settings for every page, so that a change shows at once. */
let known: CloudSettings | undefined
const listeners = new Set<(c: CloudSettings) => void>()
const tell = (c: CloudSettings) => { known = c; listeners.forEach(f => f(c)) }
export function useCloud() {
  const [c, set] = useState(known)
  useEffect(() => { listeners.add(set); if (!known) get<CloudSettings>("cloud").then(tell).catch(() => undefined); return () => { listeners.delete(set) } }, [])
  return c
}

const dollars = (n: number) => "$" + n.toFixed(2)

/* Settings. Off until the owner switches it on. */
export function CloudTab() {
  const c = useCloud()
  return c ? <CloudForm c={c} /> : <p>Reading the settings…</p>
}

function CloudForm({ c }: { c: CloudSettings }) {
  const [d, set, changed, undo] = useDraft({ region: c.region, computer: c.computer, hours: c.hours, spot: c.spot, most: c.most })
  const [busy, setBusy] = useState(""), [error, setError] = useState(""), [found, setFound] = useState<CloudCheck>()
  async function act(name: string, work: () => Promise<void>) { setBusy(name); setError(""); try { await work() } catch (e) { setError(say(e)) } finally { setBusy("") } }
  const save = (part: Partial<CloudSettings>) => act("save", async () => { setFound(undefined); tell(await send<CloudSettings>("PUT", "cloud", part)) })
  const picked = c.computers.find(x => x.id === d.computer), setup = `aws cloudformation deploy --stack-name ${c.stack} --template-file lab/aws/setup.yaml --capabilities CAPABILITY_IAM --region ${c.region}`
  return <>
    <div className="selection"><strong className="row"><CloudIcon />Rent a computer for training that does not fit here</strong>
      <p>Uses Amazon SageMaker in your own AWS account. AWS starts one computer, trains, stores the result and takes the computer away again. You pay AWS, not the lab. Each run shows its highest price and what would be sent, and starts only when you agree.</p>
      <label className="row"><Switch aria-label="Allow training in the cloud" checked={c.on} disabled={!!busy} onCheckedChange={on => save({ on })} />{c.on ? "On" : "Off. Everything stays on this computer"}</label></div>
    <Problem text={error || c.problem || undefined} />
    {c.on && <><div className="fields">
      <Label text="Region" tip="Where the computer stands. Prices differ. Your data is stored there too."><Pick value={d.region} onChange={e => set({ region: e.target.value })}>{c.regions.map(r => <option key={r}>{r}</option>)}</Pick></Label>
      <Label wide text="Computer" tip="All have one graphics card, because the lab trains on one. Your own computer is enough as long as training fits on its card."><Pick value={d.computer} onChange={e => set({ computer: e.target.value })}>{c.computers.map(x => <option key={x.id} value={x.id}>{x.card}, {x.memory} GB{d.region !== c.region ? "" : x.price ? `, ${dollars(x.price)} an hour` : ", not offered in this region"}</option>)}</Pick></Label>
      <Label text="Hours at most" tip="AWS ends the run after this time, finished or not. That is what limits the price. Savepoints are kept, so a run that was cut off goes on where it was when you press Start again."><Input type="number" min={1} max={72} value={d.hours} onChange={e => set({ hours: +e.target.value })} /></Label>
      <Label text="Dollars at most for one run" tip="A run that could cost more is refused before anything is sent."><Input type="number" min={1} max={1000} value={d.most} onChange={e => set({ most: +e.target.value })} /></Label></div>
      <label className="row"><Switch aria-label="Use spare computers" checked={d.spot} onCheckedChange={spot => set({ spot })} />Use spare computers when AWS has some. They cost less, but the run may wait or be interrupted. It goes on from its last savepoint.</label>
      {picked?.price && d.region === c.region && <p>One run costs at most {dollars(picked.price * d.hours)} for the computer. AWS adds a little for storage.</p>}
      <div className="row wrap"><Button size="sm" disabled={!changed || !!busy} onClick={() => save(d)}><Check />Save</Button>{changed && <Button size="sm" variant="secondary" onClick={undo}>Undo</Button>}<Button size="sm" variant="secondary" disabled={changed || !!busy} onClick={() => act("check", async () => setFound(await send<CloudCheck>("POST", "cloud/check")))}>{busy === "check" ? "Asking AWS…" : "Check the connection"}</Button></div>
      {found && <div className="cloudSteps" role="status"><strong>{found.ready ? "Ready. Training pages now offer Run in the cloud." : "Not ready yet"}</strong>{found.steps.map(s => <div key={s.name} className={s.ok ? "ok" : "no"}>{s.ok ? <Check /> : <X />}<span><b>{s.name}</b> {s.text}</span></div>)}</div>}
      <details><summary>Set up AWS once</summary><ol className="steps2">
        <li><strong>Sign in</strong> Install the AWS command line, then run <code>aws login</code>. The lab uses that sign-in and never sees a key.</li>
        <li><strong>Make the storage and the role</strong> This creates private storage and a role that can reach nothing else. It starts no computer. <CopyButton size="xs" label="Copy the command" text={setup} /></li>
        <li><strong>Ask AWS for one computer</strong> New accounts may use none. Press Check the connection. It names the limit to ask for in Service Quotas.</li></ol></details></>}
  </>
}

/* The question before money is spent. */
export function CloudRun({ pipeline, jobs, experiment, onDone, onClose }: { pipeline: string; jobs: Record<string, unknown>[]; experiment: string; onDone: (most: number) => void; onClose: () => void }) {
  const [p, setPlan] = useState<CloudPlan>(), [error, setError] = useState("")
  useEffect(() => { send<CloudPlan>("POST", "cloud/plan", { experiment, pipeline, values: jobs[0] }).then(setPlan).catch(e => setError(say(e))) }, [])
  return <Dialog open onOpenChange={v => !v && onClose()}><DialogContent><DialogTitle>{jobs.length > 1 ? `Run ${jobs.length} jobs in the cloud?` : "Run this in the cloud?"}</DialogTitle>
    <DialogDescription>{p ? `${p.card} with ${p.memory} GB, in ${p.region}, for at most ${plural(p.hours, "hour")}${jobs.length > 1 ? " each" : ""}.` : "Working out the price and what would be sent."}</DialogDescription>
    <Problem text={error} />
    {p && <><p><strong>Costs at most {dollars(p.most * jobs.length)}.</strong> {dollars(p.price)} an hour{p.spot ? ", less on a spare computer" : ""}. You pay for the time it works. AWS adds a little for storage.</p>
      <div><h4>Sent to your AWS storage</h4><ul className="plainList">{p.sends.map(s => <li key={s.name}>{s.name}{s.bytes != null && ` (${size(s.bytes)})`}</li>)}</ul></div>
      {p.fetches.length > 0 && <p>AWS gets {p.fetches.join(" and ")} from Hugging Face, in the same version as yours.</p>}</>}
    <div className="row spread"><Button variant="secondary" onClick={onClose}>Cancel</Button><Button disabled={!p} onClick={() => { onClose(); onDone(p!.most) }}><CloudUpload />{p ? `Agree to at most ${dollars(p.most * jobs.length)}` : "Agree"}</Button></div></DialogContent></Dialog>
}
