"use client";

import { useEffect, useMemo, useState } from "react";
import { RiskRatingBadge } from "@/components/universe/UniversePrimitives";
import { apiFetch } from "@/lib/api";
import {
  formatFyLong,
  ratingBadgeClass,
  type V10MatrixCellConfig,
  type V10TableParam,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  editTrigger?: number;
  onWorkbookUpdated: (nextWb: V10Workbook) => void;
  onSelectView?: (view: "universe" | "rules" | "plan" | "ledger") => void;
}

export function ThresholdsAndRulesPanel({ wb, activeFy, editTrigger = 0, onWorkbookUpdated, onSelectView }: Props) {
  const { role } = useAuthStore();
  // Match backend PUT /api/v1/v10/methodology (strictly HIA_CAE)
  const readOnly = role !== "HIA_CAE";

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

  useEffect(() => {
    if (editTrigger > 0 && !readOnly) {
      setError(null);
      setMsg(null);
      setIsEditing(true);
    }
  }, [editTrigger, readOnly]);

  const cellEntityCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const row of wb.universe) {
      counts[row.matrix_cell] = (counts[row.matrix_cell] ?? 0) + 1;
    }
    return counts;
  }, [wb.universe]);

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

  function updateMatrixCell(cellKey: string, field: "code" | "cycle_months", value: string | number) {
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
      setMsg(`Saved methodology & recomputed all ${data.methodology.summary.total_entities} entities.`);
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
      setMsg("Synced back to PostgreSQL RBI methodology defaults.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to reset methodology.");
    } finally {
      setSaving(false);
    }
  }

  const renderParamCard = (
    axis: "1a" | "1b",
    title: string,
    subtitle: string,
    accentBorder: string,
    rows: V10TableParam[],
    sumVal: number
  ) => (
    <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
      <div className={`flex flex-wrap items-center justify-between gap-2 border-b border-slate-200 border-l-[3px] px-4 py-3 ${accentBorder}`}>
        <div>
          <h2 className="text-[13px] font-semibold text-slate-900">{title}</h2>
          <p className="text-[11px] text-slate-500">{subtitle}</p>
        </div>
        <span
          className={`rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums ${sumVal === 100
              ? "border-emerald-200 bg-emerald-50 text-emerald-700"
              : "border-red-200 bg-red-50 text-red-700"
            }`}
        >
          Total Weight: {sumVal}% {sumVal === 100 ? "✓" : "(must equal 100%)"}
        </span>
      </div>

      <div className="overflow-x-auto">
        <table className="min-w-full border-collapse text-xs">
          <thead>
            <tr className="border-b border-slate-200 bg-[#F8FAFC] text-left text-[11px] font-semibold text-slate-600">
              <th className="w-16 px-3.5 py-2.5 text-center">Param</th>
              <th className="w-[22%] min-w-[200px] px-3.5 py-2.5">RBI Paragraph 22 Parameter</th>
              <th className="w-[76px] px-3 py-2.5 text-right">Weight</th>
              <th className="min-w-[180px] border-t-2 border-t-emerald-500 px-3.5 py-2.5 text-emerald-800">Score 1 — Low</th>
              <th className="min-w-[180px] border-t-2 border-t-amber-500 px-3.5 py-2.5 text-amber-800">Score 2 — Medium</th>
              <th className="min-w-[180px] border-t-2 border-t-red-500 px-3.5 py-2.5 text-red-800">Score 3 — High</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100">
            {rows.map((r, idx) => (
              <tr key={r.param_number} className="align-top transition-colors hover:bg-slate-50/70">
                <td className="px-3.5 py-3 text-center font-mono text-xs font-semibold text-slate-500">
                  P{r.param_number}
                </td>
                <td className={isEditing ? "p-2" : "px-3.5 py-3 text-[12.5px] font-medium text-slate-900"}>
                  {isEditing ? (
                    <textarea
                      rows={2}
                      value={r.parameter}
                      onChange={(e) => updateParam(axis, idx, "parameter", e.target.value)}
                      className="w-full resize-y rounded-md border border-slate-300 bg-white px-2 py-1 text-xs font-medium text-slate-900 focus:border-slate-500 focus:outline-none"
                    />
                  ) : (
                    r.parameter
                  )}
                </td>
                <td className={isEditing ? "p-2 text-right" : "px-3 py-3 text-right"}>
                  {isEditing ? (
                    <div className="flex items-center justify-end gap-1">
                      <input
                        type="number"
                        step="1"
                        min={0}
                        max={100}
                        value={r.weight_num}
                        onChange={(e) => updateParam(axis, idx, "weight_num", e.target.value === "" ? 0 : Number(e.target.value))}
                        className="h-8 w-14 rounded-md border border-slate-300 bg-white text-center font-mono text-xs font-semibold text-slate-900 focus:border-slate-500 focus:outline-none"
                      />
                      <span className="font-mono text-[11px] text-slate-500">%</span>
                    </div>
                  ) : (
                    <span className="inline-block rounded-md bg-slate-100 px-2 py-0.5 font-mono text-xs font-semibold tabular-nums text-slate-800">
                      {r.weight_pct}
                    </span>
                  )}
                </td>
                {(["score_1", "score_2", "score_3"] as const).map((field) => (
                  <td key={field} className={isEditing ? "p-2" : "px-3.5 py-3 leading-relaxed text-slate-600"}>
                    {isEditing ? (
                      <textarea
                        rows={2}
                        value={r[field]}
                        onChange={(e) => updateParam(axis, idx, field, e.target.value)}
                        className="w-full resize-y rounded-md border border-slate-300 bg-white px-2 py-1 text-xs text-slate-700 focus:border-slate-500 focus:outline-none"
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
    </section>
  );

  return (
    <div className="space-y-4">
      {isEditing && !readOnly && (
        <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-900">
          <span><strong>Edit Mode</strong> — Update parameter weights, thresholds, cutoffs, or matrix ratings. Saving recomputes the live Universe, Plan &amp; Ledger.</span>
          <div className="flex flex-wrap items-center gap-2">
            {role === "HIA_CAE" && (
              <button
                type="button"
                disabled={saving}
                onClick={onResetDefaults}
                className="h-7 rounded-md border border-amber-300 bg-white px-2.5 text-[11px] font-medium text-amber-900 hover:bg-amber-100 disabled:opacity-40"
              >
                Sync DB Defaults
              </button>
            )}
            <button
              type="button"
              disabled={saving}
              onClick={() => { syncDraftFromWb(wb); setError(null); setIsEditing(false); }}
              className="h-7 rounded-md border border-slate-300 bg-white px-3 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              type="button"
              disabled={!canSave}
              onClick={onSaveAndRecompute}
              className="h-7 rounded-md bg-[#0F1E33] px-3 text-[11px] font-semibold text-white hover:bg-slate-800 disabled:opacity-40"
            >
              {saving ? "Recomputing…" : "Save & Recompute"}
            </button>
          </div>
        </div>
      )}

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-800">{msg}</div>}

      {renderParamCard(
        "1a",
        "Inherent Risk Methodology",
        "Quantitative scoring thresholds & weights — RBI Paragraph 22",
        "border-l-emerald-600",
        t1a,
        sum1a
      )}

      {renderParamCard(
        "1b",
        "Control Risk Methodology",
        "Quantitative scoring thresholds & weights — RBI Paragraph 22",
        "border-l-blue-600",
        t1b,
        sum1b
      )}

      {/* Split 12-Grid: 4 cols Cutoffs + 8 cols Visual 3×3 Matrix */}
      <div className="grid gap-4 lg:grid-cols-12">
        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white lg:col-span-4">
          <div className="border-b border-slate-200 border-l-[3px] border-l-slate-800 px-4 py-3">
            <h2 className="text-[13px] font-semibold text-slate-900">Score Classification Cutoffs</h2>
            <p className="text-[11px] text-slate-500">Inclusive Decimal bands (1.00 – 3.00)</p>
          </div>
          <div className="p-4">
            <table className="w-full border-collapse text-xs">
              <thead>
                <tr className="border-b border-slate-200 text-left text-[11px] font-semibold text-slate-500">
                  <th className="py-2">Score Range</th>
                  {isEditing && <th className="py-2 text-center">Max</th>}
                  <th className="py-2 text-right">Rating</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 font-mono tabular-nums">
                <tr>
                  <td className="py-3 text-slate-700">1.00 – {Number.isFinite(loNum) ? loNum.toFixed(2) : "—"}</td>
                  {isEditing && (
                    <td className="py-2 text-center">
                      <input
                        type="number"
                        step="0.01"
                        min="1.00"
                        max="2.98"
                        value={lowMax}
                        onChange={(e) => { setLowMax(e.target.value); setMsg(null); }}
                        className="h-7 w-20 rounded-md border border-slate-300 bg-white px-1.5 text-center text-xs font-semibold"
                      />
                    </td>
                  )}
                  <td className="py-3 text-right"><RiskRatingBadge code="L" label="Low (L)" /></td>
                </tr>
                <tr>
                  <td className="py-3 text-slate-700">
                    {Number.isFinite(loNum) ? (loNum + 0.01).toFixed(2) : "—"} – {Number.isFinite(medNum) ? medNum.toFixed(2) : "—"}
                  </td>
                  {isEditing && (
                    <td className="py-2 text-center">
                      <input
                        type="number"
                        step="0.01"
                        min="1.01"
                        max="2.99"
                        value={medMax}
                        onChange={(e) => { setMedMax(e.target.value); setMsg(null); }}
                        className="h-7 w-20 rounded-md border border-slate-300 bg-white px-1.5 text-center text-xs font-semibold"
                      />
                    </td>
                  )}
                  <td className="py-3 text-right"><RiskRatingBadge code="M" label="Medium (M)" /></td>
                </tr>
                <tr>
                  <td className="py-3 text-slate-700">{Number.isFinite(medNum) ? (medNum + 0.01).toFixed(2) : "—"} – 3.00</td>
                  {isEditing && <td className="py-2 text-center text-slate-400">3.00</td>}
                  <td className="py-3 text-right"><RiskRatingBadge code="H" label="High (H)" /></td>
                </tr>
              </tbody>
            </table>
            {isEditing && !cutoffsValid && (
              <p className="mt-2 text-[11px] font-medium text-red-600">
                Require 1.00 ≤ Low Max &lt; Medium Max &lt; 3.00
              </p>
            )}
          </div>
        </section>

        <section className="overflow-hidden rounded-xl border border-slate-200 bg-white lg:col-span-8">
          <div className="border-b border-slate-200 border-l-[3px] border-l-slate-800 px-4 py-3">
            <h2 className="text-[13px] font-semibold text-slate-900">RBI 9-Cell Risk Exposure Matrix (Cells A–I)</h2>
            <p className="text-[11px] text-slate-500">Live entity counts from PostgreSQL mapped by Inherent × Control ratings</p>
          </div>
          <div className="overflow-x-auto p-4">
            <div className="grid min-w-[540px] grid-cols-[120px_repeat(3,minmax(0,1fr))] gap-2.5">
              <div className="flex items-end pb-1 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                Inherent \ Control
              </div>
              {["Low (L)", "Medium (M)", "High (H)"].map((lbl) => (
                <div key={lbl} className="pb-1 text-center text-[11px] font-semibold text-slate-600">
                  {lbl} Control
                </div>
              ))}

              {matrixGrid.map((row) => (
                <div key={row.row_label} className="contents">
                  <div className="flex items-center pr-2 text-[11px] font-semibold text-slate-700">
                    {row.row_label.replace(" Inherent Risk", "")}
                  </div>
                  {row.keys.map((ck) => {
                    const mc = matrixCells[ck];
                    if (!mc) return <div key={ck} />;
                    const cnt = cellEntityCounts[ck] ?? 0;
                    return (
                      <div
                        key={ck}
                        className={`rounded-lg border p-3 transition-colors ${ratingBadgeClass(mc.code)}`}
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="font-mono text-xs font-bold">{ck}</span>
                          {isEditing ? (
                            <select
                              value={mc.code}
                              onChange={(e) => updateMatrixCell(ck, "code", e.target.value)}
                              className="h-6 rounded border border-slate-300 bg-white px-1 font-mono text-[11px] font-semibold text-slate-900"
                            >
                              {ratingCodes.map((code) => (
                                <option key={code} value={code}>{code}</option>
                              ))}
                            </select>
                          ) : (
                            <RiskRatingBadge code={mc.code} />
                          )}
                        </div>
                        <div className="mt-1.5 text-[11.5px] font-medium leading-tight opacity-90">
                          {mc.label.replace(/\s*\([A-Z]+\)$/, "")}
                        </div>
                        <div className="mt-2 flex items-center justify-between gap-2 text-[10.5px] font-mono">
                          {isEditing ? (
                            <select
                              value={mc.cycle_months}
                              onChange={(e) => updateMatrixCell(ck, "cycle_months", Number(e.target.value))}
                              className="h-6 rounded border border-slate-300 bg-white px-1 text-[11px] text-slate-900"
                            >
                              {cycleOptions.map((m) => (
                                <option key={m} value={m}>{m}m cycle</option>
                              ))}
                            </select>
                          ) : (
                            <span className="opacity-80">
                              {mc.cycle_months}m{mc.code === "EH" ? " · 100% test" : ""}
                            </span>
                          )}
                          <span className="rounded-full bg-white/80 px-1.5 py-0.5 text-[11px] font-semibold text-slate-700 tabular-nums">
                            {cnt} {cnt === 1 ? "entity" : "entities"}
                          </span>
                        </div>
                      </div>
                    );
                  })}
                </div>
              ))}
            </div>
          </div>
        </section>
      </div>

      {/* TABLE 3: Audit Sampling, Man-Day Multipliers & Escalation Rules */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="flex items-center justify-between border-b border-slate-200 bg-[#0F1E33] px-4 py-2 text-xs font-bold tracking-wide text-white">
          <span>TABLE 3: AUDIT SAMPLING, MAN-DAY MULTIPLIERS &amp; ESCALATION RULES</span>
          <span className="font-mono text-[11px] font-normal text-slate-300">Cycles Live · Sampling Reference</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <tr className="border-b border-slate-200">
                <th className="px-3 py-2 text-center">Rating</th>
                <th className="px-3 py-2 text-left">Matrix Cells</th>
                <th className="px-3 py-2 text-center">Active Policy Cycle</th>
                <th className="px-3 py-2 text-center">Configurable Options (Generator)</th>
                <th className="px-3 py-2 text-left">Sampling &amp; Man-Day Execution Rule</th>
                <th className="px-3 py-2 text-left">Governance Escalation</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {[
                { code: "EH", cells: "Cell C", cycle: `${matrixCells["Cell C"]?.cycle_months ?? 12} Months`, opts: "12M / 6M / 3M", rule: "100% Testing | 1.50x Base Man-Days", esc: "Immediate ACB Escalation & Top Mgmt Monitoring" },
                { code: "VH", cells: "Cell B, Cell F", cycle: `${matrixCells["Cell B"]?.cycle_months ?? 12} Months`, opts: "12M / 9M / 6M", rule: "25% Sample (Min 30, Max 100) | 1.25x Base Man-Days", esc: "Escalated to Cell C Urgency if YoY Risk Increasing" },
                { code: "H", cells: "Cell A, Cell E, Cell I", cycle: `${matrixCells["Cell A"]?.cycle_months ?? 12} Months`, opts: "Fixed (12 Months)", rule: "15% Sample (Min 25, Max 60) | 1.00x Base Man-Days", esc: "Standard Matrix Treatment" },
                { code: "M", cells: "Cell D, Cell H", cycle: `${matrixCells["Cell D"]?.cycle_months ?? 24} Months`, opts: "Fixed (24 Months)", rule: "10% Sample (Min 15, Max 40) | 0.85x Base Man-Days", esc: "Standard Matrix Treatment" },
                { code: "L", cells: "Cell G", cycle: `${matrixCells["Cell G"]?.cycle_months ?? 36} Months`, opts: "Fixed (36 Months)", rule: "5% Sample + Surprise Check | 0.70x Base Man-Days", esc: "Standard Matrix Treatment" },
              ].map((row) => (
                <tr key={row.code}>
                  <td className="px-3 py-2 text-center"><RiskRatingBadge code={row.code} /></td>
                  <td className="px-3 py-2 font-mono text-slate-700">{row.cells}</td>
                  <td className="px-3 py-2 text-center font-mono font-semibold text-slate-900">{row.cycle}</td>
                  <td className="px-3 py-2 text-center font-mono text-slate-600">{row.opts}</td>
                  <td className="px-3 py-2 text-slate-800">{row.rule}</td>
                  <td className="px-3 py-2 text-slate-600">{row.esc}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      {/* Master Dropdown Validation Lists (Reference) */}
      <section className="overflow-hidden rounded-xl border border-slate-200 bg-white">
        <div className="border-b border-slate-200 bg-slate-50 px-4 py-2 text-[11px] font-bold uppercase tracking-wide text-slate-700">
          Master Dropdown Validation Lists (Live System Constants)
        </div>
        <div className="grid grid-cols-2 gap-4 p-4 text-xs sm:grid-cols-3 lg:grid-cols-5">
          <div>
            <div className="mb-1 font-semibold text-slate-800">Scores</div>
            <div className="font-mono text-slate-600">{wb.score_options.join(" · ")}</div>
          </div>
          <div>
            <div className="mb-1 font-semibold text-slate-800">Quarters</div>
            <div className="font-mono text-slate-600">{wb.quarter_options.join(" · ")}</div>
          </div>
          <div>
            <div className="mb-1 font-semibold text-slate-800">Ledger Status</div>
            <div className="text-slate-600">{wb.status_options.join(" · ")}</div>
          </div>
          <div>
            <div className="mb-1 font-semibold text-slate-800">EH / VH Cycles</div>
            <div className="font-mono text-slate-600">EH: 12M/6M/3M · VH: 12M/9M/6M</div>
          </div>
          <div>
            <div className="mb-1 font-semibold text-slate-800">FY Range ({wb.fy_options.length}Y)</div>
            <div className="font-mono text-slate-600">{formatFyLong(wb.fy_options[0])} → {formatFyLong(wb.fy_options[wb.fy_options.length - 1])}</div>
          </div>
        </div>
      </section>

      {/* Compact Footer Callout */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-4 py-3 text-xs text-slate-600">
        <span>
          <strong className="text-slate-900">Active Plan {formatFyLong(activeFy)}:</strong>{" "}
          {wb.annual_plan.total_due} audits due · Automatically excludes Completed items and carries forward Deferred items from the 12-Year Ledger.
        </span>
        <button
          type="button"
          onClick={() => onSelectView?.("plan")}
          className="font-semibold text-[#0F1E33] hover:underline"
        >
          Open Annual Plan →
        </button>
      </div>
    </div>
  );
}
