/* One connection over which the lab tells this page what changed. It repairs itself. */
export type News = { type: string; key: string; [k: string]: unknown }
const listeners = new Set<(n: News) => void>(), logs = new Map<string, number>()
let socket: WebSocket | undefined, up = false, tries = 0, again: ReturnType<typeof setTimeout> | undefined, silent: ReturnType<typeof setTimeout> | undefined

/* While this is false, the pages ask the lab regularly instead. */
export const connected = () => up
export function listen(on: (n: News) => void) { listeners.add(on); return () => { listeners.delete(on) } }
const tell = (n: News) => listeners.forEach(on => on(n))
const ask = (body: object) => { if (up) socket!.send(JSON.stringify(body)) }
function line(now: boolean) { if (now !== up) { up = now; tell({ type: "line", key: now ? "up" : "down" }) } }

/* One connection at a time.

   This used to hand `socket` to a new WebSocket without closing the one already there. The old
   one stayed open at the other end for the life of the page: nothing closed it, and its own
   handlers bowed out the moment it stopped being the current socket. Every extra call left
   another behind, so a page that remade its connection a dozen times held a dozen of them open
   and the lab wrote a line about each.

   Whatever is there is closed first, with its handlers taken off so the one being replaced cannot
   schedule a reconnection of its own. */
export function open() {
  clearTimeout(again)
  if (socket) { const old = socket; socket = undefined; old.onclose = null; old.onmessage = null; old.close() }
  const ws = socket = new WebSocket((location.protocol === "https:" ? "wss://" : "ws://") + location.host + "/api/events")
  ws.onmessage = ({ data }) => {
    if (ws !== socket) return
    const n = JSON.parse(data) as News & { beat?: number }
    clearTimeout(silent); silent = setTimeout(() => ws.close(), 50_000)  // The lab sends a sign of life every 20 seconds.
    if (n.type === "hello") { tries = 0; line(true); logs.forEach((_, job) => ask({ op: "log", job })) } else if (n.type !== "beat") tell(n)
  }
  ws.onclose = () => {
    if (ws !== socket) return
    clearTimeout(silent); line(false)
    again = setTimeout(open, Math.min(30_000, 1000 * 2 ** tries++) * (0.75 + Math.random() / 2))
  }
}
export function close() { const ws = socket; socket = undefined; up = false; clearTimeout(again); clearTimeout(silent); ws?.close() }

/* The end of a job's log, each time it grows. */
export function follow(job: string, on: (text: string) => void) {
  logs.set(job, (logs.get(job) ?? 0) + 1); ask({ op: "log", job })
  const stop = listen(n => { if (n.type === "log" && n.key === job) on(String(n.text)) })
  return () => { stop(); const left = logs.get(job)! - 1; if (left) logs.set(job, left); else { logs.delete(job); ask({ op: "quiet", job }) } }
}
