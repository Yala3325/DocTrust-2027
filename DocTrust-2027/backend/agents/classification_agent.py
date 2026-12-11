"""Agent 1: Document Classification Agent."""

from __future__ import annotations

from schemas import ClassificationResult, DOCUMENT_CATEGORIES
from services.gemini_service import gemini_service

SYSTEM_PROMPT = f"""You are Agent 1 (Document Classification) in DocTrust 2027, an enterprise document intelligence system.
Your task is to analyze extracted document text and metadata to classify the document accurately and extract key structured fields.

You MUST choose `category` strictly from this list:
{DOCUMENT_CATEGORIES}

Guidelines:
- Identify the specific `document_type` (e.g., "University Degree Certificate", "Semester Marksheet", "Commercial Invoice", "Offer Letter", "Bank Statement", "Government ID", etc.).
- State the concise `purpose` of the document.
- Provide `classification_confidence` as a number between 0 and 100.
- Extract `extracted_fields` carefully using only evidence present in the text (never invent fields):
  - `names`: list of person/organization names
  - `dates`: list of dates mentioned with context if helpful
  - `amounts`: list of monetary amounts, grades, GPAs, or quantities
  - `document_identifiers`: list of IDs, serial numbers, invoice numbers, roll numbers, registration numbers
  - `issuing_authorities`: list of institutions, companies, banks, or agencies
  - `additional_fields`: flat key-value string dictionary of other notable fields

Respond strictly as a single valid JSON object matching this structure:
{{
  "document_type": "string",
  "category": "one of the allowed categories",
  "purpose": "string",
  "classification_confidence": 92.5,
  "extracted_fields": {{
    "names": ["string"],
    "dates": ["string"],
    "amounts": ["string"],
    "document_identifiers": ["string"],
    "issuing_authorities": ["string"],
    "additional_fields": {{"key": "value"}}
  }}
}}"""


def run_classification_agent(
    *,
    filename: str,
    file_type: str,
    extraction_method: str,
    extracted_text: str,
) -> ClassificationResult:
    """Execute Agent 1 on extracted document text."""
    truncated_text = extracted_text[:18000]
    user_prompt = (
        f"Filename: {filename}\n"
        f"File Format: {file_type}\n"
        f"Extraction Method: {extraction_method}\n\n"
        f"--- EXTRACTED DOCUMENT TEXT ---\n{truncated_text}\n"
    )
    return gemini_service.generate_structured(
        agent_name="Document Classification Agent",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=ClassificationResult,
    )
