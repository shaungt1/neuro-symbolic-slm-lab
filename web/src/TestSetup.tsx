/* "Set up" of Tests: from a question you have ("did my change help?") to tests in the queue, in four steps. */
import { useEffect, useRef, useState, type ReactNode } from "react"
import { ArrowLeft, ArrowRight, BookOpen, CheckCircle2, Circle, CircleAlert, Eye, Info, OctagonX, Play, Plus, Trash2 } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { RadioGroup, RadioGroupItem } from "@/components/ui/radio-group"
import { Pick } from "./Pick"
import { Markdown } from "./Markdown"
import { terminal } from "./design"
import { CopyButton, Label, Problem, Tip } from "./parts"
import { BringIn } from "./Scoring"
import { useLab } from "./session"
import { GoalPicture } from "./TestPictures"
import { blank, differs, pair, pick, planned, testable, fits, type Draft, type Goal, type Guide, type Pick as Choice, type Questions, type Values } from "./testing"
import { enc, get, modelsOf, plural, precision, purposeOf, say, send, size, type Model, type View } from "./types"

type Look = { stop: string | null; checks: { state: "ok" | "note" | "stop"; title: string; text: string }[]; commands: string[][] }
const STEPS = ["What you want to know", "Models", "Questions", "Check and start"]
const signs = { ok: ["Good", CheckCircle2], note: ["Note", CircleAlert], stop: ["Stop", OctagonX] } as const
const PURPOSES: Record<string, string> = {
  development: "For use while you build. You may run these as often as you like.",
  test: "Kept back until the end. Starting it locks what the experiment measures and how it marks answers. Run it once, when you have finished building.",
  demo: "A few questions that show how something works. They prove nothing.",
}
const LOADING: Record<string, string> = {
  bf16: "The model as it is stored, with 16 bits for each number. The most exact, and it needs the most graphics memory.",
  int8: "The numbers are rounded to 8 bits while the model loads. About half the memory. The file does not change.",
  nf4: "The numbers are rounded to 4 bits while the model loads. About a quarter of the memory, and answers may get a little worse. The file does not change.",
}

/* One model and how it is used. Every choice says what it does. */
function Choose({ name, view, models, value, set, drop }: { name: string; view: View; models: Model[]; value: Choice; set: (p: Choice) => void; drop?: () => void }) {
  const m = models.find(x => x.id === value.model), adapters = (m?.adapters ?? []).filter(a => view.adapters.includes(a))
  return <div className="tsPick"><div className="row spread"><h3 className="h4">{name}</h3>{drop && <Button size="icon-xs" variant="ghost" title={"Remove " + name} aria-label={"Remove " + name} onClick={drop}><Trash2 /></Button>}</div>
    <div className="plSettings"><div className="plSetting"><Label text="Model"><Pick aria-label={name + ": model"} value={value.model} onChange={e => set(pick(models.find(x => x.id === e.target.value)))}><option value="">Choose…</option>{models.map(x => <option key={x.id} value={x.id}>{x.name}</option>)}</Pick></Label>
      {m && <p className="small">{m.original ? "An original model" : "Made here" + (m.parent ? ` from ${models.find(x => x.id === m.parent)?.name ?? m.parent}` : "")}, {size(m.bytes)}.</p>}</div>
      {m && !m.fixed && <div className="plSetting"><Label text="How it is loaded"><Pick aria-label={name + ": how it is loaded"} value={value.precision} onChange={e => set({ ...value, precision: e.target.value })}><option value="bf16">Full size (16 bits)</option><option value="int8">Rounded to 8 bits</option><option value="nf4">Rounded to 4 bits (NF4)</option></Pick></Label><p className="small">{LOADING[value.precision]}</p></div>}
      {m?.fixed && <div className="plSetting"><p className="small">This model is already stored as {m.quant ?? precision(m.fixed)}, so there is nothing to choose about loading.</p></div>}
      {adapters.length > 0 && <div className="plSetting"><Label text="Add-on"><Pick aria-label={name + ": add-on"} value={value.adapter ?? ""} onChange={e => set({ ...value, adapter: e.target.value || null })}><option value="">None, the model alone</option>{adapters.map(a => <option key={a}>{a}</option>)}</Pick></Label><p className="small">An add-on is a small file with trained changes that is used together with the model.</p></div>}</div></div>
}

/* What exactly will be asked. A final test keeps its questions closed. */
function Peek({ view, id, guide, close }: { view: View; id: string; guide: Guide; close: () => void }) {
  const [q, set] = useState<Questions>(), [error, setError] = useState(""), name = view.sets.find(s => s.id === id)?.name ?? id
  useEffect(() => { get<Questions>(`experiments/${view.experiment.id}/questions/${enc(id)}`).then(set).catch(e => setError(say(e))) }, [id])
  const how = guide.marks.find(m => m.id === q?.scoring)
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>{name}</DialogTitle><DialogDescription>What the model will be asked, and how its answers are marked.</DialogDescription><Problem text={error} />
    {!q ? !error && <p role="status">Reading the questions…</p> : <div className="stack"><p><b>{plural(q.count, "question")}</b>, {purposeOf(q.split).toLowerCase()}. {q.draft ? "Nobody has confirmed the right answers yet." : "The right answers are confirmed."}</p>
      <h3 className="h4">How an answer is marked</h3>{how ? <p><b>{how.name}.</b> {how.what} {how.example}</p> : <p>{q.scoring ? `The way of marking is called ${q.scoring}.` : "This experiment marks the answers with its own program."}</p>}{q.labels.length > 0 && <p>Allowed answers: {q.labels.join(", ")}.</p>}
      {q.instructions && <><h3 className="h4">What every question starts with</h3><pre>{q.instructions}</pre></>}
      {q.hidden ? <p className="notice">This is a final test, so its questions stay closed. If you read them while you build, you would adjust your work to them, and the result would prove nothing.</p> :
        <><h3 className="h4">{q.count > q.questions.length ? `The first ${q.questions.length} questions` : "The questions"}</h3><ol className="tsPeek">{q.questions.map(x => <li key={x.id}><p>{x.prompt}</p><p className="small"><b>Right answer:</b> {x.expected ?? "none is stored, so a person has to mark it"}</p></li>)}</ol></>}</div>}
    <div className="row"><Button variant="secondary" onClick={close}>Close</Button></div></DialogContent></Dialog>
}

function About({ goal, close }: { goal: Goal; close: () => void }) {
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-2xl"><DialogTitle>{goal.name}</DialogTitle><DialogDescription>When to use it, what will run, and how to read the result.</DialogDescription><GoalPicture kind={goal.picture} /><Markdown text={goal.chapter} /><div className="row"><Button variant="secondary" onClick={close}>Close</Button></div></DialogContent></Dialog>
}

export function TestSetup({ view, guide, draft, put, started, brought }: { view: View; guide: Guide; draft: Draft; put: (d: Draft) => void; started: (n: number) => void; brought: () => void }) {
  const { models, go } = useLab(), key = view.experiment.id, all = modelsOf(view, models), usable = testable(view, models), { step } = draft
  const [about, tell] = useState<Goal>(), [peek, look_at] = useState<string>(), [look, setLook] = useState<Look>(), [blind, setBlind] = useState(""), [error, setError] = useState(""), [busy, setBusy] = useState(false)
  const head = useRef<HTMLHeadingElement>(null), moved = useRef(false)
  const goal = guide.goals.find(g => g.id === draft.goal), caps = draft.caps ?? view.techniques.map(t => t.id)
  const jobs = goal && goal.id !== "outside" ? planned(draft, view.techniques) : [], stamp = JSON.stringify(jobs)
  useEffect(() => { if (moved.current) { head.current?.focus({ preventScroll: true }); head.current?.scrollIntoView({ block: "nearest" }) } }, [step, draft.goal])
  useEffect(() => {
    if (step !== 3 || !jobs.length) return
    let here = true
    setBlind("")
    send<Look>("POST", "tests/review", { experiment: key, tests: jobs }).then(r => here && (r?.checks ? setLook(r) : setBlind("No answer"))).catch(e => here && setBlind(say(e)))
    return () => { here = false }
  }, [step, stamp])

  const set = (part: Partial<Draft>) => put({ ...draft, ...part })
  const move = (to: number) => { moved.current = true; setError(""); setLook(undefined); set({ step: to }) }
  const refuse = (g: Goal) => g.id !== "outside" && !usable.length ? "This experiment has no model that can be tested. Get or make one first." : !view.sets.length ? "This experiment has no questions yet. Add them on the Data tab of the experiment." : g.needs === "capabilities" && !view.techniques.length ? "This experiment has no capabilities yet. You add them on its Capabilities tab." : g.needs === "controls" && !view.controls.length ? "This experiment offers no ordinary program to compare with. It gets one when you add rules." : ["change", "best"].includes(g.id) && !usable.length ? "It needs a model." : ""
  const choose = (g: Goal) => {
    moved.current = true; setError("")
    const own = draft.models.filter(p => usable.some(m => m.id === p.model)), set0 = view.sets.find(s => s.split === "development") ?? view.sets.find(s => s.split !== "test")
    put({ ...blank, goal: g.id, step: g.id === "outside" ? 0 : 1, sets: draft.sets.length ? draft.sets : set0 ? [set0.id] : [], limit: draft.limit, plans: g.id === "adds" ? ["plain", "all"] : ["plain"], controls: g.id === "need" ? view.controls.map(c => c.id) : [],
      models: g.id === "change" ? pair(view, models) : g.id === "best" ? usable.slice(0, 2).map(pick) : [own[0] ?? pick(usable[0])] })
  }
  const put1 = (i: number, p: Choice) => set({ models: draft.models.map((x, n) => n === i ? p : x) })
  const names = (ids: string[]) => ids.map(t => view.techniques.find(x => x.id === t)?.name ?? t)
  const called = (v: Values) => { const m = models.find(x => x.id === v.model); return [m?.name ?? view.controls.find(c => c.id === v.model)?.name ?? v.model, m && !m.fixed && v.precision !== "bf16" && "rounded to " + (v.precision === "nf4" ? "4" : "8") + " bits", v.adapter && "with the add-on " + v.adapter].filter(Boolean).join(", ") }
  const left = draft.models.flatMap(p => view.techniques.filter(t => caps.includes(t.id) && !fits(t, p)).map(t => `${t.name} (needs a ${t.runtime === "gguf" ? "GGUF" : "PyTorch"} model)`))
  const wants = draft.plans.some(p => p !== "plain")
  async function start() { setError(""); setBusy(true); try { await send("POST", "jobs", { experiment: key, jobs: jobs.map(values => ({ pipeline: "benchmark", values })) }); put({ ...blank, models: draft.models, sets: draft.sets, limit: draft.limit }); started(jobs.length) } catch (e) { setError(say(e)) } finally { setBusy(false) } }

  const choosing = <ul className="plTasks tsGoals">{guide.goals.map(g => { const no = refuse(g); return <li key={g.id} className={no ? "shut" : ""}><GoalPicture kind={g.picture} /><h3 className="h4">{g.name}</h3><p>{g.what}</p>{no && <p className="plNo"><Info />Not possible yet. {no}</p>}
    <div className="row wrap"><Button size="sm" disabled={!!no} aria-label={"Choose: " + g.name} onClick={() => choose(g)}>Choose<ArrowRight /></Button>{g.chapter && <Button size="sm" variant="ghost" aria-label={"How it works: " + g.name} onClick={() => tell(g)}><BookOpen />How it works</Button>}</div></li> })}</ul>

  const two = goal?.id === "change", diff = two && draft.models[0]?.model && draft.models[1]?.model ? differs(draft.models[0], draft.models[1]) : undefined, son = two ? models.find(m => m.id === draft.models[1]?.model) : undefined
  const capabilities = view.techniques.length > 0 && goal && (goal.id === "adds" ? <><fieldset className="stPicks"><legend>Which combinations do you want to test?</legend><p>Each one is a test of its own over the same questions. The comparison between them shows what a capability does.</p>
    {guide.plans.map(p => <label key={p.id} className={"stPick" + (draft.plans.includes(p.id) ? " on" : "")}><Checkbox checked={draft.plans.includes(p.id)} onCheckedChange={v => set({ plans: (v === true) ? [...draft.plans, p.id] : draft.plans.filter(x => x !== p.id) })} /><span><strong>{p.name}</strong><small>{p.what}</small></span></label>)}</fieldset></> :
    <fieldset className="stPicks"><legend>Should the capabilities of this experiment take part?</legend>
    <RadioGroup className="stPicks two" aria-label="Should the capabilities of this experiment take part?"
      value={draft.plans.join() === "plain" ? "plain" : draft.plans.join() === "all" ? "all" : "both"}
      onValueChange={v => set({ plans: v === "plain" ? ["plain"] : v === "all" ? ["all"] : ["plain", "all"] })}>
    {([["plain", "No, the model alone", "Nothing is added. Choose this to learn about the model itself.", ["plain"]], ["all", "Yes, switched on", "The model answers with the capabilities you choose below, as it would in real use.", ["all"]], ["both", "Both, one after the other", "Twice as many tests. You see the model alone and with its capabilities.", ["plain", "all"]]] as const).map(([id, name, what, plans]) => <label key={id} className={"stPick" + (draft.plans.join() === plans.join() ? " on" : "")}><RadioGroupItem value={id} /><span><strong>{name}</strong><small>{what}</small></span></label>)}</RadioGroup></fieldset>)
  const first = <div className="stack">{two ? <><Choose name="Before the change" view={view} models={usable} value={draft.models[0] ?? pick()} set={p => set({ models: [p, draft.models[1] ?? pick()] })} /><Choose name="After the change" view={view} models={usable} value={draft.models[1] ?? pick()} set={p => set({ models: [draft.models[0] ?? pick(), p] })} />
    {diff && (diff.length === 1 ? <p className="complete">These two differ in one thing: {diff[0]}{son?.method && son.parent === draft.models[0].model ? ` (the second was made from the first: ${son.method})` : ""}. That is a fair comparison.</p> : !diff.length ? <p className="notice">These two are the same. The comparison would only show how much results vary by themselves. Choose another model, another way of loading or an add-on for one of them.</p> : <p className="notice">These two differ in {diff.join(" and in ")}. If the scores differ, nobody can say which one was the reason. Better change one thing at a time.</p>)}</> :
    goal?.id === "best" ? <>{draft.models.map((p, i) => <Choose key={i} name={`Model ${i + 1}`} view={view} models={usable} value={p} set={x => put1(i, x)} drop={draft.models.length > 2 ? () => set({ models: draft.models.filter((_, n) => n !== i) }) : undefined} />)}{draft.models.length < 12 && <div><Button variant="secondary" onClick={() => set({ models: [...draft.models, pick()] })}><Plus />Add another model</Button></div>}</> :
      <Choose name="The model to test" view={view} models={usable} value={draft.models[0] ?? pick()} set={p => set({ models: [p] })} />}
    {goal?.id === "need" && <fieldset className="stPicks"><legend>Which programs should answer the same questions?</legend>{view.controls.map(c => <label key={c.id} className={"stPick" + (draft.controls.includes(c.id) ? " on" : "")}><Checkbox checked={draft.controls.includes(c.id)} onCheckedChange={v => set({ controls: (v === true) ? [...draft.controls, c.id] : draft.controls.filter(x => x !== c.id) })} /><span><strong>{c.name}</strong><small>Ordinary software without AI. It needs no graphics card and always gives the same answer.</small></span></label>)}</fieldset>}
    {capabilities}
    {wants && view.techniques.length > 0 && <fieldset className="stPicks two"><legend>Which capabilities may be used? {caps.length} of {view.techniques.length} chosen.</legend>{view.techniques.map(t => <label key={t.id} className={"stPick" + (caps.includes(t.id) ? " on" : "")}><Checkbox checked={caps.includes(t.id)} onCheckedChange={v => set({ caps: view.techniques.map(x => x.id).filter(x => x === t.id ? (v === true) : caps.includes(x)) })} /><span><strong>{t.name}</strong><small>{t.summary}</small></span></label>)}</fieldset>}
    {wants && left.length > 0 && <p className="notice">Left out, because of the model they need: {[...new Set(left)].join("; ")}.</p>}
    {all.length > usable.length && <p className="small">{plural(all.length - usable.length, "model")} of this experiment {all.length - usable.length === 1 ? "is" : "are"} not listed, because the lab cannot run {all.length - usable.length === 1 ? "it" : "them"}. The page Models says why.</p>}</div>

  const second = <fieldset className="stPicks"><legend>Which questions should they answer?</legend><p>Every model gets exactly the same questions. If you choose more than one set, each set gives its own score, because different questions cannot be compared.</p>
    {view.sets.map(s => <div key={s.id} className="tsSet"><label className={"stPick" + (draft.sets.includes(s.id) ? " on" : "")}><Checkbox checked={draft.sets.includes(s.id)} onCheckedChange={v => set({ sets: (v === true) ? [...draft.sets, s.id] : draft.sets.filter(x => x !== s.id) })} /><span><strong>{s.name}</strong><small><b>{purposeOf(s.split)}{s.count ? `, ${plural(s.count, "question")}` : ""}.</b> {PURPOSES[s.split] ?? "Questions of this experiment."} {s.reviewed ? "The right answers are confirmed." : "Nobody has confirmed the right answers yet."}</small></span></label>
      <Button size="sm" variant="ghost" aria-label={"Look at the questions of " + s.name} onClick={() => look_at(s.id)}><Eye />Look at the questions</Button></div>)}</fieldset>

  const open = view.sets.filter(s => draft.sets.includes(s.id) && !s.reviewed), total = jobs.reduce((n, j) => n + (view.sets.find(s => s.id === j.set)?.count ?? 0), 0)
  const third = <div className="stack"><Label text="Name of this test (you can leave it empty)"><Input aria-label="Name of this test" maxLength={80} placeholder="For example: first look at the small model" value={draft.label} onChange={e => set({ label: e.target.value })} /></Label><p className="small">Without a name, the result is called after its model. You can rename it later.</p>
    {open.length > 0 && <label className={"stPick" + (draft.allow ? " on" : "")}><Checkbox checked={draft.allow} onCheckedChange={v => set({ allow: (v === true) })} /><span><strong>Test although nobody has confirmed the right answers</strong><small>This is about {open.map(s => s.name).join(", ")}. The score will be labelled as a draft. To confirm the answers instead, open the Data tab of the experiment and press Confirm the answers.</small></span></label>}
    {open.length > 0 && !draft.allow && <div><Button size="sm" variant="secondary" onClick={() => go("Experiment", "data")}>Go to the Data tab</Button></div>}
    <details><summary>Settings for the answers. The normal values are right for most tests.</summary><div className="plSettings">{([["limit", "Longest answer, in tokens", "A token is a piece of a word. An answer that is cut off counts as wrong, so set this above your longest right answer. Normal: 384.", 1, 8000, 1], ["temperature", "Temperature", "How much chance plays a part. 0 gives the same answer every time, so the test can be repeated. Normal: 0.", 0, 2, .1], ["seed", "Seed", "The starting number for chance. It only matters when the temperature is above 0. Normal: 42.", 0, 2147483647, 1]] as const).map(([id, name, what, min, max, by]) => <div className="plSetting" key={id}><Label text={name}><Input aria-label={name} type="number" min={min} max={max} step={by} value={draft[id]} onChange={e => set({ [id]: +e.target.value })} /></Label><p className="small">{what}</p></div>)}</div></details>
    <div aria-live="polite">{look ? <><h3 className="h4">The check before the start<Tip title="The check before the start">Everything the lab can tell before the questions are asked: whether the models are here, whether the question sets are readable, and how many model calls the run will make. Anything listed as a stop has to be dealt with first; a note is worth reading but will not hold the run up.</Tip></h3><p>What the lab knows about this test before anything is asked.</p><ul className="plChecks">{look.checks.map((c, i) => { const [word, Icon] = signs[c.state]; return <li key={i} className={"is-" + c.state}><Icon /><div><strong><span>{word}: </span>{c.title}</strong><p>{c.text}</p></div></li> })}</ul></> : blind ? <p className="notice">The check before the start is not available: {blind}. If you have not restarted the lab since its last update, stop it and start it again.</p> : <p>Checking the models, the questions and the memory…</p>}</div>
    <h3 className="h4">What will run</h3><p>{plural(jobs.length, "test")}{total ? `, ${total} answers in all` : ""}. They run one after another, and you can use other pages in the meantime.</p>
    <ol className="runList">{jobs.slice(0, 40).map((v, i) => <li key={i}><strong>{called(v)}</strong><small>{view.sets.find(s => s.id === v.set)?.name ?? v.set}. {v.techniques.length ? "With " + names(v.techniques).join(", ") : view.controls.some(c => c.id === v.model) ? "An ordinary program" : "Plain, nothing added"}.</small></li>)}</ol>{jobs.length > 40 && <p className="small">And {jobs.length - 40} more.</p>}
    {guide.steps.length > 0 && <details><summary>What the lab does in each test, step by step</summary><ol className="plSteps">{guide.steps.map(s => <li key={s}>{s}</li>)}</ol></details>}
    {!!look?.commands.length && <details><summary>The same as a command for the terminal</summary><div className="codeBlock"><div className="row spread"><small>{jobs.length > 1 ? `The first of ${jobs.length} tests` : "Git Bash"}</small><CopyButton size="xs" text={look.commands.map(terminal).join("\n")} label={jobs.length > 1 ? "Copy all" : undefined} /></div><pre>{terminal(look.commands[0])}</pre></div></details>}
    <div><Button disabled={busy || !jobs.length || !!look?.stop || (!look && !blind)} onClick={start}><Play />Start {plural(jobs.length, "test")}</Button></div></div>

  const at = !goal || goal.id === "outside" ? 0 : step
  const holds = [!goal, draft.models.some(p => !p.model) || !draft.models.length || !draft.plans.length || (wants && !draft.plans.includes("plain") && !caps.length) || (goal?.id === "need" && !draft.controls.length), !draft.sets.length, false]
  const why: ReactNode = ["What do you want to find out? The lab then sets up the right tests.", goal?.what, "Choose the questions. Press Look at the questions when you want to know what they are.", "Look at the check, then start. Nothing runs before that."][at]
  return <div className="stGuided"><ol className="stRail" aria-label="Steps">{STEPS.map((s, i) => <li key={s}><button disabled={i > 0 && (!goal || goal.id === "outside" || holds.slice(0, i).some(Boolean))} aria-current={i === at ? "step" : undefined} onClick={() => move(i)}>{i < at ? <CheckCircle2 aria-hidden /> : <Circle aria-hidden />}<span><strong>{i + 1}. {s}</strong><small>{i < at ? "Done" : i === at ? "You are here" : "Later"}</small></span></button></li>)}</ol>
    <section className="stepBody"><h2 ref={head} tabIndex={-1}>{at + 1}. {STEPS[at]}</h2><p>{goal?.id === "outside" ? goal.what : why}</p>
      {goal?.id === "outside" ? <><BringIn view={view} done={brought} /><div className="row stepFoot"><Button variant="secondary" onClick={() => put({ ...draft, goal: undefined, step: 0 })}><ArrowLeft />Choose something else</Button></div></> : at === 0 ? choosing : [null, first, second, third][at]}<Problem text={error} />
      {at > 0 && <div className="row spread wrap stepFoot"><Button variant="secondary" onClick={() => move(at - 1)}><ArrowLeft />Back</Button>{at < 3 && <Button disabled={holds[at]} onClick={() => move(at + 1)}>Continue<ArrowRight /></Button>}</div>}</section>
    {about && <About goal={about} close={() => tell(undefined)} />}{peek && <Peek view={view} id={peek} guide={guide} close={() => look_at(undefined)} />}</div>
}
