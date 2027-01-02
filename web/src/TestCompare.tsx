/* "Compare" of Tests: two or more tests on the same questions. First the answer in one sentence, then the reasons. */
import { useEffect, useState } from "react"
import { Plus, Printer, Save, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Pick } from "./Pick"
import { Markdown } from "./Markdown"
import { CopyButton, Label, Problem, Tip } from "./parts"
import { Topics, Trade, Verdict } from "./Scoring"
import { useLab } from "./session"
import { Gauge } from "./TestPictures"
import { wording } from "./testing"
import { get, percent, plural, say, send, when, type Comparison, type Test, type View } from "./types"

const LETTERS = "ABCDEFGHIJKL"
type Outcome = { both: number; gained: number; lost: number; neither: number }
/* What happened to each question, of those that both tests have a mark for. */
export function outcomes(cases: Comparison["cases"], i: number): Outcome {
  const out = { both: 0, gained: 0, lost: 0, neither: 0 }
  for (const { results } of cases) { const a = results[0], b = results[i]; if (a == null || b == null) continue; out[a ? b ? "both" : "lost" : b ? "gained" : "neither"]++ }
  return out
}
/* The result in plain words. It never claims more than the numbers allow. */
export function plainly(o: Outcome, chance: number, letter: string) {
  const all = o.both + o.gained + o.lost + o.neither, differ = o.gained + o.lost, net = o.gained - o.lost
  if (!all) return { state: "open", text: `${letter} and A have no marked question in common, so they cannot be compared.` }
  if (!differ) return { state: "open", text: `${letter} and A got exactly the same questions right. This test shows no difference between them.` }
  const luck = `If both were equally good, luck alone would give a split at least this uneven in ${chance < .01 ? "fewer than 1" : Math.round(chance * 100)} of 100 such tests.`
  const facts = `${letter} gained ${plural(o.gained, "question")} and lost ${o.lost}.`
  if (chance < .05) return net > 0 ? { state: "better", text: `${letter} is better than A on these questions. ${facts} ${luck}` } : { state: "worse", text: `${letter} is worse than A on these questions. ${facts} ${luck}` }
  return { state: "open", text: `The test cannot tell ${letter} and A apart. ${facts} ${luck} That is too often to call it a real difference. More questions could settle it.` }
}
const WORDS = { better: "Better", worse: "Worse", open: "Not decided" } as Record<string, string>

function Split({ o, letter }: { o: Outcome; letter: string }) {
  const all = Math.max(1, o.both + o.gained + o.lost + o.neither), parts = [["both", "Both right", o.both], ["gained", `Gained: only ${letter} is right`, o.gained], ["lost", "Lost: only A is right", o.lost], ["neither", "Both wrong", o.neither]] as const
  return <div className="tsSplit"><div role="img" aria-label={parts.map(([, n, c]) => `${n}: ${c}`).join(". ")}>{parts.map(([k, , c]) => c > 0 && <span key={k} className={"is-" + k} style={{ flexGrow: c / all }}>{c}</span>)}</div><ul>{parts.map(([k, n, c]) => <li key={k}><span className={"is-" + k} aria-hidden />{n}: <b>{c}</b></li>)}</ul></div>
}

export function TestCompare({ tests, ids, choose, open, setUp }: { tests: Test[]; ids: string[]; choose: (ids: string[]) => void; open: (id: string) => void; setUp: () => void }) {
  const { models, view, setView } = useLab(), known = ids.filter(i => !i || tests.some(t => t.id === i)), list = known.length >= 2 ? known : [known[0] ?? "", ""], first = tests.find(t => t.id === list[0]), full = list.filter(Boolean)
  const [report, setReport] = useState<Comparison>(), [error, setError] = useState(""), [only, setOnly] = useState("differ"), [saved, setSaved] = useState("")
  const key = full.length > 1 ? full.join() : ""
  useEffect(() => {
    setReport(undefined); setError(""); setSaved("")
    if (!key) return
    let here = true
    get<Comparison>("tests/compare?ids=" + key).then(r => here && setReport(r)).catch(e => here && setError(say(e)))
    return () => { here = false }
  }, [key])
  const title = (t: Test) => { const w = wording(t, models); return `${w.title}${w.added ? ", with " + w.added : ""} (${t.summary?.accuracy != null ? percent(t.summary.accuracy) + ", " : ""}${when(t.created)})` }
  const put = (i: number, id: string) => choose(i ? list.map((x, n) => n === i ? id : x) : [id, ...list.slice(1).filter(x => x && x !== id && tests.find(t => t.id === x)?.set === tests.find(t => t.id === id)?.set)])
  const same = first ? tests.filter(t => t.set === first.set && t.id !== first.id) : []
  async function keep() { try { const name = `Comparison ${new Date().toLocaleString("sv").slice(0, 16).replace(":", "").replace(" ", " at ")}.md`; setView(await send<View>("POST", `experiments/${view!.experiment.id}/files`, { name, kind: "document", text: report!.markdown })); setSaved(`Saved under Documents as ${name}.`) } catch (e) { setError(say(e)) } }
  if (tests.length < 2) return <section><h2>Compare</h2><p>A comparison needs two tests on the same questions. This experiment has {tests.length ? "one" : "none"}.</p><div><Button onClick={setUp}>Set up a test</Button></div></section>
  const letters = report?.runs.map((_, i) => LETTERS[i]) ?? [], rows = report?.cases.filter(c => only === "all" || (only === "differ" ? new Set(c.results).size > 1 : only === "gained" ? c.results[0] === false && c.results.slice(1).some(Boolean) : c.results[0] === true && c.results.slice(1).some(r => r === false))) ?? []
  return <><section className="noprint"><h2>Compare</h2><p>Choose the reference first. That is the test you measure the others against, usually the plain or original model. Then choose one or more tests on the same questions.</p>
    <div className="tsPicks"><Label text="A, the reference"><Pick aria-label="A, the reference" value={list[0]} onChange={e => put(0, e.target.value)}><option value="">Choose a test…</option>{[...new Map(tests.map(t => [t.set, t.set_name ?? t.set]))].map(([set, name]) => <optgroup key={set} label={name}>{tests.filter(t => t.set === set).map(t => <option key={t.id} value={t.id}>{title(t)}</option>)}</optgroup>)}</Pick></Label>
      {list.slice(1).map((id, n) => <div className="row" key={n}><Label text={`${LETTERS[n + 1]}, compared with A`}><Pick aria-label={`${LETTERS[n + 1]}, compared with A`} disabled={!first} value={id} onChange={e => put(n + 1, e.target.value)}><option value="">{first ? "Choose a test…" : "Choose the reference first"}</option>{same.filter(t => t.id === id || !list.includes(t.id)).map(t => <option key={t.id} value={t.id}>{title(t)}</option>)}</Pick></Label>{list.length > 2 && <Button size="icon-sm" variant="ghost" title={`Remove ${LETTERS[n + 1]}`} aria-label={`Remove ${LETTERS[n + 1]}`} onClick={() => choose(list.filter((_, i) => i !== n + 1))}><Trash2 /></Button>}</div>)}</div>
    {first && !same.length && <p className="notice">No other test used the questions {first.set_name ?? first.set}. Test a second model on them first.</p>}{same.length > list.length - 1 && list.every(Boolean) && list.length < 12 && <div><Button size="sm" variant="secondary" onClick={() => choose([...list, ""])}><Plus />Add another test</Button></div>}<Problem text={error} />{key && !report && !error && <p role="status">Comparing the answers…</p>}</section>
    {report && <div className="report"><section className="noprint"><div className="row spread wrap"><h3>The result<Tip title="The result">What changed between the two runs, measure by measure, with the uncertainty on each. A difference is only called better or worse when it is larger than the uncertainty on either side of it; where the two likely ranges overlap, the panel says so and claims nothing, because naming a winner there is reading a result out of noise.</Tip></h3><div className="row wrap"><Button size="sm" variant="secondary" onClick={keep}><Save />Save in the experiment</Button><CopyButton label="Copy the report" text={report.markdown} /><Button size="sm" variant="secondary" onClick={() => window.print()}><Printer />Print or save as PDF</Button></div></div>{saved && <p className="complete" role="status">{saved}</p>}{report.warnings.map(w => <p className="notice" key={w}>{w}</p>)}
      {report.runs.map((r, i) => { const t = tests.find(x => x.id === r.id), w = t && wording(t, models), o = outcomes(report.cases, i), p = i ? plainly(o, r.chance, letters[i]) : undefined; return <article key={r.id} className="tsRun"><div className="row spread wrap"><h4><b>{letters[i]}</b> {w?.title ?? r.name}<small>{w?.added ? "With " + w.added : "Nothing added"}</small></h4><Button size="sm" variant="ghost" onClick={() => open(r.id)}>Open this test</Button></div>
        {r.summary?.accuracy != null && <div className="tsScore"><p className="tsBig">{percent(r.summary.accuracy)}</p><Gauge value={r.summary.accuracy} range={r.summary.range} than={i ? report.runs[0].summary?.accuracy : undefined} /></div>}
        {p ? <><p className={"tsSaid is-" + p.state}><b>{WORDS[p.state]}.</b> {p.text}</p><Split o={o} letter={letters[i]} /></> : <p className="small">This is the reference. The dashed line in the pictures below is its score.</p>}</article> })}</section>
      {report.runs.slice(1).map((r, i) => <section key={r.id}><p className="small noprint">A card in the library can name targets for a change, written before the test. Here the lab checks them for {letters[i + 1]}.</p><Verdict first={report.runs[0].id} second={r.id} letter={letters[i + 1]} /></section>)}
      <section className="noprint"><Topics topics={report.topics} letters={letters} /><Trade runs={report.runs} letters={letters} /></section>
      <section className="noprint"><div className="row spread wrap"><h3>Question by question<Tip title="Question by question">Every question both runs were asked, with what each answered and whether it was marked right. The summary says how often; only this says which, and which is usually what tells you what to change next.</Tip> <small>{rows.length} of {report.cases.length}</small></h3><Pick aria-label="Which questions to show" value={only} onChange={e => setOnly(e.target.value)}><option value="differ">Only where they differ</option><option value="lost">Only what was lost against A</option><option value="gained">Only what was gained against A</option><option value="all">Every question</option></Pick></div>{!rows.length && <p>There are no such questions.</p>}
        {rows.length > 0 && <div className="table"><table className="answersTable"><thead><tr><th>Question</th><th>Right answer</th>{report.runs.map((r, i) => <th key={r.id} title={r.name}>{letters[i]}</th>)}</tr></thead><tbody>{rows.slice(0, 300).map(c => <tr key={c.id}><td>{c.prompt}<small>{c.id}</small></td><td>{c.expected ?? "None stored"}</td>{c.answers.map((a, i) => <td key={i}><b className={c.results[i] ? "complete" : c.results[i] === false ? "failed" : "note"}>{c.results[i] ? "Right" : c.results[i] === false ? "Wrong" : "Not marked"}</b><div className="clip">{a ?? "No answer"}</div></td>)}</tr>)}</tbody></table></div>}{rows.length > 300 && <p className="small">The first 300 are shown. The saved report and the tables hold all of them.</p>}</section>
      <section className="noprint"><details><summary>The full report, as it is saved and printed</summary><Markdown text={report.markdown} /></details></section><div className="printOnly"><Markdown text={report.markdown} /></div></div>}</>
}
