# Applied Neurosymbolic Techniques for the Gemma 4 Mentor Lab

**Shaun Pritchard**  
Engineering guide for model development, independent evaluation and peer review

A member of the fictional International Technology Leadership Association (ITLA) asks, “Could Sarah mentor me on expanding a software company into Germany?” Sarah has led a software expansion and she has led an expansion into Germany. Those two facts sound persuasive. They describe different projects. We need a model that can recognize the difference, apply the association’s rules and show which records support its answer. When the member adds, “Actually, make that France,” the answer should change.

Our research question is which development approach preserves this behavior most effectively on a smaller device. We will compare adapting an existing Gemma 4 small language model (SLM) with reducing a larger Gemma 4 model and recovering any lost capabilities. We will also test whether teaching a small model from the larger one adds value. We measure what the model does on its own before we count any help from external software.

**Current state.** The companion data package contains four worked demonstrations, 240 synthetic requests, proposed answers, a local graph and an automated checking system. The 240 proposed answers still require independent review. The package contains model engineering scripts, but we have no completed comparison of the full Gemma checkpoints. All example outcomes below are reference expectations or explicitly marked illustrations. The experiment results database and the additional diagnostics identified here are design requirements.

## How to use this guide

For a first walkthrough, follow Sarah through the six sections in order. For implementation, start with the four demonstrations, check the source files and get the answer key reviewed before training. All paths beginning with `build/` or `source/` refer to the existing `mentor-data/` package. The model runner has its own working directory. The commands later in the guide identify when to change directories.

| Capability | What we ask the model to demonstrate | What we check independently |
|---|---|---|
| [1. Semantic parsing and contextual understanding](#1-semantic-parsing-and-contextual-understanding) | Interpret a request and preserve the details a correction leaves alone. | Compare the service, industry, destination and clarification request with reviewed labels. |
| [2. Knowledge graphs and ontologies](#2-knowledge-graphs-and-ontologies) | Read the supplied records and refer to the right people, companies and events. | Verify that the graph supplies exactly the authorized facts and preserves their relationships. |
| [3. Multi-hop reasoning](#3-multi-hop-reasoning) | Connect several facts about the same expansion. | Reconstruct each proposed connection from the source tables. |
| [4. Symbolic rule reasoning](#4-symbolic-rule-reasoning) | Apply the current association’s conditions and distinguish missing evidence from a known failure. | Recompute the decision and its reason in the agreed order. |
| [5. Symbolic verification](#5-symbolic-verification) | Give an answer that a reviewer can substantiate. | Check the complete response and deliberately challenge the checker with broken answers. |
| [6. Counterfactual reasoning](#6-counterfactual-reasoning) | Change the right part of an answer when a fact changes and ignore irrelevant edits. | Compare both responses against their own keys and then against each other. |

The [data and review procedure](#data-and-review-procedure) explains what to release. The [model experiments](#model-experiments) describe how to run the two paths. The [evaluation procedure](#evaluation-and-comparison) defines the measurements. The [SQLite requirements](#sqlite-requirements) specify what to persist. The [file index](#file-index-and-handoff) identifies who produces each artifact.

### What we are asking Gemma to do

We select one candidate in advance. Gemma receives the conversation, that member’s record, the relevant expansion history, the companies involved and the applicable policy. It must identify the request, determine whether the person qualifies and cite the facts that justify the answer. It can also ask the member to clarify a request or say that the association lacks sufficient information. Searching a directory, choosing among candidates, scheduling a call and extracting new knowledge from transcripts are outside this test.

The neural part of the experiment is the language model that interprets those inputs and produces an answer. The symbolic part is the explicit set of record types, relationships, rules and checks that make the answer testable. We can teach Gemma to use these structures without storing the association’s roster in its weights. Six capabilities share the same examples. They do not require six separate training jobs, a live graph server or a separate adapter for each capability.

### Four reference requests

| ID | Request in brief | Correct result | Primary evidence |
|---|---|---|---|
| `demo-01` | Can Michael mentor us on German software expansion at ITLA? | Ineligible, role | Michael is registered as an expert. ITLA reserves ongoing mentoring for mentors. |
| `demo-02` | Same professional requirement at Guild | Eligible, match | Guild permits expert mentors with at least five years. Michael has seven and the right event. |
| `demo-03` | Can Sarah mentor us on German software expansion? | Ineligible, experience | Both events and both companies are needed to support the rejection. |
| `demo-04` | The member corrects only the country to France | Eligible, match | Sarah, policy 1, event s1 and Arc Works form the complete proof. |

The Michael demonstration changes the organization and the applicable policy. Treat it as a demonstration of organizational context. The generated `permission` pairs isolate the permitted-role rule within one organization.

### How we keep the comparison honest

```mermaid
flowchart TD
  F[("Association facts and policies")] --> G["Build scoped graph"]
  F --> S["Join original tables in SQLite"]
  U["Member request"] --> R["Select member and render all linked events"]
  G --> R
  U --> I["Independently interpret the wording"]
  I --> S
  R --> M{{"Gemma predicts criteria, outcome and evidence"}}
  S --> K["Proposed answer for review"]
  K --> H{"Reviewer agreement?"}
  H -->|Yes| A["Frozen key"]
  H -->|No| X["Correct the source and rebuild"]
  M --> P["Preserve the original prediction"]
  P --> V["Score against the key"]
  A --> V
```

The reference calculation knows the intended interpretation. The model must infer it from the conversation. Both branches depend on the quality of the original records. Agreement between computer programs can catch inconsistent joins, but cannot establish that a sentence was labeled correctly.

A reviewer can trace every claim to its source. The scoring program sees the expected answer after the prediction has been saved. In ordinary evaluation the model receives neither the answer nor an advance signal that a pair should change. When we try a software-assisted alternative, we retain both the original answer and the resulting decision. This separation lets a reviewer identify which change actually helped.

---

## 1. Semantic parsing and contextual understanding

### What the model must learn

Semantic parsing turns a sentence into the specific requirements we can test. Contextual understanding determines how a later sentence changes those requirements. “One advisory call” and “ongoing mentoring” imply different services even when the person and business are identical. A service mistake can cause a perfectly implemented rule to produce the wrong recommendation.

In Sarah’s example, the word “France” changes just the destination. We first ask whether the model understood the conversation. We can answer that question before checking a single eligibility rule.

| Request | Service | Industry | Market | Expected behavior |
|---|---|---|---|---|
| Original question, `demo-03` | Mentoring | Software | Germany, `DE` | Interpret the full request. |
| Same question followed by the correction, `demo-04` | Mentoring | Software | France, `FR` | Replace Germany and retain the other two values. |
| Illustrative follow-up, “Actually, just one call.” | Consultation | Software | France | Change the service and leave the market intact. |
| Illustrative follow-up, “I still haven’t decided between a call and ongoing help.” | Unresolved | Software | France | Ask which service is wanted. Preserve the details we do know. |

### What the data supplies

The request file contains `id`, `split`, `pair`, `family`, `group`, `change`, `org`, `snapshot`, `member`, `reverse_events` and `turns`. The first six are evaluation metadata. The `family` keeps related language examples together, `pair` links two versions and `change` names the intended difference. Organization, snapshot and member select the facts. The order flag changes presentation only. The ordered list of user turns is the actual language input. Use one to eight nonempty turns of at most 2,000 characters each.

The intent file contains `id`, `mode`, `industry` and `market`. A mode is `mentoring` or `consultation`. The other two use the vocabulary above. An unresolved field is JSON null. The distinction between an omitted service and unknown availability is important. The first requires a question for the user. The second requires better organizational records.

For `demo-04` the first request names Germany. The next turn says “Actually, make that France.” The proposed interpretation is ongoing mentoring, software, France. Industry and service survive the correction. The code generator proposes this interpretation before any language model runs. The reviewers confirm whether the sentence really implies it.

The `.jsonl` extension means that each line is a separate record. Join requests to intended meanings by `id`. Read them side by side during review, then hide the intended meanings during inference. The model can learn this mapping without a graph connection. Our complete benchmark keeps the authorized records in the prompt so that we can see whether distracting facts affect interpretation.

| Training pair in `build/checks/casebook.csv` | What varies | What the answer must preserve |
|---|---|---|
| `case-o6132`, Lin Patel | Germany becomes France. A previously valid match is lost. | Ongoing mentoring and software. |
| `case-o1799`, Farah Vale | Monthly mentoring becomes a single call. | Software and Germany. |
| `case-o5689`, Quincy Yu | Manufacturing becomes software. The person still qualifies, but a different project supports the decision. | Consultation and France. |
| `case-o2690`, `case-o3119`, `case-o9758` | A service, market or industry is missing from one version. | Every supplied detail. Ask only for the first unresolved field. |
| `case-o7849`, Kit Ito | A later statement leaves the service undecided. | Manufacturing and France. Do not infer a service from the member’s role. |

### How we apply it to the model

1. Use `synthesize.py` to create a new version only when more records are needed. For the existing version, inspect `source/requests.jsonl`, `source/intent.jsonl` and the blind review worksheet. Require the reader to infer the final meaning from the conversation independently.
2. Use `pipeline.py` and `contract.py` to assemble the scoped inputs and enforce the permitted field types. The common instruction in `prompt.txt` defines the two services, accepted values, corrections and missing-information behavior. Run `lab.py eval` on unchanged models first.
3. If the same error recurs on development examples, include contrasting, approved training requests that differ in just that detail. Low-rank adaptation (LoRA) adds small trainable adjustments inside the model. The training script compares the predicted answer with the reviewed target and updates those adjustments while the base model stays fixed. The whole response is supervised, including the three criteria.
4. Compare the original checkpoint with its adapter enabled and disabled on identical requests. A corrected destination accompanied by a new service error is a partial improvement. Record both changes.

### How we automate testing and validation

Save the first response, join it to its key by request ID and compare values rather than sentence wording. The `score` function in `lab.py` checks the criteria as a group. `audit_run.py` reports the first failed component. Extend the report reader to retain all three individual comparisons and join both halves using `build/checks/pairs.csv`. Score malformed answers as failures and report them separately. Do not silently discard them.

| Measurement | Numerator and denominator |
|---|---|
| Service or intent accuracy | Responses with the right service, including correctly unresolved values, divided by all requests. Also report results on requests with a known service. |
| Extraction accuracy | Correct industry values and correct markets, each divided by the number of cases. Separately count missing values and values invented where the key was unresolved. |
| Correction accuracy | Follow-ups with the revised field correct divided by follow-ups with an explicit correction. Report the subset where the first interpretation also passed. |
| Context retention | Unchanged criteria correct in both halves divided by the unchanged criterion opportunities in applicable pairs. Also count follow-ups that retain every unchanged detail. |
| Clarification | Correct `clarify` decisions with the correct `ask_for` divided by requests needing clarification. Count unnecessary clarification separately on all other requests. |
| Complete interpretation | Requests with all three fields correct divided by all requests. This is distinct from complete-answer accuracy, which also requires a valid decision and proof. |

For example, suppose Gemma returns mentoring, software and Germany after the correction to France. The service and industry pass. The market, correction and complete interpretation fail. If the first turn was correct, retention of the two unchanged fields passes. This breakdown tells us what kind of example to add next. In SQLite, retain the expected and predicted values for each field, the pair ID and the raw answer so the diagnosis can be repeated after compression.

---

## 2. Knowledge graphs and ontologies

### What the model must learn

The ontology is the vocabulary and the rules for connecting records. The knowledge graph contains the actual records connected according to those rules. The distinction makes the experiment portable. We can change a member’s availability without retraining the model or changing the definition of availability.

In this study, we define the ontology explicitly in `ontology.json`. We extract instances from the source tables. A model does not need to infer the ontology, guess the identity of a person or discover relationships from prose. Turning meeting transcripts into verified records was a different proposed use case and is outside this experiment.

A graph gives every expansion its own identity. Without that identity, “Sarah,” “software” and “Germany” could all appear in one profile and suggest a qualification she does not have. We want to teach Gemma how to read those links while keeping the authoritative facts outside the model. A new expansion or a change in availability should take effect as soon as we supply the new records.

### Seven entity kinds

| Kind | Example identifier | Stored values | Why the node exists |
|---|---|---|---|
| Association | `itla/association/itla` | Organization ID and name | Identifies who owns this graph. |
| Policy | `itla/policy/1` | Version, role lists, thresholds and availability requirement | Lets the model and reviewer cite the exact active rule. |
| Member | `itla/member/sarah` | Member ID, name, role, availability, years, completeness | Establishes eligibility facts for one person. |
| Expansion | `itla/event/s1` | Event ID | Prevents unrelated business and country facts from being combined. The ID uses `event` to match the runner. |
| Company | `itla/company/arc` | Company ID and name | Connects an expansion to one organization’s business record. |
| Market | `itla/market/FR` | Controlled country code | Identifies the destination. |
| Industry | `itla/industry/software` | Controlled sector code | Identifies the industry of the business involved. |

Every node has an ID, label, kind, description and two optional presentation coordinates in the CSV view. The GraphML file stores additional typed attributes, plus the graph’s organization, snapshot and ontology version. In GraphML the availability enumeration is text so `unknown` survives a round trip. The prompt serializer converts it back to JSON null.

### Six directed relationships

| Edge | Source to target | How it is derived | Cardinality and check |
|---|---|---|---|
| `HAS_MEMBER` | Association to Member | Same organization and snapshot | Each membership belongs to the one association in this graph. |
| `USES_POLICY` | Association to Policy | Current policy row | One active policy per graph. |
| `LED` | Member to Expansion | `expansions.leader` | A member may have many events. Each event has exactly one leader in this pilot. |
| `FOR_COMPANY` | Expansion to Company | `expansions.company` | One company per event. |
| `IN_MARKET` | Expansion to Market | `expansions.market` | One market per event. |
| `IN_INDUSTRY` | Company to Industry | `companies.industry` | One sector per company. |

### Follow Sarah’s actual record

```mermaid
flowchart TD
  A["ITLA"] -->|HAS_MEMBER| B(["Sarah"])
  A -->|USES_POLICY| P{{"Mentors only for ongoing help"}}
  B -->|LED| X["Expansion s1"]
  B -->|LED| Y["Expansion s2"]
  X -->|FOR_COMPANY| C["Arc Works"]
  X -->|IN_MARKET| F(["France"])
  Y -->|FOR_COMPANY| D["Forge Works"]
  Y -->|IN_MARKET| G(["Germany"])
  C -->|IN_INDUSTRY| S["Software"]
  D -->|IN_INDUSTRY| M["Manufacturing"]
  classDef market fill:#dbeafe,stroke:#2563eb,color:#163259
  classDef events fill:#eee8ff,stroke:#7550b7,color:#332963
  classDef sector fill:#d1fae5,stroke:#047857,color:#064e3b
  class F,G market
  class X,Y events
  class S,M sector
```

Arc Works connects to software. The German event connects to Forge Works. There is no valid German software path. A flattened list of markets and industries would erase the distinction. A similarity search might retrieve relevant records, but it cannot by itself establish that the records form a valid path.

### Which graph to load

| Location inside `build/graphs/` | Nodes | Edges | Intended use |
|---|---:|---:|---|
| `itla/core.graphml` | 19 | 23 | Original five-kind experience graph from the build specification. |
| `itla/association.graphml` | 21 | 30 | Full ITLA graph, including the association and active policy. |
| `guild/core.graphml` | 5 | 4 | Michael’s independently scoped Guild experience. |
| `guild/association.graphml` | 7 | 6 | Guild membership and policy alongside the experience. |
| `snapshots/<split>/<case-id>.graphml` | Varies | Varies | One isolated, complete graph for each of 240 generated requests. |

These are two views of each demonstration, not additional training cases. For ITLA, adding the association and policy produces two extra nodes, six membership links and one policy link. The core graph alone cannot supply a policy. Load `association.graphml` when building model input. Keep the scoped snapshots separate. Several snapshots use the same local IDs for controlled experiments. Combining them by node ID alone would silently overwrite history.

### How we supply the facts

The source tables hold memberships, companies, expansions, associations and policy versions. `pipeline.py` loads the tables into SQLite, builds a directed graph in NetworkX, checks its structure and produces the record for each request. NetworkX is a local graph library. GraphML is the portable file format we use to save the connections. A colleague can inspect either representation without an external account.

The context builder checks the graph scope, finds the selected membership, then follows outgoing `LED` links. It resolves each event’s company and market, then the associated industry. It attaches the full policy for both services. It never starts from a target country or queries for an eligible candidate. That would answer the question before the model sees it.

The generated cases include another member who led an event in the same area. The other member’s event is `e9`. A backward traversal from a shared company must not give the candidate credit for `e9`. The included test inspects exactly this failure. In a real shared application, access must also be enforced by the authenticated service before this scope is constructed.

### What belongs in the model input

Only `turns`, `member`, `events`, `companies` and `policy` go into the user message. The runner adds the common instructions in `prompt.txt`. Preserve the supplied order for the order-sensitivity tests. Never pass case IDs, split names, reference scores, `gold`, `alternatives`, reviewer identities, graph layout coordinates, the pair’s expected direction or an eligibility flag. The public input files have an outer ID for joining. Pass their nested `input` object, never the whole line.

The complete shape is defined in `runner.schema.json`. These nested fields make the link between graph records and model inputs explicit.

| Input field | Contents | Required relationship |
|---|---|---|
| `turns` | Ordered list of user utterances | Apply unambiguous corrections in order. |
| `member` | `org, member, name, role, available, years, history_complete, ref` | Exactly one chosen membership. Availability may be null. |
| `events[]` | `org, event, leader, company, market, ref` | Every leader is the selected member. Each listed company must resolve in the input. |
| `companies[]` | `org, company, name, industry, ref` | One entry per distinct referenced company. |
| `policy` | `version, mentoring, consultation, requires_available, ref` | Both service objects have `roles` and `min_years`. The policy reference carries the organization ID. |

A `ref` is the complete graph identifier that the model can cite. The experiment stores the snapshot separately. Match each prediction to its request ID before resolving citations so that a reference from an older snapshot cannot silently acquire newer facts. To regenerate the schema after an intentional format change, run `python check_records.py --emit runner-v2.schema.json` against a compatible build. Structural validation checks fields and types. The full graph and business checks still require `manage.py check`.

For inference the model supplies every answer field. For supervised training the correct response is the target. During restricted teacher distillation the correct interpretation is deliberately supplied as part of an answer prefix. That diagnostic is different from an independent end-to-end prediction.

### How we adapt Gemma

We first check whether the original model can refer to the supplied records accurately. If the graph included another person’s event, repair the data selection and repeat the affected runs. Training on contaminated inputs would teach a workaround for a software defect. If the records are right but the model cites a similar company or invents a member, train on reviewed examples where the correct answer cites only the records that support it. Vary names, local identifiers, company order and associations in new training families. Keep business facts out of the adapter configuration.

Michael illustrates the scope requirement. ITLA and Guild each have a record for Michael. An ITLA answer must use ITLA’s membership and policy even when the two organizations hold similar facts. In a separate development probe, change only the selected organization and load its snapshot afresh. A good result uses the new references without requiring a new adapter.

### How we automate testing and validation

1. **Check the graph before inference.** Validate each kind, legal endpoint, direction, required link and scope. Reject missing companies, orphaned markets, duplicates and cross-organization edges. Round-trip the saved GraphML and compare its nodes, edges and attributes with the graph built from source.
2. **Check what reached the model.** Compare the authorized membership, event set, company set and policy against independent database joins. Require every relevant record and zero foreign or unrelated records. Include the shared-company `e9` trap. A failed scope check blocks that dataset version.
3. **Check what the model cited.** Resolve each returned reference within the exact input. Record nonexistent or unauthorized references separately from valid references used in the wrong relationship. For a positive result, require a linked event and its own company. For a negative result, apply the evidence rules in section 4.
4. **Compare before and after adaptation.** Report correctly rendered contexts per request, scope violations, supported references per citation, complete accepted proofs per case and newly lost references. Measure accuracy again after changing record order. Distinguish a reference that exists in the graph from one that proves the requested qualification.

`manage.py check` and `test_data.py` cover data integrity and isolation. The current answer scorer accepts exact approved proof sets. Per-link diagnostics and persistent records of unauthorized citations are extensions. Store the graph version, input fingerprint, chosen scope and individual references with the prediction so an old answer is never checked against a newer graph.

---
## 3. Multi-hop reasoning

### What the model must learn

A hop is one connection between two records. We need several connections to establish that one person led the right company into the right market. Finding a member who has worked in software and who has also worked in Germany answers a different question. The test is whether the industry and the market belong to the **same expansion led by the selected person**.

For Sarah, start with her membership and follow each leadership link. Each event has two branches. One identifies the destination directly. The other identifies the company and then its industry. Only after both branches agree with the request can that event count as a match.

| Event Sarah led | Company and industry | Destination | Software into Germany? | Software into France? |
|---|---|---|---|---|
| `s1` | Arc Works, software | France | No. The country differs. | Yes. Both facts match. |
| `s2` | Forge Works, manufacturing | Germany | No. The industry differs. | No. Both facts differ. |

A rejection for Germany requires an examination of both events because the history is complete. An approval for France requires just one complete path. If the model approves France but cites Forge Works, the decision passes and the proof fails. The evidence gives us an observable test of the answer. It cannot establish which internal calculations the model performed.

### What the data supplies

Use `source/members.csv`, `source/expansions.csv` and `source/companies.csv` for the factual links. The scoped GraphML files preserve those links. `source/requests.jsonl` provides the question and `build/keys/` holds the expected proof after review. In both the training and test collections, five pairs change an event’s market and five change its company. The words of the request stay fixed.

| Training example | Controlled change | What it reveals |
|---|---|---|
| Xia Shaw, `case-o9039` | A manufacturing expansion for Iris Works, `e6`, moves from France to Germany. A different member already has a German event. | Xia gains a valid German manufacturing path only in the second version. Crediting the other member would produce a false approval in the first. |
| Cora Umar, `case-o3611` | German event `e6` changes from Opal Works, a manufacturer in this organization, to Iris Works, a software company. Opal still appears in a French event. | The original path is broken. Seeing the name Opal elsewhere cannot restore it. |
| Tomas Evans, `case-o5772` | Two events, `e1` and `e6`, each support the French software request. Their presentation order changes. | Either approved event with its linked company is enough. Repeating a citation or combining both proofs fails the minimal-evidence rule. |

The local names and identifiers may recur in other organizations. Always resolve the industry from the selected organization’s company record. An association encountered during training cannot define what the same name means in a new test.

### How we adapt Gemma

Run the unmodified models with all authorized events visible, including distracting ones. When a model repeatedly combines two events, train the adapter on reviewed positive and negative examples with almost identical wording. The target includes the decision and the exact references. During training the model receives an error signal for choosing the wrong event even when it predicts the right decision. We provide a verifiable answer, without requiring a written account of the model’s private reasoning.

```mermaid
flowchart TD
  X["Text representation inside an attention block"] --> Q["Original query or value calculation"]
  X --> A["Small trainable projection"]
  A --> B["Expand and scale the adjustment"]
  B --> S(("Add"))
  Q --> S
  S --> O["Continue through the model"]
  O --> T["Compare answer tokens with reviewed target"]
  T -. "Update adapter weights during training" .-> A
  T -. "Update adapter weights during training" .-> B
```

The same query and value adjustments support the other capabilities. They do not create a graph inside Gemma. If the initial adapter fails, first vary the supply of difficult examples. Teach single-event cases before mixed-event cases as a separate training-order experiment. A later experiment could explicitly label the links of each path or contrast a valid proof against a deliberately mixed proof. Both require new training targets and a new evaluator. Expanding adapter coverage to other projections is another separate change. Keep one variable under test at a time.

### How we automate testing and validation

Use the `evidence_paths` database view to build the allowed paths independently of the returned answer. Check six questions in order. Does the membership exist in this scope? Did that member lead the cited event? Does the event belong to the cited company? Does that company have the requested industry? Did the same event enter the requested market? Does the current policy permit the recommendation? For a negative or uncertain answer, check whether the stated history is complete and whether the answer cites the entire examined set when required.

`pipeline.py` calculates acceptable proof sets and `lab.py` checks whole-set equality. For more detail, extend the audit to record one row per proposed relationship, its source and destination, and a pass or failure reason. A valid company reference attached to the wrong event should appear as a relationship failure. An event that does not exist should appear as an unsupported reference. For historical rejections, reconstruct the links from the source even though the answer returns an unordered collection of references.

| Measurement | How to calculate it |
|---|---|
| Complete path accuracy | Count match cases with the correct decision and one entire valid proof. Divide by all expected matches. |
| Relationship accuracy | Divide supported required links by evaluated links. Also report missing required links so a model cannot benefit from leaving them out. |
| Evidence precision and recall | For one accepted proof, divide the number of correct distinct references by the returned count and by the required count, respectively. Use one coherent proof for both measures. Show empty denominators as unavailable. |
| False associations | Count approvals that rely on a different member or combine incompatible events. Divide by the relevant challenge cases and report the count of affected approvals. |
| Negative proof coverage | Within cases requiring all events and companies, count complete, duplicate-free sets divided by the applicable cases. |
| Stability and retention | Count both-correct link pairs, order changes that preserve a valid answer and previously correct paths lost after each modification. |

For multiple valid proofs, first accept any exact set. For partial-credit diagnostics only, choose the approved set with the highest overlap relative to the union of returned and required references. Break ties by the canonical order in the key. Never combine fragments from two approved paths to turn an invalid proof into a success.

---

## 4. Symbolic rule reasoning

### What the model must learn

A symbolic rule states a decision in explicit terms that software can check. A person’s experience may be relevant while the service is still prohibited. Michael has seven years of experience, is available and led the right expansion. ITLA registers him as an expert and reserves mentoring for mentors. Guild permits experts with five or more years to mentor. The correct answer changes even though Michael’s professional experience is unchanged.

### Policies

The columns `org`, `snapshot` and `version` identify the rule in force. The remaining fields encode the permitted role list and minimum years for each service. CSV role lists use a vertical bar as their delimiter. The rendered policy represents them as arrays.

| Version 1 policy | ITLA | Guild |
|---|---|---|
| `mentoring_roles` | mentor | expert and mentor |
| `mentoring_min` | 0 | 5 |
| `consultation_roles` | expert and mentor | expert and mentor |
| `consultation_min` | 0 | 0 |
| `requires_available` | true | true |

In this experiment every recommendation requires a qualifying leadership event. Both services require availability. The database enforces the latter as true in this version. Supporting unrestricted availability or different experience types would require changing the schema, rule calculation, prompt and tests together.

For a one-time consultation, both demonstration policies allow Michael’s role. This is a useful manual probe. The two Michael demonstrations test the complete organizational context. To isolate the effect of a single policy field, use the controlled permission pairs.

### What the data supplies

`source/policies.csv` supplies the current service conditions. `source/members.csv` supplies the role, years, availability and completeness of the historical record. The event tables establish relevant experience. `source/intent.jsonl` records the proposed meaning that the independent evaluator uses to pick the policy branch. Gemma must determine that meaning from the conversation.

| Example | Expected effect |
|---|---|
| Wei Gray, `case-o9739` | Five years meets the five-year minimum. Four fails. Equality is included. |
| Quincy Long, `case-o5091` | An expert becomes eligible when the organization adds experts to the permitted mentoring roles. The person’s role stays the same. |
| Paz Long, `case-o1282` | Explicit unavailability blocks a qualified person. Unknown availability would require more information when every other condition passes. |
| David, Jennifer and Priya, ITLA manual probes | For German software mentoring, the records distinguish an available match, an unavailable match and a match with unknown availability. |
| Robert, ITLA manual probe | A French project is on file. With incomplete records we cannot reject him for lack of German experience. A positive French match remains usable. |

### Decision order and evidence rules

| Check in order | Return if satisfied | Required evidence |
|---|---|---|
| The mode, industry or market remains unresolved | `clarify` with `request` | No citations. Set `ask_for` to the first missing field in that order. |
| The service excludes this role | `ineligible` with `role` | Selected member and policy. |
| Experience is below the service minimum | `ineligible` with `years` | Selected member and policy. Equality qualifies. |
| Availability is explicitly false | `ineligible` with `unavailable` | Selected member and policy. |
| No matching event exists and history is complete | `ineligible` with `experience` | Member, policy and every examined event and company, each once. |
| Required availability is unknown | `insufficient` with `availability_unknown` | Member and policy. |
| No matching event exists and history is incomplete | `insufficient` with `history_unknown` | Member, policy and examined events and companies. |
| A matching event exists and all requirements pass | `eligible` with `match` | Member, policy and one complete matching event and company. |

An explicit correction supersedes the old value. An unresolved contradiction yields a missing field. A known failure takes precedence over an unknown organizational fact. For every outcome except clarification, `ask_for` is null. Each evidence ID must exist in the input. Reordering references is acceptable. Repeating one or adding unnecessary support fails strict scoring.

In practical terms, an unclear request is the member’s question to resolve. An unknown organizational fact requires the association to check its records. If availability is unknown and the complete history already disproves the requested experience, the known experience failure is sufficient. Additional probes should cover simultaneous failures, a changed threshold and a person with many years of experience who is unavailable. Treat new probes as new, reviewed data.

### How we apply rules and adapt the model

We compare three approaches on identical inputs. In the first, the original model reads the policy and decides. In the second, a trained adapter has seen examples of the same reasoning under different policies. In the third, the model supplies the interpretation and ordinary software applies the rules. The first two test model behavior. The third measures the value of moving enforcement outside the model.

```mermaid
flowchart TD
  C["Same request, member and policy"] --> M["Original or adapted Gemma"]
  M --> D["Save full model decision"]
  M --> I["Take predicted criteria only"]
  I --> E["Apply explicit rules to source facts"]
  R["Reviewed interpretation"] --> O["Compute reference from the same facts"]
  D --> A{"Compare each output with reference"}
  E --> A
  O --> A
  A --> F["Attribute error to interpretation, policy or evidence"]
```

Before training, use `gold` in `pipeline.py` and `independent` to check the policy against reviewed criteria. For a new hybrid run, pass the model’s criteria into a separate rule calculation and save the result under a different mode. If the criteria are invalid, log the failure. Never substitute the correct criteria to rescue a model score. The reviewed-input calculation is a control for the rules themselves.

If mistakes persist, train on paired examples around boundaries, with identical language and a change in just role, availability, years or permission. Include below, exactly at and above the minimum. The answer must name the correct reason and supporting records. Keep the current threshold and role lists in the supplied policy so that a policy change does not require retraining.

### How we automate testing and validation

In each 100-request split, the policy group has three pairs varying years of experience, three varying role, two varying availability and two varying permissions. For every request, record the expected rule, observed decision, reason and evidence. A role rejection justified by years is a wrong explanation even when both conditions would disqualify the person. Mark checks after a decisive stop as unevaluated unless the diagnostic explicitly computes them separately.

Measure decision and reason accuracy separately, then together. Report boundary performance, correct precedence, sensitivity to a changed policy and generalization across organizations. Count false approvals among cases that should not be approved, and show separate totals for explicit rejections, unclear requests and insufficient evidence. Count explicit false rejections among eligible cases separately from eligible cases deferred for clarification. A model that asks for clarification every time should score poorly on recall.

As a calculation example only, four disjoint groups with 24, 23, 25 and 22 correct decisions out of 25 each would give 94 correct out of 100. That illustration is not the package distribution. In actual reports use the denominators in the released files. Store the policy version, expected decision, predicted decision, applicable checks and violation reason for each run.

---

## 5. Symbolic verification

### What we need to prove

Rule reasoning produces a decision. Verification tests the answer that was actually returned. A model can give the correct decision using a record that is missing, belongs to someone else or contradicts its explanation. We preserve the answer exactly as received, then test each checkable claim against the authorized facts.

For Sarah’s French request, a passing answer identifies ongoing mentoring, software and France. It says she qualifies because her experience matches. It cites Sarah’s membership, ITLA policy 1, event `s1` and Arc Works. No clarification is necessary. A fluent answer with the same verdict and a German manufacturing citation fails.

### What we check and which files support it

| Check | Data or script | Example of a failure |
|---|---|---|
| Structure and completeness | `contract.py`, `runner.schema.json`, `build/schemas/` and the strict parser in `lab.py` | An answer is cut off, contains an extra field, repeats a key or uses an unsupported decision. |
| Interpretation | Reviewed criteria and the conversation in `build/inputs/` | The model answered a one-off consultation question as an ongoing mentoring request. |
| Scope and existence | Authorized references from the local snapshot | The reply cites a fictional “Global Dynamics” record absent from the input, or brings a Guild reference into ITLA. |
| Relationships | `evidence_paths` and the graph | The reply cites Arc Works as Sarah’s German expansion. Each component exists, but the link is false. |
| Logic and policy | `decision_facts`, `source/policies.csv` and the rule order | An expert is approved where the policy requires a mentor, or unknown availability is treated as confirmed. |
| Evidence sufficiency | `build/keys/`, including alternatives | A required policy is missing, one company is listed twice or the model rejects Robert without accounting for his incomplete history. |
| Whole response | the `score` function in `lab.py` and the `verify_reply` function in `pipeline.py` via `audit_run.py` | The verdict passes while the reason, requested clarification or proof fails. |

Pydantic, the validation library used in `contract.py`, checks the types and allowed values. The reply must include `criteria`, `decision`, `reason`, `ask_for` and `evidence`. The evidence list allows up to 64 strings. Passing the type check alone says nothing about the truth of a citation. The offline checker compares the returned values and references with the accepted key. A service that validates new user requests without a prepared answer key would need a separate live check against current facts and policies.

### How we test the checker before we test Gemma

`build/checks/verifier.jsonl` contains four correct responses and 28 deliberately damaged responses. The `challenges` function in `pipeline.py` creates seven changes to each of the four controls. The automated checks should accept all four controls and reject every altered answer for the intended reason. These are tests of the checking software. They never count as model predictions.

| Fixture label | Cases | What the checker should report |
|---|---:|---|
| `control` | 4 | Accept the original complete answer. |
| `incomplete` | 4 | Reject the unfinished response as a format error. |
| `foreign` | 4 | Reject a reference outside the authorized records. |
| `missing_support` | 4 | Reject an empty proof where evidence is required. |
| `extra_field` | 4 | Reject an unexpected response field. |
| `wrong_reason` | 4 | Reject the incorrect reason even if the decision passes. |
| `wrong_mode` | 4 | Reject the incorrect service in the interpretation. |
| `duplicate` | 4 | Reject repeated references even if their distinct set would be correct. |

Extend the fixture suite with a real but mismatched company, a valid alternative proof, a changed policy version, an incorrect clarification field and an invalid cross-snapshot lookup. Retain both positive and negative controls. Do not claim those new fixtures are in the original 32.

### How verification improves the model

```mermaid
flowchart TD
  A["Original prediction saved"] --> V{"Check against approved key"}
  V -->|Pass| P["Retain as a regression control"]
  V -->|Fail| F{"Where did the error originate?"}
  F -->|Data| D["Repair and re-review the dataset"]
  F -->|Checker| C["Add a fixture and repair the scorer"]
  F -->|Model| S{"Which split exposed it?"}
  S -->|Development| N["Create new training examples and review them"]
  N --> L["Train a separate adapter and retest on development"]
  S -->|Final test| H["Record the loss and preserve the frozen result"]
```

Verification itself needs no training. To make Gemma less likely to repeat a verified failure, create a new training example with the correct response and independent evidence. A further experiment could present individual claims labeled supported, contradicted or insufficiently documented. Another option is direct preference optimization, which trains on a preferred answer and a rejected alternative for the same input. Each requires new reviewed data and training code. The supplied runner trains against canonical answers, with an optional teacher signal.

If a repair or retry mechanism is added later, save the raw response, verifier finding, retry and final response independently. Score the first attempt, the rate of recovery and the additional delay. Restrict new training examples to independently reviewed training data. Avoid copying development or final answers into training.

### How we automate testing and validation

First compare the fixture outcomes with their expected categories. The checker’s false acceptance rate is accepted faulty controls divided by faulty controls. Its false rejection rate is rejected valid controls divided by valid controls. Track failures missed by type. Then measure actual model responses separately, including parse failures, unsupported citations, wrong relationships, policy conflicts, complete proofs and fully correct answers. Report how many claims could be checked, verification time and peak memory. A missing check is an untested claim.

A hypothetical run of 100 answers could have 99 structurally valid replies, 98 with valid entities, 94 with correct relationships, 97 with correct policy decisions, 92 with sufficient evidence and 89 complete passes. The columns overlap. Adding their failures would count some answers twice. The current `by_case.csv` records the first failure. A full diagnostic extension must record each check independently, including whether a check could run after a parsing failure.

---

## 6. Counterfactual reasoning

### What the model must learn

Counterfactual reasoning asks what would happen if one fact were different. We give Gemma two self-contained requests. We change one factor and predict which parts of the answer should change. This tests sensitivity to meaningful changes and stability when the change is irrelevant.

Imagine moving Sarah’s Arc Works expansion from France to Germany while leaving the original German request intact. Her answer should change from ineligible to eligible. Reversing the display order of her two projects should have no effect. These are explanatory variants. The actual Sarah demonstration changes the user’s requested country. The controlled pairs below isolate changes to facts, wording or presentation.

### What the data supplies

The file `build/checks/pairs.csv` has one row for each pair. Its columns are `split`, `pair`, `first`, `second`, `group`, `change`, `field`, `decision_changed`, `evidence_changed` and `interpretation_changed`. The first and second IDs identify separate requests. The final indicators describe the expected differences. Reserve them for the evaluator. There are two demonstration pairs and 120 controlled pairs across the remaining splits.

| Verified design example from training | What changes | Expected result |
|---|---|---|
| Lin Patel, `case-o6132` | The member corrects Germany to France. | Keep the service and industry. Change the market and withdraw the approval. |
| Xia Shaw, `case-o9039` | The relevant event moves into the required country. | Keep the request and approve the newly supported match. |
| Wei Gray, `case-o9739` | Five years becomes four against a five-year minimum. | Approval becomes rejection for years. |
| Tomas Gray, `case-o7631` | A nonmatching history changes from complete to partial. | Change from ineligible to insufficient. The examined records remain the same. |
| Quincy Yu, `case-o5689` | The requested industry switches from manufacturing to software in France. | Both answers approve. Move from Iris Works, `e3`, to Opal Works, `e6`. |
| Omar Ash, `case-o5679` | Experience declines from six to five where five qualifies. | Preserve the approval at the boundary. |
| Paz Quinn, `case-o1995`, and Wei Hsu, `case-o3754` | Reverse presentation order or alter an irrelevant event. | Keep the conclusion and a valid supporting set. |

### How we run and score the pairs

Run each request in a fresh model session. Preserve the turns inside a request but clear any previous conversation or cached state between requests. A model that sees the first result can exploit the test design. Join the predictions by ID only after both have been saved. Check each answer against its own key. Then evaluate the expected transition.

```mermaid
flowchart TD
  P["50 final pairs, 100 independent requests"] --> D{"Should the decision change?"}
  D -->|Yes| X["37 pairs"]
  X --> B["35 also change supporting references"]
  X --> K["2 retain the same supporting references"]
  D -->|No| E{"Should the required proof change?"}
  E -->|Yes| R["3 pairs change industry and evidence"]
  E -->|No| S["10 stability pairs"]
  B --> T["Require two complete correct answers"]
  K --> T
  R --> T
  S --> T
```

The table of changes describes the canonical keys. For cases with alternative accepted proofs, allow either complete proof. A change between two valid interchangeable citations on a reordered request is worth recording, but it is not an incorrect decision or proof. An unchanged wrong answer fails both correctness and strict stability.

| Measure | How to calculate it |
|---|---|
| Strict pair accuracy | Number of pairs with both complete answers correct divided by all complete input pairs. An absent prediction invalidates the run. |
| Decision sensitivity | On the 37 change pairs, require the correct original and revised decisions. Merely changing to another wrong answer earns no credit. |
| Missed and unnecessary changes | Count identical predictions where a decision must change, and changed predictions where it must remain stable. Report invalid outputs separately and retain failures in the denominators. |
| Evidence sensitivity | On pairs requiring a different proof, check that both responses cite accepted sets for their own versions. Report the three same-decision evidence shifts separately. |
| Invariance | For the ten stability pairs, require two correct answers under the irrelevant change. Record movement between equivalent accepted proofs separately. |
| Reasoning retention | Divide pairs correct for both reference and candidate by pairs correct for the reference. List lost and newly gained pairs by type. |

Suppose a model gets both answers right in 44 pairs, one right in five pairs and neither right in one. It passes 93 individual cases out of 100, but only 44 of 50 pairs, or 88%. Those 44 could consist of nine context pairs, eight relationship pairs, ten policy pairs, eight uncertainty pairs and nine stability pairs. If the reference passed 46 pairs and 43 of those also pass on the smaller model, retention is 43 divided by 46, or 93.48%. These figures illustrate the arithmetic. They are not measured Gemma results.

### How we adapt the model and investigate losses

The runner trains each side of a pair as an independent supervised example. It applies no special loss for comparing the two sides. This is the lowest-complexity starting point. If the model ignores relevant changes, add reviewed near-misses to the training collection. If it reacts to irrelevant changes, vary order and distracting facts while preserving the correct decision. A future paired objective could reward correct differences on changed fields and consistency on preserved fields. It must allow different proofs when the new request requires them.

For a teacher-assisted comparison, check the teacher’s answer on each half independently. Inspect changes in its decision probabilities only as a diagnostic because the current teacher sees the correct interpretation. During pruning, compare activations across calibration pairs, temporarily disable candidate channels and remeasure development pairs. An activation difference alone cannot prove that a channel causes a behavior. Keep a record of the actual loss after disabling it. After quantization, find pairs that failed for the first time. If the converter supports it, restore higher precision selectively in a new development trial. These layer, channel and precision sensitivity experiments require additional instrumentation.

---
## Data and review procedure

### First session with the existing package

Start by comparing the two Sarah requests. Extract the existing `Gemma-4-Mentor-Data.zip` package into a new directory. Open a terminal in the extracted `mentor-data/` folder containing `manage.py`. The supplied files work independently of the existing graph API, browser and model runner.

### Open the records without installing anything

| Open this file | What to look for |
|---|---|
| `build/review/blind.csv` | Find `demo-03` and `demo-04`. Read the conversation, member, companies, events and policy without the answer. |
| `build/graphs/itla/entities.csv` | Find Sarah, the two events, both markets and both companies. |
| `build/graphs/itla/relationships.csv` | Follow the two `LED` relationships separately. Verify the company and market attached to each event. |
| `build/checks/casebook.csv` | Compare the two requests, interpreted fields, decisions, reasons and references. Keep this sheet away from a blind reviewer. |
| `build/runner/demo.jsonl` | See the exact record the existing Python experiment expects. Each line is a complete example. |

### Run the checks locally

Use Python 3.12. The graph and validation tools need NetworkX and Pydantic. The standard Python installation includes SQLite support. These commands require no model weights, remote database or paid account. The first dependency installation needs a package source or a prepared cache.

```bash
python -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python manage.py check
python check_records.py
python -m unittest -v test_data.py
python manage.py show --case demo-03
python manage.py show --case demo-04
```

On Windows Git Bash use `source .venv/Scripts/activate` instead of the second line. PowerShell uses `.venv\Scripts\Activate.ps1`. The original model kit uses Linux process counters. Run its training commands in Linux or Windows Subsystem for Linux unless you have already ported the runner.

**Expected behavior.** The checker reads 244 cases. The suite runs eight tests. Sarah’s first decision is `ineligible` for `experience`. The second is `eligible` for `match`. The association, candidate and facts stay the same. The correction changes the intended market from `DE` to `FR`.

Use the dependency versions recorded in `requirements.txt` and a compatible package source. If an exact version is unavailable, record the block and obtain a matching environment or test a new dependency lock as a separate build. Do not silently substitute a different environment and call the result identical.

The eight tests in `test_data.py` cover counts, scope, unrelated members, combined claims, graph round trips, the review gate, equivalent paths and a sample report. `check_records.py` checks the record formats. `manage.py check` checks the supplied build. These checks complement human review. None can decide whether a person reading an ambiguous request would agree with the label.

### Three collections supply all six capabilities

The package separates three logical datasets. The first establishes what happened. The second defines which facts matter under the current policy. The third describes what a member asked and how a reviewer would resolve it. Each file below is part of one of those three collections.

### Record identity and versioning

`org` identifies a fictional association. `snapshot` identifies a frozen state of the facts for a particular case. A local identifier such as `michael` is unique within its organization and snapshot. The same identifier is allowed in another organization or another snapshot. A candidate selected in one scope must never receive evidence from another.

The two demonstration associations use snapshot `base`. Each of the 120 generated pairs has a separate fictional organization and two snapshots. That gives 122 associations and 242 scoped versions of the data. The same person is deliberately repeated across a pair. Record counts therefore describe stored rows, not a count of unique human beings.

| Source file | Rows | Identity and use |
|---|---:|---|
| `source/associations.csv` | 122 | One organization per `org`. Supplies the display name and boundary. |
| `source/members.csv` | 487 | One membership per `org, snapshot, member`. Includes the selected candidate and, in generated cases, a second member. |
| `source/companies.csv` | 483 | One company per `org, snapshot, company`. Supplies its industry. |
| `source/expansions.csv` | 756 | One expansion per `org, snapshot, event`. Establishes who led which business into which market. |
| `source/policies.csv` | 242 | Exactly one active policy per `org, snapshot`. Defines access to each service. |
| `source/requests.jsonl` | 244 | One request per `id`. Includes turns, routing metadata for the experiment and the selected member. |
| `source/intent.jsonl` | 244 | Proposed human meaning per request. Never insert these fields into the evaluation prompt. |

### Associations, members and experience

CSV files use UTF-8, one header row and standard quoting. All key fields are strings. Keep leading zeros when opening them in a spreadsheet. The source generator uses simple lowercase letters, digits, underscores and hyphens for record IDs. Country codes are uppercase values. Do not use a person’s name as a join key.

| Field | Type and accepted values | Interpretation |
|---|---|---|
| `associations.org, name` | Unique organization ID and readable text | The association owns the membership and policy. |
| `members.member, name` | Local ID and readable text | The candidate is selected by ID. A name in the text is contextual. |
| `members.role` | `mentor` or `expert` | The registered service role. Experience alone never changes this field. |
| `members.available` | `true`, `false`, `unknown` | The importer maps these to true, false and null in JSON. Missing availability must remain unknown. |
| `members.years` | Integer at least zero | Years of relevant leadership experience. The threshold in this experiment is inclusive. |
| `members.history_complete` | `true` or `false` | Whether the supplied expansion history is complete for this task. A missing match has different implications when history is partial. |
| `companies.company, name` | Local company ID and readable name | Identifies the actual business that expanded. |
| `companies.industry` | `software` or `manufacturing` | One industry for each company in this pilot. |
| `expansions.event` | Local event ID | Keeps the destination and business attached to one real-world action in the fictional scenario. |
| `expansions.leader` | Foreign key to a member in the same scope | Records personal responsibility. An employee or board affiliation would not be enough. |
| `expansions.company` | Foreign key to a company in the same scope | Never join by industry or name. |
| `expansions.market` | `DE` for Germany, `FR` for France | Country entered by the business. It says nothing about where the member lives. |

The full demonstration history contains David, Michael, Jennifer, Priya, Sarah and Robert. Michael also appears independently in Guild. David supplies a straightforward match. Jennifer has matching experience but is unavailable. Priya’s availability is unknown. Robert’s only recorded expansion was into France, and his history is incomplete. Their records support manual probes even though the four frozen demo requests select Michael and Sarah.

The three logical collections serve different purposes. The association records establish who did what. The policies establish which actions are permitted. The conversations and interpretation records establish what was requested. A reviewed answer brings these together. Storing these same records as graphs, input files and answer keys does not create independent new evidence.

### Keep examples and measurements separate

A model that has memorized Sarah’s name can answer the demonstration correctly for the wrong reason. The experimental unit is therefore a **pair of requests** involving the same fictional member. Change one relevant fact, or one irrelevant detail, and check whether the answer changes in the right way. Keep both halves together throughout preparation, review and measurement.

### What goes into each file

Each row below corresponds to a file in `build/runner/`. The same stems identify the questions in `build/inputs/` and answers in `build/keys/`. These are projections of the same cases. Adding their counts together would count each request several times.

| File | Cases | Eligible | Ineligible | Clarify | Insufficient | Permitted use |
|---|---:|---:|---:|---:|---:|---|
| `demo.jsonl` | 4 | 2 | 2 | 0 | 0 | Understand the task, check integrations and warm up the runner. Exclude from scores and fitting. |
| `train.jsonl` | 100 | 51 | 39 | 6 | 4 | Supply reviewed targets for adapters, recovery training and teacher signals. |
| `development.jsonl` | 20 | 9 | 7 | 1 | 3 | Compare changes while building. Use failures to decide what to fix. |
| `calibration.jsonl` | 20 | 9 | 7 | 1 | 3 | Observe internal model activity on representative prompts for channel selection. Keep answers out of calibration. |
| `test.jsonl` | 100 | 51 | 39 | 6 | 4 | Evaluate frozen candidates. Never choose a threshold, prompt or checkpoint from these answers. |

The two 100-case files each contain 50 pairs. Different fictional organizations own the pairs in each split. The smaller files contain ten pairs apiece. Their purpose is rapid engineering feedback. For example, a single clarification error in development changes the result for that category from perfect to zero.

### Coverage of the 100-case comparison

We use five groups of 20 requests in each 100-case file. They describe **what changes in the test**, not five separate models or training jobs. Development and calibration each use two pairs per group. The counts below are design choices for this pilot. They do not estimate the frequency of real business requests.

| Group | Pairs in each 100-case file | What a correct model does |
|---|---|---|
| Context | 4 country corrections, 3 industry changes, 3 service changes | Updates the affected field and preserves the others. A new industry can change the proof while the member still qualifies. |
| Relationships | 5 market links, 5 company links | Follows the correct event even when all the relevant names are present in both versions. |
| Policy | 3 years, 3 role, 2 availability, 2 permitted-role changes | Applies the current organization’s policy and understands an inclusive minimum. |
| Uncertainty | 2 missing services, 2 missing markets, 1 missing industry, 1 unresolved conflict, 2 unknown availability values, 2 incomplete histories | Separates what the user can clarify from what the association must verify. |
| Stability | 4 ordering changes, 3 irrelevant event changes, 3 increases above the minimum | Keeps the same answer and supporting facts whenever the change has no bearing on eligibility. |

Of the 50 pairs in each large split, 37 change the decision and 13 preserve it. Three of the stable decisions require different supporting facts. A model that always changes its answer on the second turn will fail. A model that always repeats its first answer will also fail. Each half is a separate request with all of its own turns. Clear the model’s conversation state between records.

### How to keep the test independent

Our generator reuses vocabulary and sentence templates across organizations. The test measures transfer to new fictional records under the same narrow rules. It cannot by itself demonstrate transfer to unfamiliar industries, unrestricted dialogue or a production population. Because this archive includes the keys, anyone reading the entire archive can see them. Store the review and final scoring materials separately from the development checkout if a genuinely blinded comparison matters.

For a stronger follow-up, have a colleague write requests from the records without seeing the templates, then have a second person label the requests. Keep new paraphrases beside the case that inspired them. Reserve entire wording families and organizations for the follow-up. If the team has already changed the model in response to test failures, retain that test as regression data and commission a new untouched comparison.

### Review the answers before model development

The answer generator can agree with itself when it has misunderstood the wording. Human review breaks that dependency. Keep one immutable copy of `build/` and record review decisions outside it. The package will refuse to release rows with missing approvals, changed inputs or invalid answers.

### Conduct a blind reading

1. Copy `build/review/worksheet.csv` to `decisions.csv`. Keep all 244 rows intact. Give the reader the blank worksheet, `build/review/blind.csv` and the decision table in section 4. Withhold the casebook, pair annotations, intended interpretations, source code and answer files. For a sealed test, a separate custodian handles the test rows.
2. Read the request first. Record the final service, industry and country. Read the member and policy next, then trace each event to its own company. Choose the earliest applicable decision in the decision table in section 4. Cite the smallest acceptable proof or the complete examined set when absence of a match matters.
3. Ask a second person to check the interpretation and references against the actual facts. Resolve disagreements by inspecting the contested wording and policy. If the reference is wrong, correct the source and rebuild. If two readings are genuinely possible, revise the question or make clarification the intended behavior. Keep the disagreement in the review log.
4. Approve only after agreement. Keep the signed worksheet private, preserve the release manifest and provide only the necessary split to the person running each stage. The software compares reviewer names and answers. It cannot establish that two people actually performed the review.

### Enter answers in the worksheet

| Columns | What to enter |
|---|---|
| `id`, `split`, `row_hash` | Leave untouched. The hash ties approval to the exact runner record. Import as text to prevent spreadsheet conversion. |
| `reader` | Reviewer name or stable reviewer identifier. |
| `mode`, `industry`, `market` | Exact controlled values from the source field dictionary. Enter the literal text `null` for a missing or unresolved value. |
| `decision`, `reason` | Exact pair from the decision table in section 4, such as `ineligible` and `experience`. |
| `ask_for` | `mode`, `industry` or `market` if clarification is required. Otherwise type `null`. |
| `evidence` | Paste complete references separated by a vertical bar, with no extra spaces. Leave empty for clarification. |
| `checker`, `verdict`, `note` | Different reviewer identifier, `approve` for accepted cases and a brief note for any ambiguity or correction. Unresolved rows block release. |

For practice, the proof for `demo-04` is `itla/member/sarah|itla/policy/1|itla/event/s1|itla/company/arc`. Demo rows require no sign-off. Save the worksheet as a UTF-8 comma-separated file with the original header. Check that your spreadsheet has preserved `null` and has not converted it into a blank cell.

### Create a development release

```bash
python manage.py release --review decisions.csv --output reviewed-dev
```

Use the completed worksheet from the blind review. Never overwrite it with the blank template. The first release requires approved training, development and calibration rows. It retains the four demonstrations and omits the test file. Keep all the test IDs and hashes on the worksheet even if their answers are still blank. Once candidates and scoring rules are frozen, have the custodian complete the remaining rows and run the following in a fresh directory.

```bash
python manage.py release --review decisions.csv --output reviewed-final --include-test
```

Compare the SHA-256 file fingerprints for the shared splits in both `release.json` files. Any difference invalidates a direct comparison with earlier runs. Never change `approved` flags by hand. Reviewers may supply an accepted alternative proof. The release preserves the canonical target and its alternatives, which keeps the training order stable.

### Install a reviewed release in the model kit

For convenience, `companion/` includes a copy of the earlier model kit. Use a clean extraction of `Gemma-4-Model-Engineering-Kit.zip`. Call the directory containing `lab.py` the kit root. Its `data/` folder is a staging location. The canonical records remain here. Run the following from `mentor-data/` in Bash. The first two lines extract the included kit into a new location and set `KIT` for the rest of this terminal session. Use the same environment and model dependencies described in the kit for every `lab.py` operation.

```bash
python -m zipfile -e companion/Gemma-4-Model-Engineering-Kit.zip kit-work
export KIT="$PWD/kit-work/gemma-mentor"
(
  set -eu
  test -f "$KIT/lab.py"
  cmp prompt.txt "$KIT/prompt.txt"
  cmp contract.py "$KIT/contract.py"
  cmp models.lock.json "$KIT/models.lock.json"
  for s in train development calibration; do
    test ! -e "$KIT/data/$s.jsonl"
    cp "reviewed-dev/$s.jsonl" "$KIT/data/$s.jsonl"
  done
)
```

The existing kit already has the four original demos. Keep its demo file. The development commands audit those four splits automatically. The standalone `lab.py audit` expects all five files, so run it only after the test split is staged. If a comparison fails, resolve the version mismatch before proceeding. A result obtained with a changed prompt belongs to a different experiment.

---

## Model experiments

We begin with the Gemma 4 12B reference and the two existing smaller Gemma 4 models, E4B and E2B. All three receive the same task. The reviewed answers define correctness even when the larger model disagrees. Selecting a strong teacher is a separate decision from selecting the comparison baseline.

```mermaid
flowchart TD
  A["Reviewed training and development data"] --> B["Unchanged 12B, E4B and E2B"]
  B --> R["Record independent baseline scores"]
  R --> S["Adapt E4B or E2B directly"]
  R --> P["Calibrate and mask 12B channels"]
  R --> T["Validate a 12B teacher"]
  T --> D["Train a fresh small student with decision guidance"]
  P --> H["Remove channels, reload and recover"]
  S --> V{"Which candidates pass development checks?"}
  H --> V
  D --> V
  V --> M["Merge selected adapter with its own parent"]
  M --> Q["Test independent 8-bit and 4-bit copies"]
  Q --> F["Freeze candidates, evaluate once and audit"]
  R --> F
```

No Gemma weights are required to construct the graph, interpret the scripted changes, compute candidate answers or prepare the review. A real model run becomes necessary when we ask what the model predicted, how its internal layers responded or which learned weights changed. Keep all such outputs in versioned run directories outside the source data.

### Which resources are generated and when

| Resource | Input | Output and consumer |
|---|---|---|
| Model inventory | Exact model revision, configuration and tokenizer | `meta` describes dimensions and possible adapter locations. `inspect` writes `inventory.json` after loading actual weights. |
| Baseline behavior | Original model and the same evaluation inputs | `predictions.jsonl` and `report.json` establish raw responses, speed and scores. Preserve every failure. |
| Supervised adaptation | Original model plus reviewed train inputs and targets | `adapter/adapter_model.safetensors`, `adapter/adapter_config.json` and `losses.json`. Keep each adapter with its own base revision. |
| Teacher distribution | Selected 12B checkpoint and the reviewed training rows in order | `teacher.json` provides four decision probabilities and a use flag per case. Only the teacher-assisted training branch consumes this file. |
| Pruning choice | Original 12B plus calibration prompts | `keep.json` lists surviving channel positions per block. `model/` stores a masked control or structurally reduced weights. |
| Recovery | Reduced checkpoint and reviewed training answers | A new adapter with the reduced model as its parent. It cannot be substituted for the original 12B adapter. |
| Merged candidate | Matching base and adapter | `model/` includes the learned adjustment. Compare with the separate adapter before compression. |
| Low-precision candidates | Validated high-precision checkpoint | Independent 8-bit and 4-bit checkpoints plus a record of converted modules. |
| Evidence of a completed run | Matched source, model, software and command | `manifest.json` and `status.json` accompany weight-based runs. A partial write is never a completed experiment. |

### Prepare the runner and inspect the model

Use two terminal sessions. Keep one at `mentor-data/` with its data environment and the exported `KIT` path. In the second, open the extracted `kit-work/gemma-mentor/` directory. Set `KIT` to the absolute path of that directory if it is needed in the second session. Stop at any failed command. The supplied CPU inspection setup uses `uv`, a Python package manager. The separate training setup assumes a compatible NVIDIA graphics processor. These are the kit’s development environments. We have not selected a deployment device.

### Install the CPU inspection environment

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then run these commands. Open the terminal in the extracted folder. Stop at any failed command and inspect its message. Set `set -e` when copying loops into a Bash script. The first install requires internet access. The CPU list records the versions used for these checks.

```bash
uv venv .venv --python 3.12
source .venv/bin/activate
uv pip install --index-url https://download.pytorch.org/whl/cpu torch==2.9.1+cpu
uv pip install -r cpu-tested.txt
python -c 'import torch, transformers, peft; print(torch.__version__)'
```

### Prepare a separate training environment

For the full runs, use a single NVIDIA GPU that supports bfloat16, a 16-bit floating-point format. Select the supported PyTorch build for the actual driver. The following example uses CUDA 12.8. Change the wheel index if the [official PyTorch matrix](https://pytorch.org/get-started/previous-versions/) requires it. The CPU lock must never replace the GPU build.

```bash
deactivate
uv venv .gpu --python 3.12
source .gpu/bin/activate
uv pip install torch==2.9.1 --index-url https://download.pytorch.org/whl/cu128
uv pip install -r training.txt
uv pip check
nvidia-smi
python - <<'PY'
import torch
assert torch.cuda.is_available() and torch.cuda.is_bf16_supported()
print(torch.cuda.get_device_name(0))
PY
uv pip freeze > gpu-resolved.txt
```

For a CPU-only inspection, stay in the CPU environment. Use `python selftest.py` and `python test_quant.py` to exercise the small test networks after preparing the configuration resources. A successful check on a randomly initialized miniature model verifies the mechanics of the code. It says nothing about actual mentoring accuracy. For the real model runs, use the compatible training environment and a fresh output directory for each command.

### Check capacity before downloading

The reference has about 11.96 billion parameters. At two bytes per parameter, the weights alone occupy roughly 23.92 decimal GB. Activations, cached tokens, temporary buffers and training state require additional space. A 24 GB GPU is therefore no guarantee of success. Keep disk space for the original, masked, pruned and merged copies, or process them on separate runs.

**Stop condition.** If 12B cannot complete one forward pass and one training update on the selected host, move that experiment to a larger host. You can continue E2B testing separately. Retain the missing 12B measurement as pending.

### Inspect before downloading the large files

The following commands belong in the kit root. Use its environment, not the lightweight data environment. The supplied `models.lock.json` pins all three model revisions. The first loop fetches the small configuration and tokenizer resources. The second requires model access, disk space and adequate hardware. Run one model at a time when memory is limited.

```bash
mkdir -p runs
for m in 12B E4B E2B; do
  python lab.py fetch models/$m --small-download
  python lab.py meta models/$m > runs/$m-structure.json
done
for m in 12B E4B E2B; do
  python lab.py fetch models/$m
  python lab.py inspect models/$m --out runs/inspect-$m
  python lab.py eval models/$m --split demo --out runs/demo-$m
  python lab.py eval models/$m --split development --out runs/base-$m
done
python lab.py compare runs/base-12B runs/base-E4B runs/base-E2B
```

The included runner allows up to 384 generated tokens and disables thinking in the chat template. The package records checks of the supplied examples with the three pinned tokenizers and the engineering kit’s own answer encoder. Across 244 requests per tokenizer, the longest combined prompt and target measured 712 tokens for 12B and 708 for each smaller model. The longest answer measured 109 tokens. These measurements describe this dataset with this template. They establish neither memory fit nor accuracy. Repeat the check if the wording, prompt, number of events or tokenizer changes.

### Compare your inspection with the supplied inventories

| Checkpoint | Text blocks | Hidden width | Query / value targets | Trainable LoRA weights at rank 8 |
|---|---:|---:|---:|---:|
| Gemma 4 12B Unified | 48 | 3,840 | 48 / 40 | 5,193,728 |
| Gemma 4 E4B | 42 | 2,560 | 42 / 24 | 2,269,184 |
| Gemma 4 E2B | 35 | 1,536 | 35 / 15 | 1,339,392 |

These counts come from constructing the pinned architectures with Transformers 5.27.1. Some 12B attention blocks reuse the key calculation for values. Some smaller-model blocks reuse earlier key and value states. A script that assumes one separate value projection per block would target nonexistent matrices.

A text block is one stage of processing in the model. A query calculation helps determine which parts of the input receive attention. A value calculation provides information that attention carries forward. We place the adapter only on projections that actually exist. Confirm the inventory at the pinned revision and save the selected module names. The number of adjustable weights is a property of that configuration. It is not a count of the facts the model has learned.

### What a baseline run must record

Before making any changes, freeze the common prompt, model revision, task vocabulary, split fingerprints, generation settings and environment. Inspect every demo response. A broken template or truncated answer warrants a runner fix before an adaptation experiment. Keep the 12B baseline intact even if we later train a larger teacher. Retain both smaller baselines so we can identify changes attributable to adaptation.

For each development run, compare one untouched response per request, record all failed components and group errors under the six capabilities. Diagnose input, label and software faults first. Where the original model already meets the requirements, include it in the comparison unchanged. An adapter or a compressed checkpoint earns its place through measured improvements or a documented resource saving.

### Adapt an existing small model directly

Low-rank adaptation, or LoRA, learns a small adjustment to specific calculations inside the model. The kit chooses existing query and value projections in text attention, using rank 8, scaling parameter 16 and zero dropout. Inspect the inventory because some blocks may lack one of those projections. We freeze the original weights and train only the newly attached parameters.

For each approved training row, the model reads the common instructions and the scoped input. The target is the serialized canonical answer followed by its end marker. The training loss compares predicted tokens with the answer tokens. The user’s question is context and contributes no direct answer loss. There is one joint training collection for the criteria, decision, reason and evidence. The graph, rules and truth computation remain external.

```bash
for m in E2B E4B; do
  python lab.py fit models/$m --epochs 1 --lr 0.0001 --out runs/direct-$m
  python lab.py eval models/$m --adapter runs/direct-$m/adapter \
    --split development --out runs/dev-direct-$m
  python lab.py compare runs/base-$m runs/dev-direct-$m
done
```

One pass and the listed learning rate are reproducible starting settings. They have not been optimized for this collection. Check whether the adapter fixes the observed failures and whether any previously correct cases regress. If examples are scarce for one capability, add independently reviewed training cases for that failure in a new dataset version. Never duplicate the test rows.

The supplied training loop uses the AdamW optimizer with zero weight decay. It shuffles training records with a seeded order, uses one example per update, checks for finite loss and clips the gradient norm at 1.0. The default order seed is 42. Save the loss and gradient norm for each example. Confirm that only adapter parameters receive updates. Compare the same prompt with the adapter disabled, enabled and reloaded from disk. If the disabled run cannot reproduce the parent under the same deterministic settings, resolve the difference before attributing an improvement to training.

### Transfer a decision signal from 12B

Distillation here means letting the larger model provide an extra training signal. First validate its end-to-end answers. The teacher does not replace the reference labels. In the kit root, generate the real file with `python lab.py teach models/12B --out runs/teacher`. If an adapted teacher was separately validated, supply `--adapter runs/direct-12B/adapter` and use a distinct output directory. Record which teacher was used.

The runner shows the teacher the correct answer prefix up to the decision field and compares the four possible decision-token scores at temperature 2. The order is `eligible`, `ineligible`, `clarify`, `insufficient`. Each `records[id]` contains `prob` and `use`. The four probabilities must be finite, nonnegative and sum to one. The teacher loss applies only when the highest-scoring choice agrees with the reviewed decision. Every training case still receives ordinary supervised training.

From `mentor-data/`, check the teacher artifact against the approved training data before fitting a student.

```bash
python manage.py teacher --train reviewed-dev/train.jsonl \
  --teacher "$KIT/runs/teacher/teacher.json"
```

Check the teacher and adapter fingerprints against the chosen run manifest as well. The row digest is sensitive to order and content. Regenerate the teacher file after any change to the training release. Back in the kit root, train a fresh small-model adapter for each student.

```bash
for m in E2B E4B; do
  python lab.py fit models/$m --soft runs/teacher/teacher.json \
    --epochs 1 --lr 0.0001 --out runs/distill-$m
  python lab.py eval models/$m --adapter runs/distill-$m/adapter \
    --split development --out runs/dev-distill-$m
  python lab.py compare runs/base-$m runs/dev-direct-$m runs/dev-distill-$m
done
```

The added loss compares teacher and student probabilities at one decision point. The correct criteria are already in that prefix. An improvement here cannot establish that the student learned how to parse a correction or choose evidence from the teacher. Measure those behaviors on independently generated answers. A full response-distillation study would need separately generated and verified responses, rejected examples and provenance. This kit does not create or require that additional corpus.

The implementation adds a temperature-scaled divergence between teacher and student decision distributions to the ordinary answer loss. The weight is 0.25 and the temperature is 2. Report the count of training cases where this term was actually used. For the optional adapted-teacher experiment, create a separate 12B adapter with `python lab.py fit models/12B --out runs/direct-12B`, score it with `--adapter runs/direct-12B/adapter` on development and preserve the original teacher run. Generate a separate teacher file and repeat the same validation and student comparison under fresh names. Never load the 12B adapter onto E2B or E4B.

### Reduce 12B structurally and measure recovery

The other route changes the size of the original model. We first observe the values entering the feed-forward output projection, called `down_proj`, in every text block. The calibration pass sums the squared activation of each channel across prompt tokens. A channel with a small sum has seen little use on this sample. That observation is a hypothesis about what we can remove. It provides no guarantee that a rare reasoning behavior will survive.

```bash
python lab.py mask models/12B --remove 768 --out runs/masked
python lab.py prune models/12B --remove 768 --out runs/pruned
cmp runs/masked/keep.json runs/pruned/keep.json
python lab.py inspect runs/pruned/model --out runs/inspect-pruned
python lab.py eval runs/masked/model --split development --out runs/dev-mask
python lab.py eval runs/pruned/model --split development --out runs/dev-pruned
python lab.py fit runs/pruned/model --out runs/recovery
python lab.py eval runs/pruned/model --adapter runs/recovery/adapter \
  --split development --out runs/dev-recovered
python lab.py compare runs/base-12B runs/dev-mask runs/dev-pruned runs/dev-recovered
```

The mask zeroes the contribution of the selected channels while preserving the original dimensions. The structural edit keeps corresponding rows in the gate and input projections and columns in the output projection. The two runs should select identical positions. Stop if the files differ and check the parent, device, software and calibration release. The kit retains indices and checkpoint files. If research requires raw channel scores, save the numeric scores before sorting in `lab.py` and version the modified runner separately.

The initial 12B experiment reduces each of 48 intermediate widths from 15,360 to 14,592. Removing 768 positions from three matrices per block at hidden width 3,840 removes 48 × 3 × 3,840 × 768 = **424,673,280 parameters**. This leaves a large model. It is a controlled first cut, not evidence of an edge-ready model. Do not apply this edit to E4B or E2B. Reassess any larger reduction on development cases before committing to a final test.

### Merge and quantize a selected candidate

Quantization reduces how many bits represent selected weights. It does not remove the underlying parameters. The example below uses the directly adapted E2B model. Use a different output name and the matching parent for a distilled or recovered adapter.

```bash
python lab.py merge models/E2B --adapter runs/direct-E2B/adapter --out runs/merged-direct-E2B
python lab.py eval runs/merged-direct-E2B/model --split development --out runs/check-direct-E2B
python lab.py compare runs/dev-direct-E2B runs/check-direct-E2B
for b in 8 4; do
  python lab.py quant runs/merged-direct-E2B/model --bits $b --out runs/q$b-direct-E2B
  python lab.py eval runs/q$b-direct-E2B/model --split development --out runs/dev-q$b-direct-E2B
done
python lab.py compare runs/check-direct-E2B runs/dev-q8-direct-E2B runs/dev-q4-direct-E2B
```

The kit uses bitsandbytes for 8-bit or four-bit NormalFloat weights. Both exports start from the same unquantized parent. This implementation reads **no calibration data for quantization**. Calibration in this kit serves pruning. If we later select a method that measures activations before quantizing, feed that tool the same prompt-only calibration inputs. Save the exact converter version, module exclusions, scales, group sizes and per-layer precision choices with the result. Recheck the exported model in its destination runtime. The reference checkpoints do not establish browser or mobile compatibility.

### Preserve lineage for every result

Keep the whole run directory together. Capture the parent model and adapter fingerprints, release manifest, prompt, split, command, device, software versions and output hashes. Store failed runs separately. A file named `adapter_model.safetensors` alone cannot tell another engineer which model to use or which examples trained it. Never move teacher outputs, predictions or layer statistics into the source facts.

### Controls that distinguish model changes from software improvements

| Comparison | What remains fixed | What the result can establish |
|---|---|---|
| Original versus directly adapted small model | Architecture, evaluation data and prompt | Whether training improved the small model on this task. |
| Direct versus teacher-assisted small model | Base, supervised targets, update budget and test cases | Whether the extra decision signal contributed. |
| Original versus masked versus physically pruned 12B | Parent and selected channel positions | Whether the removal was harmful and whether the rewritten checkpoint behaves like the mask. |
| Pruned versus recovered | Reduced architecture | Which lost cases recovery training regained and which correct cases it broke. |
| Separate versus merged adapter | Learned adjustment and parent | Whether merging changed any prediction or citation. |
| Original precision versus 8-bit and 4-bit | Same parent checkpoint, runtime and input | Whether the lower precision changes quality, peak memory or speed. Include unadapted compressed controls where feasible. |
| Original response versus software-assisted result | Same model prediction and snapshot | How much improvement came from applying the external rules. |

A smaller file is useful only if we can load it, complete the task and report the resource cost. Quantization changes numerical precision, structural pruning removes parts of the model, and distillation teaches a different model. Keep those claims separate when presenting results.

---

## Evaluation and comparison

Choose candidates on development data. Write down the candidate directories, reference checkpoint, scoring rules, allowed hardware budget and tolerance for regressions before opening the final test. We have no confirmed target device. Without an agreed memory and latency budget, report measured resource use and leave the deployment decision open.

### Stage the frozen comparison

From `mentor-data/`, verify that the three reviewed development files have stayed unchanged and install the final test file once. If any comparison fails, stop. Keep the test key under the control of the person running the evaluation.

```bash
(
  set -eu
  for s in train development calibration; do
    cmp "reviewed-final/$s.jsonl" "$KIT/data/$s.jsonl"
  done
  test ! -e "$KIT/data/test.jsonl"
  cp reviewed-final/test.jsonl "$KIT/data/test.jsonl"
)
```

From the kit root, run the frozen reference and both unmodified small models. The last two commands illustrate a previously selected 4-bit candidate. Include each additional frozen candidate using its exact checkpoint path and a new output directory. For an unmerged adapter, evaluate its parent with `--adapter`.

```bash
python lab.py audit
for m in 12B E4B E2B; do
  python lab.py eval models/$m --split test --out runs/test-$m
done
python lab.py eval runs/q4-direct-E2B/model --split test --out runs/test-q4-direct-E2B
python lab.py compare runs/test-12B runs/test-E4B runs/test-E2B runs/test-q4-direct-E2B
```

The comparison prints missed and gained case IDs relative to the first run. Back in `mentor-data/`, use the independent report reader to join the recorded responses with the experimental groups.

```bash
python audit_run.py build "$KIT/runs/test-12B" reports/test-12B --release reviewed-final
python audit_run.py build "$KIT/runs/test-q4-direct-E2B" reports/test-q4 --release reviewed-final
```

For `development` use `--release reviewed-dev`. For `demo` omit that argument. A completed report must match its prediction file, dataset fingerprint, prompt, IDs and four recomputed headline metrics. The reader recognizes the older demo format without the two extra metadata fields. It writes `by_case.csv` and `summary.json` in a fresh destination.

### Read the result as a reviewer

| Measurement | Calculation | Why it matters |
|---|---|---|
| Complete-answer accuracy | Fully correct cases divided by all cases, including broken or truncated answers | A lucky verdict cannot hide a wrong criterion, reason or citation. |
| Eligibility precision | Correct positive decisions divided by all positive decisions | Measures how often an offered recommendation is eligible. It can be high even if the evidence is wrong. |
| Eligibility recall | Correct positive decisions divided by all truly eligible cases | Exposes a model that avoids making recommendations. The current test has 51 eligible cases. |
| Pair accuracy | Pairs with both answers fully correct divided by 50 test pairs | Tests whether the model responds appropriately to changes and ignores irrelevant edits. |
| Reference retention | Cases correct for both models divided by cases correct for the reference | A new success does not cancel a regression on another request. Inspect both lists of IDs. |
| Evidence and interpretation | Count field-level successes in `predictions.jsonl` using `checks`. Treat invalid answers as failed checks. | Separates a misunderstanding of the request from an incorrect graph join or citation. |
| Failure distribution | Group `by_case.csv` by `group` and `first_error`. Inspect both halves of each affected pair. | The first error aids diagnosis. It does not count all errors in the same reply. |
| Runtime and size | Report checkpoint bytes, peak process and graphics memory, and median and 95th percentile generation time on the same machine. | Reveals trade-offs after adapting, pruning or compressing the model. Exclude model download and loading from generation time. |

When no positive decisions are issued, precision is undefined. Keep the denominator visible. The runner uses a lower-middle value for its 50th percentile. The audit reader computes the ordinary median, averaging the two middle values for an even count. Preserve both definitions if reporting timing. Model generation time excludes graph retrieval. For total user latency, time the full request separately.

The proposed 95% accuracy target would require at least 95 complete passes on the 100-case test. A 95% precision target applies to positive decisions only. Neither means a 95% statistical confidence level. Report exact counts for clarification and insufficient evidence, where the test has only six and four cases respectively. To assess uncertainty, resample entire pairs together and compare the same resampled IDs across models. No result on this small template-based set can certify general reasoning ability or deployment readiness.

### Trace an error to its cause

Suppose an adapted model approves Sarah for Germany. Inspect `criteria` first. If it says France, the error occurred before the eligibility check. If it says Germany, compare the cited event and company with `evidence_paths`. A German manufacturing event paired with a French software company indicates an invalid join. If the input itself shows the wrong link, fix the graph builder and invalidate affected runs. When the input is correct, compare the original, adapted, merged and quantized answers on that same ID to identify where the regression first appeared.

Use a simple control when interpreting gains. Supply the independently reviewed criteria directly to the rule evaluator. This shows how far ordinary software can go once the request is understood. For a second control, pass only the model’s predicted criteria to that evaluator and record the resulting decision separately. This second control is a proposed extension. It must never replace the untouched raw prediction in a headline score.

### Additional diagnostics to implement

The existing runner supplies a complete pass, invalid-output count, eligibility precision and recall, pair accuracy and timing. The independent report verifies four headline metrics. We propose one additional reporting step after `audit_run.py`. It should read saved predictions without invoking Gemma again. Preserve the original run directory and write diagnostics to a new directory with the scoring version.

1. Match every request, prediction and reviewed answer by release, split and case ID. Require each case exactly once. A faulty model answer counts as a failure. A missing row caused by a failed job means the job is incomplete and cannot be ranked.
2. Parse the original text strictly. Retain the first failure for comparison with the existing audit, then calculate every applicable field, path, rule and citation check. Mark checks that could not be evaluated. Report the number of invalid or blocked cases alongside any conditional diagnostic.
3. Join the two predictions for each pair and compute the expected and observed changes in criteria, decision, reason, clarification and proof. Show both-correct, one-correct and neither-correct counts and the full list of regressions.
4. Compare each candidate directly with its parent and with the untouched reference. For the paired comparison, list retained, lost, gained and jointly failed case IDs. A candidate with the same overall accuracy may still have lost important cases.
5. Record checkpoint bytes, loaded model memory, peak system and graphics memory, generated tokens, generation time, input preparation time, verification time and total request time. Measure cold loading separately. Report generated tokens divided by elapsed generation seconds, alongside end-to-end latency. Record device, runtime, prompt length and warm-up procedure. Never substitute estimated file size for measured peak memory.
6. Report both cost and benefit. Record training time and model conversion time separately from repeated inference. If there is no measured energy use or agreed price rate, report the resource measurements and leave money cost unknown. Identify the smallest measured configuration meeting the declared quality and hardware conditions. If none qualifies, publish the remaining trade-offs.

To compare rates, report the candidate score minus the baseline score in percentage points. For example, a move from 96% to 94% is a loss of two points. To compare footprint, divide the reduction in measured bytes by the parent’s measured bytes. To compare speed, divide the parent’s median time by the candidate’s median time under matching conditions. Report ratios only with valid, nonzero denominators.

A 95% target and a goal of no observed losses answer different questions. Meeting the first does not prove the second. If a claim requires statistical equivalence, predefine an acceptable loss and a suitable independent study before drawing that conclusion. A paired uncertainty analysis can resample the 50 pairs with replacement, preserve both requests and use the same sampled pairs for every candidate. Record the number of repetitions, random seed and interval method. Do not optimize a model against that final interval.

---
## SQLite requirements

SQLite stores related records in a local file. We need it for two different questions. The supplied database answers “What did the association know at the time?” The proposed results database should answer “What did this model see, what did it say, and how did that answer change after we modified it?” Keep these responsibilities separate so a new experiment cannot rewrite historical facts.

### Existing database for association facts

Open `build/mentor.sqlite` locally. This is a populated relational database built from the source CSV files. GraphML provides the corresponding graph representation. The model does not require a database connection. A training job reads the already materialized JSON Lines files.

```sql
SELECT leader, event, company, market, industry
FROM evidence_paths
WHERE org = 'itla' AND snapshot = 'base' AND leader = 'sarah'
ORDER BY event;
```

| leader | event | company | market | industry |
|---|---|---|---|---|
| sarah | s1 | arc | FR | software |
| sarah | s2 | forge | DE | manufacturing |

The `decision_facts` view joins memberships to their active policies. The `evidence_paths` view joins events to companies on organization, snapshot and company together. The SQL reference never reads the graph’s answer. The second validator checks the graph-derived context against the same declared interpretation. Agreement establishes consistency across the two implementations. Both still depend on correct facts and language labels.

Use `schema.sql` as the authoritative schema. The five physical tables are `associations`, `policies`, `members`, `companies` and `expansions`. Open the built database read-only for evaluation. Two local member IDs can be identical in different associations or snapshots. Apply all scope keys before joining them. The request, interpretation, pair definition and reviewed answer remain in the versioned files. Do not add experiment results to `build/mentor.sqlite` because a rebuild would replace them and invalidate the manifest.

### Proposed results database

Create a separate local `experiments.sqlite` under a persistent results directory outside `build/`. The following is a proposed contract for a developer. The supplied scripts currently write reports and prediction files. They do not yet create these tables. A first implementation can import completed reports offline. It needs no web service, hosted database or change to model execution.

```mermaid
flowchart TD
  V[("Versioned data and reviewed keys")] --> C["Cases and pair definitions"]
  M["Checkpoint, adapter and settings"] --> R["Recorded run"]
  C --> I["One saved response per case and attempt"]
  R --> I
  I --> F["Field, link and rule findings"]
  I --> E["Evidence and verification findings"]
  I --> P["Results for both halves of each pair"]
  F --> A[("Metrics and regression reports")]
  E --> A
  P --> A
```

Start with the core tables. Store immutable identifiers as text, counts and token lengths as integers, durations in a documented unit and memory in bytes. Use nullable values for unknowns, and explicit states for passed, failed, blocked and inapplicable checks. Preserve raw text even when parsing fails. The following names describe the information the system needs. Related diagnostic views can share underlying tables.

| Core record | Identity | Required information |
|---|---|---|
| `experiments` | Experiment ID | Objective, planned comparison, reference model, acceptance criteria, declared hardware constraints, owner and creation time. |
| `dataset_versions` | Release fingerprint | Build manifest, review release, ontology, prompt and contract fingerprints, row counts, reviewer status and access-controlled path to the key. |
| `cases` | Release and case ID | Split, family, group, organization, snapshot, selected member, pair, turn count, input fingerprint and pointer to the frozen record. Keep labels out of inference-facing queries. |
| `model_versions` | Model fingerprint | Publisher revision, architecture, original parent, reduction method, retained channels, adapter fingerprint, precision and runtime format. |
| `runs` | Run ID | Experiment, model, release, prompt, split, command, device, dependencies, seed, decoding settings, start and end time, status and path to the manifest. |
| `artifacts` and `training_history` | Run plus artifact name or update number | File location, checksum, size, adapter configuration, teacher, epoch, example ID, loss, gradient norm, training time and error log. Keep large weights outside SQLite. |
| `inference_results` | Run, case and attempt | Exact model input or source pointer, original response, parse status, prediction, token counts, timings, peak memory, failure detail and response fingerprint. Use a distinct attempt for a retry. |
| `experiment_metrics` | Run, metric, group and scoring version | Numerator, denominator, value, unit, definition, exclusions, missing counts and comparison reference. Preserve undefined ratios as null. |

### Capability-specific records

The observation key is the release, run, case, attempt and scoring version. Carry that key into every case-level finding. A pair-level finding instead refers to both observations and the release’s pair definition. Store the actual predicted values beside the expected ones in the evaluation area. A reader must be able to recreate the score without rerunning the model.

| Capability | Table or reporting view | What to preserve |
|---|---|---|
| Interpretation | `semantic_results`, `context_results` | Expected and observed service, industry, market, clarification field, correction, retained slots, missing or invented details and each comparison. |
| Graph scope | `graph_snapshots`, `entity_results` | Organization, version, graph digest, member, authorized and retrieved entity IDs, missing nodes, unrelated facts and scope failures. |
| Connected reasoning | `reasoning_results`, `relationship_results`, `evidence_results` | Candidate event, leader, company, industry, market, checked link, approved alternatives, path completeness, wrong joins and citations. |
| Rule reasoning | `policy_versions`, `policy_evaluations`, `rule_results`, `rule_violations` | Scoped policy and digest, rule order, expected threshold, observed member value, rule outcome, first decisive rule, verdict and reason. Separate model and software outcomes. |
| Verification | `verification_results`, `verification_checks`, `verification_failures`, `evidence_validation` | Raw prediction reference, verifier version, check type, expected and actual findings, invalid references, blocked checks, measured overhead and final disposition. |
| Corrective work | `corrective_training_candidates` | Failure category, originating split, independent replacement example, reviewer, action and release. Prevent held-out items from becoming training records. |
| Paired evaluation | `counterfactual_pairs`, `counterfactual_changes`, `counterfactual_results` | Both case IDs, changed field, old and new values, expected and observed differences, accepted proof sets, individual scores and strict pair pass. |
| Cross-model diagnosis | `reasoning_sensitivity`, `reasoning_regressions` | Parent and candidate run IDs, case or pair, preserved or broken capability, first change associated with the loss, gain or regression. |
| Optional engineering probes | `layer_sensitivity`, `channel_sensitivity`, `precision_sensitivity` | Model and layer, affected channels, calibration version, intervention, parent, before and after scores, memory and time. Leave empty until the measurements exist. |

### Import, validate and reproduce a run

1. Create a versioned schema migration and turn on foreign-key enforcement for each connection. Use a unique key for each release and case, and for each run, case and attempt. Require the two case IDs in a pair to differ and to belong to the same release and split. Index the release and split, run and case, pair, policy version and failure category.
2. Import the release manifest, cases and pair definitions. Validate fingerprints against the source package. Require exactly one membership and policy in the selected scope. Maintain an evaluation-only connection to reviewed answers. A model-facing process should receive only the authorized input.
3. Read each run’s `status.json`, `manifest.json`, `report.json` and `predictions.jsonl`. Reject duplicate case IDs, inconsistent prompt or dataset fingerprints, missing answers and report disagreements. Preserve a failed job’s metadata with an incomplete state. Exclude it from candidate rankings.
4. Import each completed run and its findings in one transaction. An interrupted import must roll back. Reimporting the same run with identical contents should have no effect. A reused ID with different contents must raise an error. Corrections receive a new scoring version or run ID.
5. Recompute the four headline metrics from the stored rows. Compare them to the runner and `audit_run.py` reports. Rebuild the lost and gained lists from the original predictions. Verify that all 100 test records belong to exactly 50 pairs and that invalid responses remain in the denominator.
6. Exercise a deliberate duplicate, a missing half-pair, a foreign reference, a stale policy and an interrupted import. Run SQLite’s integrity and foreign-key checks, then restore a backup into a clean directory and reproduce the same scores. Keep the release files, configuration and run artifacts with the database backup.

The minimum useful review screen or exported report shows both requests, the changed fact, each expected answer, each original prediction and the failed checks. A reviewer should be able to move from a single lost pair back to the exact graph, policy, model and code revision. A local file and a report reader are sufficient for that workflow.

---

## Rebuilding the data and investigating failures

The database, exported graph and answer key are derived views. Correct mistakes at the source so that a rebuild cannot silently bring them back. For example, if Sarah’s first expansion actually involved another company, change the expansion’s company reference, rebuild the graph and review the resulting answers. A correction made only inside GraphML would leave the database and evaluation key inconsistent.

### Reproduce this version from the seed

Use the lightweight environment from the first data session and run these commands from `mentor-data/`. The generator starts with the original member, company and event records and four demonstration requests. It defines the two policies, selects synthetic names and constructs new pairs from controlled changes using random seed 1942.

```bash
python synthesize.py source-rebuilt
python pipeline.py source-rebuilt build-rebuilt
python manage.py check --source source-rebuilt --build build-rebuilt
```

Use new directory names on every attempt. On the same software stack, compare decisions, joined paths and files in `runner/` with the supplied build. Different SQLite or XML software versions may change physical file bytes. Verify the semantic content first and keep the manifest generated alongside each build. Do not copy an old manifest into a new build.

### Connect the existing association project

The existing project layout shows `knowledge-graph/data/entities.csv`, `relationships.csv`, `graphs/association.graphml` and `ontology/ontology.json`. Its display examples include Atlas, Nova, members, groups and policies for voting, ethics and dues. These illustrate organizational boundaries. They do not supply verified expansion histories or mentoring permissions. The original relationship loader and ontology were not available for a compatibility test.

1. Start by opening `build/graphs/itla/association.graphml` with the current graph loader in a separate profile. If your loader expects a fixed path, point a development configuration at this file. Keep the existing association file intact.
2. If your application instead reads CSV files, feed it both files from the same folder. The entity header is `id,label,kind,description,x,y`. The proposed edge header is `source,target,relation`. Map those three columns by meaning once you inspect the existing loader. Never infer edge direction from the order of records in a file.
3. Register the added node and link kinds in the viewer. Treat `ontology.json` as the vocabulary for this experiment. If the current ontology uses a different structure, make a translation in the loader. Preserve the difference between an expansion event and the destination of that event.
4. Load Guild separately. Selecting Michael there must return Guild’s policy. Switching back must remove the previous graph selection, cached evidence and previous verdict. The two fictional Michael records do not grant permission to join across organizations.
5. Compare the graph counts in section 2 and the four reference decisions at the beginning of this guide. This is the acceptance test for the integration. The included package does not change your running server or prove compatibility with its private API.

The six-column entity file is a **display projection**. It deliberately omits some typed attributes. Use GraphML or the source records to construct the model context. Parsing a description such as “mentor | 8 years” would reconstruct a weaker version of data we already have.

### Incorporate records from an existing graph

1. Copy the seven source files to a versioned folder. Treat the Atlas and Nova display data as a separate example until the actual relationship headers, predicates, policy definitions and organization ownership are available.
2. Map every external ID to `org`, `snapshot`, local ID and entity kind. Keep a private crosswalk with `source_system`, `source_id`, `org`, `snapshot`, `kind`, `local_id` and `review_status` if the source uses incompatible IDs. The synthetic package needs no crosswalk. Reject ambiguous matches instead of joining on names.
3. Convert a professional claim into an expansion only when the record establishes the leader, company, industry and destination together. A member’s address and a company’s office location cannot establish an expansion. Record unknown availability explicitly. Never invent a complete career history from an empty record.
4. Extract a separate policy row for each authorized snapshot. Verify the allowed roles, threshold and availability rule against the written policy. Stop if the source has no mentoring or consultation policy. A fictional policy may be created for a simulation if clearly marked as such.
5. Build request pairs for the selected records. Keep the full authorized graph in the builder and select only the candidate’s facts for input. Add the intended interpretation in a separate file. Rebuild and review before adding these records to a model experiment.

### Correct wording or add an experimental condition

To revise one sentence, edit the corresponding `turns` in a copy of `source/requests.jsonl`. Have another reader relabel the request in `intent.jsonl`. Check that the changed wording does not introduce a second difference between paired examples. For a permanent generator change, update `synthesize.py` and regenerate the complete collection. Preserve the previous version for comparison.

```bash
cp -R source source-v2
# Edit the copied records, then build into a new destination.
python pipeline.py source-v2 build-v2
python manage.py check --source source-v2 --build build-v2
cp build-v2/review/worksheet.csv decisions-v2.csv
# After the v2 review, stage only the v2 files.
python manage.py release --source source-v2 --build build-v2 \
  --review decisions-v2.csv --output reviewed-v2
```

The pilot fixes the split sizes in `pipeline.py`. Adding more cases requires a new version of `SPLITS`, matching generator counts, tests and reporting denominators. The model kit enforces 100 test cases in 50 pairs. To retain comparable results, grow training separately and preserve the current test definition. A new test size also requires updating the kit’s `audit` function. When changing vocabulary, update `contract.py`, `check_records.py`, `runner.schema.json`, `ontology.json`, `schema.sql`, the generator, decision functions, prompt, tests and matching kit together. Revalidate token lengths and regenerate every dependent teacher file.

### Check whether the model is exploiting shortcuts

The pilot uses deliberately simple patterns. A particular sentence template, event count, record order or local ID can accidentally predict an answer. Before claiming a model learned the relationship, inspect these features by decision class. Create a follow-up in which qualified and unqualified candidates appear with the same numbers of events, the same wording and randomly reassigned IDs. Update every citation consistently. If accuracy drops sharply, investigate the shortcut before making the model larger or adding more training.

The most useful next data additions would be human-written paraphrases, more unknown and clarification cases, and crossed cases where a known failure competes with missing evidence. Also test more than one valid proof and a candidate with no qualifying history. Add a separate safety suite for missing scope, deleted members, conflicting policy versions and unauthorized references. Those failures should stop retrieval before inference. They do not belong in the language model’s four business decisions.

### Troubleshoot before retraining

| Symptom | First check | Action |
|---|---|---|
| A source or artifact hash changed | File bytes, spreadsheet conversions, line endings and folder selection | Restore the original copy or rebuild and review a new version. |
| The graph has the right names but wrong results | Event direction, selected leader, industry join and snapshot | Compare `evidence_paths` with the exact model input. |
| The checker reports two changes in a pair | Changed fields and serialized order | Hold the other facts constant. A company reassignment can inadvertently remove the only visible instance of a company. |
| Review fails on an otherwise valid response | Reference scope, whitespace, literal `null` and duplicate citations | Check every field against the business rule. Add a legitimate alternative proof to the derivation if the generator omitted one. |
| The model kit refuses a file | Approval flags, release path and split content | Use the release command. Draft runner files intentionally fail training checks. |
| The teacher file no longer validates | Row order, edited answers, class order and parent revision | Regenerate from the approved training release and the selected teacher. |
| Compression loses only certain cases | First lost IDs, prompt length and differences between adapter, merged and compressed outputs | Repeat those development cases before changing quantization or training. Never optimize from the sealed test. |

---

## File index and handoff

Use the table below as a directory index. The generated database and files are already included. A colleague can inspect the experiment without downloading any neural network weights.

| Location | Contents and owner |
|---|---|
| `seed/` | Original demo records for members, companies, expansions and four requests. Preserve these as fixtures. |
| `source/` | Five factual tables and two JSON Lines files for wording and intended interpretation. These are the editable inputs for a new release. |
| `schema.sql`, `ontology.json` | Table definitions, joined views, node vocabulary, relationship endpoints and structural constraints. |
| `contract.py`, `prompt.txt`, `models.lock.json` | Answer types, shared system instruction and pinned model revisions matching the runner. |
| `synthesize.py`, `pipeline.py` | Generate the synthetic source, then construct and verify the derived artifacts. |
| `build/mentor.sqlite` | Local SQLite database containing the five fact tables and two views. Requests and labels live separately. |
| `build/graphs/` | Four demonstration GraphML files, two display CSVs per association and 240 complete case snapshots. |
| `build/schemas/` | Machine-readable definitions for requests, interpreted criteria and predictions. The separate `runner.schema.json` describes the complete record. Run `python check_records.py` to validate all five files. |
| `build/inputs/` | Five files with `id` and `input` only. Feed only the inner object to a model. |
| `build/keys/` | Five files with `id`, `gold` and `alternatives` for reviewers and scorers. |
| `build/runner/` | Five combined files with `id`, `pair`, `family`, `group`, `approved`, `input`, `gold` and `alternatives`. These are drafts until release. |
| `build/review/` | Shuffled blind reading sheet and blank decision worksheet. Only distribute the necessary rows to each reviewer. |
| `build/checks/` | Labeled casebook, pair differences, class distribution and 32 verifier fixtures. |
| `build/manifest.json` | SHA-256 fingerprints for build artifacts, source data, core generation code, ontology and prompt. Provides integrity checks, not a digital signature. |
| `manage.py`, `test_data.py` | Validate, inspect, stage reviewed releases, check teacher artifacts and exercise eight automated tests. |
| `audit_run.py` | Read a completed kit evaluation and write independent case-level diagnostics and a summary. |
| `check_tokens.py`, `verification/token_counts.csv` | Reproduce or inspect measured token lengths for each model revision and split. |
| `companion/Gemma-4-Model-Engineering-Kit.zip` | Separate copy of the earlier model runner, setup guide, pinned dependencies and four demo rows. Ignore the older `drafts.py` generator for this study. Use the new reviewed splits. |

To repeat the token measurements, fetch the small model resources under “Inspect before downloading the large files”, activate the model kit environment and return to `mentor-data/`. Use `python check_tokens.py "$KIT" > fresh-counts.csv`. The script imports your local kit’s `lab.py`. Use a trusted copy. It reads the supplied drafts only for encoding and schema checks. It does not change approval flags, load weights or train a model.

For this study the technical reference files are `Gemma-4-Data-and-Knowledge-Graph.md` in the data package and `Gemma-4-Model-Engineering.md` in the companion kit. The package’s model inventories, tokenizer counts, generation code and manifests are the sources for the numerical configuration and dataset counts in this guide. The fictional rules are local experiment definitions. No real association or vendor policy is implied.

**References from the model engineering kit.** [Gemma 4 12B](https://huggingface.co/google/gemma-4-12B-it), [E4B](https://huggingface.co/google/gemma-4-E4B-it), [E2B](https://huggingface.co/google/gemma-4-E2B-it), [PEFT LoRA](https://huggingface.co/docs/peft/en/developer_guides/lora), [PyTorch distillation](https://docs.pytorch.org/tutorials/beginner/knowledge_distillation_tutorial.html), [Minitron pruning research](https://arxiv.org/abs/2408.11796) and [bitsandbytes](https://huggingface.co/docs/transformers/en/quantization/bitsandbytes). The pruning fraction, adapter settings and four-outcome teaching method are experimental choices for this lab.

### Verification for this edition

We checked the package fingerprints for the 273 listed build files, seven source files and four generation files. The local SQLite integrity and foreign-key checks passed. We independently recalculated all 244 decisions, reasons, clarification fields and supporting sets from the supplied interpretations, facts and policies. We checked the decision and evidence changes across 122 pairs, including both demonstrations, and the expected outcomes of the 32 verifier examples. These checks found no discrepancies.

The independent calculation starts from the proposed interpretation. It cannot establish whether a human reader would assign that meaning to the request. The pinned NetworkX dependency was unavailable in the document review environment, so we could not rerun the original eight-test suite here. Run it in the project environment before releasing data. No Gemma weights were evaluated for this edition.

### What is already available

The supplied data has four demonstrations and 240 draft cases. The build provides graph snapshots, the populated association database, blinded review materials, proposed keys and 32 verifier examples. The three tokenizer inventories cover 244 examples each. The model runner supports evaluation, adapter training, decision distillation, channel masking and pruning, recovery, merging, quantization and comparison. The reference materials contain no trained adapter, measured full-model benchmark or completed device trial.

### What remains before we can report an outcome

- [ ] Confirm the four demonstration decisions, inspect the actual evidence and reproduce the automated data checks in the locked environment.
- [ ] Obtain independent review of training, development and calibration materials. Have the evaluation custodian hold the final test separately.
- [ ] Record the unchanged 12B, E4B and E2B results. Identify which failures belong to the model and which belong to data selection or evaluation.
- [ ] Extend the audit with per-field, link, rule, verification and pair-change diagnostics. Implement and test the proposed SQLite importer if persistent comparisons are required.
- [ ] Evaluate the two development paths and the teacher-assisted comparison. Preserve the original, modified and compressed checkpoints with the exact parent relationships.
- [ ] Freeze the comparison, release the final test, run each selected configuration and reconcile runner, independent audit and persisted results.
- [ ] Publish the complete passes, retained and lost capabilities, actual memory and latency, costs where supported and any unanswered deployment questions.

Our final report should allow a colleague to answer a practical question. If a smaller model gives Sarah the wrong recommendation, can we identify whether it misunderstood the correction, combined two projects, used the wrong policy, cited the wrong evidence or lost an ability during compression? That diagnosis determines what to change next and whether the smaller model is ready for a broader trial.
