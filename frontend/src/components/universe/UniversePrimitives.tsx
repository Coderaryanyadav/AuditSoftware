"use client";

import { useEffect } from "react";
import {
  formatFyLong,
  ratingBadgeClass,
  ratingDotColor,
  type V10TableParam,
  type V10UniverseRow,
} from "@/lib/v10";

export function RiskRatingBadge({ code, label }: { code: string; label?: string }) {
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-full px-2 py-0.5 font-mono text-[11px] font-semibold leading-4 whitespace-nowrap ${ratingBadgeClass(code)}`}
    >
      <span className={`h-1.5 w-1.5 rounded-full ${ratingDotColor(code)}`} />
      <span>{label ?? code}</span>
    </span>
  );
}

export function ScoreChip({ value }: { value: number }) {
  const cls =
    value >= 3
      ? "bg-red-50 text-red-700 border-red-200/80"
      : value === 2
        ? "bg-amber-50 text-amber-800 border-amber-200/80"
        : "bg-emerald-50 text-emerald-700 border-emerald-200/80";
  return (
    <span
      className={`inline-flex h-6 w-[26px] items-center justify-center rounded-md border font-mono text-xs font-semibold tabular-nums ${cls}`}
    >
      {value}
    </span>
  );
}

export function TrendBadge({ trend }: { trend: string }) {
  if (trend === "Increasing") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-red-200 bg-red-50 px-2 py-0.5 text-[11px] font-medium text-red-700 whitespace-nowrap">
        ↑ Rising
      </span>
    );
  }
  if (trend === "Decreasing") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700 whitespace-nowrap">
        ↓ Improving
      </span>
    );
  }
  if (trend === "Stable") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-600 whitespace-nowrap">
        → Stable
      </span>
    );
  }
  return (
    <span className="inline-flex items-center rounded-full border border-slate-200/80 bg-slate-50 px-2 py-0.5 text-[11px] font-medium text-slate-500 whitespace-nowrap">
      Baseline
    </span>
  );
}

interface DrawerProps {
  row: V10UniverseRow | null;
  inhParams: V10TableParam[];
  ctlParams: V10TableParam[];
  scoreOptions: number[];
  editMode: boolean;
  readOnly: boolean;
  onClose: () => void;
  onScoreChange: (row: V10UniverseRow, paramKey: string, val: number) => void;
  onDisableDateChange?: (row: V10UniverseRow, dateStr: string) => void;
  onOpenLedger: () => void;
  onOpenPlan: () => void;
}

export function EntityDetailDrawer({
  row,
  inhParams,
  ctlParams,
  scoreOptions,
  editMode,
  readOnly,
  onClose,
  onScoreChange,
  onDisableDateChange,
  onOpenLedger,
  onOpenPlan,
}: DrawerProps) {
  useEffect(() => {
    if (!row) return;
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [row, onClose]);

  if (!row) return null;

  const renderGroup = (title: string, accentClass: string, scoreTotal: string, rating: string, params: V10TableParam[]) => (
    <div className="space-y-2.5">
      <div className={`flex items-center justify-between border-l-2 pl-2.5 ${accentClass}`}>
        <span className="text-xs font-semibold uppercase tracking-wider text-slate-700">{title}</span>
        <span className="flex items-center gap-2 font-mono text-xs font-semibold tabular-nums text-slate-900">
          {scoreTotal}
          <RiskRatingBadge code={rating} />
        </span>
      </div>
      <div className="divide-y divide-slate-100 rounded-lg border border-slate-200 bg-white">
        {params.map((p) => {
          const key = `p${p.param_number}` as keyof V10UniverseRow;
          const val = Number(row[key] ?? 2);
          const criteria = val === 3 ? p.score_3 : val === 2 ? p.score_2 : p.score_1;
          const contrib = ((val * Number(p.weight_num)) / 100).toFixed(2);
          return (
            <div key={p.param_number} className="p-3">
              <div className="flex items-start justify-between gap-3">
                <div className="min-w-0">
                  <div className="flex items-center gap-1.5">
                    <span className="font-mono text-[11px] font-semibold text-slate-500">P{p.param_number}</span>
                    <span className="text-[12.5px] font-medium text-slate-900">{p.parameter}</span>
                  </div>
                  <p className="mt-1 text-[11.5px] leading-relaxed text-slate-500">{criteria}</p>
                </div>
                <div className="flex shrink-0 flex-col items-end gap-1">
                  {editMode && !readOnly ? (
                    <select
                      value={val}
                      onChange={(e) => onScoreChange(row, String(key), Number(e.target.value))}
                      className="h-7 w-14 rounded-md border border-slate-300 bg-white text-center font-mono text-xs font-semibold text-slate-900 focus:border-slate-600 focus:outline-none"
                    >
                      {scoreOptions.map((opt) => (
                        <option key={opt} value={opt}>{opt}</option>
                      ))}
                    </select>
                  ) : (
                    <ScoreChip value={val} />
                  )}
                  <span className="font-mono text-[11px] tabular-nums text-slate-500">
                    {p.weight_pct} · +{contrib}
                  </span>
                </div>
              </div>
            </div>
          );
        })}
      </div>
    </div>
  );

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      <div className="fixed inset-0 bg-slate-900/25 backdrop-blur-[1px]" onClick={onClose} />
      <aside
        role="dialog"
        aria-label={`Inspect ${row.entity_name}`}
        className="relative z-10 flex h-full w-full max-w-[480px] flex-col border-l border-slate-200 bg-[#F8FAFC] shadow-xl"
      >
        <div className="flex items-start justify-between gap-3 border-b border-slate-200 bg-white px-5 py-4">
          <div className="min-w-0">
            <div className="flex flex-wrap items-center gap-2">
              <span className="font-mono text-[11px] font-medium text-slate-500">{row.entity_id}</span>
              <span className="text-slate-300">·</span>
              <span className="text-[11px] text-slate-500">{formatFyLong(row.discovery_fy)}</span>
              <span className="text-slate-300">·</span>
              <span className="font-mono text-[11px] font-medium text-slate-600">{row.cycle_months}m cycle</span>
            </div>
            <h2 className="mt-1 truncate text-[15px] font-semibold text-slate-900">{row.entity_name}</h2>
            <div className="mt-2 flex flex-wrap items-center gap-2">
              <RiskRatingBadge code={row.composite_rating} label={`${row.matrix_cell} · ${row.composite_rating}`} />
              <TrendBadge trend={row.inherent_trend} />
              <span className="font-mono text-[11px] text-slate-600">{row.sampling_rule}</span>
            </div>
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close drawer"
            className="rounded-md border border-slate-200 p-1.5 text-slate-500 hover:bg-slate-100 hover:text-slate-800"
          >
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M6 18L18 6M6 6l12 12" />
            </svg>
          </button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          {/* Lifecycle / Sunset (Disable Date) */}
          <div className="rounded-lg border border-slate-200 bg-white p-3.5">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div>
                <div className="text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                  Lifecycle Status
                </div>
                <div className="mt-1 flex items-center gap-2">
                  {row.disable_date ? (
                    <span className="inline-flex items-center rounded-full border border-slate-300 bg-slate-100 px-2 py-0.5 text-[11px] font-semibold text-slate-600">
                      Sunset ({row.disable_date})
                    </span>
                  ) : (
                    <span className="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                      Active
                    </span>
                  )}
                </div>
              </div>
              {!readOnly && onDisableDateChange && (
                <div className="flex items-center gap-1.5">
                  <input
                    type="date"
                    aria-label="Disable date"
                    value={row.disable_date ?? ""}
                    onChange={(e) => onDisableDateChange(row, e.target.value)}
                    className="h-8 rounded-md border border-slate-200 bg-slate-50 px-2 font-mono text-[11px] text-slate-800"
                  />
                  {row.disable_date && (
                    <button
                      type="button"
                      onClick={() => onDisableDateChange(row, "")}
                      className="h-8 rounded-md border border-emerald-200 bg-emerald-50 px-2 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100"
                    >
                      Re-enable
                    </button>
                  )}
                </div>
              )}
            </div>
            <p className="mt-2 text-[11px] text-slate-500">
              Blank = Active. Setting a disable date keeps all audits on or before that date intact and excludes future FYs from the Annual Audit Plan.
            </p>
          </div>
          {renderGroup("Inherent Risk (Para 22)", "border-emerald-600", row.inherent_score, row.inherent_rating, inhParams)}
          {renderGroup("Control Risk (Para 22)", "border-blue-600", row.control_score, row.control_rating, ctlParams)}
        </div>

        <div className="flex items-center justify-between gap-2 border-t border-slate-200 bg-white px-5 py-3">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => { onClose(); onOpenLedger(); }}
              className="text-xs font-medium text-slate-700 hover:text-slate-900 hover:underline"
            >
              12-Year Ledger →
            </button>
            <a
              href={`/intelligence?entity=${encodeURIComponent(row.entity_id)}`}
              className="text-xs font-medium text-sky-700 hover:text-sky-900 hover:underline"
            >
              Trace Graph →
            </a>
          </div>
          <button
            type="button"
            onClick={() => { onClose(); onOpenPlan(); }}
            className="rounded-md border border-slate-200 bg-slate-900 px-3 py-1.5 text-xs font-medium text-white hover:bg-slate-800"
          >
            Annual Plan →
          </button>
        </div>
      </aside>
    </div>
  );
}
