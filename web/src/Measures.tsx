/* Every measurement this experiment has taken, across every test, in the order they were run.

   The stage board answers "how did this step do". This answers the other question: how has this
   number moved across everything run so far. A single score says almost nothing; the same score
   beside the one before it is the whole of whether a change helped. */
import { useEffect, useState } from "react"
import { ChartNoAxesColumn } from "lucide-react"
import { Button } from "@/components/ui/button"
import { CopyButton, Problem, Tip } from "./parts"
import { get, plural, reads, say, when, type Line, type View } from "./types"

export type Cell = { value: number; range?: [number, number]; hits?: number; total?: number; ok?: boolean }
export type Tracked = {
  tests: {
    id: string; name: string; model: string; precision: string | null; stage: string | null
    stage_name: string; set: string; split: string | null; created: string; draft: boolean; capabilities: string[]
  }[]
  lines: (Line & { unit: string; cells: Record<string, Cell>; measured: number; needs: string })[]
  empty: { name: string; needs: string }[]
}

/* Measures are grouped the way somebody reads them, not the way they are stored. */
const BANDS: [string, (id: string) => boolean][] = [
  ["Against the target", id => ["accuracy", "precision", "recall", "f1", "macro_f1", "mcc"].includes(id)],
  ["Mistakes that cost the most", id => id.startsWith("false_")],
  ["Each part of the answer", id => id.startsWith("part_")],
  ["The six capabilities", id => id.startsWith("cap") || id === "abstention"],
  ["Beside the model, never inside its score", id => ["rules_engine", "checker_caught", "checker_overreach"].includes(id)],
  ["Can the answer be read at all", id => ["valid_format", "content_right", "failed_answers", "cut_off", "repeat_agreement"].includes(id)],
  ["What size and speed cost", () => true],
]

/* How far along a bar a value sits. A rate is already 0 to 1; anything else is shown against the
   largest this experiment has seen, because there is no natural maximum for seconds or gigabytes. */
export function share(line: Tracked["lines"][0], cell: Cell) {
  if (line.unit === "percent") return Math.max(0, Math.min(1, cell.value))
  const most = Math.max(...Object.values(line.cells).map(c => c.value), 0)
  return most > 0 ? cell.value / most : 0
}

/* The nearest test to the left of this one that measured the same line. Two runs are only worth
   comparing when both produced the number, so a blank column is stepped over rather than counted. */
export function earlier(line: Tracked["lines"][0], tests: Tracked["tests"], i: number) {
  for (let j = i - 1; j >= 0; j--) { const c = line.cells[tests[j].id]; if (c) return c }
  return undefined
}

/* How the number moved, in its own unit. "lower" lines (mistakes, seconds, gigabytes) are better
   when they fall, so the word, not the sign, says whether the move was good. */
export function change(line: Tracked["lines"][0], now: number, was: number) {
  const d = now - was
  if (Math.abs(d) < (line.unit === "percent" ? 0.0005 : 0.005)) return "same as the run before"
  const better = line.lower ? d < 0 : d > 0
  return `${d > 0 ? "up" : "down"} ${reads(Math.abs(d), line.unit)} — ${better ? "better" : "worse"}`
}
export const moved = (line: Tracked["lines"][0], now: number, was: number) =>
  now === was ? "" : (line.lower ? now < was : now > was) ? "complete" : "failed"

export function MeasuresTab({ view, open }: { view: View; open: (tab: string) => void }) {
  const key = view.experiment.id
  const [held, setHeld] = useState<Tracked>(), [error, setError] = useState("")
  const [only, setOnly] = useState(true)
  useEffect(() => {
    get<Tracked>(`experiments/${key}/measures`).then(setHeld).catch(e => setError(say(e)))
  }, [key])

  const tests = held?.tests ?? []
  const lines = (held?.lines ?? []).filter(l => !only || l.measured)
  const bands = BANDS.map(([name, holds]) => [name, lines.filter(l => holds(l.id))] as const)
    .filter(([, rows], i, all) => rows.length && !all.slice(0, i).some(([, before]) => before.some(b => rows.includes(b))))

  function asText() {
    const head = ["Measure", "Unit", ...tests.map(t => t.name)].join("\t")
    const rows = lines.map(l => [l.name, l.unit, ...tests.map(t => {
      const c = l.cells[t.id]
      return c ? String(c.value) : ""
    })].join("\t"))
    return [head, ...rows].join("\n")
  }

  return <>
    <section>
      <div className="row spread wrap">
        <div><h3><ChartNoAxesColumn />Every measurement so far<Tip title="Every measurement so far">
          <p>Each line of this experiment's scorecard, against every test that has finished, oldest on the left.</p>
          <p>One score says almost nothing. The same score beside the one before it is how you tell a change that helped from a run that happened to go well.</p>
          <p>A line with no number yet is waiting for a capability to be switched on, for the same questions to be asked twice, or for a baseline to hold it against. Nothing here is computed for this page: it is read from the finished tests.</p></Tip></h3>
          <p>{tests.length ? `${tests.length} finished ${tests.length === 1 ? "test" : "tests"}, ${lines.length} of ${held?.lines.length} measures with a number.` : "Nothing has finished yet."}</p></div>
        <div className="row wrap">
          <Button size="sm" variant={only ? "default" : "secondary"} aria-pressed={only} onClick={() => setOnly(!only)}>
            {only ? "Showing only what has a number" : "Showing every measure"}</Button>
          {tests.length > 0 && <CopyButton text={asText()} />}
        </div>
      </div>
      <Problem text={error} />
      {held && !held.lines.length && <div className="stEmpty"><strong>The scorecard is empty</strong>
        <p>There is nothing to track until this experiment says what it measures. The scorecard is one list of
          measurements used by every stage, so the stages can be compared with each other.</p>
        <p><Button size="sm" variant="secondary" onClick={() => open("stages")}>Set up the scorecard in Stages</Button></p></div>}
      {held && held.lines.length > 0 && !tests.length && <div className="stEmpty"><strong>No finished test yet</strong>
        <p>The scorecard has {plural(held.lines.length, "measurement")}. Run a stage and its numbers appear here, beside every earlier one.</p>
        <p><Button size="sm" variant="secondary" onClick={() => open("stages")}>Go to Stages</Button></p></div>}
    </section>

    {tests.length > 0 && bands.map(([band, rows]) => rows.length > 0 && <section key={band}>
      <h4>{band}</h4>
      <div className="table stTable msTable"><table>
        <caption className="sr-only">{band}, every measure against every finished test</caption>
        <thead><tr><th scope="col">Measure</th>
          {tests.map(t => <th scope="col" key={t.id}>{t.model}{t.precision && t.precision !== "bf16" ? ` · ${t.precision}` : ""}
            <small>{t.stage_name ? t.stage_name.split("—")[0].trim() : "no stage"} · {t.set}
              {t.capabilities.length ? ` · ${t.capabilities.length} on` : " · alone"}
              {t.draft && " · draft"}<br />{when(t.created)}</small></th>)}
          <th scope="col">Good enough</th></tr></thead>
        <tbody>{rows.map(l => <tr key={l.id}>
          <th scope="row">{l.name}{l.what && <small>{l.what}</small>}</th>
          {tests.map((t, i) => { const c = l.cells[t.id], was = earlier(l, tests, i); return <td key={t.id}>
            {c ? <>
              <b>{reads(c.value, l.unit)}</b>
              <span className={"msBar" + (l.lower ? " lower" : "")} aria-hidden="true">
                <i style={{ width: `${(share(l, c) * 100).toFixed(1)}%` }} /></span>
              {c.hits != null && c.total != null && <small>{c.hits} of {c.total}</small>}
              {c.range && <small>likely {reads(c.range[0], l.unit)} to {reads(c.range[1], l.unit)}</small>}
              {was && <small className={moved(l, c.value, was.value)}>{change(l, c.value, was.value)}</small>}
            </> : <span className="muted" title={l.needs || undefined}>—</span>}
          </td> })}
          <td>{l.target != null ? reads(l.target, l.unit) : <span className="muted">reported</span>}</td>
        </tr>)}</tbody>
      </table></div>
    </section>)}

    {held && held.empty.length > 0 && <section>
      <h4>{plural(held.empty.length, "measure")} with no number yet<Tip title="Measures with no number yet">
        <p>A measure can come back empty after a run that finished perfectly well. Each line below says what would fill it.</p>
        <p>An empty cell is shown as a dash and never as a nought, because a nought is a result and a dash is the absence of one. Reading one as the other is the most common way a scorecard misleads.</p></Tip></h4>
      <dl className="msNeeds">{held.empty.map(x => <div key={x.name}>
        <dt>{x.name}</dt><dd>{x.needs || "Nothing that has run so far produces this number."}</dd></div>)}</dl>
    </section>}
  </>
}
