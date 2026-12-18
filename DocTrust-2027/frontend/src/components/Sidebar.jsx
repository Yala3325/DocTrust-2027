import React from "react";
import { NavLink } from "react-router-dom";
import {
  ShieldCheck,
  LayoutDashboard,
  FilePlus2,
  History,
  BarChart3,
  Settings,
  X,
  User,
} from "lucide-react";

const NAV_ITEMS = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard, end: true },
  { to: "/verify", label: "Verify Document", icon: FilePlus2 },
  { to: "/history", label: "Verification History", icon: History },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/settings", label: "Settings", icon: Settings },
];

export default function Sidebar({
  health,
  loading,
  waking,
  offline,
  mobileOpen,
  onClose,
}) {
  const isConnecting = loading || waking;
  const isOnline = !offline && !isConnecting && health?.backend_status === "online";
  const isFullyReady = isOnline && Boolean(health?.gemini_configured);

  const dotClass = isConnecting
    ? "bg-[#4779EA] animate-pulse"
    : isFullyReady
    ? "bg-[#16A36A] shadow-[0_0_8px_#16A36A]"
    : isOnline
    ? "bg-[#F2A43A] shadow-[0_0_8px_#F2A43A]"
    : "bg-[#E64D5A]";

  const statusText = waking
    ? "Waking Server..."
    : loading
    ? "Connecting..."
    : isFullyReady
    ? "System Online"
    : isOnline
    ? "AI Key Pending"
    : "Backend Offline";

  const subStatusText = isConnecting
    ? "Cold-start wakeup in progress"
    : isFullyReady
    ? "6 LangGraph agents ready"
    : isOnline
    ? "Configure GEMINI_API_KEY"
    : "Retrying connection...";

  return (
    <>
      {mobileOpen && (
        <div
          className="fixed inset-0 z-30 bg-[#102D54]/50 backdrop-blur-xs lg:hidden"
          onClick={onClose}
        />
      )}

      <aside
        className={`fixed lg:static inset-y-0 left-0 z-40 w-[260px] shrink-0 bg-[#102D54] text-white flex flex-col justify-between transition-transform duration-200 ease-out ${
          mobileOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        }`}
      >
        <div>
          <div className="flex items-center justify-between px-6 py-6 border-b border-white/10">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-xl bg-gradient-to-br from-[#2563EB] to-[#7655D9] flex items-center justify-center shadow-lg">
                <ShieldCheck className="w-6 h-6 text-white" />
              </div>
              <div>
                <div className="text-lg font-bold tracking-tight text-white leading-none">
                  GovTrust <span className="text-[#4779EA]">2027</span>
                </div>
                <p className="text-[11px] text-slate-300/80 mt-1 font-medium">
                  Gov Document AI Suite
                </p>
              </div>
            </div>
            <button
              type="button"
              onClick={onClose}
              className="lg:hidden text-slate-300 hover:text-white p-1"
              aria-label="Close navigation menu"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          <div className="px-4 pt-6 pb-2">
            <p className="px-3 text-[11px] font-semibold uppercase tracking-wider text-slate-400/80 mb-2">
              Platform
            </p>
            <nav className="space-y-1.5">
              {NAV_ITEMS.map(({ to, label, icon: Icon, end }) => (
                <NavLink
                  key={to}
                  to={to}
                  end={end}
                  onClick={onClose}
                  className={({ isActive }) =>
                    `flex items-center gap-3 px-3.5 py-2.5 rounded-xl text-sm font-medium transition-all ${
                      isActive
                        ? "bg-[#2563EB] text-white shadow-soft"
                        : "text-slate-300 hover:bg-white/10 hover:text-white"
                    }`
                  }
                >
                  <Icon className="w-[18px] h-[18px] shrink-0" />
                  <span>{label}</span>
                </NavLink>
              ))}
            </nav>
          </div>
        </div>

        <div className="p-4 space-y-3 border-t border-white/10">
          <div className="rounded-xl bg-white/[0.07] border border-white/10 px-3.5 py-2.5">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2">
                <span className={`w-2.5 h-2.5 rounded-full ${dotClass}`} />
                <span className="text-xs font-semibold text-white">
                  {statusText}
                </span>
              </div>
              <span className="text-[10px] font-medium px-2 py-0.5 rounded-full bg-white/10 text-slate-200">
                v2.0
              </span>
            </div>
            <p className="text-[11px] text-slate-300/75 mt-1">
              {subStatusText}
            </p>
          </div>

          <div className="flex items-center gap-3 px-2 py-1.5">
            <div className="w-9 h-9 rounded-full bg-[#2563EB]/30 border border-[#4779EA]/40 flex items-center justify-center shrink-0">
              <User className="w-4 h-4 text-blue-200" />
            </div>
            <div className="min-w-0">
              <p className="text-sm font-semibold text-white truncate">
                Verification Officer
              </p>
              <p className="text-xs text-slate-300/75 truncate">
                GovTrust Audit Desk
              </p>
            </div>
          </div>
        </div>
      </aside>
    </>
  );
}
