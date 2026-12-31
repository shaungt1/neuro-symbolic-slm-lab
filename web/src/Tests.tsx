import { useEffect, useMemo, useState } from "react"
import { Check, ChevronRight, FileDown, GitCompareArrows, Play, Printer, RotateCcw, Save, Square, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { connected, follow } from "./news"
import { useLab, usePoll } from "./session"
import { CopyButton, Label, Problem, Tip, Toggles } from "./parts"
import { Curve } from "./Insight"
import { Markdown } from "./Markdown"
import { AllMeasures, BringIn, Judge, Progress, Topics, Trade, Verdict } from "./Scoring"
import { get, live, modelsOf, percent, plural, precision, purposeOf, say, send, when, type Comparison, type Job, type Rate, type Test, type View } from "./types"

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
const text = (v: unknown) => (typeof v === "string" ? v : JSON.stringify(v, null, 1))

/* Every combination of the chosen models and the chosen sets of capabilities. */
export function combinations(plans: string[], ids: string[]) {
  const sets: string[][] = []
  if (plans.includes("plain")) sets.push([])
  if (plans.includes("alone")) sets.push(...ids.map(i => [i]))
  if (plans.includes("ladder")) sets.push(...ids.map((_, n) => ids.slice(0, n + 1)))
  if (plans.includes("all") && ids.length) sets.push(ids)
  if (plans.includes("without") && ids.length > 1) sets.push(...ids.map(i => ids.filter(x => x !== i)))
  return [...new Map(sets.map(s => [[...s].sort().join(), s])).values()]
}

/* Exactly what pressing Start would do, before it is pressed: one line per run, in the order they
   are queued. Nothing here is an estimate; every number is counted from the runs themselves. */
function Plan({ jobs, view, models, questions }: { jobs: Record<string, unknown>[]; view: View; models: { id: string; name: string }[]; questions: number }) {
  if (!jobs.length) return <p className="quiet">Nothing to run yet. Choose at least one model above.</p>
  const named = (id: string) => models.find(m => m.id === id)?.name ?? view.controls.find(c => c.id === id)?.name ?? id
  const rows = jobs.map(j => j.values as { model: string; precision: string; techniques: string[] })
  return <fieldset className="stPicks"><legend>What will run</legend>
    <p><b>{plural(jobs.length, "run")}</b>{questions ? <> over the same {plural(questions, "question")}, <b>{jobs.length * questions} answers</b> in all</> : null}. They wait in a queue and carry on while you use other pages, and you can stop any of them.</p>
    <ol className="runList">{rows.map((r, i) => <li key={i}>
      <strong>{named(r.model)}</strong>{r.precision && r.precision !== "bf16" ? <span className="tag">{precision(r.precision)}</span> : null}
      <small>{!r.techniques.length ? "Plain — no capability. This is the baseline the others are measured against."
        : r.techniques.map(t => view.techniques.find(x => x.id === t)?.name ?? t).join(", ")}</small>
    </li>)}</ol></fieldset>
}

function Builder({ view, started }: { view: View; started: () => void }) {
  const { models, go } = useLab()
  const usable = modelsOf(view, models).filter(m => m.ready && m.can.includes("test"))
  const [set, setSet] = useState(view.sets.find(s => s.split !== "test")?.id ?? view.sets[0]?.id ?? "")
  const [picked, pick] = useState<Record<string, string>>({}), [plans, setPlans] = useState<string[]>(["plain"]), [caps, setCaps] = useState(view.techniques.map(t => t.id))
  const [control, setControl] = useState<string[]>([]), [more, setMore] = useState({ limit: 384, temperature: 0, seed: 42, label: "" }), [draft, allow] = useState(false), [error, setError] = useState("")
  const chosen = view.sets.find(s => s.id === set)
  const jobs = useMemo(() => {
    const out: Record<string, unknown>[] = control.map(c => ({ model: c, set, precision: "bf16", techniques: [] }))
    for (const [model, precision] of Object.entries(picked)) {
      const runs = view.techniques.filter(t => caps.includes(t.id) && (!t.runtime || (t.runtime === "gguf") === (precision === "gguf"))).map(t => t.id)
      for (const techniques of combinations(plans, runs)) out.push({ model, precision, set, techniques })
    }
    return out.map(v => ({ pipeline: "benchmark", values: { ...v, ...more, "allow-draft": draft } }))
  }, [picked, plans, caps, control, set, more, draft])
  /* A capability that needs one kind of model is left out of a run on the other kind. Saying so
     here stops a run quietly doing less than the choices above promise. */
  const left = useMemo(() => {
    const out = new Map<string, string>()
    for (const [, how] of Object.entries(picked))
      for (const t of view.techniques)
        if (caps.includes(t.id) && t.runtime && (t.runtime === "gguf") !== (how === "gguf"))
          out.set(t.name, t.runtime === "gguf" ? "needs a GGUF model" : "needs a PyTorch model")
    return [...out]
  }, [picked, caps, view.techniques])
  async function start() { setError(""); try { await send("POST", "jobs", { experiment: view.experiment.id, jobs }); started() } catch (e) { setError(say(e)) } }
  if (!view.sets.length) return <section><h3>New test</h3><p>This experiment has no question set yet. Add one on its Data tab.</p></section>
  return <section><h3>New test<Tip title="New test">Every model answers the same questions one at a time, with the same settings. Test the plain model first. Then add capabilities alone and together to see what each one changes. Tests wait in a queue and continue while you use other pages.</Tip></h3>
    <div className="fields"><Label text="Question set" tip="Practice questions are for while you build. The final test locks the plan the first time you open it, so that later changes are visible in the report."><select aria-label="Question set" value={set} onChange={e => setSet(e.target.value)}>{view.sets.map(s => <option key={s.id} value={s.id}>{s.name} — {purposeOf(s.split)}{s.count ? `, ${plural(s.count, "question")}` : ""}</option>)}</select></Label></div>
    {chosen?.split === "test" && !view.experiment.plan_lock && <p className="note">This is the final test. Starting it fixes the question, the expectation and the marking of this experiment. Later changes are shown in the report.</p>}
    <div><h4>Models</h4>{!usable.length && <p>No model of this experiment is ready. Choose one on its Models tab.</p>}<div className="toggles">{usable.map(m => <div className="row toggle" key={m.id}><label className="row"><input type="checkbox" checked={m.id in picked} onChange={e => pick(p => { const { [m.id]: _, ...rest } = p; return e.target.checked ? { ...rest, [m.id]: m.fixed ?? "bf16" } : rest })} /><span><strong>{m.name}</strong></span></label>
      {m.id in picked && !m.fixed && <select aria-label={"Precision of " + m.name} value={picked[m.id]} onChange={e => pick(p => ({ ...p, [m.id]: e.target.value }))}>{["bf16", "nf4", "int8"].map(k => <option key={k} value={k}>{precision(k)}</option>)}</select>}</div>)}
      {view.controls.map(c => <label className="row toggle" key={c.id}><input type="checkbox" checked={control.includes(c.id)} onChange={e => setControl(x => e.target.checked ? [...x, c.id] : x.filter(y => y !== c.id))} /><span><strong>{c.name}</strong><small>Ordinary software for comparison. If it scores as well as the model, the model is not needed for this task.</small></span></label>)}</div></div>
    {view.techniques.length > 0 && <>
      <fieldset className="stPicks"><legend>Which versions of the model to compare</legend>
        <p>Each one you choose is a separate run over the same questions. Comparing their scores is how you tell what a capability is doing.</p>
        <Toggles items={PLANS.map(([id, name, summary, help]) => ({ id, name, summary, help }))} value={plans} onChange={setPlans} /></fieldset>
      {plans.some(p => p !== "plain") && <fieldset className="stPicks"><legend>Capabilities these runs may use</legend>
        <p>{plural(caps.length, "capability")} of this experiment's {view.techniques.length}. The plain run never uses any of them.</p>
        <Toggles items={view.techniques} value={caps} onChange={setCaps} /></fieldset>}</>}
    <details><summary>Answer settings</summary><div className="fields"><Label text="Longest answer, in tokens" tip="An answer that is cut off counts as wrong, so set this above your longest right answer."><input type="number" min={1} max={8000} value={more.limit} onChange={e => setMore({ ...more, limit: +e.target.value })} /></Label><Label text="Temperature" tip="0 gives the same answer every time, which makes tests repeatable."><input type="number" min={0} max={2} step={.1} value={more.temperature} onChange={e => setMore({ ...more, temperature: +e.target.value })} /></Label><Label text="Seed"><input type="number" min={0} value={more.seed} onChange={e => setMore({ ...more, seed: +e.target.value })} /></Label><Label text="Label" tip="A short name that appears in front of these tests."><input value={more.label} onChange={e => setMore({ ...more, label: e.target.value })} /></Label></div></details>
    {chosen && !chosen.reviewed && <div className="stPick"><input id="draft" type="checkbox" checked={draft} onChange={e => allow(e.target.checked)} />
      <span><strong><label htmlFor="draft">Run before anyone has confirmed these answers</label></strong>
        <small>Nobody has said yet that the right answers in <b>{chosen.name}</b> are right, so any score from it is a draft and is labelled as one. To confirm the set instead, open it on the Data tab; it is one click.</small>
        <Button size="sm" variant="secondary" onClick={() => go("Experiment", "data")}>Go to the Data tab</Button></span></div>}
    {left.length > 0 && <p className="note">Left out of these runs, because of the model they need: {left.map(([name, why]) => `${name} (${why})`).join("; ")}.</p>}
    <Plan jobs={jobs} view={view} models={usable} questions={chosen?.count ?? 0} />
    <Problem text={error} /><div className="row"><Button disabled={!jobs.length || (!!chosen && !chosen.reviewed && !draft)} onClick={start}><Play />Start {plural(jobs.length, "test")}</Button></div></section>
}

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

/* The score with the range the true value probably lies in. Few questions give a wide range. */
function Score({ s }: { s: Test["summary"] }) {
  if (!s || s.accuracy == null) return <>—</>
  return <div className="score"><span><b>{percent(s.accuracy)}</b> {s.correct}/{s.graded}{s.ungraded > 0 && <em> · {s.ungraded} to grade</em>}</span>{s.range && <i title={`Likely between ${percent(s.range[0])} and ${percent(s.range[1])}`}><u style={{ left: s.range[0] * 100 + "%", width: Math.max(1, (s.range[1] - s.range[0]) * 100) + "%" }} /><b style={{ left: s.accuracy * 100 + "%" }} /></i>}</div>
}
const measures: Record<string, string> = { content: "Correct, ignoring format", valid: "Valid format", interpretation: "Request understood", decision: "Decision and reason", evidence: "Evidence", eligible_precision: "Eligible precision", eligible_recall: "Eligible recall", assisted_decision: "Decision when rules decide", wrong_blocked: "Wrong answers caught", correct_blocked: "Right answers blocked", pairs_change: "Pairs that should change", pairs_stable: "Pairs that should stay" }
const Bar = ({ name, r }: { name: string; r: Rate }) => <div className="bar"><span>{name}</span><i><b style={{ width: (r.rate ?? 0) * 100 + "%" }} /></i><code>{percent(r.rate)} · {r.hits}/{r.total}</code></div>

export function Tests({ view, build }: { view: View; build?: boolean }) {
  const key = view.experiment.id
  const [items, setItems] = useState<Test[]>(), [jobs, setJobs] = useState<Job[]>([])
  const [chosen, setChosen] = useState<string[]>([]), [report, setReport] = useState<Comparison>(), [detail, setDetail] = useState<Test>(), [error, setError] = useState("")
  const refresh = () => {
    get<Job[]>("jobs?experiment=" + key).then(j => setJobs(j.filter(x => x.pipeline === "benchmark"))).catch(() => undefined)
    get<Test[]>("tests?experiment=" + key).then(setItems).catch(e => setError(say(e)))
  }
  usePoll(refresh, 5000, [key], ["jobs", "experiments"])
  const attempt = async (work: () => Promise<void>) => { setError(""); try { await work() } catch (e) { setError(say(e)) } }
  const waiting = jobs.filter(j => live(j.status) || (j.status === "failed" && Date.now() - +new Date(j.created) < 3_600_000))
  if (detail) return <div className={build ? "page wide" : ""}><Answers test={detail} close={() => { setDetail(undefined); refresh() }} change={setDetail} /></div>
  return <div className={build ? "page wide" : ""}>{build && <><h1>Benchmarks</h1><p>Tests of {view.experiment.name} ({key}).</p><Builder view={view} started={refresh} /><BringIn view={view} done={refresh} /></>}
    {waiting.length > 0 && <section><h3>Waiting and running</h3>{waiting.map(j => <JobRow key={j.id} job={j} refresh={refresh} />)}</section>}
    <section><div className="row spread wrap"><h3>Results<Tip title="Results">The bar shows the range the true score probably lies in, with 95% confidence. When two ranges overlap a lot, the test cannot tell the models apart. Tick two or more tests to compare them. The first one you tick is the reference.</Tip></h3><div className="row">{!!items?.length && <Button size="sm" variant="secondary" asChild><a title="Every test with every measure, one row each. For Excel, a notebook or DuckDB." href={"/api/tests/export?experiment=" + key} download><FileDown />Table</a></Button>}<Button size="sm" disabled={chosen.length < 2} onClick={() => attempt(async () => setReport(await get<Comparison>("tests/compare?ids=" + chosen.join())))}><GitCompareArrows />Compare {chosen.length || ""}</Button></div></div><Problem text={error} />
      {items && !items.length ? <p>No tests yet.{!build && " Load this experiment and start one under Benchmarks."}</p> : <div className="table"><table><thead><tr><th /><th>Test</th><th>Questions</th><th>Capabilities</th><th>Right answers</th><th>F1<Tip title="Precision, recall and F1"><p><b>Precision:</b> of the times the model said something, how often it was right.</p><p><b>Recall:</b> of the times it should have said it, how often it did.</p><p><b>F1</b> combines both. Shown when answers are one of a few labels, as the average over all labels.</p></Tip></th><th>Speed</th><th>GPU</th><th /></tr></thead><tbody>{items?.map(t => { const s = t.summary; return <tr key={t.id}><td><input type="checkbox" aria-label={"Compare " + t.name} checked={chosen.includes(t.id)} onChange={() => setChosen(c => c.includes(t.id) ? c.filter(x => x !== t.id) : [...c, t.id])} /></td><td><strong>{t.name}</strong><small>{when(t.created)}{t.status !== "complete" && " · " + t.status}</small></td><td>{t.set_name ?? t.set}{t.draft_keys > 0 && <small>answers not checked</small>}</td><td>{(t.technique_names ?? t.techniques).join(", ") || "none"}</td><td><Score s={s} /></td><td>{percent(s?.classes?.macro_f1)}</td><td>{s?.performance ? s.performance.tokens_s_median + " tok/s" : "—"}</td><td>{s?.performance ? s.performance.peak_gpu_mb.toLocaleString() + " MiB" : "—"}</td><td><Button size="sm" variant="ghost" onClick={() => attempt(async () => setDetail(await get<Test>("tests/" + t.id)))}>Answers<ChevronRight /></Button></td></tr> })}</tbody></table></div>}</section>
    {items && <Progress tests={items} open={id => attempt(async () => setDetail(await get<Test>("tests/" + id)))} />}
    {report && <Compared report={report} close={() => setReport(undefined)} />}</div>
}

function Answers({ test, close, change }: { test: Test; close: () => void; change: (t: Test) => void }) {
  const [only, setOnly] = useState("all"), [by, setBy] = useState(() => { try { return localStorage.getItem("lab.grader") ?? "" } catch { return "" } }), [error, setError] = useState("")
  const s = test.summary, c = s?.classes, [rubric, choose] = useState("same_meaning"), whole = rubric === "same_meaning"
  const reload = () => { get<Test>("tests/" + test.id).then(change).catch(e => setError(say(e))) }
  async function grade(id: string, ok: boolean | null) {
    setError(""); try { localStorage.setItem("lab.grader", by) } catch { /* The name is only a convenience. */ }
    try { change(await send<Test>("PUT", `tests/${test.id}/grade`, { case: id, ok, by, ...(whole ? {} : { rubric }) })) } catch (e) { setError(say(e)) }
  }
  const rows = test.rows?.filter(r => only === "all" || (only === "wrong" ? r.score?.total === false : only === "right" ? r.score?.total : r.score?.total == null))
  return <><div className="row spread wrap"><div><h1>{test.name}</h1><p>{test.set_name ?? test.set} · {(test.technique_names ?? test.techniques).join(", ") || "plain model"} · {when(test.created)}</p></div><div className="row"><Button variant="secondary" asChild><a href={`/api/tests/${test.id}/export`} download><FileDown />Answers as a table</a></Button><Button variant="secondary" onClick={close}><X />Back to tests</Button></div></div><Problem text={error} />
    <section><h3>Scores<Tip title="Scores">Worked out again from the saved answers each time you open this page. A mark you give by hand counts over the automatic one, and both stay on record.</Tip></h3><Score s={s} />{s?.judge && <p className="small">{s.judge.name} marked {s.judge.marks} of these answers and called {s.judge.right} right.{s.judge.corrected && ` Corrected for the errors it made in its exam, that is about ${percent(s.judge.corrected.rate)} of them, likely ${percent(s.judge.corrected.range[0])} to ${percent(s.judge.corrected.range[1])}.`}</p>}<AllMeasures test={test} />{Object.entries(s?.quality ?? {}).filter(([k]) => k !== "fields").map(([k, r]) => "hits" in r && <Bar key={k} name={measures[k] ?? k} r={r as Rate} />)}
      {!!s?.quality.fields && <><h4>Each field of the answer</h4>{Object.entries(s.quality.fields as Record<string, Rate>).map(([k, r]) => <Bar key={k} name={k} r={r} />)}</>}
      {Object.keys(s?.groups ?? {}).length > 0 && <><h4>By topic</h4>{Object.entries(s!.groups!).map(([k, r]) => <Bar key={k} name={k} r={r} />)}</>}
      {c && <><h4>By label</h4><div className="table"><table><thead><tr><th>Right answer</th><th>Precision</th><th>Recall</th><th>F1</th><th>Questions</th></tr></thead><tbody>{c.labels.map(l => <tr key={l.label}><td>{l.label}</td><td>{percent(l.precision)}</td><td>{percent(l.recall)}</td><td>{percent(l.f1)}</td><td>{l.support}</td></tr>)}</tbody></table></div>
        <h4>What it said instead</h4><div className="table"><table className="matrix"><thead><tr><th>Right answer</th>{c.columns.map(x => <th key={x}>said {x}</th>)}</tr></thead><tbody>{c.labels.map((l, i) => <tr key={l.label}><td>{l.label}</td>{c.confusion[i].map((n, j) => <td key={j} className={n ? c.columns[j] === l.label ? "complete" : "failed" : "muted"}>{n}</td>)}</tr>)}</tbody></table></div></>}</section>
    <Judge test={test} rubric={rubric} choose={choose} changed={reload} />
    <section><div className="row spread wrap"><h3>Answers{!whole && <small className="muted">Your marks below are for the quality chosen above</small>}</h3><div className="row"><select aria-label="Show" value={only} onChange={e => setOnly(e.target.value)}><option value="all">All answers</option><option value="wrong">Wrong</option><option value="right">Right</option><option value="open">Not graded</option></select><input aria-label="Your name for grading" placeholder="Your name for grading" value={by} onChange={e => setBy(e.target.value)} /></div></div>
      {rows?.map(r => <div className="answer" key={r.id}><div className="row spread wrap"><small>{r.id}{r.grade && ` · graded by ${r.grade.by || "a person"}`}{r.scored_by === "judge" && " · marked by the judge"}</small><span className="row">{whole ? <b className={r.score?.total ? "complete" : r.score?.total === false ? "failed" : "note"}>{r.score?.total ? "Right" : r.score?.total === false ? "Wrong" : "Not graded"}</b> : <b className={r.people?.[rubric] ? "complete" : r.people?.[rubric] === false ? "failed" : "note"}>{r.people?.[rubric] ? "Passes" : r.people?.[rubric] === false ? "Fails" : "Not marked"}</b>}<Button size="icon-xs" variant="ghost" title={whole ? "Mark as right" : "Passes"} onClick={() => grade(r.id, true)} aria-label={whole ? "Mark as right" : "Passes"}><Check /></Button><Button size="icon-xs" variant="ghost" title={whole ? "Mark as wrong" : "Fails"} onClick={() => grade(r.id, false)} aria-label={whole ? "Mark as wrong" : "Fails"}><X /></Button>{(whole ? r.grade : r.people?.[rubric] != null) && <Button size="xs" variant="ghost" onClick={() => grade(r.id, null)}>Undo</Button>}</span></div>
        {r.prompt && <p className="asked">{r.prompt}</p>}<div className="sideBySide"><div><small>Model's answer</small><Markdown text={r.answer || "No answer"} /></div><div><small>Right answer</small>{r.expected == null ? <p>None stored. Decide yourself.</p> : <pre>{text(r.expected)}</pre>}</div></div>
        {r.repair && r.repair.tries.length > 1 && <details><summary>{r.repair.used ? "A check failed, and a later answer was better" : "A check failed, and trying again did not help"}</summary>{r.repair.tries.map((t, i) => <div key={i}><p className="small"><b>Try {i + 1}{i === r.repair!.used && ", used"}.</b> {t.failed.length ? "Failed: " + t.failed.join("; ") : "Every check passed"}</p><pre>{t.answer}</pre></div>)}</details>}
        {r.votes && <details><summary>{r.votes.top ? `${r.votes.top} of ${r.votes.of} answers agree` : `Chosen from ${r.votes.of} answers`}</summary>{r.votes.said.map(x => <p className="small" key={x.answer}><b>{x.times} ×</b> {x.answer}</p>)}{r.votes.answers.map((a, i) => <pre key={i}>{a}</pre>)}</details>}
        {r.why && <p className="small">{r.why}.</p>}{Object.entries(r.judges?.[rubric] ?? {}).map(([name, m]) => <p className="small" key={name}><b className={m.ok ? "complete" : m.ok === false ? "failed" : "note"}>{m.ok ? "Yes" : m.ok === false ? "No" : "Unsure"}</b> {name}: {m.why}</p>)}
        {r.error && <p className="failed">{r.error}</p>}{r.checks?.map(c => <p key={c.name} className="small"><b className={c.ok ? "complete" : "failed"}>{c.ok ? "Pass" : "Fail"}</b> {c.name}{!c.ok && c.detail && " · " + c.detail}</p>)}
        {r.messages && <details><summary>The exact prompt</summary><pre>{r.messages.map(m => `[${m.role}]\n${m.content}`).join("\n\n")}</pre></details>}</div>)}</section></>
}

function Compared({ report, close }: { report: Comparison; close: () => void }) {
  const [only, setOnly] = useState(true), [saved, setSaved] = useState(""), { view, setView } = useLab(), letters = report.runs.map((_, i) => "ABCDEFGHIJKL"[i])
  async function keep() { try { const name = `Comparison ${new Date().toLocaleString("sv").slice(0, 16).replace(":", "").replace(" ", " at ")}.md`; setView(await send<View>("POST", `experiments/${view!.experiment.id}/files`, { name, kind: "document", text: report.markdown })); setSaved(`Saved under Documents as ${name}.`) } catch (e) { setSaved(say(e)) } }
  const rows = report.cases.filter(c => !only || new Set(c.results).size > 1)
  return <section className="report"><div className="row spread noprint wrap"><h3>Comparison</h3><div className="row">{view && <Button size="sm" variant="secondary" onClick={keep}><Save />Save in the experiment</Button>}<CopyButton label="Copy as Markdown" text={report.markdown} /><Button size="sm" variant="secondary" onClick={() => window.print()}><Printer />Print or save PDF</Button><Button size="icon-sm" variant="ghost" title="Close report" onClick={close} aria-label="Close report"><X /></Button></div></div>
    {saved && <p className="complete">{saved}</p>}{report.warnings.map(w => <p className="note" key={w}>{w}</p>)}
    <div className="noprint">{report.runs.map((r, i) => <div className="compareRow" key={r.id}><span><b>{"ABCDEFGHIJKL"[i]}</b> {r.name}<small>{r.names?.join(", ") || "plain model"}</small></span><Score s={r.summary} /><small>{i ? <>{r.fixed.length} fixed, {r.lost.length} lost against A<Tip title="Is the difference real?">If both were equally good, a split at least this uneven would happen by chance {percent(r.chance)} of the time. Below about 5% is usually taken as a real difference.</Tip> · {r.chance != null && r.chance < .01 ? "chance under 1%" : "chance " + percent(r.chance)}</> : "Reference"}</small></div>)}</div>
    {report.runs.slice(1).map((r, i) => <Verdict key={report.runs[0].id + r.id} first={report.runs[0].id} second={r.id} letter={"ABCDEFGHIJKL"[i + 1]} />)}
    <div className="noprint"><Topics topics={report.topics} letters={letters} /><Trade runs={report.runs} letters={letters} /></div>
    <div className="noprint"><div className="row spread wrap"><h4>Answers side by side</h4><label className="row toggle"><input type="checkbox" checked={only} onChange={e => setOnly(e.target.checked)} />Only where they differ</label></div>
      {!rows.length && <p>They got the same questions right and wrong.</p>}<div className="table"><table className="answersTable"><thead><tr><th>Question</th><th>Right answer</th>{report.runs.map((r, i) => <th key={r.id} title={r.name}>{"ABCDEFGHIJKL"[i]}</th>)}</tr></thead><tbody>{rows.map(c => <tr key={c.id}><td>{c.prompt}<small>{c.id}</small></td><td>{c.expected ?? "—"}</td>{c.answers.map((a, i) => <td key={i}><b className={c.results[i] ? "complete" : c.results[i] === false ? "failed" : "note"}>{c.results[i] ? "Right" : c.results[i] === false ? "Wrong" : "Not graded"}</b><div className="clip">{a ?? "—"}</div></td>)}</tr>)}</tbody></table></div></div>
    <details><summary>Full report</summary><Markdown text={report.markdown} /></details><div className="printOnly"><Markdown text={report.markdown} /></div></section>
}
