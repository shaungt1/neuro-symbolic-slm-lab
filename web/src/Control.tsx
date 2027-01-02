/* One setting of a pipeline as a form field. The form of a stage and the Pipelines page both use it. `bare` leaves out the
   small eye, for a page that already shows the explanation below the field. */
import { FileUp } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Pick } from "./Pick"
import { Label, Tip, Toggles } from "./parts"
import { useLab } from "./session"
import { modelsOf, precision, runtimeOf, type Field, type View } from "./types"

type Values = Record<string, unknown>

export function Control({ f, values, set, view, upload, bare }: { f: Field; values: Values; set: (v: unknown) => void; view: View; upload: () => void; bare?: boolean }) {
  const { models, catalog, kinds } = useLab()
  const mine = modelsOf(view, models), model = models.find(m => m.id === values.model), value = values[f.name] ?? f.default ?? null
  const text = f.label + (f.required ? " *" : "")
  if (f.kind === "flag") return <div className="field"><span className="row toggle"><label className="row"><Switch checked={!!value} onCheckedChange={v => set(v)} />{f.label}</label><Tip title={f.label}>{f.help}</Tip></span></div>
  if (f.kind === "techniques" || f.kind === "optimizations") {
    const runtime = runtimeOf({ precision: model?.fixed ?? "bf16" } as never)
    const items = f.kind === "techniques" ? view.techniques.filter(t => !t.runtime || t.runtime === runtime) : catalog!.optimizations.filter(o => o.runtime === runtime)
    return <Label text={f.label} tip={bare ? undefined : f.help} wide>{items.length ? <Toggles items={items} value={(value as string[]) ?? []} onChange={set} /> : <p className="small">None for this experiment and model.</p>}</Label>
  }
  if (f.kind === "number") return <Label text={text} tip={bare && !f.notes ? undefined : <>{f.help}<br /><small>From {f.min} to {f.max}. Normally {String(f.default)}.</small></>}><Input aria-label={f.label} type="number" step={f.step ?? "any"} min={f.min} max={f.max} value={String(value ?? "")} onChange={e => set(e.target.value === "" ? null : +e.target.value)} /></Label>
  const need = catalog!.pipelines.find(p => p.fields.includes(f))?.needs
  const options =
    f.kind === "model" ? mine.filter(m => m.ready && (f.name !== "model" || !need || m.can.includes(need))).map(m => ({ id: m.id, name: m.name })) :
      f.kind === "adapter" ? (model?.adapters ?? []).filter(a => view.adapters.includes(a)).map(id => ({ id, name: id })) :
        f.kind === "data" ? view.experiment.resources.filter(r => f.accepts!.includes(r.kind)).map(r => ({ id: r.id, name: `${r.name}${r.count ? ` (${r.count})` : ""}` })) :
          f.kind === "set" ? view.sets.map(s => ({ id: s.id, name: s.name })) :
            f.kind === "choice" ? f.options!.filter(o => !(f.name === "precision" && f.options!.includes("gguf") && (model?.fixed ? o !== model.fixed : o === "gguf"))).map(id => ({ id, name: id === "" ? "None" : ["bf16", "nf4", "int8", "gguf"].includes(id) ? precision(id) : f.notes?.[id] ? `${f.notes[id].split(/\.\s/)[0]} (${id})` : id })) : undefined
  if (options) {
    const note = f.notes?.[String(value ?? "")], type = kinds?.resources.find(k => k.id === f.accepts?.[0])?.name
    return <Label text={text} tip={bare && !f.notes ? undefined : <>{f.help}{f.notes && <ul>{Object.entries(f.notes).map(([k, n]) => <li key={k}><b>{k}</b> {n}</li>)}</ul>}</>}><div className="row"><Pick aria-label={f.label} value={String(value ?? "")} onChange={e => set(e.target.value || null)}>{(f.default === undefined || !options.some(o => o.id === String(value ?? ""))) && <option value="">{options.length ? f.required ? "Choose…" : "None" : f.kind === "data" ? `No ${type?.toLowerCase()} yet` : f.kind === "model" ? "No model here can do this" : "None"}</option>}{options.map(o => <option key={o.id} value={o.id}>{o.name}</option>)}</Pick>
      {f.kind === "data" && <Button type="button" size="icon-sm" variant="secondary" title={"Add " + type?.toLowerCase()} onClick={upload} aria-label={"Add " + type?.toLowerCase()}><FileUp /></Button>}</div>{note && <small className="fieldNote">{note}</small>}</Label>
  }
  return <Label text={text} tip={bare && !f.notes ? undefined : f.help}><Input aria-label={f.label} value={String(value ?? "")} placeholder={f.hint} onChange={e => set(e.target.value)} /></Label>
}
