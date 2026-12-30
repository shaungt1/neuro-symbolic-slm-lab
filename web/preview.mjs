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
  page.setDefaultTimeout(5000)
  let where = "start"
  page.on("pageerror", e => problems.push(`${width} ${where}: ${e.message}`))
  page.on("console", m => m.type() === "error" && problems.push(`${width} ${where}: ${m.text()}`))
  const shot = async name => {
    where = name
    await page.waitForTimeout(350)
    await page.screenshot({ path: join(out, `${width}-${name}.png`) })
    const wide = await page.evaluate(() => [...document.querySelectorAll(".scroll,.profileBody,main,header,[role=dialog]")].filter(e => e.scrollWidth > e.clientWidth + 1).map(e => e.className || e.tagName))
    if (wide.length) problems.push(`${width} ${name}: wider than the screen: ${wide}`)
  }
  const closeDialog = async () => { await page.keyboard.press("Escape"); await page.waitForTimeout(350) }
  const nav = name => page.locator("header nav").getByRole("button", { name, exact: true }).click()
  const step = async (name, work) => { where = name; try { await work(); await shot(name) } catch (e) { problems.push(`${width} ${name}: ${e.message.split("\n")[0]}`); await page.keyboard.press("Escape") } }
  await page.goto(url)
  await page.getByText("API connected").first().waitFor({ state: "attached" })
  page.on("dialog", d => d.accept())
  const home = () => page.getByRole("button", { name: "Start screen" }).click()
  await step("01-start", () => page.locator(".tool").nth(3).waitFor())
  await step("02-choose-chat", () => page.locator(".tool").nth(1).click())
  await step("03-chat", async () => { await page.locator(".choiceList button:enabled").first().click(); await page.locator(".suggestions button").first().waitFor() })
  await step("04-model-menu", () => page.getByRole("button", { name: "Choose a model" }).click())
  await step("05-models-dialog", () => page.getByRole("button", { name: /Precision, adapter/ }).click())
  await closeDialog()
  await step("06-parameters", async () => { await page.getByRole("button", { name: "Parameters" }).click(); await page.getByRole("tab", { name: "Advanced" }).click() })
  await closeDialog()
  await step("07-model-details", async () => { await page.getByTitle("Everything about this model").click(); await page.locator(".sideSheet .optChip").first().waitFor() })
  await closeDialog()
  await step("08-question-list", () => page.getByRole("button", { name: "Question list" }).click())
  await step("09-visualizer", async () => { await page.getByTitle("Look inside this model").click(); await page.locator(".layerBox").first().waitFor() })
  if (width > 930) await step("10-select-layers", async () => { await page.locator(".layerBox").nth(2).click(); await page.locator(".layerBox").nth(3).click({ modifiers: ["Shift"] }) })
  await step("11-wizard", async () => { await home(); await page.locator(".tool").nth(0).click(); await page.getByLabel("Experiment name").fill("Preview only") })
  for (const n of [1, 2, 3, 4, 5, 6]) await step(`11-wizard-${n}`, () => page.getByRole("button", { name: "Next" }).click())
  await closeDialog()
  await step("12-experiment", async () => { await page.locator(".exp", { hasText: "EXP-001" }).click(); await page.locator(".steps-list").waitFor() })
  for (const [i, tab] of ["Models", "Data", "Documents", "Capabilities", "Tests", "Chats", "Notes"].entries()) await step(`13-${i}-${tab}`, () => page.locator(".scroll").getByRole("tab", { name: tab }).click())
  await step("14-graph", () => nav("Knowledge graph"))
  await step("15-pipelines", () => nav("Pipelines"))
  await step("16-distill", () => page.locator(".pipeline nav").getByRole("button", { name: /Distil/i }).first().click())
  await step("17-json", () => page.getByRole("tab", { name: "JSON" }).click())
  await step("18-tests", () => nav("Benchmarks"))
  await step("19-library", () => nav("Library"))
  await step("20-models", async () => { await nav("Models"); await page.getByRole("tab", { name: "Originals on this computer" }).click() })
  await step("21-model", () => page.getByRole("button", { name: "Open", exact: true }).first().click())
  for (const [i, tab] of ["Graph viewer", "Optimizations", "Documents", "Place and protection", "Notes"].entries()) await step(`22-${i}-${tab.replaceAll(" ", "-")}`, () => page.getByRole("tab", { name: tab }).click())
  await step("23-download", async () => { await page.getByRole("button", { name: "All models" }).click(); await page.getByRole("tab", { name: "Download" }).click() })
  for (const [i, tab] of ["This computer", "Storage", "Assistant", "Session"].entries()) await step(`21-${i}-settings`, async () => { if (!i) await page.getByTitle("Lab settings").click(); await page.getByRole("tab", { name: tab }).click(); if (!i) await page.locator(".machine").waitFor() })
}
try { await Promise.all([[1440, 900], [1100, 760], [390, 844]].map(visit)) } finally { await browser.close() }
console.log(problems.length ? problems.join("\n") : "No problems")
process.exitCode = problems.length ? 1 : 0
