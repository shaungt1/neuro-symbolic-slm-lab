/* Writes the two maps in this folder from the source, so that they are read and never remembered.

     node docs/lab-agent/make-map.cjs

   map-controls.json   every field, choice, switch and button: where it is, what it says, what it changes on the
                       screen, and which addresses of the lab it reaches
   2-EVERY-CONTROL.md  the same, to read, screen by screen
   3-EVERY-ADDRESS.md  every address of the lab: what it does, what the agent may do with it, and which screens use it

   What the agent may do with an address is a decision, so it stands in levels.json, written by hand.

   It parses web/src with the TypeScript compiler. For each control it follows the handler: through functions of the
   same file, through functions of other files, and through what a parent hands down. It stops where the source no longer
   says what happens, and then it says so ("not traced"). It reads the source only. It never opens or presses anything. */
const fs = require("fs"), path = require("path"), { execFileSync } = require("child_process")
const ROOT = path.resolve(__dirname, "../.."), SRC = path.join(ROOT, "web/src")
const ts = require(path.join(ROOT, "web/node_modules/typescript"))
const python = [".venv/Scripts/python.exe", ".venv/bin/python"].map(p => path.join(ROOT, p)).find(fs.existsSync)

/* --- The addresses of the lab, asked of the lab's own code */
const spec = JSON.parse(execFileSync(python, ["-c", "import json,sys;from lab.api import app;sys.stdout.reconfigure(encoding='utf8');print(json.dumps(app.openapi()))"], { cwd: ROOT, maxBuffer: 1 << 28 }).toString())
const addresses = Object.entries(spec.paths).flatMap(([p, ms]) => Object.keys(ms).map(m => ({ method: m.toUpperCase(), path: p, parts: p.slice(5).split("/") })))
const names = JSON.parse(execFileSync(python, ["-c", "import json;from lab.routes import ROUTERS;print(json.dumps({m+' '+r.path:r.endpoint.__module__.rsplit('.',1)[1]+'_'+r.endpoint.__name__ for x in ROUTERS for r in x.routes for m in r.methods}))"], { cwd: ROOT }).toString())
const LIVE = { talk: "LIVE /api/ws", cancel: "LIVE /api/ws (stop)", follow: "LIVE /api/events" }

function match(method, text) {
  const parts = text.replace(/\?.*$/, "").replace(/^\/?api\//, "").replace(/\/$/, "").split("/")
  const score = a => {
    if (a.method !== method || a.parts.length !== parts.length) return -1
    let n = 0
    for (let i = 0; i < parts.length; i++) {
      if (a.parts[i] === parts[i]) n += 3
      else if (a.parts[i].startsWith("{")) n += parts[i].includes("\u0000") ? 2 : 1
      else if (parts[i] === "\u0000") n += 0
      else return -1
    }
    return n
  }
  const best = addresses.map(a => [score(a), a]).filter(([n]) => n > 0).sort((x, y) => y[0] - x[0])[0]
  return best ? `${method} ${best[1].path}` : undefined
}

/* --- Every file, with its top-level names and its components */
const files = new Map()
for (const name of fs.readdirSync(SRC).filter(n => /\.tsx?$/.test(n) && !/\.test\./.test(n))) {
  const text = fs.readFileSync(path.join(SRC, name), "utf8")
  files.set(name, { name, sf: ts.createSourceFile(name, text, ts.ScriptTarget.Latest, true, name.endsWith("x") ? ts.ScriptKind.TSX : ts.ScriptKind.TS), imports: new Map(), top: new Map() })
}
const isFn = n => ts.isFunctionDeclaration(n) || ts.isArrowFunction(n) || ts.isFunctionExpression(n)
const fileOf = n => files.get(n.getSourceFile().fileName)
for (const f of files.values()) for (const s of f.sf.statements) {
  if (ts.isImportDeclaration(s) && s.moduleSpecifier.text.startsWith("./") && s.importClause?.namedBindings?.elements) {
    const base = s.moduleSpecifier.text.slice(2), file = [base + ".tsx", base + ".ts"].find(n => files.has(n))
    if (file) for (const e of s.importClause.namedBindings.elements) f.imports.set(e.name.text, [file, (e.propertyName ?? e.name).text])
  }
  if (ts.isFunctionDeclaration(s) && s.name) f.top.set(s.name.text, s)
  if (ts.isVariableStatement(s)) for (const d of s.declarationList.declarations) if (ts.isIdentifier(d.name)) f.top.set(d.name.text, d)
}
const uses = new Map() // component name -> [JSX element]
const each = (n, go) => { go(n); ts.forEachChild(n, c => each(c, go)) }
for (const f of files.values()) each(f.sf, n => {
  if ((ts.isJsxOpeningElement(n) || ts.isJsxSelfClosingElement(n)) && ts.isIdentifier(n.tagName)) { const k = n.tagName.text; if (!uses.has(k)) uses.set(k, []); uses.get(k).push(n) }
})
const attr = (el, name) => el.attributes.properties.find(p => ts.isJsxAttribute(p) && p.name.getText() === name)
const valueOf = a => !a?.initializer ? undefined : ts.isJsxExpression(a.initializer) ? a.initializer.expression : a.initializer

/* --- What does a name mean, seen from here? */
function bound(pattern, name, trail = []) {
  for (const [i, e] of pattern.elements.entries()) {
    if (ts.isOmittedExpression(e)) continue
    const key = ts.isArrayBindingPattern(pattern) ? i : (e.propertyName ?? e.name).getText()
    if (ts.isIdentifier(e.name)) { if (e.name.text === name) return [...trail, key] }
    else { const r = bound(e.name, name, [...trail, key]); if (r) return r }
  }
}
function meaning(name, from) {
  for (let n = from.parent; n; n = n.parent) {
    if (isFn(n)) for (const p of n.parameters) {
      if (ts.isIdentifier(p.name) && p.name.text === name) return { kind: "param", fn: n }
      if (!ts.isIdentifier(p.name)) { const at = bound(p.name, name); if (at) return { kind: "prop", fn: n, prop: String(at[0]) } }
    }
    const rows = ts.isBlock(n) || ts.isSourceFile(n) || ts.isCaseClause(n) ? n.statements : []
    for (const s of rows) {
      if (ts.isFunctionDeclaration(s) && s.name?.text === name) return { kind: "code", node: s }
      if (ts.isVariableStatement(s)) for (const d of s.declarationList.declarations) {
        if (ts.isIdentifier(d.name)) { if (d.name.text === name) return { kind: "code", node: d } }
        else { const at = bound(d.name, name); if (at) return { kind: "part", decl: d, at } }
      }
    }
  }
  const im = fileOf(from).imports.get(name)
  if (im) { const node = files.get(im[0]).top.get(im[1]); if (node) return { kind: "code", node, file: im[0] } }
}
const called = e => e && ts.isCallExpression(e) ? e.expression.getText() : ""
function componentOf(n) { for (let p = n; p; p = p.parent) { if (ts.isFunctionDeclaration(p) && p.name && /^[A-Z]/.test(p.name.text)) return p; if (ts.isVariableDeclaration(p) && ts.isIdentifier(p.name) && /^[A-Z]/.test(p.name.text) && p.initializer && isFn(p.initializer)) return p } }

/* The text of an address, with a zero sign for every part that is only known when it runs. */
function textOf(e, depth = 0) {
  if (!e || depth > 6) return ["\u0000"]
  if (ts.isParenthesizedExpression(e) || ts.isNonNullExpression(e) || ts.isAsExpression(e)) return textOf(e.expression, depth)
  if (ts.isStringLiteralLike(e)) return [e.text]
  if (ts.isConditionalExpression(e)) return [...textOf(e.whenTrue, depth + 1), ...textOf(e.whenFalse, depth + 1)]
  const join = (a, b) => a.flatMap(x => b.map(y => x + y)).slice(0, 24)
  if (ts.isBinaryExpression(e) && e.operatorToken.kind === ts.SyntaxKind.PlusToken) return join(textOf(e.left, depth + 1), textOf(e.right, depth + 1))
  if (ts.isBinaryExpression(e)) return [...textOf(e.left, depth + 1), ...textOf(e.right, depth + 1)]
  if (ts.isTemplateExpression(e)) return e.templateSpans.reduce((a, s) => join(join(a, textOf(s.expression, depth + 1)), [s.literal.text]), [e.head.text])
  if (ts.isIdentifier(e)) {
    const m = meaning(e.text, e)
    if (m?.kind === "code" && ts.isVariableDeclaration(m.node) && m.node.initializer && !isFn(m.node.initializer)) return textOf(m.node.initializer, depth + 1)
    if (m?.kind === "prop") { const c = componentOf(m.fn), all = (uses.get(c?.name?.text) ?? []).flatMap(u => textOf(valueOf(attr(u, m.prop)), depth + 1)); if (all.length) return [...new Set(all)].slice(0, 24) }
    if (m?.kind === "param") { // A small helper: read what it is called with.
      const owner = ts.isFunctionDeclaration(m.fn) ? m.fn.name?.text : m.fn.parent && ts.isVariableDeclaration(m.fn.parent) ? m.fn.parent.name.getText() : undefined
      const at = m.fn.parameters.findIndex(p => p.name.getText() === e.text), out = []
      if (owner) each(e.getSourceFile(), n => { if (ts.isCallExpression(n) && n.expression.getText() === owner && n.arguments[at]) out.push(...textOf(n.arguments[at], depth + 2)) })
      if (out.length) return [...new Set(out)].slice(0, 24)
    }
  }
  return ["\u0000"]
}
const AT = { "url.slice(5)": "GET /api/experiments/{key}/files/{rid}", "`models/${k}/units`": "GET /api/models/{model}/layers/{index}/units" } // Read by hand: `k` is "MODEL/layers/NUMBER".
const HTTP = { get: "GET", text: "GET", send: 1, upload: "POST", post: "POST", fetch: "GET" }
function callsLab(n) {
  const name = n.expression.getText()
  if (LIVE[name]) return [LIVE[name]]
  if (!(name in HTTP)) return []
  const home = fileOf(n), from = home.top.has(name) ? home.name : home.imports.get(name)?.[0]
  if (name !== "fetch" && !/^(types|cards|Library)\./.test(from ?? "")) return [] // Something else with the same name.
  if (/^(types|cards)\./.test(home.name) && /^"\/api\/" \+ path$/.test(n.arguments[0]?.getText() ?? "")) return [] // The helper itself.
  let methods = [HTTP[name]], at = 0
  if (name === "send") { methods = textOf(n.arguments[0]).map(m => m === "\u0000" ? "POST" : m); at = 1 }
  if (name === "fetch") { const m = n.arguments[1]?.getText().match(/method:\s*"(\w+)"/); methods = [m ? m[1] : "GET"] }
  const out = methods.flatMap(m => textOf(n.arguments[at]).map(t => match(m, t))).filter(Boolean)
  if (AT[n.arguments[at]?.getText()]) return [AT[n.arguments[at].getText()]]
  return out.length ? [...new Set(out)] : ["an address the map could not read: " + (n.arguments[at]?.getText() ?? "").slice(0, 60)]
}

/* --- Follow a handler. What it reaches, what it sets on the screen, where it goes. */
const MOVES = new Set(["go", "load", "visualize", "openPipeline", "openSettings", "openHelp", "create"])
function follow(node, found, seen, depth = 0) {
  if (!node || depth > 12 || seen.has(node)) return
  seen.add(node)
  each(node, n => {
    if (ts.isCallExpression(n)) callsLab(n).forEach(a => found.reaches.add(a))
    if (ts.isJsxOpeningElement(n) || ts.isJsxSelfClosingElement(n)) return
    if (ts.isCallExpression(n) && /^\w+\.current\??\.click$/.test(n.expression.getText())) { // Opens the file chooser. What the chooser does is what the button does.
      const ref = n.expression.getText().split(".")[0], c = componentOf(n)
      if (c) each(c, x => { if ((ts.isJsxOpeningElement(x) || ts.isJsxSelfClosingElement(x)) && valueOf(attr(x, "ref"))?.getText() === ref) { const v = valueOf(attr(x, "onChange")); if (v) follow(v, found, seen, depth + 1) } })
    }
    if (!ts.isIdentifier(n) || (ts.isPropertyAccessExpression(n.parent) && n.parent.name === n) || (ts.isPropertyAssignment(n.parent) && n.parent.name === n) || ts.isJsxAttribute(n.parent)) return
    resolve(n, found, seen, depth)
  })
}
function resolve(n, found, seen, depth) {
  const m = meaning(n.text, n)
  if (!m) { if (/^(window|location|navigator|document)$/.test(n.text)) found.local = true; return }
  if (m.kind === "code") {
    if (m.file && /^(types|cards|parts|lib)/.test(m.file) && n.text in HTTP) return
    const body = ts.isVariableDeclaration(m.node) ? m.node.initializer : m.node
    if (body && (isFn(body) || /^(useCallback|useMemo)$/.test(called(body)))) follow(body, found, seen, depth + 1)
    return
  }
  if (m.kind === "param") { // The control stands inside a small helper: follow what the helper is called with.
    if (!(found.at.getSourceFile() === m.fn.getSourceFile() && found.at.pos >= m.fn.pos && found.at.end <= m.fn.end)) return // Reached through a call. What was given there is followed there.
    const owner = ts.isFunctionDeclaration(m.fn) ? m.fn.name?.text : m.fn.parent && ts.isVariableDeclaration(m.fn.parent) ? m.fn.parent.name.getText() : undefined, at = m.fn.parameters.findIndex(p => p.name.getText() === n.text)
    if (owner) each(n.getSourceFile(), x => { if (ts.isCallExpression(x) && x.expression.getText() === owner && x.arguments[at] && (isFn(x.arguments[at]) || ts.isIdentifier(x.arguments[at]))) follow(x.arguments[at], found, seen, depth + 1) })
    return
  }
  if (m.kind === "part") {
    const by = called(m.decl.initializer)
    if (/useLab$/.test(by)) { if (LIVE[n.text]) found.reaches.add(LIVE[n.text]); else if (MOVES.has(n.text)) found.moves.add(n.text); else if (/^(update|setAssistant|setView|refresh)$/.test(n.text)) found.sets.add("shared:" + n.text); return }
    if (/^(useState|useKept|useDraft|useReducer)$/.test(by.replace(/<.*/, ""))) { if (m.at[0] !== 0) found.sets.add(fileOf(m.decl).name + ":" + componentOf(m.decl)?.name?.getText() + ":" + stateOf(m.decl)); return }
    return
  }
  if (m.kind === "prop") {
    const c = componentOf(m.fn), name = c?.name?.getText(), rows = uses.get(name) ?? []
    if (!rows.length) return
    for (const u of rows) { const v = valueOf(attr(u, m.prop)); if (v && !ts.isStringLiteralLike(v)) { found.parents.add(name + " in " + fileOf(u).name); follow(v, found, seen, depth + 1) } }
  }
}
const stateOf = d => ts.isIdentifier(d.name) ? d.name.text : (d.name.elements[0] && !ts.isOmittedExpression(d.name.elements[0]) ? d.name.elements[0].name.getText() : "?")

/* Which calls to the lab are made with a value that is kept on the screen? */
const sentWith = new Map()
function readers() {
  for (const f of files.values()) each(f.sf, n => {
    if (!ts.isCallExpression(n)) return
    const to = callsLab(n).filter(a => !a.startsWith("an address")); if (!to.length) return
    let scope = n
    for (let p = n.parent; p; p = p.parent) { if (isFn(p)) { const c = componentOf(p); if (c === p || c?.initializer === p) break; scope = p } }
    const names = new Set(); each(scope, x => { if (ts.isIdentifier(x)) names.add(x) })
    const look = (x, deep) => {
      const m = meaning(x.text, x)
      if (m?.kind === "part" && /^(useState|useKept|useDraft|useReducer)/.test(called(m.decl.initializer))) { const key = fileOf(m.decl).name + ":" + componentOf(m.decl)?.name?.getText() + ":" + stateOf(m.decl); if (!sentWith.has(key)) sentWith.set(key, new Set()); to.forEach(a => sentWith.get(key).add(a)) }
      else if (m?.kind === "code" && deep < 3 && ts.isVariableDeclaration(m.node) && m.node.initializer && !isFn(m.node.initializer)) each(m.node.initializer, y => { if (ts.isIdentifier(y)) look(y, deep + 1) })
      else if (m?.kind === "prop" && deep < 3) { const c = componentOf(m.fn); for (const u of uses.get(c?.name?.getText()) ?? []) { const v = valueOf(attr(u, m.prop)); if (v) each(v, y => { if (ts.isIdentifier(y)) look(y, deep + 1) }) } }
    }
    names.forEach(x => look(x, 0))
  })
}
readers()

/* --- Every control */
const KINDS = { Input: "text", input: "text", ListInput: "list", Textarea: "long text", textarea: "long text", Pick: "choice", Select: "choice", select: "choice", Checkbox: "tick box", Switch: "switch", Slider: "slider", RadioGroup: "one of a few", Toggles: "several of a few",
  Button: "button", button: "button", CopyButton: "button", DropdownMenuItem: "button", Confirm: "button", TabsTrigger: "tab", SheetTrigger: "button", a: "link" }
const HANDLERS = ["onClick", "onChange", "onCheckedChange", "onValueChange", "onSelect", "onPick", "onSubmit", "onValueCommit", "onKeyDown", "onBlur", "onDrop", "onDone"]
const plain = n => { // The words a person sees inside an element.
  let out = ""
  const walk = x => { if (ts.isJsxText(x)) out += " " + x.text; else if (ts.isJsxExpression(x)) { if (x.expression) walk(x.expression) } else if (ts.isStringLiteralLike(x)) out += " " + x.text; else if (ts.isConditionalExpression(x)) { walk(x.whenTrue); out += " /"; walk(x.whenFalse) } else if (ts.isBinaryExpression(x)) { walk(x.right) } else if (ts.isTemplateExpression(x)) out += " " + x.head.text + x.templateSpans.map(s => "…" + s.literal.text).join(""); else if (ts.isJsxElement(x) || ts.isJsxFragment(x)) x.children.forEach(walk) }
  n.children?.forEach(walk)
  return out.replace(/\s+/g, " ").trim()
}
const words = e => !e ? "" : textOf(e).map(t => t.replace(/\u0000/g, "…")).filter(t => t && t !== "…").join(" / ")
function label(el) {
  if (fileOf(el).name === "parts.tsx" && componentOf(el)?.name?.getText() === "Tip") return "Explain …"
  if (el.tagName.getText() === "Confirm") return (words(valueOf(attr(el, "action"))) || "Yes") + " (the answer to: " + words(valueOf(attr(el, "title"))) + ")"
  for (const a of ["aria-label", "label", "title", "placeholder"]) { const w = words(valueOf(attr(el, a))); if (w && a !== "placeholder") return w }
  const own = ts.isJsxOpeningElement(el) ? plain(el.parent) : ""; if (own.replace(/[\s/]/g, "")) return own.slice(0, 90)
  for (let p = el.parent, n = 0; p && n < 9; p = p.parent, n++) if (ts.isJsxElement(p) && p.openingElement.tagName.getText() === "Label") { const w = words(valueOf(attr(p.openingElement, "text"))); if (w) return w }
  const given = valueOf(attr(el, "aria-label")) ?? valueOf(attr(el, "title")); if (given) return "(named by the data: " + given.getText().slice(0, 40) + ")"
  return words(valueOf(attr(el, "placeholder"))) || "(named by the data)"
}
function section(el) { // The nearest heading above it, or the title of the dialog it is in.
  let best
  const top = componentOf(el), c = top && ts.isVariableDeclaration(top) ? top.initializer : top
  for (let p = el.parent; p && p !== c?.parent && !best; p = p.parent) {
    if (!ts.isJsxElement(p) && !ts.isJsxFragment(p)) continue
    for (const k of p.children) { if (k.pos > el.pos) break
      each(k, n => { if (n.pos < el.pos && ts.isJsxElement(n) && /^(h[1-6]|DialogTitle|AlertDialogTitle|SheetTitle|summary|legend)$/.test(n.openingElement.tagName.getText())) best = plain(n) || best }) }
  }
  return (best ?? "").slice(0, 80)
}
/* What the source does not say in a way a program can follow. Read by hand in the file, and marked as such in the map. */
const HAND = [
  ["ChatTools", "(named by the data)", { says: "The button of each way to change the model", opens: ["go", "openPipeline", "visualize"], does: "moves" }],
  ["Nodes", "Look inside layer …", { reaches: ["GET /api/models/{model}/layers/{index}/units"], does: "reads" }],
  ["Stages", "Try again", { reaches: ["GET /api/experiments/{key}/stages"], does: "reads" }],
  ["GraphEdit", "Leave without saving (the answer to: Leave without saving your changes?)", { does: "screen" }], ["Stages", "Leave without saving (the answer to: Leave without saving?)", { does: "screen" }],
  ["parts", "Explain …", { says: "The i button beside a heading or a field: opens its explanation", does: "screen" }],
  ["parts", "Try again", { does: "screen" }], ["Scoring", "Stop", { does: "screen" }], ["Visualizer", "Clear the selection", { does: "screen" }],
]
const rows = []
for (const f of files.values()) each(f.sf, el => {
  if (!ts.isJsxOpeningElement(el) && !ts.isJsxSelfClosingElement(el)) return
  const tag = el.tagName.getText(), kind = KINDS[tag]; if (!kind || (tag === "Input" || tag === "input") && f.name === "Pick.tsx") return
  const c = componentOf(el); if (/^(Pick|parts)\.tsx$/.test(f.name) && /^(Pick|ListInput|CopyButton|Toggles|Confirm)$/.test(c?.name?.getText() ?? "")) return // The building block itself. Its uses are counted.
  const found = { reaches: new Set(), sets: new Set(), moves: new Set(), parents: new Set(), local: false, at: el }, seen = new Set()
  let handled = false
  for (const h of HANDLERS) { const v = valueOf(attr(el, h)); if (v) { handled = true; follow(v, found, seen) } }
  for (const v of tag === "a" ? textOf(valueOf(attr(el, "href"))) : []) if (v.startsWith("/api/")) { const a = match("GET", v); if (a) { handled = true; found.reaches.add(a) } }
  const type = attr(el, "type"), submit = tag.toLowerCase() === "button" && type && words(valueOf(type)) === "submit"
  if (submit) for (let p = el.parent; p; p = p.parent) if (ts.isJsxElement(p) && p.openingElement.tagName.getText() === "form") { const v = valueOf(attr(p.openingElement, "onSubmit")); if (v) { handled = true; follow(v, found, seen) } break }
  for (let p = el.parent, n = 0; !handled && p && n < 4; p = p.parent, n++) if (ts.isJsxElement(p) && /(Trigger|Close|Cancel|Action)$/.test(p.openingElement.tagName.getText())) { handled = true; found.local = true; const v = valueOf(attr(p.openingElement, "onClick")); if (v) follow(v, found, seen) }
  const sends = new Set(); if (!["button", "tab", "link"].includes(kind)) found.sets.forEach(s => sentWith.get(s)?.forEach(a => { if (!found.reaches.has(a)) sends.add(a) }))
  const file = kind === "text" && words(valueOf(type)) === "file"
  const saves = a => !a.startsWith("GET ")
  const what = [...found.reaches].some(saves) ? "acts" : ["button", "tab", "link"].includes(kind) ? (found.reaches.size ? "reads" : found.moves.size ? "moves" : tag === "CopyButton" ? "screen" : found.sets.size || found.local || kind === "tab" || (tag === "a" && attr(el, "href")) ? "screen" : handled ? "not traced" : "screen")
    : [...sends].some(saves) ? "fills in" : found.reaches.size || sends.size ? "narrows" : found.sets.size ? "screen" : "not traced"
  rows.push({ screen: f.name.replace(/\.tsx?$/, ""), file: "web/src/" + f.name, line: f.sf.getLineAndCharacterOfPosition(el.getStart()).line + 1, part: c?.name?.getText() ?? "", section: section(el), kind: file ? "file" : kind, says: label(el), does: what,
    reaches: [...found.reaches].sort(), sent_with: [...sends].sort(), sets: [...found.sets].map(s => s.split(":").slice(1).join(".")).sort(), opens: [...found.moves].sort() })
})

for (const [screen, says, known] of HAND) { const r = rows.find(x => x.screen === screen && x.says === says && x.does === "not traced"); if (r) Object.assign(r, known, { by_hand: true }) }

/* --- Which screens use an address, also when a page only reads it while it opens */
const used = {}
for (const f of files.values()) each(f.sf, n => { if (ts.isCallExpression(n)) callsLab(n).forEach(a => (used[a] ??= new Set()).add(f.name.replace(/\.tsx?$/, ""))) })
for (const r of rows) for (const a of [...r.reaches, ...r.sent_with]) (used[a] ??= new Set()).add(r.screen)
for (const f of files.values()) each(f.sf, n => { // Pictures, and links in a list of data.
  const v = ts.isJsxAttribute(n) && /^(src|href|data)$/.test(n.name.getText()) ? valueOf(n) : ts.isTemplateExpression(n) && n.head.text.startsWith("/api/") ? n : undefined
  for (const t of v ? textOf(v) : []) if (t.startsWith("/api/")) { const a = match("GET", t); if (a) (used[a] ??= new Set()).add(f.name.replace(/\.tsx?$/, "")) }
})

;(used["GET /api/experiments/{key}/files/{rid}/thumbnail"] ??= new Set()).add("Reader") // Read by hand: the picture of a page.

/* --- What the agent may do with each address */
const levels = JSON.parse(fs.readFileSync(path.join(__dirname, "levels.json"), "utf8")), levelOf = {}
for (const l of Object.keys(levels.levels)) for (const a of levels[l] ?? []) { const [m, p] = a.split(" "), full = m === "LIVE" ? a : `${m} /api/${p}`; if (levelOf[full]) throw Error("Two levels for " + a); levelOf[full] = l }
const list = addresses.map(a => {
  const full = `${a.method} ${a.path}`, o = spec.paths[a.path][a.method.toLowerCase()], fn = names[full] ?? "", auto = fn.replace(/^[a-z]+_/, "").split("_").map(w => w[0]?.toUpperCase() + w.slice(1)).join(" ")
  const body = o.requestBody?.content?.["application/json"]?.schema, own = o.summary !== auto
  const level = levelOf[full] ?? (a.method === "GET" ? "look" : undefined)
  if (!level) throw Error("No level in levels.json for " + full)
  return { address: full, tool: fn, says: (own ? o.summary : (o.description ?? "").split("\n")[0]) || "", explained: !!o.description, body: !body ? "none" : JSON.stringify(body).includes("$ref") ? "described" : "open", level, screens: [...(used[full] ?? [])].sort() }
})
const unknown = Object.keys(levelOf).filter(a => !a.startsWith("LIVE") && !list.some(x => x.address === a)); if (unknown.length) throw Error("levels.json names addresses that do not exist: " + unknown.join(", "))
const twice = list.map(x => x.tool).filter((t, i, all) => all.indexOf(t) !== i); if (twice.length) throw Error("Two addresses share a tool name: " + twice.join(", "))

/* --- Write */
const count = (key, rows_ = rows) => rows_.reduce((a, r) => (a[r[key]] = (a[r[key]] ?? 0) + 1, a), {})
const kindOf = count("does"), levelCount = count("level", list)
fs.writeFileSync(path.join(__dirname, "map-controls.json"), JSON.stringify({ controls: rows, addresses: list }, null, 1) + "\n")
const cell = s => String(s).replace(/\|/g, "\\|").replace(/\s+/g, " ").replace(/</g, "&lt;")
const code = a => a.map(x => "`" + x.replace(" /api/", " ") + "`").join("<br>")
const DOES = { acts: "Changes or starts something in the lab when it is pressed", "fills in": "A value of a form. It is sent when the form is saved or started", narrows: "Chooses what is shown, and asks the lab for it", reads: "Fetches something and shows it, or downloads it", moves: "Opens another page with something filled in", screen: "Changes only what is on the screen: opens a dialog, a tab, a filter, a row", "not traced": "The program could not follow it" }
const made = "<!-- Written by make-map.cjs from the source. Do not edit it here. -->\n\n"
let out = made + `# Every control, screen by screen

This is the whole interface: **${rows.length} fields, choices, switches, buttons, tabs and links** in ${new Set(rows.map(r => r.screen)).size} files of \`web/src\`. One row is one place in the source. A button that is repeated for every row of a list is one row here.

| What it does | How many | Does the agent need it? |
|---|---|---|
${[["acts", "Yes. It calls the same address."], ["fills in", "Yes. The value is a field of the request it sends."], ["narrows", "Yes. The same address gives it the same list."], ["reads", "Yes. The same address."], ["moves", "Yes, to show the person where something is. **No address today.** See part 5 of [6-DESIGN.md](6-DESIGN.md)."], ["screen", "Only to point at it or open it for the person. **No address today.** Same part."], ["not traced", "Has to be looked at by hand."]].filter(([k]) => kindOf[k]).map(([k, w]) => `| ${DOES[k]} | ${kindOf[k]} | ${w} |`).join("\n")}

How to read a row: **Does** uses the words of the table above in short form. **Address** is what is called when it is used. An address after "sent with" is called later, when the form is saved. "By hand" means that a person's eyes read that row, because the program could not.

`
for (const screen of [...new Set(rows.map(r => r.screen))].sort()) {
  const mine = rows.filter(r => r.screen === screen)
  out += `## ${screen}\n\n\`${mine[0].file}\`, ${mine.length} control${mine.length === 1 ? "" : "s"}\n\n| Line | Section | Kind | What it says | Does | Address |\n|---|---|---|---|---|---|\n`
  for (const r of mine) out += `| ${r.line} | ${cell(r.section || r.part)} | ${r.kind} | ${cell(r.says).slice(0, 110)} | ${r.does}${r.by_hand ? " (by hand)" : ""}${r.opens.length ? ": " + r.opens.join(", ") : ""} | ${code(r.reaches)}${r.sent_with.length ? (r.reaches.length ? "<br>" : "") + "sent with " + code(r.sent_with.slice(0, 6)) + (r.sent_with.length > 6 ? ` and ${r.sent_with.length - 6} more` : "") : ""} |\n`
  out += "\n"
}
fs.writeFileSync(path.join(__dirname, "2-EVERY-CONTROL.md"), out)

const AREA = { experiments: "Experiments: data, graphs, scripts, stages, notes", capabilities: "Capabilities, the pool, drafts", models: "Models, layers, folders, Hugging Face", work: "Pipelines, jobs, tests, marking", bulk: "Question lists", library: "The library", catalogue: "The catalogue of described methods", chats: "Saved chats", guides: "Guides", settings: "This computer, keys, the assistant, the cloud" }
const files_ = [...new Set(list.map(x => x.tool.split("_")[0]))]
const no = list.filter(x => !x.screens.length), open_ = list.filter(x => x.body === "open"), bare = list.filter(x => !x.explained)
out = made + `# Every address, and what the agent may do with it

The lab answers **${list.length} addresses**, and two live connections (\`/api/ws\` for answers that are being written, \`/api/events\` for news). This list is read from the running code. The level is a decision, and stands in [levels.json](levels.json).

| Level | How many | What it means |
|---|---|---|
${Object.entries(levels.levels).map(([k, v]) => `| **${k}** | ${levelCount[k] ?? 0} | ${v} |`).join("\n")}

One live connection has a level too: \`/api/ws\` is **start**, because it loads a model and lets it answer.

## What is missing here

- **${bare.length} of ${list.length} addresses have no explanation.** An agent chooses an action by its description, so for these it would have to guess. They are marked "no" below.
- **${open_.length} addresses take a form that is not described**, so a wrong field is not refused before it is used: ${code(open_.map(x => x.address))}
- **${no.length} addresses are used by no screen.** They work, and only a program or an agent reaches them: ${code(no.map(x => x.address))}
- Some fields inside an allowed address are still only for the person: ${Object.entries(levels.owner_fields).map(([a, f]) => "\`" + a + "\`: " + f.join(", ")).join("; ")}.

`
for (const f of files_) { const mine = list.filter(x => x.tool.startsWith(f + "_"))
  out += `## ${AREA[f] ?? f}\n\n| Address | Name for the agent | What it does | Level | Explained | Used on |\n|---|---|---|---|---|---|\n` + mine.map(x => `| \`${x.address.replace(" /api/", " ")}\` | \`${x.tool}\` | ${cell(x.says) || "**not said**"} | ${x.level} | ${x.explained ? "yes" : "**no**"}${x.body === "open" ? ", form open" : ""} | ${x.screens.join(", ") || "no screen"} |`).join("\n") + "\n\n" }
fs.writeFileSync(path.join(__dirname, "3-EVERY-ADDRESS.md"), out)
console.log(rows.length, "controls", kindOf); console.log(list.length, "addresses", levelCount, "| no explanation:", bare.length, "| open form:", open_.length, "| no screen:", no.length, no.map(x => x.address).join(", "))
console.log("could not read:", Object.keys(used).filter(a => a.startsWith("an address")), rows.filter(r => r.does === "not traced").map(r => `${r.screen}:${r.line} ${r.says}`))
