import React from "react";
import { AlertTriangle, X } from "lucide-react";

export default function ConfirmationModal({
  open,
  title = "Confirm Action",
  message,
  confirmLabel = "Delete",
  loading = false,
  onConfirm,
  onCancel,
}) {
  if (!open) return null;

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-[#102D54]/50 backdrop-blur-xs">
      <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-2xl max-w-md w-full p-6">
        <div className="flex items-start justify-between gap-3">
          <div className="flex items-center gap-3">
            <div className="w-10 h-10 rounded-xl bg-[#E64D5A]/10 text-[#E64D5A] flex items-center justify-center shrink-0">
              <AlertTriangle className="w-5 h-5" />
            </div>
            <h3 className="text-base font-bold text-[#172B4D]">{title}</h3>
          </div>
          <button
            type="button"
            onClick={onCancel}
            disabled={loading}
            className="text-[#68768B] hover:text-[#172B4D] p-1"
            aria-label="Close dialog"
          >
            <X className="w-4 h-4" />
          </button>
        </div>

        <p className="text-sm text-[#68768B] mt-3 leading-relaxed">{message}</p>

        <div className="flex items-center justify-end gap-2.5 mt-6">
          <button
            type="button"
            onClick={onCancel}
            disabled={loading}
            className="px-4 py-2 rounded-xl border border-[#E5EAF2] text-sm font-semibold text-[#172B4D] hover:bg-[#F4F7FC] transition-colors"
          >
            Cancel
          </button>
          <button
            type="button"
            onClick={onConfirm}
            disabled={loading}
            className="px-4 py-2 rounded-xl bg-[#E64D5A] hover:bg-[#d43c49] text-white text-sm font-semibold transition-colors disabled:opacity-60"
          >
            {loading ? "Deleting..." : confirmLabel}
          </button>
        </div>
      </div>
    </div>
  );
}
