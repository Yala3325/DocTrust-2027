"""Document validation, storage, and text/OCR extraction service for DocTrust 2027."""

from __future__ import annotations

import io
import logging
import os
import re
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import fitz  # PyMuPDF
import numpy as np
from PIL import Image, ImageOps, UnidentifiedImageError

logger = logging.getLogger("doctrust.document_processor")

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR") or BASE_DIR)
UPLOADS_DIR = DATA_DIR / "uploads"
UPLOADS_DIR.mkdir(parents=True, exist_ok=True)

ALLOWED_EXTENSIONS = {".pdf", ".jpg", ".jpeg", ".png", ".txt"}
MAX_FILE_SIZE_MB = int(os.getenv("MAX_FILE_SIZE_MB", "10"))
MAX_FILE_SIZE_BYTES = MAX_FILE_SIZE_MB * 1024 * 1024

_ocr_lock = threading.Lock()
_ocr_reader: Optional[Any] = None


class DocumentValidationError(Exception):
    """Raised when an uploaded file fails security, format, or content checks."""

    def __init__(self, message: str, status_code: int = 400):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


class DocumentProcessingError(Exception):
    """Raised when text extraction or OCR fails unexpectedly."""

    def __init__(self, message: str, status_code: int = 422):
        super().__init__(message)
        self.message = message
        self.status_code = status_code


@dataclass
class ProcessedDocument:
    """Validated and extracted document payload ready for multi-agent analysis."""

    file_id: str
    original_filename: str
    stored_filename: str
    stored_path: Path
    file_extension: str
    file_type: str
    file_size_bytes: int
    extraction_method: str
    page_count: int
    extracted_text: str


def sanitize_filename(filename: str) -> str:
    """Sanitize a filename to remove path traversal and unsafe characters."""
    base_name = Path(filename or "document").name
    cleaned = re.sub(r"[^A-Za-z0-9._-]", "_", base_name).strip("._")
    if not cleaned:
        cleaned = "document"
    return cleaned[:150]


def check_ocr_availability() -> Tuple[bool, str]:
    """Verify whether EasyOCR and image/PDF dependencies are importable."""
    try:
        import easyocr  # noqa: F401
        import fitz as _fitz  # noqa: F401
        from PIL import Image as _Image  # noqa: F401
        import numpy as _np  # noqa: F401

        return True, "EasyOCR and PyMuPDF available"
    except Exception as exc:
        return False, f"OCR unavailable: {exc}"


def get_ocr_reader() -> Any:
    """Lazily initialize and cache the EasyOCR reader instance."""
    global _ocr_reader
    with _ocr_lock:
        if _ocr_reader is None:
            import easyocr

            logger.info("Initializing EasyOCR reader (en)...")
            _ocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
            logger.info("EasyOCR reader initialized.")
        return _ocr_reader


def _validate_magic_bytes(content: bytes, ext: str) -> None:
    """Verify actual file bytes match the declared extension."""
    if ext == ".pdf":
        if not content.lstrip().startswith(b"%PDF-"):
            raise DocumentValidationError(
                "Invalid PDF signature: file content does not match .pdf format."
            )
    elif ext == ".png":
        if not content.startswith(b"\x89PNG\r\n\x1a\n"):
            raise DocumentValidationError(
                "Invalid PNG signature: file content does not match .png format."
            )
    elif ext in {".jpg", ".jpeg"}:
        if not content.startswith(b"\xff\xd8\xff"):
            raise DocumentValidationError(
                "Invalid JPEG signature: file content does not match .jpg/.jpeg format."
            )
    elif ext == ".txt":
        if b"\x00" in content[:8192]:
            raise DocumentValidationError(
                "Invalid TXT file: binary content detected inside text file."
            )


def _run_easyocr_on_array(image_array: np.ndarray) -> str:
    """Run EasyOCR on an RGB numpy array and join detected text lines."""
    reader = get_ocr_reader()
    results: List[Any] = reader.readtext(image_array, detail=0, paragraph=True)
    lines = [str(line).strip() for line in results if str(line).strip()]
    return "\n".join(lines)


def _extract_pdf_text(content: bytes) -> Tuple[str, int, str]:
    """Extract text page-by-page from a PDF, falling back to EasyOCR on scanned pages."""
    try:
        doc = fitz.open(stream=content, filetype="pdf")
    except Exception as exc:
        raise DocumentProcessingError(
            f"Unable to open PDF file; it may be corrupted or unsupported ({exc})."
        ) from exc

    if doc.needs_pass:
        doc.close()
        raise DocumentValidationError(
            "Encrypted/password-protected PDF files are not supported."
        )

    page_count = len(doc)
    if page_count == 0:
        doc.close()
        raise DocumentValidationError("PDF contains zero pages.")

    page_texts: List[str] = []
    used_pymupdf = False
    used_ocr = False

    try:
        for index, page in enumerate(doc):
            raw_text = (page.get_text("text") or "").strip()
            if len(raw_text) >= 15:
                used_pymupdf = True
                page_texts.append(f"--- Page {index + 1} ---\n{raw_text}")
            else:
                # Render scanned or image-only PDF page at ~180 DPI for OCR
                pix = page.get_pixmap(matrix=fitz.Matrix(2.0, 2.0), alpha=False)
                img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                ocr_text = _run_easyocr_on_array(np.array(img)).strip()
                if ocr_text:
                    used_ocr = True
                    page_texts.append(f"--- Page {index + 1} (OCR) ---\n{ocr_text}")
                elif raw_text:
                    used_pymupdf = True
                    page_texts.append(f"--- Page {index + 1} ---\n{raw_text}")
    finally:
        doc.close()

    combined = "\n\n".join(page_texts).strip()
    if used_pymupdf and used_ocr:
        method = "PyMuPDF + EasyOCR (Hybrid)"
    elif used_ocr:
        method = "EasyOCR (Scanned PDF)"
    else:
        method = "PyMuPDF"

    return combined, page_count, method


def _extract_image_text(content: bytes) -> Tuple[str, int, str]:
    """Validate an image via Pillow and extract text using EasyOCR."""
    try:
        with Image.open(io.BytesIO(content)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(content)) as img:
            normalized = ImageOps.exif_transpose(img).convert("RGB")
            image_array = np.array(normalized)
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise DocumentProcessingError(
            f"Corrupted or unreadable image file ({exc})."
        ) from exc

    extracted = _run_easyocr_on_array(image_array).strip()
    return extracted, 1, "EasyOCR"


def _extract_txt_text(content: bytes) -> Tuple[str, int, str]:
    """Decode UTF-8 text document cleanly."""
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        try:
            text = content.decode("utf-8-sig")
        except UnicodeDecodeError:
            raise DocumentValidationError(
                f"TXT file must be valid UTF-8 encoded text ({exc})."
            ) from exc

    return text.strip(), 1, "UTF-8 Text Reader"


def validate_and_process_document(
    filename: str,
    content: bytes,
) -> ProcessedDocument:
    """Validate uploaded bytes, persist safely, and extract readable text."""
    if not filename:
        raise DocumentValidationError("Filename is missing.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        allowed_list = ", ".join(sorted(ALLOWED_EXTENSIONS))
        raise DocumentValidationError(
            f"Unsupported file type '{ext or 'unknown'}'. Allowed types: {allowed_list}."
        )

    if not content or len(content) == 0:
        raise DocumentValidationError("Uploaded file is empty (0 bytes).")

    if len(content) > MAX_FILE_SIZE_BYTES:
        raise DocumentValidationError(
            f"File exceeds maximum allowed size of {MAX_FILE_SIZE_MB} MB."
        )

    _validate_magic_bytes(content, ext)

    if ext == ".pdf":
        extracted_text, page_count, extraction_method = _extract_pdf_text(content)
        file_type = "PDF"
    elif ext in {".jpg", ".jpeg", ".png"}:
        extracted_text, page_count, extraction_method = _extract_image_text(content)
        file_type = ext.lstrip(".").upper()
    elif ext == ".txt":
        extracted_text, page_count, extraction_method = _extract_txt_text(content)
        file_type = "TXT"
    else:
        raise DocumentValidationError(f"Unsupported extension: {ext}")

    if not extracted_text or not extracted_text.strip():
        raise DocumentValidationError(
            "No readable text could be extracted from this document. Empty or blank documents are rejected."
        )

    file_id = uuid.uuid4().hex
    safe_original = sanitize_filename(filename)
    stored_filename = f"{file_id}_{safe_original}"
    stored_path = UPLOADS_DIR / stored_filename

    stored_path.write_bytes(content)

    return ProcessedDocument(
        file_id=file_id,
        original_filename=Path(filename).name,
        stored_filename=stored_filename,
        stored_path=stored_path,
        file_extension=ext,
        file_type=file_type,
        file_size_bytes=len(content),
        extraction_method=extraction_method,
        page_count=page_count,
        extracted_text=extracted_text,
    )


def remove_uploaded_file(stored_filename: Optional[str]) -> bool:
    """Safely remove an uploaded file from the uploads directory."""
    if not stored_filename:
        return False
    target = (UPLOADS_DIR / Path(stored_filename).name).resolve()
    if target.parent != UPLOADS_DIR.resolve():
        return False
    if target.exists() and target.is_file():
        target.unlink()
        return True
    return False
