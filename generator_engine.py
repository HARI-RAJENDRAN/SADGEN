"""
Architecture Generator Engine
Takes an app idea + constraints → produces a full architecture.
Uses Ollama LLM for app-specific reasoning, with rule-based fallback.
"""

import httpx
import json
from generator_models import GeneratorInput, GeneratedArchitecture, TechChoice, ADR
from knowledge_base import (
    select_style, detect_domain_patterns, build_mermaid, build_adrs,
    DATABASE_RULES, BACKEND_RULES, FRONTEND_RULES, MESSAGING_RULES,
    INFRA_RULES, AUTH_RULES, GATEWAY_RULES
)

OLLAMA_URL = "http://localhost:11434/api/generate"
DEFAULT_MODEL = "llama2"


class ArchitectureGenerator:
    def __init__(self, model: str = DEFAULT_MODEL):
        self.model = model

    async def generate(self, input_data: GeneratorInput) -> GeneratedArchitecture:
        """Main entry point — generate architecture from idea."""

        # Step 1: Extract structured context
        users = input_data.expected_users or self._estimate_users(input_data.app_idea)
        team = input_data.team_size or "small"
        budget = input_data.budget or "medium"
        real_time = input_data.real_time if input_data.real_time is not None else self._infer_realtime(input_data.app_idea)
        region = input_data.region or "single"

        # Step 2: Detect domain patterns
        patterns = detect_domain_patterns(input_data.app_idea, real_time)

        # Step 3: Select architecture style
        style, style_reason = select_style(users, team, budget, real_time, input_data.app_idea)

        # Step 4: Build tech stack
        tech_stack = self._build_tech_stack(style, patterns, users, budget, team, real_time)

        # Step 5: Try LLM for app-specific insights, fallback to rule-based
        app_name, summary, extra_components = await self._get_llm_insights(
            input_data.app_idea, style, tech_stack, patterns, users
        )

        # Step 6: Build Mermaid diagram
        components = self._build_diagram_components(style, patterns)
        mermaid = build_mermaid(style, components, patterns)

        # Step 7: Build ADRs
        raw_adrs = build_adrs(style, [t.dict() for t in tech_stack], patterns)
        adrs = [ADR(**a) for a in raw_adrs]

        # Step 8: Build architecture description (fed into validator)
        arch_description = self._build_description(
            app_name, style, tech_stack, patterns, users, real_time, region
        )

        # Step 9: Collect key patterns used
        key_patterns = self._detect_key_patterns(style, patterns, tech_stack)

        return GeneratedArchitecture(
            app_name=app_name,
            style=style,
            style_reason=style_reason,
            summary=summary,
            tech_stack=tech_stack,
            adrs=adrs,
            mermaid_diagram=mermaid,
            architecture_description=arch_description,
            key_patterns=key_patterns
        )

    # ── TECH STACK BUILDER ──────────────────────────────────────────────────

    def _build_tech_stack(self, style, patterns, users, budget, team, real_time) -> list[TechChoice]:
        stack = []

        # Backend
        be = BACKEND_RULES["python"]
        stack.append(TechChoice(component="Backend Framework", **be))

        # Frontend
        fe = FRONTEND_RULES["spa"]
        stack.append(TechChoice(component="Frontend", **fe))

        # Database — pick based on patterns
        if patterns.get("needs_search") and users > 10000:
            db = DATABASE_RULES["relational_default"]
            stack.append(TechChoice(component="Primary Database", **db))
            search = DATABASE_RULES["search"]
            stack.append(TechChoice(component="Search Engine", **search))
        elif users > 500000:
            db = DATABASE_RULES["high_write"]
            stack.append(TechChoice(component="Primary Database", **db))
        else:
            db = DATABASE_RULES["relational_default"]
            stack.append(TechChoice(component="Primary Database", **db))

        # Cache — always useful above 1k users
        if users > 1000 or patterns.get("real_time") or patterns.get("needs_notifications"):
            cache = DATABASE_RULES["cache"]
            stack.append(TechChoice(component="Cache / Session Store", **cache))

        # Auth
        auth = AUTH_RULES["default"]
        stack.append(TechChoice(component="Authentication", **auth))

        # API Gateway for microservices
        if style == "microservices":
            gw = GATEWAY_RULES["default"]
            stack.append(TechChoice(component="API Gateway", **gw))

        # Message queue
        if style in ("microservices", "event-driven") or patterns.get("real_time") or patterns.get("needs_notifications"):
            if users > 50000:
                mq = MESSAGING_RULES["high_throughput"]
            else:
                mq = MESSAGING_RULES["task_queue"]
            stack.append(TechChoice(component="Message Queue", **mq))

        # Object storage for media
        if patterns.get("needs_media"):
            stack.append(TechChoice(
                component="Object Storage",
                choice="AWS S3 / MinIO",
                reason="Scalable object storage for images, videos, and file uploads with CDN integration.",
                alternatives=["Cloudflare R2", "Google Cloud Storage"]
            ))

        # Infrastructure
        if style == "serverless":
            infra = INFRA_RULES["serverless"]
        elif budget == "low":
            infra = {
                "choice": "Docker Compose + VPS",
                "reason": "Low-cost deployment using Docker Compose on a single VPS. Easy to manage for small teams.",
                "alternatives": ["Railway", "Render", "Fly.io"]
            }
        else:
            infra = INFRA_RULES["container"]
        stack.append(TechChoice(component="Infrastructure / Deployment", **infra))

        # CDN for global
        if patterns.get("needs_media") or users > 10000:
            cdn = INFRA_RULES["cdn"]
            stack.append(TechChoice(component="CDN", **cdn))

        # Monitoring
        if budget != "low":
            mon = INFRA_RULES["monitoring"]
            stack.append(TechChoice(component="Monitoring", **mon))
            log = INFRA_RULES["logging"]
            stack.append(TechChoice(component="Logging", **log))

        # Load balancer
        if users > 5000 or style == "microservices":
            stack.append(TechChoice(
                component="Load Balancer",
                choice="Nginx",
                reason="High-performance reverse proxy and load balancer with SSL termination.",
                alternatives=["HAProxy", "AWS ALB"]
            ))

        # Payments
        if patterns.get("needs_payments"):
            stack.append(TechChoice(
                component="Payments",
                choice="Stripe",
                reason="Industry-standard payment processing with excellent developer experience and global support.",
                alternatives=["Razorpay (India)", "Paddle", "Braintree"]
            ))

        # Maps / Location
        if patterns.get("needs_maps"):
            stack.append(TechChoice(
                component="Maps / Geolocation",
                choice="Google Maps Platform",
                reason="Most complete maps API with routing, geocoding, and real-time traffic data.",
                alternatives=["Mapbox", "OpenStreetMap + Leaflet"]
            ))

        # Push notifications
        if patterns.get("needs_notifications"):
            stack.append(TechChoice(
                component="Push Notifications",
                choice="Firebase Cloud Messaging (FCM)",
                reason="Cross-platform push notifications for web and mobile with delivery guarantees.",
                alternatives=["OneSignal", "AWS SNS"]
            ))

        return stack

    # ── DIAGRAM COMPONENTS ──────────────────────────────────────────────────

    def _build_diagram_components(self, style, patterns) -> list:
        if style == "microservices":
            services = [
                {"id": "AuthSvc", "label": "🔐 Auth Service", "type": "service"},
                {"id": "UserSvc", "label": "👤 User Service", "type": "service"},
                {"id": "CoreSvc", "label": "⚙️ Core Service", "type": "service"},
            ]
            if patterns.get("needs_notifications"):
                services.append({"id": "NotifSvc", "label": "🔔 Notification Service", "type": "service"})
            if patterns.get("is_ecommerce"):
                services.append({"id": "OrderSvc", "label": "📦 Order Service", "type": "service"})
                services.append({"id": "PaySvc", "label": "💳 Payment Service", "type": "service"})
            if patterns.get("needs_maps"):
                services.append({"id": "TrackSvc", "label": "📍 Tracking Service", "type": "service"})
            return services

        elif style == "serverless":
            return [
                {"id": "AuthFn", "label": "Auth", "type": "function"},
                {"id": "ApiFn", "label": "API", "type": "function"},
                {"id": "WorkerFn", "label": "Worker", "type": "function"},
            ]

        elif style == "event-driven":
            consumers = [
                {"id": "Handler1", "label": "⚙️ Event Handler", "type": "consumer"},
                {"id": "Handler2", "label": "📧 Notification Handler", "type": "consumer"},
                {"id": "Handler3", "label": "📊 Analytics Handler", "type": "consumer"},
            ]
            return consumers

        else:  # monolith
            modules = [
                {"id": "AuthMod", "label": "Auth Module", "type": "module"},
                {"id": "UserMod", "label": "User Module", "type": "module"},
                {"id": "CoreMod", "label": "Core Module", "type": "module"},
            ]
            if patterns.get("needs_notifications"):
                modules.append({"id": "NotifMod", "label": "Notifications Module", "type": "module"})
            return modules

    # ── DESCRIPTION BUILDER (fed into validator) ────────────────────────────

    def _build_description(self, app_name, style, tech_stack, patterns, users, real_time, region) -> str:
        parts = [f"We are building {app_name} for {users:,} expected users using a {style} architecture."]

        stack_items = [f"{t.choice}" for t in tech_stack]
        parts.append(f"The tech stack includes: {', '.join(stack_items)}.")

        if real_time:
            parts.append("The system has real-time requirements using WebSockets.")
        if patterns.get("high_availability") or users > 50000:
            parts.append("High availability is required with database replication and multi-instance deployment.")
        if region == "global":
            parts.append("Users are globally distributed across multiple regions.")
        if users > 5000:
            parts.append("A load balancer (Nginx) distributes traffic across multiple instances.")
        if patterns.get("needs_media"):
            parts.append("Media files are stored in object storage (S3/MinIO).")

        # Add monitoring/backup mentions
        has_monitoring = any("monitoring" in t.component.lower() for t in tech_stack)
        if has_monitoring:
            parts.append("Monitoring is handled via Prometheus and Grafana with centralized logging.")

        parts.append("Authentication uses JWT tokens with HTTPS/TLS enforced on all endpoints.")
        parts.append("Automated database backups are configured with disaster recovery procedures.")

        return " ".join(parts)

    # ── LLM INSIGHTS ────────────────────────────────────────────────────────

    async def _get_llm_insights(self, idea, style, tech_stack, patterns, users):
        try:
            return await self._call_ollama(idea, style, tech_stack, patterns, users)
        except Exception:
            return self._fallback_insights(idea, style)

    async def _call_ollama(self, idea, style, tech_stack, patterns, users):
        stack_str = ", ".join([f"{t.component}: {t.choice}" for t in tech_stack])
        prompt = f"""You are a senior software architect. Given this app idea, provide:
1. A professional app name (2-3 words)
2. A one-paragraph architecture summary (3-4 sentences)

App idea: {idea}
Architecture style: {style}
Expected users: {users:,}
Tech stack: {stack_str}

Respond ONLY with JSON:
{{
  "app_name": "...",
  "summary": "..."
}}"""

        async with httpx.AsyncClient(timeout=45.0) as client:
            res = await client.post(OLLAMA_URL, json={
                "model": self.model,
                "prompt": prompt,
                "stream": False
            })
            res.raise_for_status()
            raw = res.json().get("response", "").strip()
            parsed = json.loads(raw)
            return parsed["app_name"], parsed["summary"], []
    
    def _fallback_insights(self, idea, style):
        # Extract a clean app name from the idea
        words = idea.lower().replace("like ", "").replace("similar to ", "")
        stopwords = {"a","an","the","for","with","using","build","create","make","app","application","platform","system","we","are"}
        name_words = [w.capitalize() for w in words.split() if w not in stopwords][:2]
        app_name = " ".join(name_words) + " Platform" if name_words else "Your Application"

        summaries = {
            "microservices": f"{app_name} is built on a microservices architecture, enabling independent scaling and deployment of each domain. Services communicate through an API gateway and async message queues for resilience. Each service owns its data and can be developed, deployed, and scaled independently by separate teams.",
            "modular-monolith": f"{app_name} uses a modular monolith architecture, keeping development simple while maintaining clear internal boundaries. All modules share a single deployment but are organized into distinct domains with their own models and logic. This approach minimizes operational overhead while allowing future migration to microservices.",
            "serverless": f"{app_name} adopts a serverless architecture to minimize infrastructure costs and operational overhead. Backend logic runs as stateless functions that scale automatically with demand. This is ideal for variable traffic patterns with a pay-per-use cost model.",
            "event-driven": f"{app_name} is built on an event-driven architecture with Kafka as the backbone for all inter-service communication. Events are published to topics and consumed asynchronously, enabling high throughput and loose coupling. This architecture excels for real-time processing and complex workflows."
        }
        summary = summaries.get(style, summaries["modular-monolith"])
        return app_name, summary, []

    # ── HELPERS ─────────────────────────────────────────────────────────────

    def _estimate_users(self, idea: str) -> int:
        """Rough user estimate based on app type."""
        idea_lower = idea.lower()
        if any(kw in idea_lower for kw in ["enterprise", "b2b", "internal", "crm"]):
            return 500
        if any(kw in idea_lower for kw in ["social", "marketplace", "platform", "network"]):
            return 50000
        if any(kw in idea_lower for kw in ["startup", "mvp", "prototype", "personal"]):
            return 1000
        return 10000  # default

    def _infer_realtime(self, idea: str) -> bool:
        return any(kw in idea.lower() for kw in [
            "chat", "messaging", "live", "real-time", "stream", "notification",
            "tracking", "delivery", "collaborative", "multiplayer"
        ])

    def _detect_key_patterns(self, style, patterns, tech_stack) -> list[str]:
        kp = []
        if style == "microservices":
            kp.extend(["Microservices", "API Gateway", "Service Discovery"])
        elif style == "event-driven":
            kp.extend(["Event Sourcing", "CQRS", "Pub/Sub"])
        elif style == "serverless":
            kp.extend(["Serverless", "Function-as-a-Service", "Event-Driven Scaling"])
        else:
            kp.append("Modular Monolith")

        if patterns.get("real_time"):
            kp.append("WebSockets")
        if any("cache" in t.component.lower() for t in tech_stack):
            kp.append("Cache-Aside Pattern")
        if any("queue" in t.component.lower() for t in tech_stack):
            kp.append("Async Messaging")
        if any("cdn" in t.component.lower() for t in tech_stack):
            kp.append("Edge Caching / CDN")
        if any("monitoring" in t.component.lower() for t in tech_stack):
            kp.append("Observability")

        return kp
