"use client";

import { useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { AppShell } from "@/components/AppShell";
import { PlanGeneratorPanel } from "@/features/audit-plan/PlanGeneratorPanel";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { globalFyToV10, saveV10Fy, v10FyToGlobal } from "@/lib/v10";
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
    const nextGlobal = v10FyToGlobal(nextFy);
    if (nextGlobal === financialYear) {
      load(nextFy, true);
    } else {
      setFinancialYear(nextGlobal);
    }
  }

  return (
    <AppShell>
      <div className="space-y-3">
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
