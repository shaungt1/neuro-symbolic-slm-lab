import { Component, cloneElement, isValidElement, useEffect, useState, type ReactElement, type ReactNode } from "react"
import { Check, CircleQuestionMark, Copy, FlaskConical, Info } from "lucide-react"
import { AlertDialog, AlertDialogAction, AlertDialogCancel, AlertDialogContent, AlertDialogDescription, AlertDialogTitle } from "@/components/ui/alert-dialog"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Lookup } from "./Explain"
import { useLab } from "./session"
import type { Option } from "./types"

/* The small eye beside a setting. It opens an explanation and changes nothing. */
/* The one information icon of the whole lab. It is an "i", never an eye: an eye says "look at the
   thing", and every one of these says "here is what this is". 68 of them sit across 26 screens,
   so they are all the same shape, in the same place, and open the same way. */
export function Tip({ title, children }: { title?: string; children: ReactNode }) {
  return <Popover>
    <PopoverTrigger asChild><button type="button" className="tip" aria-label={"Explain " + (title ?? "this")} onClick={e => e.stopPropagation()}><Info /></button></PopoverTrigger>
    <PopoverContent className="tipText">{title && <strong>{title}</strong>}<div>{children}</div></PopoverContent>
  </Popover>
}

/* The name above a field also names it for people who use a screen reader. */
const named = (children: ReactNode, text: string) => {
  if (!isValidElement(children) || (children.props as Record<string, unknown>)["aria-label"] || (typeof children.type === "string" && !["input", "select", "textarea"].includes(children.type))) return children
  return cloneElement(children as ReactElement<{ "aria-label"?: string }>, { "aria-label": text })
}

export function Label({ text, tip, children, wide }: { text: string; tip?: ReactNode; children: ReactNode; wide?: boolean }) {
  return <div className={"field" + (wide ? " wide" : "")}><span className="fieldName">{text}{tip && <Tip title={text}>{tip}</Tip>}</span>{named(children, text)}</div>
}

export function CopyButton({ text, label, size = "sm" }: { text: string | (() => Promise<string>); label?: string; size?: "sm" | "xs" }) {
  const [done, set] = useState(false)
  useEffect(() => { if (done) { const t = setTimeout(() => set(false), 1600); return () => clearTimeout(t) } }, [done])
  return <Button type="button" size={label ? size : size === "xs" ? "icon-xs" : "icon-sm"} variant={label ? "secondary" : "ghost"} title={label ?? "Copy"} aria-label={label ?? "Copy"}
    onClick={async () => { try { await navigator.clipboard.writeText(typeof text === "string" ? text : await text()); set(true) } catch { set(false) } }}>
    {done ? <Check /> : <Copy />}{label && (done ? "Copied" : label)}</Button>
}

/* Pick any number of named entries. A method is looked up in the catalogue. Anything else brings its own `help`. */
export function Toggles({ items, value, onChange }: { items: (Option & { help?: string })[]; value: string[]; onChange: (v: string[]) => void }) {
  return <div className="toggles">{items.map(t => <div className="row toggle" key={t.id}>
    <label className="row grow">
      <Checkbox checked={value.includes(t.id)} onCheckedChange={v => onChange(v === true ? [...value, t.id] : value.filter(x => x !== t.id))} />
      <span><strong>{t.name}</strong><small>{t.summary}</small></span>
    </label>
    {t.help ? <Tip title={t.name}>{t.help}</Tip> : <Lookup name={t.name} />}
  </div>)}</div>
}

export function Problem({ text }: { text?: string }) {
  return text ? <p className="failed" role="alert">{text}</p> : null
}

/* Shown on every page that works on one experiment while none is loaded. */
/* One page with a fault must not take the whole app with it, or lose a running answer. */
export class Safe extends Component<{ children: ReactNode }, { fault?: string }> {
  state: { fault?: string } = {}
  static getDerivedStateFromError(e: unknown) { return { fault: e instanceof Error ? e.message : String(e) } }
  render() {
    return this.state.fault === undefined ? this.props.children : <div className="page"><h2>This page could not be shown</h2>
      <p>The rest of the lab still works, and nothing you saved is lost. The fault was:</p><p className="failed" role="alert">{this.state.fault}</p>
      <div><Button onClick={() => this.setState({ fault: undefined })}>Try again</Button></div></div>
  }
}

export function Gate({ what }: { what: string }) {
  const { experiments, load, create, online, openHelp } = useLab()
  return <div className="page gate"><FlaskConical /><h1>Open an experiment first</h1>
    <p>{what} always belongs to one experiment. {online ? "Choose one, or create a new one." : "The lab's API is not running yet."}</p>
    <div className="cards">{experiments.map(e => <button key={e.id} className="card" onClick={() => load(e.id)}><small>{e.id}</small><strong>{e.name}</strong><span>{e.question || "No question written yet"}</span></button>)}</div>
    <div className="row"><Button onClick={create}>New experiment</Button>
      <Button variant="secondary" onClick={openHelp}><CircleQuestionMark />How this lab works</Button></div></div>
}

/* A question before something is removed or cannot be taken back. */
export function Confirm({ title, text, action, onDone, onClose }: { title: string; text: string; action: string; onDone: () => void; onClose: () => void }) {
  return <AlertDialog open onOpenChange={v => !v && onClose()}><AlertDialogContent><AlertDialogTitle>{title}</AlertDialogTitle><AlertDialogDescription>{text}</AlertDialogDescription>
    <div className="row spread"><AlertDialogCancel variant="secondary">Cancel</AlertDialogCancel><AlertDialogAction onClick={onDone}>{action}</AlertDialogAction></div></AlertDialogContent></AlertDialog>
}

/* Edits a copy. The page saves it when you say so. */
export function useDraft<T>(source: T): [T, (part: Partial<T>) => void, boolean, () => void] {
  const [draft, set] = useState(source), stamp = JSON.stringify(source)
  useEffect(() => set(source), [stamp])
  return [draft, part => set(d => ({ ...d, ...part })), JSON.stringify(draft) !== stamp, () => set(source)]
}

export const list = (text: string) => text.split(",").map(x => x.trim()).filter(Boolean)
export function ListInput({ value, onChange, ...rest }: { value: string[]; onChange: (v: string[]) => void; placeholder?: string; id?: string; "aria-label"?: string }) {
  const [text, set] = useState(value.join(", ")), stamp = value.join("\n")
  useEffect(() => { if (list(text).join("\n") !== stamp) set(value.join(", ")) }, [stamp])
  return <Input {...rest} value={text} onChange={e => { set(e.target.value); onChange(list(e.target.value)) }} />
}
