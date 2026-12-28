"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import { isReadOnlyRole } from "@/lib/rbac";
import {
  getSavedV10Fy,
  ratingBadgeClass,
  saveV10Fy,
  type V10UniverseRow,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

const INH_COLS = [
  { key: "p8" as const, label: "P8: Volume & Complexity", wt: "35%" },
  { key: "p2" as const, label: "P2: Business Changes", wt: "25%" },
  { key: "p6" as const, label: "P6: Industry & Cyber", wt: "15%" },
  { key: "p3" as const, label: "P3: Mgmt / Key Staff", wt: "15%" },
  { key: "p9" as const, label: "P9: Budget Variations", wt: "10%" },
];

const CTL_COLS = [
  { key: "p1" as const, label: "P1: Prev Internal Audit", wt: "35%" },
  { key: "p4" as const, label: "P4: RBI Exam Report", wt: "30%" },
  { key: "p5" as const, label: "P5: External Audit", wt: "20%" },
  { key: "p7" as const, label: "P7: Time Since Audit", wt: "15%" },
];

export default function UniverseSheetPage() {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);
  const [activeFy, setActiveFy] = useState<string>("FY 2728");
  const [wb, setWb] = useState<V10Workbook | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [newName, setNewName] = useState("");
  const [newDiscFy, setNewDiscFy] = useState("FY 2728");
  const [newQtr, setNewQtr] = useState("Q1");
  const [showAdd, setShowAdd] = useState(false);

  const load = useCallback(async (fy: string) => {
    setLoading(true);
    setError(null);
    try {
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/workbook?active_fy=${encodeURIComponent(fy)}`);
      setWb(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load v10 workbook.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const initial = getSavedV10Fy();
    setActiveFy(initial);
    setNewDiscFy(initial);
    load(initial);
  }, [load]);

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    load(nextFy);
  }

  async function patchRow(row: V10UniverseRow, body: Record<string, string | number | null>) {
    if (readOnly) return;
    setBusyId(row.entity_id);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/universe/${encodeURIComponent(row.entity_id)}?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "PATCH", body: JSON.stringify(body) }
      );
      setWb(data);
      const updated = data.universe.find((r) => r.entity_name === row.entity_name && r.seq === row.seq);
      if (updated) {
        setMsg(`Updated ${updated.entity_id} → ${updated.matrix_cell} (${updated.composite_rating}) · ${updated.cycle_label}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update entity row.");
    } finally {
      setBusyId(null);
    }
  }

  async function onAddEntity(e: React.FormEvent) {
    e.preventDefault();
    if (readOnly || !newName.trim()) return;
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/universe?active_fy=${encodeURIComponent(activeFy)}`,
        {
          method: "POST",
          body: JSON.stringify({
            entity_name: newName.trim(),
            discovery_fy: newDiscFy,
            target_qtr: newQtr,
          }),
        }
      );
      setWb(data);
      setNewName("");
      setShowAdd(false);
      setMsg("Added new auditable entity to v10 Universe & 12-Year Period Ledger.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add entity.");
    }
  }

  async function onResetBaseline() {
    if (role !== "HIA_CAE") return;
    if (!window.confirm("Reset all v10 workbook edits back to the exact 36-entity v10-FINAL baseline?")) return;
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/reset?active_fy=${encodeURIComponent(activeFy)}`, {
        method: "POST",
      });
      setWb(data);
      setMsg("Reset v10 workbook to exact 36-entity baseline (26 FY 2627 + 10 FY 2728).");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Reset failed.");
    }
  }

  const counts = wb?.methodology.summary.rating_counts ?? {};
  const fyOptions = wb?.fy_options ?? ["FY 2627", "FY 2728"];
  const wtByParam = new Map<number, string>();
  for (const r of wb?.methodology.table_1a ?? []) wtByParam.set(r.param_number, r.weight_pct);
  for (const r of wb?.methodology.table_1b ?? []) wtByParam.set(r.param_number, r.weight_pct);

  return (
    <AppShell>
      {/* Title Banner matching Excel Row 1-2 */}
      <div className="mb-2 border border-[#1B365D] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#1B365D] px-3 py-2 text-white">
          <div>
            <h1 className="text-xs font-bold uppercase tracking-wide">
              RBI RBIA Audit Universe &amp; Dynamic Risk Assessment Engine (SFB Directions 2026 - Final v10)
            </h1>
            <p className="text-[10px] text-sky-100">
              Audit_Universe_RBIA · Exact v10-FINAL Decimal formulas linked live with Annual Audit Plan &amp; 12-Year Period Ledger
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <label className="flex items-center gap-1.5 rounded bg-white/10 px-2 py-1">
              <span className="font-semibold text-amber-200">Active Plan FY:</span>
              <select
                value={activeFy}
                onChange={(e) => onFyChange(e.target.value)}
                className="h-6 rounded border border-amber-300 bg-[#FEF3C7] px-1.5 font-mono text-[11px] font-bold text-slate-900"
              >
                {fyOptions.map((fy) => (
                  <option key={fy} value={fy}>{fy}</option>
                ))}
              </select>
            </label>
            {!readOnly && (
              <button
                type="button"
                onClick={() => setShowAdd((v) => !v)}
                className="h-7 rounded border border-white/30 bg-emerald-700 px-2.5 text-[11px] font-semibold text-white hover:bg-emerald-600"
              >
                {showAdd ? "Close" : "+ Add Entity"}
              </button>
            )}
            {role === "HIA_CAE" && (
              <button
                type="button"
                onClick={onResetBaseline}
                className="h-7 rounded border border-white/30 bg-white/10 px-2.5 text-[11px] font-semibold text-white hover:bg-white/20"
              >
                Reset v10
              </button>
            )}
          </div>
        </div>
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#E6F4EA] px-3 py-1.5 font-mono text-[10px] text-slate-900">
          <span>
            <strong>Universe Summary:</strong> EH: {counts.EH ?? 0} | VH: {counts.VH ?? 0} | H: {counts.H ?? 0} | M: {counts.M ?? 0} | L: {counts.L ?? 0} | Total: {wb?.methodology.summary.total_entities ?? 0}
          </span>
          <span>
            <strong>Active Plan ({activeFy}) Due:</strong> {wb?.annual_plan.total_due ?? 0} audits
          </span>
        </div>
      </div>

      {error && <div className="mb-2 border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}
      {msg && <div className="mb-2 border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>}

      {showAdd && !readOnly && (
        <form onSubmit={onAddEntity} className="mb-2 flex flex-wrap items-end gap-2 border border-slate-400 bg-[#FFFBEB] p-2.5 text-xs">
          <label className="flex flex-col gap-1">
            <span className="text-[10px] font-bold uppercase text-slate-700">Auditable Entity Name</span>
            <input
              required
              value={newName}
              onChange={(e) => setNewName(e.target.value)}
              placeholder="e.g. Digital Lending Platform"
              className="h-7 w-72 border border-slate-300 bg-white px-2 text-xs"
            />
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-[10px] font-bold uppercase text-slate-700">Discovery FY</span>
            <select
              value={newDiscFy}
              onChange={(e) => setNewDiscFy(e.target.value)}
              className="h-7 border border-slate-300 bg-white px-2 font-mono text-xs"
            >
              {fyOptions.map((fy) => (
                <option key={fy} value={fy}>{fy}</option>
              ))}
            </select>
          </label>
          <label className="flex flex-col gap-1">
            <span className="text-[10px] font-bold uppercase text-slate-700">Target Quarter</span>
            <select
              value={newQtr}
              onChange={(e) => setNewQtr(e.target.value)}
              className="h-7 border border-slate-300 bg-white px-2 font-mono text-xs"
            >
              <option value="Q1">Q1</option>
              <option value="Q2">Q2</option>
              <option value="Q3">Q3</option>
              <option value="Q4">Q4</option>
            </select>
          </label>
          <button
            type="submit"
            className="h-7 border border-[#1B365D] bg-[#1B365D] px-3 text-xs font-semibold text-white hover:bg-[#0F2540]"
          >
            Add Row
          </button>
        </form>
      )}

      {loading && !wb ? (
        <div className="border border-slate-300 bg-white p-6 text-center text-xs text-slate-500">
          Loading Audit_Universe_RBIA…
        </div>
      ) : (
        <div className="max-h-[calc(100vh-215px)] w-full max-w-full overflow-auto border border-slate-400 bg-white">
          <table className="min-w-max border-collapse text-[11px]">
            <thead className="sticky top-0 z-20">
              <tr className="text-center text-[10px] font-bold uppercase tracking-wide text-white">
                <th colSpan={5} className="border border-slate-500 bg-[#1B365D] px-2 py-1.5">
                  1. Auditable Entity, Discovery FY &amp; Executive Summary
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
                {/* Cols A-E */}
                <th className="sticky left-0 z-30 min-w-[230px] border border-slate-400 bg-[#1B365D] px-2 py-1.5 text-left">Auditable Entity</th>
                <th className="min-w-[92px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Discovery<br />FY</th>
                <th className="min-w-[148px] border border-slate-400 bg-[#1B365D] px-2 py-1.5">Entity ID<br />(Auto-Generated)</th>
                <th className="min-w-[74px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Composite<br />Rating</th>
                <th className="min-w-[82px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Audit Cycle<br />(Policy)</th>
                {/* Cols F-N */}
                {INH_COLS.map((c) => (
                  <th key={c.key} title={c.label} className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">
                    {c.key.toUpperCase()}<br />({wtByParam.get(Number(c.key.slice(1))) ?? c.wt})
                  </th>
                ))}
                <th className="w-20 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Inherent<br />Score</th>
                <th className="w-14 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Rating<br />H/M/L</th>
                <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Prior Yr<br />Score</th>
                <th className="w-24 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Inherent<br />Trend</th>
                {/* Cols O-V */}
                {CTL_COLS.map((c) => (
                  <th key={c.key} title={c.label} className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">
                    {c.key.toUpperCase()}<br />({wtByParam.get(Number(c.key.slice(1))) ?? c.wt})
                  </th>
                ))}
                <th className="w-20 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Control<br />Score</th>
                <th className="w-14 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Rating<br />H/M/L</th>
                <th className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Prior Yr<br />Score</th>
                <th className="w-24 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Control<br />Trend</th>
                {/* Cols W-AB */}
                <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Matrix<br />Cell</th>
                <th className="min-w-[210px] border border-slate-400 bg-[#4A2545] px-2 py-1.5">RBI Cell C Urgency Escalation</th>
                <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Last/Target<br />Qtr</th>
                <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Next Qtr<br />(Roll-Fwd)</th>
                <th className="min-w-[235px] border border-slate-400 bg-[#4A2545] px-2 py-1.5">Sampling &amp; Man-Day Rule</th>
                <th className="w-16 border border-slate-400 bg-[#4A2545] px-1 py-1.5">AAP<br />Seq</th>
              </tr>
            </thead>
            <tbody>
              {(wb?.universe ?? []).map((row) => {
                const isBusy = busyId === row.entity_id;
                return (
                  <tr key={row.entity_id} className={`hover:bg-slate-50/80 ${isBusy ? "opacity-60" : ""}`}>
                    <td className="sticky left-0 z-10 border border-slate-300 bg-[#FFFBEB] px-2 py-1 font-medium text-slate-900">
                      {row.entity_name}
                    </td>
                    <td className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                      <select
                        disabled={readOnly}
                        value={row.discovery_fy}
                        onChange={(e) => patchRow(row, { discovery_fy: e.target.value })}
                        className="h-6 border border-slate-300 bg-white px-1 font-mono text-[10px] disabled:opacity-70"
                      >
                        {fyOptions.map((fy) => (
                          <option key={fy} value={fy}>{fy}</option>
                        ))}
                      </select>
                    </td>
                    <td className="border border-slate-300 bg-slate-50 px-2 py-1 font-mono text-[10px] text-slate-800">
                      {row.entity_id}
                    </td>
                    <td className="border border-slate-300 bg-[#FAF5FF] px-1.5 py-1 text-center">
                      <span className={`inline-block rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${ratingBadgeClass(row.composite_rating)}`}>
                        {row.composite_rating}
                      </span>
                    </td>
                    <td className="border border-slate-300 bg-[#FAF5FF] px-1.5 py-1 text-center font-mono tabular-nums text-slate-800">
                      {row.cycle_label}
                    </td>

                    {/* Inherent Scores */}
                    {INH_COLS.map((c) => (
                      <td key={c.key} className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                        <select
                          disabled={readOnly}
                          value={row[c.key]}
                          onChange={(e) => patchRow(row, { [c.key]: Number(e.target.value) })}
                          className="h-6 w-12 border border-slate-300 bg-white text-center font-mono text-[11px] disabled:opacity-70"
                        >
                          <option value={1}>1</option>
                          <option value={2}>2</option>
                          <option value={3}>3</option>
                        </select>
                      </td>
                    ))}
                    <td className="border border-slate-300 bg-[#E6F4EA] px-1.5 py-1 text-center font-mono font-bold tabular-nums text-[#1E4E3D]">
                      {row.inherent_score}
                    </td>
                    <td className="border border-slate-300 bg-[#E6F4EA] px-1 py-1 text-center font-mono font-bold text-[#1E4E3D]">
                      {row.inherent_rating}
                    </td>
                    <td className="border border-slate-300 bg-[#FFFBEB] px-1 py-1 text-center font-mono tabular-nums text-slate-700">
                      {row.prior_inh || "—"}
                    </td>
                    <td className={`border border-slate-300 bg-[#E6F4EA] px-1 py-1 text-center font-mono text-[10px] ${row.inherent_trend === "Increasing" ? "font-bold text-rose-700" : "text-[#1E4E3D]"}`}>
                      {row.inherent_trend}
                    </td>

                    {/* Control Scores */}
                    {CTL_COLS.map((c) => (
                      <td key={c.key} className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                        <select
                          disabled={readOnly}
                          value={row[c.key]}
                          onChange={(e) => patchRow(row, { [c.key]: Number(e.target.value) })}
                          className="h-6 w-12 border border-slate-300 bg-white text-center font-mono text-[11px] disabled:opacity-70"
                        >
                          <option value={1}>1</option>
                          <option value={2}>2</option>
                          <option value={3}>3</option>
                        </select>
                      </td>
                    ))}
                    <td className="border border-slate-300 bg-[#EBF8FF] px-1.5 py-1 text-center font-mono font-bold tabular-nums text-[#1A365D]">
                      {row.control_score}
                    </td>
                    <td className="border border-slate-300 bg-[#EBF8FF] px-1 py-1 text-center font-mono font-bold text-[#1A365D]">
                      {row.control_rating}
                    </td>
                    <td className="border border-slate-300 bg-[#FFFBEB] px-1 py-1 text-center font-mono tabular-nums text-slate-700">
                      {row.prior_ctl || "—"}
                    </td>
                    <td className={`border border-slate-300 bg-[#EBF8FF] px-1 py-1 text-center font-mono text-[10px] ${row.control_trend === "Increasing" ? "font-bold text-rose-700" : "text-[#1A365D]"}`}>
                      {row.control_trend}
                    </td>

                    {/* Summary & Triggers */}
                    <td className="border border-slate-300 bg-[#FAF5FF] px-1.5 py-1 text-center font-mono font-bold text-[#4A2545]">
                      {row.matrix_cell}
                    </td>
                    <td className={`border border-slate-300 bg-[#FAF5FF] px-2 py-1 text-[10px] ${row.composite_rating === "EH" || row.escalated ? "font-bold text-rose-800" : "text-slate-800"}`}>
                      {row.escalation_label}
                    </td>
                    <td className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                      <select
                        disabled={readOnly}
                        value={row.target_qtr}
                        onChange={(e) => patchRow(row, { target_qtr: e.target.value })}
                        className="h-6 w-14 border border-slate-300 bg-white text-center font-mono text-[10px] disabled:opacity-70"
                      >
                        <option value="Q1">Q1</option>
                        <option value="Q2">Q2</option>
                        <option value="Q3">Q3</option>
                        <option value="Q4">Q4</option>
                      </select>
                    </td>
                    <td className="border border-slate-300 bg-[#FAF5FF] px-1 py-1 text-center font-mono font-bold text-[#4A2545]">
                      {row.next_qtr}
                    </td>
                    <td className="border border-slate-300 bg-[#FAF5FF] px-2 py-1 font-mono text-[10px] text-slate-800">
                      {row.sampling_rule}
                    </td>
                    <td className="border border-slate-300 bg-slate-50 px-1 py-1 text-center font-mono font-bold text-slate-800">
                      {row.aap_seq ?? ""}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
