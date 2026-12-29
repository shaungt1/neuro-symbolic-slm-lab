// @vitest-environment jsdom
import {expect,it,vi} from "vitest"
import {render,fireEvent,screen,cleanup} from "@testing-library/react"
import App from "./App"
it("builds a graph-backed comparison and sends cancellation over the same socket",async()=>{
 const send=vi.fn()
 let ws:Socket
 class Socket{
  readyState=1;send=send;onopen?:()=>void
  constructor(){ws=this}
 }
 vi.stubGlobal("WebSocket",Socket)
 vi.stubGlobal("fetch",async(url:string)=>({ok:true,json:async()=>url.includes("models")?{models:[{id:"e4b",name:"Gemma 4 E4B",ready:true,adapters:[]},{id:"12b",name:"Gemma 4 12B",ready:true,adapters:[]}]}:{nodes:[],edges:[]}}))
 vi.spyOn(HTMLCanvasElement.prototype,"getContext").mockReturnValue({scale(){},beginPath(){},arc(){},fill(){}} as unknown as CanvasRenderingContext2D)
 render(<App/>)
 await screen.findAllByText("API connected")
 fireEvent.click(screen.getByText("Check a fact"))
 fireEvent.click(screen.getByRole("switch",{name:"Compare"}))
 fireEvent.click(screen.getByText("Done"))
 fireEvent.click(screen.getByRole("button",{name:"Send"}))
 ws!.onopen!()
 const req=JSON.parse(send.mock.calls[0][0])
 expect(req.expected).toBe("120 USD")
 expect(req.targets.map((a:{model:string})=>a.model)).toEqual(["e4b","12b"])
 expect(req.graph).toBe(true)
 fireEvent.click(screen.getByRole("button",{name:"Stop"}))
 expect(JSON.parse(send.mock.calls[1][0]).op).toBe("cancel")
 cleanup()
 vi.unstubAllGlobals()
})
