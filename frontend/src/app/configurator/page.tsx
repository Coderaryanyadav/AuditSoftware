"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { ThresholdsAndRulesPanel } from "@/components/ThresholdsAndRulesPanel";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { globalFyToV10 } from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

export default function ConfiguratorPage() {
  const router = useRouter();
  const { role, financialYear } = useAuthStore();
  const canEdit = role === "HIA_CAE";
  const [editTrigger, setEditTrigger] = useState(0);
  const [activeFy, setActiveFy] = useState<string>(() => globalFyToV10(financialYear));
  const { wb, setWb, loading, error, load } = useV10Workbook(activeFy);

  const refresh = useCallback(async (fy: string) => {
    const data = await load(fy);
    if (data) setActiveFy(data.active_fy);
  }, [load]);

  useEffect(() => {
    const target = globalFyToV10(financialYear);
    setActiveFy(target);
    refresh(target);
  }, [financialYear, refresh]);

  return (
    <AppShell>
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5">
          <div className="flex items-center gap-2.5">
            <h1 className="text-base font-bold tracking-tight text-slate-900">
              Configurator
            </h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              PostgreSQL Live
            </span>
          </div>
          {canEdit && wb && (
            <button
              type="button"
              onClick={() => setEditTrigger((n) => n + 1)}
              className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Edit Thresholds
            </button>
          )}
        </div>

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">
            {error}
          </div>
        )}

        {loading && !wb ? (
          <div className="rounded-xl border border-slate-200 bg-white px-4 py-16 text-center text-xs text-slate-500">
            Loading live scoring rules &amp; thresholds from PostgreSQL…
          </div>
        ) : wb ? (
          <ThresholdsAndRulesPanel
            wb={wb}
            activeFy={activeFy}
            editTrigger={editTrigger}
            onWorkbookUpdated={setWb}
            onSelectView={(v) => {
              if (v === "plan") router.push("/audit-plan");
              else if (v === "ledger") router.push("/period-ledger");
              else if (v === "universe") router.push("/risk-assessment/universe");
            }}
          />
        ) : null}
      </div>
    </AppShell>
  );
}
