/* Information that is too much for a hint. The icon or button opens a dialog with an introduction, headed parts in
   whole sentences, and, where it helps, a drawing. Every dialog of this kind in the app looks and works the same. */
import { useState, type ReactNode } from "react"
import { Info } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"

import "./about.css"

export type Told = { name: string; text: ReactNode }

export function About({ title, intro, parts = [], picture, label, children }: {
  title: string; intro: string; parts?: Told[]; picture?: ReactNode; label?: string; children?: ReactNode
}) {
  const [open, set] = useState(false)
  const show = (e: { stopPropagation: () => void; preventDefault: () => void }) => { e.stopPropagation(); e.preventDefault(); set(true) }
  return <>
    {label ? <Button type="button" size="sm" variant="ghost" onClick={show}><Info />{label}</Button>
      : <button type="button" className="tip" aria-label={"Explain " + title} title={"Explain: " + title} onClick={show}><Info /></button>}
    <Dialog open={open} onOpenChange={set}><DialogContent className="reader about sm:max-w-2xl">
      <DialogTitle>{title}</DialogTitle><DialogDescription>{intro}</DialogDescription>
      {picture}
      {parts.length > 0 && <dl className="aboutParts">{parts.map(p => <div key={p.name}><dt>{p.name}</dt><dd>{p.text}</dd></div>)}</dl>}
      {children}
      <div className="row end"><Button variant="secondary" onClick={() => set(false)}>Close</Button></div>
    </DialogContent></Dialog>
  </>
}

/* Where a method works, drawn as the way a question takes through a model. */
const STOPS = [
  { id: "train", name: "Training", what: "Before it is used: the examples it learns from, and what counts as right." },
  { id: "model", name: "The model", what: "Its stored numbers, its layers, and its inner state while it thinks." },
  { id: "prompt", name: "The prompt", what: "What the model reads before it answers." },
  { id: "write", name: "Writing", what: "How the program runs the model and chooses each next word." },
  { id: "answer", name: "The answer", what: "The finished text, and what happens with it next." },
  { id: "test", name: "The test", what: "How well you know how good it is." },
]
const AT: Record<string, string> = {
  data: "train", objective: "train", weights: "model", architecture: "model", activations: "model", file: "model", context: "prompt", prompt: "prompt",
  decoding: "write", runtime: "write", loop: "answer", output: "answer", answer: "answer", evaluation: "test", test: "test",
}
export function Where({ places }: { places: string[] }) {
  const on = new Set(places.map(p => AT[p]).filter(Boolean))
  if (!on.size) return null
  const names = STOPS.filter(s => on.has(s.id))
  return <figure className="where"><ol aria-hidden>{STOPS.map(s => <li key={s.id} className={on.has(s.id) ? "on" : ""}><span>{s.name}</span></li>)}</ol>
    <figcaption><strong>It works here:</strong> {names.map(s => s.name.toLowerCase()).join(", ")}. {names.map(s => s.what).join(" ")}</figcaption></figure>
}
