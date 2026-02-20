from pydantic import BaseModel
from typing import List, Optional
from enum import Enum


class CheckStatus(str, Enum):
    PASS = "PASS"
    FAIL = "FAIL"
    WARN = "WARN"
    INFO = "INFO"


class ArchitectureInput(BaseModel):
    description: str
    expected_users: Optional[int] = None
    real_time: Optional[bool] = None
    high_availability: Optional[bool] = None
    global_users: Optional[bool] = None
    architecture_style: Optional[str] = None  # e.g. microservices, monolith, serverless
    budget: Optional[str] = None  # low / medium / high


class ValidationCheck(BaseModel):
    rule: str
    status: CheckStatus
    detail: str
    suggestion: Optional[str] = None


class QualityScore(BaseModel):
    scalability: float
    reliability: float
    security: float
    cost_efficiency: float
    maintainability: float
    overall: float


class ValidationReport(BaseModel):
    input_summary: str
    checks: List[ValidationCheck]
    quality_scores: QualityScore
    verdict: str           # APPROVED / NEEDS_WORK / CRITICAL_ISSUES
    ai_analysis: str       # LLM-generated explanation
    recommendations: List[str]
    total_checks: int
    passed: int
    failed: int
    warnings: int
