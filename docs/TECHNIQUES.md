# Capabilities

A capability is something an experiment adds to a model. You can switch each one on or off by itself, in Chat and in a test. That is how you find out which one helps. The ideas behind them are explained in [Applied Neurosymbolic Techniques](Applied-Neurosymbolic-Techniques.md).

## Kinds you can add

| Kind | Works | What it does | Needs |
|---|---|---|---|
| Semantic parsing | Before the answer | Turns free wording into precise fields | Vocabulary |
| Worked examples | Before | Shows a few solved questions | Examples |
| Knowledge graph | Before | Adds the facts linked to what the question names | Graph |
| Meaning of the links | Before | Explains what each kind of link means | Ontology |
| Multi-step reasoning | Before | Asks for one unbroken path through the facts | Graph |
| Document lookup | Before | Finds passages that fit the question | Document |
| Decision rules in the prompt | Before | Gives the rules in order | Rules |
| Your own instructions | Before | Any behavior you can describe | Your text |
| Fixed answer format | While answering | Allows only answers of the right shape. GGUF models only | Answer format |
| Majority vote | While answering | Asks several times and keeps the most common answer. Takes as many times longer | Nothing |
| Answer checking | After | Checks an answer with separate code | Checks, graph or rules |
| Check and try again | After | When a check fails, the model hears why and answers again | Answer checking |
| Rule engine decides | After | Applies the rules to the facts the model found | Rules |
| Matched pairs | In the test | Scores pairs that differ in one fact | Questions with pairs |
| Trained behavior | Inside the model | Learns from your examples | Training examples |
| Learned from a larger model | Inside | A larger model teaches a smaller one | Training examples |

Tool use, routing and activation steering are listed too, but need code first. See [EXTENDING.md](EXTENDING.md).

## Reading the results

- **The model's answer is never edited.** Checks add a verdict beside it.
- **The rule engine is scored separately.** If its score is high and the model's own score is low, the model understood the question but applied the rules badly.
- **Checking has a blind spot.** If the model misreads Germany as France and then reasons correctly about France, every check passes. Only a reviewed answer catches that.
- **Compare with plain software.** If an experiment has rules, you can test the rules alone, without a model. A model that does not beat them has not earned its cost.

## EXP-000

EXP-000 has eight capabilities written for its own subject, in [lab/techniques](../lab/techniques/). Other experiments do not see them. New ones belong in `lab/extensions/`.
