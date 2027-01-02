/* "Results" of Tests: every test, grouped by its questions, because only the same questions can be compared. */
import { useState } from "react"
import { ArrowRight, FileDown, GitCompareArrows, Pencil, RotateCcw, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label, Problem, Tip } from "./parts"
import { Progress } from "./Scoring"
import { useLab } from "./session"
import { Gauge } from "./TestPictures"
import { places, wording } from "./testing"
import { percent, plural, purposeOf, say, send, when, type Test } from "./types"

export function Rename({ test, close, done }: { test: Test; close: () => void; done: () => void }) {
  const { models } = useLab(), [label, set] = useState(test.label), [error, setError] = useState("")
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent><DialogTitle>Name this test</DialogTitle><DialogDescription>Give it a name that says why you made it. What was tested stays visible beside it: {wording(test, models).what}.</DialogDescription>
    <form className="stack" onSubmit={async e => { e.preventDefault(); try { await send("PUT", `tests/${test.id}/name`, { label }); done(); close() } catch (x) { setError(say(x)) } }}><Label text="Name"><Input autoFocus aria-label="Name" maxLength={80} value={label} onChange={e => set(e.target.value)} /></Label><Problem text={error} /><div className="row"><Button type="submit">Save</Button><Button type="button" variant="secondary" onClick={close}>Cancel</Button></div></form></DialogContent></Dialog>
}

/* The score in one sentence, for a person who has never seen a test. */
export function Sentence({ s, status, answered }: { s: Test["summary"]; status?: string; answered?: number }) {
  if (status === "running") return <>{answered ? `${answered} of ${s?.cases} questions are answered so far.` : "The first question is not answered yet."} The score follows when the test is finished.</>
  if (!s) return <>It has no answers.</>
  if (!s.graded) return <>{plural(s.ungraded, "answer")} {s.ungraded === 1 ? "waits" : "wait"} for a mark. There is no score yet.</>
  return <><b>{s.correct} of {s.graded}</b> answers are right.{s.range && ` The true share is probably between ${percent(s.range[0])} and ${percent(s.range[1])}.`}{s.ungraded > 0 && <em> {plural(s.ungraded, "answer")} still {s.ungraded === 1 ? "needs" : "need"} a mark and {s.ungraded === 1 ? "is" : "are"} not counted.</em>}</>
}

export function TestResults({ tests, experiment, open, chosen, choose, compare, setUp, refresh, started }: { tests?: Test[]; experiment: string; open: (id: string) => void; chosen: string[]; choose: (ids: string[]) => void; compare: () => void; setUp: () => void; refresh: () => void; started: () => void }) {
  const { models } = useLab(), [naming, name] = useState<Test>(), [error, setError] = useState(""), [find, setFind] = useState("")
  if (!tests) return <section><p role="status">Reading the tests…</p></section>
  if (!tests.length) return <section><h2>No test has been made yet</h2><p>A test asks a model a list of questions and counts the right answers. Start with the plain model, before you change anything. Every later result is compared with that one.</p><div><Button onClick={setUp}>Set up a test</Button></div></section>
  const word = find.trim().toLowerCase(), shown = tests.filter(t => !word || [t.name, t.set_name, ...Object.values(wording(t, models))].join(" ").toLowerCase().includes(word))
  const sets = [...new Map(tests.map(t => [t.set, t])).values()], first = tests.find(t => t.id === chosen[0])
  const toggle = (t: Test) => choose(chosen.includes(t.id) ? chosen.filter(x => x !== t.id) : [...(first && first.set !== t.set ? [] : chosen), t.id].slice(0, 12))
  return <>{chosen.length > 0 && first && <section className="tsTray" aria-live="polite"><div><h3>Chosen for a comparison</h3><p>{chosen.length === 1 ? "Choose at least one more test on the same questions. The first one is the reference: the others are measured against it." : "The first one is the reference. The others are measured against it."}</p><ol>{chosen.map((id, i) => { const t = tests.find(x => x.id === id), w = t && wording(t, models); return w && <li key={id}><b>{"ABCDEFGHIJKL"[i]}</b> {w.title}{w.added && `, with ${w.added}`}<button aria-label={`Take ${w.title} out`} onClick={() => choose(chosen.filter(x => x !== id))}><X /></button></li> })}</ol></div><div className="row wrap"><Button disabled={chosen.length < 2} onClick={compare}><GitCompareArrows />Compare {chosen.length > 1 ? chosen.length : ""}</Button><Button variant="ghost" onClick={() => choose([])}>Clear</Button></div></section>}
    <section><div className="row spread wrap"><h2>Results <small>{tests.length}</small></h2><div className="row wrap"><Input type="search" aria-label="Find a test" placeholder="Find a test" value={find} onChange={e => setFind(e.target.value)} /><Button size="sm" variant="secondary" asChild><a href={"/api/tests/export?experiment=" + experiment} download title="Every test with every measure, one row each. For Excel, a notebook or a database."><FileDown />All results as a table</a></Button></div></div>
      <p>The dot is the share of right answers. The light bar is the range in which the true share probably lies. When two bars overlap a lot, the test cannot tell the two apart.</p><Problem text={error} />
      {!shown.length && <p>No test fits “{find}”.</p>}
      {sets.map(s => { const rows = shown.filter(t => t.set === s.set); return rows.length > 0 && <div key={s.set} className="tsGroup"><h3>{s.set_name ?? s.set}<Tip title="Tests grouped by their questions">Tests are grouped by the questions they asked, because only runs over the same questions can be compared. Two scores from different sets sit in different groups however similar they look, and a difference between them says nothing.</Tip> <small>{purposeOf(s.split)}, {plural(rows.length, "test")}</small></h3>
        <ul>{rows.map(t => { const w = wording(t, models), on = chosen.includes(t.id); return <li key={t.id} className={"tsResult" + (on ? " on" : "")}>
          <div><h4><button className="tsOpen" onClick={() => open(t.id)}>{w.title}</button></h4><p className="small">{t.label ? w.what + ". " : ""}{w.added ? "With " + w.added : "Nothing added"}. {when(t.created)}.</p><p className="tsTags">{t.status !== "complete" && <span className="tag s-planned">{places[t.status] ?? t.status}</span>}{t.draft_keys > 0 && <span className="tag s-planned" title="Nobody has confirmed the right answers of this question set">Draft, answers not confirmed</span>}</p></div>
          <div>{t.summary?.accuracy != null && t.status !== "running" ? <><p className="tsBig">{percent(t.summary.accuracy)}</p><Gauge small value={t.summary.accuracy} range={t.summary.range} /></> : <p className="tsBig">—</p>}<p className="small"><Sentence s={t.summary} status={t.status} answered={(t.summary as { answered?: number } | undefined)?.answered} />{t.summary?.accuracy != null && ["partial", "interrupted"].includes(t.status) && " It ended early, and the missing answers count as wrong."}</p></div>
          <div className="tsActs"><Button size="sm" onClick={() => open(t.id)}>Open<ArrowRight /></Button>{t.status !== "running" && <><Button size="sm" variant={on ? "default" : "secondary"} aria-pressed={on} onClick={() => toggle(t)}><GitCompareArrows />{on ? "Chosen" : "Compare"}</Button><Button size="sm" variant="ghost" onClick={() => name(t)} aria-label={"Rename " + w.title}><Pencil />Rename</Button>{(t.target || !(t as { brought?: unknown }).brought) && <Button size="sm" variant="ghost" aria-label={"Run again: " + w.title} title="Ask the same questions with the same settings once more" onClick={() => { setError(""); send("POST", `tests/${t.id}/again`).then(started).catch(e => setError(say(e))) }}><RotateCcw />Run again</Button>}</>}</div></li> })}</ul></div> })}</section>
    <Progress tests={tests.filter(t => t.status !== "running")} open={open} />{naming && <Rename test={naming} close={() => name(undefined)} done={refresh} />}</>
}
