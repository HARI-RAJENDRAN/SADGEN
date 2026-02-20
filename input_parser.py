"""
Input Parser
Extracts structured context from a free-text architecture description.
"""

import re
from models import ArchitectureInput


class InputParser:
    def parse(self, input_data: ArchitectureInput) -> dict:
        """
        Returns an enriched context dict combining explicit inputs
        with inferred values from the description text.
        """
        desc = input_data.description.lower()

        # Expected users — from explicit field or inferred from text
        expected_users = input_data.expected_users
        if not expected_users:
            expected_users = self._extract_users(desc)

        # Real-time — explicit or inferred
        real_time = input_data.real_time
        if real_time is None:
            real_time = any(kw in desc for kw in [
                "real-time", "realtime", "live", "websocket", "chat", "streaming",
                "notification", "instant", "pubsub"
            ])

        # High availability — explicit or inferred
        high_availability = input_data.high_availability
        if high_availability is None:
            high_availability = any(kw in desc for kw in [
                "high availability", "ha ", "99.9", "99.99", "zero downtime",
                "always on", "fault tolerant", "resilient"
            ])

        # Global users — explicit or inferred
        global_users = input_data.global_users
        if global_users is None:
            global_users = any(kw in desc for kw in [
                "global", "worldwide", "multi-region", "international", "multi region",
                "across countries", "across regions"
            ])

        # Architecture style — explicit or inferred
        architecture_style = input_data.architecture_style
        if not architecture_style:
            if "microservice" in desc:
                architecture_style = "microservices"
            elif "serverless" in desc or "lambda" in desc:
                architecture_style = "serverless"
            elif "monolith" in desc:
                architecture_style = "monolith"
            elif "event-driven" in desc or "event driven" in desc:
                architecture_style = "event-driven"
            else:
                architecture_style = "unspecified"

        return {
            "description": input_data.description,
            "expected_users": expected_users,
            "real_time": real_time,
            "high_availability": high_availability,
            "global_users": global_users,
            "architecture_style": architecture_style,
            "budget": input_data.budget,
        }

    def _extract_users(self, desc: str) -> int:
        """Extract user count from description text."""
        # Match patterns like "500,000 users", "1M users", "10k users"
        patterns = [
            (r"(\d+(?:,\d{3})*)\s*(?:million|m)\s*users?", lambda m: int(m.replace(",", "")) * 1_000_000),
            (r"(\d+(?:,\d{3})*)\s*k\s*users?", lambda m: int(m.replace(",", "")) * 1_000),
            (r"(\d+(?:,\d{3})*)\s*users?", lambda m: int(m.replace(",", ""))),
        ]
        for pattern, converter in patterns:
            match = re.search(pattern, desc)
            if match:
                try:
                    return converter(match.group(1))
                except:
                    pass
        return 0

    def build_summary(self, ctx: dict) -> str:
        parts = []
        if ctx["expected_users"]:
            parts.append(f"{ctx['expected_users']:,} expected users")
        if ctx["architecture_style"] != "unspecified":
            parts.append(f"{ctx['architecture_style']} architecture")
        if ctx["real_time"]:
            parts.append("real-time requirements")
        if ctx["high_availability"]:
            parts.append("high availability required")
        if ctx["global_users"]:
            parts.append("global user base")
        return "; ".join(parts) if parts else "General architecture review"
