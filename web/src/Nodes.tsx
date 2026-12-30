/* What the Visualizer draws: layers, the two ends, and the parts inside one layer. */
import { memo } from "react"
import { BaseEdge, Handle, Position, getBezierPath, type Edge, type EdgeProps, type Node, type NodeProps } from "@xyflow/react"
import { Copy, Eye, FileOutput, Shuffle, TextCursorInput } from "lucide-react"
import { million, percent, type LayerReport, type Numbers } from "./types"
import type { Inside, Item } from "./design"

export type LayerNode = Node<{ item: Item; layer?: LayerReport["layers"][0]; place: number; back: boolean; tone: string; label: string; attention: number; mlp: number; moved: boolean; open: () => void }, "layer">
export type EndNode = Node<{ name: string; detail: string; back: boolean; out: boolean }, "end">
export type PartNode = Node<{ part: Inside; numbers: Numbers[]; busy: boolean; back: boolean }, "part">
export type StepNode = Node<{ sign: string; title: string; back: boolean }, "step">
export type AnyNode = LayerNode | EndNode | PartNode | StepNode

const Ports = ({ back = false }: { back?: boolean }) => <><Handle type="target" isConnectable={false} position={back ? Position.Right : Position.Left} /><Handle type="source" isConnectable={false} position={back ? Position.Left : Position.Right} /></>

export const LayerBox = memo(function LayerBox({ data, selected }: NodeProps<LayerNode>) {
  const { item, layer, place, tone, label } = data, out = (p: "attention" | "mlp") => item.off.includes("layer") || item.off.includes(p)
  const far = layer?.type === "full_attention"
  return <div className={`layerBox ${tone} ${item.gone ? "gone" : ""} ${item.off.includes("layer") ? "silent" : ""} ${selected ? "picked" : ""}`} onDoubleClick={data.open}>
    <Ports back={data.back} /><header><b>{item.from ? <Shuffle /> : item.uid[0] === "n" ? <Copy /> : null}{item.index}</b><small>{item.gone ? "removed" : label}</small><button className="nodrag" title="Look inside this layer" aria-label={"Look inside layer " + item.index} onClick={e => { e.stopPropagation(); data.open() }}><Eye /></button></header>
    <div className="bubbles"><i className={"att " + (far ? "far " : "") + (out("attention") ? "off" : "")} style={{ flexGrow: data.attention }}><span>Attention</span></i><i className={"mlp " + (out("mlp") ? "off" : "")} style={{ flexGrow: data.mlp }}><span>Feed-forward</span></i></div>
    <footer>{item.from ? "from " + item.from : data.moved ? "now " + place : layer ? million(layer.parameters) : ""}{layer?.borrows && <em title="Uses the attention memory of an earlier layer">shares</em>}</footer></div>
})
export const EndBox = memo(function EndBox({ data }: NodeProps<EndNode>) {
  return <div className="endBox"><Ports back={data.back} />{data.out ? <FileOutput /> : <TextCursorInput />}<strong>{data.name}</strong><small>{data.detail}</small></div>
})
export const Bars = ({ bars }: { bars: number[] }) => <svg className="bars" viewBox={`0 0 ${bars.length * 3} 26`} preserveAspectRatio="none" aria-hidden>{bars.map((b, i) => <rect key={i} x={i * 3} y={26 - Math.max(.6, b * 26)} width="2.2" height={Math.max(.6, b * 26)} rx=".8" />)}</svg>
export const PartBox = memo(function PartBox({ data, selected }: NodeProps<PartNode>) {
  const { part, numbers, busy } = data, main = part.tensors.find(t => t.shape.length > 1) ?? part.tensors[0], n = numbers.find(x => x.name === main.name) ?? numbers[0]
  return <div className={`partBox ${part.lane} ${selected ? "picked" : ""}`}><Ports back={data.back} /><strong>{part.name}</strong><code>{main.shape.join(" × ")}</code>{n ? <Bars bars={n.bars} /> : busy && main.shape.length > 1 ? <span className="shimmer" /> : null}<small>{main.dtype}{n && ` · −${percent(n.error_4)} at 4 bit`}</small></div>
})
export const StepBox = memo(function StepBox({ data }: NodeProps<StepNode>) { return <div className="stepBox" title={data.title}><Ports back={data.back} />{data.sign}</div> })
export const nodeTypes = { layer: LayerBox, end: EndBox, part: PartBox, step: StepBox }

/* The line from one layer to the next. The dots show the direction. */
function Flow({ id, sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, data }: EdgeProps<Edge<{ kind?: string }>>) {
  const [path] = getBezierPath({ sourceX, sourceY, targetX, targetY, sourcePosition, targetPosition, curvature: .32 })
  return <><BaseEdge id={id} path={path} className={"wire " + (data?.kind ?? "")} />{data?.kind !== "skip" && <path d={path} className="current" />}</>
}
/* The shortcut around a part. It carries the text on unchanged, and the part only adds to it. */
function Arc({ id, sourceX, sourceY, targetX, targetY }: EdgeProps) {
  const down = targetY > sourceY + 200, top = down ? sourceY + 215 : Math.min(sourceY, targetY) - 168
  if (down) return <BaseEdge id={id} path={`M${sourceX},${sourceY} C${sourceX + 70},${top} ${targetX + 90},${top - 40} ${targetX},${targetY}`} className="wire arc" />
  return <BaseEdge id={id} path={`M${sourceX},${sourceY} C${sourceX + 30},${top} ${targetX - 30},${top} ${targetX},${targetY}`} className="wire arc" />
}
export const edgeTypes = { flow: Flow, arc: Arc }

const W = 158, H = 108
/* Attention runs to the right. The feed-forward part runs back underneath it. */
const at = (column: number, row: number) => { const back = column > 6; return { position: { x: (back ? 13 - column : column) * W, y: row * H + (back ? 4.1 * H : 0) }, back } }
const signs = [["match", "×", "Compares every query with every key and collects the values of the best matches.", 3, 1], ["add1", "+", "Adds what attention found to the text as it was.", 6, 1], ["times", "×", "The gate decides how much of each channel passes.", 9, 1], ["add2", "+", "Adds what the feed-forward part found.", 12, 1]] as const
/* One layer drawn from its tensors. A part that this family does not have is left out and the line goes on. */
export function drawInside(parts: Inside[], numbers: Numbers[], busy: boolean): { nodes: AnyNode[]; edges: Edge[] } {
  const have = new Map(parts.map(p => [p.id, p])), nodes: AnyNode[] = [], edges: Edge[] = []
  const lock = { draggable: false, deletable: false, connectable: false } as const
  nodes.push({ id: "in", type: "end", position: at(0, 1).position, data: { name: "From the layer before", detail: "one row of numbers per word", back: false, out: false }, selectable: false, ...lock })
  for (const p of parts) nodes.push({ id: p.id, type: "part", position: at(p.column, p.row).position, data: { part: p, back: at(p.column, p.row).back, numbers: numbers.filter(n => p.tensors.some(t => t.name === n.name)), busy }, ...lock })
  for (const [id, sign, title, column, row] of signs) nodes.push({ id, type: "step", position: { x: at(column, row).position.x + 42, y: at(column, row).position.y + 26 }, data: { sign, title, back: column > 6 }, selectable: false, ...lock })
  nodes.push({ id: "out", type: "end", position: at(13, 1).position, data: { name: "To the next layer", detail: "the same row, changed a little", back: true, out: true }, selectable: false, ...lock })
  const line = (source: string, target: string, type = "flow") => edges.push({ id: source + ">" + target, source, target, type, selectable: false })
  const chain = (...ids: string[]) => { const real = ids.filter(i => have.has(i) || ["in", "out", "match", "add1", "times", "add2"].includes(i)); real.slice(1).forEach((id, i) => line(real[i], id)) }
  const first = have.has("norm1") ? "norm1" : "in", second = have.has("norm3") ? "norm3" : "add1"
  chain("in", "norm1"); for (const x of ["q", "k", "v"]) if (have.has(x)) { line(first, x); line(x, "match") }
  chain("match", "o", "norm2", "add1"); chain("add1", "norm3")
  for (const x of ["gate", "up", "router"]) if (have.has(x)) { line(second, x); line(x, "times") }
  chain("times", "down", "norm4", "add2", "out"); line("in", "add1", "arc"); line("add1", "add2", "arc")
  if (have.has("extra")) line("extra", "out")
  return { nodes, edges }
}
