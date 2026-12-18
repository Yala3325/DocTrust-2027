"""Agent 2: OCR and Text Extraction Agent."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from schemas import DocumentAcquisitionResult, OCRExtractionResult
from services.document_processor import (
    UPLOADS_DIR,
    DocumentValidationError,
    clean_extracted_text,
    extract_image_text,
    extract_pdf_text,
    extract_txt_text,
)


def run_ocr_extraction_agent(
    *,
    acquisition: DocumentAcquisitionResult,
    raw_bytes: Optional[bytes] = None,
) -> OCRExtractionResult:
    """Extract text via PyMuPDF / EasyOCR / UTF-8, clean text, and detect extraction issues."""
    content = raw_bytes
    if content is None:
        stored_path = (UPLOADS_DIR / Path(acquisition.stored_filename).name).resolve()
        content = stored_path.read_bytes()

    ext = acquisition.file_extension.lower()
    if ext == ".pdf":
        raw_text, page_count, method, warnings = extract_pdf_text(content)
    elif ext in {".jpg", ".jpeg", ".png"}:
        raw_text, page_count, method, warnings = extract_image_text(content)
    elif ext == ".txt":
        raw_text, page_count, method, warnings = extract_txt_text(content)
    else:
        raise DocumentValidationError(f"Unsupported extension '{ext}' in OCR agent.")

    cleaned_text, preprocessing_applied = clean_extracted_text(raw_text)
    if not cleaned_text or not cleaned_text.strip():
        raise DocumentValidationError(
            "No readable text could be extracted from this document. Empty or blank documents are rejected."
        )

    words = [w for w in cleaned_text.split() if w]
    status = "PARTIAL" if warnings else "SUCCESS"

    return OCRExtractionResult(
        file_id=acquisition.file_id,
        extraction_method=method,
        page_count=page_count,
        raw_character_count=len(raw_text),
        cleaned_character_count=len(cleaned_text),
        word_count=len(words),
        preprocessing_applied=preprocessing_applied,
        extraction_warnings=warnings,
        extraction_status=status,
        cleaned_text=cleaned_text,
        text_preview=cleaned_text[:1000],
    )
