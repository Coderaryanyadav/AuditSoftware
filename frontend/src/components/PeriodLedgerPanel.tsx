"use client";

import { useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";
import {
  formatCompactDateRange,
  formatFyLong,
  type V10LedgerRow,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  editMode: boolean;
  onEditModeChange: (v: boolean) => void;
  onWorkbookUpdated: (nextWb: V10Workbook) => void;
}

function statusPillStyle(status: string): string {
  if (status === "Completed") return "border-emerald-200 bg-emerald-50 text-emerald-700";
  if (status === "In Progress") return "border-sky-200 bg-sky-50 text-sky-700";
  if (status === "Deferred") return "border-amber-200 bg-amber-50 text-amber-800";
  if (status === "Sunset") return "border-slate-300 bg-slate-100 text-slate-500";
  return "border-slate-200 bg-slate-50 text-slate-700";
}

export function PeriodLedgerPanel({ wb, activeFy, editMode, onEditModeChange, onWorkbookUpdated }: Props) {
  const { role } = useAuthStore();
  // Match backend PATCH /api/v1/v10/ledger/{id} (strictly HIA_CAE)
  const readOnly = role !== "HIA_CAE";
  const scrollRef = useRef<HTMLDivElement>(null);
  const activeColRef = useRef<HTMLTableCellElement>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [highlightId, setHighlightId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [plannedFys, setPlannedFys] = useState<Set<string>>(() => new Set(["FY 2627"]));
  const [quarterOverrides, setQuarterOverrides] = useState<Record<string, Record<string, string>>>({});

  useEffect(() => {
    let active = true;
    apiFetch<{ year_tabs: string[]; blank_years: string[] }>("/api/v1/v10/ra-state", { cache: "no-store" })
      .then((res) => {
        if (!active || !res) return;
        const tabs = Array.isArray(res.year_tabs) ? res.year_tabs : ["FY 2627"];
        const blanks = new Set(Array.isArray(res.blank_years) ? res.blank_years : []);
        setPlannedFys(new Set(tabs.filter((fy) => !blanks.has(fy))));
      })
      .catch(() => null);
    apiFetch<Record<string, Record<string, string>>>("/api/v1/v10/plan-overrides", { cache: "no-store" })
      .then((res) => {
        if (!active || !res || typeof res !== "object") return;
        setQuarterOverrides(res);
      })
      .catch(() => null);
    return () => { active = false; };
  }, [activeFy]);

  const isEntityDueInFy = (entityId: string, fy: string): boolean => {
    const u = wb.universe.find((x) => x.entity_id === entityId);
    if (!u || u.is_sunset) return false;
    const fyIdx = wb.ledger.fy_options.indexOf(fy);
    const rating = (u.composite_rating || "").toUpperCase();
    // 12m (EH/VH/H): due every year (Year 1+)
    if (rating === "EH" || rating === "VH" || rating === "H") return true;
    // 24m (M): due Year 2 (index 1), Year 4 (index 3), ...
    if (rating === "M") return fyIdx >= 1 && fyIdx % 2 === 1;
    // 36m (L): due Year 3 (index 2), Year 6 (index 5), ...
    return fyIdx >= 2 && (fyIdx + 1) % 3 === 0;
  };

  useEffect(() => {
    if (typeof window === "undefined") return;
    const ent = new URLSearchParams(window.location.search).get("entity");
    if (!ent) return;
    setHighlightId(ent);
    const el = document.getElementById(`ledger-row-${ent}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    const t = window.setTimeout(() => setHighlightId(null), 4000);
    return () => window.clearTimeout(t);
  }, [wb.ledger.rows.length]);

  async function onStatusChange(row: V10LedgerRow, nextStatus: string, targetFy: string = activeFy) {
    if (readOnly) return;
    setBusyId(row.entity_id);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/ledger/${encodeURIComponent(row.entity_id)}?active_fy=${encodeURIComponent(targetFy)}`,
        { method: "PATCH", body: JSON.stringify({ execution_status: nextStatus }) }
      );
      onWorkbookUpdated(data);
      setMsg(`${row.entity_id} updated to '${nextStatus}' for ${formatFyLong(targetFy)}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update execution status.");
    } finally {
      setBusyId(null);
    }
  }

  async function onResetToAuto(row: V10LedgerRow, targetFy: string = activeFy) {
    if (readOnly) return;
    setBusyId(row.entity_id);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/ledger/${encodeURIComponent(row.entity_id)}?active_fy=${encodeURIComponent(targetFy)}`,
        { method: "DELETE" }
      );
      onWorkbookUpdated(data);
      setMsg(`${row.entity_id} reset to automatic status for ${formatFyLong(targetFy)}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reset execution status.");
    } finally {
      setBusyId(null);
    }
  }

  function jumpToActiveFy() {
    activeColRef.current?.scrollIntoView({ behavior: "smooth", inline: "center", block: "nearest" });
  }

  const fyOptions = wb.ledger.fy_options;

  return (
    <div className="space-y-2.5">
      {/* Compact Header & Legend */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs">
        <div className="flex flex-wrap items-center gap-3">
          <span className="font-semibold text-slate-900">
            Audit Ledger ({formatFyLong(fyOptions[0])} → {formatFyLong(fyOptions[fyOptions.length - 1])})
          </span>
          <div className="flex flex-wrap items-center gap-2.5 text-[11px] font-medium text-slate-600">
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-amber-400" /> Active FY</span>
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-emerald-500" /> Completed</span>
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-sky-500" /> In Progress</span>
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-slate-400" /> Planned</span>
            <span className="inline-flex items-center gap-1"><span className="h-2 w-2 rounded-full bg-orange-500" /> Deferred / Carried</span>
          </div>
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-1.5 text-xs text-red-800">{error}</div>}
      {msg && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-1.5 text-xs text-emerald-800">{msg}</div>}

      {/* Compact 2-Line Ledger with True Sticky Left & Right */}
      <div
        ref={scrollRef}
        className="max-h-[calc(100vh-245px)] w-full max-w-full overflow-auto rounded-xl border border-slate-200 bg-white"
      >
        <table className="min-w-max border-collapse text-xs">
          <thead className="sticky top-0 z-20 bg-[#F8FAFC] text-[11px] font-semibold text-slate-600">
            <tr className="border-b border-slate-200">
              <th className="w-10 border-r border-slate-200 bg-[#F8FAFC] px-2 py-2.5 text-center font-mono text-slate-400">
                #
              </th>
              <th className="sticky left-0 z-30 min-w-[245px] border-r border-slate-200 bg-[#F8FAFC] px-4 py-2.5 text-left shadow-[2px_0_6px_-2px_rgba(15,23,42,0.06)]">
                Entity &amp; ID
              </th>
              {fyOptions.map((fy) => {
                const isActive = fy === activeFy;
                return (
                  <th
                    key={fy}
                    ref={isActive ? activeColRef : undefined}
                    className={`min-w-[122px] border-r border-slate-200 px-2 py-2.5 text-center font-mono whitespace-nowrap ${
                      isActive ? "border-t-2 border-t-amber-500 bg-amber-50/70 text-amber-900" : "text-slate-600"
                    }`}
                  >
                    {formatFyLong(fy)}
                  </th>
                );
              })}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {wb.ledger.rows.length === 0 ? (
              <tr>
                <td colSpan={fyOptions.length + 3} className="px-4 py-12 text-center text-xs text-slate-500">
                  No auditable entities found in PostgreSQL.
                </td>
              </tr>
            ) : (
              wb.ledger.rows.map((row, rowIdx) => {
                const isBusy = busyId === row.entity_id;
                return (
                  <tr
                    key={row.entity_id}
                    id={`ledger-row-${row.entity_id}`}
                    className={`group transition-colors hover:bg-slate-50 ${isBusy ? "opacity-60" : ""} ${
                      highlightId === row.entity_id ? "bg-amber-50/70 ring-2 ring-inset ring-amber-400" : ""
                    }`}
                  >
                    <td className="w-10 border-r border-slate-200 bg-white px-2 py-2.5 text-center font-mono text-[11px] text-slate-400 group-hover:bg-slate-50">
                      {rowIdx + 1}
                    </td>
                    <td className="sticky left-0 z-10 border-r border-slate-200 bg-white px-4 py-2.5 shadow-[2px_0_6px_-2px_rgba(15,23,42,0.04)] group-hover:bg-slate-50">
                      <div className="truncate text-[13px] font-medium text-slate-900">{row.entity_name}</div>
                      <div className="mt-0.5 font-mono text-[11px] text-slate-500">{row.entity_id}</div>
                    </td>
                    {fyOptions.map((fy) => {
                      const val = row.cells[fy] ?? "—";
                      const isActive = fy === activeFy;
                      const cellStatus = row.cell_statuses?.[fy] ?? (isActive ? row.execution_status : "Planned");
                      const isCompleted = val.startsWith("Completed") || cellStatus === "Completed";
                      const isCarried = val.startsWith("CARRIED FORWARD");
                      const isInProgress = !isCompleted && !isCarried && cellStatus === "In Progress";
                      const isDeferred = !isCompleted && !isCarried && cellStatus === "Deferred";
                      const isAutoPlanned = plannedFys.has(fy) && isEntityDueInFy(row.entity_id, fy);
                      const hasRealPlanData = isCompleted || isCarried || isInProgress || isDeferred || cellStatus === "Sunset" || isAutoPlanned;
                      const cellClass = isCompleted
                        ? "border-emerald-200/80 bg-emerald-50/80 text-emerald-800"
                        : isCarried || isDeferred
                          ? "border-amber-200 bg-amber-50 text-amber-900"
                          : isInProgress
                            ? "border-sky-200 bg-sky-50 text-sky-800"
                            : "border-slate-200/80 bg-slate-50/70 text-slate-700";
                      const label = isCompleted
                        ? "✓ Completed"
                        : isCarried
                          ? "↻ Carried Fwd"
                          : isDeferred
                            ? "⏸ Deferred"
                            : isInProgress
                              ? "◐ In Progress"
                              : "● Planned";
                      return (
                        <td
                          key={fy}
                          className={`border-r border-slate-100 px-2 py-2 text-center ${
                            isActive ? "bg-amber-50/40" : ""
                          }`}
                        >
                          {!hasRealPlanData ? (
                            cellStatus === "Sunset" ? (
                              <span className="inline-block rounded-full border border-slate-200 bg-slate-100 px-2 py-0.5 text-[11px] font-medium text-slate-400">
                                Sunset
                              </span>
                            ) : editMode && !readOnly ? (
                              <select
                                aria-label={`Set status for ${row.entity_id} ${fy}`}
                                value=""
                                onChange={(e) => {
                                  if (e.target.value) onStatusChange(row, e.target.value, fy);
                                }}
                                className="h-7 w-[108px] rounded-md border border-dashed border-slate-200 bg-slate-50/40 px-1.5 text-[11px] text-slate-400 hover:border-slate-300 hover:bg-white hover:text-slate-600 focus:outline-none"
                              >
                                <option value="">+ Add…</option>
                                {wb.status_options.map((st) => (
                                  <option key={st} value={st}>{st}</option>
                                ))}
                              </select>
                            ) : (
                              <span className="text-slate-300">—</span>
                            )
                          ) : editMode && !readOnly ? (
                            <div className="mx-auto inline-flex flex-col items-center gap-1">
                              <select
                                aria-label={`Update status for ${row.entity_id} ${fy}`}
                                value={isCompleted ? "Completed" : isDeferred ? "Deferred" : isInProgress ? "In Progress" : "Planned"}
                                onChange={(e) => {
                                  if (e.target.value === "__RESET__") {
                                    onResetToAuto(row, fy);
                                  } else {
                                    onStatusChange(row, e.target.value, fy);
                                  }
                                }}
                                className={`h-6 w-[108px] rounded border px-1 text-[11px] font-semibold focus:outline-none ${cellClass}`}
                              >
                                {wb.status_options.map((st) => (
                                  <option key={st} value={st}>{st}</option>
                                ))}
                                <option value="__RESET__">↺ Reset to Auto</option>
                              </select>
                              <span className="font-mono text-[10px] tabular-nums text-slate-500 whitespace-nowrap">
                                {formatCompactDateRange(val)}
                              </span>
                            </div>
                          ) : (
                            <div
                              className={`mx-auto inline-flex flex-col items-center rounded-md border px-2 py-1 ${cellClass}`}
                            >
                              <span className="text-[11px] font-semibold leading-tight whitespace-nowrap">
                                {label}
                              </span>
                              <span className="mt-0.5 font-mono text-[10px] tabular-nums opacity-80 whitespace-nowrap">
                                {(() => {
                                  const u = wb.universe.find((x) => x.entity_id === row.entity_id);
                                  const suggestedQ = u
                                    ? (u.composite_rating === "EH" || u.composite_rating === "VH"
                                        ? "Q1"
                                        : u.composite_rating === "H"
                                          ? "Q2"
                                          : u.composite_rating === "M"
                                            ? "Q3"
                                            : "Q4")
                                    : "Q1";
                                  const q = quarterOverrides[fy]?.[row.entity_id] || suggestedQ;
                                  const digits = fy.replace(/[^0-9]/g, "");
                                  const fyStart = digits.length === 4 ? 2000 + Number(digits.slice(0, 2)) : 2026;
                                  const startMonth = q === "Q1" ? 4 : q === "Q2" ? 7 : q === "Q3" ? 10 : 1;
                                  const startYear = q === "Q4" ? fyStart + 1 : fyStart;
                                  const auditStart = new Date(Date.UTC(startYear, startMonth - 1, 1));
                                  const revEnd = new Date(auditStart.getTime() - 86400000);
                                  const revStart = new Date(Date.UTC(revEnd.getUTCFullYear() - 1, revEnd.getUTCMonth(), revEnd.getUTCDate() + 1));
                                  const fmt = (d: Date) =>
                                    d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" }).replace(/ /g, "-");
                                  const rawCell = row.cells[fy] ?? "";
                                  const startPart = rawCell.includes(" to ") ? rawCell.split(" to ")[0].trim() : fmt(revStart);
                                  return `${startPart} to ${fmt(revEnd)}`;
                                })()}
                              </span>
                            </div>
                          )}
                        </td>
                      );
                    })}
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
