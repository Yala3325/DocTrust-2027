"""Pydantic schemas for GovTrust 2027 six-agent government document verification framework."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, Field, field_validator


RISK_LEVELS = ("LOW RISK", "MEDIUM RISK", "HIGH RISK")
RISK_TIERS = ("LOW", "MEDIUM", "HIGH")

DOCUMENT_CATEGORIES = [
    "Aadhaar Card",
    "PAN Card",
    "Passport",
    "Driving Licence",
    "Educational Certificates",
    "Income Certificates",
    "Other documents",
]

CATEGORY_ALIASES = {
    "aadhaar": "Aadhaar Card",
    "aadhar": "Aadhaar Card",
    "aadhaar card": "Aadhaar Card",
    "aadhar card": "Aadhaar Card",
    "uidai": "Aadhaar Card",
    "pan": "PAN Card",
    "pan card": "PAN Card",
    "permanent account number": "PAN Card",
    "passport": "Passport",
    "driving licence": "Driving Licence",
    "driving license": "Driving Licence",
    "driver license": "Driving Licence",
    "driver's license": "Driving Licence",
    "dl": "Driving Licence",
    "educational certificate": "Educational Certificates",
    "educational certificates": "Educational Certificates",
    "academic certificates": "Educational Certificates",
    "marksheets": "Educational Certificates",
    "degree certificate": "Educational Certificates",
    "income certificate": "Income Certificates",
    "income certificates": "Income Certificates",
}


def score_to_risk_level(score: int) -> str:
    """Map numeric risk score (0-100) to standardized risk level."""
    clamped = max(0, min(100, int(score)))
    if clamped <= 30:
        return "LOW RISK"
    if clamped <= 60:
        return "MEDIUM RISK"
    return "HIGH RISK"


def score_to_risk_tier(score: int) -> str:
    """Map numeric risk score (0-100) to concise LOW / MEDIUM / HIGH risk tier."""
    clamped = max(0, min(100, int(score)))
    if clamped <= 30:
        return "LOW"
    if clamped <= 60:
        return "MEDIUM"
    return "HIGH"


def score_to_final_decision(score: int) -> str:
    """Map numeric risk score (0-100) to recommended decision posture."""
    clamped = max(0, min(100, int(score)))
    if clamped <= 30:
        return "APPROVED_LOW_RISK"
    if clamped <= 60:
        return "REVIEW_RECOMMENDED"
    return "ESCALATE_HIGH_RISK"


# --- Agent 1: Document Acquisition Agent ---


class DocumentAcquisitionResult(BaseModel):
    """Output schema for Agent 1: Document Acquisition Agent."""

    file_id: str
    filename: str
    stored_filename: str
    file_extension: str
    file_type: str
    file_size_bytes: int
    sha256_hash: str
    validation_status: Literal["VALIDATED", "REJECTED"] = "VALIDATED"
    checks_passed: List[str] = Field(default_factory=list)
    acquired_at: datetime


# --- Agent 2: OCR and Text Extraction Agent ---


class OCRExtractionResult(BaseModel):
    """Output schema for Agent 2: OCR and Text Extraction Agent."""

    file_id: str
    extraction_method: str
    page_count: int
    raw_character_count: int
    cleaned_character_count: int
    word_count: int
    preprocessing_applied: List[str] = Field(default_factory=list)
    extraction_warnings: List[str] = Field(default_factory=list)
    extraction_status: Literal["SUCCESS", "PARTIAL", "FAILED"] = "SUCCESS"
    cleaned_text: str
    text_preview: str


# --- Agent 3: Information Extraction Agent ---


class ExtractedFields(BaseModel):
    """Structured key fields extracted by Agent 3."""

    names: List[str] = Field(default_factory=list)
    dates: List[str] = Field(default_factory=list)
    addresses: List[str] = Field(default_factory=list)
    document_identifiers: List[str] = Field(default_factory=list)
    amounts: List[str] = Field(default_factory=list)
    issuing_authorities: List[str] = Field(default_factory=list)
    additional_fields: Dict[str, str] = Field(default_factory=dict)


class InformationExtractionResult(BaseModel):
    """Output schema for Agent 3: Information Extraction Agent."""

    document_type: str = Field(..., min_length=1)
    category: str = Field(..., min_length=1)
    purpose: str = Field(..., min_length=1)
    classification_confidence: float = Field(..., ge=0.0, le=100.0)
    extracted_fields: ExtractedFields = Field(default_factory=ExtractedFields)
    missing_or_incomplete_fields: List[str] = Field(default_factory=list)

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
        if lowered in CATEGORY_ALIASES:
            return CATEGORY_ALIASES[lowered]
        for allowed in DOCUMENT_CATEGORIES:
            if allowed.lower() == lowered or allowed.lower().rstrip("s") == lowered.rstrip("s"):
                return allowed
        return "Other documents"


# --- Agent 4: Rule Validation Agent ---


class RuleCheckItem(BaseModel):
    """Individual deterministic validation check executed by Agent 4."""

    rule_id: str
    rule_name: str
    category: str
    status: Literal["PASSED", "WARNING", "FAILED"] = "PASSED"
    details: str


class RuleValidationResult(BaseModel):
    """Output schema for Agent 4: Rule Validation Agent."""

    document_category: str
    validation_status: Literal["VALID", "WARNINGS", "INVALID"] = "VALID"
    rules_checked: int = 0
    rules_passed: int = 0
    rules_failed: int = 0
    mandatory_fields_checked: List[str] = Field(default_factory=list)
    missing_mandatory_fields: List[str] = Field(default_factory=list)
    date_validation_issues: List[str] = Field(default_factory=list)
    logical_constraint_issues: List[str] = Field(default_factory=list)
    rule_checks: List[RuleCheckItem] = Field(default_factory=list)
    summary: str = ""


# --- Agent 5: Consistency and Fraud Intelligence Agent ---


class SuspiciousIndicator(BaseModel):
    """Individual fraud/risk indicator identified by Agent 5."""

    indicator: str = Field(..., min_length=1)
    severity: Literal["LOW", "MEDIUM", "HIGH"] = "MEDIUM"
    evidence: str = Field(..., min_length=1)
    explanation: str = Field(..., min_length=1)


class InconsistentField(BaseModel):
    """Contradictory or inconsistent field detected by Agent 5."""

    field: str = Field(..., min_length=1)
    issue: str = Field(..., min_length=1)
    details: str = Field(..., min_length=1)


class ConsistencyFraudResult(BaseModel):
    """Output schema for Agent 5: Consistency and Fraud Intelligence Agent."""

    inconsistent_fields: List[InconsistentField] = Field(default_factory=list)
    suspicious_indicators: List[SuspiciousIndicator] = Field(default_factory=list)
    validation_cross_check: List[str] = Field(default_factory=list)
    rag_references: List[Dict[str, Any]] = Field(default_factory=list)
    statistical_baseline: Optional[Dict[str, Any]] = None
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: str = Field(default="LOW RISK")
    risk_tier: Literal["LOW", "MEDIUM", "HIGH"] = "LOW"
    consistency_status: Literal[
        "CONSISTENT",
        "MINOR_ISSUES",
        "INCONSISTENT",
        "INCOMPLETE",
    ] = "CONSISTENT"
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
        if text_val in RISK_TIERS:
            return f"{text_val} RISK"
        return "MEDIUM RISK"

    @field_validator("risk_tier", mode="before")
    @classmethod
    def normalize_risk_tier(cls, value: Any, info) -> str:
        score = info.data.get("risk_score")
        if score is not None:
            return score_to_risk_tier(score)
        text_val = str(value or "").upper().replace("RISK", "").strip()
        if text_val in RISK_TIERS:
            return text_val
        return "MEDIUM"


# --- Agent 6: Explainable Decision Generation Agent ---


class ExplainableDecisionResult(BaseModel):
    """Output schema for Agent 6: Explainable Decision Generation Agent."""

    final_decision: Literal[
        "APPROVED_LOW_RISK",
        "REVIEW_RECOMMENDED",
        "ESCALATE_HIGH_RISK",
    ] = "REVIEW_RECOMMENDED"
    document_type: str = Field(..., min_length=1)
    summary: str = Field(..., min_length=1)
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: str = Field(default="LOW RISK")
    risk_tier: Literal["LOW", "MEDIUM", "HIGH"] = "LOW"
    supporting_evidence: List[str] = Field(default_factory=list)
    detected_issues: List[str] = Field(default_factory=list)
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

    @field_validator("risk_tier", mode="before")
    @classmethod
    def enforce_risk_tier(cls, value: Any, info) -> str:
        score = info.data.get("risk_score")
        if score is not None:
            return score_to_risk_tier(score)
        return "MEDIUM"

    @field_validator("final_decision", mode="before")
    @classmethod
    def enforce_decision(cls, value: Any, info) -> str:
        allowed = {"APPROVED_LOW_RISK", "REVIEW_RECOMMENDED", "ESCALATE_HIGH_RISK"}
        raw = str(value or "").upper().strip()
        if raw in allowed:
            return raw
        score = info.data.get("risk_score")
        if score is not None:
            return score_to_final_decision(score)
        return "REVIEW_RECOMMENDED"


class AgentResultsBundle(BaseModel):
    """Combined structured outputs from all six specialized agents."""

    document_acquisition: Optional[DocumentAcquisitionResult] = None
    ocr_extraction: Optional[OCRExtractionResult] = None
    information_extraction: Optional[InformationExtractionResult] = None
    rule_validation: Optional[RuleValidationResult] = None
    consistency_fraud: Optional[ConsistencyFraudResult] = None
    explainable_decision: Optional[ExplainableDecisionResult] = None

    # Optional legacy keys preserved for compatibility with historical 4-agent DB rows
    classification: Optional[Dict[str, Any]] = None
    fraud_detection: Optional[Dict[str, Any]] = None
    consistency_verification: Optional[Dict[str, Any]] = None
    explainable_ai: Optional[Dict[str, Any]] = None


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
    risk_tier: str = "LOW"
    final_decision: str = "REVIEW_RECOMMENDED"
    summary: str
    short_explanation: str
    explanation: str
    supporting_evidence: List[str] = Field(default_factory=list)
    detected_issues: List[str] = Field(default_factory=list)
    suspicious_indicators: List[SuspiciousIndicator]
    missing_information: List[str]
    inconsistent_information: List[InconsistentField]
    recommendations: List[str]
    rag_references: List[Dict[str, Any]] = Field(default_factory=list)
    statistical_baseline: Optional[Dict[str, Any]] = None
    extracted_information: Optional[InformationExtractionResult] = None
    rule_validation_results: Optional[RuleValidationResult] = None
    agent_results: AgentResultsBundle
    extracted_text_preview: str
    disclaimer: str
    architecture_version: str = "6-agent-govtrust-v2"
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
    architecture: str = "6-Agent LangGraph Pipeline"
    agent_count: int = 6
    backend_status: str
    gemini_configured: bool
    gemini_model: str
    ocr_available: bool
    ocr_status: str
    database_connected: bool
    database_backend: str = "SQLite"
    rag_knowledge_base_ready: bool = True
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
