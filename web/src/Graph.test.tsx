// @vitest-environment jsdom
import { afterEach, expect, it } from "vitest"
import { cleanup, render, screen } from "@testing-library/react"
import { GraphView } from "./Graph"
import type { Graph } from "./types"

afterEach(cleanup)
const graph = (y: unknown) => ({ id: "g", name: "G", nodes: [{ id: "a", label: "A", kind: "Member", description: "A", x: "165", y }], edges: [], digest: "" }) as unknown as Graph
it("keeps the demo frame for text coordinates and grows for larger graphs", () => {
  const { rerender } = render(<GraphView graph={graph("100")} />)
  const frame = () => screen.getByLabelText("Knowledge graph drawing").getAttribute("viewBox")
  expect(frame()).toBe("0 0 490 215")
  rerender(<GraphView graph={graph("400")} />)
  expect(frame()).toBe("0 0 490 430")
})
