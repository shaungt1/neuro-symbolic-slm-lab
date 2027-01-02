/* The tools of an experiment. First the ones that only this experiment has, then the ones every experiment has.
   Each tool says what it does, what it needs and what you get, before you open it. */
import { useState, type ReactNode } from "react"
import { BarChart3, Bot, DownloadCloud, Eye, FileCode2, FileText, Hash, Network, PackageOpen, PenLine, ShieldCheck, type LucideIcon } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { CopyButton, Problem, Tip } from "./parts"
import { Build, Quality, Review, Write } from "./Files"
import { DataProfile, PublicSet } from "./Import"
import { Preview } from "./Preview"
import { get, type Held, type View } from "./types"

type Tool = { id: string; name: string; group: string; icon: LucideIcon; what: string; needs: string; gives: string; model: string; missing?: string; wide?: boolean; body: (close: () => void) => ReactNode }

function Brief({ view }: { view: View }) {
  const key = view.experiment.id, [error, setError] = useState("")
  const save = async () => { try { const text = await get<string>(`experiments/${key}/brief`), a = document.createElement("a"); a.href = URL.createObjectURL(new Blob([text], { type: "text/markdown" })); a.download = key + "-data-needed.md"; a.click(); URL.revokeObjectURL(a.href) } catch { setError("The description could not be made. Try again.") } }
  return <><p>Give this text to a person or to any AI. When the files come back, add them on the Data tab as one zip. They are checked before they join.</p><Problem text={error} /><div className="row wrap"><CopyButton label="Copy the description" text={() => get<string>(`experiments/${key}/brief`)} /><Button size="sm" variant="secondary" onClick={save}>Save it as a file</Button></div></>
}

export function ToolsTab({ view, done, open, help }: { view: View; done: (v: View) => void; open: (tab: string) => void; help: () => void }) {
  const [at, set] = useState<string>(), [held, setHeld] = useState<Held>(), e = view.experiment
  const rows = e.resources.filter(r => ["questions", "training", "preferences", "calibration", "examples"].includes(r.kind)).length, tables = e.resources.filter(r => r.kind === "table").length
  const none = "Needs a file with questions or examples. Add one on the Data tab."
  const tools: Tool[] = [
    { id: "check", name: "Check the data", group: "Look at your data", icon: ShieldCheck, what: "Looks for mistakes that make a score meaningless: changed files, answers that break your rules, unfair pairs, and graphs that break their own definitions.", needs: "At least one set of questions", gives: "A list of problems and notes. Nothing is changed.", model: "No model", missing: rows ? undefined : none, body: () => <Quality view={view} /> },
    { id: "profile", name: "See what the data covers", group: "Look at your data", icon: BarChart3, what: "Counts how many questions there are, how long they are, and which answers and topics they cover.", needs: "Questions or examples", gives: "Counts and simple charts that show what is missing.", model: "No model", missing: rows ? undefined : none, body: () => <DataProfile view={view} /> },
    { id: "preview", name: "Preview the capabilities", group: "Look at your data", icon: Eye, what: "Shows exactly what each capability adds to a question, and finds code that stops with an error or rejects a right answer.", needs: "A capability and practice questions", gives: "The full text the model would receive. It gives no score.", model: "No model", missing: !e.capabilities.length ? "Needs a capability. Add one on the Capabilities tab." : !e.resources.some(r => r.kind === "questions" && r.split !== "test") ? "Needs practice questions. Add them on the Data tab." : undefined, wide: true, body: () => <Preview view={view} /> },
    { id: "write", name: "Write a file", group: "Make or bring data", icon: PenLine, what: "Type questions, rules, a graph or a note by hand, starting from an example.", needs: "Nothing", gives: "A new file in this experiment, checked before it is saved.", model: "No model", body: close => <Write view={view} done={done} close={close} /> },
    { id: "graph", name: "Build a knowledge graph", group: "Make or bring data", icon: Network, what: "Joins two tables into one graph. One table lists the things, the other lists how they are linked.", needs: "Two files of the type Table", gives: "A knowledge graph that capabilities can use.", model: "No model", missing: tables < 2 ? `Needs two tables. This experiment has ${tables}. Add them on the Data tab.` : undefined, body: () => <Build view={view} done={done} /> },
    { id: "public", name: "Take questions from a public test set", group: "Make or bring data", icon: DownloadCloud, what: "Fetches rows of a well-known test set, for example to see whether a smaller model can still calculate or follow rules.", needs: "An internet connection", gives: "Questions with answers, which you check before they are added.", model: "No model", body: () => held ? <Review view={view} held={held} setHeld={setHeld} done={done} /> : <PublicSet view={view} onHeld={setHeld} /> },
    { id: "brief", name: "Describe the data that is needed", group: "Work with others", icon: FileText, what: "Describes the files this experiment still needs: the goal, the exact format and the rules for good data.", needs: "Nothing", gives: "A text for another person or AI.", model: "No model", body: () => <Brief view={view} /> },
    { id: "assistant", name: "Draft data with the assistant", group: "Work with others", icon: Bot, what: "A conversation that ends in files. The assistant already knows what this experiment needs.", needs: "A connected assistant", gives: "Draft files, which you check before they are added.", model: "The assistant you connected", body: () => null },
    { id: "export", name: "Export the experiment", group: "Work with others", icon: PackageOpen, what: "Packs the settings, data, documents, tests and chats into one zip.", needs: "Nothing", gives: "A zip without model weights, because they are very large.", model: "No model", body: () => <><p>The zip holds everything of this experiment, also private data. Only give it to people who may see that.</p><div><Button asChild><a href={`/api/experiments/${e.id}/export`} download>Download the zip</a></Button></div></> },
  ]
  const one = tools.find(t => t.id === at), scripts = [...(view.own ?? []).map(id => ["extensions/" + id + ".py", view.offers?.find(k => k.id === id)?.summary ?? "A capability", "Capability"]), ...(view.plugins?.own ?? []).map(n => [`plugins/${n}.py`, "How this experiment asks its questions and marks the answers", e.plugin === n ? "In use" : "Not in use"])]
  const card = (t: Tool) => <li key={t.id} className="stTool"><div className="row"><t.icon aria-hidden /><h4>{t.name}</h4></div><p>{t.what}</p><dl className="stFacts"><div><dt>Needs</dt><dd>{t.needs}</dd></div><div><dt>You get</dt><dd>{t.gives}</dd></div><div><dt>Uses</dt><dd>{t.model}</dd></div></dl>{t.missing && <small className="note">{t.missing}</small>}<div><Button size="sm" variant="secondary" disabled={!!t.missing} aria-label={`Open: ${t.name}`} onClick={() => t.id === "assistant" ? help() : set(t.id)}>Open</Button></div></li>
  return <><section><h3><FileCode2 />Only in this experiment<Tip title="Only in this experiment">
    <p>Code written for this experiment and nothing else. No other experiment is offered it, can name it or can copy it.</p>
    <p>Each one says what it does, what it needs before it will run, and what you get back. Open one to run it.</p>
    <p>To add your own, write it into this experiment's folder and it appears here. A script you run yourself goes on the Code tab instead.</p></Tip></h3><p>Programs kept in the folder of this experiment. No other experiment can see or use them.</p>
      {scripts.map(([file, what, state]) => <div className="fileRow" key={file}><div><strong>{what}</strong><small><code>{file}</code></small></div><span className="tag">{state}</span></div>)}
      {!!view.own_problems?.length && view.own_problems.map(p => <p className="failed" key={p}>This program could not be loaded: {p}</p>)}
      {!scripts.length && <p>None yet. This experiment uses only the shared tools below.</p>}
      <div className="row wrap"><Button size="sm" variant="secondary" onClick={() => open("capabilities")}>Open the capabilities</Button><CopyButton label="Copy the folder" text={view.folder} /></div></section>
    <section><h3><Hash />In every experiment<Tip title="In every experiment">
    <p>Tools the whole lab shares. They are the same everywhere, but each one only ever touches the data of the experiment you have open.</p>
    <p>Use these for the ordinary jobs: checking data, counting tokens, building a graph from tables, describing what is needed to whoever prepares data.</p></Tip></h3><p>Shared tools of the lab. They work only on the data of the experiment that is open, which is now <b>{e.name}</b>.</p>
      {[...new Set(tools.map(t => t.group))].map(g => <div key={g}><h4>{g}</h4><ul className="stTools">{tools.filter(t => t.group === g).map(card)}</ul></div>)}</section>
    {one && (one.id === "write" ? one.body(() => set(undefined)) : <Dialog open onOpenChange={v => { if (!v) { set(undefined); setHeld(undefined) } }}><DialogContent className={"reader " + (one.wide ? "sm:max-w-5xl" : "sm:max-w-3xl")}><DialogTitle>{one.name}</DialogTitle><DialogDescription>{one.what}</DialogDescription>{one.body(() => set(undefined))}</DialogContent></Dialog>)}</>
}
