"""LangGraph multi-agent orchestration service for DocTrust 2027."""

from __future__ import annotations

import json
import logging
from datetime import datetime, timezone
from typing import Any, Callable, Dict, Optional, TypedDict

from langgraph.graph import END, START, StateGraph
from sqlalchemy.orm import Session

from agents.classification_agent import run_classification_agent
from agents.consistency_agent import run_consistency_agent
from agents.explainability_agent import run_explainability_agent
from agents.fraud_agent import run_fraud_agent
from models import Verification
from schemas import (
    AgentResultsBundle,
    ClassificationResult,
    ConsistencyResult,
    ExplainabilityResult,
    FraudDetectionResult,
    VerificationResponse,
)
from services.document_processor import ProcessedDocument
from services.gemini_service import (
    GeminiConfigurationError,
    GeminiExecutionError,
    gemini_service,
)

logger = logging.getLogger("doctrust.verification_service")

DISCLAIMER_TEXT = (
    "AI-generated risk assessments are preliminary indicators and do not "
    "independently establish document authenticity or fraud."
)


class AgentPipelineError(Exception):
    """Raised when a specific agent fails during LangGraph execution."""

    def __init__(self, agent_key: str, message: str, status_code: int = 502):
        super().__init__(message)
        self.agent_key = agent_key
        self.message = message
        self.status_code = status_code


class VerificationState(TypedDict, total=False):
    """Shared structured state passed across all four LangGraph agents."""

    file_id: str
    filename: str
    file_type: str
    extraction_method: str
    extracted_text: str
    classification: Dict[str, Any]
    fraud_detection: Dict[str, Any]
    consistency_verification: Dict[str, Any]
    explainable_ai: Dict[str, Any]


ProgressCallback = Callable[[str, str, Optional[Dict[str, Any]]], None]


def build_verification_graph(
    progress_callback: Optional[ProgressCallback] = None,
):
    """Build and compile the 4-agent LangGraph verification workflow."""

    def _notify(agent_key: str, status: str, data: Optional[Dict[str, Any]] = None) -> None:
        if progress_callback is not None:
            progress_callback(agent_key, status, data)

    def classification_node(state: VerificationState) -> VerificationState:
        _notify("classification", "processing", None)
        try:
            result = run_classification_agent(
                filename=state["filename"],
                file_type=state["file_type"],
                extraction_method=state["extraction_method"],
                extracted_text=state["extracted_text"],
            )
            payload = result.model_dump()
            _notify("classification", "completed", payload)
            return {"classification": payload}
        except GeminiConfigurationError:
            _notify("classification", "failed", None)
            raise
        except Exception as exc:
            _notify("classification", "failed", {"error": str(exc)})
            raise AgentPipelineError("classification", str(exc)) from exc

    def fraud_node(state: VerificationState) -> VerificationState:
        _notify("fraud_detection", "processing", None)
        try:
            classification = ClassificationResult.model_validate(state["classification"])
            result = run_fraud_agent(
                filename=state["filename"],
                extracted_text=state["extracted_text"],
                classification=classification,
            )
            payload = result.model_dump()
            _notify("fraud_detection", "completed", payload)
            return {"fraud_detection": payload}
        except GeminiConfigurationError:
            _notify("fraud_detection", "failed", None)
            raise
        except Exception as exc:
            _notify("fraud_detection", "failed", {"error": str(exc)})
            raise AgentPipelineError("fraud_detection", str(exc)) from exc

    def consistency_node(state: VerificationState) -> VerificationState:
        _notify("consistency_verification", "processing", None)
        try:
            classification = ClassificationResult.model_validate(state["classification"])
            fraud_detection = FraudDetectionResult.model_validate(state["fraud_detection"])
            result = run_consistency_agent(
                filename=state["filename"],
                extracted_text=state["extracted_text"],
                classification=classification,
                fraud_detection=fraud_detection,
            )
            payload = result.model_dump()
            _notify("consistency_verification", "completed", payload)
            return {"consistency_verification": payload}
        except GeminiConfigurationError:
            _notify("consistency_verification", "failed", None)
            raise
        except Exception as exc:
            _notify("consistency_verification", "failed", {"error": str(exc)})
            raise AgentPipelineError("consistency_verification", str(exc)) from exc

    def explainability_node(state: VerificationState) -> VerificationState:
        _notify("explainable_ai", "processing", None)
        try:
            classification = ClassificationResult.model_validate(state["classification"])
            fraud_detection = FraudDetectionResult.model_validate(state["fraud_detection"])
            consistency = ConsistencyResult.model_validate(state["consistency_verification"])
            result = run_explainability_agent(
                filename=state["filename"],
                classification=classification,
                fraud_detection=fraud_detection,
                consistency_verification=consistency,
            )
            payload = result.model_dump()
            _notify("explainable_ai", "completed", payload)
            return {"explainable_ai": payload}
        except GeminiConfigurationError:
            _notify("explainable_ai", "failed", None)
            raise
        except Exception as exc:
            _notify("explainable_ai", "failed", {"error": str(exc)})
            raise AgentPipelineError("explainable_ai", str(exc)) from exc

    graph = StateGraph(VerificationState)
    graph.add_node("classification_node", classification_node)
    graph.add_node("fraud_node", fraud_node)
    graph.add_node("consistency_node", consistency_node)
    graph.add_node("explainability_node", explainability_node)

    graph.add_edge(START, "classification_node")
    graph.add_edge("classification_node", "fraud_node")
    graph.add_edge("fraud_node", "consistency_node")
    graph.add_edge("consistency_node", "explainability_node")
    graph.add_edge("explainability_node", END)

    return graph.compile()


def is_langgraph_ready() -> bool:
    """Verify the LangGraph workflow compiles cleanly."""
    try:
        build_verification_graph()
        return True
    except Exception:
        return False


def execute_verification_pipeline(
    *,
    processed_doc: ProcessedDocument,
    db: Session,
    progress_callback: Optional[ProgressCallback] = None,
) -> VerificationResponse:
    """Run all 4 LangGraph agents, persist to SQLite, and return structured response."""
    gemini_service.ensure_configured()

    workflow = build_verification_graph(progress_callback=progress_callback)
    initial_state: VerificationState = {
        "file_id": processed_doc.file_id,
        "filename": processed_doc.original_filename,
        "file_type": processed_doc.file_type,
        "extraction_method": processed_doc.extraction_method,
        "extracted_text": processed_doc.extracted_text,
    }

    try:
        final_state = workflow.invoke(initial_state)
    except (GeminiConfigurationError, AgentPipelineError):
        raise
    except GeminiExecutionError as exc:
        raise AgentPipelineError("pipeline", str(exc)) from exc

    classification = ClassificationResult.model_validate(final_state["classification"])
    fraud_detection = FraudDetectionResult.model_validate(final_state["fraud_detection"])
    consistency = ConsistencyResult.model_validate(final_state["consistency_verification"])
    explainable_ai = ExplainabilityResult.model_validate(final_state["explainable_ai"])

    agent_bundle = AgentResultsBundle(
        classification=classification,
        fraud_detection=fraud_detection,
        consistency_verification=consistency,
        explainable_ai=explainable_ai,
    )

    created_at = datetime.now(timezone.utc)
    text_preview = processed_doc.extracted_text[:1200]

    response_payload = VerificationResponse(
        file_id=processed_doc.file_id,
        filename=processed_doc.original_filename,
        file_type=processed_doc.file_type,
        file_size_bytes=processed_doc.file_size_bytes,
        extraction_method=processed_doc.extraction_method,
        page_count=processed_doc.page_count,
        document_type=explainable_ai.document_type or classification.document_type,
        category=classification.category,
        risk_score=explainable_ai.risk_score,
        risk_level=explainable_ai.risk_level,
        summary=explainable_ai.summary,
        short_explanation=explainable_ai.short_explanation,
        explanation=explainable_ai.explanation,
        suspicious_indicators=explainable_ai.suspicious_indicators,
        missing_information=explainable_ai.missing_information,
        inconsistent_information=explainable_ai.inconsistent_information,
        recommendations=explainable_ai.recommendations,
        agent_results=agent_bundle,
        extracted_text_preview=text_preview,
        disclaimer=DISCLAIMER_TEXT,
        created_at=created_at,
    )

    record = Verification(
        file_id=processed_doc.file_id,
        filename=processed_doc.original_filename,
        stored_filename=processed_doc.stored_filename,
        document_type=response_payload.document_type,
        risk_level=response_payload.risk_level,
        risk_score=response_payload.risk_score,
        summary=response_payload.summary,
        analysis_json=json.dumps(response_payload.model_dump(mode="json")),
        extracted_text=processed_doc.extracted_text,
        created_at=created_at,
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    return response_payload
