import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react"
import { MotionConfig, motion } from "motion/react"
import { ArrowLeft, Boxes, ChartNoAxesColumn, ChevronDown, CircleQuestionMark, FlaskConical, Layers3, LibraryBig, LoaderCircle, MessageSquare, Network, Plus, Settings2, Workflow, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { close, listen, open } from "./news"
import { Provider, usePoll, type Event, type Lab, type Page } from "./session"
import { Gate } from "./parts"
import { Chat } from "./Chat"
import { Home } from "./Home"
import { GraphPage } from "./Graph"
import { get, modelsOf, plain, say, type Assistant, type Catalog, type Kinds, type Model, type Payload, type Settings, type Summary, type Target, type View } from "./types"

/* Pages load when they are first opened, so Chat is ready sooner. */
const Profile = lazy(() => import("./Experiments").then(m => ({ default: m.Profile })))
const wizard = () => import("./Wizard")
const Wizard = lazy(() => wizard().then(m => ({ default: m.Wizard })))
const Visualizer = lazy(() => import("./Visualizer").then(m => ({ default: m.Visualizer })))
const Pipelines = lazy(() => import("./Pipelines").then(m => ({ default: m.Pipelines })))
const Tests = lazy(() => import("./Tests").then(m => ({ default: m.Tests })))
const Models = lazy(() => import("./Models").then(m => ({ default: m.Models })))
const Library = lazy(() => import("./Library").then(m => ({ default: m.Library })))
const SettingsDialog = lazy(() => import("./Settings").then(m => ({ default: m.SettingsDialog })))
const HelpDialog = lazy(() => import("./Help").then(m => ({ default: m.HelpDialog })))

export const defaults: Settings = {
  targets: [plain()], parallel: true, system: "", graph: null, org: "", member: "", techniques: [],
  temperature: 0, seed: 42, limit: 512, top_p: null, top_k: null, min_p: null, repetition_penalty: null, stop: [],
}
/* In the order you work: what it is about, its models, look inside, change, ask, prove. */
const pages: [Page, typeof Boxes][] = [["Experiment", FlaskConical], ["Models", Boxes], ["Visualizer", Layers3], ["Knowledge graph", Network], ["Pipelines", Workflow], ["Chat", MessageSquare], ["Benchmarks", ChartNoAxesColumn], ["Library", LibraryBig]]
const free: Page[] = ["Chat", "Visualizer", "Models", "Library"]  // What works without an experiment.
const KEEP = "lab.experiment", PLACE = "lab.place"
/* The last experiment is remembered for the start screen. The place is kept for this tab, so a refresh changes nothing. */
const remembered = () => { try { return localStorage.getItem(KEEP) } catch { return null } }
const place = (): { page?: Page; key?: string; visual?: string } => { try { return JSON.parse(sessionStorage.getItem(PLACE) ?? "{}") } catch { return {} } }

export default function App() {
  const [start] = useState(place), [page, setPage] = useState<Page>(start.page ?? "Start"), [tab, setTab] = useState<string>()
  const [last, setLast] = useState(remembered), [creating, setCreating] = useState(false), [visual, setVisual] = useState(start.visual)
  const [waiting, setWaiting] = useState(!!start.key)
  const go = useCallback((to: Page, open?: string) => { setTab(open); setPage(to) }, [])
  const [online, setOnline] = useState(false), [error, warn] = useState("")
  const [models, setModels] = useState<Model[]>([]), [loaded, setLoaded] = useState<Target[]>([])
  const [catalog, setCatalog] = useState<Catalog>(), [kinds, setKinds] = useState<Kinds>()
  const [experiments, setExperiments] = useState<Summary[]>([]), [view, setView] = useState<View>()
  const [settings, configure] = useState<Settings>(defaults)
  const [busy, setBusy] = useState(false), [assistant, setAssistant] = useState<Assistant>()
  const [prefill, setPrefill] = useState<Lab["prefill"]>(), [config, openSettings] = useState<string>()
  const [help, openHelp] = useState(false)
  const [switcher, openSwitcher] = useState(false)
  const socket = useRef<WebSocket | null>(null), known = useRef<Model[]>([])
  const key = view?.experiment.id
  const update = useCallback((part: Partial<Settings>) => configure(old => ({ ...old, ...part })), [])

  const refresh = useCallback(() => {
    get<{ models: Model[]; loaded: Target[] }>("models").then(r => { known.current = r.models; setModels(r.models); setLoaded(r.loaded ?? []); setOnline(true) }).catch(() => setOnline(false))
    get<Summary[]>("experiments").then(r => Array.isArray(r) && setExperiments(r)).catch(() => undefined)
  }, [])
  /* A new session: this experiment's first model, its own files, and every capability off, so the plain model is seen first. */
  const load = useCallback(async (id: string | null, target?: Target) => {
    try {
      const found = id ? await get<View>("experiments/" + id) : undefined
      if (id) { setLast(id); try { localStorage.setItem(KEEP, id) } catch { /* Private windows have no storage. */ } }
      const own = modelsOf(found, known.current).filter(m => m.ready && m.can.includes("chat"))
      const first = own[0] ?? known.current.find(m => m.ready && !m.experiment)
      const scope = found?.scopes[0]
      configure({ ...defaults, targets: [target ?? plain(first)], org: scope?.id ?? "", member: "" })
      setView(found)
    } catch (e) { warn(say(e)); if (id) { setPage("Start"); setLast(null); try { localStorage.removeItem(KEEP) } catch { /* Nothing to forget. */ } } } finally { setWaiting(false) }
  }, [])
  useEffect(() => { open(); return close }, [])
  usePoll(refresh, 15000, [refresh], ["models", "experiments"])
  // An agent or a terminal command changed the loaded experiment. A field you are typing in is left alone.
  useEffect(() => listen(n => { if (n.type === "experiments" && n.key === key && !document.activeElement?.matches("input, textarea")) get<View>("experiments/" + key).then(v => setView(old => old?.experiment.id === key ? v : old)).catch(() => undefined) }), [key])
  useEffect(() => {
    if (!online) return
    get<Catalog>("pipelines").then(c => setCatalog(c.pipelines ? c : undefined)).catch(() => undefined)
    get<Kinds>("kinds").then(setKinds).catch(() => undefined)
    get<Assistant>("assistant").then(setAssistant).catch(() => undefined)
    if (start.key && !view) load(start.key)
  }, [online])
  useEffect(() => { if (key) get<View>("experiments/" + key).then(v => setView(old => old?.experiment.id === key ? v : old)).catch(() => undefined) }, [page])

  useEffect(() => { const soon = setTimeout(() => wizard().catch(() => undefined), 600); return () => clearTimeout(soon) }, [])  // So the first click opens it at once.
  useEffect(() => { try { sessionStorage.setItem(PLACE, JSON.stringify({ page, key, visual })) } catch { /* Only the place is lost. */ } }, [page, key, visual])

  const talk = useCallback((req: Payload, on: (e: Event) => void, closed?: (clean: boolean) => void) => {
    if (socket.current) return
    warn(""); setBusy(true)
    const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/api/ws")
    socket.current = ws
    let clean = false
    ws.onopen = () => ws.send(JSON.stringify(req))
    ws.onmessage = ({ data }) => {
      const event = JSON.parse(data) as Event
      if (event.type === "error") warn(String(event.message))
      if (event.type === "error" || event.type === "done") clean = true
      on(event)
    }
    ws.onclose = () => {
      if (!clean) warn("The connection to the lab was interrupted. Check that it is still running.")
      setBusy(false); socket.current = null; closed?.(clean); refresh()
    }
  }, [refresh])
  const cancel = useCallback(() => { if (socket.current?.readyState === 1) socket.current.send('{"op":"cancel"}') }, [])

  const lab = useMemo<Lab>(() => ({
    online, busy, models, loaded, catalog, kinds, experiments, view, setView, load, last, refresh, go, tab, settings,
    create: () => setCreating(true), visual, visualize: id => { setVisual(id); go("Visualizer") }, update, talk, cancel,
    prefill, openPipeline: (pipeline, values = {}) => { setPrefill({ pipeline, values }); go("Pipelines") },
    assistant, setAssistant, openSettings: tab => openSettings(tab ?? "This computer"),
  }), [online, busy, models, loaded, catalog, kinds, experiments, view, settings, prefill, assistant, last, tab, visual, load, refresh, go, update, talk, cancel])
  const offered = view ? pages : pages.filter(([name]) => free.includes(name)), start_ = page === "Start"

  return <Provider value={lab}><MotionConfig reducedMotion="user"><div className="shell">
    <header className={start_ ? "bare" : ""}>
      <button className="brand" title="Start screen" aria-label="NeuroSLM LAB, start screen" disabled={start_} onClick={() => go("Start")}>{!start_ && <ArrowLeft />}<img src="./mark.svg" alt="" /><b>NeuroSLM</b> <span>LAB</span></button>
      {!start_ && <><Popover open={switcher} onOpenChange={openSwitcher}>
        <PopoverTrigger asChild><button className={"switcher row" + (view ? " on" : "")} disabled={busy}><FlaskConical /><i className="sr-only">Loaded experiment: </i><span><small>{view ? key : "No experiment"}</small>{" "}{view ? view.experiment.name : "Choose one"}</span><ChevronDown /></button></PopoverTrigger>
        <PopoverContent align="start" className="menu"><small>Load one experiment at a time</small>
          {experiments.map(e => <button key={e.id} className={e.id === key ? "on" : ""} onClick={() => { openSwitcher(false); load(e.id).then(() => { if (!view) go("Experiment") }) }}><small>{e.id}</small>{e.name}</button>)}
          <hr />{view && <button onClick={() => { openSwitcher(false); load(null); if (!free.includes(page)) go("Start") }}><X />Close {key}</button>}
          <button onClick={() => { openSwitcher(false); setCreating(true) }}><Plus />New experiment</button></PopoverContent>
      </Popover>
      <nav>{offered.map(([name, Icon]) => <button key={name} className={page === name ? "selected" : ""} onClick={() => go(name)}><Icon />{name}{page === name && <motion.i layoutId="here" className="here" transition={{ type: "spring", stiffness: 480, damping: 38 }} />}</button>)}</nav></>}
      <div className="tools row"><span className={"connection " + (online ? "online" : "")}><i />{online ? "API connected" : "API offline"}</span>
        <Button variant="ghost" size="icon" onClick={() => openHelp(true)} title="How this lab works" aria-label="How this lab works"><CircleQuestionMark /></Button>
        <Button variant="ghost" size="icon" onClick={() => openSettings("This computer")} title="Lab settings" aria-label="Lab settings"><Settings2 /></Button></div>
    </header>
    {error && <div className="alert row" role="alert">{error}<button aria-label="Dismiss" onClick={() => warn("")}><X /></button></div>}
    {/* Chat stays alive while you visit other pages, so a running answer is never lost. */}
    <div className="workspace" hidden={page !== "Chat"}><Chat key={key ?? "none"} shown={page === "Chat"} /></div>
    {start_ && <div className="scroll"><Home /></div>}
    {page === "Visualizer" && <Suspense fallback={<div className="page"><LoaderCircle className="spin" /></div>}><Visualizer key={key ?? "none"} /></Suspense>}
    {!["Chat", "Start", "Visualizer"].includes(page) && <div className="scroll"><Suspense fallback={<div className="page"><LoaderCircle className="spin" /></div>}>
      {page === "Models" ? <Models key={(key ?? "none") + tab} /> : page === "Library" ? <Library /> : !view ? waiting ? <div className="page"><LoaderCircle className="spin" /></div> : <Gate what={page} /> :
        page === "Experiment" ? <Profile key={key} /> :
          page === "Knowledge graph" ? <GraphPage key={key} /> : page === "Pipelines" ? <Pipelines key={key} /> : <Tests key={key} view={view} build />}
    </Suspense></div>}
    {creating && <Suspense><Wizard close={() => setCreating(false)} made={v => { setCreating(false); refresh(); load(v.experiment.id).then(() => go("Experiment")) }} /></Suspense>}
    {config && <Suspense><SettingsDialog tab={config} close={() => openSettings(undefined)} /></Suspense>}
    {help && <Suspense><HelpDialog close={() => openHelp(false)} /></Suspense>}
  </div></MotionConfig></Provider>
}
