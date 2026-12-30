"use client";

import { Suspense } from "react";
import { AppShell } from "@/components/AppShell";
import { AuditUniversePageView } from "@/app/risk-assessment/universe/page";

export default function RaScoringPage() {
  return (
    <Suspense
      fallback={
        <AppShell>
          <div className="p-8 text-center text-xs text-slate-500">Loading Risk Assessment…</div>
        </AppShell>
      }
    >
      <AuditUniversePageView initialMode="scoring" />
    </Suspense>
  );
}
