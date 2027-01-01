// @vitest-environment jsdom
import { afterEach, expect, it } from "vitest"
import { cleanup, render } from "@testing-library/react"
import { faults } from "./access"

afterEach(cleanup)  // each test judges its own markup, not what an earlier one left behind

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
