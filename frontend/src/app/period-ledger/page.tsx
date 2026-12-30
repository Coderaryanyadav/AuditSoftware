"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PeriodLedgerPanel } from "@/components/PeriodLedgerPanel";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { globalFyToV10 } from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

export default function PeriodLedgerPage() {
  const { role, financialYear } = useAuthStore();
  const readOnly = role !== "HIA_CAE";
  const [editMode, setEditMode] = useState(false);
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
            <h1 className="text-base font-bold tracking-tight text-slate-900">12-Year Ledger</h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              PostgreSQL Live
            </span>
          </div>
          {!readOnly && (
            <button
              type="button"
              onClick={() => setEditMode((v) => !v)}
              className={`h-8 rounded-lg px-3 text-xs font-semibold ${
                editMode
                  ? "bg-amber-600 text-white hover:bg-amber-700"
                  : "bg-[#0F172A] text-white hover:bg-slate-800"
              }`}
            >
              {editMode ? "Done Editing" : "Edit Status"}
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
            Loading live 12-Year Ledger from PostgreSQL…
          </div>
        ) : wb ? (
          <PeriodLedgerPanel
            wb={wb}
            activeFy={activeFy}
            editMode={editMode}
            onEditModeChange={setEditMode}
            onWorkbookUpdated={setWb}
          />
        ) : null}
      </div>
    </AppShell>
  );
}
