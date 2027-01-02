import { useEffect, useMemo, useRef, useState, type PointerEvent } from "react"
import { AnimatePresence, motion } from "motion/react"
import { ArchiveRestore, ArrowRight, Boxes, CircleHelp, Copy, FlaskConical, FolderInput, Gauge, GitCompareArrows, GraduationCap, HardDriveDownload, Layers3, MessageSquare, Minimize2, Plus, Puzzle, Search, type LucideIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { SetUpAgain } from "./Again"
import { useLab } from "./session"
import { ModelPicker } from "./Picker"
import { Wave } from "./Wave"
import { Problem } from "./parts"
import { get, plural, say, upload, when, type Summary } from "./types"

/* Every goal has its own colours and icon, here and wherever an experiment is shown. */
export const looks: Record<string, [LucideIcon, string]> = {
  measure: [Gauge, "mint"], compare: [GitCompareArrows, "blue"], capability: [Puzzle, "violet"],
  optimize: [Minimize2, "amber"], train: [GraduationCap, "rose"], open: [CircleHelp, "grey"],
}
const rise = { hidden: { opacity: 0, y: 18 }, shown: { opacity: 1, y: 0, transition: { type: "spring", stiffness: 260, damping: 26 } } } as const
/* The light on a card follows the pointer. */
const glow = (e: PointerEvent<HTMLElement>) => { const r = e.currentTarget.getBoundingClientRect(); e.currentTarget.style.setProperty("--x", e.clientX - r.left + "px"); e.currentTarget.style.setProperty("--y", e.clientY - r.top + "px") }

/* Small drawings, one for each tool. */
const art = {
  create: <svg viewBox="0 0 120 64" aria-hidden><path className="a1" d="M18 46C36 46 34 18 58 18s24 28 44 28" /><path className="a2" d="M18 46h84" /><circle cx="18" cy="46" r="5" /><circle cx="58" cy="18" r="7" className="big" /><circle cx="102" cy="46" r="5" /></svg>,
  chat: <svg viewBox="0 0 120 64" aria-hidden><rect x="10" y="8" width="58" height="19" rx="9" className="a2 f" /><rect x="46" y="35" width="64" height="21" rx="10" className="a1 f" /><path className="a2" d="M20 17.500h34" /><path className="a1 type" d="M57 45.500h42" /></svg>,
  look: <svg viewBox="0 0 120 64" aria-hidden>{[0, 1, 2, 3, 4, 5].map(i => <rect key={i} x={10 + i * 17.5} y={12 + Math.abs(2.5 - i) * 3} width="11" height={40 - Math.abs(2.5 - i) * 6} rx="4" className={i % 3 === 2 ? "a2 f bar" : "a1 f bar"} style={{ animationDelay: i * 90 + "ms" }} />)}<path className="a2" d="M4 32h112" strokeDasharray="2 4" /></svg>,
  load: <svg viewBox="0 0 120 64" aria-hidden><path className="a1 drop" d="M60 4v28m-10-10 10 10 10-10" /><rect x="22" y="38" width="76" height="18" rx="6" className="a2 f" /><circle cx="86" cy="47" r="2.5" /><path className="a2" d="M32 47h30" /></svg>,
}

export function Home() {
  const { experiments, refresh, load, go, create, visualize, last, online, busy, models, openHelp } = useLab()
  const [picking, pick] = useState<"Chat" | "Visualizer">(), [find, setFind] = useState(""), [hits, setHits] = useState<string[]>([])
  const zip = useRef<HTMLInputElement>(null)
  useEffect(() => { setHits([]); if (find.trim().length < 2) return; const t = setTimeout(() => get<{ id: string }[]>("search?q=" + encodeURIComponent(find)).then(h => setHits(h.map(x => x.id))).catch(() => undefined), 250); return () => clearTimeout(t) }, [find])
  const shown = useMemo(() => experiments.filter(e => !find.trim() || (e.id + e.name + e.question + e.description).toLowerCase().includes(find.trim().toLowerCase()) || hits.includes(e.id)).sort((a, b) => +(b.id === last) - +(a.id === last) || b.updated.localeCompare(a.updated)), [experiments, find, hits, last])
  const [back, setBack] = useState(""), [problem, setProblem] = useState(""), [reusing, again] = useState(false)
  const restore = async (file?: File) => {
    if (!file) return
    setProblem(""); setBack("Bringing it back …")
    try {
      const r = await upload<{ id: string; was: string; name: string; changed: string[] }>("experiments/restore", file)
      setBack(`${r.name} is back as ${r.id}.${r.id !== r.was ? ` Its old number ${r.was} is taken here.` : ""}${r.changed.length ? ` Not the same as when they were added: ${r.changed.join(", ")}.` : ""}`); refresh()
    } catch (e) { setBack(""); setProblem(say(e)) }
  }
  const open = async (id: string) => { await load(id); go("Experiment") }
  const ready = models.filter(m => m.ready && !m.experiment).length
  const tools = [
    { name: "Create an experiment", text: "Say what you want to find out. The setup collects the models, data and tools for it.", icon: FlaskConical, look: "mint", art: art.create, run: create },
    { name: "Chat with a model", text: "Ask one or several models directly, or run a whole list of questions.", icon: MessageSquare, look: "blue", art: art.chat, run: () => pick("Chat") },
    { name: "Visualize a model", text: "Open a model layer by layer. Move, remove and measure its parts.", icon: Layers3, look: "violet", art: art.look, run: () => pick("Visualizer") },
    { name: "Load a model", text: `Add one from a drive or download it. ${ready ? plural(ready, "original") + " here now." : ""}`, icon: HardDriveDownload, look: "amber", art: art.load, run: () => go("Models", "get") },
  ]
  return <div className="home"><h1 className="sr-only">NeuroSLM Lab</h1>
    <div className="homeWave" aria-hidden><Wave /></div>
    <motion.div className="tools4" data-guide="home.tools" initial="hidden" animate="shown" variants={{ shown: { transition: { staggerChildren: .07 } } }}>
      {tools.map(t => <motion.button key={t.name} variants={rise} whileHover={{ y: -5 }} whileTap={{ scale: .985 }} className={"tool look-" + t.look} onPointerMove={glow} disabled={!online || (busy && t.look !== "blue")} onClick={t.run}>
        <span className="toolArt">{t.art}</span><span className="toolIcon"><t.icon /></span><strong>{t.name}</strong><span>{t.text}</span><ArrowRight className="toolGo" /></motion.button>)}
    </motion.div>
    <motion.div className="divide" initial={{ scaleX: .2, opacity: 0 }} animate={{ scaleX: 1, opacity: 1 }} transition={{ duration: .7, ease: "easeOut" }} />
    <div className="row spread wrap homeHead"><h2>Experiments<small>{experiments.length}</small></h2>
      {experiments.length > 0 && <label className="search row"><Search /><Input aria-label="Find an experiment" placeholder="Find by name, question or notes" value={find} onChange={e => setFind(e.target.value)} /></label>}
      <Button size="sm" variant="secondary" data-guide="home.restore" disabled={!online} title="The zip from Export on an experiment page. It never replaces an experiment that is here." onClick={() => zip.current?.click()}><ArchiveRestore />Bring back a saved one</Button>
      <input ref={zip} type="file" accept=".zip" hidden aria-label="Choose the zip of an experiment" onChange={e => { restore(e.target.files?.[0]); e.target.value = "" }} /></div>
    {back && <p className="small" role="status">{back}</p>}<Problem text={problem} />
    {busy && <p className="note small">A model is answering. Opening another experiment is possible again when it has finished.</p>}
    <motion.div className="exps" data-guide="home.experiments" initial="hidden" animate="shown" variants={{ shown: { transition: { staggerChildren: .045, delayChildren: .2 } } }}>
      <AnimatePresence mode="popLayout">{shown.map(e => <Tile key={e.id} e={e} last={e.id === last} disabled={busy} open={() => open(e.id)} />)}</AnimatePresence>
      {!find && <motion.button layout variants={rise} className="exp blank" disabled={!online} onClick={create}><Plus /><strong>New experiment</strong><span>Only a name is needed to begin.</span></motion.button>}
      {/* The second way in. Everything written into an experiment can be used again in the next
          one, and typing a scorecard out a second time is how two experiments end up measuring
          almost, but not quite, the same thing. */}
      {!find && experiments.length > 0 && <motion.button layout variants={rise} className="exp blank" disabled={!online} onClick={() => again(true)}><Copy /><strong>Start from another experiment</strong><span>Bring over what it measures, what it works inside and the shape of its stages. Nothing it measured comes with it.</span></motion.button>}
    </motion.div>
    {find && !shown.length && <p>No experiment matches “{find}”.</p>}
    {!online && <p className="note">Waiting for the lab's API. It starts with <code>./start.sh all</code> in the lab's folder. <button type="button" className="link" onClick={openHelp}>How this lab works</button></p>}
    {reusing && <SetUpAgain close={() => again(false)} done={v => { again(false); open(v.experiment.id) }} />}
    {picking && <ModelPicker use={picking} close={() => pick(undefined)} done={async (m, from) => { pick(undefined); if (picking === "Visualizer") { await load(from); visualize(m.model) } else { await load(from, m); go("Chat") } }} />}
  </div>
}

function Tile({ e, last, disabled, open }: { e: Summary; last: boolean; disabled: boolean; open: () => void }) {
  const [Icon, look] = looks[e.goal] ?? looks.open
  return <motion.button layout variants={rise} exit={{ opacity: 0, scale: .96 }} whileHover={{ y: -3 }} whileTap={{ scale: .99 }} className={"exp look-" + look} onPointerMove={glow} disabled={disabled} onClick={open}>
    <span className="row"><span className="expIcon"><Icon /></span><small>{e.id}</small>{last && <em>last opened</em>}<span className={"tag s-" + (e.status === "active" ? "on" : "no")}>{e.status}</span></span>
    <strong>{e.name}</strong><span className="expText">{e.question || e.description || "No question written yet"}</span>
    <span className="expFoot"><span title="Models"><Boxes />{e.models}</span><span title="Files"><FolderInput />{e.files}</span><span title="Tests"><Gauge />{e.tests}</span><span title="Chats"><MessageSquare />{e.chats}</span><time>{e.updated ? when(e.updated).split(",").slice(0, 2).join(",") : ""}</time></span></motion.button>
}
