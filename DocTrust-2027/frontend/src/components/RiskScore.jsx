import React from "react";
import RiskBadge from "./RiskBadge";

function getStrokeColor(score) {
  if (score <= 30) return "#16A36A";
  if (score <= 60) return "#F2A43A";
  return "#E64D5A";
}

export default function RiskScore({
  score = 0,
  riskLevel = "LOW RISK",
  summary,
  shortExplanation,
}) {
  const clamped = Math.max(0, Math.min(100, Number(score) || 0));
  const radius = 64;
  const circumference = 2 * Math.PI * radius;
  const strokeDashoffset = circumference - (clamped / 100) * circumference;
  const color = getStrokeColor(clamped);

  return (
    <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-6 sm:p-7 flex flex-col md:flex-row items-center gap-7">
      {/* Circular Gauge */}
      <div className="relative w-44 h-44 shrink-0 flex items-center justify-center">
        <svg className="w-44 h-44 -rotate-90" viewBox="0 0 160 160">
          <circle
            cx="80"
            cy="80"
            r={radius}
            fill="none"
            stroke="#E5EAF2"
            strokeWidth="12"
          />
          <circle
            cx="80"
            cy="80"
            r={radius}
            fill="none"
            stroke={color}
            strokeWidth="12"
            strokeLinecap="round"
            strokeDasharray={circumference}
            strokeDashoffset={strokeDashoffset}
            className="transition-all duration-700 ease-out"
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center text-center">
          <span className="text-4xl font-extrabold text-[#172B4D] leading-none">
            {clamped}
          </span>
          <span className="text-xs font-semibold text-[#68768B] mt-1">
            out of 100
          </span>
        </div>
      </div>

      {/* Explanation Summary */}
      <div className="flex-1 text-center md:text-left">
        <div className="flex flex-wrap items-center justify-center md:justify-start gap-3 mb-3">
          <RiskBadge level={riskLevel} />
          <span className="text-xs font-medium text-[#68768B]">
            Preliminary Multi-Agent Risk Assessment
          </span>
        </div>

        <h2 className="text-lg font-bold text-[#172B4D] mb-2">
          Executive Risk Summary
        </h2>
        <p className="text-sm text-[#172B4D] leading-relaxed mb-3">
          {summary || "No summary available."}
        </p>

        {shortExplanation && (
          <div className="rounded-xl bg-[#F4F7FC] border border-[#E5EAF2] px-4 py-3 text-xs sm:text-sm text-[#68768B] leading-relaxed">
            <span className="font-semibold text-[#102D54]">AI Rationale: </span>
            {shortExplanation}
          </div>
        )}
      </div>
    </div>
  );
}
