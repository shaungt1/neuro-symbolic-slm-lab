/* What surrounds a chat: the plan it belongs to, the ways to change the model, earlier chats, and turning a chat into
   questions for a test or examples for training. Each of them explains itself before anything happens. */
import { useEffect, useState, type ReactNode } from "react"
import { ArrowRight, Blocks, ChartNoAxesColumn, Combine, FlaskConical, GraduationCap, Layers3, ListChecks, LoaderCircle, MessageSquare, Minimize2, Search, Trash2, Workflow } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Textarea } from "@/components/ui/textarea"
import { About } from "./About"
import { Confirm, Label, Problem } from "./parts"
import { useKept, useLab } from "./session"
import { enc, get, plural, say, send, upload, when, type Board, type BulkRun, type Model, type Run, type Target, type View } from "./types"

export type Conversation = { prompt: string; expected?: string | null; results: Run[] }
type Listed = { id: string; title: string; updated: string; created: string; models: string[]; questions: number }

/* One group of controls with a small name above it, like the groups of the menu. */
export function Group({ name, className = "", mark, children }: { name: string; className?: string; mark?: string; children: ReactNode }) {
  return <div role="group" aria-label={name} className={"chatGroup " + className} data-guide={mark}><small aria-hidden>{name}</small><div className="row">{children}</div></div>
}

export function Organised() {
  return <About title="How this page is organised" intro="Chat is the place to try a model by hand. The bar at the top follows the order of the work: know what you want to find out, choose the model, try it, change it, and keep what you learned."
    parts={[
      { name: "Plan", text: "The question of your experiment and its stages. Look here when you are not sure what to try next. You only see this group when an experiment is open." },
      { name: "Model under test", text: "The model that answers. You can change its precision, attach an add-on that was trained earlier, or let up to six models answer the same question side by side." },
      { name: "Change it", text: "The ways to make this model better, such as adding knowledge, training it, or making it smaller. Each one leads to the page that does the work, with this model filled in. Nothing is changed from here directly." },
      { name: "This chat", text: "One question at a time, or a whole list of questions. Your chats are saved by themselves. You can go back to an earlier one, or turn a chat into a list of test questions or into examples for training." },
      { name: "Under the text field", text: "Graph context, Parameters and Capabilities decide what is added to your next question and how the answer is written. They never change the model file." },
      { name: "The panel on the right", text: "How the chosen answer was made, step by step, with the time of each step and the full text that the model received." },
      { name: "What a chat cannot tell you", text: "Whether a model is good. A few answers that look right can be luck. Use a question list to get a first impression, and the page Tests to be sure." },
    ]} />
}

/* ---- Plan ---- */
const STATES = { planned: "Planned", started: "Started", running: "Running now", tested: "Tested", done: "Finished" }
export function usePlan(view?: View) {
  const key = view?.experiment.id, [board, set] = useState<Board>()
  useEffect(() => { set(undefined); if (key) get<Board>(`experiments/${key}/stages`).then(b => { if (Array.isArray(b?.stages)) set(b) }).catch(() => undefined) }, [key, view?.experiment.updated])
  return board
}
export const nowStage = (board?: Board) => board?.stages.find(s => s.state !== "done")

export function Plan({ view, board, close, take }: { view: View; board?: Board; close: () => void; take: (t: { model: string; adapter: string | null }) => void }) {
  const { go, models } = useLab(), key = view.experiment.id, [, choose] = useKept(key + ".stage", ""), now = nowStage(board)
  const open = (id: string) => { choose(id); close(); go("Experiment", "stages") }
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader about sm:max-w-3xl">
    <DialogTitle>The plan of {view.experiment.name}</DialogTitle>
    <DialogDescription>An experiment answers one question, and it does so in stages. Each stage starts from a model, changes one thing or nothing, and asks the same questions. Use the chat to try a stage by hand before you test it.</DialogDescription>
    <div className="askedFor"><small>The question</small><p>{view.experiment.question || "No question is written down yet. Without one, nobody can say later whether the experiment worked."}</p>{!view.experiment.question && <div><Button size="sm" variant="secondary" onClick={() => { close(); go("Experiment", "overview") }}>Write it down</Button></div>}</div>
    {!board ? <p role="status"><LoaderCircle className="spin stInline" /> Reading the stages…</p> : !board.stages.length ? <><h3>There is no stage yet</h3><p>Most experiments begin by measuring the model as it is. Everything you change later is compared with that.</p><div><Button size="sm" onClick={() => open("")}>Plan the first stage<ArrowRight /></Button></div></>
      : <ol className="planList">{board.stages.map((s, i) => {
        const next = s.steps.find(x => !x.done), results = s.ready.filter(r => models.some(m => m.id === r.model && m.ready))
        return <li key={s.id} className={s.id === now?.id ? "on" : ""}><span className="stNum">{i + 1}</span><div><div className="row spread wrap"><strong>{s.name}</strong><span className={"tag at-" + s.state}>{STATES[s.state]}</span></div><p>{s.goal || "No goal is written down for this stage."}</p>
          <small>{s.done ? s.result || "Finished." : next ? `What comes next: ${next.name}. ${next.why}` : "Every step of this stage is done. Write down the result to finish it."}</small>
          <div className="row wrap"><Button size="sm" variant={s.id === now?.id ? "default" : "secondary"} onClick={() => open(s.id)}>Open this stage<ArrowRight /></Button>{results.map(r => <Button key={r.model + r.adapter} size="sm" variant="ghost" onClick={() => { take(r); close() }}><MessageSquare />Chat with {models.find(m => m.id === r.model)!.name}{r.adapter && " + " + r.adapter}</Button>)}</div></div></li> })}</ol>}
  </DialogContent></Dialog>
}

/* ---- Changing the model ---- */
export function Change({ target, model, close, capabilities, collect, canCollect }: { target: Target; model?: Model; close: () => void; capabilities: () => void; collect: () => void; canCollect: boolean }) {
  const { view, go, visualize, openPipeline } = useLab(), key = view?.experiment.id
  const to = (pipeline: string, values: Record<string, unknown> = {}) => { close(); openPipeline(pipeline, { model: target.model, ...values }) }
  const no = (ability: string) => !model ? "No model is chosen." : !model.ready ? "This model is not on this computer, so nothing can be done with it yet." : !key ? "Open an experiment first. Whatever is made from this model is kept in an experiment." : model.can.includes(ability) ? "" : `${model.cannot[ability] ?? "This kind of model file cannot be used for it"}.`.replace(/\.\.$/, ".")
  const cards: { icon: typeof Blocks; name: string; what: string; cost: string; stop: string; does: [string, () => void][] }[] = [
    { icon: Blocks, name: "Add knowledge, rules or checks", what: "Your facts or rules are placed in front of the question, or a check reads the answer afterwards. The model file stays as it is.", cost: "You see the effect in the next answer. Every question takes a little longer.", stop: "",
      does: [...(view ? [["Switch on what this experiment has", capabilities] as [string, () => void]] : []), ["Find a method in the Library", () => { close(); go("Library", "use") }]] },
    { icon: GraduationCap, name: "Teach it with examples", what: "The model learns from questions with right answers that a person has checked. The result is a small add-on beside the model, which you can attach and remove.", cost: "It needs a graphics card, good examples and time. Wrong examples teach wrong answers.", stop: no("train"),
      does: [["Set up the training", () => to("qlora")], ...(canCollect ? [["Make examples from this chat", collect] as [string, () => void]] : [])] },
    ...(target.adapter ? [{ icon: Combine, name: "Make the add-on a fixed part", what: `The add-on ${target.adapter} is attached in this chat only. Merging writes a new model that has it built in, so other programs can use it without the add-on.`, cost: "The new model is as large as the one it is made from.", stop: no("train"), does: [["Set up the merge", () => to("merge", { adapter: target.adapter })] as [string, () => void]] }] : []),
    { icon: Minimize2, name: "Make it smaller", what: "Stores the numbers of the model with fewer bits. The copy needs less memory and is often faster.", cost: "Some answers can get worse. Compare the copy with this model before you use it.", stop: no("quantize") && no("convert"),
      does: [...(no("quantize") ? [] : [["For PyTorch", () => to("quantize")] as [string, () => void]]), ...(no("convert") ? [] : [["As a GGUF file, for llama.cpp", () => to("gguf")] as [string, () => void]])] },
    { icon: Layers3, name: "Look inside and change its layers", what: "Shows every layer. You can switch parts off to see what they do, and then build a model without them.", cost: "Switching off is free and can be undone. Building makes a new model.", stop: !model?.ready ? no("chat") : model.readable === false ? "The layers of this file type cannot be shown." : "",
      does: [["Open the Visualizer", () => { close(); visualize(target.model) }]] },
    { icon: Workflow, name: "Join it with another model", what: "Mixes the numbers of two or more models that are built in the same way, for example two that were trained for different tasks.", cost: "The result is hard to predict, and can be worse than both.", stop: no("quantize"), does: [["Set up the mix", () => to("average")]] },
    { icon: ChartNoAxesColumn, name: "Find out how good it is", what: "Asks a fixed set of questions, marks every answer, and says how sure the result is. Do this before and after every change.", cost: "It asks each question once, so it takes as long as that many chat answers.", stop: key ? "" : "Open an experiment first. A test needs its questions.", does: [["Open Tests", () => { close(); go("Tests") }]] },
  ]
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader about sm:max-w-4xl">
    <DialogTitle>Change {model?.name ?? "this model"}</DialogTitle>
    <DialogDescription>Choose what you want to reach. Every button opens the page that does the work, with this model filled in. Nothing starts until you have looked at the settings there and pressed Start, and this model itself is never overwritten.</DialogDescription>
    <div className="waysTo">{cards.map(c => <section key={c.name}><h3><c.icon aria-hidden />{c.name}</h3><p>{c.what}</p><p className="quiet">{c.cost}</p>
      {c.stop ? <p className="notice">{c.stop}</p> : <div className="row wrap">{c.does.map(([name, run], i) => <Button key={name} size="sm" variant={i ? "ghost" : "secondary"} onClick={run}>{name}{!i && <ArrowRight />}</Button>)}</div>}</section>)}</div>
    {!key && <div><Button variant="secondary" onClick={() => { close(); go("Start") }}><FlaskConical />Choose or create an experiment</Button></div>}
  </DialogContent></Dialog>
}

/* ---- Earlier chats ---- */
export function Earlier({ experiment, current, open, close, removed }: { experiment: string | null; current: string; open: (id: string) => void; close: () => void; removed: (id: string) => void }) {
  const { models, busy } = useLab(), at = experiment ? "?experiment=" + experiment : ""
  const [rows, set] = useState<Listed[]>(), [error, setError] = useState(""), [find, setFind] = useState(""), [most, more] = useState(40), [asking, ask] = useState<Listed>()
  const read = () => { setError(""); get<Listed[]>("chats" + at).then(set).catch(e => setError(say(e))) }
  useEffect(read, [at])
  const q = find.trim().toLowerCase(), shown = (rows ?? []).filter(r => !q || r.title.toLowerCase().includes(q)), name = (id: string) => models.find(m => m.id === id)?.name ?? id
  return <><Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader about sm:max-w-3xl">
    <DialogTitle>Earlier chats</DialogTitle>
    <DialogDescription>{experiment ? `Every chat of ${experiment}, newest first. Chats of other experiments are not shown.` : "Every chat that was held without an experiment, newest first."} Open one to read it or to go on with it. Each answer keeps the settings and the steps that made it.</DialogDescription>
    <Problem text={error} />{error && !rows && <div><Button size="sm" variant="secondary" onClick={read}>Try again</Button></div>}
    {!rows ? !error && <p role="status"><LoaderCircle className="spin stInline" /> Reading your chats…</p> : !rows.length ? <p>There is no saved chat here yet. As soon as you ask a question, the chat is saved by itself.</p> : <>
      <div className="row searchBox"><Search aria-hidden /><Input aria-label="Find a chat" placeholder="A word from the first question" value={find} onChange={e => setFind(e.target.value)} /></div>
      <p className="quiet" role="status">{plural(shown.length, "chat")}</p>
      <ul className="chatList">{shown.slice(0, most).map(r => <li key={r.id} className={r.id === current ? "on" : ""}><button disabled={busy} onClick={() => open(r.id)}><strong>{r.title}</strong><small>{when(r.updated)} · {plural(r.questions, "question")} · {r.models.map(name).join(", ")}{r.id === current && " · open now"}</small></button>
        <Button size="icon-sm" variant="ghost" disabled={busy} aria-label={`Remove the chat ${r.title.slice(0, 60)}`} title="Move this chat to the trash" onClick={() => ask(r)}><Trash2 /></Button></li>)}</ul>
      {shown.length > most && <div><Button size="sm" variant="secondary" onClick={() => more(most + 60)}>Show more. {shown.length - most} are left</Button></div>}</>}
  </DialogContent></Dialog>
    {asking && <Confirm title="Remove this chat?" text={`“${asking.title.slice(0, 120)}” and its ${plural(asking.questions, "question")} move to the folder trash ${experiment ? "of the experiment" : "inside runs"}. You can put the files back from there. Question lists and training examples that you made from it stay.`} action="Move to the trash" onClose={() => ask(undefined)}
      onDone={() => send("DELETE", `chats/${asking.id}${at}`).then(() => { removed(asking.id); read() }).catch(e => setError(say(e)))} />}</>
}

/* ---- A chat becomes questions or examples ---- */
type Row = { on: boolean; prompt: string; answer: string; reply: string }
export function Collect({ chat, close, listed }: { chat: Conversation[]; close: () => void; listed: (id: string) => void }) {
  const { view, setView, openPipeline, settings } = useLab(), key = view?.experiment.id
  const [use, setUse] = useState<"list" | "training">("list"), [name, setName] = useState("From a chat"), [error, setError] = useState(""), [busy, setBusy] = useState(false), [made, done] = useState<string>()
  const [rows, set] = useState<Row[]>(() => chat.map(c => ({ on: true, prompt: c.prompt, answer: c.expected ?? "", reply: c.results.find(r => r?.status === "complete")?.answer.trim() ?? "" })))
  const put = (i: number, part: Partial<Row>) => set(rows.map((r, j) => i === j ? { ...r, ...part } : r))
  const mine = rows.filter(r => r.on && r.prompt.trim()), open = mine.filter(r => !r.answer.trim()).length, training = use === "training"
  const stop = !mine.length ? "Choose at least one question." : !name.trim() ? "Give it a name." : training && open ? `${plural(open, "example")} ${open === 1 ? "has" : "have"} no right answer yet. Training needs one for each.` : ""
  async function make() {
    setBusy(true); setError("")
    const text = mine.map(r => JSON.stringify(r.answer.trim() ? { prompt: r.prompt.trim(), answer: r.answer.trim() } : { prompt: r.prompt.trim() })).join("\n") + "\n"
    const file = name.trim().replace(/[^\p{L}\p{N} _-]+/gu, " ").trim() || "From a chat"
    try {
      if (!training) { const r = await upload<BulkRun>(`bulk?name=${enc(file + ".jsonl")}${key ? "&experiment=" + key : ""}`, new Blob([text])); return listed(r.id) }
      const had = new Set(view!.experiment.resources.map(r => r.id)), v = await send<View>("POST", `experiments/${key}/files`, { name: file, kind: "training", text, about: [] })
      setView(v); done(v.experiment.resources.find(r => !had.has(r.id))?.id ?? "")
    } catch (e) { setError(say(e)) } finally { setBusy(false) }
  }
  if (made !== undefined) return <Dialog open onOpenChange={v => !v && close()}><DialogContent><DialogTitle>The examples are in {key}</DialogTitle>
    <DialogDescription>{plural(mine.length, "example")} {mine.length === 1 ? "was" : "were"} saved as “{name}” on the Data tab of the experiment. Nothing has been trained. You can add more examples there, because a handful is rarely enough to teach a skill.</DialogDescription>
    <div className="row spread"><Button variant="secondary" onClick={close}>Back to the chat</Button><Button onClick={() => { close(); openPipeline("qlora", { model: settings.targets[0].model, ...(made ? { data: made } : {}) }) }}><Workflow />Set up the training</Button></div></DialogContent></Dialog>
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader about sm:max-w-3xl">
    <DialogTitle>Use this chat for more</DialogTitle>
    <DialogDescription>The questions you asked by hand can be asked again and again, or they can teach a model. Choose what they are for, and check every question and every right answer.</DialogDescription>
    <div className="twoWays" role="radiogroup" aria-label="What are they for?">{([["list", ListChecks, "A list of questions", "Asks all of them to one model or several, and marks the answers. You can then keep the list as a question set for scored tests."], ["training", GraduationCap, "Examples for training", "Saves them as training examples in this experiment. After that, you can start a training in Pipelines."]] as const).map(([id, Icon, title, what]) =>
      <button key={id} type="button" role="radio" aria-checked={use === id} className={use === id ? "on" : ""} disabled={id === "training" && !key} onClick={() => setUse(id)}><Icon aria-hidden /><span><strong>{title}</strong><small>{id === "training" && !key ? "Open an experiment first. Training examples belong to one." : what}</small></span></button>)}</div>
    <p className="notice">{training ? "Use a question for training or for testing, never for both. A model that has seen the question in training gets it right from memory, and the test then says nothing. The lab refuses questions that are already in a question set of this experiment." : "Each question is asked alone, without the rest of the chat. Rewrite a question that only makes sense after the one before it, such as “And in France?”."}</p>
    <Label text="Name"><Input aria-label="Name" value={name} maxLength={60} onChange={e => setName(e.target.value)} /></Label>
    <ol className="collect">{rows.map((r, i) => <li key={i} className={r.on ? "" : "off"}>
      <label className="row toggle"><Checkbox checked={r.on} onCheckedChange={v => put(i, { on: (v === true) })} />Question {i + 1}</label>
      {r.on && <><Textarea aria-label={`Question ${i + 1}`} value={r.prompt} onChange={e => put(i, { prompt: e.target.value })} />
        <label className="collectAnswer"><span>The right answer{!training && ", if there is one"}</span><Textarea value={r.answer} placeholder={training ? "Exactly what the model should reply" : "Leave it empty to read and judge the replies yourself"} onChange={e => put(i, { answer: e.target.value })} /></label>
        {r.reply && r.reply !== r.answer.trim() && <details><summary>What the model replied</summary><p>{r.reply.slice(0, 1500)}</p><Button type="button" size="xs" variant="secondary" onClick={() => put(i, { answer: r.reply })}>I have checked this reply, and it is right</Button></details>}</>}</li>)}</ol>
    <Problem text={error} /><div className="row spread wrap"><Button variant="secondary" onClick={close}>Cancel</Button><div className="row">{stop && <span className="small">{stop}</span>}<Button disabled={busy || !!stop} onClick={make}>{busy && <LoaderCircle className="spin" />}{training ? `Save ${plural(mine.length, "example")}` : `Make a list of ${plural(mine.length, "question")}`}</Button></div></div>
  </DialogContent></Dialog>
}
