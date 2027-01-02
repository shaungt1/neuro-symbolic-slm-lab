# How Gemma Evaluates a Mentor Request

**Six neurosymbolic capabilities we can test**  
Shaun Pritchard

A member of our fictional International Technology Leadership Association asks, “Could Sarah mentor me on expanding a software company into Germany?” Sarah has led a software expansion. She has also led a business into Germany. Before recommending her, we need to know whether those two facts describe the same project.

We want to find out how well a small language model can make that distinction. We’ll compare two approaches, adapting a small Gemma 4 model and reducing a larger one. We’ll give both the same requests, professional histories and business rules, then check which decisions and supporting facts they preserve as we reduce memory use.

Neurosymbolic AI brings two kinds of work together. The model interprets what a person says. Explicit records and rules give us a way to check what the model concludes. We save the model’s first answer so that we can tell what it got right on its own. The examples below show the answers we expect in this experiment.

**Six questions for the walkthrough**

1. **Semantic parsing and contextual understanding.** What did the member ask for, and which details did the correction change?
2. **Knowledge graphs and ontologies.** Which projects did Sarah lead, and what does each record tell us?
3. **Multi-hop reasoning.** Does a single project meet both the industry and the country requirements?
4. **Symbolic rule reasoning.** Under this association’s policy, may this person provide the requested service?
5. **Symbolic verification.** Can we use the cited evidence to confirm the recommendation?
6. **Counterfactual reasoning.** If we change one fact, should the verdict change, should the evidence change, or should both stay the same?

---

## 1. Semantic parsing and contextual understanding

**What we want to establish**

Can the model understand what the member wants and keep track of a correction? Semantic parsing identifies the meaning of the request. Contextual understanding lets someone change one part of it without having to repeat everything else.

We want to distinguish three situations. A member can replace a requirement, add a new one or leave something unresolved. The model should replace only what changed, keep the details that still apply and ask a question when it cannot tell what the member means.

**What that looks like**

Sarah’s prospective mentee follows the original question with “Actually, make that France.” Read on its own, the sentence says nothing about software or mentoring. In the conversation, it changes exactly one requirement.

| What the member says | What the model should understand |
|---|---|
| “Could Sarah mentor me on expanding a software company into Germany?” | Ongoing mentoring for a software expansion into Germany. |
| “Actually, make that France.” | Keep mentoring and software. Replace Germany with France. |
| “I only want one call instead.” | Keep software and France. Switch to a single consultation. |

Now imagine the member simply asks, “Could Sarah help our company expand abroad?” We don’t yet know the service, industry or destination. The first useful question is, “Do you want an ongoing mentor or a single consultation?” If the member chooses a consultation, we still need to ask about the industry and market.

**How we test it**

We compare the model’s interpretation with the intended service, industry and country recorded for each conversation. If it changes the country correctly but loses the request for mentoring, we count the correction as successful and the complete interpretation as wrong. This tells us whether the smaller model can follow a conversation as well as recognize individual words.

---

## 2. Knowledge graphs and ontologies

**What we want to establish**

Can we give the model an accurate account of a person’s experience without forcing it to memorize an organization’s entire membership? An ontology defines what counts as a member, a company, an expansion and a market. A knowledge graph records which particular people, projects and companies belong together.

Three distinctions matter here. Leading an expansion is different from working for a company. A destination is different from a person’s home country. A person’s role in one association does not automatically carry over to another.

**What that looks like**

Imagine reading Sarah’s profile as a list of keywords. It contains “software,” “manufacturing,” “Germany” and “France.” The missing piece is which company went where. Giving each expansion its own record preserves that connection.

| Member | Project led | Company | Industry | Market |
|---|---|---|---|---|
| Sarah | First expansion | Arc Works | Software | France |
| Sarah | Second expansion | Forge Works | Manufacturing | Germany |

Now suppose a colleague at Arc Works led a separate launch in Germany. That gives the company German experience. It does not give Sarah credit for leading that project. We deliberately include another member’s work in the association records to check that it stays out of the selected person’s history.

**How we test it**

The software collects the projects linked to Sarah and attaches the policy for her association. Before looking at Gemma’s answer, we compare the supplied records with the original membership and project data. Both of Sarah’s projects must appear, and the colleague’s project must be absent.

Then we check whether the model refers to the right records. If Sarah’s French project never reached the model, we have a lookup problem. If it did reach the model and Gemma attributes it to the wrong company, we have a model error worth investigating. Keeping those scores separate prevents us from training the model to compensate for a faulty lookup.

---

## 3. Multi-hop reasoning

**What we want to establish**

Can the model combine several facts without borrowing a detail from the wrong project? A “hop” is one connection between records. To answer Sarah’s question, the model must connect Sarah to an expansion, the expansion to its company and the company to its industry. It must also check the destination of that same expansion.

There are three possibilities. One project can satisfy every requirement. Several projects can each satisfy part of the request without any one project qualifying. Or the records can be too incomplete to settle the question.

**What that looks like**

Return to the request for someone who has expanded a software company into Germany. Both of Sarah’s projects are relevant enough to examine.

| Project | Software company? | Entered Germany? | Does this project qualify? |
|---|---|---|---|
| Arc Works | Yes | No | No. It entered France. |
| Forge Works | No | Yes | No. It is a manufacturer. |

Sarah’s history is marked complete for this exercise. We therefore expect, “Sarah’s German expansion was in manufacturing. Her software expansion was in France, so neither project meets both requirements.”

If the member corrects the country to France, Arc Works satisfies both conditions. If the history were incomplete and we found no match, the responsible answer would be, “The records we have don’t establish that experience.” An incomplete file cannot establish that the experience never happened.

**How we test it**

We keep the question fixed and change either the company attached to an expansion or the country that company entered. In ten pairs of final test requests, we check whether the model follows the changed relationship. We also check the evidence it cites. Approving Sarah for France while citing Forge Works gets the decision right and the reasoning evidence wrong.

---

## 4. Symbolic rule reasoning

**What we want to establish**

Can the model apply the policy that governs this particular request? A symbolic rule is an explicit condition we can check, such as “Mentors must have at least five years of experience.” A candidate can have the right professional background and still be ineligible for a particular service.

We want the model to distinguish a condition that is satisfied, a condition that is clearly violated and a condition the records cannot settle. “Unavailable” is a reason to decline. “Availability unknown” is a reason to check, provided no other fact already settles the decision.

**What that looks like**

A member asks, “Could Michael mentor me on expanding a software company into Germany?” Michael led that kind of expansion, has seven years of experience and is available. Both fictional associations register him as an expert. The difference lies in whom each association allows to mentor.

| Association | Mentoring rule | Expected answer |
|---|---|---|
| International Technology Leadership Association | Only registered mentors may provide ongoing mentoring. | “No. Michael is registered as an expert.” |
| Guild | Experts and mentors can provide mentoring with at least five years of experience. | “Yes. Michael’s role is permitted and his seven years meet the minimum.” |

Suppose the first member says, “I only need one consultation.” That association permits experts to give one-time consultations. Michael can now help without any change to his qualifications. We also test the exact boundary. Under a five-year minimum, Wei qualifies with five years and falls short with four when everything else stays the same.

**How we test it**

We give the model the current policy alongside the candidate’s record. A separate calculation applies the written conditions to the same facts. We compare both the decision and the reason. If Gemma rejects Michael for insufficient experience, it has reached the first association’s answer for the wrong reason. After adaptation, we check whether that specific error disappears when the names and policies change.

---

## 5. Symbolic verification

**What we want to establish**

Can another person check the model’s recommendation against the records? Symbolic verification examines the claims in a completed answer. It asks whether the cited records exist, whether they belong together and whether they are enough to justify the conclusion.

We distinguish a supported answer, a plausible answer with incorrect evidence and a claim that goes beyond the available information. That distinction matters when a confident recommendation sounds convincing even though its explanation is wrong.

**What that looks like**

The member now wants a software mentor for France. Compare three possible answers about Sarah.

| What the model says | What a reviewer should find |
|---|---|
| “Yes. Sarah led Arc Works, a software company, into France.” | Supported. The person, company, industry and country belong to the same expansion. |
| “Yes. Sarah led Forge Works into France.” | The verdict is right, but Forge Works entered Germany. Reject the explanation. |
| “Yes. Sarah led Global Dynamics into France.” | The supplied records contain no such project. The claim is unsupported. |

A negative answer also needs evidence. When rejecting Sarah for Germany, citing only the French project leaves her German project unexplained. For a complete history, we require the answer to account for both. When two projects independently qualify, either complete proof is acceptable.

**How we test it**

We save Gemma’s original response, then check its decision, reason and supporting records against the accepted answers. We count missing evidence, unsupported claims and incorrect connections separately. A correction made by software never becomes a success for the original model.

We also test the checker itself. We prepared four correct examples and 28 deliberately damaged versions. The checker should accept the four correct answers and reject the altered ones for the expected reasons. That result tells us whether the check works. We still need to run Gemma to measure how often it produces those mistakes.

---

## 6. Counterfactual reasoning

**What we want to establish**

We want to know whether changing one fact, relationship, requirement or business rule changes the model’s conclusion in the right way. Counterfactual reasoning asks, “What would happen if something were different?” We keep the remaining information fixed so we can see which change mattered.

Even a model that answers 98 out of 100 questions correctly might be relying on familiar names or wording. Three kinds of changes help us investigate that possibility.

| Situation | What the model should do |
|---|---|
| A relevant fact changes the outcome. | Reevaluate the evidence and change the decision. |
| An irrelevant detail changes. | Keep the decision and its justification. |
| A relevant detail changes which evidence applies. | Keep the decision, but update the interpretation and cite the right project. |

**What that looks like**

Keep the original question fixed. “Could Sarah mentor me on expanding a software company into Germany?” Now ask, “What if Sarah had expanded Arc Works into Germany instead of France?”

| What we compare | Original record | Hypothetical record |
|---|---|---|
| Sarah’s software expansion for Arc Works | France | Germany |
| Sarah’s manufacturing expansion for Forge Works | Germany | Germany |
| Eligibility for this request | Ineligible | Eligible |

We changed only the destination of the Arc Works expansion. That single project now meets both requirements. Sarah’s role, availability and association policy stayed the same. If we merely reversed the order of her original projects, she should remain ineligible.

For the third situation, Quincy Yu led both a manufacturing expansion and a software expansion into France. A member changes “manufacturing” to “software.” Quincy still qualifies, but the evidence must change from Iris Works to Opal Works. Repeating the original explanation would miss the correction.

**How we test it**

We present each version independently and score both answers. Of the 50 final pairs, 37 should change the decision, three should keep the decision but change the supporting evidence, and ten should remain stable. A pair passes only when both complete answers are correct.

After adapting or shrinking the model, we can show colleagues exactly which pairs it preserved, gained or lost. That tells us what a smaller model gives up, even when its overall accuracy looks unchanged.
