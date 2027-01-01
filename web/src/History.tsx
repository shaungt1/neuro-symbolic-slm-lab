/* What happened in an experiment, newest first, and everything that was asked in Chat. */
import { useEffect, useState, type ReactNode } from "react"
import { FlaskConical, Boxes, Database, Flag, LoaderCircle, MessageSquare, Target } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useKept } from "./session"
import { Problem, Tip } from "./parts"
import { get, say, type Past, type View } from "./types"

const KINDS = { data: ["Data", Database, "data"], model: ["Models", Boxes, "models"], test: ["Tests", Target, "tests"], stage: ["Stages", FlaskConical, "stages"], chat: ["Chats", MessageSquare, "history"], experiment: ["The experiment", Flag, "overview"] } as const
const day = (s: string) => new Date(s).toLocaleDateString(undefined, { dateStyle: "full" }), time = (s: string) => new Date(s).toLocaleTimeString(undefined, { timeStyle: "short" })

export function HistoryTab({ view, open, chats }: { view: View; open: (tab: string) => void; chats: ReactNode }) {
  const key = view.experiment.id, [rows, set] = useState<Past[]>(), [error, setError] = useState(""), [only, choose] = useKept(key + ".history", "all"), [most, more] = useState(60)
  const read = () => { get<Past[]>(`experiments/${key}/history`).then(r => { set(Array.isArray(r) ? r : []); setError("") }).catch(e => setError(say(e))) }
  useEffect(read, [key, view.experiment.updated])
  if (error) return <section><Problem text={"The history could not be read. " + error} /><div><Button size="sm" variant="secondary" onClick={read}>Try again</Button></div></section>
  if (!rows) return <section><p role="status"><LoaderCircle className="spin stInline" /> Reading the history…</p></section>
  const shown = rows.filter(r => only === "all" || r.kind === only), days = [...new Set(shown.slice(0, most).map(r => day(r.at)))]
  return <><section><h3>History<Tip title="History">
    <p>Everything that happened in this experiment, newest first, put together from the records themselves rather than from a log somebody has to remember to write.</p>
    <p>Files added and confirmed, models made, tests run, chats, and every go at a stage with whether it was kept or dropped.</p>
    <p>Use it to answer "when did this change, and what did we do next". Nothing here can be edited; it is what happened.</p></Tip></h3><p>Everything that happened in this experiment. It is put together from the saved files, models, tests, stages and chats. What was removed for good is not listed.</p>
    <div className="row wrap" role="group" aria-label="Show">{[["all", "Everything"], ...Object.entries(KINDS).map(([k, v]) => [k, v[0]])].map(([k, name]) => { const n = k === "all" ? rows.length : rows.filter(r => r.kind === k).length; return n > 0 && <Button key={k} size="sm" variant={only === k ? "default" : "secondary"} aria-pressed={only === k} onClick={() => choose(k)}>{name} <small>{n}</small></Button> })}</div>
    {only !== "chat" && days.map(d => <div key={d}><h4>{d}</h4><ol className="stPast">{shown.slice(0, most).filter(r => day(r.at) === d).map((r, i) => { const [name, Icon, tab] = KINDS[r.kind as keyof typeof KINDS] ?? KINDS.experiment; return <li key={r.at + r.link + i}><Icon aria-hidden /><div><strong>{r.title}</strong>{r.detail && <small>{r.detail}</small>}</div>{r.state && r.state !== "complete" && r.state !== "done" && <span className={"state " + r.state}>{r.state}</span>}<time dateTime={r.at}>{time(r.at)}</time><Button size="xs" variant="ghost" aria-label={`Open ${name}: ${r.title}`} onClick={() => r.kind === "chat" ? choose("chat") : open(tab)}>Open</Button></li> })}</ol></div>)}
    {only !== "chat" && shown.length > most && <div><Button size="sm" variant="secondary" onClick={() => more(most + 100)}>Show {Math.min(100, shown.length - most)} more</Button></div>}</section>
    {only === "chat" && chats}</>
}
