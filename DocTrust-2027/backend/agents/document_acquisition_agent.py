"""Agent 1: Document Acquisition Agent."""

from __future__ import annotations

from datetime import datetime, timezone
from typing import Tuple

from schemas import DocumentAcquisitionResult
from services.document_processor import (
    AcquiredFilePayload,
    acquire_and_store_upload,
)


def run_document_acquisition_agent(
    *,
    filename: str,
    content: bytes,
) -> Tuple[DocumentAcquisitionResult, AcquiredFilePayload]:
    """Validate file format/size/signature, assign unique ID, and store safely."""
    acquired = acquire_and_store_upload(filename=filename, content=content)
    result = DocumentAcquisitionResult(
        file_id=acquired.file_id,
        filename=acquired.original_filename,
        stored_filename=acquired.stored_filename,
        file_extension=acquired.file_extension,
        file_type=acquired.file_type,
        file_size_bytes=acquired.file_size_bytes,
        sha256_hash=acquired.sha256_hash,
        validation_status="VALIDATED",
        checks_passed=acquired.checks_passed,
        acquired_at=datetime.now(timezone.utc),
    )
    return result, acquired
