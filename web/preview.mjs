// Opens every page of a running lab in a fresh browser, at three screen sizes, and saves pictures.
// Start a lab first, for example with LAB_UI_PORT=5273, then: node preview.mjs http://127.0.0.1:5273 [folder]
import { chromium } from "playwright-core"
import { mkdirSync } from "node:fs"
import { tmpdir } from "node:os"
import { join } from "node:path"

const url = process.argv[2] ?? "http://127.0.0.1:5173", out = process.argv[3] ?? join(tmpdir(), "lab-preview")
mkdirSync(out, { recursive: true })
const browser = await chromium.launch({ channel: "chrome", headless: true })
const problems = []
async function visit([width, height]) {
  const page = await (await browser.newContext({ viewport: { width, height } })).newPage()
  page.setDefaultTimeout(8000)
  let where = "start"
  page.on("pageerror", e => problems.push(`${width} ${where}: ${e.message}`))
  page.on("console", m => m.type() === "error" && problems.push(`${width} ${where}: ${m.text()}`))
  const shot = async name => {
    where = name
    await page.waitForTimeout(500)
    await page.screenshot({ path: join(out, `${width}-${name}.png`) })
    const wide = await page.evaluate(() => [...document.querySelectorAll(".scroll,.profileBody,main,header,[role=dialog]")].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.className || e.tagName))
    if (wide.length) problems.push(`${width} ${name}: wider than the screen: ${wide}`)
  }
  const closeDialog = async () => { await page.keyboard.press("Escape"); await page.waitForTimeout(350) }
  const nav = name => page.locator("header nav").getByRole("button", { name, exact: true }).click()
  const step = async (name, work) => { where = name; try { await work(); await shot(name) } catch (e) { problems.push(`${width} ${name}: ${e.message.split("\n")[0]}`); await page.keyboard.press("Escape") } }
  await page.goto(url)
  await page.getByText("API connected").first().waitFor({ state: "attached" })
  await step("01-home", async () => { })
  await step("02-gate", () => nav("Pipelines"))
  await step("03-loaded", async () => { await page.locator(".card", { hasText: "EXP-001" }).click(); await nav("Chat"); await page.locator(".suggestions button").first().waitFor() })
  await step("04-models-dialog", () => page.locator(".picker").click())
  await closeDialog()
  await step("05-parameters", async () => { await page.getByRole("button", { name: "Parameters" }).click(); await page.getByRole("tab", { name: "Advanced" }).click() })
  await closeDialog()
  await step("06-capabilities", () => page.locator(".params", { hasText: "Capabilities" }).click())
  await closeDialog()
  await step("07-graph", () => nav("Knowledge graph"))
  await step("08-pipelines", () => nav("Pipelines"))
  await step("09-distill", () => page.locator(".pipeline nav").getByRole("button", { name: /Distil/i }).first().click())
  await step("10-json", () => page.getByRole("tab", { name: "JSON" }).click())
  await step("11-tests", () => nav("Benchmarks"))
  await step("12-models", async () => { await nav("Models"); await page.getByRole("tab", { name: "Originals on this computer" }).click() })
  await step("13-surgery", async () => { await page.locator("section", { hasText: "Gemma 4 E2B" }).getByRole("button", { name: "Open" }).first().click(); await page.locator(".tiles button").first().waitFor(); await page.locator(".tiles button").nth(4).click() })
  for (const [i, tab] of ["Layers and sizes", "Graph viewer", "Optimizations", "Documents", "Notes"].entries()) await step(`14-${i}-${tab.replaceAll(" ", "-")}`, () => page.getByRole("tab", { name: tab }).click())
  await step("15-download", async () => { await page.getByRole("button", { name: "All models" }).click(); await page.getByRole("tab", { name: "Download" }).click() })
  await step("16-experiment", async () => { await nav("Experiments"); await page.locator(".steps-list").waitFor() })
  for (const [i, tab] of ["Models", "Data", "Documents", "Capabilities", "Tests", "Chats", "Notes"].entries()) await step(`17-${i}-${tab}`, () => page.locator(".profileBody").getByRole("tab", { name: tab }).click())
  await step("18-other-documents", async () => { await page.locator(".shelf nav button", { hasText: "EXP-000" }).click(); await page.locator(".profileBody").getByRole("tab", { name: "Documents" }).click(); await page.locator(".tile").first().waitFor(); await page.waitForTimeout(1200) })
  await step("19-reader", () => page.locator(".sheet", { hasText: "Markdown" }).or(page.getByRole("button", { name: /^Read .*(approaches|PRUNING|Pruning)/i })).first().click())
  await closeDialog()
  await step("20-wizard", async () => { await page.getByRole("button", { name: "New experiment" }).click(); await page.getByLabel("Experiment name").fill("Preview only") })
  for (const n of [1, 2, 3, 4]) await step(`20-wizard-${n}`, () => page.getByRole("button", { name: "Next" }).click())
  page.on("dialog", d => d.accept())
  await page.keyboard.press("Escape")
  for (const [i, tab] of ["This computer", "Storage", "Assistant", "Session"].entries()) await step(`21-${i}-settings`, async () => { if (!i) await page.getByTitle("Lab settings").click(); await page.getByRole("tab", { name: tab }).click(); if (!i) await page.locator(".machine").waitFor() })
}
try { await Promise.all([[1440, 900], [1100, 760], [390, 844]].map(visit)) } finally { await browser.close() }
console.log(problems.length ? problems.join("\n") : "No problems")
process.exitCode = problems.length ? 1 : 0
