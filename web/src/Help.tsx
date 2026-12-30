/* Help: what this lab is, what each page does, and the first steps. Opened from the question mark in the header.
   Everything here describes the app as it is. It never promises a capability that is not built. */
import { useState } from "react"
import { BookOpen } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { MethodBrowser } from "./Explain"

const PAGES: [string, string, string][] = [
  ["Experiment", "The experiment you have open: its models, its files, its capabilities and its history.",
    "Everything belongs to one experiment. Nothing is shared with another experiment unless you say so."],
  ["Models", "Every model on this computer, where it came from, its size and what can be done with it.",
    "An original is never changed. An operation always writes a new copy."],
  ["Visualizer", "The layers of a model, drawn.",
    "Read it before you prune, merge or quantize anything. It shows what you are about to change."],
  ["Knowledge graph", "The things and links this experiment knows about.",
    "A graph is data, not a capability. It only helps the model once a capability uses it."],
  ["Pipelines", "Operations that make a new model: train, prune, compress, convert, merge.",
    "They take time and GPU. Each one asks before it starts and writes a new model, never over the old one."],
  ["Chat", "Ask one model, or up to six side by side, with the capabilities switched on or off.",
    "Start with everything off. That answer is the one every later change has to beat."],
  ["Benchmarks", "Scored tests over a question set, and the comparison between two runs.",
    "A test question is never used for training. A final test is never opened to tune something."],
  ["Library", "What this lab can actually run: methods, tools, measures and model families, one card each.",
    "A card says what it needs, what must not get worse and what happened when it was tried."],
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
            <dl className="explain">{PAGES.map(([name, what, rule]) => <div key={name}>
              <dt>{name}</dt><dd>{what} <span className="quiet">{rule}</span></dd>
            </div>)}</dl>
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
