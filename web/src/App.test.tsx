// @vitest-environment jsdom
import {expect,it,vi} from "vitest"
import {act,render,fireEvent,screen,cleanup} from "@testing-library/react"
import App from "./App"
it("builds a graph-backed comparison and sends cancellation over the same socket",async()=>{
 const send=vi.fn()
 let ws:Socket
 class Socket{
  readyState=1;send=send;onopen?:()=>void;onmessage?:(e:{data:string})=>void
  constructor(){ws=this}
 }
 vi.stubGlobal("WebSocket",Socket)
 vi.stubGlobal("ResizeObserver",class{observe(){}unobserve(){}disconnect(){}})
 vi.stubGlobal("fetch",async(url:string)=>({ok:true,json:async()=>url.includes("models")?{models:[{id:"e4b",name:"Gemma 4 E4B",ready:true,adapters:[]},{id:"12b",name:"Gemma 4 12B",ready:true,adapters:[]}]}:{nodes:[],edges:[]}}))
 vi.spyOn(HTMLCanvasElement.prototype,"getContext").mockReturnValue({scale(){},beginPath(){},arc(){},fill(){}} as unknown as CanvasRenderingContext2D)
 render(<App/>)
 await screen.findAllByText("API connected")
 fireEvent.click(screen.getByText("Check a fact"))
 fireEvent.click(screen.getByRole("switch",{name:"Compare"}))
 fireEvent.click(screen.getByText("Done"))
 fireEvent.click(screen.getByRole("button",{name:"Send"}))
 ws!.onopen!()
 // Newer browsers return a promise from scrollIntoView. The page must survive a streamed answer.
 Element.prototype.scrollIntoView=(()=>Promise.resolve()) as unknown as typeof Element.prototype.scrollIntoView
 for(const event of [{type:"start",id:"x-0",index:0},{type:"delta",index:0,text:"120 "},{type:"delta",index:0,text:"USD"}])act(()=>ws!.onmessage!({data:JSON.stringify(event)}))
 await screen.findByText("120 USD")
 const req=JSON.parse(send.mock.calls[0][0])
 expect(req.expected).toBe("120 USD")
 expect(req.targets.map((a:{model:string})=>a.model)).toEqual(["e4b","12b"])
 expect(req.graph).toBe(true)
 fireEvent.click(screen.getByRole("button",{name:"Stop"}))
 expect(JSON.parse(send.mock.calls[1][0]).op).toBe("cancel")
 cleanup()
 vi.unstubAllGlobals()
})
