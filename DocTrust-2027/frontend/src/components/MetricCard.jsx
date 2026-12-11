import React from "react";

export default function MetricCard({
  icon: Icon,
  label,
  value,
  sublabel,
  accentColor = "#2563EB",
  iconBg = "bg-[#2563EB]/10",
  iconColor = "text-[#2563EB]",
}) {
  return (
    <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 flex flex-col justify-between transition-shadow hover:shadow-md">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-[#68768B]">
            {label}
          </p>
          <p
            className="text-3xl font-bold tracking-tight mt-2"
            style={{ color: accentColor }}
          >
            {value}
          </p>
        </div>
        <div
          className={`w-11 h-11 rounded-xl flex items-center justify-center shrink-0 ${iconBg}`}
        >
          {Icon && <Icon className={`w-5 h-5 ${iconColor}`} />}
        </div>
      </div>
      {sublabel && (
        <p className="text-xs text-[#68768B] mt-3 pt-2.5 border-t border-[#E5EAF2]/70 truncate">
          {sublabel}
        </p>
      )}
    </div>
  );
}
