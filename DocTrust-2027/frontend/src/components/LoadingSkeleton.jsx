import React from "react";

export function MetricSkeletonRow({ count = 5 }) {
  return (
    <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
      {Array.from({ length: count }).map((_, idx) => (
        <div
          key={idx}
          className="bg-white rounded-2xl border border-[#E5EAF2] p-5 animate-pulse space-y-3"
        >
          <div className="h-3 w-24 bg-[#E5EAF2] rounded" />
          <div className="h-8 w-16 bg-[#E5EAF2] rounded" />
          <div className="h-2.5 w-32 bg-[#F4F7FC] rounded" />
        </div>
      ))}
    </div>
  );
}

export default function LoadingSkeleton({ rows = 4 }) {
  return (
    <div className="bg-white rounded-2xl border border-[#E5EAF2] p-6 animate-pulse space-y-4">
      <div className="h-5 w-48 bg-[#E5EAF2] rounded" />
      {Array.from({ length: rows }).map((_, idx) => (
        <div key={idx} className="h-12 w-full bg-[#F4F7FC] rounded-xl" />
      ))}
    </div>
  );
}
