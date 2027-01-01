/* "Running work": everything that was started in this experiment, what it is doing, and what came of it. */
import { useEffect, useState } from "react"
import { ArrowRight, CircleAlert, CircleCheck, Clock, Hammer, Layers3, LoaderCircle, MessageSquare, RotateCcw, ScrollText, Square } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { connected, follow } from "./news"
import { Curve } from "./Insight"
import { Confirm, Problem } from "./parts"
import { useLab } from "./session"
import { span, states, taskOf, type Manual } from "./manual"
import { get, live, plain, say, send, when, type Job } from "./types"

const learns = (j: Job) => ["lora", "qlora", "dora", "dpo", "full", "distill"].includes(j.pipeline)
const calm = (v: unknown) => v === true ? "on" : v === false || v === null || v === "" ? "" : Array.isArray(v) ? v.join(", ") : String(v)

/* Everything about one run: its settings in words, its learning curve and what the program wrote. */
function Inside({ job, close }: { job: Job; close: () => void }) {
  const { catalog } = useLab(), [log, setLog] = useState(""), p = catalog?.pipelines.find(x => x.id === job.pipeline)
  useEffect(() => {
    const read = () => { get<string>("jobs/" + job.id + "/log").then(setLog).catch(() => undefined) }
    read(); if (!live(job.status)) return
    const stop = follow(job.id, setLog), t = setInterval(() => { if (!connected()) read() }, 2000)
    return () => { stop(); clearInterval(t) }
  }, [job.id, job.status])
  const rows = Object.entries(job.values).map(([k, v]) => [p?.fields.find(f => f.name === k)?.label ?? k, calm(v)]).filter(([, v]) => v)
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>{job.name}: {String(job.values.out ?? job.values.model ?? "")}</DialogTitle>
    <DialogDescription>{states[job.status] ?? job.status}. Started {when(job.created)}{job.seconds != null && `, took ${span(job.seconds)}`}.</DialogDescription>
    <Problem text={job.error} />
    {p && <><h4>What it does</h4><ol className="plSteps">{p.steps.split(",").map(s => <li key={s}>{s.trim().replace(/^./, c => c.toUpperCase()).replace(/\.$/, "")}</li>)}</ol></>}
    {learns(job) && <><h4>How the learning went</h4><p className="small">The line shows how far the model is from the right answers. It should fall. When the line for the examples it does not learn from rises again, it has started to learn by heart.</p><Curve job={job} /></>}
    <h4>The settings it used</h4><div className="table"><table><tbody>{rows.map(([k, v]) => <tr key={k}><th scope="row">{k}</th><td>{v}</td></tr>)}</tbody></table></div>
    <h4>What the program wrote</h4><p className="small">This is the log. After an error, the last lines say why.</p><pre className="log" tabIndex={0}>{log || "Nothing yet"}</pre>
    <div className="row"><Button variant="secondary" onClick={close}>Close</Button></div></DialogContent></Dialog>
}

function Card({ job, manual, refresh, workOn }: { job: Job; manual: Manual; refresh: () => void; workOn: (id: string) => void }) {
  const { models, go, update, visualize, openPipeline } = useLab()
  const [open, setOpen] = useState(false), [asking, ask] = useState(false), [problem, setProblem] = useState("")
  const act = (method: string, path: string) => { setProblem(""); send(method, path).catch(e => setProblem(say(e))).finally(refresh) }
  const out = String(job.values.out ?? ""), made = job.status === "complete" && out ? models.find(m => m.id === out) : undefined
  const from = models.find(m => m.id === job.values.model), addOn = job.status === "complete" && !!out && from?.adapters.includes(out)
  const again = ["failed", "stopped", "skipped", "interrupted"].includes(job.status), Icon = job.status === "complete" ? CircleCheck : job.status === "running" ? LoaderCircle : live(job.status) ? Clock : CircleAlert
  return <li className={"plJob at-" + job.status}><div className="row spread wrap"><div className="row plJobName"><Icon className={job.status === "running" ? "spin" : ""} /><div><strong>{taskOf(manual, job.pipeline)?.name ?? job.name}</strong>
    <small>{from?.name ?? String(job.values.model ?? "")}{out && <> <ArrowRight aria-label="becomes" /> {made?.name ?? out}</>}</small></div></div><span className={"state " + job.status}>{states[job.status] ?? job.status}</span></div>
    {job.status === "running" && <div className="progress" role="progressbar" aria-label="Progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={job.progress == null ? undefined : Math.round(job.progress * 100)}><b className={job.progress == null ? "unknown" : ""} style={job.progress == null ? undefined : { width: job.progress * 100 + "%" }} /></div>}
    <p className="small">{job.status === "queued" ? "It starts when the work before it is finished." : job.status === "running" ? job.progress == null ? "It is running. This kind of work does not say how far it is." : `${Math.round(job.progress * 100)}% done.` : ""} Started {when(job.created)}{job.seconds != null && `, took ${span(job.seconds)}`}.{job.loss != null && ` Best validation loss ${job.loss.toFixed(3)}, where lower is better.`}{job.cloud != null && ` Runs on a rented computer, at most $${job.cloud.toFixed(2)}.`}{job.status === "running" && (job.quiet ?? 0) >= 300 && ` It has written nothing for ${Math.floor(job.quiet! / 60)} minutes.`}</p>
    {!!job.values.reason && <p className="small"><b>Why:</b> {String(job.values.reason)}</p>}
    {job.error && <p className="failed" role="alert">{job.error}</p>}<Problem text={problem} />
    <div className="row wrap">{made && <><Button size="sm" onClick={() => workOn(made.id)}><Hammer />Work on this model</Button>{made.readable && <Button size="sm" variant="secondary" onClick={() => visualize(made.id, true)}><Layers3 />See what changed</Button>}{made.can.includes("chat") && <Button size="sm" variant="secondary" onClick={() => { update({ targets: [plain(made)] }); go("Chat") }}><MessageSquare />Ask it something</Button>}</>}
      {addOn && from && <><Button size="sm" variant="secondary" onClick={() => { update({ targets: [{ ...plain(from), adapter: out }] }); go("Chat") }}><MessageSquare />Ask it with the add-on</Button><Button size="sm" variant="secondary" onClick={() => openPipeline("merge", { model: from.id, adapter: out })}><Hammer />Build the add-on into the model</Button></>}
      {live(job.status) && <Button size="sm" variant="secondary" disabled={job.status === "stopping"} onClick={() => ask(true)}><Square />Stop</Button>}
      {again && <Button size="sm" variant="secondary" onClick={() => act("POST", `jobs/${job.id}/again`)}><RotateCcw />Start again</Button>}
      <Button size="sm" variant="ghost" onClick={() => setOpen(true)}><ScrollText />Steps, settings and log</Button></div>
    {open && <Inside job={job} close={() => setOpen(false)} />}
    {asking && <Confirm title="Stop this work?" text="What it has done so far is thrown away. The model it started from does not change. You can start it again with the same settings." action="Stop it" onClose={() => ask(false)} onDone={() => act("DELETE", "jobs/" + job.id)} />}</li>
}

export function Work({ jobs, manual, refresh, workOn, setUp }: { jobs: Job[]; manual: Manual; refresh: () => void; workOn: (id: string) => void; setUp: () => void }) {
  const now = jobs.filter(j => live(j.status)).sort((a, b) => +(b.status === "running") - +(a.status === "running") || a.created.localeCompare(b.created)), bad = jobs.filter(j => ["failed", "interrupted", "skipped"].includes(j.status)), rest = jobs.filter(j => ["complete", "stopped"].includes(j.status))
  const part = (name: string, what: string, list: Job[]) => list.length > 0 && <section key={name}><h2>{name} <small>{list.length}</small></h2><p>{what}</p><ul className="plJobs">{list.map(j => <Card key={j.id} job={j} manual={manual} refresh={refresh} workOn={workOn} />)}</ul></section>
  return <>{!jobs.length && <section><h2>Nothing has been started yet</h2><p>When you start something under <b>Set up</b>, it appears here. You can watch it, stop it, read what it did, and open the model it made.</p><div><Button onClick={setUp}>Set something up</Button></div></section>}
    {part("Waiting and running", "One model job runs at a time, because each of them needs the whole graphics card. The others wait. You can leave this page while they run.", now)}
    {part("Did not finish", "Nothing was changed by these, and no half result was kept. Read the reason, correct it, and start again.", bad)}
    {part("Finished", "The results are in this experiment. Open one, or go on working on it.", rest)}</>
}
