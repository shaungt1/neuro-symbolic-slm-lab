# Roadmap

The order follows one rule: **first prove something with the tools that exist, then build the next tool.** There are no dates, because the owner decides when each step starts.

```mermaid
flowchart LR
  N["Now<br/>First real results"] --> X["Next<br/>Reasoning tools and speed"] --> L["Later<br/>Images, routing, meaning"] --> R["Research<br/>Steering, kernels"]
```

## Now: first real results

| Step | Why | Done when |
|---|---|---|
| 1. Compare the plain E2B with its 4-bit version | Shows whether the whole loop holds on a real question | There is a verdict on 100 or more of your own questions |
| 2. Have the right answers checked by a person | Every score depends on them | The set is marked as checked |
| 3. Add neuro symbolic SLM experiment number 1 | It is what the lab was built for | It is loaded, with its files checked. Nothing runs without the owner |
| 4. Test Majority vote, and Check and try again | Both are ready and need no training | Each has a verdict |

## Next: reasoning tools and speed

| Step | Why | Needs | Done when |
|---|---|---|---|
| 5. Logic solver and calculator as tools | The model translates, exact software decides. The most neuro-symbolic step that is missing | Z3 | The model alone and the model with the tool were compared on the same questions |
| 6. A small model drafts for a large one | Can be faster with the same answers | Two GGUF models with the same vocabulary that fit on the card together | Tokens per second and answers were compared |
| 7. Reuse of the repeated part of prompts | Tests repeat the same instructions every time | Nothing | The wait for the first word was measured both ways |
| 8. Named test suites, and a mark on out-of-date results | Useful once there are many tests | Nothing | A suite can be started with one press |
| 9. Tests for following instructions | Training can damage this without anyone noticing | About 25 small checks | It runs before and after a training run |

## Later: images, routing, meaning

| Step | Why | Needs |
|---|---|---|
| 10. Models that read images | Drawings and plans, such as AutoCAD exports | Image input in Chat, tests, training and formats. The largest step on this page |
| 11. Scanned pages and complicated tables | More documents become data | Docling and its models, a download |
| 12. A small meaning model | Finds reworded doubles, better document lookup, a cheap first judge | A download |
| 13. Easy questions to a small model, hard ones to a large one | Cheaper on average | Verdicts that show which signal means "hard" |
| 14. Models from your own cloud storage | Teams keep models there | A cloud account |

## Research

| Step | Condition |
|---|---|
| 15. Steering a model without training | Original models only. Side effects must be measured |
| 16. Own compute kernels | Only when a measurement shows that one operation takes most of the time |
| 17. Ahead-of-time compilation | Try on Linux first. It failed on this Windows setup |

## What fine-tuning needs

The software is ready. What decides the result is the material:

| You need | Rule of thumb in this lab |
|---|---|
| Training examples | 100 or more for a first real run. Wrong examples teach wrong answers |
| Separate test questions | At least 100, never used for training. The lab refuses overlaps |
| The plain model's score | Without it, nobody can say that training helped |
| A check of general skills | Any public set, before and after |
| A graphics card | 12 GB is enough for QLoRA on E4B, which used 8.6 GB here. Larger work: [CLOUD.md](CLOUD.md) |
| Several tries | Use **Try several values of one setting**. Begin with the learning rate |

## Mixture of experts, in the right order

1. **One adapter for each subject.** Cheapest, and easy to undo.
2. **Average models.** Same size as one model. It was enough in our trial.
3. **Combine into experts.** When averaging loses something.
4. **Remove unused experts** from a model that was built with them.
