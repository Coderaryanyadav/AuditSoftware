"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { FySelect } from "@/components/ui/FySelect";
import { AuditPlanBoard } from "@/features/audit-plan/AuditPlanBoard";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { apiFetch } from "@/lib/api";
import { formatFyLong, globalFyToV10, saveV10Fy, v10FyToGlobal } from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

export default function AuditPlanPage() {
  const { role, financialYear, setFinancialYear } = useAuthStore();
  const canManagePlan = role === "HIA_CAE";

  const [freezing, setFreezing] = useState(false);
  const [planTabs, setPlanTabs] = useState<string[]>(["FY 2627"]);

  useEffect(() => {
    try {
      const saved = window.localStorage.getItem("pramaan_audit_plan_tabs");
      if (saved) {
        const parsed = JSON.parse(saved);
        if (Array.isArray(parsed) && parsed.length > 0) setPlanTabs(parsed);
      }
    } catch {
      // ignore storage errors
    }
  }, []);

  function updatePlanTabs(next: string[]) {
    setPlanTabs(next);
    try {
      window.localStorage.setItem("pramaan_audit_plan_tabs", JSON.stringify(next));
    } catch {
      // ignore storage errors
    }
  }
  const [showAddYear, setShowAddYear] = useState(false);
  const [showCsvMenu, setShowCsvMenu] = useState(false);
  const [raYearTabs, setRaYearTabs] = useState<string[]>([]);

  useEffect(() => {
    apiFetch<{ year_tabs?: string[] }>("/api/v1/v10/ra-state")
      .then((res) => {
        if (Array.isArray(res?.year_tabs)) setRaYearTabs(res.year_tabs);
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    if (!showAddYear && !showCsvMenu) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setShowAddYear(false);
        setShowCsvMenu(false);
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [showAddYear, showCsvMenu]);
  const [snapshotMsg, setSnapshotMsg] = useState<string | null>(null);
  const [snapshotError, setSnapshotError] = useState<string | null>(null);
  const [activeFy, setActiveFy] = useState<string>(() => {
    if (typeof window !== "undefined") {
      try {
        const savedFy = window.localStorage.getItem("pramaan_audit_plan_active_fy");
        if (savedFy) return savedFy;
      } catch {
        // ignore
      }
    }
    return globalFyToV10(financialYear);
  });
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

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    try {
      window.localStorage.setItem("pramaan_audit_plan_active_fy", nextFy);
    } catch {
      // ignore
    }
    const nextGlobal = v10FyToGlobal(nextFy);
    if (nextGlobal === financialYear) {
      load(nextFy, true);
    } else {
      setFinancialYear(nextGlobal);
    }
  }

  async function onFreezeSnapshot() {
    if (!canManagePlan) return;
    setFreezing(true);
    setSnapshotMsg(null);
    setSnapshotError(null);
    try {
      const res = await apiFetch<{ snapshot_hash: string; total_entities: number; annual_plan_due: number }>(
        `/api/v1/v10/plan/snapshot?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "POST" }
      );
      setSnapshotMsg(`Sealed ${formatFyLong(activeFy)} snapshot (SHA-256: ${res.snapshot_hash.slice(0, 12)}…) · ${res.total_entities} entities, ${res.annual_plan_due} due.`);
    } catch (err) {
      setSnapshotError(err instanceof Error ? err.message : "Failed to freeze FY snapshot.");
    } finally {
      setFreezing(false);
    }
  }

  return (
    <AppShell>
      <div className="space-y-3">
        {/* Crisp 2-Row Workspace Header (exact match to Risk Assessment) */}
        <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5">
          <div className="flex flex-wrap items-center justify-between gap-2.5">
            <div className="flex flex-wrap items-center gap-2.5">
              <h1 className="text-[16px] font-semibold tracking-tight text-slate-900">Audit Plan</h1>
              <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
                Live
              </span>
              <div className="ml-1 flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                <div className="flex items-center gap-1 overflow-x-auto">
                  {planTabs.map((fy) => {
                    const active = fy === activeFy;
                    return (
                      <div
                        key={fy}
                        className={`flex items-center gap-1 whitespace-nowrap rounded-md px-2 py-1 font-mono text-[11px] font-semibold transition-colors ${
                          active
                            ? "bg-white text-slate-900 shadow-sm"
                            : "text-slate-600 hover:text-slate-900"
                        }`}
                      >
                        <button type="button" onClick={() => onFyChange(fy)}>
                          {formatFyLong(fy)}
                        </button>
                        {planTabs.length > 1 && (
                          <button
                            type="button"
                            title={`Close ${formatFyLong(fy)}`}
                            aria-label={`Close ${formatFyLong(fy)}`}
                            onClick={() => {
                              const next = planTabs.filter((t) => t !== fy);
                              updatePlanTabs(next);
                              if (activeFy === fy && next.length > 0) onFyChange(next[0]);
                            }}
                            className="ml-0.5 rounded px-1 text-[10px] text-slate-400 hover:bg-slate-200 hover:text-slate-700"
                          >
                            ×
                          </button>
                        )}
                      </div>
                    );
                  })}
                </div>
                <div className="relative">
                  <button
                    type="button"
                    title="Add Financial Year"
                    onClick={() => setShowAddYear((v) => !v)}
                    className="rounded-md px-2 py-1 font-mono text-[11px] font-bold text-teal-700 transition-colors hover:bg-teal-50"
                  >
                    +
                  </button>
                  {showAddYear && (() => {
                    const allowedYears = (wb?.fy_options ?? []).filter(
                      (fy) => !planTabs.includes(fy) && raYearTabs.includes(fy)
                    );
                    return (
                      <div className="absolute left-0 top-8 z-50 max-h-64 w-52 overflow-y-auto rounded-xl border border-slate-200 bg-white p-1 shadow-lg ring-1 ring-slate-900/5">
                        {allowedYears.length === 0 ? (
                          <div className="px-2.5 py-2 text-center text-[11px] text-slate-400">
                            Add year in Risk Assessment first
                          </div>
                        ) : (
                          allowedYears.map((fy) => (
                            <button
                              key={fy}
                              type="button"
                              onClick={() => {
                                updatePlanTabs(Array.from(new Set([...planTabs, fy])).sort());
                                onFyChange(fy);
                                setShowAddYear(false);
                              }}
                              className="flex w-full items-center rounded-lg px-2.5 py-1.5 text-left font-mono text-[11.5px] text-slate-700 transition-colors hover:bg-slate-100"
                            >
                              {formatFyLong(fy)}
                            </button>
                          ))
                        )}
                      </div>
                    );
                  })()}
                </div>
              </div>
            </div>
            <div className="flex items-center gap-2">
              {wb && (
                <div className="relative">
                  <button
                    type="button"
                    onClick={() => setShowCsvMenu((v) => !v)}
                    className="inline-flex h-8 items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
                  >
                    <span>CSV</span>
                    <span className="text-[10px] text-slate-400">▾</span>
                  </button>
                  {showCsvMenu && (
                    <div className="absolute right-0 top-9 z-50 w-40 rounded-xl border border-slate-200 bg-white p-1 shadow-lg ring-1 ring-slate-900/5">
                      <button
                        type="button"
                        onClick={() => {
                          setShowCsvMenu(false);
                          const header = "entity_name,entry_date,p8,p2,p6,p3,p9,p1,p4,p5,p7,disable_date";
                          const sample = "Core Banking Solution (CBS),2026-04-01,3,3,2,2,2,2,2,2,1,";
                          const blob = new Blob([[header, sample].join("\n")], { type: "text/csv;charset=utf-8;" });
                          const url = URL.createObjectURL(blob);
                          const a = document.createElement("a");
                          a.href = url;
                          a.download = "audit-plan-template.csv";
                          a.click();
                          URL.revokeObjectURL(url);
                        }}
                        className="flex w-full rounded-lg px-2.5 py-1.5 text-left text-xs text-slate-700 hover:bg-slate-100"
                      >
                        Download Template
                      </button>
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>

        {snapshotError && (
          <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">
            {snapshotError}
          </div>
        )}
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
          <AuditPlanBoard wb={wb} activeFy={activeFy} onWorkbookUpdated={setWb} />
        ) : null}
      </div>
    </AppShell>
  );
}
