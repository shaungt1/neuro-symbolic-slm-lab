/* The second shelf of the Library: the reference book. Every described method, with filters that explain themselves.

   This is text to read. Nothing in it is built or proven in this lab, and the page says so. An entry that this lab can
   run leads to its card on the first shelf, and any other can be turned into a capability of the open experiment. */
import { useEffect, useMemo, useState, type ReactNode } from "react"
import { ArrowRight, Check, ChevronDown, FlaskConical, Search, X } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Switch } from "@/components/ui/switch"
import { Pick } from "./Pick"
import { About } from "./About"
import { Entry } from "./Explain"
import { Problem } from "./parts"
import { useLab } from "./session"
import { get, plural, say, send, type Method, type Methods as Catalogue, type View } from "./types"

const MATURITY: Record<string, [string, string]> = {
  established: ["In real use", "There are maintained tools, and it is used in real work outside this lab."],
  emerging: ["Early", "There is code you can use, but little real use yet. Expect to solve problems yourself."],
  research: ["Research only", "There are mostly papers, and often no maintained code. Plan time for building it."],
}
type Axis = "family" | "place" | "template" | "maturity"
type Filters = { find: string; here: boolean } & Record<Axis, string>
const EMPTY: Filters = { find: "", here: false, family: "", place: "", template: "", maturity: "" }
const AXES: { id: Axis; at: string; name: string; any: string; intro: string }[] = [
  { id: "family", at: "book.family", name: "What idea is behind it?", any: "Any idea", intro: "Methods with the same idea behind them solve a problem in the same spirit. Start here when you know the sort of thing you want, such as logic, knowledge or training." },
  { id: "place", at: "book.place", name: "What does it touch?", any: "Anything", intro: "A method either changes the model itself or works around it. What it touches decides how much work it is, and whether the change stays with the model when you move it to another program." },
  { id: "template", at: "book.template", name: "What does it do?", any: "Any task", intro: "Every method does one job. This tells you what kind of part you would have to build. The lab runs two of these jobs without any code of yours: adding text to the prompt, and measuring. For the others you get a file to start from." },
  { id: "maturity", at: "book.maturity", name: "How settled is it?", any: "Any stage", intro: "How much the method has been used outside research. It says nothing about whether it helps with your task: only your own test shows that." },
]

export function Book({ openCard }: { openCard: (id: string) => void }) {
  const { view, setView, go } = useLab(), key = view?.experiment.id
  const [filters, set] = useState<Filters>(EMPTY), [data, hold] = useState<Catalogue>(), [error, fail] = useState(""), [reading, setReading] = useState(true)
  const [open, choose] = useState(""), [most, more] = useState(40), [building, build] = useState<Method>(), [busy, setBusy] = useState(false), [wrong, setWrong] = useState("")
  const change = (part: Partial<Filters>) => { more(40); set(old => ({ ...old, ...part })) }
  const narrowed = useMemo(() => JSON.stringify(filters) !== JSON.stringify(EMPTY), [filters])
  useEffect(() => {
    let live = true
    const timer = setTimeout(() => {
      const q = new URLSearchParams({ limit: "600" })
      if (filters.find.trim()) q.set("find", filters.find.trim())
      if (filters.here) q.set("here", "true")
      for (const { id } of AXES) if (filters[id]) q.set(id, filters[id])
      get<Catalogue>("catalogue?" + q).then(d => { if (live) { hold(d); fail("") } }).catch(e => { if (live) fail(e instanceof Error ? e.message : "The reference book could not be read.") }).finally(() => { if (live) setReading(false) })
    }, 180)
    return () => { live = false; clearTimeout(timer) }
  }, [filters])

  const counts = data?.counts
  const values = (id: Axis): [string, string, string, number | undefined][] => id === "maturity" ? Object.entries(MATURITY).map(([k, [n, t]]) => [k, n, t, counts?.by_maturity?.[k]])
    : Object.entries((id === "family" ? data?.families : id === "place" ? data?.places : data?.shapes) ?? {}).map(([k, n]) => [k, n, data?.texts?.[id]?.[k] ?? "", (id === "family" ? counts?.by_family : id === "place" ? counts?.by_place : counts?.by_template)?.[k]])
  const inside = (m: Method) => m.attaches.some(p => data?.inside?.includes(p))
  async function make(m: Method) {
    setBusy(true); setWrong("")
    try { setView(await send<View>("POST", `experiments/${key}/designs`, { source: m.id })); build(undefined); go("Experiment", "capabilities") } catch (e) { setWrong(say(e)) } finally { setBusy(false) }
  }
  const choice = (id: Axis, at: string, values_: [string, string, string, number | undefined][], name: string, any: string, intro: string): ReactNode => <div key={id} className="field" data-guide={at}><span className="row"><label htmlFor={"book-" + id}>{name}</label><About title={name} intro={intro} parts={values_.map(([, n, text, c]) => ({ name: n + (c === undefined ? "" : ` (${c})`), text }))} /></span>
    <Pick id={"book-" + id} value={filters[id]} onChange={e => change({ [id]: e.target.value })}><option value="">{any}</option>{values_.map(([k, n, , c]) => <option key={k} value={k}>{n}{c === undefined ? "" : ` (${c})`}</option>)}</Pick></div>

  return <><div className="row"><h2>Look up a method</h2><About title="The reference book" intro="A book about methods that can be added to a language model, collected from papers and documentation."
      parts={[{ name: "What you find in an entry", text: "What the method is, how it works, what it needs and produces, an example, what it costs, how it gets into real use, and when you should not use it." },
        { name: "Who wrote it", text: "An AI collected it from papers and documentation, and the sources are named in every entry. No expert has reviewed it yet. The examples and their numbers are invented to explain the idea. They are not results." },
        { name: "How to use one", text: "If the entry says Runs in this lab, open its card and use it from there. Otherwise press Build it in your experiment. That makes a capability that belongs to your experiment only, with the description and the settings filled in." },
        { name: "Neuro-symbolic or not", text: counts ? `${counts.neuro_symbolic} entries are neuro-symbolic: they join the model with something exact, such as rules, a graph or a solver. ${counts.universal} are general methods that help any model, and ${counts.optimizations} make a model smaller or faster.` : "Each entry says which kind it is." }]} /></div>
    <p>{counts ? `${counts.total} methods are explained here: ${counts.neuro_symbolic} neuro-symbolic, ${counts.universal} general and ${counts.optimizations} that make a model smaller or faster. ${counts.on_the_model} of the neuro-symbolic ones change the model itself.` : reading ? "Opening the reference book…" : ""}</p>
    <p className="notice">This is text to read, not a list of things that are switched on. It was researched by AI and has not been reviewed by a person in this field. The examples are invented.</p>
    <div className="narrow book"><div className="field wide" data-guide="book.find"><label htmlFor="book-find">Search</label><div className="row searchBox"><Search aria-hidden /><Input id="book-find" aria-label="Search every method" value={filters.find} onChange={e => change({ find: e.target.value })} placeholder="One or two words, for example: rules, graph, verify, smaller" />{filters.find && <button type="button" className="tip" aria-label="Clear the search" title="Clear the search" onClick={() => change({ find: "" })}><X /></button>}</div></div>
      {data && AXES.map(a => choice(a.id, a.at, values(a.id), a.name, a.any, a.intro))}</div>
    <div className="row wrap spread"><label className="row toggle" data-guide="book.here"><Switch checked={filters.here} onCheckedChange={v => change({ here: v })} />Only what already runs in this lab</label>{narrowed && <Button size="sm" variant="ghost" onClick={() => change(EMPTY)}><X />Clear the filters</Button>}</div>
    <Problem text={error} />
    {data && <p className="quiet" role="status">{data.found === 0 ? "Nothing matches. Clear a filter, or search for one word." : `${plural(data.found, "method")} ${data.found === 1 ? "matches" : "match"}${narrowed ? " your choice" : ""}. Press one to read it.`}</p>}
    <ul className="methodList book" data-guide="book.list">{data?.methods.slice(0, most).map(m => { const mine = data.here?.[m.id] ?? [], shown = open === m.id; return <li key={m.id} className={shown ? "open" : ""}>
      <button type="button" className="methodRow" aria-expanded={shown} onClick={() => choose(shown ? "" : m.id)}><span className="row spread"><strong>{m.name}</strong><ChevronDown aria-hidden /></span><small>{m.simple}</small>
        <span className="chipRow">{mine.length > 0 && <span className="chip on"><Check aria-hidden />Runs in this lab</span>}<span className="chip">{data.families[m.family]}</span><span className="chip">{data.shapes?.[m.template] ?? m.template}</span><span className="chip">{m.template === "measure" ? "Only measures" : inside(m) ? "Changes the model itself" : "Works around the model"}</span><span className="chip">{MATURITY[m.maturity]?.[0] ?? m.maturity}</span></span></button>
      {shown && <div className="bookEntry"><div className="row wrap">{mine.map(c => <Button key={c.id} size="sm" onClick={() => openCard(c.id)}>Use it: open the card {c.name}<ArrowRight /></Button>)}{key ? <Button size="sm" variant={mine.length ? "ghost" : "default"} onClick={() => { setWrong(""); build(m) }}><FlaskConical />Build it in {key}</Button> : !mine.length && <p className="small">Open an experiment to build this method in it.</p>}</div><Entry ident={m.id} onPick={id => { choose(id); if (!data.methods.slice(0, most).some(x => x.id === id)) change({ ...EMPTY, find: data.methods.find(x => x.id === id)?.name ?? id.replaceAll("-", " ") }) }} /></div>}
    </li> })}</ul>
    {data && data.methods.length > most && <div><Button variant="secondary" onClick={() => more(most + 60)}>Show more. {data.methods.length - most} are left</Button></div>}
    {building && <Dialog open onOpenChange={v => !v && !busy && build(undefined)}><DialogContent className="sm:max-w-xl"><DialogTitle>Build {building.name} in {key}?</DialogTitle><DialogDescription>This makes a capability that belongs to {view!.experiment.name} only. No other experiment sees it.</DialogDescription>
      <dl className="aboutParts"><div><dt>What happens now</dt><dd>The description, the settings and the list of files it needs are copied from the book into your experiment. No model is changed, and nothing is switched on.</dd></div>
        <div><dt>What is left to do</dt><dd>{building.template === "context-provider" || building.template === "measure" ? "You choose its files and settings on the Capabilities tab. The lab runs this kind without any code." : "You choose its files and settings on the Capabilities tab. This kind also needs some code: the tab can write a starter file, with your settings and files already connected, in which the method itself has to be written."}</dd></div>
        <div><dt>If you change your mind</dt><dd>You can remove it on the same tab.</dd></div></dl><Problem text={wrong} />
      <div className="row spread"><Button variant="secondary" disabled={busy} onClick={() => build(undefined)}>Cancel</Button><Button disabled={busy} onClick={() => make(building)}><FlaskConical />{busy ? "Building…" : "Build it"}</Button></div></DialogContent></Dialog>}
  </>
}
