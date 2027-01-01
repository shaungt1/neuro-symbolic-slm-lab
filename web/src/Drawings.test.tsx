// @vitest-environment jsdom
/* Every drawing is put on the page once. strict.ts fails the test when two parts of one have the same key. */
import { cleanup, render } from "@testing-library/react"
import { afterEach, expect, it } from "vitest"
import { Picture, PICTURES } from "./Pictures"
import { GoalPicture, GOAL_PICTURES } from "./TestPictures"

afterEach(cleanup)
it.each(GOAL_PICTURES)("draws the test goal %s", kind => { expect(render(<GoalPicture kind={kind} />).container.querySelector("svg")).toBeTruthy() })
it.each(PICTURES)("draws the pipeline %s", kind => { expect(render(<Picture kind={kind} />).container.querySelector("svg")).toBeTruthy() })
