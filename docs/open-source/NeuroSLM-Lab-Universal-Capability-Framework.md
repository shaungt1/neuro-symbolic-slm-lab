# NeuroSLM Lab: Universal Capability Framework

**Proposed design specification for discussion**  
Shaun Pritchard | Experiment configuration and implementation architecture

## 1. Objective and scope

I want NeuroSLM Lab to let an experiment owner load a language model, define a capability, associate the resources needed to implement it, configure how it is applied, and evaluate the resulting behavior. The same configuration system must accommodate neuro-symbolic AI, learned neural capabilities, external augmentation, inference-time interventions and model optimization without requiring a new application form for every technique.

The capability definition is declarative: it records what is to be done, which inputs are required, which executable implementation performs the operation, where that implementation integrates, and how it can be validated. It is not itself an executable algorithm. A method must have a compatible, tested provider before the lab can run it.

This specification extends the existing application without assuming that its displayed tools, Python extensions or model pipelines have been verified. It establishes the base classification, reusable templates, field contracts, resource binding and service relationships. It intentionally does not implement new scripts, select a final list of all supported methods, change the experiment protocol, or produce a production-ready 555-entry JSON library.

### Current evidence

- The supplied catalogue contains 555 entries, organized into 13 subject families and 15 implementation template tags. It describes 442 entries as neuro-symbolic, 35 as universal methods and 78 as optimizations. The two supplied catalogue copies are identical. The catalogue explicitly warns that many entries are research proposals and that none of the methods is proven in this lab.
- A direct count of its `Acts on` labels finds 231 distinct entries tagged with at least one of Training goal, Weights, Layers, Hidden states or Decoding. This is a broad filter, not a count of compatible weight-changing methods: it includes runtime hooks, decoders, packaging, and training/evaluation support. The catalogue reports 157 of its 442 neuro-symbolic entries act on the model itself, including training and decoding. Do not treat these counts, or the suggested 126, as verified numbers of practical implementations.
- The mentor experiment paper specifies six complementary responsibilities, one shared supervised LoRA adapter per adapted model, and external graph, policy and independent checking resources. It sets out a comparison between unchanged 12B, E4B and E2B models, adapted versions, and larger-model reduction versus direct small-model adaptation.
- The screenshots show existing Experiment, Models, Data, Documents, Capabilities, Tools, Code, Tests, Measurements, Library, Knowledge Graph, Visualizer and Pipelines sections. Existing Python extensions and pipelines should be referenced rather than recreated. Their exact API and implementation are unknown without inspecting source code.

## 2. Fundamental categories: independent properties

Every definition uses the following classification dimensions. They are not a parent-child hierarchy. The same capability can be implemented by several methods and the same method can support many capabilities.

| Category | Definition | Examples |
|---|---|---|
| Capability | An observable behavior or skill that a model or augmented system should demonstrate. It defines the intended input, output and success conditions, not the algorithm. | Semantic parsing, intent classification, multi-hop reasoning, summarization, tool selection |
| Augmentation family | The broad intelligence or system functionality being extended. A capability or method can carry multiple family tags. | Neuro-symbolic AI, memory augmentation, metacognitive augmentation |
| Implementation approach | The computational paradigm used to produce the behavior. A neural model can learn a behavior, a symbolic engine can derive a conclusion, or a hybrid pipeline can combine both. | Neural, symbolic, neuro-symbolic, procedural/algorithmic, probabilistic, hybrid |
| Application method | The transformation, training objective, algorithm or runtime mechanism used to implement the capability. It must be expressed as concrete method steps, not vague instructions. | Supervised fine-tuning, graph traversal, LoRA, activation steering |
| Supporting resource | An artifact or connection that provides input data, knowledge, rules, configuration or reference answers. Resources are versioned separately and can be reused. | Labeled examples, ontology, knowledge graph, teacher model, calibration corpus |
| Execution provider | The approved executable implementation of a method. A provider must specify a configuration contract, input/output ports, compatibility requirements and lifecycle. | Existing graph extension, trainer service, Python plugin, solver API |
| Integration location | Where a step operates in the model lifecycle. Record whether it changes weights or architecture, alters inference, or only supports/assesses the system. | Training, internal activations, decoding, before inference, tool loop, after inference |
| Evaluation | The independent tests and measures used to test the intended behavior. Separate raw model performance from external engine performance and assisted-system performance. | Field exact match, evidence validity, paired consistency, precision, latency |

### 2.1 Augmentation family vocabulary

This is the proposed organizational vocabulary for the lab, not a standardized taxonomy of AI.

| Family | What it provides | Example capabilities or functions |
|---|---|---|
| Neuro-symbolic AI | Combines learned neural computation with explicit knowledge, formal representations or logical operations. | Semantic parsing, graph grounding, relational reasoning, symbolic rule application, symbolic verification, counterfactual behavior |
| Knowledge augmentation | Introduces accessible knowledge, whether stored externally or acquired through training. External knowledge can be refreshed without changing weights. | Retrieval, entity linking, domain facts, evidence grounding |
| Memory augmentation | Retains or retrieves information across sequence positions or interactions. External memory and trainable internal memory are different implementations. | Dialogue state, episodic recall, learned memory tokens |
| Multimodal augmentation | Incorporates information beyond text through suitable encoders, projections and fusion. | Visual question answering, audio understanding, document image extraction |
| Computational augmentation | Adds reliable execution of calculations, software and formal algorithms. | Calculation, query execution, constraint solving, code execution |
| Agentic augmentation | Supports deciding what to do, choosing tools, sequencing actions and observing their results. | Intent routing, tool selection, task planning, recovery |
| Inference-time augmentation | Improves or constrains the current inference process without necessarily changing stored weights. | Majority vote, search, reranking, constrained generation |
| Neural adaptation | Improves learned task or domain behavior through updates to model parameters or added trainable parameters. | Classification, extraction, translation, domain adaptation, distillation |
| Neural steering | Alters internal representations or predicted token distributions at inference. The underlying checkpoint can remain unchanged. | Activation steering, logit bias, representation manipulation |
| Metacognitive augmentation | Detects uncertainty, error or lack of evidence, and determines when to abstain or seek more information. | Calibration, uncertainty estimation, critique, clarification, abstention |
| Architectural augmentation | Changes the computational structure of a model or introduces new components. | Classification head, graph encoder, memory module, modality adapter |
| Model optimization | Changes size, computation, deployment or resource consumption while attempting to preserve desired behavior. | Quantization, pruning, distillation for compression, merging, cache optimization |

Use tags instead of requiring a single family. For example, symbolic verification may be neuro-symbolic and metacognitive; a trainable graph encoder may be neuro-symbolic and architectural. Neural adaptation and optimization are cross-cutting work categories, not synonyms for behaviors.

### 2.2 Implementation approaches

| Approach | What it means |
|---|---|
| Neural learning | Learn statistical relationships and behavior by optimizing parameters from examples, predictions or feedback. Does not by itself guarantee logic or factual correctness. |
| Symbolic computation | Operate on explicit facts, identifiers, logical predicates, rules or formal programs using defined algorithms. |
| Neuro-symbolic | Intentionally combine neural interpretation/generation/learning with explicit symbolic representations, guidance, supervision or inference. |
| Procedural / algorithmic | Use exact software operations, such as filtering, ranking, graph traversal or voting. An algorithm is not automatically symbolic AI. |
| Probabilistic | Represent or reason about uncertainty using distributions, calibrated probabilities or statistical inference. |
| Hybrid | Combine any compatible approaches; preserve the individual steps and their dependencies rather than hiding them behind one label. |

## 3. Base form templates

Use one form renderer and eight reusable execution templates. A capability can contain multiple configured steps; each step selects a template and a registered method. An empty custom step uses the same contract but supplies a reviewed external provider. Data construction is a separate resource-tool workflow, not a ninth input-to-model behavior.

| Base template | Purpose | Conditional fields | Execution and result |
|---|---|---|---|
| Context and retrieval | Supply selected information or instructions to the model. | Source types, query input, retrieval/index provider, scope, limits, prompt/context mapping, evidence IDs | Pre-inference or tool-time; retrieved evidence, prompt/context artifact |
| Structured interpretation | Translate language into entities, intents, fields, symbols, queries or other structured output. | Vocabulary, target schema, types/allowed values, examples, parser, validation, dialogue-state mapping | Model or external parser; structured object, unresolved fields |
| Reasoning and computation | Derive conclusions using graphs, logic, rules, solvers, mathematics or program execution. | Fact bindings, ontology, rules, operators, engine, search strategy, inference bounds, outputs | Tool/runtime or training supervision; computed conclusion, path or proof |
| Training and adaptation | Improve learned behavior from supervision, teacher targets, rewards or a combination. | Learning objective, parameter adaptation, training/dev data, teacher, reward/loss, target modules, optimizer, schedule | Existing training pipeline; versioned adapter or model |
| Internal model intervention | Add, replace, edit or manipulate a component inside the model computation. | Architecture requirements, target tensors/layers, module/hook type, calibration, steering direction, parameters, model internals access | Weight/architecture modification or runtime hook; module, new checkpoint or hook configuration |
| Generation and orchestration | Control token generation, candidate selection, tool calls and multi-step execution. | Decoder constraints, workflow edges, tool contracts, votes/ranker, retries, budgets, stop conditions | During inference; candidates, tool traces, final raw/assisted output |
| Verification and evaluation | Validate output against independent facts/rules or measure capabilities on known cases. | Reference source, check definitions, input mapping, expected output sets, policies, metric definitions, failure action | After inference or evaluation run; violations, scores, optional guardrail decision |
| Transformation and optimization | Transform the model or runtime to reduce size/cost, improve throughput or package it. | Input checkpoint, structural targets or precision, calibration, compatibility, protected components, recovery plan, export format | Existing Pipelines service; new version, package or runtime config plus benchmark |

### 3.1 Mapping all 15 existing catalogue template tags

The eight proposed form templates consolidate the catalogue's 15 original tags. This is a mapping of form shapes, not an assertion that any provider is already implemented.

| Catalogue tag (entries) | Base form template |
|---|---|
| Controller (68) | Generation and orchestration |
| Engine (67) | Reasoning and computation |
| Trainer (57) | Training and adaptation |
| Translator (55) | Structured interpretation |
| Module (53) | Internal model intervention; training dependency if needed |
| Learner (52) | Training and adaptation, or resource construction when learning symbolic artifacts rather than model weights |
| Verifier (40) | Verification and evaluation |
| Context provider (38) | Context and retrieval |
| Decoder (32) | Generation and orchestration |
| Model operation (28) | Internal model intervention or transformation and optimization, depending on its effect |
| Measure (21) | Verification and evaluation |
| Data maker (12) | Resource-tool workflow: produces versioned resources used by templates |
| Runtime (12) | Generation and orchestration or transformation and optimization |
| Activation hook (11) | Internal model intervention |
| Packager (9) | Transformation and optimization |

The provider's actual data contract, not the form template alone, determines which fields are required. Multiple steps can use the same provider, and different providers can implement the same method.

## 4. Application methods and associations

Select a training objective separately from parameter adaptation, teacher supervision and compression. LoRA, DoRA and QLoRA are parameter-efficient fine-tuning techniques, not separate unrelated learning objectives. Knowledge distillation can use supervised training and a LoRA adapter together. QLoRA uses a quantized frozen base during training; it does not automatically produce a standalone quantized student.

### 4.1 Model-side operations

| Method family and methods | What is executed and what it needs | Effect / result |
|---|---|---|
| Continued pretraining | Train next-token prediction on representative domain text, code or serialized facts with a defined optimizer and tokenization. | Updated checkpoint or eligible adapter; learned domain familiarity, not guaranteed fact lookup. |
| Supervised fine-tuning (SFT) | Optimize a model on known input/output examples, structured outputs or verified reasoning traces. Choose target modules and trainable parameters. | Learned task behavior. Full tuning updates base parameters; parameter-efficient adaptation updates added or selected parameters. |
| Parameter-efficient fine-tuning (PEFT): LoRA, DoRA, QLoRA, adapters, learned prompts/prefixes | Choose a compatible base model and method, then configure rank/scale/targets or method-specific settings. LoRA adds trainable low-rank matrices; DoRA also adapts weight magnitude; QLoRA trains adapters over a quantized base in a supported backend. | Adapter checkpoint and base compatibility reference; optional supported merge into a new checkpoint. |
| Distillation: response, logit, feature, trace | Use a teacher model or verified teacher outputs; validate targets. For logits/features, match tokenizer or representations as needed and configure the relevant loss. Select student and adaptation method separately. | Trained student or student adapter; can improve same-size models or transfer to smaller ones. |
| Reinforcement learning (RL), verifiable reward (RLVR) | Generate candidate trajectories; compute reward from a function, solver, tests or model; update parameters with the selected algorithm. | Learned behavior guided by rewards. |
| Preference optimization such as DPO | Supply preferred/rejected responses with a shared input and objective-specific settings, reference model if required. | Updated adapter or weights; changes relative response preference. |
| Symbolic supervision/constraint loss | Convert formal rules or valid symbolic outputs into differentiable loss terms, verified targets or rewards. Bind variables and loss weights. | Updated parameters encouraged to obey symbols/rules; no blanket guarantee of compliance. |
| Model editing | Target specific learned associations or behaviors using edit examples, target layers and an appropriate editing method; validate paraphrases, transfer and unrelated facts. ROME and MEMIT are candidates, not verified providers. | Changed weights or an edit artifact; distinct from pruning and external lookup. |
| Architecture augmentation | Define additional layer/head/encoder, tensor shapes, connection points, training and export compatibility. | Modified model structure, weights and custom model code. |
| Multimodal integration | Connect a compatible encoder/projector and train or load it using aligned modality examples where required. | Model with new input modalities or a compatible integrated system. |
| Neural memory augmentation | Add or train memory components or memory tokens on sequences with retention/retrieval requirements. | Internal memory component; not external persistence by itself. |
| Activation/representation steering | Derive or load steering vectors from contrast examples; configure hook layer, token positions, strength and activation condition. | Runtime intervention or vector artifact; generally no persistent weight edit. |
| Quantization | Transform weights, activations or cache using supported numeric format and, when required, calibration data; verify actual runtime support. | Smaller precision representation or runtime configuration. |
| Pruning / layer removal | Rank or select weights, channels, heads, layers or experts; apply masks or physically remove compatible structures; protect dependencies and optionally recover by training. | Sparse or structurally smaller model. Zero weights alone do not guarantee speed or size savings. |
| Model combination and export | Merge compatible adapters/weights, compose models, or convert/package for a target runtime; verify architectures and output parity. | New model version, composition config or deployment artifact. |

These mechanisms can support non-neuro-symbolic tasks too: language translation, summarization, sentiment classification, code generation, domain-specific instruction following, visual understanding and speech tasks. Do not require an ontology or graph for a capability that does not use one.

### 4.2 External and inference-time application methods

| Method | What executes | Required input / result |
|---|---|---|
| Prompt engineering and few-shot examples | Render instruction/context templates with explicit variables and selected examples. | Instructions, examples, context; rendered model input |
| Retrieval and RAG | Search documents, tables, vectors or graphs; filter and rank evidence; inject into context. | Query, indexed sources, scope, ranking; evidence with source IDs |
| Semantic parsing / entity linking | Map text to typed schema, allowed vocabulary and canonical entity IDs. | Input/history, schema, vocabulary, parser; structured fields |
| Graph traversal and multi-hop relation search | Follow allowed node/edge patterns, maintain identity and scope, apply filters and path/branch constraints. | Graph, start IDs, traversal plan, bounds; paths and matched facts |
| Symbolic rule inference / constraint solving | Evaluate explicit predicates and joins; derive results under policy, quantifiers, precedence and missing-data semantics. | Facts, rules and solver; conclusion, derivation, counterexample |
| Constrained decoding | Restrict next tokens to a grammar/schema/valid prefix through a compatible engine; check completed output. | Grammar, tokenization and runtime hook; format-constrained result |
| Tool calling and workflow orchestration | Resolve intent/arguments, validate tool contract, execute allowlisted tool, bind outputs, choose next step. | Tool registry, arguments, state, limits; tool result and trace |
| Majority voting / self-consistency | Sample candidates using configured generation settings; normalize answers, count agreements, resolve ties deterministically or abstain. | Prompts/model, sample count, equivalence rule; chosen candidate and votes |
| Search, reranking and iterative refinement | Generate candidates, score them, choose branches or retry after feedback with a bounded controller. | Candidate generator, scorer/validator, search limits; trace and selected answer |
| External memory | Read/write session-scoped stores, retrieve relevant history and resolve update policy. | Memory store, keys, history, retention/scope; retrieved state |
| Independent verification | Parse model output; independently check identities, facts, schema and governing rules; reject, flag or correct separately. | Raw prediction, authoritative facts, rules, checks; report |
| Uncertainty and abstention | Calculate a defined uncertainty measure or apply explicit missing/conflicting-data policies; use calibrated threshold only when established. | Predictions/labels or rule inputs, threshold policy; confidence/unknown/clarify result |

## 5. Supporting resources and typed connections

Resources must be registered in the existing Data, Models, Knowledge Graph, Tools, Code or Library sections, not copied into every capability. A binding specifies a required port, allowed types, selected resource ID/version, field mapping, filters, cardinality and validation.

| Resource type | Expected content / contract | Consuming methods |
|---|---|---|
| Labeled examples | Input, expected output, optional evidence/trace and split/group ID | SFT, parsing, classification, verification |
| Teacher responses / logits / features | Input, teacher version, target response or compatible tensor representation, validation/provenance | Distillation |
| Raw corpus / documents | Text, source ID, metadata, domain and rights; optional chunking | Continued pretraining, retrieval |
| Preference pairs | Input, preferred and rejected outputs, rationale optional | Preference optimization |
| Rewards and loss definitions | Executable scorer or symbolic expression, objective input/output, bounds and version | RL, symbolic supervision |
| Contrast / counterfactual pairs | Pair ID, original and modified scenario, intervention, preserved fields, expected outputs and evidence | Counterfactual training, tests, steering |
| Calibration dataset | Representative input samples, split, sequence lengths and provenance | Quantization, pruning, steering, statistical calibration |
| Independent evaluation dataset | Case ID, input, expected output(s), evidence sets, labels, split | Model evaluation; never training or model selection on held-out final cases |
| Relational tables / database | Keys, column schema, joins, authoritative scope and snapshot | Retrieval, rules, verification, graph construction |
| Knowledge graph | Nodes/edges, IDs, types, direction, properties, provenance and snapshot | Graph retrieval, reasoning, verification, dataset generation |
| Ontology / taxonomy | Classes, predicates, domain/range, constraints, allowed values and relationships | Graph validation, parsing, reasoning |
| Vocabulary / lexicon | Canonical values, aliases, IDs, allowed enumerations, unresolved handling | Semantic parsing, linking, rule matching |
| Rules / policy definitions | Typed predicates, conditions/actions, priority, missing-data semantics, scope and version | Symbolic engine, verifier, rewards |
| Schema / grammar | Typed input/output representation, required fields, enum constraints, nullability | Parsing, constrained decoding, validation |
| Prompts / examples | Template variables, role/order, examples and version | Context building and inference |
| Model / adapter / vector | Architecture, checkpoint or adapter hash, target/base compatibility, tokenizer, format | Training, decoding, hooks, distillation, inference |
| Tool / provider / code | Approved executable, entrypoint, port and parameter contracts, dependency and runtime manifests | Reasoning, orchestration, training, verification |
| Memory / vector index | Schema, namespace, retrieval operation, persistence and access scope | Memory and retrieval |

### 5.1 Resource construction and utility tools

Reuse the existing Knowledge Graph, Data and Tools pages. Provide creation and validation tools for:

- Graph builder: input entity/edge tables, canonical IDs, relationship types, direction and optional ontology; output versioned graph. Validate missing references, schema and cross-scope edges.
- Ontology/vocabulary editor: define classes, relations, allowed values, descriptions, aliases and constraints; validate graph and parsing schemas against it.
- Dataset builder/importer: input format mapping (JSONL, CSV, structured JSON as supported), split assignment and example validation. Preserve pairs/groups across splits.
- Counterfactual pair generator: copy a snapshot; apply typed intervention; assert preserved fields; run independent reference logic to obtain expected result.
- Schema/grammar editor: typed properties, required keys, enumerations, formats and validation; output a reusable schema/grammar artifact.
- Rule editor: predicate variables and typed conditions/actions; compile and validate against the provider's supported rule language.
- Teacher-output generator: reference teacher and prompt, validate/reject outputs, save provenance.
- Index builder: chunk/embed documents or graph text using a registered index implementation; preserve source references.
- Data checker and coverage viewer: existing tools should validate all inputs, labels, pair structure, graph consistency, and scope before execution.
- Metric/checker fixture builder: positive/negative examples against independent checker logic.

A graph is a resource; graph construction is a tool; graph retrieval is a method; graph grounding is a capability; graph traversal is an algorithm. These classifications can be linked without treating them as duplicates.

## 6. Universal form: field definitions and controls

A capability card stores a definition plus an ordered or directed graph of execution steps. It can be a reusable template or an instance bound to a specific experiment. Model selections, resource bindings and values belong to the instance; supported fields and behavior contracts belong to the reusable template.

| Section | Fields / controls | Required connection and meaning |
|---|---|---|
| Identity | Name, ID (stable), description, version, scope, tags | Registry record; version changes are explicit. |
| Capability | Capability selector, observable objective, intended output, limitations | Capability catalogue ID; defines what will be measured. |
| Classification | Multi-select family tags; implementation approach | Controlled enums plus reviewed custom extensions. |
| Implementation | Add step; select base template, method, provider and provider version | Method registry resolves a runnable implementation and parameter schema. |
| Model impact & location | Target model/version, components, lifecycle stage; weight/architecture mutation, runtime-only or evaluation-only | Model registry / existing Pipelines / runtime hooks. Model may be unnecessary for resource tools. |
| Inputs/resources | Add resource binding, role, resource selector/upload/create, version, required/optional, multiplicity | Data, Knowledge Graph, Library, Models, Tools, Code. |
| Vocabulary & mapping | Add typed field, description, source JSON path/column/relation, allowed values, aliases, default or null policy | Resource schema and input ports; validates semantic mapping before run. |
| Rules & operators | Add expression, predicate, group, scope, comparator, operands, expected result, priority | Registered engine/rule compiler. Do not execute unrestricted strings as code. |
| Parameters | Form generated from provider JSON Schema: values, units, ranges, defaults, dependencies, conditional visibility | Provider configuration; method-specific. |
| Custom properties | Add property type, ID/key, label, help, required, default, constraints, actual binding, consumes-by step | Extends schema; a field without an executable consumer is metadata only. |
| Input/output | Typed port schemas, mapping, artifacts, expected structured result | Step graph edges; output port types must match receiving input ports. |
| Lifecycle / ordering | Stage bindings, step dependencies, condition, retries, timeout, stop, conflict/tie action | Scheduler/runners; explicit boundaries and bounded loops. |
| Failure behavior | Unknown, clarification, reject, halt, retry, escalate, skip with recorded reason | Defined per step and whole capability; cannot silently invent a decision. |
| Evaluation | Test references, independent reference calculator, metric IDs, scope, acceptance criterion, comparison baseline | Existing Tests and Measurements sections. |
| Readiness | Schema status, provider compatibility, missing bindings, contract tests, estimated resource needs | Draft -> configured -> validated -> runnable -> executed -> evaluated; failed/blocked states recorded. |

### 6.1 The plus button and conditional form behavior

Use **Add field** to create a typed schema field, **Add resource** to bind a source, **Add rule** to create an executable constraint, **Add step** to compose a method, and **Add metric** to specify evaluation. They are different actions; adding another text box does not create functionality.

Every field definition contains:

- Stable key and label; plain-language definition of what the field controls.
- Data type: string, long text, integer, number, Boolean, enum, multi-enum, date/time, array, nested object, expression, resource reference, model reference, tool reference or schema reference.
- Required/optional, allowed values or value source, numeric bounds/units, nullable/missing behavior, default only when justified, validation rules.
- Conditional visibility and conditional requirement based on selected template, method, provider or earlier values. Hidden fields must not accidentally be sent as active configuration.
- Explicit binding to a method parameter, input port, rule variable, workflow output or evaluation parameter. Metadata-only fields must be marked non-executable.
- Versioned validation schema. Distinguish an input value from the schema definition describing that value.

Example: a graph traversal step chooses `graph`; then `start_entity_field` is a dropdown from the input schema, `allowed_relationship_types` comes from the graph ontology, `max_hops` is an integer with provider-defined bounds, and `project_scope` maps to an explicit identity constraint. A LoRA step does not show these graph traversal fields unless it also declares a graph resource port.

### 6.2 Final card layout

1. Select capability (or create custom capability).
2. Choose one or more augmentation families and implementation approach.
3. Add implementation step: choose base template -> method -> compatible provider.
4. Choose target model version and integration location for the step.
5. Associate actual typed resources with each required input port; add mappings and vocabularies.
6. Configure generated parameters, rules and optional custom fields; define output contract.
7. Add additional steps with explicit connections and ordering.
8. Associate existing tests and metrics, baseline, and success criteria.
9. Validate configuration, preview actual execution plan, save; execute once or in a stage only after the owner requests it.

## 7. Operators, conditions and execution semantics

Operators are typed functions with known semantics. Only show operators implemented by the selected provider, and validate their operands and output schema. Do not promise that a graphical expression editor supports arbitrary logic, algorithms or causal reasoning.

| Operator group | Examples | Actual action |
|---|---|---|
| Comparison | eq, neq, gt, gte, lt, lte, between, in | Compare compatible typed values according to defined equality/order. |
| Boolean / logical | AND, OR, NOT, implication, exists, forall | Evaluate conditions; quantifiers apply to explicitly declared collections/domains. |
| Arithmetic | add, subtract, multiply, divide, sum, avg, min, max, count | Compute numeric result with unit/type checks and defined missing/zero handling. |
| Text / schema | normalize, match, regex, parse, enum_check, validate_schema | Transform or validate structured/text values with documented normalization and patterns. |
| Sets / records | select, filter, join, distinct, union, intersection, difference, group | Operate on typed records/collections; joins need explicit keys and scope. |
| Graph | resolve_entity, neighbors, traverse, path_exists, bind_same_event | Follow typed edges with direction, identity, scope, depth and path constraints. Traversal is not general theorem proving. |
| Rules / uncertainty | infer, entails, satisfies, unknown, conflict, coalesce | Apply a specified logic or missing-value policy. Unknown is not automatically false. |
| Similarity / ranking | similarity, rank, top_k, argmax | Select candidates according to specified metric, normalization and tie policy. |
| Candidate aggregation | normalize_answer, tally, majority, threshold | Aggregate multiple outputs; specify what counts as an equivalent answer and what happens on ties. |
| Counterfactual / contrast | clone_snapshot, replace_fact, assert_unchanged, compare_pair | Construct controlled pairs, recalculate expected outcomes, compare actual changes/stability. General causal inference requires a causal model and intervention semantics. |
| Training / model operations | compute_loss, optimize, apply_adapter, steer, edit, prune, quantize | Invoke a model provider, not a generic arithmetic editor. Require backend compatibility and dedicated configuration. |

Example expression: `exists(projects, project.leader_id == member.id AND project.company.industry == request.industry AND project.market == request.market)`. It is evaluated on a single project binding within the same association and snapshot. A non-match is not proof of ineligibility when history is incomplete. The provider must define syntax, supported predicates, types and three-valued or other missing-data behavior.

Do not expose arbitrary Python execution as an expression or let an uploaded rule string bypass the provider's validator. When a step needs a new operator, register a reviewed implementation and its typed signature before using the operator in a rule or workflow.

## 8. Capability registry and JSON contract

Use versioned registry objects, rather than a flat giant list of UI forms. The initial schema is a contract for engineering discussion. It is not a finalized JSON Schema or a working execution manifest.

| Entity | Responsibilities |
|---|---|
| Capability definition | ID, version, name, behavioral objective, family tags, possible method/template references, expected inputs/outputs, recommended metric IDs. |
| Method definition | ID/version, template, implementation approach, integration stages, effect, required/optional input/output port schemas, parameter schema, supported provider IDs, compatibility requirements. |
| Provider definition | ID/version, method IDs implemented, entrypoint/service adapter, environment, accepted ports and schema, runtime/model format constraints, approval status, contract-test reference. |
| Resource definition | ID/version/type, storage reference/hash, schema, provenance, split/scope and validation status. |
| Experiment capability instance | References capability/version, selected methods/providers, per-step config and typed resource bindings, target model version, workflow connections, tests and stage applicability. |
| Pipeline/run | Frozen instance, input artifact hashes, order/dependency graph, environment/hardware, seed/config, logs, outputs, duration and status. |
| Evaluation definition/result | Case set, reference logic, metric ID/formula/denominator, threshold if established, raw/assisted prediction references, baseline and result. |

Illustrative capability definition (selectors refer to registry records, not real uploaded files):

```json
{
  "schemaVersion": "1",
  "id": "semantic-parsing",
  "version": 1,
  "name": "Semantic parsing",
  "familyTags": ["neuro-symbolic", "neural-adaptation"],
  "objective": "Convert a conversational request to typed task fields",
  "inputSchemaRef": "schema:conversation",
  "outputSchemaRef": "schema:request",
  "supportedMethodRefs": ["method:prompted-parser", "method:sft"],
  "metricRefs": ["metric:field-accuracy", "metric:interpretation-exact-match"]
}
```

Illustrative experiment-level step, separate from the reusable definition:

```json
{
  "capabilityRef": "semantic-parsing@1",
  "modelRef": "model:12b-original",
  "steps": [
    {
      "id": "interpret",
      "template": "structured-interpretation",
      "methodRef": "method:prompted-parser",
      "providerRef": null,
      "integration": "inference",
      "effect": "runtime-only",
      "bindings": [
        {"port": "vocabulary", "resourceRef": null},
        {"port": "outputSchema", "resourceRef": "schema:request"}
      ],
      "parameters": {},
      "failureAction": "clarify"
    }
  ],
  "evaluationRefs": [],
  "status": "draft"
}
```

Null means unresolved, not implicitly ready. The method/provider supplies the actual parameter JSON Schema; configuration must not be accepted as runnable until all required provider/resource/version references resolve. If adding learned adaptation, create a linked training step using the SFT objective and a selected PEFT method; reference its output adapter/model in the inference step. Where six responsibilities share one training run, reference that run from all six instead of triggering six duplicate trainings.

### 8.1 Provider contracts (scripts and services, not implementations)

Each registered provider exposes a consistent lifecycle such as describe, validate, preview, execute and collect result. Exact transport may be a local process, a trusted script or an existing service. Provide a manifest specifying:

- Method IDs; supported stages and effects; entrypoint (registered ID, file reference or service route).
- Typed input/output ports, required values, resource types, parameter schema, compatibility constraints, supported operators.
- Model interface access required (generation only, token scores, hidden states, trainable tensors, architecture editing), runtime/framework, dependency versions, hardware/storage bounds.
- Execution mode (synchronous inference step or background job), timeout, cancellation, logging and output artifacts.
- Contract fixtures, deterministic reference tests when applicable, failure codes and evidence/provenance.
- Permission scope, reviewed code version/hash, restricted file and network access, secret handling, resource isolation.

Required provider roles for the core experiment: model inference, prompt/context assembler, vocabulary/graph builder, scoped graph retrieval/traversal, structured parser, deterministic policy calculator, reference answer/evidence checker, counterfactual data generation/pair evaluator, SFT/PEFT training, model transformation and metrics collection. Reuse existing compatible code and pipeline operations after contract checks.

The UI's Code section can register an uploaded implementation as a draft provider, but a filename alone is insufficient. Require the manifest, validation and approval before execution. Run uploaded code in an explicit trusted backend/isolation boundary, not by evaluating arbitrary JavaScript or Python in the browser or passing source as a prompt.

## 9. Connect to NeuroSLM Lab's existing sections

| Section shown in application | Responsibility in this design |
|---|---|
| Experiment / Stages | Freeze the selected model variant, enabled capabilities, ordered steps, test sets and run configuration. Define dependencies and compare baseline versus variants. |
| Models / Visualizer | Source of immutable versioned checkpoints, architecture details, tensor/component identifiers, supported runtime access and lineage. |
| Data / Documents / Library | Resource catalogue and typed roles, data schema, splits, provenance, file versions and upload/create controls. Documents are not automatically training data. |
| Knowledge graph | Build, inspect and validate nodes, edges, ontology and snapshot boundaries. Publish versioned references for capabilities. |
| Capabilities | Universal form, method/provider selectors, resource mappings, workflow, metric links and readiness. Does not duplicate executable pipeline services. |
| Tools / Code | Register/reuse approved executable providers and resource builders, manifests, contracts, previews and logs. Experiment-scoped scripts remain scoped. |
| Pipelines | Execute existing model modification/training/optimization jobs by passing validated configuration; produce new versions, never overwrite the base model. Add new provider capabilities only when supported. |
| Chat | Run selected model/version and compatible runtime capabilities; preserve raw model output, evidence, tool traces and final assisted outcome separately. |
| Tests | Execute frozen test definitions against model versions and runtime configurations; support checker fixtures and resource-only tests. |
| Measurements / History | Store comparison-ready metric numerators/denominators, raw results, per-case results, run lineage, runtime/hardware details and errors. |

A capability can be applied individually by executing its validated step plan, or in bulk by composing plans with explicit dependency order and deduplication. Incompatible model changes and shared training jobs cannot be arbitrary independent switches. Runtime assistance can be disabled for an ablation; training cannot be undone by hiding a checkbox. To turn learned changes off, select the original model or omit a separable compatible adapter.

Browser-based configuration is realistic even when execution is not browser-local. In-browser inference, graph lookup and eligible rules may be local if compatible. Weight editing, full training, arbitrary Python providers and GPU-heavy compression require the matching supported runtime, which may be a local backend or remote worker. Do not claim that all techniques can run in browser WebGPU.

## 10. Initial practical capability and method scope

Start with the six project responsibilities plus a small cross-family starter library. This is a proposed, dependency-based set, not a claim that these are statistically the most frequently used methods, or confirmed current support for your Gemma variants. Add research-only methods to the reference catalogue until actual providers and compatibility are established.

### Capabilities to expose

| Family | Initial selectable capabilities |
|---|---|
| Neuro-symbolic | Semantic parsing and contextual understanding; knowledge graph/ontology grounding; multi-hop reasoning; symbolic rule reasoning; symbolic verification; counterfactual reasoning |
| Knowledge / memory | Document retrieval and grounding; entity linking; domain knowledge acquisition; dialogue state and contextual recall |
| Neural learning | Intent classification; entity/information extraction; classification; summarization; translation; instruction following; code generation |
| Agentic / computational | Tool selection and argument extraction; mathematical/calculator use; planning and execution; routing |
| Metacognitive | Uncertainty/abstention; self-critique; evidence attribution |
| Multimodal | Image understanding; audio understanding (only if compatible model/provider exists) |

### Reusable method/provider candidates

| Template | Initial method set |
|---|---|
| Context and retrieval | Prompt templates, worked examples, document retrieval/RAG, scoped graph retrieval, external memory lookup |
| Structured interpretation | Entity linking, intent/slot parsing, schema-based extraction |
| Reasoning and computation | Graph/path traversal, typed rule evaluation, logic/constraint solver, calculator/function execution |
| Training and adaptation | SFT, LoRA, DoRA, QLoRA, distillation, continued pretraining, preference optimization, reward-based training, symbolic supervision |
| Internal intervention | Activation steering, targeted model editing, trainable head/module integration |
| Generation and orchestration | JSON/grammar constraints, majority vote, rerank/retry, tool routing, bounded planning loop |
| Verification and evaluation | Schema check, graph/evidence check, policy check, counterfactual pair evaluation, independent metrics |
| Transformation and optimization | Weight quantization, structured/unstructured pruning, layer/expert removal where supported, adapter merge, export |

For each imported catalogue item, filter by whether it actually supports a current experiment objective, has clear executable semantics, has obtainable data, has a suitable provider, has compatible model/runtime access, and can be tested. Do not automatically mark all established-labelled entries runnable. The source catalogue is an index of methods, not verified dispatchable code.

## 11. Apply the architecture to the mentor experiment

The PDF defines one controlled candidate evaluation, not a full mentor discovery platform, and reports NetworkX / GraphML / SQLite resources. It specifies a shared training set and one LoRA adapter per adapted model. An implementation can expose independent behavior/evaluation cards without generating six separate adapters. The external graph, current policy and independent verifier remain authoritative resources, not model weights.

| Responsibility | Required resources and properties | Actual execution provider and method | Evaluation |
|---|---|---|---|
| Semantic parsing and contextual understanding | Conversation history, vocabulary and canonical service/industry/market values; typed schema; preserve/revise/missing/contradictory handling; labeled examples | Structured parser prompted or adapted through shared supervised LoRA. Parse input and validate typed fields; no silent candidate-derived defaults. | Field accuracy, complete interpretation accuracy, unchanged-field preservation, clarification correctness |
| Knowledge graphs and ontologies | Graph snapshot, ontology, stable candidate IDs, relation types, association/case scope, provenance, query mapping | Scoped graph retrieval/context provider using existing graph service (paper names NetworkX/GraphML/SQLite). Separate graph validity from model usage. | Expected retrieval completeness, identity/scope correctness, grounded record attribution |
| Multi-hop reasoning | Member, expansion event, company, industry, market relations; allowed direction/path pattern; same event and scope constraints; completeness status; valid evidence sets | Retrieve scoped facts/path results; shared LoRA trains use of relations and evidence. Optional separate external graph solver configuration is an assisted variant, not the raw-model baseline. | Correct qualifying project/reason, attribute blending errors, supporting evidence correctness |
| Symbolic rule reasoning | Member facts, active policy, roles, service, thresholds, availability, evaluation order, missing facts and scope | Supply policy to model; shared LoRA reinforces behavior. Independent deterministic policy calculator derives reference decisions from original records. Runtime authoritative rule decision is a separate assisted variant. | Verdict/reason accuracy, policy changes, threshold behavior and unsupported approval rate |
| Symbolic verification | Raw output and schema, authoritative facts/policy, valid evidence sets, checker fixtures, failure policy | Independent checker evaluates unmodified prediction; optional live guardrail derives validity from current facts, not test answers. Log any correction separately. | Valid/invalid fixture detection; claim, evidence and verdict checks; raw versus assisted outcomes |
| Counterfactual reasoning | Pair IDs, baseline and revised scenarios, mutable and preserved fields, intervention rule, expected changes/stability/evidence, split group | Resource generator changes a controlled field or presentation detail; reference logic recalculates each expected result; shared SFT examples train behavior; pair evaluator scores both sides. | Complete-pair accuracy, correct relevant changes, irrelevant-change invariance, evidence stability/change |

The graph paper example requires proving that the same project links a candidate, software industry and Germany; do not join the industry from one event and the market from another. The traversal step should map its relationship names from the actual ontology, not hard-code invented names.

### 11.1 Baseline and stage execution

The following is the paper's comparison logic expressed as executable stage dependencies, not a new research protocol:

1. Validate the fixed resources, checker fixtures, split integrity, common prompt/output contract and baseline harness. Freeze model and resource versions.
2. Evaluate unchanged 12B, E4B and E2B under the common input condition with equivalent supplied facts and independent post-hoc checking. No added training, assisted policy decisions, hidden answer corrections or model-specific prompt improvements. If testing a truly unassisted additional condition, record it separately.
3. Train and evaluate the shared supervised LoRA approach where improvement is needed, referencing the same six responsibilities and verified data. Use original model versions as parents. Keep runtime evidence retrieval/verification conditions fixed for controlled comparisons; optional external assistance ablations get separate runs.
4. Compare reduction from adapted 12B (distillation into smaller student or experimental structural pruning with recovery; optional compatible 8/4-bit quantization) with direct adaptation of E4B/E2B and optional quantization. Check architectures and preserve original versions.
5. Use development cases for model/parameter selection and the independently held-out evaluation set for final comparison. Record capability-level changes, raw and assisted attribution, eligible and abstention cases, and efficiency.

The paper reports 244 scenarios: 4 demonstrations, 100 training, 20 development, 20 calibration, 100 independent evaluation arranged as 50 pairs. It also describes 32 checker fixtures (4 valid and 28 altered). Preserve pair/group isolation across splits. The paper reports resource checks passed, but this does not establish model performance. Its proposed 95% complete accuracy and 95% eligibility precision are experiment targets, not universal defaults or achieved results.

## 12. Measurement definitions and attribution

Attach metrics to capability instances, not to a generic score field. Store metric ID/version, population/filter, numerator, denominator, calculation, unit, direction, expected threshold if explicitly set, source test/reference, baseline and result. A zero denominator means undefined, not zero.

| Metric | Calculation / interpretation |
|---|---|
| Complete accuracy | Cases with correct required interpretation, verdict, reason and qualifying evidence per rubric / all applicable cases. |
| Field accuracy | Correct field predictions / expected field predictions; also report full structured interpretation exact match. |
| Retrieval completeness | Required records retrieved / required records for case, with valid alternatives defined by reference. |
| Evidence correctness | Predictions using one acceptable evidence set under the case's evidence rubric / cases requiring evidence. Report missing/unsupported references separately. |
| Attribute blending error rate | Cases combining facts from different events in a way that invalidates the result / applicable linked-fact cases. |
| Eligibility precision | True eligible approvals / all eligible approvals predicted. |
| Eligibility recall | True eligible approvals / all truly eligible cases. |
| Abstention correctness | Correct clarification or insufficient-information decision and reason / cases that require it. Separately report unjustified approval and unnecessary abstention. |
| Pair accuracy | Pairs with both cases correct (including required interpretation, decision and evidence) / applicable complete pairs. |
| Relevant-change sensitivity | Pairs correctly reflecting an expected output change / pairs where reference requires a change. |
| Irrelevant-change invariance | Pairs preserving outcomes that should remain stable / applicable stability pairs; require correctness separately to distinguish stable wrong answers. |
| Verifier detection | Known invalid fixtures rejected / known invalid fixtures; separately measure valid fixtures accepted. |
| Retention / degradation | Post-transformation metric minus pre-transformation metric in percentage points, with matched case IDs; report correct cases lost and gained separately. |
| Efficiency | Actual artifacts bytes, peak RAM/VRAM where measurable, latency and tokens/sec under declared hardware/runtime and generation settings. |

Distinct runs and result channels: resource validation; external engine/checker fixtures; raw model predictions; assisted system predictions; transformed model predictions with matched conditions. Engine success is not evidence of learned neural reasoning. A correct final answer does not prove an internal reasoning mechanism. A JSON output formatting failure is tracked separately from content correctness.

## 13. Implementation priorities and acceptance checks

The proposed order follows your existing lab and current experiment dependencies; it is not a measured ranking of method effectiveness.

1. Agree on the eight templates and classification dimensions. Establish schema versioning for registry definitions versus experiment instances.
2. Register real resource types and compatible input/output ports. Reuse graph, vocabulary, rules, test data and code registries. Validate field mappings and missing values.
3. Connect existing graph/policy/checker extensions, model inference and pipeline services through provider contracts. Add typed form builders and conditional controls. Do not claim an extension works solely because its filename or a ready badge is visible.
4. Create six mentor capability definitions and bind to the shared training and independent evaluation workflow. Confirm unchanged-model and adapted-model comparisons.
5. Add cross-family starter capabilities and method definitions as providers become ready. Keep the 555-entry catalogue searchable as reference metadata.
6. Add further providers through schema-driven definitions, custom reviewed code and contract tests; add model transformations through existing Pipelines.

Acceptance checks:
- A new capability can reuse an existing method/provider without new UI code.
- A new custom form field is typed and either consumed by a declared executable binding or clearly metadata-only.
- An incompatible checkpoint/method, missing required resource, schema mismatch or unapproved provider blocks execution and explains why.
- Given the same scope/version and fixed inputs, deterministic graph and rule fixtures return the expected evidence and result; no cross-case leakage.
- Model-changing work outputs an immutable new version or adapter tied to its base. Runtime-only switches do not pretend to alter checkpoint weights.
- The same shared adaptation artifact can be referenced by all six responsibilities; bulk execution deduplicates shared dependencies and uses explicit ordering.
- Test and calibration resources stay segregated from training as the experiment requires; paired cases never leak across splits.
- Raw model output, checker findings and any external correction are traceable separately.
- Every metric and run is reproducible from saved resource/model/config/provider versions where runtime determinism allows.
- Every conditionally displayed parameter has a declared consumer. Saving an unbound descriptive property does not make a capability runnable.

## 14. Reference materials and limitations

This proposal is consolidated from the user-provided materials:

- `2-CAPABILITY-CATALOGUE(1).md`, identical to `2-CAPABILITY-CATALOGUE.md`: catalogue summary, method maps, customization fields and original implementation tags.
- `Gemma 4 Mentor Experiment _ Developing and Evaluating Neuro-Symbolic Reasoning Capabilities.pdf`: objectives, six responsibilities, adaptation design, datasets, validation, and comparison protocol.
- `Pasted text(20270101-221349).txt`: previous LLM augmentation classification, methods, resource types, model editing and pruning discussion.
- NeuroSLM Lab screenshots: existing capability menu and cards, experiment structure, graph/data tools, code/extension area, comparisons/measurements and model pipelines.

No external research or current library compatibility verification was performed for this design discussion. Provider examples and the eight-template consolidation are proposed design decisions. The source code, actual available hardware/runtime permissions, exact existing provider APIs and current model-format support were not inspected. The final core registry selection, executable JSON Schema and production services remain subsequent work after agreement on the foundational design.
