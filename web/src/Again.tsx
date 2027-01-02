/* Setting one experiment up the way another one is.

   The owner asked that everything written into an experiment be usable again in the next one: pick
   it, rename it, change it, use it as often as needed. A capability already travelled, through the
   pool. Nothing else did, so setting up the next experiment meant typing its scorecard, its
   constraints and the shape of its stages again, and getting them slightly different.

   What this does and does not carry is the lab's decision, not the page's: the design travels and
   nothing measured does. The page says so in the same words the lab uses, and shows each part with
   what it would bring, so nobody has to find out by pressing it. */
import { useEffect, useState } from "react"
import { Copy, LoaderCircle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Label, Problem, Tip } from "./parts"
import { Pick } from "./Pick"
import { get, plural, say, send, type View } from "./types"

type Part = { id: string; name: string; what: string }
type Offer = { parts: Part[]; experiments: { id: string; name: string; status: string; has: string[] }[] }

export function SetUpAgain({ into, close, done }: { into?: View; close: () => void; done: (v: View) => void }) {
  const [offer, setOffer] = useState<Offer>(), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  const [from, setFrom] = useState(""), [name, setName] = useState(""), [want, setWant] = useState<string[]>([])
  useEffect(() => { get<Offer>("reuse").then(setOffer).catch(e => setError(say(e))) }, [])

  /* Only experiments that are not the one being filled, and only those that hold something. */
  const sources = (offer?.experiments ?? []).filter(e => e.id !== into?.experiment.id)
  const source = sources.find(e => e.id === from)
  const has = (id: string) => !!source?.has.includes(id)
  const flip = (id: string) => setWant(want.includes(id) ? want.filter(x => x !== id) : [...want, id])
  const chosen = want.filter(has)

  async function go() {
    setBusy(true); setError("")
    try {
      const made = into
        ? await send<View>("POST", `experiments/${into.experiment.id}/from`, { source: from, parts: chosen })
        : await send<View>("POST", "experiments/from", { name: name.trim(), source: from, parts: chosen })
      done(made); close()
    } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }

  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-3xl">
    <DialogTitle>{into ? "Bring part of another experiment into this one" : "Set up an experiment the way another one is"}</DialogTitle>
    <DialogDescription>Choose which experiment to take the design from, and which parts of it to bring.</DialogDescription>

    {!into && <Label text="Name of the new experiment"><Input value={name} maxLength={120} placeholder="The same question, on a smaller model" onChange={e => setName(e.target.value)} /></Label>}
    <Label text="Take the design from" tip="Only experiments that hold something worth copying are listed. Nothing in the other experiment is changed.">
      <Pick aria-label="Take the design from" value={from} onChange={e => { setFrom(e.target.value); setWant([]) }}>
        <option value="">Choose an experiment…</option>
        {sources.map(e => <option key={e.id} value={e.id}>{e.id}: {e.name} ({plural(e.has.length, "part")})</option>)}
      </Pick></Label>
    {!sources.length && offer && <p className="note">No other experiment holds anything to copy yet. Set one up first, and the next one can start from it.</p>}

    {/* Shown before a source is chosen as well as after. What can travel is worth knowing while
        you are deciding which experiment to take from, and an empty dialog answers nothing. */}
    <div>
      <div className="row spread wrap"><h4>What to bring<Tip title="What travels and what does not">
        <p><strong>The design travels.</strong> What is measured, what the experiment has to work inside, what it is giving up, how answers are marked, and the stages as shapes: their names, what each is for, and what is done to the model.</p>
        <p><strong>Nothing measured travels.</strong> No result, no model, no file, no note, no attempt. A copied stage starts empty, because its result belongs to the other experiment&rsquo;s model and the other experiment&rsquo;s questions, and carrying a number over would mean publishing one that was never measured here.</p>
        <p>Everything brought over is then ordinary content of this experiment: rename it, change it or remove it like anything else.</p></Tip></h4>
        {source && <Button size="sm" variant="ghost" onClick={() => setWant(want.length ? [] : source.has)}>{want.length ? "None of it" : "All of it"}</Button>}</div>
      {!source && <p className="quiet">Choose an experiment above and these become choosable, with anything it does not hold greyed out.</p>}
      <div className="flAttaches">{(offer?.parts ?? []).map(p => <label className={"row flAttach" + (source && has(p.id) ? "" : " muted")} key={p.id}>
        <Checkbox aria-label={p.name} checked={want.includes(p.id)} disabled={!source || !has(p.id)} onCheckedChange={() => flip(p.id)} />
        <span><strong>{p.name}</strong><small>{p.what}</small>{source && !has(p.id) && <small className="note">{source.name} has none.</small>}</span></label>)}</div>
    </div>

    {into && chosen.length > 0 && <p className="notice">What is brought over is added to what this experiment already has. Nothing written here is replaced, so a line that ends up there twice is yours to remove.</p>}
    <Problem text={error} />
    <div className="row"><Button disabled={busy || !from || !chosen.length || (!into && !name.trim())} onClick={go}>
      {busy ? <LoaderCircle className="spin" /> : <Copy />}{into ? `Bring ${plural(chosen.length, "part")} over` : "Set it up"}</Button>
      <Button variant="secondary" onClick={close}>Cancel</Button>
      {chosen.length > 0 && <small>{chosen.map(id => offer?.parts.find(p => p.id === id)?.name).join(", ")}</small>}</div>
  </DialogContent></Dialog>
}

/* The same offer, said on the experiment's own page: what another experiment could lend it. */
export function BringItOver({ view, done }: { view: View; done: (v: View) => void }) {
  const [open, show] = useState(false)
  return <>
    <Button size="sm" variant="secondary" onClick={() => show(true)}><Copy />Bring a design from another experiment</Button>
    {open && <SetUpAgain into={view} close={() => show(false)} done={done} />}
  </>
}
