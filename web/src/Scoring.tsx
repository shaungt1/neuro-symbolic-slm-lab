import { useEffect, useMemo, useRef, useState, type ReactNode } from "react"
import { BookCheck, Check, CircleDashed, FileDown, FileUp, Gavel, Minus, Play, Square, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Textarea } from "@/components/ui/textarea"
import { Pick } from "./Pick"
import { useLab } from "./session"
import { Confirm, CopyButton, Label, Problem, Tip } from "./parts"
import { enc, get, percent, plural, purposeOf, say, send, when, type Rate, type Test, type View } from "./types"

type Target = { kind: "improve" | "protect"; measure: string; name: string; state: "met" | "missed" | "open"; unit: "points" | "share"; before: number | null; after: number | null; change?: number | null; range?: [number, number] | null; limit: number; questions?: number | null; why: string }
export type Judged = { method: string | null; name: string | null; result: "supported" | "rejected" | "open" | null; text: string; changes: string[]; notes: string[]; targets: Target[]; can_record: boolean; blocked: string[] }
/* `answers` is the question this measure answers, in plain words, as its library card states it.
   `by` says who produced the number: code, an AI judge, or a person. */
type Measured = { id: string; name: string; group: string; better: string; unit: string; shape: string; caution: string; answers: string; by: string; value: number; total: number; hits?: number; range?: [number, number] }
const MADE_BY: Record<string, string> = { code: "by code", judge: "by an AI judge", person: "by a person" }
type Goal = { measure: string; target: number; value: number; range: [number, number]; state: "met" | "missed" | "open" } | null

const words = { met: "Met", missed: "Missed", open: "Not clear yet" }
const Mark = ({ state }: { state: Target["state"] }) => <span className={"mark " + state}>{state === "met" ? <Check /> : state === "missed" ? <X /> : <CircleDashed />}{words[state]}</span>
const signed = (x: number, unit: string) => (x > 0 ? "+" : x < 0 ? "−" : "") + Math.abs(x * 100).toFixed(Math.abs(x) < .1 ? 1 : 0).replace(/\.0$/, "") + (unit === "share" ? "%" : " points")
const number = (m: { value: number; unit: string; shape: string }) => m.shape === "number" ? m.value.toLocaleString(undefined, { maximumFractionDigits: 2 }) + (m.unit ? " " + m.unit : "") : m.shape === "score" ? m.value.toFixed(2) : percent(m.value)

/* The change of one measure with its likely range, on a line. The dashed line is what the card asks for. */
function RangeLine({ t }: { t: Target }) {
  if (t.change == null) return <span className="muted small">{t.why || (t.after == null ? "Not measured" : percent(t.after) + ", at most " + percent(t.limit))}</span>
  const edge = t.range ?? [t.change, t.change], most = Math.max(.02, ...[...edge, t.limit, t.change].map(Math.abs)) * 1.12, x = (v: number) => 50 + 50 * v / most
  const say = `${signed(t.change, t.unit)}. Likely between ${signed(edge[0], t.unit)} and ${signed(edge[1], t.unit)}. Needed: ${t.limit < 0 ? "not worse than " : "at least "}${signed(t.limit, t.unit)}.`
  return <div className="rangeLine" title={say} role="img" aria-label={say}><i className="zero" /><u style={{ left: x(edge[0]) + "%", width: Math.max(.8, x(edge[1]) - x(edge[0])) + "%" }} /><i className="limit" style={{ left: x(t.limit) + "%" }} /><b style={{ left: x(t.change) + "%" }} /></div>
}

export function Verdict({ first, second, letter }: { first: string; second: string; letter: string }) {
  const { view } = useLab()
  const [v, set] = useState<Judged>(), [method, choose] = useState(""), [cards, setCards] = useState<{ id: string; name: string }[]>([]), [error, setError] = useState(""), [saved, setSaved] = useState("")
  useEffect(() => { get<Judged>(`tests/verdict?first=${first}&second=${second}${method ? "&method=" + enc(method) : ""}`).then(x => { set(x); setError("") }).catch(e => setError(say(e))) }, [first, second, method])
  useEffect(() => { get<{ methods: { id: string; name: string; targets: unknown[] }[] }>("library" + (view ? "?experiment=" + view.experiment.id : "")).then(d => setCards(d.methods.filter(m => m.targets.length))).catch(() => undefined) }, [])
  if (!v) return <Problem text={error} />
  async function record() { setError(""); try { const c = await send<{ name: string; status: string }>("POST", "tests/verdict", { first, second, method: v!.method }); setSaved(`Written on the card ${c.name}. Its status is now ${c.status}.`) } catch (e) { setError(say(e)) } }
  return <div className="verdict"><div className="row spread wrap"><h4>Did {letter} work?<Tip title="How this is decided"><p>The targets come from a card in the library. They were written before this test.</p><p><b>Supported:</b> every target holds, even at the unlucky end of its likely range.</p><p><b>Rejected:</b> at least one target clearly failed.</p><p><b>Not enough evidence:</b> anything else.</p><p>This says something about this model and these questions only.</p></Tip></h4>
      <Pick aria-label={"Method to judge " + letter + " by"} value={method || v.method || ""} onChange={e => { setSaved(""); choose(e.target.value) }}><option value="">Choose what you tried…</option>{cards.map(c => <option key={c.id} value={c.id}>{c.name}</option>)}</Pick></div>
    <p className="small">Changed: {v.changes.join(", ") || "nothing"}.</p>
    {v.result ? <p className={"outcome " + v.result}>{v.result === "supported" ? <Check /> : v.result === "rejected" ? <X /> : <Minus />}{v.text}.</p> : <p>{v.text}.</p>}
    {v.targets.length > 0 && <div className="table"><table><thead><tr><th>Target</th><th>Before</th><th>After</th><th className="wideCell">Change and likely range<Tip title="Reading the line">The dot is the measured change, the bar is where the true change probably lies (95%). Right of the middle is better. The dashed line is what the card asks for. The whole bar has to be right of it.</Tip></th><th /></tr></thead><tbody>{v.targets.map(t => <tr key={t.kind + t.measure}><td>{t.name}<small>{t.kind === "improve" ? "better by at least " : t.change == null && t.limit > 0 ? "at most " : "worse by at most "}{signed(Math.abs(t.limit), t.unit).replace("+", "")}</small></td><td>{t.before == null ? "—" : t.unit === "share" ? t.before.toLocaleString(undefined, { maximumFractionDigits: 1 }) : percent(t.before)}</td><td>{t.after == null ? "—" : t.unit === "share" ? t.after.toLocaleString(undefined, { maximumFractionDigits: 1 }) : percent(t.after)}</td><td><RangeLine t={t} />{t.change != null && <small>{signed(t.change, t.unit)}{t.range ? `, likely ${signed(t.range[0], t.unit)} to ${signed(t.range[1], t.unit)}` : ". " + t.why}</small>}</td><td><Mark state={t.state} /></td></tr>)}</tbody></table></div>}
    {v.notes.map(n => <p className="note" key={n}>{n}.</p>)}<Problem text={error} />
    {saved ? <p className="complete">{saved}</p> : v.result && <div className="row wrap"><Button size="sm" variant="secondary" disabled={!v.can_record} onClick={record}><BookCheck />Write this on the library card</Button>{!v.can_record && <span className="small muted">{v.blocked[0]}.</span>}</div>}</div>
}

export function AllMeasures({ test, flat }: { test: Test; flat?: boolean }) {
  const [data, set] = useState<{ measures: Measured[]; goal: Goal }>(), [open, show] = useState(false), [error, setError] = useState("")
  useEffect(() => { get<{ measures: Measured[]; goal: Goal }>(`tests/${test.id}/measures`).then(set).catch(e => setError(say(e))) }, [test])
  const g = data?.goal, groups = [...new Set(data?.measures.map(m => m.group))]
  return <>{g && <p className="row wrap"><Mark state={g.state} /><span>Target of this experiment: {data!.measures.find(m => m.id === g.measure)?.name ?? g.measure} of at least {percent(g.target)}. Measured {percent(g.value)}, likely between {percent(g.range[0])} and {percent(g.range[1])}.</span></p>}<Problem text={error} />
    {data && <Fold flat={flat} open={open} show={show} name={`What this test measured, in full (${data.measures.length} measures)`}>
      {(open || flat) && <><p className="quiet">Each one answers a different question about the same answers. "Likely" is the range the true value is probably in, given how many answers there were.</p>
        {groups.map(name => <div key={name}><h4>{name}</h4><div className="table"><table>
          <thead><tr><th>What it answers</th><th className="num">Result</th><th className="num">Out of</th><th className="num">Likely</th><th>Reading it</th></tr></thead>
          <tbody>{data.measures.filter(m => m.group === name).map(m => <tr key={m.id}>
            <td><strong>{m.name}</strong>{m.caution && <Tip title={m.name}>{m.caution}</Tip>}{m.answers && <small className="says">{m.answers}</small>}</td>
            <td className="num"><b>{number(m)}</b></td>
            <td className="num muted">{m.hits != null ? `${m.hits} of ${m.total}` : m.total > 1 ? plural(m.total, "answer") : ""}</td>
            <td className="num muted">{m.range && (m.shape === "score" ? m.range.map(x => x.toFixed(2)).join(" to ") : m.range.map(x => percent(x)).join(" to "))}</td>
            <td className="muted small">{m.better} is better, {MADE_BY[m.by] ?? "by code"}</td></tr>)}</tbody></table></div></div>)}</>}</Fold>}</>
}
const Fold = ({ flat, open, show, name, children }: { flat?: boolean; open: boolean; show: (v: boolean) => void; name: string; children: ReactNode }) => flat ? <>{children}</> : <details open={open} onToggle={e => show(e.currentTarget.open)}><summary>{name}</summary>{children}</details>

type Exam = { key: string; name: string; count: number; good: Rate; bad: Rate; kappa: number | null; passed: boolean; why: string[]; unsure: number; controls: Rate }
type JudgeState = { rubric: { id: string; name: string; question: string; passes: string; fails: string }; exams: Exam[]; rules: { marks: number; each: number }; needed: number; left: number; all: number; people: number; judges: { name: string; marks: number; current: boolean }[] }

export function Judge({ test, rubric, choose, changed }: { test: Test; rubric: string; choose: (r: string) => void; changed: () => void }) {
  const { assistant, openSettings, view } = useLab()
  const [rubrics, setRubrics] = useState<{ id: string; name: string }[]>([]), [s, set] = useState<JudgeState>(), [error, setError] = useState(""), [left, setLeft] = useState<number>(), [ask, setAsk] = useState(false), [paste, setPaste] = useState<{ by: string; text: string }>()
  const run = useMemo(() => ({ stop: false }), [test.id, rubric])
  const path = `tests/${test.id}/judge/${rubric}`, name = assistant?.connected ? `${assistant.name}, ${assistant.model}` : ""
  const read = () => { get<JudgeState>(path).then(x => { set(x); setError("") }).catch(e => setError(say(e))) }
  useEffect(() => { get<{ rubrics: { id: string; name: string }[] }>("library").then(d => setRubrics(d.rubrics)).catch(() => undefined) }, [])
  useEffect(() => { read(); return () => { run.stop = true } }, [path, test])
  async function work() {
    run.stop = false; setError(""); setLeft(s?.left ?? 0)
    try { while (!run.stop) { const r = await send<{ left: number }>("POST", path); setLeft(r.left); if (!r.left) break } } catch (e) { setError(say(e)) }
    setLeft(undefined); changed()
  }
  const local = view?.experiment.local_only && assistant?.leaves
  return <section className="judge"><div className="row spread wrap"><h3><Gavel />Marks by a judge<Tip title="An AI as a judge"><p>For what code cannot see, such as the same meaning in other words. The judge never learns which model wrote an answer or how you marked it.</p><p>Its marks count only after an exam: it has to agree with your own marks on at least {s?.rules.marks ?? 20} answers. Until then they are suggestions.</p><p>Your own mark always counts more.</p></Tip></h3><Pick aria-label="Quality to judge" value={rubric} onChange={e => choose(e.target.value)}>{rubrics.map(r => <option key={r.id} value={r.id}>{r.name}</option>)}</Pick></div>
    {s && <><p>{s.rubric.question}</p><p className="small"><strong>Passes</strong> {s.rubric.passes}<br /><strong>Fails</strong> {s.rubric.fails}</p>
      {s.exams.map(x => <div className="fileRow" key={x.key}><div><strong>{x.name}</strong><small>{x.passed ? `Passed the exam. It accepts ${percent(x.good.rate)} of what you call right, and rejects ${percent(x.bad.rate)} of what you call wrong. Agreement beyond luck ${x.kappa?.toFixed(2)}.` : x.why.join(". ") + "."}{x.unsure > 0 && ` Unsure ${x.unsure} times.`}</small></div><span className={"tag" + (x.passed ? "" : " s-planned")}>{x.passed ? "counts" : "suggestions only"}</span></div>)}
      <p className="small">You marked {plural(s.people, "answer")} for this quality. {!s.needed ? "Nothing is open for a judge here." : !s.left ? `${name} has marked all ${s.needed} that need a judge.` : `${plural(s.left, "answer")} for the judge.`}</p>
      {left != null ? <div className="row"><div className="progress grow"><b style={{ width: 100 * (1 - left / Math.max(1, s.left + 4)) + "%" }} /></div><span className="small">{left} left</span><Button size="sm" variant="outline" onClick={() => { run.stop = true }}><Square />Stop</Button></div> :
        <div className="row wrap">{name ? <Button size="sm" disabled={!s.left || !!local} onClick={() => assistant?.leaves ? setAsk(true) : work()}><Play />Judge with {name}</Button> : <Button size="sm" variant="secondary" onClick={() => openSettings("Assistant")}>Connect an assistant</Button>}<CopyButton label="Copy for another AI" text={async () => { const r = await fetch("/api/" + path + "/sheet"); if (!r.ok) { setError((await r.json()).detail); throw Error() } return r.text() }} /><Button size="sm" variant="secondary" onClick={() => setPaste(paste ? undefined : { by: "", text: "" })}>Paste its marks</Button></div>}
      {local && <p className="note">This experiment stays on this computer. Connect a model on this computer as the judge.</p>}
      {paste && <div className="stack"><Label text="Which AI gave these marks?"><Input value={paste.by} onChange={e => setPaste({ ...paste, by: e.target.value })} /></Label><Textarea aria-label="Marks" placeholder="Paste the whole answer here" value={paste.text} onChange={e => setPaste({ ...paste, text: e.target.value })} /><div><Button size="sm" disabled={!paste.by.trim() || !paste.text.trim()} onClick={async () => { try { await send("POST", path + "/marks", paste); setPaste(undefined); setError(""); changed() } catch (e) { setError(say(e)) } }}><Check />Save these marks</Button></div></div>}</>}
    <Problem text={error} />{ask && s && <Confirm title={`Send ${plural(s.left, "answer")} to ${assistant!.name}?`} text="The questions, the answers and the right answers leave this computer. This can cost money on your key." action="Send and judge" onClose={() => setAsk(false)} onDone={work} />}</section>
}

/* Answers of a model the lab cannot run, for example one in the cloud. */
export function BringIn({ view, done }: { view: View; done: () => void }) {
  const [set, setSet] = useState(view.sets.find(s => s.split !== "test")?.id ?? view.sets[0]?.id ?? ""), [model, setModel] = useState(""), [error, setError] = useState(""), [note, setNote] = useState(""), [draft, allow] = useState(false)
  const chosen = view.sets.find(s => s.id === set), path = `experiments/${view.experiment.id}/answers/${enc(set)}`
  const answers = useRef<HTMLInputElement>(null)
  async function upload(f: File) {
    setError(""); setNote("")
    try { const r = await fetch(`/api/${path}?file=${enc(f.name)}&model=${enc(model)}&draft=${draft}`, { method: "POST", body: f }), body = await r.json(); if (!r.ok) throw Error(body.detail); setNote(`Marked ${plural(body.summary.cases, "answer")} of ${model}.`); done() } catch (e) { setError(say(e)) }
  }
  if (!view.sets.length) return null
  return <ol className="tsJourney">
    <li className="tsStep"><b aria-hidden>1</b><div><h4>Take the questions along</h4><p className="small">You get a table with the exact text for every question. The right answers are not in it.</p>
      <Label text="Question set"><Pick aria-label="Question set to take along" value={set} onChange={e => setSet(e.target.value)}>{view.sets.map(s => <option key={s.id} value={s.id}>{s.name} ({purposeOf(s.split).toLowerCase()})</option>)}</Pick></Label>
      <div><Button variant="secondary" asChild><a href={"/api/" + path} download={set + ".csv"}><FileDown />Download the questions</a></Button></div></div></li>
    <li className="tsStep"><b aria-hidden>2</b><div><h4>Let the other model answer</h4><p className="small">Give it the text in the column <code>prompt</code>, one row at a time, and write what it says into the column <code>answer</code>. Do not change the column <code>id</code>.</p></div></li>
    <li className="tsStep"><b aria-hidden>3</b><div><h4>Bring the answers back</h4><p className="small">The lab marks them exactly like its own tests, and labels the result as brought in. CSV, TSV, Excel, JSON and JSONL files work.</p>
      <Label text="Name of the model that answered"><Input value={model} onChange={e => setModel(e.target.value)} /></Label>
      {chosen && !chosen.reviewed && <label className={"stPick" + (draft ? " on" : "")}><Switch checked={draft} onCheckedChange={v => allow(v)} /><span><strong>Mark them although nobody has confirmed the right answers</strong><small>The score will be labelled as a draft. To confirm the answers instead, open the Data tab of the experiment.</small></span></label>}
      <div className="row wrap"><Button disabled={!model.trim() || (!!chosen && !chosen.reviewed && !draft)} onClick={() => answers.current?.click()}><FileUp />Bring back the answers</Button>{!model.trim() && <span className="small muted">Name the model first.</span>}
        <input ref={answers} type="file" hidden aria-label="Choose the file with the answers" accept=".csv,.tsv,.xlsx,.json,.jsonl" onChange={e => { const f = e.target.files?.[0]; if (f) upload(f); e.target.value = "" }} /></div>{note && <p className="complete">{note}</p>}<Problem text={error} /></div></li></ol>
}

/* The same questions by topic. Darker is better, and every cell says its number. */
export function Topics({ topics, letters }: { topics: { name: string; rates: (Rate | null)[] }[]; letters: string[] }) {
  if (topics.length < 2) return null
  return <><h4>By topic<Tip title="By topic">Where each model is strong or weak. A topic with few questions says little: one answer more or less moves it a lot.</Tip></h4><div className="table"><table className="heat"><thead><tr><th>Topic</th>{letters.map(l => <th key={l}>{l}</th>)}<th>Questions</th></tr></thead><tbody>{topics.slice(0, 24).map(t => <tr key={t.name}><td>{t.name}</td>{t.rates.map((r, i) => <td key={i} style={r?.rate != null ? { background: `rgb(96 226 197 / ${(r.rate * .42).toFixed(2)})` } : undefined} title={r ? `${r.hits} of ${r.total}` : "Not tested"}>{r ? percent(r.rate) : "—"}</td>)}<td className="muted num">{Math.max(...t.rates.map(r => r?.total ?? 0))}</td></tr>)}</tbody></table></div>{topics.length > 24 && <p className="small">The 24 largest of {topics.length} topics.</p>}</>
}

/* Is the bigger or slower model worth it? Up and to the left is better for size, up and to the right for speed. */
export function Trade({ runs, letters }: { runs: { id: string; name: string; summary?: Test["summary"]; bytes?: number | null }[]; letters: string[] }) {
  const [by, setBy] = useState<"size" | "speed">("size"), [over, hover] = useState<string>()
  const value = (r: typeof runs[0], k = by) => k === "size" ? r.bytes ? r.bytes / 1e9 : null : r.summary?.performance?.tokens_s_median ?? null
  const can = (["size", "speed"] as const).filter(k => new Set(runs.map(r => value(r, k)).filter(v => v != null)).size > 1), kind = can.includes(by) ? by : can[0]
  if (!kind) return null
  const rows = runs.map((r, i) => ({ r, letter: letters[i], x: value(r, kind)! })).filter(d => d.x != null && d.r.summary?.accuracy != null && d.r.summary.range), top = Math.max(...rows.map(d => d.x)) * 1.12
  const W = 720, H = 230, left = 40, y = (v: number) => 12 + (1 - v) * (H - 50), x = (v: number) => left + 14 + v / top * (W - left - 34), spot = (d: typeof rows[0]) => `${x(d.x).toFixed(0)}|${y(d.r.summary!.accuracy!).toFixed(0)}`, spots = [...new Set(rows.map(spot))].map(s => rows.filter(d => spot(d) === s)), at = spots.find(s => s[0].r.id === over), unit = kind === "size" ? "GB" : "tokens per second"
  return <><div className="row spread wrap trade"><h4>Is it worth it?<Tip title="Is it worth it?">Right answers against {kind === "size" ? "the size of the model. High and far left is best" : "speed. High and far right is best"}. The line is the range the true value probably lies in.</Tip></h4>{can.length > 1 && <Pick aria-label="Compare with" value={kind} onChange={e => setBy(e.target.value as "size")}><option value="size">against size</option><option value="speed">against speed</option></Pick>}</div>
    <div className="progressChart"><svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label="Right answers against cost. The list above has the same numbers.">{[0, .25, .5, .75, 1].map(v => <g key={v}><line x1={left} x2={W} y1={y(v)} y2={y(v)} /><text x={left - 8} y={y(v) + 4} textAnchor="end">{v * 100}%</text></g>)}
      {[0, .5, 1].map(v => <text key={v} x={x(v * top / 1.12)} y={H - 18} textAnchor="middle">{(v * top / 1.12).toFixed(top < 20 ? 1 : 0)}</text>)}<text x={(W + left) / 2} y={H - 2} textAnchor="middle">{unit}</text>
      {spots.map(([d, ...same]) => <g key={d.r.id} className={"dot" + (over === d.r.id ? " on" : "")} tabIndex={0} role="button" aria-label={`${d.r.name}: ${percent(d.r.summary!.accuracy)} right, ${d.x.toFixed(d.x < 20 ? 1 : 0)} ${unit}`} onMouseEnter={() => hover(d.r.id)} onMouseLeave={() => hover(undefined)} onFocus={() => hover(d.r.id)} onBlur={() => hover(undefined)}><rect x={x(d.x) - 12} y={y(d.r.summary!.accuracy!) - 12} width={24} height={24} /><path d={`M${x(d.x)} ${y(d.r.summary!.range![0])}V${y(d.r.summary!.range![1])}`} /><circle cx={x(d.x)} cy={y(d.r.summary!.accuracy!)} r={4} /><text className="name" x={x(d.x) + 9} y={y(d.r.summary!.accuracy!) + 4}>{[d, ...same].map(s => s.letter).join(", ")}</text></g>)}</svg></div>
    <p className="small">{at ? at.map(d => <span key={d.r.id}><strong>{d.letter} {d.r.name}</strong> {percent(d.r.summary!.accuracy)} right, {d.x.toFixed(1)} {unit}. </span>) : "Point at a dot, or move to it with the Tab key, to see which one it is."}</p></>
}

/* Right answers over time, one question set at a time, because different questions cannot be compared. */
export function Progress({ tests, open }: { tests: Test[]; open: (id: string) => void }) {
  const usable = tests.filter(t => t.summary?.accuracy != null && t.summary.range), sets = [...new Map(usable.map(t => [t.set, t.set_name ?? t.set]))].filter(([id]) => usable.filter(t => t.set === id).length > 1)
  const [picked, pick] = useState(""), [over, hover] = useState<number>()
  const set = sets.some(s => s[0] === picked) ? picked : sets[0]?.[0], rows = usable.filter(t => t.set === set).reverse().slice(-24)
  if (rows.length < 2) return null
  const W = 720, H = 190, left = 40, top = 12, bottom = 22, y = (v: number) => top + (1 - v) * (H - top - bottom), x = (i: number) => left + 24 + i * (W - left - 48) / Math.max(1, rows.length - 1), at = over == null ? undefined : rows[over]
  return <section><div className="row spread wrap"><h3>Progress<Tip title="Progress">Every test on the same questions, oldest first. The dot is the share of right answers, the line is the range the true value probably lies in. Only a dot well outside the range of another one is a real difference. Click a dot to open the test.</Tip></h3>{sets.length > 1 && <Pick aria-label="Question set shown" value={set} onChange={e => pick(e.target.value)}>{sets.map(([id, name]) => <option key={id} value={id}>{name}</option>)}</Pick>}</div>
    <div className="progressChart"><svg viewBox={`0 0 ${W} ${H}`} role="group" aria-label={`Right answers in ${rows.length} tests. The table below has the same numbers.`}>{[0, .25, .5, .75, 1].map(v => <g key={v}><line x1={left} x2={W} y1={y(v)} y2={y(v)} /><text x={left - 8} y={y(v) + 4} textAnchor="end">{v * 100}%</text></g>)}
      {rows.map((t, i) => <g key={t.id} className={"dot" + (over === i ? " on" : "")} tabIndex={0} role="button" aria-label={`${t.name}: ${percent(t.summary!.accuracy)}`} onMouseEnter={() => hover(i)} onMouseLeave={() => hover(undefined)} onFocus={() => hover(i)} onBlur={() => hover(undefined)} onClick={() => open(t.id)} onKeyDown={e => e.key === "Enter" && open(t.id)}><rect x={x(i) - 13} y={top} width={26} height={H - top - bottom} /><path d={`M${x(i)} ${y(t.summary!.range![0])}V${y(t.summary!.range![1])}`} /><circle cx={x(i)} cy={y(t.summary!.accuracy!)} r={4} /></g>)}
      <text x={x(0)} y={H - 4} textAnchor="start">{when(rows[0].created)}</text><text x={x(rows.length - 1)} y={H - 4} textAnchor="end">{when(rows[rows.length - 1].created)}</text></svg></div>
    <p className="small">{at ? <><strong>{at.name}</strong> {percent(at.summary!.accuracy)}, likely {percent(at.summary!.range![0])} to {percent(at.summary!.range![1])}. {(at.technique_names ?? at.techniques).join(", ") || "Plain model"}.</> : `${rows.length} tests on ${sets.find(s => s[0] === set)?.[1]}. Point at a dot to see which one it is.`}</p></section>
}
