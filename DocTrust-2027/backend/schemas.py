"""Pydantic schemas for AI agents, API requests, and API responses."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


RISK_LEVELS = ("LOW RISK", "MEDIUM RISK", "HIGH RISK")

DOCUMENT_CATEGORIES = [
    "Academic certificates",
    "Marksheets",
    "Identity documents",
    "Financial documents",
    "Invoices",
    "Employment documents",
    "General certificates",
    "Other documents",
]


def score_to_risk_level(score: int) -> str:
    """Map numeric risk score (0-100) to standardized DocTrust risk level."""
    clamped = max(0, min(100, int(score)))
    if clamped <= 30:
        return "LOW RISK"
    if clamped <= 60:
        return "MEDIUM RISK"
    return "HIGH RISK"


class ExtractedFields(BaseModel):
    """Structured key fields extracted by Agent 1."""

    names: List[str] = Field(default_factory=list)
    dates: List[str] = Field(default_factory=list)
    amounts: List[str] = Field(default_factory=list)
    document_identifiers: List[str] = Field(default_factory=list)
    issuing_authorities: List[str] = Field(default_factory=list)
    additional_fields: Dict[str, str] = Field(default_factory=dict)


class ClassificationResult(BaseModel):
    """Output schema for Agent 1: Document Classification."""

    document_type: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    purpose: str = Field(..., min_length=1)
    classification_confidence: float = Field(..., ge=0.0, le=100.0)
    extracted_fields: ExtractedFields = Field(default_factory=ExtractedFields)

    @field_validator("classification_confidence", mode="before")
    @classmethod
    def normalize_confidence(cls, value: Any) -> float:
        try:
            num = float(value)
        except (TypeError, ValueError):
            return 0.0
        if 0.0 <= num <= 1.0:
            num *= 100.0
        return round(max(0.0, min(100.0, num)), 2)

    @field_validator("category")
    @classmethod
    def normalize_category(cls, value: str) -> str:
        lowered = value.strip().lower()
        for allowed in DOCUMENT_CATEGORIES:
            if allowed.lower() == lowered or allowed.lower().rstrip("s") == lowered.rstrip("s"):
                return allowed
        return "Other documents"


class SuspiciousIndicator(BaseModel):
    """Individual fraud/risk indicator identified by Agent 2."""

    indicator: str = Field(..., min_length=1)
    severity: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    evidence: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)


class FraudDetectionResult(BaseModel):
    """Output schema for Agent 2: Fraud Detection."""

    suspicious_indicators: List[SuspiciousIndicator] = Field(default_factory=list)
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: str = Field(default="LOW RISK")
    evidence: List[str] = Field(default_factory=list)
    explanation: str = Field(..., min_length=1)

    @field_validator("risk_score", mode="before")
    @classmethod
    def clamp_score(cls, value: Any) -> int:
        try:
            return max(0, min(100, int(round(float(value)))))
        except (TypeError, ValueError):
            return 50

    @field_validator("risk_level", mode="before")
    @classmethod
    def normalize_risk_level(cls, value: Any, info) -> str:
        score = info.data.get("risk_score")
        if score is not None:
            return score_to_risk_level(score)
        text_val = str(value or "").upper().strip()
        if text_val in RISK_LEVELS:
            return text_val
        return "MEDIUM RISK"


class InconsistentField(BaseModel):
    """Contradictory or inconsistent field detected by Agent 3."""

    field: str = Field(..., min_length=1)
    issue: str = Field(..., min_length=1)
    details: str = Field(..., min_length=1)


class ConsistencyResult(BaseModel):
    """Output schema for Agent 3: Consistency Verification."""

    missing_information: List[str] = Field(default_factory=list)
    inconsistent_fields: List[InconsistentField] = Field(default_factory=list)
    validation_findings: List[str] = Field(default_factory=list)
    consistency_status: Literal[
        "CONSISTENT",
        "MINOR_ISSUES",
        "INCONSISTENT",
        "INCOMPLETE",
    ] = "CONSISTENT"


class ExplainabilityResult(BaseModel):
    """Output schema for Agent 4: Explainable AI."""

    document_type: str = Field(..., min_length=1)
    summary: str = Field(..., min_length=1)
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: str = Field(default="LOW RISK")
    suspicious_indicators: List[SuspiciousIndicator] = Field(default_factory=list)
    missing_information: List[str] = Field(default_factory=list)
    inconsistent_information: List[InconsistentField] = Field(default_factory=list)
    agent_findings: Dict[str, Any] = Field(default_factory=dict)
    short_explanation: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)
    recommendations: List[str] = Field(default_factory=list)

    @field_validator("risk_score", mode="before")
    @classmethod
    def clamp_score(cls, value: Any) -> int:
        try:
            return max(0, min(100, int(round(float(value)))))
        except (TypeError, ValueError):
            return 50

    @field_validator("risk_level", mode="before")
    @classmethod
    def enforce_risk_level(cls, value: Any, info) -> str:
        score = info.data.get("risk_score")
        if score is not None:
            return score_to_risk_level(score)
        return "MEDIUM RISK"


class AgentResultsBundle(BaseModel):
    """Combined outputs from all four specialized agents."""

    classification: ClassificationResult
    fraud_detection: FraudDetectionResult
    consistency_verification: ConsistencyResult
    explainable_ai: ExplainabilityResult


class VerificationResponse(BaseModel):
    """Full API response for a completed verification."""

    file_id: str
    filename: str
    file_type: str
    file_size_bytes: int
    extraction_method: str
    page_count: int
    document_type: str
    category: str
    risk_score: int
    risk_level: str
    summary: str
    short_explanation: str
    explanation: str
    suspicious_indicators: List[SuspiciousIndicator]
    missing_information: List[str]
    inconsistent_information: List[InconsistentField]
    recommendations: List[str]
    agent_results: AgentResultsBundle
    extracted_text_preview: str
    disclaimer: str
    created_at: datetime


class VerificationSummaryItem(BaseModel):
    """Row representation for history and dashboard recent tables."""

    file_id: str
    filename: str
    document_type: str
    category: str
    risk_score: int
    risk_level: str
    summary: str
    created_at: datetime


class HealthResponse(BaseModel):
    """System health check response."""

    status: str
    application: str
    version: str
    backend_status: str
    gemini_configured: bool
    gemini_model: str
    ocr_available: bool
    ocr_status: str
    database_connected: bool
    multi_agent_ready: bool
    langgraph_configured: bool
    supported_extensions: List[str]
    max_file_size_mb: int


class RiskDistributionItem(BaseModel):
    name: str
    value: int
    color: str


class ActivityPoint(BaseModel):
    date: str
    count: int
    high_risk: int = 0
    medium_risk: int = 0
    low_risk: int = 0


class DashboardResponse(BaseModel):
    total_documents: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    processed_today: int
    risk_distribution: List[RiskDistributionItem]
    recent_activity: List[ActivityPoint]
    recent_verifications: List[VerificationSummaryItem]


class CategoryCountItem(BaseModel):
    category: str
    count: int


class IndicatorFrequencyItem(BaseModel):
    indicator: str
    count: int


class AnalyticsResponse(BaseModel):
    total_processed: int
    high_risk_count: int
    medium_risk_count: int
    low_risk_count: int
    average_risk_score: float
    risk_distribution: List[RiskDistributionItem]
    monthly_verifications: List[ActivityPoint]
    document_categories: List[CategoryCountItem]
    risk_trends: List[Dict[str, Any]]
    common_suspicious_indicators: List[IndicatorFrequencyItem]
