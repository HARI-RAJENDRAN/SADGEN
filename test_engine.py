"""
Quick test script — runs validation directly without starting the server.
Usage: python test_engine.py
"""

import asyncio
import json
import sys
import os

sys.path.insert(0, os.path.dirname(__file__))

from models import ArchitectureInput
from orchestrator import ValidationOrchestrator


async def test(label: str, input_data: dict):
    print(f"\n{'='*60}")
    print(f"TEST: {label}")
    print('='*60)

    arch = ArchitectureInput(**input_data)
    orchestrator = ValidationOrchestrator()
    report = await orchestrator.validate(arch)

    print(f"\n📋 INPUT SUMMARY:  {report.input_summary}")
    print(f"🏁 VERDICT:        {report.verdict}")
    print(f"📊 OVERALL SCORE:  {report.quality_scores.overall}/10")
    print(f"✅ Passed: {report.passed}  ❌ Failed: {report.failed}  ⚠️  Warnings: {report.warnings}")

    print("\n── QUALITY SCORES ──────────────────────────────")
    qs = report.quality_scores
    print(f"  Scalability:      {qs.scalability}/10")
    print(f"  Reliability:      {qs.reliability}/10")
    print(f"  Security:         {qs.security}/10")
    print(f"  Cost Efficiency:  {qs.cost_efficiency}/10")
    print(f"  Maintainability:  {qs.maintainability}/10")

    print("\n── VALIDATION CHECKS ───────────────────────────")
    for check in report.checks:
        icon = {"PASS": "✅", "FAIL": "❌", "WARN": "⚠️ ", "INFO": "ℹ️ "}.get(check.status.value, "?")
        print(f"  {icon} [{check.rule}]")
        print(f"      {check.detail}")
        if check.suggestion:
            print(f"      💡 {check.suggestion}")

    print("\n── AI ANALYSIS ─────────────────────────────────")
    print(f"  {report.ai_analysis}")

    if report.recommendations:
        print("\n── RECOMMENDATIONS ─────────────────────────────")
        for i, rec in enumerate(report.recommendations, 1):
            print(f"  {i}. {rec}")


async def main():
    # Test 1 — Bad architecture
    await test("BAD ARCHITECTURE (Real-time app, wrong choices)", {
        "description": "We are building a real-time messaging app for 500,000 users. We use HTTP polling for message delivery, a single MySQL instance for storage, no load balancer, and deploy everything on one server.",
        "expected_users": 500000,
        "real_time": True,
        "high_availability": True,
        "architecture_style": "monolith"
    })

    # Test 2 — Good architecture
    await test("GOOD ARCHITECTURE (Microservices e-commerce)", {
        "description": "We are building a microservices-based e-commerce platform for 100,000 users with an API gateway, Redis caching, PostgreSQL with read replicas, Nginx load balancer, Kafka for async messaging, JWT authentication, HTTPS/TLS, and monitoring via Prometheus and Grafana. Services are containerized with Docker and deployed on Kubernetes across multiple availability zones with automated backups.",
        "expected_users": 100000,
        "real_time": False,
        "high_availability": True,
        "global_users": False,
        "architecture_style": "microservices"
    })

    # Test 3 — Over-engineered
    await test("OVER-ENGINEERED (Microservices for tiny app)", {
        "description": "We are building a personal blog with microservices architecture, API gateway, and Kafka message queue for 50 users.",
        "expected_users": 50,
        "real_time": False,
        "architecture_style": "microservices"
    })

    # Test 4 — Serverless real-time conflict
    await test("CONFLICT (Serverless + real-time)", {
        "description": "We are building a live stock trading platform using AWS Lambda serverless functions for all backend logic with real-time price updates for 10,000 users.",
        "expected_users": 10000,
        "real_time": True,
        "architecture_style": "serverless"
    })


if __name__ == "__main__":
    asyncio.run(main())
