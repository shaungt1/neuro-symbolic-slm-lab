/* "How it works" of Tests: the documentation, one chapter at a time. */
import { useState } from "react"
import { Markdown } from "./Markdown"
import { Problem } from "./parts"
import { Certainty, GoalPicture } from "./TestPictures"
import type { Guide } from "./testing"

export function TestManual({ guide, known, problem }: { guide: Guide; known: boolean; problem: string }) {
  const [at, go] = useState("page"), goal = guide.goals.find(g => g.id === at), chapter = guide.chapters.find(c => c.id === at)
  if (!known) return <section><h2>How it works</h2><p>The documentation is part of the lab program. The lab that is running now was started before it was added. Stop the lab and start it again, and it appears here. The same text is in the file <code>docs/guides/TESTS.md</code>.</p><Problem text={problem} /></section>
  const link = (id: string, name: string) => <button key={id} className={at === id ? "on" : ""} aria-current={at === id ? "page" : undefined} onClick={() => go(id)}>{name}</button>
  return <div className="pipeline plDocs"><nav className="side" aria-label="Chapters"><div><small>Start here</small>{link("page", "How tests work")}{link("words", "Words explained")}</div><div><small>What you can find out</small>{guide.goals.map(g => link(g.id, g.name))}</div><div><small>In detail</small>{guide.chapters.filter(c => c.id !== "page").map(c => link(c.id, c.name))}</div></nav>
    <section>{at === "words" ? <><h2>Words explained</h2><dl className="plWords">{guide.words.map(w => <div key={w.word}><dt>{w.word}</dt><dd>{w.means}</dd></div>)}</dl></> : goal ? <><h2>{goal.name}</h2><GoalPicture kind={goal.picture} /><Markdown text={goal.chapter} />{goal.id === "adds" && <><h3>The combinations</h3><p>What gets run for each way of putting capabilities into a test, and what the comparison between them can tell you. Choosing more of them means more runs over the same questions.</p><dl className="plWords">{guide.plans.map(p => <div key={p.id}><dt>{p.name}</dt><dd>{p.what}</dd></div>)}</dl></>}</> :
      chapter && <><h2>{chapter.name}</h2>{at === "page" && <Certainty />}<Markdown text={chapter.text} /></>}</section></div>
}
