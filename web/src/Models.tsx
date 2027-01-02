import { useEffect, useState } from "react"
import { ArrowLeft, ArrowRight, Box, Download, ExternalLink, Layers3, Save, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Input } from "@/components/ui/input"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { useLab, usePoll } from "./session"
import { CopyButton, Label, ListInput, Problem, Tip } from "./parts"
import { ModelDocuments } from "./Files"
import { Folders, MoveModel, Protection } from "./Folders"
import { Optimizations } from "./Details"
import { Checks } from "./Formats"
import { Experts } from "./Insight"
import { JobRow } from "./Tests"
import { display, enc, get, live, million, modelsOf, plain, plural, say, send, size, type Job, type LayerReport, type Model, type View } from "./types"

export function Models() {
  const { models, view, loaded, busy, talk, update, go, setView } = useLab(), { tab: first } = useLab()
  const [open, setOpen] = useState<string>(), [tab, setTab] = useState(first ?? (view ? "mine" : "all")), [error, setError] = useState("")
  const model = models.find(m => m.id === open), key = view?.experiment.id
  if (model) return <ModelPage key={model.id} model={model} close={() => setOpen(undefined)} />
  const add = async (id: string) => { setError(""); try { setView(await send<View>("PATCH", "experiments/" + key, { models: [...view!.experiment.models, id] })) } catch (e) { setError(say(e)) } }
  const card = (m: Model) => { const inside = !view || view.experiment.models.includes(m.id) || m.experiment === key; return <section key={m.id} data-guide="models.card" className="mdCard"><div className="mdText"><div className="row wrap"><h3><Box />{m.name}</h3><span className={"tag" + (m.guard === "changed" ? " s-planned" : "")}>{m.original ? m.guard === "changed" ? "changed!" : m.guard === "locked" ? "original, locked" : "original" : m.method === "format" ? "compressed" : m.method ?? "made here"}</span>{m.checked && <span className={"tag c-" + m.checked}>{{ never: "not checked", passed: "checked", look: "look at the checks", failed: "a check failed" }[m.checked]}</span>}</div>
    <p>{m.original ? m.repo : "Made from " + (m.parent ?? "an original")} · {size(m.bytes)}{m.quant && " · " + m.quant}{m.layers && " · " + plural(m.layers, "layer")}{m.experts > 0 && ` · ${m.experts} experts per layer`}{m.context ? ` · reads up to ${m.context.toLocaleString()} tokens` : ""}</p>{m.folder && <p>{m.source === "Ollama" ? "From Ollama · " : ""}<code>{m.folder}</code></p>}{m.reason && <p>Why it was made: {m.reason}</p>}{m.note && <p>{m.note}</p>}{m.tags.length > 0 && <div className="chips">{m.tags.map(t => <span className="chip" key={t}>{t}</span>)}</div>}</div>
    <div className="row wrap">{m.ready ? <><Button size="sm" variant="secondary" onClick={() => setOpen(m.id)}><Layers3 />Open</Button>{inside ? m.can.includes("chat") && <Button size="sm" disabled={busy} onClick={() => { update({ targets: [plain(m)] }); go("Chat") }}>Use in Chat<ArrowRight /></Button> : <Button size="sm" onClick={() => add(m.id)}>Add to {key}</Button>}</> : <span className="note">{m.problem ?? "Not on this computer. Get it on the Download tab."}</span>}</div></section> }
  return <div className="page wide"><h1>Models</h1><p>{view ? `What ${view.experiment.name} works with. Originals are shared and never change.` : "Originals are shared by every experiment and never change. Load an experiment to see the models it made."}</p>
    {loaded.length > 0 && <div className="row spread activeModel" data-guide="models.memory"><span>In memory: {loaded.map(t => display(t, models)).join(" and ")}</span><Button disabled={busy} variant="outline" onClick={() => talk({ op: "unload", targets: [plain()], experiment: null }, () => undefined)}>Unload</Button></div>}<Problem text={error} />
    <Tabs value={tab} onValueChange={setTab} className="tabbed"><TabsList data-guide="models.tabs">{view && <TabsTrigger value="mine">In this experiment</TabsTrigger>}<TabsTrigger value="all">Originals on this computer</TabsTrigger><TabsTrigger value="get">Download</TabsTrigger><TabsTrigger value="folders">Folders</TabsTrigger></TabsList><h2 className="sr-only">{{ mine: "Models in this experiment", all: "Originals on this computer", get: "Get a model", folders: "Model folders" }[tab] ?? "Models"}</h2>
      {view && <TabsContent value="mine">{modelsOf(view, models).map(card)}{!modelsOf(view, models).length && <section><p>No models yet. Add one from the originals.</p></section>}</TabsContent>}
      <TabsContent value="all">{models.filter(m => !m.experiment).map(card)}</TabsContent><TabsContent value="get"><Get /></TabsContent><TabsContent value="folders"><Folders /></TabsContent></Tabs></div>
}

type Found = { repo: string; downloads: number; likes: number; gated: boolean; have: boolean }
type Details = { repo: string; revision: string; files: { name: string; size: number }[]; bytes: number; free: number; problems: string[]; family: string | null; licence: string | null; name: string; have: string | null; folder: string }
function Get() {
  const { models, refresh } = useLab()
  const [q, setQ] = useState(""), [rows, setRows] = useState<Found[]>(), [chosen, choose] = useState<Details>(), [name, setName] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false), [jobs, setJobs] = useState<Job[]>([])
  const read = () => { get<Job[]>("jobs").then(j => setJobs(j.filter(x => x.pipeline === "download").slice(0, 8))).catch(() => undefined) }
  usePoll(read, 4000, [], ["jobs"])
  const running = jobs.some(j => live(j.status))
  useEffect(refresh, [running])
  const attempt = async (work: () => Promise<void>) => { setBusy(true); setError(""); try { await work() } catch (e) { setError(say(e)) } finally { setBusy(false) } }
  const look = (repo: string) => attempt(async () => { const d = await get<Details>("hub/details?repo=" + enc(repo)); choose(d); setName(d.name) })
  const fetchIt = (values: Record<string, unknown>) => attempt(async () => { await send("POST", "jobs", { jobs: [{ pipeline: "download", values }] }); choose(undefined); read() })
  const gone = models.filter(m => m.original && !m.ready && !m.folder && !m.problem)
  return <>{gone.length > 0 && <section><h3>Known to the lab, not downloaded</h3><p>Models this experiment names but whose weights are not on this computer. Each is fetched before the first stage that needs it, so nothing here stops you setting an experiment up \u2014 only running it.</p>{gone.map(m => <div className="fileRow" key={m.id}><div><strong>{m.name}</strong><small>{m.repo}</small></div><Button size="sm" disabled={busy} onClick={() => fetchIt({ catalog: m.id })}><Download />Download</Button></div>)}</section>}
    <section><h3>Find a model on Hugging Face<Tip title="Finding models">Searching sends your words to huggingface.co. Only text models in the safe safetensors format are listed. The lab never runs program code that comes with a model.</Tip></h3>
      <div className="row"><Input aria-label="Search models" placeholder="Qwen3, SmolLM, or owner/name" value={q} onChange={e => setQ(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && q.trim()) attempt(async () => setRows(await get<Found[]>("hub/search?q=" + enc(q)))) }} /><Button disabled={busy || !q.trim()} onClick={() => attempt(async () => setRows(await get<Found[]>("hub/search?q=" + enc(q))))}><Search />{busy ? "Working…" : "Search"}</Button>{/^[\w.-]+\/[\w.-]+$/.test(q.trim()) && <Button variant="secondary" disabled={busy} onClick={() => look(q.trim())}>Open this one</Button>}</div><Problem text={error} />
      {chosen && <div className="selection"><strong>{chosen.repo}</strong><p>{size(chosen.bytes)} in {plural(chosen.files.length, "file")} · {chosen.family ?? "unknown family"} · licence {chosen.licence ?? "not stated"} · {size(chosen.free)} free in {chosen.folder}{chosen.have && ` · already here as ${chosen.have}`}</p>{chosen.problems.map(p => <p className="failed" key={p}>{p}.</p>)}<div className="row"><Label text="Folder name"><Input value={name} onChange={e => setName(e.target.value)} /></Label></div><div className="row"><Button disabled={busy || !!chosen.problems.length || !!chosen.have} onClick={() => fetchIt({ repo: chosen.repo, name, revision: chosen.revision })}><Download />Download</Button><Button variant="secondary" onClick={() => choose(undefined)}>Cancel</Button></div></div>}
      {rows && !rows.length && <p>Nothing found.</p>}{rows?.map(r => <div className="fileRow" key={r.repo}><div><strong>{r.repo}</strong><small>{r.downloads?.toLocaleString()} downloads{r.gated && " · needs you to accept a licence"}{r.have && " · already here"}</small></div><Button size="sm" variant="secondary" disabled={busy} onClick={() => look(r.repo)}>Look closer</Button></div>)}</section>
    {jobs.length > 0 && <section><h3>Downloads</h3><p>Fetches running now or finished recently. A download keeps going if you leave this page, and what it fetches is never changed afterwards.</p>{jobs.map(j => <JobRow key={j.id} job={j} refresh={read} />)}</section>}
    <section><h3>By hand or with an agent</h3><p>In a terminal, in the lab's folder:</p><div className="codeBlock"><div className="row spread"><small>terminal</small><CopyButton size="xs" text="./start.sh download Qwen/Qwen3-0.6B" /></div><pre>./start.sh download Qwen/Qwen3-0.6B</pre></div><p>You can also copy a GGUF file, or a folder with <code>config.json</code>, <code>tokenizer.json</code> and <code>.safetensors</code> files, into <code>models/</code>. Models on other drives can stay where they are. Add their folder on the Folders tab.</p></section></>
}

function ModelPage({ model, close }: { model: Model; close: () => void }) {
  const { visualize, refresh } = useLab()
  const [data, setData] = useState<LayerReport>(), [error, setError] = useState(""), [open, setOpen] = useState(-1), [notes, setNotes] = useState({ tags: model.tags, note: model.note, title: model.title ?? "" }), [saved, setSaved] = useState(false)
  const torch = model.ready && model.fixed !== "gguf" && !!model.readable
  useEffect(() => {
    if (torch) get<LayerReport>(`models/${model.id}/layers`).then(setData).catch(e => setError(say(e)))
  }, [model.id])
  const total = data?.parts.reduce((n, p) => n + p.bytes, 0) ?? 1
  return <div className="page wide"><Button size="sm" variant="ghost" onClick={close}><ArrowLeft />All models</Button><h1>{model.name}</h1>
    <p>{data ? <>{data.config.num_hidden_layers} layers · width {data.config.hidden_size} · feed-forward {data.config.intermediate_size} · {data.config.num_attention_heads} attention heads{data.lineage.length > 1 && " · made from " + data.lineage.slice(1).join(" from ")}</> : `${size(model.bytes)}${model.quant ? " · " + model.quant : ""}`}</p><Problem text={error} />
    {model.ready && model.readable && <div className="row"><Button size="sm" onClick={() => visualize(model.id)}><Layers3 />Open in the Visualizer</Button></div>}
    <Tabs defaultValue={torch ? "inside" : "fit"} className="tabbed"><TabsList>{torch && <TabsTrigger value="inside">Layers and sizes</TabsTrigger>}<TabsTrigger value="viewer">Graph viewer</TabsTrigger>{model.experts > 0 && <TabsTrigger value="experts">Experts</TabsTrigger>}{model.can.includes("check") && <TabsTrigger value="checks">Checks</TabsTrigger>}<TabsTrigger value="fit">Optimizations</TabsTrigger><TabsTrigger value="documents">Documents</TabsTrigger><TabsTrigger value="place">Place and protection</TabsTrigger><TabsTrigger value="notes">Notes</TabsTrigger></TabsList><h2 className="sr-only">About {model.name}</h2>
      {torch && <TabsContent value="inside">{data && <><section><h3><Layers3 />Where the size is<Tip title="Where the size is">Which parts of this model the bytes are in, read from its own files. Nearly all of a transformer is its repeated layers and its word table. Knowing the shares is what tells you whether a change is worth making: removing a part that holds a fiftieth of the model saves a fiftieth of it, whatever else it costs.</Tip></h3>{data.parts.map(p => <div className="bar" key={p.name}><span>{p.name}</span><i><b style={{ width: Math.max(.5, 100 * p.bytes / total) + "%" }} /></i><code>{size(p.bytes)} · {million(p.parameters)}</code></div>)}</section>
        <section><h3>Layers</h3><p>Every layer of this model with its shape and how many numbers it holds. It is the map you choose from on the Visualizer page when deciding what to keep, move or remove.</p><div className="table"><table><thead><tr><th>Layer</th><th>Attention</th><th>Parameters</th><th>Size</th>{data.pruning && <th>Removed</th>}<th /></tr></thead><tbody>{data.layers.map(l => { const cut = data.pruning?.find(p => p.layer === l.index); return [<tr key={l.index}><td>{l.index}</td><td>{l.type?.replace("_attention", "") ?? "—"}</td><td>{million(l.parameters)}</td><td>{size(l.bytes)}</td>{data.pruning && <td>{cut ? `${cut.removed.length} channels, ${(cut.score_share * 100).toFixed(1)}% of score` : "—"}</td>}<td><Button size="sm" variant="ghost" onClick={() => setOpen(open === l.index ? -1 : l.index)}>{open === l.index ? "Hide" : "Tensors"}</Button></td></tr>, open === l.index && <tr key={l.index + "t"}><td colSpan={6}><pre>{l.tensors.map(t => `${t.name}  [${t.shape.join(" × ")}]  ${t.dtype}  ${size(t.bytes)}`).join("\n")}</pre></td></tr>] })}</tbody></table></div></section></>}</TabsContent>}
      <TabsContent value="viewer"><Viewer model={model} /></TabsContent>
      {model.experts > 0 && <TabsContent value="experts"><Experts model={model} /></TabsContent>}
      {model.can.includes("check") && <TabsContent value="checks"><Checks model={model} /></TabsContent>}
      <TabsContent value="fit"><section><h3>What can be done with {model.name}<Tip title="Optimizations">Worked out for this model from its files. Click one to see what it does and to set it up. Nothing starts from this list by itself.</Tip></h3><Optimizations model={model} /></section></TabsContent>
      <TabsContent value="documents"><ModelDocuments model={model.id} name={model.name} /></TabsContent>
      <TabsContent value="place"><Protection model={model} /><MoveModel model={model} /></TabsContent>
      <TabsContent value="notes"><section><h3>Notes<Tip title="Notes about a model">
        <p>What you write here travels with the model: into every report it appears in, into the parts list that says where it came from, and into every page of the lab that names it.</p>
        <p>The name is the lab&rsquo;s own, not the folder&rsquo;s. Renaming a model changes what every screen calls it and nothing on disk, so nothing that points at it breaks. The folder keeps its own name for ever.</p></Tip></h3>
        <p>Your own name, tags and remarks for this model. They travel with it in reports and in the parts list, so write what a reader a month from now would need to know.</p>
        {/* Renaming was supported by the lab and missing from this page: the address took a title,
            the list of models applied it, and there was nowhere to type one. */}
        <Label text="Name" tip="What every screen calls it. Leave it empty to go back to the name it came with. Two models cannot share a name.">
          <Input value={notes.title} maxLength={80} placeholder={model.name} onChange={e => { setNotes({ ...notes, title: e.target.value }); setSaved(false) }} /></Label>
        <Label text="Tags, separated by commas"><ListInput value={notes.tags} onChange={tags => { setNotes({ ...notes, tags }); setSaved(false) }} /></Label><Label text="Note"><Input value={notes.note} onChange={e => { setNotes({ ...notes, note: e.target.value }); setSaved(false) }} /></Label>{model.parameters && <details><summary>Settings it was made with</summary><pre>{JSON.stringify(model.parameters, null, 2)}</pre></details>}<div className="row"><Button size="sm" onClick={async () => { setError(""); try { await send("PUT", `models/${model.id}/notes`, notes); setSaved(true); refresh() } catch (e) { setError(say(e)) } }}><Save />{saved ? "Saved" : "Save"}</Button></div></section></TabsContent></Tabs></div>
}

function Viewer({ model }: { model: Model }) {
  const { openPipeline, view } = useLab()
  const [files, setFiles] = useState<{ name: string; bytes: number; graph: boolean; note?: string }[]>([]), [url, setUrl] = useState(""), [error, setError] = useState("")
  useEffect(() => { get<typeof files>("viewer?model=" + model.id).then(setFiles).catch(e => setError(say(e))) }, [model.id])
  async function show(file: string) { setError(""); setUrl(""); try { const r = await send<{ url: string }>("POST", "viewer", { model: model.id, file }); setUrl(r.url + "/?t=" + Date.now()) } catch (e) { setError(say(e)) } }
  return <section><h3><ExternalLink />Graph viewer<Tip title="Graph viewer">Opens the file in Netron, a free viewer that runs on this computer. An ONNX graph shows how the operations connect. A weight file only lists its tensors.</Tip></h3>
    {!files.some(f => f.graph) && <div className="row spread wrap"><p>No ONNX graph of this model yet.</p>{view && model.can.includes("convert") && <Button size="sm" onClick={() => openPipeline("onnx", { model: model.id })}>Make one</Button>}</div>}
    <div className="row wrap">{files.map(f => <Button key={f.name} size="sm" variant={f.graph ? "default" : "secondary"} title={f.note} onClick={() => show(f.name)}>{f.graph ? "Graph · " : ""}{f.name} · {size(f.bytes)}</Button>)}</div><Problem text={error} />
    {url && <><iframe className="netron" title="Model graph" src={url} /><a className="row" href={url} target="_blank" rel="noreferrer">Open in a new tab <ExternalLink /></a></>}</section>
}
