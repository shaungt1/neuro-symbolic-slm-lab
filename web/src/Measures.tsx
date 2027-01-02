/* Every measurement this experiment has taken, across every test, in the order they were run.

   The stage board answers "how did this step do". This answers the other question: how has this
   number moved across everything run so far. A single score says almost nothing; the same score
   beside the one before it is the whole of whether a change helped. */
import { useState } from "react"
import { ChartNoAxesColumn, Pencil, Ruler } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Badge } from "@/components/ui/badge"
import { Explains, Scorecard, ScorecardList } from "./Scorecard"
import { MeasurePlot } from "./MeasurePlot"
import { usePoll } from "./session"
import { CopyButton, Problem, Tip } from "./parts"
import { get, plural, reads, say, when, type Line, type MeasureCard, type View } from "./types"

export type Cell = {
  value: number; range?: [number, number] | null; hits?: number | null; total?: number | null; ok?: boolean | null
  /* The last value of this measure before this run, and the lab's verdict on the difference:
     true established, false not established, null nothing to judge. */
  was?: number | null; established?: boolean | null
}
export type Tracked = {
  tests: {
    id: string; name: string; model: string; precision: string | null; stage: string | null
    stage_name: string; set: string; split: string | null; created: string; draft: boolean; capabilities: string[]
    /* Exactly how the run was made, written down by the run itself. A number with no record
       of its settings and versions cannot be checked, and therefore is not a measurement. */
    adapter: string | null; optimizations: string[]; off: string[]
    seed: number | null; temperature: number | null; limit: number | null; questions: number | null
    commit: string | null; uncommitted: boolean; python: string | null; gpu: string | null
    packages: Record<string, string>; where: Record<string, number>
    prompt_hash: string | null; case_hash: string | null; lock_hash: string | null
  }[]
  lines: (Line & { unit: string; cells: Record<string, Cell>; measured: number; needs: string; group: string; card: MeasureCard | null })[]
  empty: { name: string; needs: string }[]
}

/* Lines are grouped under the heading their own measure card gives, which the lab reads from
   library/measures/. Nothing here knows the name of a measure, a capability or a use case: a
   heading this app has never seen simply appears, and an experiment that invents a measure of its
   own gets a heading too. The order is the order the owner put the lines in. */
export function bandsOf(lines: Tracked["lines"][0][]) {
  const order: string[] = [], by = new Map<string, Tracked["lines"][0][]>()
  for (const line of lines) {
    const band = line.group || "Everything else"
    if (!by.has(band)) { by.set(band, []); order.push(band) }
    by.get(band)!.push(line)
  }
  return order.map(band => [band, by.get(band)!] as const)
}

/* How far along a bar a value sits. A rate is already 0 to 1; anything else is shown against the
   largest this experiment has seen, because there is no natural maximum for seconds or gigabytes. */
export function share(line: Tracked["lines"][0], cell: Cell) {
  if (line.unit === "percent") return Math.max(0, Math.min(1, cell.value))
  const most = Math.max(...Object.values(line.cells).map(c => c.value), 0)
  return most > 0 ? cell.value / most : 0
}

/* How the number moved against the last run that measured it, and whether the move means anything.

   Whether a difference is established is NOT decided here. The lab decides it, once, by comparing
   the 95% ranges (lab/measures.py, established), and sends the answer with the cell. This page
   only puts it into words, so the page, the exported table and the written report can never give
   three different answers about the same pair of numbers.

   `established` is true when the move is larger than the uncertainty on either side, false when
   it could be the run going differently, and null when there is nothing to judge — no earlier
   number, or the same number twice.

   Which test decided it is the lab's business and not this page's, but it matters to the words:
   where both runs answered the same questions the lab counts the ones that were fixed against the
   ones that were broken, and where they cannot be paired it compares the two likely ranges. So
   the sentence says what was concluded, not how, and the information icon explains both. */
export function change(line: Tracked["lines"][0], cell: Cell) {
  if (cell.was == null) return ""
  const d = cell.value - cell.was
  if (cell.established == null || Math.abs(d) < (line.unit === "percent" ? 0.0005 : 0.005))
    return "same as the run before"
  const size = `${d > 0 ? "up" : "down"} ${reads(Math.abs(d), line.unit)}`
  if (!cell.established) return `${size}, but it could be the run going differently: not established`
  return `${size} — ${(line.lower ? d < 0 : d > 0) ? "better" : "worse"}`
}

/* The colour of that sentence. Neutral whenever the panel is not entitled to a verdict, so the
   colour never claims more than the words do. */
export const moved = (line: Tracked["lines"][0], cell: Cell) =>
  cell.was == null || !cell.established || cell.value === cell.was ? ""
    : (line.lower ? cell.value < cell.was : cell.value > cell.was) ? "complete" : "failed"

export function MeasuresTab({ view, open, done }: { view: View; open: (tab: string) => void; done: (v: View) => void }) {
  const key = view.experiment.id
  const [held, setHeld] = useState<Tracked>(), [error, setError] = useState("")
  const [only, setOnly] = useState(true), [card, edit] = useState(false)
  /* Reads itself again when the lab says a test of this experiment finished, and slowly anyway, so
     a run that ends while this tab is open appears as a new column without anybody pressing
     anything, and a lost message can never leave the table a run behind. */
  usePoll(() => { get<Tracked>(`experiments/${key}/measures`).then(x => { setHeld(x); setError("") }).catch(e => setError(say(e))) },
    20000, [key], ["experiments", "jobs"])  // fmt: skip

  const tests = held?.tests ?? []
  const lines = (held?.lines ?? []).filter(l => !only || l.measured)
  const bands = bandsOf(lines)
  /* The lines that decide whether the experiment worked, and only the ones a finished run has
     actually measured more than once: a single point is not a comparison and nothing is drawn for
     it. Taken from the scorecard itself, never from a list of measure names kept in this page. */
  const goals = (held?.lines ?? []).filter(l => l.role === "goal"
    && tests.filter(x => l.cells[x.id]).length > 1)

  function asText() {
    const head = ["Measure", "Unit", ...tests.map(t => t.name)].join("\t")
    const rows = lines.map(l => [l.name, l.unit, ...tests.map(t => {
      const c = l.cells[t.id]
      return c ? String(c.value) : ""
    })].join("\t"))
    return [head, ...rows].join("\n")
  }

  /* One row per measure per run, with its uncertainty, what it rests on, and exactly how the run
     was made. This is the shape a result goes into a paper or a review in: a reader can check a
     number, see how sure it is, and make the run again. A wide grid cannot carry that; a long one
     can. Anything not written down is left empty, never filled in with a plausible value. */
  function asCsv() {
    const head = ["measure", "measure_id", "group", "unit", "lower_is_better", "target",
      "run", "run_id", "stage", "model", "precision", "adapter", "optimizations", "parts_off",
      "capabilities", "question_set", "split", "questions", "seed", "temperature", "token_limit",
      "value", "range_low", "range_high", "hits", "of", "meets_target", "answers_confirmed",
      "value_in_previous_run", "difference_established",
      "run_at", "commit", "uncommitted_changes", "python", "gpu", "torch", "transformers",
      "prompt_hash", "case_hash", "lock_hash"]
    const rows = (held?.lines ?? []).flatMap(l => tests.map(t => {
      const c = l.cells[t.id]
      return [l.name, l.id, l.group, l.unit, l.lower, l.target ?? "",
        t.name, t.id, t.stage_name, t.model, t.precision ?? "", t.adapter ?? "",
        t.optimizations.join(" "), t.off.join(" "), t.capabilities.join(" "),
        t.set, t.split ?? "", t.questions ?? "", t.seed ?? "", t.temperature ?? "", t.limit ?? "",
        c ? c.value : "", c?.range?.[0] ?? "", c?.range?.[1] ?? "", c?.hits ?? "", c?.total ?? "",
        c?.ok == null ? "" : c.ok, !t.draft,
        c?.was ?? "", c?.established == null ? "" : c.established,
        t.created, t.commit ?? "", t.uncommitted, t.python ?? "", t.gpu ?? "",
        t.packages.torch ?? "", t.packages.transformers ?? "",
        t.prompt_hash ?? "", t.case_hash ?? "", t.lock_hash ?? ""]
    }))
    const quote = (v: unknown) => {
      const text = v == null ? "" : String(v)
      return /[",\n]/.test(text) ? `"${text.replace(/"/g, '""')}"` : text
    }
    return [head, ...rows].map(r => r.map(quote).join(",")).join("\n")
  }

  return <>
    {/* What this page is, before any number appears on it. A person who opens this tab with nothing
        run yet used to see an empty table and a button pointing at another tab, which told them
        neither what a measurement is here nor where it comes from. */}
    <section>
      <div className="row spread wrap">
        <div><h3><Ruler />The scorecard of this experiment<Tip title="The scorecard of this experiment">
          <p>One list of measurements, used by every stage. That is what makes two stages comparable: they are not judged by whatever each one happened to report, but by the same numbers.</p>
          <p>Each line says what is measured, whether the experiment is judged by it, and what would count as good enough. Deciding that <strong>before</strong> a result exists is the whole point — it is far too easy to be satisfied with whatever a run produces.</p>
          <p>Press the information icon on any line to read how that number is worked out, a worked example with real arithmetic, why it is worth taking, what it costs and where it misleads you. Those words come from the measure's own card, not from this page, so the screen, the exported table and the written report can never explain the same number three different ways.</p></Tip></h3>
          <p>{held ? held.lines.length
            ? `${plural(held.lines.length, "measurement")}, taken in every stage. ${held.lines.filter(l => l.role === "goal").length} of them decide whether this experiment worked.`
            : "Nothing is measured yet. Until something is, a stage can be run but its result cannot be judged, and the final test stays shut."
            : "Reading the scorecard…"}</p></div>
        <div className="row wrap"><Button size="sm" variant="secondary" onClick={() => edit(true)}><Pencil />{held?.lines.length ? "Change what is measured" : "Choose what is measured"}</Button></div>
      </div>
      {held && held.lines.length > 0 && <ScorecardList lines={held.lines} />}
      {card && <Scorecard view={view} lines={(held?.lines ?? []).map(({ cells: _c, measured: _m, needs: _n, group: _g, ...l }) => l)}
        close={() => edit(false)} done={v => { done(v); edit(false) }} />}
    </section>

    <section>
      <div className="row spread wrap">
        <div><h3><ChartNoAxesColumn />Every measurement so far<Tip title="Every measurement so far">
          <p>Each line of this experiment's scorecard, against every test that has finished, oldest on the left.</p>
          <p>One score says almost nothing. The same score beside the one before it is how you tell a change that helped from a run that happened to go well.</p>
          <p><strong>A difference is only called better or worse when it is unlikely to be the run going differently.</strong> Otherwise the panel says it is not established and leaves the colour neutral, because naming a winner there is reading a result out of noise.</p>
          <p>Where both runs answered the same questions, that is decided by counting the questions one got right and the other got wrong, in each direction. Those are the only questions that carry any evidence: if a later run fixes nine and breaks one, it has almost certainly improved, even though the two likely ranges around the scores overlap. Where the runs cannot be paired — a measure with no answer per question, or two different question sets — the likely ranges are compared instead, which is the cautious reading and will stay silent about some real differences.</p>
          <p>A line with no number yet says underneath what would fill it, in the words of its own measure. Nothing here is worked out for this page: every number, and its range, is read back from a finished test.</p></Tip></h3>
          <p>{tests.length ? `${tests.length} finished ${tests.length === 1 ? "test" : "tests"}, ${lines.length} of ${held?.lines.length} measures with a number.` : "Nothing has finished yet."}</p></div>
        <div className="row wrap">
          <Button size="sm" variant={only ? "default" : "secondary"} aria-pressed={only} onClick={() => setOnly(!only)}>
            {only ? "Showing only what has a number" : "Showing every measure"}</Button>
          {tests.length > 0 && <CopyButton text={asText()} label="Copy the table" />}
          {tests.length > 0 && <CopyButton text={asCsv()} label="Copy for a report (CSV)" />}
        </div>
      </div>
      <Problem text={error} />
      {held && !held.lines.length && <div className="stEmpty"><strong>The scorecard is empty</strong>
        <p>There is nothing to track until this experiment says what it measures. Choose what is measured above: the
          lab can propose a list that fits the way this experiment marks its answers, and every line can then be
          changed, removed or given a different limit.</p></div>}
      {held && held.lines.length > 0 && !tests.length && <div className="stEmpty"><strong>No finished test yet</strong>
        <p>The scorecard has {plural(held.lines.length, "measurement")}. Run a stage and its numbers appear here, beside every earlier one.</p>
        <p><Button size="sm" variant="secondary" onClick={() => open("stages")}>Go to Stages</Button></p></div>}
    </section>

    {/* The goals, drawn, before the full table. A reader opening this tab wants one thing first:
        did the number the experiment is judged on move, and by more than its own uncertainty. That
        is a question about distance and overlap, and a table of six columns cannot answer it
        without the reader doing the arithmetic. Only the goals are drawn; drawing thirty-seven
        lines would bury the two that decide anything. */}
    {tests.length > 1 && goals.length > 0 && <section>
      <h4>The measures this experiment is judged on<Tip title="The measures this experiment is judged on">
        <p>Only the lines marked as a goal are drawn here. Everything else this experiment measures is in the tables below, in full, with the same numbers.</p>
        <p>Nothing is worked out for this drawing. The dot is the value a finished test recorded and the bar is the 95% range that test reported with it. Where two runs answered the same questions, the verdict in the table is the one to trust: it counts the questions they disagreed on, which is stronger evidence than whether two bars overlap.</p></Tip></h4>
      <p className="quiet">Every finished run, with the range the true value is likely to be in. A run whose bar does not reach another's differs from it.</p>
      <div className="msPlots">{goals.map(l => <div key={l.id}>
        <h5>{l.name}<Explains card={l.card} name={l.name} /></h5>
        <MeasurePlot line={l} tests={tests} /></div>)}</div>
    </section>}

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
          <th scope="row">{l.name}<Explains card={l.card} name={l.name} />{l.what && <small>{l.what}</small>}</th>
          {tests.map(t => { const c = l.cells[t.id]; return <td key={t.id}>
            {c ? <>
              <b>{reads(c.value, l.unit)}</b>
              <span className={"msBar" + (l.lower ? " lower" : "")} aria-hidden="true">
                <i style={{ width: `${(share(l, c) * 100).toFixed(1)}%` }} /></span>
              {c.hits != null && c.total != null && <small>{c.hits} of {c.total}</small>}
              {c.range && <small>likely {reads(c.range[0], l.unit)} to {reads(c.range[1], l.unit)}</small>}
              {c.was != null && <small className={moved(l, c)}>{change(l, c)}</small>}
            </> : <span className="muted" title={l.needs || undefined}>—</span>}
          </td> })}
          <td>{l.target != null ? reads(l.target, l.unit) : <span className="muted">reported</span>}</td>
        </tr>)}</tbody>
      </table></div>
    </section>)}

    {tests.length > 0 && <section>
      <h4>Exactly how each run was made<Tip title="Exactly how each run was made">
        <p>A score with no record of what produced it cannot be checked by anybody, including you in a month. Everything here was written down by the run itself; none of it is worked out afterwards.</p>
        <p><strong>Code</strong> is the version of this lab the run used. <strong>Uncommitted changes</strong> means the working copy held edits that are not in that version, so the run cannot be reproduced from the version alone.</p>
        <p><strong>The three hashes</strong> fix what was actually asked: the prompt, the questions and their expected answers, and the settings that were locked. If a hash differs between two runs, they did not face the same test, whatever the names say.</p></Tip></h4>
      <div className="table stTable msTable"><table>
        <caption className="sr-only">The settings and versions of every finished run</caption>
        <thead><tr><th scope="col">Run</th><th scope="col">Asked</th><th scope="col">Sampling</th>
          <th scope="col">Where it ran</th><th scope="col">Code</th><th scope="col">What it faced</th></tr></thead>
        <tbody>{tests.map(t => <tr key={t.id}>
          <th scope="row">{t.name}<small>{t.stage_name || "no stage"}<br />{when(t.created)}</small></th>
          <td>{t.set}<small>{t.split ?? "no split"} · {plural(t.questions ?? 0, "question")}</small>
            <small>{t.capabilities.length ? t.capabilities.join(", ") : "no capability switched on"}</small></td>
          <td>seed {t.seed ?? "—"}<small>temperature {t.temperature ?? "—"}</small><small>at most {t.limit ?? "—"} word pieces</small></td>
          <td>{t.gpu ?? "—"}<small>{Object.entries(t.where).map(([place, mb]) => `${place} ${mb} MB`).join(" · ") || "not written down"}</small></td>
          <td><code>{t.commit ? t.commit.slice(0, 10) : "—"}</code>
            <small>{t.uncommitted ? "with uncommitted changes" : "clean working copy"}</small>
            <small>python {t.python ?? "—"} · torch {t.packages.torch ?? "—"} · transformers {t.packages.transformers ?? "—"}</small></td>
          <td><small>prompt <code>{(t.prompt_hash ?? "").slice(0, 8) || "—"}</code></small>
            <small>questions <code>{(t.case_hash ?? "").slice(0, 8) || "—"}</code></small>
            <small>settings <code>{(t.lock_hash ?? "").slice(0, 8) || "—"}</code></small>
            <small className={t.draft ? "failed" : "complete"}>{t.draft ? "answers unconfirmed" : "answers confirmed"}</small></td>
        </tr>)}</tbody>
      </table></div>
    </section>}

    {held && held.empty.length > 0 && <section>
      <h4>{plural(held.empty.length, "measure")} with no number yet<Tip title="Measures with no number yet">
        <p>A measure can come back empty after a run that finished perfectly well. Each line below says what would fill it.</p>
        <p>An empty cell is shown as a dash and never as a nought, because a nought is a result and a dash is the absence of one. Reading one as the other is the most common way a scorecard misleads.</p></Tip></h4>
      {/* Read from the lines themselves rather than the shorter list, so an empty measure still
          opens its own card: what it would have said is usually why you want to fill it. */}
      <dl className="msNeeds">{held.lines.filter(l => !l.measured).map(l => <div key={l.id}>
        <dt>{l.name}<Explains card={l.card} name={l.name} /> <Badge variant="outline">{l.role === "goal" ? "Decides whether this worked" : l.role === "guard" ? "Must not get worse" : "Worth knowing"}</Badge></dt>
        <dd>{l.needs || "Nothing that has run so far produces this number."}</dd></div>)}</dl>
    </section>}
  </>
}
