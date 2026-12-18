"""Agent 3: Information Extraction Agent (GovTrust 2027)."""

from __future__ import annotations

from schemas import (
    DOCUMENT_CATEGORIES,
    DocumentAcquisitionResult,
    InformationExtractionResult,
    OCRExtractionResult,
)
from services.gemini_service import gemini_service

SYSTEM_PROMPT = f"""You are Agent 3 (Information Extraction Agent) in GovTrust 2027, an explainable multi-agent AI framework for intelligent government document verification.
Your task is to classify the uploaded document and extract structured JSON fields from the cleaned OCR text produced by Agent 2.

You MUST choose `category` strictly from this list:
{DOCUMENT_CATEGORIES}

Target Government & Academic Document Categories:
- "Aadhaar Card": UIDAI 12-digit Aadhaar identity cards/letters (extract Aadhaar/VID, Name, DOB/YOB, Gender, Address, S/O or C/O).
- "PAN Card": Income Tax Department Permanent Account Number cards (extract 10-char PAN, Name, Father's Name, DOB/Incorporation Date).
- "Passport": Travel passports including MRZ lines (extract Passport Number, Surname/Given Name, Nationality, DOB, Issue Date, Expiry Date, Place of Birth/Issue).
- "Driving Licence": State RTO Driving Licences (extract DL Number, Holder Name, DOB, Issue Date, Validity Dates, Vehicle Class, RTO/Issuing Authority, Address).
- "Educational Certificates": Degree certificates, provisional certificates, marksheets, diplomas, transcripts (extract Student Name, Roll/Reg No, Institution/Board, Degree/Course, CGPA/GPA/Percentage/Marks, Issue/Result Date).
- "Income Certificates": Revenue/Tehsildar income certificates (extract Applicant Name, Annual Income numeric & in words, Issuing Revenue Authority/Tehsildar, Certificate ID, Issue/Validity Date, Address).
- "Other documents": Any document outside the six primary categories above.

Guidelines:
- Identify the specific `document_type` (e.g., "Aadhaar Card", "Individual PAN Card", "Indian Passport", "State Driving Licence", "B.Tech Degree Certificate", "Tehsildar Income Certificate").
- Provide `purpose` and `classification_confidence` (0 to 100).
- Extract `extracted_fields` strictly using evidence present in the text (never invent or guess missing values):
  - `names`: holder, parent/guardian, or signatory names
  - `dates`: all dates found with context (e.g., "DOB: 1999-04-12", "Issue Date: 2025-03-10", "Valid Till: 2035-03-09")
  - `addresses`: residential or institutional addresses
  - `document_identifiers`: Aadhaar/VID, PAN, Passport No, DL No, Roll/Certificate/Serial numbers
  - `amounts`: annual income figures, grades, CGPA/GPA, marks, percentages, fees
  - `issuing_authorities`: UIDAI, Income Tax Dept, MEA, RTO, University/Board, Tehsildar/Revenue Office
  - `additional_fields`: flat string-to-string key/value pairs (e.g., Gender, Vehicle Class, Nationality, MRZ Line 1/2)
- List `missing_or_incomplete_fields` for standard fields expected in this document category that are absent or marked with placeholders (e.g., "TBD", "N/A", "XXXX").

Respond strictly as a single valid JSON object matching this schema:
{{
  "document_type": "string",
  "category": "one of the allowed categories",
  "purpose": "string",
  "classification_confidence": 94.0,
  "extracted_fields": {{
    "names": ["string"],
    "dates": ["string"],
    "addresses": ["string"],
    "document_identifiers": ["string"],
    "amounts": ["string"],
    "issuing_authorities": ["string"],
    "additional_fields": {{"key": "value"}}
  }},
  "missing_or_incomplete_fields": ["string"]
}}"""


def run_information_extraction_agent(
    *,
    acquisition: DocumentAcquisitionResult,
    ocr_extraction: OCRExtractionResult,
) -> InformationExtractionResult:
    """Execute Agent 3 on cleaned OCR text to produce structured government document JSON."""
    truncated_text = ocr_extraction.cleaned_text[:18000]
    user_prompt = (
        f"Filename: {acquisition.filename}\n"
        f"File Format: {acquisition.file_type}\n"
        f"Extraction Method: {ocr_extraction.extraction_method}\n"
        f"Pages: {ocr_extraction.page_count} | Words: {ocr_extraction.word_count}\n\n"
        f"--- CLEANED DOCUMENT TEXT ---\n{truncated_text}\n"
    )
    return gemini_service.generate_structured(
        agent_name="Information Extraction Agent",
        system_prompt=SYSTEM_PROMPT,
        user_prompt=user_prompt,
        schema=InformationExtractionResult,
    )
