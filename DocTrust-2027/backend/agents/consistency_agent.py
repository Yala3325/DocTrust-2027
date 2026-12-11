"""Agent 3: Consistency Verification Agent."""

from __future__ import annotations

import json

from schemas import ClassificationResult, ConsistencyResult, FraudDetectionResult
from services.gemini_service import gemini_service

SYSTEM_PROMPT = """You are Agent 3 (Consistency Verification) in DocTrust 2027.
Your responsibility is to verify internal completeness and logical consistency across the document's fields.

Responsibilities:
- Identify missing standard information expected for this document category (e.g., missing issuer signature block, missing invoice number, missing dates, missing totals, missing recipient details).
- Check names, dates, amounts, totals, tax calculations, and identifiers for internal contradictions.
- Identify incomplete fields or ambiguous references.
- Cross-compare related fields extracted by Agent 1 against the full document text.

Assign `consistency_status` strictly as one of:
- "CONSISTENT" (no missing or contradictory critical fields)
- "MINOR_ISSUES" (minor omissions or formatting gaps, no major contradictions)
- "INCOMPLETE" (important expected fields are missing)
- "INCONSISTENT" (direct contradictions between values, dates, names, or totals)

Respond strictly as a single valid JSON object matching this structure:
{
  "missing_information": ["Description of missing expected field"],
  "inconsistent_fields": [
    {
      "field": "Field name (e.g., Total Amount / Issue Date)",
      "issue": "Short summary of contradiction",
      "details": "Specific conflicting values observed in the text"
    }
  ],
  "validation_findings": ["Check performed and outcome"],
  "consistency_status": "CONSISTENT | MINOR_ISSUES | INCOMPLETE | INCONSISTENT"
}"""


def run_consistency_agent(
    *,
    filename: str,
    extracted_text: str,
    classification: ClassificationResult,
    fraud_detection: FraudDetectionResult,
) -> ConsistencyResult:
    """Execute Agent 3 on extracted text and prior agent outputs."""
    truncated_text = extracted_text[:18000]
    user_prompt = (
        f"Filename: {filename}\n"
        f"Agent 1 Classification:\n{json.dumps(classification.model_dump(), indent=2)}\n\n"
        f"Agent 2 Fraud Signals:\n{json.dumps(fraud_detection.model_dump(), indent=2)}\n\n"
        f"--- EXTRACTED DOCUMENT TEXT ---\n{truncated_text}\n"
    )
    return gemini_service.generate_structured(
        agent_name="Consistency Verification Agent",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ConsistencyResult,
    )
