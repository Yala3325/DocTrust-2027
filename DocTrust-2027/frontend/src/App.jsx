import React from "react";
import { BrowserRouter, Routes, Route, Navigate, useLocation } from "react-router-dom";

import { useHealth } from "./hooks/useHealth";
import { ToastProvider } from "./components/ToastNotification";
import Layout from "./components/Layout";

import DashboardPage from "./pages/DashboardPage";
import VerifyDocumentPage from "./pages/VerifyDocumentPage";
import VerificationResultsPage from "./pages/VerificationResultsPage";
import VerificationHistoryPage from "./pages/VerificationHistoryPage";
import AnalyticsPage from "./pages/AnalyticsPage";
import SettingsPage from "./pages/SettingsPage";

const ROUTE_TITLES = [
  { path: "/", title: "Operations Dashboard" },
  { path: "/verify", title: "Verify Government Document" },
  { path: "/results", title: "Verification Results" },
  { path: "/history", title: "Verification History" },
  { path: "/analytics", title: "Fraud Intelligence Analytics" },
  { path: "/settings", title: "System Settings & Health" },
];

function AppShell() {
  const location = useLocation();
  const { health, loading, waking, offline, refresh } = useHealth(30000);

  const matched =
    ROUTE_TITLES.find((r) =>
      r.path === "/" ? location.pathname === "/" : location.pathname.startsWith(r.path)
    ) || ROUTE_TITLES[0];

  return (
    <Layout
      health={health}
      loading={loading}
      waking={waking}
      offline={offline}
      pageTitle={matched.title}
    >
      <Routes>
        <Route
          path="/"
          element={<DashboardPage offline={offline} waking={waking} />}
        />
        <Route
          path="/verify"
          element={
            <VerifyDocumentPage
              health={health}
              loading={loading}
              waking={waking}
              offline={offline}
            />
          }
        />
        <Route path="/results/:fileId" element={<VerificationResultsPage />} />
        <Route
          path="/history"
          element={<VerificationHistoryPage offline={offline} waking={waking} />}
        />
        <Route
          path="/analytics"
          element={<AnalyticsPage offline={offline} waking={waking} />}
        />
        <Route
          path="/settings"
          element={
            <SettingsPage
              health={health}
              loading={loading || waking}
              offline={offline}
              onRefresh={refresh}
            />
          }
        />
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </Layout>
  );
}

export default function App() {
  return (
    <ToastProvider>
      <BrowserRouter>
        <AppShell />
      </BrowserRouter>
    </ToastProvider>
  );
}
