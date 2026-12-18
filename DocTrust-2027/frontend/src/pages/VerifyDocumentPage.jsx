import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ShieldAlert, Play, RefreshCw } from "lucide-react";

import { verifyDocumentStream } from "../services/api";
import { useToast } from "../components/ToastNotification";
import PageHeader from "../components/PageHeader";
import UploadDropzone from "../components/UploadDropzone";
import SixAgentPipeline, { SIX_AGENTS_CONFIG } from "../components/SixAgentPipeline";

function createInitialAgentStates() {
  const initial = {};
  for (const agent of SIX_AGENTS_CONFIG) {
    initial[agent.key] = { status: "waiting", detail: null };
  }
  return initial;
}

function buildAgentDetail(agentKey, status, payload) {
  if (status === "failed") {
    return payload?.error || "Agent execution failed.";
  }
  if (status !== "completed" || !payload) {
    return null;
  }

  switch (agentKey) {
    case "document_acquisition":
      return `Validated ${payload.file_type} (${(payload.file_size_bytes / 1024).toFixed(1)} KB) · ID ${payload.file_id?.slice(0, 10)}`;
    case "ocr_extraction":
      return `${payload.extraction_method} · ${payload.page_count} page(s) · ${payload.word_count} words`;
    case "information_extraction":
      return `${payload.document_type} (${payload.category}) · ${payload.classification_confidence}% confidence`;
    case "rule_validation":
      return `${payload.validation_status} · ${payload.rules_passed}/${payload.rules_checked} rules passed`;
    case "consistency_fraud":
      return `Score: ${payload.risk_score}/100 (${payload.risk_tier || payload.risk_level}) · ${payload.suspicious_indicators?.length || 0} indicator(s)`;
    case "explainable_decision":
      return `Decision: ${(payload.final_decision || "").replace(/_/g, " ")} · Final Score ${payload.risk_score}/100`;
    default:
      return null;
  }
}

export default function VerifyDocumentPage({ health, loading, waking, offline }) {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isRunning, setIsRunning] = useState(false);
  const [agentStates, setAgentStates] = useState(createInitialAgentStates);
  const [pipelineError, setPipelineError] = useState("");

  const geminiUnavailable =
    !offline && !loading && !waking && Boolean(health) && !health.gemini_configured;

  const resetPipeline = () => {
    setAgentStates(createInitialAgentStates());
    setPipelineError("");
  };

  const handleSelectFile = (file) => {
    setSelectedFile(file);
    setUploadProgress(0);
    resetPipeline();
  };

  const handleClearFile = () => {
    setSelectedFile(null);
    setUploadProgress(0);
    resetPipeline();
  };

  const handleStartVerification = async () => {
    if (!selectedFile || isRunning) return;

    setIsRunning(true);
    setPipelineError("");
    setUploadProgress(0);
    setAgentStates(createInitialAgentStates());

    try {
      const result = await verifyDocumentStream(selectedFile, {
        onProgress: (pct) => setUploadProgress(pct),
        onEvent: (evt) => {
          if (evt.type === "agent_status" && evt.agent) {
            const detail = buildAgentDetail(evt.agent, evt.status, evt.payload);
            setAgentStates((prev) => ({
              ...prev,
              [evt.agent]: {
                status: evt.status,
                detail: detail ?? prev[evt.agent]?.detail ?? null,
              },
            }));
          }
        },
      });

      showToast("Six-agent verification completed successfully.", "success");
      navigate(`/results/${result.file_id}`, { state: { result } });
    } catch (err) {
      const msg = err?.message || "Verification failed.";
      setPipelineError(msg);
      showToast(msg, "error");
    } finally {
      setIsRunning(false);
    }
  };

  return (
    <div className="space-y-6 max-w-6xl mx-auto">
      <PageHeader
        title="Verify Government Document"
        subtitle="Upload an Aadhaar Card, PAN Card, Passport, Driving Licence, Educational Certificate, or Income Certificate for six-agent AI verification."
      />

      <div className="flex flex-wrap items-center gap-2">
        {[
          "Aadhaar Card",
          "PAN Card",
          "Passport",
          "Driving Licence",
          "Educational Certificates",
          "Income Certificates",
        ].map((docType) => (
          <span
            key={docType}
            className="px-3 py-1 rounded-full bg-white border border-[#E5EAF2] text-xs font-semibold text-[#102D54] shadow-2xs"
          >
            {docType}
          </span>
        ))}
      </div>

      {(loading || waking) && (
        <div className="rounded-2xl bg-[#2563EB]/8 border border-[#2563EB]/25 p-4 flex items-start gap-3">
          <RefreshCw className="w-5 h-5 text-[#2563EB] shrink-0 mt-0.5 animate-spin" />
          <div className="text-sm text-[#172B4D]">
            <p className="font-bold">Waking Cloud Verification Engine...</p>
            <p className="text-[#68768B] mt-0.5">
              Connecting to the GovTrust 2027 backend service. Cold starts on cloud instances can take 20–45 seconds; verification will run automatically once ready.
            </p>
          </div>
        </div>
      )}

      {geminiUnavailable && (
        <div className="rounded-2xl bg-[#F2A43A]/10 border border-[#F2A43A]/35 p-4 flex items-start gap-3">
          <ShieldAlert className="w-5 h-5 text-[#D97706] shrink-0 mt-0.5" />
          <div className="text-sm text-[#172B4D]">
            <p className="font-bold">Gemini API Key Required</p>
            <p className="text-[#68768B] mt-0.5">
              Set <code className="px-1.5 py-0.5 rounded bg-white border border-[#E5EAF2] text-xs">GEMINI_API_KEY</code> inside{" "}
              <code className="px-1.5 py-0.5 rounded bg-white border border-[#E5EAF2] text-xs">backend/.env</code> and restart the backend before starting verification.
            </p>
          </div>
        </div>
      )}

      {/* Main Upload Card */}
      <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-6 sm:p-8 space-y-6">
        <UploadDropzone
          selectedFile={selectedFile}
          onSelectFile={handleSelectFile}
          onClearFile={handleClearFile}
          disabled={isRunning}
          uploadProgress={uploadProgress}
          isUploading={isRunning && uploadProgress < 100}
        />

        {pipelineError && (
          <div className="rounded-xl bg-[#E64D5A]/10 border border-[#E64D5A]/25 px-4 py-3 text-sm text-[#E64D5A] font-medium">
            {pipelineError}
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-2 border-t border-[#E5EAF2]">
          <p className="text-xs text-[#68768B]">
            Executes real-time rule validation, RAG retrieval &amp; Gemini reasoning (preliminary assessment only; does not query live government portals).
          </p>

          <button
            type="button"
            disabled={!selectedFile || isRunning}
            onClick={handleStartVerification}
            className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] disabled:bg-[#CBD5E1] disabled:cursor-not-allowed text-white text-sm font-bold shadow-soft transition-all"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>{isRunning ? "Running 6 Agents..." : "Start Verification"}</span>
          </button>
        </div>
      </div>

      {/* Six-Agent Live Workflow */}
      <SixAgentPipeline mode="live" agentStates={agentStates} showProgress />
    </div>
  );
}
