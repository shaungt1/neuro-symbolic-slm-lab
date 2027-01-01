/* "Running" of Tests: every question as it is asked and marked, and the tests that wait or did not finish. */
import { useEffect, useState } from "react"
import { Check, CircleAlert, CircleDashed, Clock, LoaderCircle, RotateCcw, ScrollText, Square, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { connected, follow } from "./news"
import { span, states } from "./manual"
import { Confirm, Problem } from "./parts"
import { useLab } from "./session"
import { get, live, precision, say, send, when, type Job, type View } from "./types"

type Line = { n: number; of: number; id: string; mark: "right" | "wrong" | "open"; seconds: number }
/* The program writes one line for each question. This reads them back. */
export function progressOf(log: string): Line[] {
  return [...log.matchAll(/^(\d+)\/(\d+) (.+?) (right|WRONG|to grade) ([\d.]+)s/gm)].map(m => ({ n: +m[1], of: +m[2], id: m[3], mark: m[4] === "right" ? "right" : m[4] === "WRONG" ? "wrong" : "open", seconds: +m[5] }))
}
const signs = { right: Check, wrong: X, open: CircleDashed }

function useLog(job: Job, on: boolean) {
  const [log, setLog] = useState("")
  useEffect(() => {
    if (!on) return
    const read = () => { get<string>("jobs/" + job.id + "/log").then(t => setLog(typeof t === "string" ? t : "")).catch(() => undefined) }
    read(); if (!live(job.status)) return
    const stop = follow(job.id, setLog), t = setInterval(() => { if (!connected()) read() }, 2000)
    return () => { stop(); clearInterval(t) }
  }, [job.id, job.status, on])
  return log
}

function Card({ job, view, refresh }: { job: Job; view: View; refresh: () => void }) {
  const { models } = useLab(), [open, setOpen] = useState(false), [asking, ask] = useState(false), [problem, setProblem] = useState("")
  const running = ["running", "stopping"].includes(job.status), log = useLog(job, running || open), lines = progressOf(log), last = lines.at(-1)
  const v = job.values as { model: string; set: string; techniques?: string[]; precision?: string; adapter?: string; label?: string }, m = models.find(x => x.id === v.model)
  const act = (method: string, path: string) => { setProblem(""); send(method, path).catch(e => setProblem(say(e))).finally(refresh) }
  const name = m?.name ?? view.controls.find(c => c.id === v.model)?.name ?? v.model, Icon = running ? LoaderCircle : live(job.status) ? Clock : CircleAlert
  const count = (k: Line["mark"]) => lines.filter(l => l.mark === k).length, pace = last ? lines.reduce((n, l) => n + l.seconds, 0) / lines.length : 0
  return <li className={"plJob at-" + job.status}><div className="row spread wrap"><div className="row plJobName"><Icon className={running ? "spin" : ""} /><div><strong>{v.label || name}</strong><small>{[v.label && name, !m?.fixed && v.precision && v.precision !== "bf16" && "loaded as " + precision(v.precision), v.adapter && "with the add-on " + v.adapter, v.techniques?.length ? "with " + v.techniques.map(t => view.techniques.find(x => x.id === t)?.name ?? t).join(", ") : "nothing added", "on " + (view.sets.find(s => s.id === v.set)?.name ?? v.set)].filter(Boolean).join(", ")}</small></div></div><span className={"state " + job.status}>{states[job.status] ?? job.status}</span></div>
    {job.status === "running" && <>{last ? <><div className="progress" role="progressbar" aria-label="Questions answered" aria-valuemin={0} aria-valuemax={last.of} aria-valuenow={last.n}><b style={{ width: 100 * last.n / last.of + "%" }} /></div>
      <p><b>Question {last.n} of {last.of}</b> is answered. So far {count("right")} right, {count("wrong")} wrong{count("open") > 0 && `, ${count("open")} to be marked`}. About {span(pace * (last.of - last.n))} to go.</p>
      <ul className="tsStrip" aria-hidden>{lines.slice(-120).map(l => { const S = signs[l.mark]; return <li key={l.n} className={"is-" + l.mark} title={`${l.id}, ${l.seconds} seconds`}><S /></li> })}</ul></> : <p role="status">The model is being loaded. The first question follows after that.</p>}</>}
    <p className="small">{job.status === "queued" && "It starts when the work before it is finished. "}Added {when(job.created)}{job.seconds != null && `, took ${span(job.seconds)}`}.{["failed", "interrupted", "stopped"].includes(job.status) && " If some questions were answered before it ended, they are kept under Results."}</p>
    {job.error && <p className="failed" role="alert">{job.error}</p>}<Problem text={problem} />
    <div className="row wrap">{live(job.status) && <Button size="sm" variant="secondary" disabled={job.status === "stopping"} onClick={() => ask(true)}><Square />Stop</Button>}{["failed", "stopped", "skipped", "interrupted"].includes(job.status) && <Button size="sm" variant="secondary" onClick={() => act("POST", `jobs/${job.id}/again`)}><RotateCcw />Start again</Button>}<Button size="sm" variant="ghost" onClick={() => setOpen(true)}><ScrollText />What the program wrote</Button></div>
    {open && <Dialog open onOpenChange={x => !x && setOpen(false)}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>{name}</DialogTitle><DialogDescription>One line for each question: its number, its name, the mark and the seconds it took. After an error, the last lines say why.</DialogDescription><pre className="log" tabIndex={0}>{log || "Nothing yet"}</pre><div className="row"><Button variant="secondary" onClick={() => setOpen(false)}>Close</Button></div></DialogContent></Dialog>}
    {asking && <Confirm title="Stop this test?" text="The answers it has so far are kept under Results and marked as stopped early. A test that stopped early cannot be compared fairly with a complete one." action="Stop it" onClose={() => ask(false)} onDone={() => act("DELETE", "jobs/" + job.id)} />}</li>
}

export function TestWork({ jobs, view, refresh, setUp, results }: { jobs: Job[]; view: View; refresh: () => void; setUp: () => void; results: () => void }) {
  const now = jobs.filter(j => live(j.status)).sort((a, b) => +(b.status === "running") - +(a.status === "running") || a.created.localeCompare(b.created)), bad = jobs.filter(j => ["failed", "interrupted", "skipped", "stopped"].includes(j.status)).slice(0, 20)
  return <>{!now.length && <section><h2>No test is running</h2><p>When you start a test, you can watch here how each question is asked and marked. Finished tests are under <b>Results</b>.</p><div className="row wrap"><Button onClick={setUp}>Set up a test</Button><Button variant="secondary" onClick={results}>Look at the results</Button></div></section>}
    {now.length > 0 && <section><h2>Running and waiting <small>{now.length}</small></h2><p>One test runs at a time, because each of them needs the whole graphics card. You can leave this page in the meantime.</p><ul className="plJobs">{now.map(j => <Card key={j.id} job={j} view={view} refresh={refresh} />)}</ul></section>}
    {bad.length > 0 && <section><h2>Did not finish <small>{bad.length}</small></h2><p>Read the reason, correct it, and start again with the same settings.</p><ul className="plJobs">{bad.map(j => <Card key={j.id} job={j} view={view} refresh={refresh} />)}</ul></section>}</>
}
