/* The guide of each page, as the lab keeps it in lab/guides/. Read once, and shared by everything that shows it. */
import { useEffect, useState } from "react"
import { get, say } from "./types"

export type GuideIcon = "question" | "collect" | "model" | "graph" | "change" | "test" | "save"
export type GuidePart = { name: string; at: string; what: string; how: string }
export type PageGuide = {
  page: string; name: string; section: string; purpose: string; when: string
  flow: { name: string; icon: GuideIcon; what: string }[]; parts: GuidePart[]; tasks: { name: string; steps: string[] }[]
  rules: string[]; words: { word: string; means: string }[]; files: { what: string; where: string }[]; more: string[]
}

let held: PageGuide[] | undefined
export function useGuides(): { guides?: PageGuide[]; problem: string } {
  const [guides, set] = useState(held), [problem, fail] = useState("")
  useEffect(() => { if (!held) get<PageGuide[]>("guides").then(g => { if (Array.isArray(g)) { held = g; set(g) } else fail("The lab gave no guide.") }).catch(e => fail(say(e))) }, [])
  return { guides, problem }
}

/* The element a part of a guide talks about, if it is on the screen now: a data-guide mark, or a tab by its name. */
const seen = (el: Element) => !el.closest("[hidden],[role=dialog]") && (typeof el.checkVisibility !== "function" || el.checkVisibility())
export function find(at: string): HTMLElement | undefined {
  const all = at.startsWith("tab:")
    ? [...document.querySelectorAll<HTMLElement>("[role=tab]")].filter(t => (t.textContent ?? "").trim().startsWith(at.slice(4)))
    : [...document.querySelectorAll<HTMLElement>("[data-guide]")].filter(e => e.dataset.guide === at)
  return all.find(seen)
}

const SEEN = "lab.guides.seen"
const list = (): string[] => { try { return JSON.parse(localStorage.getItem(SEEN) ?? "[]") } catch { return [] } }
export const isNew = (page: string) => !list().includes(page)
export const markSeen = (page: string) => { try { localStorage.setItem(SEEN, JSON.stringify([...new Set([...list(), page])])) } catch { /* Private windows have no storage. */ } }
