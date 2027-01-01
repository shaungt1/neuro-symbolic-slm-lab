// @vitest-environment jsdom
import { afterEach, expect, it, vi } from "vitest"
import { cleanup, fireEvent, render, screen } from "@testing-library/react"
import { GraphPage, GraphView } from "./Graph"
import { Context, type Lab } from "./session"
import type { Graph } from "./types"

afterEach(() => { cleanup(); vi.unstubAllGlobals() })
const graph = (y: unknown) => ({ id: "g", name: "G", nodes: [{ id: "a", label: "A", kind: "Member", description: "A", x: "165", y }], edges: [], digest: "" }) as unknown as Graph
it("keeps the demo frame for text coordinates and grows for larger graphs", () => {
  const { rerender } = render(<GraphView graph={graph("100")} />)
  const frame = () => screen.getByLabelText("Knowledge graph drawing").getAttribute("viewBox")
  expect(frame()).toBe("0 0 490 215")
  rerender(<GraphView graph={graph("400")} />)
  expect(frame()).toBe("0 0 490 430")
})

const page = (graphs: unknown[], resources: unknown[] = []) => render(<Context.Provider value={{ view: { graphs, experiment: { id: "EXP-001", name: "One", updated: "1", resources } }, setView: () => undefined } as unknown as Lab}><GraphPage /></Context.Provider>)
it("shows the graph of the question that was chosen, and opens that one to change it", async () => {
  const asked: string[] = []
  vi.stubGlobal("fetch", async (url: string) => { asked.push(url); const one = url.includes("case=q2") ? "q2" : "q1"; return { ok: true, json: async () => ({ ...graph("100"), case: one, cases: ["q1", "q2"], kind: "graphs", ontologies: [] }) } })
  page([{ id: "g", name: "G", source: "knowledge/g.json", each: true }], [{ id: "g", kind: "graphs", name: "G" }])
  const question = await screen.findByLabelText("Question")
  expect(question.textContent).toBe("q1")
  fireEvent.keyDown(question, { key: "Enter" })
  fireEvent.click(await screen.findByRole("option", { name: "q2" }))
  await vi.waitFor(() => expect(screen.getByLabelText("Question").textContent).toBe("q2"))
  fireEvent.click(screen.getByRole("button", { name: "Change this graph" }))
  expect(await screen.findByText("Change: G")).toBeTruthy()
  expect(asked.at(-1)).toBe("/api/experiments/EXP-001/graphs/g/edit?case=q2")
})
it("offers to make a graph when there is none", () => {
  page([])
  expect(screen.getByText(/has no graph yet/)).toBeTruthy()
  fireEvent.click(screen.getByRole("button", { name: "Make a graph" }))
  expect(screen.getByText("Make a knowledge graph")).toBeTruthy()
})
