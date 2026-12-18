"""Agent 6: Explainable Decision Generation Agent (GovTrust 2027)."""

from __future__ import annotations

import json

from schemas import (
    ConsistencyFraudResult,
    DocumentAcquisitionResult,
    ExplainableDecisionResult,
    InformationExtractionResult,
    OCRExtractionResult,
    RuleValidationResult,
)
from services.gemini_service import gemini_service

SYSTEM_PROMPT = """You are Agent 6 (Explainable Decision Generation Agent) in GovTrust 2027.
Synthesize the structured outputs from all five upstream agents:
1. Document Acquisition Agent
2. OCR and Text Extraction Agent
3. Information Extraction Agent
4. Rule Validation Agent
5. Consistency and Fraud Intelligence Agent (including RAG reference rules)

Responsibilities:
- Determine `final_decision`:
  - "APPROVED_LOW_RISK" when risk_score is 0–30
  - "REVIEW_RECOMMENDED" when risk_score is 31–60
  - "ESCALATE_HIGH_RISK" when risk_score is 61–100
- Produce a clear `summary`, `short_explanation` (1–2 sentences), and detailed `explanation` describing WHY the document received its risk score.
- Compile `supporting_evidence` (passed checks, valid formats, consistent attributes) and `detected_issues` (rule failures, missing fields, anomalies).
- Carry forward accurate `suspicious_indicators`, `missing_information`, and `inconsistent_information` without inventing unsupported claims.
- Populate `agent_findings` summarizing all stages cleanly.
- Provide actionable `recommendations` for human reviewers (such as cross-checking against official government portals like DigiLocker, UIDAI mAadhaar, Income Tax e-Filing, Passport Seva, Parivahan, or university/revenue portals).
- NEVER claim that GovTrust 2027 has executed live official government API verification.

Respond strictly as a single valid JSON object matching this schema:
{
  "final_decision": "APPROVED_LOW_RISK | REVIEW_RECOMMENDED | ESCALATE_HIGH_RISK",
  "document_type": "string",
  "summary": "2-3 sentence executive summary",
  "risk_score": 0,
  "risk_level": "LOW RISK | MEDIUM RISK | HIGH RISK",
  "risk_tier": "LOW | MEDIUM | HIGH",
  "supporting_evidence": ["Verified positive signal or valid rule check"],
  "detected_issues": ["Rule failure, missing field, or anomaly detected"],
  "suspicious_indicators": [
    {
      "indicator": "string",
      "severity": "LOW | MEDIUM | HIGH",
      "evidence": "string",
      "explanation": "string"
    }
  ],
  "missing_information": ["string"],
  "inconsistent_information": [
    {
      "field": "string",
      "issue": "string",
      "details": "string"
    }
  ],
  "agent_findings": {
    "acquisition_summary": "string",
    "ocr_summary": "string",
    "information_extraction_summary": "string",
    "rule_validation_summary": "string",
    "consistency_fraud_summary": "string"
  },
  "short_explanation": "1-2 sentence score rationale",
  "explanation": "Detailed multi-factor explainable AI rationale",
  "recommendations": ["Actionable next step for reviewer"]
}"""


def run_explainable_decision_agent(
    *,
    acquisition: DocumentAcquisitionResult,
    ocr_extraction: OCRExtractionResult,
    information_extraction: InformationExtractionResult,
    rule_validation: RuleValidationResult,
    consistency_fraud: ConsistencyFraudResult,
) -> ExplainableDecisionResult:
    """Execute Agent 6 to synthesize all five upstream agents into the final decision."""
    ocr_meta = ocr_extraction.model_dump(exclude={"cleaned_text", "text_preview"})
    user_prompt = (
        f"Agent 1 (Document Acquisition):\n{json.dumps(acquisition.model_dump(mode='json'), indent=2)}\n\n"
        f"Agent 2 (OCR and Text Extraction Metadata):\n{json.dumps(ocr_meta, indent=2)}\n\n"
        f"Agent 3 (Information Extraction):\n{json.dumps(information_extraction.model_dump(), indent=2)}\n\n"
        f"Agent 4 (Rule Validation):\n{json.dumps(rule_validation.model_dump(), indent=2)}\n\n"
        f"Agent 5 (Consistency and Fraud Intelligence):\n{json.dumps(consistency_fraud.model_dump(), indent=2)}\n"
    )
    return gemini_service.generate_structured(
        agent_name="Explainable Decision Generation Agent",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ExplainableDecisionResult,
    )
