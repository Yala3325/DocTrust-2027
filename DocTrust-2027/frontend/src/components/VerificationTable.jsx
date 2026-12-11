import React from "react";
import { Link } from "react-router-dom";
import { Eye, Trash2, FileText } from "lucide-react";
import RiskBadge from "./RiskBadge";

export function formatDateTime(isoString) {
  if (!isoString) return "—";
  const date = new Date(isoString);
  if (Number.isNaN(date.getTime())) return isoString;
  return date.toLocaleString(undefined, {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

function getScoreBarColor(score) {
  if (score <= 30) return "bg-[#16A36A]";
  if (score <= 60) return "bg-[#F2A43A]";
  return "bg-[#E64D5A]";
}

export default function VerificationTable({
  records = [],
  onDelete,
  showDelete = false,
}) {
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-left border-collapse">
        <thead>
          <tr className="border-b border-[#E5EAF2] text-[11px] font-semibold uppercase tracking-wider text-[#68768B] bg-[#F4F7FC]/60">
            <th className="py-3.5 px-4">Document</th>
            <th className="py-3.5 px-4">Document Type</th>
            <th className="py-3.5 px-4">Risk Score</th>
            <th className="py-3.5 px-4">Risk Level</th>
            <th className="py-3.5 px-4">Date</th>
            <th className="py-3.5 px-4 text-right">Actions</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-[#E5EAF2] text-sm">
          {records.map((row) => (
            <tr
              key={row.file_id}
              className="hover:bg-[#F4F7FC]/50 transition-colors"
            >
              <td className="py-3.5 px-4">
                <div className="flex items-center gap-3 min-w-[180px]">
                  <div className="w-9 h-9 rounded-lg bg-[#2563EB]/10 text-[#2563EB] flex items-center justify-center shrink-0">
                    <FileText className="w-4 h-4" />
                  </div>
                  <div className="min-w-0">
                    <p className="font-semibold text-[#172B4D] truncate max-w-[220px]">
                      {row.filename}
                    </p>
                    <p className="text-xs text-[#68768B] font-mono">
                      ID: {row.file_id.slice(0, 8)}
                    </p>
                  </div>
                </div>
              </td>

              <td className="py-3.5 px-4">
                <p className="font-medium text-[#172B4D]">
                  {row.document_type}
                </p>
                {row.category && (
                  <p className="text-xs text-[#68768B]">{row.category}</p>
                )}
              </td>

              <td className="py-3.5 px-4">
                <div className="flex items-center gap-2.5 min-w-[110px]">
                  <span className="font-bold text-[#172B4D] w-7">
                    {row.risk_score}
                  </span>
                  <div className="flex-1 h-2 rounded-full bg-[#E5EAF2] max-w-[80px] overflow-hidden">
                    <div
                      className={`h-full rounded-full ${getScoreBarColor(
                        row.risk_score
                      )}`}
                      style={{
                        width: `${Math.max(4, Math.min(100, row.risk_score))}%`,
                      }}
                    />
                  </div>
                </div>
              </td>

              <td className="py-3.5 px-4">
                <RiskBadge level={row.risk_level} size="sm" />
              </td>

              <td className="py-3.5 px-4 text-xs text-[#68768B] whitespace-nowrap">
                {formatDateTime(row.created_at)}
              </td>

              <td className="py-3.5 px-4 text-right whitespace-nowrap">
                <div className="inline-flex items-center justify-end gap-2">
                  <Link
                    to={`/results/${row.file_id}`}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-[#F4F7FC] hover:bg-[#2563EB] text-[#172B4D] hover:text-white text-xs font-semibold border border-[#E5EAF2] transition-colors"
                  >
                    <Eye className="w-3.5 h-3.5" />
                    <span>View</span>
                  </Link>

                  {showDelete && onDelete && (
                    <button
                      type="button"
                      onClick={() => onDelete(row)}
                      className="inline-flex items-center justify-center p-1.5 rounded-lg text-[#68768B] hover:text-[#E64D5A] hover:bg-[#E64D5A]/10 border border-transparent hover:border-[#E64D5A]/20 transition-colors"
                      aria-label={`Delete ${row.filename}`}
                    >
                      <Trash2 className="w-4 h-4" />
                    </button>
                  )}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
