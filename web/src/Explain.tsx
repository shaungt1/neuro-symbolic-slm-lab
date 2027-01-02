/* The information icon and what it opens: the full description of one method, from the catalogue.
   The catalogue is reference text. Nothing in it is built or proven in this lab, and the dialog says so. */
import { useEffect, useState } from "react"
import { Info, Search } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Pick } from "./Pick"
import { Where } from "./About"
import { Problem } from "./parts"
import { get, type Method, type MethodEntry, type Methods } from "./types"

const PLAIN: Record<string, string> = {
  established: "Established: maintained tools and real use outside this lab",
  emerging: "Emerging: usable code, little use in production",
  research: "Research: mostly papers, often no maintained code",
}

export function Entry({ ident, onPick }: { ident: string; onPick?: (id: string) => void }) {
  const [entry, set] = useState<MethodEntry>()
  const [error, fail] = useState("")
  useEffect(() => {
    let live = true
    set(undefined); fail("")
    get<MethodEntry>("catalogue/" + ident)
      .then(e => live && set(e))
      .catch(e => live && fail(e instanceof Error ? e.message : "This method could not be read."))
    return () => { live = false }
  }, [ident])

  if (error) return <Problem text={error} />
  if (!entry) return <p className="quiet">Reading the catalogue...</p>
  const rows: [string, string][] = [
    ["What it is", entry.what], ["How it works", entry.how], ["What it needs", entry.needs],
    ["What it produces", entry.gives], ["Why it helps", entry.why], ["Example", entry.example],
    ["Cost", entry.cost], ["To production", entry.ships], ["When not to use it", entry.limits],
  ]
  return <div className="explain">
    <p className="simple">{entry.simple}</p>
    <div className="chipRow">
      <span className="chip">{entry.family_name}</span>
      <span className="chip">Acts on {entry.place_names.join(", ")}</span>
      <span className="chip">{entry.shape_name ?? entry.template}</span>
      <span className="chip" title={PLAIN[entry.maturity]}>{PLAIN[entry.maturity] ?? entry.maturity}</span>
    </div>
    <Where places={entry.attaches} />
    <dl>{rows.map(([name, text]) => <div key={name}><dt>{name}</dt><dd>{text}</dd></div>)}</dl>
    <dl><div><dt>How to customize it</dt><dd><ul>{entry.customize.map(c => <li key={c}>{c}</li>)}</ul></dd></div></dl>
    {entry.related.length > 0 && <p className="quiet">Related:{" "}
      {entry.related.map((r, i) => <span key={r.id}>{i > 0 && ", "}
        {onPick ? <button type="button" className="linkish" onClick={() => onPick(r.id)}>{r.name}</button> : r.name}
      </span>)}</p>}
    <p className="quiet">Sources: {entry.sources.map((s, i) => <span key={s.url}>{i > 0 && " · "}
      <a href={s.url} target="_blank" rel="noreferrer noopener">{s.title}</a></span>)}</p>
    <p className="warn">Reference text, researched by AI from papers and documentation and not reviewed by a
      person in this field. The example and its numbers are invented. Nothing here has been proven in this lab.</p>
  </div>
}

/* The icon that sits beside a capability, an optimization or a method name. */
export function Explain({ ident, name }: { ident: string; name?: string }) {
  const [open, set] = useState(false)
  const [shown, show] = useState(ident)
  useEffect(() => { if (open) show(ident) }, [open, ident])
  return <>
    <button type="button" className="tip" aria-label={"What is " + (name ?? ident) + "?"}
      title={"What is " + (name ?? ident) + "?"} onClick={e => { e.stopPropagation(); e.preventDefault(); set(true) }}>
      <Info />
    </button>
    {open && <Dialog open onOpenChange={v => !v && set(false)}>
      <DialogContent className="reader sm:max-w-3xl">
        <DialogTitle>{name ?? ident}</DialogTitle>
        <DialogDescription>What this method is, what it needs and when not to use it.</DialogDescription>
        <Entry ident={shown} onPick={show} />
      </DialogContent>
    </Dialog>}
  </>
}

/* The whole catalogue, searchable. Opened from Help, from the Library and from any list of capabilities. */
/* With `onPick`, each method gains a button that turns it into a capability of one experiment.
   Without it the browser is what it has always been: reference text that claims nothing. */
export function MethodBrowser({ close, start = "", onPick }: { close: () => void; start?: string; onPick?: (id: string) => void }) {
  const [words, write] = useState(start)
  const [family, setFamily] = useState("")
  const [data, set] = useState<Methods>()
  const [error, fail] = useState("")
  const [chosen, choose] = useState("")

  useEffect(() => {
    let live = true
    const t = setTimeout(() => {
      const q = new URLSearchParams({ limit: "60" })
      if (words.trim()) q.set("find", words.trim())
      if (family) q.set("family", family)
      get<Methods>("catalogue?" + q)
        .then(d => live && (set(d), fail("")))
        .catch(e => live && fail(e instanceof Error ? e.message : "The catalogue could not be read."))
    }, 200)
    return () => { live = false; clearTimeout(t) }
  }, [words, family])

  const counts = data?.counts
  return <Dialog open onOpenChange={v => !v && close()}>
    <DialogContent className="reader sm:max-w-4xl">
      <DialogTitle>Methods that can be added to a model</DialogTitle>
      <DialogDescription>{counts
        ? `${counts.total} described methods: ${counts.neuro_symbolic} neuro-symbolic, ${counts.universal} universal and ${counts.optimizations} optimizations.` +
          (onPick ? " Use one to start a capability of this experiment, with its properties filled in."
                  : " Reference only, none of them is built here.")
        : "Reading the catalogue..."}</DialogDescription>
      <div className="row wrap findRow">
        <label className="row find"><Search aria-hidden="true" />
          <Input value={words} onChange={e => write(e.target.value)} aria-label="Search the methods"
            placeholder="Search, for example: rules, graph, proof, quantize" />
        </label>
        <Pick value={family} onChange={e => setFamily(e.target.value)} aria-label="Family">
          <option value="">Every family</option>
          {data && Object.entries(data.families).map(([id, label]) => <option key={id} value={id}>{label}</option>)}
        </Pick>
      </div>
      <Problem text={error} />
      {data && <p className="quiet">{data.found === 0 ? "Nothing matches. Try one word, or another family."
        : data.found > data.methods.length ? `${data.found} match. The first ${data.methods.length} are shown.`
        : `${data.found} match.`}</p>}
      <ul className="methodList">{data?.methods.map(m => <li key={m.id}>
        <button type="button" className="methodRow" aria-expanded={chosen === m.id}
          onClick={() => choose(chosen === m.id ? "" : m.id)}>
          <strong>{m.name}</strong><small>{m.simple}</small>
          <span className="chip">{data.families[m.family]}</span>
        </button>
        {onPick && <Button size="xs" onClick={() => onPick(m.id)}>Use this one</Button>}
        {chosen === m.id && <Entry ident={m.id} onPick={choose} />}
      </li>)}</ul>
      <div className="row spread">
        <small className="quiet">{onPick
          ? "What you add belongs to this experiment alone, and you adjust it afterwards."
          : "A method here is a description. What this lab can run is on the Library page."}</small>
        <Button variant="secondary" onClick={close}>Close</Button>
      </div>
    </DialogContent>
  </Dialog>
}

/* Beside a capability, an optimization or a card: look this name up in the catalogue.
   It searches by name instead of claiming that the lab's part and the described method are the same thing. */
export function Lookup({ name, label }: { name: string; label?: string }) {
  const [open, set] = useState(false)
  return <>
    <button type="button" className="tip" aria-label={"Look up " + name + " in the catalogue of methods"}
      title={"Look up " + name + " in the catalogue of methods"}
      onClick={e => { e.stopPropagation(); e.preventDefault(); set(true) }}><Info />{label}</button>
    {open && <MethodBrowser start={name} close={() => set(false)} />}
  </>
}

export type { Method }
