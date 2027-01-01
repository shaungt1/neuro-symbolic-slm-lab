// @vitest-environment jsdom
/* The guide panel and the walkthrough, with a small made-up guide. The real texts are checked by tests/test_pageguide.py. */
import { afterEach, beforeEach, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen, waitFor } from "@testing-library/react"
import { faults } from "./access"
import { Guide } from "./Guide"
import { isNew } from "./guides"
import { place } from "./Tour"

const guide = {
  page: "Shelf", name: "Shelf", section: "Plan", purpose: "It holds things.", when: "Use it often.",
  flow: ["One", "Two", "Three"].map(name => ({ name, icon: "model", what: name + " happens." })),
  parts: [{ name: "The top", at: "shelf.top", what: "It is the top.", how: "Look at it." }, { name: "The list", at: "tab:List", what: "It is a list.", how: "Read it." }, { name: "The cellar", at: "shelf.cellar", what: "It is below.", how: "Go down." }],
  tasks: [{ name: "Take something", steps: ["Reach up.", "Take it."] }], rules: ["Nothing falls."], words: [{ word: "Shelf", means: "A board." }], files: [], more: ["docs/A.md"],
}
beforeEach(() => {
  localStorage.clear()
  vi.stubGlobal("fetch", async () => ({ ok: true, json: async () => [guide] }))
  vi.stubGlobal("ResizeObserver", class { observe() { } unobserve() { } disconnect() { } })
  Element.prototype.scrollIntoView = () => undefined
})
afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const page = (close = () => undefined as void) => render(<><div data-guide="shelf.top">Top</div><button role="tab">List<small>3</small></button><div hidden><p data-guide="shelf.cellar">Cellar</p></div><Guide page="Shelf" close={close} /></>)

it("explains the page and remembers that it was read", async () => {
  expect(isNew("Shelf")).toBe(true)
  page()
  expect(await screen.findByText("It holds things.")).toBeTruthy()
  expect(screen.getByText("Two happens.")).toBeTruthy()
  expect(isNew("Shelf")).toBe(false)
})
it("walks through the parts that are on the screen, and leaves out the hidden one", async () => {
  const close = vi.fn(); page(close)
  fireEvent.click(await screen.findByRole("button", { name: /Walk me through/ }))
  expect(await screen.findByRole("dialog", { name: "The top" })).toBeTruthy()
  expect(screen.getByText(/1 of 2/)).toBeTruthy()
  fireEvent.keyDown(window, { key: "ArrowRight" })
  await waitFor(() => expect(screen.getByRole("dialog", { name: "The list" })).toBeTruthy())
  fireEvent.click(screen.getByRole("button", { name: "Done" }))
  expect(close).toHaveBeenCalled()
})
it("has no control without a name and no skipped heading, in any of its tabs", async () => {
  page(); await screen.findByText("It holds things.")
  for (const name of ["Parts", "Step by step", "Words and rules"]) {
    fireEvent.mouseDown(screen.getByRole("tab", { name })); expect(faults(document.body)).toEqual([])
  }
})
it("fills the help window from the same guides", async () => {
  const { HelpDialog } = await import("./Help")
  render(<HelpDialog close={() => undefined} />)
  fireEvent.mouseDown(screen.getByRole("tab", { name: "The pages" }))
  expect(await screen.findByText("It holds things.")).toBeTruthy()
  expect(faults(document.body)).toEqual([])
})
it("says when the running lab is too old to have a guide", async () => {
  vi.resetModules(); vi.stubGlobal("fetch", async () => ({ ok: false, json: async () => ({ detail: "Not Found" }) }))
  const { Guide: Fresh } = await import("./Guide")
  render(<Fresh page="Shelf" close={() => undefined} />)
  expect(await screen.findByText(/stop it and start it again/)).toBeTruthy()
})
it("keeps the card on the screen wherever the part is", () => {
  const screen_ = { w: 1000, h: 700 }, card = { w: 360, h: 200 }
  for (const a of [{ x: 0, y: 0, w: 80, h: 40 }, { x: 900, y: 650, w: 90, h: 40 }, { x: 0, y: 0, w: 1000, h: 700 }, { x: 0, y: 60, w: 300, h: 640 }]) {
    const p = place(a, card, screen_)
    expect(p.x).toBeGreaterThanOrEqual(0); expect(p.y).toBeGreaterThanOrEqual(0)
    expect(p.x + card.w).toBeLessThanOrEqual(1000); expect(p.y + card.h).toBeLessThanOrEqual(700)
  }
})
