import React, { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Link } from "react-router-dom";
import { Search, Filter, ArrowUpDown, Plus, ChevronLeft, ChevronRight } from "lucide-react";

import { deleteVerification, extractApiError, getHistory } from "../services/api";
import { useToast } from "../components/ToastNotification";
import PageHeader from "../components/PageHeader";
import VerificationTable from "../components/VerificationTable";
import EmptyState from "../components/EmptyState";
import LoadingSkeleton from "../components/LoadingSkeleton";
import ErrorMessage from "../components/ErrorMessage";
import ConfirmationModal from "../components/ConfirmationModal";

const PAGE_SIZE = 8;

export default function VerificationHistoryPage({ offline = false, waking = false }) {
  const { showToast } = useToast();

  const [records, setRecords] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const wasUnavailableRef = useRef(offline || waking);

  const [search, setSearch] = useState("");
  const [riskFilter, setRiskFilter] = useState("ALL");
  const [typeFilter, setTypeFilter] = useState("ALL");
  const [sortOrder, setSortOrder] = useState("newest");
  const [currentPage, setCurrentPage] = useState(1);

  const [deleteTarget, setDeleteTarget] = useState(null);
  const [deleting, setDeleting] = useState(false);

  const fetchHistory = useCallback(
    async ({ silent = false } = {}) => {
      if (!silent) {
        setLoading(true);
        setError("");
      }
      try {
        const data = await getHistory({ sort: sortOrder });
        setRecords(Array.isArray(data) ? data : []);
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
    },
    [sortOrder]
  );

  useEffect(() => {
    fetchHistory();
  }, [fetchHistory]);

  useEffect(() => {
    const isUnavailable = offline || waking;
    if (wasUnavailableRef.current && !isUnavailable) {
      fetchHistory({ silent: records.length > 0 });
    }
    wasUnavailableRef.current = isUnavailable;
  }, [offline, waking, fetchHistory, records.length]);

  useEffect(() => {
    const syncIfActive = () => {
      if (!document.hidden && !offline && !waking) {
        fetchHistory({ silent: true });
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
  }, [offline, waking, fetchHistory]);

  const availableDocTypes = useMemo(() => {
    const types = new Set(records.map((r) => r.document_type).filter(Boolean));
    return ["ALL", ...Array.from(types).sort()];
  }, [records]);

  const filteredRecords = useMemo(() => {
    const needle = search.trim().toLowerCase();
    return records.filter((item) => {
      if (riskFilter !== "ALL" && item.risk_level !== riskFilter) return false;
      if (typeFilter !== "ALL" && item.document_type !== typeFilter) return false;
      if (!needle) return true;
      return (
        item.filename.toLowerCase().includes(needle) ||
        item.document_type.toLowerCase().includes(needle) ||
        (item.category || "").toLowerCase().includes(needle) ||
        item.file_id.toLowerCase().includes(needle)
      );
    });
  }, [records, search, riskFilter, typeFilter]);

  const totalPages = Math.max(1, Math.ceil(filteredRecords.length / PAGE_SIZE));
  const safePage = Math.min(currentPage, totalPages);
  const paginatedRecords = filteredRecords.slice(
    (safePage - 1) * PAGE_SIZE,
    safePage * PAGE_SIZE
  );

  useEffect(() => {
    setCurrentPage(1);
  }, [search, riskFilter, typeFilter, sortOrder]);

  const handleConfirmDelete = async () => {
    if (!deleteTarget) return;
    setDeleting(true);
    try {
      await deleteVerification(deleteTarget.file_id);
      setRecords((prev) => prev.filter((r) => r.file_id !== deleteTarget.file_id));
      showToast(`Deleted "${deleteTarget.filename}" from history.`, "success");
      setDeleteTarget(null);
    } catch (err) {
      showToast(extractApiError(err), "error");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification History"
        subtitle="Search, filter, inspect, and manage processed document records"
        actions={
          <Link
            to="/verify"
            className="inline-flex items-center gap-2 px-4 py-2.5 rounded-xl bg-[#2563EB] hover:bg-[#1D4ED8] text-white text-sm font-semibold shadow-soft transition-colors"
          >
            <Plus className="w-4 h-4" />
            <span>Verify New Document</span>
          </Link>
        }
      />

      {/* Search & Filter Toolbar */}
      <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card p-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-3">
        <div className="relative">
          <Search className="w-4 h-4 text-[#68768B] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search filename, type, ID..."
            className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/50 text-sm text-[#172B4D] placeholder:text-[#68768B] focus:outline-none focus:border-[#2563EB]"
          />
        </div>

        <div className="relative">
          <Filter className="w-4 h-4 text-[#68768B] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/50 text-sm text-[#172B4D] focus:outline-none focus:border-[#2563EB]"
          >
            <option value="ALL">All Risk Levels</option>
            <option value="LOW RISK">Low Risk (0–30)</option>
            <option value="MEDIUM RISK">Medium Risk (31–60)</option>
            <option value="HIGH RISK">High Risk (61–100)</option>
          </select>
        </div>

        <div>
          <select
            value={typeFilter}
            onChange={(e) => setTypeFilter(e.target.value)}
            className="w-full px-3.5 py-2.5 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/50 text-sm text-[#172B4D] focus:outline-none focus:border-[#2563EB]"
          >
            {availableDocTypes.map((docType) => (
              <option key={docType} value={docType}>
                {docType === "ALL" ? "All Document Types" : docType}
              </option>
            ))}
          </select>
        </div>

        <div className="relative">
          <ArrowUpDown className="w-4 h-4 text-[#68768B] absolute left-3.5 top-1/2 -translate-y-1/2" />
          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value)}
            className="w-full pl-10 pr-3.5 py-2.5 rounded-xl border border-[#E5EAF2] bg-[#F4F7FC]/50 text-sm text-[#172B4D] focus:outline-none focus:border-[#2563EB]"
          >
            <option value="newest">Newest First</option>
            <option value="oldest">Oldest First</option>
            <option value="score_desc">Highest Risk Score</option>
            <option value="score_asc">Lowest Risk Score</option>
          </select>
        </div>
      </div>

      {error && (
        <ErrorMessage
          title="Unable to Load History"
          message={error}
          onRetry={fetchHistory}
        />
      )}

      {loading ? (
        <LoadingSkeleton rows={6} />
      ) : (
        <div className="bg-white rounded-2xl border border-[#E5EAF2] shadow-card overflow-hidden">
          {paginatedRecords.length === 0 ? (
            <EmptyState
              title={
                records.length === 0
                  ? "No Verification History Yet"
                  : "No Matching Documents"
              }
              description={
                records.length === 0
                  ? "Documents verified through GovTrust 2027 will be saved and listed here."
                  : "Try adjusting your search query or filters."
              }
              actionLabel={records.length === 0 ? "Verify Document" : "Reset Filters"}
              actionTo={records.length === 0 ? "/verify" : undefined}
              onAction={
                records.length > 0
                  ? () => {
                      setSearch("");
                      setRiskFilter("ALL");
                      setTypeFilter("ALL");
                    }
                  : undefined
              }
            />
          ) : (
            <>
              <VerificationTable
                records={paginatedRecords}
                showDelete
                onDelete={(row) => setDeleteTarget(row)}
              />

              {/* Pagination Footer */}
              <div className="px-5 py-3.5 border-t border-[#E5EAF2] flex flex-col sm:flex-row sm:items-center justify-between gap-3 text-xs text-[#68768B]">
                <span>
                  Showing {(safePage - 1) * PAGE_SIZE + 1}–
                  {Math.min(safePage * PAGE_SIZE, filteredRecords.length)} of{" "}
                  {filteredRecords.length} record(s)
                </span>

                <div className="flex items-center gap-2">
                  <button
                    type="button"
                    disabled={safePage <= 1}
                    onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-[#E5EAF2] text-[#172B4D] font-semibold disabled:opacity-40 hover:bg-[#F4F7FC]"
                  >
                    <ChevronLeft className="w-3.5 h-3.5" />
                    Prev
                  </button>
                  <span className="font-semibold text-[#172B4D] px-2">
                    Page {safePage} of {totalPages}
                  </span>
                  <button
                    type="button"
                    disabled={safePage >= totalPages}
                    onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
                    className="inline-flex items-center gap-1 px-3 py-1.5 rounded-lg border border-[#E5EAF2] text-[#172B4D] font-semibold disabled:opacity-40 hover:bg-[#F4F7FC]"
                  >
                    Next
                    <ChevronRight className="w-3.5 h-3.5" />
                  </button>
                </div>
              </div>
            </>
          )}
        </div>
      )}

      <ConfirmationModal
        open={Boolean(deleteTarget)}
        title="Delete Verification Record"
        message={
          deleteTarget
            ? `Are you sure you want to permanently delete "${deleteTarget.filename}" and its associated report?`
            : ""
        }
        confirmLabel="Delete Permanently"
        loading={deleting}
        onConfirm={handleConfirmDelete}
        onCancel={() => !deleting && setDeleteTarget(null)}
      />
    </div>
  );
}
