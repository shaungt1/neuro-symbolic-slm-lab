/* "How it works": the documentation, one chapter at a time, and the same chapter in a dialog beside the work itself. */
import { useState } from "react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Markdown } from "./Markdown"
import { Picture } from "./Pictures"
import { Problem } from "./parts"
import { taskOf, type Manual, type Task } from "./manual"

function Chapter({ manual, task, way }: { manual: Manual; task: Task; way: string }) {
  const [shown, show] = useState(way), id = task.ways.some(w => w.id === shown) ? shown : task.ways[0].id
  return <div className="stack"><p>{task.what}</p><Picture kind={task.picture} />
    {task.ways.length > 1 && <div className="chips" role="group" aria-label="Ways to do it">{task.ways.map(w => <button key={w.id} className={"chip" + (w.id === id ? " on" : "")} aria-pressed={w.id === id} onClick={() => show(w.id)}>{w.name}</button>)}</div>}
    {task.ways.length > 1 && <p>{task.ways.find(w => w.id === id)!.note}</p>}
    <Markdown text={manual.chapters[id] ?? ""} /></div>
}

export function Explained({ manual, id, close }: { manual: Manual; id: string; close: () => void }) {
  const task = taskOf(manual, id)
  if (!task) return null
  return <Dialog open onOpenChange={v => !v && close()}><DialogContent className="reader sm:max-w-3xl"><DialogTitle>{task.name}</DialogTitle>
    <DialogDescription>What it is, what happens inside the model, every setting, and how it can go wrong.</DialogDescription>
    {manual.chapters[id] ? <Chapter key={id} manual={manual} task={task} way={id} /> : <p>{task.what}</p>}
    <div className="row"><Button variant="secondary" onClick={close}>Close</Button></div></DialogContent></Dialog>
}

export function HowItWorks({ manual, problem, known }: { manual: Manual; problem: string; known: boolean }) {
  const [at, go] = useState("page"), task = manual.tasks.find(t => t.id === at)
  if (!known) return <section><h2>How it works</h2><p>The documentation is part of the lab program. The lab that is running now was started before it was added. Stop the lab and start it again, and it appears here. The same text is in the file <code>docs/guides/PIPELINES.md</code>.</p><Problem text={problem} /></section>
  const groups = [...new Set(manual.tasks.map(t => t.group))]
  const link = (id: string, name: string) => <button key={id} className={at === id ? "on" : ""} aria-current={at === id ? "page" : undefined} onClick={() => go(id)}>{name}</button>
  return <div className="pipeline plDocs"><nav className="side" aria-label="Chapters"><div><small>Start here</small>{link("page", "How the page works")}{link("words", "Words explained")}</div>
    {groups.map(g => <div key={g}><small>{g}</small>{manual.tasks.filter(t => t.group === g).map(t => link(t.id, t.name))}</div>)}</nav>
    <section>{at === "page" ? <><h2>How pipelines work</h2><Markdown text={manual.intro} /></> :
      at === "words" ? <><h2>Words explained</h2><p>The words on this page, in plain language.</p><dl className="plWords">{manual.words.map(w => <div key={w.word}><dt>{w.word}</dt><dd>{w.means}</dd></div>)}</dl></> :
        task && <><h2>{task.name}</h2><Chapter key={task.id} manual={manual} task={task} way={task.ways[0].id} /></>}</section></div>
}
