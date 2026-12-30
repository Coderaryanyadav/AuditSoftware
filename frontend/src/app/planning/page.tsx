"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

interface MatrixEntry {
  era_display_id: string;
  entity_display_id: string;
  entity_name: string;
  inherent_score: string;
  control_score: string;
  composite_rating: string;
}

interface PlanRow {
  id: number;
  display_id: string;
  financial_year: string;
  entity_id: number;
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
  { key: "A", label: "High (12m)", bg: "bg-amber-50/90 border-amber-200" },
  { key: "B", label: "Very High (12m)", bg: "bg-orange-50/90 border-orange-200" },
  { key: "C", label: "Extremely High (100%)", bg: "bg-rose-50/90 border-rose-200" },
  { key: "D", label: "Medium (24m)", bg: "bg-yellow-50/90 border-yellow-200" },
  { key: "E", label: "High (12m)", bg: "bg-amber-50/90 border-amber-200" },
  { key: "F", label: "Very High (12m)", bg: "bg-orange-50/90 border-orange-200" },
  { key: "G", label: "Low (36m + Surprise)", bg: "bg-emerald-50/80 border-emerald-200" },
  { key: "H", label: "Medium (24m)", bg: "bg-yellow-50/90 border-yellow-200" },
  { key: "I", label: "High (12m)", bg: "bg-amber-50/90 border-amber-200" },
];

export default function PlanningPage() {
  const router = useRouter();
  const sessionEmail = useAuthStore((s) => s.email);
  const [data, setData] = useState<MatrixResponse | null>(null);
  const [selectedCell, setSelectedCell] = useState("C");
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<MatrixResponse>("/api/v1/planning/matrix")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load matrix."));
  }

  useEffect(() => { load(); }, []);

  async function autoGeneratePlan() {
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ created_count: number }>("/api/v1/planning/auto-generate-plan", { method: "POST" });
      setMsg(`Generated ${res.created_count} Annual Audit Plan row(s).`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Plan generation failed.");
    }
  }

  async function launchAuditFromPlan(p: PlanRow) {
    if (!sessionEmail) {
      setError("Active session email is required to launch an audit.");
      return;
    }
    try {
      const res = await apiFetch<{ id: number }>("/api/v1/audits", {
        method: "POST",
        body: JSON.stringify({
          entity_id: p.entity_id,
          plan_id: p.id,
          audit_title: `${p.entity_name} — ${p.financial_year}`,
          audit_spoc_email: sessionEmail,
        }),
      });
      router.push(`/audits?auditId=${res.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch audit.");
    }
  }

  const totalPlotted = Object.values(data?.cells ?? {}).reduce((acc, list) => acc + list.length, 0);

  return (
    <AppShell>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E5E9F0] bg-white px-5 py-4 shadow-sm">
        <div>
          <h1 className="text-base font-semibold text-[#0F172A]">
            Risk Exposure Matrix (A–I) &amp; Annual Audit Plan <span className="font-mono text-sm font-medium text-slate-500">( AUD-YYZZ-000000001 )</span>
          </h1>
          <p className="mt-0.5 text-xs text-slate-500">Inherent × Control Risk matrix • Rising B/F auto-escalated to Cell C • 12m Q1–Q4 tiering • 36m ceiling alerts.</p>
        </div>
        <button type="button" onClick={autoGeneratePlan} className="rounded-lg bg-[#0F1E33] px-3.5 py-2 text-xs font-medium text-white hover:bg-[#1E324B]">
          Auto-Generate Annual Plan
        </button>
      </div>

      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-800">{msg}</div>}

      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-[#0F172A]">Risk Exposure Matrix (Cells A–I) — Composite Risk Rating / Entity Risk Category</h2>
            <p className="text-[11px] text-slate-500">Overall Risk Exposure Rating derived from Inherent Risk × Control Risk (distinct from the Audit Risk Priority Rating P1–S4).</p>
          </div>
          <span className="font-mono text-[11px] text-slate-500">{totalPlotted} entities plotted</span>
        </div>
        <div className="grid grid-cols-3 gap-3">
          {CELL_ORDER.map((c) => {
            const entries = data?.cells[c.key] ?? [];
            return (
              <button
                key={c.key}
                type="button"
                onClick={() => setSelectedCell(c.key)}
                className={`min-h-[112px] rounded-xl border p-3.5 text-left transition-all ${c.bg} ${selectedCell === c.key ? "ring-2 ring-[#0F1E33]" : ""}`}
              >
                <div className="flex items-center justify-between">
                  <span className="font-mono text-sm font-bold text-[#0F172A]">Cell {c.key}</span>
                  <span className="text-[11px] font-medium text-slate-600">{c.label}</span>
                </div>
                <div className="mt-2 space-y-1.5">
                  {entries.length === 0 ? (
                    <div className="font-mono text-[11px] text-slate-400">0 entities</div>
                  ) : (
                    entries.slice(0, 2).map((e) => (
                      <div key={e.era_display_id} className="rounded-lg border border-white/80 bg-white/90 px-2.5 py-1.5 text-[11px] font-medium text-slate-800 shadow-xs">
                        {e.entity_name}
                      </div>
                    ))
                  )}
                </div>
              </button>
            );
          })}
        </div>
      </div>

      <div className="mt-5 overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
        <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-5 py-3 text-xs font-semibold text-[#0F172A]">
          Annual Audit Plan (Q1–Q4) — {(data?.plans.length ?? 0)} rows
        </div>
        <div className="overflow-x-auto">
          <table className="min-w-full divide-y divide-slate-100 text-xs">
            <thead className="bg-slate-50/40 text-left text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <tr>
                <th className="px-5 py-2.5">Plan ID</th>
                <th className="px-5 py-2.5">Entity</th>
                <th className="px-5 py-2.5">Quarter</th>
                <th className="px-5 py-2.5">Tier</th>
                <th className="px-5 py-2.5">Status</th>
                <th className="px-5 py-2.5">Action</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(data?.plans.length ?? 0) === 0 ? (
                <tr><td colSpan={6} className="px-5 py-8 text-center text-slate-500">No plan rows generated yet. Click &ldquo;Auto-Generate Annual Plan&rdquo; after completing Risk Assessments (ERA).</td></tr>
              ) : (
                data?.plans.map((p) => (
                  <tr key={p.display_id} className="hover:bg-slate-50/60">
                    <td className="px-5 py-2.5"><IdBadge id={p.display_id} /></td>
                    <td className="px-5 py-2.5 font-medium">{p.entity_name}</td>
                    <td className="px-5 py-2.5 font-mono">{p.planned_quarter}</td>
                    <td className="px-5 py-2.5 font-mono text-[11px]">{p.plan_tier}</td>
                    <td className="px-5 py-2.5 font-mono text-[11px]">{p.status}</td>
                    <td className="px-5 py-2.5">
                      <button type="button" onClick={() => launchAuditFromPlan(p)} className="rounded-lg bg-[#0F1E33] px-2.5 py-1 text-[11px] font-medium text-white hover:bg-[#1E324B]">
                        Launch Audit (AUD)
                      </button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}

