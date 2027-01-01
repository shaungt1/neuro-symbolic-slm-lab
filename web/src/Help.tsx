/* Help: what this lab is, what each page does, and the first steps. Opened from the question mark in the header.
   Everything here describes the app as it is. It never promises a capability that is not built. */
import { useState } from "react"
import { BookOpen } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { MethodBrowser } from "./Explain"

/* The same three sections as the menu. */
const PAGES: [string, string, [string, string, string][]][] = [
  ["Plan and set up", "Decide what you want, and gather the models, knowledge and methods for it.", [
    ["Experiment", "The experiment you have open: its models, its files, its capabilities and its history.",
      "Everything belongs to one experiment. Nothing is shared with another experiment unless you say so."],
    ["Models", "Every model on this computer, where it came from, its size and what can be done with it. You download or add models here.",
      "An original is never changed. An operation always writes a new copy."],
    ["Knowledge graph", "The things and links this experiment knows about, such as customers, rules and how they belong together.",
      "A graph is data, not a capability. It only helps the model once a capability uses it."],
    ["Library", "What this lab can run: methods, tools, measures and model families, one card each.",
      "A card says what it needs, what must not get worse and what happened when it was tried."],
    ["Methods", "A reference of methods that are known in research, explained one by one.",
      "It says what exists in the world. It does not say that a method works here."]]],
  ["Change models", "Look inside a model, choose what to change, and make a new version.", [
    ["Visualizer", "The layers of a model, drawn. You can open a layer, measure what it does, and choose parts to change.",
      "Read it before you prune, merge or quantize anything. It shows what you are about to change."],
    ["Pipelines", "Make a new version of a model: quantize, prune, train, combine or check it. Four steps lead you from the choice to the start, and the page shows running work and every version as a family tree.",
      "Nothing runs before you press Start, and the model you start from is never changed."]]],
  ["Run and test", "Ask the models you made, and measure which one is better.", [
    ["Chat", "Ask one model, or up to six side by side, with the capabilities switched on or off.",
      "Start with everything off. That answer is the one every later change has to beat."],
    ["Tests", "Find out how good a model is and whether a change helped. A model answers a list of questions, the lab marks every answer, and you see what was gained and lost.",
      "A test question is never used for training. A final test is never opened to tune something."]]],
]

const STEPS = [
  "Create or open an experiment. Every page below the header works on that one experiment.",
  "Add your questions and documents as files, and check them (quality check on the Experiment page).",
  "Test the plain model first, in Chat or as a scored test. Keep that result.",
  "Add one capability, from the Library. Test again and compare with the plain result.",
  "Change one thing at a time. Two changes at once cannot be told apart afterwards.",
  "When something works, write the report and package the release.",
]

export function HelpDialog({ close }: { close: () => void }) {
  const [methods, setMethods] = useState(false)
  return <>
    <Dialog open onOpenChange={v => !v && close()}>
      <DialogContent className="reader sm:max-w-3xl">
        <DialogTitle>How this lab works</DialogTitle>
        <DialogDescription>
          A workbench for changing, testing and comparing small language models. Everything runs on this
          computer unless you connect something yourself.
        </DialogDescription>
        <Tabs defaultValue="start" className="tabbed">
          <TabsList>
            <TabsTrigger value="start">First steps</TabsTrigger>
            <TabsTrigger value="pages">The pages</TabsTrigger>
            <TabsTrigger value="rules">Rules of the lab</TabsTrigger>
          </TabsList>
          <TabsContent value="start">
            <ol className="helpSteps">{STEPS.map(s => <li key={s}>{s}</li>)}</ol>
            <div className="row wrap">
              <Button variant="secondary" onClick={() => setMethods(true)}>
                <BookOpen />Browse the methods that can be added to a model
              </Button>
            </div>
          </TabsContent>
          <TabsContent value="pages">
            {PAGES.map(([section, about, pages]) => <section key={section} className="helpPart"><h3>{section}</h3><p>{about}</p>
              <dl className="explain">{pages.map(([name, what, rule]) => <div key={name}>
                <dt>{name}</dt><dd>{what} <span className="quiet">{rule}</span></dd>
              </div>)}</dl></section>)}
          </TabsContent>
          <TabsContent value="rules">
            <ul className="helpSteps">
              <li>An original model in <code>models/</code> is never changed. Operations write new copies.</li>
              <li>The plain model is tested first, then one change at a time.</li>
              <li>Test and demo questions are never used for training, and a final test is never opened to
                tune a capability.</li>
              <li>Training, pruning, compressing, converting and downloading always ask first. They cost time,
                disk and GPU.</li>
              <li>Nothing is invented. Every file says where it came from and who made it.</li>
              <li>An experiment marked <em>local only</em> stays on this computer.</li>
            </ul>
            <p className="quiet">The full rules and the scope of the project are in AGENTS.md in the
              repository. The documents under docs/ explain the architecture, the data formats and the
              scoring.</p>
          </TabsContent>
        </Tabs>
        <div className="row spread">
          <small className="quiet">Nothing in this dialog changes anything.</small>
          <Button variant="secondary" onClick={close}>Close</Button>
        </div>
      </DialogContent>
    </Dialog>
    {methods && <MethodBrowser close={() => setMethods(false)} />}
  </>
}
