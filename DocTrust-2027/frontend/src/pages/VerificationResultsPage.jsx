import React, { useCallback, useEffect, useState } from "react";
import { useLocation, useParams, Link } from "react-router-dom";
import {
  Download,
  Printer,
  ChevronDown,
  ChevronUp,
  ArrowLeft,
  FileText,
  Calendar,
  Cpu,
  AlertTriangle,
  HelpCircle,
  GitCompare,
  Sparkles,
  CheckCircle2,
  ShieldAlert,
  Braces,
  ClipboardCheck,
  ShieldCheck,
} from "lucide-react";

import {
  extractApiError,
  getReportDownloadUrl,
  getVerification,
} from "../services/api";
import { formatDateTime } from "../components/VerificationTable";
import PageHeader from "../components/PageHeader";
import RiskScore from "../components/RiskScore";
import SixAgentPipeline from "../components/SixAgentPipeline";
import LoadingSkeleton from "../components/LoadingSkeleton";
import ErrorMessage from "../components/ErrorMessage";

function AccordionSection({ title, icon: Icon, count, defaultOpen = true, badgeColor, children }) {
  const [open, setOpen] = useState(defaultOpen);

  return (
    <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card overflow-hidden">
      <button
        type="button"
        onClick={() => setOpen((v) => !v)}
        className="w-full px-6 py-4 flex items-center justify-between gap-3 text-left hover:bg-[#F4F7FC]/50 transition-colors"
      >
        <div className="flex items-center gap-3">
          {Icon && (
            <div className="w-9 h-9 rounded-xl bg-[#F4F7FC] border border-[#E5EAF2] text-[#102D54] flex items-center justify-center shrink-0">
              <Icon className="w-4 h-4" />
            </div>
          )}
          <span className="text-base font-bold text-[#172B4D]">{title}</span>
          {typeof count === "number" && (
            <span
              className={`px-2.5 py-0.5 rounded-full text-xs font-bold ${
                badgeColor || "bg-[#F4F7FC] text-[#172B4D]"
              }`}
            >
              {count}
            </span>
          )}
        </div>
        {open ? (
          <ChevronUp className="w-5 h-5 text-[#68768B]" />
        ) : (
          <ChevronDown className="w-5 h-5 text-[#68768B]" />
        )}
      </button>

      {open && (
        <div className="px-6 pb-6 pt-2 border-t border-[#E5EAF2]/70">
          {children}
        </div>
      )}
    </div>
  );
}

function FieldGroup({ label, items = [] }) {
  return (
    <div className="rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/60 p-3.5">
      <p className="text-[11px] font-bold uppercase tracking-wider text-[#68768B] mb-2">
        {label}
      </p>
      {items.length === 0 ? (
        <p className="text-xs text-[#68768B] italic">None detected</p>
      ) : (
        <div className="flex flex-wrap gap-1.5">
          {items.map((item, idx) => (
            <span
              key={idx}
              className="px-2.5 py-1 rounded-lg bg-white border border-[#E5EAF2] text-xs font-medium text-[#172B4D]"
            >
              {item}
            </span>
          ))}
        </div>
      )}
    </div>
  );
}

const RULE_STATUS_STYLES = {
  PASSED: "bg-[#16A36A]/10 text-[#16A36A] border-[#16A36A]/25",
  WARNING: "bg-[#F2A43A]/15 text-[#D97706] border-[#F2A43A]/30",
  FAILED: "bg-[#E64D5A]/10 text-[#E64D5A] border-[#E64D5A]/25",
};

function buildCompletedStatesFromResult(result) {
  const agents = result.agent_results || {};
  if (agents.document_acquisition) {
    const acq = agents.document_acquisition || {};
    const ocr = agents.ocr_extraction || {};
    const info = agents.information_extraction || {};
    const rules = agents.rule_validation || {};
    const fraud = agents.consistency_fraud || {};
    const dec = agents.explainable_decision || {};

    return {
      document_acquisition: {
        status: "completed",
        detail: `${acq.validation_status || "VALIDATED"} · ${acq.file_type || result.file_type} · ${result.file_id.slice(0, 10)}`,
      },
      ocr_extraction: {
        status: "completed",
        detail: `${ocr.extraction_method || result.extraction_method} · ${ocr.page_count || result.page_count} page(s) · ${ocr.word_count || "—"} words`,
      },
      information_extraction: {
        status: "completed",
        detail: `${info.document_type || result.document_type} (${info.category || result.category}) · ${info.classification_confidence ?? "—"}% conf.`,
      },
      rule_validation: {
        status: "completed",
        detail: `${rules.validation_status || "CHECKED"} · ${rules.rules_passed ?? 0}/${rules.rules_checked ?? 0} rules passed`,
      },
      consistency_fraud: {
        status: "completed",
        detail: `Score: ${fraud.risk_score ?? result.risk_score}/100 (${fraud.risk_tier || result.risk_tier || result.risk_level})`,
      },
      explainable_decision: {
        status: "completed",
        detail: `Decision: ${(dec.final_decision || result.final_decision || "REVIEW_RECOMMENDED").replace(/_/g, " ")}`,
      },
    };
  }

  // Legacy 4-agent record fallback
  const cls = agents.classification || {};
  const fraud = agents.fraud_detection || {};
  const cons = agents.consistency_verification || {};
  const xai = agents.explainable_ai || {};
  return {
    document_acquisition: {
      status: "completed",
      detail: `${result.file_type || "FILE"} · ${result.file_id.slice(0, 10)}`,
    },
    ocr_extraction: {
      status: "completed",
      detail: `${result.extraction_method || "Extracted"} · ${result.page_count || 1} page(s)`,
    },
    information_extraction: {
      status: "completed",
      detail: `${cls.document_type || result.document_type} (${cls.category || result.category})`,
    },
    rule_validation: {
      status: "completed",
      detail: `Legacy check: ${cons.consistency_status || "CHECKED"}`,
    },
    consistency_fraud: {
      status: "completed",
      detail: `Score: ${fraud.risk_score ?? result.risk_score}/100`,
    },
    explainable_decision: {
      status: "completed",
      detail: xai.short_explanation || result.short_explanation || "Assessment generated",
    },
  };
}

export default function VerificationResultsPage() {
  const { fileId } = useParams();
  const location = useLocation();
  const initialState = location.state?.result || null;

  const [result, setResult] = useState(initialState);
  const [loading, setLoading] = useState(!initialState);
  const [error, setError] = useState("");

  const fetchDetail = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await getVerification(fileId);
      setResult(data);
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoading(false);
    }
  }, [fileId]);

  useEffect(() => {
    if (!initialState || initialState.file_id !== fileId) {
      fetchDetail();
    }
  }, [fileId, initialState, fetchDetail]);

  if (loading) {
    return (
      <div className="space-y-6">
        <LoadingSkeleton rows={3} />
        <LoadingSkeleton rows={5} />
      </div>
    );
  }

  if (error || !result) {
    return (
      <div className="space-y-4">
        <Link
          to="/history"
          className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#2563EB]"
        >
          <ArrowLeft className="w-4 h-4" />
          Back to Verification History
        </Link>
        <ErrorMessage
          title="Verification Record Not Found"
          message={error || "The requested verification record could not be loaded."}
          onRetry={fetchDetail}
        />
      </div>
    );
  }

  const agents = result.agent_results || {};
  const extractedInfo =
    result.extracted_information ||
    agents.information_extraction ||
    agents.classification ||
    {};
  const fields = extractedInfo.extracted_fields || {};
  const ruleValidation =
    result.rule_validation_results || agents.rule_validation || null;
  const ruleChecks = ruleValidation?.rule_checks || [];

  const indicators = result.suspicious_indicators || [];
  const missingInfo = result.missing_information || [];
  const inconsistentInfo = result.inconsistent_information || [];
  const supportingEvidence = result.supporting_evidence || [];
  const detectedIssues = result.detected_issues || [];
  const recommendations = result.recommendations || [];
  const ragReferences =
    result.rag_references || agents.consistency_fraud?.rag_references || [];
  const statisticalBaseline =
    result.statistical_baseline ||
    agents.consistency_fraud?.statistical_baseline ||
    null;
  const pipelineStates = buildCompletedStatesFromResult(result);

  const decisionLabel = (
    result.final_decision ||
    (result.risk_score <= 30
      ? "APPROVED_LOW_RISK"
      : result.risk_score <= 60
      ? "REVIEW_RECOMMENDED"
      : "ESCALATE_HIGH_RISK")
  ).replace(/_/g, " ");

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification Results"
        subtitle="Six-agent AI verification audit, rule validation, and explainable fraud intelligence"
        actions={
          <div className="flex flex-wrap items-center gap-2.5 no-print">
            <a
              href={getReportDownloadUrl(result.file_id)}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-sm font-semibold shadow-soft transition-colors"
            >
              <Download className="w-4 h-4" />
              <span>Download Report</span>
            </a>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-[#E5EAF2] hover:border-[#2563EB] text-sm font-semibold text-[#172B4D] transition-colors"
            >
              <Printer className="w-4 h-4" />
              <span>Print</span>
            </button>
          </div>
        }
      />

      {/* Document Metadata Bar */}
      <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#2563EB]/10 text-[#2563EB] flex items-center justify-center shrink-0">
            <FileText className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-medium text-[#68768B]">Document Name</p>
            <p className="text-sm font-bold text-[#172B4D] truncate">
              {result.filename}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#7655D9]/10 text-[#7655D9] flex items-center justify-center shrink-0">
            <Cpu className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-medium text-[#68768B]">Document Type</p>
            <p className="text-sm font-bold text-[#172B4D] truncate">
              {result.document_type}
            </p>
          </div>
        </div>

        <div className="flex items-center gap-3">
          <div className="w-10 h-10 rounded-xl bg-[#102D54]/10 text-[#102D54] flex items-center justify-center shrink-0">
            <Calendar className="w-5 h-5" />
          </div>
          <div className="min-w-0">
            <p className="text-xs font-medium text-[#68768B]">Verification Date</p>
            <p className="text-sm font-bold text-[#172B4D] truncate">
              {formatDateTime(result.created_at)}
            </p>
          </div>
        </div>

        <div className="flex items-center justify-between sm:justify-start gap-3">
          <div>
            <p className="text-xs font-medium text-[#68768B]">Final Decision</p>
            <p className="text-xs font-bold text-[#102D54] mt-0.5">
              {decisionLabel}
            </p>
            <p className="text-[11px] font-mono text-[#68768B]">
              ID: {result.file_id.slice(0, 12)}
            </p>
          </div>
        </div>
      </div>

      {/* Main Circular Risk Gauge Card */}
      <RiskScore
        score={result.risk_score}
        riskLevel={result.risk_level}
        summary={result.summary}
        shortExplanation={result.short_explanation}
      />

      {/* Six-Agent Execution Visualization & Results */}
      <SixAgentPipeline
        mode="results"
        agentStates={pipelineStates}
        finalSummary={`${decisionLabel} · Risk Score ${result.risk_score}/100 (${result.risk_level})`}
        showProgress
      />

      {/* Extracted Information (Agent 3) */}
      <AccordionSection
        title="Extracted Document Information (Agent 3)"
        icon={Braces}
        defaultOpen
      >
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3 pt-2">
          <FieldGroup label="Names" items={fields.names || []} />
          <FieldGroup label="Dates" items={fields.dates || []} />
          <FieldGroup label="Addresses" items={fields.addresses || []} />
          <FieldGroup label="Document Identifiers" items={fields.document_identifiers || []} />
          <FieldGroup label="Amounts & Grades" items={fields.amounts || []} />
          <FieldGroup label="Issuing Authorities" items={fields.issuing_authorities || []} />
        </div>
        {fields.additional_fields && Object.keys(fields.additional_fields).length > 0 && (
          <div className="mt-3 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/60 p-3.5">
            <p className="text-[11px] font-bold uppercase tracking-wider text-[#68768B] mb-2">
              Additional Extracted Attributes
            </p>
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 text-xs">
              {Object.entries(fields.additional_fields).map(([k, v]) => (
                <div
                  key={k}
                  className="bg-white border border-[#E5EAF2] rounded-lg px-3 py-2 flex justify-between gap-2"
                >
                  <span className="font-semibold text-[#68768B]">{k}</span>
                  <span className="font-medium text-[#172B4D] text-right">{String(v)}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </AccordionSection>

      {/* Rule Validation Results (Agent 4) */}
      {ruleValidation && (
        <AccordionSection
          title="Rule Validation Results (Agent 4)"
          icon={ClipboardCheck}
          count={ruleChecks.length}
          badgeColor={
            ruleValidation.validation_status === "VALID"
              ? "bg-[#16A36A]/10 text-[#16A36A]"
              : ruleValidation.validation_status === "WARNINGS"
              ? "bg-[#F2A43A]/15 text-[#D97706]"
              : "bg-[#E64D5A]/10 text-[#E64D5A]"
          }
          defaultOpen
        >
          <p className="text-xs text-[#68768B] pt-2 mb-3">
            {ruleValidation.summary}
          </p>
          <div className="space-y-2">
            {ruleChecks.map((rule) => (
              <div
                key={rule.rule_id}
                className="rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/50 px-4 py-3 flex flex-col sm:flex-row sm:items-center justify-between gap-2"
              >
                <div>
                  <p className="text-sm font-bold text-[#172B4D]">
                    <span className="font-mono text-xs text-[#4F46E5] mr-2">
                      {rule.rule_id}
                    </span>
                    {rule.rule_name}
                  </p>
                  <p className="text-xs text-[#68768B] mt-0.5">{rule.details}</p>
                </div>
                <span
                  className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border self-start sm:self-center shrink-0 ${
                    RULE_STATUS_STYLES[rule.status] || RULE_STATUS_STYLES.WARNING
                  }`}
                >
                  {rule.status}
                </span>
              </div>
            ))}
          </div>
        </AccordionSection>
      )}

      {/* Fraud Intelligence, Evidence, Consistency & Explainability Accordions */}
      <div className="space-y-4">
        <AccordionSection
          title="Fraud Intelligence & Suspicious Indicators (Agent 5)"
          icon={AlertTriangle}
          count={indicators.length}
          badgeColor={
            indicators.length > 0
              ? "bg-[#E64D5A]/10 text-[#E64D5A]"
              : "bg-[#16A36A]/10 text-[#16A36A]"
          }
          defaultOpen
        >
          {indicators.length === 0 ? (
            <p className="text-sm text-[#16A36A] font-medium pt-2">
              No significant suspicious indicators were flagged by Agent 5.
            </p>
          ) : (
            <div className="space-y-3 pt-2">
              {indicators.map((item, idx) => {
                const sev = (item.severity || "MEDIUM").toUpperCase();
                const sevStyle =
                  sev === "HIGH"
                    ? "bg-[#E64D5A]/10 text-[#E64D5A] border-[#E64D5A]/25"
                    : sev === "MEDIUM"
                    ? "bg-[#F2A43A]/15 text-[#D97706] border-[#F2A43A]/30"
                    : "bg-[#16A36A]/10 text-[#16A36A] border-[#16A36A]/25";
                return (
                  <div
                    key={idx}
                    className="rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/60 p-4 space-y-1.5"
                  >
                    <div className="flex flex-wrap items-center justify-between gap-2">
                      <h4 className="text-sm font-bold text-[#172B4D]">
                        {item.indicator || String(item)}
                      </h4>
                      <span
                        className={`px-2.5 py-0.5 rounded-full text-[11px] font-bold border ${sevStyle}`}
                      >
                        {sev}
                      </span>
                    </div>
                    {item.evidence && (
                      <p className="text-xs text-[#102D54]">
                        <strong>Evidence:</strong> {item.evidence}
                      </p>
                    )}
                    {item.explanation && (
                      <p className="text-xs text-[#68768B] leading-relaxed">
                        {item.explanation}
                      </p>
                    )}
                  </div>
                );
              })}
            </div>
          )}
        </AccordionSection>

        {(supportingEvidence.length > 0 || detectedIssues.length > 0) && (
          <AccordionSection
            title="Supporting Evidence & Detected Issues (Agent 6)"
            icon={ShieldCheck}
            defaultOpen
          >
            <div className="grid grid-cols-1 md:grid-cols-2 gap-4 pt-2">
              <div className="rounded-xl border border-[#16A36A]/25 bg-[#16A36A]/5 p-4">
                <p className="text-xs font-bold uppercase tracking-wider text-[#16A36A] mb-2">
                  Supporting Evidence
                </p>
                {supportingEvidence.length === 0 ? (
                  <p className="text-xs text-[#68768B]">None recorded.</p>
                ) : (
                  <ul className="space-y-1.5 text-xs text-[#172B4D]">
                    {supportingEvidence.map((item, idx) => (
                      <li key={idx}>• {item}</li>
                    ))}
                  </ul>
                )}
              </div>

              <div className="rounded-xl border border-[#E64D5A]/25 bg-[#E64D5A]/5 p-4">
                <p className="text-xs font-bold uppercase tracking-wider text-[#E64D5A] mb-2">
                  Detected Issues
                </p>
                {detectedIssues.length === 0 ? (
                  <p className="text-xs text-[#16A36A]">No critical issues detected.</p>
                ) : (
                  <ul className="space-y-1.5 text-xs text-[#172B4D]">
                    {detectedIssues.map((item, idx) => (
                      <li key={idx}>• {item}</li>
                    ))}
                  </ul>
                )}
              </div>
            </div>
          </AccordionSection>
        )}

        <AccordionSection
          title="Missing Information"
          icon={HelpCircle}
          count={missingInfo.length}
          badgeColor={
            missingInfo.length > 0
              ? "bg-[#F2A43A]/15 text-[#D97706]"
              : "bg-[#16A36A]/10 text-[#16A36A]"
          }
          defaultOpen={missingInfo.length > 0}
        >
          {missingInfo.length === 0 ? (
            <p className="text-sm text-[#16A36A] font-medium pt-2">
              All expected core fields for this document type appear present.
            </p>
          ) : (
            <ul className="space-y-2 pt-2">
              {missingInfo.map((item, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2.5 text-sm text-[#172B4D]"
                >
                  <span className="w-2 h-2 rounded-full bg-[#F2A43A] mt-2 shrink-0" />
                  <span>{item}</span>
                </li>
              ))}
            </ul>
          )}
        </AccordionSection>

        <AccordionSection
          title="Inconsistent Information"
          icon={GitCompare}
          count={inconsistentInfo.length}
          badgeColor={
            inconsistentInfo.length > 0
              ? "bg-[#E64D5A]/10 text-[#E64D5A]"
              : "bg-[#16A36A]/10 text-[#16A36A]"
          }
          defaultOpen={inconsistentInfo.length > 0}
        >
          {inconsistentInfo.length === 0 ? (
            <p className="text-sm text-[#16A36A] font-medium pt-2">
              No internal field contradictions were detected.
            </p>
          ) : (
            <div className="space-y-2.5 pt-2">
              {inconsistentInfo.map((item, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-[#E64D5A]/20 bg-[#E64D5A]/5 p-3.5"
                >
                  <p className="text-sm font-bold text-[#172B4D]">
                    {item.field || "Field"} — {item.issue}
                  </p>
                  <p className="text-xs text-[#68768B] mt-1">{item.details}</p>
                </div>
              ))}
            </div>
          )}
        </AccordionSection>

        <AccordionSection
          title="Explainable Final Decision & AI Rationale (Agent 6)"
          icon={Sparkles}
          defaultOpen
        >
          <p className="text-sm text-[#172B4D] leading-relaxed whitespace-pre-line pt-2">
            {result.explanation}
          </p>
        </AccordionSection>

        {ragReferences.length > 0 && (
          <AccordionSection
            title="RAG Knowledge Base References (Agent 5)"
            icon={Braces}
            count={ragReferences.length}
            badgeColor="bg-[#4F46E5]/10 text-[#4F46E5]"
            defaultOpen={false}
          >
            <div className="space-y-3 pt-2">
              {ragReferences.map((ref, idx) => (
                <div
                  key={idx}
                  className="rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/60 p-4 space-y-2"
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <p className="text-sm font-bold text-[#172B4D]">
                      {ref.category}
                    </p>
                    <span className="text-xs font-semibold text-[#4F46E5] bg-white border border-[#E5EAF2] px-2.5 py-0.5 rounded-full">
                      Relevance: {ref.relevance_score}
                    </span>
                  </div>
                  <p className="text-xs text-[#68768B]">
                    Issuing Authority Reference: <strong className="text-[#172B4D]">{ref.issuing_authority}</strong>
                  </p>
                  {ref.format_rules?.length > 0 && (
                    <div className="text-xs text-[#172B4D]">
                      <strong>Format Rules:</strong> {ref.format_rules.join(" · ")}
                    </div>
                  )}
                </div>
              ))}
              {statisticalBaseline && (
                <div className="rounded-xl border border-[#E5EAF2] bg-white p-3.5 text-xs text-[#68768B]">
                  <strong className="text-[#172B4D]">Historical Statistical Baseline: </strong>
                  {statisticalBaseline.status === "computed"
                    ? `${statisticalBaseline.sample_count} records · Global Mean Score: ${statisticalBaseline.global_mean_risk_score}/100 (σ = ${statisticalBaseline.global_std_dev})`
                    : statisticalBaseline.note}
                </div>
              )}
            </div>
          </AccordionSection>
        )}

        <AccordionSection
          title="Recommended Actions"
          icon={CheckCircle2}
          count={recommendations.length}
          badgeColor="bg-[#2563EB]/10 text-[#2563EB]"
          defaultOpen
        >
          {recommendations.length === 0 ? (
            <p className="text-sm text-[#68768B] pt-2">
              No additional actions specified.
            </p>
          ) : (
            <ul className="space-y-2.5 pt-2">
              {recommendations.map((rec, idx) => (
                <li
                  key={idx}
                  className="flex items-start gap-2.5 text-sm text-[#172B4D]"
                >
                  <CheckCircle2 className="w-4 h-4 text-[#2563EB] mt-0.5 shrink-0" />
                  <span>{rec}</span>
                </li>
              ))}
            </ul>
          )}
        </AccordionSection>
      </div>

      {/* Mandatory Preliminary Assessment Disclaimer */}
      <div className="rounded-2xl bg-[#102D54] text-white p-5 flex items-start gap-3.5 shadow-card">
        <ShieldAlert className="w-5 h-5 text-[#F2A43A] shrink-0 mt-0.5" />
        <div className="text-xs sm:text-sm leading-relaxed text-slate-200">
          <span className="font-bold text-white">Preliminary Assessment Notice: </span>
          {result.disclaimer ||
            "AI-generated risk assessments are preliminary indicators and do not independently establish document authenticity or fraud."}
        </div>
      </div>
    </div>
  );
}
