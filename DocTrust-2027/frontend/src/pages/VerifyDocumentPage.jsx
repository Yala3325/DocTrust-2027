import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { Sparkles, ShieldAlert, Play } from "lucide-react";

import { verifyDocumentStream } from "../services/api";
import { useToast } from "../components/ToastNotification";
import PageHeader from "../components/PageHeader";
import UploadDropzone from "../components/UploadDropzone";
import AgentStatusCard from "../components/AgentStatusCard";

const INITIAL_AGENTS = [
  {
    key: "classification",
    stepNumber: 1,
    title: "Document Classification",
    description: "Identifies category, purpose, and key extracted fields.",
    status: "waiting",
    detail: null,
  },
  {
    key: "fraud_detection",
    stepNumber: 2,
    title: "Fraud Detection",
    description: "Analyzes suspicious indicators, anomalies, and evidence.",
    status: "waiting",
    detail: null,
  },
  {
    key: "consistency_verification",
    stepNumber: 3,
    title: "Consistency Verification",
    description: "Validates missing fields, dates, totals, and contradictions.",
    status: "waiting",
    detail: null,
  },
  {
    key: "explainable_ai",
    stepNumber: 4,
    title: "Explainable AI",
    description: "Synthesizes final risk score, rationale, and recommendations.",
    status: "waiting",
    detail: null,
  },
];

export default function VerifyDocumentPage({ health, offline }) {
  const navigate = useNavigate();
  const { showToast } = useToast();

  const [selectedFile, setSelectedFile] = useState(null);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [isRunning, setIsRunning] = useState(false);
  const [agents, setAgents] = useState(INITIAL_AGENTS);
  const [pipelineError, setPipelineError] = useState("");
  const [extractionInfo, setExtractionInfo] = useState(null);

  const geminiUnavailable = !offline && health && !health.gemini_configured;

  const resetAgents = () => {
    setAgents(INITIAL_AGENTS.map((a) => ({ ...a, status: "waiting", detail: null })));
    setPipelineError("");
    setExtractionInfo(null);
  };

  const handleSelectFile = (file) => {
    setSelectedFile(file);
    setUploadProgress(0);
    resetAgents();
  };

  const handleClearFile = () => {
    setSelectedFile(null);
    setUploadProgress(0);
    resetAgents();
  };

  const updateAgent = (agentKey, status, payload) => {
    setAgents((prev) =>
      prev.map((agent) => {
        if (agent.key !== agentKey) return agent;
        let detail = agent.detail;
        if (status === "completed" && payload) {
          if (agentKey === "classification") {
            detail = `${payload.document_type} (${payload.category}) · ${payload.classification_confidence}% confidence`;
          } else if (agentKey === "fraud_detection") {
            detail = `Preliminary score: ${payload.risk_score}/100 · ${payload.suspicious_indicators?.length || 0} indicator(s)`;
          } else if (agentKey === "consistency_verification") {
            detail = `Status: ${payload.consistency_status} · ${payload.missing_information?.length || 0} missing field(s)`;
          } else if (agentKey === "explainable_ai") {
            detail = `Final Risk: ${payload.risk_score}/100 (${payload.risk_level})`;
          }
        } else if (status === "failed" && payload?.error) {
          detail = payload.error;
        }
        return { ...agent, status, detail };
      })
    );
  };

  const handleStartVerification = async () => {
    if (!selectedFile || isRunning) return;

    setIsRunning(true);
    setPipelineError("");
    setUploadProgress(0);
    setAgents(INITIAL_AGENTS.map((a) => ({ ...a, status: "waiting", detail: null })));

    try {
      const result = await verifyDocumentStream(selectedFile, {
        onProgress: (pct) => setUploadProgress(pct),
        onEvent: (evt) => {
          if (evt.type === "document_processed") {
            setExtractionInfo(
              `Extracted via ${evt.extraction_method} (${evt.page_count} page${
                evt.page_count > 1 ? "s" : ""
              })`
            );
          } else if (evt.type === "agent_status") {
            updateAgent(evt.agent, evt.status, evt.payload);
          }
        },
      });

      showToast("Document verification completed successfully.", "success");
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
    <div className="space-y-6 max-w-5xl mx-auto">
      <PageHeader
        title="Verify Your Document"
        subtitle="Upload a document and let our AI agents analyze its consistency and potential risk indicators."
      />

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

        {extractionInfo && (
          <div className="rounded-xl bg-[#F4F7FC] border border-[#E5EAF2] px-4 py-2.5 text-xs font-medium text-[#102D54] flex items-center gap-2">
            <Sparkles className="w-4 h-4 text-[#2563EB]" />
            <span>{extractionInfo}</span>
          </div>
        )}

        {pipelineError && (
          <div className="rounded-xl bg-[#E64D5A]/10 border border-[#E64D5A]/25 px-4 py-3 text-sm text-[#E64D5A] font-medium">
            {pipelineError}
          </div>
        )}

        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pt-2 border-t border-[#E5EAF2]">
          <p className="text-xs text-[#68768B]">
            Files are validated by magic signature and analyzed sequentially by 4 LangGraph AI agents.
          </p>

          <button
            type="button"
            disabled={!selectedFile || isRunning}
            onClick={handleStartVerification}
            className="inline-flex items-center justify-center gap-2 px-6 py-3 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] disabled:bg-[#CBD5E1] disabled:cursor-not-allowed text-white text-sm font-bold shadow-soft transition-all"
          >
            <Play className="w-4 h-4 fill-current" />
            <span>{isRunning ? "Agents Analyzing..." : "Start Verification"}</span>
          </button>
        </div>
      </div>

      {/* Four AI Agent Processing Steps */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
          <h2 className="text-base font-bold text-[#172B4D]">
            Multi-Agent LangGraph Pipeline
          </h2>
          <span className="text-xs font-medium text-[#68768B]">
            Live Backend Execution Status
          </span>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
          {agents.map((agent) => (
            <AgentStatusCard
              key={agent.key}
              stepNumber={agent.stepNumber}
              title={agent.title}
              description={agent.description}
              status={agent.status}
              detail={agent.detail}
            />
          ))}
        </div>
      </div>
    </div>
  );
}
