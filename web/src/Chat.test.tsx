// @vitest-environment jsdom
import { expect, it } from "vitest"
import { suggestions } from "./Chat"

/* Questions of one experiment often open with the same words. The button's name is the question
   cut short, so two of them can read the same. What the list is kept by must still differ. */
const alike = [
  { id: "case-o1916-0", prompt: "Is Omar Quinn a candidate for an ongoing mentoring request in software for Germany?" },
  { id: "case-o1916-1", prompt: "Is Omar Quinn a candidate for an ongoing mentoring request in software for France?" },
  { id: "case-o4844-0", prompt: "Is Omar Quinn a candidate for a one-time consultation in manufacturing?" },
].map(q => JSON.stringify(q)).join("\n")

it("keeps two questions that open with the same words apart", () => {
  const made = suggestions(alike, "development")
  expect(made).toHaveLength(3)
  expect(new Set(made.map(s => s.id)).size).toBe(3)       // three separate entries
  expect(new Set(made.map(s => s.name)).size).toBe(3)     // and no two buttons read the same
  expect(made[0].name).toContain("Germany")               // shown as far as the word that differs
  expect(made[1].name).toContain("France")
})

it("keeps a button short when the questions already differ", () => {
  const rows = [{ id: "a", prompt: "What is the capital of France? Answer with the name only." }, { id: "b", prompt: "A job starts at 14:20 and runs for 95 minutes. When does it end?" }]
  const made = suggestions(rows.map(q => JSON.stringify(q)).join("\n"), "demo")
  expect(made.every(s => s.name.length <= 50)).toBe(true)   // no need to grow, so it does not
})

it("names a question by its own id", () => {
  expect(suggestions(alike, "development")[0].id).toBe("case-o1916-0")
})

it("names a question without an id after the file it came from", () => {
  const none = [{ prompt: "Can a two-year member mentor?" }, { prompt: "Can a two-year member mentor, in France?" }]
  const made = suggestions(none.map(q => JSON.stringify(q)).join("\n"), "demo")
  expect(made.map(s => s.id)).toEqual(["demo#0", "demo#1"])
})

it("takes the right answer only when it is text, and keeps the whole question to ask", () => {
  const rows = [{ id: "a", prompt: "What is the capital of France?", answer: "Paris" }, { id: "b", prompt: "Is she eligible?", answer: { decision: "eligible" } }]
  const made = suggestions(rows.map(q => JSON.stringify(q)).join("\n"), "demo")
  expect(made[0].expected).toBe("Paris")
  expect(made[1].expected).toBe("")
  expect(made[0].text).toBe("What is the capital of France?")
})
