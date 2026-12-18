import React from "react";
import {
  ShieldCheck,
  Server,
  Sparkles,
  ScanText,
  Database,
  FileType,
  HardDrive,
  RefreshCw,
  CheckCircle2,
  XCircle,
  AlertTriangle,
} from "lucide-react";
import PageHeader from "../components/PageHeader";

function StatusPill({ ok, okLabel = "Connected", badLabel = "Unavailable", warn = false }) {
  if (ok) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-[#16A36A]/10 text-[#16A36A] border border-[#16A36A]/25">
        <CheckCircle2 className="w-3.5 h-3.5" />
        {okLabel}
      </span>
    );
  }
  if (warn) {
    return (
      <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-[#F2A43A]/15 text-[#D97706] border border-[#F2A43A]/30">
        <AlertTriangle className="w-3.5 h-3.5" />
        {badLabel}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1.5 px-3 py-1 rounded-full text-xs font-semibold bg-[#E64D5A]/10 text-[#E64D5A] border border-[#E64D5A]/25">
      <XCircle className="w-3.5 h-3.5" />
      {badLabel}
    </span>
  );
}

export default function SettingsPage({ health, loading, offline, onRefresh }) {
  const backendOnline = !offline && health?.backend_status === "online";

  return (
    <div className="space-y-6 max-w-5xl">
      <PageHeader
        title="Settings"
        subtitle="System diagnostics, AI agent runtime health, and document policy configuration"
        actions={
          <button
            type="button"
            onClick={onRefresh}
            disabled={loading}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-[#E5EAF2] hover:border-[#2563EB] text-sm font-semibold text-[#172B4D] transition-colors"
          >
            <RefreshCw className={`w-4 h-4 text-[#68768B] ${loading ? "animate-spin" : ""}`} />
            <span>Refresh Status</span>
          </button>
        }
      />

      {/* Project Information Card */}
      <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-6">
        <div className="flex items-start gap-4">
          <div className="w-12 h-12 rounded-2xl bg-[#102D54] text-white flex items-center justify-center shrink-0">
            <ShieldCheck className="w-6 h-6" />
          </div>
          <div>
            <h2 className="text-lg font-bold text-[#172B4D]">
              GovTrust 2027 — Explainable Multi-Agent Government Document Verification
            </h2>
            <p className="text-sm text-[#68768B] mt-1">
              An Explainable Multi-Agent AI Framework for Intelligent Government Document Verification with LLM-Assisted Fraud Intelligence. Powered by FastAPI, LangGraph, Google Gemini, RAG Knowledge Base, EasyOCR, PyMuPDF, and SQLAlchemy.
            </p>
            <div className="flex flex-wrap gap-2 mt-3">
              <span className="px-2.5 py-1 rounded-lg bg-[#F4F7FC] border border-[#E5EAF2] text-xs font-semibold text-[#102D54]">
                Version {health?.version || "2.0.0"}
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-[#F4F7FC] border border-[#E5EAF2] text-xs font-semibold text-[#2563EB]">
                {health?.agent_count || 6}-Agent LangGraph Orchestration
              </span>
              <span className="px-2.5 py-1 rounded-lg bg-[#F4F7FC] border border-[#E5EAF2] text-xs font-semibold text-[#4F46E5]">
                {health?.rag_knowledge_base_ready ? "RAG Rules Active" : "RAG Rules Offline"}
              </span>
            </div>
          </div>
        </div>
      </div>

      {/* Infrastructure & AI Services Grid */}
      <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-[#2563EB]/10 text-[#2563EB] flex items-center justify-center">
              <Server className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#172B4D]">Backend Connection</h3>
              <p className="text-xs text-[#68768B]">FastAPI REST &amp; Streaming Server</p>
            </div>
          </div>
          <StatusPill ok={backendOnline} okLabel="Online" badLabel="Offline" />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-[#7655D9]/10 text-[#7655D9] flex items-center justify-center">
              <Sparkles className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#172B4D]">Google Gemini API</h3>
              <p className="text-xs text-[#68768B]">
                Model: {health?.gemini_model || "gemini-2.5-flash"} (Key masked)
              </p>
            </div>
          </div>
          <StatusPill
            ok={Boolean(backendOnline && health?.gemini_configured)}
            okLabel="Configured"
            badLabel="Key Missing"
            warn={backendOnline && !health?.gemini_configured}
          />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-[#16A36A]/10 text-[#16A36A] flex items-center justify-center">
              <ScanText className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#172B4D]">OCR Engine Status</h3>
              <p className="text-xs text-[#68768B]">
                {health?.ocr_status || "EasyOCR & PyMuPDF"}
              </p>
            </div>
          </div>
          <StatusPill
            ok={Boolean(backendOnline && health?.ocr_available)}
            okLabel="Available"
            badLabel="Unavailable"
          />
        </div>

        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 flex items-center justify-between gap-4">
          <div className="flex items-center gap-3.5">
            <div className="w-10 h-10 rounded-xl bg-[#102D54]/10 text-[#102D54] flex items-center justify-center">
              <Database className="w-5 h-5" />
            </div>
            <div>
              <h3 className="text-sm font-bold text-[#172B4D]">Database Status</h3>
              <p className="text-xs text-[#68768B]">
                {health?.database_backend || "SQLite / PostgreSQL (SQLAlchemy)"}
              </p>
            </div>
          </div>
          <StatusPill
            ok={Boolean(backendOnline && health?.database_connected)}
            okLabel="Connected"
            badLabel="Disconnected"
          />
        </div>
      </div>

      {/* Document Limits */}
      <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-6 grid grid-cols-1 sm:grid-cols-2 gap-6">
        <div className="flex items-start gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-[#F4F7FC] border border-[#E5EAF2] text-[#102D54] flex items-center justify-center shrink-0">
            <FileType className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-[#172B4D]">
              Supported Formats &amp; Government Documents
            </h3>
            <p className="text-xs text-[#68768B] mt-1">
              Supports Aadhaar Card, PAN Card, Passport, Driving Licence, Educational Certificates, and Income Certificates:
            </p>
            <div className="flex flex-wrap gap-2 mt-2.5">
              {(health?.supported_extensions || [".pdf", ".jpg", ".jpeg", ".png", ".txt"]).map(
                (ext) => (
                  <span
                    key={ext}
                    className="px-2.5 py-1 rounded-lg bg-[#F4F7FC] border border-[#E5EAF2] text-xs font-bold text-[#172B4D] uppercase"
                  >
                    {ext.replace(".", "")}
                  </span>
                )
              )}
            </div>
          </div>
        </div>

        <div className="flex items-start gap-3.5">
          <div className="w-10 h-10 rounded-xl bg-[#F4F7FC] border border-[#E5EAF2] text-[#102D54] flex items-center justify-center shrink-0">
            <HardDrive className="w-5 h-5" />
          </div>
          <div>
            <h3 className="text-sm font-bold text-[#172B4D]">
              Maximum File Size
            </h3>
            <p className="text-2xl font-extrabold text-[#2563EB] mt-1">
              {health?.max_file_size_mb || 10} MB
            </p>
            <p className="text-xs text-[#68768B] mt-1">
              API credentials remain strictly server-side in <code className="text-[11px]">backend/.env</code> and are never exposed to the browser.
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
