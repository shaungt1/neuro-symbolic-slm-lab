export type Target = { model: string; precision: string; adapter: string | null; optimizations: string[]; off: string[] }
export type Model = {
  id: string; name: string; kind: string; ready: boolean; bytes: number; revision: string; repo: string
  context: number; adapters: string[]; fixed?: string; tags: string[]; note: string; title?: string; guard?: "open" | "locked" | "watched" | "changed" | null; reason?: string | null
  parent?: string | null; method?: string | null; experiment: string | null; family: string | null
  layers: number | null; can: string[]; original: boolean; quant: string | null; memory_mb?: Record<string, number>
  parameters?: Record<string, unknown> | null
  checked?: "never" | "passed" | "look" | "failed" | null
  problem: string | null; folder: string | null; source: string | null; experts: number; cannot: Record<string, string>; readable?: boolean
}
export type Node = { id: string; label: string; kind: string; description: string; x: number; y: number }
export type Graph = {
  id: string; name: string; nodes: Node[]
  edges: { source: string; target: string; relation: string }[]; digest: string
  case?: string; cases?: string[]
}
export type Sampling = {
  limit: number; seed: number; temperature: number; top_p: number | null; top_k: number | null
  min_p: number | null; repetition_penalty: number | null; stop: string[]
}
export type Settings = Sampling & {
  targets: Target[]; parallel: boolean; system: string; graph: string | null
  org: string; member: string; techniques: string[]
}
export type Turn = { role: "user" | "assistant"; content: string }
export type Payload = Partial<Settings> & {
  op: "chat" | "load" | "unload" | "impact" | "scan" | "trace" | "bulk"; targets: Target[]; experiment: string | null
  prompt?: string; expected?: string; history?: Turn[]; part?: string; texts?: string[]; design?: string
  bulk?: string; variants?: string[][]; first?: number | null; conversation?: string; turn?: number
}
export type Follow = { op: "follow"; id: string }  // Join an answer that is already being written.
export type Trace = { label: string; detail: string; ms: number }
export type Check = { name: string; ok: boolean; detail: string }
export type Verdict = {
  error: string | null; checks: Check[]; labels?: string[]
  assisted?: { decision: string; reason: string } | null; score?: { total: boolean | null } | null
}
export type Run = {
  id: string; index: number; answer: string; status: string; trace: Trace[]; created: string; target: Target
  request: Payload; judgement?: Verdict; metrics: Record<string, number | boolean | string | null>; beside?: number
}
export type Option = { id: string; name: string; summary: string; runtime?: string | null; stage?: string }
export type Preset = { name: string; note: string; values: Record<string, unknown> }
export type Field = {
  name: string; label: string; kind: string; help: string; required?: boolean; advanced?: boolean
  default?: string | number | boolean; options?: string[]; notes?: Record<string, string>
  accepts?: string[]; min?: number; max?: number; step?: number | string; hint?: string
}
export type Pipeline = {
  id: string; name: string; group: string; summary: string; fields: Field[]; presets: Preset[]
  needs: string | null; makes: string; steps: string
}
export type Catalog = { pipelines: Pipeline[]; optimizations: Option[]; splits: Record<string, string> }
export type Column = { name: string; type: string; text: string; required: boolean }
export type ResourceKind = {
  id: string; name: string; what: string; shape: string; extensions: string[]; fields: Column[]
  rules: string[]; split: boolean; example: string
}
export type Need = { role: string; kind: string; why: string; required: boolean; either?: string; name?: string }
export type CapabilitySetting = {
  name: string; label: string; kind: string; options?: string[]; default?: unknown
  min?: number; max?: number; required?: boolean; help?: string
}
export type CapabilityKind = {
  id: string; name: string; where: string; place: string; summary: string; how: string; needs: Need[]
  settings: CapabilitySetting[]; status: string; proof: string; pipelines: string[]; runtime: string | null
}
export type Named = { id: string; name: string; text: string }
export type Kinds = {
  goals: Named[]; resources: ResourceKind[]; splits: Record<string, string>; capabilities: CapabilityKind[]
  places: Named[]; scoring: Record<string, string>
}
export type Resource = {
  id: string; kind: string; name: string; path: string; bytes: number; added: string; split: string | null
  count: number | null; source: string; made_by: string; reviewed_by: string; reviewed_at: string; note: string
  about: string[]; experiment?: string; marking?: Task | null
  /* The structured records behind a question set, which programs read. They never hold the answers. */
  records?: { file: string; field: string } | null
  /* The owner's own name for a group of files. Empty means it belongs to none. */
  collection?: string
}
export type Capability = {
  id: string; kind: string; name: string; description: string; expected: string
  settings: Record<string, unknown>; uses: Record<string, string>
  families?: string[]; extras?: Extra[]; limits?: Limit[]; training?: Change | null
}
/* Something the owner added to a capability that its method does not ask for. Only `to: "model"` reaches the model. */
export type Extra = { id: string; type: "field" | "resource" | "rule" | "step" | "metric"; name: string; value: string; to: "model" | "note" }
/* What must not, or must, be combined with a capability. The lab checks it before a stage starts. */
export type Limit = { about: "training" | "model" | "capability" | "written"; says: "only" | "never" | "needs"; values: string[]; why: string }
export type Described = { id: string; name: string; text: string }
export type Block = { role: "input" | "code" | "model" | "output"; title: string; text: string }
export type Provider = { type: "class" | "pipeline" | "form" | "none"; name: string; file: string; scope: "own" | "shared"; runs: boolean; text: string }
/* Everything the lab can say about one method before it is added: what it is, what runs it and where it acts. */
export type KindCard = {
  kind: string; name: string; summary: string; how: string; proof: string; status: string; runtime: string | null; pipelines: string[]; owner: string | null
  families: string[]; approach: string; template: string; method: string; place: string; effect: string; trainable: boolean; metrics: string[]; known: boolean
  limits: Limit[]; needs: Need[]; settings: CapabilitySetting[]; provider: Provider
  explain: { idea: string; picture: Block[]; good: string; bad: string; fails: string; cost: string }
}
export type Framework = {
  families: (Described & { described: Record<string, unknown> })[]; approaches: Described[]; places: Described[]
  templates: (Described & { asks: string[] })[]; methods: { id: string; name: string; where: string; template: string; effect: string }[]
  kinds: KindCard[]; trains: { id: string; name: string; summary: string; fields: Field[] }[]
}
export type Suggestion = { kind: string; name: string; why: string; summary: string; provider: Provider; families: string[]; method: string; template: string }
export type CapCard = {
  id: string; state: "blocked" | "code" | "training" | "ready" | "tested"; state_name: string; state_text: string; why: string[]
  stages: { id: string; name: string }[]; models: string[]; shared: boolean; about?: KindCard
  files: { role: string; id: string; name: string; kind: string; count: number | null }[]
}
export type PoolEntry = { id: string; name: string; kind: string; description: string; experiment: string; capability: string; at: string; local: boolean; families: string[]; training: Change | null }
export type CapCards = { cards: Record<string, CapCard>; pool: PoolEntry[] }
export type Task = {
  instructions: string; scoring: string; labels: string[]; fields: string[]; label_field: string
  positive: string; tolerance: number
}
export type Wanted = { kind: string; name: string; note: string; done: boolean }
/* One choice an engineer can make about a capability they defined, and the value it has now. */
export type Property = {
  name: string; label: string; kind: "text" | "number" | "choice" | "flag"; value: unknown
  options: string[]; low: number | null; high: number | null; help: string
}
/* One kind of file a defined capability reads. `many` accepts several sources at once. */
export type Slot = { role: string; label: string; kind: string; many: boolean; required: boolean; why: string }
/* A capability this experiment defined, from a described method or from nothing. Private to it. */
export type Design = {
  id: string; name: string; shape: string; family: string; place: string; stage: string; source: string
  simple: string; what: string; how: string; why: string; example: string; limits: string; cost: string
  proof: string; properties: Property[]; slots: Slot[]; measures: string[]; shared: boolean
}
/* What the define-your-own form picks from. All of it comes from the lab, never from a list here. */
export type Shapes = {
  shapes: { id: string; text: string; runs: boolean; stage: string; place: string }[]
  families: { id: string; name: string }[]; places: { id: string; name: string }[]
  properties: string[]; stages: string[]; files: { id: string; name: string }[]
}
export type Experiment = {
  id: string; name: string; goal: string; status: string; description: string; wanted: Wanted[]; question: string; expectation: string; objective: string; created: string
  updated: string; models: string[]; optimizations: string[]; plugin: string | null; task: Task
  /* The shared capability kinds handed to this experiment. It starts with none of them: nothing from
     the lab reaches an experiment until its owner puts it there. Its own are always offered. */
  allowed: string[]
  /* Capability kinds this experiment defined for itself. No other experiment sees one. */
  designs: Design[]
  /* Success is a band, not a number: `floor` is the lowest result that still counts as having
     worked, `target` the one being aimed at. Both are decided before anything is measured. */
  success: { metric: string; floor: number | null; target: number | null; max_loss: number | null }; capabilities: Capability[]
  /* What the experiment cannot change, and what it has decided to give up to get something
     else. Both are the owner's own words; the lab keeps no list of either. */
  constraints: Item[]; tradeoffs: Item[]
  resources: Resource[]; notes: string; conclusion: string; local_only: boolean
  /* What the server sends for each stage of the stored experiment. The Stages tab asks a
     separate endpoint for the worked-out state; this is the stored part, and `done` being set
     is what "finished" means here. */
  stages?: { id: string; name: string; goal: string; models: string[]; done: { at: string } | null; makes?: { source: string; model: string; adapter: string | null }[] }[]; scorecard?: Line[]
  plan_lock: { at: string; run: string } | null
}
export type Step = { label: string; done: boolean; why: string; tab: string; optional: boolean }
export type QuestionSet = { id: string; name: string; split: string; count: number | null; reviewed: boolean }
export type View = {
  experiment: Experiment; folder: string; steps: Step[]; techniques: Option[]; problems: Record<string, string[]>
  scopes: { id: string; name: string; members: { id: string; name: string }[] }[]; sets: QuestionSet[]
  graphs: { id: string; name: string; source: string; each?: boolean }[]; made: string[]; adapters: string[]
  controls: { id: string; name: string }[]; counts: { chats: number; tests: number; studies: number }
  /* The names this experiment groups its files under, with how many each holds. */
  collections?: { name: string; files: number }[]
  plan_changed: boolean
  /* What belongs to this experiment alone: capability kinds in its own extensions folder, and any
     file there the lab could not load. Nothing here is visible to another experiment. */
  offers: CapabilityKind[]; own: string[]; own_problems: string[]
  /* Every shared kind, so the experiment can choose which of them it offers. */
  shared: { id: string; name: string; place: string }[]
  /* Plug-ins it may name: its own first, then any the whole lab shares. */
  plugins: { own: string[]; shared: string[] }
  /* Files in the lab's own lab/extensions/ folder that would not load. Affects every experiment. */
  lab_problems: string[]
}
export type Summary = {
  id: string; name: string; goal: string; status: string; question: string; description: string; updated: string
  models: number; files: number; capabilities: number; chats: number; tests: number; uses?: string[]
}
export type Report = { kind: string; count: number | null; errors: string[]; notes: string[]; preview: string }
export type Held = {
  token: string
  files: { id: string; path: string; title: string; kind: string; split: string; refused?: string | null; report?: Report; marking?: Partial<Task> }[]
  source?: string; made_by?: string; left?: number; left_out?: string[]
}
export type Job = {
  id: string; name: string; pipeline: string; status: string; created: string; seconds?: number
  values: Record<string, unknown>; error?: string; progress?: number | null; quiet?: number; loss?: number; cloud?: number; experiment: string | null
}
export type CloudSettings = {
  on: boolean; region: string; computer: string; hours: number; spot: boolean; most: number; regions: string[]; pipelines: string[]
  problem: string | null; stack: string; computers: { id: string; card: string; memory: number; price?: number | null }[]
}
export type CloudCheck = { ready: boolean; steps: { name: string; ok: boolean; text: string }[] }
export type CloudPlan = {
  computer: string; card: string; memory: number; region: string; hours: number; spot: boolean; price: number; most: number
  sends: { name: string; bytes: number | null }[]; fetches: string[]
}
export type Rate = { hits: number; total: number; rate: number | null }
export type Classes = {
  labels: { label: string; precision: number | null; recall: number | null; f1: number | null; support: number }[]
  macro_precision: number; macro_recall: number; macro_f1: number; columns: string[]; confusion: number[][]
}
export type Test = {
  id: string; name: string; label: string; created: string; status: string; model: string; set: string
  set_name?: string; split?: string; experiment: string | null; techniques: string[]; technique_names?: string[]
  draft_keys: number; target: Target | null
  summary?: {
    accuracy: number | null; correct: number; cases: number; graded: number; ungraded: number
    range: [number, number] | null; quality: Record<string, Rate | Record<string, Rate>>
    groups?: Record<string, Rate>; classes?: Classes | null
    performance?: { tokens_s_median: number; peak_gpu_mb: number; latency_ms_median: number }
    judge?: { name: string; marks: number; right: number; corrected: { rate: number; range: [number, number] } | null }
  }
  rows?: (Verdict & {
    id: string; answer: string; prompt?: string; expected?: unknown; status: string
    messages?: { role: string; content: string }[]; automatic?: boolean | null
    grade?: { ok: boolean; note: string; by: string }; why?: string; scored_by?: string; people?: Record<string, boolean>
    judges?: Record<string, Record<string, { ok: boolean | null; why: string }>>
    votes?: { of: number; top: number | null; said: { answer: string; times: number }[]; answers: string[] }
    repair?: { used: number; tries: { answer: string; failed: string[] }[] }
  })[]
}
export type Comparison = {
  markdown: string; warnings: string[]
  runs: { id: string; name: string; names?: string[]; summary?: Test["summary"]; chance: number; lost: string[]; fixed: string[]; bytes?: number | null }[]
  topics: { name: string; rates: (Rate | null)[] }[]
  cases: { id: string; prompt: string; expected: string | null; results: (boolean | null)[]; answers: (string | null)[] }[]
}
export type Tensor = { name: string; shape: number[]; dtype: string; bytes: number; parameters: number; part: string }
export type LayerReport = {
  config: Record<string, number | string | null>; runtime: "torch" | "gguf"; lineage: string[]; can: string[]
  pruning: { layer: number; removed: number[]; score_share: number }[] | null
  parts: { name: string; bytes: number; parameters: number }[]; outside: Tensor[]
  layers: { index: number; type: string | null; bytes: number; parameters: number; borrows: boolean; tensors: Tensor[] }[]
}
export type Totals = {
  layers: number; parameters: number; bytes: number; core: number; work: number; cache: number; full: number
  silenced: number; memory_mb: Record<string, number>; speed: number | null
}
export type Hint = { level: "ok" | "note" | "problem"; title: string; detail: string; basis: string; paper: { name: string; url: string } | null }
export type Estimate = { model: string; design: string; changed: boolean; blocked: string | null; tokens: number; before: Totals; after: Totals; notes: Hint[] }
export type Numbers = {
  name: string; part: string; shape: number[]; spread: number; largest: number; near_zero: number; outliers: number
  error_8: number; error_4: number; error_3: number; bars: number[]
}
/* The channels and heads of one layer. A score of 1 is the average of that layer. */
export type Units = { layer: number; basis: string; channels: { count: number; scores: number[]; silenced: number[] } | null; heads: { count: number; width: number; scores: number[] } | null }
export type Cut = { before: number; after: number; layers: number; parameters: number; bytes: number; share: number }
/* A model beside the one it was made from. `Moved` says how far the numbers of one layer went. */
export type Side = { index: number; bytes: number; parameters: number; bits: number | null; channels: number | null; type: string | null }
export type DiffRow = { before: Side; after: Side; donor: string | null; off: string[]; silenced: number; touched: boolean }
export type Whole = { layers: number; parameters: number; bytes: number }
export type Difference = { model: string; base: string; adapter: string | null; method: string | null; reason: string | null; created: string | null; measurable: string | null; detail: string; rows: DiffRow[]; removed: Side[]; before: Whole; after: Whole }
export type Moved = { layer: number; whole: number | null; attention: number | null; mlp: number | null; tensors: { name: string; part: string; change: number | null; shape: number[] }[] }
export type Scan = Record<string, StudyRow & { own_texts: boolean; created: string }>
export type BulkAnswer = { run: string; row: string; status: string; answer: string; result: "right" | "wrong" | "unclear"; why: string; scored_by: string; ms?: number | null; tokens_s?: number | null; checks: { name: string; ok: boolean; detail?: string }[]; cut?: boolean }
export type BulkRow = { id: string; prompt: string; context: string; answer: unknown; accept: string[]; reject: string[]; intent: string }
export type BulkRun = {
  running: { done: number; total: number } | null; error: string | null
  id: string; name: string; experiment: string | null; created: string; count: number; heads: string[]; columns: Record<string, string>
  method: string; labels: string[]; tolerance: number; control: string; methods: Record<string, string>; rows: BulkRow[]; answers: BulkAnswer[]
  runs: { id: string; target: Target; techniques: string[]; system: string; sampling: { temperature: number; limit: number } }[]
  summary: { id: string; answered: number; failed: number; right: number; wrong: number; unclear: number; accuracy: number | null; range: [number, number] | null; ms: number; tokens_s: number | null; cut: number; checks: Rate
    classes: { labels: { label: string; precision: number | null; recall: number | null; f1: number | null; support: number }[]; columns: string[]; confusion: number[][] } | null
    versus: { lost: number; fixed: number; pairs: number; chance: number; verdict: string; same_text: Rate } | null }[]
}
export type Word = { word: string; share: number }
export type Traced = { prompt: string; tokens: number; answer: Word[]; settled: number | null; rows: { layer: number; change: number; alike: number; words: Word[] }[] }
export type StudyRow = { part: string | null; shift: number; agreement: number; loss_change: number; verdict: string }
export type Study = {
  id: string; op: string; created: string; target: Target; off: string[]; scan: string | null; rows: StudyRow[]
  texts: number; tokens: number; own_texts: boolean; status: string; seconds: number; design?: string
}
export type Coverage = { id: string; name: string; summary: string; state: string; why: string; action: string | null }
export type Machine = {
  system: string; cpu: string; cores: number; threads: number; ram_mb: number; ram_free_mb: number
  gpus: { index: number; name: string; total_mb: number; used_mb: number; load: number; uses: string[] }[]
  disk: { total: number; free: number }; software: Record<string, string>
  places: { name: string; path: string; what: string }[]
}
export type Assistant = {
  connected: boolean; provider?: string; name?: string; model?: string; leaves?: boolean
  providers: Record<string, { name: string; model: string; url: string | null; key: boolean; saved: boolean }>
  last?: { provider: string; model: string; url: string } | null
}
export type SavedKey = { id: number | string; vendor: string; label: string; hint: string; url: string; added: string; used: string; state: string; preferred: number }
export type Keys = { keys: SavedKey[]; vendors: Record<string, string>; can_save: boolean }
export type Finding = { level: string; title: string; detail: string; items: string[]; file: string | null }
/* The catalogue of described methods. Reference text only: nothing in it is built or proven in this lab. */
export type Method = { id: string; name: string; family: string; simple: string; attaches: string[]; template: string; maturity: string }
export type MethodEntry = Method & {
  what: string; how: string; needs: string; gives: string; why: string; example: string
  cost: string; ships: string; limits: string; customize: string[]
  family_name: string; place_names: string[]; shape_name?: string; no_code?: boolean; here?: { id: string; name: string }[]
  related: { id: string; name: string }[]
  sources: { title: string; url: string }[]
}
export type Methods = {
  found: number; methods: Method[]
  families: Record<string, string>; places: Record<string, string>; templates: string[]
  shapes: Record<string, string>; texts: Record<"family" | "place" | "template", Record<string, string>>
  inside: string[]; here: Record<string, { id: string; name: string }[]>
  counts: {
    total: number; neuro_symbolic: number; universal: number; optimizations: number; on_the_model: number
    sources: number; by_family: Record<string, number>; by_maturity: Record<string, number>
    by_place: Record<string, number>; by_template: Record<string, number>
  }
}

async function problem(res: Response) {
  const body = await res.json().catch(() => null)
  // The server's own words for an address it has never heard of: the pages are newer than the lab that runs.
  if (res.status === 404 && body?.detail === "Not Found") return "The lab was updated while it was running. Stop it and start it again, then this works"
  if (typeof body?.detail === "string") return body.detail as string
  if (Array.isArray(body?.detail)) return body.detail.map((d: { loc: string[]; msg: string }) => `${d.loc.at(-1)}: ${d.msg}`).join(". ") as string
  return "The lab did not accept this request"
}
async function read<T>(res: Response): Promise<T> {
  if (!res.ok) throw Error(await problem(res))
  return (res.headers?.get("content-type")?.startsWith("text/") ? res.text() : res.json()) as Promise<T>
}
export const get = async <T>(path: string): Promise<T> => read<T>(await fetch("/api/" + path))
export const send = async <T>(method: string, path: string, body?: unknown): Promise<T> =>
  read<T>(await fetch("/api/" + path, {
    method, headers: { "Content-Type": "application/json" }, body: body === undefined ? undefined : JSON.stringify(body),
  }))
/* The bytes go up as they are. Nothing is read or changed in the browser. */
export const upload = async <T>(path: string, data: Blob): Promise<T> =>
  read<T>(await fetch("/api/" + path, { method: "POST", headers: { "Content-Type": "application/octet-stream" }, body: data }))

export const enc = encodeURIComponent
export const say = (e: unknown) => (e instanceof Error ? e.message : "Request failed")
export const million = (n: number) => n >= 1e9 ? (n / 1e9).toFixed(2) + "B" : n >= 1e5 ? (n / 1e6).toFixed(1) + "M" : n >= 1000 ? (n / 1000).toFixed(0) + "K" : String(n)
export const size = (n?: number | null) =>
  n == null ? "—" : n >= 1e9 ? (n / 1e9).toFixed(2) + " GB" : n >= 1e6 ? (n / 1e6).toFixed(1) + " MB" : Math.max(1, Math.round(n / 1e3)) + " KB"
export const percent = (n?: number | null) => (n == null ? "—" : Math.round(n * 100) + "%")
/* "1 run", "2 runs", and "2 capabilities" rather than "2 capabilitys". A word ending in a
   consonant and y takes -ies; everything else takes -s. */
export const plural = (n: number, one: string) =>
  `${n} ${n === 1 ? one : /[^aeiou]y$/.test(one) ? one.slice(0, -1) + "ies" : one + "s"}`
export const when = (s: string) => new Date(s).toLocaleString(undefined, { dateStyle: "medium", timeStyle: "short" })
export const title = (t: Target, models: Model[]) => models.find(x => x.id === t.model)?.name ?? t.model
export const precision = (p: string) => (p === "nf4" ? "4-bit NF4" : p === "int8" ? "8-bit" : p.toUpperCase())
export const display = (t: Target, models: Model[]) =>
  [title(t, models), precision(t.precision), t.adapter, ...(t.optimizations ?? []).map(o => o.replace("_", " ")), t.off?.length ? `${plural(t.off.length, "part")} off` : null]
    .filter(Boolean).join(" · ")
export const plain = (m?: Model): Target => ({ model: m?.id ?? "e4b", precision: m?.fixed ?? "bf16", adapter: null, optimizations: [], off: [] })
export const runtimeOf = (t: Target) => (t.precision === "gguf" ? "gguf" : ["bf16", "nf4", "int8"].includes(t.precision) ? "torch" : "format")
export const live = (status: string) => ["queued", "running", "stopping"].includes(status)
/* What one experiment works with: the models it chose and the ones it made. */
export const modelsOf = (view: View | undefined, models: Model[]) =>
  view ? models.filter(m => view.experiment.models.includes(m.id) || m.experiment === view.experiment.id) : models.filter(m => !m.experiment)
/* An original may be looked at from anywhere. What another experiment made may not. */
export const mayOpen = (view: View | undefined, models: Model[], m: Model) => !m.experiment || modelsOf(view, models).includes(m)

/* The stages of an experiment. The server works out what is missing, what runs and what came of it. */
export type Change = { pipeline: string; values: Record<string, unknown>; why: string }
/* Everything a reader is owed about one number before it counts as evidence. It is the measure's own
   card in library/measures/, sent with the line that uses it, so the page never writes its own
   version of how a number is worked out. A line that measures one part of an answer or one topic of
   the questions has no card: the lab invents neither. */
export type MeasureCard = {
  name: string; group: string; answers: string; by: string; shape: string; better: string; unit: string
  needs: string; formula: string; example: string; why: string; cost: string; caution: string
  /* True when some of these words were written by the experiment rather than taken from the
     lab's own card. Said out loud, because where an explanation comes from matters. */
  mine?: boolean
}
/* What a line means, in the experiment's own words. Written for a line the lab has no card for —
   one part of an answer, one topic of the questions — and allowed on one that has a card too,
   because whoever wrote the line knows what the number means here. */
export type Explained = { formula: string; example: string; why: string; cost: string; caution: string }
export const EMPTY_EXPLAINED: Explained = { formula: "", example: "", why: "", cost: "", caution: "" }
export type Line = { id: string; name: string; what: string; metric: string; role: "goal" | "guard" | "info"; target: number | null; lower: boolean; unit?: string; card?: MeasureCard | null; explains?: Explained }
export type Cell = { value: number; hits?: number | null; total?: number | null; ok: boolean | null } | null
/* One go at a stage, kept or not. The ones that were dropped are the point: they are how
   somebody later sees that the ground was already covered, and what it cost. */
export type Attempt = {
  id: string; at: string; what: string; model: string; pipeline: string; values: Record<string, unknown>
  found: string; outcome: "open" | "kept" | "dropped"; tests: string[]
}
export type Stage = {
  id: string; name: string; goal: string; models: string[]; compare: string | null; unchanged: boolean; changes: Change[]
  /* What this one step has to work inside, the rules it keeps while it runs, and anything said
     to the model in this stage alone. The experiment has its own constraints and trade-offs on
     the Overview; these apply to the stage only. */
  constraints: Item[]; rules: Item[]; instructions: string
  tried: Attempt[]
  precision: string; capabilities: string[]; practice: string | null; final: string | null; result: string; failed: string
  makes: { source: string; model: string; adapter: string | null }[]; done: { at: string; models: Record<string, { name: string }> } | null
  state: "planned" | "started" | "running" | "tested" | "done"; steps: { id: string; name: string; done: boolean; why: string }[]
  runs: Job[]; ready: { source: string; model: string; adapter: string | null }[]; waiting: string[]; moved: string[]
  conflicts?: string[]; training?: { names: string[]; ids: string[]; change: Change | null; pipeline: string; disagree: string[] } | null
  results: {
    columns: { id: string; name: string; model: string; split: string | null; set: string; help: string[]; created: string; draft: boolean; before: boolean }[]
    rows: (Line & { unit: string; cells: Cell[] })[]
  }
}
export type Board = { stages: Stage[]; changes: string[]; starts: { id: string; name: string; text: string; goal: string }[]; scorecard: Line[] }
export type StagePlan = {
  action: string; stops: string[]; notes: string[]; questions: number
  items: { title: string; does: string; gives: string; pipeline: string; values: Record<string, unknown> }[]
}
export type Measurable = { metric: string; name: string; what: string; group: string; lower: boolean; unit: string; card?: MeasureCard | null }
export type About = {
  kind: string; what: string; facts: [string, number][]; problem: string | null; closed: boolean; path: string; fingerprint: string; unchanged: boolean
  sample: unknown; uses: { where: string; name: string; tab: string }[]
  columns: { name: string; means: string; filled: number; rows: number; different: number; counted: boolean; values: [string, number][] }[]
}
export type Trial = {
  number: number; questions: number; id: string; answer: string | null; instructions: boolean
  alone: { role: string; content: string }[]; sent: { role: string; content: string }[]
  capabilities: {
    id: string; name: string; adds: string; fault: string | null; verdict: ["ok" | "note" | "problem", string]
    alone?: { hits: number; of: number; text: string } | null; card?: CapCard
  }[]
  idle: { id: string; why: string[] }[]; models?: string[]; data?: string
}
export type Past = { at: string; kind: string; title: string; detail: string; state: string; link: string | null }
/* What each kind of question set is for, in the words the whole lab uses for it. Every page that
   names a set reads them from here, so the Data tab and the Tests page can never disagree. */
export const PURPOSE: Record<string, string> = { development: "Practice", test: "Final test", demo: "Demonstration", calibration: "Calibration" }
export const purposeOf = (split: string | null | undefined) => (split && PURPOSE[split]) || "Questions"

/* A number of a scorecard the way a person reads it. */
export const reads = (n: number | null | undefined, unit = "percent") =>
  n == null ? "—" : unit === "percent" ? +(n * 100).toFixed(1) + "%" : unit === "GB" ? n.toFixed(2) + " GB" : `${n >= 100 ? Math.round(n) : +n.toFixed(1)} ${unit}`

/* --- Added for the Overview and the Stages. Append-only, by agreement with the session that
   owns the Capabilities tab: neither of us edits the other's types in place. */

/* One line of the design of an experiment or a stage, in the owner's own words: a constraint it
   works under, or a trade-off it has decided to accept. */
export type Item = { name: string; note: string }

/* What a file is about, as a part of this same experiment. "objective", "measures" and "notes"
   are parts there is one of and carry no id; the rest name one by id. */
export type Attachment = { kind: string; id: string }

/* Reads Resource.about. A value with no colon that is not one of the single parts is a model
   name, which is all this field used to hold. */
export const attached = (about: string[]): Attachment[] => about.map(raw => {
  const at = raw.indexOf(":")
  if (at > 0) return { kind: raw.slice(0, at), id: raw.slice(at + 1) }
  return ["objective", "measures", "notes"].includes(raw) ? { kind: raw, id: "" } : { kind: "model", id: raw }
})

/* The other direction, so a page never builds one of these strings by hand. */
export const attachment = (kind: string, id = "") => (id ? `${kind}:${id}` : kind)

/* One entry in an experiment's running record. It keeps the time it was written and what it is
   about, so it can be read beside that thing and not only on the Notes tab. */
export type Note = { id: string; at: string; text: string; by: string; about: string[] }
/* The whole record. `before` is the single block of text an experiment kept before notes became a
   record; it is shown last and is not editable, so that nothing written then is lost. */
export type NoteLog = { entries: Note[]; before: string; conclusion: string }
