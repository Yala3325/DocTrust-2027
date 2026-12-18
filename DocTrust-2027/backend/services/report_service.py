"""PDF verification report generator for DocTrust 2027 using ReportLab."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any, Dict, List
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("DATA_DIR") or BASE_DIR)
REPORTS_DIR = DATA_DIR / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)

NAVY = colors.HexColor("#102D54")
BLUE = colors.HexColor("#2563EB")
SLATE_BG = colors.HexColor("#F4F7FC")
BORDER = colors.HexColor("#E5EAF2")
TEXT_PRIMARY = colors.HexColor("#172B4D")
TEXT_SECONDARY = colors.HexColor("#68768B")
LOW_COLOR = colors.HexColor("#16A36A")
MEDIUM_COLOR = colors.HexColor("#F2A43A")
HIGH_COLOR = colors.HexColor("#E64D5A")


def _risk_color(risk_level: str) -> colors.Color:
    level = (risk_level or "").upper()
    if "HIGH" in level:
        return HIGH_COLOR
    if "MEDIUM" in level:
        return MEDIUM_COLOR
    return LOW_COLOR


def _safe_text(value: Any) -> str:
    return escape(str(value if value is not None else ""))


def generate_verification_report_pdf(analysis: Dict[str, Any]) -> Path:
    """Create a formatted enterprise PDF verification report for 6-agent or legacy records."""
    file_id = str(analysis.get("file_id", "unknown"))
    report_path = REPORTS_DIR / f"{file_id}_report.pdf"

    doc = SimpleDocTemplate(
        str(report_path),
        pagesize=letter,
        rightMargin=0.6 * inch,
        leftMargin=0.6 * inch,
        topMargin=0.55 * inch,
        bottomMargin=0.55 * inch,
        title=f"GovTrust 2027 Verification Report - {analysis.get('filename', '')}",
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "DocTrustTitle",
        parent=styles["Heading1"],
        fontName="Helvetica-Bold",
        fontSize=17,
        textColor=colors.white,
        spaceAfter=2,
    )
    subtitle_style = ParagraphStyle(
        "DocTrustSubtitle",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9,
        textColor=colors.HexColor("#CBD5E1"),
    )
    section_style = ParagraphStyle(
        "SectionHeader",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=11.5,
        textColor=NAVY,
        spaceBefore=12,
        spaceAfter=6,
    )
    body_style = ParagraphStyle(
        "BodyTextDT",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=9.2,
        leading=13.5,
        textColor=TEXT_PRIMARY,
    )
    muted_style = ParagraphStyle(
        "MutedDT",
        parent=styles["Normal"],
        fontName="Helvetica",
        fontSize=8.3,
        leading=11.5,
        textColor=TEXT_SECONDARY,
    )

    story: List[Any] = []

    header_table = Table(
        [
            [Paragraph("GovTrust 2027 — Verification Report", title_style)],
            [
                Paragraph(
                    "Explainable Multi-Agent AI Framework for Government Document Verification",
                    subtitle_style,
                )
            ],
        ],
        colWidths=[7.3 * inch],
    )
    header_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), NAVY),
                ("LEFTPADDING", (0, 0), (-1, -1), 16),
                ("RIGHTPADDING", (0, 0), (-1, -1), 16),
                ("TOPPADDING", (0, 0), (-1, 0), 14),
                ("BOTTOMPADDING", (0, -1), (-1, -1), 14),
            ]
        )
    )
    story.append(header_table)
    story.append(Spacer(1, 14))

    risk_level = str(analysis.get("risk_level", "MEDIUM RISK"))
    risk_score = analysis.get("risk_score", 0)
    final_decision = str(analysis.get("final_decision", "REVIEW_RECOMMENDED")).replace("_", " ")
    risk_clr = _risk_color(risk_level)

    meta_rows = [
        [
            Paragraph("<b>Document Name</b>", muted_style),
            Paragraph(_safe_text(analysis.get("filename")), body_style),
            Paragraph("<b>Verification ID</b>", muted_style),
            Paragraph(_safe_text(file_id), body_style),
        ],
        [
            Paragraph("<b>Document Type</b>", muted_style),
            Paragraph(_safe_text(analysis.get("document_type")), body_style),
            Paragraph("<b>Category</b>", muted_style),
            Paragraph(_safe_text(analysis.get("category")), body_style),
        ],
        [
            Paragraph("<b>Verification Date</b>", muted_style),
            Paragraph(_safe_text(analysis.get("created_at")), body_style),
            Paragraph("<b>Extraction Method</b>", muted_style),
            Paragraph(_safe_text(analysis.get("extraction_method")), body_style),
        ],
        [
            Paragraph("<b>Final Risk Score</b>", muted_style),
            Paragraph(f"<b>{risk_score} / 100</b>", body_style),
            Paragraph("<b>Risk &amp; Decision</b>", muted_style),
            Paragraph(
                f"<b>{_safe_text(risk_level)} ({_safe_text(final_decision)})</b>",
                ParagraphStyle("RiskBadgePDF", parent=body_style, textColor=risk_clr),
            ),
        ],
    ]
    meta_table = Table(
        meta_rows,
        colWidths=[1.35 * inch, 2.3 * inch, 1.35 * inch, 2.3 * inch],
    )
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SLATE_BG),
                ("GRID", (0, 0), (-1, -1), 0.6, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(meta_table)
    story.append(Spacer(1, 10))

    story.append(Paragraph("Executive Summary", section_style))
    story.append(Paragraph(_safe_text(analysis.get("summary")), body_style))

    story.append(Paragraph("Explainable Decision Rationale", section_style))
    story.append(Paragraph(_safe_text(analysis.get("explanation")), body_style))

    agent_results = analysis.get("agent_results") or {}
    is_six_agent = "document_acquisition" in agent_results and agent_results.get("document_acquisition")

    story.append(Paragraph("Multi-Agent Pipeline Findings", section_style))
    if is_six_agent:
        acq = agent_results.get("document_acquisition") or {}
        ocr = agent_results.get("ocr_extraction") or {}
        info = agent_results.get("information_extraction") or {}
        rules = agent_results.get("rule_validation") or {}
        fraud = agent_results.get("consistency_fraud") or {}
        dec = agent_results.get("explainable_decision") or {}

        agent_rows = [
            [
                Paragraph("<b>Agent</b>", body_style),
                Paragraph("<b>Structured Outcome</b>", body_style),
            ],
            [
                Paragraph("1. Document Acquisition Agent", body_style),
                Paragraph(
                    f"Status: {_safe_text(acq.get('validation_status'))} · Format: {_safe_text(acq.get('file_type'))} · SHA-256: {_safe_text(str(acq.get('sha256_hash', ''))[:16])}...",
                    body_style,
                ),
            ],
            [
                Paragraph("2. OCR and Text Extraction Agent", body_style),
                Paragraph(
                    f"Method: {_safe_text(ocr.get('extraction_method'))} · Pages: {_safe_text(ocr.get('page_count'))} · Words: {_safe_text(ocr.get('word_count'))}",
                    body_style,
                ),
            ],
            [
                Paragraph("3. Information Extraction Agent", body_style),
                Paragraph(
                    f"{_safe_text(info.get('document_type'))} ({_safe_text(info.get('category'))}, Confidence: {_safe_text(info.get('classification_confidence'))}%)",
                    body_style,
                ),
            ],
            [
                Paragraph("4. Rule Validation Agent", body_style),
                Paragraph(
                    f"Status: {_safe_text(rules.get('validation_status'))} · {_safe_text(rules.get('summary'))}",
                    body_style,
                ),
            ],
            [
                Paragraph("5. Consistency &amp; Fraud Intelligence", body_style),
                Paragraph(
                    f"Score: {_safe_text(fraud.get('risk_score'))}/100 ({_safe_text(fraud.get('risk_tier'))}) · Consistency: {_safe_text(fraud.get('consistency_status'))}",
                    body_style,
                ),
            ],
            [
                Paragraph("6. Explainable Decision Generation", body_style),
                Paragraph(
                    f"Decision: {_safe_text(dec.get('final_decision'))} — {_safe_text(dec.get('short_explanation'))}",
                    body_style,
                ),
            ],
        ]
    else:
        cls_res = agent_results.get("classification") or {}
        fraud_res = agent_results.get("fraud_detection") or {}
        cons_res = agent_results.get("consistency_verification") or {}
        xai_res = agent_results.get("explainable_ai") or {}
        agent_rows = [
            [
                Paragraph("<b>Agent</b>", body_style),
                Paragraph("<b>Key Outcome</b>", body_style),
            ],
            [
                Paragraph("1. Document Classification", body_style),
                Paragraph(
                    f"{_safe_text(cls_res.get('document_type'))} ({_safe_text(cls_res.get('category'))}, Confidence: {_safe_text(cls_res.get('classification_confidence'))}%)",
                    body_style,
                ),
            ],
            [
                Paragraph("2. Fraud Detection", body_style),
                Paragraph(
                    f"Score: {_safe_text(fraud_res.get('risk_score'))}/100 — {_safe_text(fraud_res.get('explanation'))}",
                    body_style,
                ),
            ],
            [
                Paragraph("3. Consistency Verification", body_style),
                Paragraph(
                    f"Status: {_safe_text(cons_res.get('consistency_status'))}",
                    body_style,
                ),
            ],
            [
                Paragraph("4. Explainable AI", body_style),
                Paragraph(_safe_text(xai_res.get("short_explanation")), body_style),
            ],
        ]

    agent_table = Table(agent_rows, colWidths=[2.3 * inch, 5.0 * inch])
    agent_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), BORDER),
                ("GRID", (0, 0), (-1, -1), 0.6, BORDER),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    story.append(agent_table)

    # Rule Validation Table (when 6-agent data present)
    rule_results = analysis.get("rule_validation_results") or agent_results.get("rule_validation") or {}
    rule_checks = rule_results.get("rule_checks") or []
    if rule_checks:
        story.append(Paragraph("Rule Validation Checks (Agent 4)", section_style))
        rule_rows = [
            [
                Paragraph("<b>Rule</b>", body_style),
                Paragraph("<b>Status</b>", body_style),
                Paragraph("<b>Details</b>", body_style),
            ]
        ]
        for rc in rule_checks:
            rule_rows.append(
                [
                    Paragraph(f"{_safe_text(rc.get('rule_id'))}: {_safe_text(rc.get('rule_name'))}", body_style),
                    Paragraph(_safe_text(rc.get("status")), body_style),
                    Paragraph(_safe_text(rc.get("details")), body_style),
                ]
            )
        rule_table = Table(rule_rows, colWidths=[2.2 * inch, 0.9 * inch, 4.2 * inch])
        rule_table.setStyle(
            TableStyle(
                [
                    ("BACKGROUND", (0, 0), (-1, 0), BORDER),
                    ("GRID", (0, 0), (-1, -1), 0.5, BORDER),
                    ("VALIGN", (0, 0), (-1, -1), "TOP"),
                    ("LEFTPADDING", (0, 0), (-1, -1), 7),
                    ("RIGHTPADDING", (0, 0), (-1, -1), 7),
                    ("TOPPADDING", (0, 0), (-1, -1), 5),
                    ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ]
            )
        )
        story.append(rule_table)

    # Suspicious Indicators
    story.append(Paragraph("Fraud Intelligence & Suspicious Indicators", section_style))
    indicators = analysis.get("suspicious_indicators") or []
    if indicators:
        for idx, item in enumerate(indicators, start=1):
            if isinstance(item, dict):
                story.append(
                    Paragraph(
                        f"<b>{idx}. [{_safe_text(item.get('severity'))}] {_safe_text(item.get('indicator'))}</b><br/>"
                        f"Evidence: {_safe_text(item.get('evidence'))}<br/>"
                        f"Explanation: {_safe_text(item.get('explanation'))}",
                        body_style,
                    )
                )
            else:
                story.append(Paragraph(f"{idx}. {_safe_text(item)}", body_style))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("No significant suspicious indicators detected.", body_style))

    # Missing & Inconsistent Information
    story.append(Paragraph("Missing Information", section_style))
    missing = analysis.get("missing_information") or []
    if missing:
        for item in missing:
            story.append(Paragraph(f"• {_safe_text(item)}", body_style))
    else:
        story.append(Paragraph("No critical missing fields identified.", body_style))

    inconsistent = analysis.get("inconsistent_information") or []
    if inconsistent:
        story.append(Paragraph("Inconsistent Information", section_style))
        for item in inconsistent:
            if isinstance(item, dict):
                story.append(
                    Paragraph(
                        f"• <b>{_safe_text(item.get('field'))}</b>: {_safe_text(item.get('issue'))} — {_safe_text(item.get('details'))}",
                        body_style,
                    )
                )
            else:
                story.append(Paragraph(f"• {_safe_text(item)}", body_style))

    # RAG Reference Knowledge Applied
    rag_refs = analysis.get("rag_references") or []
    if rag_refs:
        story.append(Paragraph("Reference Knowledge Base Context (RAG)", section_style))
        for ref in rag_refs:
            story.append(
                Paragraph(
                    f"• <b>{_safe_text(ref.get('category'))}</b> "
                    f"(Authority: {_safe_text(ref.get('issuing_authority'))}, "
                    f"Relevance: {_safe_text(ref.get('relevance_score'))})",
                    body_style,
                )
            )

    # Recommendations
    story.append(Paragraph("Recommended Actions", section_style))
    recommendations = analysis.get("recommendations") or []
    if recommendations:
        for rec in recommendations:
            story.append(Paragraph(f"• {_safe_text(rec)}", body_style))
    else:
        story.append(Paragraph("Proceed with standard archival review.", body_style))

    story.append(Spacer(1, 14))
    disclaimer_text = analysis.get(
        "disclaimer",
        "AI-generated risk assessments are preliminary indicators and do not independently establish document authenticity or fraud.",
    )
    disclaimer_box = Table(
        [[Paragraph(f"<b>Disclaimer:</b> {_safe_text(disclaimer_text)}", muted_style)]],
        colWidths=[7.3 * inch],
    )
    disclaimer_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), SLATE_BG),
                ("BOX", (0, 0), (-1, -1), 0.75, BLUE),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]
        )
    )
    story.append(disclaimer_box)

    doc.build(story)
    return report_path


def remove_report_file(file_id: str) -> bool:
    """Safely delete generated PDF report for a verification ID."""
    safe_id = Path(file_id).name
    target = (REPORTS_DIR / f"{safe_id}_report.pdf").resolve()
    if target.parent != REPORTS_DIR.resolve():
        return False
    if target.exists() and target.is_file():
        target.unlink()
        return True
    return False
