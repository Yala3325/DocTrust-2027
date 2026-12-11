import React from "react";
import { Link } from "react-router-dom";
import { Menu, ShieldAlert, ShieldCheck, Plus } from "lucide-react";

export default function Topbar({ onOpenMenu, health, offline, title }) {
  const geminiReady = !offline && health?.gemini_configured;

  return (
    <header className="sticky top-0 z-20 bg-white/90 backdrop-blur-md border-b border-[#E5EAF2] px-4 sm:px-8 py-3.5 flex items-center justify-between gap-4 no-print">
      <div className="flex items-center gap-3 min-w-0">
        <button
          type="button"
          onClick={onOpenMenu}
          className="lg:hidden p-2 rounded-lg border border-[#E5EAF2] text-[#172B4D] hover:bg-[#F4F7FC]"
          aria-label="Open navigation menu"
        >
          <Menu className="w-5 h-5" />
        </button>
        <div className="min-w-0">
          <p className="text-xs font-medium text-[#68768B] uppercase tracking-wider">
            DocTrust 2027 Intelligence
          </p>
          <p className="text-sm font-semibold text-[#172B4D] truncate">{title}</p>
        </div>
      </div>

      <div className="flex items-center gap-3">
        <div
          className={`hidden sm:inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full text-xs font-semibold border ${
            offline
              ? "bg-[#E64D5A]/10 text-[#E64D5A] border-[#E64D5A]/20"
              : geminiReady
              ? "bg-[#16A36A]/10 text-[#16A36A] border-[#16A36A]/20"
              : "bg-[#F2A43A]/10 text-[#D97706] border-[#F2A43A]/30"
          }`}
        >
          {geminiReady ? (
            <ShieldCheck className="w-3.5 h-3.5" />
          ) : (
            <ShieldAlert className="w-3.5 h-3.5" />
          )}
          <span>
            {offline
              ? "API Disconnected"
              : geminiReady
              ? "Gemini Multi-Agent Ready"
              : "Gemini API Key Missing"}
          </span>
        </div>

        <Link
          to="/verify"
          className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-xs sm:text-sm font-semibold shadow-soft transition-colors"
        >
          <Plus className="w-4 h-4" />
          <span>Verify Document</span>
        </Link>
      </div>
    </header>
  );
}
