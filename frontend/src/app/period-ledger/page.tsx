"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import { isReadOnlyRole } from "@/lib/rbac";
import {
  getSavedV10Fy,
  saveV10Fy,
  type V10LedgerRow,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

export default function PeriodLedgerPage() {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);
  const [activeFy, setActiveFy] = useState("FY 2728");
  const [wb, setWb] = useState<V10Workbook | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (fy: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/workbook?active_fy=${encodeURIComponent(fy)}`);
      setWb(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load 12-Year Period Ledger.");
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

  async function onStatusChange(row: V10LedgerRow, nextStatus: string) {
    if (readOnly) return;
    setBusyId(row.entity_id);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/ledger/${encodeURIComponent(row.entity_id)}?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "PATCH", body: JSON.stringify({ execution_status: nextStatus }) }
      );
      setWb(data);
      setMsg(`${row.entity_id} (${row.entity_name}) marked '${nextStatus}' for ${activeFy}. Annual Audit Plan updated.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update execution status.");
    } finally {
      setBusyId(null);
    }
  }

  const fyOptions = wb?.ledger.fy_options ?? [];

  return (
    <AppShell>
      <div className="mb-2 border border-[#0F4C5C] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#0F4C5C] px-3 py-2 text-white">
          <div>
            <h1 className="text-xs font-bold uppercase tracking-wide">
              12-Year Audit Period Ledger &amp; Execution Tracker (Keyed by Entity ID: FY 2627 to FY 3738)
            </h1>
            <p className="text-[10px] text-cyan-100">
              Audit_Period_Ledger · Mark &apos;Completed&apos; to exclude from Active FY AAP, or &apos;Deferred&apos; to carry forward an unbroken review period into next FY.
            </p>
          </div>
          <label className="flex items-center gap-1.5 rounded bg-white/10 px-2 py-1 text-[11px]">
            <span className="font-semibold text-amber-200">Active FY:</span>
            <select
              value={activeFy}
              onChange={(e) => onFyChange(e.target.value)}
              className="h-6 rounded border border-amber-300 bg-[#FEF3C7] px-1.5 font-mono text-[11px] font-bold text-slate-900"
            >
              {fyOptions.map((fy) => (
                <option key={fy} value={fy}>{fy}</option>
              ))}
            </select>
          </label>
        </div>
      </div>

      {error && <div className="mb-2 border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}
      {msg && <div className="mb-2 border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>}

      {loading && !wb ? (
        <div className="border border-slate-300 bg-white p-6 text-center text-xs text-slate-500">
          Loading 12-Year Audit Period Ledger…
        </div>
      ) : (
        <div className="max-h-[calc(100vh-200px)] w-full max-w-full overflow-auto border border-slate-400 bg-white">
          <table className="min-w-max border-collapse text-[10px]">
            <thead className="sticky top-0 z-20 text-center text-[10px] font-bold text-white">
              <tr>
                <th className="sticky left-0 z-30 min-w-[148px] border border-slate-500 bg-[#0F4C5C] px-2 py-2 text-left">
                  Entity ID<br />(Primary Lookup Key)
                </th>
                <th className="min-w-[215px] border border-slate-500 bg-[#0F4C5C] px-2 py-2 text-left">
                  Auditable Entity
                </th>
                <th className="min-w-[78px] border border-slate-500 bg-[#0F4C5C] px-1.5 py-2">
                  Cycle &amp;<br />Quarter
                </th>
                {fyOptions.map((fy) => (
                  <th
                    key={fy}
                    className={`min-w-[155px] border border-slate-500 px-2 py-2 ${fy === activeFy ? "bg-amber-600 text-white" : "bg-[#1B365D]"}`}
                  >
                    {fy}
                  </th>
                ))}
                <th className="min-w-[130px] border border-slate-500 bg-[#4A2545] px-2 py-2">
                  Active FY Execution<br />Status (Dropdown)
                </th>
              </tr>
            </thead>
            <tbody>
              {(wb?.ledger.rows ?? []).map((row) => {
                const isBusy = busyId === row.entity_id;
                return (
                  <tr key={row.entity_id} className={`hover:bg-slate-50/70 ${isBusy ? "opacity-60" : ""}`}>
                    <td className="sticky left-0 z-10 border border-slate-300 bg-[#E0F2FE] px-2 py-1 font-mono font-bold text-[#0F4C5C]">
                      {row.entity_id}
                    </td>
                    <td className="border border-slate-300 bg-[#E0F2FE] px-2 py-1 font-medium text-slate-900">
                      {row.entity_name}
                    </td>
                    <td className="border border-slate-300 bg-[#E0F2FE] px-1.5 py-1 text-center font-mono font-semibold text-slate-800">
                      {row.cycle_qtr}
                    </td>
                    {fyOptions.map((fy) => {
                      const val = row.cells[fy] ?? "—";
                      const isActive = fy === activeFy;
                      const isCompleted = val.startsWith("Completed");
                      const isCarried = val.startsWith("CARRIED FORWARD");
                      return (
                        <td
                          key={fy}
                          className={`border border-slate-300 px-2 py-1 text-center font-mono ${
                            isCompleted
                              ? "bg-emerald-50 font-semibold text-emerald-900"
                              : isCarried
                                ? "bg-amber-100 font-bold text-amber-900"
                                : isActive && val !== "—"
                                  ? "bg-[#FEF3C7]/60 font-semibold text-slate-900"
                                  : val === "—"
                                    ? "text-slate-400"
                                    : "text-slate-700"
                          }`}
                        >
                          {val}
                        </td>
                      );
                    })}
                    <td className="border border-slate-300 bg-[#FFFBEB] px-1.5 py-0.5 text-center">
                      <select
                        disabled={readOnly}
                        value={row.execution_status}
                        onChange={(e) => onStatusChange(row, e.target.value)}
                        className="h-6 w-full border border-slate-300 bg-white px-1 font-mono text-[10px] font-semibold disabled:opacity-70"
                      >
                        {(wb?.status_options ?? ["Planned", "In Progress", "Completed", "Deferred"]).map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
