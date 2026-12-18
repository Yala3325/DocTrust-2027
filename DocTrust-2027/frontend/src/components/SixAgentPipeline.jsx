import React from "react";
import {
  FileUp,
  ScanText,
  Braces,
  ClipboardCheck,
  ShieldAlert,
  Sparkles,
  FileCheck2,
  ArrowRight,
  ArrowDown,
  Clock,
  Loader2,
  CheckCircle2,
  XCircle,
} from "lucide-react";

export const SIX_AGENTS_CONFIG = [
  {
    key: "document_acquisition",
    stepNumber: 1,
    title: "Document Acquisition Agent",
    shortTitle: "Document Acquisition",
    description:
      "Validates PDF/JPG/JPEG/PNG/TXT format, size, and signature; assigns unique ID & stores securely.",
    accent: "from-[#2563EB] to-[#3B82F6]",
    badgeText: "text-[#2563EB]",
    softBg: "bg-[#2563EB]/10",
    icon: FileUp,
  },
  {
    key: "ocr_extraction",
    stepNumber: 2,
    title: "OCR and Text Extraction Agent",
    shortTitle: "OCR & Text Extraction",
    description:
      "Extracts text via PyMuPDF & EasyOCR, performs preprocessing/cleaning, and detects extraction errors.",
    accent: "from-[#3B82F6] to-[#4F46E5]",
    badgeText: "text-[#3B82F6]",
    softBg: "bg-[#3B82F6]/10",
    icon: ScanText,
  },
  {
    key: "information_extraction",
    stepNumber: 3,
    title: "Information Extraction Agent",
    shortTitle: "Information Extraction",
    description:
      "Identifies names, dates, addresses, IDs, and amounts; structures JSON and flags missing fields.",
    accent: "from-[#4F46E5] to-[#6366F1]",
    badgeText: "text-[#4F46E5]",
    softBg: "bg-[#4F46E5]/10",
    icon: Braces,
  },
  {
    key: "rule_validation",
    stepNumber: 4,
    title: "Rule Validation Agent",
    shortTitle: "Rule Validation",
    description:
      "Validates Aadhaar Verhoeff, PAN/Passport/DL formats, mandatory fields, and date/logic rules.",
    accent: "from-[#6366F1] to-[#7C3AED]",
    badgeText: "text-[#6366F1]",
    softBg: "bg-[#6366F1]/10",
    icon: ClipboardCheck,
  },
  {
    key: "consistency_fraud",
    stepNumber: 5,
    title: "Consistency and Fraud Intelligence Agent",
    shortTitle: "Consistency & Fraud AI",
    description:
      "Retrieves RAG rules, detects contradictions & manipulation signals via Gemini, and scores 0–100 risk.",
    accent: "from-[#7C3AED] to-[#7655D9]",
    badgeText: "text-[#7C3AED]",
    softBg: "bg-[#7C3AED]/10",
    icon: ShieldAlert,
  },
  {
    key: "explainable_decision",
    stepNumber: 6,
    title: "Explainable Decision Generation Agent",
    shortTitle: "Explainable Decision",
    description:
      "Synthesizes all upstream outputs into final decision, evidence-backed rationale & recommendations.",
    accent: "from-[#7655D9] to-[#102D54]",
    badgeText: "text-[#7655D9]",
    softBg: "bg-[#7655D9]/10",
    icon: Sparkles,
  },
];

const STATUS_STYLES = {
  waiting: {
    label: "Waiting",
    pill: "bg-[#F4F7FC] text-[#68768B] border-[#E5EAF2]",
    border: "border-[#E5EAF2]",
    icon: Clock,
    iconClass: "text-[#68768B]",
  },
  processing: {
    label: "Processing",
    pill: "bg-[#2563EB]/10 text-[#2563EB] border-[#2563EB]/30",
    border: "border-[#2563EB] shadow-soft ring-2 ring-[#2563EB]/15",
    icon: Loader2,
    iconClass: "text-[#2563EB] animate-spin",
  },
  completed: {
    label: "Completed",
    pill: "bg-[#16A36A]/10 text-[#16A36A] border-[#16A36A]/30",
    border: "border-[#16A36A]/40",
    icon: CheckCircle2,
    iconClass: "text-[#16A36A]",
  },
  failed: {
    label: "Failed",
    pill: "bg-[#E64D5A]/10 text-[#E64D5A] border-[#E64D5A]/30",
    border: "border-[#E64D5A]/45",
    icon: XCircle,
    iconClass: "text-[#E64D5A]",
  },
  ready: {
    label: "Ready",
    pill: "bg-[#4F46E5]/10 text-[#4F46E5] border-[#4F46E5]/25",
    border: "border-[#E5EAF2] hover:border-[#4F46E5]/40",
    icon: CheckCircle2,
    iconClass: "text-[#4F46E5]",
  },
};

export default function SixAgentPipeline({
  mode = "live",
  agentStates = {},
  finalSummary,
  showProgress = true,
}) {
  const completedCount = SIX_AGENTS_CONFIG.filter(
    (a) => agentStates[a.key]?.status === "completed"
  ).length;
  const hasFailed = SIX_AGENTS_CONFIG.some(
    (a) => agentStates[a.key]?.status === "failed"
  );
  const progressPct = Math.round((completedCount / SIX_AGENTS_CONFIG.length) * 100);

  return (
    <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 sm:p-6 space-y-5">
      {/* Header & Progress */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <div className="flex items-center gap-2">
            <span className="px-2.5 py-0.5 rounded-full text-[11px] font-bold bg-gradient-to-r from-[#2563EB] to-[#7655D9] text-white">
              6-Agent Architecture
            </span>
            <h3 className="text-base font-bold text-[#172B4D]">
              Sequential LangGraph Verification Pipeline
            </h3>
          </div>
          <p className="text-xs text-[#68768B] mt-1">
            Structured state passes sequentially from Document Acquisition through Explainable Decision Generation.
          </p>
        </div>

        {showProgress && mode !== "architecture" && (
          <div className="flex items-center gap-3 min-w-[190px]">
            <div className="flex-1 h-2.5 rounded-full bg-[#E5EAF2] overflow-hidden">
              <div
                className={`h-full transition-all duration-500 ${
                  hasFailed
                    ? "bg-[#E64D5A]"
                    : "bg-gradient-to-r from-[#2563EB] via-[#4F46E5] to-[#7655D9]"
                }`}
                style={{ width: `${progressPct}%` }}
              />
            </div>
            <span className="text-xs font-bold text-[#172B4D] whitespace-nowrap">
              {completedCount}/6 ({progressPct}%)
            </span>
          </div>
        )}
      </div>

      {/* Responsive Flow Grid with Directional Arrows */}
      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-3 gap-4">
        {SIX_AGENTS_CONFIG.map((agent, idx) => {
          const runtime = agentStates[agent.key] || {};
          const effectiveStatus =
            mode === "architecture" ? "ready" : runtime.status || "waiting";
          const st = STATUS_STYLES[effectiveStatus] || STATUS_STYLES.waiting;
          const Icon = agent.icon;
          const StatusIcon = st.icon;
          const isLast = idx === SIX_AGENTS_CONFIG.length - 1;

          return (
            <div key={agent.key} className="relative flex flex-col">
              <div
                className={`flex-1 rounded-2xl border bg-white p-4 transition-all flex flex-col justify-between ${st.border}`}
              >
                <div>
                  <div className="flex items-start justify-between gap-2.5">
                    <div className="flex items-start gap-3">
                      <div
                        className={`w-10 h-10 rounded-xl bg-gradient-to-br ${agent.accent} text-white flex items-center justify-center shrink-0 shadow-xs`}
                      >
                        <Icon className="w-5 h-5" />
                      </div>
                      <div>
                        <div className="flex items-center gap-1.5">
                          <span
                            className={`text-[11px] font-extrabold uppercase tracking-wider ${agent.badgeText}`}
                          >
                            Agent {agent.stepNumber}
                          </span>
                        </div>
                        <h4 className="text-sm font-bold text-[#172B4D] leading-snug">
                          {agent.title}
                        </h4>
                      </div>
                    </div>

                    <span
                      className={`inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full text-[11px] font-semibold border shrink-0 ${st.pill}`}
                    >
                      <StatusIcon className={`w-3 h-3 ${st.iconClass}`} />
                      {st.label}
                    </span>
                  </div>

                  <p className="text-xs text-[#68768B] mt-2.5 leading-relaxed">
                    {agent.description}
                  </p>
                </div>

                {runtime.detail && (
                  <div className="mt-3 pt-2.5 border-t border-[#E5EAF2] text-xs font-medium text-[#172B4D] bg-[#F4F7FC]/70 -mx-1 px-2.5 py-2 rounded-xl">
                    {runtime.detail}
                  </div>
                )}
              </div>

              {!isLast && (
                <div className="flex items-center justify-center py-1.5 xl:hidden">
                  <ArrowDown className="w-4 h-4 text-[#4779EA]" />
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Final Output Block */}
      <div className="rounded-2xl bg-gradient-to-r from-[#102D54] via-[#1E3A8A] to-[#4F46E5] text-white p-4 sm:p-5 flex flex-col sm:flex-row sm:items-center justify-between gap-4">
        <div className="flex items-center gap-3.5">
          <div className="w-11 h-11 rounded-xl bg-white/15 border border-white/20 flex items-center justify-center shrink-0">
            <FileCheck2 className="w-5 h-5 text-white" />
          </div>
          <div>
            <p className="text-[11px] font-bold uppercase tracking-wider text-blue-200">
              Pipeline Output
            </p>
            <h4 className="text-sm sm:text-base font-bold text-white">
              Final Document Verification Report
            </h4>
            <p className="text-xs text-slate-200/90 mt-0.5">
              {finalSummary ||
                "Structured JSON decision, risk score (0–100), explainable rationale, and downloadable PDF audit report."}
            </p>
          </div>
        </div>

        <div className="hidden sm:flex items-center gap-2 text-xs font-semibold text-blue-100 shrink-0">
          <span>Agents 1 → 6</span>
          <ArrowRight className="w-4 h-4" />
          <span className="px-2.5 py-1 rounded-lg bg-white/15 border border-white/20 text-white">
            Report &amp; DB
          </span>
        </div>
      </div>
    </div>
  );
}
