"""LangGraph six-agent orchestration service for DocTrust 2027."""

from __future__ import annotations

import gc
import json
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from agents.consistency_fraud_agent import run_consistency_fraud_agent
from agents.document_acquisition_agent import run_document_acquisition_agent
from agents.explainable_decision_agent import run_explainable_decision_agent
from agents.information_extraction_agent import run_information_extraction_agent
from agents.ocr_extraction_agent import run_ocr_extraction_agent
from agents.rule_validation_agent import run_rule_validation_agent
from models import Verification
from schemas import (
    AgentResultsBundle,
    ConsistencyFraudResult,
    DocumentAcquisitionResult,
    ExplainableDecisionResult,
    InformationExtractionResult,
    OCRExtractionResult,
    RuleValidationResult,
    VerificationResponse,
)
from services.document_processor import (
    DocumentProcessingError,
    DocumentValidationError,
    ProcessedDocument,
    remove_uploaded_file,
)
from services.gemini_service import (
    GeminiConfigurationError,
    GeminiExecutionError,
    gemini_service,
)

logger = logging.getLogger("govtrust.verification_service")

DISCLAIMER_TEXT = (
    "AI-generated risk assessments and rule checks are preliminary indicators only. "
    "GovTrust 2027 does not perform live official government registry verification "
    "and does not independently establish document authenticity or fraud."
)


class AgentPipelineError(Exception):
    """Raised when a specific agent fails during LangGraph execution."""

    def __init__(self, agent_key: str, message: str, status_code: int = 502):
        super().__init__(message)
        self.agent_key = agent_key
        self.message = message
        self.status_code = status_code


class VerificationState(TypedDict, total=False):
    """Shared structured state passed sequentially across all six LangGraph agents."""

    filename: str
    raw_bytes: bytes
    stored_filename: str
    document_acquisition: Dict[str, Any]
    ocr_extraction: Dict[str, Any]
    information_extraction: Dict[str, Any]
    rule_validation: Dict[str, Any]
    consistency_fraud: Dict[str, Any]
    explainable_decision: Dict[str, Any]


ProgressCallback = Callable[[str, str, Optional[Dict[str, Any]]], None]


def build_verification_graph(
    progress_callback: Optional[ProgressCallback] = None,
    db: Optional[Session] = None,
):
    """Build and compile the exact 6-agent sequential LangGraph verification workflow."""

    def _notify(agent_key: str, status: str, data: Optional[Dict[str, Any]] = None) -> None:
        if progress_callback is not None:
            progress_callback(agent_key, status, data)

    def acquisition_node(state: VerificationState) -> VerificationState:
        _notify("document_acquisition", "processing", None)
        try:
            acq_result, _payload = run_document_acquisition_agent(
                filename=state["filename"],
                content=state["raw_bytes"],
            )
            serialized = acq_result.model_dump(mode="json")
            _notify("document_acquisition", "completed", serialized)
            return {
                "document_acquisition": serialized,
                "stored_filename": acq_result.stored_filename,
            }
        except (DocumentValidationError, DocumentProcessingError) as exc:
            _notify("document_acquisition", "failed", {"error": exc.message})
            raise AgentPipelineError(
                "document_acquisition", exc.message, status_code=exc.status_code
            ) from exc
        except Exception as exc:
            _notify("document_acquisition", "failed", {"error": str(exc)})
            raise AgentPipelineError("document_acquisition", str(exc)) from exc

    def ocr_extraction_node(state: VerificationState) -> VerificationState:
        _notify("ocr_extraction", "processing", None)
        try:
            acquisition = DocumentAcquisitionResult.model_validate(
                state["document_acquisition"]
            )
            ocr_result = run_ocr_extraction_agent(
                acquisition=acquisition,
                raw_bytes=state.get("raw_bytes"),
            )
            serialized = ocr_result.model_dump(mode="json")
            notify_meta = {k: v for k, v in serialized.items() if k != "cleaned_text"}
            _notify("ocr_extraction", "completed", notify_meta)
            return {"ocr_extraction": serialized, "raw_bytes": b""}
        except (DocumentValidationError, DocumentProcessingError) as exc:
            _notify("ocr_extraction", "failed", {"error": exc.message})
            raise AgentPipelineError(
                "ocr_extraction", exc.message, status_code=exc.status_code
            ) from exc
        except Exception as exc:
            _notify("ocr_extraction", "failed", {"error": str(exc)})
            raise AgentPipelineError("ocr_extraction", str(exc)) from exc

    def information_extraction_node(state: VerificationState) -> VerificationState:
        _notify("information_extraction", "processing", None)
        try:
            acquisition = DocumentAcquisitionResult.model_validate(
                state["document_acquisition"]
            )
            ocr_extraction = OCRExtractionResult.model_validate(state["ocr_extraction"])
            info_result = run_information_extraction_agent(
                acquisition=acquisition,
                ocr_extraction=ocr_extraction,
            )
            serialized = info_result.model_dump(mode="json")
            _notify("information_extraction", "completed", serialized)
            return {"information_extraction": serialized}
        except GeminiConfigurationError:
            _notify("information_extraction", "failed", None)
            raise
        except Exception as exc:
            _notify("information_extraction", "failed", {"error": str(exc)})
            raise AgentPipelineError("information_extraction", str(exc)) from exc

    def rule_validation_node(state: VerificationState) -> VerificationState:
        _notify("rule_validation", "processing", None)
        try:
            info_extraction = InformationExtractionResult.model_validate(
                state["information_extraction"]
            )
            ocr_extraction = OCRExtractionResult.model_validate(state["ocr_extraction"])
            rule_result = run_rule_validation_agent(
                information_extraction=info_extraction,
                ocr_extraction=ocr_extraction,
            )
            serialized = rule_result.model_dump(mode="json")
            _notify("rule_validation", "completed", serialized)
            return {"rule_validation": serialized}
        except Exception as exc:
            _notify("rule_validation", "failed", {"error": str(exc)})
            raise AgentPipelineError("rule_validation", str(exc)) from exc

    def consistency_fraud_node(state: VerificationState) -> VerificationState:
        _notify("consistency_fraud", "processing", None)
        try:
            acquisition = DocumentAcquisitionResult.model_validate(
                state["document_acquisition"]
            )
            ocr_extraction = OCRExtractionResult.model_validate(state["ocr_extraction"])
            info_extraction = InformationExtractionResult.model_validate(
                state["information_extraction"]
            )
            rule_validation = RuleValidationResult.model_validate(state["rule_validation"])
            fraud_result = run_consistency_fraud_agent(
                acquisition=acquisition,
                ocr_extraction=ocr_extraction,
                information_extraction=info_extraction,
                rule_validation=rule_validation,
                db=db,
            )
            serialized = fraud_result.model_dump(mode="json")
            _notify("consistency_fraud", "completed", serialized)
            return {"consistency_fraud": serialized}
        except GeminiConfigurationError:
            _notify("consistency_fraud", "failed", None)
            raise
        except Exception as exc:
            _notify("consistency_fraud", "failed", {"error": str(exc)})
            raise AgentPipelineError("consistency_fraud", str(exc)) from exc

    def explainable_decision_node(state: VerificationState) -> VerificationState:
        _notify("explainable_decision", "processing", None)
        try:
            acquisition = DocumentAcquisitionResult.model_validate(
                state["document_acquisition"]
            )
            ocr_extraction = OCRExtractionResult.model_validate(state["ocr_extraction"])
            info_extraction = InformationExtractionResult.model_validate(
                state["information_extraction"]
            )
            rule_validation = RuleValidationResult.model_validate(state["rule_validation"])
            consistency_fraud = ConsistencyFraudResult.model_validate(
                state["consistency_fraud"]
            )
            decision_result = run_explainable_decision_agent(
                acquisition=acquisition,
                ocr_extraction=ocr_extraction,
                information_extraction=info_extraction,
                rule_validation=rule_validation,
                consistency_fraud=consistency_fraud,
            )
            serialized = decision_result.model_dump(mode="json")
            _notify("explainable_decision", "completed", serialized)
            return {"explainable_decision": serialized}
        except GeminiConfigurationError:
            _notify("explainable_decision", "failed", None)
            raise
        except Exception as exc:
            _notify("explainable_decision", "failed", {"error": str(exc)})
            raise AgentPipelineError("explainable_decision", str(exc)) from exc

    graph = StateGraph(VerificationState)
    graph.add_node("acquisition_node", acquisition_node)
    graph.add_node("ocr_extraction_node", ocr_extraction_node)
    graph.add_node("information_extraction_node", information_extraction_node)
    graph.add_node("rule_validation_node", rule_validation_node)
    graph.add_node("consistency_fraud_node", consistency_fraud_node)
    graph.add_node("explainable_decision_node", explainable_decision_node)

    graph.add_edge(START, "acquisition_node")
    graph.add_edge("acquisition_node", "ocr_extraction_node")
    graph.add_edge("ocr_extraction_node", "information_extraction_node")
    graph.add_edge("information_extraction_node", "rule_validation_node")
    graph.add_edge("rule_validation_node", "consistency_fraud_node")
    graph.add_edge("consistency_fraud_node", "explainable_decision_node")
    graph.add_edge("explainable_decision_node", END)

    return graph.compile()


def is_langgraph_ready() -> bool:
    """Verify the 6-agent LangGraph workflow compiles cleanly."""
    try:
        build_verification_graph()
        return True
    except Exception:
        return False


def execute_verification_pipeline(
    *,
    filename: Optional[str] = None,
    content: Optional[bytes] = None,
    processed_doc: Optional[ProcessedDocument] = None,
    db: Session,
    progress_callback: Optional[ProgressCallback] = None,
) -> VerificationResponse:
    """Run all 6 LangGraph agents sequentially, persist to SQLite, and return response."""
    gemini_service.ensure_configured()

    if processed_doc is not None:
        effective_filename = processed_doc.original_filename
        effective_bytes = processed_doc.stored_path.read_bytes()
    else:
        effective_filename = filename or ""
        effective_bytes = content or b""

    tracked_store: Dict[str, Optional[str]] = {"stored_filename": None}

    def _wrapped_progress(
        agent_key: str, status: str, payload: Optional[Dict[str, Any]]
    ) -> None:
        if (
            agent_key == "document_acquisition"
            and status == "completed"
            and payload
        ):
            tracked_store["stored_filename"] = payload.get("stored_filename")
        if progress_callback is not None:
            progress_callback(agent_key, status, payload)

    workflow = build_verification_graph(progress_callback=_wrapped_progress, db=db)
    initial_state: VerificationState = {
        "filename": effective_filename,
        "raw_bytes": effective_bytes,
    }

    try:
        final_state = workflow.invoke(initial_state)
    except Exception:
        remove_uploaded_file(tracked_store["stored_filename"])
        raise
    finally:
        initial_state["raw_bytes"] = b""
        gc.collect()

    acquisition = DocumentAcquisitionResult.model_validate(
        final_state["document_acquisition"]
    )
    ocr_extraction = OCRExtractionResult.model_validate(final_state["ocr_extraction"])
    info_extraction = InformationExtractionResult.model_validate(
        final_state["information_extraction"]
    )
    rule_validation = RuleValidationResult.model_validate(final_state["rule_validation"])
    consistency_fraud = ConsistencyFraudResult.model_validate(
        final_state["consistency_fraud"]
    )
    explainable_decision = ExplainableDecisionResult.model_validate(
        final_state["explainable_decision"]
    )

    # Remove superseded pre-acquired file if caller supplied legacy processed_doc
    if processed_doc is not None and processed_doc.stored_filename != acquisition.stored_filename:
        remove_uploaded_file(processed_doc.stored_filename)

    agent_bundle = AgentResultsBundle(
        document_acquisition=acquisition,
        ocr_extraction=ocr_extraction,
        information_extraction=info_extraction,
        rule_validation=rule_validation,
        consistency_fraud=consistency_fraud,
        explainable_decision=explainable_decision,
    )

    created_at = datetime.now(timezone.utc)
    text_preview = ocr_extraction.cleaned_text[:1200]

    response_payload = VerificationResponse(
        file_id=acquisition.file_id,
        filename=acquisition.filename,
        file_type=acquisition.file_type,
        file_size_bytes=acquisition.file_size_bytes,
        extraction_method=ocr_extraction.extraction_method,
        page_count=ocr_extraction.page_count,
        document_type=explainable_decision.document_type or info_extraction.document_type,
        category=info_extraction.category,
        risk_score=explainable_decision.risk_score,
        risk_level=explainable_decision.risk_level,
        risk_tier=explainable_decision.risk_tier,
        final_decision=explainable_decision.final_decision,
        summary=explainable_decision.summary,
        short_explanation=explainable_decision.short_explanation,
        explanation=explainable_decision.explanation,
        supporting_evidence=explainable_decision.supporting_evidence,
        detected_issues=explainable_decision.detected_issues,
        suspicious_indicators=explainable_decision.suspicious_indicators,
        missing_information=explainable_decision.missing_information,
        inconsistent_information=explainable_decision.inconsistent_information,
        recommendations=explainable_decision.recommendations,
        rag_references=consistency_fraud.rag_references,
        statistical_baseline=consistency_fraud.statistical_baseline,
        extracted_information=info_extraction,
        rule_validation_results=rule_validation,
        agent_results=agent_bundle,
        extracted_text_preview=text_preview,
        disclaimer=DISCLAIMER_TEXT,
        architecture_version="6-agent-govtrust-v2",
        created_at=created_at,
    )

    try:
        record = Verification(
            file_id=acquisition.file_id,
            filename=acquisition.filename,
            stored_filename=acquisition.stored_filename,
            document_type=response_payload.document_type,
            risk_level=response_payload.risk_level,
            risk_score=response_payload.risk_score,
            summary=response_payload.summary,
            analysis_json=json.dumps(response_payload.model_dump(mode="json")),
            extracted_text=ocr_extraction.cleaned_text,
            created_at=created_at,
        )
        db.add(record)
        db.commit()
        db.refresh(record)
    except Exception:
        remove_uploaded_file(acquisition.stored_filename)
        raise

    return response_payload
