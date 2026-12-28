"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import { isReadOnlyRole } from "@/lib/rbac";
import {
  getSavedV10Fy,
  saveV10Fy,
  type V10MatrixCellConfig,
  type V10TableParam,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

const MATRIX_GRID_KEYS = [
  { rowLabel: "High Inherent Risk (H)", keys: ["Cell A", "Cell B", "Cell C"] },
  { rowLabel: "Medium Inherent Risk (M)", keys: ["Cell D", "Cell E", "Cell F"] },
  { rowLabel: "Low Inherent Risk (L)", keys: ["Cell G", "Cell H", "Cell I"] },
];

const RATING_LABELS: Record<string, string> = {
  EH: "Extremely High Risk (EH)",
  VH: "Very High Risk (VH)",
  H: "High Risk (H)",
  M: "Medium Risk (M)",
  L: "Low Risk (L)",
};

export default function UniverseMethodologyPage() {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);

  const [activeFy, setActiveFy] = useState("FY 2728");
  const [wb, setWb] = useState<V10Workbook | null>(null);

  // Editable local draft state for ALL tables
  const [t1a, setT1a] = useState<V10TableParam[]>([]);
  const [t1b, setT1b] = useState<V10TableParam[]>([]);
  const [lowMax, setLowMax] = useState("1.66");
  const [medMax, setMedMax] = useState("2.33");
  const [matrixCells, setMatrixCells] = useState<Record<string, V10MatrixCellConfig>>({});
  const [dirty, setDirty] = useState(false);

  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const hydrateFromWb = useCallback((data: V10Workbook) => {
    setWb(data);
    setT1a(data.methodology.table_1a.map((r) => ({ ...r })));
    setT1b(data.methodology.table_1b.map((r) => ({ ...r })));
    setLowMax(data.methodology.cutoff_low_max);
    setMedMax(data.methodology.cutoff_medium_max);
    const mcCopy: Record<string, V10MatrixCellConfig> = {};
    for (const [k, v] of Object.entries(data.methodology.matrix_cells)) {
      mcCopy[k] = { ...v };
    }
    setMatrixCells(mcCopy);
    setDirty(false);
  }, []);

  const load = useCallback(async (fy: string) => {
    setError(null);
    try {
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/workbook?active_fy=${encodeURIComponent(fy)}`);
      hydrateFromWb(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load methodology thresholds.");
    }
  }, [hydrateFromWb]);

  useEffect(() => {
    const initial = getSavedV10Fy();
    setActiveFy(initial);
    load(initial);
  }, [load]);

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    load(nextFy);
  }

  function updateParam(
    axis: "1a" | "1b",
    idx: number,
    field: keyof V10TableParam,
    value: string | number
  ) {
    setDirty(true);
    setMsg(null);
    const setter = axis === "1a" ? setT1a : setT1b;
    setter((prev) =>
      prev.map((row, i) => (i === idx ? { ...row, [field]: value } : row))
    );
  }

  function updateMatrixCell(cellKey: string, field: "code" | "cycle_months" | "label", value: string | number) {
    setDirty(true);
    setMsg(null);
    setMatrixCells((prev) => {
      const cur = prev[cellKey];
      if (!cur) return prev;
      const next: V10MatrixCellConfig = { ...cur, [field]: value };
      if (field === "code" && typeof value === "string" && RATING_LABELS[value]) {
        next.label = RATING_LABELS[value];
      }
      return { ...prev, [cellKey]: next };
    });
  }

  const sum1a = Math.round(t1a.reduce((acc, r) => acc + (Number.isFinite(Number(r.weight_num)) ? Number(r.weight_num) : 0), 0) * 100) / 100;
  const sum1b = Math.round(t1b.reduce((acc, r) => acc + (Number.isFinite(Number(r.weight_num)) ? Number(r.weight_num) : 0), 0) * 100) / 100;
  const loNum = Number(lowMax);
  const medNum = Number(medMax);
  const cutoffsValid = Number.isFinite(loNum) && Number.isFinite(medNum) && loNum >= 1 && medNum < 3 && loNum < medNum;
  const canSave = !readOnly && sum1a === 100 && sum1b === 100 && cutoffsValid && !saving;

  async function onSaveAndRecompute() {
    if (!canSave) return;
    setSaving(true);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/methodology?active_fy=${encodeURIComponent(activeFy)}`,
        {
          method: "PUT",
          body: JSON.stringify({
            table_1a: t1a.map((r) => ({
              param_number: r.param_number,
              parameter: r.parameter,
              weight_num: Number(r.weight_num),
              score_1: r.score_1,
              score_2: r.score_2,
              score_3: r.score_3,
            })),
            table_1b: t1b.map((r) => ({
              param_number: r.param_number,
              parameter: r.parameter,
              weight_num: Number(r.weight_num),
              score_1: r.score_1,
              score_2: r.score_2,
              score_3: r.score_3,
            })),
            cutoff_low_max: loNum.toFixed(2),
            cutoff_medium_max: medNum.toFixed(2),
            matrix_cells: matrixCells,
          }),
        }
      );
      hydrateFromWb(data);
      const rc = data.methodology.summary.rating_counts;
      setMsg(
        `Saved methodology & recomputed all ${data.methodology.summary.total_entities} entities → EH:${rc.EH ?? 0} VH:${rc.VH ?? 0} H:${rc.H ?? 0} M:${rc.M ?? 0} L:${rc.L ?? 0} · Active Plan Due: ${data.annual_plan.total_due}.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save methodology.");
    } finally {
      setSaving(false);
    }
  }

  async function onResetDefaults() {
    if (role !== "HIA_CAE") return;
    if (!window.confirm("Reset Table 1A, Table 1B, cutoffs, and Matrix back to RBI v10 defaults?")) return;
    setSaving(true);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/methodology/reset?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "POST" }
      );
      hydrateFromWb(data);
      setMsg("Restored RBI v10 default weights, thresholds, cutoffs, and matrix, and recomputed the entire Universe.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reset defaults.");
    } finally {
      setSaving(false);
    }
  }

  const m = wb?.methodology;
  const rc = m?.summary.rating_counts ?? {};
  const fyCounts = m?.summary.fy_counts ?? {};

  return (
    <AppShell>
      <div className="mb-3 flex flex-wrap items-center justify-between gap-2 border border-[#1B365D] bg-[#1B365D] px-3 py-2 text-white">
        <div>
          <h1 className="text-xs font-bold uppercase tracking-wide">
            RBI RBIA Scoring Methodology, Thresholds &amp; Audit Plan Generator
          </h1>
          <p className="text-[10px] text-sky-100">
            Edit any weight (%), threshold description, score cutoff, or matrix cell — saving immediately recomputes Audit Universe, Annual Audit Plan &amp; Period Ledger.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {!readOnly && (
            <button
              type="button"
              disabled={!canSave}
              onClick={onSaveAndRecompute}
              className="h-7 rounded border border-emerald-300 bg-emerald-600 px-3 text-[11px] font-bold text-white hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {saving ? "Recomputing…" : dirty ? "Save & Recompute Universe *" : "Save & Recompute Universe"}
            </button>
          )}
          {role === "HIA_CAE" && (
            <button
              type="button"
              disabled={saving}
              onClick={onResetDefaults}
              className="h-7 rounded border border-white/30 bg-white/10 px-2.5 text-[11px] font-semibold text-white hover:bg-white/20 disabled:opacity-40"
            >
              Reset Defaults
            </button>
          )}
        </div>
      </div>

      {error && <div className="mb-3 border border-rose-300 bg-rose-50 px-3 py-2 text-xs text-rose-900">{error}</div>}
      {msg && <div className="mb-3 border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs text-emerald-900">{msg}</div>}

      <div className="space-y-4">
        {/* Table 1A — Editable */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-400 bg-[#1E4E3D] px-3 py-1.5 text-xs font-bold uppercase text-white">
            <span>Table 1A: Inherent Risk Methodology - Quantitative Scoring Thresholds &amp; Weights</span>
            <span className={`rounded px-2 py-0.5 font-mono text-[11px] ${sum1a === 100 ? "bg-emerald-200 text-emerald-950" : "bg-rose-200 text-rose-950"}`}>
              Total: {sum1a}% {sum1a === 100 ? "✓" : "(must equal 100%)"}
            </span>
          </div>
          <table className="min-w-full border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100 text-left text-[11px] font-bold text-slate-900">
                <th className="w-16 border border-slate-300 px-2 py-2 text-center">Param #</th>
                <th className="min-w-[210px] border border-slate-300 px-2 py-2">RBI Paragraph 22 Parameter</th>
                <th className="w-24 border border-slate-300 px-2 py-2 text-center">Weight (%)</th>
                <th className="min-w-[180px] border border-slate-300 px-2 py-2">Score 1 - Low</th>
                <th className="min-w-[180px] border border-slate-300 px-2 py-2">Score 2 - Medium</th>
                <th className="min-w-[180px] border border-slate-300 px-2 py-2">Score 3 - High</th>
              </tr>
            </thead>
            <tbody>
              {t1a.map((r, idx) => (
                <tr key={r.param_number} className="align-top hover:bg-[#E6F4EA]/30">
                  <td className="border border-slate-300 px-2 py-2 text-center font-mono font-bold">{r.param_number}</td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.parameter}
                      onChange={(e) => updateParam("1a", idx, "parameter", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] font-medium text-slate-900 focus:border-[#1E4E3D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                  <td className="border border-slate-300 bg-[#E6F4EA] p-1 text-center">
                    <div className="flex items-center justify-center gap-0.5">
                      <input
                        disabled={readOnly}
                        type="number"
                        step="1"
                        min={0}
                        max={100}
                        value={r.weight_num}
                        onChange={(e) => updateParam("1a", idx, "weight_num", e.target.value === "" ? 0 : Number(e.target.value))}
                        className="h-8 w-14 border border-emerald-400 bg-white text-center font-mono text-xs font-bold text-[#1E4E3D] focus:border-[#1E4E3D] focus:outline-none disabled:bg-transparent"
                      />
                      <span className="font-mono text-[11px] font-bold text-[#1E4E3D]">%</span>
                    </div>
                  </td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.score_1}
                      onChange={(e) => updateParam("1a", idx, "score_1", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] text-slate-800 focus:border-[#1E4E3D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.score_2}
                      onChange={(e) => updateParam("1a", idx, "score_2", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] text-slate-800 focus:border-[#1E4E3D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.score_3}
                      onChange={(e) => updateParam("1a", idx, "score_3", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] text-slate-800 focus:border-[#1E4E3D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Table 1B — Editable */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-400 bg-[#1A365D] px-3 py-1.5 text-xs font-bold uppercase text-white">
            <span>Table 1B: Control Risk Methodology - Quantitative Scoring Thresholds &amp; Weights</span>
            <span className={`rounded px-2 py-0.5 font-mono text-[11px] ${sum1b === 100 ? "bg-emerald-200 text-emerald-950" : "bg-rose-200 text-rose-950"}`}>
              Total: {sum1b}% {sum1b === 100 ? "✓" : "(must equal 100%)"}
            </span>
          </div>
          <table className="min-w-full border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100 text-left text-[11px] font-bold text-slate-900">
                <th className="w-16 border border-slate-300 px-2 py-2 text-center">Param #</th>
                <th className="min-w-[210px] border border-slate-300 px-2 py-2">RBI Paragraph 22 Parameter</th>
                <th className="w-24 border border-slate-300 px-2 py-2 text-center">Weight (%)</th>
                <th className="min-w-[180px] border border-slate-300 px-2 py-2">Score 1 - Strong Controls / Low Risk</th>
                <th className="min-w-[180px] border border-slate-300 px-2 py-2">Score 2 - Moderate Controls / Medium Risk</th>
                <th className="min-w-[180px] border border-slate-300 px-2 py-2">Score 3 - Weak Controls / High Risk</th>
              </tr>
            </thead>
            <tbody>
              {t1b.map((r, idx) => (
                <tr key={r.param_number} className="align-top hover:bg-[#EBF8FF]/40">
                  <td className="border border-slate-300 px-2 py-2 text-center font-mono font-bold">{r.param_number}</td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.parameter}
                      onChange={(e) => updateParam("1b", idx, "parameter", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] font-medium text-slate-900 focus:border-[#1A365D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                  <td className="border border-slate-300 bg-[#EBF8FF] p-1 text-center">
                    <div className="flex items-center justify-center gap-0.5">
                      <input
                        disabled={readOnly}
                        type="number"
                        step="1"
                        min={0}
                        max={100}
                        value={r.weight_num}
                        onChange={(e) => updateParam("1b", idx, "weight_num", e.target.value === "" ? 0 : Number(e.target.value))}
                        className="h-8 w-14 border border-sky-400 bg-white text-center font-mono text-xs font-bold text-[#1A365D] focus:border-[#1A365D] focus:outline-none disabled:bg-transparent"
                      />
                      <span className="font-mono text-[11px] font-bold text-[#1A365D]">%</span>
                    </div>
                  </td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.score_1}
                      onChange={(e) => updateParam("1b", idx, "score_1", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] text-slate-800 focus:border-[#1A365D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.score_2}
                      onChange={(e) => updateParam("1b", idx, "score_2", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] text-slate-800 focus:border-[#1A365D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                  <td className="border border-slate-300 p-1">
                    <textarea
                      disabled={readOnly}
                      rows={2}
                      value={r.score_3}
                      onChange={(e) => updateParam("1b", idx, "score_3", e.target.value)}
                      className="w-full resize-y border border-slate-200 bg-[#FFFBEB] px-1.5 py-1 text-[11px] text-slate-800 focus:border-[#1A365D] focus:bg-white focus:outline-none disabled:bg-transparent"
                    />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Table 2 — Editable Cutoffs & 9-Cell Matrix */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-400 bg-[#4A2545] px-3 py-1.5 text-xs font-bold uppercase text-white">
            <span>Table 2: Score Classification Cutoffs &amp; RBI 9-Cell Risk Exposure Matrix</span>
            {!cutoffsValid && (
              <span className="rounded bg-rose-200 px-2 py-0.5 font-mono text-[11px] text-rose-950">
                Invalid cutoffs: require 1.00 ≤ Low Max &lt; Medium Max &lt; 3.00
              </span>
            )}
          </div>
          <div className="grid gap-4 p-3 lg:grid-cols-12">
            <table className="w-full border-collapse text-xs lg:col-span-4">
              <thead>
                <tr className="bg-[#1B365D] text-left text-[11px] font-bold text-white">
                  <th className="border border-slate-400 px-2.5 py-1.5">Weighted Score Range</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">Max Cutoff</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">Rating</th>
                </tr>
              </thead>
              <tbody className="font-mono tabular-nums">
                <tr>
                  <td className="border border-slate-300 px-2.5 py-1.5">
                    1.00 - {Number.isFinite(loNum) ? loNum.toFixed(2) : "—"}
                  </td>
                  <td className="border border-slate-300 bg-[#FFFBEB] p-1">
                    <input
                      disabled={readOnly}
                      type="number"
                      step="0.01"
                      min="1.00"
                      max="2.98"
                      value={lowMax}
                      onChange={(e) => { setLowMax(e.target.value); setDirty(true); setMsg(null); }}
                      className="h-7 w-20 border border-slate-300 bg-white px-1.5 text-center font-mono text-xs font-bold"
                    />
                  </td>
                  <td className="border border-slate-300 px-2.5 py-1.5 font-semibold text-emerald-800">Low (L)</td>
                </tr>
                <tr>
                  <td className="border border-slate-300 px-2.5 py-1.5">
                    {Number.isFinite(loNum) ? (loNum + 0.01).toFixed(2) : "—"} - {Number.isFinite(medNum) ? medNum.toFixed(2) : "—"}
                  </td>
                  <td className="border border-slate-300 bg-[#FFFBEB] p-1">
                    <input
                      disabled={readOnly}
                      type="number"
                      step="0.01"
                      min="1.01"
                      max="2.99"
                      value={medMax}
                      onChange={(e) => { setMedMax(e.target.value); setDirty(true); setMsg(null); }}
                      className="h-7 w-20 border border-slate-300 bg-white px-1.5 text-center font-mono text-xs font-bold"
                    />
                  </td>
                  <td className="border border-slate-300 px-2.5 py-1.5 font-semibold text-amber-800">Medium (M)</td>
                </tr>
                <tr>
                  <td className="border border-slate-300 px-2.5 py-1.5">
                    {Number.isFinite(medNum) ? (medNum + 0.01).toFixed(2) : "—"} - 3.00
                  </td>
                  <td className="border border-slate-300 bg-slate-50 px-2 py-1.5 text-center font-bold text-slate-600">
                    3.00
                  </td>
                  <td className="border border-slate-300 px-2.5 py-1.5 font-semibold text-rose-800">High (H)</td>
                </tr>
              </tbody>
            </table>

            <table className="w-full border-collapse text-xs lg:col-span-8">
              <thead>
                <tr className="bg-[#4A2545] text-left text-[11px] font-bold text-white">
                  <th className="border border-slate-400 px-2.5 py-1.5">Inherent \ Control</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">Low Control Risk (L)</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">Medium Control Risk (M)</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">High Control Risk (H)</th>
                </tr>
              </thead>
              <tbody className="font-mono text-[11px]">
                {MATRIX_GRID_KEYS.map((row) => (
                  <tr key={row.rowLabel}>
                    <td className="border border-slate-300 bg-slate-50 px-2.5 py-2 font-bold">{row.rowLabel}</td>
                    {row.keys.map((ck) => {
                      const mc = matrixCells[ck];
                      if (!mc) return <td key={ck} className="border border-slate-300 p-2">—</td>;
                      return (
                        <td
                          key={ck}
                          className={`border border-slate-300 p-1.5 ${mc.code === "EH" ? "bg-rose-50" : mc.code === "L" ? "bg-emerald-50" : "bg-white"}`}
                        >
                          <div className="mb-1 text-[10px] font-bold text-slate-700">{ck}</div>
                          <div className="flex flex-wrap items-center gap-1">
                            <select
                              disabled={readOnly}
                              value={mc.code}
                              onChange={(e) => updateMatrixCell(ck, "code", e.target.value)}
                              className="h-6 border border-slate-300 bg-white px-1 font-mono text-[10px] font-bold"
                            >
                              <option value="EH">EH</option>
                              <option value="VH">VH</option>
                              <option value="H">H</option>
                              <option value="M">M</option>
                              <option value="L">L</option>
                            </select>
                            <select
                              disabled={readOnly}
                              value={mc.cycle_months}
                              onChange={(e) => updateMatrixCell(ck, "cycle_months", Number(e.target.value))}
                              className="h-6 border border-slate-300 bg-white px-1 font-mono text-[10px]"
                            >
                              <option value={12}>12M</option>
                              <option value={24}>24M</option>
                              <option value={36}>36M</option>
                            </select>
                          </div>
                        </td>
                      );
                    })}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>

        {/* Table 3: Annual Audit Plan Generator */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="border-b border-slate-400 bg-[#0F4C5C] px-3 py-1.5 text-xs font-bold uppercase text-white">
            Table 3: Annual Audit Plan Generator (12-Year Cycle: FY 2627 to FY 3738)
          </div>
          <table className="min-w-full border-collapse text-xs">
            <thead>
              <tr className="bg-[#4A2545] text-left text-[11px] font-bold text-white">
                <th className="w-72 border border-slate-400 px-2.5 py-2">Audit Plan Control Parameter</th>
                <th className="w-44 border border-slate-400 px-2.5 py-2">Value / Selector</th>
                <th className="border border-slate-400 px-2.5 py-2">How It Works (Checks BOTH Audit Universe &amp; Audit Period Ledger)</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="border border-slate-300 px-2.5 py-2 font-semibold text-slate-900">
                  Select Financial Year (Generate Audit Plan)
                </td>
                <td className="border border-slate-300 bg-[#FEF3C7] px-2.5 py-1.5">
                  <select
                    value={activeFy}
                    onChange={(e) => onFyChange(e.target.value)}
                    className="h-7 w-full border border-amber-400 bg-white px-2 font-mono text-xs font-bold"
                  >
                    {(wb?.fy_options ?? []).map((fy) => (
                      <option key={fy} value={fy}>{fy}</option>
                    ))}
                  </select>
                </td>
                <td className="border border-slate-300 px-2.5 py-2 text-slate-700">
                  Select FY (FY 2627 to FY 3738) →{" "}
                  <Link href="/universe-plan" className="font-semibold text-[#1B365D] underline">
                    Annual Audit Plan
                  </Link>{" "}
                  filters due entities from Universe &amp; skips any marked &quot;Completed&quot; in{" "}
                  <Link href="/period-ledger" className="font-semibold text-[#0F4C5C] underline">
                    12-Yr Period Ledger
                  </Link>.
                </td>
              </tr>
              <tr>
                <td className="border border-slate-300 px-2.5 py-2 font-semibold text-slate-900">
                  Active Plan Start Year &amp; Code
                </td>
                <td className="border border-slate-300 bg-[#FAF5FF] px-2.5 py-2 font-mono font-bold text-[#4A2545]">
                  {m?.active_start_year ?? "—"}
                </td>
                <td className="border border-slate-300 bg-[#FAF5FF] px-2.5 py-2 font-mono text-[11px] text-slate-800">
                  {m?.cycle_rule_note ?? ""}
                </td>
              </tr>
              <tr className="bg-[#E6F4EA]">
                <td className="border border-slate-300 px-2.5 py-2 font-bold text-slate-900">
                  Universe Summary (Live)
                </td>
                <td className="border border-slate-300 px-2.5 py-2 font-mono text-[11px] font-bold text-[#1E4E3D]">
                  EH: {rc.EH ?? 0} | VH: {rc.VH ?? 0} | H: {rc.H ?? 0} | M: {rc.M ?? 0} | L: {rc.L ?? 0} | Total: {m?.summary.total_entities ?? 0}
                </td>
                <td className="border border-slate-300 px-2.5 py-2 font-mono text-[11px] font-semibold text-slate-900">
                  {Object.entries(fyCounts)
                    .sort(([a], [b]) => a.localeCompare(b))
                    .map(([k, v]) => `${k}: ${v}`)
                    .join(" | ")}{" "}
                  | Active Plan Due: <strong>{m?.summary.active_plan_due ?? 0}</strong>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
