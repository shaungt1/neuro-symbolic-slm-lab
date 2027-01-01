/* For the page tests only. React reports two rows with the same key, or rows without one, as a message in the
   console. Such a list can lose or repeat a row, so here the message makes the test fail. */
import { afterEach, beforeEach, expect } from "vitest"

/* The select of the kit brings the chosen entry into view. The test browser has no view to bring it into. */
if (typeof Element !== "undefined") Element.prototype.scrollIntoView ??= () => undefined

const say = console.error
let found: string[] = []
beforeEach(() => {
  found = []
  console.error = (...a: unknown[]) => { if (/same key|unique "key"/.test(String(a[0]))) found.push(a.map(String).join(" ").slice(0, 400)); say(...a) }
})
afterEach(() => { console.error = say; expect(found, "rows of a list with a missing or repeated key").toEqual([]) })
