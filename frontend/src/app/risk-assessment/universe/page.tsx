"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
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

function kpiPillTone(code: string, active: boolean): string {
  if (active) return "ring-2 ring-[#1B365D] ring-offset-1";
  if (code === "EH") return "border-rose-200 bg-rose-50 text-rose-800 hover:bg-rose-100";
  if (code === "VH") return "border-orange-200 bg-orange-50 text-orange-800 hover:bg-orange-100";
  if (code === "H") return "border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100";
  if (code === "M") return "border-sky-200 bg-sky-50 text-sky-800 hover:bg-sky-100";
  if (code === "L") return "border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100";
  return "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100";
}

function scoreChipTone(val: number): string {
  if (val >= 3) return "bg-rose-50 text-rose-800 border-rose-200";
  if (val === 2) return "bg-amber-50 text-amber-800 border-amber-200";
  return "bg-emerald-50 text-emerald-800 border-emerald-200";
}

export default function AuditUniversePage() {
  const { role } = useAuthStore();
  const readOnly = isReadOnlyRole(role);
  const canDelete = role === "HIA_CAE" || role === "Audit_Manager";

  const [view, setView] = useState<UniverseView>("universe");
  const [editMode, setEditMode] = useState(false);
  const [activeFy, setActiveFy] = useState<string>("");
  const [wb, setWb] = useState<V10Workbook | null>(null);
  const [loading, setLoading] = useState(true);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Filters
  const [searchQ, setSearchQ] = useState("");
  const [ratingFilter, setRatingFilter] = useState<string>("ALL");
  const [cycleFilter, setCycleFilter] = useState<string>("ALL");
  const [qtrFilter, setQtrFilter] = useState<string>("ALL");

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
        setMsg(`Saved ${updated.entity_id} → ${updated.matrix_cell} (${updated.composite_rating}) · ${updated.cycle_label}`);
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
      setMsg("Created new auditable entity in PostgreSQL and recomputed Universe, Plan & 12-Year Ledger.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create entity.");
    }
  }

  const inhParams = wb?.methodology.table_1a ?? [];
  const ctlParams = wb?.methodology.table_1b ?? [];
  const fyOptions = wb?.fy_options ?? [];
  const scoreOptions = wb?.score_options ?? [];
  const quarterOptions = wb?.quarter_options ?? [];
  const cycleOptions = wb?.cycle_options ?? [];
  const counts = wb?.methodology.summary.rating_counts ?? {};

  const filteredUniverse = useMemo(() => {
    const q = searchQ.trim().toLowerCase();
    return (wb?.universe ?? []).filter((r) => {
      if (q && !r.entity_name.toLowerCase().includes(q) && !r.entity_id.toLowerCase().includes(q)) return false;
      if (ratingFilter !== "ALL" && r.composite_rating !== ratingFilter) return false;
      if (cycleFilter !== "ALL" && String(r.cycle_months) !== cycleFilter) return false;
      if (qtrFilter !== "ALL" && r.target_qtr !== qtrFilter) return false;
      return true;
    });
  }, [wb, searchQ, ratingFilter, cycleFilter, qtrFilter]);

  const hasFilters = searchQ.trim() !== "" || ratingFilter !== "ALL" || cycleFilter !== "ALL" || qtrFilter !== "ALL";

  const viewTabs: { key: UniverseView; label: string }[] = [
    { key: "universe", label: "Audit Universe" },
    { key: "rules", label: "Thresholds & Rules" },
    { key: "plan", label: "Annual Audit Plan" },
    { key: "ledger", label: "12-Year Ledger" },
  ];

  return (
    <AppShell>
      {/* Unified Executive Header */}
      <div className="mb-3 overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-2 bg-[#0F2540] px-4 py-2.5 text-white">
          <div>
            <h1 className="text-[13px] font-bold tracking-wide">
              Audit Universe &amp; Dynamic Risk Scoring Engine
            </h1>
            <p className="text-[10px] text-sky-200/90">
              Live PostgreSQL · Single source of truth for Universe, Thresholds &amp; Rules, Annual Audit Plan &amp; 12-Year Ledger
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2 text-[11px]">
            <div className="flex flex-wrap overflow-hidden rounded-md border border-white/20 bg-white/5 p-0.5">
              {viewTabs.map((t) => (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setView(t.key)}
                  className={`rounded px-3 py-1 text-[11px] font-semibold transition-colors ${view === t.key ? "bg-white text-[#0F2540] shadow-sm" : "text-slate-200 hover:bg-white/10 hover:text-white"}`}
                >
                  {t.label}
                </button>
              ))}
            </div>
            {wb && (
              <label className="flex items-center gap-1.5 rounded-md border border-white/20 bg-white/10 px-2.5 py-1">
                <span className="text-[10px] font-semibold uppercase tracking-wide text-amber-200">FY</span>
                <select
                  value={activeFy}
                  onChange={(e) => onFyChange(e.target.value)}
                  className="h-5 rounded bg-amber-100 px-1.5 font-mono text-[11px] font-bold text-slate-900 focus:outline-none"
                >
                  {fyOptions.map((fy) => (
                    <option key={fy} value={fy}>{fy}</option>
                  ))}
                </select>
              </label>
            )}
          </div>
        </div>

        {/* Compact Color-Coded KPI Pills (clickable rating filters) */}
        {wb && (
          <div className="flex flex-wrap items-center justify-between gap-2 bg-slate-50/70 px-4 py-2">
            <div className="flex flex-wrap items-center gap-1.5">
              <button
                type="button"
                onClick={() => setRatingFilter("ALL")}
                className={`rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-bold transition-all ${ratingFilter === "ALL" ? "border-[#0F2540] bg-[#0F2540] text-white" : "border-slate-200 bg-white text-slate-700 hover:bg-slate-100"}`}
              >
                Total: {wb.methodology.summary.total_entities}
              </button>
              {Object.entries(counts).map(([code, cnt]) => {
                const isActive = ratingFilter === code;
                return (
                  <button
                    key={code}
                    type="button"
                    onClick={() => {
                      setView("universe");
                      setRatingFilter(isActive ? "ALL" : code);
                    }}
                    className={`rounded-full border px-2.5 py-0.5 font-mono text-[11px] font-bold transition-all ${kpiPillTone(code, isActive)} ${isActive ? "border-[#0F2540] bg-[#0F2540] text-white" : ""}`}
                  >
                    {code}: {cnt}
                  </button>
                );
              })}
            </div>
            <button
              type="button"
              onClick={() => setView("plan")}
              className="rounded-full border border-indigo-200 bg-indigo-50 px-3 py-0.5 font-mono text-[11px] font-bold text-indigo-800 hover:bg-indigo-100"
            >
              Due ({activeFy}): {wb.annual_plan.total_due} audits
            </button>
          </div>
        )}
      </div>

      {error && <div className="mb-2.5 rounded-md border border-rose-200 bg-rose-50 px-3 py-1.5 text-xs text-rose-900">{error}</div>}
      {msg && <div className="mb-2.5 rounded-md border border-emerald-200 bg-emerald-50 px-3 py-1.5 text-xs text-emerald-900">{msg}</div>}

      {loading && !wb ? (
        <div className="rounded-lg border border-slate-200 bg-white p-8 text-center text-xs text-slate-500">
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
          onOpenLedger={() => setView("ledger")}
        />
      ) : view === "ledger" ? (
        <PeriodLedgerPanel
          wb={wb}
          activeFy={activeFy}
          onWorkbookUpdated={(nextWb) => setWb(nextWb)}
        />
      ) : (
        <div className="space-y-2.5">
          {/* Clean Filter & Mode Toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-200 bg-white px-3.5 py-2 shadow-sm">
            <div className="flex flex-wrap items-center gap-2">
              <input
                value={searchQ}
                onChange={(e) => setSearchQ(e.target.value)}
                placeholder="Search entity name or ID…"
                className="h-8 w-56 rounded-md border border-slate-200 bg-slate-50 px-2.5 text-xs text-slate-800 placeholder:text-slate-400 focus:border-[#0F2540] focus:bg-white focus:outline-none"
              />
              <select
                value={cycleFilter}
                onChange={(e) => setCycleFilter(e.target.value)}
                className="h-8 rounded-md border border-slate-200 bg-white px-2 text-xs text-slate-700 focus:outline-none"
              >
                <option value="ALL">All Cycles</option>
                {cycleOptions.map((c) => (
                  <option key={c} value={String(c)}>{c} Months</option>
                ))}
              </select>
              <select
                value={qtrFilter}
                onChange={(e) => setQtrFilter(e.target.value)}
                className="h-8 rounded-md border border-slate-200 bg-white px-2 text-xs text-slate-700 focus:outline-none"
              >
                <option value="ALL">All Quarters</option>
                {quarterOptions.map((q) => (
                  <option key={q} value={q}>{q}</option>
                ))}
              </select>
              {hasFilters && (
                <button
                  type="button"
                  onClick={() => { setSearchQ(""); setRatingFilter("ALL"); setCycleFilter("ALL"); setQtrFilter("ALL"); }}
                  className="text-xs font-semibold text-slate-500 underline hover:text-slate-800"
                >
                  Clear
                </button>
              )}
              <span className="font-mono text-[10px] text-slate-400">
                Showing {filteredUniverse.length} of {wb.universe.length}
              </span>
            </div>

            {!readOnly && (
              <div className="flex flex-wrap items-center gap-2">
                <button
                  type="button"
                  onClick={() => { setEditMode((v) => !v); setEditingId(null); }}
                  className={`h-8 rounded-md px-3 text-[11px] font-semibold transition-colors ${
                    editMode
                      ? "bg-[#0F2540] text-white hover:bg-[#1B365D]"
                      : "border border-slate-300 bg-white text-slate-800 hover:bg-slate-50"
                  }`}
                >
                  {editMode ? "Done Editing" : "Edit Universe"}
                </button>
                <button
                  type="button"
                  onClick={() => setShowAdd((v) => !v)}
                  className="h-8 rounded-md bg-emerald-600 px-3 text-[11px] font-semibold text-white hover:bg-emerald-500"
                >
                  {showAdd ? "Close" : "+ Add Entity"}
                </button>
              </div>
            )}
          </div>

          {showAdd && !readOnly && (
            <form onSubmit={onAddEntity} className="flex flex-wrap items-end gap-2.5 rounded-lg border border-emerald-200 bg-emerald-50/50 p-3 text-xs">
              <label className="flex flex-col gap-1">
                <span className="text-[10px] font-bold uppercase tracking-wide text-slate-600">Auditable Entity Name</span>
                <input
                  required
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Enter entity name"
                  className="h-8 w-72 rounded-md border border-slate-300 bg-white px-2.5 text-xs focus:border-[#0F2540] focus:outline-none"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[10px] font-bold uppercase tracking-wide text-slate-600">Discovery FY</span>
                <select
                  value={newDiscFy}
                  onChange={(e) => setNewDiscFy(e.target.value)}
                  className="h-8 rounded-md border border-slate-300 bg-white px-2 font-mono text-xs"
                >
                  {fyOptions.map((fy) => (
                    <option key={fy} value={fy}>{fy}</option>
                  ))}
                </select>
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[10px] font-bold uppercase tracking-wide text-slate-600">Target Quarter</span>
                <select
                  value={newQtr}
                  onChange={(e) => setNewQtr(e.target.value)}
                  className="h-8 rounded-md border border-slate-300 bg-white px-2 font-mono text-xs"
                >
                  {quarterOptions.map((q) => (
                    <option key={q} value={q}>{q}</option>
                  ))}
                </select>
              </label>
              <button
                type="submit"
                className="h-8 rounded-md bg-[#0F2540] px-4 text-xs font-semibold text-white hover:bg-[#1B365D]"
              >
                Create Entity
              </button>
            </form>
          )}

          {/* Crisp Table — Clean Read-Only Default, Full Inline Controls in Edit Mode */}
          <div className="max-h-[calc(100vh-265px)] w-full max-w-full overflow-auto rounded-lg border border-slate-200 bg-white shadow-sm">
            <table className="min-w-max border-collapse text-[11px]">
              <thead className="sticky top-0 z-20">
                <tr className="text-center text-[10px] font-bold uppercase tracking-wider text-white">
                  <th colSpan={5} className="border-r border-white/15 bg-[#0F2540] px-2 py-1.5">
                    1. Entity &amp; Summary
                  </th>
                  <th colSpan={inhParams.length + 4} className="border-r border-white/15 bg-[#1E4E3D] px-2 py-1.5">
                    2. Inherent Risk Assessment
                  </th>
                  <th colSpan={ctlParams.length + 4} className="border-r border-white/15 bg-[#1A365D] px-2 py-1.5">
                    3. Control Risk Assessment
                  </th>
                  <th colSpan={editMode && canDelete ? 7 : 6} className="bg-[#4A2545] px-2 py-1.5">
                    4. Matrix, Escalation &amp; Triggers
                  </th>
                </tr>
                <tr className="text-center text-[10px] font-semibold text-white/95">
                  <th className="sticky left-0 z-30 min-w-[235px] border-r border-slate-300 bg-[#0F2540] px-3 py-2 text-left shadow-[2px_0_4px_-2px_rgba(0,0,0,0.2)]">Auditable Entity</th>
                  <th className="min-w-[84px] border-r border-white/10 bg-[#0F2540] px-2 py-2">Disc. FY</th>
                  <th className="min-w-[146px] border-r border-white/10 bg-[#0F2540] px-2 py-2">Entity ID</th>
                  <th className="min-w-[70px] border-r border-white/10 bg-[#0F2540] px-1.5 py-2">Rating</th>
                  <th className="min-w-[78px] border-r border-white/20 bg-[#0F2540] px-1.5 py-2">Cycle</th>
                  {inhParams.map((p) => (
                    <th key={p.param_number} title={p.parameter} className="w-14 border-r border-white/10 bg-[#1E4E3D] px-1 py-2">
                      P{p.param_number}<br /><span className="font-normal opacity-80">{p.weight_pct}</span>
                    </th>
                  ))}
                  <th className="w-16 border-r border-white/10 bg-[#1E4E3D] px-1 py-2">Score</th>
                  <th className="w-12 border-r border-white/10 bg-[#1E4E3D] px-1 py-2">Tier</th>
                  <th className="w-16 border-r border-white/10 bg-[#1E4E3D] px-1 py-2">Prior</th>
                  <th className="w-24 border-r border-white/20 bg-[#1E4E3D] px-1 py-2">Trend</th>
                  {ctlParams.map((p) => (
                    <th key={p.param_number} title={p.parameter} className="w-14 border-r border-white/10 bg-[#1A365D] px-1 py-2">
                      P{p.param_number}<br /><span className="font-normal opacity-80">{p.weight_pct}</span>
                    </th>
                  ))}
                  <th className="w-16 border-r border-white/10 bg-[#1A365D] px-1 py-2">Score</th>
                  <th className="w-12 border-r border-white/10 bg-[#1A365D] px-1 py-2">Tier</th>
                  <th className="w-16 border-r border-white/10 bg-[#1A365D] px-1 py-2">Prior</th>
                  <th className="w-24 border-r border-white/20 bg-[#1A365D] px-1 py-2">Trend</th>
                  <th className="w-18 border-r border-white/10 bg-[#4A2545] px-1.5 py-2">Cell</th>
                  <th className="min-w-[210px] border-r border-white/10 bg-[#4A2545] px-2.5 py-2">Escalation</th>
                  <th className="w-16 border-r border-white/10 bg-[#4A2545] px-1 py-2">Qtr</th>
                  <th className="w-16 border-r border-white/10 bg-[#4A2545] px-1 py-2">Next</th>
                  <th className="min-w-[230px] border-r border-white/10 bg-[#4A2545] px-2.5 py-2">Sampling &amp; Man-Day Rule</th>
                  <th className="w-14 bg-[#4A2545] px-1 py-2">Seq</th>
                  {editMode && canDelete && (
                    <th className="w-20 border-l border-white/15 bg-[#4A2545] px-1.5 py-2">Action</th>
                  )}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredUniverse.length === 0 ? (
                  <tr>
                    <td colSpan={inhParams.length + ctlParams.length + (editMode && canDelete ? 20 : 19)} className="px-4 py-10 text-center text-xs text-slate-500">
                      No matching auditable entities found.
                    </td>
                  </tr>
                ) : (
                  filteredUniverse.map((row) => {
                    const isBusy = busyId === row.entity_id;
                    const isEditingName = editMode && editingId === row.entity_id;
                    return (
                      <tr key={row.entity_id} className={`transition-colors odd:bg-white even:bg-slate-50/40 hover:bg-sky-50/40 ${isBusy ? "opacity-60" : ""}`}>
                        <td className="sticky left-0 z-10 border-r border-slate-200 bg-white px-3 py-2 font-medium text-slate-900 shadow-[2px_0_4px_-2px_rgba(15,23,42,0.08)]">
                          {isEditingName ? (
                            <input
                              autoFocus
                              value={editingName}
                              onChange={(e) => setEditingName(e.target.value)}
                              onBlur={() => saveRename(row)}
                              onKeyDown={(e) => {
                                if (e.key === "Enter") saveRename(row);
                                if (e.key === "Escape") setEditingId(null);
                              }}
                              className="h-6 w-full rounded border border-[#0F2540] bg-white px-1.5 text-[11px]"
                            />
                          ) : (
                            <span
                              className={editMode ? "cursor-pointer hover:underline" : ""}
                              title={editMode ? "Click to rename" : row.entity_name}
                              onClick={() => {
                                if (!editMode) return;
                                setEditingId(row.entity_id);
                                setEditingName(row.entity_name);
                              }}
                            >
                              {row.entity_name}
                            </span>
                          )}
                        </td>
                        <td className="border-r border-slate-100 px-1.5 py-1.5 text-center">
                          {editMode ? (
                            <select
                              value={row.discovery_fy}
                              onChange={(e) => patchRow(row, { discovery_fy: e.target.value })}
                              className="h-6 rounded border border-amber-300 bg-[#FFFBEB] px-1 font-mono text-[10px]"
                            >
                              {fyOptions.map((fy) => (
                                <option key={fy} value={fy}>{fy}</option>
                              ))}
                            </select>
                          ) : (
                            <span className="font-mono text-[10px] text-slate-600">{row.discovery_fy}</span>
                          )}
                        </td>
                        <td className="border-r border-slate-100 px-2 py-2 font-mono text-[10px] text-slate-600">
                          {row.entity_id}
                        </td>
                        <td className="border-r border-slate-100 px-1.5 py-1.5 text-center">
                          <span className={`inline-block rounded px-2 py-0.5 font-mono text-[10px] font-bold ${ratingBadgeClass(row.composite_rating)}`}>
                            {row.composite_rating}
                          </span>
                        </td>
                        <td className="border-r border-slate-200 px-1.5 py-1.5 text-center font-mono text-[10px] text-slate-700 tabular-nums">
                          {row.cycle_label}
                        </td>

                        {/* Inherent Params */}
                        {inhParams.map((p) => {
                          const key = `p${p.param_number}` as ScoreKey;
                          return (
                            <td key={key} className="border-r border-slate-100 px-1 py-1.5 text-center">
                              {editMode ? (
                                <select
                                  value={row[key]}
                                  onChange={(e) => patchRow(row, { [key]: Number(e.target.value) })}
                                  className="h-6 w-11 rounded border border-amber-300 bg-[#FFFBEB] text-center font-mono text-[11px]"
                                >
                                  {scoreOptions.map((opt) => (
                                    <option key={opt} value={opt}>{opt}</option>
                                  ))}
                                </select>
                              ) : (
                                <span className={`inline-flex h-5 w-6 items-center justify-center rounded border font-mono text-[10px] font-bold ${scoreChipTone(row[key])}`}>
                                  {row[key]}
                                </span>
                              )}
                            </td>
                          );
                        })}
                        <td className="border-r border-slate-100 bg-emerald-50/50 px-1.5 py-2 text-center font-mono font-bold text-[#1E4E3D] tabular-nums">
                          {row.inherent_score}
                        </td>
                        <td className="border-r border-slate-100 bg-emerald-50/50 px-1 py-2 text-center font-mono font-bold text-[#1E4E3D]">
                          {row.inherent_rating}
                        </td>
                        <td className="border-r border-slate-100 px-1 py-1 text-center">
                          {editMode ? (
                            <input
                              key={`pi-${row.entity_id}-${row.prior_inh}`}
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
                              className="h-6 w-14 rounded border border-amber-300 bg-[#FFFBEB] text-center font-mono text-[10px] tabular-nums"
                            />
                          ) : (
                            <span className="font-mono text-[10px] text-slate-500 tabular-nums">{row.prior_inh || "—"}</span>
                          )}
                        </td>
                        <td className={`border-r border-slate-200 px-1.5 py-2 text-center text-[10px] ${row.inherent_trend === "Increasing" ? "font-bold text-rose-700" : row.inherent_trend === "Decreasing" ? "font-semibold text-emerald-700" : "text-slate-500"}`}>
                          {row.inherent_trend}
                        </td>

                        {/* Control Params */}
                        {ctlParams.map((p) => {
                          const key = `p${p.param_number}` as ScoreKey;
                          return (
                            <td key={key} className="border-r border-slate-100 px-1 py-1.5 text-center">
                              {editMode ? (
                                <select
                                  value={row[key]}
                                  onChange={(e) => patchRow(row, { [key]: Number(e.target.value) })}
                                  className="h-6 w-11 rounded border border-amber-300 bg-[#FFFBEB] text-center font-mono text-[11px]"
                                >
                                  {scoreOptions.map((opt) => (
                                    <option key={opt} value={opt}>{opt}</option>
                                  ))}
                                </select>
                              ) : (
                                <span className={`inline-flex h-5 w-6 items-center justify-center rounded border font-mono text-[10px] font-bold ${scoreChipTone(row[key])}`}>
                                  {row[key]}
                                </span>
                              )}
                            </td>
                          );
                        })}
                        <td className="border-r border-slate-100 bg-sky-50/50 px-1.5 py-2 text-center font-mono font-bold text-[#1A365D] tabular-nums">
                          {row.control_score}
                        </td>
                        <td className="border-r border-slate-100 bg-sky-50/50 px-1 py-2 text-center font-mono font-bold text-[#1A365D]">
                          {row.control_rating}
                        </td>
                        <td className="border-r border-slate-100 px-1 py-1 text-center">
                          {editMode ? (
                            <input
                              key={`pc-${row.entity_id}-${row.prior_ctl}`}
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
                              className="h-6 w-14 rounded border border-amber-300 bg-[#FFFBEB] text-center font-mono text-[10px] tabular-nums"
                            />
                          ) : (
                            <span className="font-mono text-[10px] text-slate-500 tabular-nums">{row.prior_ctl || "—"}</span>
                          )}
                        </td>
                        <td className={`border-r border-slate-200 px-1.5 py-2 text-center text-[10px] ${row.control_trend === "Increasing" ? "font-bold text-rose-700" : row.control_trend === "Decreasing" ? "font-semibold text-emerald-700" : "text-slate-500"}`}>
                          {row.control_trend}
                        </td>

                        {/* Matrix & Triggers */}
                        <td className="border-r border-slate-100 px-1.5 py-2 text-center font-mono text-[10px] font-bold text-[#4A2545]">
                          {row.matrix_cell}
                        </td>
                        <td className={`border-r border-slate-100 px-2.5 py-2 text-[10px] ${row.composite_rating === "EH" || row.escalated ? "font-semibold text-rose-700" : "text-slate-600"}`}>
                          {row.escalation_label}
                        </td>
                        <td className="border-r border-slate-100 px-1 py-1.5 text-center">
                          {editMode ? (
                            <select
                              value={row.target_qtr}
                              onChange={(e) => patchRow(row, { target_qtr: e.target.value })}
                              className="h-6 w-13 rounded border border-amber-300 bg-[#FFFBEB] text-center font-mono text-[10px]"
                            >
                              {quarterOptions.map((q) => (
                                <option key={q} value={q}>{q}</option>
                              ))}
                            </select>
                          ) : (
                            <span className="rounded-full bg-slate-100 px-2 py-0.5 font-mono text-[10px] font-bold text-slate-700">
                              {row.target_qtr}
                            </span>
                          )}
                        </td>
                        <td className="border-r border-slate-100 px-1 py-2 text-center font-mono text-[10px] font-bold text-[#4A2545]">
                          {row.next_qtr}
                        </td>
                        <td className="border-r border-slate-100 px-2.5 py-2 font-mono text-[10px] text-slate-600">
                          {row.sampling_rule}
                        </td>
                        <td className="px-1 py-2 text-center font-mono text-[10px] font-bold text-slate-700 tabular-nums">
                          {row.aap_seq ?? ""}
                        </td>
                        {editMode && canDelete && (
                          <td className="border-l border-slate-200 px-1.5 py-1.5 text-center">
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
        </div>
      )}
    </AppShell>
  );
}
