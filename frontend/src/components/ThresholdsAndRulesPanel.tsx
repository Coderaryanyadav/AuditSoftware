"use client";

import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { isReadOnlyRole } from "@/lib/rbac";
import {
  type V10MatrixCellConfig,
  type V10TableParam,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  onFyChange: (nextFy: string) => void;
  onWorkbookUpdated: (nextWb: V10Workbook) => void;
  onSelectView?: (view: "universe" | "rules" | "plan" | "ledger") => void;
}

export function ThresholdsAndRulesPanel({ wb, activeFy, onFyChange, onWorkbookUpdated, onSelectView }: Props) {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);

  const [isEditing, setIsEditing] = useState(false);
  const [t1a, setT1a] = useState<V10TableParam[]>([]);
  const [t1b, setT1b] = useState<V10TableParam[]>([]);
  const [lowMax, setLowMax] = useState("1.66");
  const [medMax, setMedMax] = useState("2.33");
  const [matrixCells, setMatrixCells] = useState<Record<string, V10MatrixCellConfig>>({});

  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function syncDraftFromWb(source: V10Workbook) {
    setT1a(source.methodology.table_1a.map((r) => ({ ...r })));
    setT1b(source.methodology.table_1b.map((r) => ({ ...r })));
    setLowMax(source.methodology.cutoff_low_max);
    setMedMax(source.methodology.cutoff_medium_max);
    const mcCopy: Record<string, V10MatrixCellConfig> = {};
    for (const [k, v] of Object.entries(source.methodology.matrix_cells)) {
      mcCopy[k] = { ...v };
    }
    setMatrixCells(mcCopy);
  }

  useEffect(() => {
    syncDraftFromWb(wb);
  }, [wb]);

  function updateParam(
    axis: "1a" | "1b",
    idx: number,
    field: keyof V10TableParam,
    value: string | number
  ) {
    setMsg(null);
    const setter = axis === "1a" ? setT1a : setT1b;
    setter((prev) => prev.map((row, i) => (i === idx ? { ...row, [field]: value } : row)));
  }

  const ratingLabels = wb.rating_labels;
  const ratingCodes = Object.keys(ratingLabels);
  const cycleOptions = wb.cycle_options;
  const matrixGrid = wb.matrix_grid;

  function updateMatrixCell(cellKey: string, field: "code" | "cycle_months" | "label", value: string | number) {
    setMsg(null);
    setMatrixCells((prev) => {
      const cur = prev[cellKey];
      if (!cur) return prev;
      const next: V10MatrixCellConfig = { ...cur, [field]: value };
      if (field === "code" && typeof value === "string" && ratingLabels[value]) {
        next.label = ratingLabels[value];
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

  function onCancelEdit() {
    syncDraftFromWb(wb);
    setError(null);
    setIsEditing(false);
  }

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
      onWorkbookUpdated(data);
      setIsEditing(false);
      const rc = data.methodology.summary.rating_counts;
      setMsg(
        `Saved & recomputed all ${data.methodology.summary.total_entities} live entities → EH:${rc.EH ?? 0} VH:${rc.VH ?? 0} H:${rc.H ?? 0} M:${rc.M ?? 0} L:${rc.L ?? 0} · Active Plan Due: ${data.annual_plan.total_due}.`
      );
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save methodology.");
    } finally {
      setSaving(false);
    }
  }

  async function onResetDefaults() {
    if (role !== "HIA_CAE") return;
    if (!window.confirm("Reset methodology overrides back to the active PostgreSQL RBI methodology?")) return;
    setSaving(true);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/methodology/reset?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "POST" }
      );
      onWorkbookUpdated(data);
      setIsEditing(false);
      setMsg("Cleared overrides — synced back to PostgreSQL RBI methodology and recomputed the live Audit Universe.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reset methodology.");
    } finally {
      setSaving(false);
    }
  }

  const m = wb.methodology;
  const rc = m.summary.rating_counts;
  const fyCounts = m.summary.fy_counts;

  const renderParamTable = (
    axis: "1a" | "1b",
    title: string,
    headerBg: string,
    tintBg: string,
    accentText: string,
    colHeaders: [string, string, string],
    rows: V10TableParam[],
    sumVal: number
  ) => (
    <div className="overflow-x-auto border border-slate-300 bg-white shadow-sm">
      <div className={`flex flex-wrap items-center justify-between gap-2 px-3 py-2 text-xs font-bold uppercase tracking-wide text-white ${headerBg}`}>
        <span>{title}</span>
        <span className={`rounded px-2 py-0.5 font-mono text-[11px] ${sumVal === 100 ? "bg-emerald-100 text-emerald-950" : "bg-rose-200 text-rose-950"}`}>
          Total: {sumVal}% {sumVal === 100 ? "✓" : "(must equal 100%)"}
        </span>
      </div>
      <table className="min-w-full border-collapse text-xs">
        <thead>
          <tr className="bg-slate-100 text-left text-[11px] font-bold text-slate-900">
            <th className="w-16 border-b border-r border-slate-300 px-2.5 py-2 text-center">Param #</th>
            <th className="min-w-[220px] border-b border-r border-slate-300 px-3 py-2">RBI Paragraph 22 Parameter</th>
            <th className="w-24 border-b border-r border-slate-300 px-2.5 py-2 text-center">Weight</th>
            <th className="min-w-[190px] border-b border-r border-slate-300 px-3 py-2">{colHeaders[0]}</th>
            <th className="min-w-[190px] border-b border-r border-slate-300 px-3 py-2">{colHeaders[1]}</th>
            <th className="min-w-[190px] border-b border-slate-300 px-3 py-2">{colHeaders[2]}</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((r, idx) => (
            <tr key={r.param_number} className="align-top odd:bg-white even:bg-slate-50/40 hover:bg-slate-50">
              <td className="border-b border-r border-slate-200 px-2.5 py-2.5 text-center font-mono font-bold text-slate-700">
                {r.param_number}
              </td>
              <td className={`border-b border-r border-slate-200 ${isEditing ? "p-1" : "px-3 py-2.5 font-medium text-slate-900"}`}>
                {isEditing ? (
                  <textarea
                    rows={2}
                    value={r.parameter}
                    onChange={(e) => updateParam(axis, idx, "parameter", e.target.value)}
                    className="w-full resize-y rounded border border-amber-300 bg-[#FFFBEB] px-2 py-1 text-[11px] font-medium text-slate-900 focus:border-[#1B365D] focus:bg-white focus:outline-none"
                  />
                ) : (
                  r.parameter
                )}
              </td>
              <td className={`border-b border-r border-slate-200 text-center ${tintBg} ${isEditing ? "p-1" : "px-2.5 py-2.5"}`}>
                {isEditing ? (
                  <div className="flex items-center justify-center gap-0.5">
                    <input
                      type="number"
                      step="1"
                      min={0}
                      max={100}
                      value={r.weight_num}
                      onChange={(e) => updateParam(axis, idx, "weight_num", e.target.value === "" ? 0 : Number(e.target.value))}
                      className={`h-8 w-14 rounded border border-slate-400 bg-white text-center font-mono text-xs font-bold ${accentText} focus:outline-none`}
                    />
                    <span className={`font-mono text-[11px] font-bold ${accentText}`}>%</span>
                  </div>
                ) : (
                  <span className={`font-mono text-xs font-bold ${accentText}`}>{r.weight_pct}</span>
                )}
              </td>
              {(["score_1", "score_2", "score_3"] as const).map((field, fi) => (
                <td
                  key={field}
                  className={`border-b border-slate-200 ${fi < 2 ? "border-r" : ""} ${isEditing ? "p-1" : "px-3 py-2.5 leading-relaxed text-slate-700"}`}
                >
                  {isEditing ? (
                    <textarea
                      rows={2}
                      value={r[field]}
                      onChange={(e) => updateParam(axis, idx, field, e.target.value)}
                      className="w-full resize-y rounded border border-amber-300 bg-[#FFFBEB] px-2 py-1 text-[11px] text-slate-800 focus:border-[#1B365D] focus:bg-white focus:outline-none"
                    />
                  ) : (
                    r[field]
                  )}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );

  return (
    <div className="space-y-4">
      {/* Clean Action Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-sm border border-slate-300 bg-white px-3 py-2 shadow-sm">
        <span className="text-[11px] text-slate-600">
          {isEditing
            ? "Edit Mode — update weights (%), threshold descriptions, score cutoffs, or matrix cells, then save to recompute the live Audit Universe."
            : "RBI Paragraph 22 Quantitative Scoring Methodology & 9-Cell Risk Exposure Matrix (live configuration)."}
        </span>
        <div className="flex flex-wrap items-center gap-2">
          {!readOnly && !isEditing && (
            <button
              type="button"
              onClick={() => { setError(null); setMsg(null); setIsEditing(true); }}
              className="h-7 rounded bg-[#1B365D] px-3 text-[11px] font-semibold text-white hover:bg-[#0F2540]"
            >
              Edit Thresholds &amp; Rules
            </button>
          )}
          {!readOnly && isEditing && (
            <>
              <button
                type="button"
                disabled={!canSave}
                onClick={onSaveAndRecompute}
                className="h-7 rounded bg-emerald-600 px-3 text-[11px] font-bold text-white hover:bg-emerald-500 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {saving ? "Recomputing…" : "Save & Recompute Universe"}
              </button>
              <button
                type="button"
                disabled={saving}
                onClick={onCancelEdit}
                className="h-7 rounded border border-slate-300 bg-white px-3 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
            </>
          )}
          {role === "HIA_CAE" && isEditing && (
            <button
              type="button"
              disabled={saving}
              onClick={onResetDefaults}
              className="h-7 rounded border border-slate-300 bg-slate-50 px-2.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-100 disabled:opacity-40"
            >
              Sync DB Defaults
            </button>
          )}
        </div>
      </div>

      {error && <div className="border border-rose-300 bg-rose-50 px-3 py-2 text-xs text-rose-900">{error}</div>}
      {msg && <div className="border border-emerald-300 bg-emerald-50 px-3 py-2 text-xs text-emerald-900">{msg}</div>}

      {renderParamTable(
        "1a",
        "Table 1A: Inherent Risk Methodology - Quantitative Scoring Thresholds & Weights",
        "bg-[#1E4E3D]",
        "bg-[#E6F4EA]",
        "text-[#1E4E3D]",
        ["Score 1 - Low", "Score 2 - Medium", "Score 3 - High"],
        t1a,
        sum1a
      )}

      {renderParamTable(
        "1b",
        "Table 1B: Control Risk Methodology - Quantitative Scoring Thresholds & Weights",
        "bg-[#1A365D]",
        "bg-[#EBF8FF]",
        "text-[#1A365D]",
        ["Score 1 - Strong Controls / Low Risk", "Score 2 - Moderate Controls / Medium Risk", "Score 3 - Weak Controls / High Risk"],
        t1b,
        sum1b
      )}

      {/* Table 2 */}
      <div className="overflow-x-auto border border-slate-300 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#4A2545] px-3 py-2 text-xs font-bold uppercase tracking-wide text-white">
          <span>Table 2: Score Classification Cutoffs &amp; RBI 9-Cell Risk Exposure Matrix</span>
          {isEditing && !cutoffsValid && (
            <span className="rounded bg-rose-200 px-2 py-0.5 font-mono text-[11px] text-rose-950">
              Invalid cutoffs: require 1.00 ≤ Low Max &lt; Medium Max &lt; 3.00
            </span>
          )}
        </div>
        <div className="grid gap-4 p-3 lg:grid-cols-12">
          <table className="w-full border-collapse text-xs lg:col-span-4">
            <thead>
              <tr className="bg-[#1B365D] text-left text-[11px] font-bold text-white">
                <th className="border border-slate-400 px-2.5 py-2">Weighted Score Range</th>
                {isEditing && <th className="border border-slate-400 px-2.5 py-2 text-center">Max Cutoff</th>}
                <th className="border border-slate-400 px-2.5 py-2">Rating</th>
              </tr>
            </thead>
            <tbody className="font-mono tabular-nums">
              <tr>
                <td className="border border-slate-200 px-2.5 py-2">1.00 - {Number.isFinite(loNum) ? loNum.toFixed(2) : "—"}</td>
                {isEditing && (
                  <td className="border border-slate-200 bg-[#FFFBEB] p-1 text-center">
                    <input
                      type="number"
                      step="0.01"
                      min="1.00"
                      max="2.98"
                      value={lowMax}
                      onChange={(e) => { setLowMax(e.target.value); setMsg(null); }}
                      className="h-7 w-20 rounded border border-amber-300 bg-white px-1.5 text-center font-mono text-xs font-bold"
                    />
                  </td>
                )}
                <td className="border border-slate-200 px-2.5 py-2 font-semibold text-emerald-800">Low (L)</td>
              </tr>
              <tr>
                <td className="border border-slate-200 px-2.5 py-2">
                  {Number.isFinite(loNum) ? (loNum + 0.01).toFixed(2) : "—"} - {Number.isFinite(medNum) ? medNum.toFixed(2) : "—"}
                </td>
                {isEditing && (
                  <td className="border border-slate-200 bg-[#FFFBEB] p-1 text-center">
                    <input
                      type="number"
                      step="0.01"
                      min="1.01"
                      max="2.99"
                      value={medMax}
                      onChange={(e) => { setMedMax(e.target.value); setMsg(null); }}
                      className="h-7 w-20 rounded border border-amber-300 bg-white px-1.5 text-center font-mono text-xs font-bold"
                    />
                  </td>
                )}
                <td className="border border-slate-200 px-2.5 py-2 font-semibold text-amber-800">Medium (M)</td>
              </tr>
              <tr>
                <td className="border border-slate-200 px-2.5 py-2">{Number.isFinite(medNum) ? (medNum + 0.01).toFixed(2) : "—"} - 3.00</td>
                {isEditing && <td className="border border-slate-200 bg-slate-50 px-2 py-2 text-center font-bold text-slate-500">3.00</td>}
                <td className="border border-slate-200 px-2.5 py-2 font-semibold text-rose-800">High (H)</td>
              </tr>
            </tbody>
          </table>

          <table className="w-full border-collapse text-xs lg:col-span-8">
            <thead>
              <tr className="bg-[#4A2545] text-left text-[11px] font-bold text-white">
                <th className="border border-slate-400 px-2.5 py-2">Inherent \ Control</th>
                <th className="border border-slate-400 px-2.5 py-2">Low Control Risk (L)</th>
                <th className="border border-slate-400 px-2.5 py-2">Medium Control Risk (M)</th>
                <th className="border border-slate-400 px-2.5 py-2">High Control Risk (H)</th>
              </tr>
            </thead>
            <tbody className="font-mono text-[11px]">
              {matrixGrid.map((row) => (
                <tr key={row.row_label}>
                  <td className="border border-slate-200 bg-slate-50 px-2.5 py-2 font-bold text-slate-800">{row.row_label}</td>
                  {row.keys.map((ck) => {
                    const mc = matrixCells[ck];
                    if (!mc) return <td key={ck} className="border border-slate-200 p-2">—</td>;
                    const cellTone =
                      mc.code === "EH"
                        ? "bg-rose-50 text-rose-900"
                        : mc.code === "VH"
                          ? "bg-orange-50 text-orange-900"
                          : mc.code === "L"
                            ? "bg-emerald-50 text-emerald-900"
                            : "bg-white text-slate-800";
                    return (
                      <td key={ck} className={`border border-slate-200 px-2.5 py-2 ${cellTone}`}>
                        {isEditing ? (
                          <div className="space-y-1">
                            <div className="text-[10px] font-bold text-slate-700">{ck}</div>
                            <div className="flex flex-wrap items-center gap-1">
                              <select
                                value={mc.code}
                                onChange={(e) => updateMatrixCell(ck, "code", e.target.value)}
                                className="h-6 rounded border border-amber-300 bg-white px-1 font-mono text-[10px] font-bold"
                              >
                                {ratingCodes.map((code) => (
                                  <option key={code} value={code}>{code}</option>
                                ))}
                              </select>
                              <select
                                value={mc.cycle_months}
                                onChange={(e) => updateMatrixCell(ck, "cycle_months", Number(e.target.value))}
                                className="h-6 rounded border border-amber-300 bg-white px-1 font-mono text-[10px]"
                              >
                                {cycleOptions.map((months) => (
                                  <option key={months} value={months}>{months}M</option>
                                ))}
                              </select>
                            </div>
                          </div>
                        ) : (
                          <div>
                            <div className="font-bold">{ck}: {mc.label}</div>
                            <div className="text-[10px] opacity-80">{mc.cycle_months} Months Cycle</div>
                          </div>
                        )}
                      </td>
                    );
                  })}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Table 3 */}
      <div className="overflow-x-auto border border-slate-300 bg-white shadow-sm">
        <div className="bg-[#0F4C5C] px-3 py-2 text-xs font-bold uppercase tracking-wide text-white">
          Table 3: Annual Audit Plan Generator (12-Year Cycle: {wb.fy_options[0]} to {wb.fy_options[wb.fy_options.length - 1]})
        </div>
        <table className="min-w-full border-collapse text-xs">
          <tbody>
            <tr>
              <td className="w-72 border-b border-r border-slate-200 px-3 py-2.5 font-semibold text-slate-900">
                Select Financial Year (Generate Audit Plan)
              </td>
              <td className="w-44 border-b border-r border-slate-200 bg-amber-50/60 px-2.5 py-2">
                <select
                  value={activeFy}
                  onChange={(e) => onFyChange(e.target.value)}
                  className="h-7 w-full rounded border border-amber-300 bg-white px-2 font-mono text-xs font-bold"
                >
                  {wb.fy_options.map((fy) => (
                    <option key={fy} value={fy}>{fy}</option>
                  ))}
                </select>
              </td>
              <td className="border-b border-slate-200 px-3 py-2.5 text-slate-700">
                Powers{" "}
                <button type="button" onClick={() => onSelectView?.("plan")} className="font-semibold text-[#1B365D] underline">
                  Annual Audit Plan
                </button>{" "}
                and skips Completed items from{" "}
                <button type="button" onClick={() => onSelectView?.("ledger")} className="font-semibold text-[#0F4C5C] underline">
                  12-Year Ledger
                </button>.
              </td>
            </tr>
            <tr className="bg-[#E6F4EA]">
              <td className="border-r border-slate-200 px-3 py-2.5 font-bold text-slate-900">Universe Summary (Live)</td>
              <td className="border-r border-slate-200 px-3 py-2.5 font-mono text-[11px] font-bold text-[#1E4E3D]">
                {Object.entries(rc).map(([k, v]) => `${k}: ${v}`).join(" | ")} | Total: {m.summary.total_entities}
              </td>
              <td className="px-3 py-2.5 font-mono text-[11px] font-semibold text-slate-900">
                {Object.entries(fyCounts)
                  .sort(([a], [b]) => a.localeCompare(b))
                  .map(([k, v]) => `${k}: ${v}`)
                  .join(" | ")}{" "}
                | Active Plan Due: <strong>{m.summary.active_plan_due}</strong>
              </td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  );
}
