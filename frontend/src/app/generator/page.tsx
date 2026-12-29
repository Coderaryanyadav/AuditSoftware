"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { ModuleIntro } from "@/components/ModuleIntro";
import { PlanGeneratorPanel } from "@/features/audit-plan/PlanGeneratorPanel";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { formatFyLong, globalFyToV10, saveV10Fy, v10FyToGlobal } from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

export default function GeneratorPage() {
  const router = useRouter();
  const { financialYear, setFinancialYear } = useAuthStore();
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

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    setFinancialYear(v10FyToGlobal(nextFy));
    load(nextFy, true);
  }

  return (
    <AppShell>
      <div className="space-y-3">
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3">
          <div className="flex items-center gap-2.5">
            <h1 className="text-base font-bold tracking-tight text-slate-900">
              RBIA Plan Generator
            </h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              PostgreSQL Live
            </span>
          </div>
          <select
            value={activeFy}
            onChange={(e) => onFyChange(e.target.value)}
            className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2.5 font-mono text-xs font-semibold text-slate-800"
          >
            {(wb?.fy_options ?? ["FY 2627"]).map((fy) => (
              <option key={fy} value={fy}>{formatFyLong(fy)}</option>
            ))}
          </select>
        </div>

        <ModuleIntro
          title="RBIA Command Center"
          description="Live FY controls, configurable EH/VH cycles, quarterly workload & risk distribution."
          links={[
            { href: "/risk-assessment/universe", label: "Audit Universe" },
            { href: "/audit-plan", label: "Audit Plan" },
            { href: "/period-ledger", label: "12-Year Ledger" },
          ]}
        />

        {error && (
          <div className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">
            {error}
          </div>
        )}

        {loading && !wb ? (
          <div className="rounded-xl border border-slate-200 bg-white px-4 py-16 text-center text-xs text-slate-500">
            Loading live Generator metrics from PostgreSQL…
          </div>
        ) : wb ? (
          <PlanGeneratorPanel
            wb={wb}
            activeFy={activeFy}
            onFyChange={onFyChange}
            onNavigateView={(next) =>
              router.push(next === "ledger" ? "/period-ledger" : "/audit-plan")
            }
            onWorkbookUpdated={setWb}
          />
        ) : null}
      </div>
    </AppShell>
  );
}
