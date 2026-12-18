import React, { useState } from "react";
import Sidebar from "./Sidebar";
import Topbar from "./Topbar";

export default function Layout({
  health,
  loading,
  waking,
  offline,
  pageTitle,
  children,
}) {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <div className="min-h-screen flex bg-[#F4F7FC]">
      <Sidebar
        health={health}
        loading={loading}
        waking={waking}
        offline={offline}
        mobileOpen={mobileOpen}
        onClose={() => setMobileOpen(false)}
      />

      <div className="flex-1 flex flex-col min-w-0">
        <Topbar
          onOpenMenu={() => setMobileOpen(true)}
          health={health}
          loading={loading}
          waking={waking}
          offline={offline}
          title={pageTitle}
        />
        <main className="flex-1 p-4 sm:p-8 max-w-[1440px] w-full mx-auto">
          {children}
        </main>
      </div>
    </div>
  );
}
