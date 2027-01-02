# Gemma 4 Mentor Lab | Data and knowledge graph specification

**Implementation guide for the fictional association experiment · Dataset revision 1**

A member asks, “Could Sarah mentor me on expanding a software company into Germany?” Sarah’s profile contains both *software* and *Germany*. Her experience records tell a more precise story. She led Arc Works, a software business, into France. She led Forge Works, a manufacturer, into Germany. Neither expansion satisfies the original request. When the member corrects the destination to France, Sarah qualifies.

Our experiment asks whether a small language model can preserve that distinction as we adapt or compress it. We will test the unchanged Gemma 4 12B, E4B and E2B models, then compare direct adaptation of the small models with teaching from 12B and physically reducing 12B. All candidates must see the same authorized facts. None receives the answer key during ordinary inference.

The companion package contains the source records, two demonstration association graphs, 240 additional graph snapshots, a local SQLite database, the questions, proposed answers, review forms and scripts to rebuild and check them. The six techniques share these resources. A separate training corpus for each technique would make it harder to tell which model change helped.

> **Readiness.** You can open the graphs, run the data checks and inspect the four demonstrations immediately. The 240 additional examples have machine-derived answers and await independent review. Their approval flags are false. No model-generated preferences, trained adapters or model scores are represented as finished work.

## Contents

1. [Start with a working case](#1-start-with-a-working-case)
2. [Map the existing association project](#2-map-the-existing-association-project)
3. [Identify the source records](#3-identify-the-source-records)
4. [Define the ontology and construct the graphs](#4-define-the-ontology-and-construct-the-graphs)
5. [Produce an answer independently of Gemma](#5-produce-an-answer-independently-of-gemma)
6. [Separate demonstrations, training and evaluation](#6-separate-demonstrations-training-and-evaluation)
7. [Connect each neurosymbolic technique to the data](#7-connect-each-neurosymbolic-technique-to-the-data)
8. [Review and release the datasets](#8-review-and-release-the-datasets)
9. [Generate the model-dependent resources](#9-generate-the-model-dependent-resources)
10. [Score, compare and diagnose results](#10-score-compare-and-diagnose-results)
11. [Rebuild and extend the collection](#11-rebuild-and-extend-the-collection)
12. [Inventory and handoff checklist](#12-inventory-and-handoff-checklist)

## 1. Start with a working case

The fastest way to understand this project is to compare the two Sarah requests. Unpack the archive into a new folder, for example `datasets/mentor-data/` inside your repository. The commands below assume the terminal is inside `mentor-data/`. The supplied files work independently of the existing graph API, browser and model runner.

### Open the records without installing anything

| Open this file | What to look for |
|---|---|
| `build/review/blind.csv` | Find `demo-03` and `demo-04`. Read the conversation, member, companies, events and policy without the answer. |
| `build/graphs/itla/entities.csv` | Find Sarah, the two events, both markets and both companies. |
| `build/graphs/itla/relationships.csv` | Follow the two `LED` relationships separately. Verify the company and market attached to each event. |
| `build/checks/casebook.csv` | Compare the two requests, interpreted fields, decisions, reasons and references. Keep this sheet away from a blind reviewer. |
| `build/runner/demo.jsonl` | See the exact record the existing Python experiment expects. Each line is a complete example. |

### Run the checks locally

Use Python 3.12. The graph and validation tools need NetworkX and Pydantic. SQLite is included in Python. These commands require no model weights, remote database or paid account. The first dependency installation needs a package source or a prepared cache.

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

### Where each answer comes from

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

## 2. Map the existing association project

The screenshot shows a folder named `knowledge-graph` with `data/entities.csv`, `data/relationships.csv`, `graphs/association.graphml` and `ontology/ontology.json`. It shows the entity columns and examples of associations, members, groups and policies. It does not expose the relationship headers, ontology definitions, graph loader or the API’s serialization format. This guide preserves the visible entity convention and proposes explicit interfaces for the rest.

| Existing example | What can be reused | What would have to be added |
|---|---|---|
| Atlas and Nova | The idea that each organization owns its records and policies. | Bind every lookup to one organization and one version of its facts. |
| Maya, Leo and Sam | A local member ID and display name. | Define the member’s professional role, relevant experience, current availability and coverage of their history. |
| Board and research groups | A useful future test of group permissions. | Nothing for the current named-candidate task. No group qualification is inferred. |
| Ethics, dues and voting policies | Examples of policy records suitable for a general graph viewer. | Mentoring and consultation need their own machine-readable eligibility rules. Dues and voting do not establish eligibility. |
| `x` and `y` | Optional drawing coordinates for a visual graph. | Exclude both from model inputs, training targets and reasoning. |

The package uses the **International Technology Leadership Association**, abbreviated ITLA, and **Guild**. These are fictional cases. Atlas and Nova stay untouched. The generated organizations outside the demonstrations are also fictional. No customer data, memberships or policies were inferred from the screenshot.

### Integrate without overwriting the existing graph

1. Start by opening `build/graphs/itla/association.graphml` with the current graph loader in a separate profile. If your loader expects a fixed path, point a development configuration at this file. Keep the existing association file intact.
2. If your application instead reads CSV files, feed it both files from the same folder. The entity header is `id,label,kind,description,x,y`. The proposed edge header is `source,target,relation`. Map those three columns by meaning once you inspect the existing loader. Never infer edge direction from the order of records in a file.
3. Register the added node and link kinds in the viewer. Treat `ontology.json` as the vocabulary for this experiment. If the current ontology uses a different structure, make a translation in the loader. Preserve the difference between an expansion event and the destination of that event.
4. Load Guild separately. Selecting Michael there must return Guild’s policy. Switching back must remove the previous graph selection, cached evidence and previous verdict. The two fictional Michael records do not grant permission to join across organizations.
5. Compare the graph counts in Section 4 and the four decisions in Section 5. This is the acceptance test for the integration. The included package does not change your running server or prove compatibility with its private API.

The six-column entity file is a **display projection**. It deliberately omits some typed attributes. Use GraphML or the source records to construct the model context. Parsing a description such as “mentor | 8 years” would reconstruct a weaker version of data we already have.

## 3. Identify the source records

The package separates three logical datasets. The first establishes what happened. The second defines which facts matter under the current policy. The third describes what a member asked and how a reviewer would resolve it. Each file below is part of one of those three collections.

### Record identity and versioning

`org` identifies a fictional association. `snapshot` identifies a frozen state of the facts for a particular case. A local identifier such as `michael` is unique within its organization and snapshot. The same identifier is allowed in another organization or another snapshot. A candidate selected in one scope must never receive evidence from another.

The two demonstrations use snapshot `base`. Each of the 120 generated pairs has a separate fictional organization and two snapshots. That gives 122 associations and 242 scoped versions of the data. The same person is deliberately repeated across a pair. Record counts therefore describe stored rows, not a count of unique human beings.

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

### Request and interpretation records

The request file contains `id`, `split`, `pair`, `family`, `group`, `change`, `org`, `snapshot`, `member`, `reverse_events` and `turns`. The first six are evaluation metadata. The `family` keeps related language examples together, `pair` links two versions and `change` names the intended difference. Organization, snapshot and member select the facts. The order flag changes presentation only. The ordered list of user turns is the actual language input. Use one to eight nonempty turns of at most 2,000 characters each.

The intent file contains `id`, `mode`, `industry` and `market`. A mode is `mentoring` or `consultation`. The other two use the vocabulary above. An unresolved field is JSON null. The distinction between an omitted service and unknown availability is important. The first requires a question for the user. The second requires better organizational records.

For `demo-04` the first request names Germany. The next turn says “Actually, make that France.” The proposed interpretation is ongoing mentoring, software, France. Industry and service survive the correction. The code generator proposes this interpretation before any language model runs. The reviewers confirm whether the sentence really implies it.


## 4. Define the ontology and construct the graphs

The ontology is the vocabulary and the rules for connecting records. The knowledge graph contains the actual records connected according to those rules. The distinction makes the experiment portable. We can change a member’s availability without retraining the model or changing the definition of availability.

In this study, we define the ontology explicitly in `ontology.json`. We extract instances from the source tables. A model does not need to infer the ontology, guess the identity of a person or discover relationships from prose. Turning meeting transcripts into verified records was a different proposed use case and is outside this experiment.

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

### Load a graph and construct the exact input

Run this from the extracted folder. It reads Sarah’s graph, follows the relationships and prints the five input fields. The model sees both companies and both events, including the tempting incorrect alternative.

```python
from pathlib import Path
import json
import networkx as nx
from pipeline import getlines, scope, validate

r = next(x for x in getlines(Path("source/requests.jsonl")) if x["id"] == "demo-03")
g = nx.read_graphml("build/graphs/itla/association.graphml")
validate(g)
context = scope(g, r)
print(json.dumps(context, indent=2))
```

The context builder checks the graph scope, finds the selected membership, then follows outgoing `LED` links. It resolves each event’s company and market, then the associated industry. It attaches the full policy for both services. It never starts from a target country or queries for an eligible candidate. That would answer the question before the model sees it.

The generated cases include another member who led an event in the same area. The other member’s event is `e9`. A backward traversal from a shared company must not give the candidate credit for `e9`. The included test inspects exactly this failure. In a real shared application, access must also be enforced by the authenticated service before this scope is constructed.

### Use the database as an independent view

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

## 5. Produce an answer independently of Gemma

The answer key is a business specification. It starts with the independently labeled request, then applies rules to the actual records in a fixed order. A language model may draft new wording later. It cannot approve its own prediction or establish what the policy permits.

### Four reference requests

| ID | Request in brief | Correct result | Primary evidence |
|---|---|---|---|
| `demo-01` | Can Michael mentor us on German software expansion at ITLA? | Ineligible, role | Michael is registered as an expert. ITLA reserves ongoing mentoring for mentors. |
| `demo-02` | Same professional requirement at Guild | Eligible, match | Guild permits expert mentors with at least five years. Michael has seven and the right event. |
| `demo-03` | Can Sarah mentor us on German software expansion? | Ineligible, experience | Both events and both companies are needed to support the rejection. |
| `demo-04` | The member corrects only the country to France | Eligible, match | Sarah, policy 1, event s1 and Arc Works form the complete proof. |

The Michael demonstration changes the organization and the applicable policy. Treat it as a demonstration of organizational context. The generated `permission` pairs isolate the permitted-role rule within one organization.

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

### A complete target for Sarah’s correction

```json
{
  "criteria": {"mode": "mentoring", "industry": "software", "market": "FR"},
  "decision": "eligible",
  "reason": "match",
  "ask_for": null,
  "evidence": [
    "itla/member/sarah", "itla/policy/1", "itla/event/s1", "itla/company/arc"
  ]
}
```

The answer demonstrates the requested behavior. It does not expose private internal reasoning. When multiple events qualify, `gold.evidence` contains one complete path. The outer `alternatives` field records other accepted sets. The model returns only one proof. Training uses the canonical target. Evaluation accepts any approved equivalent set.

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


## 6. Separate demonstrations, training and evaluation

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

## 7. Connect each neurosymbolic technique to the data

The language model interprets the request and proposes a decision with evidence. The graph supplies the member’s authorized records. Explicit rules tell us what would count as a correct answer. Here is how to tell which part of the system contributed to the result.

### Semantic parsing and conversational context

**What the model learns.** A request for “one meeting” means consultation. A request for continuing guidance means mentoring. A follow-up can replace the market while leaving the requested service and industry intact. This conversion from everyday language to named fields is semantic parsing.

**What to supply.** Use `source/requests.jsonl` for the exact turns and `source/intent.jsonl` for the intended interpretation. In the runner, the answer’s `criteria` object is the supervised target for these fields. No word-by-word tags are required. The caller supplies the selected member. This experiment does not train a directory search or disambiguate two people with the same name.

**How to test it.** Read `case-o6132-0` and `case-o6132-1` in the training casebook. Lin’s market changes from Germany to France. Check all three criteria independently, even when the final decision is correct. A wrong market with a coincidentally correct decision is a parsing failure. An adapter can help if this repeats across new wording.

### Knowledge graph and ontology

**What the system supplies.** The graph stores the difference between a person, a company and an expansion the person actually led. The ontology defines which relationships can connect them. Member data changes outside the model. The same frozen model must work when a member changes roles or a new organization imposes different requirements.

**How to test it.** Retrieve Michael from ITLA, then from Guild. Compare the member, events, companies and policy in the two rendered inputs. Every reference must belong to the selected organization. Next inspect one generated graph. The second member’s events must remain in the graph and disappear from the selected candidate’s evidence. If either check fails, fix the lookup before training. The graph itself is never an adapter.

### Multi-hop reasoning

**What the model must infer.** To determine whether an experience qualifies, follow the selected person to an event, the event to a company and that company to its industry. The destination must come from that same event. This is a multi-hop question because the answer depends on several connected facts.

**What to supply and score.** Provide the full scoped event and company lists, including plausible distractors. The exact evidence set teaches the model which links justify the answer. Use `case-o9039` to test a market link and `case-o3611` to test a company link. Append `-0` and `-1` to see each pair. Preserve the original candidate and request in both halves. A correct outcome supported by another event fails. This tests reasoning over a supplied graph extract. Autonomous graph traversal would require a separate experiment.

### Symbolic rule application

**What the model must apply.** Supply the role list and years threshold for the requested service with the member’s actual values. The model predicts the result. The independent evaluator computes the correct result using the decision order in Section 5. A changed policy should take effect immediately without retraining.

**How to test it.** In `case-o9739` compare four years with five when the minimum is five. In `case-o5091` only the set of permitted roles changes. A model that memorizes “experts cannot mentor” will fail when an association explicitly allows it. Score the reason as well as the decision. A correct rejection attributed to lack of experience would point the reviewer toward the wrong remedy.

### Symbolic verification

**What the software verifies.** The prediction must obey the answer schema, refer only to available records and support the stated conclusion. Validation happens after recording the raw answer. The verifier neither corrects missing references nor asks another model to improve the response.

**How to test it.** Replay `build/checks/verifier.jsonl`. The 32 fixtures include valid replies and deliberately damaged versions of the four demonstrations. A duplicate citation, another association’s member ID, a dropped reference or an unexpected key must fail. These are tests of the scoring software. Do not feed the damaged replies to the model as correct targets. The scorer uses a known answer key and therefore cannot be treated as a live production verifier for arbitrary new requests.

### Counterfactual reasoning and stability

**What the experiment measures.** A counterfactual asks whether changing a specific fact should change the conclusion. If a complete history becomes incomplete, the absence of a match may no longer justify rejecting the person. Changing the order of two events should have no effect.

**How to test it.** Compare `case-o7631` for history completeness and `case-o1995` for event order. `build/checks/pairs.csv` identifies the changed field and whether criteria, evidence or decision should change. Grade both records before joining by pair. The model never sees the change label or the other prediction. A pair succeeds only if both answers pass. The same examples can teach the behavior through ordinary supervised adaptation. No additional model layer is necessary for this comparison.

### Where the scope ends

The current task asks whether **one named person** qualifies for mentoring or consultation. It covers service selection without dispatching a real tool. Open-ended recommendations would require a request with a candidate pool, a complete eligible set, agreed ranking and tie rules, and an answer for no qualified candidates. Transcript extraction would require source documents, text spans, identity resolution and independently reviewed proposed links. Neither dataset is necessary to measure the present objective. Keep those changes in separate versions so a higher score still means the same thing.


## 8. Review and release the datasets

The answer generator can agree with itself when it has misunderstood the wording. Human review breaks that dependency. Keep one immutable copy of `build/` and record review decisions outside it. The package will refuse to release rows with missing approvals, changed inputs or invalid answers.

### Conduct a blind reading

1. Copy `build/review/worksheet.csv` to `decisions.csv`. Keep all 244 rows intact. Give the reader the blank worksheet, `build/review/blind.csv` and the decision rules in Section 5. Withhold the casebook, pair annotations, intended interpretations, source code and answer files. For a sealed test, a separate custodian handles the test rows.
2. Read the request first. Record the final service, industry and country. Read the member and policy next, then trace each event to its own company. Choose the earliest applicable decision in Section 5. Cite the smallest acceptable proof or the complete examined set when absence of a match matters.
3. Ask a second person to check the interpretation and references against the actual facts. Resolve disagreements by inspecting the contested wording and policy. If the reference is wrong, correct the source and rebuild. If two readings are genuinely possible, revise the question or make clarification the intended behavior. Keep the disagreement in the review log.
4. Approve only after agreement. Keep the signed worksheet private, preserve the release manifest and provide only the necessary split to the person running each stage. The software compares reviewer names and answers. It cannot establish that two people actually performed the review.

### Enter answers in the worksheet

| Columns | What to enter |
|---|---|
| `id`, `split`, `row_hash` | Leave untouched. The hash ties approval to the exact runner record. Import as text to prevent spreadsheet conversion. |
| `reader` | Reviewer name or stable reviewer identifier. |
| `mode`, `industry`, `market` | Exact controlled values from Section 3. Enter the literal text `null` for a missing or unresolved value. |
| `decision`, `reason` | Exact pair from Section 5, such as `ineligible` and `experience`. |
| `ask_for` | `mode`, `industry` or `market` if clarification is required. Otherwise type `null`. |
| `evidence` | Paste complete references separated by a vertical bar, with no extra spaces. Leave empty for clarification. |
| `checker`, `verdict`, `note` | Different reviewer identifier, `approve` for accepted cases and a brief note for any ambiguity or correction. Unresolved rows block release. |

For practice, the proof for `demo-04` is `itla/member/sarah|itla/policy/1|itla/event/s1|itla/company/arc`. Demo rows require no sign-off. Save the worksheet as a UTF-8 comma-separated file with the original header. Check that your spreadsheet has preserved `null` and has not converted it into a blank cell.

### Create a development release

```bash
cp build/review/worksheet.csv decisions.csv
# Complete the review in decisions.csv before the following command.
python manage.py release --review decisions.csv --output reviewed-dev
```

Run the copy command only once. The first release requires approved training, development and calibration rows. It retains the four demonstrations and omits the test file. Keep all the test IDs and hashes on the worksheet even if their answers are still blank. Once candidates and scoring rules are frozen, have the custodian complete the remaining rows and run the following in a fresh directory.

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

## 9. Generate the model-dependent resources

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

The included runner allows up to 384 generated tokens and disables thinking in the chat template. We checked the supplied examples with the three pinned tokenizers and the engineering kit’s own answer encoder. Across 244 requests per tokenizer, the longest combined prompt and target measured 712 tokens for 12B and 708 for each smaller model. The longest answer measured 109 tokens. These measurements describe this dataset with this template. They establish neither memory fit nor accuracy. Repeat the check if the wording, prompt, number of events or tokenizer changes.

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

## 10. Score, compare and diagnose results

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


## 11. Rebuild and extend the collection

The database, exported graph and answer key are derived views. Correct mistakes at the source so that a rebuild cannot silently bring them back. For example, if Sarah’s first expansion actually involved another company, change the expansion’s company reference, rebuild the graph and review the resulting answers. A correction made only inside GraphML would leave the database and evaluation key inconsistent.

### Reproduce this version from the seed

Use the lightweight environment from Section 1 and run these commands from `mentor-data/`. The generator starts with the original member, company and event records and four demonstration requests. It defines the two policies, selects synthetic names and constructs new pairs from controlled changes using random seed 1942.

```bash
python synthesize.py source-rebuilt
python pipeline.py source-rebuilt build-rebuilt
python manage.py check --source source-rebuilt --build build-rebuilt
```

Use new directory names on every attempt. On the same software stack, compare decisions, joined paths and files in `runner/` with the supplied build. Different SQLite or XML software versions may change physical file bytes. Verify the semantic content first and keep the manifest generated alongside each build. Do not copy an old manifest into a new build.

### Incorporate records from an existing graph

1. Copy the seven source files to a versioned folder. Treat the screenshot data as a separate example until the actual relationship headers, predicates, policy definitions and organization ownership are available.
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

## 12. Inventory and handoff checklist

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

To repeat the token measurements, fetch the small model resources in Section 9, activate the model kit environment and return to `mentor-data/`. Use `python check_tokens.py "$KIT" > fresh-counts.csv`. The script imports your local kit’s `lab.py`. Use a trusted copy. It reads the supplied drafts only for encoding and schema checks. It does not change approval flags, load weights or train a model.

### What is ready and what remains

- [x] The fictional records, typed ontology, database, graph files, scoped inputs and proposed answer keys are supplied.
- [x] Automated checks cover reference integrity, graph isolation, alternative proofs, strict response validation, release rejection and report ingestion.
- [x] The three pinned tokenizers have encoded all 244 cases. Measured lengths are in the archive.
- [ ] Independent reviewers must confirm the wording, policy interpretations, decisions and evidence before releasing training or evaluation data.
- [ ] The model engineer must run the actual baselines, produce any selected adapters, teacher signals or pruning indices, and freeze candidate configurations.
- [ ] The evaluator must report complete answers, lost and gained cases, pair performance, serving costs and the limits of the result on the selected hardware.

The practical deliverable is a repeatable way to ask the same question of several models. A reviewer should be able to start with the member’s words, follow the association records, identify the applicable policy and explain why an answer succeeds or fails. That chain of evidence is what lets us distinguish a model improvement from a data correction or a change in the surrounding software.

