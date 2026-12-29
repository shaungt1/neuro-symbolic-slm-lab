import {useState} from "react"
import { Maximize2, Network, ArrowRight, ChevronRight } from "lucide-react"
import type {Graph} from "./types"
import {Button} from "@/components/ui/button"

const colors:Record<string,string>={Association:"#52e0c4",Member:"#829dff",Group:"#ba90ff",Policy:"#f6ba76",Event:"#ba90ff",Company:"#52e0c4",Market:"#f6ba76",Industry:"#f58fa8"}
export function GraphView({graph,expand}:{graph?:Graph;expand?:()=>void}){
 const [selected,select]=useState("")
 const [depth,setDepth]=useState(1)
 const nodes=graph?.nodes??[]

 const scope="atlas"
 const edges=graph?.edges??[]
 const node=(id:string)=>nodes.find(n=>n.id===id)
 const entity=node(selected)
 const neighbors=(ids:Set<string>)=>new Set([...ids,...edges.flatMap(e=>ids.has(e.source)||ids.has(e.target)?[e.source,e.target]:[])])
 let visible=new Set(selected?[selected]:nodes.map(n=>n.id))
 for(let i=0;i<depth;i++)visible=neighbors(visible)
 const local=neighbors(neighbors(neighbors(new Set([scope]))))
 const compact=!!expand
 const shown=nodes.filter(n=>!compact||local.has(n.id))
 /* CSV coordinates arrive as text. The built-in demo graph keeps its fixed frame. Larger graphs grow and scroll. */
 const width=Math.max(490,...nodes.map(n=>Number(n.x)+55)),height=Math.max(215,...nodes.map(n=>Number(n.y)+30))
 const lines=edges.filter(e=>!compact||local.has(e.source))
 return <section className={compact?"preview":"viewer"}>
 <div className="row spread"><h3><Network/>Knowledge graph</h3>{compact?<Button variant="ghost" size="icon-sm" title="Explore graph" onClick={expand}><Maximize2/></Button>:<span className="muted">{nodes.length} nodes · {edges.length} edges</span>}</div>
 <div className={"plot"+(!compact&&height>400?" tall":"")}>
 <svg viewBox={compact?"0 0 330 212":`0 0 ${width} ${height}`} aria-label="Association graph">
 {lines.map(e=><line key={e.source+e.target} x1={node(e.source)?.x} y1={node(e.source)?.y} x2={node(e.target)?.x} y2={node(e.target)?.y} stroke={selected&&(selected===e.source||selected===e.target)?"#66dccc":"#445062"} strokeWidth="1.1" opacity={visible.has(e.source)&&visible.has(e.target)?1:.22}><title>{e.relation}</title></line>)}
 {shown.map(n=><g role="button" aria-label={n.label} key={n.id} tabIndex={0} onKeyDown={e=>{if(e.key==="Enter")select(n.id)}} transform={"translate("+n.x+","+n.y+")"} onClick={()=>select(n.id===selected?"":n.id)} style={{color:colors[n.kind],opacity:visible.has(n.id)?1:.3}}>
 <title>{n.description}</title>
 <circle r={n.kind==="Association"?18:13} fill="currentColor" opacity=".13"/>
 <circle r={n.kind==="Association"?10:6.5} fill="currentColor" stroke={selected===n.id?"white":"currentColor"} strokeWidth={selected===n.id?2:1}/>
 <text y={n.kind==="Association"?30:24} textAnchor="middle">{n.label}</text></g>)}
 </svg>
 {!graph&&<span className="empty">Graph unavailable</span>}
 </div>
 <div className="legend">{Object.entries(colors).filter(([k])=>shown.some(n=>n.kind===k)).map(([k,v])=><span key={k}><i style={{background:v}}/>{k}</span>)}</div>
 {compact&&entity&&<button className="hint row" onClick={expand}>{entity.description}<ChevronRight/></button>}
 {!compact&&<><div className="row wrap">
 <label>Explore<select value={selected} onChange={e=>select(e.target.value)}><option value="">All entities</option>{nodes.map(n=><option key={n.id} value={n.id}>{n.label}</option>)}</select></label>
 <label>Depth<select value={depth} onChange={e=>setDepth(+e.target.value)}>{[1,2,3].map(d=><option key={d} value={d}>{d} hop{d>1?"s":""}</option>)}</select></label>
 {entity?.description}</div>
 {edges.filter(e=>visible.has(e.source)&&visible.has(e.target)).map(e=><button className="relation row" key={e.source+e.target} onClick={()=>select(e.target)}>{node(e.source)?.label}<span>{e.relation}</span><ArrowRight/>{node(e.target)?.description}</button>)}
 <code>Graph SHA-256 · {graph?.digest}</code></>}
 </section>
}
