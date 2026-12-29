"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PeriodLedgerPanel } from "@/components/PeriodLedgerPanel";
import { AuditPlanBoard } from "@/features/audit-plan/AuditPlanBoard";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { apiFetch } from "@/lib/api";
import { formatFyLong, globalFyToV10, saveV10Fy, v10FyToGlobal } from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

type PlanView = "board" | "ledger";

export default function AuditPlanPage() {
  const { role, financialYear, setFinancialYear } = useAuthStore();
  const canManagePlan = role === "HIA_CAE";
  const readOnly = !canManagePlan;

  const [view, setView] = useState<PlanView>("board");
  const [ledgerEditMode, setLedgerEditMode] = useState(false);
  const [freezing, setFreezing] = useState(false);
  const [snapshotMsg, setSnapshotMsg] = useState<string | null>(null);
  const [activeFy, setActiveFy] = useState<string>(() => globalFyToV10(financialYear));
  const { wb, setWb, loading, error, load } = useV10Workbook(activeFy);

  const refresh = useCallback(async (fy: string) => {
    const data = await load(fy);
    if (data) setActiveFy(data.active_fy);
  }, [load]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const v = new URLSearchParams(window.location.search).get("view");
      if (v === "ledger") setView("ledger");
    }
    const target = globalFyToV10(financialYear);
    setActiveFy(target);
    refresh(target);
  }, [financialYear, refresh]);

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    setFinancialYear(v10FyToGlobal(nextFy));
    load(nextFy, true);
  }

  async function onFreezeSnapshot() {
    if (!canManagePlan) return;
    setFreezing(true);
    setSnapshotMsg(null);
    try {
      const res = await apiFetch<{ snapshot_hash: string; total_entities: number; annual_plan_due: number }>(
        `/api/v1/v10/plan/snapshot?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "POST" }
      );
      setSnapshotMsg(`Sealed ${formatFyLong(activeFy)} snapshot (SHA-256: ${res.snapshot_hash.slice(0, 12)}…) · ${res.total_entities} entities, ${res.annual_plan_due} due.`);
    } finally {
      setFreezing(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-3">
        {/* Crisp 2-Row Workspace Header */}
        <div className="rounded-xl border border-slate-200 bg-white px-4 pt-3">
          <div className="flex flex-wrap items-center justify-between gap-2 pb-2.5">
            <div className="flex items-center gap-2.5">
              <h1 className="text-base font-bold tracking-tight text-slate-900">Audit Plan</h1>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                PostgreSQL Live
              </span>
            </div>
            <div className="flex items-center gap-2">
              <select
                value={activeFy}
                onChange={(e) => onFyChange(e.target.value)}
                className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2.5 font-mono text-xs font-semibold text-slate-800"
              >
                {(wb?.fy_options ?? ["FY 2627"]).map((fy) => (
                  <option key={fy} value={fy}>{formatFyLong(fy)}</option>
                ))}
              </select>
              {canManagePlan && (
                <button
                  type="button"
                  disabled={freezing}
                  onClick={onFreezeSnapshot}
                  className="h-8 rounded-lg border border-slate-200 bg-white px-3 text-xs font-semibold text-slate-800 hover:bg-slate-50 disabled:opacity-50"
                >
                  {freezing ? "Freezing…" : "Freeze FY Snapshot"}
                </button>
              )}
              {view === "ledger" && !readOnly && (
                <button
                  type="button"
                  onClick={() => setLedgerEditMode((v) => !v)}
                  className={`h-8 rounded-lg px-3 text-xs font-semibold ${
                    ledgerEditMode
                      ? "bg-amber-600 text-white hover:bg-amber-700"
                      : "bg-[#0F172A] text-white hover:bg-slate-800"
                  }`}
                >
                  {ledgerEditMode ? "Done Editing" : "Edit Status"}
                </button>
              )}
            </div>
          </div>

          {/* Underlined Tabs */}
          <div className="flex items-center gap-5 border-t border-slate-100 text-xs">
            <button
              type="button"
              onClick={() => setView("board")}
              className={`border-b-2 py-2 font-semibold transition-colors ${
                view === "board"
                  ? "border-[#0F172A] text-[#0F172A]"
                  : "border-transparent text-slate-500 hover:text-slate-800"
              }`}
            >
              Annual Audit Plan
              {wb && (
                <span className="ml-1.5 rounded-full bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600">
                  {wb.universe.filter((u) => {
                    if (u.is_sunset) return false;
                    const lr = wb.ledger.rows.find((r) => r.entity_id === u.entity_id);
                    async function onFreezeSnapshot() {
    if (!canManagePlan) return;
    setFreezing(true);
    setSnapshotMsg(null);
    try {
      const res = await apiFetch<{ snapshot_hash: string; total_entities: number; annual_plan_due: number }>(
        `/api/v1/v10/plan/snapshot?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "POST" }
      );
      setSnapshotMsg(`Sealed ${formatFyLong(activeFy)} snapshot (SHA-256: ${res.snapshot_hash.slice(0, 12)}…) · ${res.total_entities} entities, ${res.annual_plan_due} due.`);
    } finally {
      setFreezing(false);
    }
  }

  return (lr?.cells[activeFy] ?? u.active_fy_period) !== "—" || u.execution_status !== "Planned";
                  }).length}
                </span>
              )}
            </button>
            <button
              type="button"
              onClick={() => setView("ledger")}
              className={`border-b-2 py-2 font-semibold transition-colors ${
                view === "ledger"
                  ? "border-[#0F172A] text-[#0F172A]"
                  : "border-transparent text-slate-500 hover:text-slate-800"
              }`}
            >
              12-Year Ledger
            </button>
          </div>
        </div>

        {snapshotMsg && (
          <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 font-mono text-xs text-emerald-800">
            {snapshotMsg}
          </div>
        )}
        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">
            {error}
          </div>
        )}

        {loading && !wb ? (
          <div className="rounded-xl border border-slate-200 bg-white px-4 py-16 text-center text-xs text-slate-500">
            Loading live Audit Plan from PostgreSQL…
          </div>
        ) : wb ? (
          view === "board" ? (
            <AuditPlanBoard wb={wb} activeFy={activeFy} onWorkbookUpdated={setWb} />
          ) : (
            <PeriodLedgerPanel
              wb={wb}
              activeFy={activeFy}
              editMode={ledgerEditMode}
              onEditModeChange={setLedgerEditMode}
              onWorkbookUpdated={setWb}
            />
          )
        ) : null}
      </div>
    </AppShell>
  );
}
