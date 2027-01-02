/* "Model versions": what was made from what, as a family tree. One click makes a version the model you work on. */
import { useEffect, useState, type ReactNode } from "react"
import { Hammer, Info, Layers3, MessageSquare, Pencil, Puzzle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { ModelDetails } from "./Details"
import { Label, Problem } from "./parts"
import { useLab } from "./session"
import { taskOf, type Manual } from "./manual"
import { get, modelsOf, percent, plain, precision, say, send, size, type Model, type Test, type View } from "./types"

function Rename({ model, close }: { model: Model; close: () => void }) {
  const { refresh } = useLab(), [name, setName] = useState(model.name), [note, setNote] = useState(model.note ?? ""), [error, setError] = useState("")
  const save = async () => { setError(""); try { await send("PUT", `models/${model.id}/notes`, { tags: model.tags ?? [], note, title: name.trim() === model.id ? "" : name.trim() }); refresh(); close() } catch (e) { setError(say(e)) } }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent><DialogTitle>Rename {model.name}</DialogTitle>
    <DialogDescription>This changes the name that the lab shows. The folder on the drive keeps its name, {model.id}, so that tests and later versions still find it.</DialogDescription>
    <Label text="Name"><Input aria-label="Name" value={name} maxLength={80} onChange={e => setName(e.target.value)} /></Label>
    <Label text="Note, for example what it is good at"><Input aria-label="Note" value={note} maxLength={2000} onChange={e => setNote(e.target.value)} /></Label><Problem text={error} />
    <div className="row spread"><Button variant="secondary" onClick={close}>Cancel</Button><Button disabled={!name.trim()} onClick={save}>Save the name</Button></div></DialogContent></Dialog>
}

export function Versions({ view, manual, current, workOn }: { view: View; manual: Manual; current?: string; workOn: (id: string) => void }) {
  const { models, go, update, visualize, openPipeline } = useLab()
  const [tests, setTests] = useState<Test[]>([]), [naming, rename] = useState<Model>(), [about, tell] = useState<Model>(), [error, setError] = useState("")
  useEffect(() => { get<Test[]>("tests?experiment=" + view.experiment.id).then(t => setTests(Array.isArray(t) ? t : [])).catch(e => setError("The test results could not be read. " + say(e))) }, [view.experiment.id, models.length])
  const mine = modelsOf(view, models), ids = new Set(mine.map(m => m.id)), largest = Math.max(1, ...mine.map(m => m.bytes))
  const best = (id: string, adapter: string | null = null) => tests.filter(t => t.target?.model === id && (t.target?.adapter ?? null) === adapter && t.summary?.accuracy != null).sort((a, b) => b.created.localeCompare(a.created))[0]
  const score = (t?: Test) => t ? <span>Last test: <b>{percent(t.summary!.accuracy)}</b> right, {t.summary!.correct} of {t.summary!.graded} questions ({t.set_name ?? t.set})</span> : <span>Not tested yet</span>
  const node = (m: Model): ReactNode => {
    const from = mine.find(x => x.id === m.parent), children = mine.filter(x => x.parent === m.id && x.id !== m.id), way = m.method ? taskOf(manual, m.method)?.name ?? m.method : ""
    const less = from && from.bytes ? Math.round(100 - 100 * m.bytes / from.bytes) : 0, addOns = m.adapters.filter(a => view.adapters.includes(a))
    return <li key={m.id}><article className={"plVersion" + (m.id === current ? " on" : "")} aria-label={m.name}><div className="row spread wrap"><div><h3>{m.name}</h3><p className="small">{m.original ? "Original. It is never changed." : `Made from ${from?.name ?? m.parent ?? "another model"}${way ? ` by: ${way}` : ""}.`}{m.reason && ` Why: ${m.reason}`}</p></div>{m.id === current ? <span className="tag">You are working on this</span> : m.ready ? <Button size="sm" onClick={() => workOn(m.id)}><Hammer />Work on this</Button> : <span className="tag">Not on this computer</span>}</div>
      <div className="plSize" title="Size compared with the largest version here"><i><b style={{ width: Math.max(2, 100 * m.bytes / largest) + "%" }} /></i><span>{size(m.bytes)}{less > 0 ? `, ${less}% smaller than ${from!.name}` : less < 0 ? `, ${-less}% larger than ${from!.name}` : ""}</span></div>
      <p className="small plFacts"><span>{m.fixed ? m.quant ? "Stored as " + m.quant : precision(m.fixed) : "Stored with 16 bits"}</span>{m.layers != null && <span>{m.layers} layers</span>}{score(best(m.id))}{m.checked === "failed" && <span className="failed">Its check found a fault</span>}{m.checked === "passed" && <span>Its check passed</span>}</p>{m.note && <p className="small"><b>Note:</b> {m.note}</p>}{m.problem && <Problem text={m.problem} />}
      <div className="row wrap">{m.readable && <Button size="sm" variant="secondary" onClick={() => visualize(m.id, !m.original)}><Layers3 />{m.original ? "See its layers" : "See what changed"}</Button>}{m.ready && m.can.includes("chat") && <Button size="sm" variant="secondary" onClick={() => { update({ targets: [plain(m)] }); go("Chat") }}><MessageSquare />Ask it something</Button>}{!m.original && <Button size="sm" variant="ghost" onClick={() => rename(m)}><Pencil />Rename</Button>}<Button size="sm" variant="ghost" onClick={() => tell(m)}><Info />All details</Button></div></article>
      {(children.length > 0 || addOns.length > 0) && <ul>{addOns.map(a => <li key={a}><article className="plVersion addOn" aria-label={a}><div className="row"><Puzzle /><div><h3>{a}</h3><p className="small">An add-on (adapter) for {m.name}, made by training. The model itself did not change.</p></div></div><p className="small plFacts">{score(best(m.id, a))}</p>
        <div className="row wrap"><Button size="sm" variant="secondary" onClick={() => { update({ targets: [{ ...plain(m), adapter: a }] }); go("Chat") }}><MessageSquare />Ask the model with it</Button><Button size="sm" variant="secondary" onClick={() => openPipeline("merge", { model: m.id, adapter: a })}><Hammer />Build it into the model</Button></div></article></li>)}{children.map(node)}</ul>}</li>
  }
  return <section><h2>Model versions</h2><p>Every version belongs to this experiment. A line leads from a model to what was made from it. Press <b>Work on this</b> to apply the next change to that version.</p><Problem text={error} />
    {mine.length ? <ul className="plTree">{mine.filter(m => !m.parent || !ids.has(m.parent) || m.parent === m.id).map(node)}</ul> : <p>This experiment has no models yet. <button className="link" onClick={() => go("Models", "get")}>Add one</button></p>}
    {naming && <Rename model={naming} close={() => rename(undefined)} />}{about && <ModelDetails model={about} close={() => tell(undefined)} />}</section>
}
