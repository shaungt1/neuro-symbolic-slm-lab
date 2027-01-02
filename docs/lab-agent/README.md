# The lab agent

**A proposal, written 2 January 2027. Nothing described here is built yet, except the two maps and the program that makes them.**

The lab agent is a helper inside the application. You write what you want in normal words. It knows the lab, shows you where things are, prepares the work, and does it after you say yes. It uses the key you already saved: Claude, ChatGPT or Gemini, or a model on your own computer.

Example. You write: *"Set up an experiment that checks whether a smaller model can still answer my questions."* The agent asks for what is missing, shows the experiment it wants to make, and makes it when you press **Yes**. It then opens the page so that you see the result.

## What the analysis found

1. **Almost everything you can do in the lab already has an address that a program can call.** The interface has 1,158 controls. Of these, 496 work with the lab, and every one of those was traced to its address.
2. **The screen itself has no address.** The other 662 controls only open, filter or move something on the page. An agent cannot do that today. It needs one new part, described in [6. Design](6-DESIGN.md).
3. **92 of the 204 addresses have no explanation.** An agent chooses an action by reading what it does. For these it would have to guess, so they must be explained first.
4. **The assistant that exists today can only write drafts.** It has no actions, no memory of the lab, and does not show its answer while it is being written.
5. **Nothing separates "may look" from "may delete".** Every program that runs on your computer can call every address. That is the first thing to fix, before any agent gets a tool.

## The documents

| | Document | What is in it |
|---|---|---|
| 1 | [What exists today](1-TODAY.md) | What the assistant can do now, what an agent can already build on |
| 2 | [Every control](2-EVERY-CONTROL.md) | All fields, buttons, choices and tabs, screen by screen, with their address. Made by a program |
| 3 | [Every address](3-EVERY-ADDRESS.md) | All 204 addresses, and what the agent may do with each. Made by a program |
| 4 | [What is missing](4-WHAT-IS-MISSING.md) | Everything that has no address yet, and what closes each gap |
| 5 | [Security](5-SECURITY.md) | What was tried, what is weak, and the safer design |
| 6 | [Design](6-DESIGN.md) | How the agent works inside, and how it looks on the screen |
| 7 | [Prompts](7-PROMPTS.md) | Every prompt, written out in full |
| 8 | [Building and templates](8-BUILDING-AND-TEMPLATES.md) | How it makes experiments, capabilities and pipelines, and turns them into templates |
| 9 | [Order of work, tests and the gap check](9-ORDER-AND-GAP-CHECK.md) | The steps, how each is proven, and a check against every requirement |

[levels.json](levels.json) holds the decision about what the agent may do with each address. [map-controls.json](map-controls.json) is the map for programs. After a change to the pages or the addresses, make both again:

```bash
node docs/lab-agent/make-map.cjs
```

## What you have to decide

Each one has a proposal, so "yes to all" is a complete answer.

| | Question | Proposal |
|---|---|---|
| 1 | May the agent change things without asking? | No. It asks every time. In one chat you can allow changes inside the open experiment. Removing, starting work, sending data, running code and spending money always ask |
| 2 | Where are its conversations kept? | In the private folder of your Windows account, beside the keys. The `runs/` folder goes to GitHub, so a conversation kept there would become public |
| 3 | Which service does it use? | The one you connect. Claude is filled in first, because it is the one the lab already has a fixed model for |
| 4 | How much may it spend? | A limit for each chat and each day that you set. It is asked for before the first message, and there is no hidden default |
| 5 | What is built first? | The safety step and the missing explanations. They are useful without the agent, and the agent is not safe without them |
