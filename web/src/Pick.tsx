/* Choosing one of several values. It is written like a plain select, with options inside, and drawn with the select of the kit. */
import { Children, Fragment, isValidElement, type ReactElement, type ReactNode } from "react"
import { Select, SelectContent, SelectGroup, SelectItem, SelectLabel, SelectTrigger, SelectValue } from "@/components/ui/select"

type Choice = { value?: string | number; label?: string; disabled?: boolean; children?: ReactNode }
/* The kit keeps the empty value for itself, so "nothing chosen" travels under another name. */
const NONE = "\u0000", text = (x: ReactNode): string => Children.toArray(x).map(c => isValidElement(c) ? text((c as ReactElement<Choice>).props.children) : String(c)).join("")
const items = (children: ReactNode): ReactNode => Children.map(children, c => {
  if (!isValidElement(c)) return null
  const { value, label, disabled, children: inside } = (c as ReactElement<Choice>).props
  if (c.type === Fragment) return items(inside)
  return c.type === "optgroup" ? <SelectGroup><SelectLabel>{label}</SelectLabel>{items(inside)}</SelectGroup> : <SelectItem value={String(value ?? text(inside)) || NONE} disabled={disabled}>{text(inside)}</SelectItem>
})

export function Pick({ value, onChange, children, size, disabled, id, title, className, "aria-label": name }: { value: string | number; onChange: (e: { target: { value: string } }) => void; children: ReactNode; size?: "sm"; disabled?: boolean; id?: string; title?: string; className?: string; "aria-label"?: string }) {
  return <Select value={String(value) || NONE} disabled={disabled} onValueChange={v => onChange({ target: { value: v === NONE ? "" : v } })}>
    <SelectTrigger id={id} title={title} aria-label={name} size={size} className={"pick" + (className ? " " + className : "")}><SelectValue placeholder="Choose…" /></SelectTrigger>
    <SelectContent position="popper" className="pickList">{items(children)}</SelectContent></Select>
}
