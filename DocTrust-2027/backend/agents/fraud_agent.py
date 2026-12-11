"""Agent 2: Fraud Detection Agent."""

from __future__ import annotations

import json

from schemas import ClassificationResult, FraudDetectionResult
from services.gemini_service import gemini_service

SYSTEM_PROMPT = """You are Agent 2 (Fraud Detection) in DocTrust 2027, an AI document risk analysis system.
Analyze the extracted document text and Agent 1's classification to detect preliminary risk indicators.

Responsibilities:
- Identify suspicious wording, placeholder text (e.g., "TBD", "Lorem ipsum", "Sample"), or unnatural phrasing.
- Identify unusual or implausible monetary amounts, grades, or numerical mismatches.
- Identify date anomalies (e.g., future issuance dates, expired periods, reversed start/end dates, impossible timelines).
- Identify suspicious formatting or structural text indicators (e.g., mismatched templates, irregular spacing/text fragments from text structure).
- Identify potential alteration indicators ONLY when supported by concrete textual evidence.

CRITICAL CONSTRAINTS:
1. Do NOT claim that OCR or text-only analysis proves visual/pixel manipulation, forged signatures, or physical tampering. State clearly when an indicator is textual or structural.
2. Every finding in `suspicious_indicators` must include specific `evidence` quoted or cited from the text and a clear `explanation`.
3. Provide a preliminary `risk_score` from 0 to 100 (0-30 LOW RISK, 31-60 MEDIUM RISK, 61-100 HIGH RISK).
4. If the document appears clean and consistent with no strong fraud signals, keep `risk_score` low (0-30) and explain why.

Respond strictly as a single valid JSON object matching this structure:
{
  "suspicious_indicators": [
    {
      "indicator": "Short title of indicator",
      "severity": "LOW | MEDIUM | HIGH",
      "evidence": "Specific text or pattern observed",
      "explanation": "Why this raises preliminary risk"
    }
  ],
  "risk_score": 25,
  "risk_level": "LOW RISK | MEDIUM RISK | HIGH RISK",
  "evidence": ["Concise evidence item"],
  "explanation": "Overall fraud detection analysis summary"
}"""


def run_fraud_agent(
    *,
    filename: str,
    extracted_text: str,
    classification: ClassificationResult,
) -> FraudDetectionResult:
    """Execute Agent 2 using extracted text and classification context."""
    truncated_text = extracted_text[:18000]
    user_prompt = (
        f"Filename: {filename}\n"
        f"Agent 1 Classification:\n{json.dumps(classification.model_dump(), indent=2)}\n\n"
        f"--- EXTRACTED DOCUMENT TEXT ---\n{truncated_text}\n"
    )
    return gemini_service.generate_structured(
        agent_name="Fraud Detection Agent",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=FraudDetectionResult,
    )
