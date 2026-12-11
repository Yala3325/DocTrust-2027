import React from "react";
import { Link } from "react-router-dom";
import { FileSearch } from "lucide-react";

export default function EmptyState({
  icon: Icon = FileSearch,
  title = "No records found",
  description = "Upload a document to begin multi-agent AI verification.",
  actionLabel,
  actionTo,
  onAction,
}) {
  return (
    <div className="flex flex-col items-center justify-center text-center py-12 px-6">
      <div className="w-14 h-14 rounded-2xl bg-[#F4F7FC] border border-[#E5EAF2] text-[#4779EA] flex items-center justify-center mb-4">
        <Icon className="w-7 h-7" />
      </div>
      <h4 className="text-base font-bold text-[#172B4D]">{title}</h4>
      <p className="text-sm text-[#68768B] max-w-md mt-1.5">{description}</p>
      {actionLabel && actionTo && (
        <Link
          to={actionTo}
          className="mt-5 inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-sm font-semibold shadow-soft transition-colors"
        >
          {actionLabel}
        </Link>
      )}
      {actionLabel && onAction && !actionTo && (
        <button
          type="button"
          onClick={onAction}
          className="mt-5 inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-sm font-semibold shadow-soft transition-colors"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
}
