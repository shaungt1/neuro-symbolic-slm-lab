"""The six techniques from docs/Applied-Neurosymbolic-Techniques.md, plus two safeguards."""

from . import Technique, register


@register
class SemanticParsing(Technique):
    id, name, order = "semantic_parsing", "Semantic parsing", 10
    summary = "Defines each request field so wording becomes precise criteria."

    def prompt(self, case):
        return case.vocabulary_text()


@register
class KnowledgeGraph(Technique):
    id, name, order = "knowledge_graph", "Knowledge graph and ontology", 20
    summary = "Sends the same records as typed graph links instead of flat rows."

    def facts(self, case):
        return case.graph_lines()

    def prompt(self, case):
        return case.ontology_text()


@register
class MultiHop(Technique):
    id, name, order = "multi_hop", "Multi-hop reasoning", 30
    summary = "Asks for one continuous path and the records that prove it."

    def prompt(self, case):
        return case.path_text()


@register
class Rules(Technique):
    id, name, order = "rules", "Symbolic rule reasoning", 40
    summary = "Spells out the policy as an ordered decision procedure."

    def prompt(self, case):
        return case.rules_text()


@register
class Verification(Technique):
    id, name, order = "verification", "Symbolic verification", 60
    stage = "verification"
    summary = "Independent code checks the finished answer. The answer is never edited."

    def after(self, case, prediction):
        return dict(checks=case.verify(prediction))


@register
class SymbolicExecutor(Technique):
    id, name, order = "symbolic_executor", "Symbolic executor", 70
    stage = "verification"
    summary = "Code decides from the model's parsed criteria. Scored apart from the model."

    def after(self, case, prediction):
        return dict(assisted=case.execute(prediction) if prediction else None)


@register
class ConstrainedOutput(Technique):
    id, name, order = "constrained_output", "Constrained output", 50
    stage, runtime = "generation", "gguf"
    summary = "Allows only valid answers that cite records in the case. Requires a GGUF model."


@register
class Counterfactual(Technique):
    id, name, order = "counterfactual", "Counterfactual pairs", 80
    stage = "evaluation"
    summary = "Benchmarks score matched pairs together, so one lucky answer earns nothing."
