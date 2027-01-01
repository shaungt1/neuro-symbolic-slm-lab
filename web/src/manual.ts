/* The written explanation of the pipelines. The lab keeps it in one place, and this page, the documentation file and the
   dialogs all show the same text. */
import { useEffect, useState } from "react"
import { get, say, type Catalog, type Model, type Pipeline } from "./types"

export type Way = { id: string; name: string; note: string }
export type Task = { id: string; group: string; name: string; picture: string; what: string; ways: Way[] }
export type Manual = { tasks: Task[]; about: Record<string, Record<string, string>>; parts: { id: string; name: string }[]; intro: string; words: { word: string; means: string }[]; chapters: Record<string, string> }
export type Values = Record<string, unknown>

/* Without the explanations the work itself can still be chosen, so a lab that was not restarted yet stays usable. */
const plainly = (catalog?: Catalog): Manual => ({
  tasks: (catalog?.pipelines ?? []).filter(p => !["Measure", "Models"].includes(p.group)).map(p => ({ id: p.id, group: p.group, name: p.name, picture: "", what: p.summary, ways: [{ id: p.id, name: p.name, note: "" }] })),
  about: {}, parts: [], intro: "", words: [], chapters: {},
})
export function useManual(catalog?: Catalog) {
  const [found, setFound] = useState<Manual>(), [problem, setProblem] = useState("")
  useEffect(() => { get<Manual>("pipelines/manual").then(m => { if (m?.tasks) setFound(m); else setProblem("The lab sent no explanations.") }).catch(e => setProblem(say(e))) }, [])
  return { manual: found ?? plainly(catalog), problem, known: !!found, waiting: !found && !problem }
}

export const taskOf = (m: Manual, id?: string) => m.tasks.find(t => t.ways.some(w => w.id === id))
/* Why this work cannot be done now, or nothing when it can: the model does not allow it, or something it needs is not here. */
export function refusal(p: Pipeline | undefined, model?: Model, others: Model[] = [], addOns: string[] = []) {
  if (!p || !model) return ""
  if (p.needs && !model.can.includes(p.needs)) return (model.cannot?.[p.needs] ?? "This model does not support it").replace(/\.?$/, ".")
  if (p.fields.some(f => f.kind === "adapter" && f.required) && !model.adapters.some(a => addOns.includes(a))) return "It has no add-on in this experiment yet. Make one first, under Teach it something."
  if (p.fields.some(f => f.kind === "model" && f.required && f.name !== "model") && !others.some(m => m.id !== model.id && m.ready && (!p.needs || m.can.includes(p.needs)))) return "It needs a second model that can do this, and this experiment has only one."
  return ""
}

const spoken: Record<string, string> = { qlora: "trained", lora: "trained", dora: "trained", full: "trained", dpo: "learned-preferences", "drop-layers": "layers-removed", "trim-experts": "experts-removed", average: "averaged", combine: "combined", arrange: "new-layer-plan", silence: "parts-switched-off", onnx: "graph" }
/* The end of a name that says what was done, in words. */
export function done(id: string, v: Values, bits?: number) {
  const part = Math.round(Number(v.fraction ?? 0) * 1000) / 10
  if (id === "gguf") return "quantized-" + (/(\d+)/.exec(String(v.quant ?? ""))?.[1] ?? "4") + "bit"
  if (id === "quantize") return (v.precision === "int8" ? "quantized-8bit" : "quantized-4bit") + "-pytorch"
  if (id === "format") return ["quantized", v.format, bits && bits + "bit"].filter(Boolean).join("-")
  if (id === "handover") return ["folder", v.format].filter(Boolean).join("-")
  if (id === "prune") return (v.mask ? "pruning-rehearsal-" : "pruned-") + String(part).replace(".", "_") + "percent"
  if (id === "distill") return "learned-from-" + (v.teacher ?? "teacher")
  if (id === "merge") return (v.adapter ?? "add-on") + "-built-in"
  return spoken[id] ?? id
}
export const states: Record<string, string> = { queued: "Waiting", running: "Running", stopping: "Stopping", complete: "Finished", failed: "Failed", stopped: "Stopped", interrupted: "Interrupted", skipped: "Skipped" }
export const span = (s: number) => s < 90 ? Math.round(s) + " seconds" : s < 5400 ? Math.round(s / 60) + " minutes" : (s / 3600).toFixed(1) + " hours"
