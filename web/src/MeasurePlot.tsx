/* One measure, every run that produced it, with the uncertainty around each number.

   The table below this says what every number is. What a table cannot do is show whether two runs
   actually differ, because that is a question about distance and overlap and a reader has to hold
   six numbers in their head to answer it. Here it is the shape: if the bars do not reach each
   other, the runs differ; if they do, the page says so in words underneath rather than leaving the
   picture to be read as proof.

   Why a dot with a bar and not a column. A column says "this much, from nothing", which is a claim
   about magnitude. These numbers are not magnitudes — a share of 0.75 is a position between two
   ends, and it carries a range that a column has nowhere to put. The dot is the measured value and
   the bar is the 95% range around it, which is the honest drawing of what was actually learned.

   One hue, because every row is the same kind of thing. Runs are told apart by where they sit and
   by their own label, never by colour, so there is no palette to get wrong and nothing is lost to
   a reader who cannot tell two greens apart. */
import { useState } from "react"
import { reads, when } from "./types"
import type { Cell, Tracked } from "./Measures"

type Line = Tracked["lines"][0]
type Test = Tracked["tests"][0]

const ROW = 30, TOP = 26, LEFT = 4, RIGHT = 4, AXIS = 22
const MINT = "#60e2c5", SOFT = "#96a1b1", LINE = "#232932", WARN = "#c98a5b"

/* The two ends of the axis. A share runs nought to one whatever was measured, so two experiments
   are read the same way. Anything else — seconds, gigabytes, word pieces — has no natural end, so
   the ends come from the numbers themselves with a margin, and the axis says so. */
function ends(line: Line, cells: Cell[]) {
  if (line.unit === "percent") return [0, 1] as const
  const all = cells.flatMap(c => [c.value, ...(c.range ?? [])]).concat(line.target ?? [])
  const low = Math.min(...all), high = Math.max(...all)
  const pad = (high - low) * 0.12 || Math.abs(high) * 0.12 || 1
  return [Math.max(0, low - pad), high + pad] as const
}

export function MeasurePlot({ line, tests }: { line: Line; tests: Test[] }) {
  const [over, setOver] = useState<string>()
  const rows = tests.map(t => [t, line.cells[t.id]] as const).filter((r): r is readonly [Test, Cell] => !!r[1])
  if (rows.length < 2) return null  // One point is not a comparison, and the table already says what it is.

  const [low, high] = ends(line, rows.map(r => r[1]))
  const width = 100  // Per cent of the drawing's own width, so it fits whatever space it is given.
  const at = (v: number) => LEFT + ((v - low) / (high - low || 1)) * (width - LEFT - RIGHT)
  const height = TOP + rows.length * ROW + AXIS
  const name = (t: Test) => `${t.model}${t.precision && t.precision !== "bf16" ? " " + t.precision : ""}, ${t.capabilities.length ? t.capabilities.length + " on" : "alone"}`
  const said = rows.map(([t, c]) => `${name(t)}: ${reads(c.value, line.unit)}${c.range ? `, likely ${reads(c.range[0], line.unit)} to ${reads(c.range[1], line.unit)}` : ""}`)
  const ticks = line.unit === "percent" ? [0, 0.25, 0.5, 0.75, 1] : [low, (low + high) / 2, high]

  return <figure className="msPlot">
    <svg viewBox={`0 0 ${width} ${height}`} preserveAspectRatio="none" role="img"
      aria-label={`${line.name}, every run that measured it. ${said.join(". ")}.`}>
      {/* The axis first and recessive, so the data sits on top of it. */}
      {ticks.map(v => <line key={"t" + v} x1={at(v)} x2={at(v)} y1={TOP - 10} y2={TOP + rows.length * ROW - 8}
        stroke={LINE} strokeWidth={0.25} vectorEffect="non-scaling-stroke" />)}
      {line.target != null && <line x1={at(line.target)} x2={at(line.target)} y1={TOP - 14} y2={TOP + rows.length * ROW - 8}
        stroke={WARN} strokeWidth={0.4} strokeDasharray="2 2" vectorEffect="non-scaling-stroke" />}
      {rows.map(([t, c], i) => {
        const y = TOP + i * ROW + 4
        const hit = over === t.id
        return <g key={t.id} onMouseEnter={() => setOver(t.id)} onMouseLeave={() => setOver(undefined)}>
          {/* A target bigger than the mark, so the row is easy to reach with a mouse. */}
          <rect x={0} y={y - ROW / 2} width={width} height={ROW} fill={hit ? "#ffffff08" : "transparent"} />
          {c.range && <line x1={at(c.range[0])} x2={at(c.range[1])} y1={y} y2={y}
            stroke={SOFT} strokeWidth={1.5} vectorEffect="non-scaling-stroke" strokeLinecap="round" />}
          <circle cx={at(c.value)} cy={y} r={hit ? 1.4 : 1.1} fill={MINT} stroke="#12171e" strokeWidth={0.3}
            vectorEffect="non-scaling-stroke" />
        </g>
      })}
      {ticks.map(v => <text key={"l" + v} x={at(v)} y={height - 6} fill={SOFT} fontSize={5.2} textAnchor="middle">
        {reads(v, line.unit)}</text>)}
    </svg>
    {/* The names are HTML beside the drawing, not text inside it: text in a stretched drawing
        distorts, and a screen reader reads a list far better than it reads scattered labels. */}
    <ol className="msPlotKeys" style={{ paddingTop: TOP * 2 + "px" }}>
      {rows.map(([t, c]) => <li key={t.id} className={over === t.id ? "on" : ""}
        onMouseEnter={() => setOver(t.id)} onMouseLeave={() => setOver(undefined)}>
        <strong>{name(t)}</strong>
        <span>{reads(c.value, line.unit)}{c.range && <small> · likely {reads(c.range[0], line.unit)} to {reads(c.range[1], line.unit)}</small>}</span>
        <small>{t.stage_name ? t.stage_name.split("—")[0].trim() + " · " : ""}{t.set} · {when(t.created)}</small>
      </li>)}
    </ol>
    <figcaption>
      {line.target != null && <>The dashed line is {reads(line.target, line.unit)}, the score this measure has to reach. </>}
      The dot is what was measured and the bar is the range the true value is likely to be in.
      Two runs whose bars do not reach each other differ; where they overlap, read the verdict in the
      table, which counts the questions the two runs disagreed on rather than comparing the bars.
      {line.unit !== "percent" && " The axis is drawn from these numbers, because there is no natural largest value for this measure."}
    </figcaption>
  </figure>
}
