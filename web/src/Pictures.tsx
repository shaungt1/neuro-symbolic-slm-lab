/* A small drawing of what a piece of work does to a model: before on the left, after on the right. The words below it say
   the same, so nothing is lost for someone who cannot see it. */
import type { ReactNode } from "react"

const ON = "#3f9c8c", DIM = "#3a4453", NEW = "#60e2c5", WARN = "#c98a5b"
type Bar = { fill?: string; off?: boolean; w?: number }
const stack = (x: number, bars: Bar[], width = 62, top = 10, step = 12) => bars.map((b, i) =>
  <rect key={x + "-" + i} x={x} y={top + i * step} width={b.w ?? width} height={step - 4} rx={2.5} fill={b.off ? "none" : b.fill ?? ON} stroke={b.off ? WARN : "none"} strokeDasharray={b.off ? "3 3" : undefined} />)
const full = (n: number, fill?: string): Bar[] => Array.from({ length: n }, () => ({ fill }))
const posts = (x: number, heights: number[], off: number[] = []) => heights.map((h, i) =>
  <rect key={x + "p" + i} x={x + i * 9} y={80 - h} width={6} height={h} rx={2} fill={off.includes(i) ? "none" : ON} stroke={off.includes(i) ? WARN : "none"} strokeDasharray={off.includes(i) ? "3 2" : undefined} />)
const boxes = (x: number, n: number, off: number[] = []) => Array.from({ length: n }, (_, i) =>
  <rect key={x + "b" + i} x={x + (i % 3) * 24} y={18 + Math.floor(i / 3) * 24} width={19} height={19} rx={4} fill={off.includes(i) ? "none" : ON} stroke={off.includes(i) ? WARN : "none"} strokeDasharray={off.includes(i) ? "3 2" : undefined} />)
const label = (x: number, y: number, text: string, fill = "#dfe5ec") => <text key={text + x} x={x} y={y} fill={fill} fontSize={11} textAnchor="middle">{text}</text>
const arrow = <path d="M108 45h22m-7-6 7 6-7 6" fill="none" stroke="#8c98a8" strokeWidth={1.8} strokeLinecap="round" strokeLinejoin="round" />

const art: Record<string, [ReactNode, string, ReactNode, string]> = {
  quantize: [<><rect x={22} y={8} width={68} height={74} rx={7} fill={ON} />{label(56, 49, "16 bits", "#071a16")}</>, "Every number is stored with 16 bits.", <><rect x={150} y={50} width={68} height={32} rx={7} fill={NEW} />{label(184, 70, "4 bits", "#071a16")}</>, "The same numbers with fewer bits. The file is smaller."],
  prune: [posts(18, [60, 14, 46, 52, 10, 66, 38, 12, 56], [1, 4, 7]), "Each bar is a channel. The weak ones are marked.", posts(152, [60, 46, 52, 66, 38, 56]), "The weak channels are gone. Every layer is narrower."],
  layers: [stack(25, [{}, {}, { off: true }, {}, { off: true }, {}]), "The marked layers will be taken out.", stack(153, full(4), 62, 22), "Fewer layers. Every word takes a shorter way."],
  experts: [boxes(22, 9, [2, 4, 7]), "Each box is an expert. The marked ones are hardly used.", boxes(150, 6), "Only the experts that your texts need."],
  combine: [<>{stack(12, full(6), 38)}{stack(60, full(6, "#6f8fd0"), 38)}</>, "Two models that know different subjects.", <><rect x={144} y={8} width={82} height={74} rx={8} fill="none" stroke="#505c6c" />{stack(152, full(5), 30, 17)}{stack(188, full(5, "#6f8fd0"), 30, 17)}</>, "One larger model that has both as experts inside."],
  adapter: [stack(25, full(6)), "The model stays as it is.", <>{stack(146, full(6), 56)}{stack(206, full(6, NEW), 12)}</>, "A small add-on beside the layers has learned your examples."],
  distill: [<>{stack(14, full(6), 74)}{label(51, 90, "teacher")}</>, "The large model answers your questions.", <>{stack(160, full(3, NEW), 46, 30)}{label(183, 90, "student")}</>, "The small model learns from the right answers."],
  prefer: [<><rect x={18} y={12} width={76} height={28} rx={7} fill={ON} />{label(56, 30, "better ✓", "#071a16")}<rect x={18} y={50} width={76} height={28} rx={7} fill="none" stroke={WARN} strokeDasharray="3 3" />{label(56, 68, "worse ✗")}</>, "Two answers to the same question.", <>{stack(146, full(6), 56)}{stack(206, full(6, NEW), 12)}</>, "The model now prefers the better kind of answer."],
  merge: [<>{stack(14, full(6), 56)}{stack(76, full(6, NEW), 12)}</>, "A model with a separate add-on.", stack(153, full(6, NEW)), "One complete model that has the add-on inside."],
  average: [<>{stack(12, full(6), 38)}{stack(60, full(6, "#6f8fd0"), 38)}</>, "Two models that come from the same original.", stack(163, full(6, NEW), 42), "One model with the mean of their numbers."],
  arrange: [stack(25, [{ fill: "#2f6f66" }, { fill: "#3f9c8c" }, { fill: "#6f8fd0" }, { fill: "#a08bd6" }, { off: true }, { fill: NEW }]), "The layers as they are, with one marked to go.", stack(153, [{ fill: "#2f6f66" }, { fill: "#6f8fd0" }, { fill: "#3f9c8c" }, { fill: "#a08bd6" }, { fill: NEW }], 62, 16), "The layers in the order that you drew."],
  silence: [stack(25, full(6)), "All parts are working.", stack(153, [{}, {}, { fill: DIM }, {}, { fill: DIM }, {}]), "The grey parts are still there, but do nothing."],
  check: [<>{stack(14, full(6), 42)}{label(68, 50, "?")}{stack(80, full(6, NEW), 20)}</>, "The model and its quantized copy.", <><path d="m154 30 7 7 12-14M154 62l7 7 12-14" fill="none" stroke={NEW} strokeWidth={2.4} strokeLinecap="round" />{stack(182, full(2, DIM), 40, 28, 32)}</>, "A list that says what is the same and what is not."],
  graph: [stack(25, full(6)), "The model as layers.", <g stroke="#8c98a8" fill={NEW}><path d="M184 14v60M184 32l-26 16 26 12M184 32l26 16-26 12" fill="none" />{[[184, 14], [184, 32], [158, 48], [210, 48], [184, 60], [184, 76]].map(([x, y]) => <circle key={x + "," + y} cx={x} cy={y} r={5.5} stroke="none" />)}</g>, "Every single step of the calculation."],
}

export const PICTURES = Object.keys(art)
export function Picture({ kind, words = true }: { kind: string; words?: boolean }) {
  const found = art[kind]
  if (!found) return null
  return <figure className="plPicture"><svg viewBox="0 0 240 96" role="img" aria-label={`Before: ${found[1]} After: ${found[3]}`}>{found[0]}{arrow}{found[2]}</svg>
    {words && <figcaption><span><b>Before</b> {found[1]}</span><span><b>After</b> {found[3]}</span></figcaption>}</figure>
}
