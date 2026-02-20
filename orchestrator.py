"""
Validation Orchestrator
Combines all layers: InputParser → RuleEngine → QualityScorer → LLM Reasoner → Report
"""

from models import ArchitectureInput, ValidationReport, CheckStatus
from input_parser import InputParser
from rule_engine import RuleEngine
from quality_scorer import QualityScorer
from llm_reasoner import OllamaReasoner


class ValidationOrchestrator:
    def __init__(self):
        self.parser = InputParser()
        self.rules = RuleEngine()
        self.scorer = QualityScorer()
        self.reasoner = OllamaReasoner()

    async def validate(self, input_data: ArchitectureInput) -> ValidationReport:
        # Step 1: Parse input
        ctx = self.parser.parse(input_data)
        summary = self.parser.build_summary(ctx)

        # Step 2: Run rule-based checks
        checks = self.rules.run(input_data.description, ctx)
        # Filter out None results
        checks = [c for c in checks if c is not None]

        # Step 3: Score quality attributes
        quality_scores = self.scorer.score(checks, ctx)

        # Step 4: AI reasoning (with fallback)
        ai_analysis, recommendations = await self.reasoner.analyze(
            input_data.description, checks, ctx
        )

        # Step 5: Determine overall verdict
        failed = [c for c in checks if c.status == CheckStatus.FAIL]
        warned = [c for c in checks if c.status == CheckStatus.WARN]
        passed = [c for c in checks if c.status == CheckStatus.PASS]

        if len(failed) >= 3 or quality_scores.overall < 4.0:
            verdict = "CRITICAL_ISSUES"
        elif len(failed) >= 1 or len(warned) >= 3:
            verdict = "NEEDS_WORK"
        else:
            verdict = "APPROVED"

        return ValidationReport(
            input_summary=summary,
            checks=checks,
            quality_scores=quality_scores,
            verdict=verdict,
            ai_analysis=ai_analysis,
            recommendations=recommendations,
            total_checks=len(checks),
            passed=len(passed),
            failed=len(failed),
            warnings=len(warned),
        )
