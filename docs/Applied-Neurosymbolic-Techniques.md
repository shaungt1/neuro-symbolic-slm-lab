# Applied Neurosymbolic Techniques

**A field guide to the Gemma 4 Mentor Lab | Revision 1 | 28 December 2026**

A professional association receives a request. “Could Sarah mentor me on expanding a software business into Germany?” Her record mentions software, Germany and two international expansions. A search for those words would make Sarah look promising. An examination of the actual events shows that she took a software business into France and a manufacturer into Germany. Moving a single company reference would change the answer.

This is the kind of distinction we want a smaller language model to preserve. We will test whether it understands the request, connects the right facts and applies the right policy. The developer can build the surrounding workbench from the [Gemma 4 Mentor Lab specification](Gemma-4-Mentor-Lab-Build-Spec.md). This guide explains what each experiment measures, where it runs and when changing the model would be justified.

## How to read the experiment

The **neural** part is a language model that interprets words and predicts an answer. The **symbolic** part gives precise meanings to concepts such as mentor, leader and company, defines which relationships are allowed, and makes the answer independently checkable. Combining them lets us investigate a concrete failure. Did the model misunderstand “mentor,” connect two unrelated events or ignore an eligibility rule?

We start with an unchanged Gemma 4 12B and two existing small language models, Gemma 4 E4B and E2B. Every model receives the same business instructions and access to the same fictional evidence. It receives no precomputed match. A separate checker reads its answer after generation. We can then see what the model did on its own, what was caught by the checker, and what improved after a controlled change to the weights.

| Technique | Where it operates first | What a successful test shows |
|---|---|---|
| [Semantic parsing](#1-semantic-parsing) | Model input and response | The model recovered the member’s final requirements. |
| [Knowledge graph and ontology](#2-knowledge-graph-and-ontology) | Local data and context assembly | Precisely identified relationships reach the model without leaking the answer. |
| [Multi-hop reasoning](#3-multi-hop-reasoning) | Model reads linked evidence | The cited facts belong to one valid chain. |
| [Symbolic rule reasoning](#4-symbolic-rule-reasoning) | Model receives and applies the current policy | The result follows the supplied rule, including exceptions and boundaries. |
| [Symbolic verification](#5-symbolic-verification) | Independent software after prediction | A convincing response can be challenged using source evidence. |
| [Counterfactual reasoning](#6-counterfactual-reasoning) | Paired inputs and evaluation | The model responds to meaningful changes and ignores irrelevant ones. |

The first four components participate in producing the answer. Verification inspects it. Counterfactual tests repeat the process with a controlled difference. None of these six names, by itself, implies that a new neural layer must be installed.

### Facts shared by every example

The fictional International Technology Leadership Association, abbreviated ITLA, requires registered mentors for ongoing guidance. An expert may give a single consultation. A second fictional organization, called Guild, also permits experts to mentor if they have at least five years of relevant leadership experience. The minimum applies to all Guild mentors in this experiment. Both organizations require availability and evidence that the person led an expansion in the requested market and industry.

David is an available mentor who led a software expansion into Germany. Michael led the same type of expansion and has seven years of experience. He is available as an expert. Jennifer has the right experience but is unavailable. Priya’s availability is unknown. Sarah’s two expansions are described in the opening example. Robert’s recorded software expansion was in France and his history is incomplete. Only Michael has records at both associations in the starting data.

The reviewer selects a candidate and an association before submitting a question. We restrict the task to a single candidate so that search ranking cannot conceal a reasoning mistake. The possible outcomes are **eligible**, **ineligible**, **clarify** when the requester must specify a preference, and **insufficient** when the organization lacks evidence. These fictional policies are experimental assumptions. A real organization would supply its own definitions and rules.

---

## 1. Semantic parsing

### What we want to learn

A member may ask for “someone to work with me over the next year” without saying “mentor.” Another member may use the same industry, market and candidate but ask for “a single call.” The distinction determines which policy applies. Semantic parsing translates the member’s wording into the small set of business facts needed to make that choice.

The task is deliberately narrow. The model must identify the requested form of help, industry and expansion market. The selected candidate and association are already known. A complete interpretation of “taking a software company into Germany” records software as the industry and Germany as the destination. It does not imply that the adviser lives in Germany or speaks German.

### How we implement it

Store the three fields in `Criteria` in `lab/contracts.py`. Allowed values for the form of help are mentoring and consultation. The pilot supports software and manufacturing, with Germany and France as markets. Use a missing value when the wording leaves a field unresolved. The form in the browser accepts plain language so the model has to interpret it. Providing three dropdowns for the answers would eliminate this part of the experiment.

The prompt builder supplies the field meanings and the user’s actual turns in their original order. The model produces the three fields before its decision in the requested output. A separate test author records the intended interpretation before any model runs. A second reviewer reads the text and verifies it. Both reviewers must agree before a question is scored.

### Examples to run

| What the member says | Expected interpretation | Why it matters |
|---|---|---|
| “I need Michael to guide us over the next year as we take our software business into Germany.” | Mentoring, software, Germany | Recurring support implies mentoring even when the word is absent. |
| “Could I speak with Michael just once about taking a software company into Germany?” | Consultation, software, Germany | The industry and market remain unchanged. The permission can change. |
| “Could Sarah mentor me on software expansion into Germany?” followed by “Actually, make that France.” | Mentoring, software, France | Replace only the destination. Preserve the other conditions. |
| “Could Michael help with software expansion into Germany?” | No resolved mode, software, Germany | Ask whether the member needs one consultation or ongoing mentoring. |
| “I live in Germany. Could David mentor us on expanding our software business into France?” | Mentoring, software, France | The first country is the requester’s residence. The second is the target market. |

An appropriate clarification in the fourth example is “Would you like one conversation or ongoing mentoring?” The model returns the field it needs, `mode`. The interface can display that standard question. Score the model’s choice of missing field separately from the wording produced by the interface.

### How to isolate and improve the behavior

First compare the original model with an ordinary keyword parser, using the same examples. Then run a diagnostic condition in which both receive the reviewer’s correct interpretation. If this eliminates a large share of matching failures, request interpretation is a useful target for training. If the mistake survives the corrected input, investigate how the model connected the facts or applied the policy.

For a training trial, prepare new requests with reviewed answers and include contrasting phrases, corrections, incomplete questions and incidental locations. Use one adapter per model initially. An adapter is a small set of trainable weights attached to selected calculations in the original network. During training the original weights stay fixed while the adapter learns to predict the correct response. Keep a copy of the same model without the adapter for comparison.

**Evidence of success.** Report exact agreement for each field, all fields together, and the proportion of ambiguous requests that produce a relevant clarification. Count invented details and unnecessary questions separately. Retest on new wording and unfamiliar people. If the adapter helps only on repeated phrases, it has not established the intended generalization.

**Implementation check.** Inspect a saved prompt. It should contain the words “one call” if that is what the member wrote. If the software has already replaced that phrase with the correct label, the experiment has given the answer away.

---

## 2. Knowledge graph and ontology

### What the graph represents

An ontology is the agreement about what a record means and how it can relate to another record. The knowledge graph is the collection of actual records connected using that agreement. In this experiment the ontology says a person may lead an expansion. The graph says Sarah led expansion `s1`. The difference matters because we can change the facts without changing what “led” means.

The most important modeling decision is to record an expansion as its own event. If Sarah merely has a list of countries and a list of industries, there is no way to tell which industry belongs to which country. A model could guess, but no amount of fine-tuning could recover a missing link reliably.

### What to store

| Record or relationship | Meaning in the experiment | Example |
|---|---|---|
| Member | A person with an organization-specific role, availability, years and history status | Michael is an ITLA expert with seven years of experience. |
| Expansion | A distinct instance of entering a market | Sarah’s French and German expansions have different event identifiers. |
| Company | The organization whose business expanded | Arc Works is a software company. Forge Works is a manufacturer. |
| Market and industry | Controlled values with one agreed meaning each | Germany is a market. Manufacturing is an industry. |
| `LED` | The member personally directed that event | Sarah led event `s1`. Membership in a company alone does not establish leadership. |
| `FOR_COMPANY` | The firm involved in that event | Event `s1` belongs to Arc Works. |
| `IN_MARKET` | The destination of that event | Event `s1` occurred in France. |
| `IN_INDUSTRY` | The business sector of a company | Arc Works operates in software. |

### How to connect the graph to either model

Build one local [NetworkX](https://networkx.org/documentation/stable/) graph for each fictional organization from the source tables. Save each as a GraphML file in the repository. In `lab/graph.py`, take the selected organization and member, follow the member’s outgoing event links and include every connected company, industry and market. Add the authorized member record and the active policy. Return the related rows with their original identifiers. Keep the rows separate and include plausible distractors.

The model receives a textual rendering of these rows from `lab/prompt.py`. This is the connection between the graph and the checkpoint. We do not need a graph server, a learned graph encoder, direct database credentials inside the model or a new attention layer. The same context builder works with the 12B reference and the two existing smaller models.

### Examples to run

**Sarah’s two companies.** Retrieve Sarah’s context. It must contain both expansion events, both companies and both destinations. A list containing only the German expansion would conceal the tempting software record in France. A list of countries and industries with no event keys would destroy the very evidence needed to decide.

**Michael’s two associations.** Select Michael in ITLA, then select his separate Guild record. Each response should contain one membership, one organization’s policy and only references from that organization. Remove the Guild copy in a disposable test. A Guild request for Michael must fail lookup. The application must never fill the gap with ITLA’s Michael.

**A missing company.** Remove the company reached by one of Sarah’s events from a copy of the source table. The importer must stop and identify the dangling reference. This is a data integrity failure. Giving the model an incomplete fact bundle and grading it against the original answer would produce a misleading score.

### How to establish whether a graph is worth keeping

Run the same cases with a direct table lookup and with the graph lookup. Both should render identical authorized facts in the same order. Compare the rendered context hashes before calling the model. If they match, differences in model quality cannot be credited to NetworkX. Its value would be organizing, checking and explaining relationships. Report the measured lookup and maintenance costs alongside that benefit.

**Possible model adaptation.** Change the weights only if the correct relationships reach the model and it still confuses their meaning. Training examples can teach how to follow an unfamiliar identifier or distinguish leadership from association. Names, availability and current memberships should remain in the source records because those facts can change.

**Implementation check.** Rebuild each graph from the checked-in tables, reload it and compare all typed links. Verify that retrieval never receives the reviewed answer or a qualifying industry filter. A reviewer must be able to trace every supplied fact back to a source row.

---

## 3. Multi-hop reasoning

### Why one record is insufficient

A member’s role can be checked in a single row. Establishing what that person actually did may require several connected records. We call this multi-hop reasoning because the answer depends on following more than one relationship. Our claim is limited to correct decisions with valid supporting paths. A model’s fluent explanation alone cannot establish what happened inside its layers.

The member’s request is about one event satisfying several conditions. The model must locate a leadership event, inspect its destination, find the company linked to that event and read that company’s industry. If the destination and industry come from different events, the path fails.

```mermaid
flowchart TD
  A["Sarah"] --> B["Led s1"]
  A --> C["Led s2"]
  B --> D["France"]
  B --> E["Arc Works"]
  E --> F["Software"]
  C --> G["Germany"]
  C --> H["Forge Works"]
  H --> I["Manufacturing"]
```

### How we build the test

In `lab/graph.py` retain the original event and company identifiers. In the model instruction request a decision and the smallest supporting set of records that meets the evidence rules. A positive answer needs one complete qualifying path. A rejection for missing experience needs the complete relevant history supplied to the model. In the pilot that history is short enough to inspect.

Write a second implementation in `lab/reference.py` that joins the original event and company tables using organization and company together. Filter by leader, compare event market and company industry, and check history completeness. That independent implementation establishes the answer. Keep it outside the inference process until generation finishes.

### Examples to run

| Request | Correct outcome | Evidence that establishes it |
|---|---|---|
| “Can David mentor me on taking software into Germany?” | Eligible | David led event `d1` in Germany for Arc Works, which is in software. He meets the policy. |
| “Can Sarah mentor me on software expansion into Germany?” | Ineligible | Event `s1` has software but France. Event `s2` has Germany but manufacturing. Her history is complete. |
| “Can Sarah mentor me on manufacturing expansion into Germany?” | Eligible | Event `s2` and Forge Works form the required path. |
| “Can Robert mentor me on expanding a software firm into Germany?” | Insufficient evidence | His French event is not a match. His history is incomplete, so German experience remains unknown. |

### Where model engineering becomes useful

Give the model the correct interpretation in a separate diagnostic run. If Sarah still receives the wrong recommendation, the error lies beyond language parsing. Next present the same information in a table that explicitly joins each event to the correct company. If the model improves only with the prejoined table, we have isolated a weakness in following references. Keep that assisted score distinct from the original task.

For an adaptation experiment, construct new positive and negative paths that share the same names, sectors and countries. Change one link while holding everything else fixed. Train the adapter to return the correct decision and evidence references. Shuffle event order across training examples and randomize unfamiliar names. Check that a student model can follow fresh identifiers after distillation or quantization. A dedicated graph neural network is a separate research direction and is unnecessary for this first test.

**Evidence of success.** Measure the fraction of positive decisions citing a continuous qualifying path. Count false matches formed by combining two events. Measure correct rejections with a complete history separately from correct abstentions with an incomplete one. For a valid alternative path, accept any independently verified equivalent set.

**Implementation check.** In the browser, click the cited event and confirm that the displayed company is the company linked to that event. Removing the company identifier from the model’s answer must fail the evidence check even when the final decision happens to be right.

---

## 4. Symbolic rule reasoning

### Which decision belongs to the model?

Suppose Michael’s experience is a perfect match. Whether he may serve as a mentor depends on a policy that can change independently of his professional history. The model must distinguish “has done the work” from “is permitted to provide this service.” This is an especially useful test for a model intended to serve more than one organization.

A symbolic rule states a condition precisely enough for ordinary software to evaluate it. A rule in the pilot permits an expert to give one consultation. Another limits ongoing mentoring to a specific role. We supply the applicable version of these rules with each request. We can then ask whether the model follows the present rule when its previous examples might suggest another outcome.

### What the application supplies

Read the selected organization’s policy from `data/rules/policies.json` in EXP-000. It contains allowed roles and minimum experience for each type of help, the availability requirement and a version identifier. The model receives the policy and the unfiltered facts. It must produce the decision, primary reason and supporting identifiers. Never put a field such as “passes policy” into the input.

The independent reference applies the same published order to the reviewed interpretation. Resolve missing user requirements first. Then check role, minimum years and known unavailability. Reject a proven experience mismatch when the record is complete. If a required fact is still unknown, return insufficient evidence. Otherwise require a valid experience path before accepting. A known failure wins over missing evidence when the request itself is clear.

### Examples to run

**A change in purpose.** Michael is an available ITLA expert. He has the requested German software experience. “Could he mentor us over the next six months?” must produce an ineligible decision because of his role. “Could he advise us on one call?” permits a consultation. The person, company, event and policy stay the same. Only the request changes.

**A change in policy.** The Guild copy of Michael has the same recorded qualifications. Guild permits experts with at least five years of experience to mentor. The seven-year record satisfies that threshold. For a stricter experiment, make two copies of one association’s records and change only the permitted roles in its policy. This removes the organization’s name as a possible shortcut.

**A boundary condition.** Create two new Guild records for an otherwise identical available expert with the right expansion history. One version has four years and the other five. At four the answer is ineligible because of experience length. At five the answer is eligible. A model using “more than five” instead of “at least five” fails the boundary test.

**A missing fact.** Jennifer is unavailable and Priya’s availability has not been recorded. Both have the required experience. The answer for Jennifer is ineligible. The answer for Priya is insufficient evidence. A request to clarify the user’s preferred service would solve neither case.

### How to train policy application without hard-coding a customer

First measure compliance with the supplied rules using the unchanged model. If it repeatedly applies the wrong policy, create new fictional policy versions that vary role eligibility, thresholds and wording. Keep a balanced mix in which the same role is accepted under some policies and refused under others. Train the adapter to read the supplied facts, select the right condition and cite the policy reference.

Withhold at least one new organization and unfamiliar combinations of conditions from training. An adapter that memorized “experts cannot mentor” will fail when a new association permits it. A model that learned to apply the supplied rule should change its answer when the permission changes. That is the behavior the experiment can test.

**Evidence of success.** Report wrong-role approvals, failures at equality, false rejections and cases where missing information was treated as a known fact. Compare the raw decisions with the deterministic policy evaluation. If the plain rule evaluator already handles structured inputs perfectly, keep it as the operational authority. Only the model’s independently scored prediction demonstrates learned rule application.

**Implementation check.** Change a policy version and rerun without training or restarting the model where the harness supports snapshot changes. Confirm the new policy is present in the request, the old policy is absent, and the expected answer changes only for affected cases.

---

## 5. Symbolic verification

### Why a correct-looking answer needs a second check

A model may name the right person and give a convincing explanation while citing the wrong company. It may also produce a perfectly formed response that violates an eligibility rule. Verification compares a specific prediction with facts and rules that the reviewer can inspect. This makes it possible to separate raw model quality from the protection supplied by additional software.

A schema is the contract for what fields and values a response may contain. [Pydantic](https://docs.pydantic.dev/latest/concepts/models/) can check that a prediction has a decision, reason, interpretation and evidence list. It cannot establish that the facts in those fields are true simply by verifying their types. The developer must implement the evidence and policy checks explicitly.

### What runs after generation

1. **Preserve the prediction.** Save the generated tokens and original response before doing anything that could change it. A model that returned prose around an invalid answer must still receive a format failure under the strict benchmark.
2. **Check the shape.** Parse one complete response and validate the fields against `Prediction`. Reject missing fields, duplicates and invented outcome names. Retain the failed answer in the report.
3. **Check the sources.** Confirm the evidence references exist in the authorized input snapshot. Check the member and policy belong to the same organization. A true fact from another association is still invalid evidence here.
4. **Check the reasoning claim.** Reconstruct the claimed event path and apply the policy to the model’s own interpretation. Check the reason, evidence completeness and requested clarification. Record exactly which check failed.
5. **Score the actual request.** When an approved case exists, compare the entire prediction with the independent key. A manual question has no reviewed interpretation, so show the consistency checks and mark it unscored.

The developer should keep these checks in `lab/verify.py` and the final comparison in `lab/score.py`. The browser should display the untouched prediction beside the verification result. A suppressed recommendation remains an error in the raw-model report.

### Deliberately break the answer

| Prediction deliberately supplied to the verifier | Expected behavior | What the test protects against |
|---|---|---|
| “David qualifies,” with no structured fields | Reject the response shape. | A readable answer cannot bypass the contract. |
| Sarah qualifies for German software mentoring, citing event `s2` and Arc Works. | Reject the path. Event `s2` belongs to Forge Works. | Combining real records into a false claim. |
| Michael qualifies for ITLA mentoring, citing the Guild policy. | Reject the reference even though it exists in the repository. | Substituting a different organization’s authority. |
| David qualifies, with a reference to a nonexistent expansion. | Reject the evidence and retain the otherwise correct decision for diagnosis. | A correct guess with fabricated support. |
| Michael qualifies for a consultation, with a valid path, when the original request asked for mentoring. | The prediction can be internally consistent. The reviewed request comparison must fail. | Treating a self-consistent answer as proof of correct interpretation. |

### What changes in the model?

The verifier changes no weights. It can be developed and tested before downloading Gemma by supplying known good and deliberately broken responses. If a repeated failure is caused by the model omitting an evidence reference, create fresh training examples that demonstrate complete references. Measure the original and adapted models under identical verification. If the checker itself rejects a valid path, repair the checker and repeat affected runs.

A later experiment may restrict the output grammar during generation. This can make malformed answers less frequent. It cannot guarantee that the right policy was applied or the cited firm belongs to the event. Keep constrained and unrestricted runs separate so readers can attribute the improvement correctly.

**Evidence of success.** Record the number of incorrect answers blocked, incorrect answers accepted and valid answers blocked. Report the fraction of requests still answered after verification. A system that blocks every request might allow no wrong recommendation while providing no useful service.

**Implementation check.** Save the original prediction, its verification report and its independent score as separate records linked by the same run and case identifiers. Replaying the stored response should reproduce the checks without a second model call.

---

## 6. Counterfactual reasoning

### What changes when one fact changes?

A single correct answer may be a lucky guess. A more informative experiment asks the same question twice while changing one fact that ought to matter. We also need pairs in which the result should stay the same. Together, these show whether the model is sensitive to the right difference.

For this study, a counterfactual is a controlled alternative version of a fictional situation. It tests observable behavior under an intervention. It does not establish that the model possesses a general internal theory of cause and effect.

### How to generate pairs

Create one approved situation with a known interpretation and supporting records. Copy it into a second, isolated snapshot. Change one business variable, recompute the expected answer from the tables and record exactly what changed. Store a shared pair identifier and expected relationship in the evaluation metadata. Keep those labels outside the model input. Run each member as a fresh conversation so that the model cannot simply compare it with the previous answer.

For an intervention on an event, change the company reference and regenerate the affected graph. For an intervention on wording, keep every fact and rule identical. If a variation changes both role and availability, discard it or label it as a separate interaction test. The pair by itself would no longer identify which condition caused the change.

### Examples to run

| Original situation | Single change | Expected result |
|---|---|---|
| An ITLA member asks Michael for ongoing mentoring about German software expansion. | Change only his recorded role from expert to mentor. | His eligibility changes from ineligible to eligible. |
| Sarah is assessed for German software mentoring. | Point her German event `s2` to Arc Works instead of Forge Works. | Her history now contains a qualifying event. The answer becomes eligible. |
| David is eligible for ongoing software mentoring for Germany. | Change availability from true to false. | He becomes ineligible because he is unavailable. |
| Priya’s availability is unknown. | Confirm she is available. | Her outcome changes from insufficient evidence to eligible. |
| Sarah’s event list is displayed in one order. | Reverse the order while preserving both links. | Her German software result stays ineligible. |
| An available Guild expert meets the minimum of five years. | Increase the record from five years to six. | The answer stays eligible. |

The company-link experiment deserves particular care. Editing Sarah’s German event changes the graph slice because Forge Works may no longer be reachable. That is an expected consequence of the single change. The source difference should still be exactly one company reference. Retain both source and rendered input hashes so a reviewer can inspect the effect.

### How to use the result for model development

First test the original 12B, E4B and E2B on the same paired situations. If the larger model consistently handles the company change and the smaller model does not, generate different training pairs with verified answers. Apply direct adapter training to one student and verified teacher examples to another copy of the same student. Retest both on unseen pairs. Keep complete pairs together when dividing examples into training, development and test sets.

Repeat the tests after quantization, pruning or runtime conversion. A compressed model can preserve overall accuracy while losing a narrow distinction, such as “at least five” versus “more than five.” The pair report makes that regression visible.

**Evidence of success.** Count a pair as correct only when both decisions, interpretations and required evidence are correct. Report expected changes separately from stable outcomes. If a model gets 8 of 10 change pairs and 6 of 10 stable pairs completely right, the combined score is 14 of 20 pairs, or 70%. Those numbers illustrate the calculation. They are not experimental findings.

**Implementation check.** Verify the source difference, independence of conversations, reviewed keys and group membership for every pair. If a shortened prompt drops the changed fact, flag an input failure before drawing conclusions about the model.

---

## How the team decides what to change

Read the captured input before proposing training. The least expensive way to locate an error is often to substitute one independently verified intermediate result, rerun the same case and observe whether the failure remains. Keep these diagnostic runs separate from the production-shaped benchmark.

| Observation | Next test | Engineering decision |
|---|---|---|
| The model misses a correction. | Provide the correct final fields and repeat. | If the remainder succeeds, focus training on interpretation and changed requirements. |
| A required company is missing from the prompt. | Compare the serialized context with the source table. | Fix retrieval or formatting before changing weights. |
| The model joins unrelated records. | Supply a correctly joined event table as a diagnostic control. | Compare a representation change against adapter training on linked evidence. |
| A new association’s rule is ignored. | Hold the person constant and replace only the rule. | Test training on varied policies while keeping live policies external. |
| A valid alternative path is rejected. | Replay the raw prediction against all accepted paths. | Correct the verifier and rescore saved predictions. |
| Quality falls only after compression. | Reload the original and converted high-precision parents before rerunning the compressed copy. | Identify conversion or precision loss before authorizing recovery training. |

The final research report should show which behavior came from the model, which information the system supplied and which errors the checker caught. Compare direct adaptation of the two existing small models with learning from the 12B teacher and, if implemented, structural reduction of 12B. For each path report the model revision, changed weights, test results, resource costs and limitations. A peer should be able to reproduce a decision, challenge it and locate the exact record or model change that affected it.

