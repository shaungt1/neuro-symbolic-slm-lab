import { Activity, AudioLines, Check, ChevronDown, CircleDashed, Dot, Gauge, MemoryStick, Network, Timer, Workflow, Zap } from "lucide-react"
import { Collapsible, CollapsibleContent, CollapsibleTrigger } from "@/components/ui/collapsible"
import { GraphView } from "./Graph"
import { Tip } from "./parts"
import type { Graph, Run } from "./types"

const measures = [
  [Timer, "Latency", "latency_ms", "ms", "From sending the prompt to the last word. Loading the model is not included."],
  [Zap, "Throughput", "tokens_s", "tok/s", "Tokens written per second, measured on this answer."],
  [AudioLines, "Output tokens", "output_tokens", "", "Length of the answer. A token is about three quarters of a word."],
  [MemoryStick, "GPU peak", "peak_gpu_mb", "MiB", "The most GPU memory used while answering. PyTorch reports its own use. For GGUF models it is the model server's use."],
  [Gauge, "Process memory", "rss_mb", "MiB", "Normal memory the lab's own process holds."],
] as const

export function Inspector({ graph, run, expand, online }: { graph?: Graph; run?: Run; expand: () => void; online: boolean }) {
  const metrics = run?.metrics
  const rows = run?.trace ?? (online ? [{ label: "API connected", detail: "Local FastAPI", ms: null }, ...(graph ? [{ label: "Graph available", detail: `${graph.nodes.length} things · ${graph.edges.length} links`, ms: null }] : [])] : [])
  return <aside data-guide="chat.inspector" aria-label="How the answer was made"><h2 className="sr-only">How the answer was made</h2>
    {graph ? <GraphView graph={graph} expand={expand} /> : <section><h3><Network />Knowledge graph</h3><p className="small">No graph here. It appears when the loaded experiment has one.</p></section>}
    <section className="trace">
      <div className="row spread"><h3><Workflow />Execution trace<Tip title="Execution trace">Each step the lab took for the chosen answer, in order, with the time since the start. Open a step to see exactly what was used, such as the facts and the full prompt. Click a model's name in the chat to choose another answer.</Tip></h3><span className={"state " + (run?.status ?? "")}><i />{run?.status ?? "Idle"}</span></div>
      <div className="steps">{rows.map((r, i) => <Collapsible key={i} className="event">
        <CollapsibleTrigger disabled={!r.detail} className="row"><span className="check">{r.label === "Error" ? <Dot /> : <Check />}</span>{r.label}{r.detail && <ChevronDown />}<small>{r.ms !== null ? r.ms + " ms" : ""}</small></CollapsibleTrigger>
        <CollapsibleContent><pre>{r.detail}</pre></CollapsibleContent>
      </Collapsible>)}
        {(!run || run.status === "running") && <div className="row pending"><CircleDashed />{run ? "Processing…" : online ? "Awaiting prompt" : "Waiting for API"}</div>}</div>
    </section>
    <section className="metrics">
      <h3><Activity />Run metrics<Tip title="Run metrics">Measured on this computer for the chosen answer. {run?.beside ? "Other models were answering at the same time, so speed is lower than when it runs alone. " : ""}For fair speed comparisons use the Tests page, which runs one model at a time.</Tip></h3>
      {measures.map(([Icon, label, key, unit, tip]) => <div className="row" key={label}><Icon />{label}<Tip title={label}>{tip}</Tip><code>{metrics?.[key] ?? "—"} <span>{unit}</span></code></div>)}
    </section></aside>
}
