"""
Architecture Knowledge Base
Contains patterns, decision rules, and tech recommendations
used by the generator to make smart, context-aware choices.
This acts as the RAG knowledge source (no vector DB needed for v1).
"""


# ── ARCHITECTURE STYLE SELECTION RULES ───────────────────────────────────────
# Rules: (condition_fn, style, reason)

def select_style(users: int, team: str, budget: str, real_time: bool, idea: str) -> tuple[str, str]:
    idea_lower = idea.lower()
    
    # Serverless: low traffic, low budget, event-driven tasks
    if budget == "low" and users < 5000:
        return "serverless", "Low budget and modest user base make serverless ideal — pay-per-use pricing with zero infrastructure management."
    
    # Microservices: large teams, high scale, complex domain
    if users >= 100000 or team in ("large", "medium"):
        if team == "solo":
            pass  # Don't use microservices for solo devs
        else:
            return "microservices", f"High scale ({users:,} users) and team size demand independent deployability and fault isolation across services."
    
    # Event-driven: real-time, async heavy workloads
    if real_time and any(kw in idea_lower for kw in ["notification", "event", "stream", "queue", "async", "pipeline"]):
        return "event-driven", "Real-time event processing requires an event-driven architecture for loose coupling and high throughput."
    
    # Monolith for early stage / solo / small teams
    if team in ("solo", "small") or users < 10000:
        return "modular-monolith", "Small team and early-stage product — a modular monolith minimizes operational overhead while allowing future decomposition."
    
    # Default
    return "modular-monolith", "A modular monolith provides the best balance of simplicity and scalability for this use case."


# ── TECH STACK KNOWLEDGE BASE ─────────────────────────────────────────────────

DATABASE_RULES = {
    "relational_default": {
        "choice": "PostgreSQL",
        "reason": "Robust relational database with excellent support for complex queries, ACID compliance, and JSON support for semi-structured data.",
        "alternatives": ["MySQL", "MariaDB"]
    },
    "high_write": {
        "choice": "Cassandra",
        "reason": "High write throughput with eventual consistency — ideal for time-series or activity feed data at massive scale.",
        "alternatives": ["ScyllaDB", "DynamoDB"]
    },
    "document": {
        "choice": "MongoDB",
        "reason": "Flexible document model suits unstructured or rapidly evolving data schemas.",
        "alternatives": ["CouchDB", "Firestore"]
    },
    "cache": {
        "choice": "Redis",
        "reason": "In-memory data store for caching, session management, pub/sub, and rate limiting.",
        "alternatives": ["Memcached", "DragonflyDB"]
    },
    "search": {
        "choice": "Elasticsearch",
        "reason": "Full-text search with powerful filtering and aggregations.",
        "alternatives": ["Meilisearch", "Typesense"]
    },
}

BACKEND_RULES = {
    "python": {
        "choice": "FastAPI",
        "reason": "High-performance async Python framework with auto-generated OpenAPI docs and Pydantic validation.",
        "alternatives": ["Django REST", "Flask"]
    },
    "node": {
        "choice": "Node.js + Express",
        "reason": "Event-driven, non-blocking I/O ideal for real-time and API-heavy applications.",
        "alternatives": ["NestJS", "Fastify"]
    },
    "java": {
        "choice": "Spring Boot",
        "reason": "Enterprise-grade Java framework with extensive ecosystem for large-scale systems.",
        "alternatives": ["Quarkus", "Micronaut"]
    },
}

FRONTEND_RULES = {
    "spa": {
        "choice": "React + Next.js",
        "reason": "SSR/SSG capabilities with React's rich ecosystem for SEO and performance.",
        "alternatives": ["Vue.js + Nuxt", "SvelteKit"]
    },
    "mobile": {
        "choice": "React Native",
        "reason": "Cross-platform mobile development sharing logic with web frontend.",
        "alternatives": ["Flutter", "Expo"]
    },
}

MESSAGING_RULES = {
    "high_throughput": {
        "choice": "Apache Kafka",
        "reason": "Distributed event streaming with high throughput, durability, and replay capability.",
        "alternatives": ["AWS Kinesis", "Redpanda"]
    },
    "task_queue": {
        "choice": "RabbitMQ",
        "reason": "Reliable message broker for task queues and work distribution between services.",
        "alternatives": ["Celery + Redis", "BullMQ"]
    },
}

INFRA_RULES = {
    "container": {
        "choice": "Docker + Kubernetes",
        "reason": "Container orchestration for automated scaling, self-healing, and zero-downtime deployments.",
        "alternatives": ["Docker Compose (small scale)", "AWS ECS"]
    },
    "serverless": {
        "choice": "AWS Lambda / Vercel",
        "reason": "Zero infrastructure management with automatic scaling and pay-per-use pricing.",
        "alternatives": ["Google Cloud Functions", "Cloudflare Workers"]
    },
    "cdn": {
        "choice": "Cloudflare",
        "reason": "Global CDN with DDoS protection, edge caching, and free tier.",
        "alternatives": ["AWS CloudFront", "Fastly"]
    },
    "monitoring": {
        "choice": "Prometheus + Grafana",
        "reason": "Industry-standard open-source monitoring stack with powerful dashboards and alerting.",
        "alternatives": ["Datadog", "New Relic"]
    },
    "logging": {
        "choice": "ELK Stack (Elasticsearch + Logstash + Kibana)",
        "reason": "Centralized log aggregation, search, and visualization.",
        "alternatives": ["Loki + Grafana", "Datadog Logs"]
    },
}

AUTH_RULES = {
    "default": {
        "choice": "JWT + OAuth2",
        "reason": "Stateless authentication with JWT tokens and OAuth2 for third-party login support.",
        "alternatives": ["Auth0", "Supabase Auth", "Clerk"]
    },
}

GATEWAY_RULES = {
    "default": {
        "choice": "Kong Gateway",
        "reason": "API gateway handling routing, rate limiting, authentication, and load balancing.",
        "alternatives": ["AWS API Gateway", "Traefik", "Nginx"]
    },
}


# ── DOMAIN-SPECIFIC PATTERN DETECTION ─────────────────────────────────────────

def detect_domain_patterns(idea: str, real_time: bool) -> dict:
    idea_lower = idea.lower()
    patterns = {
        "needs_search": any(kw in idea_lower for kw in ["search", "discover", "find", "browse", "catalog"]),
        "needs_payments": any(kw in idea_lower for kw in ["payment", "pay", "checkout", "billing", "subscription", "stripe"]),
        "needs_notifications": any(kw in idea_lower for kw in ["notification", "alert", "push", "email", "sms", "notify"]),
        "needs_media": any(kw in idea_lower for kw in ["image", "video", "photo", "upload", "file", "media", "storage"]),
        "needs_maps": any(kw in idea_lower for kw in ["map", "location", "gps", "tracking", "delivery", "route", "geo"]),
        "needs_analytics": any(kw in idea_lower for kw in ["analytics", "dashboard", "report", "metrics", "insight", "stat"]),
        "needs_chat": any(kw in idea_lower for kw in ["chat", "message", "messaging", "conversation", "inbox"]),
        "is_ecommerce": any(kw in idea_lower for kw in ["shop", "store", "ecommerce", "product", "cart", "order", "marketplace"]),
        "is_saas": any(kw in idea_lower for kw in ["saas", "subscription", "tenant", "workspace", "organization"]),
        "is_social": any(kw in idea_lower for kw in ["social", "follow", "feed", "like", "post", "profile", "friend"]),
        "real_time": real_time or any(kw in idea_lower for kw in ["real-time", "live", "instant", "stream"]),
    }
    return patterns


# ── MERMAID DIAGRAM TEMPLATES ─────────────────────────────────────────────────

def build_mermaid(style: str, components: list, patterns: dict) -> str:
    """Build a Mermaid architecture diagram based on style and components."""
    
    if style == "microservices":
        return _mermaid_microservices(components, patterns)
    elif style == "serverless":
        return _mermaid_serverless(components, patterns)
    elif style == "event-driven":
        return _mermaid_event_driven(components, patterns)
    else:
        return _mermaid_monolith(components, patterns)


def _mermaid_microservices(components: list, patterns: dict) -> str:
    lines = ["graph TB"]
    lines.append("  Client([👤 Client])")
    lines.append("  LB[⚖️ Load Balancer]")
    lines.append("  GW[🔀 API Gateway]")
    lines.append("  Client --> LB --> GW")

    services = [c for c in components if c.get("type") == "service"]
    for svc in services:
        sid = svc["id"]
        lines.append(f"  {sid}[{svc['label']}]")
        lines.append(f"  GW --> {sid}")

    lines.append("  DB[(🗄️ Primary DB)]")
    lines.append("  Cache[(⚡ Redis Cache)]")

    for svc in services[:2]:
        lines.append(f"  {svc['id']} --> DB")
    for svc in services[2:4]:
        lines.append(f"  {svc['id']} --> Cache")

    if patterns.get("real_time"):
        lines.append("  MQ[📨 Message Queue]")
        for svc in services:
            lines.append(f"  {svc['id']} --> MQ")

    if patterns.get("needs_media"):
        lines.append("  S3[☁️ Object Storage]")
        lines.append(f"  GW --> S3")

    lines.append("  Mon[📊 Monitoring]")
    lines.append("  subgraph Observability")
    lines.append("    Mon")
    lines.append("  end")

    return "\n".join(lines)


def _mermaid_monolith(components: list, patterns: dict) -> str:
    lines = ["graph TB"]
    lines.append("  Client([👤 Client])")
    lines.append("  LB[⚖️ Load Balancer]")
    lines.append("  Client --> LB")
    lines.append("  subgraph App [Modular Monolith]")

    modules = [c for c in components if c.get("type") == "module"]
    for mod in modules:
        lines.append(f"    {mod['id']}[{mod['label']}]")

    lines.append("  end")
    lines.append("  LB --> App")

    lines.append("  DB[(🗄️ PostgreSQL)]")
    lines.append("  Cache[(⚡ Redis)]")
    lines.append("  App --> DB")
    lines.append("  App --> Cache")

    if patterns.get("needs_media"):
        lines.append("  S3[☁️ Object Storage]")
        lines.append("  App --> S3")

    if patterns.get("real_time"):
        lines.append("  WS[🔌 WebSocket Server]")
        lines.append("  Client --> WS")

    lines.append("  Mon[📊 Monitoring]")
    lines.append("  App --> Mon")

    return "\n".join(lines)


def _mermaid_serverless(components: list, patterns: dict) -> str:
    lines = ["graph TB"]
    lines.append("  Client([👤 Client])")
    lines.append("  CDN[🌐 CDN / Edge]")
    lines.append("  APIGW[🔀 API Gateway]")
    lines.append("  Client --> CDN --> APIGW")

    fns = [c for c in components if c.get("type") == "function"]
    for fn in fns:
        lines.append(f"  {fn['id']}[⚡ {fn['label']}]")
        lines.append(f"  APIGW --> {fn['id']}")

    lines.append("  DB[(🗄️ Managed DB)]")
    lines.append("  Cache[(⚡ Cache)]")

    for fn in fns[:2]:
        lines.append(f"  {fn['id']} --> DB")

    lines.append("  Mon[📊 Cloud Monitoring]")

    return "\n".join(lines)


def _mermaid_event_driven(components: list, patterns: dict) -> str:
    lines = ["graph LR"]
    lines.append("  Client([👤 Client])")
    lines.append("  GW[🔀 API Gateway]")
    lines.append("  Bus[📨 Event Bus / Kafka]")
    lines.append("  Client --> GW --> Bus")

    consumers = [c for c in components if c.get("type") == "consumer"]
    for con in consumers:
        lines.append(f"  {con['id']}[{con['label']}]")
        lines.append(f"  Bus --> {con['id']}")

    lines.append("  DB[(🗄️ Event Store)]")
    lines.append("  Cache[(⚡ Read Cache)]")

    for con in consumers[:2]:
        lines.append(f"  {con['id']} --> DB")

    lines.append("  Mon[📊 Monitoring]")

    return "\n".join(lines)


# ── ADR TEMPLATES ──────────────────────────────────────────────────────────────

def build_adrs(style: str, tech_stack: list, patterns: dict) -> list:
    adrs = []

    # ADR 1: Architecture style
    style_adrs = {
        "microservices": {
            "title": "ADR-001: Use Microservices Architecture",
            "context": "The system needs to support high scale, independent team ownership, and different scaling requirements per domain.",
            "decision": "Adopt a microservices architecture with each service owning its data and deployed independently.",
            "consequences": "Higher operational complexity, but gains in scalability, fault isolation, and independent deployability. Requires API gateway, service discovery, and distributed tracing."
        },
        "modular-monolith": {
            "title": "ADR-001: Use Modular Monolith Architecture",
            "context": "Team is small and the product is in early stages. Premature decomposition into microservices would add overhead without benefit.",
            "decision": "Build a modular monolith with clear internal boundaries between domains. Each module has its own models, services, and routes.",
            "consequences": "Simpler to develop and deploy initially. Modules can be extracted into services later when scale demands it."
        },
        "serverless": {
            "title": "ADR-001: Use Serverless Architecture",
            "context": "Budget is constrained and traffic is unpredictable. Infrastructure management overhead should be minimized.",
            "decision": "Use serverless functions (AWS Lambda or equivalent) for all backend logic with managed database and storage services.",
            "consequences": "Zero infrastructure management and pay-per-use cost model. Cold starts may affect latency; real-time features require workarounds."
        },
        "event-driven": {
            "title": "ADR-001: Use Event-Driven Architecture",
            "context": "System has real-time requirements with multiple consumers reacting to the same events asynchronously.",
            "decision": "Adopt an event-driven architecture with an event bus (Kafka) as the backbone for all inter-service communication.",
            "consequences": "High decoupling and throughput. Adds complexity in event schema management and eventual consistency."
        },
    }

    adr = style_adrs.get(style, style_adrs["modular-monolith"])
    adrs.append({
        "title": adr["title"],
        "status": "Accepted",
        "context": adr["context"],
        "decision": adr["decision"],
        "consequences": adr["consequences"]
    })

    # ADR 2: Database
    db_choices = [t for t in tech_stack if "database" in t["component"].lower() or "db" in t["component"].lower()]
    if db_choices:
        adrs.append({
            "title": "ADR-002: Database Technology Selection",
            "status": "Accepted",
            "context": "Multiple database options exist. The choice must balance consistency, scalability, and query flexibility.",
            "decision": f"Use {db_choices[0]['choice']} as the primary database. {db_choices[0]['reason']}",
            "consequences": f"Gains: {db_choices[0]['reason']}. Alternatives considered: {', '.join(db_choices[0].get('alternatives', []))}."
        })

    # ADR 3: Real-time if needed
    if patterns.get("real_time"):
        adrs.append({
            "title": "ADR-003: Real-Time Communication Protocol",
            "status": "Accepted",
            "context": "The system requires real-time updates. HTTP polling wastes bandwidth and adds unnecessary latency.",
            "decision": "Use WebSockets for bidirectional real-time communication between client and server. Fallback to Server-Sent Events for one-way streams.",
            "consequences": "Persistent connections reduce latency and server load compared to polling. Requires sticky sessions or a pub/sub layer (Redis) for horizontal scaling."
        })

    # ADR 4: Auth
    adrs.append({
        "title": f"ADR-00{len(adrs)+1}: Authentication Strategy",
        "status": "Accepted",
        "context": "The system needs secure, stateless authentication that works across services and supports social login.",
        "decision": "Use JWT (JSON Web Tokens) for stateless authentication with OAuth2 for third-party providers. Refresh tokens stored in HttpOnly cookies.",
        "consequences": "Stateless auth scales horizontally without session stores. JWTs cannot be invalidated before expiry — mitigate with short expiry + refresh token rotation."
    })

    return adrs
