import {useEffect,useState,type ReactNode} from "react"
import {Play,Square,Copy,Printer,GitCompareArrows,X,Layers3,ExternalLink,Save,Cpu} from "lucide-react"
import {Button} from "@/components/ui/button"
import {GraphView} from "./Graph"
import {get,send,type Benchmark,type Catalog,type Comparison,type Devices,type Field,type Graph,type Job,type LayerReport,type Model,type Rate} from "./types"

const say=(e:unknown)=>e instanceof Error?e.message:"Request failed"
const million=(n:number)=>n>=1e9?(n/1e9).toFixed(2)+"B":(n/1e6).toFixed(1)+"M"
const size=(n?:number|null)=>n==null?"—":n>=1e9?(n/1e9).toFixed(2)+" GB":(n/1e6).toFixed(1)+" MB"
const share=(r?:Rate)=>!r||r.rate==null?"—":Math.round(r.rate*100)+"%"
const live=(status:string)=>status==="running"||status==="stopping"
function usePoll(work:()=>void,ms:number,deps:unknown[]){useEffect(()=>{work();const t=setInterval(work,ms);return ()=>clearInterval(t)},deps)}

/* Pick any number of named entries, used for techniques and optimizations. */
export function Toggles({items,value,onChange,disabled}:{items:{id:string;name:string;summary:string}[];value:string[];onChange:(v:string[])=>void;disabled?:(id:string)=>boolean}){
 return <div className="toggles">{items.map(t=><label className="row toggle" key={t.id}>
  <input type="checkbox" disabled={disabled?.(t.id)} checked={value.includes(t.id)} onChange={e=>onChange(e.target.checked?[...value,t.id]:value.filter(x=>x!==t.id))}/>
  <span><strong>{t.name}</strong><small>{t.summary}</small></span></label>)}</div>
}

export function GraphPage({graph}:{graph?:Graph}){
 const [sets,setSets]=useState<{id:string;name:string;source:string}[]>([])
 const [chosen,choose]=useState("atlas")
 const [other,setOther]=useState<Graph>()
 useEffect(()=>{get<typeof sets>("graphs").then(setSets).catch(()=>setSets([]))},[])
 useEffect(()=>{setOther(undefined);if(chosen!=="atlas")get<Graph>("graph?dataset="+encodeURIComponent(chosen)).then(setOther).catch(()=>setOther(undefined))},[chosen])
 const set=sets.find(s=>s.id===chosen)
 return <>{sets.length>1&&<div className="viewer picker-bar"><label>Graph<select value={chosen} onChange={e=>choose(e.target.value)}>{sets.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>{set&&<p>Source · <code>{set.source}</code></p>}</div>}
 <GraphView key={chosen} graph={chosen==="atlas"?graph:other}/></>
}

function Control({f,value,values,set,catalog,models}:{f:Field;value:unknown;values:Record<string,unknown>;set:(v:unknown)=>void;catalog:Catalog;models:Model[]}){
 const model=models.find(m=>m.id===values.model)
 const text=f.label+(f.required?" *":"")
 if(f.kind==="flag")return <label className="row toggle"><input type="checkbox" checked={!!value} onChange={e=>set(e.target.checked)}/><span>{f.label}</span></label>
 if(f.kind==="techniques"||f.kind==="optimizations"){
  const runtime=model?.fixed==="gguf"?"gguf":"torch"
  const items=f.kind==="techniques"?catalog.techniques.filter(t=>!t.runtime||t.runtime===runtime):catalog.optimizations.filter(o=>o.runtime===runtime)
  return <fieldset><legend>{f.label}</legend><Toggles items={items} value={(value as string[])??[]} onChange={set}/></fieldset>
 }
 if(f.kind==="number")return <label>{text}<input type="number" step="any" min={f.min} max={f.max} value={String(value??"")} onChange={e=>set(e.target.value===""?null:+e.target.value)}/></label>
 const options:{id:string;name:string}[]|undefined=
  f.kind==="model"?models.filter(m=>m.ready).map(m=>({id:m.id,name:m.name})):
  f.kind==="adapter"?(model?.adapters??[]).map(id=>({id,name:id})):
  f.kind==="data"?catalog.datasets.map(id=>({id,name:id})):
  f.kind==="set"?catalog.sets:
  f.kind==="choice"?f.options!.map(id=>({id,name:id})):undefined
 if(options)return <label>{text}<select value={String(value??"")} onChange={e=>set(e.target.value||null)}>{f.default===undefined&&<option value="">{options.length?"Choose…":f.kind==="data"?"Add a .jsonl file to datasets/":"None available"}</option>}{options.map(o=><option key={o.id} value={o.id}>{o.name}</option>)}</select></label>
 return <label>{text}<input value={String(value??"")} placeholder={f.hint} onChange={e=>set(e.target.value)}/></label>
}

function JobRow({job,refresh,open}:{job:Job;refresh:()=>void;open:boolean}){
 const [shown,show]=useState(open),[log,setLog]=useState("")
 useEffect(()=>{
  if(!shown)return
  const read=()=>get<string>("jobs/"+job.id+"/log").then(setLog).catch(()=>undefined)
  read();if(!live(job.status))return
  const t=setInterval(read,2000);return ()=>clearInterval(t)
 },[shown,job.id,job.status])
 return <section><div className="row spread wrap"><strong>{job.name} · {String(job.values.out??job.values.model??"")}</strong><span className={"state "+job.status}>{job.status}</span></div>
 <p>{new Date(job.created).toLocaleString()}{job.seconds!=null&&" · "+job.seconds+" s"}</p>
 {shown&&<pre className="log">{log||"No output yet"}</pre>}
 <div className="row"><Button variant="secondary" size="sm" onClick={()=>show(!shown)}>{shown?"Hide":"Show"} log</Button>
 {job.status==="running"&&<Button variant="outline" size="sm" onClick={()=>send("DELETE","jobs/"+job.id).finally(refresh)}><Square/>Stop</Button>}</div></section>
}

export function Pipelines({catalog,models,busy,changed}:{catalog?:Catalog;models:Model[];busy:boolean;changed:()=>void}){
 const [id,setId]=useState("benchmark")
 const [values,setValues]=useState<Record<string,unknown>>({})
 const [jobs,setJobs]=useState<Job[]>([])
 const [error,setError]=useState("")
 const [devices,setDevices]=useState<Devices>()
 const refresh=()=>{get<Job[]>("jobs").then(setJobs).catch(()=>undefined)}
 usePoll(refresh,3000,[])
 const active=jobs.some(j=>live(j.status))
 useEffect(changed,[active])
 useEffect(()=>{get<Devices>("devices").then(setDevices).catch(()=>undefined)},[])
 const p=catalog?.pipelines.find(x=>x.id===id)
 if(!catalog||!p)return <div className="page"><h1>Pipelines</h1><p>Waiting for the API. Restart it if it was already running before this update.</p></div>
 const filled=(f:Field)=>values[f.name]??f.default??null
 const fields=p.fields.map(f=>f.name==="precision"&&f.options?.includes("gguf")?{...f,options:models.find(m=>m.id===values.model)?.fixed?[models.find(m=>m.id===values.model)!.fixed!]:["bf16","nf4","int8"]}:f)
 function set(name:string,v:unknown){
  setValues(old=>{
   const next={...old,[name]:v}
   if(name==="model"){next.adapter=null;next.optimizations=[];if(p!.fields.some(f=>f.options?.includes("gguf")&&f.name==="precision"))next.precision=models.find(m=>m.id===v)?.fixed??"bf16"}
   return next})
 }
 async function start(){
  setError("")
  const body=Object.fromEntries(p!.fields.map(f=>[f.name,filled(f)]))
  try{await send("POST","jobs",{pipeline:id,values:body});refresh();setValues(old=>({...old,out:""}))}catch(e){setError(say(e))}
 }
 return <div className="page"><h1>Pipelines</h1><p>Each run writes a new variant or report. Original models are never changed.</p>
 {devices&&<div className="chips">{devices.gpus.map(g=>{const usable=devices.torch.some(t=>t.usable&&t.name===g.name),vulkan=devices.llama.some(l=>l.name===g.name);return <span className="chip" key={g.index}><Cpu/>{g.name} · {(g.total_mb/1024).toFixed(0)} GB · {[usable&&"PyTorch",vulkan&&"llama.cpp"].filter(Boolean).join(" + ")||"display only"}</span>})}</div>}
 <div className="pipeline">
 <nav className="side">{["Measure","Adapt","Shrink","Export"].map(g=><div key={g}><small>{g}</small>{catalog.pipelines.filter(x=>x.group===g).map(x=><button key={x.id} className={x.id===id?"on":""} onClick={()=>{setId(x.id);setError("");setValues(v=>({model:v.model}))}}>{x.name}</button>)}</div>)}</nav>
 <section><h3>{p.name}</h3><p>{p.summary}</p>
 <div className="fields">{fields.map(f=><Control key={id+f.name} f={f} value={filled(f)} values={values} set={v=>set(f.name,v)} catalog={catalog} models={models}/>)}</div>
 {error&&<p className="failed" role="alert">{error}</p>}
 <Button disabled={busy||active} onClick={start}><Play/>{active?"Another job is running":"Start "+p.name}</Button></section></div>
 <h2>Jobs</h2>{!jobs.length&&<section>No jobs yet.</section>}
 {jobs.map(j=><JobRow key={j.id} job={j} refresh={refresh} open={live(j.status)}/>)}
 <h2>Optimization coverage</h2><div className="table"><table><thead><tr><th>Optimization</th><th>Status</th><th>What it does here</th></tr></thead><tbody>{catalog.optimizations.map(o=><tr key={o.id}><td>{o.name}</td><td><span className={"tag s-"+o.status}>{o.status}</span></td><td>{o.summary}</td></tr>)}</tbody></table></div>
 </div>
}

const label=(b:Benchmark)=>b.label||[b.model,b.target?.precision,b.target?.adapter].filter(Boolean).join(" · ")
export function Benchmarks(){
 const [items,setItems]=useState<Benchmark[]>([])
 const [chosen,setChosen]=useState<string[]>([])
 const [report,setReport]=useState<Comparison>()
 const [detail,setDetail]=useState<Benchmark>()
 const [note,setNote]=useState("")
 usePoll(()=>{get<Benchmark[]>("benchmarks").then(setItems).catch(()=>undefined)},8000,[])
 const pick=(id:string)=>setChosen(c=>c.includes(id)?c.filter(x=>x!==id):[...c,id])
 async function attempt(work:()=>Promise<void>){setNote("");try{await work()}catch(e){setNote(say(e))}}
 return <div className="page wide"><h1>Benchmarks</h1><p>Tick runs to compare them. The first one you tick is the reference.</p>
 {note&&<p className="failed" role="alert">{note}</p>}
 {!items.length?<section>No benchmarks yet. Start one from Pipelines.</section>:<div className="table"><table><thead><tr><th/><th>Run</th><th>Question set</th><th>Techniques</th><th>Correct</th><th>Ignoring format</th><th>Precision</th><th>Tok/s</th><th>GPU MiB</th><th/></tr></thead>
 <tbody>{items.map(b=>{const s=b.summary,q=s?.quality;return <tr key={b.id}><td><input type="checkbox" aria-label={"Compare "+label(b)} checked={chosen.includes(b.id)} onChange={()=>pick(b.id)}/></td>
 <td><strong>{label(b)}</strong><small>{new Date(b.created).toLocaleString()}{b.status!=="complete"&&" · "+b.status}</small></td><td>{b.set}{b.draft_keys>0&&<small>answers not reviewed</small>}</td><td>{b.techniques.length||"none"}</td>
 <td>{s?.accuracy!=null?`${Math.round(s.accuracy*100)}% (${s.correct}/${s.cases})`:"—"}</td><td>{share(q?.content)}</td><td>{share(q?.eligible_precision)}</td><td>{s?.performance?.tokens_s_median??"—"}</td><td>{s?.performance?.peak_gpu_mb?.toLocaleString()??"—"}</td>
 <td><Button size="sm" variant="ghost" onClick={()=>attempt(async()=>setDetail(await get<Benchmark>("benchmarks/"+b.id)))}>Answers</Button></td></tr>})}</tbody></table></div>}
 <div className="row"><Button disabled={chosen.length<2} onClick={()=>attempt(async()=>setReport(await get<Comparison>("benchmarks/compare?ids="+chosen.join(","))))}><GitCompareArrows/>Compare {chosen.length||""}</Button></div>
 {report&&<section className="report"><div className="row spread noprint"><h3>Report</h3><div className="row"><Button size="sm" variant="secondary" onClick={()=>attempt(async()=>{await navigator.clipboard.writeText(report.markdown);setNote("Report copied")})}><Copy/>Copy Markdown</Button><Button size="sm" variant="secondary" onClick={()=>window.print()}><Printer/>Print or save PDF</Button><Button size="icon-sm" variant="ghost" title="Close report" onClick={()=>setReport(undefined)}><X/></Button></div></div>
 <Report text={report.markdown}/>
 <h3>Case by case</h3><div className="table"><table><thead><tr><th>Case</th>{report.runs.map(r=><th key={r.id}>{r.name}</th>)}</tr></thead><tbody>{report.cases.map(c=><tr key={c.id}><td>{c.id}</td>{c.results.map((r,i)=><td key={i} className={r?"complete":"failed"}>{r==null?"—":r?"Correct":"Wrong"}</td>)}</tr>)}</tbody></table></div></section>}
 {detail&&<section><div className="row spread"><h3>{label(detail)}</h3><Button size="icon-sm" variant="ghost" title="Close answers" onClick={()=>setDetail(undefined)}><X/></Button></div>
 {detail.rows?.map(r=><details key={r.id}><summary><b className={r.score?.total?"complete":"failed"}>{r.score?.total?"Correct":"Wrong"}</b> {r.id}{r.error&&" · "+r.error}</summary><pre>{r.answer}</pre>
 {!!r.expected&&<pre>Expected {JSON.stringify(r.expected,null,1)}</pre>}{r.checks?.map(c=><p key={c.name}><b className={c.ok?"complete":"failed"}>{c.ok?"Pass":"Fail"}</b> {c.name}{!c.ok&&c.detail&&" · "+c.detail}</p>)}</details>)}</section>}
 </div>
}

/* Renders the small Markdown subset the report endpoint produces. */
function Report({text}:{text:string}){
 const out:ReactNode[]=[],lines=text.split("\n")
 const plain=(s:string)=>s.split("**").map((x,i)=>i%2?<b key={i}>{x}</b>:x)
 for(let i=0;i<lines.length;i++){
  const l=lines[i]
  if(l.startsWith("|")){
   const rows:string[][]=[];while(lines[i]?.startsWith("|")){rows.push(lines[i].slice(1,-1).split("|").map(x=>x.trim()));i++}
   out.push(<div className="table" key={i}><table><thead><tr>{rows[0].map((c,j)=><th key={j}>{c}</th>)}</tr></thead><tbody>{rows.slice(2).map((r,k)=><tr key={k}>{r.map((c,j)=><td key={j}>{c}</td>)}</tr>)}</tbody></table></div>)
  }else if(l.startsWith("# "))out.push(<h2 key={i}>{l.slice(2)}</h2>)
  else if(l.startsWith("## "))out.push(<h3 key={i}>{l.slice(3)}</h3>)
  else if(l)out.push(<p key={i}>{plain(l.replace(/^[>-] /,""))}</p>)
 }
 return <>{out}</>
}

export function LayerView({model,close,changed}:{model:Model;close:()=>void;changed:()=>void}){
 const [data,setData]=useState<LayerReport>()
 const [files,setFiles]=useState<{name:string;bytes:number;graph:boolean;note?:string}[]>([])
 const [url,setUrl]=useState("")
 const [error,setError]=useState("")
 const [open,setOpen]=useState(-1)
 const [tags,setTags]=useState(model.tags.join(", ")),[note,setNote]=useState(model.note),[saved,setSaved]=useState(false)
 useEffect(()=>{
  if(model.fixed!=="gguf")get<LayerReport>(`models/${model.id}/layers`).then(setData).catch(e=>setError(say(e)))
  get<typeof files>("viewer?model="+model.id).then(setFiles).catch(()=>setFiles([]))
 },[model.id])
 const total=data?.parts.reduce((n,p)=>n+p.bytes,0)??1
 async function view(file:string){setError("");try{setUrl("");const r=await send<{url:string}>("POST","viewer",{model:model.id,file});setUrl(r.url+"/?t="+Date.now())}catch(e){setError(say(e))}}
 async function keep(){setError("");try{await send("PUT",`models/${model.id}/notes`,{tags:tags.split(",").map(t=>t.trim()).filter(Boolean),note});setSaved(true);changed()}catch(e){setError(say(e))}}
 return <div className="page wide"><div className="row spread"><h1>{model.name}</h1><Button variant="secondary" onClick={close}><X/>Back to models</Button></div>
 {data&&<p>{data.config.num_hidden_layers} layers · width {data.config.hidden_size} · feed-forward {data.config.intermediate_size} · {data.config.num_attention_heads} heads{data.lineage.length>1&&" · made from "+data.lineage.slice(1).join(" from ")}</p>}
 {model.reason&&<p>Reason · {model.reason}</p>}
 {error&&<p className="failed" role="alert">{error}</p>}
 <section><h3>Tags and notes</h3><div className="fields"><label>Tags, separated by commas<input value={tags} onChange={e=>{setTags(e.target.value);setSaved(false)}}/></label><label>Note<input value={note} onChange={e=>{setNote(e.target.value);setSaved(false)}}/></label></div><div className="row"><Button size="sm" variant="secondary" onClick={keep}><Save/>{saved?"Saved":"Save"}</Button></div></section>
 {files.length>0&&<section><h3><ExternalLink/>Graph viewer</h3><p>Opens in Netron. ONNX graphs show how operations connect. Weight files list their tensors.</p>
 {!files.some(f=>f.graph)&&<p>No ONNX graph yet. Create one with Pipelines, Export ONNX graph.</p>}
 <div className="row wrap">{files.map(f=><Button key={f.name} size="sm" variant={f.graph?"default":"secondary"} title={f.note} onClick={()=>view(f.name)}>{f.graph?"Graph · ":""}{f.name} · {size(f.bytes)}</Button>)}</div>
 {files.filter(f=>f.graph&&f.note).map(f=><p key={f.name}>{f.name} · {f.note}</p>)}
 {url&&<><iframe className="netron" title="Model graph" src={url}/><a className="row" href={url} target="_blank" rel="noreferrer">Open in a new tab <ExternalLink/></a></>}</section>}
 {data&&<><section><h3><Layers3/>Where the size is</h3>{data.parts.map(p=><div className="bar" key={p.name}><span>{p.name}</span><i><b style={{width:Math.max(.5,100*p.bytes/total)+"%"}}/></i><code>{size(p.bytes)} · {million(p.parameters)}</code></div>)}</section>
 <section><h3>Layers</h3><div className="table"><table><thead><tr><th>Layer</th><th>Attention</th><th>Parameters</th><th>Size</th>{data.pruning&&<th>Removed</th>}<th/></tr></thead><tbody>{data.layers.map(l=>{const cut=data.pruning?.find(p=>p.layer===l.index);return [<tr key={l.index}><td>{l.index}</td><td>{l.type?.replace("_attention","")??"—"}</td><td>{million(l.parameters)}</td><td>{size(l.bytes)}</td>{data.pruning&&<td>{cut?`${cut.removed.length} channels, ${(cut.score_share*100).toFixed(1)}% of score`:"—"}</td>}<td><Button size="sm" variant="ghost" onClick={()=>setOpen(open===l.index?-1:l.index)}>{open===l.index?"Hide":"Tensors"}</Button></td></tr>,
 open===l.index&&<tr key={l.index+"t"}><td colSpan={6}><pre>{l.tensors.map(t=>`${t.name}  [${t.shape.join(" × ")}]  ${t.dtype}  ${size(t.bytes)}`).join("\n")}</pre></td></tr>]})}</tbody></table></div></section></>}
 </div>
}
