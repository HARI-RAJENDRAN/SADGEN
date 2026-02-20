"""
Generator Models
Data schemas for architecture generation input and output.
"""

from pydantic import BaseModel
from typing import List, Optional


class GeneratorInput(BaseModel):
    app_idea: str                          # "a food delivery app like Uber Eats"
    expected_users: Optional[int] = None
    real_time: Optional[bool] = None
    team_size: Optional[str] = None        # solo / small (2-5) / medium (6-20) / large (20+)
    budget: Optional[str] = None           # low / medium / high
    deployment: Optional[str] = None       # cloud / on-premise / hybrid
    region: Optional[str] = None           # single / multi-region / global


class TechChoice(BaseModel):
    component: str       # e.g. "Database"
    choice: str          # e.g. "PostgreSQL"
    reason: str          # e.g. "Relational data model with complex queries"
    alternatives: List[str] = []


class ADR(BaseModel):
    title: str
    status: str          # Accepted / Proposed / Deprecated
    context: str
    decision: str
    consequences: str


class GeneratedArchitecture(BaseModel):
    app_name: str
    style: str                        # microservices / monolith / serverless / event-driven
    style_reason: str
    summary: str
    tech_stack: List[TechChoice]
    adrs: List[ADR]
    mermaid_diagram: str              # Mermaid diagram code
    architecture_description: str     # Plain text — fed into validator
    key_patterns: List[str]           # e.g. ["CQRS", "Circuit Breaker", "CDN"]
