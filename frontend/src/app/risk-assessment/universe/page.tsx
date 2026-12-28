"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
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
  weights_valid: boolean;
  parameters: MthParam[];
}

interface EraInputItem {
  param_number: number;
  score: number;
}

interface EraRow {
  id: number;
  display_id: string;
  entity_id: number;
  methodology_id: number;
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
  last_audited_quarter: string | null;
  next_scheduled_quarter: string;
  parameter_inputs_json: EraInputItem[];
}

interface RowCalc {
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
  escalation_label: string;
  sampling_rule: string;
  last_audited_quarter: string | null;
  next_scheduled_quarter: string;
  prior_inherent_score: string | null;
  prior_control_score: string | null;
}

const INH_PARAMS = [8, 2, 6, 3, 9] as const;
const CTL_PARAMS = [1, 4, 5, 7] as const;

const TABLE_1A = [
  { num: 8, name: "Volume of business and complexity of activities", weight: "35%", s1: "Low volume, limited activities and no critical system dependencies", s2: "Moderate volume, multiple activities and moderate system dependencies", s3: "High volume, complex activities or critical dependencies involving CBS, UPI, IMPS, digital banking etc." },
  { num: 2, name: "Proposed changes in business lines / focus", weight: "25%", s1: "No significant changes planned", s2: "Limited changes to existing products/services or moderate expansion", s3: "New business lines, significant product launches, major technology-enabled expansion or strategic transformation" },
  { num: 6, name: "Industry trends and environmental factors", weight: "15%", s1: "Stable environment with limited relevant external developments", s2: "Moderate industry changes, emerging threats or regulatory developments", s3: "Significant industry disruption, emerging cyber threats, material regulatory changes or substantial external dependencies" },
  { num: 3, name: "Significant change in management / key personnel", weight: "15%", s1: "Stable management and key personnel; no significant vacancies", s2: "Limited changes in key personnel or manageable resource gaps", s3: "Significant management turnover, critical vacancies, loss of key specialists or major organisational restructuring" },
  { num: 9, name: "Substantial performance variations from budget", weight: "10%", s1: "Variance <=10%", s2: "Variance above 10% and up to 25%", s3: "Variance above 25%" },
];

const TABLE_1B = [
  { num: 1, name: "Previous internal audit reports and compliance", weight: "35%", s1: "Zero Critical/High open OBS; zero repeat findings; CHK failure below 5%", s2: "1-2 High OBS open within 90 days; zero Critical OBS; CHK failure 5%-15%", s3: "Any Critical OBS OR 3 or more High OBS OR any repeat OBS OR CHK failure above 15%" },
  { num: 4, name: "Results of latest regulatory examination report", weight: "30%", s1: "Zero open RBI observations applicable to the entity", s2: "1-2 minor/procedural observations within closure timelines", s3: "Any major RBI observation OR any overdue actionable RBI observation" },
  { num: 5, name: "Reports of external auditors", weight: "20%", s1: "Zero open High-severity external audit observations", s2: "1-2 Medium-severity observations within closure timelines", s3: "Any High-severity observation OR overdue actionable Concurrent/IS/Cyber audit observation" },
  { num: 7, name: "Time elapsed since last audit", weight: "15%", s1: "12 months or less", s2: "More than 12 months and up to 24 months", s3: "More than 24 months or never audited" },
];

export default function UniverseScoringSheetPage() {
  const { financialYear } = useAuthStore();
  const [sheet, setSheet] = useState<"universe" | "thresholds">("universe");
  const [entities, setEntities] = useState<EntityRow[]>([]);
  const [mths, setMths] = useState<MthRow[]>([]);
  const [mthId, setMthId] = useState<number>(0);
  const [fy, setFy] = useState<string>(financialYear || "FY 2026-27");
  const [rowScores, setRowScores] = useState<Record<number, Record<number, number>>>({});
  const [rowQuarters, setRowQuarters] = useState<Record<number, string>>({});
  const [rowCalcs, setRowCalcs] = useState<Record<number, RowCalc>>({});
  const [savedEraIds, setSavedEraIds] = useState<Record<number, string>>({});
  const [savingId, setSavingId] = useState<number | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const loadAll = useCallback(() => {
    Promise.all([
      apiFetch<EntityRow[]>("/api/v1/entities"),
      apiFetch<MthRow[]>("/api/v1/methodologies"),
      apiFetch<EraRow[]>("/api/v1/eras"),
    ])
      .then(([ents, ms, eras]) => {
        setEntities([...ents].sort((a, b) => a.display_id.localeCompare(b.display_id)));
        setMths(ms);
        const preferred =
          ms.find((x) => x.weights_valid && x.status === "ACB_APPROVED_LOCKED") ??
          ms.find((x) => x.weights_valid) ??
          ms[0];
        if (preferred) setMthId((cur) => cur || preferred.id);

        const initScores: Record<number, Record<number, number>> = {};
        const initQuarters: Record<number, string> = {};
        const initCalcs: Record<number, RowCalc> = {};
        const initSaved: Record<number, string> = {};
        for (const ent of ents) {
          const d1 = !ent.last_closed_audit_date;
          initScores[ent.id] = { 8: 2, 2: 2, 6: 2, 3: 2, 9: 2, 1: d1 ? 3 : 2, 4: 2, 5: 2, 7: d1 ? 3 : 2 };
        }
        for (const era of eras) {
          if (era.financial_year !== fy) continue;
          if (initSaved[era.entity_id]) continue;
          initSaved[era.entity_id] = era.display_id;
          const sMap: Record<number, number> = { ...(initScores[era.entity_id] ?? {}) };
          for (const item of era.parameter_inputs_json ?? []) {
            sMap[item.param_number] = item.score;
          }
          initScores[era.entity_id] = sMap;
          if (era.last_audited_quarter) initQuarters[era.entity_id] = era.last_audited_quarter;
          initCalcs[era.entity_id] = {
            inherent_numeric_score: era.inherent_numeric_score,
            control_numeric_score: era.control_numeric_score,
            inherent_rating: era.inherent_rating,
            control_rating: era.control_rating,
            matrix_cell: era.matrix_cell,
            composite_rating: era.composite_rating,
            cycle_months: era.cycle_months,
            inherent_trend: era.inherent_trend,
            control_trend: era.control_trend,
            escalated_to_cell_c: era.escalated_to_cell_c,
            escalation_label: era.escalation_label,
            sampling_rule: era.sampling_rule,
            last_audited_quarter: era.last_audited_quarter,
            next_scheduled_quarter: era.next_scheduled_quarter,
            prior_inherent_score: null,
            prior_control_score: null,
          };
        }
        setRowScores(initScores);
        setRowQuarters(initQuarters);
        setRowCalcs(initCalcs);
        setSavedEraIds(initSaved);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load universe sheet."));
  }, [fy]);

  useEffect(() => {
    loadAll();
  }, [loadAll]);

  const activeMth = mths.find((m) => m.id === mthId) ?? mths[0] ?? null;

  async function previewRow(ent: EntityRow, scoresMap: Record<number, number>, qtr: string) {
    if (!activeMth || !activeMth.weights_valid) return;
    try {
      const calc = await apiFetch<RowCalc>("/api/v1/eras/preview", {
        method: "POST",
        body: JSON.stringify({
          entity_id: ent.id,
          methodology_id: activeMth.id,
          financial_year: fy,
          last_audited_quarter: qtr || null,
          scores: Object.entries(scoresMap).map(([k, v]) => ({ param_number: Number(k), score: v, raw_fact: "" })),
        }),
      });
      setRowCalcs((prev) => ({ ...prev, [ent.id]: calc }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Preview calculation failed.");
    }
  }

  async function onScoreChange(ent: EntityRow, paramNum: number, val: number) {
    const next = { ...(rowScores[ent.id] ?? {}), [paramNum]: val };
    setRowScores((prev) => ({ ...prev, [ent.id]: next }));
    await previewRow(ent, next, rowQuarters[ent.id] ?? "");
  }

  async function onQuarterChange(ent: EntityRow, qtr: string) {
    setRowQuarters((p) => ({ ...p, [ent.id]: qtr }));
    await previewRow(ent, rowScores[ent.id] ?? {}, qtr);
  }

  async function saveRow(ent: EntityRow) {
    if (!activeMth) return;
    setError(null);
    setMsg(null);
    setSavingId(ent.id);
    try {
      const scores = rowScores[ent.id] ?? {};
      const res = await apiFetch<RowCalc & { display_id: string }>("/api/v1/eras", {
        method: "POST",
        body: JSON.stringify({
          entity_id: ent.id,
          methodology_id: activeMth.id,
          financial_year: fy,
          last_audited_quarter: rowQuarters[ent.id] || null,
          scores: Object.entries(scores).map(([k, v]) => ({ param_number: Number(k), score: v, raw_fact: "" })),
        }),
      });
      setSavedEraIds((prev) => ({ ...prev, [ent.id]: res.display_id }));
      setRowCalcs((prev) => ({
        ...prev,
        [ent.id]: {
          inherent_numeric_score: res.inherent_numeric_score,
          control_numeric_score: res.control_numeric_score,
          inherent_rating: res.inherent_rating,
          control_rating: res.control_rating,
          matrix_cell: res.matrix_cell,
          composite_rating: res.composite_rating,
          cycle_months: res.cycle_months,
          inherent_trend: res.inherent_trend,
          control_trend: res.control_trend,
          escalated_to_cell_c: res.escalated_to_cell_c,
          escalation_label: res.escalation_label,
          sampling_rule: res.sampling_rule,
          last_audited_quarter: res.last_audited_quarter,
          next_scheduled_quarter: res.next_scheduled_quarter,
          prior_inherent_score: null,
          prior_control_score: null,
        },
      }));
      setMsg(`Saved ${res.display_id} for ${ent.entity_name} → Cell ${res.matrix_cell} (${res.composite_rating}).`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save ERA.");
    } finally {
      setSavingId(null);
    }
  }

  return (
    <AppShell>
      {/* Flat spreadsheet top bar */}
      <div className="mb-2 flex flex-wrap items-center justify-between gap-2 border-b border-slate-300 pb-2">
        <div>
          <h1 className="text-sm font-bold text-[#1B365D]">
            RBI RBIA Audit Universe &amp; Dynamic Risk Assessment Engine
          </h1>
          <p className="font-mono text-[10px] text-slate-600">
            Exact replica of RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx · Pure Decimal backend calculations
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <button
            type="button"
            onClick={() => setSheet("universe")}
            className={`h-8 border px-3 text-[11px] font-bold ${sheet === "universe" ? "border-[#1B365D] bg-[#1B365D] text-white" : "border-slate-300 bg-white text-slate-800 hover:bg-slate-50"}`}
          >
            Audit_Universe_RBIA
          </button>
          <button
            type="button"
            onClick={() => setSheet("thresholds")}
            className={`h-8 border px-3 text-[11px] font-bold ${sheet === "thresholds" ? "border-[#1B365D] bg-[#1B365D] text-white" : "border-slate-300 bg-white text-slate-800 hover:bg-slate-50"}`}
          >
            Methodology_Thresholds
          </button>
          <Link
            href="/risk-assessment"
            className="inline-flex h-8 items-center border border-slate-300 bg-white px-2.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
          >
            Single ERA Form
          </Link>
        </div>
      </div>

      {error && <div className="mb-2 border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}
      {msg && <div className="mb-2 border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>}

      {sheet === "universe" ? (
        <>
          <div className="mb-2 flex flex-wrap items-center gap-3 border border-slate-300 bg-slate-50 px-3 py-1.5 text-xs">
            <label className="flex items-center gap-1.5">
              <span className="text-[10px] font-bold uppercase text-slate-600">Methodology</span>
              <select
                value={mthId}
                onChange={(e) => setMthId(Number(e.target.value))}
                className="h-7 border border-slate-300 bg-white px-2 text-xs"
              >
                {mths.map((m) => (
                  <option key={m.id} value={m.id}>
                    v{m.version}.0 — {m.name} [{m.status}]
                  </option>
                ))}
              </select>
            </label>
            <label className="flex items-center gap-1.5">
              <span className="text-[10px] font-bold uppercase text-slate-600">FY</span>
              <input
                value={fy}
                onChange={(e) => setFy(e.target.value)}
                className="h-7 w-28 border border-slate-300 bg-white px-2 font-mono text-xs"
              />
            </label>
            <span className="font-mono text-[10px] text-slate-600">
              {entities.length} Entities · Select 1–3 scores to live-calculate via backend Decimal engine
            </span>
          </div>

          <div className="max-h-[calc(100vh-230px)] w-full max-w-full overflow-auto border border-slate-400 bg-white">
            <table className="min-w-max border-collapse text-[11px]">
              <thead className="sticky top-0 z-20">
                <tr className="text-center text-[10px] font-bold uppercase tracking-wide text-white">
                  <th colSpan={4} className="border border-slate-500 bg-[#1B365D] px-2 py-1.5">
                    1. Auditable Entity &amp; Executive Summary
                  </th>
                  <th colSpan={9} className="border border-slate-500 bg-[#1E4E3D] px-2 py-1.5">
                    2. Inherent Risk Assessment (RBI Para 22 Parameters)
                  </th>
                  <th colSpan={8} className="border border-slate-500 bg-[#1A365D] px-2 py-1.5">
                    3. Control Risk Assessment (RBI Para 22 Parameters)
                  </th>
                  <th colSpan={6} className="border border-slate-500 bg-[#4A2545] px-2 py-1.5">
                    4. Matrix Cell, Escalation &amp; Execution Triggers
                  </th>
                </tr>
                <tr className="text-center text-[10px] font-semibold text-white">
                  {/* Group 1 */}
                  <th className="sticky left-0 z-30 min-w-[210px] border border-slate-400 bg-[#1B365D] px-2 py-1.5 text-left">Auditable Entity</th>
                  <th className="min-w-[140px] border border-slate-400 bg-[#1B365D] px-2 py-1.5">Entity ID</th>
                  <th className="min-w-[78px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Composite<br />Rating</th>
                  <th className="min-w-[82px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Audit Cycle<br />(Policy)</th>
                  {/* Group 2 */}
                  <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">P8<br />(35%)</th>
                  <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">P2<br />(25%)</th>
                  <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">P6<br />(15%)</th>
                  <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">P3<br />(15%)</th>
                  <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">P9<br />(10%)</th>
                  <th className="w-20 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Inherent<br />Score</th>
                  <th className="w-14 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Rating<br />H/M/L</th>
                  <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Prior Yr<br />Score</th>
                  <th className="w-20 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Trend</th>
                  {/* Group 3 */}
                  <th className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">P1<br />(35%)</th>
                  <th className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">P4<br />(30%)</th>
                  <th className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">P5<br />(20%)</th>
                  <th className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">P7<br />(15%)</th>
                  <th className="w-20 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Control<br />Score</th>
                  <th className="w-14 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Rating<br />H/M/L</th>
                  <th className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Prior Yr<br />Score</th>
                  <th className="w-20 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Trend</th>
                  {/* Group 4 */}
                  <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Matrix<br />Cell</th>
                  <th className="min-w-[190px] border border-slate-400 bg-[#4A2545] px-2 py-1.5">RBI Cell C Urgency Escalation</th>
                  <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Last Qtr<br />(Q1–Q4)</th>
                  <th className="min-w-[120px] border border-slate-400 bg-[#4A2545] px-1.5 py-1.5">Next Qtr<br />(Roll-Fwd)</th>
                  <th className="min-w-[220px] border border-slate-400 bg-[#4A2545] px-2 py-1.5">Sampling &amp; Man-Day Rule</th>
                  <th className="w-20 border border-slate-400 bg-[#4A2545] px-1.5 py-1.5">Action</th>
                </tr>
              </thead>
              <tbody>
                {entities.map((ent) => {
                  const s = rowScores[ent.id] ?? {};
                  const c = rowCalcs[ent.id];
                  const savedId = savedEraIds[ent.id];
                  const lastQ = rowQuarters[ent.id] ?? "";
                  const day1 = !ent.last_closed_audit_date;
                  return (
                    <tr key={ent.id} className="hover:bg-slate-50/70">
                      <td className="sticky left-0 z-10 border border-slate-300 bg-white px-2 py-1 font-medium text-slate-900">
                        {ent.entity_name}
                      </td>
                      <td className="border border-slate-300 bg-slate-50 px-2 py-1 font-mono text-[10px] text-slate-700">
                        {ent.display_id}
                      </td>
                      <td className="border border-slate-300 bg-[#FAF5FF] px-1.5 py-1 text-center font-mono font-bold text-[#4A2545]">
                        {c?.composite_rating ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#FAF5FF] px-1.5 py-1 text-center font-mono tabular-nums text-slate-800">
                        {c ? `${c.cycle_months} Months` : "—"}
                      </td>
                      {/* Inherent inputs */}
                      {INH_PARAMS.map((pn) => (
                        <td key={pn} className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                          <select
                            value={s[pn] ?? 2}
                            onChange={(e) => onScoreChange(ent, pn, Number(e.target.value))}
                            className="h-6 w-12 border border-slate-300 bg-white text-center font-mono text-[11px]"
                          >
                            <option value={1}>1</option>
                            <option value={2}>2</option>
                            <option value={3}>3</option>
                          </select>
                        </td>
                      ))}
                      <td className="border border-slate-300 bg-[#E6F4EA] px-1.5 py-1 text-center font-mono font-bold tabular-nums text-[#1E4E3D]">
                        {c?.inherent_numeric_score ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#E6F4EA] px-1 py-1 text-center font-mono font-bold text-[#1E4E3D]">
                        {c?.inherent_rating ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#FFFBEB] px-1 py-1 text-center font-mono tabular-nums text-slate-700">
                        {c?.prior_inherent_score ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#E6F4EA] px-1 py-1 text-center font-mono text-[10px] text-[#1E4E3D]">
                        {c?.inherent_trend ?? "—"}
                      </td>
                      {/* Control inputs */}
                      {CTL_PARAMS.map((pn) => {
                        const locked = day1 && (pn === 1 || pn === 7);
                        return (
                          <td key={pn} className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                            {locked ? (
                              <span title="Day-1 unaudited default" className="font-mono font-bold text-amber-900">3*</span>
                            ) : (
                              <select
                                value={s[pn] ?? 2}
                                onChange={(e) => onScoreChange(ent, pn, Number(e.target.value))}
                                className="h-6 w-12 border border-slate-300 bg-white text-center font-mono text-[11px]"
                              >
                                <option value={1}>1</option>
                                <option value={2}>2</option>
                                <option value={3}>3</option>
                              </select>
                            )}
                          </td>
                        );
                      })}
                      <td className="border border-slate-300 bg-[#EBF8FF] px-1.5 py-1 text-center font-mono font-bold tabular-nums text-[#1A365D]">
                        {c?.control_numeric_score ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#EBF8FF] px-1 py-1 text-center font-mono font-bold text-[#1A365D]">
                        {c?.control_rating ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#FFFBEB] px-1 py-1 text-center font-mono tabular-nums text-slate-700">
                        {c?.prior_control_score ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#EBF8FF] px-1 py-1 text-center font-mono text-[10px] text-[#1A365D]">
                        {c?.control_trend ?? "—"}
                      </td>
                      {/* Group 4 */}
                      <td className="border border-slate-300 bg-[#FAF5FF] px-1.5 py-1 text-center font-mono font-bold text-[#4A2545]">
                        {c ? `Cell ${c.matrix_cell}` : "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#FAF5FF] px-2 py-1 text-[10px] text-slate-800">
                        {c?.escalation_label ?? "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                        <select
                          value={lastQ}
                          onChange={(e) => onQuarterChange(ent, e.target.value)}
                          className="h-6 w-14 border border-slate-300 bg-white text-center font-mono text-[10px]"
                        >
                          <option value="">—</option>
                          <option value="Q1">Q1</option>
                          <option value="Q2">Q2</option>
                          <option value="Q3">Q3</option>
                          <option value="Q4">Q4</option>
                        </select>
                      </td>
                      <td className="border border-slate-300 bg-[#FAF5FF] px-1.5 py-1 text-center font-mono text-[10px] text-slate-800">
                        {c ? c.next_scheduled_quarter : "—"}
                      </td>
                      <td className="border border-slate-300 bg-[#FAF5FF] px-2 py-1 font-mono text-[10px] text-slate-800">
                        {c?.sampling_rule ?? "—"}
                      </td>
                      <td className="border border-slate-300 px-1 py-0.5 text-center">
                        {savedId ? (
                          <span title={savedId} className="font-mono text-[10px] font-semibold text-emerald-800">
                            Saved
                          </span>
                        ) : (
                          <button
                            type="button"
                            disabled={savingId === ent.id || !activeMth?.weights_valid || activeMth?.status !== "ACB_APPROVED_LOCKED"}
                            onClick={() => saveRow(ent)}
                            className="h-6 border border-[#1B365D] bg-[#1B365D] px-2 text-[10px] font-semibold text-white hover:bg-[#0F2540] disabled:opacity-40"
                          >
                            {savingId === ent.id ? "…" : "Save"}
                          </button>
                        )}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-1.5 font-mono text-[10px] text-slate-500">
            * Day-1 unaudited entity: P1 &amp; P7 automatically default to Score 3 (High) on the backend.
          </p>
        </>
      ) : (
        <div className="space-y-4">
          {/* Table 1A */}
          <div className="overflow-x-auto border border-slate-400 bg-white">
            <div className="border-b border-slate-400 bg-[#1E4E3D] px-3 py-1.5 text-xs font-bold uppercase text-white">
              TABLE 1A: INHERENT RISK METHODOLOGY - QUANTITATIVE SCORING THRESHOLDS &amp; WEIGHTS
            </div>
            <table className="min-w-full border-collapse text-xs">
              <thead>
                <tr className="bg-slate-100 text-left text-[11px] font-bold text-slate-900">
                  <th className="w-20 border border-slate-300 px-2.5 py-2">Param #</th>
                  <th className="min-w-[240px] border border-slate-300 px-2.5 py-2">RBI Paragraph 22 Parameter</th>
                  <th className="w-20 border border-slate-300 px-2.5 py-2 text-center">Weight</th>
                  <th className="border border-slate-300 px-2.5 py-2">Score 1 - Low</th>
                  <th className="border border-slate-300 px-2.5 py-2">Score 2 - Medium</th>
                  <th className="border border-slate-300 px-2.5 py-2">Score 3 - High</th>
                </tr>
              </thead>
              <tbody>
                {TABLE_1A.map((r) => (
                  <tr key={r.num} className="hover:bg-[#E6F4EA]/30">
                    <td className="border border-slate-300 px-2.5 py-2 text-center font-mono font-bold">{r.num}</td>
                    <td className="border border-slate-300 px-2.5 py-2 font-medium text-slate-900">{r.name}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-center font-mono font-bold">{r.weight}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.s1}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.s2}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.s3}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Table 1B */}
          <div className="overflow-x-auto border border-slate-400 bg-white">
            <div className="border-b border-slate-400 bg-[#1A365D] px-3 py-1.5 text-xs font-bold uppercase text-white">
              TABLE 1B: CONTROL RISK METHODOLOGY - QUANTITATIVE SCORING THRESHOLDS &amp; WEIGHTS
            </div>
            <table className="min-w-full border-collapse text-xs">
              <thead>
                <tr className="bg-slate-100 text-left text-[11px] font-bold text-slate-900">
                  <th className="w-20 border border-slate-300 px-2.5 py-2">Param #</th>
                  <th className="min-w-[240px] border border-slate-300 px-2.5 py-2">RBI Paragraph 22 Parameter</th>
                  <th className="w-20 border border-slate-300 px-2.5 py-2 text-center">Weight</th>
                  <th className="border border-slate-300 px-2.5 py-2">Score 1 - Strong Controls / Low Risk</th>
                  <th className="border border-slate-300 px-2.5 py-2">Score 2 - Moderate Controls / Medium Risk</th>
                  <th className="border border-slate-300 px-2.5 py-2">Score 3 - Weak Controls / High Risk</th>
                </tr>
              </thead>
              <tbody>
                {TABLE_1B.map((r) => (
                  <tr key={r.num} className="hover:bg-[#EBF8FF]/40">
                    <td className="border border-slate-300 px-2.5 py-2 text-center font-mono font-bold">{r.num}</td>
                    <td className="border border-slate-300 px-2.5 py-2 font-medium text-slate-900">{r.name}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-center font-mono font-bold">{r.weight}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.s1}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.s2}</td>
                    <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.s3}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>

          {/* Table 2 */}
          <div className="overflow-x-auto border border-slate-400 bg-white">
            <div className="border-b border-slate-400 bg-[#4A2545] px-3 py-1.5 text-xs font-bold uppercase text-white">
              TABLE 2: SCORE CLASSIFICATION &amp; RBI 9-CELL RISK EXPOSURE MATRIX
            </div>
            <div className="grid gap-4 p-3 lg:grid-cols-12">
              <table className="w-full border-collapse text-xs lg:col-span-3">
                <thead>
                  <tr className="bg-[#1B365D] text-left text-[11px] font-bold text-white">
                    <th className="border border-slate-400 px-2.5 py-1.5">Weighted Score Range</th>
                    <th className="border border-slate-400 px-2.5 py-1.5">Rating</th>
                  </tr>
                </thead>
                <tbody className="font-mono tabular-nums">
                  <tr>
                    <td className="border border-slate-300 px-2.5 py-1.5">1.00 - 1.66</td>
                    <td className="border border-slate-300 px-2.5 py-1.5 font-semibold text-emerald-800">Low (L)</td>
                  </tr>
                  <tr>
                    <td className="border border-slate-300 px-2.5 py-1.5">1.67 - 2.33</td>
                    <td className="border border-slate-300 px-2.5 py-1.5 font-semibold text-amber-800">Medium (M)</td>
                  </tr>
                  <tr>
                    <td className="border border-slate-300 px-2.5 py-1.5">2.34 - 3.00</td>
                    <td className="border border-slate-300 px-2.5 py-1.5 font-semibold text-rose-800">High (H)</td>
                  </tr>
                </tbody>
              </table>

              <table className="w-full border-collapse text-xs lg:col-span-6">
                <thead>
                  <tr className="bg-[#4A2545] text-left text-[11px] font-bold text-white">
                    <th className="border border-slate-400 px-2.5 py-1.5">Inherent \ Control</th>
                    <th className="border border-slate-400 px-2.5 py-1.5">Low Control Risk (L)</th>
                    <th className="border border-slate-400 px-2.5 py-1.5">Medium Control Risk (M)</th>
                    <th className="border border-slate-400 px-2.5 py-1.5">High Control Risk (H)</th>
                  </tr>
                </thead>
                <tbody className="font-mono text-[11px]">
                  <tr>
                    <td className="border border-slate-300 bg-slate-50 px-2.5 py-1.5 font-bold">High Inherent Risk (H)</td>
                    <td className="border border-slate-300 px-2.5 py-1.5">Cell A: High Risk (H)</td>
                    <td className="border border-slate-300 px-2.5 py-1.5">Cell B: Very High Risk (VH)</td>
                    <td className="border border-slate-300 bg-rose-50 px-2.5 py-1.5 font-bold text-rose-900">Cell C: Extremely High Risk (EH)</td>
                  </tr>
                  <tr>
                    <td className="border border-slate-300 bg-slate-50 px-2.5 py-1.5 font-bold">Medium Inherent Risk (M)</td>
                    <td className="border border-slate-300 px-2.5 py-1.5">Cell D: Medium Risk (M)</td>
                    <td className="border border-slate-300 px-2.5 py-1.5">Cell E: High Risk (H)</td>
                    <td className="border border-slate-300 px-2.5 py-1.5">Cell F: Very High Risk (VH)</td>
                  </tr>
                  <tr>
                    <td className="border border-slate-300 bg-slate-50 px-2.5 py-1.5 font-bold">Low Inherent Risk (L)</td>
                    <td className="border border-slate-300 bg-emerald-50 px-2.5 py-1.5">Cell G: Low Risk (L)</td>
                    <td className="border border-slate-300 px-2.5 py-1.5">Cell H: Medium Risk (M)</td>
                    <td className="border border-slate-300 px-2.5 py-1.5">Cell I: High Risk (H)</td>
                  </tr>
                </tbody>
              </table>

              <div className="grid grid-cols-2 gap-2 lg:col-span-3">
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="bg-[#1B365D] text-center text-[11px] font-bold text-white">
                      <th className="border border-slate-400 px-2 py-1.5">Score Options</th>
                    </tr>
                  </thead>
                  <tbody className="text-center font-mono">
                    <tr><td className="border border-slate-300 py-1.5">1</td></tr>
                    <tr><td className="border border-slate-300 py-1.5">2</td></tr>
                    <tr><td className="border border-slate-300 py-1.5">3</td></tr>
                  </tbody>
                </table>
                <table className="w-full border-collapse text-xs">
                  <thead>
                    <tr className="bg-[#1B365D] text-center text-[11px] font-bold text-white">
                      <th className="border border-slate-400 px-2 py-1.5">Quarters</th>
                    </tr>
                  </thead>
                  <tbody className="text-center font-mono">
                    <tr><td className="border border-slate-300 py-1">Q1</td></tr>
                    <tr><td className="border border-slate-300 py-1">Q2</td></tr>
                    <tr><td className="border border-slate-300 py-1">Q3</td></tr>
                    <tr><td className="border border-slate-300 py-1">Q4</td></tr>
                  </tbody>
                </table>
              </div>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
