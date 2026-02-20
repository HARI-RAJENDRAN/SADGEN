"""
AI Reasoning Layer — Ollama Integration
Uses a local Ollama model to provide deep architectural analysis.
Falls back gracefully if Ollama is not running.
"""

import httpx
import json
from typing import List
from models import ValidationCheck, CheckStatus


OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama2"  # Change to mistral, phi3, etc. based on what's installed


class OllamaReasoner:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model

    async def analyze(self, description: str, checks: List[ValidationCheck], ctx: dict) -> tuple[str, List[str]]:
        """
        Returns (ai_analysis_text, recommendations_list)
        Falls back to rule-based summary if Ollama is unavailable.
        """
        try:
            result = await self._call_ollama(description, checks, ctx)
            return result
        except Exception as e:
            return self._fallback_analysis(checks, ctx), self._fallback_recommendations(checks)

    async def _call_ollama(self, description: str, checks: List[ValidationCheck], ctx: dict) -> tuple[str, List[str]]:
        failed = [c for c in checks if c.status == CheckStatus.FAIL]
        warned = [c for c in checks if c.status == CheckStatus.WARN]
        passed = [c for c in checks if c.status == CheckStatus.PASS]

        checks_summary = "\n".join([
            f"- [{c.status.value}] {c.rule}: {c.detail}"
            for c in checks
        ])

        prompt = f"""You are an expert software architect. Analyze this architecture and provide concise, actionable feedback.

ARCHITECTURE DESCRIPTION:
{description}

CONTEXT:
- Expected users: {ctx.get('expected_users', 'not specified')}
- Architecture style: {ctx.get('architecture_style', 'not specified')}
- Real-time: {ctx.get('real_time', False)}
- High availability: {ctx.get('high_availability', False)}
- Global users: {ctx.get('global_users', False)}

VALIDATION RESULTS:
{checks_summary}

Provide:
1. A brief overall analysis (2-3 sentences) of the architecture's strengths and weaknesses.
2. The 3 most critical improvements needed, ordered by priority.

Format your response as JSON:
{{
  "analysis": "Your analysis here...",
  "recommendations": ["First recommendation", "Second recommendation", "Third recommendation"]
}}

Respond with ONLY the JSON, no extra text."""

        async with httpx.AsyncClient(timeout=60.0) as client:
            response = await client.post(OLLAMA_URL, json={
                "model": self.model,
                "prompt": prompt,
                "stream": False
            })
            response.raise_for_status()
            data = response.json()
            raw = data.get("response", "")

            # Parse JSON from response
            parsed = json.loads(raw.strip())
            analysis = parsed.get("analysis", "")
            recommendations = parsed.get("recommendations", [])
            return analysis, recommendations

    def _fallback_analysis(self, checks: List[ValidationCheck], ctx: dict) -> str:
        failed = [c for c in checks if c.status == CheckStatus.FAIL]
        warned = [c for c in checks if c.status == CheckStatus.WARN]
        passed = [c for c in checks if c.status == CheckStatus.PASS]

        if len(failed) == 0 and len(warned) <= 1:
            return (f"This architecture appears well-structured with {len(passed)} checks passing. "
                    "Minor improvements may still be beneficial. "
                    "Note: Ollama AI is not running — this is a rule-based analysis only.")
        elif len(failed) >= 3:
            return (f"This architecture has {len(failed)} critical failures that must be addressed before production. "
                    f"There are also {len(warned)} warnings. "
                    "Significant redesign is recommended. "
                    "Note: Ollama AI is not running — this is a rule-based analysis only.")
        else:
            return (f"This architecture has {len(failed)} critical issues and {len(warned)} warnings. "
                    f"{len(passed)} checks passed. "
                    "Address the failed checks before deploying to production. "
                    "Note: Ollama AI is not running — this is a rule-based analysis only.")

    def _fallback_recommendations(self, checks: List[ValidationCheck]) -> List[str]:
        recommendations = []
        for check in checks:
            if check.status in (CheckStatus.FAIL, CheckStatus.WARN) and check.suggestion:
                recommendations.append(check.suggestion)
        return recommendations[:5]  # Top 5
