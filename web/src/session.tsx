import { createContext, useContext, useEffect, useRef, type ReactNode } from "react"
import { connected, listen } from "./news"
import type { Assistant, Catalog, Kinds, Model, Payload, Settings, Summary, Target, View } from "./types"

export type Page = "Start" | "Experiment" | "Models" | "Visualizer" | "Knowledge graph" | "Pipelines" | "Chat" | "Benchmarks" | "Library" | "Methods"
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
  openHelp: () => void
}
export const Context = createContext<Lab>(null!)
export const useLab = () => useContext(Context)

/* Runs `work` now and whenever the lab reports news about one of the subjects. Without a connection for news it
   asks every `ms`. With one it still looks now and then, so a lost message can never leave a page out of date. */
export function usePoll(work: () => void, ms: number, deps: unknown[], subjects: string[] = []) {
  const latest = useRef(work)
  latest.current = work
  useEffect(() => {
    let soon: ReturnType<typeof setTimeout> | undefined, turn = 0
    const now = () => { soon = undefined; latest.current() }
    const stop = listen(n => { if (n.type === "line" ? subjects.length : subjects.includes(n.type)) soon ??= setTimeout(now, 200) })
    const t = setInterval(() => { if (!subjects.length || !connected() || ++turn % 10 === 0) latest.current() }, ms)
    latest.current()
    return () => { stop(); clearInterval(t); clearTimeout(soon) }
  }, deps)
}

export function Provider({ value, children }: { value: Lab; children: ReactNode }) {
  return <Context.Provider value={value}>{children}</Context.Provider>
}
