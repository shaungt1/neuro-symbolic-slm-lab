import { useCallback, useEffect, useMemo, useRef, useState, type DragEvent } from "react"
import { Background, Controls, MiniMap, ReactFlow, ReactFlowProvider, SelectionMode, useNodesState, useReactFlow, type Edge } from "@xyflow/react"
import "@xyflow/react/dist/style.css"
import { AnimatePresence, motion } from "motion/react"
import { ArrowLeft, ArrowRight, ChevronDown, Copy, Eye, FolderOpen, GripVertical, Info, Layers3, LoaderCircle, MessageSquare, Minus, PanelLeft, PanelRight, Plus, Power, Redo2, RotateCcw, Save, Scissors, Undo2, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useLab } from "./session"
import { Problem, Tip } from "./parts"
import { ModelMenu, ModelPicker } from "./Picker"
import { ModelDetails } from "./Details"
import { edgeTypes, drawInside, nodeTypes, type AnyNode, type LayerNode } from "./Nodes"
import { Measure, Result, Selection } from "./Panels"
import { Services } from "./Services"
import { BOX, begin, bitsOf, changed, duplicate, insert, inside, kept, move, nearest, original, preview, read, redo, remove, restore, shade, spot, step, switches, text, toggle, undo, type History, type Item, type Part } from "./design"
import { get, percent, plain, plural, say, send, type Estimate, type LayerReport, type Model, type Numbers, type Scan, type Traced } from "./types"

type Donor = { id: string; name: string; layers: number; experiment: string | null }
type Saved = { name: string; pipeline: string; values: { model?: string; design?: string; off?: string } }
const views = { kind: "Type", worth: "Importance", size: "Size", change: "Trace", bits: "Bits" } as const
type Shade = keyof typeof views
const legend: Record<Shade, [string, string][]> = {
  kind: [["far", "sees the whole conversation"], ["near", "sees recent words only"]],
  worth: [["h0", "barely changes answers"], ["h1", "small change"], ["h2", "large change"], ["h3", "likely breaks it"], ["none", "not measured"]],
  size: [["s0", "smallest"], ["s1", ""], ["s2", ""], ["s3", "largest"]], change: [["s0", "changes the text least"], ["s1", ""], ["s2", ""], ["s3", "most"], ["none", "no trace yet"]],
  bits: [["b16", "16 bits"], ["b8", "8 bits"], ["b6", "5 to 7"], ["b4", "4 or fewer"]],
}

/* Unfinished designs of this visit, so another page or another experiment does not cost you your work. */
const drafts = new Map<string, History>()
const tones: Record<string, string> = { far: "#7a6cf0", near: "#3f8f80", none: "#465263", h0: "#3fae98", h1: "#8fb04e", h2: "#dba040", h3: "#e0655c", s0: "#33506f", s1: "#3f78b0", s2: "#5a9be0", s3: "#9cc7ff", b16: "#9cc7ff", b8: "#60e2c5", b6: "#dba040", b4: "#e0655c" }

export function Visualizer() {
  const { visual, visualize, models, view, go } = useLab()
  const own = models.find(m => m.id === visual) ?? (view ? models.find(m => m.ready && (view.experiment.models.includes(m.id) || m.experiment === view.experiment.id) && m.readable) : undefined)
  if (!own) return <div className="scroll"><div className="page gate"><Layers3 /><h1>Open a model</h1><p>Choose a model to see every layer, what is inside each one, and what happens when you change it.</p></div><ModelPicker use="Visualizer" close={() => go("Start")} done={t => visualize(t.model)} /></div>
  return <ReactFlowProvider key={own.id}><Desk model={own} /></ReactFlowProvider>
}

function Desk({ model }: { model: Model }) {
  const { view, visualize, load, go, update, busy } = useLab(), flow = useReactFlow<AnyNode, Edge>()
  const [data, setData] = useState<LayerReport>(), [error, setError] = useState("")
  const [scan, setScan] = useState<Scan>({}), [traced, setTraced] = useState<Traced>(), [donors, setDonors] = useState<Donor[]>([])
  const [history, setHistory] = useState<History>(begin([])), [picked, pick] = useState<Set<string>>(new Set()), [inner, setInner] = useState<string>(), [numbers, setNumbers] = useState<Record<string, Numbers[]>>({}), [reading, setReading] = useState(false), [chosenPart, choosePart] = useState<string>()
  const [color, setColor] = useState<Shade>("kind"), [columns, setColumns] = useState(0), [tab, setTab] = useState("part"), [left, setLeft] = useState(() => innerWidth > 1280), [right, setRight] = useState(() => innerWidth > 930), [details, setDetails] = useState(false), [menu, openMenu] = useState(false)
  const [tokens, setTokens] = useState(8192), [estimate, setEstimate] = useState<Estimate>(), [saved, setSaved] = useState<Saved[]>([]), [name, setName] = useState(""), [source, setSource] = useState("")
  const [nodes, setNodes, onNodesChange] = useNodesState<AnyNode>([]), key = view?.experiment.id, canvas = useRef<HTMLDivElement>(null)
  const items = history.now, count = data?.layers.length ?? 0, wide = columns || Math.min(16, Math.max(4, Math.round(Math.sqrt((count + 2) * 1.55))))
  const movable = model.can.includes("remove_layers"), switchable = model.can.includes("switch"), fixed = !movable && !switchable
  const design = text(items), off = switches(items), dirty = changed(items, count), change = useCallback((f: (i: Item[]) => Item[]) => setHistory(h => step(h, f(h.now))), [])
  const layerOf = useMemo(() => new Map(data?.layers.map(l => [l.index, l])), [data])

  const readScans = useCallback(() => { get<Scan>(`models/${model.id}/scans`).then(setScan).catch(() => undefined) }, [model.id])
  useEffect(() => {
    get<LayerReport>(`models/${model.id}/layers`).then(d => { setData(d); setHistory(drafts.get(model.id) ?? begin(original(d.layers.length))) }).catch(e => setError(say(e)))
    readScans(); if (movable) get<Donor[]>(`models/${model.id}/donors`).then(setDonors).catch(() => undefined)
  }, [model.id])
  useEffect(() => { if (history.now.length) drafts.set(model.id, history) }, [history])
  const readSaved = useCallback(() => { if (key) get<Saved[]>(`experiments/${key}/configs`).then(s => setSaved(s.filter(x => ["arrange", "silence"].includes(x.pipeline) && x.values.model === model.id))).catch(() => undefined) }, [key, model.id])
  useEffect(readSaved, [readSaved])
  /* The lab calculates every change from the file headers. An older answer never replaces a newer one. */
  useEffect(() => {
    if (!data || !design) return
    let old = false
    const t = setTimeout(() => send<Estimate>("POST", `models/${model.id}/design`, { design: movable ? design : "", off, tokens }).then(e => { if (!old) { setEstimate(e); setError("") } }).catch(e => { if (!old) setError(say(e)) }), 160)
    return () => { old = true; clearTimeout(t) }
  }, [data, design, off.join(), tokens])

  const most = useMemo(() => ({ size: Math.max(...(data?.layers.map(l => l.bytes) ?? [1])), least: Math.min(...(data?.layers.map(l => l.bytes) ?? [0])), change: Math.max(...(traced?.rows.map(r => r.change) ?? [1])) }), [data, traced])
  const paint = useCallback((i: Item): [string, string] => {
    const l = i.from ? undefined : layerOf.get(i.index), r = i.from ? undefined : scan["layer:" + i.index]
    if (color === "worth") return r ? [shade(r.agreement), percent(r.agreement)] : ["none", "not measured"]
    if (color === "size" && l) return ["s" + Math.min(3, Math.floor(4 * (l.bytes - most.least) / Math.max(1, most.size - most.least))), (l.bytes / 1e6).toFixed(0) + " MB"]
    if (color === "change") { const t = i.from ? undefined : traced?.rows[i.index]; return t ? ["s" + Math.min(3, Math.floor(4 * t.change / most.change)), t.words[0]?.word.trim() || "␣"] : ["none", "no trace"] }
    if (color === "bits" && l) { const w = l.tensors.filter(t => t.shape.length > 1), b = w.reduce((n, t) => n + bitsOf(t.dtype) * t.parameters, 0) / Math.max(1, w.reduce((n, t) => n + t.parameters, 0)); return [b > 12 ? "b16" : b > 7.5 ? "b8" : b > 4.9 ? "b6" : "b4", b.toFixed(1).replace(".0", "") + " bits"] }
    return [l?.type === "full_attention" ? "far" : "near", l?.type === "full_attention" ? "whole text" : l?.type ? "recent" : ""]
  }, [color, scan, traced, layerOf, most])

  const open = useCallback((uid: string) => { setInner(uid); choosePart(undefined); setTab("part") }, [])
  const looking = items.find(i => i.uid === inner), numberKey = looking ? `${looking.from ?? model.id}/layers/${looking.index}` : ""
  const [foreign, setForeign] = useState<Record<string, LayerReport>>({})
  useEffect(() => { for (const id of new Set(items.flatMap(i => i.from ?? []))) if (!foreign[id]) get<LayerReport>(`models/${id}/layers`).then(d => setForeign(f => ({ ...f, [id]: d }))).catch(() => undefined) }, [items])
  const layer = useCallback((i?: Item) => !i ? undefined : i.from ? foreign[i.from]?.layers[i.index] : layerOf.get(i.index), [foreign, layerOf])
  useEffect(() => {
    if (!looking || numbers[numberKey] || data?.runtime === "gguf") return
    setReading(true); let old = false
    get<Numbers[]>("models/" + numberKey).then(n => setNumbers(x => ({ ...x, [numberKey]: n }))).catch(e => { if (!old) setError(say(e)) }).finally(() => { if (!old) setReading(false) })
    return () => { old = true }
  }, [numberKey, data?.runtime])

  /* Draw. Moving a layer changes the list, and the list decides every position. */
  const drawn = useMemo<{ nodes: AnyNode[]; edges: Edge[] }>(() => {
    if (!data) return { nodes: [], edges: [] }
    const about = layer(looking)
    if (looking && about) return drawInside(inside(about.tensors), numbers[numberKey] ?? [], reading)
    const lock = { draggable: false, selectable: false, deletable: false, connectable: false } as const, at = (n: number) => { const { x, y, back } = spot(n, wide); return { position: { x, y }, back } }
    const first = at(0), last = at(items.length + 1), out: AnyNode[] = [{ id: "in", type: "end", position: first.position, data: { name: "Words in", detail: `${Number(data.config.vocab_size ?? 0).toLocaleString()} known tokens`, back: first.back, out: false }, ...lock }]
    let place = 0
    items.forEach((item, n) => {
      const { position, back } = at(n + 1), l = layer(item), [tone, label] = paint(item), sum = (rule: RegExp) => (l?.tensors ?? []).filter(t => rule.test(t.part)).reduce((x, t) => x + t.parameters, 0)
      const here = item.gone ? -1 : place++
      out.push({ id: item.uid, type: "layer", position, width: BOX.width, height: BOX.height, data: { item, layer: l, place: here, back, tone, label, attention: Math.max(.35, sum(/Attention/) / Math.max(1, l?.parameters ?? 1)), mlp: Math.max(.35, sum(/Feed|Expert/) / Math.max(1, l?.parameters ?? 1)), moved: !item.gone && here !== item.index, open: () => open(item.uid) }, draggable: movable, deletable: false, connectable: false } as LayerNode)
    })
    out.push({ id: "out", type: "end", position: last.position, data: { name: "Next word", detail: data.config.tie_word_embeddings ? "uses the word table again" : "its own output layer", back: last.back, out: true }, ...lock })
    const chain = ["in", ...kept(items).map(i => i.uid), "out"], place_ = new Map(["in", ...items.map(i => i.uid), "out"].map((id, n) => [id, n]))
    return { nodes: out, edges: chain.slice(1).map((id, n) => ({ id: chain[n] + ">" + id, source: chain[n], target: id, type: "flow", selectable: false, data: { kind: place_.get(id)! - place_.get(chain[n])! > 1 ? "skip" : "" } })) }
  }, [data, items, wide, paint, looking, numbers, reading, layer, movable])
  useEffect(() => { setNodes(old => { const on = new Set(old.filter(n => n.selected).map(n => n.id)); return drawn.nodes.map(n => ({ ...n, selected: on.has(n.id) })) }) }, [drawn])
  const fit = useCallback(() => { requestAnimationFrame(() => flow.fitView({ padding: { x: "4%", top: "64px", bottom: "84px" }, duration: 350, maxZoom: 1.15 })) }, [flow])
  useEffect(fit, [!!data, inner, wide, left, right])
  const selectOnly = (ids: string[]) => { const on = new Set(ids); setNodes(old => old.map(n => ({ ...n, selected: on.has(n.id) }))) }

  const some = picked.size > 0 && !looking, chosen = items.filter(i => picked.has(i.uid)), alive = chosen.filter(i => !i.gone)
  const cut = () => { if (movable) change(i => kept(i).length - alive.length < 1 ? i : remove(i, picked)); else if (switchable) change(i => toggle(i, picked, "layer")) }
  const flip = (p: Part) => change(i => toggle(i, picked, p))
  const nudge = (by: number) => change(i => { const at = i.findIndex(x => picked.has(x.uid)), end = i.reduce((n, x, k) => picked.has(x.uid) ? k : n, 0); return move(i, picked, by < 0 ? Math.max(0, at - 1) : Math.min(i.length, end + 2)) })
  useEffect(() => {
    const press = (e: KeyboardEvent) => {
      if ((e.target as HTMLElement).closest?.("input,textarea,select,[role=dialog]")) return
      const k = e.key.toLowerCase(), cmd = e.ctrlKey || e.metaKey
      if (cmd && k === "z") { e.preventDefault(); setHistory(e.shiftKey ? redo : undo) } else if (cmd && k === "y") { e.preventDefault(); setHistory(redo) }
      else if (cmd && k === "a" && !looking) { e.preventDefault(); selectOnly(items.map(i => i.uid)) } else if (cmd && k === "d" && some && movable) { e.preventDefault(); change(i => duplicate(i, picked)) }
      else if (e.key === "Escape") { if (looking) setInner(undefined); else selectOnly([]) } else if (["Delete", "Backspace"].includes(e.key) && some && !fixed) cut()
    }
    addEventListener("keydown", press); return () => removeEventListener("keydown", press)
  })
  const drop = (e: DragEvent) => {
    const raw = e.dataTransfer.getData("application/x-layer"); if (!raw || !movable) return
    e.preventDefault(); const { from, index } = JSON.parse(raw) as { from: string | null; index: number }, p = flow.screenToFlowPosition({ x: e.clientX - BOX.width / 2, y: e.clientY - BOX.height / 2 })
    change(i => insert(i, from, [index], Math.max(0, Math.min(i.length, nearest(p.x, p.y, wide, i.length + 1) - 1))))
  }
  const settle = (node: AnyNode) => {
    const at = Math.max(0, Math.min(items.length, nearest(node.position.x, node.position.y, wide, items.length + 1) - 1)), ids = picked.has(node.id) ? picked : new Set([node.id]), next = move(items, ids, at)
    if (next.every((x, i) => x.uid === items[i].uid)) setNodes(old => old.map(n => ({ ...n, position: drawn.nodes.find(d => d.id === n.id)?.position ?? n.position }))); else change(() => next)
  }
  const shown = preview(items), tryIt = () => { const base = plain(model); update({ targets: dirty ? [base, { ...base, precision: model.fixed ?? "nf4", off: shown ?? [] }].map(t => ({ ...t, precision: model.fixed ?? "nf4" })) : [base] }); go("Chat") }
  const bring = (s: Saved) => { try { change(() => read(s.values.design || `0-${count - 1}`, (s.values.off ?? "").split(",").filter(Boolean), count)) } catch (e) { setError(say(e)) } }
  async function keep() { try { await send("POST", `experiments/${key}/configs`, { name: name.trim().replace(/\s+/g, "-"), pipeline: movable ? "arrange" : "silence", values: { model: model.id, ...(movable ? { design } : {}), off: off.join() } }); setName(""); readSaved() } catch (e) { setError(say(e)) } }
  const palette = source ? donors.find(d => d.id === source) : undefined

  return <div className="viz">
    <div className="vizBar"><Popover open={menu} onOpenChange={openMenu}><PopoverTrigger asChild><button className="picker row" disabled={busy}><span className="gem"><Layers3 /></span><span className="pickName">{model.name}</span><ChevronDown /></button></PopoverTrigger><PopoverContent align="start" className="menuWide"><ModelMenu from={model.experiment ?? null} chosen={model.id} able={m => !!m.readable} choose={async (m, from) => { openMenu(false); if (from && from !== key) await load(from); visualize(m.id) }} /></PopoverContent></Popover>
      <Button size="sm" variant="ghost" onClick={() => setDetails(true)}><Info /><span className="long">Model details</span></Button>
      <span className="bar1" /><Button size="icon-sm" variant="ghost" title="Undo (Ctrl+Z)" disabled={!history.past.length} onClick={() => setHistory(undo)} aria-label="Undo (Ctrl+Z)"><Undo2 /></Button><Button size="icon-sm" variant="ghost" title="Redo (Ctrl+Y)" disabled={!history.future.length} onClick={() => setHistory(redo)} aria-label="Redo (Ctrl+Y)"><Redo2 /></Button><Button size="icon-sm" variant="ghost" title="Back to the original" disabled={!dirty} onClick={() => change(() => original(count))} aria-label="Back to the original"><RotateCcw /></Button>
      <span className="bar1" /><div className="segmented" role="group" aria-label="Colour the layers by">{(Object.keys(views) as Shade[]).map(v => <button key={v} className={color === v ? "on" : ""} onClick={() => setColor(v)}>{views[v]}</button>)}</div>
      <div className="row vizEnd">{key && !fixed && <Popover><PopoverTrigger asChild><Button size="sm" variant="ghost"><FolderOpen /><span className="long">Designs</span></Button></PopoverTrigger><PopoverContent className="stack"><div className="row"><input aria-label="Name for this design" placeholder="Name this design" value={name} onChange={e => setName(e.target.value)} /><Button size="sm" disabled={!name.trim() || !dirty} onClick={keep}><Save />Save</Button></div>{saved.map(s => <button key={s.pipeline + s.name} className="fileRow" onClick={() => bring(s)}><div><strong>{s.name}</strong><small>{s.values.design || s.values.off}</small></div></button>)}{!saved.length && <p className="small">No saved designs of this model yet.</p>}</PopoverContent></Popover>}
        <Button size="sm" variant="secondary" disabled={busy || !model.can.includes("chat") || (dirty && !shown)} title={dirty && !shown ? "Moved or added layers can be tried after the model is built" : dirty ? "Ask the original and this design the same question" : "Ask this model something"} onClick={tryIt}><MessageSquare /><span className="long">{dirty ? "Try in Chat" : "Chat"}</span></Button>
        <Button size="icon-sm" variant="ghost" title="Layers to add" aria-pressed={left} onClick={() => setLeft(!left)} aria-label="Layers to add"><PanelLeft /></Button><Button size="icon-sm" variant="ghost" title="Details and jobs" aria-pressed={right} onClick={() => setRight(!right)} aria-label="Details and jobs"><PanelRight /></Button></div></div>
    <Problem text={error} />
    <div className="vizMain">
      {left && <div className="vizLeft"><h4>What the colours mean</h4><div className="keys">{(color === "kind" && !data?.layers.some(l => l.type) ? [["near", "every layer has the same type"]] : legend[color]).map(([c, t]) => t || c[0] === "s" ? <span key={c}><i className={"swatch " + c} />{t}</span> : null)}</div>
        {color === "worth" && !Object.keys(scan).length && switchable && <Button size="sm" variant="secondary" onClick={() => { setTab("measure"); setRight(true) }}>Measure the layers</Button>}
        {movable ? <><h4>Add a layer<Tip title="Adding layers">Drag a number onto the drawing, or click it to add it at the end of your selection. Layers of other models are offered when every shape and setting fits.</Tip></h4><select aria-label="Take layers from" value={source} onChange={e => setSource(e.target.value)}><option value="">This model</option>{donors.map(d => <option key={d.id} value={d.id}>{d.name}</option>)}</select>
          <div className="chipsGrid">{Array.from({ length: palette?.layers ?? count }, (_, i) => <button key={i} draggable title={`Drag layer ${i} onto the drawing`} onDragStart={e => { e.dataTransfer.setData("application/x-layer", JSON.stringify({ from: source || null, index: i })); e.dataTransfer.effectAllowed = "copy" }} onClick={() => change(list => insert(list, source || null, [i], picked.size ? list.reduce((n, x, k) => picked.has(x.uid) ? k + 1 : n, 0) : list.length))}><GripVertical />{i}</button>)}</div>{!donors.length && <p className="small">No other model here has layers of exactly this shape.</p>}</> :
          <p className="small">{fixed ? "This file is compressed, so you can look at it but not change it. Open the original to change layers." : (model.cannot?.remove_layers ?? "Its layers cannot be deleted") + "."}</p>}
        <h4>Keys</h4><p className="small keysHelp"><kbd>Shift</kbd> + drag selects several · <kbd>Del</kbd> {movable ? "removes" : "switches off"} · <kbd>Ctrl Z</kbd> undo{movable && <> · <kbd>Ctrl D</kbd> copy</>} · double-click looks inside</p></div>}
      <div className={"vizCanvas" + (looking ? " deep" : "")} ref={canvas} onDragOver={e => { if (movable) { e.preventDefault(); e.dataTransfer.dropEffect = "copy" } }} onDrop={drop}>
        {!data && !error ? <div className="waiting"><LoaderCircle className="spin" />Reading the layers</div> :
          <ReactFlow<AnyNode, Edge> forceColorMode="dark" nodes={nodes} edges={drawn.edges} nodeTypes={nodeTypes} edgeTypes={edgeTypes} onNodesChange={onNodesChange}
            onSelectionChange={({ nodes: on }) => { if (looking) choosePart(on[0]?.id); else pick(old => { const now = new Set(on.filter(n => n.type === "layer").map(n => n.id)); return now.size === old.size && [...now].every(x => old.has(x)) ? old : now }) }}
            onNodeDragStop={(_, node) => settle(node as AnyNode)} onNodeClick={() => { setTab("part") }} onlyRenderVisibleElements={count > 60} selectionMode={SelectionMode.Partial} multiSelectionKeyCode={["Shift", "Control", "Meta"]} nodesConnectable={false} deleteKeyCode={null} zoomOnDoubleClick={false} minZoom={.12} maxZoom={2.4} fitView>
            <Background gap={22} size={1.1} color="#222a35" /><Controls position="top-left" orientation="horizontal" showInteractive={false} /><MiniMap pannable zoomable style={{ width: 150, height: 96 }} nodeColor={n => n.type === "layer" ? (n as LayerNode).data.item.gone ? "#2a313c" : tones[(n as LayerNode).data.tone] ?? "#3f8f80" : "#4a5bb8"} maskColor="#0a0d12b8" /></ReactFlow>}
        {!looking && data && <div className="zoomCols"><Button size="icon-xs" variant="ghost" title="Fewer in a row" onClick={() => setColumns(Math.max(3, wide - 1))} aria-label="Fewer in a row"><Minus /></Button><small>{wide} in a row</small><Button size="icon-xs" variant="ghost" title="More in a row" onClick={() => setColumns(Math.min(24, wide + 1))} aria-label="More in a row"><Plus /></Button></div>}
        {looking && <div className="crumb"><Button size="sm" variant="secondary" onClick={() => setInner(undefined)}><ArrowLeft />All layers</Button><strong>Inside layer {looking.index}{looking.from && " of " + looking.from}</strong><Button size="icon-sm" variant="ghost" title="Layer before" onClick={() => { const at = items.indexOf(looking); if (at > 0) open(items[at - 1].uid) }} aria-label="Layer before"><ArrowLeft /></Button><Button size="icon-sm" variant="ghost" title="Next layer" onClick={() => { const at = items.indexOf(looking); if (at < items.length - 1) open(items[at + 1].uid) }} aria-label="Next layer"><ArrowRight /></Button>{reading && <span className="row muted"><LoaderCircle className="spin" />Reading its numbers</span>}</div>}
        <AnimatePresence>{some && !fixed && <motion.div className="picks" initial={{ opacity: 0, y: 16, x: "-50%" }} animate={{ opacity: 1, y: 0, x: "-50%" }} exit={{ opacity: 0, y: 16, x: "-50%" }}><strong>{chosen.length === 1 ? "Layer " + chosen[0].index : plural(chosen.length, "layer")}</strong>
          {alive.length > 0 && <>{movable && <Button size="sm" variant="secondary" disabled={kept(items).length <= alive.length} onClick={cut}><Scissors />Remove</Button>}<Button size="sm" variant="ghost" title="The layer stays in the file and is skipped" onClick={() => flip("layer")}><Power />{alive.every(i => i.off.includes("layer")) ? "Switch on" : "Switch off"}</Button><Button size="sm" variant="ghost" onClick={() => flip("attention")}>Attention</Button><Button size="sm" variant="ghost" onClick={() => flip("mlp")}>Feed-forward</Button></>}
          {alive.length < chosen.length && <Button size="sm" variant="secondary" onClick={() => change(i => restore(i, picked))}><Undo2 />Bring back</Button>}
          {movable && <><Button size="icon-sm" variant="ghost" title="Move earlier" onClick={() => nudge(-1)} aria-label="Move earlier"><ArrowLeft /></Button><Button size="icon-sm" variant="ghost" title="Move later" onClick={() => nudge(1)} aria-label="Move later"><ArrowRight /></Button><Button size="icon-sm" variant="ghost" title="Use twice (Ctrl+D)" disabled={!alive.length} onClick={() => change(i => duplicate(i, picked))} aria-label="Use twice (Ctrl+D)"><Copy /></Button></>}
          {chosen.length === 1 && <Button size="icon-sm" variant="ghost" title="Look inside" onClick={() => open(chosen[0].uid)} aria-label="Look inside"><Eye /></Button>}<Button size="icon-sm" variant="ghost" title="Clear the selection" onClick={() => selectOnly([])} aria-label="Clear the selection"><X /></Button></motion.div>}</AnimatePresence>
      </div>
      {right && data && <div className="vizRight"><Tabs value={tab} onValueChange={setTab} className="tabbed"><TabsList>{[["part", looking ? "Part" : "Layer"], ["result", "Result"], ["measure", "Measure"], ["jobs", "Jobs"]].map(([id, n]) => <TabsTrigger key={id} value={id}>{n}{id === "result" && dirty && <small>changed</small>}</TabsTrigger>)}</TabsList>
        <TabsContent value="part"><Selection model={model} data={data} chosen={looking ? [looking] : chosen} layer={layer} scan={scan} traced={traced} numbers={numbers[numberKey]} part={looking ? chosenPart : undefined} place={i => kept(items).indexOf(i)} open={open} /></TabsContent>
        <TabsContent value="result"><Result estimate={estimate} tokens={tokens} setTokens={setTokens} design={design} off={off} movable={movable} /></TabsContent>
        <TabsContent value="measure"><Measure model={model} design={movable ? design : ""} off={off} shown={shown} dirty={dirty} foreign={items.some(i => i.from && !i.gone)} scan={scan} rescan={() => { readScans(); setColor("worth") }} traced={traced} setTraced={t => { setTraced(t); setColor("change") }}
          count={count} safest={n => { const best = Object.values(scan).filter(r => r.part?.startsWith("layer:") && +r.part.split(":")[1] >= 3 && +r.part.split(":")[1] < count - 1).sort((a, b) => b.agreement - a.agreement).slice(0, n).map(r => "o" + r.part!.split(":")[1]); change(() => (movable ? remove : (i: Item[], ids: Set<string>) => toggle(i, ids, "layer"))(original(count), new Set(best))); setTab("result") }} /></TabsContent>
        <TabsContent value="jobs"><Services model={model} design={design} off={off} structural={dirty} estimate={estimate} selected={chosen.flatMap(i => i.gone ? [] : [kept(items).indexOf(i)])} scan={scan} items={items} /></TabsContent></Tabs></div>}
    </div>{details && <ModelDetails model={model} close={() => setDetails(false)} />}</div>
}
