// @vitest-environment jsdom
import {expect,it} from "vitest"
import {render,screen} from "@testing-library/react"
import {GraphView} from "./Graph"
const graph=(y:string)=>({nodes:[{id:"a",label:"A",kind:"Member",description:"A",x:"165",y}],edges:[],digest:""})
it("keeps the demo frame for text coordinates and grows for larger graphs",()=>{
 const {rerender}=render(<GraphView graph={graph("100")}/>)
 const frame=()=>screen.getByLabelText("Association graph").getAttribute("viewBox")
 expect(frame()).toBe("0 0 490 215")
 rerender(<GraphView graph={graph("400")}/>)
 expect(frame()).toBe("0 0 490 430")
})
