"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { AnnualAuditPlanPanel } from "@/components/AnnualAuditPlanPanel";
import { AppShell } from "@/components/AppShell";
import { PeriodLedgerPanel } from "@/components/PeriodLedgerPanel";
import { ThresholdsAndRulesPanel } from "@/components/ThresholdsAndRulesPanel";
import {
  EntityDetailDrawer,
  RiskRatingBadge,
  ScoreChip,
  TrendBadge,
} from "@/components/universe/UniversePrimitives";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { apiFetch } from "@/lib/api";
import { isReadOnlyRole } from "@/lib/rbac";
import {
  formatFyLong,
  globalFyToV10,
  ratingDotColor,
  saveV10Fy,
  v10FyToGlobal,
  type V10UniverseRow,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

type ScoreKey = "p8" | "p2" | "p6" | "p3" | "p9" | "p1" | "p4" | "p5" | "p7";
type UniverseView = "universe" | "rules" | "plan" | "ledger";
type ColGroup = "all" | "inherent" | "control" | "summary";

export default function AuditUniversePage() {
  const { role, financialYear, setFinancialYear } = useAuthStore();
  const readOnly = isReadOnlyRole(role);
  const canDelete = role === "HIA_CAE" || role === "Audit_Manager";

  const [view, setView] = useState<UniverseView>("universe");
  const [colGroup, setColGroup] = useState<ColGroup>("all");
  const [editMode, setEditMode] = useState(false);
  const [activeFy, setActiveFy] = useState<string>(() => globalFyToV10(financialYear));
  const {
    wb,
    setWb,
    loading,
    error,
    setError,
    load: loadCached,
  } = useV10Workbook(activeFy);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  // Filters
  const [searchQ, setSearchQ] = useState("");
  const [ratingFilter, setRatingFilter] = useState<string>("ALL");
  const [cycleFilter, setCycleFilter] = useState<string>("ALL");
  const [lifecycleFilter, setLifecycleFilter] = useState<"ALL" | "ACTIVE" | "SUNSET">("ALL");

  // Slide-over inspection drawer
  const [inspectId, setInspectId] = useState<string | null>(null);
  const [highlightId, setHighlightId] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const ent = new URLSearchParams(window.location.search).get("entity");
    if (!ent) return;
    setHighlightId(ent);
    const el = document.getElementById(`universe-row-${ent}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    const t = window.setTimeout(() => setHighlightId(null), 4000);
    return () => window.clearTimeout(t);
  }, [wb?.universe.length]);

  // Inline rename / add form
  const [editingId, setEditingId] = useState<string | null>(null);
  const [editingName, setEditingName] = useState("");
  const [newName, setNewName] = useState("");
  const [newEntryDate, setNewEntryDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [newDiscFy, setNewDiscFy] = useState("");
  const [newQtr, setNewQtr] = useState("");

  function deriveFyAndQtr(dateStr: string): { fy: string; qtr: string } {
    const m = /^(\d{4})-(\d{2})-(\d{2})$/.exec(dateStr);
    if (!m) return { fy: activeFy, qtr: "Q1" };
    const year = Number(m[1]);
    const month = Number(m[2]);
    const fyStart = month >= 4 ? year : year - 1;
    const fy = `FY ${String(fyStart % 100).padStart(2, "0")}${String((fyStart + 1) % 100).padStart(2, "0")}`;
    const qtr = month >= 4 && month <= 6 ? "Q1" : month >= 7 && month <= 9 ? "Q2" : month >= 10 && month <= 12 ? "Q3" : "Q4";
    return { fy, qtr };
  }

  function onEntryDateChange(dateStr: string) {
    setNewEntryDate(dateStr);
    const derived = deriveFyAndQtr(dateStr);
    setNewDiscFy(derived.fy);
    setNewQtr(derived.qtr);
  }
  const [showAdd, setShowAdd] = useState(false);
  const [showImport, setShowImport] = useState(false);
  const [importing, setImporting] = useState(false);

  // Child panel edit-mode hooks (header contextual CTAs)
  const [rulesEditTrigger, setRulesEditTrigger] = useState(0);
  const [ledgerEditMode, setLedgerEditMode] = useState(false);

  const load = useCallback(async (fy: string) => {
    const data = await loadCached(fy);
    if (data) {
      setActiveFy(data.active_fy);
      setNewDiscFy((cur) => cur || data.active_fy);
      setNewQtr((cur) => cur || (data.quarter_options[0] ?? ""));
    }
  }, [loadCached]);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const sp = new URLSearchParams(window.location.search);
      const v = sp.get("view");
      const entParam = sp.get("entity");
      if (entParam) setInspectId(entParam.trim().toUpperCase());
      if (v === "rules") setView("rules");
      else if (v === "plan") { window.location.replace("/audit-plan"); return; }
      else if (v === "ledger") { window.location.replace("/audit-plan?view=ledger"); return; }
    }
    const target = globalFyToV10(financialYear);
    setActiveFy(target);
    load(target);
  }, [load, financialYear]);

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    if (["FY 2627", "FY 2526", "FY 2728"].includes(nextFy)) {
      setFinancialYear(v10FyToGlobal(nextFy));
    }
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
        setMsg(`Saved ${updated.entity_id} → ${updated.matrix_cell} (${updated.composite_rating}) · ${updated.cycle_months}m`);
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update entity.");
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
      if (inspectId === row.entity_id) setInspectId(null);
      setMsg(`Removed ${row.entity_id} (${row.entity_name}).`);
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
      setMsg("Created new auditable entity and recomputed Universe, Plan & Ledger.");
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
    return (wb?.universe ?? [])
      .filter((r) => {
        if (q && !r.entity_name.toLowerCase().includes(q) && !r.entity_id.toLowerCase().includes(q)) return false;
        if (ratingFilter !== "ALL" && r.composite_rating !== ratingFilter) return false;
        if (cycleFilter !== "ALL" && String(r.cycle_months) !== cycleFilter) return false;
        if (lifecycleFilter === "ACTIVE" && r.disable_date) return false;
        if (lifecycleFilter === "SUNSET" && !r.disable_date) return false;
        return true;
      })
      .sort((a, b) => Number(Boolean(a.disable_date)) - Number(Boolean(b.disable_date)));
  }, [wb, searchQ, ratingFilter, cycleFilter, lifecycleFilter]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "e" || e.key === "E") {
        if (!readOnly && view === "universe") setEditMode((v) => !v);
      } else if (e.key === "/") {
        e.preventDefault();
        document.querySelector<HTMLInputElement>('input[placeholder*="Search entity"]')?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [readOnly, view]);

  const inspectRow = useMemo(
    () => (inspectId && wb ? wb.universe.find((r) => r.entity_id === inspectId) ?? null : null),
    [inspectId, wb]
  );

  const showInh = colGroup === "all" || colGroup === "inherent";
  const showCtl = colGroup === "all" || colGroup === "control";
  const showDetail = colGroup === "all" || colGroup === "summary";
  const hasFilters = searchQ.trim() !== "" || ratingFilter !== "ALL" || cycleFilter !== "ALL";

  const tabs: { key: UniverseView; label: string; count?: number }[] = [
    { key: "universe", label: "Audit Universe", count: wb?.methodology.summary.total_entities },
    { key: "rules", label: "Thresholds & Rules" },
  ];

  function downloadTemplateCsv() {
    const header = "entity_name,entry_date,p8,p2,p6,p3,p9,p1,p4,p5,p7,disable_date";
    const sample1 = "Core Banking Solution (CBS),2026-07-15,3,3,2,2,2,2,2,2,1,";
    const sample2 = "Legacy SMS Gateway,2026-04-10,2,1,2,1,1,2,1,1,2,2027-03-31";
    const blob = new Blob([[header, sample1, sample2].join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "audit-universe-template.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function onImportCsv(e: React.ChangeEvent<HTMLInputElement>) {
    const file = e.target.files?.[0];
    e.target.value = "";
    if (!file || readOnly) return;
    setImporting(true);
    setError(null);
    setMsg(null);
    try {
      const form = new FormData();
      form.append("file", file);
      const data = await apiFetch<V10Workbook & { import_summary?: { imported: number; skipped: number; errors: string[] } }>(
        `/api/v1/v10/universe/import?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "POST", body: form }
      );
      setWb(data);
      const sum = data.import_summary;
      if (sum) {
        setMsg(`Imported ${sum.imported} entity(ies)${sum.skipped ? `, skipped ${sum.skipped}` : ""}.`);
        if (sum.errors.length > 0) setError(sum.errors.join(" · "));
      }
      setShowImport(false);
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed.");
    } finally {
      setImporting(false);
    }
  }

  function exportUniverseCsv() {
    if (!wb) return;
    const esc = (v: unknown) => {
      const s = String(v ?? "");
      const safe = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
      return `"${safe.replace(/"/g, '""')}"`;
    };
    const headers = ["Entity ID", "Entity Name", "Discovery FY", "Rating", "Cycle (M)", "Inherent Score", "Control Score", "Matrix Cell", "Target Qtr", "Execution Status", "Disable Date"];
    const lines = [
      headers.map(esc).join(","),
      ...filteredUniverse.map((r) => [
        r.entity_id, r.entity_name, r.discovery_fy, r.composite_rating, r.cycle_months,
        r.inherent_score, r.control_score, r.matrix_cell, r.target_qtr, r.execution_status, r.disable_date ?? "Active",
      ].map(esc).join(",")),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `audit-universe-${activeFy.replace(/\s+/g, "-")}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <AppShell>
      {/* Unified 2-Row Crisp White Workspace Header (Zero Chrome Stacking) */}
      <div className="mb-3 rounded-xl border border-slate-200 bg-white">
        {/* Row 1: Title + Single FY Selector + Contextual CTA */}
        <div className="flex flex-wrap items-center justify-between gap-3 px-4 py-3">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-[16px] font-semibold tracking-tight text-slate-900">
              Audit Universe &amp; Risk Scoring
            </h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              PostgreSQL Live
            </span>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {view === "universe" && wb && (
              <>
                {!readOnly && (
                  <>
                    <button
                      type="button"
                      onClick={downloadTemplateCsv}
                      className="h-8 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      Template CSV
                    </button>
                    <button
                      type="button"
                      onClick={() => setShowImport((v) => !v)}
                      className="h-8 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
                    >
                      {showImport ? "Close Import" : "Import CSV"}
                    </button>
                  </>
                )}
                <button
                  type="button"
                  onClick={exportUniverseCsv}
                  className="h-8 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  Export CSV
                </button>
              </>
            )}
            {view === "universe" && !readOnly && wb && (
              <button
                type="button"
                onClick={() => setShowAdd((v) => !v)}
                className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-medium text-white hover:bg-slate-800"
              >
                {showAdd ? "Close" : "+ Add Entity"}
              </button>
            )}
            {view === "rules" && !readOnly && wb && (
              <button
                type="button"
                onClick={() => setRulesEditTrigger((n) => n + 1)}
                className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-medium text-white hover:bg-slate-800"
              >
                Edit Thresholds
              </button>
            )}
            {view === "ledger" && !readOnly && wb && (
              <button
                type="button"
                onClick={() => setLedgerEditMode((v) => !v)}
                className={`h-8 rounded-lg px-3 text-xs font-medium transition-colors ${
                  ledgerEditMode
                    ? "bg-amber-600 text-white hover:bg-amber-700"
                    : "bg-[#0F1E33] text-white hover:bg-slate-800"
                }`}
              >
                {ledgerEditMode ? "Done Editing" : "Edit Status"}
              </button>
            )}
          </div>
        </div>

        {/* Row 2: Underlined Tabs + Inline Clickable Risk Distribution Bar */}
        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-200 px-4">
          <nav className="flex items-center gap-5 overflow-x-auto">
            {tabs.map((t) => {
              const active = view === t.key;
              return (
                <button
                  key={t.key}
                  type="button"
                  onClick={() => setView(t.key)}
                  className={`relative flex items-center gap-1.5 whitespace-nowrap border-b-2 py-2.5 text-[13px] font-medium transition-colors ${
                    active
                      ? "border-[#0F1E33] text-slate-900"
                      : "border-transparent text-slate-500 hover:border-slate-300 hover:text-slate-800"
                  }`}
                >
                  <span>{t.label}</span>
                  {typeof t.count === "number" && (
                    <span
                      className={`rounded-full px-1.5 py-0.5 font-mono text-[11px] font-semibold tabular-nums ${
                        active ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-600"
                      }`}
                    >
                      {t.count}
                    </span>
                  )}
                </button>
              );
            })}
          </nav>

          {wb && (
            <div className="flex flex-wrap items-center gap-1.5 py-1.5">
              <button
                type="button"
                onClick={() => { setRatingFilter("ALL"); if (view === "rules" || view === "ledger") setView("universe"); }}
                className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums transition-all ${
                  ratingFilter === "ALL" ? "bg-slate-900 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                Total {wb.methodology.summary.total_entities}
              </button>
              {["EH", "VH", "H", "M", "L"].map((code) => {
                const cnt = counts[code] ?? 0;
                const active = ratingFilter === code;
                return (
                  <button
                    key={code}
                    type="button"
                    onClick={() => {
                      if (view === "rules" || view === "ledger") setView("universe");
                      setRatingFilter(active ? "ALL" : code);
                    }}
                    className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px] font-semibold tabular-nums transition-all ${
                      active
                        ? "border-slate-900 bg-white text-slate-900 ring-2 ring-slate-900/15"
                        : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                    }`}
                  >
                    <span className={`h-1.5 w-1.5 rounded-full ${ratingDotColor(code)}`} />
                    <span>{code} {cnt}</span>
                  </button>
                );
              })}
            </div>
          )}
        </div>
      </div>

      {error && (
        <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800">
          {error}
        </div>
      )}
      {msg && (
        <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-800">
          {msg}
        </div>
      )}

      {loading && !wb ? (
        <div className="rounded-xl border border-slate-200 bg-white p-10 text-center text-xs text-slate-500">
          Loading Audit Universe…
        </div>
      ) : !wb ? null : view === "rules" ? (
        <ThresholdsAndRulesPanel
          wb={wb}
          activeFy={activeFy}
          editTrigger={rulesEditTrigger}
          onWorkbookUpdated={(nextWb) => setWb(nextWb)}
          onSelectView={(v) => setView(v)}
        />
      ) : view === "plan" ? (
        <AnnualAuditPlanPanel
          wb={wb}
          activeFy={activeFy}
          ratingFilter={ratingFilter}
          onRatingFilterChange={setRatingFilter}
          onOpenLedger={() => setView("ledger")}
        />
      ) : view === "ledger" ? (
        <PeriodLedgerPanel
          wb={wb}
          activeFy={activeFy}
          editMode={ledgerEditMode}
          onEditModeChange={setLedgerEditMode}
          onWorkbookUpdated={(nextWb) => setWb(nextWb)}
        />
      ) : (
        <div className="space-y-2.5">
          {/* Compact 1-Row Toolbar */}
          <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2">
            <div className="flex flex-wrap items-center gap-2">
              <div className="relative">
                <svg className="pointer-events-none absolute left-2.5 top-2 h-3.5 w-3.5 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <circle cx="11" cy="11" r="8" />
                  <path d="m21 21-4.3-4.3" />
                </svg>
                <input
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                  placeholder="Search entity or ENT ID…"
                  className="h-8 w-56 rounded-lg border border-slate-200 bg-slate-50 pl-8 pr-2.5 text-xs text-slate-800 placeholder:text-slate-400 focus:border-slate-400 focus:bg-white focus:outline-none"
                />
              </div>
              <select
                value={cycleFilter}
                onChange={(e) => setCycleFilter(e.target.value)}
                className="h-8 rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-700 focus:outline-none"
              >
                <option value="ALL">All Cycles</option>
                {cycleOptions.map((c) => (
                  <option key={c} value={String(c)}>{c}m</option>
                ))}
              </select>
              <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                {(["ALL", "ACTIVE", "SUNSET"] as const).map((lf) => (
                  <button
                    key={lf}
                    type="button"
                    onClick={() => setLifecycleFilter(lf)}
                    className={`rounded-md px-2 py-1 text-[11px] font-semibold transition-colors ${
                      lifecycleFilter === lf
                        ? "bg-white text-slate-900 shadow-sm"
                        : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    {lf === "ALL" ? "All" : lf === "ACTIVE" ? "Active" : "Sunset"}
                  </button>
                ))}
              </div>
              <div className="flex overflow-hidden rounded-lg border border-slate-200 bg-slate-50 p-0.5 text-[11px] font-medium">
                {([
                  { key: "all", label: "All Columns" },
                  { key: "inherent", label: "Inherent" },
                  { key: "control", label: "Control" },
                  { key: "summary", label: "Summary" },
                ] as { key: ColGroup; label: string }[]).map((g) => (
                  <button
                    key={g.key}
                    type="button"
                    onClick={() => setColGroup(g.key)}
                    className={`rounded-md px-2.5 py-1 transition-colors ${
                      colGroup === g.key ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
                    }`}
                  >
                    {g.label}
                  </button>
                ))}
              </div>
              {hasFilters && (
                <button
                  type="button"
                  onClick={() => { setSearchQ(""); setRatingFilter("ALL"); setCycleFilter("ALL"); }}
                  className="text-xs font-medium text-slate-500 hover:text-slate-900 hover:underline"
                >
                  Clear
                </button>
              )}
            </div>

            <div className="flex items-center gap-2">
              <select
                id="ra-sheet-select"
                aria-label="RA Sheet"
                value={activeFy}
                onChange={(e) => onFyChange(e.target.value)}
                className="h-8 rounded-lg border border-teal-700/30 bg-teal-50/70 px-2.5 font-mono text-xs font-bold text-teal-900 focus:border-teal-700 focus:outline-none"
              >
                {(wb?.fy_options ?? ["FY 2627", "FY 2728"]).map((fy) => {
                  const digits = fy.replace(/[^0-9]/g, "");
                  const raLabel = digits.length >= 4 ? `RA${digits.slice(-4)}` : fy;
                  return (
                    <option key={fy} value={fy}>
                      {raLabel} ({formatFyLong(fy)})
                    </option>
                  );
                })}
              </select>
              {!readOnly && (
                <button
                  type="button"
                  onClick={() => { setEditMode((v) => !v); setEditingId(null); }}
                  className={`h-8 rounded-lg px-3 text-xs font-medium transition-colors ${
                    editMode
                      ? "bg-amber-600 text-white hover:bg-amber-700"
                      : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {editMode ? "Done Editing" : "Edit Universe"}
                </button>
              )}
            </div>
          </div>

          {editMode && !readOnly && (
            <div className="flex items-center justify-between rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900">
              <span><strong>Editing Mode Active</strong> — Every change to entity name, Discovery FY, P1–P9 scores, or Prior Yr score saves immediately to PostgreSQL.</span>
              <button type="button" onClick={() => setEditMode(false)} className="font-semibold underline">
                Exit
              </button>
            </div>
          )}

          {showImport && !readOnly && (
            <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
                <div>
                  <h3 className="font-semibold text-slate-900">Import Auditable Entities (CSV)</h3>
                  <p className="mt-0.5 text-[11px] text-slate-500">
                    Use <code className="rounded bg-slate-100 px-1 font-mono">entry_date</code> (<code className="font-mono">YYYY-MM-DD</code>) to auto-compute <strong>Discovery FY</strong> &amp; <strong>Quarter</strong>. Leave <code className="rounded bg-slate-100 px-1 font-mono">disable_date</code> blank for Active entities.
                  </p>
                </div>
                <button
                  type="button"
                  onClick={downloadTemplateCsv}
                  className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-3 text-[11px] font-semibold text-slate-800 hover:bg-slate-100"
                >
                  Download Template CSV
                </button>
              </div>
              <div className="mt-2.5 rounded-lg bg-slate-50 px-3 py-2 font-mono text-[11px] text-slate-600 overflow-x-auto">
                entity_name,entry_date,p8,p2,p6,p3,p9,p1,p4,p5,p7,disable_date
              </div>
              <div className="mt-3 flex items-center gap-3">
                <label className="inline-flex h-8 cursor-pointer items-center rounded-lg bg-[#0F1E33] px-3.5 text-xs font-medium text-white hover:bg-slate-800">
                  {importing ? "Importing…" : "Choose CSV File & Import"}
                  <input
                    type="file"
                    accept=".csv,text/csv"
                    disabled={importing}
                    onChange={onImportCsv}
                    className="hidden"
                  />
                </label>
                <span className="text-[11px] text-slate-500">UTF-8 CSV · P1–P9 values must be 1, 2, or 3</span>
              </div>
            </div>
          )}

          {showAdd && !readOnly && (
            <form onSubmit={onAddEntity} className="flex flex-wrap items-end gap-2.5 rounded-xl border border-slate-200 bg-white p-3.5 text-xs shadow-sm">
              <label className="flex flex-col gap-1">
                <span className="text-[11px] font-medium text-slate-600">Auditable Entity Name</span>
                <input
                  required
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="Enter entity name"
                  className="h-8 w-72 rounded-lg border border-slate-200 bg-white px-2.5 text-xs focus:border-slate-500 focus:outline-none"
                />
              </label>
              <label className="flex flex-col gap-1">
                <span className="text-[11px] font-medium text-slate-600">Entry Date</span>
                <input
                  type="date"
                  value={newEntryDate}
                  onChange={(e) => onEntryDateChange(e.target.value)}
                  className="h-8 rounded-lg border border-slate-200 bg-white px-2 font-mono text-xs focus:border-slate-500 focus:outline-none"
                />
              </label>
              <div className="flex flex-col gap-1">
                <span className="text-[11px] font-medium text-slate-600">Auto FY &amp; Quarter</span>
                <div className="flex h-8 items-center rounded-lg border border-slate-200 bg-slate-50 px-3 font-mono text-xs font-semibold text-slate-800">
                  {(() => {
                    const d = deriveFyAndQtr(newEntryDate);
                    return `${formatFyLong(d.fy)} · ${d.qtr}`;
                  })()}
                </div>
              </div>
              <button
                type="submit"
                className="h-8 rounded-lg bg-[#0F1E33] px-4 text-xs font-medium text-white hover:bg-slate-800"
              >
                Create Entity
              </button>
            </form>
          )}

          {/* Institutional Neutral Data Grid (Zero Rainbow Headers) */}
          <div className="max-h-[calc(100vh-240px)] w-full max-w-full overflow-auto rounded-xl border border-slate-200 bg-white shadow-sm">
            <table className="min-w-max border-collapse text-xs">
              <thead className="sticky top-0 z-20 bg-white">
                <tr className="border-b border-slate-200 bg-[#F8FAFC] text-[11px] font-bold uppercase tracking-wider text-slate-700">
                  <th className="sticky left-0 z-30 border-b-2 border-r-2 border-b-slate-800 border-r-slate-200 bg-[#F8FAFC] px-4 py-2.5 text-left text-slate-900">
                    1. Auditable Entity, Discovery FY &amp; Summary
                  </th>
                  {showInh && (
                    <th colSpan={inhParams.length + 4} className="border-b-2 border-r-2 border-b-emerald-600 border-r-slate-200 bg-emerald-50/40 px-3 py-2.5 text-center text-emerald-900">
                      2. Inherent Risk Assessment (RBI Para 22 Parameters)
                    </th>
                  )}
                  {showCtl && (
                    <th colSpan={ctlParams.length + 4} className="border-b-2 border-r-2 border-b-blue-600 border-r-slate-200 bg-sky-50/40 px-3 py-2.5 text-center text-blue-900">
                      3. Control Risk Assessment (RBI Para 22 Parameters)
                    </th>
                  )}
                  {showDetail && (
                    <th colSpan={editMode && canDelete ? 8 : 7} className="border-b-2 border-r-2 border-b-slate-600 border-r-slate-200 bg-slate-100/70 px-3 py-2.5 text-center text-slate-800">
                      4. Matrix Cell, Escalation &amp; Execution Triggers
                    </th>
                  )}
                  <th className="sticky right-0 z-30 border-b-2 border-l border-b-slate-900 border-l-slate-200 bg-[#F8FAFC] px-3 py-2.5 text-center text-slate-900">
                    Composite
                  </th>
                </tr>
                <tr className="border-b border-slate-200 bg-white text-[11px] font-semibold text-slate-600">
                  <th className="sticky left-0 z-30 min-w-[240px] border-r-2 border-slate-200 bg-white px-4 py-2.5 text-left shadow-[2px_0_6px_-2px_rgba(15,23,42,0.06)]">
                    Auditable Entity (Type Here) / Entity ID
                  </th>
                  {showInh && (
                    <>
                      {[...inhParams].sort((a, b) => a.param_number - b.param_number).map((p) => {
                        const SHORT_LABELS: Record<number, string> = {
                          2: "Business Line Changes",
                          3: "Mgmt / Key Staff",
                          6: "Industry & Cyber",
                          8: "Volume & Complexity",
                          9: "Budget Variations",
                        };
                        return (
                        <th
                          key={p.param_number}
                          title={`P${p.param_number}: ${p.parameter}\n1: ${p.score_1}\n2: ${p.score_2}\n3: ${p.score_3}`}
                          className="min-w-[116px] cursor-default border-r border-slate-100 bg-white px-2 py-2.5 text-center leading-snug"
                        >
                          <div className="text-slate-800">P{p.param_number}: {SHORT_LABELS[p.param_number] ?? p.parameter}</div>
                          <div className="font-mono text-[11px] font-medium text-emerald-700">{p.weight_pct} · [1–3]</div>
                        </th>
                        );
                      })}
                      <th className="min-w-[82px] border-r border-slate-100 bg-emerald-50/50 px-2 py-2.5 text-center leading-snug text-emerald-950">Inherent<br />Score</th>
                      <th className="min-w-[72px] border-r border-slate-100 bg-emerald-50/50 px-1.5 py-2.5 text-center leading-snug text-emerald-950">Inherent<br />Rating</th>
                      <th className="min-w-[72px] border-r border-slate-100 px-1.5 py-2.5 text-center leading-snug">Prior Yr<br />Inherent</th>
                      <th className="min-w-[96px] border-r-2 border-slate-200 px-2 py-2.5 text-center leading-snug">Inherent<br />Trend</th>
                    </>
                  )}
                  {showCtl && (
                    <>
                      {[...ctlParams].sort((a, b) => a.param_number - b.param_number).map((p) => {
                        const SHORT_LABELS: Record<number, string> = {
                          1: "Prev Internal Audit",
                          4: "RBI Exam Report",
                          5: "External Audit",
                          7: "Time Since Audit",
                        };
                        return (
                        <th
                          key={p.param_number}
                          title={`P${p.param_number}: ${p.parameter}\n1: ${p.score_1}\n2: ${p.score_2}\n3: ${p.score_3}`}
                          className="min-w-[116px] cursor-default border-r border-slate-100 bg-white px-2 py-2.5 text-center leading-snug"
                        >
                          <div className="text-slate-800">P{p.param_number}: {SHORT_LABELS[p.param_number] ?? p.parameter}</div>
                          <div className="font-mono text-[11px] font-medium text-blue-700">{p.weight_pct} · [1–3]</div>
                        </th>
                        );
                      })}
                      <th className="min-w-[82px] border-r border-slate-100 bg-sky-50/50 px-2 py-2.5 text-center leading-snug text-blue-950">Control<br />Score</th>
                      <th className="min-w-[72px] border-r border-slate-100 bg-sky-50/50 px-1.5 py-2.5 text-center leading-snug text-blue-950">Control<br />Rating</th>
                      <th className="min-w-[72px] border-r border-slate-100 px-1.5 py-2.5 text-center leading-snug">Prior Yr<br />Control</th>
                      <th className="min-w-[88px] border-r-2 border-slate-200 px-2 py-2.5 text-center leading-snug">Control<br />Trend</th>
                    </>
                  )}
                  {showDetail && (
                    <>
                      <th className="w-20 border-r border-slate-100 px-2 py-2.5 text-center leading-snug">Matrix<br />Cell</th>
                      <th className="min-w-[195px] border-r border-slate-100 px-3 py-2.5 text-left leading-snug">RBI Cell C Urgency<br />Escalation</th>
                      <th className="w-24 border-r border-slate-100 px-2 py-2.5 text-center leading-snug">Target Qtr<br />(Q1–Q4)</th>
                      <th className="w-24 border-r border-slate-100 px-2 py-2.5 text-center leading-snug">Next Qtr<br />(Roll-Fwd)</th>
                      <th className="min-w-[260px] border-r border-slate-100 px-3 py-2.5 text-left leading-snug">Sampling &amp; Man-Day<br />Execution Rule</th>
                      <th className="w-24 border-r border-slate-100 px-2 py-2.5 text-center leading-snug">Start<br />Date</th>
                      <th className="min-w-[140px] border-r-2 border-slate-200 px-2 py-2.5 text-center leading-snug">Disable Date<br />(Sunset)</th>
                      {editMode && canDelete && (
                        <th className="w-20 border-r border-slate-200 px-2 py-2.5 text-center">Delete</th>
                      )}
                    </>
                  )}
                  <th className="sticky right-0 z-30 min-w-[146px] border-l border-slate-200 bg-white px-3 py-2.5 text-center leading-snug shadow-[-4px_0_8px_-2px_rgba(15,23,42,0.06)]">
                    Composite Risk<br />Rating &amp; Cycle
                  </th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {filteredUniverse.length === 0 ? (
                  <tr>
                    <td colSpan={24} className="px-4 py-12 text-center text-xs text-slate-500">
                      No matching auditable entities.
                    </td>
                  </tr>
                ) : (
                  filteredUniverse.map((row) => {
                    const isBusy = busyId === row.entity_id;
                    const isEditingName = editMode && editingId === row.entity_id;
                    return (
                      <tr
                        key={row.entity_id}
                        id={`universe-row-${row.entity_id}`}
                        onClick={() => { if (!editMode) setInspectId(row.entity_id); }}
                        className={`group transition-colors ${
                          highlightId === row.entity_id
                            ? "bg-amber-50/70 ring-2 ring-inset ring-amber-400"
                            : row.disable_date
                              ? "bg-rose-50/35 hover:bg-rose-50/60"
                              : "even:bg-slate-50/35 hover:bg-sky-50/40"
                        } ${!editMode ? "cursor-pointer" : ""} ${isBusy ? "opacity-60" : ""}`}
                      >
                        {/* Sticky Left Stacked Identity (100% opaque — zero bleed-through on horizontal scroll) */}
                        <td className={`sticky left-0 z-10 border-r-2 border-slate-200 px-4 py-2.5 shadow-[2px_0_6px_-2px_rgba(15,23,42,0.08)] ${
                          row.disable_date
                            ? "bg-[#FFF1F2] group-hover:bg-[#FFE4E6]"
                            : "bg-white group-even:bg-[#F8FAFC] group-hover:bg-[#F0F9FF]"
                        }`}>
                          {isEditingName ? (
                            <input
                              autoFocus
                              value={editingName}
                              onClick={(e) => e.stopPropagation()}
                              onChange={(e) => setEditingName(e.target.value)}
                              onBlur={() => saveRename(row)}
                              onKeyDown={(e) => {
                                if (e.key === "Enter") saveRename(row);
                                if (e.key === "Escape") setEditingId(null);
                              }}
                              className="h-7 w-full rounded-md border border-slate-500 bg-white px-2 text-[13px] font-medium"
                            />
                          ) : (
                            <div className="min-w-0">
                              <div
                                title={editMode ? "Click to rename" : row.entity_name}
                                onClick={(e) => {
                                  if (!editMode) return;
                                  e.stopPropagation();
                                  setEditingId(row.entity_id);
                                  setEditingName(row.entity_name);
                                }}
                                className={`truncate text-[13px] font-medium ${
                                  row.disable_date ? "line-through text-slate-500" : "text-slate-900"
                                } ${editMode ? "hover:underline" : ""}`}
                              >
                                {row.entity_name}
                              </div>
                              <div className="mt-0.5 font-mono text-[11px] text-slate-500">
                                {row.entity_id}
                              </div>
                            </div>
                          )}
                        </td>

                        {showInh && (
                          <>
                            {inhParams.map((p) => {
                              const key = `p${p.param_number}` as ScoreKey;
                              return (
                                <td key={key} className="px-1 py-2 text-center" onClick={(e) => editMode && e.stopPropagation()}>
                                  {editMode ? (
                                    <select
                                      value={row[key]}
                                      onChange={(e) => patchRow(row, { [key]: Number(e.target.value) })}
                                      className="h-7 w-11 rounded-md border border-slate-300 bg-white text-center font-mono text-xs font-semibold"
                                    >
                                      {scoreOptions.map((opt) => (
                                        <option key={opt} value={opt}>{opt}</option>
                                      ))}
                                    </select>
                                  ) : (
                                    <ScoreChip value={row[key]} />
                                  )}
                                </td>
                              );
                            })}
                            <td className="bg-emerald-50/45 px-1.5 py-2 text-center font-mono text-xs font-bold tabular-nums text-emerald-950">
                              {row.inherent_score}
                            </td>
                            <td className="bg-emerald-50/45 px-1 py-2 text-center">
                              <RiskRatingBadge code={row.inherent_rating} />
                            </td>
                            <td className="px-1 py-2 text-center" onClick={(e) => editMode && e.stopPropagation()}>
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
                                  className="h-7 w-14 rounded-md border border-slate-300 bg-white text-center font-mono text-[11px] tabular-nums"
                                />
                              ) : (
                                <span className="font-mono text-[11px] tabular-nums text-slate-500">
                                  {row.prior_inh || "—"}
                                </span>
                              )}
                            </td>
                            <td className="border-r border-slate-200 px-1.5 py-2 text-center">
                              <TrendBadge trend={row.inherent_trend} />
                            </td>
                          </>
                        )}

                        {showCtl && (
                          <>
                            {ctlParams.map((p) => {
                              const key = `p${p.param_number}` as ScoreKey;
                              return (
                                <td key={key} className="px-1 py-2 text-center" onClick={(e) => editMode && e.stopPropagation()}>
                                  {editMode ? (
                                    <select
                                      value={row[key]}
                                      onChange={(e) => patchRow(row, { [key]: Number(e.target.value) })}
                                      className="h-7 w-11 rounded-md border border-slate-300 bg-white text-center font-mono text-xs font-semibold"
                                    >
                                      {scoreOptions.map((opt) => (
                                        <option key={opt} value={opt}>{opt}</option>
                                      ))}
                                    </select>
                                  ) : (
                                    <ScoreChip value={row[key]} />
                                  )}
                                </td>
                              );
                            })}
                            <td className="bg-sky-50/50 px-1.5 py-2 text-center font-mono text-xs font-bold tabular-nums text-slate-900">
                              {row.control_score}
                            </td>
                            <td className="bg-sky-50/50 px-1 py-2 text-center">
                              <RiskRatingBadge code={row.control_rating} />
                            </td>
                            <td className="px-1 py-2 text-center" onClick={(e) => editMode && e.stopPropagation()}>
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
                                  className="h-7 w-14 rounded-md border border-slate-300 bg-white text-center font-mono text-[11px] tabular-nums"
                                />
                              ) : (
                                <span className="font-mono text-[11px] tabular-nums text-slate-500">
                                  {row.prior_ctl || "—"}
                                </span>
                              )}
                            </td>
                            <td className="border-r border-slate-200 px-1.5 py-2 text-center">
                              <TrendBadge trend={row.control_trend} />
                            </td>
                          </>
                        )}

                        {showDetail && (
                          <>
                            <td className="px-1.5 py-2 text-center font-mono text-xs font-semibold text-slate-700">
                              {row.matrix_cell}
                            </td>
                            <td className="px-2.5 py-2 text-[11px] font-medium text-slate-700 whitespace-nowrap">
                              {row.escalated ? (
                                <span className="inline-flex rounded border border-red-200 bg-red-50 px-1.5 py-0.5 font-semibold text-red-700">
                                  {row.escalation_label}
                                </span>
                              ) : (
                                <span className="text-slate-500">{row.escalation_label}</span>
                              )}
                            </td>
                            <td className="px-1.5 py-2 text-center" onClick={(e) => editMode && e.stopPropagation()}>
                              {editMode ? (
                                <select
                                  value={row.target_qtr}
                                  onChange={(e) => patchRow(row, { target_qtr: e.target.value })}
                                  className="h-7 rounded-md border border-slate-300 bg-white px-1.5 font-mono text-[11px]"
                                >
                                  {quarterOptions.map((q) => (
                                    <option key={q} value={q}>{q}</option>
                                  ))}
                                </select>
                              ) : (
                                <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] font-medium text-slate-700">
                                  {row.target_qtr}
                                </span>
                              )}
                            </td>
                            <td className="px-1.5 py-2 text-center">
                              <span className="rounded-md bg-slate-50 px-2 py-0.5 font-mono text-[11px] font-medium text-slate-600 ring-1 ring-slate-200">
                                {row.next_qtr}
                              </span>
                            </td>
                            <td className="px-3 py-2 font-mono text-[11px] text-slate-600 whitespace-nowrap">
                              {row.sampling_rule}
                            </td>
                            <td className="border-r border-slate-200 px-1.5 py-2 text-center" onClick={(e) => editMode && e.stopPropagation()}>
                              {editMode ? (
                                <select
                                  value={row.discovery_fy}
                                  onChange={(e) => patchRow(row, { discovery_fy: e.target.value })}
                                  className="h-7 rounded-md border border-slate-300 bg-white px-1 font-mono text-[11px]"
                                >
                                  {fyOptions.map((fy) => (
                                    <option key={fy} value={fy}>{formatFyLong(fy)}</option>
                                  ))}
                                </select>
                              ) : (
                                <span className="font-mono text-[11px] text-slate-500 whitespace-nowrap">
                                  {formatFyLong(row.discovery_fy)}
                                </span>
                              )}
                            </td>
                            <td className="border-r border-slate-200 px-2 py-2 text-center" onClick={(e) => e.stopPropagation()}>
                              {editMode && !readOnly ? (
                                <div className="flex items-center justify-center gap-1">
                                  <input
                                    type="date"
                                    aria-label={`Disable date for ${row.entity_name}`}
                                    value={row.disable_date ?? ""}
                                    onChange={(e) => patchRow(row, { disable_date: e.target.value })}
                                    className="h-7 rounded-md border border-slate-300 bg-white px-1 font-mono text-[11px]"
                                  />
                                  {row.disable_date && (
                                    <button
                                      type="button"
                                      title="Re-enable entity"
                                      onClick={() => patchRow(row, { disable_date: "" })}
                                      className="rounded border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100"
                                    >
                                      ×
                                    </button>
                                  )}
                                </div>
                              ) : row.disable_date ? (
                                <span className="inline-flex items-center rounded-full border border-rose-200 bg-rose-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-rose-700 whitespace-nowrap">
                                  Sunset {row.disable_date}
                                </span>
                              ) : (
                                <span className="inline-flex items-center rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-700">
                                  Active
                                </span>
                              )}
                            </td>
                            {editMode && canDelete && (
                              <td className="border-r border-slate-200 px-1.5 py-2 text-center" onClick={(e) => e.stopPropagation()}>
                                <button
                                  type="button"
                                  disabled={isBusy}
                                  onClick={() => onDeleteEntity(row)}
                                  className="rounded-md border border-red-200 bg-red-50 px-2 py-1 text-[11px] font-medium text-red-700 hover:bg-red-100 disabled:opacity-40"
                                >
                                  Delete
                                </button>
                              </td>
                            )}
                          </>
                        )}

                        {/* Sticky Right Composite Outcome */}
                        <td className="sticky right-0 z-10 border-l border-slate-200 bg-white px-3 py-2 shadow-[-4px_0_8px_-2px_rgba(15,23,42,0.04)] group-hover:bg-slate-50">
                          <div className="flex items-center justify-between gap-2">
                            <div className="flex items-center gap-1.5">
                              <RiskRatingBadge code={row.composite_rating} />
                              <span className="font-mono text-[11px] font-medium text-slate-500">
                                {row.cycle_months}m
                              </span>
                            </div>
                            <button
                              type="button"
                              aria-label={`Inspect ${row.entity_name}`}
                              onClick={(e) => { e.stopPropagation(); setInspectId(row.entity_id); }}
                              className="rounded p-1 text-slate-400 hover:bg-slate-200/70 hover:text-slate-700"
                            >
                              <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                                <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
                              </svg>
                            </button>
                          </div>
                        </td>
                      </tr>
                    );
                  })
                )}
              </tbody>
            </table>
          </div>
        </div>
      )}

      <EntityDetailDrawer
        row={inspectRow}
        inhParams={inhParams}
        ctlParams={ctlParams}
        scoreOptions={scoreOptions}
        editMode={editMode}
        readOnly={readOnly}
        onClose={() => setInspectId(null)}
        onScoreChange={(r, key, val) => patchRow(r, { [key]: val })}
        onDisableDateChange={(r, dateStr) => patchRow(r, { disable_date: dateStr })}
        onOpenLedger={() => { window.location.href = "/audit-plan?view=ledger"; }}
        onOpenPlan={() => { window.location.href = "/audit-plan"; }}
      />
    </AppShell>
  );
}
