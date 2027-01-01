import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react"
import { MotionConfig, motion } from "motion/react"
import { ArrowLeft, Boxes, ChartNoAxesColumn, ChevronDown, CircleQuestionMark, FlaskConical, Info, Layers3, LibraryBig, LoaderCircle, MessageSquare, Network, Plus, Settings2, Workflow, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { close, listen, open } from "./news"
import { Provider, usePoll, type Event, type Lab, type Page } from "./session"
import { isNew } from "./guides"
import "./guide.css"
import { Gate, Safe } from "./parts"
import { Chat } from "./Chat"
import { Home } from "./Home"
import { GraphPage } from "./Graph"
import { enc, get, modelsOf, plain, say, type Assistant, type Catalog, type Follow, type Kinds, type Model, type Payload, type Settings, type Summary, type Target, type View } from "./types"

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
const Guide = lazy(() => import("./Guide").then(m => ({ default: m.Guide })))
const HelpDialog = lazy(() => import("./Help").then(m => ({ default: m.HelpDialog })))

export const defaults: Settings = {
  targets: [plain()], parallel: true, system: "", graph: null, org: "", member: "", techniques: [],
  temperature: 0, seed: 42, limit: 512, top_p: null, top_k: null, min_p: null, repetition_penalty: null, stop: [],
}
/* The menu follows the three kinds of work: plan and set up, change a model, then run and test what was made. */
const sections: { name: string; what: string; pages: [Page, typeof Boxes][] }[] = [
  { name: "Plan and set up", what: "Decide what you want, and gather the models, knowledge and methods for it.", pages: [["Experiment", FlaskConical], ["Models", Boxes], ["Knowledge graph", Network], ["Library", LibraryBig]] },
  { name: "Change models", what: "Look inside a model, choose what to change, and make a new version.", pages: [["Visualizer", Layers3], ["Pipelines", Workflow]] },
  { name: "Run and test", what: "Ask the models you made, and measure which one is better.", pages: [["Chat", MessageSquare], ["Tests", ChartNoAxesColumn]] },
]
const free: Page[] = ["Chat", "Visualizer", "Models", "Library"]  // What works without an experiment.
const KEEP = "lab.experiment", PLACE = "lab.place", SETTINGS = "lab.settings"
const BUILD = "lab.build"  // The server build this page last spoke to.
/* The last experiment is remembered for the start screen. The place is kept for this tab, so a refresh changes nothing. */
const remembered = () => { try { return localStorage.getItem(KEEP) } catch { return null } }
const place = (): { page?: Page; key?: string; visual?: string } => { try { const p = JSON.parse(sessionStorage.getItem(PLACE) ?? "{}"); const now = { Benchmarks: "Tests", Methods: "Library" }[p.page as string]; return now ? { ...p, page: now } : p } catch { return {} } }  // Names of pages from before.

/* The models, capabilities and parameters you chose, for this tab. A refresh brings them back. Loading another experiment does not. */
const chosen = (key?: string): Settings | undefined => { try { const k = JSON.parse(sessionStorage.getItem(SETTINGS) ?? "null"); return k && k.key === (key ?? null) ? { ...defaults, ...k.settings } : undefined } catch { return undefined } }
/* What you chose may be gone by now: a model that was removed, or a capability that was taken out. Only what is still there comes back. */
export function still(s: Settings, models: Model[], view?: View): Settings | undefined {
  const targets = s.targets.flatMap(t => { const m = models.find(m => m.id === t.model && m.ready); return m ? [{ ...t, adapter: t.adapter && m.adapters.includes(t.adapter) && (!view || view.adapters.includes(t.adapter)) ? t.adapter : null }] : [] })
  if (!targets.length) return undefined
  const scope = view?.scopes.find(x => x.id === s.org) ?? view?.scopes[0], member = scope?.members.some(m => m.id === s.member) ? s.member : ""
  return { ...s, targets, org: scope?.id ?? "", member, graph: view?.graphs.some(g => g.id === s.graph) ? s.graph : null, techniques: s.techniques.filter(id => view?.techniques.some(t => t.id === id)) }
}

export default function App() {
  const [start] = useState(place), [page, setPage] = useState<Page>(start.page ?? "Start"), [tab, setTab] = useState<string>()
  const [last, setLast] = useState(remembered), [creating, setCreating] = useState(false), [visual, setVisual] = useState(start.visual)
  const [waiting, setWaiting] = useState(!!start.key)
  /* Moving to a page also says its name, for anyone who cannot see that it changed. */
  const go = useCallback((to: Page, open?: string) => { setTab(open); setPage(to); say_(to + " page") }, [])
  const [online, setOnline] = useState(false), [error, warn] = useState(""), [stale, setStale] = useState(false)
  const [models, setModels] = useState<Model[]>([]), [loaded, setLoaded] = useState<Target[]>([])
  const [catalog, setCatalog] = useState<Catalog>(), [kinds, setKinds] = useState<Kinds>()
  const [experiments, setExperiments] = useState<Summary[]>([]), [view, setView] = useState<View>()
  const [settings, configure] = useState<Settings>(() => chosen(start.key) ?? defaults)
  const [busy, setBusy] = useState(false), [assistant, setAssistant] = useState<Assistant>()
  const [prefill, setPrefill] = useState<Lab["prefill"]>(), [config, openSettings] = useState<string>()
  const [guide, openGuide] = useState(false), [help, openHelp] = useState(false), [said, say_] = useState("")
  const [switcher, openSwitcher] = useState(false)
  const socket = useRef<WebSocket | null>(null), known = useRef<Model[]>([])
  const key = view?.experiment.id
  const update = useCallback((part: Partial<Settings>) => configure(old => ({ ...old, ...part })), [])

  const refresh = useCallback(() => {
    get<{ models: Model[]; loaded: Target[] }>("models").then(r => {
      known.current = r.models; setModels(r.models); setLoaded(r.loaded ?? []); setOnline(true)
      get<Summary[]>("experiments").then(e => Array.isArray(e) && setExperiments(e)).catch(e => warn(say(e)))
    }).catch(() => setOnline(false))
  }, [])
  /* A new session: this experiment's first model, its own files, and every capability off, so the plain model is seen first. */
  const load = useCallback(async (id: string | null, target?: Target, before?: Settings) => {
    try {
      const found = id ? await get<View>("experiments/" + id) : undefined
      if (id) { setLast(id); try { localStorage.setItem(KEEP, id) } catch { /* Private windows have no storage. */ } }
      const own = modelsOf(found, known.current).filter(m => m.ready && m.can.includes("chat"))
      const first = own[0] ?? known.current.find(m => m.ready && !m.experiment)
      const scope = found?.scopes[0]
      configure((before && still(before, known.current, found)) ?? { ...defaults, targets: [target ?? plain(first)], org: scope?.id ?? "", member: "" })
      setView(found)
    } catch (e) { warn(say(e)); if (id) { setPage("Start"); setLast(null); try { localStorage.removeItem(KEEP) } catch { /* Nothing to forget. */ } } } finally { setWaiting(false) }
  }, [])
  useEffect(() => { open(); return close }, [])
  usePoll(refresh, 15000, [refresh], ["models", "experiments"])
  // An agent or a terminal command changed the loaded experiment. A field you are typing in is left alone.
  useEffect(() => listen(n => { if (n.type === "experiments" && n.key === key && !document.activeElement?.matches("input, textarea")) get<View>("experiments/" + key).then(v => setView(old => old?.experiment.id === key ? v : old)).catch(e => warn(say(e))) }), [key])
  /* This page reloads itself whenever a file changes. The server does not, so the two drift apart
     and the server then answers a newer page with older data, which reads on screen as a damaged
     experiment rather than as a server that needs restarting. The page asks once at startup and
     again whenever it reconnects, and says which it is instead of letting it look like your fault. */
  useEffect(() => {
    if (!online) return
    get<{ build: string }>("build").then(({ build }) => {
      const was = sessionStorage.getItem(BUILD)
      // Never reload by itself. An earlier version did, and while the lab's own files were being
      // edited the build changed under it, so the page reloaded, asked again, and reloaded again:
      // it blinked on and off and nothing could be read. Saying so and leaving the choice to a
      // person costs one line on the screen and cannot loop.
      if (was && was !== build) setStale(true)
      sessionStorage.setItem(BUILD, build)
    }).catch(() => setStale(true))                        // no such answer: the server predates this page
  }, [online])
  useEffect(() => {
    if (!online) return
    get<Catalog>("pipelines").then(c => setCatalog(c.pipelines ? c : undefined)).catch(e => warn("The pipelines could not be read. " + say(e)))
    get<Assistant>("assistant").then(setAssistant).catch(e => warn("The assistant settings could not be read. " + say(e)))
    if (start.key && !view) load(start.key, undefined, chosen(start.key))
  }, [online])
  useEffect(() => { if (key) get<View>("experiments/" + key).then(v => setView(old => old?.experiment.id === key ? v : old)).catch(e => warn(say(e))) }, [page])
  /* The forms offer what THIS experiment may use: the shared kinds it allows, plus the ones in its own
     extensions folder. Without an experiment loaded, the whole shared set. */
  useEffect(() => {
    if (!online) return
    get<Kinds>("kinds" + (key ? "?experiment=" + enc(key) : ""))
      .then(setKinds).catch(e => warn("The kinds of capability could not be read. " + say(e)))
  }, [online, key])

  useEffect(() => { const soon = setTimeout(() => wizard().catch(() => undefined), 600); return () => clearTimeout(soon) }, [])  // So the first click opens it at once.
  useEffect(() => { try { sessionStorage.setItem(PLACE, JSON.stringify({ page, key, visual })) } catch { /* Only the place is lost. */ } }, [page, key, visual])
  useEffect(() => { if (!waiting) try { sessionStorage.setItem(SETTINGS, JSON.stringify({ key: key ?? null, settings })) } catch { /* Only the choice is lost. */ } }, [settings, key, waiting])

  const talk = useCallback((req: Payload | Follow, on: (e: Event) => void, closed?: (clean: boolean) => void) => {
    if (socket.current) return
    warn(""); setBusy(true)
    const ws = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/api/ws")
    socket.current = ws
    let clean = false
    ws.onopen = () => ws.send(JSON.stringify(req))
    ws.onmessage = ({ data }) => {
      const event = JSON.parse(data) as Event
      if (event.type === "error" && req.op !== "follow") warn(String(event.message))  // A followed answer that has just ended is read from its file.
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
    create: () => setCreating(true), visual, visualize: (id, changes) => { setVisual(id); go("Visualizer", changes ? "changes" : undefined) }, update, talk, cancel,
    prefill, openPipeline: (pipeline, values = {}) => { setPrefill({ pipeline, values }); go("Pipelines") },
    assistant, setAssistant, openSettings: tab => openSettings(tab ?? "This computer"),
    openHelp: () => openHelp(true),
  }), [online, busy, models, loaded, catalog, kinds, experiments, view, settings, prefill, assistant, last, tab, visual, load, refresh, go, update, talk, cancel])
  const offered = sections.map(s => ({ ...s, pages: view ? s.pages : s.pages.filter(([name]) => free.includes(name)) })), start_ = page === "Start"

  return <Provider value={lab}><MotionConfig reducedMotion="user"><div className="shell">
    <header className={start_ ? "bare" : ""}>
      <a className="skipLink" href="#main">Skip to the page</a>
      <button className="brand" title="Start screen" aria-label="NeuroSLM LAB, start screen" disabled={start_} onClick={() => go("Start")}>{!start_ && <ArrowLeft />}<img src="./mark.svg" alt="" /><b>NeuroSLM</b> <span>LAB</span></button>
      {!start_ && <><Popover open={switcher} onOpenChange={openSwitcher}>
        <PopoverTrigger asChild><button className={"switcher row" + (view ? " on" : "")} disabled={busy}><FlaskConical /><i className="sr-only">Loaded experiment: </i><span><small>{view ? key : "No experiment"}</small>{" "}{view ? view.experiment.name : "Choose one"}</span><ChevronDown /></button></PopoverTrigger>
        <PopoverContent align="start" className="menu"><small>Load one experiment at a time</small>
          {experiments.map(e => <button key={e.id} className={e.id === key ? "on" : ""} onClick={() => { openSwitcher(false); load(e.id).then(() => { if (!view) go("Experiment") }) }}><small>{e.id}</small>{e.name}</button>)}
          <hr />{view && <button onClick={() => { openSwitcher(false); load(null); if (!free.includes(page)) go("Start") }}><X />Close {key}</button>}
          <button onClick={() => { openSwitcher(false); setCreating(true) }}><Plus />New experiment</button></PopoverContent>
      </Popover>
      <nav aria-label="Pages">{offered.map(s => <div key={s.name} role="group" aria-label={s.name} className={"navPart" + (s.pages.some(([name]) => name === page) ? " on" : "")} title={s.what}><small aria-hidden>{s.name}</small><div>{s.pages.map(([name, Icon]) => <button key={name} className={page === name ? "selected" : ""} aria-current={page === name ? "page" : undefined} onClick={() => go(name)}><Icon />{name}{page === name && <motion.i layoutId="here" className="here" transition={{ type: "spring", stiffness: 480, damping: 38 }} />}</button>)}</div></div>)}</nav></>}
      <div className="tools row"><Button variant="outline" size="sm" className="guideBtn" data-guide="app.guide" onClick={() => openGuide(true)} title={"What this page is for, how it works, and a walkthrough"} aria-label={"Guide to this page: " + (start_ ? "Start screen" : page)}><Info /><span className="word">Guide</span>{isNew(page) && <span className="isNew" aria-hidden />}</Button><span data-guide="app.connection" className={"connection " + (online ? "online" : "")}><i />{online ? "API connected" : "API offline"}</span>
        <Button variant="ghost" size="icon" onClick={() => openHelp(true)} title="How this lab works" aria-label="How this lab works"><CircleQuestionMark /></Button>
        <Button variant="ghost" size="icon" data-guide="app.settings" onClick={() => openSettings("This computer")} title="Lab settings" aria-label="Lab settings"><Settings2 /></Button></div>
    </header>
    <div className="sr-only" aria-live="polite">{said}</div>
    {stale && <div className="alert row" role="alert">
      <span><strong>This page and the lab's server are not the same version.</strong> They still talk to each other,
        but an experiment can look damaged here when nothing is wrong with it. Reload this page; if it says so again,
        stop the lab and start it again with <code>./start.sh</code>.</span>
      <Button size="sm" variant="secondary" onClick={() => location.reload()}>Reload the page</Button>
      <button aria-label="Dismiss" onClick={() => setStale(false)}><X /></button></div>}
    {error && <div className="alert row" role="alert">{error}<button aria-label="Dismiss" onClick={() => warn("")}><X /></button></div>}
    {/* Chat stays alive while you visit other pages, so a running answer is never lost. */}
    <div className="workspace" hidden={page !== "Chat"}>{waiting && online ? <main><p className="chatWait" role="status"><LoaderCircle className="spin stInline" /> Opening the experiment…</p></main> : <Chat key={key ?? "none"} shown={page === "Chat"} />}</div>
    {start_ && <main className="scroll" id="main" tabIndex={-1}><Home /></main>}
    {page === "Visualizer" && <Safe key={"look" + key}><Suspense fallback={<div className="page"><LoaderCircle className="spin" /></div>}><Visualizer key={key ?? "none"} /></Suspense></Safe>}
    {!["Chat", "Start", "Visualizer"].includes(page) && <main className="scroll" id="main" tabIndex={-1}><Safe key={page + key}><Suspense fallback={<div className="page"><LoaderCircle className="spin" /></div>}>
      {page === "Models" ? <Models key={(key ?? "none") + tab} /> : page === "Library" ? <Library /> : !view ? waiting ? <div className="page"><LoaderCircle className="spin" /></div> : <Gate what={page} /> :
        page === "Experiment" ? <Profile key={key} /> :
          page === "Knowledge graph" ? <GraphPage key={key} /> : page === "Pipelines" ? <Pipelines key={key} /> : <Tests key={key} view={view} build />}
    </Suspense></Safe></main>}
    {creating && <Suspense><Wizard close={() => setCreating(false)} made={v => { setCreating(false); refresh(); load(v.experiment.id).then(() => go("Experiment")) }} /></Suspense>}
    {config && <Suspense><SettingsDialog tab={config} close={() => openSettings(undefined)} /></Suspense>}
    {guide && <Suspense><Guide key={page} page={page} close={() => openGuide(false)} /></Suspense>}
    {help && <Suspense><HelpDialog close={() => openHelp(false)} /></Suspense>}
  </div></MotionConfig></Provider>
}
