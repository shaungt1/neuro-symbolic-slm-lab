import { useState } from "react"
import { AnimatePresence, motion } from "motion/react"
import { ArrowRight, Boxes, ChevronRight, FlaskConical, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { useLab } from "./session"
import { modelsOf, plain, precision, size, type Model, type Summary, type Target } from "./types"

/* The models of one source: the shared originals, or everything one experiment works with and made. */
const inside = (e: Summary, models: Model[]) => models.filter(m => m.experiment === e.id || e.uses?.includes(m.id))

/* The models you can use where you are: those of the open experiment, or the originals when none is open.
   Another experiment is opened on the start screen, never by accident from this menu. */
export function ModelMenu({ chosen, choose, able }: { chosen?: string; choose: (m: Model) => void; able: (m: Model) => boolean }) {
  const { models, view, go } = useLab(), [find, setFind] = useState("")
  return <div className="menu2 one"><div className="choices"><div className="row spread wrap"><small>{view ? "Models of " + view.experiment.name : "Original models, no experiment is open"}</small>{view && <Button size="sm" variant="ghost" onClick={() => go("Experiment", "models")}>Add or remove</Button>}</div>
    <Search_ value={find} set={setFind} /><div className="choiceList"><Choices list={modelsOf(view, models)} find={find} able={able} on={chosen} choose={choose} empty={view ? "This experiment has no models yet. Add one first." : "No models yet. Load one first."} /></div></div></div>
}

const Search_ = ({ value, set }: { value: string; set: (v: string) => void }) => <label className="search row"><Search /><Input aria-label="Find a model" placeholder="Find a model" value={value} onChange={x => set(x.target.value)} /></label>

function Choices({ list, find, able, on, choose, empty }: { list: Model[]; find: string; able: (m: Model) => boolean; on?: string; choose: (m: Model) => void; empty: string }) {
  const shown = list.filter(m => (m.name + m.id).toLowerCase().includes(find.toLowerCase())).sort((a, b) => +(b.ready && able(b)) - +(a.ready && able(a)))
  return <>{shown.map(m => <button key={m.id} className={m.id === on ? "on" : ""} disabled={!m.ready || !able(m)} title={m.problem ?? (!m.ready ? "Not on this computer" : !able(m) ? "This file cannot be used here" : m.reason ?? "")} onClick={() => choose(m)}>
    <span><strong>{m.name}</strong><small>{m.original ? "original" : m.method === "format" ? "compressed" : m.method ?? "made here"} · {m.fixed ? m.quant || precision(m.fixed) : "16-bit"} · {size(m.bytes)}{m.layers ? ` · ${m.layers} layers` : ""}</small></span>{!m.ready ? <span className="tag s-no">missing</span> : <ArrowRight />}</button>)}
    {!shown.length && <p className="small">{find ? "Nothing matches." : empty}</p>}</>
}

/* The start screen only: first the source, then the model. Choosing a model of an experiment opens that experiment. */
function SourceMenu({ choose, able }: { choose: (m: Model, from: string | null) => void; able: (m: Model) => boolean }) {
  const { models, experiments } = useLab()
  const [source, setSource] = useState<string | null>(null), [find, setFind] = useState("")
  const e = experiments.find(x => x.id === source), list = e ? inside(e, models) : models.filter(m => !m.experiment)
  return <div className="menu2">
    <div className="sources" role="tablist" aria-label="Where from"><button role="tab" aria-selected={!e} className={e ? "" : "on"} onClick={() => setSource(null)}><Boxes /><span>Original models<small>the shared base models</small></span><ChevronRight /></button>
      {experiments.length > 0 && <small>Experiments</small>}{experiments.map(x => <button role="tab" aria-selected={x.id === source} key={x.id} className={x.id === source ? "on" : ""} onClick={() => setSource(x.id)}><FlaskConical /><span>{x.name}<small>{x.id}</small></span><ChevronRight /></button>)}</div>
    <div className="choices"><Search_ value={find} set={setFind} />
      <AnimatePresence mode="wait" initial={false}><motion.div key={source ?? "originals"} className="choiceList" initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -6 }} transition={{ duration: .13 }}>
        <Choices list={list} find={find} able={able} choose={m => choose(m, source)} empty={e ? "This experiment has no models yet. Open it and add some." : "No models yet. Load one first."} /></motion.div></AnimatePresence></div></div>
}

export function ModelPicker({ use, close, done }: { use: "Chat" | "Visualizer"; close: () => void; done: (t: Target, from: string | null) => void }) {
  const { go } = useLab()
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>{use === "Chat" ? "Which model do you want to talk to?" : "Which model do you want to open?"}</DialogTitle>
    <DialogDescription>Take an original by itself, or a model of an experiment together with everything that experiment adds to it.</DialogDescription>
    <SourceMenu able={m => use === "Visualizer" ? !!m.readable : m.can.includes("chat")} choose={(m, from) => done(plain(m), from)} />
    <div className="row spread"><Button variant="secondary" onClick={() => { close(); go("Models", "get") }}>Load another model</Button><Button variant="ghost" onClick={close}>Cancel</Button></div></DialogContent></Dialog>
}
