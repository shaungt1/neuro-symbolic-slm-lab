import { useEffect, useState } from "react"
import { BarChart3, DownloadCloud, LoaderCircle, TableProperties } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Textarea } from "@/components/ui/textarea"
import { Pick } from "./Pick"
import { useLab } from "./session"
import { Label, ListInput, Problem, Tip } from "./parts"
import { get, plural, say, send, type Held, type Resource, type Task, type View } from "./types"

type Source = { token?: string; file?: string; repo?: string; config?: string; split?: string }
type Recipe = { to: string; prompt: string; answer: string; after: string; if_empty: string; options: string; accept: string; context: string; group: string; id: string; scoring: string; labels: string[]; shortest: number; instructions: string }
type Row = { prompt: string; answer?: unknown; context?: string; group?: string }
type Seen = { rows: Row[]; usable: number; looked: number; problems: string[] }
type Look = Seen & { source: Source; name: string; part: string; total: number; columns: { name: string; example: string }[]; recipe: Recipe; known: boolean; licence?: string; parts?: { config: string; split: string }[] }
const show = (x: unknown) => typeof x === "string" ? x : x == null ? "—" : JSON.stringify(x)

/* Say which column is what, and see at once what the rows become. */
export function Match({ view, source, close, done }: { view: View; source: Source; close: () => void; done: (h: Held) => void }) {
  const { kinds } = useLab()
  const [found, setFound] = useState<Look>(), [recipe, setRecipe] = useState<Recipe>(), [seen, setSeen] = useState<Seen>(), [take, setTake] = useState(100), [split, setSplit] = useState("development"), [busy, setBusy] = useState(true), [error, setError] = useState("")
  const start = (s: Source) => { setBusy(true); setError(""); send<Look>("POST", "imports/look", s).then(l => { setFound(l); setRecipe(l.recipe); setSeen(l) }).catch(e => setError(say(e))).finally(() => setBusy(false)) }
  useEffect(() => start(source), [])
  useEffect(() => {
    if (!found || !recipe || recipe === found.recipe) return
    let late = false
    const wait = setTimeout(() => send<Seen>("POST", "imports/try", { source: found.source, recipe }).then(s => { if (!late) { setSeen(s); setError("") } }).catch(e => { if (!late) setError(say(e)) }), 350)
    return () => { late = true; clearTimeout(wait) }
  }, [recipe])
  const put = (part: Partial<Recipe>) => setRecipe(r => r && { ...r, ...part })
  async function bring() { setBusy(true); setError(""); try { done(await send<Held>("POST", `experiments/${view.experiment.id}/imports`, { source: found!.source, recipe, take, split })); close() } catch (e) { setError(say(e)); setBusy(false) } }
  const column = (k: "prompt" | "answer" | "context" | "group" | "options" | "accept", text: string, tip: string, none?: string) => <Label text={text} tip={tip}><Pick aria-label={text} value={recipe![k]} onChange={e => put({ [k]: e.target.value })}>{none !== undefined && <option value="">{none}</option>}{!found!.columns.some(c => c.name === recipe![k]) && recipe![k] && <option value={recipe![k]}>{recipe![k]}</option>}{found!.columns.map(c => <option key={c.name} value={c.name}>{c.name}{c.example && ": " + c.example.slice(0, 40)}</option>)}</Pick></Label>
  const questions = recipe?.to === "questions", open = found?.source.repo
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-4xl"><DialogTitle>Match the columns{found && ` of ${found.name}`}</DialogTitle><DialogDescription>{found ? <>{plural(found.total, "row")}{found.part && ` in ${found.part}`}{found.licence && `. Licence: ${found.licence}`}. {found.known ? "The lab knows this set, so everything is filled in." : "The lab guessed. Correct it where needed."}</> : "Reading the first rows"}</DialogDescription>
    {!found && !error && <LoaderCircle className="spin" />}
    {found && recipe && <><div className="fields">
      {found.parts && found.parts.length > 1 && <Label text="Part of the set" tip="Use a test or validation part. Models were often trained on the training part."><Pick aria-label="Part of the set" value={found.part} onChange={e => { const p = found.parts!.find(p => `${p.config}/${p.split}` === e.target.value)!; start({ repo: found.name, ...p }) }}>{found.parts.map(p => <option key={p.config + p.split}>{p.config}/{p.split}</option>)}</Pick></Label>}
      <Label text="It becomes"><Pick aria-label="It becomes" value={recipe.to} onChange={e => put({ to: e.target.value })}>{kinds?.resources.filter(k => ["questions", "training", "calibration", "examples"].includes(k.id)).map(k => <option key={k.id} value={k.id}>{k.name}</option>)}</Pick></Label>
      {questions && <Label text="Purpose" tip={kinds?.splits[split]}><Pick aria-label="Purpose of the set" value={split} onChange={e => setSplit(e.target.value)}>{Object.keys(kinds?.splits ?? {}).map(s => <option key={s}>{s}</option>)}</Pick></Label>}
      {open && <Label text="How many rows" tip="A random sample from pages spread over the whole set. Nothing else is downloaded."><Input type="number" min={1} max={1000} value={take} onChange={e => setTake(+e.target.value)} /></Label>}</div>
      <div className="fields">{column("prompt", "Question", "The column with the text for the model.")}{column("answer", "Right answer", "Leave it out to mark by hand.", "None")}{column("context", "Background", "A text the question is about.", "None")}{column("group", "Topic", "Scores can be split by topic.", "None")}{column("options", "Choices", "For multiple choice. They are added to the question as A, B, C, and the right answer becomes a letter.", "None")}{column("accept", "Also right", "Other answers that count.", "None")}</div>
      <details><summary>Fine settings</summary><div className="stack"><Label text="Question in your own words" tip="Put column names in curly brackets, for example: Text: {passage} Statement: {claim}. {choices} adds the choices."><Textarea aria-label="Question in your own words" value={recipe.prompt} onChange={e => put({ prompt: e.target.value })} /></Label>
        <div className="fields"><Label text="Use only what follows" tip="Some sets explain first and write the answer after a mark, such as ####."><Input value={recipe.after} onChange={e => put({ after: e.target.value })} /></Label><Label text="If there is no answer" tip="For example unknown, for questions that cannot be answered. Empty rows are left out otherwise."><Input value={recipe.if_empty} onChange={e => put({ if_empty: e.target.value })} /></Label><Label text="Shortest question" tip="Leave out rows with fewer characters."><Input type="number" min={0} value={recipe.shortest} onChange={e => put({ shortest: +e.target.value })} /></Label></div></div></details>
      {questions && <div className="stack"><Label text="Instructions for the model" tip="Sent with every question of this set. {labels} is replaced by the allowed answers."><Textarea aria-label="Instructions for the model" value={recipe.instructions} onChange={e => put({ instructions: e.target.value })} /></Label><div className="fields"><Label text="An answer is right when" tip={kinds?.scoring[recipe.scoring]}><Pick aria-label="An answer is right when" value={recipe.scoring} onChange={e => put({ scoring: e.target.value })}>{Object.entries(kinds?.scoring ?? {}).map(([k, text]) => <option key={k} value={k}>{text}</option>)}</Pick></Label>
        {recipe.scoring === "label" && <Label text="Allowed answers" tip="Separate them with commas. Leave it empty to allow every answer that occurs."><ListInput value={recipe.labels} onChange={labels => put({ labels })} /></Label>}</div></div>}
      <h4>What the first rows become</h4>{seen?.rows.length ? <div className="table short"><table><thead><tr><th>Question</th><th>Right answer</th><th>Topic</th></tr></thead><tbody>{seen.rows.map((r, i) => <tr key={i}><td className="clamp">{r.context && <small>{r.context.slice(0, 160)}…</small>}{r.prompt.slice(0, 400)}</td><td>{show(r.answer).slice(0, 120)}</td><td>{r.group ?? "—"}</td></tr>)}</tbody></table></div> : <p className="note">None of the first rows can be used with these settings.</p>}
      {seen && <p className="small">{seen.usable} of the first {seen.looked} rows can be used.{seen.problems.length > 0 && ` ${seen.problems.slice(0, 2).join(". ")}.`}</p>}
      {open && <p className="note">Models may have seen public questions while they were trained. Use such a set to compare before and after a change, not to prove how clever a model is.</p>}</>}
    <Problem text={error} /><div className="row"><Button disabled={busy || !seen?.usable} onClick={bring}>{busy && <LoaderCircle className="spin" />}Take {open ? plural(take, "row") : "these rows"}</Button><Button variant="secondary" onClick={close}>Cancel</Button></div></DialogContent></Dialog>
}

/* Known public sets come with everything filled in. Any other set on Hugging Face can be named. */
export function PublicSet({ view, onHeld }: { view: View; onHeld: (h: Held) => void }) {
  const [sets, setSets] = useState<{ id: string; name: string; what: string; use_for: string[]; licence: string; link: string; why: string }[]>([]), [pick, setPick] = useState(""), [other, setOther] = useState(""), [open, setOpen] = useState<string>()
  useEffect(() => { get<{ tools: (typeof sets[0] & { recipe: unknown })[] }>("library").then(l => setSets(l.tools.filter(t => t.recipe))).catch(() => undefined) }, [])
  const one = sets.find(s => s.id === pick), repo = one ? one.link.split("/datasets/")[1] : other.trim()
  return <section><div className="stack"><p>Well-known sets with right answers, for example to see whether a compressed model still calculates, follows rules or reads a text correctly. Only the rows you ask for are fetched from Hugging Face.</p>
    <div className="fields"><Label text="Set"><Pick aria-label="Public set" value={pick} onChange={e => setPick(e.target.value)}><option value="">Another one…</option>{sets.map(s => <option key={s.id} value={s.id}>{s.name}: {s.use_for.join(", ")}</option>)}</Pick></Label>{!one && <Label text="Name on Hugging Face"><Input placeholder="owner/name" value={other} onChange={e => setOther(e.target.value)} /></Label>}</div>
    {one && <p className="small">{one.what} {one.why && one.why + "."} Licence: {one.licence}.</p>}
    <div><Button size="sm" variant="secondary" disabled={!repo.includes("/")} onClick={() => setOpen(repo)}><DownloadCloud />Look at it</Button></div></div>
    {open && <Match view={view} source={{ repo: open }} close={() => setOpen(undefined)} done={onHeld} />}</section>
}

/* A question set can be marked in its own way, so different kinds of questions fit in one experiment. */
export function Marking({ view, file, save }: { view: View; file: Resource; save: (marking: Task | null) => void }) {
  const { kinds } = useLab(), [own, set] = useState<Task | null>(file.marking ?? null), [open, setOpen] = useState(false)
  return <><Button size="sm" variant="secondary" onClick={() => setOpen(true)}><TableProperties />How it is marked</Button>{open && <Dialog open onOpenChange={setOpen}><DialogContent className="sm:max-w-2xl"><DialogTitle>How {file.name} is marked</DialogTitle><DialogDescription>Normally like the whole experiment. A set with another kind of answers can have its own way.</DialogDescription>
    <label className="row toggle"><Switch aria-label="Mark these answers the way this file says, not the way this experiment does" checked={!!own} onCheckedChange={v => set(v ? file.marking ?? view.experiment.task : null)} /><span><strong>This set has its own way</strong><small>Tests that are finished keep the way they were asked.</small></span></label>
    {own && <><Label text="Instructions for the model"><Textarea aria-label="Instructions of this set" value={own.instructions} onChange={e => set({ ...own, instructions: e.target.value })} /></Label><div className="fields"><Label text="An answer is right when"><Pick aria-label="Marking of this set" value={own.scoring} onChange={e => set({ ...own, scoring: e.target.value })}>{Object.entries(kinds?.scoring ?? {}).map(([k, text]) => <option key={k} value={k}>{text}</option>)}</Pick></Label>{own.scoring === "label" && <Label text="Allowed answers"><ListInput value={own.labels} onChange={labels => set({ ...own, labels })} /></Label>}{own.scoring === "label" && <Label text="The answer that matters most"><Input value={own.positive} onChange={e => set({ ...own, positive: e.target.value })} /></Label>}</div></>}
    <div><Button size="sm" onClick={() => { save(own); setOpen(false) }}>Save</Button></div></DialogContent></Dialog>}</>
}

type Spread = { least: number; middle: number; high: number; most: number } | null
type Profile = { files: { id: string; name: string; kind: string; split: string | null; rows: number; unanswered: number; question: Spread; answer: Spread; kinds: number; answers: [string, number][]; groups: { name: string; rows: number; answers: Record<string, number> }[]; smallest: number | null }[] }
const Counts = ({ title, rows, total }: { title: string; rows: [string, number][]; total: number }) => { const most = Math.max(...rows.map(r => r[1])); return <div className="counts"><h4>{title}</h4>{rows.slice(0, 12).map(([name, n]) => <div key={name} title={`${name}: ${n} of ${total}`}><span>{name}</span><i><b style={{ width: 100 * n / most + "%" }} /></i><small>{n}</small></div>)}{rows.length > 12 && <small>and {rows.length - 12} more</small>}</div> }

export function DataProfile({ view }: { view: View }) {
  const [p, set] = useState<Profile>(), [busy, setBusy] = useState(false), [error, setError] = useState(""), key = view.experiment.id
  useEffect(() => set(undefined), [view.experiment.updated])
  if (!view.experiment.resources.some(r => ["questions", "training", "calibration", "examples"].includes(r.kind))) return null
  return <section><div className="row spread wrap"><h3><BarChart3 />What is in the data<Tip title="What is in the data">How much there is, how long it is, and which answers and topics it covers. Use it to find what is missing.</Tip></h3><Button size="sm" variant="secondary" disabled={busy} onClick={async () => { setBusy(true); setError(""); try { set(await get(`experiments/${key}/explore`)) } catch (e) { setError(say(e)) } finally { setBusy(false) } }}>{busy ? <LoaderCircle className="spin" /> : <BarChart3 />}Show</Button></div><Problem text={error} />
    {p?.files.map(f => <div className="dataFile" key={f.id}><h4>{f.name}</h4><p className="small">{plural(f.rows, "row")}{f.unanswered > 0 && `, ${f.unanswered} without an answer`}.{f.question && ` Questions have ${f.question.least} to ${f.question.most} words, half of them under ${f.question.middle + 1}.`}{f.kinds > 0 && !f.answers.length && ` ${f.kinds} different answers.`}{f.smallest != null && <> This many questions can show a gain of about {Math.max(1, Math.round(f.smallest * 100))} points or more.<Tip title="How much is enough?">Worked out for a change that turns one answer in five from right to wrong or back. With four times as many questions you can see a difference half as big.</Tip></>}</p>
      <div className="countsRow">{f.answers.length > 0 && <Counts title="Right answers" rows={f.answers} total={f.rows} />}{f.groups.length > 0 && <Counts title="Topics" rows={f.groups.map(g => [g.name, g.rows])} total={f.rows} />}</div></div>)}</section>
}
