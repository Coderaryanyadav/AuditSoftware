"use client";

import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { isReadOnlyRole } from "@/lib/rbac";
import { type V10LedgerRow, type V10Workbook } from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  onWorkbookUpdated: (nextWb: V10Workbook) => void;
}

export function PeriodLedgerPanel({ wb, activeFy, onWorkbookUpdated }: Props) {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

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
      onWorkbookUpdated(data);
      setMsg(`${row.entity_id} (${row.entity_name}) marked '${nextStatus}' in PostgreSQL. Annual Audit Plan updated.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update execution status.");
    } finally {
      setBusyId(null);
    }
  }

  const fyOptions = wb.ledger.fy_options;

  return (
    <div className="space-y-2">
      <div className="border border-[#0F4C5C] bg-[#E0F2FE] px-3 py-1.5 text-[11px] text-[#0F4C5C]">
        <strong>12-Year Ledger ({fyOptions[0]} to {fyOptions[fyOptions.length - 1]}):</strong> Mark <em>Completed</em> to exclude from the active Annual Audit Plan, or <em>Deferred</em> to carry forward an unbroken review period into the next FY (live PostgreSQL).
      </div>

      {error && <div className="border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}
      {msg && <div className="border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>}

      <div className="max-h-[calc(100vh-235px)] w-full max-w-full overflow-auto border border-slate-400 bg-white">
        <table className="min-w-max border-collapse text-[10px]">
          <thead className="sticky top-0 z-20 text-center text-[10px] font-bold text-white">
            <tr>
              <th className="sticky left-0 z-30 min-w-[148px] border border-slate-500 bg-[#0F4C5C] px-2 py-2 text-left">
                Entity ID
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
                Execution<br />Status
              </th>
            </tr>
          </thead>
          <tbody>
            {wb.ledger.rows.length === 0 ? (
              <tr>
                <td colSpan={fyOptions.length + 4} className="px-4 py-8 text-center text-xs text-slate-500">
                  No auditable entities found in PostgreSQL.
                </td>
              </tr>
            ) : (
              wb.ledger.rows.map((row) => {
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
                        {wb.status_options.map((st) => (
                          <option key={st} value={st}>{st}</option>
                        ))}
                      </select>
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
