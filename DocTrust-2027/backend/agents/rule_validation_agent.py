"""Agent 4: Rule Validation Agent (GovTrust 2027 deterministic rule engine)."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone
from typing import Dict, List, Optional, Tuple

from schemas import (
    InformationExtractionResult,
    OCRExtractionResult,
    RuleCheckItem,
    RuleValidationResult,
)

# Verhoeff tables for 12-digit Aadhaar checksum verification
_VERHOEFF_D = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 2, 3, 4, 0, 6, 7, 8, 9, 5),
    (2, 3, 4, 0, 1, 7, 8, 9, 5, 6),
    (3, 4, 0, 1, 2, 8, 9, 5, 6, 7),
    (4, 0, 1, 2, 3, 9, 5, 6, 7, 8),
    (5, 9, 8, 7, 6, 0, 4, 3, 2, 1),
    (6, 5, 9, 8, 7, 1, 0, 4, 3, 2),
    (7, 6, 5, 9, 8, 2, 1, 0, 4, 3),
    (8, 7, 6, 5, 9, 3, 2, 1, 0, 4),
    (9, 8, 7, 6, 5, 4, 3, 2, 1, 0),
)
_VERHOEFF_P = (
    (0, 1, 2, 3, 4, 5, 6, 7, 8, 9),
    (1, 5, 7, 6, 2, 8, 3, 0, 9, 4),
    (5, 8, 0, 3, 7, 9, 6, 1, 4, 2),
    (8, 9, 1, 6, 0, 4, 3, 5, 2, 7),
    (9, 4, 5, 3, 1, 2, 6, 8, 7, 0),
    (4, 2, 8, 6, 5, 7, 3, 9, 0, 1),
    (2, 7, 9, 3, 8, 0, 6, 4, 1, 5),
    (7, 0, 4, 6, 9, 1, 3, 2, 5, 8),
)


def is_valid_verhoeff(number_str: str) -> bool:
    """Verify mathematical Verhoeff checksum on a 12-digit Aadhaar number."""
    c = 0
    for idx, ch in enumerate(reversed(number_str)):
        c = _VERHOEFF_D[c][_VERHOEFF_P[idx % 8][int(ch)]]
    return c == 0


CATEGORY_MANDATORY_RULES: Dict[str, List[Tuple[str, Tuple[str, ...]]]] = {
    "Aadhaar Card": [
        ("Cardholder Full Name", ("names",)),
        ("12-Digit Aadhaar / VID Number", ("document_identifiers",)),
        ("Date / Year of Birth", ("dates",)),
        ("Issuing Authority (UIDAI)", ("issuing_authorities",)),
    ],
    "PAN Card": [
        ("Cardholder Name", ("names",)),
        ("10-Character PAN", ("document_identifiers",)),
        ("Date of Birth / Incorporation", ("dates",)),
        ("Income Tax Department Authority", ("issuing_authorities",)),
    ],
    "Passport": [
        ("Passport Holder Name", ("names",)),
        ("Passport Number", ("document_identifiers",)),
        ("DOB / Issue / Expiry Dates", ("dates",)),
        ("Issuing Authority", ("issuing_authorities",)),
    ],
    "Driving Licence": [
        ("Licence Holder Name", ("names",)),
        ("Driving Licence Number", ("document_identifiers",)),
        ("DOB / Issue / Validity Dates", ("dates",)),
        ("Issuing RTO / Transport Authority", ("issuing_authorities",)),
        ("Holder Address", ("addresses",)),
    ],
    "Educational Certificates": [
        ("Student / Candidate Name", ("names",)),
        ("Institution / University / Board", ("issuing_authorities",)),
        ("Roll / Registration / Certificate ID", ("document_identifiers",)),
        ("Grades / Marks / CGPA", ("amounts",)),
        ("Issue / Result Date", ("dates",)),
    ],
    "Income Certificates": [
        ("Applicant / Beneficiary Name", ("names",)),
        ("Annual Income Amount", ("amounts",)),
        ("Revenue Issuing Authority", ("issuing_authorities",)),
        ("Certificate / Reference Number", ("document_identifiers",)),
        ("Issue / Validity Date", ("dates",)),
        ("Applicant Address", ("addresses",)),
    ],
    "Other documents": [
        ("Named Party / Authority", ("names", "issuing_authorities")),
        ("Document Dates", ("dates",)),
    ],
}

PLACEHOLDER_PATTERNS = [
    (re.compile(r"\btbd\b", re.IGNORECASE), "Placeholder token 'TBD'"),
    (re.compile(r"\blorem\s+ipsum\b", re.IGNORECASE), "Placeholder text 'Lorem ipsum'"),
    (re.compile(r"\bsample\s+document\b", re.IGNORECASE), "Marker 'Sample document'"),
    (re.compile(r"\bdo\s+not\s+use\b", re.IGNORECASE), "Marker 'Do not use'"),
    (re.compile(r"\b0000[\s-]?0000[\s-]?0000\b"), "Dummy all-zero 12-digit sequence"),
    (re.compile(r"\b1234[\s-]?5678[\s-]?9012\b"), "Dummy sequential Aadhaar '1234 5678 9012'"),
    (re.compile(r"\bABCDE1234F\b", re.IGNORECASE), "Dummy sample PAN 'ABCDE1234F'"),
]

DATE_FORMATS = [
    "%Y-%m-%d",
    "%Y/%m/%d",
    "%d-%m-%Y",
    "%d/%m/%Y",
    "%m/%d/%Y",
    "%B %d, %Y",
    "%b %d, %Y",
    "%d %B %Y",
    "%d %b %Y",
]

PAN_RE = re.compile(r"\b([A-Z]{5}[0-9]{4}[A-Z])\b")
PAN_VALID_4TH = set("PCHABGJLFT")
AADHAAR_RE = re.compile(r"(?<!\d)(\d{4}[\s-]?\d{4}[\s-]?\d{4})(?!\d)")
PASSPORT_RE = re.compile(r"\b([A-Z][0-9]{7})\b")
DL_RE = re.compile(r"\b([A-Z]{2}[-\s]?[0-9]{2}[-\s]?(?:19|20)[0-9]{2}[-\s]?[0-9]{6,7})\b")


def _extract_parsed_dates(date_strings: List[str]) -> List[Tuple[str, Optional[date]]]:
    parsed: List[Tuple[str, Optional[date]]] = []
    date_token_re = re.compile(
        r"\b(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/]\d{1,2}[-/]\d{4}|[A-Za-z]{3,9}\s+\d{1,2},\s*\d{4}|\d{1,2}\s+[A-Za-z]{3,9}\s+\d{4})\b"
    )
    for raw in date_strings:
        matches = date_token_re.findall(raw)
        if not matches:
            parsed.append((raw, None))
            continue
        for token in matches:
            dt_obj: Optional[date] = None
            for fmt in DATE_FORMATS:
                try:
                    dt_obj = datetime.strptime(token.strip(), fmt).date()
                    break
                except ValueError:
                    continue
            parsed.append((raw, dt_obj))
    return parsed


def _run_category_format_checks(
    category: str,
    info: InformationExtractionResult,
    cleaned_text: str,
    rule_checks: List[RuleCheckItem],
    logical_issues: List[str],
) -> None:
    """Execute document-specific structural and checksum validations."""
    combined_id_blob = " ".join(info.extracted_fields.document_identifiers) + "\n" + cleaned_text

    if category == "Aadhaar Card":
        raw_matches = AADHAAR_RE.findall(combined_id_blob)
        digits_list = [re.sub(r"\D", "", m) for m in raw_matches]
        # Exclude 16-digit VID slices or obvious all-zero placeholders handled elsewhere
        candidates = [d for d in dict.fromkeys(digits_list) if len(d) == 12]
        if not candidates:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-AAD-01",
                    rule_name="Aadhaar 12-Digit & Verhoeff Check",
                    category=category,
                    status="WARNING",
                    details="No unmasked 12-digit Aadhaar number detected (may be masked XXXX or OCR-obscured).",
                )
            )
        else:
            aadhaar = candidates[0]
            if aadhaar[0] in {"0", "1"}:
                msg = f"Aadhaar candidate '{aadhaar[:4]}****{aadhaar[-4:]}' starts with invalid digit '{aadhaar[0]}'."
                logical_issues.append(msg)
                rule_checks.append(
                    RuleCheckItem(
                        rule_id="GOV-AAD-01",
                        rule_name="Aadhaar 12-Digit & Verhoeff Check",
                        category=category,
                        status="FAILED",
                        details=msg,
                    )
                )
            elif not is_valid_verhoeff(aadhaar):
                msg = f"12-digit Aadhaar candidate fails Verhoeff mathematical checksum."
                logical_issues.append(msg)
                rule_checks.append(
                    RuleCheckItem(
                        rule_id="GOV-AAD-01",
                        rule_name="Aadhaar 12-Digit & Verhoeff Check",
                        category=category,
                        status="FAILED",
                        details=msg,
                    )
                )
            else:
                rule_checks.append(
                    RuleCheckItem(
                        rule_id="GOV-AAD-01",
                        rule_name="Aadhaar 12-Digit & Verhoeff Check",
                        category=category,
                        status="PASSED",
                        details="12-digit Aadhaar format and Verhoeff checksum validated (structural check only).",
                    )
                )

    elif category == "PAN Card":
        pan_matches = PAN_RE.findall(combined_id_blob.upper())
        if not pan_matches:
            msg = "No valid 10-character PAN matching [A-Z]{5}[0-9]{4}[A-Z] was found."
            logical_issues.append(msg)
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-PAN-01",
                    rule_name="PAN Format & Entity Code Check",
                    category=category,
                    status="FAILED",
                    details=msg,
                )
            )
        else:
            pan = pan_matches[0]
            fourth_char = pan[3]
            if fourth_char not in PAN_VALID_4TH:
                msg = f"PAN '{pan[:5]}****{pan[-1]}' has invalid 4th holder-type character '{fourth_char}'."
                logical_issues.append(msg)
                rule_checks.append(
                    RuleCheckItem(
                        rule_id="GOV-PAN-01",
                        rule_name="PAN Format & Entity Code Check",
                        category=category,
                        status="FAILED",
                        details=msg,
                    )
                )
            else:
                rule_checks.append(
                    RuleCheckItem(
                        rule_id="GOV-PAN-01",
                        rule_name="PAN Format & Entity Code Check",
                        category=category,
                        status="PASSED",
                        details=f"PAN syntax and holder type code '{fourth_char}' validated.",
                    )
                )

    elif category == "Passport":
        pp_matches = PASSPORT_RE.findall(combined_id_blob.upper())
        has_mrz = "P<" in cleaned_text.upper()
        if not pp_matches:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-PSP-01",
                    rule_name="Passport Number & MRZ Structure",
                    category=category,
                    status="WARNING",
                    details="Standard [A-Z][0-9]{7} passport number format not clearly detected in extracted text.",
                )
            )
        else:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-PSP-01",
                    rule_name="Passport Number & MRZ Structure",
                    category=category,
                    status="PASSED",
                    details=(
                        "Passport number format validated"
                        + (" and MRZ prefix 'P<' detected." if has_mrz else " (no MRZ block extracted).")
                    ),
                )
            )

    elif category == "Driving Licence":
        dl_matches = DL_RE.findall(combined_id_blob.upper())
        if not dl_matches:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-DL-01",
                    rule_name="Driving Licence Number Format",
                    category=category,
                    status="WARNING",
                    details="Standard State-RTO-Year-Serial DL pattern ([A-Z]{2}NNYYYYNNNNNNN) not strictly matched.",
                )
            )
        else:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-DL-01",
                    rule_name="Driving Licence Number Format",
                    category=category,
                    status="PASSED",
                    details=f"Detected valid State-RTO-Year Driving Licence identifier structure.",
                )
            )

    elif category == "Income Certificates":
        rev_keywords = ("tehsildar", "tahsildar", "revenue", "taluk", "mandal", "magistrate", "collector", "sdm")
        has_rev_auth = any(k in cleaned_text.lower() for k in rev_keywords)
        if not has_rev_auth:
            msg = "No recognized Revenue Authority designation (e.g., Tehsildar/Revenue Officer/SDM) detected."
            logical_issues.append(msg)
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-INC-01",
                    rule_name="Revenue Authority Designation Check",
                    category=category,
                    status="WARNING",
                    details=msg,
                )
            )
        else:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="GOV-INC-01",
                    rule_name="Revenue Authority Designation Check",
                    category=category,
                    status="PASSED",
                    details="Recognized Revenue Department issuing designation found in text.",
                )
            )


def run_rule_validation_agent(
    *,
    information_extraction: InformationExtractionResult,
    ocr_extraction: OCRExtractionResult,
) -> RuleValidationResult:
    """Validate structured fields against government & category-specific rules."""
    category = information_extraction.category
    fields = information_extraction.extracted_fields
    cleaned_text = ocr_extraction.cleaned_text

    mandatory_rules = CATEGORY_MANDATORY_RULES.get(
        category, CATEGORY_MANDATORY_RULES["Other documents"]
    )

    rule_checks: List[RuleCheckItem] = []
    mandatory_fields_checked: List[str] = []
    missing_mandatory_fields: List[str] = []
    date_validation_issues: List[str] = []
    logical_constraint_issues: List[str] = []

    # 1. Mandatory field checks
    for idx, (label, attr_names) in enumerate(mandatory_rules, start=1):
        mandatory_fields_checked.append(label)
        has_value = any(bool(getattr(fields, attr, [])) for attr in attr_names)
        if has_value:
            rule_checks.append(
                RuleCheckItem(
                    rule_id=f"REQ-{idx:02d}",
                    rule_name=f"Mandatory Field: {label}",
                    category=category,
                    status="PASSED",
                    details=f"Verified presence of {label.lower()} in extracted fields.",
                )
            )
        else:
            missing_mandatory_fields.append(label)
            rule_checks.append(
                RuleCheckItem(
                    rule_id=f"REQ-{idx:02d}",
                    rule_name=f"Mandatory Field: {label}",
                    category=category,
                    status="FAILED",
                    details=f"Expected mandatory field '{label}' was not found for category '{category}'.",
                )
            )

    for item in information_extraction.missing_or_incomplete_fields:
        if item not in missing_mandatory_fields:
            missing_mandatory_fields.append(item)

    # 2. Category-specific format & checksum checks (Aadhaar/PAN/Passport/DL/Income)
    _run_category_format_checks(
        category=category,
        info=information_extraction,
        cleaned_text=cleaned_text,
        rule_checks=rule_checks,
        logical_issues=logical_constraint_issues,
    )

    # 3. Date format & temporal logic checks
    today = datetime.now(timezone.utc).date()
    parsed_dates = _extract_parsed_dates(fields.dates)
    if not fields.dates:
        date_validation_issues.append("No date strings detected to validate temporal constraints.")
        rule_checks.append(
            RuleCheckItem(
                rule_id="DATE-01",
                rule_name="Date Format & Temporal Logic",
                category=category,
                status="WARNING",
                details="No explicit dates were extracted for format verification.",
            )
        )
    else:
        unparseable = [raw for raw, dt in parsed_dates if dt is None]
        future_issue_dates = [
            (raw, dt)
            for raw, dt in parsed_dates
            if dt is not None
            and dt > today
            and any(k in raw.lower() for k in ("issue", "issued", "dob", "birth", "award", "grad", "date"))
            and not any(k in raw.lower() for k in ("due", "expir", "valid", "end"))
        ]
        # Check issue date vs expiry/valid-till ordering if both labeled
        issue_dts = [
            dt for raw, dt in parsed_dates
            if dt is not None and any(k in raw.lower() for k in ("issue", "issued"))
        ]
        expiry_dts = [
            dt for raw, dt in parsed_dates
            if dt is not None and any(k in raw.lower() for k in ("expir", "valid till", "valid upto", "validity"))
        ]
        reversed_validity = bool(
            issue_dts and expiry_dts and min(expiry_dts) <= max(issue_dts)
        )

        if unparseable:
            date_validation_issues.append(
                f"Unrecognized or partial date format(s): {', '.join(unparseable[:3])}"
            )
        if future_issue_dates:
            formatted = ", ".join(f"{raw} ({dt.isoformat()})" for raw, dt in future_issue_dates[:3])
            date_validation_issues.append(
                f"Issuance/birth date appears in the future relative to {today.isoformat()}: {formatted}"
            )
        if reversed_validity:
            date_validation_issues.append(
                "Expiry/validity date is earlier than or equal to the issue date."
            )

        if date_validation_issues:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="DATE-01",
                    rule_name="Date Format & Temporal Logic",
                    category=category,
                    status="FAILED" if (future_issue_dates or reversed_validity) else "WARNING",
                    details=" | ".join(date_validation_issues),
                )
            )
        else:
            rule_checks.append(
                RuleCheckItem(
                    rule_id="DATE-01",
                    rule_name="Date Format & Temporal Logic",
                    category=category,
                    status="PASSED",
                    details=f"Validated {len(parsed_dates)} extracted date reference(s) with consistent timeline.",
                )
            )

    # 4. Placeholder & dummy value check
    placeholder_hits = [
        desc for pattern, desc in PLACEHOLDER_PATTERNS if pattern.search(cleaned_text)
    ]
    if placeholder_hits:
        msg = f"Template/placeholder markers detected: {', '.join(placeholder_hits)}"
        logical_constraint_issues.append(msg)
        rule_checks.append(
            RuleCheckItem(
                rule_id="LOGIC-01",
                rule_name="Placeholder & Dummy Value Check",
                category=category,
                status="FAILED",
                details=msg,
            )
        )
    else:
        rule_checks.append(
            RuleCheckItem(
                rule_id="LOGIC-01",
                rule_name="Placeholder & Dummy Value Check",
                category=category,
                status="PASSED",
                details="No dummy/placeholder values (TBD, sample IDs, all-zero sequences) found.",
            )
        )

    # 5. Numerical & academic grade scale bounds
    gpa_matches = re.findall(
        r"(?:CGPA|GPA)\s*[:=\-]?\s*(\d+(?:\.\d+)?)\s*(?:/\s*(\d+(?:\.\d+)?))?",
        cleaned_text,
        flags=re.IGNORECASE,
    )
    for val_str, scale_str in gpa_matches:
        try:
            val = float(val_str)
            scale = float(scale_str) if scale_str else (10.0 if val > 4.5 else 4.0)
            if val > scale or val < 0:
                logical_constraint_issues.append(
                    f"Academic score {val} exceeds declared or standard scale {scale}."
                )
        except ValueError:
            continue

    neg_amount_matches = re.findall(
        r"(?:annual\s+income|total\s+income|total\s+amount|amount\s+due)\s*[:\-]?\s*-\s*(?:INR|Rs\.?|USD|\$)?\s*\d",
        cleaned_text,
        flags=re.IGNORECASE,
    )
    if neg_amount_matches:
        logical_constraint_issues.append(
            "Negative income or total monetary figure detected."
        )

    if any("exceeds" in issue or "Negative" in issue for issue in logical_constraint_issues):
        rule_checks.append(
            RuleCheckItem(
                rule_id="LOGIC-02",
                rule_name="Numerical & Grade Bounds Check",
                category=category,
                status="FAILED",
                details=" ".join(
                    i for i in logical_constraint_issues if "exceeds" in i or "Negative" in i
                ),
            )
        )
    else:
        rule_checks.append(
            RuleCheckItem(
                rule_id="LOGIC-02",
                rule_name="Numerical & Grade Bounds Check",
                category=category,
                status="PASSED",
                details="No out-of-range grades or negative monetary values detected.",
            )
        )

    rules_checked = len(rule_checks)
    rules_passed = sum(1 for c in rule_checks if c.status == "PASSED")
    rules_failed = sum(1 for c in rule_checks if c.status == "FAILED")
    has_warnings = any(c.status == "WARNING" for c in rule_checks)

    if rules_failed > 0:
        validation_status = "INVALID"
    elif has_warnings or missing_mandatory_fields:
        validation_status = "WARNINGS"
    else:
        validation_status = "VALID"

    summary = (
        f"Executed {rules_checked} validation rules for {category}: "
        f"{rules_passed} passed, {rules_failed} failed"
        + (f", {len(missing_mandatory_fields)} missing/incomplete field(s)." if missing_mandatory_fields else ".")
    )

    return RuleValidationResult(
        document_category=category,
        validation_status=validation_status,
        rules_checked=rules_checked,
        rules_passed=rules_passed,
        rules_failed=rules_failed,
        mandatory_fields_checked=mandatory_fields_checked,
        missing_mandatory_fields=missing_mandatory_fields,
        date_validation_issues=date_validation_issues,
        logical_constraint_issues=logical_constraint_issues,
        rule_checks=rule_checks,
        summary=summary,
    )
