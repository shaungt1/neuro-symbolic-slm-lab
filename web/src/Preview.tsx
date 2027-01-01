/* What the capabilities really do to a question. No model is used and nothing is scored: the Tests page does that. */
import { useEffect, useState } from "react"
import { AlertTriangle, ArrowLeft, ArrowRight, CheckCircle2, Info, LoaderCircle } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Label, Problem } from "./parts"
import { useLab } from "./session"
import { enc, get, plural, say, type Trial, type View } from "./types"
import { Pick } from "./Pick"

const icons = { ok: CheckCircle2, note: Info, problem: AlertTriangle }
const words = { ok: "Works", note: "Look at this", problem: "Broken" }
const Talk = ({ turns }: { turns: Trial["sent"] }) => <>{turns.map((t, i) => <div className="codeBlock" key={i}><small>{t.role === "assistant" ? "The model said earlier" : t.role === "system" ? "Instructions" : "Sent to the model"}</small><pre>{t.content}</pre></div>)}</>

/* With `only` it is about one capability. The questions stay the same, and the others are left out of the list. */
export function Preview({ view, only }: { view: View; only?: string }) {
  const { models } = useLab(), sets = view.experiment.resources.filter(r => r.kind === "questions" && r.split !== "test")
  const [set, choose] = useState(sets[0]?.id ?? ""), [n, go] = useState(0), [t, take] = useState<Trial>(), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  useEffect(() => {
    if (!set) return
    let on = true
    setBusy(true); setError("")
    get<Trial>(`experiments/${view.experiment.id}/trial/${enc(set)}?number=${n}`).then(x => { if (on) take(x) }).catch(e => { if (on) setError(say(e)) }).finally(() => { if (on) setBusy(false) })
    return () => { on = false }
  }, [set, n, view.experiment.updated])
  return <div className="stack"><p className="notice"><b>No model runs here.</b> The programs of the capabilities run on your practice questions, on this computer. {t && <>The data is <b>{t.data ?? sets.find(s => s.id === set)?.name}</b>.{!!t.models?.length && <> A test would ask {t.models.map(m => models.find(x => x.id === m)?.name ?? m).join(", ")}.</>} </>}To measure how much a capability helps a model, run a stage with it.</p>
    <Label text="Practice questions"><Pick value={set} onChange={e => { choose(e.target.value); go(0) }}>{sets.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</Pick></Label><Problem text={error} />
    {!t && busy && <p role="status"><LoaderCircle className="spin stInline" /> Putting the questions together…</p>}
    {t && <><h4>{only ? "What it does" : "What each capability does"}, over all {plural(t.questions, "question")}</h4>
      {t.capabilities.filter(c => !only || c.id === only).map(c => { const Icon = icons[c.verdict[0]]; return <div className={"finding " + c.verdict[0]} key={c.id}><Icon aria-hidden /><div><strong>{c.name}: {words[c.verdict[0]]}</strong><p>{c.verdict[1]}</p>{c.alone && c.alone.of > 0 && <p><b>Its own part is right in {c.alone.hits} of {c.alone.of}.</b> {c.alone.text}.</p>}
        {c.card?.about && <p className="quiet">Runs on <code>{c.card.about.provider.name}</code>{c.card.about.provider.file && <> in <code>{c.card.about.provider.file}</code></>}{c.card.files.length ? <>, and reads {c.card.files.map(f => f.name).join(", ")}</> : ""}.</p>}{c.fault && <code>{c.fault}</code>}{c.adds && <details><summary>What it adds to the question below</summary><pre>{c.adds}</pre></details>}</div></div> })}
      {t.idle.filter(c => !only || c.id === only).map(c => <div className="finding note" key={c.id}><Info aria-hidden /><div><strong>{view.experiment.capabilities.find(x => x.id === c.id)?.name ?? c.id}: Not ready</strong><p>{c.why.join("; ")}</p></div></div>)}
      {!t.instructions && <div className="finding note"><Info aria-hidden /><div><strong>The model gets no instructions</strong><p>Nothing tells it what its task is or how to answer. Write the instructions on the Overview, under Asking and marking.</p></div></div>}
      {only && <p className="quiet">Below is the whole question, with every capability of this experiment. Open the line above to see only what this one adds.</p>}
      <div className="row spread wrap"><h4>Question {t.number + 1} of {t.questions}</h4><div className="row"><Button size="sm" variant="secondary" disabled={busy || !t.number} onClick={() => go(t.number - 1)}><ArrowLeft />Previous</Button><Button size="sm" variant="secondary" disabled={busy || t.number >= t.questions - 1} onClick={() => go(t.number + 1)}>Next<ArrowRight /></Button></div></div>
      <div className="stBeside"><div><h4>Without capabilities</h4><p className="quiet">What the model is asked when nothing is added.</p><Talk turns={t.alone} /></div><div><h4>With all capabilities</h4><p className="quiet">The same question with everything this experiment adds.</p><Talk turns={t.sent} /></div></div>
      {t.answer && <details><summary>The right answer</summary><pre>{t.answer}</pre></details>}</>}</div>
}
