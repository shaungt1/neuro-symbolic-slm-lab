import { useState } from "react"
import { AnimatePresence, motion } from "motion/react"
import { ArrowRight, Boxes, ChevronRight, FlaskConical, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { useLab } from "./session"
import { plain, precision, size, type Model, type Summary, type Target } from "./types"

/* The models of one source: the shared originals, or everything one experiment works with and made. */
const inside = (e: Summary, models: Model[]) => models.filter(m => m.experiment === e.id || e.uses?.includes(m.id))

/* First the source, then the model. Used in the Chat drop-down and on the start screen. */
export function ModelMenu({ from, chosen, choose, able }: { from: string | null; chosen?: string; choose: (m: Model, from: string | null) => void; able: (m: Model) => boolean }) {
  const { models, experiments } = useLab()
  const [source, setSource] = useState<string | null>(from), [find, setFind] = useState("")
  const e = experiments.find(x => x.id === source), list = (e ? inside(e, models) : models.filter(m => !m.experiment)).filter(m => (m.name + m.id).toLowerCase().includes(find.toLowerCase())).sort((a, b) => +(b.ready && able(b)) - +(a.ready && able(a)))
  return <div className="menu2">
    <div className="sources" role="tablist" aria-label="Where from"><button role="tab" aria-selected={!e} className={e ? "" : "on"} onClick={() => setSource(null)}><Boxes /><span>Original models<small>the shared base models</small></span><ChevronRight /></button>
      {experiments.length > 0 && <small>Experiments</small>}{experiments.map(x => <button role="tab" aria-selected={x.id === source} key={x.id} className={x.id === source ? "on" : ""} onClick={() => setSource(x.id)}><FlaskConical /><span>{x.name}<small>{x.id}</small></span><ChevronRight /></button>)}</div>
    <div className="choices"><label className="search row"><Search /><input aria-label="Find a model" placeholder="Find a model" value={find} onChange={x => setFind(x.target.value)} /></label>
      <AnimatePresence mode="wait" initial={false}><motion.div key={source ?? "originals"} className="choiceList" initial={{ opacity: 0, x: 10 }} animate={{ opacity: 1, x: 0 }} exit={{ opacity: 0, x: -6 }} transition={{ duration: .13 }}>
        {list.map(m => <button key={m.id} className={m.id === chosen && source === from ? "on" : ""} disabled={!m.ready || !able(m)} title={m.problem ?? (!m.ready ? "Not on this computer" : !able(m) ? "This file cannot be used here" : m.reason ?? "")} onClick={() => choose(m, source)}>
          <span><strong>{m.name}</strong><small>{m.original ? "original" : m.method === "format" ? "compressed" : m.method ?? "made here"} · {m.fixed ? m.quant || precision(m.fixed) : "16-bit"} · {size(m.bytes)}{m.layers ? ` · ${m.layers} layers` : ""}</small></span>{!m.ready ? <span className="tag s-no">missing</span> : <ArrowRight />}</button>)}
        {!list.length && <p className="small">{find ? "Nothing matches." : e ? "This experiment has no models yet. Add some on its Models page." : "No models yet. Load one first."}</p>}</motion.div></AnimatePresence></div></div>
}

export function ModelPicker({ use, close, done }: { use: "Chat" | "Visualizer"; close: () => void; done: (t: Target, from: string | null) => void }) {
  const { go } = useLab()
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="sm:max-w-3xl"><DialogTitle>{use === "Chat" ? "Which model do you want to talk to?" : "Which model do you want to open?"}</DialogTitle>
    <DialogDescription>Take an original by itself, or a model of an experiment together with everything that experiment adds to it.</DialogDescription>
    <ModelMenu from={null} able={m => use === "Visualizer" ? m.fixed !== "onnx" : m.can.includes("chat")} choose={(m, from) => done(plain(m), from)} />
    <div className="row spread"><Button variant="secondary" onClick={() => { close(); go("Models", "get") }}>Load another model</Button><Button variant="ghost" onClick={close}>Cancel</Button></div></DialogContent></Dialog>
}
