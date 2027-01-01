/* What the pages of Tests share: the written explanation, the plan you are building, and how a test is called in words. */
import { useEffect, useState } from "react"
import { get, modelsOf, precision, say, type Model, type Option, type Target, type Test, type View } from "./types"

export type Goal = { id: string; name: string; picture: string; needs: string; what: string; when: string; runs: string; read: string; limits: string; example: string; chapter: string }
export type Plan = { id: string; name: string; what: string }
export type Mark = { id: string; name: string; by: string; what: string; example: string }
export type Guide = { goals: Goal[]; plans: Plan[]; marks: Mark[]; steps: string[]; words: { word: string; means: string }[]; chapters: { id: string; name: string; text: string }[] }
export type Pick = { model: string; precision: string; adapter: string | null }
export type Draft = { goal?: string; step: number; models: Pick[]; sets: string[]; plans: string[]; caps?: string[]; controls: string[]; limit: number; temperature: number; seed: number; label: string; allow: boolean }
export type Questions = { id: string; split: string; count: number; draft: boolean; scoring: string | null; labels: string[]; instructions: string; hidden: boolean; questions: { id: string; prompt: string; expected: string | null }[] }

export const blank: Draft = { step: 0, models: [], sets: [], plans: ["plain"], controls: [], limit: 384, temperature: 0, seed: 42, label: "", allow: false }

/* Without the explanations the work can still be chosen, so a lab that was not restarted yet stays usable. */
const g = (id: string, name: string, what: string, needs = ""): Goal => ({ id, name, what, needs, picture: "", when: "", runs: "", read: "", limits: "", example: "", chapter: "" })
const plain: Guide = {
  goals: [g("good", "Find out how good one model is", "The model answers every question of a set, and the lab counts how many are right."), g("change", "Find out whether a change helped", "The model before and after the change answer the same questions."), g("best", "Find out which model is best", "Several models answer the same questions."), g("adds", "Find out what each capability adds", "One model answers with and without the capabilities of this experiment.", "capabilities"), g("need", "Find out whether you need a model at all", "Ordinary software answers the same questions.", "controls"), g("outside", "Mark the answers of a model that runs somewhere else", "Take the questions along and bring the answers back.")],
  plans: [{ id: "plain", name: "Plain model", what: "Nothing added." }, { id: "alone", name: "Each capability alone", what: "One test for each." }, { id: "ladder", name: "Added one after another", what: "One more each time." }, { id: "all", name: "All of them together", what: "The complete setup." }, { id: "without", name: "All except one", what: "One test for each that is left out." }],
  marks: [], steps: [], words: [], chapters: [],
}
export function useGuide() {
  const [found, set] = useState<Guide>(), [problem, setProblem] = useState("")
  useEffect(() => { get<Guide>("tests/manual").then(x => x?.goals ? set(x) : setProblem("The lab sent no explanations.")).catch(e => setProblem(say(e))) }, [])
  return { guide: found ?? plain, problem, known: !!found, waiting: !found && !problem }
}

/* Every combination of the chosen sets of capabilities. */
export function combinations(plans: string[], ids: string[]) {
  const sets: string[][] = []
  if (plans.includes("plain")) sets.push([])
  if (plans.includes("alone")) sets.push(...ids.map(i => [i]))
  if (plans.includes("ladder")) sets.push(...ids.map((_, n) => ids.slice(0, n + 1)))
  if (plans.includes("all") && ids.length) sets.push(ids)
  if (plans.includes("without") && ids.length > 1) sets.push(...ids.map(i => ids.filter(x => x !== i)))
  return [...new Map(sets.map(s => [[...s].sort().join(), s])).values()]
}

/* A capability may need one kind of model. It is left out of a test on the other kind, and the page says so. */
export const fits = (t: Option, p: Pick) => !t.runtime || (t.runtime === "gguf") === (p.precision === "gguf")

export type Values = { model: string; precision: string; adapter: string | null; set: string; techniques: string[]; limit: number; temperature: number; seed: number; label: string; "allow-draft": boolean }
/* One line for each test, in the order they will run. Nothing is sent that is not in this list. */
export function planned(d: Draft, techniques: Option[]): Values[] {
  const more = { limit: d.limit, temperature: d.temperature, seed: d.seed, label: d.label.trim(), "allow-draft": d.allow }, out: Values[] = []
  for (const set of d.sets) {
    if (d.goal === "need") for (const model of d.controls) out.push({ model, precision: "bf16", adapter: null, set, techniques: [], ...more })
    for (const p of d.models) {
      if (!p.model) continue
      const ids = techniques.filter(t => (d.caps ?? techniques.map(x => x.id)).includes(t.id) && fits(t, p)).map(t => t.id)
      for (const names of combinations(d.plans, ids)) out.push({ ...p, set, techniques: names, ...more })
    }
  }
  return [...new Map(out.map(v => [JSON.stringify(v), v])).values()]
}

export const testable = (view: View, models: Model[]) => modelsOf(view, models).filter(m => m.ready && m.can.includes("test"))
export const pick = (m?: Model): Pick => ({ model: m?.id ?? "", precision: m?.fixed ?? "bf16", adapter: null })
/* The newest version made here and the model it was made from: most often the change a person wants to check. */
export function pair(view: View, models: Model[]): Pick[] {
  const own = testable(view, models), after = [...own].reverse().find(m => own.some(x => x.id === m.parent))
  return after ? [pick(own.find(m => m.id === after.parent)), pick(after)] : [pick(own[0]), pick(own[1])]
}
/* What is different between two picks, in words. A fair comparison has exactly one difference. */
export function differs(a: Pick, b: Pick) {
  const out: string[] = []
  if (a.model !== b.model) out.push("the model")
  else if (a.precision !== b.precision) out.push("how the numbers are stored")
  if (a.adapter !== b.adapter) out.push("the add-on")
  return out
}

type Named = { model: string; target?: Target | null; name: string; label?: string }
/* A test in words: your own name for it if it has one, and always what was tested. */
export function wording(t: Named & { technique_names?: string[]; techniques: string[] }, models: Model[]) {
  const m = models.find(x => x.id === t.model), what = m?.name ?? (t.target ? t.model : t.name.replace(t.label ? `${t.label} (` : "", "").replace(t.label ? /\)$/ : "", ""))
  const how = [t.target && t.target.precision !== "bf16" && !m?.fixed && "loaded as " + precision(t.target.precision), t.target?.adapter && "with the add-on " + t.target.adapter, t.target?.off?.length && `${t.target.off.length} parts switched off`, t.target?.optimizations?.length && t.target.optimizations.join(", ")].filter(Boolean).join(", ")
  const added = (t.technique_names ?? t.techniques).join(", ")
  return { title: t.label || what, what: [what, how].filter(Boolean).join(", "), added }
}

export const places = { complete: "Finished", partial: "Stopped early", running: "Running", interrupted: "Interrupted" } as Record<string, string>
export const mark = (r: NonNullable<Test["rows"]>[number]) => r.score?.total == null ? "open" : r.score.total ? "right" : "wrong"
export const MARKED = { right: "Right", wrong: "Wrong", open: "Not marked" } as const

/* The likely range of a share (Wilson, 95%), the same formula as lab/metrics.py. */
export function wilson(hits: number, total: number, z = 1.96): [number, number] {
  if (!total) return [0, 1]
  const p = hits / total, mid = (p + z * z / (2 * total)) / (1 + z * z / total), half = z * Math.sqrt(p * (1 - p) / total + z * z / (4 * total * total)) / (1 + z * z / total)
  return [Math.max(0, mid - half), Math.min(1, mid + half)]
}
