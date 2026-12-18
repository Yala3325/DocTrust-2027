import React, { useCallback, useEffect, useRef, useState } from "react";
import {
  FileCheck2,
  ShieldAlert,
  AlertTriangle,
  ShieldCheck,
  RefreshCw,
} from "lucide-react";
import {
  ResponsiveContainer,
  PieChart,
  Pie,
  Cell,
  Tooltip,
  BarChart,
  Bar,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Legend,
} from "recharts";

import { extractApiError, getAnalytics } from "../services/api";
import PageHeader from "../components/PageHeader";
import MetricCard from "../components/MetricCard";
import ChartCard from "../components/ChartCard";
import EmptyState from "../components/EmptyState";
import ErrorMessage from "../components/ErrorMessage";
import LoadingSkeleton, { MetricSkeletonRow } from "../components/LoadingSkeleton";

export default function AnalyticsPage({ offline = false, waking = false }) {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const wasUnavailableRef = useRef(offline || waking);

  const fetchAnalytics = useCallback(async ({ silent = false } = {}) => {
    if (!silent) {
      setLoading(true);
      setError("");
    }
    try {
      const res = await getAnalytics();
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
    fetchAnalytics();
  }, [fetchAnalytics]);

  useEffect(() => {
    const isUnavailable = offline || waking;
    if (wasUnavailableRef.current && !isUnavailable) {
      fetchAnalytics({ silent: Boolean(data) });
    }
    wasUnavailableRef.current = isUnavailable;
  }, [offline, waking, fetchAnalytics, data]);

  useEffect(() => {
    const syncIfActive = () => {
      if (!document.hidden && !offline && !waking) {
        fetchAnalytics({ silent: true });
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
  }, [offline, waking, fetchAnalytics]);

  const hasData = (data?.total_processed || 0) > 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Fraud Intelligence Analytics"
        subtitle="Database-backed verification metrics, risk score trends, and fraud indicator intelligence"
        actions={
          <button
            type="button"
            onClick={fetchAnalytics}
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-white border border-[#E5EAF2] hover:border-[#2563EB] text-sm font-semibold text-[#172B4D] transition-colors"
          >
            <RefreshCw className="w-4 h-4 text-[#68768B]" />
            <span>Refresh Analytics</span>
          </button>
        }
      />

      {error && (
        <ErrorMessage
          title="Analytics Unavailable"
          message={error}
          onRetry={fetchAnalytics}
        />
      )}

      {loading ? (
        <>
          <MetricSkeletonRow count={4} />
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <LoadingSkeleton rows={4} />
            <LoadingSkeleton rows={4} />
          </div>
        </>
      ) : data ? (
        <>
          {/* 4 Summary Cards */}
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
            <MetricCard
              icon={FileCheck2}
              label="Total Processed"
              value={data.total_processed}
              sublabel={`Avg. Risk Score: ${data.average_risk_score}/100`}
              accentColor="#102D54"
              iconBg="bg-[#2563EB]/10"
              iconColor="text-[#2563EB]"
            />
            <MetricCard
              icon={ShieldAlert}
              label="High Risk"
              value={data.high_risk_count}
              sublabel="Requires manual audit"
              accentColor="#E64D5A"
              iconBg="bg-[#E64D5A]/10"
              iconColor="text-[#E64D5A]"
            />
            <MetricCard
              icon={AlertTriangle}
              label="Medium Risk"
              value={data.medium_risk_count}
              sublabel="Flagged for secondary check"
              accentColor="#F2A43A"
              iconBg="bg-[#F2A43A]/15"
              iconColor="text-[#D97706]"
            />
            <MetricCard
              icon={ShieldCheck}
              label="Low Risk"
              value={data.low_risk_count}
              sublabel="Consistent documentation"
              accentColor="#16A36A"
              iconBg="bg-[#16A36A]/10"
              iconColor="text-[#16A36A]"
            />
          </div>

          {/* 4 Charts Grid */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            {/* 1. Risk Distribution */}
            <ChartCard
              title="Risk Distribution"
              subtitle="Proportion of Low, Medium, and High risk assessments"
            >
              {!hasData ? (
                <EmptyState
                  title="No Data Recorded"
                  description="Process documents to view risk distribution analytics."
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
                          innerRadius={58}
                          outerRadius={90}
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
                        <span className="inline-flex items-center gap-2 font-medium text-[#172B4D]">
                          <span
                            className="w-2.5 h-2.5 rounded-full"
                            style={{ backgroundColor: item.color }}
                          />
                          {item.name}
                        </span>
                        <span className="font-bold text-[#172B4D]">
                          {item.value}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </ChartCard>

            {/* 2. Monthly Activity */}
            <ChartCard
              title="Monthly Activity"
              subtitle="Monthly verification counts split by risk tier"
            >
              {!hasData || (data.monthly_verifications || []).length === 0 ? (
                <EmptyState
                  title="No Monthly Activity"
                  description="Monthly verification volume will populate from saved database records."
                />
              ) : (
                <div className="h-[260px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.monthly_verifications}
                      margin={{ top: 10, right: 16, left: -16, bottom: 0 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF2" />
                      <XAxis
                        dataKey="date"
                        tick={{ fontSize: 11, fill: "#68768B" }}
                      />
                      <YAxis
                        allowDecimals={false}
                        tick={{ fontSize: 11, fill: "#68768B" }}
                      />
                      <Tooltip
                        contentStyle={{
                          borderRadius: "12px",
                          borderColor: "#E5EAF2",
                          fontSize: "12px",
                        }}
                      />
                      <Legend wrapperStyle={{ fontSize: "12px" }} />
                      <Bar dataKey="low_risk" name="Low Risk" stackId="a" fill="#16A36A" radius={[0, 0, 0, 0]} />
                      <Bar dataKey="medium_risk" name="Medium Risk" stackId="a" fill="#F2A43A" />
                      <Bar dataKey="high_risk" name="High Risk" stackId="a" fill="#E64D5A" radius={[4, 4, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </ChartCard>

            {/* 3. Document Types */}
            <ChartCard
              title="Document Types"
              subtitle="Classification breakdown by document category"
            >
              {!hasData || (data.document_categories || []).length === 0 ? (
                <EmptyState
                  title="No Document Categories"
                  description="Verified document categories will appear here once analyzed."
                />
              ) : (
                <div className="h-[260px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.document_categories}
                      layout="vertical"
                      margin={{ top: 5, right: 20, left: 20, bottom: 5 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF2" />
                      <XAxis
                        type="number"
                        allowDecimals={false}
                        tick={{ fontSize: 11, fill: "#68768B" }}
                      />
                      <YAxis
                        type="category"
                        dataKey="category"
                        width={130}
                        tick={{ fontSize: 11, fill: "#172B4D" }}
                      />
                      <Tooltip
                        contentStyle={{
                          borderRadius: "12px",
                          borderColor: "#E5EAF2",
                          fontSize: "12px",
                        }}
                      />
                      <Bar
                        dataKey="count"
                        name="Documents"
                        fill="#2563EB"
                        radius={[0, 6, 6, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </ChartCard>

            {/* 4. Top Suspicious Indicators */}
            <ChartCard
              title="Top Suspicious Indicators"
              subtitle="Most frequently detected risk signals across documents"
            >
              {(data.common_suspicious_indicators || []).length === 0 ? (
                <EmptyState
                  title="No Suspicious Indicators Recorded"
                  description="When Agent 2 flags risk indicators, the top recurring patterns will appear here."
                />
              ) : (
                <div className="h-[260px] w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart
                      data={data.common_suspicious_indicators}
                      layout="vertical"
                      margin={{ top: 5, right: 20, left: 20, bottom: 5 }}
                    >
                      <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF2" />
                      <XAxis
                        type="number"
                        allowDecimals={false}
                        tick={{ fontSize: 11, fill: "#68768B" }}
                      />
                      <YAxis
                        type="category"
                        dataKey="indicator"
                        width={160}
                        tick={{ fontSize: 11, fill: "#172B4D" }}
                      />
                      <Tooltip
                        contentStyle={{
                          borderRadius: "12px",
                          borderColor: "#E5EAF2",
                          fontSize: "12px",
                        }}
                      />
                      <Bar
                        dataKey="count"
                        name="Occurrences"
                        fill="#7655D9"
                        radius={[0, 6, 6, 0]}
                      />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </ChartCard>
          </div>

          {/* 5. Average Risk Score Trend */}
          <ChartCard
            title="Average Risk Score Trend"
            subtitle="Daily average risk score trajectory computed from persisted verification records"
          >
            {!hasData || (data.risk_trends || []).length === 0 ? (
              <EmptyState
                title="No Trend Data Yet"
                description="Daily average risk score trends will appear once documents are processed."
              />
            ) : (
              <div className="h-[240px] w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <AreaChart
                    data={data.risk_trends}
                    margin={{ top: 10, right: 20, left: -10, bottom: 0 }}
                  >
                    <defs>
                      <linearGradient id="riskTrendFill" x1="0" y1="0" x2="0" y2="1">
                        <stop offset="5%" stopColor="#7655D9" stopOpacity={0.28} />
                        <stop offset="95%" stopColor="#7655D9" stopOpacity={0.02} />
                      </linearGradient>
                    </defs>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E5EAF2" />
                    <XAxis
                      dataKey="date"
                      tick={{ fontSize: 11, fill: "#68768B" }}
                    />
                    <YAxis
                      domain={[0, 100]}
                      tick={{ fontSize: 11, fill: "#68768B" }}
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
                      dataKey="avg_score"
                      name="Avg Risk Score"
                      stroke="#7655D9"
                      strokeWidth={2.5}
                      fill="url(#riskTrendFill)"
                    />
                  </AreaChart>
                </ResponsiveContainer>
              </div>
            )}
          </ChartCard>
        </>
      ) : null}
    </div>
  );
}
