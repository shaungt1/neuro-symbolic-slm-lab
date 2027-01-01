/* The Methods page: every described method, browsable by what it is and by where it acts on the model.

   This is reference text. Nothing on this page is built or proven in this lab, and the page says so in
   three places. What the lab can actually run is on the Library page. */
import { useEffect, useMemo, useState } from "react"
import { Boxes, Search, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Problem, Tip } from "./parts"
import { Entry } from "./Explain"
import { get, type Methods as Catalogue } from "./types"

/* The two axes, in the words an engineer uses. Both come from the catalogue itself, never from a list here. */
const AXES = {
  family: {
    at: "methods.family",
    title: "What kind of method it is",
    help: "The idea behind it. Start here when you know the sort of thing you want: logic, knowledge, training, decoding.",
  },
  place: {
    at: "methods.place",
    title: "Where it acts on the model",
    help: "What it actually touches. Weights, Layers and Hidden states change the model itself. Context, Loop and Output work around it.",
  },
  template: {
    at: "methods.template",
    title: "What shape the part has",
    help: "How it is built, and so how much work it takes. A context-provider is a prompt change. A model-operation rewrites weights.",
  },
} as const
const MATURITY: Record<string, [string, string]> = {
  established: ["Established", "Maintained tools and real use outside this lab"],
  emerging: ["Emerging", "Usable code, little use in production"],
  research: ["Research", "Mostly papers, often no maintained code"],
}
const TOUCHES_MODEL = ["weights", "architecture", "activations", "objective", "decoding"]

type Filters = { find: string; family: string; place: string; template: string; maturity: string }
const EMPTY: Filters = { find: "", family: "", place: "", template: "", maturity: "" }

export function MethodsPage() {
  const [filters, set] = useState<Filters>(EMPTY)
  const [data, hold] = useState<Catalogue>()
  const [error, fail] = useState("")
  const [reading, setReading] = useState(true)
  const [open, choose] = useState("")
  const change = (part: Partial<Filters>) => set(old => ({ ...old, ...part }))
  const chosen = useMemo(
    () => (["family", "place", "template", "maturity"] as const).filter(k => filters[k]),
    [filters],
  )

  useEffect(() => {
    let live = true
    const timer = setTimeout(() => {
      const q = new URLSearchParams({ limit: "600" })
      if (filters.find.trim()) q.set("find", filters.find.trim())
      for (const k of ["family", "place", "template", "maturity"] as const) if (filters[k]) q.set(k, filters[k])
      get<Catalogue>("catalogue?" + q)
        .then(d => { if (live) { hold(d); fail(""); setReading(false) } })
        .catch(e => { if (live) { fail(e instanceof Error ? e.message : "The catalogue could not be read."); setReading(false) } })
    }, 180)
    return () => { live = false; clearTimeout(timer) }
  }, [filters])

  const counts = data?.counts
  return <div className="page methods">
    <header className="row spread wrap">
      <div>
        <h1>Methods</h1>
        <p className="quiet">{counts
          ? `A reference book of methods that can be added to a model, with ${counts.total} described: ${counts.neuro_symbolic} neuro-symbolic, ${counts.universal} universal and ${counts.optimizations} optimizations. ${counts.on_the_model} of the neuro-symbolic ones change the model itself.`
          : reading ? "Reading the catalogue\u2026" : ""}</p>
      </div>
      {chosen.length + (filters.find ? 1 : 0) > 0 &&
        <Button variant="secondary" onClick={() => set(EMPTY)}><X />Clear the filters</Button>}
    </header>

    <p className="notice">Reference only. Every entry was researched by AI from papers and documentation and has not
      been reviewed by a person in this field. Its example and its numbers are invented. Nothing here is built or
      proven in this lab &mdash; what the lab can run is on the Library page.</p>

    <label className="row find wide" data-guide="methods.find"><Search aria-hidden="true" />
      <input value={filters.find} onChange={e => change({ find: e.target.value })} aria-label="Search every method"
        placeholder="Search, for example: abductive, knowledge graph, prune, verify, quantize" />
      {filters.find && <button type="button" className="tip" aria-label="Clear the search"
        title="Clear the search" onClick={() => change({ find: "" })}><X /></button>}
    </label>

    {data && <>
      <Axis name="family" labels={data.families} count={counts?.by_family}
        value={filters.family} pick={v => change({ family: v })} />
      <Axis name="place" labels={data.places} count={counts?.by_place} value={filters.place}
        pick={v => change({ place: v })} mark={id => TOUCHES_MODEL.includes(id)} />
      <Axis name="template" labels={Object.fromEntries(data.templates.map(t => [t, t]))}
        count={counts?.by_template} value={filters.template} pick={v => change({ template: v })} />
      <fieldset className="axis">
        <legend>How settled it is
          <Tip title="How settled it is">How much the method has been used outside research. It says nothing about whether it suits your use case.</Tip>
        </legend>
        <div className="row wrap">
          {Object.entries(MATURITY).map(([id, [label, why]]) =>
            <button key={id} type="button" title={why} aria-pressed={filters.maturity === id}
              className={"tile" + (filters.maturity === id ? " selected" : "")}
              onClick={() => change({ maturity: filters.maturity === id ? "" : id })}>
              <strong>{label}{counts?.by_maturity?.[id] !== undefined && <em>{counts.by_maturity[id]}</em>}</strong>
              <small>{why}</small>
            </button>)}
        </div>
      </fieldset>
    </>}

    <Problem text={error} />
    {data && <p className="quiet" aria-live="polite">{
      data.found === 0 ? "Nothing matches. Clear a filter, or search for one word."
        : data.found > data.methods.length ? `${data.found} match. The first ${data.methods.length} are shown.`
          : `${data.found} ${data.found === 1 ? "method matches" : "methods match"}.`}</p>}

    <h2 className="sr-only">The methods that match</h2>
    <ul className="methodList" data-guide="methods.list">{data?.methods.map(m => <li key={m.id}>
      <button type="button" className="methodRow" aria-expanded={open === m.id}
        onClick={() => choose(open === m.id ? "" : m.id)}>
        <strong>{m.name}</strong><small>{m.simple}</small>
        <span className="chipRow">
          <span className="chip">{data.families[m.family]}</span>
          {m.attaches.map(p => <span key={p} className={"chip" + (TOUCHES_MODEL.includes(p) ? " strong" : "")}>{data.places[p]}</span>)}
          <span className="chip">{MATURITY[m.maturity]?.[0] ?? m.maturity}</span>
        </span>
      </button>
      {open === m.id && <Entry ident={m.id} onPick={choose} />}
    </li>)}</ul>

    {!reading && !error && data?.found === 0 &&
      <p className="quiet"><Boxes aria-hidden="true" /> Every method here is a description, not a part of the lab.</p>}
  </div>
}

/* One axis of the catalogue as pressable tiles, with how many methods sit under each. */
function Axis({ name, labels, count, value, pick, mark }: {
  name: keyof typeof AXES
  labels: Record<string, string>
  count?: Record<string, number>
  value: string
  pick: (v: string) => void
  mark?: (id: string) => boolean
}) {
  const { at, title, help } = AXES[name]
  return <fieldset className="axis" data-guide={at}>
    <legend>{title}<Tip title={title}>{help}</Tip></legend>
    <p className="quiet">{help}</p>
    <div className="row wrap">
      {Object.entries(labels).map(([id, label]) =>
        <button key={id} type="button" aria-pressed={value === id}
          className={"tile" + (value === id ? " selected" : "") + (mark?.(id) ? " strong" : "")}
          onClick={() => pick(value === id ? "" : id)}>
          <strong>{label}</strong>{count?.[id] !== undefined && <small>{count[id]}</small>}
        </button>)}
    </div>
  </fieldset>
}
