/* A walkthrough. It darkens the page, lights up one real part after another, and says what it is.
   The page below cannot be clicked meanwhile, so nothing starts by accident. Arrow keys and Escape work. */
import { useEffect, useLayoutEffect, useRef, useState } from "react"
import { createPortal } from "react-dom"
import { motion } from "motion/react"
import { ArrowLeft, ArrowRight, Check } from "lucide-react"
import { Button } from "@/components/ui/button"
import { find, type GuidePart } from "./guides"

type Area = { x: number; y: number; w: number; h: number }
const GAP = 14, EDGE = 12
/* Below the part when there is room, otherwise above it, beside it, or inside its lower end. */
export function place(a: Area, card: { w: number; h: number }, screen: { w: number; h: number }) {
  const keep = (v: number, size: number, all: number) => Math.max(EDGE, Math.min(v, all - size - EDGE)), x = keep(a.x + a.w / 2 - card.w / 2, card.w, screen.w), y = keep(a.y, card.h, screen.h)
  if (a.y + a.h + GAP + card.h + EDGE <= screen.h) return { x, y: a.y + a.h + GAP }
  if (a.y - GAP - card.h >= EDGE) return { x, y: a.y - GAP - card.h }
  if (a.x + a.w + GAP + card.w + EDGE <= screen.w) return { x: a.x + a.w + GAP, y }
  if (a.x - GAP - card.w >= EDGE) return { x: a.x - GAP - card.w, y }
  return { x, y: keep(a.y + a.h - card.h - 2 * EDGE, card.h, screen.h) }
}

export function Tour({ parts, from, title, close }: { parts: GuidePart[]; from: number; title: string; close: () => void }) {
  const [at, go] = useState(from), [area, setArea] = useState<Area>(), [size, setSize] = useState({ w: 360, h: 200 })
  const card = useRef<HTMLDivElement>(null), part = parts[at], last = at === parts.length - 1
  useLayoutEffect(() => {
    const before = document.activeElement as HTMLElement | null, root = document.getElementById("root")
    root?.setAttribute("inert", ""); card.current?.focus()
    return () => { root?.removeAttribute("inert"); before?.focus?.() }
  }, [])
  /* The page can still move, for example while it loads. So the light follows the part for as long as the walkthrough is open. */
  useLayoutEffect(() => {
    find(part.at)?.scrollIntoView({ block: "center", inline: "nearest" })
    let frame = 0, was = ""
    const follow = () => {
      const r = find(part.at)?.getBoundingClientRect(), now = r ? [r.left, r.top, r.width, r.height].map(Math.round).join() : "gone"
      if (now !== was) { was = now; if (r) { const x = Math.max(4, r.left - 6), y = Math.max(4, r.top - 6); setArea({ x, y, w: Math.min(innerWidth - 4, r.right + 6) - x, h: Math.min(innerHeight - 4, r.bottom + 6) - y }) } else setArea(undefined) }
      frame = requestAnimationFrame(follow)
    }
    follow(); return () => cancelAnimationFrame(frame)
  }, [part.at])
  useLayoutEffect(() => { const c = card.current; if (c) setSize({ w: c.offsetWidth, h: c.offsetHeight }) }, [at, area])
  useEffect(() => {
    const press = (e: KeyboardEvent) => { if (e.key === "Escape") close(); else if (e.key === "ArrowRight") go(n => Math.min(parts.length - 1, n + 1)); else if (e.key === "ArrowLeft") go(n => Math.max(0, n - 1)) }
    addEventListener("keydown", press); return () => removeEventListener("keydown", press)
  }, [parts.length, close])
  const spot = area ?? { x: innerWidth / 2, y: innerHeight / 3, w: 0, h: 0 }, where = place(spot, size, { w: innerWidth, h: innerHeight })
  const spring = { type: "spring", stiffness: 300, damping: 32 } as const
  return createPortal(<div className="tourShade">
    <motion.div className="tourLight" aria-hidden initial={false} animate={{ left: spot.x, top: spot.y, width: spot.w, height: spot.h }} transition={spring} />
    <motion.div ref={card} className="tourCard" role="dialog" aria-modal="true" aria-labelledby="tourName" aria-describedby="tourText" tabIndex={-1} initial={{ opacity: 0, left: where.x, top: where.y }} animate={{ opacity: 1, left: where.x, top: where.y }} transition={spring}>
      <small>{title} · {at + 1} of {parts.length}</small>
      <div aria-live="polite"><h2 id="tourName">{part.name}</h2><div id="tourText"><p>{part.what}</p><p>{part.how}</p></div></div>
      <div className="tourBar" aria-hidden>{parts.map((p, i) => <span key={p.at} className={i <= at ? "on" : ""} />)}</div>
      <div className="row spread"><Button size="sm" variant="ghost" onClick={close}>{last ? "Close" : "End the walkthrough"}</Button><div className="row"><Button size="sm" variant="secondary" disabled={!at} onClick={() => go(at - 1)}><ArrowLeft />Back</Button>
        {last ? <Button size="sm" onClick={close}><Check />Done</Button> : <Button size="sm" onClick={() => go(at + 1)}>Next<ArrowRight /></Button>}</div></div>
    </motion.div></div>, document.body)
}
