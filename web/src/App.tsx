import {useEffect,useRef,useState} from "react"
import { MessageSquare,Network,FlaskConical,Boxes,Settings2,ChevronDown,ArrowUp,Square,PanelRight,SquarePen,GitCompareArrows,SlidersHorizontal,BrainCircuit,Lightbulb,CheckCircle2,Box,ArrowUpRight,LoaderCircle,Play, X } from "lucide-react"
import {Button} from "@/components/ui/button"
import {Textarea} from "@/components/ui/textarea"
import {Switch} from "@/components/ui/switch"
import {Badge} from "@/components/ui/badge"
import {Dialog,DialogTitle,DialogContent,DialogDescription} from "@/components/ui/dialog"
import {Message,MessageContent,MessageHeader} from "@/components/ui/message"
import {Bubble,BubbleContent} from "@/components/ui/bubble"
import {get,title,precision,display,type Payload,type Target,type Settings,type Graph,type Model,type Run} from "./types"
import {GraphView} from "./Graph"
import {Inspector} from "./Inspector"
import {Selector,Models,Experiments} from "./Panels"
import {Wave} from "./Wave"

const baseline={model:"e4b",precision:"bf16",adapter:null}
const defaults:Settings={targets:[baseline],graph:false,association:"atlas",temperature:0,seed:42,limit:256}
const pages=[["Chat",MessageSquare],["Knowledge graph",Network],["Experiments",FlaskConical],["Models",Boxes]] as const
const suggestions=[
 [BrainCircuit,"Test reasoning","If every editor is a member and Maya is an editor, must Maya be a member? Explain briefly."],
 [Network,"Query graph","Which groups does Maya participate in, and which policies govern them?"],
 [Lightbulb,"Check a fact","What are the annual dues for Atlas? Answer with the amount and currency only."]] as const
type Conversation={prompt:string;results:Run[]}
export default function App(){
 const [page,setPage]=useState("Chat")
 const [dialog,open]=useState("")
 const [panel,setPanel]=useState(()=>window.innerWidth>930)
 const [models,setModels]=useState<Model[]>([])
 const [loaded,setLoaded]=useState<Target>()
 const [online,setOnline]=useState(false)
 const [graph,setGraph]=useState<Graph>()
 const [runs,setRuns]=useState<Run[]>([])
 const [settings,configure]=useState<Settings>(defaults)
 const [prompt,write]=useState("")
 const [expected,expectAnswer]=useState("")
 const [chat,setChat]=useState<Conversation[]>([])
 const [active,inspect]=useState<Run>()
 const [error,warn]=useState("")
 const [busy,setBusy]=useState(false)
 const [stopping,stoppingNow]=useState(false)
 const connection=useRef<WebSocket|null>(null)
 const bottom=useRef<HTMLDivElement>(null)
 const field=useRef<HTMLTextAreaElement>(null)
 const a=settings.targets[0],compare=settings.targets.length===2
 const current=models.find(m=>m.id===a.model)
 const update=(partial:Partial<Settings>)=>configure(old=>({...old,...partial}))
 function refresh(){
 get<{models:Model[],loaded?:Target}>("models").then(r=>{setModels(r.models);setLoaded(r.loaded);setOnline(true)}).catch(()=>setOnline(false))
 get<Graph>("graph").then(setGraph).catch(()=>setGraph(undefined))
 }
 useEffect(()=>{refresh();const timer=setInterval(refresh,15000);return ()=>clearInterval(timer)},[])
 useEffect(()=>{if(page==="Experiments")get<Run[]>("runs").then(setRuns).catch(()=>warn("Could not read local runs"))},[page,busy])
 useEffect(()=>bottom.current?.scrollIntoView({block:"end"}),[chat,page])
 function clear(){setChat([]);inspect(undefined);warn("");write("");expectAnswer("")}
 function send(req:Payload){
 if(connection.current)return
 warn("");open("");setBusy(true);stoppingNow(false)
 if(req.op!=="unload")setPage("Chat")
 const ws=new WebSocket((location.protocol==="https:"?"wss://":"ws://")+location.host+"/api/ws")
 connection.current=ws
 let result:Run,finished=false,added=false
 const publish=()=>{
 const snapshot={...result}
 inspect(snapshot)
 if(req.op!=="chat")return
 const first=!added
 added=true
 setChat(old=>{
 const previous=first?[]:old.at(-1)!.results
 const results=previous.slice()
 results[snapshot.index]=snapshot
 return [...(first?old:old.slice(0,-1)),{prompt:req.prompt,results}]
 })
 }
 ws.onopen=()=>ws.send(JSON.stringify(req))
 ws.onmessage=({data})=>{
 const event=JSON.parse(data)
 switch(event.type){
 case "start":
 result={id:event.id,index:event.index,created:new Date().toISOString(),answer:"",status:"running",metrics:{},trace:[],target:req.targets[event.index],request:req}
 if(req.op==="chat"){write("");expectAnswer("")}
 publish();break
 case "delta":result.answer+=event.text;publish();break
 case "trace":result.trace=[...result.trace,event];publish();break
 case "result":result=event.run;publish();break
 case "error":warn(event.message);finished=true;break
 case "done":finished=true;break
 case "unloaded":inspect(undefined);break
 }
 }
 ws.onclose=()=>{
 if(!finished){warn("Connection interrupted. Check the local API.");if(result?.status==="running"){result.status="interrupted";publish()}}
 setBusy(false);connection.current=null;refresh()
 }
 }
 function run(op:Payload["op"]="chat"){
 const history=compare?[]:chat.slice(-10).flatMap(c=>c.results.length===1&&c.results[0].status==="complete"&&JSON.stringify(c.results[0].target)===JSON.stringify(a)&&c.results[0].request.graph===settings.graph&&c.results[0].request.association===settings.association&&c.results[0].answer?[{role:"user",content:c.prompt},{role:"assistant",content:c.results[0].answer}]:[])
 send({...settings,targets:op==="load"?[a]:settings.targets,prompt:op==="chat"?prompt:"",history:op==="chat"?history:[],expected:op==="chat"?expected:undefined,op})
 }
 function toggleCompare(yes:boolean){update({targets:yes?[a,{...baseline,model:a.model==="12b"?"e4b":"12b"}]:[a]});if(yes)open("Models")}
 const disabled=!online||busy
 return <div className="shell">
 <header>
 <div className="brand"><img src="./mark.svg" alt=""/>NeuroSLM <span>LAB</span></div>
 <nav>{pages.map(([name,Icon])=><button key={name} className={page===name?"selected":""} onClick={()=>setPage(name)}><Icon/>{name}</button>)}</nav>
 <div className="tools row"><span className={"connection "+(online?"online":"")}><i/>{online?"API connected":"API offline"}</span>
 <Button variant="ghost" size="icon" onClick={()=>open("Settings")} title="Lab settings"><Settings2/></Button></div>
 </header>
 {error&&<div className="alert row">{error}<button aria-label="Dismiss" onClick={()=>warn("")}><X/></button></div>}
 {page==="Chat"?<div className="workspace">
 <main>
 <div className="toolbar row">
 <button className="picker row" disabled={busy} onClick={()=>open("Models")}>
 <span className="gem"><Box/></span>{title(a,models)}<ChevronDown/></button>
 <Badge variant="outline" className="role">{current?.kind??"Baseline"}</Badge>
 <button disabled={busy} className="bits" onClick={()=>open("Models")}>{precision(a.precision)}{a.adapter&&" + "+a.adapter}</button>
 <div className="row actions">
 <label className="row compare"><GitCompareArrows/>Compare<Switch checked={compare} disabled={busy} onCheckedChange={toggleCompare}/></label>
 <Button variant="ghost" size="icon-sm" title="New chat" disabled={busy} onClick={clear}><SquarePen/></Button>
 <Button variant="ghost" size="icon-sm" title="Toggle inspector" aria-pressed={panel} onClick={()=>setPanel(!panel)}><PanelRight/></Button>
 </div></div>
 {compare&&<button className="comparison" onClick={()=>open("Models")}>{display(a,models)} vs {display(settings.targets[1],models)} · Independent prompts</button>}
 <div className="conversation">
 {chat.length===0?<div className="welcome">
 <Wave/>
 <h1>What should we test?</h1>
 <p>Explore model responses, query the graph, or compare variants.</p>
 <div className="suggestions">{suggestions.map(([Icon,name,text],i)=><button key={name} disabled={busy} onClick={()=>{write(text);update({graph:i>0,association:"atlas"});expectAnswer(i===2?"120 USD":"");field.current?.focus()}}><Icon/>{name}<ArrowUpRight/></button>)}</div></div>:
 <div className="thread">{chat.map(({prompt,results},i)=><div key={i}>
 <Message align="end"><MessageContent><Bubble variant="secondary"><BubbleContent>{prompt}</BubbleContent></Bubble></MessageContent></Message>
 <div className={results.length>1?"pair":""}>{results.map(r=><Message key={r.id}>
 <MessageContent>
 <MessageHeader><button className="row" onClick={()=>{inspect(r);setPanel(true)}}><Box/>{display(r.target,models)} <ArrowUpRight/></button></MessageHeader>
 <Bubble variant="ghost"><BubbleContent>{r.answer||(r.status==="running"?r.trace.at(-1)?.label+"…":r.trace.at(-1)?.detail||r.status)}</BubbleContent></Bubble>
 <div className="row meta">{r.status==="running"?<LoaderCircle className="spin"/>:r.status}{r.metrics.tokens_s!=null&&<span>{r.metrics.tokens_s} tok/s · {r.metrics.latency_ms} ms</span>}{r.metrics.exact!=null&&<strong>{r.metrics.exact?"Match":"Mismatch"}</strong>}</div>
 </MessageContent></Message>)}</div></div>)}<div ref={bottom}/></div>}
 </div>
 <div className="dock">
 {active?.request.op==="load"&&<p className="loadInfo">{active.status==="failed"?active.trace.at(-1)?.detail:active.status==="running"?"Loading checkpoint…":display(active.target,models)+" · "+active.status}</p>}
 {expected&&<button className="row verify" onClick={()=>open("Parameters")}><CheckCircle2/>Expected answer · {expected}</button>}
 <form onSubmit={e=>{e.preventDefault();if(prompt.trim()&&!disabled)run()}}>
 <Textarea ref={field} value={prompt} maxLength={16000} aria-label="Prompt" placeholder={"Message "+title(a,models)+"…"} onChange={e=>write(e.target.value)} onKeyDown={e=>{if(e.key==="Enter"&&!e.shiftKey&&!e.nativeEvent.isComposing){e.preventDefault();e.currentTarget.form?.requestSubmit()}}}/>
 <div className="row">
 <label className={"row graphSwitch "+(settings.graph?"on":"")}><Network/>Graph context<Switch size="sm" disabled={busy} checked={settings.graph} onCheckedChange={graph=>update({graph})}/></label>
 <Button type="button" className="params" variant="ghost" onClick={()=>open("Parameters")}><SlidersHorizontal/>Parameters</Button>
 {busy?<Button type="button" className="submit" disabled={stopping} aria-label="Stop" onClick={()=>{if(connection.current?.readyState===1){connection.current.send('{"op":"cancel"}');stoppingNow(true)}}}><Square fill="currentColor"/></Button>:<Button className="submit" type="submit" disabled={disabled||!prompt.trim()} aria-label="Send"><ArrowUp/></Button>}
 </div>
 </form>
 <div className="foot row spread"><span>{loaded?display(loaded,models)+" loaded":current&&!current.ready?"Checkpoint unavailable":"Loads on first prompt"}</span><span><kbd>Enter</kbd> send <kbd>Shift + Enter</kbd> new line</span></div>
 </div>
 </main>
 {panel&&<><button className="backdrop" aria-label="Close inspector" onClick={()=>setPanel(false)}/><Inspector graph={graph} run={active} online={online} expand={()=>setPage("Knowledge graph")}/></>}
 </div>:<div className="scroll">{page==="Knowledge graph"?<GraphView graph={graph}/>:page==="Models"?<Models models={models} loaded={loaded} busy={busy} choose={m=>{update({targets:[{...baseline,model:m.id,precision:m.fixed??"bf16"}]});setPage("Chat");open("Models")}} unload={()=>run("unload")}/>:<Experiments models={models} runs={runs} busy={busy} replay={req=>{clear();configure({targets:req.targets,association:req.association,temperature:req.temperature,limit:req.limit,seed:req.seed,graph:req.graph});send(req)}}/>}</div>}
 <Dialog open={!!dialog} onOpenChange={v=>!v&&open("")}><DialogContent>
 <DialogTitle>{dialog}</DialogTitle>
 <DialogDescription>{dialog==="Models"?"Choose local checkpoints and adapter variants.":dialog==="Parameters"?"Generation settings for the next prompt.":"Local environment and session controls."}</DialogDescription>
 {dialog==="Models"?<>
 {settings.targets.map((t,i)=><Selector key={i} label={compare?"Model "+"AB"[i]:"Model"} models={models} value={t} onChange={target=>update({targets:settings.targets.map((old,j)=>i===j?target:old)})}/>)}
 <div className="row spread"><Button variant="secondary" disabled={disabled||!current?.ready} onClick={()=>run("load")}><Play/>Load {compare?"A":"model"}</Button><Button onClick={()=>open("")}>Done</Button></div>
 </>:dialog==="Parameters"?<>
 <div className="row wrap">{(["temperature","limit","seed"] as const).map((k,i)=><label key={k}>{["Temperature","Max tokens","Seed"][i]}<input type="number" value={settings[k]} min={i===1?1:0} max={[2,2048,2147483647][i]} step={i?1:.1} onChange={e=>update({[k]:+e.target.value})}/></label>)}</div>
 <label>Graph association<select value={settings.association} onChange={e=>update({association:e.target.value})}>{graph?.nodes.filter(n=>n.kind==="Association").map(n=><option key={n.id} value={n.id}>{n.description}</option>)}</select></label>
 <label>Expected answer (optional)<input placeholder="Case-insensitive exact match" value={expected} onChange={e=>expectAnswer(e.target.value)}/></label>
 <Button onClick={()=>open("")}>Done</Button></>:<>
 <p>API · 127.0.0.1:8000<br/>Storage · runs/ and models/<br/>Context limit · 8,192 tokens</p>
 <p>Prompts, responses and graph facts are stored on this computer. New chat clears the view only.</p>
 <Button variant="secondary" onClick={()=>{refresh();open("")}}>Refresh local files</Button>
 <Button disabled={busy} onClick={()=>{configure(defaults);clear();open("")}}>Reset session</Button></>}
 </DialogContent></Dialog>
 </div>
}
