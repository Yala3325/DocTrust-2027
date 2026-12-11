"""Agent 4: Explainable AI (XAI) Synthesis Agent."""

from __future__ import annotations

import json

from schemas import (
    ClassificationResult,
    ConsistencyResult,
    ExplainabilityResult,
    FraudDetectionResult,
)
from services.gemini_service import gemini_service

SYSTEM_PROMPT = """You are Agent 4 (Explainable AI) in DocTrust 2027.
Synthesize the findings from Agent 1 (Classification), Agent 2 (Fraud Detection), and Agent 3 (Consistency Verification) into a transparent, human-readable preliminary risk assessment.

Scoring Rules:
- 0 to 30: LOW RISK
- 31 to 60: MEDIUM RISK
- 61 to 100: HIGH RISK

Responsibilities:
- Combine outputs from all three upstream agents coherently without inventing unsupported claims.
- Produce a clear `summary` of what the document is and its overall risk posture.
- Produce `short_explanation` (1-2 concise sentences suitable for the main risk gauge card).
- Produce `explanation` (detailed transparent reasoning explaining WHY the document received its risk score, referencing both risk indicators and mitigating/consistent findings).
- Provide actionable `recommendations` for human reviewers (e.g., verify with issuing institution, cross-check invoice totals, request original signed copy).
- Frame all conclusions as preliminary risk indicators, never claiming definitive legal proof of authenticity or forgery.

Respond strictly as a single valid JSON object matching this structure:
{
  "document_type": "string",
  "summary": "2-3 sentence executive summary of the document and assessment",
  "risk_score": 0,
  "risk_level": "LOW RISK | MEDIUM RISK | HIGH RISK",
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
    "classification_summary": "string",
    "fraud_summary": "string",
    "consistency_summary": "string"
  },
  "short_explanation": "1-2 sentence rationale for the score",
  "explanation": "Detailed multi-factor explainable AI rationale",
  "recommendations": ["Actionable next step for reviewer"]
}"""


def run_explainability_agent(
    *,
    filename: str,
    classification: ClassificationResult,
    fraud_detection: FraudDetectionResult,
    consistency_verification: ConsistencyResult,
) -> ExplainabilityResult:
    """Execute Agent 4 to synthesize all upstream agent outputs."""
    user_prompt = (
        f"Filename: {filename}\n\n"
        f"Agent 1 (Document Classification):\n{json.dumps(classification.model_dump(), indent=2)}\n\n"
        f"Agent 2 (Fraud Detection):\n{json.dumps(fraud_detection.model_dump(), indent=2)}\n\n"
        f"Agent 3 (Consistency Verification):\n{json.dumps(consistency_verification.model_dump(), indent=2)}\n"
    )
    return gemini_service.generate_structured(
        agent_name="Explainable AI Agent",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ExplainabilityResult,
    )
