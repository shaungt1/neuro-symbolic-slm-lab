import {Box, Database, Download, ArrowRight,RotateCcw} from "lucide-react"
import {Button} from "@/components/ui/button"
import {display,precision,type Model,type Target,type Run,type Payload} from "./types"

export function Selector({value,models,onChange,label}:{value:Target;models:Model[];onChange:(v:Target)=>void;label:string}){
 const model=models.find(m=>m.id===value.model)
 return <div className="selection">
 <strong>{label}</strong>
 <div className="row wrap">
 <label>Checkpoint<select value={value.model} onChange={e=>onChange({model:e.target.value,precision:models.find(m=>m.id===e.target.value)?.fixed??value.precision,adapter:null})}>
 {models.map(m=><option key={m.id} value={m.id}>{m.name}{m.ready?"":" · unavailable"}</option>)}</select></label>
 <label>Precision<select value={value.precision} disabled={!!model?.fixed} onChange={e=>onChange({...value,precision:e.target.value})}>{["bf16","nf4","int8"].map(k=><option value={k} key={k}>{precision(k)}</option>)}</select></label>
 <label>Adapter<select value={value.adapter??""} onChange={e=>onChange({...value,adapter:e.target.value||null})}><option value="">None</option>{model?.adapters.map(k=><option key={k}>{k}</option>)}</select></label></div>
 <p>{model?.kind} · {model?.repo} · {model?.ready?"Local":"Missing files"}</p></div>
}

export function Models({models,loaded,choose,unload,busy}:{models:Model[];loaded?:Target;choose:(m:Model)=>void;unload:()=>void;busy:boolean}){
 return <div className="page"><h1>Local models</h1><p>Original checkpoints and saved variants from the models folder.</p>
 {loaded&&<div className="row spread activeModel">{display(loaded,models)}<Button disabled={busy} variant="outline" onClick={unload}>Unload</Button></div>}
 {models.map(m=><section key={m.id}><div className="row spread"><h3><Box/>{m.name}</h3><span className="tag">{m.kind}</span></div>
 <p>{m.repo} · {(m.bytes/1e9).toFixed(2)} GB · {m.context?.toLocaleString()} native context · {m.adapters.length} adapters</p>
 <code>{m.revision}</code><div className="row spread wrap"><span className="row"><Database/>{m.ready?"Available locally":"Missing files"}</span>
 {m.ready?<Button variant="secondary" disabled={busy} onClick={()=>choose(m)}>Select model <ArrowRight/></Button>:<code>./start.sh download {m.id}</code>}</div></section>)}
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
