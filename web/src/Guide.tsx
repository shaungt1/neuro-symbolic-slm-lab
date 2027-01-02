/* The guide of a page: a panel that explains it, and a walkthrough that points at its real parts.
   All text comes from lab/guides/. This file knows nothing about any single page. */
import { useEffect, useState } from "react"
import { motion } from "motion/react"
import { ChartNoAxesColumn, CircleHelp, FolderInput, Box, Locate, MousePointerClick, Network, Route, Save, Wrench, type LucideIcon } from "lucide-react"
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from "@/components/ui/accordion"
import { Button } from "@/components/ui/button"
import { Sheet, SheetContent, SheetDescription, SheetTitle } from "@/components/ui/sheet"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { find, markSeen, useGuides, type GuideIcon, type GuidePart, type PageGuide } from "./guides"
import { Problem } from "./parts"
import { Tour } from "./Tour"

const icons: Record<GuideIcon, LucideIcon> = { question: CircleHelp, collect: FolderInput, model: Box, graph: Network, change: Wrench, test: ChartNoAxesColumn, save: Save }

/* How the page works, as boxes with something travelling through them. It stands still for people who asked for less motion. */
export function Flow({ boxes }: { boxes: PageGuide["flow"] }) {
  return <ol className="gdFlow">{boxes.map((b, i) => { const Icon = icons[b.icon] ?? CircleHelp; return <motion.li key={b.name} initial={{ opacity: 0, x: 14 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: .1 + i * .09, type: "spring", stiffness: 240, damping: 26 }}>
    <span className="gdIcon" aria-hidden><Icon /></span>
    {i < boxes.length - 1 && <span className="gdLine" aria-hidden><motion.span className="gdDot" animate={{ top: ["0%", "100%"], opacity: [0, 1, 1, 0] }} transition={{ duration: 1.1, delay: .9 + i * 1.1, repeat: Infinity, repeatDelay: (boxes.length - 2) * 1.1 + .6, ease: "easeInOut" }} /></span>}
    <div><strong>{b.name}</strong><p>{b.what}</p></div></motion.li> })}</ol>
}

export function Guide({ page, close }: { page: string; close: () => void }) {
  const { guides, problem } = useGuides(), guide = guides?.find(g => g.page === page)
  const [here, setHere] = useState<GuidePart[]>([]), [tab, setTab] = useState("how")
  const [tour, walk] = useState<{ parts: GuidePart[]; from: number }>()
  useEffect(() => markSeen(page), [page])
  /* Which parts are on the screen now. The page below may still be loading, so look again while the panel is open. */
  useEffect(() => {
    if (!guide || tour) return
    const look = () => setHere(old => { const now = guide.parts.filter(p => find(p.at)); return now.length === old.length && now.every((p, i) => p === old[i]) ? old : now })
    look(); const t = setInterval(look, 700); return () => clearInterval(t)
  }, [guide, tour])
  if (tour) return <Tour parts={tour.parts} from={tour.from} title={guide!.name} close={close} />
  const show = (p?: GuidePart) => walk({ parts: here, from: p ? here.indexOf(p) : 0 })
  return <Sheet open onOpenChange={v => !v && close()}><SheetContent className="gdPanel">
    <div className="gdHead"><small>{guide?.section ?? "Guide"}</small><SheetTitle>{guide?.name ?? page}</SheetTitle>
      <SheetDescription>{guide?.purpose ?? (problem ? "The guide could not be read." : "Reading the guide…")}</SheetDescription></div>
    {problem && <div className="gdBody"><Problem text={problem} /><p>The guide is part of the lab program. If the lab was started before this page was added, stop it and start it again. The same text is in the file <code>docs/guides/HANDBOOK.md</code>.</p></div>}
    {guide && <Tabs value={tab} onValueChange={setTab} className="tabbed gdTabs"><TabsList><TabsTrigger value="how">How it works</TabsTrigger><TabsTrigger value="parts">Parts</TabsTrigger><TabsTrigger value="tasks">Step by step</TabsTrigger><TabsTrigger value="words">Words and rules</TabsTrigger></TabsList>
      <TabsContent value="how" className="gdBody"><p>{guide.when}</p>
        {here.length > 0 && <button className="gdStart" onClick={() => show()}><span aria-hidden><Route /></span><span><strong>Walk me through this page</strong><small>{here.length} stops. Each one points at the real part of the page. Nothing is changed.</small></span></button>}
        <Flow boxes={guide.flow} /></TabsContent>
      <TabsContent value="parts" className="gdBody"><p>Every part of the page, what it is, and how to use it.</p>
        <Accordion type="single" collapsible>{guide.parts.map(p => <AccordionItem key={p.at} value={p.at}><AccordionTrigger>{p.name}</AccordionTrigger><AccordionContent><p>{p.what}</p><p>{p.how}</p>
          {here.includes(p) ? <Button size="sm" variant="secondary" onClick={() => show(p)}><Locate />Show me where it is</Button> : <p className="small">It is not on the screen at the moment. It appears when the page needs it.</p>}</AccordionContent></AccordionItem>)}</Accordion></TabsContent>
      <TabsContent value="tasks" className="gdBody"><Accordion type="single" collapsible defaultValue={guide.tasks[0].name}>{guide.tasks.map(t => <AccordionItem key={t.name} value={t.name}><AccordionTrigger><span className="row"><MousePointerClick />{t.name}</span></AccordionTrigger><AccordionContent><ol className="gdSteps">{t.steps.map(s => <li key={s}>{s}</li>)}</ol></AccordionContent></AccordionItem>)}</Accordion></TabsContent>
      <TabsContent value="words" className="gdBody"><h3>Good to know</h3><p>Things about this part of the lab that are easy to get wrong, and what to do instead. Read them once; they save a run each.</p><ul className="gdRules">{guide.rules.map(r => <li key={r}>{r}</li>)}</ul>
        {guide.words.length > 0 && <><h3>Words explained</h3><p>Every term this part of the lab uses that does not mean in here quite what it means elsewhere. If a label on a screen reads oddly, it is probably in this list.</p><dl className="gdWords">{guide.words.map(w => <div key={w.word}><dt>{w.word}</dt><dd>{w.means}</dd></div>)}</dl></>}
        {guide.files.length > 0 && <><h3>Where it is kept</h3><p>The files this part of the lab writes, and what each one holds. Useful when you want to read a result outside the lab or hand it to somebody else.</p><dl className="gdWords">{guide.files.map(f => <div key={f.what}><dt>{f.what}</dt><dd><code>{f.where}</code></dd></div>)}</dl></>}
        {guide.more.length > 0 && <><h3>Read more</h3><p>These documents are in the lab's folder: {guide.more.map((m, i) => <span key={m}>{i > 0 && ", "}<code>{m}</code></span>)}.</p></>}</TabsContent></Tabs>}
  </SheetContent></Sheet>
}
