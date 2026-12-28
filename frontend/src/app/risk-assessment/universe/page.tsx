"use client";

import { useCallback, useEffect, useState } from "react";
import { AnnualAuditPlanPanel } from "@/components/AnnualAuditPlanPanel";
import { AppShell } from "@/components/AppShell";
import { PeriodLedgerPanel } from "@/components/PeriodLedgerPanel";
import { ThresholdsAndRulesPanel } from "@/components/ThresholdsAndRulesPanel";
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

type ScoreKey = "p8" | "p2" | "p6" | "p3" | "p9" | "p1" | "p4" | "p5" | "p7";
type UniverseView = "universe" | "rules" | "plan" | "ledger";

export default function AuditUniversePage() {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);
  const canDelete = role === "HIA_CAE" || role === "Audit_Manager";

  const [view, setView] = useState<UniverseView>("universe");
  const [activeFy, setActiveFy] = useState<string>("");
  const [wb, setWb] = useState<V10Workbook | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingName, setEditingName] = useState("");

  const [newName, setNewName] = useState("");
  const [newDiscFy, setNewDiscFy] = useState("");
  const [newQtr, setNewQtr] = useState("");
  const [showAdd, setShowAdd] = useState(false);

  const load = useCallback(async (fy: string) => {
    setLoading(true);
    setError(null);
    try {
      const qs = fy ? `?active_fy=${encodeURIComponent(fy)}` : "";
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/workbook${qs}`);
      setWb(data);
      setActiveFy(data.active_fy);
      setNewDiscFy((cur) => cur || data.active_fy);
      setNewQtr((cur) => cur || (data.quarter_options[0] ?? ""));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load live Audit Universe from PostgreSQL.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const v = new URLSearchParams(window.location.search).get("view");
      if (v === "rules" || v === "plan" || v === "ledger") setView(v);
    }
    load(getSavedV10Fy());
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
      const updated = data.universe.find((r) => r.entity_id === row.entity_id);
      if (updated) {
        setMsg(`Saved ${updated.entity_id} to PostgreSQL → ${updated.matrix_cell} (${updated.composite_rating}) · ${updated.cycle_label}`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update entity in PostgreSQL.");
    } finally {
      setBusyId(null);
    }
  }

  async function saveRename(row: V10UniverseRow) {
    const trimmed = editingName.trim();
    setEditingId(null);
    if (!trimmed || trimmed === row.entity_name) return;
    await patchRow(row, { entity_name: trimmed });
  }

  async function onDeleteEntity(row: V10UniverseRow) {
    if (!canDelete) return;
    if (!window.confirm(`Delete "${row.entity_name}" (${row.entity_id}) from PostgreSQL?\n\nLinked ERAs and plans will be removed if no audit engagement exists.`)) {
      return;
    }
    setBusyId(row.entity_id);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/universe/${encodeURIComponent(row.entity_id)}?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "DELETE" }
      );
      setWb(data);
      setMsg(`Removed ${row.entity_id} (${row.entity_name}) from PostgreSQL.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete entity.");
    } finally {
      setBusyId(null);
    }
  }

  async function onAddEntity(e: React.FormEvent) {
    e.preventDefault();
    if (readOnly || !newName.trim() || !wb) return;
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/universe?active_fy=${encodeURIComponent(activeFy)}`,
        {
          method: "POST",
          body: JSON.stringify({
            entity_name: newName.trim(),
            discovery_fy: newDiscFy || wb.active_fy,
            target_qtr: newQtr || wb.quarter_options[0],
          }),
        }
      );
      setWb(data);
      setNewName("");
      setShowAdd(false);
      setMsg("Created new auditable entity in PostgreSQL and recomputed Audit Universe, Plan & 12-Year Ledger.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create entity.");
    }
  }

  const inhParams = wb?.methodology.table_1a ?? [];
  const ctlParams = wb?.methodology.table_1b ?? [];
  const fyOptions = wb?.fy_options ?? [];
  const scoreOptions = wb?.score_options ?? [];
  const quarterOptions = wb?.quarter_options ?? [];
  const counts = wb?.methodology.summary.rating_counts ?? {};

  const viewTabs: { key: UniverseView; label: string }[] = [
    { key: "universe", label: "Audit Universe" },
    { key: "rules", label: "Thresholds & Rules" },
    { key: "plan", label: "Annual Audit Plan" },
    { key: "ledger", label: "12-Year Ledger" },
  ];

  return (
    <AppShell>
      {/* Unified Banner with All 4 Live Tabs Inside Audit Universe */}
      <div className="mb-2 border border-[#1B365D] bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#1B365D] px-3 py-2 text-white">
          <div>
            <h1 className="text-xs font-bold uppercase tracking-wide">
              Audit Universe &amp; Dynamic Risk Scoring Engine
            </h1>
            <p className="text-[10px] text-sky-100">
              Live PostgreSQL · Unified Universe, Thresholds &amp; Rules, Annual Audit Plan &amp; 12-Year Ledger
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <div className="flex flex-wrap overflow-hidden rounded border border-white/30">
              {viewTabs.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setView(t.key)}
                  className={`h-7 px-3 text-[11px] font-bold transition-colors ${view === t.key ? "bg-white text-[#1B365D]" : "bg-transparent text-white hover:bg-white/10"}`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            {wb && (
              <label className="flex items-center gap-1.5 rounded bg-white/10 px-2 py-1">
                <span className="font-semibold text-amber-200">Active FY:</span>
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
            )}
            {view === "universe" && !readOnly && wb && (
              <button
                type="button"
                onClick={() => setShowAdd((v) => !v)}
                className="h-7 rounded border border-white/30 bg-emerald-700 px-2.5 text-[11px] font-semibold text-white hover:bg-emerald-600"
              >
                {showAdd ? "Close" : "+ Add Entity"}
              </button>
            )}
          </div>
        </div>
        {wb && (
          <div className="flex flex-wrap items-center justify-between gap-2 bg-[#E6F4EA] px-3 py-1.5 font-mono text-[10px] text-slate-900">
            <span>
              <strong>Universe Summary:</strong>{" "}
              {Object.entries(counts).map(([k, v]) => `${k}: ${v}`).join(" | ")} | Total: {wb.methodology.summary.total_entities}
            </span>
            <span>
              <strong>Active Plan ({activeFy}) Due:</strong> {wb.annual_plan.total_due} audits
            </span>
          </div>
        )}
      </div>

      {error && <div className="mb-2 border border-rose-300 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}
      {msg && <div className="mb-2 border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>}

      {loading && !wb ? (
        <div className="border border-slate-300 bg-white p-6 text-center text-xs text-slate-500">
          Loading live Audit Universe from PostgreSQL…
        </div>
      ) : !wb ? null : view === "rules" ? (
        <ThresholdsAndRulesPanel
          wb={wb}
          activeFy={activeFy}
          onFyChange={onFyChange}
          onWorkbookUpdated={(nextWb) => setWb(nextWb)}
          onSelectView={(v) => setView(v)}
        />
      ) : view === "plan" ? (
        <AnnualAuditPlanPanel
          wb={wb}
          activeFy={activeFy}
          onFyChange={onFyChange}
          onOpenLedger={() => setView("ledger")}
        />
      ) : view === "ledger" ? (
        <PeriodLedgerPanel
          wb={wb}
          activeFy={activeFy}
          onWorkbookUpdated={(nextWb) => setWb(nextWb)}
        />
      ) : (
        <>
          {showAdd && !readOnly && (
            <form onSubmit={onAddEntity} className="mb-2 flex flex-wrap items-end gap-2 border border-slate-400 bg-[#FFFBEB] p-2.5 text-xs">
              <label className="flex flex-col gap-1">
                <span className="text-[10px] font-bold uppercase text-slate-700">Auditable Entity Name</span>
                <input
                  required
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Enter entity name"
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
                  {quarterOptions.map((q) => (
                    <option key={q} value={q}>{q}</option>
                  ))}
                </select>
              </label>
              <button
                type="submit"
                className="h-7 border border-[#1B365D] bg-[#1B365D] px-3 text-xs font-semibold text-white hover:bg-[#0F2540]"
              >
                Create Entity
              </button>
            </form>
          )}

          <div className="max-h-[calc(100vh-215px)] w-full max-w-full overflow-auto border border-slate-400 bg-white">
            <table className="min-w-max border-collapse text-[11px]">
              <thead className="sticky top-0 z-20">
                <tr className="text-center text-[10px] font-bold uppercase tracking-wide text-white">
                  <th colSpan={5} className="border border-slate-500 bg-[#1B365D] px-2 py-1.5">
                    1. Auditable Entity, Discovery FY &amp; Executive Summary
                  </th>
                  <th colSpan={inhParams.length + 4} className="border border-slate-500 bg-[#1E4E3D] px-2 py-1.5">
                    2. Inherent Risk Assessment
                  </th>
                  <th colSpan={ctlParams.length + 4} className="border border-slate-500 bg-[#1A365D] px-2 py-1.5">
                    3. Control Risk Assessment
                  </th>
                  <th colSpan={canDelete ? 7 : 6} className="border border-slate-500 bg-[#4A2545] px-2 py-1.5">
                    4. Matrix Cell, Escalation &amp; Execution Triggers
                  </th>
                </tr>
                <tr className="text-center text-[10px] font-semibold text-white">
                  <th className="sticky left-0 z-30 min-w-[235px] border border-slate-400 bg-[#1B365D] px-2 py-1.5 text-left">Auditable Entity</th>
                  <th className="min-w-[92px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Discovery<br />FY</th>
                  <th className="min-w-[148px] border border-slate-400 bg-[#1B365D] px-2 py-1.5">Entity ID</th>
                  <th className="min-w-[74px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Composite<br />Rating</th>
                  <th className="min-w-[82px] border border-slate-400 bg-[#1B365D] px-1.5 py-1.5">Audit Cycle</th>
                  {inhParams.map((p) => (
                    <th key={p.param_number} title={p.parameter} className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">
                      P{p.param_number}<br />({p.weight_pct})
                    </th>
                  ))}
                  <th className="w-20 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Inherent<br />Score</th>
                  <th className="w-14 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Rating</th>
                  <th className="w-16 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Prior Yr<br />Score</th>
                  <th className="w-24 border border-slate-400 bg-[#1E4E3D] px-1 py-1.5">Trend</th>
                  {ctlParams.map((p) => (
                    <th key={p.param_number} title={p.parameter} className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">
                      P{p.param_number}<br />({p.weight_pct})
                    </th>
                  ))}
                  <th className="w-20 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Control<br />Score</th>
                  <th className="w-14 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Rating</th>
                  <th className="w-16 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Prior Yr<br />Score</th>
                  <th className="w-24 border border-slate-400 bg-[#1A365D] px-1 py-1.5">Trend</th>
                  <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Matrix<br />Cell</th>
                  <th className="min-w-[210px] border border-slate-400 bg-[#4A2545] px-2 py-1.5">Urgency Escalation</th>
                  <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Target<br />Qtr</th>
                  <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Next Qtr</th>
                  <th className="min-w-[235px] border border-slate-400 bg-[#4A2545] px-2 py-1.5">Sampling &amp; Man-Day Rule</th>
                  <th className="w-16 border border-slate-400 bg-[#4A2545] px-1 py-1.5">AAP<br />Seq</th>
                  {canDelete && (
                    <th className="w-20 border border-slate-400 bg-[#4A2545] px-1 py-1.5">Actions</th>
                  )}
                </tr>
              </thead>
              <tbody>
                {wb.universe.length === 0 ? (
                  <tr>
                    <td colSpan={inhParams.length + ctlParams.length + (canDelete ? 20 : 19)} className="px-4 py-8 text-center text-xs text-slate-500">
                      No auditable entities found in PostgreSQL. Click &quot;+ Add Entity&quot; to create one.
                    </td>
                  </tr>
                ) : (
                  wb.universe.map((row) => {
                    const isBusy = busyId === row.entity_id;
                    const isEditing = editingId === row.entity_id;
                    return (
                      <tr key={row.entity_id} className={`hover:bg-slate-50/80 ${isBusy ? "opacity-60" : ""}`}>
                        <td className="sticky left-0 z-10 border border-slate-300 bg-[#FFFBEB] px-2 py-1 font-medium text-slate-900">
                          {isEditing ? (
                            <input
                              autoFocus
                              value={editingName}
                              onChange={(e) => setEditingName(e.target.value)}
                              onBlur={() => saveRename(row)}
                              onKeyDown={(e) => {
                                if (e.key === "Enter") saveRename(row);
                                if (e.key === "Escape") setEditingId(null);
                              }}
                              className="h-6 w-full border border-[#1B365D] bg-white px-1.5 text-[11px]"
                            />
                          ) : (
                            <div className="flex items-center justify-between gap-1.5">
                              <span
                                className="cursor-pointer truncate hover:underline"
                                title={readOnly ? row.entity_name : "Click to rename"}
                                onClick={() => {
                                  if (readOnly) return;
                                  setEditingId(row.entity_id);
                                  setEditingName(row.entity_name);
                                }}
                              >
                                {row.entity_name}
                              </span>
                            </div>
                          )}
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

                        {inhParams.map((p) => {
                          const key = `p${p.param_number}` as ScoreKey;
                          return (
                            <td key={key} className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                              <select
                                disabled={readOnly}
                                value={row[key]}
                                onChange={(e) => patchRow(row, { [key]: Number(e.target.value) })}
                                className="h-6 w-12 border border-slate-300 bg-white text-center font-mono text-[11px] disabled:opacity-70"
                              >
                                {scoreOptions.map((opt) => (
                                  <option key={opt} value={opt}>{opt}</option>
                                ))}
                              </select>
                            </td>
                          );
                        })}
                        <td className="border border-slate-300 bg-[#E6F4EA] px-1.5 py-1 text-center font-mono font-bold tabular-nums text-[#1E4E3D]">
                          {row.inherent_score}
                        </td>
                        <td className="border border-slate-300 bg-[#E6F4EA] px-1 py-1 text-center font-mono font-bold text-[#1E4E3D]">
                          {row.inherent_rating}
                        </td>
                        <td className="border border-slate-300 bg-[#FFFBEB] p-0.5 text-center">
                          <input
                            key={`pi-${row.entity_id}-${row.prior_inh}`}
                            disabled={readOnly}
                            type="number"
                            step="0.01"
                            min="1.00"
                            max="3.00"
                            defaultValue={row.prior_inh}
                            placeholder="—"
                            onBlur={(e) => {
                              const v = e.target.value.trim();
                              if (v !== (row.prior_inh || "")) patchRow(row, { prior_inh: v });
                            }}
                            onKeyDown={(e) => {
                              if (e.key === "Enter") (e.target as HTMLInputElement).blur();
                            }}
                            className="h-6 w-14 border border-slate-200 bg-white text-center font-mono text-[10px] tabular-nums text-slate-800 focus:border-[#1E4E3D] focus:outline-none disabled:bg-transparent"
                          />
                        </td>
                        <td className={`border border-slate-300 bg-[#E6F4EA] px-1 py-1 text-center font-mono text-[10px] ${row.inherent_trend === "Increasing" ? "font-bold text-rose-700" : "text-[#1E4E3D]"}`}>
                          {row.inherent_trend}
                        </td>

                        {ctlParams.map((p) => {
                          const key = `p${p.param_number}` as ScoreKey;
                          return (
                            <td key={key} className="border border-slate-300 bg-[#FFFBEB] px-1 py-0.5 text-center">
                              <select
                                disabled={readOnly}
                                value={row[key]}
                                onChange={(e) => patchRow(row, { [key]: Number(e.target.value) })}
                                className="h-6 w-12 border border-slate-300 bg-white text-center font-mono text-[11px] disabled:opacity-70"
                              >
                                {scoreOptions.map((opt) => (
                                  <option key={opt} value={opt}>{opt}</option>
                                ))}
                              </select>
                            </td>
                          );
                        })}
                        <td className="border border-slate-300 bg-[#EBF8FF] px-1.5 py-1 text-center font-mono font-bold tabular-nums text-[#1A365D]">
                          {row.control_score}
                        </td>
                        <td className="border border-slate-300 bg-[#EBF8FF] px-1 py-1 text-center font-mono font-bold text-[#1A365D]">
                          {row.control_rating}
                        </td>
                        <td className="border border-slate-300 bg-[#FFFBEB] p-0.5 text-center">
                          <input
                            key={`pc-${row.entity_id}-${row.prior_ctl}`}
                            disabled={readOnly}
                            type="number"
                            step="0.01"
                            min="1.00"
                            max="3.00"
                            defaultValue={row.prior_ctl}
                            placeholder="—"
                            onBlur={(e) => {
                              const v = e.target.value.trim();
                              if (v !== (row.prior_ctl || "")) patchRow(row, { prior_ctl: v });
                            }}
                            onKeyDown={(e) => {
                              if (e.key === "Enter") (e.target as HTMLInputElement).blur();
                            }}
                            className="h-6 w-14 border border-slate-200 bg-white text-center font-mono text-[10px] tabular-nums text-slate-800 focus:border-[#1A365D] focus:outline-none disabled:bg-transparent"
                          />
                        </td>
                        <td className={`border border-slate-300 bg-[#EBF8FF] px-1 py-1 text-center font-mono text-[10px] ${row.control_trend === "Increasing" ? "font-bold text-rose-700" : "text-[#1A365D]"}`}>
                          {row.control_trend}
                        </td>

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
                            {quarterOptions.map((q) => (
                              <option key={q} value={q}>{q}</option>
                            ))}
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
                        {canDelete && (
                          <td className="border border-slate-300 px-1 py-0.5 text-center">
                            <button
                              type="button"
                              disabled={isBusy}
                              onClick={() => onDeleteEntity(row)}
                              className="h-6 rounded border border-rose-300 bg-rose-50 px-2 text-[10px] font-semibold text-rose-800 hover:bg-rose-100 disabled:opacity-40"
                            >
                              Delete
                            </button>
                          </td>
                        )}
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </>
      )}
    </AppShell>
  );
}
