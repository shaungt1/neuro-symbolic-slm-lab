import {ChevronDown,Activity,Gauge,Timer,MemoryStick,Zap,AudioLines,Workflow,Check,Dot,CircleDashed} from "lucide-react"
import type {Graph,Run} from "./types"
import {GraphView} from "./Graph"
import {Collapsible,CollapsibleContent,CollapsibleTrigger} from "@/components/ui/collapsible"

export function Inspector({graph,run,expand,online}:{graph?:Graph;run?:Run;expand:()=>void;online:boolean}){
 const metrics=run?.metrics
 const rows=run?.trace??(online?[{label:"API connected",detail:"Local FastAPI",ms:null},...(graph?[{label:"Graph available",detail:graph.nodes.length+" entities · "+graph.edges.length+" relationships",ms:null}]:[])]:[])
 return <aside>
 <GraphView graph={graph} expand={expand}/>
 <section className="trace">
 <div className="row spread"><h3><Workflow/>Execution trace</h3><span className={"state "+(run?.status??"")}><i/>{run?.status??"Idle"}</span></div>
 <div className="steps">{rows.map((r,i)=><Collapsible key={i} className="event">
 <CollapsibleTrigger disabled={!r.detail} className="row"><span className="check">{r.label==="Error"?<Dot/>:<Check/>}</span>{r.label}{r.detail&&<ChevronDown/>}<small>{r.ms!==null?r.ms+" ms":""}</small></CollapsibleTrigger>
 <CollapsibleContent><pre>{r.detail}</pre></CollapsibleContent>
 </Collapsible>)}
 {(!run||run.status==="running")&&<div className="row pending"><CircleDashed/>{run?"Processing…":online?"Awaiting prompt":"Waiting for API"}</div>}</div>
 </section>
 <section className="metrics">
 <h3><Activity/>Run metrics</h3>
 {([[Timer,"Latency","latency_ms","ms"],[Zap,"Throughput","tokens_s","tok/s"],[AudioLines,"Output tokens","output_tokens",""],[MemoryStick,"GPU peak","peak_gpu_mb","MiB"],[Gauge,"Process memory","rss_mb","MiB"]] as const).map(([Icon,label,key,unit])=><div className="row" key={label}><Icon/>{label}<code>{metrics?.[key]??"—"} <span>{unit}</span></code></div>)}
 </section></aside>
}
