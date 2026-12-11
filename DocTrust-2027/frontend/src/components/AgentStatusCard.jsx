import React from "react";
import {
  Clock,
  Loader2,
  CheckCircle2,
  XCircle,
} from "lucide-react";

const STATUS_META = {
  waiting: {
    label: "Waiting",
    badge: "bg-[#F4F7FC] text-[#68768B] border-[#E5EAF2]",
    cardBorder: "border-[#E5EAF2]",
    icon: Clock,
    iconClass: "text-[#68768B]",
  },
  processing: {
    label: "Processing",
    badge: "bg-[#2563EB]/10 text-[#2563EB] border-[#2563EB]/25",
    cardBorder: "border-[#2563EB]/40 shadow-soft",
    icon: Loader2,
    iconClass: "text-[#2563EB] animate-spin",
  },
  completed: {
    label: "Completed",
    badge: "bg-[#16A36A]/10 text-[#16A36A] border-[#16A36A]/25",
    cardBorder: "border-[#16A36A]/30",
    icon: CheckCircle2,
    iconClass: "text-[#16A36A]",
  },
  failed: {
    label: "Failed",
    badge: "bg-[#E64D5A]/10 text-[#E64D5A] border-[#E64D5A]/25",
    cardBorder: "border-[#E64D5A]/30",
    icon: XCircle,
    iconClass: "text-[#E64D5A]",
  },
};

export default function AgentStatusCard({
  stepNumber,
  title,
  description,
  status = "waiting",
  detail,
}) {
  const meta = STATUS_META[status] || STATUS_META.waiting;
  const StatusIcon = meta.icon;

  return (
    <div
      className={`bg-white rounded-2xl border p-4 transition-all ${meta.cardBorder}`}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-start gap-3">
          <div className="w-8 h-8 rounded-lg bg-[#102D54] text-white text-xs font-bold flex items-center justify-center shrink-0 mt-0.5">
            {stepNumber}
          </div>
          <div>
            <p className="text-xs font-semibold uppercase tracking-wider text-[#68768B]">
              Agent {stepNumber}
            </p>
            <h4 className="text-sm font-bold text-[#172B4D]">{title}</h4>
            <p className="text-xs text-[#68768B] mt-0.5">{description}</p>
          </div>
        </div>

        <span
          className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-semibold border shrink-0 ${meta.badge}`}
        >
          <StatusIcon className={`w-3.5 h-3.5 ${meta.iconClass}`} />
          {meta.label}
        </span>
      </div>

      {detail && (
        <div className="mt-3 pt-2.5 border-t border-[#E5EAF2] text-xs text-[#172B4D]">
          {detail}
        </div>
      )}
    </div>
  );
}
