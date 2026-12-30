import { useEffect, useState } from "react"
import { Bot, Check, CheckCircle2, CircleSlash, Download, ExternalLink, Eye, FolderOutput, Package, ScanSearch, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useLab, usePoll } from "./session"
import { CopyButton, Problem, Tip } from "./parts"
import { JobRow } from "./Tests"
import { get, live, say, send, when, type Job, type Model } from "./types"

type Variation = { id: string; name: string; bits: number; note: string; calibration: boolean; gpu: boolean; tested: string }
export type Format = {
  id: string; name: string; plain: string; hardware: string; needs: string; check: string; limits: string[]; tested: string
  state: "ready" | "installable" | "elsewhere"; why: string; sources: { label: string; url: string }[]
  family: { model_type: string | null; supported: boolean | null; note: string } | null; variations: Variation[]
}
type Catalog = { targets: { id: string; name: string; formats: string[] }[]; formats: Format[] }
const words = { ready: "ready", installable: "needs its tool", elsewhere: "another computer" }

/* Which variation is chosen decides which other settings make sense. */
export function useFormats(model?: string) {
  const [data, setData] = useState<Catalog>(), [error, setError] = useState("")
  const read = () => { get<Catalog>("formats" + (model ? "?model=" + model : "")).then(setData).catch(e => setError(say(e))) }
  useEffect(read, [model])
  return { data, error, read }
}

/* Where it must run, then the format, then the number of bits. */
export function FormatPicker({ data, error, read, format, variation, set, making, switchTo }: { data?: Catalog; error: string; read: () => void; format: string; variation: string; set: (v: Record<string, string>) => void; making: boolean; switchTo: (id: string) => void }) {
  const [target, setTarget] = useState(""), [jobs, setJobs] = useState<Job[]>([]), [problem, setProblem] = useState("")
  const look = () => { get<Job[]>("jobs").then(j => setJobs(j.filter(x => x.pipeline === "install"))).catch(() => undefined) }
  usePoll(look, 5000, [], ["jobs"])
  const busy = jobs.some(j => live(j.status))
  useEffect(read, [busy])
  if (!data) return <Problem text={error} />
  const place = data.targets.find(t => t.id === target) ?? data.targets.find(t => t.formats.includes(format)) ?? data.targets[0]
  const shown = place.formats.map(id => data.formats.find(f => f.id === id)!), f = shown.find(x => x.id === format), way = f?.variations.find(v => v.id === variation), job = jobs.find(j => j.values.format === f?.id && j.status !== "complete")
  const install = async () => { setProblem(""); try { await send("POST", "jobs", { jobs: [{ pipeline: "install", values: { format: f!.id } }] }); look() } catch (e) { setProblem(say(e)) } }
  return <div className="formats"><h4>1. Where will it run?</h4>
    <div className="chips">{data.targets.map(t => <button type="button" key={t.id} aria-pressed={t.id === place.id} className={"chip" + (t.id === place.id ? " on" : "")} onClick={() => { setTarget(t.id); if (!t.formats.includes(format)) set({ format: "", variation: "" }) }}>{t.name}</button>)}</div>
    <h4>2. Format</h4>
    <div className="options">{shown.map(x => <button type="button" key={x.id} aria-pressed={x.id === f?.id} className={x.id === f?.id ? "on" : ""} onClick={() => set({ format: x.id, variation: x.variations.length === 1 ? x.variations[0].id : "" })}><strong>{x.name}<span className={"tag f-" + x.state}>{words[x.state]}</span></strong><span>{x.plain}</span>{x.family?.supported === false && <span className="failed">Not for this model</span>}</button>)}</div>
    {f && <><h4>3. Variation<Tip title="Variation">Fewer bits make a smaller file that loses more. Start with the largest that fits, test it, then go lower.</Tip></h4>
      <div className="options">{f.variations.map(v => <button type="button" key={v.id} aria-pressed={v.id === variation} className={v.id === variation ? "on" : ""} onClick={() => set({ format: f.id, variation: v.id })}><strong>{v.name}<span className="tag">{v.bits} bits</span></strong><span>{v.note}{v.calibration && " Needs calibration texts."}</span></button>)}</div>
      <div className="selection"><strong>{f.name}{way ? " · " + way.name : ""}</strong>
        <p><b>Runs on:</b> {f.hardware}</p><p><b>Here:</b> {f.why}</p>
        {f.family && <p><b>This model ({f.family.model_type ?? "unknown family"}):</b> {f.family.note}</p>}
        <p><b>Tried in this lab:</b> {way ? way.tested || "This variation has not been tried here." : f.tested || "Not yet."}</p>
        {f.limits.length > 0 && <details><summary>What to know first ({f.limits.length})</summary><ul>{f.limits.map(l => <li key={l}>{l}</li>)}</ul></details>}
        <div className="row wrap">{f.sources.map(s => <a className="row small" key={s.url} href={s.url} target="_blank" rel="noreferrer">{s.label}<ExternalLink /></a>)}</div>
        <div className="row wrap">{f.state === "installable" && f.why.includes("compress install") && <Button type="button" size="sm" disabled={busy} onClick={install}><Download />Install its tool</Button>}
          {f.state === "elsewhere" && making && <Button type="button" size="sm" variant="secondary" onClick={() => switchTo("handover")}><FolderOutput />Make a folder for the other computer</Button>}
          {f.state === "ready" && !making && <Button type="button" size="sm" variant="secondary" onClick={() => switchTo("format")}><Package />It can be made here</Button>}</div>
        <Problem text={problem} />{job && <JobRow job={job} refresh={look} />}</div></>}</div>
}

type Row = { id: string; name: string; ok: boolean | null; detail: string; why: string; seen: { ok: boolean; note: string; when: string } | null }
type Checked = { found: { when: string; against: string; texts: string; quick: boolean; result: "passed" | "look" | "failed"; rows: Row[] } | null; report: string; command: string }
const results = { passed: "Everything passed", look: "Some points need your eyes", failed: "At least one check failed" }

/* The rules after compressing, and four ways to check them: by hand, by an agent outside, by the assistant here, or in a terminal. */
export function Checks({ model, onUse }: { model: Model; onUse?: () => void }) {
  const { view, assistant, openSettings, openPipeline, refresh } = useLab()
  const [data, setData] = useState<Checked>(), [error, setError] = useState(""), [said, setSaid] = useState<{ text: string; by: string }>(), [busy, setBusy] = useState(false)
  const read = () => { get<Checked>(`models/${model.id}/checks`).then(setData).catch(e => setError(say(e))) }
  usePoll(read, 15000, [model.id], ["jobs"])
  const decide = async (r: Row, ok: boolean | null) => { setError(""); try { await send("PUT", `models/${model.id}/checks/${r.id}`, { ok }); read(); refresh() } catch (e) { setError(say(e)) } }
  const ask = async () => { if (!assistant?.connected) { onUse?.(); return openSettings("Assistant") } setBusy(true); setError(""); try { setSaid(await send("POST", `models/${model.id}/checks/ask`)) } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  const found = data?.found, again = view && <Button size="sm" variant={found ? "secondary" : "default"} onClick={() => { onUse?.(); openPipeline("check", { model: model.id }) }}><ScanSearch />{found ? "Check again" : "Check this copy"}</Button>
  return <section><h3><ScanSearch />Was it compressed correctly?<Tip title="Checks after compressing">The copy is compared with the model it was made from: files, layers, bits, words, and the next word at many places. The limits are this lab's own. A scored test on both models has the last word.</Tip></h3>
    {data && !found && <p>This copy has not been checked yet.{!view && " Open an experiment to check it."}</p>}
    {found && <><p><span className={"tag c-" + found.result}>{results[found.result]}</span> <small>against {found.against}, {when(found.when)}, with {found.texts}{found.quick && ", files only"}</small></p>
      <div className="copyChecks">{found.rows.map(r => <div key={r.id} className={r.ok === false || r.seen?.ok === false ? "bad" : r.ok || r.seen ? "good" : "open"}>{r.ok === false || r.seen?.ok === false ? <CircleSlash /> : r.ok || r.seen ? <CheckCircle2 /> : <Eye />}<div><strong>{r.name}</strong><span>{r.detail}</span><small>{r.why}</small></div>
        {r.ok === null && (r.seen ? <Button size="xs" variant="ghost" onClick={() => decide(r, null)}>You said {r.seen.ok ? "fine" : "not fine"}. Undo</Button> : <span className="row"><Button size="icon-xs" variant="secondary" title={`${r.name}: I looked, it is fine`} onClick={() => decide(r, true)} aria-label={`${r.name}: I looked, it is fine`}><Check /></Button><Button size="icon-xs" variant="secondary" title={`${r.name}: I looked, it is not fine`} onClick={() => decide(r, false)} aria-label={`${r.name}: I looked, it is not fine`}><X /></Button></span>)}</div>)}</div></>}
    <div className="row wrap">{again}{found && <><Button size="sm" variant="secondary" disabled={busy} onClick={ask}><Bot />{busy ? "Reading…" : "Ask the assistant"}</Button><CopyButton label="Copy for an agent" text={data!.report} /></>}{data && <CopyButton label="Copy the command" text={data.command} />}</div>
    {said && <div className="selection"><strong>{said.by}</strong><p className="pre">{said.text}</p><small>An opinion, not a measurement.</small></div>}<Problem text={error} /></section>
}
