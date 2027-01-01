/* Tests: ask a model a list of questions, count the right answers, and compare. Five pages: Set up, Running, Results, Compare,
   How it works. The Tests tab of an experiment shows the same results without the set up. */
import { useEffect, useState } from "react"
import { BookOpen, FlaskConical, GitCompareArrows, ListChecks, LoaderCircle, RotateCcw, Square } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Tabs as Pages, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { connected, follow } from "./news"
import { useLab, usePoll } from "./session"
import { Problem } from "./parts"
import { Curve } from "./Insight"
import { TestCompare } from "./TestCompare"
import { TestDetail } from "./TestDetail"
import { TestManual } from "./TestManual"
import { TestResults } from "./TestResults"
import { TestSetup } from "./TestSetup"
import { TestWork } from "./TestWork"
import { blank, useGuide, type Draft } from "./testing"
import { get, live, plural, say, send, when, type Job, type Test, type View } from "./types"
export { combinations } from "./testing"

export const PLANS = [
  ["plain", "Plain model", "Nothing added. This is what everything else is compared with.",
    "The model on its own, without any capability. Run this first. Without it you cannot say whether a change helped."],
  ["alone", "Each capability alone", "One test per capability, so you see what each one adds by itself.",
    "With three capabilities this runs three tests, each with only one of them switched on. A capability that scores no better than the plain model does not help by itself."],
  ["ladder", "Add them one by one", "Starts with the first and adds the next each time.",
    "With three capabilities: the first, then the first two, then all three. It shows where the score rises and where another one brings nothing more."],
  ["all", "All together", "Every capability on.",
    "One test with all of them at the same time. This is the full setup that you would use."],
  ["without", "All except one", "Shows which capability is missed when it is gone.",
    "With three capabilities this runs three tests, each with a different one switched off. If the score stays the same, you may not need that one."],
] as const
const trains = (j: Job) => ["lora", "qlora", "dora", "dpo", "full", "distill"].includes(j.pipeline)

export function JobRow({ job, refresh }: { job: Job; refresh: () => void }) {
  const [shown, show] = useState(false), [log, setLog] = useState(""), [problem, setProblem] = useState("")
  const act = (method: string, path: string) => { setProblem(""); send(method, path).catch(e => setProblem(say(e))).finally(refresh) }
  useEffect(() => {
    if (!shown) return
    const read = () => { get<string>("jobs/" + job.id + "/log").then(setLog).catch(() => undefined) }
    read(); if (!live(job.status)) return
    const stop = follow(job.id, setLog), t = setInterval(() => { if (!connected()) read() }, 2000)
    return () => { stop(); clearInterval(t) }
  }, [shown, job.id, job.status])
  const caps = job.values.techniques as string[] | undefined
  return <div className="job"><div className="row spread wrap"><span><strong>{job.name}</strong> {String(job.values.out ?? job.values.model ?? job.values.repo ?? job.values.catalog ?? "")}{!!caps?.length && <small> with {caps.join(", ")}</small>}</span><span className="row"><span className={"state " + job.status}>{job.status}</span>{live(job.status) && <Button size="xs" variant="outline" onClick={() => act("DELETE", "jobs/" + job.id)}><Square />Stop</Button>}{["failed", "stopped", "skipped", "interrupted"].includes(job.status) && <Button size="xs" variant="outline" title="Run it once more with the same settings" onClick={() => act("POST", `jobs/${job.id}/again`)}><RotateCcw />Start again</Button>}<Button variant="ghost" size="xs" onClick={() => show(!shown)}>{shown ? "Hide" : "Log"}</Button></span></div>
    {job.status === "running" && <div className="progress" role="progressbar" aria-valuenow={Math.round((job.progress ?? 0) * 100)}><b className={job.progress == null ? "unknown" : ""} style={job.progress == null ? undefined : { width: job.progress * 100 + "%" }} /></div>}
    <small>{when(job.created)}{job.seconds != null && " · " + job.seconds + " s"}{job.loss != null && " · best validation loss " + job.loss.toFixed(3)}{job.cloud != null && ` · in the cloud, at most $${job.cloud.toFixed(2)}`}{job.status === "running" && (job.quiet ?? 0) >= 300 && ` · nothing new in its log for ${Math.floor(job.quiet! / 60)} minutes`}</small><Problem text={problem} />{job.error && <p className="failed">{job.error}</p>}{shown && trains(job) && <Curve job={job} />}{shown && <pre className="log">{log || "No output yet"}</pre>}</div>
}

type Place = { tab: string; draft: Draft; open?: string; chosen: string[] }
const PAGES = [["setup", "Set up", FlaskConical], ["work", "Running", LoaderCircle], ["results", "Results", ListChecks], ["compare", "Compare", GitCompareArrows], ["manual", "How it works", BookOpen]] as const
/* Kept for this browser tab, so that a refresh or a visit to another page loses nothing. */
const fresh = (build?: boolean): Place => ({ tab: build ? "setup" : "results", draft: blank, chosen: [] })
const read = (name: string, build?: boolean): Place => { try { const p = JSON.parse(sessionStorage.getItem(name) ?? "{}"); return { ...fresh(build), ...p, draft: { ...blank, ...p.draft } } } catch { return fresh(build) } }

export function Tests({ view, build }: { view: View; build?: boolean }) {
  const key = view.experiment.id, name = (build ? "lab.tests." : "lab.tests.inside.") + key, { go } = useLab(), { guide, known, problem, waiting } = useGuide()
  const [place, setPlace] = useState<Place>(() => read(name, build)), [items, setItems] = useState<Test[]>(), [jobs, setJobs] = useState<Job[]>([]), [trouble, setTrouble] = useState(""), [said, tell] = useState("")
  const refresh = () => {
    get<Job[]>("jobs?experiment=" + key).then(j => setJobs(Array.isArray(j) ? j.filter(x => x.pipeline === "benchmark") : [])).catch(() => undefined)
    get<Test[]>("tests?experiment=" + key).then(t => { setItems(Array.isArray(t) ? t : []); setTrouble("") }).catch(e => setTrouble("The tests could not be read. " + say(e)))
  }
  usePoll(refresh, 5000, [key], ["jobs", "experiments"])
  useEffect(() => { try { sessionStorage.setItem(name, JSON.stringify(place)) } catch { /* Only the place is lost. */ } }, [place, name])
  const put = (part: Partial<Place>) => setPlace(old => ({ ...old, ...part })), show = (tab: string) => { tell(""); put({ tab }) }
  const active = jobs.filter(j => live(j.status)).length, open = (id: string) => { tell(""); put({ tab: "results", open: id }) }, setUp = () => build ? show("setup") : go("Tests")
  const started = (n = 1) => { refresh(); tell(`${plural(n, "test")} ${n === 1 ? "was" : "were"} added.`); put({ tab: "work", open: undefined }) }
  const pages = PAGES.filter(([id]) => build || id !== "setup")
  return <div className={build ? "page wide" : ""}>{build && <><h1>Tests</h1><p>Find out how good the models of {view.experiment.name} are, and whether a change made them better. A test asks a model a list of questions, compares each answer with the right answer, and counts.</p></>}
    {said && <p className="complete" role="status">{said}</p>}<Problem text={trouble} />
    <Pages value={place.tab} onValueChange={show} className="tabbed plPages"><TabsList aria-label="Parts of this page">{pages.map(([id, label, Icon]) => <TabsTrigger key={id} value={id}><Icon />{label}{id === "work" && active > 0 && <b className="plCount">{active}<span className="sr-only"> active</span></b>}</TabsTrigger>)}</TabsList>
      {build && <TabsContent value="setup">{waiting ? <p role="status">Reading the explanations…</p> : <TestSetup view={view} guide={guide} draft={place.draft} put={draft => put({ draft })} started={started} brought={() => { refresh(); show("results"); tell("The answers were marked. The test is in the list.") }} />}</TabsContent>}
      <TabsContent value="work"><TestWork jobs={jobs} view={view} refresh={refresh} setUp={setUp} results={() => show("results")} /></TabsContent>
      <TabsContent value="results">{place.open ? <TestDetail key={place.open} id={place.open} guide={guide} close={() => { put({ open: undefined }); refresh() }} compare={id => put({ tab: "compare", chosen: [id], open: undefined })} started={() => started()} /> :
        <TestResults tests={items} experiment={key} open={open} chosen={place.chosen.filter(Boolean)} choose={chosen => put({ chosen })} compare={() => show("compare")} setUp={setUp} refresh={refresh} started={() => started()} />}</TabsContent>
      <TabsContent value="compare">{items ? <TestCompare tests={items.filter(t => t.status !== "running")} ids={place.chosen} choose={chosen => put({ chosen })} open={open} setUp={setUp} /> : <p role="status">Reading the tests…</p>}</TabsContent>
      <TabsContent value="manual"><TestManual guide={guide} known={known} problem={problem} /></TabsContent></Pages></div>
}
