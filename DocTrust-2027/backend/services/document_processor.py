"""Document validation, storage, and low-level text/OCR extraction primitives for DocTrust 2027."""

from __future__ import annotations

import gc
import hashlib
import importlib.util
import io
import logging
import os
import re
import threading
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Any, List, Optional, Tuple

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
class AcquiredFilePayload:
    """Validated and persisted raw upload produced by Agent 1."""

    file_id: str
    original_filename: str
    stored_filename: str
    stored_path: Path
    file_extension: str
    file_type: str
    file_size_bytes: int
    sha256_hash: str
    checks_passed: List[str]
    raw_bytes: bytes


@dataclass
class ProcessedDocument:
    """Legacy combined payload retained for compatibility helpers and unit tests."""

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


def _get_linux_memory_limit_mb() -> Optional[float]:
    """Read container cgroup memory limit or host MemAvailable in MB on Linux."""
    candidates = (
        Path("/sys/fs/cgroup/memory.max"),
        Path("/sys/fs/cgroup/memory/memory.limit_in_bytes"),
    )
    for path in candidates:
        try:
            if path.exists():
                raw = path.read_text(encoding="utf-8").strip()
                if raw and raw != "max":
                    val = int(raw)
                    # Ignore absurd sentinel values like 9223372036854771712
                    if 0 < val < (1 << 50):
                        return val / (1024 * 1024)
        except Exception:
            pass

    try:
        meminfo = Path("/proc/meminfo")
        if meminfo.exists():
            for line in meminfo.read_text(encoding="utf-8").splitlines():
                if line.startswith("MemAvailable:"):
                    kb = int(line.split()[1])
                    return kb / 1024.0
    except Exception:
        pass
    return None


def _should_use_cloud_ocr() -> bool:
    """Choose low-memory Cloud Vision OCR on 512MB Render containers to prevent EasyOCR/PyTorch OOM restarts."""
    from services.gemini_service import is_gemini_configured

    mode = (os.getenv("OCR_ENGINE") or "auto").strip().lower()
    if mode == "easyocr":
        return False
    if mode in {"gemini", "cloud"}:
        return is_gemini_configured()

    if not is_gemini_configured():
        return False

    if (os.getenv("RENDER") or "").strip().lower() in {"true", "1", "yes"}:
        return True

    mem_mb = _get_linux_memory_limit_mb()
    if mem_mb is not None and mem_mb <= 1200.0:
        return True

    return False


def check_ocr_availability() -> Tuple[bool, str]:
    """Verify OCR readiness without loading heavy PyTorch weights into memory."""
    if _should_use_cloud_ocr():
        return True, "Cloud Vision OCR + PyMuPDF active (low-memory safe mode)"

    required = ("easyocr", "fitz", "PIL", "numpy")
    missing = [pkg for pkg in required if importlib.util.find_spec(pkg) is None]
    if missing:
        return False, f"OCR unavailable: missing {', '.join(missing)}"
    return True, "EasyOCR and PyMuPDF available"


def _resize_image_for_ocr(image: Image.Image, max_dim: int = 1600) -> Image.Image:
    """Downscale oversized images cleanly so OCR stays accurate without spiking container RAM."""
    width, height = image.size
    largest = max(width, height)
    if largest <= max_dim:
        return image
    scale = max_dim / float(largest)
    new_size = (max(1, int(width * scale)), max(1, int(height * scale)))
    return image.resize(new_size, Image.Resampling.LANCZOS)


def get_ocr_reader() -> Any:
    """Lazily initialize and cache the EasyOCR reader instance."""
    global _ocr_reader
    with _ocr_lock:
        if _ocr_reader is None:
            try:
                import easyocr

                try:
                    import torch

                    torch.set_num_threads(1)
                except Exception:
                    pass

                logger.info("Initializing EasyOCR reader (en)...")
                _ocr_reader = easyocr.Reader(["en"], gpu=False, verbose=False)
                logger.info("EasyOCR reader initialized.")
            except Exception as exc:
                raise DocumentProcessingError(
                    f"Unable to initialize OCR engine: {exc}", status_code=503
                ) from exc
        return _ocr_reader


def _run_cloud_vision_ocr(image: Image.Image) -> str:
    """Encode a Pillow RGB image as compressed JPEG and run Gemini Vision OCR (~0 MB model RAM)."""
    from services.gemini_service import GeminiExecutionError, gemini_service

    buf = io.BytesIO()
    image.save(buf, format="JPEG", quality=85, optimize=True)
    jpeg_bytes = buf.getvalue()
    buf.close()
    try:
        return gemini_service.extract_text_from_image_bytes(
            image_bytes=jpeg_bytes,
            mime_type="image/jpeg",
        )
    except GeminiExecutionError as exc:
        raise DocumentProcessingError(str(exc), status_code=502) from exc


def _ocr_pil_image(image: Image.Image) -> Tuple[str, str]:
    """Run OCR using Cloud Vision OCR on memory-limited containers or EasyOCR on high-RAM hosts."""
    from services.gemini_service import is_gemini_configured

    if _should_use_cloud_ocr():
        return _run_cloud_vision_ocr(image), "Gemini Vision OCR"

    try:
        return run_easyocr_on_array(np.array(image)), "EasyOCR"
    except DocumentProcessingError:
        if is_gemini_configured():
            logger.warning("EasyOCR failed; falling back to Gemini Vision OCR.")
            return _run_cloud_vision_ocr(image), "Gemini Vision OCR (Fallback)"
        raise
def validate_magic_bytes(content: bytes, ext: str) -> None:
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


def run_easyocr_on_array(image_array: np.ndarray) -> str:
    """Run EasyOCR on an RGB numpy array safely across concurrent requests."""
    reader = get_ocr_reader()
    try:
        with _ocr_lock:
            results: List[Any] = reader.readtext(image_array, detail=0, paragraph=True)
    except MemoryError as exc:
        raise DocumentProcessingError(
            "Insufficient server memory while running OCR on this image. Please upload a smaller image or text PDF.",
            status_code=503,
        ) from exc
    except Exception as exc:
        raise DocumentProcessingError(f"OCR processing failed: {exc}") from exc
    lines = [str(line).strip() for line in results if str(line).strip()]
    return "\n".join(lines)


def extract_pdf_text(content: bytes) -> Tuple[str, int, str, List[str]]:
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
    warnings: List[str] = []
    used_pymupdf = False
    used_ocr = False
    ocr_engine_label = "EasyOCR"

    try:
        for index, page in enumerate(doc):
            raw_text = (page.get_text("text") or "").strip()
            if len(raw_text) >= 15:
                used_pymupdf = True
                page_texts.append(f"--- Page {index + 1} ---\n{raw_text}")
            else:
                pix = page.get_pixmap(matrix=fitz.Matrix(1.5, 1.5), alpha=False)
                img = _resize_image_for_ocr(
                    Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
                )
                del pix
                ocr_text, ocr_engine_label = _ocr_pil_image(img)
                ocr_text = ocr_text.strip()
                del img
                if ocr_text:
                    used_ocr = True
                    page_texts.append(f"--- Page {index + 1} (OCR) ---\n{ocr_text}")
                elif raw_text:
                    used_pymupdf = True
                    page_texts.append(f"--- Page {index + 1} ---\n{raw_text}")
                else:
                    warnings.append(f"Page {index + 1} yielded no extractable text or OCR output.")
    finally:
        doc.close()
        if used_ocr:
            gc.collect()

    combined = "\n\n".join(page_texts).strip()
    if used_pymupdf and used_ocr:
        method = f"PyMuPDF + {ocr_engine_label} (Hybrid)"
    elif used_ocr:
        method = f"{ocr_engine_label} (Scanned PDF)"
    else:
        method = "PyMuPDF"

    return combined, page_count, method, warnings


def extract_image_text(content: bytes) -> Tuple[str, int, str, List[str]]:
    """Validate an image via Pillow and extract text using memory-safe OCR."""
    try:
        with Image.open(io.BytesIO(content)) as probe:
            probe.verify()
        with Image.open(io.BytesIO(content)) as img:
            normalized = _resize_image_for_ocr(ImageOps.exif_transpose(img).convert("RGB"))
            extracted, engine_label = _ocr_pil_image(normalized)
            extracted = extracted.strip()
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise DocumentProcessingError(
            f"Corrupted or unreadable image file ({exc})."
        ) from exc
    finally:
        gc.collect()

    warnings: List[str] = []
    if len(extracted) < 20:
        warnings.append("Very short OCR text extracted; image resolution or contrast may be low.")
    return extracted, 1, engine_label, warnings


def extract_txt_text(content: bytes) -> Tuple[str, int, str, List[str]]:
    """Decode UTF-8 text document cleanly."""
    warnings: List[str] = []
    try:
        text = content.decode("utf-8")
    except UnicodeDecodeError as exc:
        try:
            text = content.decode("utf-8-sig")
            warnings.append("Decoded UTF-8 with BOM header.")
        except UnicodeDecodeError:
            raise DocumentValidationError(
                f"TXT file must be valid UTF-8 encoded text ({exc})."
            ) from exc

    return text.strip(), 1, "UTF-8 Text Reader", warnings


def acquire_and_store_upload(filename: str, content: bytes) -> AcquiredFilePayload:
    """Validate uploaded bytes and store the file safely with a unique document ID."""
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

    validate_magic_bytes(content, ext)

    file_id = uuid.uuid4().hex
    safe_original = sanitize_filename(filename)
    stored_filename = f"{file_id}_{safe_original}"
    stored_path = UPLOADS_DIR / stored_filename
    stored_path.write_bytes(content)

    file_type = "PDF" if ext == ".pdf" else ("TXT" if ext == ".txt" else ext.lstrip(".").upper())
    sha256_hash = hashlib.sha256(content).hexdigest()

    checks_passed = [
        f"Extension validated ({ext})",
        f"File size validated ({len(content)} bytes <= {MAX_FILE_SIZE_MB} MB)",
        "Binary content signature verified",
        f"Unique document ID generated ({file_id[:12]}...)",
        "Stored safely without execution",
    ]

    return AcquiredFilePayload(
        file_id=file_id,
        original_filename=Path(filename).name,
        stored_filename=stored_filename,
        stored_path=stored_path,
        file_extension=ext,
        file_type=file_type,
        file_size_bytes=len(content),
        sha256_hash=sha256_hash,
        checks_passed=checks_passed,
        raw_bytes=content,
    )


def clean_extracted_text(raw_text: str) -> Tuple[str, List[str]]:
    """Preprocess and clean raw extracted/OCR text for downstream LLM agents."""
    applied: List[str] = []
    cleaned = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    if "\r" in raw_text:
        applied.append("Normalized line endings")

    # Strip non-printable control characters except newline and tab
    stripped = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", cleaned)
    if stripped != cleaned:
        applied.append("Removed non-printable control characters")
    cleaned = stripped

    # Collapse repeated spaces/tabs per line and excessive blank lines
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in cleaned.split("\n")]
    normalized_lines = "\n".join(lines)
    collapsed = re.sub(r"\n{3,}", "\n\n", normalized_lines).strip()
    applied.append("Collapsed redundant whitespace and blank lines")

    return collapsed, applied


def validate_and_process_document(filename: str, content: bytes) -> ProcessedDocument:
    """Acquire, validate, extract, and clean a document (legacy compatibility helper)."""
    acquired = acquire_and_store_upload(filename, content)

    try:
        if acquired.file_extension == ".pdf":
            raw_text, page_count, extraction_method, _ = extract_pdf_text(content)
        elif acquired.file_extension in {".jpg", ".jpeg", ".png"}:
            raw_text, page_count, extraction_method, _ = extract_image_text(content)
        elif acquired.file_extension == ".txt":
            raw_text, page_count, extraction_method, _ = extract_txt_text(content)
        else:
            raise DocumentValidationError(f"Unsupported extension: {acquired.file_extension}")

        cleaned_text, _ = clean_extracted_text(raw_text)
        if not cleaned_text.strip():
            raise DocumentValidationError(
                "No readable text could be extracted from this document. Empty or blank documents are rejected."
            )
    except Exception:
        remove_uploaded_file(acquired.stored_filename)
        raise

    return ProcessedDocument(
        file_id=acquired.file_id,
        original_filename=acquired.original_filename,
        stored_filename=acquired.stored_filename,
        stored_path=acquired.stored_path,
        file_extension=acquired.file_extension,
        file_type=acquired.file_type,
        file_size_bytes=acquired.file_size_bytes,
        extraction_method=extraction_method,
        page_count=page_count,
        extracted_text=cleaned_text,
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
