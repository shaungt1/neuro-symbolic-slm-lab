/* What one stage uses. The cards of this experiment are on one side, the steps of an answer on the other.
   Drop a card in, or press its button. The lab knows where each one acts, so nobody has to choose a place. */
import { useState } from "react"
import { AlertTriangle, GraduationCap, GripVertical, Plus, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { CapabilityView, State, useCards } from "./Capabilities"
import { Problem, Tip } from "./parts"
import { enc, plural, say, send, type CapCards, type Change, type Stage, type View } from "./types"

/* `stage` supplies what the server worked out for the saved stage: what clashes, and the one training run that
   teaches every chosen capability. `value` is the draft of the form, `changes` what the draft does to the model, so that
   the same training is never added twice, and `done` passes on a changed capability. */
export function StageCapabilities({ view, stage, value, onChange, changes = [], useTraining, done, open }: { view: View; stage?: Pick<Stage, "conflicts" | "training">; value: string[]; onChange: (ids: string[]) => void; changes?: Change[]; useTraining?: (change: Change) => void; done: (v: View) => void; open?: (tab: string) => void }) {
  const { cards, frame, error, take, ready } = useCards(view), caps = view.experiment.capabilities, [over, hover] = useState(false), [shown, show] = useState(""), [failed, fail] = useState("")
  const inside = caps.filter(c => value.includes(c.id)), outside = caps.filter(c => !value.includes(c.id)), one = caps.find(c => c.id === shown), gone = value.filter(id => !caps.some(c => c.id === id))
  const add = (id: string) => { if (caps.some(c => c.id === id) && !value.includes(id)) onChange([...value, id]) }, drop = (id: string) => onChange(value.filter(x => x !== id))
  const share = async (on: boolean) => { fail(""); try { take(await send<CapCards>("PUT", `experiments/${view.experiment.id}/capabilities/${enc(shown)}/shared`, { on })) } catch (e) { fail(say(e)) } }
  const tile = (id: string, used: boolean) => { const c = caps.find(x => x.id === id)!, card = cards[id], own = card?.about?.provider.scope === "own"; return <div key={id} className={"capTile" + (own ? " own" : "")} draggable={!used} onDragStart={e => { e.dataTransfer.setData("text/plain", id); e.dataTransfer.effectAllowed = "copy" }}>
    {!used && <GripVertical aria-hidden />}<button className="capTileName" onClick={() => show(id)}><strong>{c.name}</strong><small>{card?.about ? `${frame?.methods.find(m => m.id === card.about!.method)?.name}. Runs on ${card.about.provider.name}` : "Its method is missing"}{c.training && ". Also trained"}</small></button>{card && <State card={card} />}
    {used ? <Button size="icon-sm" variant="ghost" aria-label={`Take ${c.name} out of this stage`} onClick={() => drop(id)}><X /></Button> : <Button size="icon-sm" variant="secondary" aria-label={`Put ${c.name} into this stage`} onClick={() => add(id)}><Plus /></Button>}</div> }
  const lanes = (frame?.places ?? []).map(p => ({ ...p, mine: inside.filter(c => cards[c.id]?.about?.place === p.id) })), missing = inside.filter(c => ready && !cards[c.id]?.about), plan = stage?.training
  // The server worked the training out for the saved stage. Once the draft teaches something else, that answer is old.
  const taught = inside.filter(c => c.training), current = plan?.ids.length === taught.length && taught.every(c => plan.ids.includes(c.id)), there = changes.some(c => c.pipeline === plan?.change?.pipeline)
  return <div className="capStage"><Problem text={error || failed} />
    {!caps.length ? <div className="stEmpty"><strong>This experiment has no capability yet</strong><p>Add one on the Capabilities tab and it appears here. A stage that only measures or changes the model needs none.</p>{open && <div><Button onClick={() => open("capabilities")}><Plus />Add a capability</Button></div>}</div> : <div className="capStageCols">
      <div><h4>Of this experiment<Tip title="Capabilities of this experiment">Only what was added to this experiment is listed. Click a name to open its whole card. Drag it to the right, or press the plus, to use it in this stage.</Tip></h4>{outside.map(c => tile(c.id, false))}{!outside.length && <p className="quiet">All of them are in this stage.</p>}</div>
      <div className={"capDrop" + (over ? " over" : "")} role="group" aria-label="Used in this stage" onDragOver={e => { e.preventDefault(); hover(true) }} onDragLeave={() => hover(false)} onDrop={e => { e.preventDefault(); hover(false); add(e.dataTransfer.getData("text/plain")) }}><h4>Used in this stage <small>{inside.length}</small></h4>
        {!inside.length && <p className="capDropHint">Drop a capability here. With none, the model is asked as it is.</p>}
        {lanes.filter(l => l.mine.length).map(l => <div className="capLane" key={l.id}><small title={l.text}>{l.name}</small>{l.mine.map(c => tile(c.id, true))}</div>)}{missing.length > 0 && <div className="capLane"><small>Cannot run now</small>{missing.map(c => tile(c.id, true))}</div>}
        {gone.map(id => <p className="failed row" key={id}>{id} is no longer in this experiment.<Button size="xs" variant="secondary" onClick={() => drop(id)}>Take it out</Button></p>)}</div></div>}
    {!!stage?.conflicts?.length && <div className="finding problem" role="alert"><AlertTriangle aria-hidden /><div><strong>These do not go together</strong><ul>{stage.conflicts.map(x => <li key={x}>{x}</li>)}</ul></div></div>}
    {taught.length > 0 && !current && <p className="quiet">Save this stage to see the training that teaches them.</p>}
    {plan && current && <div className="capTrain"><GraduationCap aria-hidden /><div><strong>{plan.names.join(", ")} {plan.names.length === 1 ? "is" : "are"} also taught to the model</strong><p>One training run with {plan.pipeline} teaches {plan.names.length === 1 ? "it" : `all ${plural(plan.names.length, "capability").replace("capabilitys", "capabilities")}`}, and makes one add-on.</p>{plan.disagree.map(x => <p className="failed" key={x}>{x}. Give them the same settings, or train them in separate stages.</p>)}</div>{there ? <small className="quiet">Already in this stage</small> : useTraining && plan.change && <Button size="sm" variant="secondary" disabled={!!plan.disagree.length} onClick={() => useTraining(plan.change!)}>Use this training</Button>}</div>}
    {one && cards[one.id] && <CapabilityView key={one.id} view={view} c={one} card={cards[one.id]} frame={frame} close={() => show("")} done={done} shared={share} />}</div>
}
