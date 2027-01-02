/* Ask a whole list of questions, compare every reply with its right answer, and compare the models with each other. */
import { useCallback, useEffect, useMemo, useRef, useState } from "react"
import { ArrowLeft, BookmarkCheck, BookmarkPlus, Check, CircleHelp, Download, FileUp, ListChecks, LoaderCircle, Play, SlidersHorizontal, Square, Trash2, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Textarea } from "@/components/ui/textarea"
import { Pick } from "./Pick"
import { listen } from "./news"
import { useKept, useLab, usePoll } from "./session"
import { Confirm,Label, Problem, Tip } from "./parts"
import { PLANS, combinations } from "./Tests"
import { display, enc, get, percent, plural, purposeOf, runtimeOf, say, send, upload, when, type BulkAnswer, type BulkRun } from "./types"

type Listed = { id: string; name: string; created: string; count: number; method: string; models: string[]; running?: boolean }
const roles = [
  ["prompt", "Question", "What the model is asked. This is the only column you need."], ["answer", "Right answer", "What a correct reply must contain or equal."],
  ["accept", "Also right", "Other answers that count as right. Separate them with a semicolon."], ["reject", "False answers", "Known wrong answers. A reply that gives one is marked as wrong, even if you compare by meaning."],
  ["intent", "Intent", "What the person wants, such as cancel, refund or question."], ["context", "Background", "Text the model reads before the question."], ["tolerance", "Tolerance", "How far a number may be off and still count as right."], ["id", "Name of the row", "Any short name or number. Otherwise the row number is used."],
] as const
const names: Record<string, string> = { contains: "Contains the answer", exact: "Exactly the answer", number: "Number", label: "One of a few answers", intent: "Intent", json: "JSON fields", meaning: "Same meaning", none: "No right answers" }
const signs = { right: Check, wrong: X, unclear: CircleHelp }
const show = (v: unknown) => v == null ? "" : typeof v === "string" ? v : JSON.stringify(v)

export function Bulk({ parameters, chooseModels }: { parameters: () => void; chooseModels: () => void }) {
  const { view, setView, models, settings, busy, online } = useLab(), key = view?.experiment.id ?? null
  const [run, setRun] = useState<BulkRun>(), [past, setPast] = useState<Listed[]>([]), [error, setError] = useState(""), [wait, setWait] = useState(false), [paste, setPaste] = useState(""), [over, setOver] = useState(false), [kept, setKept] = useState("")
  const [dropping, setDropping] = useState(false)
  const [first, setFirst] = useState(50), [plans, setPlans] = useState<string[]>(["plain"]), [progress, setProgress] = useState<[number, number]>(), [filter, setFilter] = useState("all"), [shown, setShown] = useState(50), [open, setOpen] = useState<string>()
  const input = useRef<HTMLInputElement>(null), last = useRef(0), asking = !!run?.running
  const list = useCallback(() => { get<Listed[]>("bulk" + (key ? "?experiment=" + key : "")).then(r => setPast(Array.isArray(r) ? r : [])).catch(() => undefined) }, [key])
  /* Which list is open is kept, so a refresh comes back to it. A list that was made from a chat is opened the same way. */
  const [at, setAt] = useKept("chat.list." + (key ?? "none"), "")
  const act = async (work: () => Promise<BulkRun | void>) => { setError(""); setWait(true); try { const r = await work(); if (r) { setRun(r); setAt(r.id) } } catch (e) { setError(say(e)) } finally { setWait(false) } }
  const add = (name: string, data: Blob) => act(() => upload<BulkRun>(`bulk?name=${enc(name)}${key ? "&experiment=" + key : ""}`, data))
  const reload = (id: string) => get<BulkRun>("bulk/" + id).then(r => { setRun(old => old?.id === id ? r : old); setProgress(r.running ? [r.running.done, r.running.total] : undefined); if (r.error) setError(r.error) }).catch(e => setError(say(e)))
  // The lab asks in the background, so leaving or reloading the page stops nothing.
  const id = run?.id
  useEffect(() => {
    if (!at || at === id) return
    get<BulkRun>("bulk/" + at).then(r => { setError(""); setRun(r); setProgress(r.running ? [r.running.done, r.running.total] : undefined) }).catch(() => setAt(""))
  }, [at])
  useEffect(() => id ? listen(n => {
    if (n.type !== "bulk" || n.key !== id) return
    if (!n.running) { last.current = 0; reload(id); return list() }
    setProgress([+n.done!, +n.total!])
    if (Date.now() - last.current > 1200) { last.current = Date.now(); reload(id) }  // The lab counts, so the page never disagrees with the export.
  }) : undefined, [id, list])
  usePoll(() => { if (!id) list(); else if (asking) reload(id) }, 3000, [id, asking], ["line", ...id ? [] : ["bulk"]])
  const change = (part: Partial<BulkRun>) => act(() => { const { name, columns, method, labels, tolerance, control } = { ...run!, ...part }; return send<BulkRun>("PUT", "bulk/" + run!.id, { name, columns, method, labels: part.columns || part.method ? [] : labels, tolerance, control }) })
  const mark = (a: BulkAnswer, result: string | null) => act(() => send<BulkRun>("PUT", `bulk/${run!.id}/mark`, { run: a.run, row: a.row, result }))

  const usable = (view?.techniques ?? []).filter(t => t.stage !== "evaluation" && (!t.runtime || settings.targets.every(x => runtimeOf(x) === t.runtime)))
  const variants = usable.length && !view?.scopes.length ? combinations(plans, usable.map(t => t.id)) : [[]], count = Math.min(first || Infinity, run?.rows.length ?? 0), total = count * settings.targets.length * variants.length
  const start = () => act(async () => {
    await send("POST", `bulk/${run!.id}/run`, { op: "bulk", bulk: run!.id, experiment: key, targets: settings.targets, variants, first: first || null, system: settings.system, temperature: settings.temperature, seed: settings.seed, limit: settings.limit, top_p: settings.top_p, top_k: settings.top_k, min_p: settings.min_p, repetition_penalty: settings.repetition_penalty, stop: settings.stop })
    await reload(run!.id)
  })
  const halt = () => act(async () => { await send("DELETE", `bulk/${run!.id}/run`) })
  const found = useMemo(() => new Map(run?.answers.map(a => [a.run + "/" + a.row, a])), [run])
  const rows = useMemo(() => (run?.rows ?? []).filter(r => {
    if (filter === "all") return true
    const mine = run!.runs.map(x => found.get(x.id + "/" + r.id)), control = found.get(run!.control + "/" + r.id)
    if (filter === "changed") return mine.some(a => a && control && (a.result !== control.result || (run!.method === "none" && a.answer.trim() !== control.answer.trim())))
    return mine.some(a => a?.result === filter)
  }), [run, filter, found])
  const label = (r: BulkRun["runs"][0]) => display(r.target, models) + (r.techniques.length ? " + " + r.techniques.map(t => usable.find(u => u.id === t)?.name ?? t).join(", ") : "")

  if (!run) return <div className="bulk"><h1>Ask a whole list of questions</h1><h2 className="sr-only">Give your questions</h2><p>Give a table to one model or several. Every reply is compared with the right answer in your table, and the models are compared with each other.</p><Problem text={error} />
    <button type="button" className={"drop" + (over ? " over" : "")} disabled={wait || !online} onClick={() => input.current?.click()} onDragOver={e => { e.preventDefault(); setOver(true) }} onDragLeave={() => setOver(false)} onDrop={e => { e.preventDefault(); setOver(false); const f = e.dataTransfer.files[0]; if (f) add(f.name, f) }}>{wait ? <LoaderCircle className="spin" /> : <FileUp />}<span>Drop a table here, or choose one</span><small>Excel, CSV, TSV, JSON, JSONL or YAML. Up to 5,000 questions.</small></button>
    <input ref={input} type="file" hidden aria-label="Choose a table" accept=".csv,.tsv,.xlsx,.json,.jsonl,.yaml,.yml" onChange={e => { const f = e.target.files?.[0]; if (f) add(f.name, f); e.target.value = "" }} />
    <div className="bulkWays"><section><h3>Or type them</h3><p className="small">One question on each line. Put the right answer behind a | sign if you have one.</p><Textarea aria-label="Questions" value={paste} onChange={e => setPaste(e.target.value)} placeholder={"What is the capital of France? | Paris"} />
      <div><Button size="sm" variant="secondary" disabled={!paste.trim() || wait} onClick={() => { const lines = paste.split("\n").filter(l => l.trim()).map(l => { const [prompt, answer] = l.split("|").map(x => x.trim()); return JSON.stringify(answer ? { prompt, answer } : { prompt }) }); add("typed.jsonl", new Blob([lines.join("\n")])).then(() => setPaste("")) }}>Use these</Button></div></section>
      <section><h3>What the table can hold<Tip title="Columns">The lab recognises usual column names, such as question and expected answer. You check this before anything is asked.</Tip></h3>{roles.slice(0, 7).map(([id, name, what]) => <div className="roleRow" key={id}><strong>{name}</strong><span>{what}</span></div>)}</section></div>
    {!!view?.sets.length && <section><h3>Question sets of this experiment</h3>{view.sets.map(s => <div className="fileRow" key={s.id}><div><strong>{s.name}</strong><small>{purposeOf(s.split)}{s.count ? ` · ${plural(s.count, "question")}` : ""}</small></div><Button size="sm" variant="secondary" disabled={wait || s.split === "test" || !!view.scopes.length} title={s.split === "test" ? "The final test stays closed until you run it once on the Tests page" : view.scopes.length ? "These questions need records of people. Run them on the Tests page" : ""} onClick={() => act(() => send<BulkRun>("POST", "bulk/set", { experiment: key, set: s.id }))}>Use</Button></div>)}</section>}
    {past.length > 0 && <section><h3>Earlier lists</h3>{past.map(p => <div className="fileRow" key={p.id}><button onClick={() => act(async () => { const r = await get<BulkRun>("bulk/" + p.id); if (r.running) setProgress([r.running.done, r.running.total]); return r })}><strong>{p.name}</strong><small>{when(p.created)} · {plural(p.count, "question")} · {p.models.length ? plural(p.models.length, "run") : "not asked yet"}</small>{p.running && <span className="chip"><LoaderCircle className="spin" />being asked now</span>}</button></div>)}</section>}</div>

  const locked = run.answers.length > 0
  return <div className="bulk"><div className="row spread wrap"><div className="row"><Button size="icon-sm" variant="ghost" title="All lists" onClick={() => { setRun(undefined); setAt(""); setProgress(undefined); setError(""); list() }} aria-label="All lists"><ArrowLeft /></Button><h2>{run.name}</h2><span className="chip">{plural(run.rows.length, "question")}</span></div>
    {dropping && <Confirm title={`Delete ${run.name}?`} text={`${plural(run.answers.length, "answer")} go with it. This cannot be undone.`} action="Delete"
      onClose={() => setDropping(false)} onDone={() => { setDropping(false); act(async () => { await send("DELETE", "bulk/" + run.id); setRun(undefined); setAt(""); list() }) }} />}
    <div className="row">{view && !view.scopes.length && (kept === run.id ? <span className="chip on"><BookmarkCheck />Question set of {view.experiment.id}</span> : <Button size="sm" variant="ghost" disabled={wait} title={`Adds these questions to ${view.experiment.name}, so you can run scored tests with them`} onClick={() => act(async () => { await send("POST", `bulk/${run.id}/keep`, { experiment: view.experiment.id }); setKept(run.id); setView(await get("experiments/" + view.experiment.id)) })}><BookmarkPlus />Keep as a question set</Button>)}<Button size="sm" variant="ghost" asChild><a href={`/api/bulk/${run.id}/export`} download><Download />Excel table</a></Button><Button size="sm" variant="ghost" asChild><a href={`/api/bulk/${run.id}/export?form=jsonl`} download>JSONL</a></Button><Button size="icon-sm" variant="ghost" title="Delete this list and its answers" disabled={asking} onClick={() => setDropping(true)} aria-label="Delete this list and its answers"><Trash2 /></Button></div></div>{error && <div className="stay"><Problem text={error} /></div>}
    <section><details open={!locked}><summary><strong>1. What the table means</strong></summary><div className="stack"><div className="fields">{roles.map(([id, name, what]) => <Label key={id} text={name} tip={what}><Pick aria-label={name} disabled={asking || (locked && ["prompt", "context", "id"].includes(id))} value={run.columns[id] ?? ""} onChange={e => change({ columns: { ...run.columns, [id]: e.target.value } })}><option value="">Not in the table</option>{run.heads.map(h => <option key={h}>{h}</option>)}</Pick></Label>)}</div>
      <h4>When is a reply right?</h4><div className="options">{Object.entries(run.methods).map(([id, text]) => <button key={id} className={run.method === id ? "on" : ""} disabled={asking} onClick={() => change({ method: id })}><strong>{names[id] ?? id}</strong><span>{text}</span></button>)}</div>
      {["label", "intent"].includes(run.method) && <Label text="Allowed answers" tip="Taken from your table. The reply must name exactly one of them. Tell the model about them in the system prompt."><input key={run.labels.join()} aria-label="Allowed answers" defaultValue={run.labels.join(", ")} onBlur={e => change({ labels: e.target.value.split(",").map(x => x.trim()).filter(Boolean) })} /></Label>}
      {run.method === "number" && !run.columns.tolerance && <div className="fields"><Label text="How far a number may be off"><input type="number" min={0} step="any" defaultValue={run.tolerance} onBlur={e => change({ tolerance: +e.target.value || 0 })} /></Label></div>}
      {locked && <p className="small">Changing how replies are marked marks the existing ones again. No model is asked again, and your own decisions stay.</p>}</div></details></section>
    <section><h3>2. Who answers</h3><div className="row wrap">{settings.targets.map((t, i) => <span className="chip" key={i}>{display(t, models)}{i === 0 && settings.targets.length > 1 && !run.runs.length && <em>control</em>}</span>)}<Button size="sm" variant="ghost" onClick={chooseModels}>Change or add models</Button><Button size="sm" variant="ghost" onClick={parameters}><SlidersHorizontal />Parameters</Button></div>
      {usable.length > 0 && !view?.scopes.length && <div><h4>Capabilities of {view!.experiment.name}<Tip title="Testing capabilities">Compare the plain model with each capability alone to see what each one adds.</Tip></h4><div className="chips">{PLANS.map(([id, name, what]) => <button key={id} title={what} aria-pressed={plans.includes(id)} className={"chip pick" + (plans.includes(id) ? " on" : "")} onClick={() => setPlans(plans.includes(id) ? plans.filter(p => p !== id) : [...plans, id])}>{name}</button>)}</div></div>}
      <div className="row wrap"><Label text="Questions to ask"><Pick value={first} onChange={e => setFirst(+e.target.value)}>{[5, 10, 25, 50, 100, 250, 500, 1000].filter(n => n < run.rows.length).map(n => <option key={n} value={n}>The first {n}</option>)}<option value={run.rows.length <= first ? first : 0}>All {run.rows.length}</option></Pick></Label>
        {asking ? <Button variant="outline" onClick={halt}><Square />Stop</Button> : <Button disabled={busy || wait || !online || !total} onClick={start}><Play />Ask {plural(total, "question")}</Button>}</div>
      {progress && <div><div className="row spread small"><span>{progress[0]} of {progress[1]} answered</span><span>You can leave this page, or stop and continue later</span></div><div className="progress"><b className={progress[0] ? "" : "unknown"} style={progress[0] ? { width: 100 * progress[0] / (progress[1] || 1) + "%" } : undefined} /></div></div>}</section>
    {run.answers.length > 0 && <><section><h3>3. Result</h3><div className="scoreCards">{run.runs.map(r => { const s = run.summary.find(x => x.id === r.id)!; return <div key={r.id} className={"scoreCard" + (r.id === run.control ? " on" : "")}><div className="row spread"><strong>{label(r)}</strong><label className="row small"><input type="radio" name="control" checked={r.id === run.control} disabled={asking} onChange={() => change({ control: r.id })} />control</label></div>
      {run.method === "none" ? <b>{s.answered + (s.answered === 1 ? " reply" : " replies")}</b> : <><b>{s.accuracy == null ? "—" : percent(s.accuracy)}<small>{s.right} right · {s.wrong} wrong{s.unclear ? ` · ${s.unclear} to decide` : ""}</small></b>{s.range && <small>Likely between {percent(s.range[0])} and {percent(s.range[1])}</small>}</>}
      <small>{s.tokens_s ? `${s.tokens_s} tokens per second · ` : ""}{(s.ms / 1000).toFixed(1)} s per reply{s.failed ? ` · ${s.failed} failed` : ""}{s.cut ? ` · ${s.cut} cut off` : ""}{s.checks.total ? ` · own checks passed ${s.checks.hits} of ${s.checks.total}` : ""}</small>
      {s.versus && <p className="small"><strong className={s.versus.verdict.startsWith("Better") ? "complete" : s.versus.verdict.startsWith("Worse") ? "failed" : ""}>{run.method === "none" ? `The same text in ${s.versus.same_text.hits} of ${s.versus.same_text.total}` : s.versus.verdict}</strong>{run.method !== "none" && s.versus.pairs > 0 && `. ${s.versus.fixed} fixed, ${s.versus.lost} lost.`}</p>}
      {s.classes && s.classes.labels.length > 1 && <details><summary>By answer</summary><table><thead><tr><th>Answer</th><th>Precision</th><th>Recall</th><th>F1</th><th>Asked</th></tr></thead><tbody>{s.classes.labels.map(c => <tr key={c.label}><td>{c.label}</td><td>{percent(c.precision)}</td><td>{percent(c.recall)}</td><td>{percent(c.f1)}</td><td>{c.support}</td></tr>)}</tbody></table></details>}</div> })}</div></section>
      <section><div className="row spread wrap"><h3>Every reply</h3><div className="segmented">{[["all", "All"], ["wrong", "Wrong"], ["unclear", "To decide"], ["changed", "Differs from control"]].map(([id, n]) => <button key={id} className={filter === id ? "on" : ""} onClick={() => { setFilter(id); setShown(50) }}>{n}</button>)}</div></div>
        <div className="table"><table className="answersTable"><thead><tr><th>Question</th><th>Right answer</th>{run.runs.map(r => <th key={r.id}>{label(r)}</th>)}</tr></thead><tbody>{rows.slice(0, shown).map(r => <tr key={r.id}><td><small>{r.id}</small><div className="clip">{r.prompt}</div></td><td><div className="clip">{run.method === "intent" ? r.intent : show(r.answer)}</div>{r.reject.length > 0 && <small>Not: {r.reject.join(", ")}</small>}</td>{run.runs.map(x => { const a = found.get(x.id + "/" + r.id), id = x.id + "/" + r.id; if (!a) return <td key={x.id} className="muted">—</td>; const Sign = signs[a.result]; return <td key={x.id}><button className={"sign " + a.result} title={a.why} onClick={() => setOpen(open === id ? undefined : id)}><Sign />{a.status !== "complete" ? "failed" : a.result === "unclear" ? run.method === "none" ? "reply" : "to decide" : a.result}{a.scored_by === "you" && " · you"}</button><div className="clip">{a.answer || a.why}</div>
          {open === id && <div className="stack decide"><small>{a.why}</small><div className="row">{(["right", "wrong"] as const).map(k => <Button key={k} size="xs" variant={a.result === k ? "default" : "outline"} disabled={wait} onClick={() => mark(a, k)}>{k}</Button>)}{a.scored_by === "you" && <Button size="xs" variant="ghost" disabled={wait} onClick={() => mark(a, null)}>Let the lab decide</Button>}</div></div>}</td> })}</tr>)}</tbody></table></div>
        {!rows.length && <p>Nothing here.</p>}{rows.length > shown && <Button variant="secondary" onClick={() => setShown(shown + 100)}>Show more ({rows.length - shown} left)</Button>}</section></>}
    {!run.answers.length && <section><h3><ListChecks />The first questions</h3><div className="table"><table><thead><tr><th>Question</th><th>Right answer</th>{run.columns.reject && <th>False answers</th>}{run.columns.intent && <th>Intent</th>}</tr></thead><tbody>{run.rows.slice(0, 5).map(r => <tr key={r.id}><td>{r.prompt}</td><td>{show(r.answer)}</td>{run.columns.reject && <td>{r.reject.join(", ")}</td>}{run.columns.intent && <td>{r.intent}</td>}</tr>)}</tbody></table></div></section>}</div>
}
