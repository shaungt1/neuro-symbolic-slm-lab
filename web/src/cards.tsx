/* What the shelves of the Library share: the data of a card, its editor, and the results written on it. */
import { useState } from "react"
import { Check } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Textarea } from "@/components/ui/textarea"
import { useLab } from "./session"
import { Problem } from "./parts"
import { say, send } from "./types"

export type Fit = { state: "yes" | "needs" | "no"; stop: string[]; lacks: string[]; tried: Tried[] }
export type Tried = { family: string; model: string; result: "works" | "mixed" | "fails"; what: string; evidence: string; date: string }
export type Method = {
  id: string; name: string; kind: string; status: string; version: number; made_by: string; tags: string[]; goal: string; how: string; run: string; preset: Record<string, string | number | boolean>
  check: string; controls: { name: string; why: string }[]; undo: string; sources: string[]; conflicts: string[]; changes: string; makes: string; described_by?: string; tried: Tried[]; targets: { kind: "improve" | "protect"; measure: string; text: string }[]; watches: string[]
  need_names: { kind: string; name: string; why: string; minimum: number; required: boolean }[]; fields: { name: string; label: string; help: string; advice: string }[]; problems: string[]; blocked: string | null; gaps: string[]; owner: string | null; fit?: Fit
}
export type Tool = { id: string; name: string; kind: string; use_for: string[]; what: string; status: string; why: string; licence: string; link: string; released: string; checked: string }
/* A measure card holds everything a reader needs to check the number themselves. All of it comes
   from library/measures/, and a measure marked ready cannot be saved without the last five. */
export type Measure = { id: string; name: string; group: string; answers: string; by: string; shape: string; better: string; unit: string; status: string; needs: string; formula: string; example: string; why: string; cost: string; caution: string }
export type Rubric = { id: string; name: string; question: string; passes: string; fails: string }
export type Family = { id: string; name: string; layout: string; chat: string; watch: string[]; tried: Tried[] }
export type Shelf = { methods: Method[]; tools: Tool[]; measures: Measure[]; rubrics: Rubric[]; families: Family[]; problems: { file: string; problem: string }[]; kinds: Record<string, string>; status: Record<string, string> }

export const results = { works: "worked", mixed: "unclear", fails: "failed" }
export const look = (s: string) => "tag" + (s === "proven" || s === "used" || s === "works" ? "" : s === "fails" || s === "avoid" || s === "retired" ? " s-no" : s === "trial" ? " s-runs" : " s-planned")
export const web = (x: string) => x.startsWith("https://")
export const text = (path: string) => fetch("/api/" + path).then(async r => { if (!r.ok) throw Error((await r.json().catch(() => null))?.detail ?? "Not found"); return r.text() })

export function Results({ rows }: { rows: Tried[] }) {
  const { go } = useLab()
  if (!rows.length) return null
  return <><h3>What happened when it was tried</h3>{rows.map(t => <div className="fileRow" key={t.model + t.evidence + t.what}><div><strong>{t.model}</strong><small>{t.what}. {t.date}. {web(t.evidence) ? <a href={t.evidence} target="_blank" rel="noreferrer">Source</a> : t.evidence.startsWith("test:") ? <button className="link" onClick={() => go("Tests")}>From a test in this lab</button> : "Written down in " + t.evidence}</small></div><span className={look(t.result)}>{results[t.result]}</span></div>)}</>
}

export function Editor({ title, start, close, saved, experiment, item, by }: { title: string; start: string; close: () => void; saved: () => void; experiment?: string | null; item?: string; by?: string }) {
  const [body, setBody] = useState(start), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  async function save() { setBusy(true); setError(""); try { await send("POST", "library/cards", { text: body, experiment: experiment ?? null, item: item ?? "", by: by ?? "" }); saved() } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>{title}</DialogTitle><DialogDescription>The lab checks every name and number in the card before it saves. A changed card gets a new version.</DialogDescription>
    <Textarea aria-label="Card" className="codeEdit" spellCheck={false} value={body} onChange={e => setBody(e.target.value)} /><Problem text={error} /><div className="row spread"><Button variant="secondary" onClick={close}>Cancel</Button><Button disabled={busy || !body.trim()} onClick={save}><Check />Check and save</Button></div></DialogContent></Dialog>
}


/* A card is written in short pieces. On the page each one is a whole sentence. */
export const dot = (s: string) => !s || /[.!?:]$/.test(s.trim()) ? s : s.trim() + "."

/* What a status means, in words that say something by themselves. */
export const STATUS: Record<string, [string, string]> = {
  idea: ["Not built yet", "It is written down as a good idea. There is nothing to run yet."],
  draft: ["Described, never run", "It can be described or run, but nobody has tested it in this lab."],
  trial: ["Runs here", "You can use it now. It has not been proven on a real set of questions in this lab yet, so test it on your own task."],
  proven: ["Proven here", "It runs, and it passed a real test in this lab, on the models listed under its results."],
  retired: ["Given up", "It is kept so that nobody starts it again without knowing why it was given up."],
}
export const Status = ({ of: s }: { of: string }) => <span className={look(s)} title={STATUS[s]?.[1]}>{STATUS[s]?.[0] ?? s}</span>
