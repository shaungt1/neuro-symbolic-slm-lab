## **Main categories**

| Category                                | What belongs under it                                                                                                                                                       |
| --------------------------------------- | --------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **Implementation approaches**           | Neuro-symbolic AI, neural learning, knowledge augmentation, memory augmentation, multimodal augmentation, agentic AI and other approaches to extending intelligence.        |
| **Capabilities**                        | Abilities the model should possess, such as semantic parsing, contextual understanding, logical reasoning, entity extraction and task planning.                             |
| **Application methods**                 | Techniques used to introduce or improve capabilities, such as fine-tuning, LoRA, knowledge distillation, continued pretraining, reinforcement learning and neural steering. |
| **Model modification and optimization** | Techniques that alter model weights, architecture or resource requirements, such as model editing, pruning, quantization and compression.                                   |
| **Supporting data and resources**       | Training datasets, knowledge graphs, ontologies, documents, logical rules, preference datasets and calibration data.                                                        |
| **External computational components**   | Logic solvers, rule engines, reasoning engines, memory stores, calculators, verification engines and executable tools.                                                      |
| **Integration locations**               | Where a method operates: training objectives, model weights, neural layers, hidden states, input context, decoding or external processing.                                  |
| **Configuration and parameters**        | Method-specific settings, hyperparameters, input/output definitions, constraints and execution settings.                                                                    |
| **Evaluation and validation**           | Test datasets, baseline comparisons, capability accuracy, reasoning correctness, memory consumption and inference performance.                           

**Yes.** These are the broader augmentation categories we were discussing. They are not all mutually exclusive alternatives to neuro-symbolic AI, but they can represent distinct families of capabilities.

| Augmentation category           | Example capabilities                                                                                                |
| ------------------------------- | ------------------------------------------------------------------------------------------------------------------- |
| **Neuro-symbolic AI**           | Symbolic semantic parsing, logical reasoning, knowledge graph reasoning, rule-based inference, multi-hop reasoning. |
| **Knowledge augmentation**      | Factual recall, domain-specific knowledge, entity linking, knowledge acquisition.                                   |
| **Memory augmentation**         | Information retention, historical recall, persistent memory, long-context understanding.                            |
| **Multimodal augmentation**     | Image understanding, audio recognition, video interpretation.                                                       |
| **Computational augmentation**  | Mathematical computation, algorithm execution, program synthesis.                                                   |
| **Agentic augmentation**        | Task planning, tool selection, task decomposition, adaptive decision-making.                                        |
| **Inference-time augmentation** | Multi-step problem-solving, solution exploration, iterative refinement.                                             |
| **Neural adaptation**           | Task specialization, classification, language translation, behavioral adaptation.                                   |
| **Neural steering**             | Behavioral control, response control, activation manipulation.                                                      |
| **Metacognitive augmentation**  | Uncertainty estimation, error detection, self-evaluation, abstention.                                               |

You can use application methods such as prompting, supervised fine-tuning, LoRA, distillation and architectural modifications to implement or improve these capabilities, **where technically applicable**.

Multi-hop reasoning, for example, can be implemented through neuro-symbolic AI using explicit logical relationships, or through purely neural learning using examples of multi-step reasoning. It is not exclusively neuro-symbolic.                   |

For an application designed to extend and customize LLM capabilities, I would prioritize the ten augmentation categories as follows.
Priority	Augmentation category	Why
High	Neural adaptation	Fundamental to training, specialization and modifying model behavior.
High	Knowledge augmentation	Widely applicable to domain-specific knowledge and factual accuracy.
High	Inference-time augmentation	Enables improved reasoning and generation without retraining.
High	Neuro-symbolic AI	Particularly valuable for your focus on formal reasoning, structured knowledge and reliable decisions.
High	Agentic augmentation	Increasingly used for planning, tool selection and task execution.
Medium	Computational augmentation	Extends mathematical, algorithmic and computational abilities.
Medium	Memory augmentation	Supports persistent context, information retention and recall.
Medium	Multimodal augmentation	Extends models beyond text into vision, audio and other modalities.
Medium	Metacognitive augmentation	Improves uncertainty estimation, error detection and self-evaluation.
Specialized	Neural steering	Provides more specialized control over internal model behavior.
What industry usage demonstrates
A 2026 AI engineering survey reported the following techniques for adapting model behavior:
Prompting

80%

Tool-use tuning

59%

Knowledge retrieval (RAG)

49%

Fine-tuning

26%

Reinforcement learning

22%

Source: 2026 AI Engineering Survey. Notion

These figures measure method adoption, not adoption of all ten augmentation categories. The priority assignments above are my engineering assessment for your model customization application, not a statistically established industry ranking.

You need a universal configuration structure that distinguishes:
- What you want the model to accomplish.
- How you intend to introduce that capability.
- What data, knowledge, and computational resources it requires.
- Where it operates within or around the model.
- How it will be executed and independently measured.
1. Main configuration categories
These are the foundational categories I would use to organize every capability.
Category	Definition
Capability	The actual skill, behavior, or functionality being introduced or improved, such as semantic parsing, mathematical reasoning, or entity extraction.
Augmentation family	The broader area of intelligence or functionality being extended, such as neuro-symbolic AI, memory augmentation, or multimodal augmentation.
Implementation approach	Whether the functionality is implemented using neural learning, symbolic computation, external algorithms, or a combination of them.
Application method	The technical mechanism that introduces the functionality, such as fine-tuning, LoRA, model editing, constrained decoding, or graph traversal.
Supporting resources	The datasets, knowledge graphs, ontologies, rules, documents, models, and other resources consumed by the implementation.
Execution provider	The actual library, algorithm, service, tool, or custom script that performs the operation.
Integration location	The point at which the capability interacts with the model, its training process, or its surrounding system.
Evaluation	The tests, metrics, reference answers, and acceptance criteria needed to establish whether the capability works.
These should be independently configurable properties, not one rigid hierarchy.

For example, semantic parsing can use neuro-symbolic AI as its augmentation family, hybrid intelligence as its implementation approach, supervised learning as its training objective, and LoRA as its parameter adaptation method.
2. Augmentation families
These are the high-level categories from your previous conversation, extended to include architectural augmentation and model optimization.
Family	What belongs in it
Neuro-symbolic AI	Semantic parsing, knowledge graph reasoning, logical inference, symbolic verification, constraint reasoning, counterfactual reasoning.
Knowledge augmentation	Knowledge retrieval, domain knowledge acquisition, knowledge embeddings, retrieval-augmented generation (RAG).
Memory augmentation	Conversation memory, persistent memory, trainable memory, contextual retention.
Multimodal augmentation	Image, audio, video and other non-text processing, modality encoders and fusion.
Computational augmentation	Mathematical computation, code execution, function calling, external algorithms.
Agentic augmentation	Intent routing, tool selection, planning, task decomposition, execution and feedback loops.
Inference-time augmentation	Majority voting, search, iterative refinement, constrained generation, reranking.
Neural adaptation	Learned task specialization, knowledge distillation, behavior adaptation and domain-specific learning.
Neural steering	Activation manipulation, representation engineering and token-score manipulation.
Metacognitive augmentation	Uncertainty estimation, self-evaluation, error detection, calibration and abstention.
Architectural augmentation	Additional neural layers, classification heads, trainable memory modules and other computational components.
Model optimization	Quantization, pruning, compression, layer reduction, model merging and inference optimization.
A capability can belong to multiple families. These are organizational categories for your application, not mutually exclusive scientific classifications.

Model optimization should remain connected to your existing Pipelines section, rather than being duplicated as a separate capability implementation system.

The paper confirms an important distinction: the six responsibilities share one supervised LoRA adapter per model, while the graph, policy rules, and verifier remain separate resources. I’ll preserve that distinction so the lab can measure learned improvements independently from external assistance.