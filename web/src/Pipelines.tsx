/* Pipelines: one model at the top, and four pages that all work on it. Set up, Running work, Model versions, How it works. */
import { useEffect, useState } from "react"
import { GitBranch, Hammer, ListChecks, BookOpen, Layers3, MessageSquare } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Pick } from "./Pick"
import { useManual, type Values } from "./manual"
import { HowItWorks } from "./PipelineManual"
import { Setup, type Draft } from "./PipelineSetup"
import { Work } from "./PipelineWork"
import { Versions } from "./Versions"
import { Label, Problem } from "./parts"
import { useLab, usePoll } from "./session"
import { get, live, modelsOf, plain, precision, say, size, type Job, type View } from "./types"
export { Control } from "./Control"

type Place = { tab: string; model?: string; draft: Draft }
const PAGES = [["setup", "Set up", Hammer], ["work", "Running work", ListChecks], ["versions", "Model versions", GitBranch], ["manual", "How it works", BookOpen]] as const
/* Kept for this browser tab, so that a refresh or a visit to another page loses nothing. */
const read = (key: string): Place => { try { return { tab: "setup", draft: { values: {}, step: 0 }, ...JSON.parse(sessionStorage.getItem("lab.pipelines." + key) ?? "{}") } } catch { return { tab: "setup", draft: { values: {}, step: 0 } } } }
const asked = (pipeline: string, { model, ...values }: Values): Place => ({ tab: "setup", model: model as string | undefined, draft: { id: pipeline, values, step: 1 } })
let taken: unknown  // What another page asked for is used once. After that, your own changes count.

export function Pipelines() {
  const { catalog, models, settings, view: v, setView, prefill, go, visualize, update, refresh: refreshLab } = useLab(), view = v!, key = view.experiment.id
  const [place, setPlace] = useState<Place>(() => prefill && prefill !== taken ? asked(prefill.pipeline, prefill.values) : read(key))
  const [jobs, setJobs] = useState<Job[]>([]), [trouble, setTrouble] = useState(""), [said, tell] = useState("")
  const { manual, problem, known, waiting } = useManual(catalog)
  const refresh = () => { get<Job[]>("jobs?experiment=" + key).then(j => { setJobs(Array.isArray(j) ? j.filter(x => x.pipeline !== "benchmark") : []); setTrouble("") }).catch(e => setTrouble("The list of work could not be read. " + say(e))) }
  usePoll(refresh, 3000, [key], ["jobs"])
  const active = jobs.filter(j => live(j.status)).length
  useEffect(() => { refreshLab(); get<View>("experiments/" + key).then(setView).catch(e => setTrouble(say(e))) }, [active])
  useEffect(() => { if (prefill && prefill !== taken) { taken = prefill; setPlace(old => { const next = asked(prefill.pipeline, prefill.values); return { ...next, model: next.model ?? old.model } }) } }, [prefill])
  useEffect(() => { try { sessionStorage.setItem("lab.pipelines." + key, JSON.stringify(place)) } catch { /* Only the place is lost. */ } }, [place, key])
  const show = (tab: string) => { tell(""); setPlace(old => ({ ...old, tab })) }

  /* One model for the whole page. A model that was asked for but is not here is never replaced in silence, because the work
     would then run on the wrong one. */
  const ready = modelsOf(view, models).filter(m => m.ready), model = place.model ? ready.find(m => m.id === place.model) : [settings.targets[0]?.model, ...ready.map(m => m.id)].map(x => ready.find(m => m.id === x)).find(Boolean)
  const workOn = (id: string) => { const m = ready.find(x => x.id === id); setPlace(old => ({ tab: "setup", model: id, draft: { ...old.draft, values: { ...old.draft.values, adapter: undefined, out: undefined, optimizations: undefined } } })); tell(`You are now working on ${m?.name ?? id}.`) }
  if (!catalog || waiting) return <div className="page"><h1>Pipelines</h1>{trouble ? <><Problem text={trouble} /><div><Button variant="secondary" onClick={() => { refreshLab(); refresh() }}>Try again</Button></div></> : <p role="status">Reading the pipelines…</p>}</div>
  const from = model && models.find(m => m.id === model.parent)
  return <div className="page wide"><h1>Pipelines</h1><p>Change a model of {view.experiment.name}: make it smaller, teach it something, combine it with another, or check it. You choose what to do and press Start. The result is always a new model in this experiment, and the one you started from stays as it is.</p>
    {!ready.length ? <section className="panelTop"><h2>This experiment has no model on this computer yet</h2><p>A pipeline needs a model to work on. Download one, or add a folder you already have.</p><div><Button onClick={() => go("Models", "get")}>Get a model</Button></div></section> :
      <section className="panelTop plModel"><Label text="Model you are working on"><Pick aria-label="Model you are working on" value={model?.id ?? ""} onChange={e => workOn(e.target.value)}>{!model && <option value="">Choose…</option>}{ready.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</Pick></Label>
        {model ? <p className="small"><b>{model.original ? "Original, never changed" : "Made here" + (from ? " from " + from.name : "")}</b>. {size(model.bytes)}, {model.fixed ? "stored as " + (model.quant ?? precision(model.fixed)) : "stored with 16 bits"}{model.layers != null && `, ${model.layers} layers`}. Everything you set up on this page uses this model.</p> : <Problem text={`${place.model} is not a model of this experiment. Choose one.`} />}
        {model && <div className="row wrap">{model.readable && <Button size="sm" variant="secondary" onClick={() => visualize(model.id)}><Layers3 />Look inside it</Button>}{model.can.includes("chat") && <Button size="sm" variant="secondary" onClick={() => { update({ targets: [plain(model)] }); go("Chat") }}><MessageSquare />Ask it something</Button>}</div>}</section>}
    {said && <p className="complete" role="status">{said}</p>}<Problem text={trouble} />
    <Tabs value={place.tab} onValueChange={show} className="tabbed plPages"><TabsList aria-label="Parts of this page">{PAGES.map(([id, name, Icon]) => <TabsTrigger key={id} value={id}><Icon />{name}{id === "work" && active > 0 && <b className="plCount">{active}<span className="sr-only"> active</span></b>}</TabsTrigger>)}</TabsList>
      <TabsContent value="setup">{ready.length > 0 && <Setup key={key} view={view} manual={manual} model={model} draft={place.draft} put={draft => setPlace(old => ({ ...old, draft }))} started={n => { refresh(); setPlace(old => ({ ...old, tab: "work" })); tell(n > 1 ? `${n} runs were added. You can follow them here.` : "Your work was added. You can follow it here.") }} />}</TabsContent>
      <TabsContent value="work"><Work jobs={jobs} manual={manual} refresh={refresh} workOn={workOn} setUp={() => show("setup")} /></TabsContent>
      <TabsContent value="versions"><Versions view={view} manual={manual} current={model?.id} workOn={workOn} /></TabsContent>
      <TabsContent value="manual"><HowItWorks manual={manual} problem={problem} known={known} /></TabsContent></Tabs></div>
}
