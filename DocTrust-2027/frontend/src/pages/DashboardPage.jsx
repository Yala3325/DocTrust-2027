import React, { useCallback, useEffect, useRef, useState } from "react";
import { Link } from "react-router-dom";
import {
  FileCheck2,
  ShieldAlert,
  AlertTriangle,
  ShieldCheck,
  Clock,
  Plus,
  RefreshCw,
} from "lucide-react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
} from "recharts";

import { extractApiError, getDashboard } from "../services/api";
import PageHeader from "../components/PageHeader";
import MetricCard from "../components/MetricCard";
import ChartCard from "../components/ChartCard";
import SixAgentPipeline from "../components/SixAgentPipeline";
import VerificationTable from "../components/VerificationTable";
import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSkeleton, { MetricSkeletonRow } from "../components/LoadingSkeleton";

export default function DashboardPage({ offline = false, waking = false }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const wasUnavailableRef = useRef(offline || waking);

  const fetchDashboard = useCallback(async ({ silent = false } = {}) => {
    if (!silent) {
      setLoading(true);
      setError("");
    }
    try {
      const res = await getDashboard();
      setData(res);
      setError("");
    } catch (err) {
      if (!silent) {
        setError(extractApiError(err));
      }
    } finally {
      if (!silent) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    fetchDashboard();
  }, [fetchDashboard]);

  useEffect(() => {
    const isUnavailable = offline || waking;
    if (wasUnavailableRef.current && !isUnavailable) {
      fetchDashboard({ silent: Boolean(data) });
    }
    wasUnavailableRef.current = isUnavailable;
  }, [offline, waking, fetchDashboard, data]);

  useEffect(() => {
    const syncIfActive = () => {
      if (!document.hidden && !offline && !waking) {
        fetchDashboard({ silent: true });
      }
    };
    const intervalId = setInterval(syncIfActive, 20000);
    window.addEventListener("focus", syncIfActive);
    document.addEventListener("visibilitychange", syncIfActive);
    return () => {
      clearInterval(intervalId);
      window.removeEventListener("focus", syncIfActive);
      document.removeEventListener("visibilitychange", syncIfActive);
    };
  }, [offline, waking, fetchDashboard]);

  const hasRecords = (data?.total_documents || 0) > 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Good morning"
        subtitle="GovTrust 2027 — Monitor government document verification activity across the six-agent AI pipeline."
        actions={
          <>
            <button
              type="button"
              onClick={fetchDashboard}
              className="inline-flex items-center gap-2 px-3.5 py-2.5 rounded-xl bg-white border border-[#E5EAF2] hover:border-[#2563EB] text-sm font-semibold text-[#172B4D] transition-colors"
            >
              <RefreshCw className="w-4 h-4 text-[#68768B]" />
              <span>Refresh</span>
            </button>
            <Link
              to="/verify"
              className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-sm font-semibold shadow-soft transition-colors"
            >
              <Plus className="w-4 h-4" />
              <span>Verify New Document</span>
            </Link>
          </>
        }
      />

      {error && (
        <ErrorMessage
          title="Dashboard Data Unavailable"
          message={error}
          onRetry={fetchDashboard}
        />
      )}

      {loading ? (
        <>
          <MetricSkeletonRow count={5} />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <LoadingSkeleton rows={4} />
            <LoadingSkeleton rows={4} />
          </div>
        </>
      ) : data ? (
        <>
          {/* 5 Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-5 gap-4">
            <MetricCard
              icon={FileCheck2}
              label="Total Documents"
              value={data.total_documents}
              sublabel="All stored verifications"
              accentColor="#102D54"
              iconBg="bg-[#2563EB]/10"
              iconColor="text-[#2563EB]"
            />
            <MetricCard
              icon={ShieldAlert}
              label="High Risk"
              value={data.high_risk_count}
              sublabel="Score 61 – 100"
              accentColor="#E64D5A"
              iconBg="bg-[#E64D5A]/10"
              iconColor="text-[#E64D5A]"
            />
            <MetricCard
              icon={AlertTriangle}
              label="Medium Risk"
              value={data.medium_risk_count}
              sublabel="Score 31 – 60"
              accentColor="#F2A43A"
              iconBg="bg-[#F2A43A]/15"
              iconColor="text-[#D97706]"
            />
            <MetricCard
              icon={ShieldCheck}
              label="Low Risk"
              value={data.low_risk_count}
              sublabel="Score 0 – 30"
              accentColor="#16A36A"
              iconBg="bg-[#16A36A]/10"
              iconColor="text-[#16A36A]"
            />
            <MetricCard
              icon={Clock}
              label="Processed Today"
              value={data.processed_today}
              sublabel="UTC daily throughput"
              accentColor="#7655D9"
              iconBg="bg-[#7655D9]/10"
              iconColor="text-[#7655D9]"
            />
          </div>

          {/* Charts */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <ChartCard
              title="Risk Distribution"
              subtitle="Breakdown of verified documents by risk tier"
            >
              {!hasRecords ? (
                <EmptyState
                  title="No Risk Data Yet"
                  description="Verify your first document to populate real-time risk tier distributions."
                />
              ) : (
                <div className="h-[260px] flex flex-col sm:flex-row items-center justify-center gap-4">
                  <div className="w-full sm:w-2/3 h-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <PieChart>
                        <Pie
                          data={data.risk_distribution}
                          dataKey="value"
                          nameKey="name"
                          cx="50%"
                          cy="50%"
                          innerRadius={62}
                          outerRadius={92}
                          paddingAngle={3}
                        >
                          {data.risk_distribution.map((entry) => (
                            <Cell key={entry.name} fill={entry.color} />
                          ))}
                        </Pie>
                        <Tooltip
                          contentStyle={{
                            borderRadius: "12px",
                            borderColor: "#E5EAF2",
                            fontSize: "12px",
                          }}
                        />
                      </PieChart>
                    </ResponsiveContainer>
                  </div>
                  <div className="space-y-3 w-full sm:w-1/3">
                    {data.risk_distribution.map((item) => (
                      <div
                        key={item.name}
                        className="flex items-center justify-between text-xs"
                      >
                        <div className="flex items-center gap-2">
                          <span
                            className="w-2.5 h-2.5 rounded-full"
                            style={{ backgroundColor: item.color }}
                          />
                          <span className="font-medium text-[#172B4D]">
                            {item.name}
                          </span>
                        </div>
                        <span className="font-bold text-[#172B4D]">
                          {item.value}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </ChartCard>

            <ChartCard
              title="Verification Activity"
              subtitle="Documents processed over recent dates"
            >
              {!hasRecords || (data.recent_activity || []).length === 0 ? (
                <EmptyState
                  title="No Activity Recorded"
                  description="Daily processing volume will appear here as documents are analyzed."
                />
              ) : (
                <div className="h-[260px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart
                      data={data.recent_activity}
                      margin={{ top: 10, right: 16, left: -16, bottom: 0 }}
                    >
                      <defs>
                        <linearGradient id="activityFill" x1="0" y1="0" x2="0" y2="1">
                          <stop offset="5%" stopColor="#2563EB" stopOpacity={0.28} />
                          <stop offset="95%" stopColor="#2563EB" stopOpacity={0.02} />
                        </linearGradient>
                      </defs>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF2" />
                      <XAxis
                        dataKey="date"
                        tick={{ fontSize: 11, fill: "#68768B" }}
                        axisLine={{ stroke: "#E5EAF2" }}
                      />
                      <YAxis
                        allowDecimals={false}
                        tick={{ fontSize: 11, fill: "#68768B" }}
                        axisLine={{ stroke: "#E5EAF2" }}
                      />
                      <Tooltip
                        contentStyle={{
                          borderRadius: "12px",
                          borderColor: "#E5EAF2",
                          fontSize: "12px",
                        }}
                      />
                      <Area
                        type="monotone"
                        dataKey="count"
                        name="Documents"
                        stroke="#2563EB"
                        strokeWidth={2.5}
                        fill="url(#activityFill)"
                      />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </ChartCard>
          </div>

          {/* Six-Agent Enterprise SaaS Architecture Overview */}
          <SixAgentPipeline mode="architecture" showProgress={false} />

          {/* Recent Verifications */}
          <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card overflow-hidden">
            <div className="px-6 py-4 border-b border-[#E5EAF2] flex items-center justify-between gap-4">
              <div>
                <h3 className="text-base font-bold text-[#172B4D]">
                  Recent Verifications
                </h3>
                <p className="text-xs text-[#68768B] mt-0.5">
                  Latest documents analyzed by the six-agent pipeline
                </p>
              </div>
              <Link
                to="/history"
                className="text-xs font-semibold text-[#2563EB] hover:text-[#1D4ED8]"
              >
                View All History &rarr;
              </Link>
            </div>

            {data.recent_verifications.length === 0 ? (
              <EmptyState
                title="No Verification Records"
                description="Upload an Aadhaar Card, PAN Card, Passport, Driving Licence, Educational Certificate, or Income Certificate to run GovTrust's 6-agent verification workflow."
                actionLabel="Verify New Document"
                actionTo="/verify"
              />
            ) : (
              <VerificationTable records={data.recent_verifications} />
            )}
          </div>
        </>
      ) : null}
    </div>
  );
}
