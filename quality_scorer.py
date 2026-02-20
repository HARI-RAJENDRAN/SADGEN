"""
Quality Attribute Scorer
Scores the architecture across 5 dimensions: 0-10 each.
Based on the validation check results and context.
"""

from typing import List
from models import ValidationCheck, CheckStatus, QualityScore


class QualityScorer:
    def score(self, checks: List[ValidationCheck], ctx: dict) -> QualityScore:
        desc = ctx.get("description", "").lower()
        users = ctx.get("expected_users", 0) or 0

        scalability = self._score_scalability(checks, ctx, desc, users)
        reliability = self._score_reliability(checks, ctx, desc)
        security = self._score_security(checks, desc)
        cost = self._score_cost(checks, ctx, desc)
        maintainability = self._score_maintainability(checks, ctx, desc)

        overall = round((scalability + reliability + security + cost + maintainability) / 5, 1)

        return QualityScore(
            scalability=scalability,
            reliability=reliability,
            security=security,
            cost_efficiency=cost,
            maintainability=maintainability,
            overall=overall
        )

    def _count_failures(self, checks: List[ValidationCheck], keywords: list) -> int:
        count = 0
        for check in checks:
            if check.status == CheckStatus.FAIL and any(kw.lower() in check.rule.lower() for kw in keywords):
                count += 1
        return count

    def _score_scalability(self, checks, ctx, desc, users) -> float:
        score = 8.0
        # Deductions
        if users >= 10000 and not any(kw in desc for kw in ["load balancer", "nginx", "alb", "elb"]):
            score -= 3.0
        if users >= 50000 and not any(kw in desc for kw in ["cache", "redis", "memcached"]):
            score -= 2.0
        if any(kw in desc for kw in ["single server", "one server", "1 server"]):
            score -= 2.5
        if any(kw in desc for kw in ["horizontal scal", "auto scal", "kubernetes", "k8s"]):
            score += 1.0
        if any(kw in desc for kw in ["sharding", "partition", "distributed"]):
            score += 0.5
        return max(0.0, min(10.0, round(score, 1)))

    def _score_reliability(self, checks, ctx, desc) -> float:
        score = 8.0
        ha = ctx.get("high_availability", False)
        if ha and any(kw in desc for kw in ["single server", "one server"]):
            score -= 3.5
        if not any(kw in desc for kw in ["monitor", "alert", "prometheus", "grafana", "datadog"]):
            score -= 1.5
        if not any(kw in desc for kw in ["backup", "snapshot", "disaster recovery"]):
            score -= 1.0
        if any(kw in desc for kw in ["circuit breaker", "retry", "bulkhead", "failover"]):
            score += 1.0
        if any(kw in desc for kw in ["replica", "replication", "multi-az", "cluster"]):
            score += 0.5
        return max(0.0, min(10.0, round(score, 1)))

    def _score_security(self, checks, desc) -> float:
        score = 6.0
        if any(kw in desc for kw in ["auth", "jwt", "oauth"]):
            score += 1.5
        if any(kw in desc for kw in ["https", "tls", "ssl"]):
            score += 1.0
        if any(kw in desc for kw in ["rbac", "authorization", "permission"]):
            score += 0.5
        if any(kw in desc for kw in ["firewall", "waf", "ddos"]):
            score += 0.5
        if any(kw in desc for kw in ["encryption", "encrypt"]):
            score += 0.5
        return max(0.0, min(10.0, round(score, 1)))

    def _score_cost(self, checks, ctx, desc) -> float:
        score = 7.0
        budget = (ctx.get("budget") or "").lower()
        style = (ctx.get("architecture_style") or "").lower()
        users = ctx.get("expected_users", 0) or 0

        if style == "microservices" and users < 1000:
            score -= 2.0  # Over-engineered for scale
        if any(kw in desc for kw in ["serverless", "lambda", "cloud functions"]):
            score += 1.0  # Cost efficient at low scale
        if any(kw in desc for kw in ["auto scal", "spot instance", "reserved instance"]):
            score += 0.5
        if budget == "low" and any(kw in desc for kw in ["kubernetes", "k8s", "multi-region"]):
            score -= 1.5  # Expensive stack on low budget
        return max(0.0, min(10.0, round(score, 1)))

    def _score_maintainability(self, checks, ctx, desc) -> float:
        score = 7.0
        style = (ctx.get("architecture_style") or "").lower()

        if style == "microservices":
            score += 0.5  # Better separation
        if style == "monolith":
            score -= 0.5  # Harder to maintain at scale
        if any(kw in desc for kw in ["docker", "container", "kubernetes"]):
            score += 0.5  # Consistent environments
        if any(kw in desc for kw in ["ci/cd", "pipeline", "github actions", "jenkins"]):
            score += 0.5
        if any(kw in desc for kw in ["test", "unit test", "integration test"]):
            score += 0.5
        if any(kw in desc for kw in ["documentation", "swagger", "openapi"]):
            score += 0.5
        return max(0.0, min(10.0, round(score, 1)))
