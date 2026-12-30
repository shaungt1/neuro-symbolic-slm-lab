import { createContext, useContext, useEffect, type ReactNode } from "react"
import type { Assistant, Catalog, Kinds, Model, Payload, Settings, Summary, Target, View } from "./types"

export type Page = "Start" | "Experiment" | "Models" | "Visualizer" | "Knowledge graph" | "Pipelines" | "Chat" | "Benchmarks" | "Library"
export type Event = { type: string; index: number; [key: string]: unknown }

/* Everything the pages share. `view` is the loaded experiment. Nothing of any other one is in here. */
export type Lab = {
  online: boolean; busy: boolean; models: Model[]; loaded: Target[]; catalog?: Catalog; kinds?: Kinds
  experiments: Summary[]; view?: View; setView: (v: View) => void; load: (key: string | null, target?: Target) => Promise<void>
  last: string | null; create: () => void; visual?: string; visualize: (model: string) => void
  refresh: () => void; go: (page: Page, tab?: string) => void; tab?: string; settings: Settings; update: (s: Partial<Settings>) => void
  talk: (req: Payload, on: (e: Event) => void, closed?: (clean: boolean) => void) => void; cancel: () => void
  prefill?: { pipeline: string; values: Record<string, unknown> }
  openPipeline: (pipeline: string, values?: Record<string, unknown>) => void
  assistant?: Assistant; setAssistant: (a: Assistant) => void; openSettings: (tab?: string) => void
}
export const Context = createContext<Lab>(null!)
export const useLab = () => useContext(Context)

export function usePoll(work: () => void, ms: number, deps: unknown[]) {
  useEffect(() => { work(); const t = setInterval(work, ms); return () => clearInterval(t) }, deps)
}

export function Provider({ value, children }: { value: Lab; children: ReactNode }) {
  return <Context.Provider value={value}>{children}</Context.Provider>
}
