import { useEffect, useMemo, useState } from "react"
import { BookOpen, Columns2, Download, FileText, Image, Pencil, Save, Sheet, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Textarea } from "@/components/ui/textarea"
import { CopyButton, Problem } from "./parts"
import { Markdown } from "./Markdown"
import { enc, get, plural, say, send, size, type Resource, type View } from "./types"

type Text = { type: string; format?: string; text?: string; cut?: boolean }
export const fileUrl = (key: string, r: Resource) => `/api/experiments/${key}/files/${enc(r.id)}`
const ending = (r: Resource) => r.path.split(".").at(-1)!.toLowerCase()
const drawn = (r: Resource) => ["pdf", "png", "jpg", "jpeg", "webp"].includes(ending(r))
const written = (r: Resource) => ["md", "txt", "csv", "json", "jsonl", "yaml", "yml", "html", "sql", "docx"].includes(ending(r))
const words = (n: string) => ({ pdf: "PDF", md: "Markdown", docx: "Word", csv: "Table", xlsx: "Excel", pptx: "PowerPoint" })[n] ?? n.toUpperCase()

/* Rows of a CSV, including quoted commas and line breaks. */
export function csv(text: string) {
  const rows: string[][] = [[""]]
  let quoted = false
  for (let i = 0; i < text.length; i++) {
    const c = text[i], row = rows.at(-1)!
    if (quoted) { if (c === '"' && text[i + 1] === '"') { row[row.length - 1] += c; i++ } else if (c === '"') quoted = false; else row[row.length - 1] += c }
    else if (c === '"') quoted = true
    else if (c === ",") row.push("")
    else if (c === "\n") rows.push([""])
    else if (c !== "\r") row[row.length - 1] += c
  }
  return rows.filter(r => r.length > 1 || r[0])
}

function Rows({ head, rows }: { head: string[]; rows: string[][] }) {
  return <><div className="table"><table><thead><tr>{head.map((h, i) => <th key={i}>{h}</th>)}</tr></thead><tbody>{rows.slice(0, 500).map((r, i) => <tr key={i}>{head.map((_, j) => <td key={j}>{r[j]}</td>)}</tr>)}</tbody></table></div>
    {rows.length > 500 && <p>The first 500 of {plural(rows.length, "row")}. Download the file to see all.</p>}</>
}

/* Shows each format the way it should be read. */
export function Contents({ text, format }: { text: string; format: string }) {
  const table = useMemo(() => {
    try {
      if (format === "csv") { const [head, ...rows] = csv(text); return { head, rows } }
      if (format === "jsonl") {
        const found = text.split("\n").filter(Boolean).map(l => JSON.parse(l) as Record<string, unknown>)
        const head = [...new Set(found.flatMap(r => Object.keys(r)))]
        return { head, rows: found.map(r => head.map(h => r[h] == null ? "" : typeof r[h] === "string" ? r[h] as string : JSON.stringify(r[h]))) }
      }
    } catch { /* Shown as text below. */ }
  }, [text, format])
  if (table?.head) return <Rows {...table} />
  if (format === "markdown") return <Markdown text={text} />
  let shown = text
  if (format === "json") try { shown = JSON.stringify(JSON.parse(text), null, 2) } catch { /* Shown as it is. */ }
  return <pre className="plainText">{shown}</pre>
}

export function Reader({ file, experiment, close, saved, names }: { file: Resource; experiment: string; close: () => void; saved?: (v: View) => void; names?: Record<string, string> }) {
  const [found, setFound] = useState<Text>(), [error, setError] = useState(""), [edit, setEdit] = useState<string>(), [saving, setSaving] = useState(false)
  const url = fileUrl(experiment, file), kind = ending(file)
  useEffect(() => { if (written(file)) get<Text>(url.slice(5)).then(setFound).catch(e => setError(say(e))) }, [url])
  const editable = saved && found?.text != null && !found.cut && kind !== "docx"
  async function keep() {
    setSaving(true); setError("")
    try { const v = await send<View>("PATCH", url.slice(5), { text: edit }); setFound({ ...found!, text: edit }); setEdit(undefined); saved!(v) } catch (e) { setError(say(e)) } finally { setSaving(false) }
  }
  const leave = () => { if (edit === undefined || edit === found?.text || window.confirm("Close without saving your changes?")) close() }
  return <Dialog open onOpenChange={v => !v && leave()}><DialogContent className={"reader sm:max-w-5xl" + (edit !== undefined && found?.format === "markdown" ? " editing" : "")}>
    <DialogTitle>{file.name}</DialogTitle>
    <DialogDescription>{words(kind)} · {size(file.bytes)}{file.about.length > 0 && " · about " + file.about.map(a => names?.[a] ?? a).join(", ")}{file.source && " · " + file.source}</DialogDescription>
    <div className="row wrap">{found?.text != null && <CopyButton label="Copy text" text={edit ?? found.text} />}
      <Button size="sm" variant="secondary" asChild><a href={url + "/raw?download=true"} download><Download />Download</a></Button>
      {editable && (edit === undefined ? <Button size="sm" variant="secondary" onClick={() => setEdit(found!.text)}><Pencil />Edit</Button> : <><Button size="sm" disabled={saving || edit === found!.text} onClick={keep}><Save />Save</Button><Button size="sm" variant="secondary" onClick={() => setEdit(undefined)}><X />Discard</Button></>)}
      {edit !== undefined && file.kind !== "document" && <span className="muted small">The file is checked before it is saved. The old version goes to the experiment's trash folder.</span>}</div>
    <Problem text={error} />
    <div className="page-view">{kind === "pdf" ? <iframe title={file.name} src={url + "/raw"} /> : drawn(file) ? <img alt={file.name} src={url + "/raw"} /> :
      edit !== undefined ? <><Textarea aria-label="Edit file" spellCheck={found?.format === "markdown"} value={edit} onChange={e => setEdit(e.target.value)} />{found?.format === "markdown" && <div className="preview-pane"><small><Columns2 />Preview</small><Markdown text={edit} /></div>}</> :
        found?.text != null ? <>{found.cut && <p>Only the first part is shown. Download the file to read all of it.</p>}<Contents text={found.text} format={found.format ?? "txt"} /></> :
          written(file) ? !error && <p>Opening…</p> : <p>This kind of file cannot be shown here. Download it to open it in its own program.</p>}</div>
  </DialogContent></Dialog>
}

/* A real first page for PDFs and pictures, and the opening lines for text. */
function Thumbnail({ file, experiment }: { file: Resource; experiment: string }) {
  const [text, setText] = useState(""), [broken, setBroken] = useState(false)
  const url = fileUrl(experiment, file), kind = ending(file)
  useEffect(() => { if (!drawn(file) && written(file)) get<Text>(url.slice(5)).then(r => setText(r.text?.slice(0, 1400) ?? "")).catch(() => undefined) }, [url])
  if (drawn(file) && !broken) return <img loading="lazy" alt="" src={url + "/thumbnail"} onError={() => setBroken(true)} />
  if (text) return <div className="mini" aria-hidden>{["md", "docx"].includes(kind) ? <Markdown text={text} still /> : <pre>{text}</pre>}</div>
  const Icon = kind === "xlsx" || kind === "csv" ? Sheet : drawn(file) ? Image : FileText
  return <Icon />
}

export function DocumentGrid({ files, names, saved, tools }: { files: (Resource & { experiment: string })[]; names?: Record<string, string>; saved?: (v: View) => void; tools?: (r: Resource) => React.ReactNode }) {
  const [open, setOpen] = useState<string>()
  const file = files.find(f => f.experiment + f.id === open)
  return <><div className="docGrid">{files.map(f => <div className="tile" key={f.experiment + f.id}>
    <button className="sheet" aria-label={"Read " + f.name} onClick={() => setOpen(f.experiment + f.id)}><Thumbnail file={f} experiment={f.experiment} /><span className="open"><BookOpen />Read</span></button>
    <div className="tileText"><strong title={f.name}>{f.name}</strong><small>{words(ending(f))} · {size(f.bytes)}</small>{f.about.length > 0 && <div className="chips">{f.about.map(a => <span className="chip" key={a}>{names?.[a] ?? a}</span>)}</div>}{tools?.(f)}</div></div>)}</div>
    {file && <Reader file={file} experiment={file.experiment} close={() => setOpen(undefined)} saved={saved} names={names} />}</>
}
