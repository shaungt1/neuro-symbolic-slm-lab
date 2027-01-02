// @vitest-environment jsdom
import { cleanup, fireEvent, render, screen, waitFor, within } from "@testing-library/react"
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { CapabilitiesTab } from "./Capabilities"
import { StageCapabilities } from "./StageCapabilities"
import { Context, type Lab } from "./session"
import type { Framework, KindCard, View } from "./types"

const words = (id: string, name: string) => ({ id, name, text: `About ${name}` })
const kind = (id: string, name: string, more: Partial<KindCard> = {}): KindCard => ({
  kind: id, name, summary: `${name} in short`, how: "", proof: "Test it with and without", status: "ready", runtime: null, pipelines: [], owner: null, families: ["exact"], approach: "symbolic", template: "check", method: "rules", place: "after", effect: "The model stays the same.",
  trainable: true, metrics: [], known: true, limits: [], needs: [{ role: "rules", kind: "rules", why: "The rules it applies", required: true, name: "Rules" }], settings: [{ name: "strict", label: "Be strict", kind: "flag", default: false }],
  provider: { type: "class", name: "RuleRunner", file: "lab/capabilities.py", scope: "shared", runs: true, text: "Part of the lab." }, explain: { idea: "Code decides by your rules.", picture: [{ role: "input", title: "The facts", text: "Two" }, { role: "code", title: "The rules", text: "In order" }], good: "Right", bad: "Wrong", fails: "Missing rules", cost: "Nothing" }, ...more,
})
const frame: Framework = {
  families: [{ ...words("exact", "Exact help"), described: {} }, { ...words("learn", "Training the model"), described: {} }], approaches: [words("symbolic", "Exact")], places: [words("after", "After the answer"), words("inside", "Into the model itself")],
  templates: [{ ...words("check", "Check the answer"), asks: [] }], methods: [{ id: "rules", name: "Rules run by code", where: "after", template: "check", effect: "" }, { id: "training", name: "Trained into the model", where: "inside", template: "check", effect: "" }],
  kinds: [kind("rule_kind", "Decision rules"), kind("skill", "A learned skill", { families: ["learn"], place: "inside", method: "training", needs: [] }), kind("made_here", "Made here", { owner: "EXP-009", needs: [], provider: { type: "form", name: "Runs from its own form", file: "", scope: "own", runs: true, text: "Only here." } })],
  trains: [{ id: "lora", name: "LoRA", summary: "A small add-on", fields: [] }],
}
const cap = (id: string, name: string, of = "rule_kind") => ({ id, kind: of, name, description: "", expected: "", settings: {}, uses: of === "rule_kind" ? { rules: "r" } : {}, families: [], extras: [], limits: [], training: null })
const card = (id: string, of: number, more = {}) => ({ id, state: "ready", state_name: "Ready", state_text: "It can be used", why: [], stages: [], models: [], shared: false, about: frame.kinds[of], files: of === 0 ? [{ role: "rules", id: "r", name: "Our rules", kind: "rules", count: 4 }] : [], ...more })
let view: View, asked: { method: string; path: string; body: Record<string, unknown> }[]
const lab = { models: [], experiments: [], kinds: { splits: {}, resources: [], places: [] }, catalog: { pipelines: [], optimizations: [] }, go: () => undefined } as unknown as Lab

beforeEach(() => {
  sessionStorage.clear(); asked = []
  vi.stubGlobal("ResizeObserver", class { observe() { } unobserve() { } disconnect() { } })
  view = { experiment: { id: "EXP-009", name: "Nine", updated: "1", models: [], capabilities: [cap("one", "House rules"), cap("two", "My own", "made_here")], designs: [], plugin: null, resources: [{ id: "r", kind: "rules", name: "Our rules", path: "data/r.json", count: 4, split: null }] }, offers: [], own: [], plugins: { own: ["my_task"], shared: [] }, techniques: [], folder: "x", problems: {} } as unknown as View
  vi.stubGlobal("fetch", async (url: string, init?: RequestInit) => {
    const path = url.replace("/api/", ""), method = init?.method ?? "GET"
    asked.push({ method, path, body: init?.body ? JSON.parse(String(init.body)) : {} })
    const cards = { cards: { one: card("one", 0), two: card("two", 2) }, pool: [{ id: "p1", name: "Shared one", kind: "rule_kind", description: "", experiment: "EXP-001", capability: "x", at: "", local: false, families: [], training: null }] }
    const body = path.startsWith("framework/recommend") ? [{ kind: "rule_kind", name: "Decision rules", why: "It does the same kind of work.", summary: "", provider: frame.kinds[0].provider, families: [], method: "rules", template: "check" }] : path.startsWith("framework") ? frame : path.endsWith("/cards") || path.endsWith("/shared") ? cards : path === "pool/p1" ? [] : { ...view, added: "one" }
    return { ok: true, json: async () => body }
  })
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const show = (page = <CapabilitiesTab view={view} done={() => undefined} open={() => undefined} />) => render(<Context.Provider value={lab}>{page}</Context.Provider>)
const chosen = async (name: RegExp) => { fireEvent.click(await screen.findByRole("button", { name })); return screen.findByRole("dialog") }
/* Radix tabs listen for the press, not for the click. */
const tab = (at: HTMLElement, name: RegExp) => fireEvent.mouseDown(within(at).getByRole("tab", { name }), { button: 0 })

it("says on the card what runs it, how it is applied, which data it reads and whose program it is", async () => {
  show()
  const one = (await screen.findByText("RuleRunner")).closest("article")!
  for (const text of ["Rules run by code", "After the answer", "Program shared by every experiment", "Our rules (4)", "In no stage yet"]) expect(within(one).getByText(text)).toBeTruthy()
  const own = screen.getByText("Program of this experiment only").closest("article")!
  expect(own.className).toContain("own"); expect(one.className).not.toContain("own")
})

it("opens the whole card, and asks before every experiment may use it", async () => {
  show(); await screen.findByText("RuleRunner")
  const dialog = await chosen(/^House rules/)
  expect(within(dialog).getByRole("list", { name: "What House rules does here" })).toBeTruthy()
  tab(dialog, /How it works/); expect(await within(dialog).findByText("Code decides by your rules.")).toBeTruthy()
  tab(dialog, /At a glance/); fireEvent.click(await within(dialog).findByRole("switch", { name: "Every experiment may use it" }))
  expect(asked.some(a => a.method === "PUT")).toBe(false)
  fireEvent.click(await screen.findByRole("button", { name: "Let every experiment use it" }))
  await waitFor(() => expect(asked.find(a => a.method === "PUT")).toMatchObject({ path: "experiments/EXP-009/capabilities/one/shared", body: { on: true } }))
})

it("adds by family first, keeps around and inside the model apart, and fills in the one file that fits", async () => {
  show(); await screen.findByText("RuleRunner")
  const dialog = await chosen(/Add a capability/)
  expect(within(dialog).getByText("Works around the model")).toBeTruthy()
  expect(within(dialog).queryByText("A learned skill")).toBeNull()
  tab(dialog, /Training the model/)
  expect(await within(dialog).findByText("Goes into the model")).toBeTruthy()
  tab(dialog, /Exact help/); fireEvent.click(await within(dialog).findByRole("button", { name: "Decision rules" }))
  const form = await screen.findByRole("dialog", { name: "Add: Decision rules" }), parts = within(form).getByRole("navigation", { name: "Parts of this form" })
  fireEvent.click(within(parts).getByRole("button", { name: /Your own additions/ }))
  fireEvent.click(within(form).getByRole("button", { name: "A rule" }))
  fireEvent.change(within(form).getByLabelText("Name of addition 1"), { target: { value: "No guessing" } })
  fireEvent.click(within(form).getByRole("switch", { name: "The model reads No guessing" }))
  fireEvent.click(within(parts).getByRole("button", { name: /What to keep apart/ }))
  fireEvent.click(within(form).getByRole("button", { name: "Add a limit" })); fireEvent.click(within(form).getByRole("button", { name: "LoRA" }))
  fireEvent.click(within(parts).getByRole("button", { name: /Check and save/ }))
  fireEvent.click(within(form).getByRole("button", { name: "Add it to this experiment" }))
  await waitFor(() => expect(asked.find(a => a.path.endsWith("/capabilities/new"))?.body).toMatchObject({ kind: "rule_kind", uses: { rules: "r" }, extras: [{ type: "rule", name: "No guessing", to: "model" }], limits: [{ about: "training", says: "never", values: ["lora"] }] }))
})

it("finds what could run an idea, and makes a new method when nothing fits", async () => {
  show(); await screen.findByText("RuleRunner"); await chosen(/Add a capability/)
  fireEvent.click(screen.getByRole("button", { name: /Create your own/ }))
  const make = await screen.findByRole("dialog", { name: /Create your own capability/ })
  expect((within(make).getByRole("button", { name: "Make a new method" }) as HTMLButtonElement).disabled).toBe(true)
  fireEvent.change(within(make).getByLabelText("Name"), { target: { value: "Plan a route" } })
  fireEvent.click(within(make).getByRole("button", { name: /Check the answer/ }))
  expect(await within(make).findByRole("button", { name: "Use this method" })).toBeTruthy()
  fireEvent.click(within(make).getByRole("button", { name: "Make a new method" }))
  const form = await screen.findByRole("dialog", { name: "A capability of your own" })
  fireEvent.click(within(form).getByRole("button", { name: /Check and save/ })); fireEvent.click(within(form).getByRole("button", { name: "Add it to this experiment" }))
  await waitFor(() => expect(asked.find(a => a.path.endsWith("/capabilities/new"))?.body).toMatchObject({ kind: "", template: "check", name: "Plan a route" }))
})

it("shows what was offered to every experiment, and takes it back", async () => {
  show(); await screen.findByText("RuleRunner")
  const dialog = await chosen(/Add a capability/)
  tab(dialog, /From your experiments/); fireEvent.click(await within(dialog).findByRole("button", { name: "Stop offering Shared one" }))
  await waitFor(() => expect(asked.some(a => a.method === "DELETE" && a.path === "pool/p1")).toBe(true))
  await waitFor(() => expect(within(dialog).queryByText("Shared one")).toBeNull())
})

it("lets a stage take a capability in and out, by button or by dropping it, and says what clashes", async () => {
  const put = vi.fn(), train = vi.fn(), change = { pipeline: "lora", values: {}, why: "" }
  view.experiment.capabilities[1].training = change  // Only this one is also taught.
  show(<StageCapabilities view={view} value={["two"]} onChange={put} useTraining={train} done={() => undefined} stage={{ conflicts: ["House rules cannot be used with LoRA."], training: { names: ["My own"], ids: ["two"], change, pipeline: "LoRA", disagree: [] } }} />)
  const used = await screen.findByRole("group", { name: "Used in this stage" }); expect(await within(used).findByText("After the answer")).toBeTruthy()
  fireEvent.click(screen.getByRole("button", { name: "Put House rules into this stage" })); expect(put).toHaveBeenLastCalledWith(["two", "one"])
  fireEvent.drop(used, { dataTransfer: { getData: () => "one" } }); expect(put).toHaveBeenLastCalledWith(["two", "one"])
  put.mockClear(); fireEvent.drop(used, { dataTransfer: { getData: () => "nothing of ours" } }); expect(put).not.toHaveBeenCalled()
  fireEvent.click(screen.getByRole("button", { name: "Remove My own from this stage" })); expect(put).toHaveBeenLastCalledWith([])
  expect(screen.getByRole("alert").textContent).toContain("cannot be used with LoRA")
  fireEvent.click(screen.getByRole("button", { name: "Use this training" })); expect(train).toHaveBeenCalledWith(change)
})
it("offers the shared training once, and only while it fits what is in the stage", async () => {
  const change = { pipeline: "lora", values: {}, why: "" }, plan = { names: ["House rules"], ids: ["one"], change, pipeline: "LoRA", disagree: [] }
  view.experiment.capabilities.forEach(c => { c.training = change })
  const page = (value: string[], changes: typeof change[]) => <StageCapabilities view={view} value={value} onChange={() => undefined} changes={changes} useTraining={() => undefined} done={() => undefined} stage={{ training: plan }} />
  const { unmount } = show(page(["one"], [change]))
  expect(await screen.findByText("Already in this stage")).toBeTruthy(); expect(screen.queryByRole("button", { name: "Use this training" })).toBeNull(); unmount()
  show(page(["one", "two"], []))  // The saved stage taught one of them. This draft teaches two.
  expect(await screen.findByText(/Save this stage to see the training/)).toBeTruthy(); expect(screen.queryByRole("button", { name: "Use this training" })).toBeNull()
})
