import { useEffect, useState } from "react"
import { Dialog as Sheet } from "radix-ui"
import { ArrowRight, Boxes, CheckCircle2, Circle, CircleSlash, Clock, FileText, GitBranch, Layers3, Plus, SlidersHorizontal, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { useLab } from "./session"
import { Problem, Tip } from "./parts"
import { Checks } from "./Formats"
import { get, million, plain, plural, precision, runtimeOf, say, send, size, type Coverage, type LayerReport, type Model, type Test, type View } from "./types"

const groups = [["on", "Working now", CheckCircle2], ["available", "Can be added", Circle], ["no", "Not for this model", CircleSlash], ["planned", "Not built yet", Clock]] as const

/* What the optimization list means for one model. Shown beside the pipelines, in the details and on the model's page. */
export function Optimizations({ model, onUse }: { model: Model; onUse?: () => void }) {
  const { view, setView, openPipeline, update, go, create } = useLab()
  const [rows, setRows] = useState<Coverage[]>(), [error, setError] = useState(""), [open, setOpen] = useState<string>(), plan = view?.experiment.optimizations ?? []
  useEffect(() => { setRows(undefined); get<Coverage[]>(`models/${model.id}/optimizations`).then(setRows).catch(e => setError(say(e))) }, [model.id])
  const start = (c: Coverage) => { onUse?.(); if (c.action === "switch") { update({ targets: [plain(model)] }); go("Chat") } else openPipeline(c.action!, c.id === "distillation" ? { teacher: model.id } : { model: model.id }) }
  const flip = async (id: string) => { try { setView(await send<View>("PATCH", "experiments/" + view!.experiment.id, { optimizations: plan.includes(id) ? plan.filter(x => x !== id) : [...plan, id] })) } catch (e) { setError(say(e)) } }
  return <div className="stack"><Problem text={error} />{!rows && !error && <p>Checking this model…</p>}{groups.map(([state, name, Icon]) => { const mine = rows?.filter(r => r.state === state) ?? []; return mine.length > 0 && <div key={state}><h4 className={"opt-" + state}><Icon />{name}<small>{mine.length}</small></h4><div className="optChips">{mine.map(c => <button key={c.id} aria-expanded={open === c.id} className={"optChip opt-" + state + (open === c.id ? " open" : "")} onClick={() => setOpen(open === c.id ? undefined : c.id)}><Icon />{c.name}{plan.includes(c.id) && <em>planned</em>}</button>)}</div>
    {mine.filter(c => c.id === open).map(c => <div className="effect" key={c.id}><p>{c.summary}</p>{!c.summary.startsWith(c.why.replace(/\.$/, "")) && <p>{c.why}</p>}<div className="row wrap">{state === "available" && c.action && (view ? <Button size="sm" onClick={() => start(c)}>{c.action === "switch" ? "Use it in Chat" : "Set it up"}<ArrowRight /></Button> : <Button size="sm" onClick={() => { onUse?.(); create() }}>Start an experiment for this</Button>)}{view && <Button size="sm" variant="secondary" onClick={() => flip(c.id)}><Plus />{plan.includes(c.id) ? "Take off the plan" : "Put on the experiment's plan"}</Button>}</div></div>)}</div> })}</div>
}

/* Everything known about one model, beside the page you are on. */
export function ModelDetails({ model, close }: { model: Model; close: () => void }) {
  const { models, experiments, visualize, go, view } = useLab()
  const [data, setData] = useState<LayerReport>(), [tests, setTests] = useState<Test[]>([]), [error, setError] = useState("")
  useEffect(() => {
    if (model.ready && model.readable) get<LayerReport>(`models/${model.id}/layers`).then(setData).catch(e => setError(say(e)))
    get<Test[]>(view ? "tests?experiment=" + view.experiment.id : "tests?everywhere=true").then(t => setTests(t.filter(x => x.target?.model === model.id))).catch(() => undefined)
  }, [model.id, view?.experiment.id])
  const total = data?.parts.reduce((n, p) => n + p.bytes, 0) || 1, chain = data?.lineage ?? [], from = experiments.find(e => e.id === model.experiment), settings = Object.entries(model.parameters ?? {}).filter(([k, v]) => v != null && v !== "" && v !== false && !["experiment", "out", "method", "data"].includes(k))
  return <Sheet.Root open onOpenChange={v => !v && close()}><Sheet.Portal><Sheet.Overlay className="sheetBack" /><Sheet.Content className="sideSheet" aria-describedby={undefined}>
    <div className="row spread"><span className={"tag " + (model.original ? "" : "s-planned")}>{model.original ? model.guard === "changed" ? "original, but its files changed" : model.guard === "locked" ? "original, locked" : "original, never changed" : "made here"}</span><Sheet.Close asChild><Button size="icon-sm" variant="ghost" aria-label="Close details"><X /></Button></Sheet.Close></div>
    <Sheet.Title asChild><h2>{model.name}</h2></Sheet.Title><p>{model.original ? model.repo : `Made ${from ? "in " + from.name + " " : ""}from ${model.parent ?? "another model"}${model.method ? " by " + model.method : ""}.`}{model.reason && ` Why: ${model.reason}`}</p>
    <div className="row wrap">{model.readable && <Button size="sm" onClick={() => { close(); visualize(model.id) }}><Layers3 />Visualize</Button>}<Button size="sm" variant="secondary" onClick={() => { close(); go("Models") }}><Boxes />All models</Button></div>
    {chain.length > 1 && <section><h3><GitBranch />How it was made</h3><ol className="chain">{[...chain].reverse().map(id => { const m = models.find(x => x.id === id); return <li key={id} className={id === model.id ? "on" : ""}><strong>{m?.name ?? id}</strong><small>{m?.original ? "original" : [m?.method, m?.quant].filter(Boolean).join(" · ") || "made here"}</small></li> })}</ol></section>}
    <section><h3><Layers3 />What it is</h3><div className="facts2">{([["Size", size(model.bytes)], ["Stored as", model.fixed ? model.quant || precision(model.fixed) : "16-bit"], ["Runs in", model.fixed === "gguf" ? "llama.cpp" : runtimeOf(plain(model)) === "format" ? "its own program" : "PyTorch"], ["Family", model.family ?? "unknown"], ["Layers", model.layers ?? "unknown"], ["Reads up to", model.context ? model.context.toLocaleString() + " tokens" : "unknown"], ["Experts per layer", model.experts || "none"], ["Adapters", model.adapters.join(", ") || "none"]] as const).map(([k, v]) => <div className="fact" key={k}><span>{k}</span><b>{v}</b></div>)}</div>
      {data?.parts.map(p => <div className="share" key={p.name}><span>{p.name}</span><i><b style={{ width: Math.max(1, 100 * p.bytes / total) + "%" }} /></i><code>{million(p.parameters)} · {size(p.bytes)}</code></div>)}<Problem text={error} /></section>
    {model.can.includes("check") && <Checks model={model} onUse={close} />}
    <section><h3><SlidersHorizontal />Optimizations<Tip title="Optimizations">Worked out from this model's own files and history. Click one to see what it does and to set it up. Nothing starts by itself.</Tip></h3><Optimizations model={model} onUse={close} /></section>
    <section><h3><CheckCircle2 />What you can do with it</h3><div className="chips">{Object.entries({ chat: "Chat", test: "Test", switch: "Switch layers off", train: "Train", prune: "Prune", quantize: "Compress for PyTorch", convert: "Convert to other formats", remove_layers: "Rebuild layers", silence: "Save switched-off parts", ...(model.experts ? { trim_experts: "Remove unused experts" } : {}) }).map(([k, name]) => <span key={k} className={"chip" + (model.can.includes(k) ? "" : " no")} title={model.can.includes(k) ? "" : model.cannot?.[k] ?? "Not for this kind of file"}>{model.can.includes(k) ? <CheckCircle2 /> : <CircleSlash />}{name}</span>)}</div></section>
    {settings.length > 0 && <section><h3>Settings it was made with</h3><div className="facts2">{settings.slice(0, 30).map(([k, v]) => <div className="fact" key={k}><span>{k.replaceAll("_", " ")}</span><b>{typeof v === "object" ? JSON.stringify(v) : String(v)}</b></div>)}</div></section>}
    <section><h3>Tests</h3>{tests.length ? tests.slice(0, 8).map(t => <div className="fileRow" key={t.id}><div><strong>{t.set_name ?? t.set}</strong><small>{t.experiment ?? "no experiment"} · {(t.technique_names ?? t.techniques).join(", ") || "plain"}</small></div><b>{t.summary?.accuracy != null ? Math.round(t.summary.accuracy * 100) + "%" : t.status}</b></div>) : <p>Not tested yet{view ? "" : ". Tests belong to an experiment"}.</p>}{tests.length > 8 && <p className="small">And {plural(tests.length - 8, "more test")}.</p>}</section>
    {model.ready && <section><h3><FileText />Its papers<Tip title="Papers of a model">Both are put together from the lab's own records. The card is for people. The parts list names the original, the data and every file with its checksum, in the CycloneDX format that security tools read. A large model is read once for this, which can take a minute.</Tip></h3><div className="row wrap"><Button size="sm" variant="secondary" asChild><a href={`/api/models/${model.id}/card`} download>Model card</a></Button><Button size="sm" variant="secondary" asChild><a href={`/api/models/${model.id}/parts`} download>Parts list</a></Button></div></section>}
  </Sheet.Content></Sheet.Portal></Sheet.Root>
}
