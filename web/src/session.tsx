import { createContext, useCallback, useContext, useEffect, useRef, useState, type ReactNode } from "react"
import { connected, listen } from "./news"
import type { Assistant, Catalog, Follow, Kinds, Model, Payload, Settings, Summary, Target, View } from "./types"

export type Page = "Start" | "Experiment" | "Models" | "Visualizer" | "Knowledge graph" | "Pipelines" | "Chat" | "Tests" | "Library"
export type Event = { type: string; index: number; [key: string]: unknown }

/* Everything the pages share. `view` is the loaded experiment. Nothing of any other one is in here. */
export type Lab = {
  online: boolean; busy: boolean; models: Model[]; loaded: Target[]; catalog?: Catalog; kinds?: Kinds
  experiments: Summary[]; view?: View; setView: (v: View) => void; load: (key: string | null, target?: Target) => Promise<void>
  last: string | null; create: () => void; visual?: string; visualize: (model: string, changes?: boolean) => void
  refresh: () => void; go: (page: Page, tab?: string) => void; tab?: string; settings: Settings; update: (s: Partial<Settings>) => void
  talk: (req: Payload | Follow, on: (e: Event) => void, closed?: (clean: boolean) => void) => void; cancel: () => void
  prefill?: { pipeline: string; values: Record<string, unknown> }
  openPipeline: (pipeline: string, values?: Record<string, unknown>) => void
  assistant?: Assistant; setAssistant: (a: Assistant) => void; openSettings: (tab?: string) => void
  openHelp: () => void
}
export const Context = createContext<Lab>(null!)
export const useLab = () => useContext(Context)

/* Where you are on a page. It is kept for this browser tab, so a refresh or a look at another page changes nothing.
   Every part of the page that uses the same name sees the change. */
export function useKept(name: string, first: string): [string, (v: string) => void] {
  const at = "lab.at." + name, read = () => { try { return sessionStorage.getItem(at) ?? first } catch { return first } }
  const [value, set] = useState(read)
  useEffect(() => {
    set(read())
    const hear = (e: globalThis.Event) => { const d = (e as CustomEvent<{ at: string; value: string }>).detail; if (d.at === at) set(d.value) }
    window.addEventListener("lab-kept", hear)
    return () => window.removeEventListener("lab-kept", hear)
  }, [at])
  return [value, useCallback((v: string) => { try { sessionStorage.setItem(at, v) } catch { /* Only the place is lost. */ } set(v); window.dispatchEvent(new CustomEvent("lab-kept", { detail: { at, value: v } })) }, [at])]
}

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
