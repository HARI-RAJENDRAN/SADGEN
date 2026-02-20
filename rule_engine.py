"""
Rule-Based Validation Layer
Contains deterministic architecture rules that are always true.
Each rule checks the parsed architecture context and returns a ValidationCheck.
"""

import re
from typing import List
from models import ValidationCheck, CheckStatus


class RuleEngine:
    def __init__(self):
        self.rules = [
            self._check_load_balancer,
            self._check_realtime_protocol,
            self._check_single_point_of_failure,
            self._check_database_replication,
            self._check_cdn_for_global,
            self._check_api_gateway_microservices,
            self._check_stateless_session,
            self._check_caching,
            self._check_security_basics,
            self._check_monitoring,
            self._check_messaging_queue,
            self._check_database_choice,
            self._check_microservices_size,
            self._check_serverless_cold_start,
            self._check_backup_strategy,
        ]

    def run(self, description: str, context: dict) -> List[ValidationCheck]:
        results = []
        for rule_fn in self.rules:
            check = rule_fn(description, context)
            if check:
                results.append(check)
        return results

    # ── RULES ────────────────────────────────────────────────────────────

    def _check_load_balancer(self, desc: str, ctx: dict) -> ValidationCheck:
        users = ctx.get("expected_users", 0) or 0
        has_lb = any(kw in desc.lower() for kw in ["load balancer", "load-balancer", "nginx", "haproxy", "alb", "elb"])

        if users >= 10000 and not has_lb:
            return ValidationCheck(
                rule="Load Balancer",
                status=CheckStatus.FAIL,
                detail=f"Expected {users:,} users but no load balancer detected. A single server will become a bottleneck.",
                suggestion="Add a load balancer (Nginx, HAProxy, or cloud ALB/ELB) to distribute traffic across multiple instances."
            )
        if users >= 1000 and not has_lb:
            return ValidationCheck(
                rule="Load Balancer",
                status=CheckStatus.WARN,
                detail=f"With {users:,} users, a load balancer is strongly recommended for resilience.",
                suggestion="Consider adding a load balancer even at this scale to allow horizontal scaling later."
            )
        if has_lb:
            return ValidationCheck(
                rule="Load Balancer",
                status=CheckStatus.PASS,
                detail="Load balancer detected. Traffic distribution is handled."
            )
        return ValidationCheck(
            rule="Load Balancer",
            status=CheckStatus.INFO,
            detail="No load balancer mentioned. Acceptable for small-scale or development environments."
        )

    def _check_realtime_protocol(self, desc: str, ctx: dict) -> ValidationCheck:
        is_realtime = ctx.get("real_time", False)
        uses_polling = any(kw in desc.lower() for kw in ["http polling", "polling", "long polling"])
        uses_ws = any(kw in desc.lower() for kw in ["websocket", "web socket", "socket.io", "sse", "server-sent"])

        if is_realtime and uses_polling:
            return ValidationCheck(
                rule="Real-Time Protocol",
                status=CheckStatus.FAIL,
                detail="HTTP polling is inefficient for real-time applications. It creates unnecessary server load and adds latency.",
                suggestion="Replace HTTP polling with WebSockets or Server-Sent Events (SSE) for real-time communication."
            )
        if is_realtime and not uses_ws:
            return ValidationCheck(
                rule="Real-Time Protocol",
                status=CheckStatus.WARN,
                detail="Real-time requirement detected but no real-time protocol (WebSockets, SSE) specified.",
                suggestion="Explicitly specify WebSockets or SSE for real-time features."
            )
        if is_realtime and uses_ws:
            return ValidationCheck(
                rule="Real-Time Protocol",
                status=CheckStatus.PASS,
                detail="WebSockets or SSE detected for real-time communication."
            )
        return None

    def _check_single_point_of_failure(self, desc: str, ctx: dict) -> ValidationCheck:
        ha = ctx.get("high_availability", False)
        single_server = any(kw in desc.lower() for kw in [
            "single server", "one server", "1 server", "single instance", "one instance", "single node"
        ])
        has_redundancy = any(kw in desc.lower() for kw in [
            "replica", "redundan", "failover", "multi-az", "cluster", "multiple servers", "horizontal"
        ])

        if ha and single_server:
            return ValidationCheck(
                rule="Single Point of Failure",
                status=CheckStatus.FAIL,
                detail="High availability is required but architecture relies on a single server — a critical single point of failure.",
                suggestion="Deploy across multiple instances/availability zones with automatic failover."
            )
        if single_server and not has_redundancy:
            return ValidationCheck(
                rule="Single Point of Failure",
                status=CheckStatus.WARN,
                detail="Single server deployment detected. Any hardware failure will cause complete downtime.",
                suggestion="Consider adding at least one redundant server and a health check mechanism."
            )
        return ValidationCheck(
            rule="Single Point of Failure",
            status=CheckStatus.PASS,
            detail="No obvious single point of failure detected."
        )

    def _check_database_replication(self, desc: str, ctx: dict) -> ValidationCheck:
        ha = ctx.get("high_availability", False)
        has_db = any(kw in desc.lower() for kw in ["mysql", "postgres", "mongodb", "database", "db", "redis"])
        has_replication = any(kw in desc.lower() for kw in [
            "replica", "replication", "read replica", "primary", "secondary", "cluster", "sharding"
        ])

        if ha and has_db and not has_replication:
            return ValidationCheck(
                rule="Database Replication",
                status=CheckStatus.FAIL,
                detail="High availability requires database replication, but none is specified.",
                suggestion="Add read replicas and configure automatic failover for your database (e.g. MySQL Group Replication, PostgreSQL streaming replication)."
            )
        if has_db and has_replication:
            return ValidationCheck(
                rule="Database Replication",
                status=CheckStatus.PASS,
                detail="Database replication detected."
            )
        return None

    def _check_cdn_for_global(self, desc: str, ctx: dict) -> ValidationCheck:
        is_global = ctx.get("global_users", False)
        has_cdn = any(kw in desc.lower() for kw in ["cdn", "cloudfront", "cloudflare", "akamai", "fastly", "edge"])

        if is_global and not has_cdn:
            return ValidationCheck(
                rule="CDN for Global Users",
                status=CheckStatus.FAIL,
                detail="Global users detected but no CDN is specified. Latency will be high for users far from your origin server.",
                suggestion="Add a CDN (Cloudflare, AWS CloudFront, or similar) to serve static assets and cache responses globally."
            )
        if is_global and has_cdn:
            return ValidationCheck(
                rule="CDN for Global Users",
                status=CheckStatus.PASS,
                detail="CDN detected for global content delivery."
            )
        return None

    def _check_api_gateway_microservices(self, desc: str, ctx: dict) -> ValidationCheck:
        style = (ctx.get("architecture_style") or "").lower()
        is_microservices = "microservice" in style or "microservice" in desc.lower()
        has_gateway = any(kw in desc.lower() for kw in [
            "api gateway", "kong", "traefik", "istio", "envoy", "nginx gateway"
        ])

        if is_microservices and not has_gateway:
            return ValidationCheck(
                rule="API Gateway (Microservices)",
                status=CheckStatus.FAIL,
                detail="Microservices architecture detected but no API gateway is present.",
                suggestion="Add an API gateway (Kong, AWS API Gateway, Traefik) to handle routing, auth, rate limiting, and service discovery."
            )
        if is_microservices and has_gateway:
            return ValidationCheck(
                rule="API Gateway (Microservices)",
                status=CheckStatus.PASS,
                detail="API gateway detected for microservices routing."
            )
        return None

    def _check_stateless_session(self, desc: str, ctx: dict) -> ValidationCheck:
        is_stateless = "stateless" in desc.lower()
        has_local_session = any(kw in desc.lower() for kw in ["session storage", "local session", "in-memory session"])
        has_ext_session = any(kw in desc.lower() for kw in ["redis", "memcached", "jwt", "token"])

        if is_stateless and has_local_session:
            return ValidationCheck(
                rule="Stateless Session Management",
                status=CheckStatus.FAIL,
                detail="Services are declared stateless but local session storage is used — this is a contradiction.",
                suggestion="Use an external session store (Redis, Memcached) or stateless tokens (JWT) to maintain true statelessness."
            )
        if is_stateless and has_ext_session:
            return ValidationCheck(
                rule="Stateless Session Management",
                status=CheckStatus.PASS,
                detail="Stateless services use external session management correctly."
            )
        return None

    def _check_caching(self, desc: str, ctx: dict) -> ValidationCheck:
        users = ctx.get("expected_users", 0) or 0
        has_cache = any(kw in desc.lower() for kw in ["cache", "redis", "memcached", "varnish", "cdn"])

        if users >= 50000 and not has_cache:
            return ValidationCheck(
                rule="Caching Strategy",
                status=CheckStatus.FAIL,
                detail=f"At {users:,} users, no caching layer is present. Database will be overwhelmed under load.",
                suggestion="Add a caching layer (Redis or Memcached) for frequently accessed data to reduce database load."
            )
        if users >= 10000 and not has_cache:
            return ValidationCheck(
                rule="Caching Strategy",
                status=CheckStatus.WARN,
                detail="No caching layer detected. Consider adding Redis for session and query caching at this scale.",
                suggestion="Add Redis or Memcached to cache frequently accessed data."
            )
        if has_cache:
            return ValidationCheck(
                rule="Caching Strategy",
                status=CheckStatus.PASS,
                detail="Caching layer detected."
            )
        return ValidationCheck(
            rule="Caching Strategy",
            status=CheckStatus.INFO,
            detail="No caching mentioned. Fine for small-scale applications."
        )

    def _check_security_basics(self, desc: str, ctx: dict) -> ValidationCheck:
        has_auth = any(kw in desc.lower() for kw in ["auth", "jwt", "oauth", "authentication", "authorization"])
        has_https = any(kw in desc.lower() for kw in ["https", "tls", "ssl", "certificate"])

        missing = []
        if not has_auth:
            missing.append("authentication/authorization")
        if not has_https:
            missing.append("HTTPS/TLS")

        if missing:
            return ValidationCheck(
                rule="Security Basics",
                status=CheckStatus.WARN,
                detail=f"No mention of: {', '.join(missing)}.",
                suggestion="Ensure authentication (JWT/OAuth2), authorization (RBAC), and HTTPS/TLS are all explicitly addressed."
            )
        return ValidationCheck(
            rule="Security Basics",
            status=CheckStatus.PASS,
            detail="Authentication and HTTPS detected."
        )

    def _check_monitoring(self, desc: str, ctx: dict) -> ValidationCheck:
        has_monitoring = any(kw in desc.lower() for kw in [
            "monitor", "logging", "log", "prometheus", "grafana", "datadog", "alerting", "observability", "tracing"
        ])

        if not has_monitoring:
            return ValidationCheck(
                rule="Monitoring & Observability",
                status=CheckStatus.WARN,
                detail="No monitoring, logging, or observability tools mentioned.",
                suggestion="Add monitoring (Prometheus/Grafana), centralized logging (ELK Stack), and alerting to detect issues in production."
            )
        return ValidationCheck(
            rule="Monitoring & Observability",
            status=CheckStatus.PASS,
            detail="Monitoring or observability tooling detected."
        )

    def _check_messaging_queue(self, desc: str, ctx: dict) -> ValidationCheck:
        style = (ctx.get("architecture_style") or "").lower()
        is_microservices = "microservice" in style or "microservice" in desc.lower()
        has_queue = any(kw in desc.lower() for kw in [
            "kafka", "rabbitmq", "sqs", "pubsub", "message queue", "event bus", "nats", "celery"
        ])

        if is_microservices and not has_queue:
            return ValidationCheck(
                rule="Message Queue (Microservices)",
                status=CheckStatus.WARN,
                detail="Microservices architecture with no message queue. Synchronous inter-service communication can cause cascading failures.",
                suggestion="Consider adding a message queue (Kafka, RabbitMQ) for async communication between services."
            )
        if has_queue:
            return ValidationCheck(
                rule="Message Queue",
                status=CheckStatus.PASS,
                detail="Message queue detected for async communication."
            )
        return None

    def _check_database_choice(self, desc: str, ctx: dict) -> ValidationCheck:
        uses_sql = any(kw in desc.lower() for kw in ["mysql", "postgresql", "postgres", "sqlite", "sql server"])
        uses_nosql = any(kw in desc.lower() for kw in ["mongodb", "cassandra", "dynamodb", "couchdb", "firestore"])
        is_realtime = ctx.get("real_time", False)
        users = ctx.get("expected_users", 0) or 0

        if uses_sql and is_realtime and users > 100000:
            return ValidationCheck(
                rule="Database Choice",
                status=CheckStatus.WARN,
                detail="SQL database with real-time requirements at high scale. SQL may become a bottleneck for high-throughput writes.",
                suggestion="Consider a time-series DB (InfluxDB) or NoSQL (Cassandra) for high-write real-time workloads, or ensure proper indexing and read replicas."
            )
        if uses_sql or uses_nosql:
            return ValidationCheck(
                rule="Database Choice",
                status=CheckStatus.PASS,
                detail="Database technology specified."
            )
        return ValidationCheck(
            rule="Database Choice",
            status=CheckStatus.WARN,
            detail="No specific database technology mentioned.",
            suggestion="Specify your database choice and justify it based on your data model and access patterns."
        )

    def _check_microservices_size(self, desc: str, ctx: dict) -> ValidationCheck:
        style = (ctx.get("architecture_style") or "").lower()
        is_microservices = "microservice" in style or "microservice" in desc.lower()
        users = ctx.get("expected_users", 0) or 0

        if is_microservices and users < 1000:
            return ValidationCheck(
                rule="Architecture Complexity vs Scale",
                status=CheckStatus.WARN,
                detail="Microservices architecture for a small user base adds significant operational overhead without proportional benefit.",
                suggestion="Consider starting with a modular monolith and migrating to microservices when scale demands it."
            )
        return None

    def _check_serverless_cold_start(self, desc: str, ctx: dict) -> ValidationCheck:
        is_serverless = any(kw in desc.lower() for kw in ["serverless", "lambda", "cloud functions", "azure functions"])
        is_realtime = ctx.get("real_time", False)

        if is_serverless and is_realtime:
            return ValidationCheck(
                rule="Serverless + Real-Time",
                status=CheckStatus.WARN,
                detail="Serverless functions have cold start latency which is incompatible with strict real-time requirements.",
                suggestion="Use always-on services (containers or VMs) for real-time components instead of serverless functions."
            )
        return None

    def _check_backup_strategy(self, desc: str, ctx: dict) -> ValidationCheck:
        has_db = any(kw in desc.lower() for kw in ["mysql", "postgres", "mongodb", "database", "db"])
        has_backup = any(kw in desc.lower() for kw in ["backup", "snapshot", "disaster recovery", "dr ", "point-in-time"])

        if has_db and not has_backup:
            return ValidationCheck(
                rule="Backup Strategy",
                status=CheckStatus.WARN,
                detail="Database detected but no backup or disaster recovery strategy mentioned.",
                suggestion="Implement automated database backups and define an RTO/RPO for disaster recovery."
            )
        if has_db and has_backup:
            return ValidationCheck(
                rule="Backup Strategy",
                status=CheckStatus.PASS,
                detail="Backup or disaster recovery strategy detected."
            )
        return None
