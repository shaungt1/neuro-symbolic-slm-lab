import { useEffect, useMemo, useRef, useState } from "react"
import { ArrowUp, ArrowUpRight, Box, BrainCircuit, CheckCircle2, ChevronDown, Code, GitCompareArrows, Info, Lightbulb, History, ListPlus, LoaderCircle, MessageCircleQuestion, Network, PanelRight, Pencil, Play, Plus, Puzzle, RotateCcw, SlidersHorizontal, Square, SquarePen, Target as Aim, Trash2, Wrench } from "lucide-react"
import { Bubble, BubbleContent } from "@/components/ui/bubble"
import { Button } from "@/components/ui/button"
import { Checkbox } from "@/components/ui/checkbox"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Input } from "@/components/ui/input"
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover"
import { Message, MessageContent, MessageHeader } from "@/components/ui/message"
import { Switch } from "@/components/ui/switch"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { Textarea } from "@/components/ui/textarea"
import { Pick } from "./Pick"
import { useKept, useLab } from "./session"
import { CopyButton, Label, ListInput, Tip, Toggles } from "./parts"
import { Inspector } from "./Inspector"
import { Markdown } from "./Markdown"
import { Wave } from "./Wave"
import { ModelMenu } from "./Picker"
import { ModelDetails } from "./Details"
import { Bulk } from "./Bulk"
import { Change, Collect, Earlier, Group, Organised, Plan, nowStage, usePlan, type Conversation } from "./ChatTools"
import "./chat.css"
import { display, get, modelsOf, plain, plural, precision, runtimeOf, say, title, type Follow, type Graph, type Model, type Payload, type Run, type Target, type Turn } from "./types"

type Saved = { id: string; turns: Conversation[]; writing: { id: string; request: Payload } | null }
/* `id` is what React lists this by. It is never the question text: questions from one experiment often
   share an opening phrase, and two that match in their first 44 characters would collide and drop one. */
export type Suggestion = { id: string; icon: typeof Lightbulb; name: string; text: string; expected: string }

/* How much of a question a button shows. It starts short and grows until no two buttons read the
   same, because questions of one experiment often differ only in a word near the end. */
function labels(prompts: string[]): string[] {
  const cut = (at: number) => prompts.map(p => {
    const end = p.indexOf(" ", at)                      // never stop in the middle of a word
    return end < 0 || end >= p.length - 2 ? p : p.slice(0, end).trimEnd() + "…"
  })
  for (let at = 40; at < 110; at += 12) {
    const made = cut(at)
    if (new Set(made).size === made.length) return made
  }
  return cut(110)
}

/* The first few questions of a set, as buttons. `from` is the file they came from, so that a set
   whose questions carry no id of their own still gives every button a name of its own. */
export function suggestions(text: string, from: string): Suggestion[] {
  const rows = text.split("\n").filter(Boolean).slice(0, 3)
    .map(line => JSON.parse(line) as { id?: string; prompt: string; answer?: unknown })
  const named = labels(rows.map(q => q.prompt))
  return rows.map((q, i) => ({
    id: q.id || `${from}#${i}`,
    icon: [BrainCircuit, Network, Lightbulb][i],
    name: named[i],
    text: q.prompt,
    expected: typeof q.answer === "string" ? q.answer : "",
  }))
}
const general: Suggestion[] = [
  { id: "reasoning", icon: BrainCircuit, name: "Test reasoning", text: "A job starts at 14:20 and runs for 95 minutes. When does it end? Answer with the time only.", expected: "15:55" },
  { id: "unknowable", icon: MessageCircleQuestion, name: "Ask what it cannot know", text: "What did I have for breakfast this morning?", expected: "" },
  { id: "fact", icon: Lightbulb, name: "Check a fact", text: "What is the capital of France? Answer with the name only.", expected: "Paris" },
]

export function Selector({ value, onChange, label, remove }: { value: Target; onChange: (v: Target) => void; label: string; remove?: () => void }) {
  const { models, view, catalog, go } = useLab()
  const model = models.find(m => m.id === value.model), mine = modelsOf(view, models)
  const offered = mine.length ? mine : models.filter(m => !m.experiment)
  const shown = model && !offered.includes(model) ? [model, ...offered] : offered
  const optional = (catalog?.optimizations ?? []).filter(o => o.runtime === runtimeOf(value))
  return <div className="selection"><div className="row spread"><strong>{label}</strong>{remove && <Button size="icon-xs" variant="ghost" title={"Remove " + label} onClick={remove} aria-label={"Remove " + label}><Trash2 /></Button>}</div>
    <div className="row wrap">
      <Label text="Model" tip="The models this experiment works with, and the ones it made. Add more on its Models tab."><Pick aria-label={label + " model"} value={value.model} onChange={e => onChange(plain(models.find(m => m.id === e.target.value)))}>{shown.map(m => <option key={m.id} value={m.id}>{m.name}{m.ready ? "" : " · missing"}</option>)}</Pick></Label>
      <Label text="Precision" tip="How many bits each number is loaded with. BF16 is the original. 8-bit and 4-bit use less memory and can change answers. A compressed file has one fixed precision."><Pick aria-label="Precision" value={value.precision} disabled={!!model?.fixed} onChange={e => onChange({ ...value, precision: e.target.value })}>{(model?.fixed ? [model.fixed] : ["bf16", "nf4", "int8"]).map(k => <option value={k} key={k}>{precision(k)}{model?.memory_mb?.[k] ? ` · ${(model.memory_mb[k] / 1024).toFixed(1)} GB` : ""}</option>)}</Pick></Label>
      <Label text="Adapter" tip="A small add-on made by training. It changes the model while it is attached."><Pick aria-label="Adapter" value={value.adapter ?? ""} onChange={e => onChange({ ...value, adapter: e.target.value || null })}><option value="">None</option>{model?.adapters.filter(a => !view || view.adapters.includes(a)).map(k => <option key={k}>{k}</option>)}</Pick></Label></div>
    {optional.length > 0 && <Toggles items={optional} value={value.optimizations} onChange={optimizations => onChange({ ...value, optimizations })} />}
    {value.off.length > 0 && <div className="row spread offNote"><span>{plural(value.off.length, "part")} switched off: {value.off.slice(0, 6).join(", ")}{value.off.length > 6 && "…"}</span><Button size="xs" variant="secondary" onClick={() => onChange({ ...value, off: [] })}>Turn back on</Button></div>}
    <p>{model ? `${model.original ? model.repo : "Made from " + (model.parent ?? "another model")}${model.ready ? "" : " · not on this computer"}` : "Unknown model"}{!mine.length && view && <> · <button className="link" onClick={() => go("Experiment", "models")}>This experiment has no models yet</button></>}</p></div>
}

export function Chat({ shown }: { shown: boolean }) {
  const { view, models, loaded, online, busy, settings, update, talk, cancel, go } = useLab()
  const key = view?.experiment.id ?? null, at = key ? "?experiment=" + key : ""
  const [menu, openMenu] = useState(false), [details, showDetails] = useState(false), [tool, use] = useState<"" | "plan" | "change" | "earlier" | "collect">("")
  /* Which chat is open, and whether a question list is shown, are kept for this tab. The answers themselves are saved by the lab. */
  const [ident, setIdent] = useKept("chat.open." + (key ?? "none"), ""), [mode, setMode] = useKept("chat.mode." + (key ?? "none"), "chat"), [, openList] = useKept("chat.list." + (key ?? "none"), "")
  const list = mode === "list", [reading, setReading] = useState(!!ident), [lost, setLost] = useState("")
  const [dialog, open] = useState(""), [panel, setPanel] = useState(() => window.innerWidth > 930)
  const [prompt, write] = useState(""), [expected, expectAnswer] = useState("")
  const [chat, setChat] = useState<Conversation[]>([]), [active, inspect] = useState<Run>()
  const [stopping, setStopping] = useState(false), [raw, setRaw] = useState(false)
  const [graph, setGraph] = useState<Graph>(), [ideas, setIdeas] = useState<Suggestion[]>()
  const field = useRef<HTMLTextAreaElement>(null), bottom = useRef<HTMLDivElement>(null), follow = useRef(true)
  const a = settings.targets[0], compare = settings.targets.length > 1
  const current = models.find(m => m.id === a.model)

  /* Some capabilities need llama.cpp. They are left out when any chosen model runs in PyTorch. */
  const usable = useMemo(() => (view?.techniques ?? []).filter(t => t.stage !== "evaluation" && (!t.runtime || settings.targets.every(x => runtimeOf(x) === t.runtime))), [view, settings.targets])
  const on = settings.techniques.filter(id => usable.some(t => t.id === id))
  const knows = view?.experiment.capabilities.find(c => c.kind === "knowledge_graph" && usable.some(t => t.id === c.id))
  const graphId = view?.graphs[0]?.id, graphOn = knows ? on.includes(knows.id) : !!settings.graph
  const setGraphOn = (yes: boolean) => knows ? update({ techniques: yes ? [...on, knows.id] : on.filter(x => x !== knows.id) }) : update({ graph: yes ? graphId ?? null : null })
  const scope = view?.scopes.find(s => s.id === settings.org), person = scope?.members.find(m => m.id === settings.member)
  const needsPerson = !!view?.scopes.length

  useEffect(() => { setGraph(undefined); if (key && graphId) get<Graph>(`experiments/${key}/graphs/${graphId}`).then(setGraph).catch(() => undefined) }, [key, graphId])
  /* Example questions come from this experiment's own demo and development sets, never from its final test. */
  useEffect(() => {
    const sets = view?.experiment.resources.filter(r => r.kind === "questions" && (r.split === "demo" || r.split === "development")) ?? []
    if (!key) return setIdeas(general)
    if (!sets.length) return setIdeas([])
    get<{ text: string }>(`experiments/${key}/files/${sets[0].id}`)
      .then(({ text }) => setIdeas(suggestions(text, sets[0].id))).catch(() => setIdeas([]))
  }, [key, view?.experiment.updated])
  useEffect(() => { if (shown && follow.current) bottom.current?.scrollIntoView({ block: "end" }) }, [chat, shown]) // Newer browsers return a promise here.

  /* A chat is read back from the lab. When an answer in it is still being written, this page joins in. */
  const reader = useRef(0)
  async function read(id: string) {
    const turn = ++reader.current
    setReading(true); setLost("")
    try {
      const saved = await get<Saved>(`chats/${id}${at}`)
      if (turn !== reader.current) return
      setIdent(id); setChat(saved.turns); inspect(saved.turns.at(-1)?.results[0])
      if (saved.writing) start(saved.writing.request, saved.turns, { op: "follow", id: saved.writing.id })
    } catch (e) {
      if (turn !== reader.current) return
      if (id === ident) setIdent("")
      setLost("This chat could not be opened. " + say(e))
    } finally { if (turn === reader.current) setReading(false) }
  }
  const came = useRef(false)
  useEffect(() => {
    if (!online || came.current) return
    came.current = true
    if (ident) { read(ident); return }
    get<Saved["writing"]>("chats/writing" + at).then(w => { if (w?.request.conversation) read(w.request.conversation) }).catch(() => undefined)
  }, [online])

  function clear() { reader.current++; setIdent(""); setLost(""); setChat([]); inspect(undefined); write(""); expectAnswer("") }
  function start(req: Payload, base: Conversation[], join?: Follow) {
    open(""); setStopping(false); follow.current = true
    if (req.op === "chat" && !join) { write(""); expectAnswer("") }
    const results: Run[] = []
    let frame = 0
    const publish = () => {
      frame = 0
      const now = results.map(r => ({ ...r }))
      inspect(old => now.find(r => r.id === old?.id) ?? now.find(Boolean))
      if (req.op === "chat") setChat([...base, { prompt: req.prompt!, expected: req.expected, results: now }])
    }
    /* Text arrives faster than a screen can show. Draw at most once per frame. */
    const soon = () => { if (!frame) frame = requestAnimationFrame(publish) }
    talk(join ?? req, e => {
      const r = results[e.index]
      switch (e.type) {
        case "start": results[e.index] = { id: String(e.id), index: e.index, created: new Date().toISOString(), answer: "", status: "running", metrics: {}, trace: [], target: req.targets[e.index], request: req }; return publish()
        case "delta": if (r) { r.answer += e.text; soon() } return
        case "trace": if (r) { r.trace = [...r.trace, e as unknown as Run["trace"][0]]; soon() } return
        case "result": results[e.index] = e.run as Run; return publish()
        case "unloaded": return inspect(undefined)
      }
    }, () => { cancelAnimationFrame(frame); if (results.some(r => r?.status === "running")) results.forEach(r => { if (r.status === "running") r.status = "interrupted" }); if (results.length) publish(); else if (join) read(req.conversation!)
      else if (req.op === "chat") { write(req.prompt!); expectAnswer(req.expected ?? ""); if (!base.length) setIdent("") }  // Nothing was asked, so the question is not lost.
    })
  }
  function ask(text: string, right: string, base: Conversation[]) {
    const same = (c: Conversation) => c.results.length === 1 && c.results[0].status === "complete" && c.results[0].answer && JSON.stringify(c.results[0].target) === JSON.stringify(a) && (c.results[0].request.member ?? "") === settings.member
    const history: Turn[] = compare ? [] : base.slice(-10).filter(same).flatMap(c => [{ role: "user" as const, content: c.prompt }, { role: "assistant" as const, content: c.results[0].answer }])
    const conversation = ident || crypto.randomUUID().replaceAll("-", "")
    if (!ident) setIdent(conversation)
    setLost("")
    start({ ...settings, op: "chat", conversation, turn: base.length, experiment: key, techniques: on, graph: knows ? null : settings.graph, prompt: text, expected: right || undefined, history }, base)
  }
  const submit = () => { if (prompt.trim() && online && !busy && !reading) ask(prompt, expected, chat) }
  const loadNow = () => start({ op: "load", experiment: key, targets: settings.targets, parallel: true }, chat)
  function setCompare(yes: boolean) {
    const mine = modelsOf(view, models).filter(m => m.ready && m.can.includes("chat"))
    const other = mine.find(m => m.id !== a.model)
    update({ targets: yes ? [a, other ? plain(other) : { ...a, precision: a.precision === "bf16" ? "nf4" : a.precision }] : [a] })
    if (yes) open("Models")
  }
  const setTarget = (i: number, t: Target) => update({ targets: settings.targets.map((old, j) => i === j ? t : old) })
  const score = (r: Run) => r.judgement?.score?.total ?? r.metrics.exact

  const board = usePlan(view), stage = nowStage(board)
  return <>
    <main>
      <div className="toolbar row">
        {view && <Group name="Experiment" mark="chat.plan"><button className="bits plan" title="The question and the stages of this experiment" onClick={() => use("plan")}><Aim aria-hidden /><span>{stage ? `${board!.stages.indexOf(stage) + 1}. ${stage.name}` : board?.stages.length ? "All stages finished" : "See the experiment"}</span></button></Group>}
        <Group name="Model under test" className="grow"><Popover open={menu} onOpenChange={openMenu}><PopoverTrigger asChild><button data-guide="chat.model" className="picker row" disabled={busy}><i className="sr-only">Choose a model: </i><span className="gem"><Box /></span>{title(a, models)}<ChevronDown /></button></PopoverTrigger>
          <PopoverContent align="start" className="menuWide"><ModelMenu chosen={a.model} able={m => m.can.includes("chat")} choose={m => { openMenu(false); setTarget(0, plain(m)) }} />
            <div className="row wrap"><Button size="sm" variant="ghost" disabled={!current} onClick={() => { openMenu(false); showDetails(true) }}><Info />Everything about this model</Button><Button size="sm" variant="ghost" onClick={() => { openMenu(false); open("Models") }}><SlidersHorizontal />Precision, adapter and comparison</Button><Button size="sm" variant="ghost" onClick={() => { openMenu(false); go("Models", "get") }}><Plus />Load a model</Button></div></PopoverContent></Popover>
          <button disabled={busy} className="bits" title={(current?.original === false ? "Made in this lab. " : "An original. ") + "Press to change the precision or to attach an add-on"} onClick={() => open("Models")}>{precision(a.precision)}{a.adapter && " + " + a.adapter}</button>
          {a.off.length > 0 && <button className="bits warn" onClick={() => open("Models")}>{plural(a.off.length, "part")} off</button>}
          <label className="row compare" data-guide="chat.compare" title="Ask several models the same question"><GitCompareArrows />Compare<Switch checked={compare} disabled={busy} onCheckedChange={setCompare} /></label></Group>
        <Group name="Change it" mark="chat.change"><Button variant="secondary" size="sm" disabled={busy} title="Add knowledge, train, make smaller, or look inside" onClick={() => use("change")}><Wrench />Change</Button></Group>
        <Group name="This chat"><div className="segmented" data-guide="chat.mode" role="group" aria-label="What to do"><button className={list ? "" : "on"} aria-pressed={!list} onClick={() => setMode("chat")}>Chat</button><button className={list ? "on" : ""} aria-pressed={list} onClick={() => setMode("list")}>Question list</button></div>
          <span className="row tight" data-guide="chat.keep"><Button variant="ghost" size="icon-sm" title="New chat" disabled={busy} onClick={() => { clear(); setMode("chat") }} aria-label="New chat"><SquarePen /></Button>
            <Button variant="ghost" size="icon-sm" title="Earlier chats" onClick={() => use("earlier")} aria-label="Earlier chats"><History /></Button>
            <Button variant="ghost" size="icon-sm" title={chat.length ? "Make test questions or training examples from this chat" : "Ask something first. Then you can make test questions or training examples from this chat"} disabled={busy || !chat.length} onClick={() => use("collect")} aria-label="Make test questions or training examples from this chat"><ListPlus /></Button></span>
          <Button variant="ghost" size="icon-sm" title="Show or hide how an answer was made" aria-pressed={panel} onClick={() => setPanel(!panel)} aria-label="Show or hide how an answer was made"><PanelRight /></Button></Group>
        <Organised /></div>
      {compare && <button className="comparison" onClick={() => open("Models")}>{settings.targets.map(t => display(t, models)).join(" vs ")} · Same prompt, separate answers</button>}
      <div className="conversation" hidden={!list}><Bulk parameters={() => open("Parameters")} chooseModels={() => open("Models")} /></div>
      <div className="conversation" hidden={list} onScroll={e => { const el = e.currentTarget; follow.current = el.scrollHeight - el.scrollTop - el.clientHeight < 80 }}>
        {lost && <p className="notice chatNote" role="alert">{lost}</p>}{reading && !chat.length ? <p className="chatWait" role="status"><LoaderCircle className="spin stInline" /> Opening your chat…</p> : chat.length === 0 ? <div className="welcome"><Wave />
          <h1>What should we test?</h1>
          <p>{view ? <>{view.experiment.question || view.experiment.name}</> : "Talk to a plain model, or load an experiment to work with its models, facts and tests."}</p>
          <div className="suggestions" data-guide="chat.ideas">{ideas?.map(({ id, icon: Icon, name, text, expected }) => <button key={id} title={text} disabled={busy} onClick={() => { write(text); expectAnswer(expected); field.current?.focus() }}><Icon />{name}<ArrowUpRight /></button>)}
            {ideas?.length === 0 && <button onClick={() => go("Experiment", "data")}><Plus />Add questions to this experiment<ArrowUpRight /></button>}</div></div> :
          <div className="thread">{chat.map(({ prompt: said, expected: right, results }, i) => <div key={i}>
            <Message align="end"><MessageContent><Bubble variant="secondary"><BubbleContent>{said}</BubbleContent></Bubble>
              <div className="row turnTools"><CopyButton size="xs" text={said} /><Button size="icon-xs" variant="ghost" title="Edit and ask again" disabled={busy} onClick={() => { write(said); expectAnswer(right ?? ""); setChat(chat.slice(0, i)); field.current?.focus() }} aria-label="Edit and ask again"><Pencil /></Button></div></MessageContent></Message>
            <div className={results.length > 1 ? "pair" : ""}>{results.map(r => r && <Message key={r.id}><MessageContent>
              <MessageHeader><button className={"row" + (active?.id === r.id ? " chosen" : "")} title="Show how this answer was made" onClick={() => { inspect(r); setPanel(true) }}><Box />{display(r.target, models)} <ArrowUpRight /></button></MessageHeader>
              <Bubble variant="ghost"><BubbleContent>{r.answer ? raw ? r.answer : <Markdown text={r.answer} /> : r.status === "running" ? <span className="muted">{r.trace.at(-1)?.label ?? "Starting"}…</span> : r.trace.at(-1)?.detail || r.status}</BubbleContent></Bubble>
              <div className="row meta">{r.status === "running" ? <LoaderCircle className="spin" /> : r.status}{r.metrics.tokens_s != null && <span>{r.metrics.tokens_s} tok/s · {r.metrics.latency_ms} ms</span>}
                {!!r.judgement?.checks.length && <strong className={r.judgement.checks.every(c => c.ok) ? "complete" : "failed"}>{r.judgement.checks.every(c => c.ok) ? "Checks passed" : "Checks failed"}</strong>}
                {r.judgement?.error && <strong className="failed">{r.judgement.error}</strong>}
                {r.judgement?.assisted && <span>Rules say {r.judgement.assisted.decision}</span>}{score(r) != null && <strong className={score(r) ? "complete" : "failed"}>{score(r) ? "Matches the expected answer" : "Differs from the expected answer"}</strong>}
                {r.status !== "running" && <span className="row turnTools"><CopyButton size="xs" text={r.answer} /><Button variant="ghost" size="icon-xs" title={raw ? "Show formatted answers" : "Show answers as plain text"} aria-pressed={raw} onClick={() => setRaw(!raw)} aria-label={raw ? "Show formatted answers" : "Show answers as plain text"}><Code /></Button>{i === chat.length - 1 && <Button size="icon-xs" variant="ghost" title="Ask again with the current settings" disabled={busy} onClick={() => ask(said, right ?? "", chat.slice(0, -1))} aria-label="Ask again with the current settings"><RotateCcw /></Button>}</span>}</div>
            </MessageContent></Message>)}</div></div>)}<div ref={bottom} /></div>}
      </div>
      <div className="dock" hidden={list}>
        {active?.request.op === "load" && <p className="loadInfo">{active.status === "failed" ? active.trace.at(-1)?.detail : active.status === "running" ? "Loading the model…" : display(active.target, models) + " · " + active.status}</p>}
        {expected && <button className="row verify" onClick={() => open("Parameters")}><CheckCircle2 />Expected answer · {expected}</button>}
        <form onSubmit={e => { e.preventDefault(); submit() }}>
          <Textarea ref={field} value={prompt} maxLength={32000} aria-label="Prompt" placeholder={"Message " + title(a, models) + "…"} onChange={e => write(e.target.value)} onKeyDown={e => { if (e.key === "Enter" && !e.shiftKey && !e.nativeEvent.isComposing) { e.preventDefault(); e.currentTarget.form?.requestSubmit() } }} />
          <div className="row">
            <label data-guide="chat.graph" className={"row graphSwitch " + (graphOn ? "on" : "")} title={graphId ? "Add facts from this experiment's graph to the prompt" : "This experiment has no graph"}><Network />Graph context<Switch size="sm" disabled={busy || !graphId || needsPerson} checked={graphOn} onCheckedChange={setGraphOn} /></label>
            <Button type="button" data-guide="chat.parameters" className="params" variant="ghost" onClick={() => open("Parameters")}><SlidersHorizontal />Parameters</Button>
            <Button type="button" data-guide="chat.capabilities" className={"params " + (on.length ? "on" : "")} variant="ghost" onClick={() => open("Capabilities")}><Puzzle />{on.length ? `${person ? person.name + " · " : ""}${on.length} on` : "Capabilities"}</Button>
            {busy ? <Button type="button" className="submit" disabled={stopping} aria-label="Stop" onClick={() => { setStopping(true); cancel() }}><Square fill="currentColor" /></Button> : <Button className="submit" type="submit" disabled={!online || !prompt.trim()} aria-label="Send"><ArrowUp /></Button>}
          </div>
        </form>
        <div className="foot row spread"><span>{loaded.length ? loaded.map(t => display(t, models)).join(" and ") + " in memory" : current && !current.ready ? "This model is not on this computer" : "Loads on first prompt"}</span><span><kbd>Enter</kbd> send <kbd>Shift + Enter</kbd> new line</span></div>
      </div>
    </main>
    {details && current && <ModelDetails model={current} close={() => showDetails(false)} />}
    {tool === "plan" && view && <Plan view={view} board={board} close={() => use("")} take={t => setTarget(0, { ...plain(models.find(m => m.id === t.model)), adapter: t.adapter })} />}
    {tool === "change" && <Change target={a} model={current} close={() => use("")} capabilities={() => { use(""); open("Capabilities") }} canCollect={chat.length > 0} collect={() => use("collect")} />}
    {tool === "earlier" && <Earlier experiment={key} current={ident} close={() => use("")} removed={id => { if (id === ident) clear() }} open={id => { use(""); setMode("chat"); follow.current = true; read(id) }} />}
    {tool === "collect" && <Collect chat={chat} close={() => use("")} listed={id => { use(""); openList(id); setMode("list") }} />}
    {panel && !list && <><button className="backdrop" aria-label="Close inspector" onClick={() => setPanel(false)} /><Inspector graph={graph} run={active} online={online} expand={() => go("Knowledge graph")} /></>}
    <Dialog open={!!dialog} onOpenChange={v => !v && open("")}><DialogContent className="sm:max-w-2xl">
      <DialogTitle>{dialog}</DialogTitle>
      <DialogDescription>{dialog === "Models" ? "Choose the model that answers and how it is loaded. With up to six models, every one of them gets the same question, and the answers stand side by side. Nothing here changes a model file." : dialog === "Parameters" ? "These settings decide how the next answer is written, for example how long it may be and how much chance there is in it. Answers that are already there keep their own settings." : "A capability adds something to the model that your experiment has prepared, such as facts from a graph or a check of the answer. Ask once with everything off, so that you know what the plain model does. Then switch on one at a time and compare."}</DialogDescription>
      {dialog === "Models" ? <>
        {settings.targets.map((t, i) => <Selector key={i} label={compare ? "Model " + "ABCDEF"[i] : "Model"} value={t} onChange={t => setTarget(i, t)} remove={compare ? () => update({ targets: settings.targets.filter((_, j) => j !== i) }) : undefined} />)}
        <div className="row spread wrap"><div className="row"><Button variant="secondary" disabled={settings.targets.length > 5} onClick={() => update({ targets: [...settings.targets, { ...settings.targets.at(-1)! }] })}><Plus />Add a model</Button><Button variant="secondary" disabled={!online || busy || !current?.ready} onClick={loadNow}><Play />Load now</Button></div>
          {compare && <label className="row toggle"><Switch checked={settings.parallel} onCheckedChange={v => update({ parallel: v })} />Answer at the same time when they fit</label>}<Button onClick={() => open("")}>Done</Button></div>
      </> : dialog === "Capabilities" ? <>
        {needsPerson && <div className="row wrap"><Label text="Association"><Pick value={settings.org} onChange={e => update({ org: e.target.value, member: "", techniques: [] })}>{view!.scopes.map(s => <option key={s.id} value={s.id}>{s.name}</option>)}</Pick></Label>
          <Label text="Member" tip="These capabilities look up one member's records. Choose nobody for a normal chat."><Pick value={settings.member} onChange={e => update(e.target.value ? { member: e.target.value, graph: null } : { member: "", techniques: [] })}><option value="">Nobody</option>{scope?.members.map(m => <option key={m.id} value={m.id}>{m.name}</option>)}</Pick></Label></div>}
        {usable.length && (!needsPerson || person) ? <><div className="row"><Button size="sm" variant="secondary" onClick={() => update({ techniques: usable.map(t => t.id) })}>All on</Button><Button size="sm" variant="secondary" onClick={() => update({ techniques: [] })}>All off</Button></div><Toggles items={usable} value={on} onChange={techniques => update({ techniques })} /></> : <p>{needsPerson ? "Choose a member first." : view ? "This experiment has no capability that is ready to use." : "Load an experiment to use its capabilities."}</p>}
        <div className="row spread">{view ? <Button variant="secondary" onClick={() => { open(""); go("Experiment", "capabilities") }}>Add or edit capabilities</Button> : <span />}<Button onClick={() => open("")}>Done</Button></div>
      </> : <Parameters expected={expected} expect={expectAnswer} done={() => open("")} />}
    </DialogContent></Dialog>
  </>
}

const numbers = [
  ["temperature", "Temperature", 0, 2, .1, "How much chance there is in the choice of each word. 0 always takes the likeliest word, so tests can be repeated. Higher is more varied."],
  ["limit", "Longest answer, in tokens", 1, 8000, 1, "Writing stops here even in the middle of a sentence. A token is about three quarters of a word."],
  ["seed", "Seed", 0, 2147483647, 1, "The starting point for chance. The same seed and settings give the same answer. It has no effect at temperature 0."],
] as const
const optional = [
  ["top_p", "Top-p", .01, 1, .01, "Only consider the likeliest words that together reach this share. Lower is safer, higher is more varied. Needs a temperature above 0."],
  ["top_k", "Top-k", 0, 1000, 1, "Only consider this many of the likeliest words. Needs a temperature above 0."],
  ["min_p", "Min-p", 0, 1, .01, "Ignore words less likely than this share of the likeliest one. Needs a temperature above 0."],
  ["repetition_penalty", "Repetition penalty", .5, 2, .05, "Above 1 makes repeating words less likely. Too high damages normal sentences."],
] as const
function Parameters({ expected, expect, done }: { expected: string; expect: (v: string) => void; done: () => void }) {
  const { settings, update } = useLab()
  return <Tabs defaultValue="Basic" className="tabbed"><TabsList>{["Basic", "Advanced"].map(t => <TabsTrigger key={t} value={t}>{t}</TabsTrigger>)}</TabsList>
    <TabsContent value="Basic" className="stack">
      <div className="fields">{numbers.map(([k, name, min, max, step, tip]) => <Label key={k} text={name} tip={tip}><Input aria-label={name} type="number" value={settings[k]} min={min} max={max} step={step} onChange={e => update({ [k]: e.target.value === "" ? min : +e.target.value })} /></Label>)}</div>
      <Label text="Expected answer (optional)" tip="Compared with the next answer. Capital letters are ignored, everything else must match."><Input aria-label="Expected answer" value={expected} onChange={e => expect(e.target.value)} /></Label></TabsContent>
    <TabsContent value="Advanced" className="stack">
      <Label text="System prompt" tip="Instructions the model reads before your question. It is sent with every prompt in this chat and recorded with each answer."><Textarea aria-label="System prompt" value={settings.system} onChange={e => update({ system: e.target.value })} /></Label>
      <div className="fields">{optional.map(([k, name, min, max, step, tip]) => <Label key={k} text={name} tip={tip}><Input aria-label={name} type="number" placeholder="Model's own" value={settings[k] ?? ""} min={min} max={max} step={step} onChange={e => update({ [k]: e.target.value === "" ? null : +e.target.value })} /></Label>)}
        <Label text="Stop at these words" tip="Writing stops as soon as one of these appears. Separate them with commas."><ListInput value={settings.stop} onChange={stop => update({ stop })} /></Label></div></TabsContent>
    <div className="row spread"><Tip title="Where settings are kept">The settings are kept in this browser tab, also when you refresh the page. They go back to the start when you load another experiment. Each answer keeps a full record of the settings that made it.</Tip><Button onClick={done}>Done</Button></div></Tabs>
}
