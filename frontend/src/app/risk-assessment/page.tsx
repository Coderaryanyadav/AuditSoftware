"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

interface EntityRow { id: number; display_id: string; entity_name: string; last_closed_audit_date: string | null; }
interface MthParam { param_number: number; parameter_name: string; axis: string; weightage_pct: string; }
interface MthRow { id: number; display_id: string; name: string; version: number; status: string; weights_valid: boolean; parameters: MthParam[]; }
interface EraRow {
  id: number; display_id: string; entity_name: string; financial_year: string;
  inherent_numeric_score: string; control_numeric_score: string;
  inherent_rating: string; control_rating: string; matrix_cell: string; composite_rating: string;
  escalated_to_cell_c: boolean;
}

export default function RiskAssessmentPage() {
  const { financialYear } = useAuthStore();
  const [entities, setEntities] = useState<EntityRow[]>([]);
  const [mths, setMths] = useState<MthRow[]>([]);
  const [eras, setEras] = useState<EraRow[]>([]);
  const [entityId, setEntityId] = useState<number>(0);
  const [mthId, setMthId] = useState<number>(0);
  const [scores, setScores] = useState<Record<number, number>>({ 1: 2, 2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 2 });
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    Promise.all([
      apiFetch<EntityRow[]>("/api/v1/entities"),
      apiFetch<MthRow[]>("/api/v1/methodologies"),
      apiFetch<EraRow[]>("/api/v1/eras"),
    ])
      .then(([e, m, r]) => {
        setEntities(e); setMths(m); setEras(r);
        if (e.length > 0 && !entityId) setEntityId(e[0].id);
        if (m.length > 0 && !mthId) {
          const preferred =
            m.find((x) => x.weights_valid && x.status === "ACB_APPROVED_LOCKED") ??
            m.find((x) => x.weights_valid) ??
            m[0];
          setMthId(preferred.id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load ERA data."));
  }

  useEffect(() => { load(); }, []);

  const activeMth = mths.find((m) => m.id === mthId) ?? mths[0] ?? null;
  const activeEnt = entities.find((e) => e.id === entityId) ?? null;

  async function submitEra(e: React.FormEvent) {
    e.preventDefault();
    if (!entityId || !mthId) return;
    setError(null); setMsg(null);
    try {
      const payload = {
        entity_id: entityId,
        methodology_id: mthId,
        financial_year: financialYear,
        scores: Object.entries(scores).map(([num, score]) => ({ param_number: Number(num), score })),
      };
      const res = await apiFetch<{ display_id: string; matrix_cell: string; composite_rating: string }>("/api/v1/eras", {
        method: "POST",
        body: JSON.stringify(payload),
      });
      setMsg(`Saved ${res.display_id} → Cell ${res.matrix_cell} (${res.composite_rating})`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save ERA.");
    }
  }

  return (
    <AppShell>
      <PageHeader
        title="Objective Entity Risk Assessment"
        code="ERA-YYYY-000000001"
        subtitle="9-parameter RBI Paragraph 22 scoring using pure Decimal math. Day-1 unaudited entities auto-default Params (1) & (7) to Score 3."
        actions={<Link href="/planning" className="rounded-lg bg-[#0F2540] px-3.5 py-1.5 font-semibold text-white hover:bg-[#1E324B]">View Matrix A–I →</Link>}
      />
      {error && <div className="mb-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-800">{error}</div>}
      {msg && <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}

      {entities.length === 0 || !activeMth ? (
        <EmptyState
          title="Need an Entity & Methodology first"
          description="Add at least one auditable entity and a methodology with 100.00% / 100.00% weights to run risk scoring."
        />
      ) : (
        <form onSubmit={submitEra} className="mb-5 rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <div className="mb-4 grid gap-3 sm:grid-cols-2">
            <div>
              <label className="block text-[11px] font-semibold uppercase text-slate-500">Auditable Entity</label>
              <select value={entityId} onChange={(e) => { setEntityId(Number(e.target.value)); setScores({ 1: 2, 2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 2 }); }} className="mt-1 h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
                {entities.map((e) => <option key={e.id} value={e.id}>{e.display_id} — {e.entity_name}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-[11px] font-semibold uppercase text-slate-500">Methodology (MTH)</label>
              <select value={mthId} onChange={(e) => { setMthId(Number(e.target.value)); setScores({ 1: 2, 2: 2, 3: 2, 4: 2, 5: 2, 6: 2, 7: 2, 8: 2, 9: 2 }); }} className="mt-1 h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
                {mths.map((m) => <option key={m.id} value={m.id}>v{m.version}.0 — {m.name} ({m.weights_valid ? "100% Valid" : "Incomplete"})</option>)}
              </select>
            </div>
          </div>

          {activeMth && !activeMth.weights_valid && (
            <div className="mb-3 rounded-lg border border-rose-200 bg-rose-50 px-3.5 py-2 text-xs text-rose-800">
              This methodology has incomplete weights. Choose a methodology with 100.00% Inherent / 100.00% Control weights or load the SFB benchmark first.
            </div>
          )}

          {activeEnt && !activeEnt.last_closed_audit_date && (
            <div className="mb-3 rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900">
              Day-1 Unaudited Entity detected: Control Risk Params (1) and (7) will automatically default to <strong>Score 3 (High)</strong> on submit.
            </div>
          )}

          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100 text-xs">
              <thead className="bg-slate-50/70 text-left text-[10px] font-bold uppercase text-slate-500">
                <tr><th className="px-3 py-2">#</th><th className="px-3 py-2">RBI Para 22 Parameter</th><th className="px-3 py-2">Axis</th><th className="px-3 py-2">Weight %</th><th className="px-3 py-2">Objective Score (1–3)</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {activeMth.parameters.map((p) => {
                  const lockedDay1 = !activeEnt?.last_closed_audit_date && (p.param_number === 1 || p.param_number === 7);
                  return (
                    <tr key={p.param_number}>
                      <td className="px-3 py-2 font-mono text-slate-500">({p.param_number})</td>
                      <td className="px-3 py-2 font-medium text-[#0F172A]">{p.parameter_name}</td>
                      <td className="px-3 py-2 font-mono text-[11px] text-slate-600">{p.axis}</td>
                      <td className="px-3 py-2 font-mono tabular-nums">{p.weightage_pct}%</td>
                      <td className="px-3 py-2">
                        {lockedDay1 ? (
                          <span className="rounded bg-amber-100 px-2 py-0.5 font-mono text-[11px] font-bold text-amber-900">3 (Day-1 Default)</span>
                        ) : (
                          <select
                            value={scores[p.param_number] ?? 2}
                            onChange={(e) => setScores((s) => ({ ...s, [p.param_number]: Number(e.target.value) }))}
                            className="h-8 rounded border border-slate-300 bg-white px-2 text-xs"
                          >
                            <option value={1}>1 — Low</option>
                            <option value={2}>2 — Medium</option>
                            <option value={3}>3 — High</option>
                          </select>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="mt-4 flex justify-end">
            <button disabled={!activeMth.weights_valid} type="submit" className="h-9 rounded-lg bg-[#0F2540] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-40">
              Calculate &amp; Save ERA
            </button>
          </div>
        </form>
      )}

      <div className="overflow-x-auto rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
        <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-5 py-3 text-xs font-semibold text-[#0F172A]">Saved Assessments ({eras.length})</div>
        <table className="min-w-full divide-y divide-slate-100 text-xs">
          <thead className="bg-white text-left text-[10px] font-bold uppercase text-slate-500">
            <tr><th className="px-5 py-2">ERA ID</th><th className="px-5 py-2">Entity</th><th className="px-5 py-2">Inherent</th><th className="px-5 py-2">Control</th><th className="px-5 py-2">Matrix Cell</th></tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {eras.length === 0 ? (
              <tr><td colSpan={5} className="px-5 py-6 text-center text-slate-500">No risk assessments saved yet.</td></tr>
            ) : eras.map((r) => (
              <tr key={r.display_id}>
                <td className="px-5 py-2.5"><IdBadge id={r.display_id} /></td>
                <td className="px-5 py-2.5 font-medium">{r.entity_name}</td>
                <td className="px-5 py-2.5 font-mono tabular-nums">{r.inherent_numeric_score} ({r.inherent_rating})</td>
                <td className="px-5 py-2.5 font-mono tabular-nums">{r.control_numeric_score} ({r.control_rating})</td>
                <td className="px-5 py-2.5 font-mono font-bold">Cell {r.matrix_cell} ({r.composite_rating}){r.escalated_to_cell_c ? " ↗ Cell C" : ""}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
