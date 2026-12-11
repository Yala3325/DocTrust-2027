import React from "react";
import { AlertTriangle, RefreshCw } from "lucide-react";

export default function ErrorMessage({
  title = "Unable to load data",
  message,
  onRetry,
}) {
  return (
    <div className="rounded-2xl bg-white border border-[#E64D5A]/30 p-6 flex flex-col sm:flex-row sm:items-center justify-between gap-4 shadow-card">
      <div className="flex items-start gap-3.5">
        <div className="w-10 h-10 rounded-xl bg-[#E64D5A]/10 text-[#E64D5A] flex items-center justify-center shrink-0">
          <AlertTriangle className="w-5 h-5" />
        </div>
        <div>
          <h4 className="text-sm font-bold text-[#172B4D]">{title}</h4>
          <p className="text-sm text-[#68768B] mt-0.5">
            {message || "Please verify the backend server is running and try again."}
          </p>
        </div>
      </div>

      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl border border-[#E5EAF2] hover:border-[#2563EB] text-sm font-semibold text-[#172B4D] bg-[#F4F7FC] transition-colors shrink-0"
        >
          <RefreshCw className="w-4 h-4" />
          <span>Retry</span>
        </button>
      )}
    </div>
  );
}
