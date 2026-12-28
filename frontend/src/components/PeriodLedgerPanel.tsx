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

function statusPillStyle(status: string): string {
  if (status === "Completed") return "border-emerald-200 bg-emerald-50 text-emerald-800";
  if (status === "In Progress") return "border-sky-200 bg-sky-50 text-sky-800";
  if (status === "Deferred") return "border-amber-200 bg-amber-50 text-amber-800";
  return "border-slate-200 bg-slate-100 text-slate-700";
}

function statusSelectStyle(status: string): string {
  if (status === "Completed") return "border-emerald-300 bg-emerald-50 text-emerald-900";
  if (status === "In Progress") return "border-sky-300 bg-sky-50 text-sky-900";
  if (status === "Deferred") return "border-amber-300 bg-amber-50 text-amber-900";
  return "border-slate-300 bg-white text-slate-800";
}

export function PeriodLedgerPanel({ wb, activeFy, onWorkbookUpdated }: Props) {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);
  const [editMode, setEditMode] = useState(false);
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
      setMsg(`${row.entity_id} (${row.entity_name}) marked '${nextStatus}' for ${activeFy}. Annual Audit Plan updated.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update execution status.");
    } finally {
      setBusyId(null);
    }
  }

  const fyOptions = wb.ledger.fy_options;

  return (
    <div className="space-y-3">
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 text-[11px] text-slate-600 shadow-sm">
        <span>
          <strong className="text-[#0F4C5C]">12-Year Ledger ({fyOptions[0]} – {fyOptions[fyOptions.length - 1]}):</strong>{" "}
          {editMode
            ? `Edit Mode — update ${activeFy} statuses (live PostgreSQL).`
            : "Read-only schedule with pinned status column on the right."}
        </span>
        <div className="flex flex-wrap items-center gap-3">
          <div className="flex flex-wrap items-center gap-2 text-[10px] font-semibold">
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-amber-400" /> Active FY</span>
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-emerald-500" /> Completed</span>
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-orange-500" /> Carried Forward</span>
          </div>
          {!readOnly && (
            <button
              type="button"
              onClick={() => setEditMode((v) => !v)}
              className={`h-7 rounded-md px-3 text-[11px] font-semibold transition-colors ${
                editMode
                  ? "bg-[#0F2540] text-white hover:bg-[#1B365D]"
                  : "border border-slate-300 bg-white text-slate-800 hover:bg-slate-50"
              }`}
            >
              {editMode ? "Done Editing" : "Edit Status"}
            </button>
          )}
        </div>
      </div>

      {error && <div className="rounded-md border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}
      {msg && <div className="rounded-md border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>}

      <div className="max-h-[calc(100vh-250px)] w-full max-w-full overflow-auto rounded-lg border border-slate-200 bg-white shadow-sm">
        <table className="min-w-max border-collapse text-[11px]">
          <thead className="sticky top-0 z-20 text-center text-[10px] font-bold uppercase tracking-wider text-white">
            <tr>
              <th className="sticky left-0 z-30 min-w-[152px] border-r border-white/15 bg-[#0F4C5C] px-3 py-2.5 text-left">
                Entity ID
              </th>
              <th className="sticky left-[152px] z-30 min-w-[220px] border-r border-slate-300 bg-[#0F4C5C] px-3 py-2.5 text-left shadow-[2px_0_4px_-2px_rgba(0,0,0,0.2)]">
                Auditable Entity
              </th>
              <th className="min-w-[84px] border-r border-white/10 bg-[#1B365D] px-2 py-2.5">
                Cycle
              </th>
              {fyOptions.map((fy) => (
                <th
                  key={fy}
                  className={`min-w-[162px] border-r border-white/10 px-2.5 py-2.5 ${fy === activeFy ? "bg-amber-600 text-white" : "bg-[#1B365D]"}`}
                >
                  {fy}
                </th>
              ))}
              <th className="sticky right-0 z-30 min-w-[144px] border-l border-slate-300 bg-[#1B365D] px-3 py-2.5 shadow-[-2px_0_4px_-2px_rgba(0,0,0,0.2)]">
                {activeFy} Status
              </th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {wb.ledger.rows.length === 0 ? (
              <tr>
                <td colSpan={fyOptions.length + 4} className="px-4 py-10 text-center text-xs text-slate-500">
                  No auditable entities found in PostgreSQL.
                </td>
              </tr>
            ) : (
              wb.ledger.rows.map((row) => {
                const isBusy = busyId === row.entity_id;
                return (
                  <tr key={row.entity_id} className={`transition-colors odd:bg-white even:bg-slate-50/40 hover:bg-sky-50/40 ${isBusy ? "opacity-60" : ""}`}>
                    <td className="sticky left-0 z-10 border-r border-slate-200 bg-slate-50 px-3 py-2 font-mono text-[10px] font-bold text-[#0F4C5C]">
                      {row.entity_id}
                    </td>
                    <td className="sticky left-[152px] z-10 border-r border-slate-200 bg-white px-3 py-2 font-medium text-slate-900 shadow-[2px_0_4px_-2px_rgba(15,23,42,0.08)]">
                      {row.entity_name}
                    </td>
                    <td className="border-r border-slate-100 px-2 py-2 text-center font-mono text-[10px] font-semibold text-slate-600">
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
                          className={`border-r border-slate-100 px-2.5 py-2 text-center font-mono text-[10px] ${
                            isCompleted
                              ? "bg-emerald-50 font-semibold text-emerald-900"
                              : isCarried
                                ? "bg-amber-100/80 font-semibold text-amber-900"
                                : isActive && val !== "—"
                                  ? "bg-amber-50/70 font-semibold text-slate-900"
                                  : val === "—"
                                    ? "text-slate-300"
                                    : "text-slate-600"
                          }`}
                        >
                          {val}
                        </td>
                      );
                    })}
                    <td className="sticky right-0 z-10 border-l border-slate-200 bg-white px-2 py-1.5 text-center shadow-[-2px_0_4px_-2px_rgba(15,23,42,0.08)]">
                      {editMode ? (
                        <select
                          value={row.execution_status}
                          onChange={(e) => onStatusChange(row, e.target.value)}
                          className={`h-7 w-full rounded-md border px-1.5 text-[11px] font-semibold focus:outline-none ${statusSelectStyle(row.execution_status)}`}
                        >
                          {wb.status_options.map((st) => (
                            <option key={st} value={st}>{st}</option>
                          ))}
                        </select>
                      ) : (
                        <span className={`inline-block rounded-full border px-2.5 py-0.5 text-[10px] font-semibold ${statusPillStyle(row.execution_status)}`}>
                          {row.execution_status}
                        </span>
                      )}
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
