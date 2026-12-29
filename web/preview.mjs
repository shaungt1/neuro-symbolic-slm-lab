// Non-listening layout smoke test. Intercept requests inside a fresh browser.
import {chromium} from "playwright-core"
import {execFileSync} from "node:child_process"

import {tmpdir} from "node:os"
import {join} from "node:path"
import assert from "node:assert/strict"
const python=process.platform==="win32"?"../.venv/Scripts/python.exe":"../.venv/bin/python"
const api=JSON.parse(execFileSync(python,["-c","import sys,json;sys.path.insert(0,'..'); from lab.api import models,graph;print(json.dumps(dict(models=models(),graph=graph(hops=1))))"]))
const browser=await chromium.launch({channel:"chrome",headless:true})
try{
const page=await browser.newPage()
page.on("pageerror",console.error)
await page.route("**/*",async route=>{
 const path=new URL(route.request().url()).pathname
 if(path.startsWith("/api/"))return route.fulfill({json:api[path.slice(5)]??[]})
 await route.fulfill({path:"dist"+(path==="/"?"/index.html":path)})
})
await page.goto("http://127.0.0.1:5173/")
await page.getByText("API connected").first().waitFor()
for(const [width,height] of [[1440,900],[390,844],[1280,720]]){
 await page.setViewportSize({width,height})
 await page.reload()
 await page.getByText("API connected").first().waitFor()
 await page.evaluate(()=>document.fonts.ready)
 await page.screenshot({path:join(tmpdir(),"lab-"+width+".png")})
 assert(await page.evaluate(()=>document.querySelector('main').scrollWidth<=document.querySelector("main").clientWidth))
 await page.getByText("Query graph").click()
 assert((await page.getByRole("textbox").inputValue()).includes("Maya"))
 await page.locator("label.compare button").click()
 await page.getByText("Model B").waitFor()
 await page.getByText("Done").click()
 await page.getByText("Knowledge graph",{exact:true}).first().click()
 await page.getByRole("button",{name:"Maya",exact:true}).click()
 await page.locator(".viewer .row.wrap").filter({hasText:"Maya Chen"}).waitFor()
 console.log("Layout and controls passed",width)
}
}finally{await browser.close()}


