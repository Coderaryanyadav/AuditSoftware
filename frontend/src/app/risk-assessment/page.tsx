"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { RatingBadge } from "@/components/ui/RatingBadge";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

interface EntityRow {
  id: number;
  display_id: string;
  entity_name: string;
  last_closed_audit_date: string | null;
}

interface MthParam {
  param_number: number;
  parameter_name: string;
  rbi_reference: string | null;
  axis: string;
  weightage_pct: string;
}

interface MthRow {
  id: number;
  display_id: string;
  name: string;
  version: number;
  status: string;
  cutoff_low_max: string;
  cutoff_medium_max: string;
  inherent_sum: string;
  control_sum: string;
  weights_valid: boolean;
  parameters: MthParam[];
}

interface PreviewParam {
  param_number: number;
  score: number;
  axis: string;
  weight: string;
  weighted_score: string;
  raw_fact: string;
}

interface EraPreview {
  entity_display_id: string;
  inherent_numeric_score: string;
  control_numeric_score: string;
  inherent_rating: string;
  control_rating: string;
  matrix_cell: string;
  composite_rating: string;
  cycle_months: number;
  inherent_trend: string;
  control_trend: string;
  escalated_to_cell_c: boolean;
  mandatory_100_pct_testing: boolean;
  escalation_label: string;
  sampling_rule: string;
  prior_inherent_score: string | null;
  prior_control_score: string | null;
  parameters: PreviewParam[];
}

interface EraRow {
  id: number;
  display_id: string;
  entity_name: string;
  financial_year: string;
  inherent_numeric_score: string;
  control_numeric_score: string;
  inherent_rating: string;
  control_rating: string;
  matrix_cell: string;
  composite_rating: string;
  inherent_trend: string;
  control_trend: string;
  escalated_to_cell_c: boolean;
  cycle_months: number;
  escalation_label: string;
  sampling_rule: string;
}

// Exact row order from RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx (Sheet 1 & Sheet 2)
const WORKBOOK_PARAM_ORDER: number[] = [8, 2, 6, 3, 9, 1, 4, 5, 7];

const DEFAULT_SCORES: Record<number, number> = { 8: 2, 2: 2, 6: 2, 3: 2, 9: 2, 1: 2, 4: 2, 5: 2, 7: 2 };

export default function RiskAssessmentPage() {
  const { financialYear } = useAuthStore();
  const [entities, setEntities] = useState<EntityRow[]>([]);
  const [mths, setMths] = useState<MthRow[]>([]);
  const [eras, setEras] = useState<EraRow[]>([]);
  const [entityId, setEntityId] = useState<number>(0);
  const [mthId, setMthId] = useState<number>(0);
  const [fyInput, setFyInput] = useState<string>(financialYear || "FY 2026-27");
  const [scores, setScores] = useState<Record<number, number>>(DEFAULT_SCORES);
  const [rawFacts, setRawFacts] = useState<Record<number, string>>({});
  const [preview, setPreview] = useState<EraPreview | null>(null);
  const [showRef, setShowRef] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  const load = useCallback(() => {
    Promise.all([
      apiFetch<EntityRow[]>("/api/v1/entities"),
      apiFetch<MthRow[]>("/api/v1/methodologies"),
      apiFetch<EraRow[]>("/api/v1/eras"),
    ])
      .then(([e, m, r]) => {
        setEntities(e);
        setMths(m);
        setEras(r);
        if (e.length > 0) setEntityId((cur) => cur || e[0].id);
        if (m.length > 0) {
          setMthId((cur) => {
            if (cur) return cur;
            const preferred =
              m.find((x) => x.weights_valid && x.status === "ACB_APPROVED_LOCKED") ??
              m.find((x) => x.weights_valid) ??
              m[0];
            return preferred.id;
          });
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load ERA data."));
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const activeMth = mths.find((m) => m.id === mthId) ?? mths[0] ?? null;
  const activeEnt = entities.find((e) => e.id === entityId) ?? null;

  const orderedParams = useMemo(() => {
    if (!activeMth) return [];
    const rank = new Map(WORKBOOK_PARAM_ORDER.map((n, idx) => [n, idx]));
    return [...activeMth.parameters].sort(
      (a, b) => (rank.get(a.param_number) ?? 99) - (rank.get(b.param_number) ?? 99) || a.param_number - b.param_number
    );
  }, [activeMth]);

  const buildScorePayload = useCallback(() => {
    return orderedParams.map((p) => {
      const lockedDay1 = !activeEnt?.last_closed_audit_date && (p.param_number === 1 || p.param_number === 7);
      return {
        param_number: p.param_number,
        score: lockedDay1 ? 3 : (scores[p.param_number] ?? 2),
        raw_fact: rawFacts[p.param_number] ?? "",
      };
    });
  }, [orderedParams, activeEnt, scores, rawFacts]);

  // Fetch pure-Decimal server preview whenever inputs change (zero client-side float math)
  useEffect(() => {
    if (!entityId || !activeMth || !activeMth.weights_valid || orderedParams.length === 0) {
      setPreview(null);
      return;
    }
    let cancelled = false;
    apiFetch<EraPreview>("/api/v1/eras/preview", {
      method: "POST",
      body: JSON.stringify({
        entity_id: entityId,
        methodology_id: activeMth.id,
        financial_year: fyInput,
        scores: buildScorePayload(),
      }),
    })
      .then((res) => {
        if (!cancelled) setPreview(res);
      })
      .catch(() => {
        if (!cancelled) setPreview(null);
      });
    return () => {
      cancelled = true;
    };
  }, [entityId, activeMth, fyInput, orderedParams.length, buildScorePayload]);

  const weightedByParam = useMemo(() => {
    const map: Record<number, string> = {};
    for (const p of preview?.parameters ?? []) {
      map[p.param_number] = p.weighted_score;
    }
    return map;
  }, [preview]);

  function resetDefaults() {
    setScores({ ...DEFAULT_SCORES });
    setRawFacts({});
    setMsg(null);
    setError(null);
  }

  async function submitEra(e: React.FormEvent) {
    e.preventDefault();
    if (!entityId || !activeMth) return;
    setError(null);
    setMsg(null);
    setSaving(true);
    try {
      const res = await apiFetch<{
        display_id: string;
        matrix_cell: string;
        composite_rating: string;
        cycle_months: number;
      }>("/api/v1/eras", {
        method: "POST",
        body: JSON.stringify({
          entity_id: entityId,
          methodology_id: activeMth.id,
          financial_year: fyInput,
          scores: buildScorePayload(),
        }),
      });
      setMsg(`Saved ${res.display_id} → Cell ${res.matrix_cell} (${res.composite_rating}) · ${res.cycle_months} Months`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save ERA.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border-b border-slate-300 pb-2">
        <div>
          <h1 className="text-sm font-bold text-[#1B365D]">
            RBI RBIA Audit Universe &amp; Risk Assessment Engine
          </h1>
          <p className="font-mono text-[11px] text-slate-600">
            Workbook parity: RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx · Pure Decimal backend math
          </p>
        </div>
        <div className="flex items-center gap-2 text-xs">
          <button
            type="button"
            onClick={() => setShowRef((v) => !v)}
            className="h-8 border border-slate-300 bg-white px-2.5 text-[11px] font-semibold text-slate-800 hover:bg-slate-50"
          >
            {showRef ? "Hide" : "Show"} Threshold Reference
          </button>
          <Link
            href="/planning"
            className="inline-flex h-8 items-center border border-[#1B365D] bg-[#1B365D] px-3 text-[11px] font-semibold text-white hover:bg-[#0F2540]"
          >
            Matrix A–I →
          </Link>
        </div>
      </div>

      {error && (
        <div className="mb-2 border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>
      )}
      {msg && (
        <div className="mb-2 border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>
      )}

      {entities.length === 0 || !activeMth ? (
        <EmptyState
          title="Need an Entity & Methodology first"
          description="Add at least one auditable entity and a methodology with 100.00% / 100.00% weights."
        />
      ) : (
        <form onSubmit={submitEra} className="mb-4 border border-slate-300 bg-white">
          {/* Top selector bar */}
          <div className="grid gap-2 border-b border-slate-300 bg-slate-50 p-2.5 sm:grid-cols-12">
            <div className="sm:col-span-4">
              <label className="block text-[11px] font-bold uppercase text-slate-600">Auditable Entity</label>
              <select
                value={entityId}
                onChange={(e) => {
                  setEntityId(Number(e.target.value));
                  setScores({ ...DEFAULT_SCORES });
                  setRawFacts({});
                }}
                className="mt-0.5 h-8 w-full border border-slate-300 bg-white px-2 text-xs"
              >
                {entities.map((e) => (
                  <option key={e.id} value={e.id}>
                    {e.display_id} — {e.entity_name}
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-4">
              <label className="block text-[11px] font-bold uppercase text-slate-600">Methodology (MTH)</label>
              <select
                value={mthId}
                onChange={(e) => {
                  setMthId(Number(e.target.value));
                  setScores({ ...DEFAULT_SCORES });
                }}
                className="mt-0.5 h-8 w-full border border-slate-300 bg-white px-2 text-xs"
              >
                {mths.map((m) => (
                  <option key={m.id} value={m.id}>
                    v{m.version}.0 — {m.name} [{m.status}] ({m.inherent_sum}/{m.control_sum})
                  </option>
                ))}
              </select>
            </div>
            <div className="sm:col-span-2">
              <label className="block text-[11px] font-bold uppercase text-slate-600">Financial Year</label>
              <input
                type="text"
                required
                value={fyInput}
                onChange={(e) => setFyInput(e.target.value)}
                className="mt-0.5 h-8 w-full border border-slate-300 bg-white px-2 font-mono text-xs"
              />
            </div>
            <div className="flex items-end sm:col-span-2">
              <button
                type="button"
                onClick={resetDefaults}
                className="h-8 w-full border border-slate-300 bg-white px-2 text-[11px] font-semibold text-slate-700 hover:bg-slate-100"
              >
                Load Defaults
              </button>
            </div>
          </div>

          {!activeMth.weights_valid && (
            <div className="border-b border-rose-200 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">
              Methodology weights are {activeMth.inherent_sum}% Inherent / {activeMth.control_sum}% Control (must be 100.00% / 100.00%).
            </div>
          )}
          {activeMth.status !== "ACB_APPROVED_LOCKED" && (
            <div className="border-b border-amber-200 bg-amber-50 px-3 py-1.5 text-xs text-amber-900">
              Methodology status is <strong>{activeMth.status}</strong>. Saving an ERA requires <strong>ACB_APPROVED_LOCKED</strong>.
            </div>
          )}
          {activeEnt && !activeEnt.last_closed_audit_date && (
            <div className="border-b border-amber-200 bg-amber-50 px-3 py-1.5 text-xs text-amber-900">
              Day-1 Unaudited Entity: Params <strong>(1)</strong> and <strong>(7)</strong> auto-default to <strong>Score 3 (High)</strong>.
            </div>
          )}

          {/* Main flat tabular sheet */}
          <div className="overflow-x-auto">
            <table className="min-w-full border-collapse text-xs">
              <thead>
                <tr className="bg-[#F8FAFC] text-left text-[11px] font-semibold uppercase tracking-wide text-slate-600">
                  <th className="w-10 border border-slate-200 px-2 py-2">#</th>
                  <th className="border border-slate-200 px-2 py-2">Parameter</th>
                  <th className="w-24 border border-slate-200 px-2 py-2">RBI Ref</th>
                  <th className="w-24 border border-slate-200 px-2 py-2">Axis</th>
                  <th className="w-20 border border-slate-200 px-2 py-2 text-right">Weight %</th>
                  <th className="w-36 border border-slate-200 px-2 py-2">Score (1–3)</th>
                  <th className="w-24 border border-slate-200 px-2 py-2 text-right">Weighted</th>
                  <th className="w-64 border border-slate-200 px-2 py-2">Notes / Raw Fact</th>
                </tr>
              </thead>
              <tbody>
                {orderedParams.map((p) => {
                  const lockedDay1 = !activeEnt?.last_closed_audit_date && (p.param_number === 1 || p.param_number === 7);
                  const rowBg =
                    p.axis === "INHERENT"
                      ? "bg-white border-l-2 border-l-emerald-600"
                      : p.axis === "CONTROL"
                      ? "bg-white border-l-2 border-l-blue-600"
                      : "bg-slate-50";
                  return (
                    <tr key={p.param_number} className={rowBg}>
                      <td className="border border-slate-200 px-2 py-1.5 font-mono tabular-nums text-slate-700">
                        P{p.param_number}
                      </td>
                      <td className="border border-slate-200 px-2 py-1.5 font-medium text-slate-900">
                        {p.parameter_name}
                      </td>
                      <td className="border border-slate-200 px-2 py-1.5 font-mono text-[11px] text-slate-600">
                        {p.rbi_reference ?? `Para 22(${p.param_number})`}
                      </td>
                      <td className="border border-slate-200 px-2 py-1.5 font-mono text-[11px] font-semibold text-slate-700">
                        {p.axis}
                      </td>
                      <td className="border border-slate-200 px-2 py-1.5 text-right font-mono tabular-nums text-slate-900">
                        {p.weightage_pct}%
                      </td>
                      <td className="border border-slate-200 bg-slate-50/70 px-1.5 py-1.5">
                        {lockedDay1 ? (
                          <span className="font-mono text-[11px] font-bold text-amber-900">3 (Day-1 Default)</span>
                        ) : (
                          <select
                            value={scores[p.param_number] ?? 2}
                            onChange={(e) =>
                              setScores((prev) => ({ ...prev, [p.param_number]: Number(e.target.value) }))
                            }
                            className="h-7 w-full border border-slate-300 bg-white px-1.5 font-mono text-xs"
                          >
                            <option value={1}>1 — Low</option>
                            <option value={2}>2 — Medium</option>
                            <option value={3}>3 — High</option>
                          </select>
                        )}
                      </td>
                      <td className="border border-slate-300 px-2 py-1 text-right font-mono tabular-nums font-semibold text-slate-900">
                        {weightedByParam[p.param_number] ?? "—"}
                      </td>
                      <td className="border border-slate-300 px-1.5 py-1">
                        <input
                          type="text"
                          maxLength={240}
                          placeholder="Source / fact"
                          value={rawFacts[p.param_number] ?? ""}
                          onChange={(e) =>
                            setRawFacts((prev) => ({ ...prev, [p.param_number]: e.target.value }))
                          }
                          className="h-7 w-full border border-slate-200 bg-white px-1.5 text-xs"
                        />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>

          {/* Compact summary bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-300 bg-slate-50 px-3 py-2 text-xs">
            <div className="flex flex-wrap items-center gap-4">
              <div className="flex items-center gap-1.5">
                <span className="text-[11px] font-semibold uppercase text-slate-600">Inherent</span>
                <span className="font-mono font-bold tabular-nums text-emerald-700">
                  {preview?.inherent_numeric_score ?? "—"}
                </span>
                {preview && <RatingBadge rating={preview.inherent_rating} />}
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[11px] font-semibold uppercase text-slate-600">Control</span>
                <span className="font-mono font-bold tabular-nums text-blue-700">
                  {preview?.control_numeric_score ?? "—"}
                </span>
                {preview && <RatingBadge rating={preview.control_rating} />}
              </div>
              <div className="flex items-center gap-1.5">
                <span className="text-[11px] font-semibold uppercase text-slate-600">Matrix</span>
                <span className="font-mono font-bold text-slate-900">
                  {preview ? `Cell ${preview.matrix_cell}` : "—"}
                </span>
                {preview && <RatingBadge rating={preview.composite_rating} />}
              </div>
              <div className="font-mono text-[11px] tabular-nums text-slate-700">
                Cycle: <strong>{preview ? `${preview.cycle_months}m` : "—"}</strong>
              </div>
              <div className="font-mono text-[11px] text-slate-700">
                Trend: <strong>{preview ? `${preview.inherent_trend}/${preview.control_trend}` : "—"}</strong>
              </div>
              {preview?.escalated_to_cell_c && (
                <span className="border border-rose-300 bg-rose-50 px-1.5 py-0.5 font-mono text-[11px] font-bold text-rose-800">
                  ESCALATED → CELL C
                </span>
              )}
              {preview && (
                <span className="font-mono text-[11px] text-slate-700">{preview.sampling_rule}</span>
              )}
            </div>
            <button
              type="submit"
              disabled={saving || !activeMth.weights_valid || activeMth.status !== "ACB_APPROVED_LOCKED"}
              className="h-8 rounded-md bg-[#0F172A] px-3.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-40"
            >
              {saving ? "Saving…" : "Calculate & Save ERA"}
            </button>
          </div>
        </form>
      )}

      {/* Optional collapsible Sheet 2 Reference (Methodology_Thresholds) */}
      {showRef && activeMth && (
        <div className="mb-4 overflow-hidden rounded-lg border border-slate-200 bg-white">
          <div className="border-b border-slate-200 bg-[#F8FAFC] px-3 py-2 text-[11px] font-semibold uppercase tracking-wide text-slate-700">
            Sheet 2: Methodology Thresholds &amp; 9-Cell Risk Exposure Matrix
          </div>
          <div className="grid gap-3 p-3 md:grid-cols-2">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="bg-[#F8FAFC] text-left text-[11px] font-semibold uppercase text-slate-600">
                  <th className="border border-slate-200 px-2 py-1.5">Weighted Score Range</th>
                  <th className="border border-slate-200 px-2 py-1.5">Axis Rating</th>
                </tr>
              </thead>
              <tbody className="font-mono tabular-nums">
                <tr>
                  <td className="border border-slate-200 px-2 py-1.5">1.00 – {activeMth.cutoff_low_max}</td>
                  <td className="border border-slate-200 px-2 py-1.5">Low (L)</td>
                </tr>
                <tr>
                  <td className="border border-slate-200 px-2 py-1.5">&gt; {activeMth.cutoff_low_max} – {activeMth.cutoff_medium_max}</td>
                  <td className="border border-slate-200 px-2 py-1.5">Medium (M)</td>
                </tr>
                <tr>
                  <td className="border border-slate-200 px-2 py-1.5">&gt; {activeMth.cutoff_medium_max} – 3.00</td>
                  <td className="border border-slate-200 px-2 py-1.5">High (H)</td>
                </tr>
              </tbody>
            </table>

            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="bg-[#F8FAFC] text-left text-[11px] font-semibold uppercase text-slate-600">
                  <th className="border border-slate-200 px-2 py-1.5">Inherent \ Control</th>
                  <th className="border border-slate-200 px-2 py-1.5">Low (L)</th>
                  <th className="border border-slate-200 px-2 py-1.5">Medium (M)</th>
                  <th className="border border-slate-200 px-2 py-1.5">High (H)</th>
                </tr>
              </thead>
              <tbody className="font-mono text-[11px]">
                <tr>
                  <td className="border border-slate-200 bg-[#F8FAFC] px-2 py-1.5 font-semibold text-slate-700">High (H)</td>
                  <td className="border border-slate-200 bg-amber-50/70 px-2 py-1.5 text-amber-800">Cell A: H</td>
                  <td className="border border-slate-200 bg-rose-50/70 px-2 py-1.5 text-rose-700">Cell B: VH</td>
                  <td className="border border-slate-200 bg-red-50 px-2 py-1.5 font-bold text-red-700">Cell C: EH</td>
                </tr>
                <tr>
                  <td className="border border-slate-200 bg-[#F8FAFC] px-2 py-1.5 font-semibold text-slate-700">Medium (M)</td>
                  <td className="border border-slate-200 bg-sky-50/70 px-2 py-1.5 text-sky-800">Cell D: M</td>
                  <td className="border border-slate-200 bg-amber-50/70 px-2 py-1.5 text-amber-800">Cell E: H</td>
                  <td className="border border-slate-200 bg-rose-50/70 px-2 py-1.5 text-rose-700">Cell F: VH</td>
                </tr>
                <tr>
                  <td className="border border-slate-200 bg-[#F8FAFC] px-2 py-1.5 font-semibold text-slate-700">Low (L)</td>
                  <td className="border border-slate-200 bg-emerald-50/70 px-2 py-1.5 text-emerald-700">Cell G: L</td>
                  <td className="border border-slate-200 bg-sky-50/70 px-2 py-1.5 text-sky-800">Cell H: M</td>
                  <td className="border border-slate-200 bg-amber-50/70 px-2 py-1.5 text-amber-800">Cell I: H</td>
                </tr>
              </tbody>
            </table>
          </div>
        </div>
      )}

      {/* Saved Assessments flat table */}
      <div className="overflow-x-auto border border-slate-300 bg-white">
        <div className="border-b border-slate-300 bg-slate-100 px-3 py-1.5 text-[11px] font-bold uppercase text-slate-800">
          Saved Assessments ({eras.length})
        </div>
        <table className="min-w-full border-collapse text-xs">
          <thead>
            <tr className="bg-slate-50 text-left text-[11px] font-bold uppercase text-slate-600">
              <th className="border-b border-slate-300 px-3 py-1.5">ERA ID</th>
              <th className="border-b border-slate-300 px-3 py-1.5">Entity</th>
              <th className="border-b border-slate-300 px-3 py-1.5">FY</th>
              <th className="border-b border-slate-300 px-3 py-1.5">Inherent</th>
              <th className="border-b border-slate-300 px-3 py-1.5">Control</th>
              <th className="border-b border-slate-300 px-3 py-1.5">Matrix Cell</th>
              <th className="border-b border-slate-300 px-3 py-1.5">Cycle</th>
              <th className="border-b border-slate-300 px-3 py-1.5">Escalation</th>
              <th className="border-b border-slate-300 px-3 py-1.5">Sampling &amp; Man-Days</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {eras.length === 0 ? (
              <tr>
                <td colSpan={9} className="px-3 py-5 text-center text-slate-500">
                  No risk assessments saved yet.
                </td>
              </tr>
            ) : (
              eras.map((r) => (
                <tr key={r.display_id} className="hover:bg-slate-50">
                  <td className="px-3 py-1.5"><IdBadge id={r.display_id} /></td>
                  <td className="px-3 py-1.5 font-medium text-slate-900">{r.entity_name}</td>
                  <td className="px-3 py-1.5 font-mono text-[11px] text-slate-600">{r.financial_year}</td>
                  <td className="px-3 py-1.5 font-mono tabular-nums">{r.inherent_numeric_score} ({r.inherent_rating})</td>
                  <td className="px-3 py-1.5 font-mono tabular-nums">{r.control_numeric_score} ({r.control_rating})</td>
                  <td className="px-3 py-1.5 font-mono font-bold">
                    Cell {r.matrix_cell} ({r.composite_rating}){r.escalated_to_cell_c ? " ↗ Cell C" : ""}
                  </td>
                  <td className="px-3 py-1.5 font-mono tabular-nums">{r.cycle_months}m</td>
                  <td className="px-3 py-1.5 text-[11px] text-slate-700">{r.escalation_label}</td>
                  <td className="px-3 py-1.5 font-mono text-[11px] text-slate-700">{r.sampling_rule}</td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </AppShell>
  );
}
