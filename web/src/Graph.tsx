import {useEffect,useState} from "react"
import { Maximize2, Network, ArrowRight, ChevronRight } from "lucide-react"
import {Button} from "@/components/ui/button"
import {useLab} from "./session"
import {Problem,Tip} from "./parts"
import {get,say,type Graph} from "./types"

/* Known kinds keep their colour. Any other kind gets the next one from the same palette. */
const palette=["#52e0c4","#829dff","#f6ba76","#ba90ff","#f58fa8","#7cc7f2","#b9d97a","#d9b48f"]
const colors:Record<string,string>={Association:"#52e0c4",Member:"#829dff",Group:"#ba90ff",Policy:"#f6ba76",Event:"#ba90ff",Company:"#52e0c4",Market:"#f6ba76",Industry:"#f58fa8"}
export function GraphView({graph,expand}:{graph?:Graph;expand?:()=>void}){
 const [selected,select]=useState("")
 const [depth,setDepth]=useState(1)
 const nodes=graph?.nodes??[]
const kinds=[...new Set(nodes.map(n=>n.kind))]
 const color=(kind:string)=>colors[kind]??palette[kinds.indexOf(kind)%palette.length]
 const edges=graph?.edges??[]
 const node=(id:string)=>nodes.find(n=>n.id===id)
 const entity=node(selected)
 const neighbors=(ids:Set<string>)=>new Set([...ids,...edges.flatMap(e=>ids.has(e.source)||ids.has(e.target)?[e.source,e.target]:[])])
 let visible=new Set(selected?[selected]:nodes.map(n=>n.id))
 for(let i=0;i<depth;i++)visible=neighbors(visible)
 const compact=!!expand
 /* The small preview shows what surrounds the best connected thing. */
 const links=(id:string)=>edges.filter(e=>e.source===id||e.target===id).length
 const centre=nodes.length>14?nodes.reduce((a,b)=>links(b.id)>links(a.id)?b:a).id:nodes[0]?.id
 const local=nodes.length<=8?new Set(nodes.map(n=>n.id)):neighbors(neighbors(neighbors(new Set([centre]))))
 const shown=nodes.filter(n=>!compact||local.has(n.id))
 /* Coordinates may arrive as text. Small graphs share one frame. Larger ones grow and scroll. */
 const across=shown.map(n=>Number(n.x)),down=shown.map(n=>Number(n.y))
 const width=Math.max(490,...across.map(x=>x+55)),height=Math.max(215,...down.map(y=>y+30))
 const frame=compact?`${Math.min(0,...across.map(x=>x-40))} ${Math.min(0,...down.map(y=>y-24))} ${Math.max(330,...across.map(x=>x+45))} ${Math.max(212,...down.map(y=>y+34))}`:`0 0 ${width} ${height}`
 const lines=edges.filter(e=>!compact||(local.has(e.source)&&local.has(e.target)))
 return <section className={compact?"preview":"viewer"}>
 <div className="row spread"><h3><Network/>{compact?"Knowledge graph":graph?.name??"Knowledge graph"}<Tip title="Where this comes from">{graph?`Drawn from ${graph.name}, a file of the loaded experiment. `:""}Dots are things and lines are links. Click a dot to see what surrounds it. {compact?"This preview shows the part around the best connected thing.":""}</Tip></h3>{compact?<Button variant="ghost" size="icon-sm" title="Explore graph" onClick={expand} aria-label="Explore graph"><Maximize2/></Button>:<span className="muted">{nodes.length} things · {edges.length} links</span>}</div>
 <div data-guide={compact?undefined:"graph.plot"} className={"plot"+(!compact&&height>400?" tall":"")}>
 <svg viewBox={frame} aria-label="Knowledge graph drawing">
 {lines.map(e=><line key={e.source+e.relation+e.target} x1={node(e.source)?.x} y1={node(e.source)?.y} x2={node(e.target)?.x} y2={node(e.target)?.y} stroke={selected&&(selected===e.source||selected===e.target)?"#66dccc":"#445062"} strokeWidth="1.1" opacity={visible.has(e.source)&&visible.has(e.target)?1:.22}><title>{e.relation}</title></line>)}
 {shown.map(n=><g role="button" aria-label={n.label} key={n.id} tabIndex={0} onKeyDown={e=>{if(e.key==="Enter")select(n.id)}} transform={"translate("+n.x+","+n.y+")"} onClick={()=>select(n.id===selected?"":n.id)} style={{color:color(n.kind),opacity:visible.has(n.id)?1:.3}}>
 <title>{n.description}</title>
 <circle r={n.kind==="Association"?18:13} fill="currentColor" opacity=".13"/>
 <circle r={n.kind==="Association"?10:6.5} fill="currentColor" stroke={selected===n.id?"white":"currentColor"} strokeWidth={selected===n.id?2:1}/>
 <text y={n.kind==="Association"?30:24} textAnchor="middle">{n.label}</text></g>)}
 </svg>
 {!graph&&<span className="empty">Graph unavailable</span>}
 </div>
 <div className="legend">{[...new Set(shown.map(n=>n.kind))].slice(0,compact?4:20).map(k=><span key={k}><i style={{background:color(k)}}/>{k}</span>)}</div>
 {compact&&entity&&<button className="hint row" onClick={expand}>{entity.description}<ChevronRight/></button>}
 {!compact&&<><div className="row wrap" data-guide="graph.explore">
 <label>Explore<select value={selected} onChange={e=>select(e.target.value)}><option value="">Everything</option>{nodes.map(n=><option key={n.id} value={n.id}>{n.label}</option>)}</select></label>
 <label>Depth<select value={depth} onChange={e=>setDepth(+e.target.value)}>{[1,2,3].map(d=><option key={d} value={d}>{d} step{d>1?"s":""}</option>)}</select></label>
 {entity?.description}</div>
 {edges.filter(e=>visible.has(e.source)&&visible.has(e.target)).map(e=><button className="relation row" data-guide="graph.links" key={e.source+e.relation+e.target} onClick={()=>select(e.target)}>{node(e.source)?.label}<span>{e.relation}</span><ArrowRight/>{node(e.target)?.description}</button>)}
 <code>File fingerprint (SHA-256) · {graph?.digest}</code></>}
 </section>
}

export function GraphPage(){
 const {view,go}=useLab()
 const sets=view!.graphs,key=view!.experiment.id
 const [chosen,choose]=useState(sets[0]?.id??""),[graph,setGraph]=useState<Graph>(),[error,setError]=useState("")
 useEffect(()=>{setGraph(undefined);setError("");if(chosen)get<Graph>(`experiments/${key}/graphs/${chosen}`).then(setGraph).catch(e=>setError(say(e)))},[chosen,key])
 const set=sets.find(s=>s.id===chosen)
 if(!sets.length)return <div className="page gate"><Network/><h1>No graph in {view!.experiment.name}</h1><p>Add a graph file, or build one from a table of things and a table of links, on the experiment's Data tab.</p><Button onClick={()=>go("Experiment","data")}>Open the experiment</Button></div>
 return <><h1 className="sr-only">Knowledge graph</h1><h2 className="sr-only">The graph and its links</h2><div className="viewer picker-bar" data-guide="graph.choose"><label>Graph of {key}<select value={chosen} onChange={e=>choose(e.target.value)}>{sets.map(s=><option key={s.id} value={s.id}>{s.name}</option>)}</select></label>{set&&<p>Source · <code>{set.source}</code></p>}<Problem text={error}/></div>
 <GraphView key={chosen} graph={graph}/></>
}
