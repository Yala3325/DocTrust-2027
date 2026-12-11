import React from "react";

export default function ChartCard({ title, subtitle, action, children }) {
  return (
    <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-5 sm:p-6 flex flex-col">
      <div className="flex items-start justify-between gap-3 mb-5">
        <div>
          <h3 className="text-base font-bold text-[#172B4D]">{title}</h3>
          {subtitle && (
            <p className="text-xs text-[#68768B] mt-0.5">{subtitle}</p>
          )}
        </div>
        {action}
      </div>
      <div className="flex-1 min-h-[240px]">{children}</div>
    </div>
  );
}
