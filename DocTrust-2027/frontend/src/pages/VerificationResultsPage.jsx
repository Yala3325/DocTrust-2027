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
} from "lucide-react";

import {
  extractApiError,
  getReportDownloadUrl,
  getVerification,
} from "../services/api";
import { formatDateTime } from "../components/VerificationTable";
import PageHeader from "../components/PageHeader";
import RiskScore from "../components/RiskScore";
import RiskBadge from "../components/RiskBadge";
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
  const cls = agents.classification || {};
  const fraud = agents.fraud_detection || {};
  const consistency = agents.consistency_verification || {};
  const xai = agents.explainable_ai || {};

  const indicators = result.suspicious_indicators || [];
  const missingInfo = result.missing_information || [];
  const inconsistentInfo = result.inconsistent_information || [];
  const recommendations = result.recommendations || [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification Results"
        subtitle="Multi-agent AI risk evaluation and explainable audit breakdown"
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
            <p className="text-xs font-medium text-[#68768B]">Verification ID</p>
            <p className="text-xs font-mono font-semibold text-[#172B4D] mt-0.5">
              {result.file_id}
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

      {/* 4 Agent Result Cards */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[#2563EB]">
              Agent 1 &middot; Classification
            </span>
            <span className="text-xs font-bold text-[#102D54] bg-[#F4F7FC] px-2 py-0.5 rounded-full">
              {cls.classification_confidence ?? "—"}% conf.
            </span>
          </div>
          <p className="text-sm font-bold text-[#172B4D]">
            {cls.document_type || result.document_type}
          </p>
          <p className="text-xs text-[#68768B]">
            Category: <strong className="text-[#172B4D]">{cls.category || result.category}</strong>
          </p>
          <p className="text-xs text-[#68768B] line-clamp-3">{cls.purpose}</p>
        </div>

        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[#E64D5A]">
              Agent 2 &middot; Fraud Detection
            </span>
            <RiskBadge level={fraud.risk_level || result.risk_level} size="sm" />
          </div>
          <p className="text-sm font-bold text-[#172B4D]">
            Signal Score: {fraud.risk_score ?? result.risk_score}/100
          </p>
          <p className="text-xs text-[#68768B] line-clamp-4">
            {fraud.explanation || "No fraud explanation recorded."}
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[#F2A43A]">
              Agent 3 &middot; Consistency Check
            </span>
            <span className="text-xs font-bold px-2 py-0.5 rounded-full bg-[#F4F7FC] text-[#172B4D]">
              {consistency.consistency_status || "CHECKED"}
            </span>
          </div>
          <p className="text-sm font-bold text-[#172B4D]">
            {missingInfo.length} missing &middot; {inconsistentInfo.length} inconsistent
          </p>
          <p className="text-xs text-[#68768B] line-clamp-4">
            {(consistency.validation_findings || []).slice(0, 2).join(" • ") ||
              "Structural and logical field checks completed."}
          </p>
        </div>

        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 space-y-2.5">
          <div className="flex items-center justify-between">
            <span className="text-xs font-bold uppercase tracking-wider text-[#7655D9]">
              Agent 4 &middot; Explainable AI
            </span>
            <span className="text-xs font-bold text-[#7655D9]">
              {recommendations.length} actions
            </span>
          </div>
          <p className="text-sm font-bold text-[#172B4D]">
            Final Score: {xai.risk_score ?? result.risk_score}/100
          </p>
          <p className="text-xs text-[#68768B] line-clamp-4">
            {xai.short_explanation || result.short_explanation}
          </p>
        </div>
      </div>

      {/* Expandable Detail Accordions */}
      <div className="space-y-4">
        <AccordionSection
          title="Suspicious Indicators"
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
              No significant suspicious indicators were flagged by Agent 2.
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

        <AccordionSection
          title="Missing Information"
          icon={HelpCircle}
          count={missingInfo.length}
          badgeColor={
            missingInfo.length > 0
              ? "bg-[#F2A43A]/15 text-[#D97706]"
              : "bg-[#16A36A]/10 text-[#16A36A]"
          }
          defaultOpen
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
          defaultOpen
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
          title="AI Explanation"
          icon={Sparkles}
          defaultOpen
        >
          <p className="text-sm text-[#172B4D] leading-relaxed whitespace-pre-line pt-2">
            {result.explanation}
          </p>
        </AccordionSection>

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
