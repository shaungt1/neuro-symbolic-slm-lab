/* Editing the files of an experiment in the page: rules, vocabularies, checks and tables, field by field.
   Nothing in here knows what a file is about. What a field means comes from the lab's own description of the file. */
import { useEffect, useMemo, useState } from "react"
import { ArrowDown, ArrowUp, Plus, Save, Sparkles, Trash2 } from "lucide-react"
import { Input } from "@/components/ui/input"
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Confirm, Label, Problem, Tip } from "./parts"
import { csv } from "./Reader"
import { useLab } from "./session"
import { enc, get, plural, say, send, type Resource, type View } from "./types"
import { Pick } from "./Pick"

type Json = string | number | boolean | null | Json[] | { [key: string]: Json }
type Help = Record<string, string>
const isObject = (v: Json): v is { [key: string]: Json } => !!v && typeof v === "object" && !Array.isArray(v)
const simple = (v: Json) => v === null || typeof v !== "object"
const empties: Record<string, Json> = { text: "", number: 0, "yes or no": false, nothing: null, list: [], group: {} }

/* An empty one of the same form, so that a new entry of a list starts with the right fields. */
export const blank = (v: Json): Json => Array.isArray(v) ? [] : isObject(v) ? Object.fromEntries(Object.entries(v).map(([k, x]) => [k, blank(x)])) : typeof v === "number" ? 0 : typeof v === "boolean" ? false : v === null ? null : ""
const title = (v: Json, i: number) => { if (!isObject(v)) return simple(v) ? String(v ?? "nothing") : `Entry ${i + 1}`; const name = ["name", "label", "id", "title", "text", "field"].map(k => v[k]).find(x => typeof x === "string" && x); return name ? String(name) : `Entry ${i + 1}` }
const nice = (k: string) => { const t = k.replace(/_/g, " "); return t.charAt(0).toUpperCase() + t.slice(1) }

function Simple({ name, value, onChange }: { name: string; value: Json; onChange: (v: Json) => void }) {
  if (typeof value === "boolean") return <span className="row deFlag"><Switch aria-label={name} checked={value} onCheckedChange={onChange} /><small>{value ? "Yes" : "No"}</small></span>
  if (typeof value === "number") return <Input aria-label={name} type="number" step="any" value={value} onChange={e => onChange(e.target.value === "" ? null : +e.target.value)} />
  const text = String(value ?? "")
  return text.length > 70 ? <Textarea aria-label={name} value={text} onChange={e => onChange(e.target.value)} /> : <Input aria-label={name} value={text} placeholder={value === null ? "Nothing set" : ""} onChange={e => onChange(value === null && e.target.value === "" ? null : e.target.value)} />
}

export function ValueEditor({ value, onChange, path = "", help = {}, name = "Value" }: { value: Json; onChange: (v: Json) => void; path?: string; help?: Help; name?: string }) {
  const [adding, add] = useState(""), [as, setAs] = useState("text")
  if (simple(value)) return <Simple name={name} value={value} onChange={onChange} />
  if (Array.isArray(value)) {
    const swap = (i: number, by: number) => { const l = [...value]; l.splice(i + by, 0, l.splice(i, 1)[0]); onChange(l) }, put = (i: number, v: Json) => onChange(value.map((x, n) => n === i ? v : x))
    const plain = value.every(simple)
    return <div className="deList">{value.map((x, i) => plain ? <div className="row" key={i}><Simple name={`${name} ${i + 1}`} value={x} onChange={v => put(i, v)} /><Button type="button" size="icon-sm" variant="ghost" aria-label={`Remove ${name} ${i + 1}`} onClick={() => onChange(value.filter((_, n) => n !== i))}><Trash2 /></Button></div> :
      <details key={i} className="deItem"><summary><span className="stNum">{i + 1}</span><strong>{title(x, i)}</strong><span className="row deTools"><Button type="button" size="icon-xs" variant="ghost" disabled={!i} aria-label={`Move ${title(x, i)} up`} onClick={e => { e.preventDefault(); swap(i, -1) }}><ArrowUp /></Button><Button type="button" size="icon-xs" variant="ghost" disabled={i === value.length - 1} aria-label={`Move ${title(x, i)} down`} onClick={e => { e.preventDefault(); swap(i, 1) }}><ArrowDown /></Button><Button type="button" size="icon-xs" variant="ghost" aria-label={`Remove ${title(x, i)}`} onClick={e => { e.preventDefault(); onChange(value.filter((_, n) => n !== i)) }}><Trash2 /></Button></span></summary>
        <ValueEditor value={x} onChange={v => put(i, v)} path={path + "[]"} help={help} name={title(x, i)} /></details>)}
      {!value.length && <p className="quiet">This list is empty.</p>}
      <div><Button type="button" size="xs" variant="secondary" onClick={() => onChange([...value, value.length ? blank(value.at(-1)!) : Object.keys(help).some(k => k.startsWith(path + "[].")) ? {} : ""])}><Plus />Add to {name.toLowerCase()}</Button></div></div>
  }
  const object = value as { [key: string]: Json }, at = (k: string) => (path ? path + "." : "") + k
  const put = (k: string, v: Json) => onChange({ ...object, [k]: v }), drop = (k: string) => { const { [k]: _, ...rest } = object; onChange(rest) }
  const known = Object.keys(help).filter(k => k.startsWith(at("")) && !/[.[]/.test(k.slice(at("").length))).map(k => k.slice(at("").length)).filter(k => k && !(k in object))
  const row = (k: string) => <div className="deField" key={k}><div className="row spread"><span className="fieldName">{nice(k)}{help[at(k)] && <Tip title={nice(k)}>{help[at(k)]}</Tip>}</span><Button type="button" size="icon-xs" variant="ghost" aria-label={`Remove ${k}`} title={`Remove ${nice(k)}`} onClick={() => drop(k)}><Trash2 /></Button></div><ValueEditor value={object[k]} onChange={v => put(k, v)} path={at(k)} help={help} name={nice(k)} /></div>
  const flat = Object.keys(object).filter(k => simple(object[k])), deep = Object.keys(object).filter(k => !simple(object[k]))
  return <div className="deGroup">{flat.length > 0 && <div className="fields">{flat.map(row)}</div>}{deep.map(row)}
    <div className="row wrap deAdd"><Input aria-label={`Name of a new field in ${name}`} list={"de" + path} placeholder="Name of a new field" value={adding} onChange={e => add(e.target.value)} /><datalist id={"de" + path}>{known.map(k => <option key={k} value={k} />)}</datalist>
      <Pick aria-label={`What the new field in ${name} holds`} value={as} onChange={e => setAs(e.target.value)}>{Object.keys(empties).map(k => <option key={k}>{k}</option>)}</Pick>
      <Button type="button" size="xs" variant="secondary" disabled={!adding.trim() || adding in object} onClick={() => { put(adding.trim(), empties[as]); add("") }}><Plus />Add the field</Button></div></div>
}

const quoted = (v: unknown) => { const t = v == null ? "" : typeof v === "object" ? JSON.stringify(v) : String(v); return /[",\n\r]/.test(t) ? `"${t.replace(/"/g, '""')}"` : t }
type Row = { [key: string]: Json }

/* A table of rows, a page at a time. A cell that holds more than one value opens as a form. */
function Rows({ rows, set, text }: { rows: Row[]; set: (r: Row[]) => void; text: boolean }) {
  const [page, go] = useState(0), [open, show] = useState<number>(), [column, name] = useState(""), [find, seek] = useState("")
  const heads = useMemo(() => [...new Set(rows.flatMap(r => Object.keys(r)))], [rows]), size = 20
  const hits = rows.map((r, i) => i).filter(i => !find || JSON.stringify(rows[i]).toLowerCase().includes(find.toLowerCase())), last = Math.max(0, Math.ceil(hits.length / size) - 1), at = Math.min(page, last)
  const put = (i: number, k: string, v: Json) => set(rows.map((r, n) => n === i ? { ...r, [k]: v } : r))
  return <div className="stack"><div className="row wrap"><Input aria-label="Find a row" placeholder="Find a row" value={find} onChange={e => { seek(e.target.value); go(0) }} /><small>{plural(hits.length, "row")}{find && ` of ${rows.length}`}</small><Button type="button" size="sm" variant="secondary" onClick={() => { set([...rows, rows.length ? blank(rows.at(-1)!) as Row : {}]); seek(""); go(Math.floor(rows.length / size)) }}><Plus />Add a row</Button>
      <Input aria-label="Name of a new column" placeholder="Name of a new column" value={column} onChange={e => name(e.target.value)} /><Button type="button" size="sm" variant="secondary" disabled={!column.trim() || heads.includes(column.trim())} onClick={() => { set((rows.length ? rows : [{}]).map(r => ({ ...r, [column.trim()]: "" }))); name("") }}><Plus />Add the column</Button></div>
    <div className="table deTable"><Table><TableHeader><TableRow><TableHead scope="col">Row</TableHead>{heads.map(h => <TableHead scope="col" key={h}>{h}</TableHead>)}<TableHead scope="col"><span className="sr-only">Remove</span></TableHead></TableRow></TableHeader><TableBody>{hits.slice(at * size, at * size + size).map(i => <TableRow key={i}><TableHead scope="row"><Button type="button" size="xs" variant="ghost" onClick={() => show(i)}>{i + 1}</Button></TableHead>{heads.map(h => { const v = rows[i][h]; return <TableCell key={h}>{v !== undefined && !simple(v) ? <Button type="button" size="xs" variant="secondary" onClick={() => show(i)}>Open</Button> : typeof v === "boolean" ? <Switch aria-label={`${h} of row ${i + 1}`} checked={v} onCheckedChange={x => put(i, h, x)} /> : <Input aria-label={`${h} of row ${i + 1}`} value={String(v ?? "")} onChange={e => put(i, h, !text && typeof v === "number" && e.target.value.trim() !== "" && !isNaN(+e.target.value) ? +e.target.value : e.target.value)} />}</TableCell> })}<TableCell><Button type="button" size="icon-xs" variant="ghost" aria-label={`Remove row ${i + 1}`} onClick={() => set(rows.filter((_, n) => n !== i))}><Trash2 /></Button></TableCell></TableRow>)}</TableBody></Table></div>
    {last > 0 && <div className="row"><Button type="button" size="sm" variant="secondary" disabled={!at} onClick={() => go(at - 1)}>Previous rows</Button><small>Page {at + 1} of {last + 1}</small><Button type="button" size="sm" variant="secondary" disabled={at === last} onClick={() => go(at + 1)}>Next rows</Button></div>}
    {open != null && rows[open] && <Dialog open onOpenChange={() => show(undefined)}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>Row {open + 1}</DialogTitle><DialogDescription>Every field of this row. Changes are kept in the table, and saved when you save the file.</DialogDescription><ValueEditor value={rows[open]} onChange={v => set(rows.map((r, n) => n === open ? v as Row : r))} name={`Row ${open + 1}`} /><div><Button type="button" onClick={() => show(undefined)}>Back to the table</Button></div></DialogContent></Dialog>}</div>
}

/* What kind of editor a file gets. Documents and programs keep the plain text editor of the reader. */
export const editable = (r: Resource) => /\.(json|jsonl|csv)$/i.test(r.path) && !["graph", "graphs"].includes(r.kind)

/* One file, opened as a form. With `file` it changes that file, without it it makes a new one of the kind. */
export function FileEditor({ view, file, kind, close, done }: { view: View; file?: Resource; kind: string; close: () => void; done: (v: View, id: string) => void }) {
  const { kinds, assistant } = useLab(), spec = kinds?.resources.find(k => k.id === kind), ending = file ? file.path.split(".").at(-1)!.toLowerCase() : spec?.extensions[0]?.slice(1) ?? "json"
  const [text, write] = useState(""), [data, set] = useState<Json>(), [name, setName] = useState(file?.name ?? ""), [error, setError] = useState(""), [busy, setBusy] = useState(false), [start, setStart] = useState(""), [words, say_] = useState(""), [notes, note] = useState<string[]>([])
  const many = ending === "csv" || ending === "jsonl", url = `experiments/${view.experiment.id}/files`
  const read = (t: string): Json => ending === "csv" ? (([head = [], ...rows]) => rows.map(r => Object.fromEntries(head.map((h, i) => [h, r[i] ?? ""]))))(csv(t)) : ending === "jsonl" ? t.split("\n").filter(l => l.trim()).map(l => JSON.parse(l)) : JSON.parse(t)
  const print = (v: Json) => ending === "csv" ? (rows => { const heads = [...new Set(rows.flatMap(r => Object.keys(r)))]; return [heads.map(quoted).join(","), ...rows.map(r => heads.map(h => quoted(r[h])).join(","))].join("\n") + "\n" })(v as Row[]) : ending === "jsonl" ? (v as Json[]).map(r => JSON.stringify(r)).join("\n") + "\n" : JSON.stringify(v, null, 1)
  const take = (t: string) => { try { set(read(t)); setStart(t); setError("") } catch (e) { setError("This file could not be opened as a form. " + say(e)) } write(t) }
  useEffect(() => {
    if (!file) { const t = spec?.example || (many ? "" : "{}"); take(t); setStart(""); return }
    get<{ text?: string; cut?: boolean }>(`${url}/${enc(file.id)}`).then(r => r.cut ? setError("This file is too large to change in the page. Download it, change it and bring it back.") : take(r.text ?? "")).catch(e => setError(say(e)))
  }, [file?.id, file?.added])
  const now = data === undefined ? "" : print(data), dirty = data !== undefined && (!file || now !== (start && (() => { try { return print(read(start)) } catch { return start } })()))
  const [leaving, leave] = useState(false), shut = () => file && dirty ? leave(true) : close()
  async function save() {
    setBusy(true); setError("")
    try {
      /* A change made here is made by the owner, so a file they had confirmed stays confirmed. */
      const v = file ? await send<View>("PATCH", `${url}/${enc(file.id)}`, { text: now, ...(file.reviewed_by ? { reviewed_by: file.reviewed_by } : {}) }) : await send<View>("POST", url, { name: name.trim(), kind, text: now, split: null })
      done(v, file?.id ?? v.experiment.resources.at(-1)!.id); close()
    } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
  async function draft() {
    setBusy(true); setError("")
    try { const r = await send<{ text: string; problems: string[]; notes: string[] }>("POST", `experiments/${view.experiment.id}/draft`, { what: "file", kind, words }); take(r.text); note(r.problems) } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
  const help = Object.fromEntries((spec?.fields ?? []).map(f => [f.name, f.text]))
  return <Dialog open onOpenChange={v => !v && !busy && shut()}><DialogContent className="reader sm:max-w-5xl"><DialogTitle>{file ? `Change ${file.name}` : `New: ${spec?.name ?? kind}`}</DialogTitle><DialogDescription>{spec?.what} {file ? "It is checked before it is saved, and the version before goes to the trash folder of this experiment." : "It starts from an example. Replace everything in it with your own."}</DialogDescription>
    {!file && <><Label text="Name of the file"><Input value={name} maxLength={120} placeholder="A short name" onChange={e => setName(e.target.value)} /></Label>
      {!many && <details className="deDraft"><summary><Sparkles />Describe it in words and let the assistant write a draft</summary><div className="stack">{assistant?.connected ? <><Textarea aria-label="Describe the file" value={words} placeholder="Write down the facts, rules or words that belong in this file. The assistant may use only what you write here." onChange={e => say_(e.target.value)} /><div><Button type="button" size="sm" variant="secondary" disabled={busy || words.trim().length < 3} onClick={draft}>{busy ? "Writing…" : "Write a draft"}</Button></div></> : <p className="quiet">No assistant is connected. Connect one under Settings, or fill in the form below by hand.</p>}</div></details>}</>}
    {notes.map(n => <p className="failed" key={n}>{n}</p>)}
    {data !== undefined && <Tabs defaultValue="form" onValueChange={v => { if (v === "text") write(now) }}><TabsList><TabsTrigger value="form">As a form</TabsTrigger><TabsTrigger value="text">As text</TabsTrigger></TabsList>
      <TabsContent value="form" className="deBody">{many && Array.isArray(data) ? <Rows rows={data as Row[]} set={v => set(v)} text={ending === "csv"} /> : <ValueEditor value={data} onChange={set} help={help} name={spec?.name ?? "File"} />}</TabsContent>
      <TabsContent value="text"><Textarea className="code codeEdit" aria-label="Contents as text" value={text} onChange={e => { write(e.target.value); try { set(read(e.target.value)); setError("") } catch (x) { setError("Not readable yet: " + say(x)) } }} /></TabsContent></Tabs>}
    <Problem text={error} /><div className="row"><Button disabled={busy || data === undefined || !dirty || (!file && !name.trim())} onClick={save}><Save />{file ? "Save the changes" : "Make the file"}</Button><Button variant="secondary" disabled={busy} onClick={shut}>Cancel</Button>{file && !dirty && data !== undefined && <small className="quiet">Nothing changed yet.</small>}</div>
    {leaving && <Confirm title="Leave without saving your changes?" text="What you changed in this file since you opened it is lost." action="Leave without saving" onClose={() => leave(false)} onDone={close} />}</DialogContent></Dialog>
}
