import { lazy, Suspense, useCallback, useEffect, useMemo, useRef, useState } from "react"
import { Boxes, ChartNoAxesColumn, ChevronDown, FlaskConical, LibraryBig, LoaderCircle, MessageSquare, Network, Plus, Settings2, Workflow, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Provider, type Event, type Lab, type Page } from "./session"
import { Gate } from "./parts"
import { Chat } from "./Chat"
import { GraphPage } from "./Graph"
import { get, modelsOf, plain, say, type Assistant, type Catalog, type Kinds, type Model, type Payload, type Settings, type Summary, type Target, type View } from "./types"

/* Pages load when they are first opened, so Chat is ready sooner. */
const Experiments = lazy(() => import("./Experiments").then(m => ({ default: m.Experiments })))
const Pipelines = lazy(() => import("./Pipelines").then(m => ({ default: m.Pipelines })))
const Tests = lazy(() => import("./Tests").then(m => ({ default: m.Tests })))
const Models = lazy(() => import("./Models").then(m => ({ default: m.Models })))
const Library = lazy(() => import("./Library").then(m => ({ default: m.Library })))
const SettingsDialog = lazy(() => import("./Settings").then(m => ({ default: m.SettingsDialog })))

export const defaults: Settings = {
  targets: [plain()], parallel: true, system: "", graph: null, org: "", member: "", techniques: [],
  temperature: 0, seed: 42, limit: 512, top_p: null, top_k: null, min_p: null, repetition_penalty: null, stop: [],
}
const pages: [Page, typeof Boxes][] = [["Experiments", FlaskConical], ["Chat", MessageSquare], ["Knowledge graph", Network], ["Pipelines", Workflow], ["Benchmarks", ChartNoAxesColumn], ["Models", Boxes], ["Library", LibraryBig]]
const KEEP = "lab.experiment"
const remembered = () => { try { return localStorage.getItem(KEEP) } catch { return null } }

export default function App() {
  const [page, go] = useState<Page>(remembered() ? "Chat" : "Experiments")
  const [online, setOnline] = useState(false), [error, warn] = useState("")
  const [models, setModels] = useState<Model[]>([]), [loaded, setLoaded] = useState<Target[]>([])
  const [catalog, setCatalog] = useState<Catalog>(), [kinds, setKinds] = useState<Kinds>()
  const [experiments, setExperiments] = useState<Summary[]>([]), [view, setView] = useState<View>()
  const [settings, configure] = useState<Settings>(defaults)
  const [busy, setBusy] = useState(false), [assistant, setAssistant] = useState<Assistant>()
  const [prefill, setPrefill] = useState<Lab["prefill"]>(), [config, openSettings] = useState<string>()
  const [switcher, openSwitcher] = useState(false)
  const socket = useRef<WebSocket | null>(null), known = useRef<Model[]>([])
  const key = view?.experiment.id
  const update = useCallback((part: Partial<Settings>) => configure(old => ({ ...old, ...part })), [])

  const refresh = useCallback(() => {
    get<{ models: Model[]; loaded: Target[] }>("models").then(r => { known.current = r.models; setModels(r.models); setLoaded(r.loaded ?? []); setOnline(true) }).catch(() => setOnline(false))
    get<Summary[]>("experiments").then(r => Array.isArray(r) && setExperiments(r)).catch(() => undefined)
  }, [])
  /* A new session: this experiment's first model, its own files, and every capability off, so the plain model is seen first. */
  const load = useCallback(async (id: string | null) => {
    try {
      const found = id ? await get<View>("experiments/" + id) : undefined
      try { if (id) localStorage.setItem(KEEP, id); else localStorage.removeItem(KEEP) } catch { /* Private windows have no storage. */ }
      const own = modelsOf(found, known.current).filter(m => m.ready && m.can.includes("chat"))
      const first = own[0] ?? known.current.find(m => m.ready && !m.experiment)
      const scope = found?.scopes[0]
      configure({ ...defaults, targets: [plain(first)], org: scope?.id ?? "", member: "" })
      setView(found)
    } catch (e) { warn(say(e)); try { localStorage.removeItem(KEEP) } catch { /* Nothing to forget. */ } }
  }, [])
  useEffect(() => { refresh(); const t = setInterval(refresh, 15000); return () => clearInterval(t) }, [refresh])
  useEffect(() => {
    if (!online) return
    get<Catalog>("pipelines").then(c => setCatalog(c.pipelines ? c : undefined)).catch(() => undefined)
    get<Kinds>("kinds").then(setKinds).catch(() => undefined)
    get<Assistant>("assistant").then(setAssistant).catch(() => undefined)
    const last = remembered()
    if (last && !view) load(last)
  }, [online])
  useEffect(() => { if (key) get<View>("experiments/" + key).then(v => setView(old => old?.experiment.id === key ? v : old)).catch(() => undefined) }, [page])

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
    online, busy, models, loaded, catalog, kinds, experiments, view, setView, load, refresh, go, settings, update, talk, cancel,
    prefill, openPipeline: (pipeline, values = {}) => { setPrefill({ pipeline, values }); go("Pipelines") },
    assistant, setAssistant, openSettings: tab => openSettings(tab ?? "This computer"),
  }), [online, busy, models, loaded, catalog, kinds, experiments, view, settings, prefill, assistant, load, refresh, update, talk, cancel])

  return <Provider value={lab}><div className="shell">
    <header>
      <div className="brand"><img src="./mark.svg" alt="" />NeuroSLM <span>LAB</span></div>
      <Popover open={switcher} onOpenChange={openSwitcher}>
        <PopoverTrigger asChild><button className={"switcher row" + (view ? " on" : "")} disabled={busy} aria-label="Loaded experiment"><FlaskConical /><span><small>{view ? key : "No experiment"}</small>{view ? view.experiment.name : "Choose one"}</span><ChevronDown /></button></PopoverTrigger>
        <PopoverContent align="start" className="menu"><small>Load one experiment at a time</small>
          {experiments.map(e => <button key={e.id} className={e.id === key ? "on" : ""} onClick={() => { openSwitcher(false); load(e.id) }}><small>{e.id}</small>{e.name}</button>)}
          <hr />{view && <button onClick={() => { openSwitcher(false); load(null) }}><X />Close {key}</button>}
          <button onClick={() => { openSwitcher(false); go("Experiments") }}><Plus />Create or manage experiments</button></PopoverContent>
      </Popover>
      <nav>{pages.map(([name, Icon]) => <button key={name} className={page === name ? "selected" : ""} onClick={() => go(name)}><Icon />{name}</button>)}</nav>
      <div className="tools row"><span className={"connection " + (online ? "online" : "")}><i />{online ? "API connected" : "API offline"}</span>
        <Button variant="ghost" size="icon" onClick={() => openSettings("This computer")} title="Lab settings"><Settings2 /></Button></div>
    </header>
    {error && <div className="alert row" role="alert">{error}<button aria-label="Dismiss" onClick={() => warn("")}><X /></button></div>}
    {/* Chat stays alive while you visit other pages, so a running answer is never lost. */}
    <div className="workspace" hidden={page !== "Chat"}><Chat key={key ?? "none"} shown={page === "Chat"} /></div>
    {page !== "Chat" && <div className="scroll"><Suspense fallback={<div className="page"><LoaderCircle className="spin" /></div>}>
      {page === "Experiments" ? <Experiments /> : page === "Models" ? <Models key={key} /> : page === "Library" ? <Library /> :
        !view ? <Gate what={page === "Pipelines" ? "Pipelines and their results" : page === "Benchmarks" ? "Tests and scores" : "Knowledge graphs"} /> :
          page === "Knowledge graph" ? <GraphPage key={key} /> : page === "Pipelines" ? <Pipelines key={key} /> : <Tests key={key} view={view} build />}
    </Suspense></div>}
    {config && <Suspense><SettingsDialog tab={config} close={() => openSettings(undefined)} /></Suspense>}
  </div></Provider>
}
