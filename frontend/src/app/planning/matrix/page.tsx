"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { apiFetch } from "@/lib/api";

interface MatrixEntry {
  era_display_id: string;
  entity_display_id: string;
  entity_name: string;
  inherent_score: string;
  control_score: string;
  composite_rating: string;
  escalated_to_cell_c: boolean;
}

interface PlanRow {
  display_id: string;
  financial_year: string;
  entity_name: string;
  cycle_months: number;
  planned_quarter: string;
  plan_tier: string;
  mandatory_100_pct_testing: boolean;
  is_surprise_check: boolean;
  status: string;
}

interface MatrixResponse {
  cells: Record<string, MatrixEntry[]>;
  plans: PlanRow[];
}

const CELL_ORDER = [
  { key: "A", label: "H×L (H)", bg: "bg-amber-100 border-amber-300" },
  { key: "B", label: "H×M (VH)", bg: "bg-rose-100 border-rose-300" },
  { key: "C", label: "H×H (EH)", bg: "bg-red-200 border-red-400" },
  { key: "D", label: "M×L (M)", bg: "bg-yellow-50 border-yellow-300" },
  { key: "E", label: "M×M (H)", bg: "bg-amber-100 border-amber-300" },
  { key: "F", label: "M×H (VH)", bg: "bg-rose-100 border-rose-300" },
  { key: "G", label: "L×L (L)", bg: "bg-emerald-100 border-emerald-300" },
  { key: "H", label: "L×M (M)", bg: "bg-yellow-50 border-yellow-300" },
  { key: "I", label: "L×H (H)", bg: "bg-amber-100 border-amber-300" },
];

export default function PlanningMatrixPage() {
  const [data, setData] = useState<MatrixResponse | null>(null);
  const [selectedCell, setSelectedCell] = useState<string>("C");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<MatrixResponse>("/api/v1/planning/matrix")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load risk exposure matrix."));
  }, []);

  const selectedEntries = data?.cells[selectedCell] ?? [];

  return (
    <AppShell>
      <div className="mb-4">
        <h1 className="text-base font-semibold text-slate-900">Risk Exposure Matrix (Cells A–I) & Annual Audit Plan</h1>
        <p className="text-xs text-slate-500">Pure Decimal RBI Paragraph 22 scoring. Click any cell to inspect assessed entities.</p>
      </div>
      {error && <div className="mb-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">{error}</div>}

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="grid grid-cols-3 gap-2">
          {CELL_ORDER.map((c) => {
            const count = data?.cells[c.key]?.length ?? 0;
            const active = selectedCell === c.key;
            return (
              <button
                key={c.key}
                type="button"
                onClick={() => setSelectedCell(c.key)}
                className={`rounded border p-3 text-left ${c.bg} ${active ? "ring-2 ring-slate-900" : ""}`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-sm font-bold text-slate-900">Cell {c.key}</span>
                  <span className="font-mono text-lg font-semibold tabular-nums text-slate-900">{count}</span>
                </div>
                <div className="mt-1 font-mono text-[11px] text-slate-700">{c.label}</div>
              </button>
            );
          })}
        </div>

        <div className="rounded border border-slate-200 bg-white">
          <div className="border-b border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700">
            Entities in Cell {selectedCell}
          </div>
          <div className="divide-y divide-slate-100 text-xs">
            {selectedEntries.length === 0 ? (
              <div className="px-3 py-6 text-center text-slate-500">
                No entities assessed in Cell {selectedCell}.
              </div>
            ) : (
              selectedEntries.map((e) => (
                <div key={e.era_display_id} className="flex items-center justify-between px-3 py-2">
                  <div>
                    <div className="font-medium text-slate-900">{e.entity_name}</div>
                    <div className="mt-0.5 flex items-center gap-2">
                      <IdBadge id={e.era_display_id} />
                      <span className="font-mono text-[11px] tabular-nums text-slate-600">
                        INH {e.inherent_score} / CTL {e.control_score}
                      </span>
                    </div>
                  </div>
                  <span className="rounded border border-slate-300 px-1.5 py-0.5 font-mono text-[11px] font-semibold">
                    {e.composite_rating}
                  </span>
                </div>
              ))
            )}
          </div>
        </div>
      </div>

      <div className="mt-5 overflow-x-auto rounded border border-slate-200 bg-white">
        <div className="border-b border-slate-200 bg-slate-50 px-3 py-2 text-xs font-semibold text-slate-700">
          Annual Audit Plan (PLN)
        </div>
        <table className="min-w-full divide-y divide-slate-200 text-xs">
          <thead className="bg-slate-50 text-left text-[11px] font-semibold uppercase text-slate-500">
            <tr>
              <th className="px-3 py-2">Plan ID</th>
              <th className="px-3 py-2">FY</th>
              <th className="px-3 py-2">Entity</th>
              <th className="px-3 py-2">Cycle</th>
              <th className="px-3 py-2">Quarter</th>
              <th className="px-3 py-2">Tier</th>
              <th className="px-3 py-2">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {(data?.plans.length ?? 0) === 0 ? (
              <tr>
                <td colSpan={7} className="px-3 py-6 text-center text-slate-500">
                  No annual audit plan rows generated yet.
                </td>
              </tr>
            ) : (
              data?.plans.map((p) => (
                <tr key={p.display_id}>
                  <td className="px-3 py-1.5"><IdBadge id={p.display_id} /></td>
                  <td className="px-3 py-1.5 font-mono">{p.financial_year}</td>
                  <td className="px-3 py-1.5">{p.entity_name}</td>
                  <td className="px-3 py-1.5 font-mono tabular-nums">{p.cycle_months}m</td>
                  <td className="px-3 py-1.5 font-mono">{p.planned_quarter}</td>
                  <td className="px-3 py-1.5 font-mono text-[11px]">{p.plan_tier}</td>
                  <td className="px-3 py-1.5 font-mono text-[11px]">{p.status}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
