"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { RiskRatingBadge } from "@/components/universe/UniversePrimitives";
import { formatCleanDateRange, type V10Workbook } from "@/lib/v10";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  ratingFilter: string;
  onRatingFilterChange: (rating: string) => void;
  onOpenLedger: () => void;
}

function csvCell(val: string | number): string {
  let s = String(val ?? "");
  if (/^[=+\-@\t\r]/.test(s)) s = `'${s}`;
  return `"${s.replaceAll('"', '""')}"`;
}

function statusDot(status: string): string {
  if (status === "Completed") return "bg-emerald-500";
  if (status === "In Progress") return "bg-sky-500";
  if (status === "Deferred") return "bg-amber-500";
  return "bg-slate-400";
}

function formatSampling(raw: string): string {
  return raw.replaceAll(" | ", " · ").replace("Base Man-Days", "Man-Days").replace("1.50x", "1.50×").replace("1.25x", "1.25×").replace("1.00x", "1.00×").replace("0.85x", "0.85×").replace("0.70x", "0.70×");
}

export function AnnualAuditPlanPanel({
  wb,
  activeFy,
  ratingFilter,
  onRatingFilterChange,
  onOpenLedger,
}: Props) {
  const plan = wb.annual_plan;
  const [qtrFilter, setQtrFilter] = useState<string>("ALL");
  const [showRule, setShowRule] = useState(false);

  const qtrCounts = useMemo(() => {
    const map: Record<string, number> = { ALL: plan.rows.length };
    for (const q of wb.quarter_options) map[q] = 0;
    for (const r of plan.rows) map[r.scheduled_quarter] = (map[r.scheduled_quarter] ?? 0) + 1;
    return map;
  }, [plan.rows, wb.quarter_options]);

  const filtered = useMemo(
    () =>
      plan.rows.filter((r) => {
        if (qtrFilter !== "ALL" && r.scheduled_quarter !== qtrFilter) return false;
        if (ratingFilter !== "ALL" && r.composite_rating !== ratingFilter) return false;
        return true;
      }),
    [plan.rows, qtrFilter, ratingFilter]
  );

  function exportCsv() {
    const headers = ["Seq", "Plan/Audit ID", "Entity ID", "Auditable Entity", "Quarter", "Review Period", "Cycle", "Rating", "Status", "Guidance"];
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
          `${r.cycle_months}m`,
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
    <div className="space-y-2.5">
      {/* Compact Filter & Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex flex-wrap overflow-hidden rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-medium">
            {["ALL", ...wb.quarter_options].map((q) => {
              const active = qtrFilter === q;
              return (
                <button
                  key={q}
                  type="button"
                  onClick={() => setQtrFilter(q)}
                  className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 transition-colors ${
                    active ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
                  }`}
                >
                  <span>{q === "ALL" ? "All" : q}</span>
                  <span className="font-mono text-[10px] tabular-nums text-slate-500">{qtrCounts[q] ?? 0}</span>
                </button>
              );
            })}
          </div>
          {ratingFilter !== "ALL" && (
            <button
              type="button"
              onClick={() => onRatingFilterChange("ALL")}
              className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100"
            >
              <span>Rating: {ratingFilter}</span>
              <span className="text-slate-400">×</span>
            </button>
          )}
          <div className="relative">
            <button
              type="button"
              onClick={() => setShowRule((v) => !v)}
              className="inline-flex h-7 items-center gap-1 rounded-md border border-slate-200 bg-white px-2 text-[11px] font-medium text-slate-600 hover:bg-slate-50"
            >
              <span className="inline-flex h-4 w-4 items-center justify-center rounded-full bg-slate-100 font-mono text-[10px] font-bold">?</span>
              Cycle Rule
            </button>
            {showRule && (
              <div className="absolute left-0 top-8 z-30 w-80 rounded-lg border border-slate-200 bg-white p-3 text-[11.5px] leading-relaxed text-slate-600 shadow-lg">
                <div className="mb-1 font-semibold text-slate-900">6-Year Repeating Audit Cycle</div>
                <p>Yr 1: 12m · Yr 2: 12m+24m · Yr 3: 12m+36m · Yr 4: 12m+24m · Yr 5: 12m · Yr 6: 12m+24m+36m. Skips Completed rows and carries forward Deferred audits into Q1.</p>
              </div>
            )}
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={exportCsv}
            disabled={filtered.length === 0}
            className="h-8 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50 disabled:opacity-40"
          >
            Export CSV
          </button>
          <button
            type="button"
            onClick={onOpenLedger}
            className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-medium text-white hover:bg-slate-800"
          >
            Open 12-Year Ledger →
          </button>
        </div>
      </div>

      {/* Institutional Plan Table */}
      <div className="max-h-[calc(100vh-240px)] w-full max-w-full overflow-auto rounded-xl border border-slate-200 bg-white">
        <table className="min-w-full border-collapse text-xs">
          <thead className="sticky top-0 z-10 border-b border-slate-200 bg-[#F8FAFC] text-left text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            <tr>
              <th className="w-11 px-3 py-2.5 text-center">#</th>
              <th className="min-w-[260px] px-3.5 py-2.5">Audit ID &amp; Entity</th>
              <th className="w-16 px-2 py-2.5 text-center">Qtr</th>
              <th className="min-w-[195px] px-3.5 py-2.5">Review Period</th>
              <th className="w-16 px-2 py-2.5 text-center">Cycle</th>
              <th className="w-20 px-2 py-2.5 text-center">Rating</th>
              <th className="w-28 px-2.5 py-2.5">Status</th>
              <th className="min-w-[230px] px-3.5 py-2.5">Execution Guidance</th>
              <th className="w-24 px-3 py-2.5 text-right">Action</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-4 py-12 text-center text-xs text-slate-500">
                  No audits scheduled matching the active filters.
                </td>
              </tr>
            ) : (
              filtered.map((r) => {
                const isCarried = r.review_period.startsWith("CARRIED FORWARD");
                const isRealAudit = r.audit_id.startsWith("AUD-");
                const baseGuidance = formatSampling(r.guidance.replace(/\s*\[CELL [A-I] URGENCY\]/g, ""));
                const urgentTag = /\[CELL ([A-I]) URGENCY\]/.exec(r.guidance);
                return (
                  <tr key={`${r.entity_id}-${r.aap_seq}`} className="transition-colors hover:bg-slate-50">
                    <td className="px-3 py-3 text-center font-mono text-[11px] font-medium tabular-nums text-slate-500">
                      {r.aap_seq}
                    </td>
                    <td className="px-3.5 py-3">
                      <div className="text-[13px] font-medium text-slate-900">{r.entity_name}</div>
                      <div className="mt-0.5 font-mono text-[11px] text-slate-500">{r.audit_id}</div>
                    </td>
                    <td className="px-2 py-3 text-center">
                      <span className={`inline-block rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold ${isCarried ? "bg-amber-50 text-amber-800 border border-amber-200" : "bg-slate-100 text-slate-700"}`}>
                        {r.scheduled_quarter}
                      </span>
                    </td>
                    <td className="px-3.5 py-3 font-mono text-[11.5px] whitespace-nowrap text-slate-700">
                      {isCarried && (
                        <span className="mr-1.5 rounded bg-amber-50 px-1.5 py-0.5 font-sans text-[10px] font-semibold text-amber-800 border border-amber-200">
                          ↻ Carried
                        </span>
                      )}
                      {formatCleanDateRange(r.review_period)}
                    </td>
                    <td className="px-2 py-3 text-center font-mono text-[11.5px] tabular-nums text-slate-600">
                      {r.cycle_months}m
                    </td>
                    <td className="px-2 py-3 text-center">
                      <RiskRatingBadge code={r.composite_rating} />
                    </td>
                    <td className="px-2.5 py-3">
                      <span className="inline-flex items-center gap-1.5 text-[11.5px] font-medium text-slate-700 whitespace-nowrap">
                        <span className={`h-1.5 w-1.5 rounded-full ${statusDot(r.execution_status)}`} />
                        {r.execution_status}
                      </span>
                    </td>
                    <td className="px-3.5 py-3">
                      <div className="text-[11.5px] font-medium text-slate-800">{baseGuidance}</div>
                      {urgentTag && (
                        <span className="mt-1 inline-flex items-center rounded-full border border-red-200 bg-red-50 px-2 py-0.5 text-[10px] font-semibold text-red-700">
                          Cell {urgentTag[1]} Escalation
                        </span>
                      )}
                    </td>
                    <td className="px-3 py-3 text-right">
                      <Link
                        href="/audits"
                        className="inline-flex items-center rounded-md border border-slate-200 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-100 hover:text-slate-900 whitespace-nowrap"
                      >
                        {isRealAudit ? "Open →" : "Launch →"}
                      </Link>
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
