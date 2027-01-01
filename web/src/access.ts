/* The rules a rendered page has to keep, checked on the markup rather than by reading it.
   These are the ones that go wrong silently: a control with no name cannot be used by voice or by
   a screen reader, a field with no label is read as "edit text", and a heading level that is
   skipped makes the page's structure wrong for anyone moving through it by heading. */
export function faults(root: HTMLElement): string[] {
  const out: string[] = []
  const all = (what: string) => [...root.querySelectorAll(what)].filter(el => !el.closest("[hidden]"))  // A hidden page is not read out.
  /* An id is matched by reading the ids, not by building a selector: CSS.escape is not in every
     place these tests run, and an id with a dot in it would break a selector anyway. */
  const byId = (id: string | null) => (id ? [...root.querySelectorAll("[id]")].find(x => x.id === id) : undefined)
  const named = (el: Element) =>
    (el.getAttribute("aria-label") || el.getAttribute("title") ||
      byId(el.getAttribute("aria-labelledby"))?.textContent || el.textContent || el.closest("label")?.textContent || "").trim()

  for (const el of all("button, a[href], [role=button], [role=tab]"))
    if (!named(el)) out.push(`a control with no name: ${el.tagName.toLowerCase()}`)

  for (const el of all("input:not([type=hidden]), select, textarea")) {
    const how = el.getAttribute("aria-label") || el.getAttribute("aria-labelledby")
      || (el.id && [...root.querySelectorAll("label[for]")].find(l => l.getAttribute("for") === el.id))
      || el.closest("label")
    if (!how) out.push(`a field with no label: ${el.getAttribute("placeholder") || el.tagName.toLowerCase()}`)
  }

  for (const el of all("img"))
    if (el.getAttribute("alt") === null) out.push("a picture with no alt")

  for (const el of all("button button, button a[href], a[href] button"))
    out.push("a control inside another control")

  for (const t of all("table"))
    if (!t.querySelector("th")) out.push("a table with no header cells")

  let last = 0
  for (const h of all("h1,h2,h3,h4,h5,h6")) {
    const n = +h.tagName[1]
    if (last && n > last + 1) out.push(`a heading jumps h${last} to h${n}: ${h.textContent?.slice(0, 30)}`)
    last = n
  }
  return out
}
