# Every method in the catalogue, on one table

Generated from [docs/reference/capabilities.yaml](../../../docs/reference/capabilities.yaml) by
`python -m lab.catalogue index`. Do not edit by hand.

555 methods: 442 neuro-symbolic, 35 universal, 78 optimizations. The full entry for any id is in
[docs/plans/modular/2-CAPABILITY-CATALOGUE.md](../../../docs/plans/modular/2-CAPABILITY-CATALOGUE.md) or `python -m lab.catalogue show ID`.

**These are descriptions, not working parts.** Nothing here is built, measured or proven in this lab.

| id | Method | Family | Acts on | Template | State |
|---|---|---|---|---|---|
| `intent-slot-parsing` | Intent and slot parsing, with dialogue state | Language and symbols | Context, Loop | translator | established |
| `semantic-parsing-executable` | Semantic parsing to an executable form | Language and symbols | Context, Loop, Weights | translator | established |
| `grammar-prompted-dsl` | Text to a domain-specific language with grammar prompting | Language and symbols | Context, Output | translator | emerging |
| `question-decomposition-qdmr` | Question decomposition meaning representation (QDMR) | Language and symbols | Context, Loop | translator | emerging |
| `text-to-first-order-logic` | Text to first-order logic (NL to FOL) | Language and symbols | Context, Loop, Weights | translator | emerging |
| `text-to-sql` | Text to SQL | Language and symbols | Context, Loop, Weights | translator | established |
| `text-to-graph-query` | Text to graph query (SPARQL, Cypher) | Language and symbols | Context, Loop, Weights | translator | established |
| `text-to-smt` | Text to SMT constraints | Language and symbols | Context, Loop | translator | emerging |
| `text-to-logic-program` | Text to logic programs (ASP and Prolog) | Language and symbols | Context, Loop | translator | emerging |
| `text-to-optimization-model` | Text to optimisation and constraint models | Language and symbols | Context, Loop | translator | emerging |
| `text-to-equations` | Text to equations for a computer algebra system | Language and symbols | Context, Loop | translator | emerging |
| `text-to-pddl` | Text to planning language (PDDL) | Language and symbols | Context, Loop | translator | emerging |
| `text-to-temporal-logic` | Text to temporal logic | Language and symbols | Context, Output, Weights | translator | emerging |
| `text-to-probabilistic-program` | Text to probabilistic programs | Language and symbols | Context, Loop | translator | research |
| `text-to-owl-axioms` | Text to ontology axioms (OWL) | Language and symbols | Context, Output, Weights | translator | research |
| `autoformalization` | Autoformalisation to proof assistants | Language and symbols | Context, Loop, Weights, Training data | translator | emerging |
| `entity-recognition-linking` | Entity recognition and linking | Language and symbols | Context, Training data, Output | translator | established |
| `word-sense-disambiguation` | Word sense disambiguation (WSD) | Language and symbols | Context, Training data | translator | established |
| `relation-extraction` | Relation extraction (closed and open) | Language and symbols | Training data, Context | translator | established |
| `event-extraction` | Event extraction | Language and symbols | Training data, Context | translator | established |
| `ontology-guided-extraction` | Ontology-guided extraction (SPIRES) | Language and symbols | Training data, Context, Output | translator | emerging |
| `coreference-resolution` | Coreference resolution | Language and symbols | Context, Training data | translator | established |
| `discourse-parsing` | Discourse structure parsing (RST, SDRT) | Language and symbols | Context, Training data | translator | research |
| `argument-mining` | Argument mining | Language and symbols | Context, Training data, Output | translator | emerging |
| `semantic-role-labeling` | Semantic role labelling (SRL) | Language and symbols | Context, Training data, Measuring | translator | established |
| `amr-parsing` | Abstract meaning representation (AMR) | Language and symbols | Context, Training data, Measuring | translator | emerging |
| `dependency-parsing` | Syntactic dependency parsing | Language and symbols | Context, Training data, Output | translator | established |
| `grammar-based-semantic-parsing` | Grammar-based semantic parsing (CCG, HPSG) | Language and symbols | Context, Output | translator | established |
| `controlled-natural-language` | Controlled natural language (CNL) | Language and symbols | Context, Output | translator | established |
| `negation-modality-tagging` | Negation, uncertainty and factuality tagging | Language and symbols | Training data, Context, Output | translator | established |
| `time-expression-normalization` | Time expression recognition and normalisation | Language and symbols | Context, Output, Training data | translator | established |
| `quantity-unit-extraction` | Quantity and unit extraction | Language and symbols | Context, Output, Training data | translator | established |
| `policy-rule-extraction` | Rule and policy extraction from documents | Language and symbols | Training data, Output | translator | emerging |
| `process-model-extraction` | Process model extraction from text | Language and symbols | Training data, Context | translator | research |
| `form-document-understanding` | Form and document understanding into records | Language and symbols | Training data, Context, Output | translator | established |
| `table-interpretation` | Semantic table interpretation | Language and symbols | Training data, Context | translator | emerging |
| `image-to-symbols` | Image or diagram to symbolic description | Language and symbols | Training data, Context | translator | emerging |
| `atomic-claim-decomposition` | Atomic claim decomposition | Language and symbols | Context, Training data, Output, Measuring | translator | emerging |
| `graph-verbalization` | Verbalisation of facts and graphs | Language and symbols | Training data, Context, Output | data-maker | established |
| `proof-to-language` | Proofs and traces to natural language (informalisation) | Language and symbols | Output, Training data | translator | emerging |
| `ambiguity-clarification` | Ambiguity detection with clarifying questions | Language and symbols | Loop, Output | controller | emerging |
| `round-trip-translation-check` | Round-trip check of a translation | Language and symbols | Loop, Output | verifier | research |
| `rdf-knowledge-graph` | Knowledge graph of triples (RDF) | Knowledge | Context, Training data | context-provider | established |
| `property-graph` | Labelled property graph | Knowledge | Context, Training data | context-provider | established |
| `ontology-background-knowledge` | Ontology as background knowledge (OWL, description logic) | Knowledge | Context, Training data, Output | context-provider | established |
| `taxonomy-thesaurus` | Taxonomies and thesauri (SKOS) | Knowledge | Context, Training data | context-provider | established |
| `frames-schemas-scripts` | Frames, schemas and scripts | Knowledge | Context, Loop | context-provider | established |
| `conceptual-graphs` | Conceptual graphs | Knowledge | Context, Training data | context-provider | research |
| `nary-hypergraph` | Hypergraphs and n-ary facts | Knowledge | Context, Training data | context-provider | emerging |
| `temporal-knowledge-graph` | Temporal knowledge graph with versioned facts | Knowledge | Context, Training data | context-provider | emerging |
| `uncertain-knowledge-graph` | Uncertain knowledge graph | Knowledge | Context, Training data | context-provider | research |
| `provenance-named-graphs` | Provenance and named graphs | Knowledge | Context, Output, Training data | context-provider | established |
| `causal-knowledge-graph` | Causal knowledge graph | Knowledge | Context, Training data | context-provider | emerging |
| `commonsense-knowledge-base` | Commonsense knowledge base | Knowledge | Context, Training data | context-provider | established |
| `rule-policy-base` | Rule and policy base | Knowledge | Context, Output | context-provider | established |
| `virtual-knowledge-graph` | Virtual knowledge graph over databases (OBDA) | Knowledge | Context, Loop | engine | established |
| `knowledge-graph-construction` | Automatic knowledge graph construction and canonicalisation | Knowledge | Training data, Context | learner | emerging |
| `ontology-learning` | Ontology and taxonomy learning | Knowledge | Training data | learner | research |
| `entity-resolution` | Entity resolution | Knowledge | Training data, Context | learner | established |
| `ontology-matching` | Ontology and schema matching | Knowledge | Training data, Context | learner | established |
| `shacl-shape-constraints` | Schema and shape constraints (SHACL, ShEx) | Knowledge | Training data, Output, Context | verifier | established |
| `local-subgraph-retrieval` | Local subgraph retrieval | Knowledge | Context | context-provider | emerging |
| `graph-community-summaries` | Graph community summaries (GraphRAG global search) | Knowledge | Context, Loop, Training data | context-provider | emerging |
| `graph-path-retrieval` | Path-based graph retrieval (PathRAG) | Knowledge | Context | context-provider | research |
| `relation-path-planning` | Relation path plans grounded in a graph (RoG) | Knowledge | Weights, Context, Loop | trainer | research |
| `interactive-graph-exploration` | Step-by-step graph exploration by the LLM (Think-on-Graph) | Knowledge | Loop, Context | controller | research |
| `personalized-pagerank-retrieval` | Personalised PageRank retrieval (HippoRAG) | Knowledge | Context | context-provider | emerging |
| `knowledge-graph-prompting` | Knowledge graph prompting and graph serialisation | Knowledge | Context | context-provider | emerging |
| `document-structure-graph` | Document structure graph and summary tree | Knowledge | Context, Loop | context-provider | emerging |
| `hybrid-retrieval-symbolic-filters` | Hybrid retrieval with symbolic filters | Knowledge | Context | context-provider | established |
| `knowledge-graph-embeddings` | Knowledge graph embeddings | Knowledge | Training data, Context, Layers | learner | established |
| `knowledge-graph-completion` | Knowledge graph completion with text and graph models | Knowledge | Training data, Context | learner | established |
| `complex-query-embedding` | Logical query embedding (Query2Box) | Knowledge | Training data, Context | learner | research |
| `case-based-reasoning` | Case-based reasoning (CBR) | Knowledge | Context, Loop, Training data | context-provider | established |
| `semantic-memory` | Semantic long-term memory for LLMs | Knowledge | Context, Loop | context-provider | emerging |
| `episodic-memory` | Episodic memory with reflection | Knowledge | Context, Loop | context-provider | emerging |
| `procedural-memory` | Procedural memory (skill and workflow library) | Knowledge | Context, Loop | learner | emerging |
| `symbolic-working-memory` | Symbolic working memory | Knowledge | Loop, Context | controller | research |
| `truth-maintenance` | Truth maintenance (dependency-tracked facts) | Knowledge | Context, Loop, Output | engine | emerging |
| `belief-revision` | Belief revision with a consistency solver | Knowledge | Output, Context, Loop | engine | research |
| `external-edit-memory` | External memory of fact edits (MeLLo) | Knowledge | Context, Loop | controller | research |
| `production-rules` | Production rules with forward chaining (Rete) | Logic and solvers | Context, Loop, Output | engine | established |
| `backward-chaining` | Backward chaining (goal-directed proof search) | Logic and solvers | Loop, Context | controller | emerging |
| `datalog` | Datalog (recursive rules over tables) | Logic and solvers | Context, Loop, Output | engine | established |
| `prolog` | Prolog and constraint logic programming | Logic and solvers | Context, Loop, Output | engine | established |
| `answer-set-programming` | Answer set programming (ASP) | Logic and solvers | Context, Loop, Output | engine | established |
| `sat-solving` | Boolean satisfiability solving (SAT) | Logic and solvers | Context, Loop, Output | engine | established |
| `smt-solving` | Satisfiability modulo theories (SMT) | Logic and solvers | Context, Loop, Output | engine | established |
| `maxsat-soft-constraints` | Weighted MaxSAT (soft constraints) | Logic and solvers | Output, Loop | engine | emerging |
| `knowledge-compilation` | Knowledge compilation (BDD, SDD, d-DNNF) | Logic and solvers | Context, Loop, Output | engine | established |
| `first-order-theorem-proving` | Automated first-order theorem proving | Logic and solvers | Context, Loop, Output | engine | established |
| `interactive-proof-assistant` | Interactive proof assistants (Lean, Rocq, Isabelle) | Logic and solvers | Loop, Output, Training data | controller | established |
| `geometry-deduction` | Geometry deduction engine with proposed constructions | Logic and solvers | Loop, Context, Training data | controller | research |
| `description-logic-reasoning` | Description logic reasoning (OWL) | Logic and solvers | Context, Output | engine | established |
| `constraint-programming` | Constraint programming (CP) | Logic and solvers | Context, Loop, Output | engine | established |
| `mathematical-optimisation` | Linear and mixed-integer optimisation (LP, MILP) | Logic and solvers | Context, Loop, Output | engine | established |
| `classical-planning-pddl` | Classical planning (PDDL) | Logic and solvers | Context, Loop | engine | established |
| `hierarchical-task-planning` | Hierarchical task network planning (HTN) | Logic and solvers | Loop, Context | controller | emerging |
| `temporal-model-checking` | Temporal logic model checking | Logic and solvers | Loop, Output, Measuring | verifier | established |
| `reactive-synthesis` | Reactive synthesis (controllers from temporal rules) | Logic and solvers | Loop, Output | engine | emerging |
| `hybrid-systems-proof` | Hybrid systems proofs (differential dynamic logic) | Logic and solvers | Loop, Output | controller | research |
| `event-calculus` | Event calculus | Logic and solvers | Context, Loop, Output | engine | emerging |
| `action-languages-situation-calculus` | Situation calculus, action languages and Golog | Logic and solvers | Context, Loop | engine | research |
| `deontic-logic` | Deontic logic and norms | Logic and solvers | Context, Loop, Output | engine | emerging |
| `defeasible-reasoning` | Defeasible and default reasoning | Logic and solvers | Context, Output | engine | emerging |
| `argumentation-frameworks` | Argumentation frameworks | Logic and solvers | Output, Loop, Context | engine | emerging |
| `abductive-reasoning` | Abductive reasoning (best explanation) | Logic and solvers | Loop, Context, Output | engine | research |
| `model-based-diagnosis` | Consistency-based diagnosis | Logic and solvers | Loop, Context, Output | engine | emerging |
| `epistemic-logic` | Epistemic and other modal logics | Logic and solvers | Context, Loop | engine | research |
| `fuzzy-logic` | Fuzzy logic inference | Logic and solvers | Output, Context | engine | established |
| `decision-model-dmn` | Decision tables and decision models (DMN) | Logic and solvers | Context, Output, Loop | engine | established |
| `policy-engine` | Policy engines (policy as code) | Logic and solvers | Loop, Context, Output | verifier | established |
| `rules-as-code` | Rules as code for law and benefits (Catala, OpenFisca) | Logic and solvers | Context, Loop, Output | engine | established |
| `state-machines-statecharts` | Finite state machines and statecharts | Logic and solvers | Loop, Context | controller | established |
| `petri-nets` | Petri nets and workflow nets | Logic and solvers | Loop, Output | engine | established |
| `term-rewriting-egraphs` | Term rewriting and equality saturation | Logic and solvers | Output, Loop, Training data | engine | emerging |
| `computer-algebra` | Computer algebra systems | Logic and solvers | Loop, Context, Output | engine | established |
| `unit-dimension-calculus` | Unit and dimension calculus | Logic and solvers | Output, Loop, Training data | verifier | established |
| `type-systems` | Type systems as logic (refinement and dependent types) | Logic and solvers | Output, Loop, Training data | verifier | established |
| `qualitative-spatial-temporal` | Qualitative spatial and temporal calculi (Allen, RCC-8) | Logic and solvers | Context, Output | engine | established |
| `temporal-constraint-networks` | Temporal constraint networks (STN) | Logic and solvers | Context, Loop, Output | engine | established |
| `game-solving` | Game-theoretic solving | Logic and solvers | Loop, Context | controller | research |
| `paraconsistent-reasoning` | Paraconsistent and four-valued reasoning | Logic and solvers | Output, Context | engine | research |
| `analogical-structure-mapping` | Analogical structure mapping | Logic and solvers | Context, Loop | engine | research |
| `natural-logic` | Natural logic inference | Logic and solvers | Output, Measuring | verifier | research |
| `qualitative-simulation` | Qualitative reasoning and simulation (QSIM) | Logic and solvers | Context, Loop, Output | engine | research |
| `probabilistic-logic-programs` | Probabilistic logic programs (ProbLog) | Uncertainty | Context, Loop, Output | engine | established |
| `markov-logic` | Markov logic networks (MLN) | Uncertainty | Output, Context | engine | emerging |
| `probabilistic-soft-logic` | Probabilistic soft logic (PSL) | Uncertainty | Output | engine | established |
| `bayesian-networks` | Bayesian networks | Uncertainty | Context, Loop, Output | engine | established |
| `dynamic-bayesian-networks` | Dynamic Bayesian networks and hidden Markov models | Uncertainty | Context, Loop, Output | engine | established |
| `factor-graphs` | Factor graphs and belief propagation | Uncertainty | Output | engine | emerging |
| `probabilistic-programming` | Probabilistic programming | Uncertainty | Loop, Context | engine | established |
| `probabilistic-circuits` | Probabilistic circuits | Uncertainty | Context, Output | engine | research |
| `causal-graphs-do-calculus` | Causal graphs and do-calculus | Uncertainty | Context, Loop, Output | engine | established |
| `structural-causal-counterfactuals` | Structural causal models and counterfactuals | Uncertainty | Context, Loop, Output | engine | emerging |
| `dempster-shafer-evidence` | Dempster-Shafer evidence theory | Uncertainty | Output, Hidden states | engine | emerging |
| `subjective-logic` | Subjective logic | Uncertainty | Output, Context | engine | emerging |
| `possibilistic-logic` | Possibilistic logic | Uncertainty | Context, Output | engine | research |
| `annotated-temporal-logic` | Generalised annotated logic over graphs and time (PyReason) | Uncertainty | Context, Loop, Output | engine | emerging |
| `influence-diagrams` | Influence diagrams and decision networks | Uncertainty | Context, Loop, Output | engine | established |
| `conformal-prediction` | Conformal prediction and risk control | Uncertainty | Output, Measuring | verifier | established |
| `llm-confidence-calibration` | Calibration of LLM probabilities | Uncertainty | Output, Decoding, Measuring | verifier | established |
| `semantic-entropy` | Semantic entropy | Uncertainty | Output, Measuring | measure | emerging |
| `llm-elicited-priors` | LLM-elicited priors for statistical models | Uncertainty | Output, Training data | data-maker | research |
| `probabilistic-argumentation` | Probabilistic and weighted argumentation | Uncertainty | Output, Loop | engine | research |
| `imprecise-probability` | Imprecise probability (intervals and credal sets) | Uncertainty | Output, Loop | engine | research |
| `truth-discovery` | Truth discovery from conflicting sources | Uncertainty | Context, Training data, Output | engine | established |
| `pomdp-belief-planning` | Partially observable decision processes (POMDP) | Uncertainty | Loop, Context | controller | research |
| `probabilistic-model-checking` | Probabilistic model checking (PRISM, Storm) | Uncertainty | Measuring, Output, Loop | verifier | established |
| `non-axiomatic-reasoning` | Non-axiomatic reasoning (NARS) and probabilistic logic networks | Uncertainty | Context, Loop | engine | research |
| `probabilistic-databases-provenance` | Probabilistic databases and provenance semirings | Uncertainty | Context, Output | engine | emerging |
| `rough-sets-three-way-decision` | Rough sets and three-way decisions | Uncertainty | Output, Loop, Measuring | verifier | emerging |
| `opinion-pooling` | Opinion pooling and forecast aggregation | Uncertainty | Output, Measuring | controller | established |
| `bayesian-experimental-design` | Bayesian experimental design and value of information | Uncertainty | Loop, Context | controller | emerging |
| `fault-tree-analysis` | Fault tree and event tree analysis | Uncertainty | Output, Context | engine | emerging |
| `fuzzy-cognitive-maps` | Fuzzy cognitive maps | Uncertainty | Context, Loop | engine | emerging |
| `multi-criteria-decision-analysis` | Preference models and multi-criteria decisions (AHP, CP-nets) | Uncertainty | Loop, Output, Context | engine | established |
| `bayesian-lora` | Bayesian adapters (Laplace-LoRA) | Uncertainty | Weights, Output | trainer | research |
| `semantic-loss` | Semantic Loss | Training | Training goal, Weights | trainer | emerging |
| `pseudo-semantic-loss` | Pseudo-Semantic Loss for autoregressive models | Training | Training goal, Weights | trainer | research |
| `logical-consistency-training` | Logical consistency training across statements | Training | Training goal, Training data, Weights | trainer | research |
| `logic-tensor-networks` | Logic Tensor Networks (LTN) | Training | Training goal, Weights, Layers | trainer | emerging |
| `logical-neural-networks` | Logical Neural Networks (LNN) | Training | Training goal, Layers, Output | module | emerging |
| `differentiable-constraint-loss` | Differentiable constraint loss (DL2) | Training | Training goal, Weights | trainer | emerging |
| `primal-dual-constrained-training` | Primal-dual (Lagrangian) constrained training | Training | Training goal, Weights | trainer | emerging |
| `neural-probabilistic-logic-programming` | Neural probabilistic logic programming (DeepProbLog) | Training | Training goal, Weights, Layers | trainer | emerging |
| `differentiable-datalog` | Differentiable Datalog (Scallop) | Training | Training goal, Weights, Layers | trainer | emerging |
| `neural-answer-set-programming` | Neural answer set programming (NeurASP) | Training | Training goal, Weights, Output | trainer | research |
| `neural-theorem-prover` | Neural theorem prover (NTP, CTP) | Training | Training goal, Layers, Output | trainer | research |
| `logic-rule-distillation` | Logic rule distillation (teacher-student rules) | Training | Training goal, Weights | trainer | research |
| `posterior-regularisation` | Posterior regularisation | Training | Training goal, Weights | trainer | research |
| `abductive-learning` | Abductive learning (ABL) | Training | Training data, Training goal, Weights | trainer | emerging |
| `differentiable-satisfiability-layer` | Differentiable satisfiability layer (SATNet) | Training | Layers, Training goal, Weights | module | research |
| `differentiable-optimisation-layer` | Differentiable optimisation layer (OptNet, cvxpylayers) | Training | Layers, Training goal, Weights | module | established |
| `blackbox-solver-gradients` | Gradients through black-box combinatorial solvers | Training | Layers, Training goal, Weights | module | emerging |
| `verifier-reward-rl` | Reinforcement learning with verifiable rewards (RLVR) | Training | Training goal, Weights | trainer | established |
| `symbolic-certificate-feedback` | Token-level symbolic feedback (RLSF) | Training | Training goal, Weights | trainer | research |
| `process-reward-model` | Process reward model (PRM) | Training | Training goal, Weights, Measuring | trainer | established |
| `proof-checker-reward` | Reinforcement learning from proof assistant feedback | Training | Training goal, Training data, Weights | trainer | emerging |
| `unit-test-reward` | Reinforcement learning from execution and unit tests | Training | Training goal, Weights | trainer | established |
| `simulator-reward` | Reinforcement learning with a simulator | Training | Training data, Training goal, Weights | trainer | research |
| `knowledge-graph-path-reward` | Knowledge graph path reward | Training | Training data, Training goal, Weights | trainer | research |
| `rule-based-rewards` | Rule-based and rubric rewards | Training | Training goal, Weights, Measuring | trainer | emerging |
| `automaton-reward-training` | Reward machines and temporal logic rewards | Training | Training goal, Loop, Weights | trainer | research |
| `checker-made-preference-pairs` | Preference pairs made by a checker | Training | Training data, Training goal, Weights | trainer | established |
| `constitutional-training` | Constitutional AI training | Training | Training data, Training goal, Weights | trainer | established |
| `deliberative-alignment` | Specification-reasoning training (deliberative alignment) | Training | Training data, Training goal, Weights | trainer | emerging |
| `verified-self-training` | Self-training on verified answers (STaR, rejection sampling) | Training | Training data, Weights | trainer | established |
| `self-play-with-checker` | Self-play with a symbolic checker | Training | Training data, Training goal, Weights | trainer | research |
| `knowledge-graph-training-data` | Training data from knowledge graphs | Training | Training data | data-maker | emerging |
| `rule-and-solver-generated-data` | Training data from rules, logic and solvers | Training | Training data, Training goal | data-maker | emerging |
| `proof-training-data` | Training data from formal proofs | Training | Training data | data-maker | emerging |
| `counterfactual-and-contrast-data` | Counterfactual and contrast data | Training | Training data, Measuring | data-maker | emerging |
| `symbolic-difficulty-curriculum` | Curriculum from symbolic difficulty | Training | Training data, Training goal | trainer | emerging |
| `program-and-tool-trace-distillation` | Program and tool-trace distillation | Training | Training data, Weights | trainer | established |
| `algorithm-trace-training` | Algorithm and solver trace training | Training | Training data, Weights | trainer | research |
| `verbalised-knowledge-pretraining` | Continued pretraining on verbalised knowledge | Training | Training data, Weights | trainer | emerging |
| `knowledge-aware-pretraining-objectives` | Knowledge-aware pretraining objectives (KEPLER, entity masking) | Training | Training goal, Training data, Weights | trainer | research |
| `tool-use-training` | Tool-use training | Training | Training data, Training goal, Weights | trainer | established |
| `programmatic-weak-supervision` | Programmatic weak supervision (data programming) | Training | Training data | data-maker | established |
| `symbolic-knowledge-distillation` | Symbolic knowledge distillation | Training | Training data, Weights | data-maker | research |
| `knowledge-adapters` | Knowledge adapters (K-Adapter) | Inside the network | Layers, Weights | module | emerging |
| `knowledge-masked-attention` | Knowledge-masked attention (K-BERT) | Inside the network | Context, Layers, Hidden states | module | research |
| `entity-embedding-fusion` | Entity embedding fusion (ERNIE, KnowBERT) | Inside the network | Layers, Hidden states, Weights | module | research |
| `entity-tokens` | Entity tokens with entity-aware attention (LUKE) | Inside the network | Layers, Weights | module | established |
| `joint-language-graph-encoder` | Joint language and graph encoder (QA-GNN, GreaseLM) | Inside the network | Layers, Hidden states, Weights | module | research |
| `graph-soft-prompt-encoder` | Graph prompt encoder for a frozen LLM (G-Retriever, GNP) | Inside the network | Layers, Context | module | emerging |
| `knowledge-base-attention` | Knowledge base attention (KBLaM) | Inside the network | Layers, Hidden states | module | research |
| `symbolic-fact-memory` | Entity and fact memory (Entities as Experts, Facts as Experts) | Inside the network | Layers, Hidden states, Weights | module | research |
| `trainable-memory-layers` | Trainable memory layers (product keys, Engram) | Inside the network | Layers, Weights | module | emerging |
| `nearest-neighbour-language-model` | Nearest-neighbour language model (kNN-LM) | Inside the network | Hidden states, Decoding | decoder | research |
| `memorising-attention` | Attention over a stored cache (Memorizing Transformers) | Inside the network | Layers, Hidden states | module | research |
| `retrieval-cross-attention` | Retrieval cross-attention (RETRO) | Inside the network | Layers, Hidden states, Weights | module | emerging |
| `differentiable-knowledge-base-query` | Differentiable knowledge base query layer | Inside the network | Layers, Hidden states | module | research |
| `locate-and-edit` | Direct weight editing of facts (ROME, MEMIT) | Inside the network | Weights | trainer | emerging |
| `memory-based-editing` | Memory-based model editing (SERAC, GRACE, WISE) | Inside the network | Layers, Hidden states, Weights | module | research |
| `activation-steering` | Activation steering (CAA, ITI) | Inside the network | Hidden states | activation-hook | emerging |
| `rule-gated-steering` | Rule-gated activation steering (CAST) | Inside the network | Hidden states | activation-hook | emerging |
| `representation-finetuning` | Representation fine-tuning (ReFT) | Inside the network | Hidden states, Weights | activation-hook | emerging |
| `sparse-autoencoder-features` | Sparse autoencoder features (SAE) | Inside the network | Hidden states, Measuring | activation-hook | emerging |
| `hidden-state-probes` | Hidden-state probes | Inside the network | Hidden states, Measuring | activation-hook | established |
| `concept-bottleneck-layer` | Concept bottleneck layer (CB-LLM) | Inside the network | Layers, Hidden states, Weights | module | research |
| `concept-erasure` | Linear concept erasure (LEACE, INLP) | Inside the network | Hidden states, Layers | activation-hook | emerging |
| `circuit-discovery` | Circuit discovery (ACDC, transcoders) | Inside the network | Hidden states, Measuring | measure | research |
| `causal-abstraction-training` | Causal abstraction training (IIT, DAS) | Inside the network | Training goal, Hidden states, Weights | trainer | research |
| `tensor-product-representations` | Tensor product representations (TP-Transformer) | Inside the network | Layers, Hidden states, Weights | module | research |
| `vector-symbolic-layer` | Vector symbolic layer (VSA, hyperdimensional computing) | Inside the network | Layers, Hidden states | module | research |
| `neural-module-networks` | Neural module networks (NMN) | Inside the network | Layers, Weights | module | research |
| `neural-algorithmic-reasoner` | Neural algorithmic reasoner module (TransNAR) | Inside the network | Layers, Hidden states, Weights | module | research |
| `differentiable-stack` | Differentiable stack (stack attention, pushdown layers) | Inside the network | Layers, Hidden states, Weights | module | research |
| `pointer-and-copy-head` | Pointer and copy head | Inside the network | Layers, Decoding, Weights | module | established |
| `differentiable-external-memory` | Differentiable external memory (NTM, DNC) | Inside the network | Layers, Hidden states, Weights | module | research |
| `discrete-code-bottleneck` | Discrete code bottleneck (vector quantisation, codebook features) | Inside the network | Layers, Hidden states, Weights | module | research |
| `number-value-embedding` | Continuous number embedding (xVal) | Inside the network | Layers, Training goal, Weights | module | research |
| `digit-position-embedding` | Digit position embedding (Abacus) | Inside the network | Layers, Weights | module | research |
| `relation-aware-attention` | Relation-aware attention (RAT, Graphormer) | Inside the network | Layers, Weights | module | emerging |
| `tree-structured-attention` | Tree positions and grammar masks (Transformer Grammars) | Inside the network | Layers, Weights | module | research |
| `compiled-transformer-programs` | Programs compiled into transformer weights (RASP, Tracr, ALTA) | Inside the network | Layers, Weights | module | research |
| `learned-transformer-programs` | Learned transformer programs | Inside the network | Layers, Weights | learner | research |
| `embedded-calculator-module` | Embedded calculator (OccamLLM, IGC) | Inside the network | Layers, Hidden states | module | research |
| `solver-layer-in-llm` | Logic solver layer (SMTLayer, DiLA) | Inside the network | Layers, Training goal, Output | module | research |
| `logic-augmented-neurons` | Logic-augmented neurons and attention | Inside the network | Layers, Hidden states | module | research |
| `constraint-satisfying-output-layer` | Constraint-satisfying output layer (SPL, MultiplexNet, C-HMCNN) | Inside the network | Layers, Output, Weights | module | research |
| `neural-logic-machine` | Neural logic machine (NLM) | Inside the network | Layers, Weights | module | research |
| `symbolically-routed-experts` | Symbolically routed expert layers (DEMix, hash layers) | Inside the network | Layers, Weights | module | research |
| `typed-output-heads` | Typed output heads (classes, spans, fields, relations) | Inside the network | Layers, Output, Weights | module | established |
| `syntax-tree-decoder` | Syntax tree decoder (TRANX) | Inside the network | Layers, Output, Weights | module | research |
| `concept-adapter-composition` | Composed adapters per concept or domain | Inside the network | Layers, Weights | controller | emerging |
| `knowledge-to-adapter-generation` | Knowledge-to-adapter generation (Text-to-LoRA, Parametric RAG) | Inside the network | Layers, Weights | module | research |
| `gated-knowledge-fusion` | Gated knowledge fusion (InfuserKI) | Inside the network | Layers, Hidden states, Weights | module | research |
| `tool-tokens` | Tools as tokens (ToolkenGPT) | Inside the network | Layers, Decoding, Weights | module | research |
| `machine-unlearning` | Unlearning of chosen knowledge | Inside the network | Training goal, Hidden states, Weights | trainer | emerging |
| `sense-vector-model` | Sense vector model (Backpack) | Inside the network | Layers, Hidden states, Weights | module | research |
| `regex-constrained-decoding` | Regular expression and finite-state constrained decoding | Decoding | Decoding | decoder | established |
| `grammar-constrained-decoding` | Context-free grammar constrained decoding (GCD) | Decoding | Decoding | decoder | established |
| `json-schema-decoding` | JSON Schema and tool-signature constrained decoding | Decoding | Decoding, Output | decoder | established |
| `type-constrained-decoding` | Type-constrained code decoding | Decoding | Decoding | decoder | research |
| `semantic-grammar-decoding` | Context-sensitive semantic decoding (answer set grammars, SEM-CTRL) | Decoding | Decoding | decoder | research |
| `completion-engine-decoding` | Completion-engine guided decoding (Synchromesh, Repilot) | Decoding | Decoding | decoder | research |
| `monitor-guided-decoding` | Monitor-guided decoding (MGD) | Decoding | Decoding | decoder | research |
| `trie-constrained-decoding` | Trie-constrained entity and code decoding | Decoding | Decoding | decoder | established |
| `graph-constrained-decoding` | Graph-constrained reasoning (GCR) | Decoding | Decoding, Context | decoder | research |
| `corpus-span-decoding` | Corpus-constrained span decoding (FM-index) | Decoding | Decoding | decoder | research |
| `lexically-constrained-beam-search` | Lexically constrained beam search | Decoding | Decoding | decoder | established |
| `neurologic-decoding` | NeuroLogic decoding, with A*esque lookahead | Decoding | Decoding | decoder | research |
| `tractable-model-guidance` | Tractable probabilistic model guidance (GeLaTo, Ctrl-G) | Decoding | Decoding, Training data | decoder | research |
| `future-discriminator-decoding` | Future discriminators (FUDGE, GeDi) | Decoding | Decoding | decoder | research |
| `gradient-attribute-steering` | Gradient attribute steering (PPLM) | Decoding | Hidden states, Decoding | activation-hook | research |
| `expert-mixture-decoding` | Expert and anti-expert mixing (DExperts, model arithmetic) | Decoding | Decoding | decoder | research |
| `contrastive-decoding` | Contrastive decoding (large minus small model) | Decoding | Decoding | decoder | emerging |
| `layer-contrast-decoding` | Layer contrast decoding (DoLa) | Decoding | Hidden states, Decoding | activation-hook | emerging |
| `context-aware-decoding` | Context-aware decoding (CAD) and classifier-free guidance | Decoding | Decoding, Context | decoder | emerging |
| `value-guided-decoding` | Value- or reward-guided decoding (controlled decoding, ARGS) | Decoding | Decoding | decoder | research |
| `smc-steering` | Sequential Monte Carlo steering (SMC) | Decoding | Decoding, Loop | decoder | research |
| `token-tree-search` | Tree search over tokens (PG-TD, PPO-MCTS, KCTS) | Decoding | Decoding, Loop | controller | research |
| `exact-arithmetic-decoding` | Exact arithmetic during decoding (calculator tokens, OccamLLM) | Decoding | Decoding, Layers | decoder | emerging |
| `speculative-constrained-decoding` | Constrained speculative and jump-forward decoding | Decoding | Decoding | decoder | emerging |
| `temporal-logic-decoding` | Temporal logic constrained decoding (SELP, SafeDec, Agent-C) | Decoding | Decoding | decoder | research |
| `language-model-programming` | Language model programming (LMQL, SGLang, guidance) | Decoding | Decoding, Loop | controller | established |
| `backtracking-decoding` | Constraint repair by backtracking (IterGen, ROCODE) | Decoding | Decoding, Loop | decoder | research |
| `diffusion-constrained-decoding` | Constrained decoding for diffusion language models | Decoding | Decoding | decoder | research |
| `energy-based-decoding` | Energy-based constrained sampling (COLD, MuCoLa) | Decoding | Decoding, Hidden states | decoder | research |
| `distribution-aligned-decoding` | Distribution-aligned constrained sampling (GAD, AprAD) | Decoding | Decoding | decoder | research |
| `reasoning-augmented-constraints` | Alternating free reasoning and constrained output (CRANE) | Decoding | Decoding | decoder | research |
| `solver-checked-decoding` | Solver-checked decoding (constraint programming, SMT) | Decoding | Decoding, Loop | decoder | research |
| `execution-guided-decoding` | Execution-guided decoding | Decoding | Decoding, Loop | decoder | research |
| `token-bias-rules` | Token allow, deny and bias rules | Decoding | Decoding | decoder | established |
| `program-aided-answers` | Program-aided answers (PAL, Program of Thoughts) | Reasoning loops | Loop, Output | translator | established |
| `tool-function-calling` | Tool and function calling | Reasoning loops | Loop, Context | controller | established |
| `code-interpreter-loop` | Code interpreter loop (CodeAct, ToRA) | Reasoning loops | Loop | controller | established |
| `solver-in-the-loop` | Solver in the loop (Logic-LM, LINC, SatLM) | Reasoning loops | Loop, Output | controller | emerging |
| `llm-classical-planner` | LLM with a classical planner (LLM+P) | Reasoning loops | Loop | controller | emerging |
| `llm-modulo-critics` | Planner with external critics (LLM-Modulo) | Reasoning loops | Loop, Output | controller | emerging |
| `llm-written-search` | Model-written search and generalized plans (Thought of Search) | Reasoning loops | Loop | learner | research |
| `react-loop` | Reason and act loop (ReAct) | Reasoning loops | Loop, Context | controller | established |
| `plan-and-execute` | Plan and execute (ReWOO, LLMCompiler) | Reasoning loops | Loop | controller | established |
| `problem-decomposition` | Problem decomposition (least-to-most, decomposed prompting) | Reasoning loops | Loop, Context | controller | established |
| `tree-graph-of-thoughts` | Tree and graph of thoughts (ToT, GoT) | Reasoning loops | Loop | controller | emerging |
| `mcts-reasoning` | Monte Carlo tree search over reasoning steps (RAP, LATS) | Reasoning loops | Loop | controller | research |
| `process-verified-search` | Step search with a process verifier | Reasoning loops | Loop | controller | emerging |
| `symbolic-feedback-refinement` | Self-refinement with symbolic feedback (Self-Debug, CRITIC, Reflexion) | Reasoning loops | Loop, Output | controller | established |
| `faithful-symbolic-chain` | Faithful and symbolic chain of thought | Reasoning loops | Loop, Output | controller | research |
| `selection-inference` | Selection-inference | Reasoning loops | Loop, Context | controller | research |
| `backward-chaining-llm` | Backward chaining with a language model (LAMBADA) | Reasoning loops | Loop | controller | research |
| `proof-graph-reasoning` | Cumulative reasoning and proof graphs | Reasoning loops | Loop, Output | controller | research |
| `blackboard-system` | Blackboard system | Reasoning loops | Loop, Context | controller | research |
| `cognitive-architecture` | Cognitive architecture with an LLM (Soar, ACT-R style, CoALA) | Reasoning loops | Loop, Context | controller | research |
| `bdi-agent` | Belief-desire-intention agent with an LLM (BDI) | Reasoning loops | Loop, Output | controller | research |
| `state-machine-workflow` | State machine and workflow agents (StateFlow) | Reasoning loops | Loop | controller | established |
| `behaviour-tree-control` | Behaviour tree control | Reasoning loops | Loop | controller | emerging |
| `formal-argumentation-debate` | Debate with formal argumentation (ArgLLMs) | Reasoning loops | Loop, Output | controller | research |
| `llm-evolutionary-program-search` | Evolutionary program search (FunSearch, AlphaEvolve, EoH) | Reasoning loops | Loop | learner | emerging |
| `tactic-proof-search` | Theorem proving by tactic search with retrieval (LeanDojo, HTPS) | Reasoning loops | Loop, Context | controller | emerging |
| `proof-sketch-completion` | Proof sketch with automated gap filling (Draft, Sketch, and Prove) | Reasoning loops | Loop | controller | research |
| `deduction-with-model-proposals` | Deduction engine with model proposals (AlphaGeometry pattern) | Reasoning loops | Loop, Training data | controller | research |
| `iterative-structured-querying` | Iterative querying of databases, tables and graphs | Reasoning loops | Loop, Context | controller | emerging |
| `model-calls-inside-programs` | Model calls inside queries and logic programs (Binder, Vieira) | Reasoning loops | Loop | engine | emerging |
| `rule-based-routing` | Routing by symbolic rules (MRKL) | Reasoning loops | Loop | controller | established |
| `programmable-dialogue-rails` | Programmable dialogue rails (NeMo Guardrails) | Reasoning loops | Loop, Output | controller | established |
| `compiled-llm-pipelines` | Declarative compiled pipelines (DSPy) | Reasoning loops | Loop, Context | controller | established |
| `neural-module-programs` | Programs over neural modules (VisProg, ViperGPT, Chameleon) | Reasoning loops | Loop | controller | research |
| `human-approval-gates` | Human approval steps | Reasoning loops | Loop, Output | controller | established |
| `metacognitive-control` | Metacognitive control (fast and slow systems, SOFAI, System-1.x) | Reasoning loops | Loop | controller | research |
| `runtime-action-policies` | Runtime action rules for agents (AgentSpec, Progent) | Reasoning loops | Loop | verifier | emerging |
| `executable-skill-library` | Executable skill library (Voyager) | Reasoning loops | Loop, Context | learner | emerging |
| `automatic-workflow-search` | Automatic workflow search (AFlow, ADAS) | Reasoning loops | Loop | learner | research |
| `maieutic-consistency` | Maieutic reasoning (explanation tree with MAX-SAT) | Reasoning loops | Loop, Output | controller | research |
| `counterexample-guided-synthesis` | Counterexample-guided synthesis loop (CEGIS) | Reasoning loops | Loop, Output | controller | research |
| `information-gain-questioning` | Question planning by information gain (Uncertainty of Thoughts) | Reasoning loops | Loop | controller | research |
| `htn-planning-with-llm` | Hierarchical task planning with an LLM (ChatHTN) | Reasoning loops | Loop | controller | research |
| `transactional-agents` | Transactional agents with rollback (SagaLLM) | Reasoning loops | Loop | controller | research |
| `game-theoretic-guidance` | Game-theoretic guidance of dialogue | Reasoning loops | Loop | controller | research |
| `rule-check-structured-answer` | Rule check of a structured answer | Verification | Output, Loop | verifier | established |
| `code-decides-override` | Code decides, model extracts (decision override) | Verification | Output, Loop | controller | emerging |
| `schema-shape-validation` | Schema and shape validation (JSON Schema, SHACL) | Verification | Output, Loop | verifier | established |
| `kg-claim-check` | Claim extraction and fact check against a knowledge graph | Verification | Output, Measuring | verifier | emerging |
| `entailment-source-check` | Entailment check against source text (NLI grounding check) | Verification | Output, Measuring | verifier | established |
| `citation-provenance-check` | Citation and attribution check | Verification | Output, Measuring | verifier | emerging |
| `number-provenance-binding` | Symbolic references and claim-bound numbers (SymGen, Proof-Carrying Numbers) | Verification | Output, Context | verifier | research |
| `automated-reasoning-policy-check` | Formal policy check with automated reasoning | Verification | Output, Loop | verifier | emerging |
| `normative-deontic-check` | Normative check with deontic logic | Verification | Output, Loop | verifier | research |
| `formal-proof-step-check` | Proof checking of reasoning steps in a proof assistant | Verification | Output, Measuring, Loop | verifier | research |
| `cot-logic-consistency-check` | Logic check of chain-of-thought steps | Verification | Output, Loop, Measuring | verifier | research |
| `cross-answer-maxsat-consistency` | Consistency across several answers with weighted MaxSAT | Verification | Output, Loop | verifier | research |
| `ontology-consistency-check` | Ontology consistency check of statements | Verification | Output, Loop | verifier | research |
| `temporal-consistency-check` | Timeline consistency check | Verification | Output, Measuring | verifier | research |
| `arithmetic-recomputation-check` | Arithmetic recomputation check | Verification | Output, Measuring | verifier | emerging |
| `symbolic-answer-equivalence` | Symbolic equivalence check of answers | Verification | Measuring, Output | verifier | established |
| `code-type-static-analysis` | Type check and static analysis of generated code | Verification | Output, Loop | verifier | established |
| `code-test-execution-check` | Execution against tests and properties | Verification | Output, Loop, Measuring | verifier | established |
| `code-formal-verification` | Formal verification of generated code | Verification | Output, Loop | verifier | emerging |
| `plan-validation` | Plan validation against an action model | Verification | Output, Loop | verifier | established |
| `workflow-model-checking` | Model checking of agent workflows | Verification | Loop, Measuring | verifier | research |
| `temporal-runtime-monitor` | Runtime monitor with temporal logic | Verification | Loop, Output | verifier | emerging |
| `tool-contract-check` | Contract and invariant checks on tool calls | Verification | Loop | verifier | emerging |
| `information-flow-control` | Information-flow control for agents (CaMeL, Fides) | Verification | Loop, Context | controller | research |
| `symbolic-minimal-repair` | Symbolic repair with minimal change | Verification | Output | engine | emerging |
| `symbolic-evidence-critic` | Critic model with tool evidence | Verification | Loop, Output, Measuring | controller | emerging |
| `rule-based-abstention` | Rule-based abstention | Verification | Output, Loop, Context | controller | emerging |
| `verifiable-instruction-check` | Programmatic check of instructions (IFEval style) | Verification | Measuring, Output, Training goal | verifier | established |
| `neural-network-formal-verification` | Formal verification of the network itself | Verification | Weights, Measuring | verifier | research |
| `specification-certification` | Statistical certification against a formal specification | Verification | Measuring | measure | research |
| `metamorphic-relation-tests` | Metamorphic and logical-relation tests | Verification | Measuring, Output | measure | emerging |
| `fairness-logic-verification` | Fairness constraints as logic | Verification | Measuring, Output | verifier | research |
| `proof-trace-explanation` | Explanation by proof trace | Verification | Output | engine | emerging |
| `local-rule-explanation` | Local rule explanation of one decision (Anchors, abductive explanations) | Verification | Output, Measuring | measure | established |
| `counterfactual-explanation` | Counterfactual explanation | Verification | Output, Measuring | measure | established |
| `concept-activation-test` | Testing with Concept Activation Vectors (TCAV) | Verification | Hidden states, Measuring | activation-hook | established |
| `causal-tracing-audit` | Causal tracing and activation patching for audits | Verification | Hidden states, Measuring | activation-hook | emerging |
| `reasoning-faithfulness-test` | Faithfulness test of stated reasoning | Verification | Measuring | measure | research |
| `argumentation-explanation` | Argument-based decision and explanation | Verification | Output, Loop | verifier | research |
| `audit-trail-compliance-map` | Audit trail and compliance mapping | Verification | Output, Loop | measure | emerging |
| `safety-assurance-case` | Safety or assurance case | Verification | Measuring | measure | emerging |
| `ilp-horn-rules` | Inductive logic programming (Popper, Metagol, Aleph) | Learning symbols | Training data, Output | learner | emerging |
| `ilp-answer-set-learning` | Learning answer set programs (ILASP, FastLAS) | Learning symbols | Training data, Output | learner | research |
| `probabilistic-rule-structure-learning` | Structure learning for probabilistic logic programs | Learning symbols | Training data, Output | learner | research |
| `differentiable-rule-induction` | Differentiable rule induction (dILP, Neural LP, DRUM) | Learning symbols | Training data, Layers | learner | research |
| `kg-rule-mining` | Rule mining from a knowledge graph (AMIE, AnyBURL, ChatRule) | Learning symbols | Training data, Output | learner | established |
| `llm-rule-hypothesis-test` | LLM proposes rules, data tests them (Hypotheses-to-Theories) | Learning symbols | Training data, Context, Loop | learner | research |
| `theory-revision` | Theory revision (repairing an existing rule base from data) | Learning symbols | Training data, Output | learner | research |
| `symbolic-regression` | Symbolic regression (PySR, AI Feynman, LLM-SR) | Learning symbols | Training data, Output | learner | established |
| `sparse-dynamics-identification` | Sparse identification of nonlinear dynamics (SINDy) | Learning symbols | Training data, Output | learner | established |
| `kan-formula-extraction` | Formula extraction with Kolmogorov-Arnold networks (KAN) | Learning symbols | Training data, Layers | learner | research |
| `program-synthesis-examples` | Program synthesis from examples (PBE) | Learning symbols | Output, Training data, Loop | learner | established |
| `library-learning` | Library learning (DreamCoder, Stitch, LILO) | Learning symbols | Context, Training data, Loop | learner | research |
| `dsl-induction` | Domain-specific language induction | Learning symbols | Training data, Context, Output | learner | research |
| `rewrite-rule-inference` | Rewrite rule inference with e-graphs (Ruler) | Learning symbols | Training data, Output | learner | research |
| `grammar-induction` | Grammar induction | Learning symbols | Training data, Decoding, Output | learner | research |
| `automaton-extraction` | Automaton extraction from networks and agents | Learning symbols | Measuring, Output, Training data | learner | research |
| `surrogate-rule-extraction` | Global surrogate extraction (decision tree or rules from a black box) | Learning symbols | Measuring, Output | learner | established |
| `optimal-rule-lists-trees` | Sparse rule lists, rule sets and optimal trees (CORELS, GOSDT, RuleFit) | Learning symbols | Training data, Output | learner | established |
| `llm-knowledge-materialisation` | Writing out the model's own knowledge as a knowledge base | Learning symbols | Training data, Measuring | learner | research |
| `shape-dependency-discovery` | Discovery of data constraints (shapes and dependencies) | Learning symbols | Training data, Output | learner | established |
| `causal-graph-discovery` | Causal discovery | Learning symbols | Training data, Output | learner | emerging |
| `process-mining` | Process mining | Learning symbols | Training data, Output | learner | established |
| `class-expression-learning` | Concept learning in description logic (class expression learning) | Learning symbols | Training data, Output | learner | research |
| `formal-concept-analysis` | Formal concept analysis (FCA) | Learning symbols | Training data, Output | learner | research |
| `constraint-acquisition` | Constraint acquisition | Learning symbols | Training data, Output | learner | research |
| `action-model-learning` | Learning action models and predicates for planning | Learning symbols | Training data, Output, Loop | learner | research |
| `invariant-discovery` | Invariant discovery (programs and systems) | Learning symbols | Training data, Output | learner | emerging |
| `prototype-exemplar-learning` | Prototype and exemplar learning | Learning symbols | Layers, Hidden states, Output | learner | emerging |
| `association-rule-mining` | Association and sequence rule mining | Learning symbols | Training data, Context | learner | established |
| `temporal-specification-mining` | Temporal specification mining | Learning symbols | Training data, Output | learner | research |
| `reward-machine-learning` | Learning reward machines and reward programs | Learning symbols | Training goal, Training data | learner | research |
| `preference-principle-induction` | Principles from preferences (Inverse Constitutional AI) | Learning symbols | Training data, Training goal, Measuring | learner | research |
| `network-to-program-extraction` | Turning a trained network into a program (Transformer Programs, MIPS) | Learning symbols | Layers, Output | learner | research |
| `probabilistic-program-discovery` | Discovery of statistical models as probabilistic programs | Learning symbols | Training data, Loop, Output | learner | research |
| `event-schema-induction` | Event schema and script induction | Learning symbols | Training data, Context | learner | research |
| `scene-graph-from-image` | Scene graph generation (SGG) | The real world | Context | translator | emerging |
| `neural-symbolic-vqa` | Neural-symbolic visual question answering (NS-VQA) | The real world | Context, Loop | engine | research |
| `neuro-symbolic-concept-learning` | Neuro-symbolic concept learner (NS-CL) | The real world | Layers, Training goal | trainer | research |
| `diagram-parsing` | Diagram parsing into graphs | The real world | Context, Training data | translator | emerging |
| `engineering-drawing-digitization` | Engineering drawing digitization (P&ID to graph) | The real world | Context, Training data | translator | emerging |
| `parametric-cad-generation` | Parametric CAD generation with constraints | The real world | Loop, Output | translator | emerging |
| `shape-program-induction` | Shape program parsing (inverse graphics, CSGNet) | The real world | Context, Training data | learner | research |
| `three-d-scene-graph` | 3D scene graphs (ConceptGraphs, SayPlan) | The real world | Context, Loop | context-provider | emerging |
| `geographic-reasoning` | Geographic reasoning with a spatial database (GIS) | The real world | Context, Loop | translator | emerging |
| `time-series-symbolization` | Symbolic time series (SAX) | The real world | Context, Training data | translator | established |
| `signal-temporal-logic` | Signal temporal logic monitoring (STL) | The real world | Output, Measuring, Training goal | verifier | established |
| `neuro-symbolic-event-processing` | Neuro-symbolic complex event processing (CEP) | The real world | Context, Loop | engine | emerging |
| `model-based-fault-explanation` | Anomaly detection and fault explanation with a system model | The real world | Context, Output | engine | emerging |
| `simulator-in-the-loop` | Simulator or digital twin in the loop (Mind's Eye) | The real world | Context, Loop | engine | emerging |
| `physics-informed-network` | Physics-informed neural network (PINN) | The real world | Training goal, Context | trainer | established |
| `hard-physical-constraint-layer` | Hard physical constraint layer | The real world | Layers, Output | module | emerging |
| `energy-conserving-network` | Hamiltonian neural network (HNN) | The real world | Layers, Training goal | module | research |
| `differentiable-simulation` | Differentiable physics simulation | The real world | Loop, Training goal | engine | emerging |
| `document-layout-structure` | Document layout as structure (LayoutLM, Docling) | The real world | Context, Training data | translator | established |
| `chart-to-table` | Chart to table translation (DePlot) | The real world | Context | translator | emerging |
| `audio-events-to-symbols` | Audio events into symbols | The real world | Context | translator | emerging |
| `video-event-graph` | Video event graphs and causal video reasoning | The real world | Context | translator | research |
| `task-and-motion-planning` | Task and motion planning with an LLM (TAMP) | The real world | Loop | translator | emerging |
| `affordance-grounding` | Affordance grounding (SayCan) | The real world | Decoding, Loop | controller | research |
| `code-as-policies` | Code as policies | The real world | Loop | translator | emerging |
| `language-to-temporal-logic-missions` | Language to temporal logic missions (Lang2LTL) | The real world | Loop | translator | research |
| `programmatic-policies` | Programmatic policies (PIRL) | The real world | Output, Training data | learner | research |
| `safety-shield` | Safety shield for agents and learning (shielding) | The real world | Loop, Training goal | verifier | research |
| `visual-predicate-grounding` | Symbol grounding with learned predicates | The real world | Context, Training data | translator | research |
| `neuro-symbolic-world-model` | Neuro-symbolic world model (WorldCoder, VisualPredicator) | The real world | Loop | learner | research |
| `spreadsheet-reasoning` | Spreadsheet encoding and control (SpreadsheetLLM, SheetCopilot) | The real world | Context, Loop | translator | emerging |
| `system-instructions-and-templates` | System instructions and prompt templates | Universal methods | Context | context-provider | established |
| `few-shot-examples` | Few-shot examples (in-context learning) | Universal methods | Context | context-provider | established |
| `similarity-example-selection` | Example selection by similarity (kNN prompting) | Universal methods | Context | context-provider | established |
| `chain-of-thought` | Chain-of-thought prompting (CoT) | Universal methods | Context | context-provider | established |
| `self-consistency` | Self-consistency voting | Universal methods | Loop, Output | controller | established |
| `best-of-n-with-scorer` | Best of N with a scorer | Universal methods | Loop, Output | controller | established |
| `answer-ensemble` | Answer ensembles across models (LLM-Blender, Mixture-of-Agents) | Universal methods | Loop, Output | controller | emerging |
| `keyword-retrieval-bm25` | Keyword retrieval (BM25) | Universal methods | Context | context-provider | established |
| `dense-retrieval` | Dense retrieval (DPR) | Universal methods | Context | context-provider | established |
| `late-interaction-retrieval` | Late-interaction retrieval (ColBERT) | Universal methods | Context | context-provider | established |
| `hybrid-retrieval-rrf` | Hybrid retrieval with reciprocal rank fusion (RRF) | Universal methods | Context | context-provider | established |
| `reranking` | Reranking with a cross-encoder | Universal methods | Context | context-provider | established |
| `chunking-strategies` | Chunking strategies (fixed, structural, late, hierarchical) | Universal methods | Context, Training data | context-provider | established |
| `query-rewriting` | Query rewriting and hypothetical documents (HyDE) | Universal methods | Context, Loop | context-provider | established |
| `summarised-memory` | Long-context handling with summarised memory (MemGPT) | Universal methods | Context, Loop | context-provider | emerging |
| `context-compression` | Context compression (LLMLingua) | Universal methods | Context | context-provider | emerging |
| `semantic-answer-cache` | Semantic answer cache (GPTCache) | Universal methods | Loop, Output | controller | established |
| `prompt-optimisation` | Automatic prompt optimisation (APE, OPRO, DSPy) | Universal methods | Context, Loop | learner | established |
| `model-cascade` | Model cascade by confidence (FrugalGPT) | Universal methods | Loop | controller | emerging |
| `model-routing` | Model routing before the answer (RouteLLM) | Universal methods | Loop | controller | emerging |
| `soft-prompts` | Soft prompts and prefix tuning | Universal methods | Weights, Context | trainer | established |
| `llm-as-judge` | LLM as a judge | Universal methods | Measuring | measure | established |
| `pairwise-rating` | Pairwise comparison and rating (Bradley-Terry, Elo) | Universal methods | Measuring | measure | established |
| `matched-pair-scoring` | Matched-pair scoring (contrast sets) | Universal methods | Measuring | measure | established |
| `paired-significance-tests` | Paired significance tests and bootstrap intervals | Universal methods | Measuring | measure | established |
| `checklist-scoring` | Checklist scoring (CheckEval) | Universal methods | Measuring, Output | measure | emerging |
| `behavioural-test-suite` | Behavioural test suite (CheckList) | Universal methods | Measuring | measure | established |
| `near-duplicate-removal` | Data deduplication (exact, MinHash, embedding) | Universal methods | Training data | data-maker | established |
| `contamination-check` | Test contamination check (Min-K% Prob and overlap) | Universal methods | Measuring, Training data | measure | emerging |
| `synthetic-data-generation` | Synthetic data generation (Self-Instruct) | Universal methods | Training data | data-maker | established |
| `active-learning` | Active learning for labels | Universal methods | Training data | data-maker | established |
| `label-agreement` | Label agreement between people (Krippendorff's alpha) | Universal methods | Measuring, Training data | measure | established |
| `structured-tracing` | Structured logging and tracing | Universal methods | Measuring | measure | established |
| `ab-and-canary-release` | A/B test and canary release | Universal methods | Measuring | measure | established |
| `lora` | Low-Rank Adaptation (LoRA) | Optimizations | Weights, Training goal | trainer | established |
| `qlora` | Quantized LoRA (QLoRA) | Optimizations | Weights, Training goal | trainer | established |
| `dora` | Weight-Decomposed Low-Rank Adaptation (DoRA) | Optimizations | Weights, Training goal | trainer | established |
| `lora-initialisation` | LoRA scaling and initialisation (rsLoRA, PiSSA, LoftQ) | Optimizations | Weights | trainer | established |
| `ia3` | Learned activation scaling (IA3) | Optimizations | Hidden states, Weights | trainer | established |
| `bottleneck-adapters` | Bottleneck adapters | Optimizations | Layers | module | established |
| `adapter-fusion-routing` | Adapter fusion and routing | Optimizations | Layers, Weights, Loop | controller | emerging |
| `full-fine-tuning` | Full fine-tuning | Optimizations | Weights, Training goal | trainer | established |
| `layer-freezing` | Layer freezing and selective tuning | Optimizations | Weights, Training goal | trainer | established |
| `continued-pretraining` | Continued pretraining (domain-adaptive pretraining) | Optimizations | Weights, Training data | trainer | established |
| `instruction-tuning` | Instruction tuning (supervised fine-tuning, SFT) | Optimizations | Training data, Training goal, Weights | trainer | established |
| `model-distillation` | Distillation (answers, logits, hidden states) | Optimizations | Training goal, Training data, Weights | trainer | established |
| `preference-optimisation` | Preference training (DPO, KTO, ORPO) | Optimizations | Training goal, Training data, Weights | trainer | established |
| `rl-policy-training` | Reinforcement learning (PPO, GRPO) | Optimizations | Training goal, Weights, Loop | trainer | established |
| `context-window-extension` | Long-context extension (Position Interpolation, YaRN, LongRoPE) | Optimizations | Layers, Weights | model-operation | established |
| `vocabulary-extension` | Vocabulary extension and embedding resize | Optimizations | Layers, Weights, Training data | model-operation | established |
| `multi-token-prediction` | Multi-token prediction heads (MTP) | Optimizations | Layers, Training goal | module | established |
| `training-data-selection` | Data selection, mixing and curriculum | Optimizations | Training data | data-maker | established |
| `memory-saving-training` | Memory-saving training (gradient checkpointing, GaLore, 8-bit optimisers) | Optimizations | Training goal, Weights | trainer | established |
| `distributed-training` | Distributed training (sharded data, pipeline and tensor parallel) | Optimizations | Weights | runtime | established |
| `layer-importance` | Importance measurement (layers, heads, channels, experts) | Optimizations | Measuring, Hidden states | measure | established |
| `channel-pruning` | Channel pruning (structured width pruning) | Optimizations | Weights, Layers | model-operation | established |
| `head-pruning` | Attention head pruning | Optimizations | Weights, Layers | model-operation | emerging |
| `layer-pruning` | Layer pruning (depth pruning) | Optimizations | Weights, Layers | model-operation | established |
| `expert-pruning` | Expert pruning in mixture-of-experts models | Optimizations | Weights, Layers | model-operation | emerging |
| `unstructured-sparsity` | Unstructured sparsity (SparseGPT, Wanda) | Optimizations | Weights | model-operation | established |
| `nm-sparsity` | N:M structured sparsity | Optimizations | Weights | model-operation | emerging |
| `layer-reorder-duplicate` | Layer reordering, repetition and parallel layers | Optimizations | Layers | model-operation | research |
| `block-expansion` | Block expansion and depth growth (LLaMA Pro, depth up-scaling) | Optimizations | Layers, Weights | trainer | emerging |
| `low-rank-factorisation` | Low-rank factorisation (SVD, ASVD, SVD-LLM) | Optimizations | Weights, Layers | model-operation | emerging |
| `weight-sharing` | Weight sharing (tied embeddings, shared layers) | Optimizations | Layers, Weights | module | established |
| `shared-kv-attention` | Multi-query, grouped-query and latent attention (MQA, GQA, MLA) | Optimizations | Layers, Weights | module | established |
| `subquadratic-attention` | Sliding-window, sparse and linear attention | Optimizations | Layers | module | established |
| `model-stitching` | Model stitching | Optimizations | Layers, Hidden states | module | research |
| `net2net-growth` | Net2Net growth (function-preserving widening and deepening) | Optimizations | Layers, Weights | model-operation | research |
| `weight-averaging` | Weight averaging and model soups | Optimizations | Weights | model-operation | established |
| `slerp-merge` | Spherical interpolation merge (SLERP) | Optimizations | Weights | model-operation | established |
| `task-arithmetic` | Task arithmetic | Optimizations | Weights | model-operation | established |
| `ties-merging` | TIES merging | Optimizations | Weights | model-operation | established |
| `dare-merging` | DARE (drop and rescale) | Optimizations | Weights | model-operation | established |
| `evolutionary-merge` | Evolutionary model merging | Optimizations | Weights, Layers, Loop | controller | emerging |
| `layer-stack-merge` | Layer stacking from several models (passthrough merge, frankenmerge) | Optimizations | Layers, Weights | model-operation | emerging |
| `moe-from-models` | Mixture of experts from finished models (Branch-Train-MiX, sparse upcycling) | Optimizations | Layers, Weights | model-operation | emerging |
| `expert-merging` | Expert merging in mixture-of-experts models | Optimizations | Weights, Layers | model-operation | research |
| `permutation-alignment` | Permutation alignment (Git Re-Basin) | Optimizations | Weights | model-operation | research |
| `tokenizer-transplant` | Token alignment between vocabularies (tokenizer transplantation) | Optimizations | Weights, Layers | model-operation | emerging |
| `weight-quantisation` | Post-training weight quantisation (GPTQ, AWQ) | Optimizations | Weights | model-operation | established |
| `activation-quantisation` | Weight and activation quantisation (SmoothQuant, LLM.int8()) | Optimizations | Weights, Hidden states | model-operation | established |
| `rotation-quantisation` | Rotation before quantisation (QuaRot, SpinQuant) | Optimizations | Weights, Hidden states, Layers | model-operation | emerging |
| `quantisation-aware-training` | Quantisation-aware training (QAT) | Optimizations | Training goal, Weights | trainer | established |
| `mixed-precision-allocation` | Mixed precision per layer | Optimizations | Weights | model-operation | established |
| `gguf-k-quants` | GGUF k-quants with importance matrix | Optimizations | Weights | model-operation | established |
| `codebook-quantisation` | Codebook quantisation (AQLM, QuIP#) | Optimizations | Weights | model-operation | emerging |
| `low-bit-float-formats` | Low-bit floating point (FP8, FP4, microscaling) | Optimizations | Weights, Hidden states | model-operation | established |
| `kv-cache-quantisation` | Key-value cache quantisation (KIVI, KVQuant) | Optimizations | Hidden states | runtime | established |
| `ternary-binary-models` | Binary and ternary models (BitNet) | Optimizations | Layers, Weights, Training goal | module | emerging |
| `speculative-decoding` | Speculative decoding with a draft model or prompt lookup | Optimizations | Decoding | runtime | established |
| `trained-draft-heads` | Trained draft heads (Medusa, EAGLE) | Optimizations | Layers, Decoding | trainer | established |
| `continuous-batching` | Continuous batching and chunked prefill | Optimizations | Loop | runtime | established |
| `paged-attention` | Paged attention | Optimizations | Hidden states | runtime | established |
| `prefix-caching` | Prefix caching | Optimizations | Hidden states | runtime | established |
| `flash-attention` | FlashAttention (memory-aware exact attention) | Optimizations | Layers | runtime | established |
| `graph-compilation` | Graph compilation and operator fusion | Optimizations | Layers | runtime | established |
| `kv-cache-eviction` | Key-value cache eviction and compression (H2O, StreamingLLM, SnapKV) | Optimizations | Hidden states | runtime | emerging |
| `early-exit` | Early exit and layer skipping | Optimizations | Layers, Decoding, Training goal | module | emerging |
| `token-pruning` | Token pruning inside the model | Optimizations | Hidden states | activation-hook | research |
| `offloading-placement` | Offloading and memory-aware placement | Optimizations | Weights, Hidden states | runtime | established |
| `prefill-decode-disaggregation` | Prefill and decode disaggregation | Optimizations | Loop | runtime | established |
| `multi-lora-serving` | Multi-LoRA serving | Optimizations | Weights, Loop | runtime | established |
| `safetensors-model-card` | Safetensors checkpoint with model card | Optimizations | Weights | packager | established |
| `gguf-package` | GGUF single-file package | Optimizations | Weights | packager | established |
| `onnx-export` | ONNX export | Optimizations | Layers, Weights | packager | established |
| `server-engine-build` | Vendor-optimised server engine (TensorRT-LLM) | Optimizations | Weights, Layers | packager | established |
| `edge-engine-build` | On-device engines (OpenVINO, Core ML, ExecuTorch) | Optimizations | Weights, Layers | packager | established |
| `container-openai-api` | Container with OpenAI-compatible server | Optimizations | Loop | packager | established |
| `custom-model-code` | Custom model code package | Optimizations | Layers | packager | established |
| `signed-release` | Signed release with parts list (model signing, ML-BOM) | Optimizations | Weights | packager | emerging |
| `reproducible-build` | Reproducible build of a model | Optimizations | Measuring | packager | emerging |
| `molecule-string-grammars` | Molecule and material string grammars (SELFIES) | The real world | Decoding, Training data, Output | decoder | established |
| `biomedical-ontology-pathways` | Biomedical ontologies and pathway databases | Knowledge | Context, Training data, Output | context-provider | established |
| `automated-red-teaming` | Automated red-team testing | Universal methods | Measuring, Training data | measure | established |
