/* Help: what this lab is, what each page does, and the first steps. Opened from the question mark in the header.
   Everything here describes the app as it is. It never promises a capability that is not built. */
import { useState } from "react"
import { BookOpen } from "lucide-react"
import { Button } from "@/components/ui/button"
import { Dialog, DialogContent, DialogDescription, DialogTitle } from "@/components/ui/dialog"
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs"
import { MethodBrowser } from "./Explain"
import { useGuides } from "./guides"

const STEPS = [
  "Create or open an experiment. Every page below the header works on that one experiment.",
  "Add your questions and documents as files, and check them (quality check on the Experiment page).",
  "Test the plain model first, in Chat or as a scored test. Keep that result.",
  "Add one capability, from the Library. Test again and compare with the plain result.",
  "Change one thing at a time. Two changes at once cannot be told apart afterwards.",
  "When something works, write the report and package the release.",
]

export function HelpDialog({ close }: { close: () => void }) {
  const [methods, setMethods] = useState(false), { guides, problem } = useGuides()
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
            {!guides && <p role={problem ? "alert" : "status"}>{problem ? "The description of the pages could not be read. " + problem : "Reading…"}</p>}
            {[...new Set(guides?.map(g => g.section))].map(section => <section key={section} className="helpPart"><h3>{section}</h3>
              <dl className="explain">{guides!.filter(g => g.section === section).map(g => <div key={g.page}>
                <dt>{g.name}</dt><dd>{g.purpose} <span className="quiet">{g.when}</span></dd>
              </div>)}</dl></section>)}
            <p className="quiet">Every page has a button Guide at the top. It explains each part of that page, and can walk you through it.</p>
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
