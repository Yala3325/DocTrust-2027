import React from "react";

const RISK_STYLES = {
  "LOW RISK": {
    bg: "bg-[#16A36A]/10",
    text: "text-[#16A36A]",
    border: "border-[#16A36A]/25",
    dot: "bg-[#16A36A]",
    label: "Low Risk",
  },
  "MEDIUM RISK": {
    bg: "bg-[#F2A43A]/12",
    text: "text-[#D97706]",
    border: "border-[#F2A43A]/30",
    dot: "bg-[#F2A43A]",
    label: "Medium Risk",
  },
  "HIGH RISK": {
    bg: "bg-[#E64D5A]/10",
    text: "text-[#E64D5A]",
    border: "border-[#E64D5A]/25",
    dot: "bg-[#E64D5A]",
    label: "High Risk",
  },
};

export default function RiskBadge({ level, size = "md" }) {
  const normalized = (level || "MEDIUM RISK").toUpperCase();
  const style = RISK_STYLES[normalized] || RISK_STYLES["MEDIUM RISK"];

  const sizeClass =
    size === "sm" ? "px-2.5 py-0.5 text-xs" : "px-3 py-1 text-xs";

  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full font-semibold border whitespace-nowrap ${style.bg} ${style.text} ${style.border} ${sizeClass}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${style.dot}`} />
      {style.label}
    </span>
  );
}
