"""Agent 5: Consistency and Fraud Intelligence Agent (RAG + Historical Stats + Gemini LLM)."""

from __future__ import annotations

import json
import math
from typing import Any, Dict, List, Optional

from sqlalchemy.orm import Session

from models import Verification
from schemas import (
    ConsistencyFraudResult,
    DocumentAcquisitionResult,
    InformationExtractionResult,
    OCRExtractionResult,
    RuleValidationResult,
)
from services.gemini_service import gemini_service
from services.rag_service import rag_retriever

SYSTEM_PROMPT = """You are Agent 5 (Consistency and Fraud Intelligence Agent) in GovTrust 2027.
Compare the structured information extracted by Agent 3 against Agent 4's deterministic rule validation results, the retrieved RAG reference knowledge base rules, and the cleaned OCR text from Agent 2.

Responsibilities:
- Detect contradictions between names, dates, identifiers, addresses, numeric amounts, income-in-words vs digits, MRZ vs visual text, or issuing authorities (`inconsistent_fields`).
- Identify suspicious patterns, format violations, dummy tokens, or potential textual/document manipulation signs (`suspicious_indicators`).
- Cross-check Agent 4's rule failures and the retrieved RAG reference indicators (`validation_cross_check`).
- Calculate a preliminary `risk_score` (0 to 100):
  - 0 to 30 -> risk_tier "LOW", risk_level "LOW RISK"
  - 31 to 60 -> risk_tier "MEDIUM", risk_level "MEDIUM RISK"
  - 61 to 100 -> risk_tier "HIGH", risk_level "HIGH RISK"
- Assign `consistency_status` strictly as one of: "CONSISTENT", "MINOR_ISSUES", "INCOMPLETE", "INCONSISTENT".

CRITICAL CONSTRAINTS:
1. Do NOT claim official government database verification (UIDAI, NSDL, Passport Seva, Sarathi, DigiLocker, or e-District).
2. Do NOT claim OCR/text-only analysis proves pixel manipulation unless supported by clear textual/structural evidence.
3. Every item in `suspicious_indicators` must include concrete `evidence` cited from the text or Agent 4 findings and a clear `explanation`.
4. If the document passes mandatory & format checks with no suspicious signals, keep `risk_score` low (0-30).

Respond strictly as a single valid JSON object matching this schema:
{
  "inconsistent_fields": [
    {
      "field": "Field name",
      "issue": "Summary of inconsistency",
      "details": "Conflicting values observed"
    }
  ],
  "suspicious_indicators": [
    {
      "indicator": "Short risk indicator title",
      "severity": "LOW | MEDIUM | HIGH",
      "evidence": "Quoted or cited evidence",
      "explanation": "Why this indicates elevated risk"
    }
  ],
  "validation_cross_check": ["How Agent 4 rules and RAG reference patterns relate to findings"],
  "risk_score": 20,
  "risk_level": "LOW RISK | MEDIUM RISK | HIGH RISK",
  "risk_tier": "LOW | MEDIUM | HIGH",
  "consistency_status": "CONSISTENT | MINOR_ISSUES | INCOMPLETE | INCONSISTENT",
  "evidence": ["Concise key evidence string"],
  "explanation": "Overall consistency and fraud intelligence assessment"
}"""


def _compute_historical_baseline(
    *,
    db: Optional[Session],
    category: str,
    rule_validation: RuleValidationResult,
) -> Dict[str, Any]:
    """Compute real statistical baseline from persisted verifications without fabricating data."""
    if db is None:
        return {
            "status": "unavailable",
            "sample_count": 0,
            "note": "Database session not provided for statistical baseline.",
        }

    records = db.query(Verification).all()
    total_count = len(records)
    if total_count < 5:
        return {
            "status": "insufficient_historical_data",
            "sample_count": total_count,
            "minimum_required": 5,
            "current_rule_failure_rate": round(
                rule_validation.rules_failed / max(1, rule_validation.rules_checked), 3
            ),
            "note": "Fewer than 5 historical verification records in database; statistical z-score skipped.",
        }

    scores = [float(r.risk_score) for r in records]
    mean_score = sum(scores) / len(scores)
    variance = sum((s - mean_score) ** 2 for s in scores) / len(scores)
    std_dev = math.sqrt(variance)

    cat_records = [r for r in records if category.lower() in (r.document_type or "").lower()]
    cat_mean = (
        round(sum(r.risk_score for r in cat_records) / len(cat_records), 1)
        if cat_records
        else None
    )

    return {
        "status": "computed",
        "sample_count": total_count,
        "global_mean_risk_score": round(mean_score, 1),
        "global_std_dev": round(std_dev, 2),
        "category_sample_count": len(cat_records),
        "category_mean_risk_score": cat_mean,
        "current_rule_failure_rate": round(
            rule_validation.rules_failed / max(1, rule_validation.rules_checked), 3
        ),
    }


def run_consistency_fraud_agent(
    *,
    acquisition: DocumentAcquisitionResult,
    ocr_extraction: OCRExtractionResult,
    information_extraction: InformationExtractionResult,
    rule_validation: RuleValidationResult,
    db: Optional[Session] = None,
) -> ConsistencyFraudResult:
    """Execute Agent 5 using RAG reference retrieval, statistical checks, and Gemini LLM."""
    retrieved_knowledge = rag_retriever.retrieve(
        category=information_extraction.category,
        query_text=ocr_extraction.cleaned_text,
        top_k=2,
    )
    historical_baseline = _compute_historical_baseline(
        db=db,
        category=information_extraction.category,
        rule_validation=rule_validation,
    )

    truncated_text = ocr_extraction.cleaned_text[:15000]
    user_prompt = (
        f"Filename: {acquisition.filename}\n"
        f"Extraction Method: {ocr_extraction.extraction_method}\n\n"
        f"Retrieved RAG Knowledge Base Reference Rules & Fraud Indicators:\n"
        f"{json.dumps(retrieved_knowledge, indent=2)}\n\n"
        f"Historical Statistical Baseline:\n"
        f"{json.dumps(historical_baseline, indent=2)}\n\n"
        f"Agent 3 (Information Extraction):\n{json.dumps(information_extraction.model_dump(), indent=2)}\n\n"
        f"Agent 4 (Rule Validation):\n{json.dumps(rule_validation.model_dump(), indent=2)}\n\n"
        f"--- CLEANED DOCUMENT TEXT ---\n{truncated_text}\n"
    )
    result = gemini_service.generate_structured(
        agent_name="Consistency and Fraud Intelligence Agent",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ConsistencyFraudResult,
    )
    result.rag_references = retrieved_knowledge
    result.statistical_baseline = historical_baseline
    return result
