"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { ThresholdsAndRulesPanel } from "@/components/ThresholdsAndRulesPanel";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { globalFyToV10 } from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

const TABS_STORAGE_KEY = "pramaan_configurator_tabs";

export default function ConfiguratorPage() {
  const router = useRouter();
  const { role, financialYear, setFinancialYear } = useAuthStore();
  const canEdit = role === "HIA_CAE";
  const [editTrigger, setEditTrigger] = useState(0);
  const [saveError, setSaveError] = useState<string | null>(null);
  const [activeFy, setActiveFy] = useState<string>(() => globalFyToV10(financialYear));
  const [yearTabs, setYearTabs] = useState<string[]>([globalFyToV10(financialYear)]);
  const [showAddYear, setShowAddYear] = useState(false);
  const addYearRef = useRef<HTMLDivElement>(null);
  const { wb, setWb, loading, error, load } = useV10Workbook(activeFy);

  useEffect(() => {
    fetch("/api/v1/v10/ra-state", { credentials: "include", cache: "no-store" })
      .then((r) => (r.ok ? r.json() : null))
      .then((data) => {
        if (Array.isArray(data?.configured_years) && data.configured_years.length > 0) {
          setYearTabs(data.configured_years);
          try {
            localStorage.setItem(TABS_STORAGE_KEY, JSON.stringify(data.configured_years));
          } catch {
            // ignore
          }
        }
      })
      .catch(() => {});
  }, []);

  const persistTabs = useCallback((tabs: string[]) => {
    setYearTabs(tabs);
    try {
      localStorage.setItem(TABS_STORAGE_KEY, JSON.stringify(tabs));
    } catch {
      // ignore
    }
  }, []);

  const refresh = useCallback(async (fy: string) => {
    const data = await load(fy);
    if (data) setActiveFy(data.active_fy);
  }, [load]);

  useEffect(() => {
    const target = globalFyToV10(financialYear);
    setActiveFy(target);
    setYearTabs((prev) => {
      if (prev.includes(target)) return prev;
      const next = [...prev, target];
      try {
        localStorage.setItem(TABS_STORAGE_KEY, JSON.stringify(next));
      } catch {
        // ignore
      }
      return next;
    });
    refresh(target);
  }, [financialYear, refresh]);

  useEffect(() => {
    if (!showAddYear) return;
    const onDocClick = (e: MouseEvent) => {
      if (addYearRef.current && !addYearRef.current.contains(e.target as Node)) {
        setShowAddYear(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setShowAddYear(false);
    };
    document.addEventListener("mousedown", onDocClick);
    document.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      document.removeEventListener("keydown", onKey);
    };
  }, [showAddYear]);

  const allFyOptions = wb?.fy_options ?? [
    "FY 2627", "FY 2728", "FY 2829", "FY 2930", "FY 3031", "FY 3132",
    "FY 3233", "FY 3334", "FY 3435", "FY 3536", "FY 3637", "FY 3738",
  ];
  const availableToAdd = allFyOptions.filter((fy) => !yearTabs.includes(fy));

  const handleSelectFy = (fy: string) => {
    setActiveFy(fy);
    setFinancialYear(fy);
    void refresh(fy);
  };

  const handleAddYear = async (fy: string) => {
    const next = [...yearTabs, fy];
    persistTabs(next);
    setShowAddYear(false);
    // Auto-persist the new year's methodology config to PostgreSQL so Risk Assessment & Audit Plan can use it immediately
    if (canEdit && wb) {
      setSaveError(null);
      try {
        const res = await fetch(`/api/v1/v10/methodology?active_fy=${encodeURIComponent(fy)}`, {
          method: "PUT",
          headers: { "Content-Type": "application/json" },
          credentials: "include",
          body: JSON.stringify({
            table_1a: wb.methodology.table_1a,
            table_1b: wb.methodology.table_1b,
            cutoff_low_max: wb.methodology.cutoff_low_max,
            cutoff_medium_max: wb.methodology.cutoff_medium_max,
            matrix_cells: wb.methodology.matrix_cells,
          }),
        });
        if (!res.ok) {
          const text = await res.text().catch(() => "");
          setSaveError(`Failed to initialize ${fy} methodology in PostgreSQL (${res.status}). ${text.slice(0, 120)}`);
        }
      } catch (err) {
        setSaveError(err instanceof Error ? err.message : `Failed to initialize ${fy} methodology.`);
      }
    }
    handleSelectFy(fy);
  };

  const handleCloseTab = (fy: string) => {
    const next = yearTabs.filter((t) => t !== fy);
    if (next.length === 0) return;
    persistTabs(next);
    if (activeFy === fy) {
      handleSelectFy(next[next.length - 1]);
    }
  };

  return (
    <AppShell>
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-2.5">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-base font-bold tracking-tight text-slate-900">
              Configurator
            </h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              PostgreSQL Live
            </span>
            <div className="relative flex items-center" ref={addYearRef}>
              <div className="flex items-center gap-0.5 rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                {yearTabs.map((fy) => {
                  const isActive = fy === activeFy;
                  return (
                    <div
                      key={fy}
                      className={`group flex items-center rounded-md px-2.5 py-1 text-xs font-semibold transition-colors ${isActive
                          ? "bg-white text-slate-900 shadow-sm ring-1 ring-slate-200"
                          : "text-slate-600 hover:bg-white/60 hover:text-slate-900"
                        }`}
                    >
                      <button
                        type="button"
                        onClick={() => handleSelectFy(fy)}
                        className="whitespace-nowrap"
                      >
                        {fy}
                      </button>
                      {yearTabs.length > 1 && (
                        <button
                          type="button"
                          onClick={(e) => {
                            e.stopPropagation();
                            handleCloseTab(fy);
                          }}
                          title={`Close ${fy} tab`}
                          className="ml-1.5 text-slate-400 opacity-70 hover:text-slate-700 hover:opacity-100"
                        >
                          ×
                        </button>
                      )}
                    </div>
                  );
                })}
                {availableToAdd.length > 0 && (
                  <button
                    type="button"
                    onClick={() => setShowAddYear((v) => !v)}
                    title="Add FY Configuration Tab"
                    className="flex h-6 w-6 items-center justify-center rounded-md text-sm font-bold text-emerald-600 hover:bg-white hover:text-emerald-700"
                  >
                    +
                  </button>
                )}
              </div>
              {showAddYear && availableToAdd.length > 0 && (
                <div className="absolute right-0 top-full z-40 mt-1 max-h-60 w-36 overflow-y-auto rounded-lg border border-slate-200 bg-white py-1 shadow-lg">
                  {availableToAdd.map((fy) => (
                    <button
                      key={fy}
                      type="button"
                      onClick={() => handleAddYear(fy)}
                      className="block w-full px-3 py-1.5 text-left text-xs font-medium text-slate-700 hover:bg-slate-100"
                    >
                      {fy}
                    </button>
                  ))}
                </div>
              )}
            </div>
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

        {(error || saveError) && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">
            {saveError || error}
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
