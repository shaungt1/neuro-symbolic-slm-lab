// @vitest-environment jsdom
import { afterEach, expect, it } from "vitest"
import { cleanup, render } from "@testing-library/react"

afterEach(cleanup)  // each test judges its own markup, not what an earlier one left behind

/* The rules a rendered page has to keep, checked on the markup rather than by reading it.
   These are the ones that go wrong silently: a control with no name cannot be used by voice or by
   a screen reader, a field with no label is read as "edit text", and a heading level that is
   skipped makes the page's structure wrong for anyone moving through it by heading. */
export function faults(root: HTMLElement): string[] {
  const out: string[] = []
  /* An id is matched by reading the ids, not by building a selector: CSS.escape is not in every
     place these tests run, and an id with a dot in it would break a selector anyway. */
  const byId = (id: string | null) => (id ? [...root.querySelectorAll("[id]")].find(x => x.id === id) : undefined)
  const named = (el: Element) =>
    (el.getAttribute("aria-label") || el.getAttribute("title") ||
      byId(el.getAttribute("aria-labelledby"))?.textContent || el.textContent || "").trim()

  for (const el of root.querySelectorAll("button, a[href], [role=button], [role=tab]"))
    if (!named(el)) out.push(`a control with no name: ${el.tagName.toLowerCase()}`)

  for (const el of root.querySelectorAll("input:not([type=hidden]), select, textarea")) {
    const how = el.getAttribute("aria-label") || el.getAttribute("aria-labelledby")
      || (el.id && [...root.querySelectorAll("label[for]")].find(l => l.getAttribute("for") === el.id))
      || el.closest("label")
    if (!how) out.push(`a field with no label: ${el.getAttribute("placeholder") || el.tagName.toLowerCase()}`)
  }

  for (const el of root.querySelectorAll("img"))
    if (el.getAttribute("alt") === null) out.push("a picture with no alt")

  for (const el of root.querySelectorAll("button button, button a[href], a[href] button"))
    out.push("a control inside another control")

  for (const t of root.querySelectorAll("table"))
    if (!t.querySelector("th")) out.push("a table with no header cells")

  let last = 0
  for (const h of root.querySelectorAll("h1,h2,h3,h4,h5,h6")) {
    const n = +h.tagName[1]
    if (last && n > last + 1) out.push(`a heading jumps h${last} to h${n}: ${h.textContent?.slice(0, 30)}`)
    last = n
  }
  return out
}

it("finds a control with no name", () => {
  render(<div><button /></div>)
  expect(faults(document.body)).toContain("a control with no name: button")
})

it("finds a field with no label", () => {
  render(<div><input placeholder="Your name" /></div>)
  expect(faults(document.body)).toContain("a field with no label: Your name")
})

it("finds a control inside another control", () => {
  render(<div><button aria-label="Outer"><button aria-label="Inner" /></button></div>)
  expect(faults(document.body)).toContain("a control inside another control")
})

it("finds a heading level that was skipped", () => {
  render(<div><h1>One</h1><h3>Three</h3></div>)
  expect(faults(document.body).some(f => f.startsWith("a heading jumps h1 to h3"))).toBe(true)
})

it("finds a table with no header cells", () => {
  render(<div><table><tbody><tr><td>1</td></tr></tbody></table></div>)
  expect(faults(document.body)).toContain("a table with no header cells")
})

it("says nothing about markup that is already right", () => {
  render(<div>
    <h1>One</h1><h2>Two</h2><h3>Three</h3>
    <button aria-label="Do the thing" />
    <label htmlFor="who">Who</label><input id="who" />
    <img alt="" src="x.png" />
    <table><thead><tr><th>Head</th></tr></thead><tbody><tr><td>1</td></tr></tbody></table>
  </div>)
  expect(faults(document.body)).toEqual([])
})

it("counts a hidden label through aria-labelledby", () => {
  render(<div><span id="lbl">Named by this</span><button aria-labelledby="lbl" /></div>)
  expect(faults(document.body)).toEqual([])
})
