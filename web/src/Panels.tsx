import {Box, Layers3, Database, Download, ArrowRight,RotateCcw} from "lucide-react"
import {Button} from "@/components/ui/button"
import {Toggles} from "./Lab"
import {display,precision,type Catalog,type Model,type Target,type Run,type Payload} from "./types"

export function Selector({value,models,onChange,label,optimizations=[]}:{optimizations?:Catalog["optimizations"];value:Target;models:Model[];onChange:(v:Target)=>void;label:string}){
 const model=models.find(m=>m.id===value.model)
 return <div className="selection">
 <strong>{label}</strong>
 <div className="row wrap">
 <label>Checkpoint<select value={value.model} onChange={e=>onChange({model:e.target.value,precision:models.find(m=>m.id===e.target.value)?.fixed??(value.precision==="gguf"?"bf16":value.precision),adapter:null,optimizations:[]})}>
 {models.map(m=><option key={m.id} value={m.id}>{m.name}{m.ready?"":" · unavailable"}</option>)}</select></label>
 <label>Precision<select value={value.precision} disabled={!!model?.fixed} onChange={e=>onChange({...value,precision:e.target.value})}>{(model?.fixed?[model.fixed]:["bf16","nf4","int8"]).map(k=><option value={k} key={k}>{precision(k)}</option>)}</select></label>
 <label>Adapter<select value={value.adapter??""} onChange={e=>onChange({...value,adapter:e.target.value||null})}><option value="">None</option>{model?.adapters.map(k=><option key={k}>{k}</option>)}</select></label></div>
 <Toggles items={optimizations.filter(o=>o.runtime===(model?.fixed==="gguf"?"gguf":"torch"))} value={value.optimizations??[]} onChange={optimizations=>onChange({...value,optimizations})}/>
 <p>{model?.kind} · {model?.repo} · {model?.ready?"Local":"Missing files"}</p></div>
}

export function Models({models,loaded,choose,unload,busy,inspect}:{inspect:(m:Model)=>void;models:Model[];loaded?:Target;choose:(m:Model)=>void;unload:()=>void;busy:boolean}){
 return <div className="page"><h1>Local models</h1><p>Original checkpoints and saved variants from the models folder.</p>
 {loaded&&<div className="row spread activeModel">{display(loaded,models)}<Button disabled={busy} variant="outline" onClick={unload}>Unload</Button></div>}
 {models.map(m=><section key={m.id}><div className="row spread"><h3><Box/>{m.name}</h3><span className="tag">{m.kind}</span></div>
 <p>{m.repo} · {(m.bytes/1e9).toFixed(2)} GB · {m.context?.toLocaleString()} native context · {m.adapters.length} adapters{m.parent&&" · from "+m.parent}</p>
 {m.reason&&<p>Reason · {m.reason}</p>}{m.tags?.length>0&&<div className="chips">{m.tags.map(t=><span className="chip" key={t}>{t}</span>)}</div>}
 <code>{m.revision}</code><div className="row spread wrap"><span className="row"><Database/>{m.ready?"Available locally":"Missing files"}</span>
 {m.ready?<span className="row"><Button variant="ghost" onClick={()=>inspect(m)}><Layers3/>Inspect layers</Button><Button variant="secondary" disabled={busy} onClick={()=>choose(m)}>Select model <ArrowRight/></Button></span>:<code>./start.sh download {m.id}</code>}</div></section>)}
 </div>
}

export function Experiments({runs,models,replay,busy}:{runs:Run[];models:Model[];replay:(p:Payload)=>void;busy:boolean}){
 return <div className="page"><h1>Experiments</h1><p>Latest 50 local runs. Replays use the recorded prompts and settings with the current files.</p>
 {!runs.length&&<section>No runs yet. Send a prompt or run an exact-match check in Chat.</section>}
 {runs.map(r=><section key={r.id}>
 <div className="row spread wrap"><strong>{display(r.target,models)}</strong><span className={"state "+r.status}>{r.status}</span></div>
 <p>{new Date(r.created).toLocaleString()} · {r.request.op}</p>
 <b>{r.request.prompt}</b><pre>{r.answer}</pre>
 <details><summary>Trace, evidence and metrics</summary><pre>{JSON.stringify(r,null,2)}</pre></details>
 <div className="row wrap"><Button disabled={busy} variant="secondary" onClick={()=>replay(r.request)}><RotateCcw/>Replay {r.request.targets.length>1?"pair":""}</Button>
 <Button asChild variant="outline"><a download={r.id+".json"} href={"data:application/json;charset=utf-8,"+encodeURIComponent(JSON.stringify(r,null,2))}><Download/>JSON</a></Button></div>
 </section>)}</div>
}
