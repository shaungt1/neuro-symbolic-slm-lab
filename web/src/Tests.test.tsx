// @vitest-environment jsdom
import { expect, it } from "vitest"
import { combinations } from "./Tests"
import { plural, purposeOf } from "./types"

/* The run plans are how a person tells what a capability is doing. Each plan is a separate run
   over the same questions, and the plain run is the one the others are measured against. */
it("always runs the plain model first, as the thing to compare with", () => {
  expect(combinations(["plain"], ["graph", "rules"])).toEqual([[]])
})

it("runs each capability by itself, so one that adds nothing shows up", () => {
  expect(combinations(["alone"], ["graph", "rules"])).toEqual([["graph"], ["rules"]])
})

it("leaves out one capability at a time, so one that holds the rest back shows up", () => {
  expect(combinations(["without"], ["graph", "rules", "checker"]))
    .toEqual([["rules", "checker"], ["graph", "checker"], ["graph", "rules"]])
})

it("never runs the same set of capabilities twice", () => {
  const made = combinations(["plain", "alone", "ladder", "all", "without"], ["graph", "rules"])
  const seen = made.map(s => [...s].sort().join())
  expect(new Set(seen).size).toBe(seen.length)
})

it("has nothing to leave out when there is only one capability", () => {
  expect(combinations(["without"], ["graph"])).toEqual([])
})

/* The words on the Tests page have to be the words on the Data tab. */
it("names a question set the way the rest of the lab names it", () => {
  expect(purposeOf("development")).toBe("Practice")
  expect(purposeOf("test")).toBe("Final test")
  expect(purposeOf("demo")).toBe("Demonstration")
  expect(purposeOf("calibration")).toBe("Calibration")
  expect(purposeOf(null)).toBe("Questions")
})

it("counts things in words a person would write", () => {
  expect(plural(1, "capability")).toBe("1 capability")
  expect(plural(7, "capability")).toBe("7 capabilities")
  expect(plural(1, "run")).toBe("1 run")
  expect(plural(13, "run")).toBe("13 runs")
  expect(plural(2, "day")).toBe("2 days")   // a vowel before the y keeps the plain -s
})
