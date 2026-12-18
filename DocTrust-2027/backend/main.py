"""FastAPI application entrypoint and REST endpoints for DocTrust 2027."""

from __future__ import annotations

import json
import logging
import os
import queue
import threading
from collections import Counter, defaultdict
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, Generator, List, Optional

from dotenv import load_dotenv
from fastapi import Depends, FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from sqlalchemy.orm import Session

from database import (
    SessionLocal,
    check_db_connection,
    get_database_backend_label,
    get_db,
    init_db,
)
from models import Verification
from schemas import (
    ActivityPoint,
    AnalyticsResponse,
    CategoryCountItem,
    DashboardResponse,
    HealthResponse,
    IndicatorFrequencyItem,
    RiskDistributionItem,
    VerificationResponse,
    VerificationSummaryItem,
)
from services.document_processor import (
    ALLOWED_EXTENSIONS,
    MAX_FILE_SIZE_MB,
    check_ocr_availability,
    remove_uploaded_file,
)
from services.gemini_service import (
    GeminiConfigurationError,
    GeminiExecutionError,
    get_gemini_model,
    is_gemini_configured,
)
from services.rag_service import rag_retriever
from services.report_service import generate_verification_report_pdf, remove_report_file
from services.verification_service import (
    AgentPipelineError,
    execute_verification_pipeline,
    is_langgraph_ready,
)

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(dotenv_path=BASE_DIR / ".env", override=False)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("govtrust.api")

APP_NAME = "GovTrust 2027"
APP_VERSION = "2.0.0"

RISK_COLORS = {
    "LOW RISK": "#16A36A",
    "MEDIUM RISK": "#F2A43A",
    "HIGH RISK": "#E64D5A",
}


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite tables and required folders on startup."""
    init_db()
    (BASE_DIR / "uploads").mkdir(parents=True, exist_ok=True)
    (BASE_DIR / "reports").mkdir(parents=True, exist_ok=True)
    logger.info("%s v%s (6-Agent Architecture) initialized.", APP_NAME, APP_VERSION)
    yield


app = FastAPI(
    title=APP_NAME,
    description="Explainable Multi-Agent AI Framework for Intelligent Government Document Verification with LLM-Assisted Fraud Intelligence",
    version=APP_VERSION,
    lifespan=lifespan,
)

raw_origins = os.getenv(
    "ALLOWED_ORIGINS",
    "http://localhost:5173,http://127.0.0.1:5173,https://doctrust-2027.vercel.app",
)
allowed_origins = [origin.strip() for origin in raw_origins.split(",") if origin.strip()]
allowed_origin_regex = (
    os.getenv("ALLOWED_ORIGIN_REGEX") or r"^https://.*\.vercel\.app$"
).strip() or None

app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_origin_regex=allowed_origin_regex,
    allow_credentials=True,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)


def _parse_analysis_record(record: Verification) -> Dict[str, Any]:
    """Safely deserialize stored analysis JSON for a Verification row."""
    try:
        payload = json.loads(record.analysis_json)
        if isinstance(payload, dict):
            return payload
    except json.JSONDecodeError:
        pass
    return {
        "file_id": record.file_id,
        "filename": record.filename,
        "document_type": record.document_type,
        "category": "Other documents",
        "risk_score": record.risk_score,
        "risk_level": record.risk_level,
        "summary": record.summary,
        "created_at": record.created_at.isoformat(),
    }


def _to_summary_item(record: Verification) -> VerificationSummaryItem:
    analysis = _parse_analysis_record(record)
    return VerificationSummaryItem(
        file_id=record.file_id,
        filename=record.filename,
        document_type=record.document_type,
        category=str(analysis.get("category") or "Other documents"),
        risk_score=record.risk_score,
        risk_level=record.risk_level,
        summary=record.summary,
        created_at=record.created_at,
    )


@app.get("/")
def read_root() -> Dict[str, Any]:
    """Root application status endpoint."""
    return {
        "application": APP_NAME,
        "version": APP_VERSION,
        "architecture": "6-Agent LangGraph Pipeline",
        "status": "online",
    }


@app.get("/api/health", response_model=HealthResponse)
def health_check() -> HealthResponse:
    """Return backend, Gemini API, OCR, SQLite, and 6-agent LangGraph readiness."""
    db_ok = check_db_connection()
    ocr_ok, ocr_msg = check_ocr_availability()
    gemini_ok = is_gemini_configured()
    langgraph_ok = is_langgraph_ready()
    rag_ok = len(rag_retriever.retrieve(category="Aadhaar Card", query_text="aadhaar", top_k=1)) > 0
    multi_agent_ready = gemini_ok and langgraph_ok

    overall = "healthy" if (db_ok and ocr_ok and multi_agent_ready) else "degraded"

    return HealthResponse(
        status=overall,
        application=APP_NAME,
        version=APP_VERSION,
        architecture="6-Agent LangGraph Pipeline",
        agent_count=6,
        backend_status="online",
        gemini_configured=gemini_ok,
        gemini_model=get_gemini_model(),
        ocr_available=ocr_ok,
        ocr_status=ocr_msg,
        database_connected=db_ok,
        database_backend=get_database_backend_label(),
        rag_knowledge_base_ready=rag_ok,
        multi_agent_ready=multi_agent_ready,
        langgraph_configured=langgraph_ok,
        supported_extensions=sorted(ALLOWED_EXTENSIONS),
        max_file_size_mb=MAX_FILE_SIZE_MB,
    )


@app.post("/api/verify", response_model=VerificationResponse)
async def verify_document(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
) -> VerificationResponse:
    """Run the sequential 6-agent LangGraph pipeline and persist verification result."""
    if not is_gemini_configured():
        raise HTTPException(
            status_code=503,
            detail="Gemini API key is not configured in backend/.env. Set GEMINI_API_KEY to run AI verification.",
        )

    content = await file.read()
    filename = file.filename or ""

    try:
        return execute_verification_pipeline(
            filename=filename,
            content=content,
            db=db,
        )
    except GeminiConfigurationError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc
    except AgentPipelineError as exc:
        raise HTTPException(
            status_code=exc.status_code,
            detail=f"Verification failed at {exc.agent_key}: {exc.message}",
        ) from exc
    except GeminiExecutionError as exc:
        raise HTTPException(status_code=502, detail=str(exc)) from exc
    except Exception as exc:
        logger.exception("Unexpected verification error")
        raise HTTPException(
            status_code=500,
            detail=f"Internal verification failure: {exc}",
        ) from exc


@app.post("/api/verify/stream")
async def verify_document_stream(
    file: UploadFile = File(...),
):
    """Stream real-time NDJSON events reflecting actual backend 6-agent execution."""
    if not is_gemini_configured():
        raise HTTPException(
            status_code=503,
            detail="Gemini API key is not configured in backend/.env. Set GEMINI_API_KEY to run AI verification.",
        )

    content = await file.read()
    filename = file.filename or ""
    event_queue: queue.Queue[Optional[Dict[str, Any]]] = queue.Queue()

    def _progress(agent_key: str, status: str, payload: Optional[Dict[str, Any]]) -> None:
        event_queue.put(
            {
                "type": "agent_status",
                "agent": agent_key,
                "status": status,
                "payload": payload,
            }
        )

    def _worker() -> None:
        worker_db: Optional[Session] = None
        try:
            worker_db = SessionLocal()
            result = execute_verification_pipeline(
                filename=filename,
                content=content,
                db=worker_db,
                progress_callback=_progress,
            )
            event_queue.put(
                {
                    "type": "completed",
                    "result": result.model_dump(mode="json"),
                }
            )
        except AgentPipelineError as exc:
            event_queue.put(
                {
                    "type": "error",
                    "agent": exc.agent_key,
                    "message": exc.message,
                }
            )
        except Exception as exc:
            logger.exception("Streaming verification worker error")
            event_queue.put(
                {
                    "type": "error",
                    "agent": "pipeline",
                    "message": str(exc),
                }
            )
        except BaseException as exc:
            logger.exception("Critical verification worker failure")
            event_queue.put(
                {
                    "type": "error",
                    "agent": "pipeline",
                    "message": f"Verification worker interrupted ({type(exc).__name__}).",
                }
            )
            if isinstance(exc, (KeyboardInterrupt, SystemExit)):
                raise
        finally:
            if worker_db is not None:
                worker_db.close()
            event_queue.put(None)

    thread = threading.Thread(target=_worker, daemon=True)
    thread.start()

    def _event_stream() -> Generator[str, None, None]:
        yield json.dumps({"type": "stream_ready"}) + "\n"
        while True:
            try:
                event = event_queue.get(timeout=4.0)
            except queue.Empty:
                yield json.dumps({"type": "heartbeat"}) + "\n"
                continue
            if event is None:
                break
            try:
                yield json.dumps(event, default=str) + "\n"
            except Exception as exc:
                logger.exception("Failed to serialize stream event")
                yield json.dumps(
                    {
                        "type": "error",
                        "agent": "pipeline",
                        "message": f"Stream serialization error: {exc}",
                    }
                ) + "\n"
                break

    return StreamingResponse(
        _event_stream(),
        media_type="application/x-ndjson",
        headers={
            "Cache-Control": "no-cache, no-transform",
            "X-Accel-Buffering": "no",
        },
    )


@app.get("/api/history", response_model=List[VerificationSummaryItem])
def get_history(
    search: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    document_type: Optional[str] = Query(default=None),
    sort: str = Query(default="newest"),
    db: Session = Depends(get_db),
) -> List[VerificationSummaryItem]:
    """Return saved verification records with optional filtering and sorting."""
    query = db.query(Verification)

    if risk_level and risk_level.upper() != "ALL":
        query = query.filter(Verification.risk_level == risk_level.upper())

    if document_type and document_type.upper() != "ALL":
        query = query.filter(Verification.document_type == document_type)

    if sort == "oldest":
        query = query.order_by(Verification.created_at.asc())
    elif sort == "score_desc":
        query = query.order_by(Verification.risk_score.desc())
    elif sort == "score_asc":
        query = query.order_by(Verification.risk_score.asc())
    else:
        query = query.order_by(Verification.created_at.desc())

    records = query.all()
    items = [_to_summary_item(r) for r in records]

    if search and search.strip():
        needle = search.strip().lower()
        items = [
            item
            for item in items
            if needle in item.filename.lower()
            or needle in item.document_type.lower()
            or needle in item.category.lower()
            or needle in item.file_id.lower()
        ]

    return items


@app.get("/api/verification/{file_id}")
def get_verification_detail(
    file_id: str,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Return complete stored verification details for a given file_id."""
    record = db.query(Verification).filter(Verification.file_id == file_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Verification record not found.")

    return _parse_analysis_record(record)


@app.get("/api/verification/{file_id}/report")
def download_verification_report(
    file_id: str,
    db: Session = Depends(get_db),
):
    """Generate and download a PDF verification report for a verification record."""
    record = db.query(Verification).filter(Verification.file_id == file_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Verification record not found.")

    analysis = _parse_analysis_record(record)
    report_path = generate_verification_report_pdf(analysis)

    safe_stem = Path(record.filename).stem or "verification"
    download_name = f"GovTrust_Report_{safe_stem}_{file_id[:8]}.pdf"

    return FileResponse(
        path=str(report_path),
        media_type="application/pdf",
        filename=download_name,
    )


@app.get("/api/dashboard", response_model=DashboardResponse)
def get_dashboard(db: Session = Depends(get_db)) -> DashboardResponse:
    """Return aggregated dashboard KPIs, distributions, activity, and recent records."""
    records = db.query(Verification).order_by(Verification.created_at.desc()).all()

    total = len(records)
    high = sum(1 for r in records if r.risk_level == "HIGH RISK")
    medium = sum(1 for r in records if r.risk_level == "MEDIUM RISK")
    low = sum(1 for r in records if r.risk_level == "LOW RISK")

    today_utc = datetime.now(timezone.utc).date()
    processed_today = 0
    activity_buckets: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"count": 0, "high": 0, "medium": 0, "low": 0}
    )

    for r in records:
        dt = r.created_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        d = dt.date()
        if d == today_utc:
            processed_today += 1
        key = d.isoformat()
        activity_buckets[key]["count"] += 1
        if r.risk_level == "HIGH RISK":
            activity_buckets[key]["high"] += 1
        elif r.risk_level == "MEDIUM RISK":
            activity_buckets[key]["medium"] += 1
        else:
            activity_buckets[key]["low"] += 1

    recent_activity = [
        ActivityPoint(
            date=date_key,
            count=vals["count"],
            high_risk=vals["high"],
            medium_risk=vals["medium"],
            low_risk=vals["low"],
        )
        for date_key, vals in sorted(activity_buckets.items())[-14:]
    ]

    risk_distribution = [
        RiskDistributionItem(name="Low Risk", value=low, color=RISK_COLORS["LOW RISK"]),
        RiskDistributionItem(name="Medium Risk", value=medium, color=RISK_COLORS["MEDIUM RISK"]),
        RiskDistributionItem(name="High Risk", value=high, color=RISK_COLORS["HIGH RISK"]),
    ]

    recent_verifications = [_to_summary_item(r) for r in records[:8]]

    return DashboardResponse(
        total_documents=total,
        high_risk_count=high,
        medium_risk_count=medium,
        low_risk_count=low,
        processed_today=processed_today,
        risk_distribution=risk_distribution,
        recent_activity=recent_activity,
        recent_verifications=recent_verifications,
    )


@app.get("/api/analytics", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)) -> AnalyticsResponse:
    """Return analytics derived strictly from persisted SQLite verification records."""
    records = db.query(Verification).order_by(Verification.created_at.asc()).all()

    total = len(records)
    high = sum(1 for r in records if r.risk_level == "HIGH RISK")
    medium = sum(1 for r in records if r.risk_level == "MEDIUM RISK")
    low = sum(1 for r in records if r.risk_level == "LOW RISK")
    avg_score = round(sum(r.risk_score for r in records) / total, 1) if total > 0 else 0.0

    monthly_buckets: Dict[str, Dict[str, int]] = defaultdict(
        lambda: {"count": 0, "high": 0, "medium": 0, "low": 0}
    )
    trend_buckets: Dict[str, List[int]] = defaultdict(list)
    category_counts: Counter[str] = Counter()
    indicator_counts: Counter[str] = Counter()

    for r in records:
        dt = r.created_at
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        month_key = dt.strftime("%Y-%m")
        day_key = dt.strftime("%Y-%m-%d")

        monthly_buckets[month_key]["count"] += 1
        if r.risk_level == "HIGH RISK":
            monthly_buckets[month_key]["high"] += 1
        elif r.risk_level == "MEDIUM RISK":
            monthly_buckets[month_key]["medium"] += 1
        else:
            monthly_buckets[month_key]["low"] += 1

        trend_buckets[day_key].append(r.risk_score)

        analysis = _parse_analysis_record(r)
        category = str(analysis.get("category") or r.document_type or "Other documents")
        category_counts[category] += 1

        for ind in analysis.get("suspicious_indicators") or []:
            if isinstance(ind, dict) and ind.get("indicator"):
                indicator_counts[str(ind["indicator"]).strip()] += 1
            elif isinstance(ind, str) and ind.strip():
                indicator_counts[ind.strip()] += 1

    monthly_verifications = [
        ActivityPoint(
            date=m_key,
            count=vals["count"],
            high_risk=vals["high"],
            medium_risk=vals["medium"],
            low_risk=vals["low"],
        )
        for m_key, vals in sorted(monthly_buckets.items())
    ]

    risk_trends = [
        {
            "date": d_key,
            "avg_score": round(sum(scores) / len(scores), 1),
            "documents": len(scores),
        }
        for d_key, scores in sorted(trend_buckets.items())
    ]

    document_categories = [
        CategoryCountItem(category=cat, count=cnt)
        for cat, cnt in category_counts.most_common()
    ]

    common_indicators = [
        IndicatorFrequencyItem(indicator=ind, count=cnt)
        for ind, cnt in indicator_counts.most_common(8)
    ]

    risk_distribution = [
        RiskDistributionItem(name="Low Risk", value=low, color=RISK_COLORS["LOW RISK"]),
        RiskDistributionItem(name="Medium Risk", value=medium, color=RISK_COLORS["MEDIUM RISK"]),
        RiskDistributionItem(name="High Risk", value=high, color=RISK_COLORS["HIGH RISK"]),
    ]

    return AnalyticsResponse(
        total_processed=total,
        high_risk_count=high,
        medium_risk_count=medium,
        low_risk_count=low,
        average_risk_score=avg_score,
        risk_distribution=risk_distribution,
        monthly_verifications=monthly_verifications,
        document_categories=document_categories,
        risk_trends=risk_trends,
        common_suspicious_indicators=common_indicators,
    )


@app.delete("/api/verification/{file_id}")
def delete_verification(
    file_id: str,
    db: Session = Depends(get_db),
) -> Dict[str, Any]:
    """Delete a verification record, uploaded document, and generated PDF report."""
    record = db.query(Verification).filter(Verification.file_id == file_id).first()
    if not record:
        raise HTTPException(status_code=404, detail="Verification record not found.")

    stored_filename = record.stored_filename
    db.delete(record)
    db.commit()

    file_deleted = remove_uploaded_file(stored_filename)
    report_deleted = remove_report_file(file_id)

    return {
        "deleted": True,
        "file_id": file_id,
        "uploaded_file_removed": file_deleted,
        "report_file_removed": report_deleted,
    }
