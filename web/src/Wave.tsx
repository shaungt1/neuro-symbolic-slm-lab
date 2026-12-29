import {memo,useEffect,useRef} from "react"

// A deterministic point field sampled across two intersecting wave surfaces.
export const Wave=memo(function Wave(){
 const canvas=useRef<HTMLCanvasElement>(null)
 useEffect(()=>{
 const ctx=canvas.current!.getContext("2d")!
 ctx.scale(2,2)
 let seed=73
 const rand=()=> (seed=seed*16807%2147483647)/2147483647
 ctx.globalCompositeOperation="lighter"
 const {exp,sin,cos,PI}=Math
 for(let layer=0;layer<2;layer++){
 for(let row=0;row<43;row++){
 const v=row/42
 for(let col=0;col<=228;col++){
 const u=col/228,x=u*760
 const envelope=sin(u*PI)**2
 const phase=u*PI*3.75+v*2.3+layer*2.8
 const y=101+envelope*(sin(phase)*51+cos(phase*1.35+v*2)*16+(v-.5)*47)+sin(phase*2)*7
 const c=1/(1+exp(-(u-.55)*10))
 const alpha=(.15+.54*(1-v)**2+.18*sin(phase)**6)*envelope
 ctx.fillStyle="rgba("+Math.round(19+108*c)+","+Math.round(224-112*c)+","+Math.round(195+60*c)+","+alpha+")"
 ctx.beginPath();ctx.arc(x,y,.55+rand()*.62,0,2*PI);ctx.fill()
 if(rand()<.038){
 ctx.beginPath();ctx.arc(x,y+(rand()-.5)*119,.4+rand()*.95,0,PI*2);ctx.fill()
 }
 }
 }
 }
 },[])
 return <canvas className="wave" ref={canvas} aria-hidden width="1520" height="408"/>
})
