/* For the tests: choose one value in a list of the kit, the way a person does with the keyboard. */
import { fireEvent, screen } from "@testing-library/react"

export async function offered(box: HTMLElement) { fireEvent.keyDown(box, { key: "Enter" }); return screen.findAllByRole("option") }
export async function choose(box: HTMLElement, name: string) {
  const one = (await offered(box)).find(o => o.textContent === name)
  if (!one) throw Error(`“${name}” is not offered`)
  fireEvent.keyDown(one, { key: "Enter" })
}
