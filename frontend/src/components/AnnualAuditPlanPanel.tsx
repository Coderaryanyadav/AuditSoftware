"use client";

import { useMemo, useState } from "react";
import { ratingBadgeClass, type V10Workbook } from "@/lib/v10";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  onOpenLedger: () => void;
}

function csvCell(val: string | number): string {
  let s = String(val ?? "");
  if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return `"${s.replaceAll('"', '""')}"`;
}

function statusPillClass(status: string): string {
  if (status === "Completed") return "bg-emerald-100 text-emerald-800 border-emerald-200";
  if (status === "In Progress") return "bg-sky-100 text-sky-800 border-sky-200";
  if (status === "Deferred") return "bg-amber-100 text-amber-800 border-amber-200";
  return "bg-slate-100 text-slate-700 border-slate-200";
}

export function AnnualAuditPlanPanel({ wb, activeFy, onOpenLedger }: Props) {
  const plan = wb.annual_plan;
  const [qtrFilter, setQtrFilter] = useState<string>("ALL");

  const qtrCounts = useMemo(() => {
    const map: Record<string, number> = { ALL: plan.rows.length };
    for (const q of wb.quarter_options) map[q] = 0;
    for (const r of plan.rows) {
      map[r.scheduled_quarter] = (map[r.scheduled_quarter] ?? 0) + 1;
    }
    return map;
  }, [plan.rows, wb.quarter_options]);

  const filtered = useMemo(
    () => (qtrFilter === "ALL" ? plan.rows : plan.rows.filter((r) => r.scheduled_quarter === qtrFilter)),
    [plan.rows, qtrFilter]
  );

  function exportCsv() {
    const headers = [
      "Seq",
      "Audit ID",
      "Entity ID",
      "Auditable Entity",
      "Scheduled Quarter",
      "Review Period",
      "Cycle",
      "Rating",
      "Status",
      "Guidance",
    ];
    const lines = [
      headers.map(csvCell).join(","),
      ...filtered.map((r) =>
        [
          r.aap_seq,
          r.audit_id,
          r.entity_id,
          r.entity_name,
          r.scheduled_quarter,
          r.review_period,
          r.cycle_label,
          r.composite_rating,
          r.execution_status,
          r.guidance,
        ]
          .map(csvCell)
          .join(",")
      ),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `Annual_Audit_Plan_${activeFy.replace(/\s+/g, "_")}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <div className="space-y-3">
      {/* Clean Filter & Export Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2.5 shadow-sm">
        <div className="flex flex-wrap items-center gap-1.5">
          <span className="mr-1 text-[11px] font-semibold uppercase tracking-wide text-slate-500">Quarter:</span>
          {["ALL", ...wb.quarter_options].map((q) => {
            const active = qtrFilter === q;
            return (
              <button
                key={q}
                type="button"
                onClick={() => setQtrFilter(q)}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold transition-colors ${
                  active
                    ? "border-[#1B365D] bg-[#1B365D] text-white"
                    : "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100"
                }`}
              >
                <span>{q === "ALL" ? "All" : q}</span>
                <span className={`rounded-full px-1.5 text-[10px] tabular-nums ${active ? "bg-white/20 text-white" : "bg-slate-200/80 text-slate-600"}`}>
                  {qtrCounts[q] ?? 0}
                </span>
              </button>
            );
          })}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={exportCsv}
            disabled={filtered.length === 0}
            className="inline-flex h-8 items-center gap-1.5 rounded-md border border-slate-300 bg-white px-3 text-[11px] font-semibold text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Export CSV
          </button>
          <button
            type="button"
            onClick={onOpenLedger}
            className="inline-flex h-8 items-center rounded-md bg-[#0F4C5C] px-3 text-[11px] font-semibold text-white hover:opacity-90"
          >
            Open 12-Year Ledger →
          </button>
        </div>
      </div>

      {/* Subtle Cycle Rule Note */}
      <div className="rounded-md border border-slate-200 bg-slate-50 px-3.5 py-1.5 text-[11px] text-slate-600">
        {plan.cycle_rule_note}
      </div>

      {/* Executive Table */}
      <div className="max-h-[calc(100vh-260px)] w-full max-w-full overflow-auto rounded-lg border border-slate-200 bg-white shadow-sm">
        <table className="min-w-full border-collapse text-[12px]">
          <thead className="sticky top-0 z-10 text-left text-[10px] font-bold uppercase tracking-wider text-white">
            <tr>
              <th className="w-12 bg-[#1B365D] px-3 py-2.5 text-center">#</th>
              <th className="min-w-[165px] bg-[#1B365D] px-3 py-2.5">Audit ID</th>
              <th className="min-w-[230px] bg-[#1B365D] px-3 py-2.5">Auditable Entity</th>
              <th className="w-20 bg-[#1B365D] px-2 py-2.5 text-center">Qtr</th>
              <th className="min-w-[210px] bg-[#1B365D] px-3 py-2.5">Review Period (Gap-Free)</th>
              <th className="w-24 bg-[#1B365D] px-2 py-2.5 text-center">Cycle</th>
              <th className="w-20 bg-[#1B365D] px-2 py-2.5 text-center">Rating</th>
              <th className="w-28 bg-[#1B365D] px-2 py-2.5 text-center">Status</th>
              <th className="min-w-[250px] bg-[#1B365D] px-3 py-2.5">Execution &amp; Escalation Guidance</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-4 py-10 text-center text-xs text-slate-500">
                  No audits scheduled for {activeFy}{qtrFilter !== "ALL" ? ` in ${qtrFilter}` : ""}.
                </td>
              </tr>
            ) : (
              filtered.map((r) => {
                const isCarried = r.review_period.startsWith("CARRIED FORWARD");
                return (
                  <tr key={`${r.entity_id}-${r.aap_seq}`} className="transition-colors odd:bg-white even:bg-slate-50/40 hover:bg-sky-50/40">
                    <td className="px-3 py-2.5 text-center font-mono text-[11px] font-semibold text-slate-500 tabular-nums">
                      {r.aap_seq}
                    </td>
                    <td className="px-3 py-2.5 font-mono text-[11px] font-semibold text-[#1B365D]">
                      {r.audit_id}
                    </td>
                    <td className="px-3 py-2.5 font-medium text-slate-900">
                      {r.entity_name}
                    </td>
                    <td className="px-2 py-2.5 text-center">
                      <span className={`inline-block rounded-full px-2 py-0.5 font-mono text-[10px] font-bold ${isCarried ? "bg-amber-100 text-amber-900" : "bg-slate-100 text-slate-700"}`}>
                        {r.scheduled_quarter}
                      </span>
                    </td>
                    <td className={`px-3 py-2.5 font-mono text-[11px] ${isCarried ? "font-semibold text-amber-900" : "text-slate-700"}`}>
                      {r.review_period}
                    </td>
                    <td className="px-2 py-2.5 text-center font-mono text-[11px] text-slate-700 tabular-nums">
                      {r.cycle_label}
                    </td>
                    <td className="px-2 py-2.5 text-center">
                      <span className={`inline-block rounded px-2 py-0.5 font-mono text-[10px] font-bold ${ratingBadgeClass(r.composite_rating)}`}>
                        {r.composite_rating}
                      </span>
                    </td>
                    <td className="px-2 py-2.5 text-center">
                      <span className={`inline-block rounded-full border px-2 py-0.5 text-[10px] font-semibold ${statusPillClass(r.execution_status)}`}>
                        {r.execution_status}
                      </span>
                    </td>
                    <td className={`px-3 py-2.5 text-[11px] ${r.escalated ? "font-semibold text-rose-700" : "text-slate-600"}`}>
                      {r.guidance}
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
