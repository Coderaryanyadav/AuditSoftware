"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import {
  getSavedV10Fy,
  ratingBadgeClass,
  saveV10Fy,
  type V10Workbook,
} from "@/lib/v10";

export default function AnnualAuditPlanPage() {
  const [activeFy, setActiveFy] = useState("FY 2728");
  const [wb, setWb] = useState<V10Workbook | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (fy: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/workbook?active_fy=${encodeURIComponent(fy)}`);
      setWb(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load Annual Audit Plan.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const initial = getSavedV10Fy();
    setActiveFy(initial);
    load(initial);
  }, [load]);

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    load(nextFy);
  }

  const plan = wb?.annual_plan;

  return (
    <AppShell>
      <div className="mb-2 border border-[#1B365D] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#1B365D] px-3 py-2 text-white">
          <div>
            <h1 className="text-xs font-bold uppercase tracking-wide">
              Annual Audit Plan (AAP) - {plan?.active_fy ?? activeFy} ({plan?.period_label ?? "Apr – Mar"})
            </h1>
            <p className="text-[10px] text-sky-100">
              Generated dynamically from Audit_Universe_RBIA &amp; Audit_Period_Ledger · Excludes &apos;Completed&apos; rows &amp; carries forward &apos;Deferred&apos; audits into Q1
            </p>
          </div>
          <div className="flex items-center gap-2 text-xs">
            <Link
              href="/period-ledger"
              className="rounded border border-white/30 bg-white/10 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-white/20"
            >
              Update Status in Ledger →
            </Link>
          </div>
        </div>
        <div className="flex flex-wrap items-center gap-3 border-t border-slate-300 bg-[#FAF5FF] px-3 py-2 text-xs">
          <label className="flex items-center gap-1.5">
            <span className="font-bold text-slate-800">Selected FY:</span>
            <select
              value={activeFy}
              onChange={(e) => onFyChange(e.target.value)}
              className="h-7 border border-amber-400 bg-[#FEF3C7] px-2 font-mono text-xs font-bold text-slate-900"
            >
              {(wb?.fy_options ?? []).map((fy) => (
                <option key={fy} value={fy}>{fy}</option>
              ))}
            </select>
          </label>
          <span className="rounded border border-purple-300 bg-white px-2.5 py-1 font-mono text-xs font-bold text-[#4A2545]">
            Total Audits Due: {plan?.total_due ?? 0}
          </span>
          <span className="font-mono text-[10px] text-slate-700">{plan?.cycle_rule_note ?? ""}</span>
        </div>
      </div>

      {error && <div className="mb-2 border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}

      {loading && !wb ? (
        <div className="border border-slate-300 bg-white p-6 text-center text-xs text-slate-500">
          Generating Annual Audit Plan…
        </div>
      ) : (
        <div className="max-h-[calc(100vh-215px)] w-full max-w-full overflow-auto border border-slate-400 bg-white">
          <table className="min-w-full border-collapse text-[11px]">
            <thead className="sticky top-0 z-10 text-left text-[10px] font-bold uppercase text-white">
              <tr>
                <th className="w-12 border border-slate-500 bg-[#4A2545] px-2 py-2 text-center">#</th>
                <th className="min-w-[165px] border border-slate-500 bg-[#4A2545] px-2.5 py-2">Audit ID<br />(AUD-YYZZ-#########)</th>
                <th className="min-w-[240px] border border-slate-500 bg-[#1B365D] px-2.5 py-2">Auditable Entity</th>
                <th className="w-24 border border-slate-500 bg-[#4A2545] px-2 py-2 text-center">Scheduled<br />Quarter</th>
                <th className="min-w-[240px] border border-slate-500 bg-[#4A2545] px-2.5 py-2">Audit Review Period Covered<br />(From Ledger - Gap-Free)</th>
                <th className="w-24 border border-slate-500 bg-[#1B365D] px-2 py-2 text-center">Audit Cycle<br />(Policy)</th>
                <th className="w-24 border border-slate-500 bg-[#1B365D] px-2 py-2 text-center">Composite<br />Risk Rating</th>
                <th className="min-w-[260px] border border-slate-500 bg-[#1B365D] px-2.5 py-2">Execution &amp; Escalation Guidance</th>
              </tr>
            </thead>
            <tbody>
              {(plan?.rows ?? []).length === 0 ? (
                <tr>
                  <td colSpan={8} className="px-4 py-8 text-center text-xs text-slate-500">
                    No audits due for {activeFy} (all due items are either completed or outside cycle offset).
                  </td>
                </tr>
              ) : (
                (plan?.rows ?? []).map((r) => {
                  const isCarried = r.review_period.startsWith("CARRIED FORWARD");
                  return (
                    <tr key={r.audit_id} className="hover:bg-slate-50/80">
                      <td className="border border-slate-300 bg-slate-50 px-2 py-1.5 text-center font-mono font-bold text-slate-700">
                        {r.aap_seq}
                      </td>
                      <td className="border border-slate-300 bg-[#FAF5FF] px-2.5 py-1.5 font-mono font-bold text-[#4A2545]">
                        {r.audit_id}
                      </td>
                      <td className="border border-slate-300 px-2.5 py-1.5 font-medium text-slate-900">
                        {r.entity_name}
                      </td>
                      <td className={`border border-slate-300 px-2 py-1.5 text-center font-mono font-bold ${isCarried ? "bg-amber-100 text-amber-900" : "bg-[#FAF5FF] text-[#4A2545]"}`}>
                        {r.scheduled_quarter}
                      </td>
                      <td className={`border border-slate-300 px-2.5 py-1.5 font-mono text-[11px] ${isCarried ? "bg-amber-50 font-bold text-amber-900" : "bg-[#FAF5FF] text-slate-800"}`}>
                        {r.review_period}
                      </td>
                      <td className="border border-slate-300 px-2 py-1.5 text-center font-mono text-slate-800">
                        {r.cycle_label}
                      </td>
                      <td className="border border-slate-300 px-2 py-1.5 text-center">
                        <span className={`inline-block rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${ratingBadgeClass(r.composite_rating)}`}>
                          {r.composite_rating}
                        </span>
                      </td>
                      <td className={`border border-slate-300 px-2.5 py-1.5 font-mono text-[10px] ${r.escalated ? "font-bold text-rose-800" : "text-slate-800"}`}>
                        {r.guidance}
                      </td>
                    </tr>
                  );
                })
              )}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
