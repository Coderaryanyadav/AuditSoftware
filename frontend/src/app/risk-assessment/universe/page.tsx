"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useCallback, useEffect, useMemo, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { FySelect } from "@/components/ui/FySelect";
import { ImportCsvPanel } from "@/features/universe/ImportCsvPanel";
import { ThresholdsAndRulesPanel } from "@/components/ThresholdsAndRulesPanel";
import {
  MasterRegistryTable,
  type MasterLifecycleFilter,
} from "@/components/universe/MasterRegistryTable";
import {
  EntityDetailDrawer,
  RiskRatingBadge,
  ScoreChip,
  TrendBadge,
} from "@/components/universe/UniversePrimitives";
import { useV10Workbook } from "@/features/universe/useV10Workbook";
import { apiFetch } from "@/lib/api";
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
type UniverseView = "universe" | "rules";
type ColGroup = "all" | "inherent" | "control" | "summary";

function todayIstIso(): string {
  return new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
  }).format(new Date());
}

export function AuditUniversePageView({ initialMode = "master" }: { initialMode?: "master" | "scoring" }) {
  const router = useRouter();
  const searchParams = useSearchParams();
  const { role, financialYear, setFinancialYear } = useAuthStore();
  // Match backend PATCH/POST /api/v1/v10/universe (HIA_CAE or Audit_Manager)
  const canEditUniverse = role === "HIA_CAE" || role === "Audit_Manager";
  const canEditRules = role === "HIA_CAE";
  const readOnly = !canEditUniverse;
  const canDelete = canEditUniverse;

  const [view, setView] = useState<UniverseView>("universe");
  const [universeMode, setUniverseMode] = useState<"master" | "scoring">(initialMode);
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
  const [backfillBusy, setBackfillBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);

  // Filters
  const [searchQ, setSearchQ] = useState("");
  const [ratingFilter, setRatingFilter] = useState<string>("ALL");
  const [cycleFilter, setCycleFilter] = useState<string>("ALL");
  const [discoveryFyFilter, setDiscoveryFyFilter] = useState<string>("ALL");
  const [lifecycleFilter, setLifecycleFilter] = useState<MasterLifecycleFilter>("ALL");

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
  const [newEntryDate, setNewEntryDate] = useState(() => todayIstIso());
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

  // Child panel edit-mode hook (header contextual CTA)
  const [rulesEditTrigger, setRulesEditTrigger] = useState(0);

  const load = useCallback(async (fy: string) => {
    const data = await loadCached(fy);
    if (data) {
      setActiveFy(data.active_fy);
      setNewDiscFy((cur) => cur || data.active_fy);
      setNewQtr((cur) => cur || (data.quarter_options[0] ?? ""));
    }
  }, [loadCached]);

  useEffect(() => {
    const v = searchParams.get("view");
    const mode = searchParams.get("mode");
    const entParam = searchParams.get("entity");
    if (entParam) setInspectId(entParam.trim().toUpperCase());
    if (mode === "scoring") setUniverseMode("scoring");
    else if (mode === "master") setUniverseMode("master");
    else setUniverseMode(initialMode);
    if (v === "rules") { router.replace("/configurator"); return; }
    else if (v === "plan") { router.replace("/audit-plan"); return; }
    else if (v === "ledger") { router.replace("/period-ledger"); return; }
    const target = globalFyToV10(financialYear);
    setActiveFy(target);
    load(target);
  }, [load, financialYear, router, searchParams, initialMode]);

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    setFinancialYear(v10FyToGlobal(nextFy));
    load(nextFy);
  }

  const [raYearTabs, setRaYearTabs] = useState<string[]>(["FY 2627"]);
  const [showAddYear, setShowAddYear] = useState(false);
  const [showCsvMenu, setShowCsvMenu] = useState(false);
  const [addingYearBusy, setAddingYearBusy] = useState(false);
  const [blankYears, setBlankYears] = useState<string[]>([]);
  const isBlankYear = false;
  const [changedOnly, setChangedOnly] = useState(false);
  const [frozenYears, setFrozenYears] = useState<string[]>([]);
  const [savingRaState, setSavingRaState] = useState(false);
  const isFrozenYear = universeMode === "scoring" && frozenYears.includes(activeFy);

  const [raEntitySnapshots, setRaEntitySnapshots] = useState<Record<string, string[]>>({});
  const [raPriorScores, setRaPriorScores] = useState<Record<string, Record<string, { inh: string; ctl: string }>>>({});

  const persistRaState = useCallback(
    async (next: {
      year_tabs: string[];
      blank_years: string[];
      frozen_years?: string[];
      snapshots: Record<string, string[]>;
      prior_scores: Record<string, Record<string, { inh: string; ctl: string }>>;
    }) => {
      try {
        await apiFetch("/api/v1/v10/ra-state", {
          method: "PUT",
          body: JSON.stringify(next),
        });
      } catch (err) {
        setError(err instanceof Error ? `Failed to save Risk Assessment state: ${err.message}` : "Failed to save Risk Assessment state.");
      }
    },
    []
  );

  useEffect(() => {
    let active = true;
    apiFetch<{
      year_tabs: string[];
      blank_years: string[];
      frozen_years?: string[];
      snapshots: Record<string, string[]>;
      prior_scores: Record<string, Record<string, { inh: string; ctl: string }>>;
    }>("/api/v1/v10/ra-state", { cache: "no-store" })
      .then((res) => {
        if (!active || !res) return;
        if (Array.isArray(res.year_tabs) && res.year_tabs.length > 0) setRaYearTabs(res.year_tabs);
        if (Array.isArray(res.blank_years)) setBlankYears(res.blank_years);
        if (Array.isArray(res.frozen_years)) setFrozenYears(res.frozen_years);
        if (res.snapshots && typeof res.snapshots === "object") setRaEntitySnapshots(res.snapshots);
        if (res.prior_scores && typeof res.prior_scores === "object") setRaPriorScores(res.prior_scores);
      })
      .catch(() => null);
    return () => { active = false; };
  }, []);

  async function saveRaStateNow() {
    setSavingRaState(true);
    setError(null);
    setMsg(null);
    try {
      await apiFetch("/api/v1/v10/ra-state", {
        method: "PUT",
        body: JSON.stringify({
          year_tabs: raYearTabs,
          blank_years: blankYears,
          frozen_years: frozenYears,
          snapshots: raEntitySnapshots,
          prior_scores: raPriorScores,
        }),
      });
      setMsg(`Saved ${formatFyLong(activeFy)} to PostgreSQL.`);
    } catch (err) {
      setError(err instanceof Error ? `Failed to save: ${err.message}` : "Failed to save to PostgreSQL.");
    } finally {
      setSavingRaState(false);
    }
  }

  function toggleFreezeYear(fy: string) {
    const next = frozenYears.includes(fy)
      ? frozenYears.filter((y) => y !== fy)
      : [...frozenYears, fy];
    setFrozenYears(next);
    if (next.includes(fy)) setEditMode(false);
    void persistRaState({
      year_tabs: raYearTabs,
      blank_years: blankYears,
      frozen_years: next,
      snapshots: raEntitySnapshots,
      prior_scores: raPriorScores,
    });
  }

  const baseRaFy = raYearTabs.length > 0 ? [...raYearTabs].sort()[0] : "FY 2627";

  function removeYearTab(fy: string) {
    if (fy === baseRaFy) return;
    const nextTabs = raYearTabs.filter((y) => y !== fy);
    const finalTabs = nextTabs.length > 0 ? nextTabs : ["FY 2627"];
    const nextBlank = blankYears.filter((y) => y !== fy);
    const nextSnaps = { ...raEntitySnapshots };
    delete nextSnaps[fy];
    const nextPriors = { ...raPriorScores };
    delete nextPriors[fy];
    const nextFrozen = frozenYears.filter((y) => y !== fy);
    setRaYearTabs(finalTabs);
    setBlankYears(nextBlank);
    setFrozenYears(nextFrozen);
    setRaEntitySnapshots(nextSnaps);
    setRaPriorScores(nextPriors);
    void persistRaState({
      year_tabs: finalTabs,
      blank_years: nextBlank,
      frozen_years: nextFrozen,
      snapshots: nextSnaps,
      prior_scores: nextPriors,
    });
    if (activeFy === fy) {
      onFyChange(finalTabs[0] ?? "FY 2627");
    }
  }

  async function addYearTab(nextFy: string) {
    const isNew = nextFy !== baseRaFy;
    const prevRows = wb?.universe ?? [];
    const updated = Array.from(new Set([...raYearTabs, nextFy])).sort();
    setRaYearTabs(updated);
    let nextBlank = blankYears;
    let nextSnaps = raEntitySnapshots;
    let nextPriors = raPriorScores;
    if (isNew) {
      nextBlank = Array.from(new Set([...blankYears, nextFy]));
      setBlankYears(nextBlank);
      const activeIds = prevRows
        .filter((r) => {
          const st = r.lifecycle_status ?? (r.is_sunset ? "Sunset / Excluded" : "Active");
          return !r.disable_date && !r.is_sunset && !st.startsWith("Sunset") && !st.startsWith("Future");
        })
        .map((r) => r.entity_id);
      nextSnaps = { ...raEntitySnapshots, [nextFy]: activeIds };
      setRaEntitySnapshots(nextSnaps);
      const priorMap: Record<string, { inh: string; ctl: string }> = {};
      for (const r of prevRows) {
        priorMap[r.entity_id] = { inh: r.inherent_score, ctl: r.control_score };
      }
      nextPriors = { ...raPriorScores, [nextFy]: priorMap };
      setRaPriorScores(nextPriors);
    }
    void persistRaState({
      year_tabs: updated,
      blank_years: nextBlank,
      frozen_years: frozenYears,
      snapshots: nextSnaps,
      prior_scores: nextPriors,
    });
    setShowAddYear(false);
    setAddingYearBusy(true);
    setError(null);
    setMsg(null);
    try {
      setActiveFy(nextFy);
      saveV10Fy(nextFy);
      setFinancialYear(v10FyToGlobal(nextFy));
      await loadCached(nextFy);
      setMsg(`Opened ${formatFyLong(nextFy)} with Active entities from Audit Universe.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : `Failed to open ${formatFyLong(nextFy)}.`);
    } finally {
      setAddingYearBusy(false);
    }
  }

  function openFyScoring(targetFy: string, entityId?: string) {
    setView("universe");
    setUniverseMode("scoring");
    if (entityId) {
      setHighlightId(entityId);
      window.setTimeout(() => {
        const el = document.getElementById(`universe-row-${entityId}`);
        if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
      }, 120);
      window.setTimeout(() => setHighlightId(null), 4000);
    }
    if (targetFy !== activeFy) {
      onFyChange(targetFy);
    }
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
      if (universeMode === "scoring" && blankYears.includes(activeFy)) {
        const nextBlank = blankYears.filter((y) => y !== activeFy);
        setBlankYears(nextBlank);
        void persistRaState({
          year_tabs: raYearTabs,
          blank_years: nextBlank,
          frozen_years: frozenYears,
          snapshots: raEntitySnapshots,
          prior_scores: raPriorScores,
        });
      }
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

  async function onBackfillMissingDates() {
    if (readOnly || !wb) return;
    const missing = wb.universe.filter((r) => !r.entry_date);
    if (missing.length === 0) return;
    if (!window.confirm(`Save derived baseline discovery date (01-Apr-20XX) to PostgreSQL for ${missing.length} entities missing an exact entry date?`)) {
      return;
    }
    setBackfillBusy(true);
    setError(null);
    setMsg(`Backfilling 0 / ${missing.length} entities…`);
    let latest: V10Workbook | null = null;
    let done = 0;
    try {
      for (const row of missing) {
        const m = /^FY\s*(\d{2})(\d{2})$/i.exec((row.discovery_fy || "").trim());
        const iso = m ? `20${m[1]}-04-01` : `${wb.active_start_year || 2026}-04-01`;
        latest = await apiFetch<V10Workbook>(
          `/api/v1/v10/universe/${encodeURIComponent(row.entity_id)}?active_fy=${encodeURIComponent(activeFy)}`,
          { method: "PATCH", body: JSON.stringify({ entry_date: iso }) }
        );
        done += 1;
        setMsg(`Backfilling ${done} / ${missing.length} entities…`);
      }
      if (latest) setWb(latest);
      setMsg(`Backfilled exact baseline discovery dates for ${done} entities in PostgreSQL.`);
    } catch (err) {
      if (latest) setWb(latest);
      setError(err instanceof Error ? `Stopped after ${done} entities: ${err.message}` : "Backfill failed.");
    } finally {
      setBackfillBusy(false);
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
            entry_date: newEntryDate || undefined,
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

  const discoveryFyOptions = useMemo(() => {
    const set = new Set<string>();
    for (const r of wb?.universe ?? []) set.add(r.discovery_fy);
    return Array.from(set).sort();
  }, [wb]);

  const filteredUniverse = useMemo(() => {
    const q = searchQ.trim().toLowerCase();
    const snapIds = universeMode === "scoring" ? raEntitySnapshots[activeFy] : undefined;
    const snapSet = snapIds ? new Set(snapIds) : null;
    return (wb?.universe ?? [])
      .filter((r) => {
        const st = r.lifecycle_status ?? (r.is_sunset ? "Sunset / Excluded" : "Active");
        const isSunsetRow = Boolean(r.disable_date) || r.is_sunset || st.startsWith("Sunset");
        if (universeMode === "scoring") {
          if (snapSet) {
            if (!snapSet.has(r.entity_id)) return false;
          } else if (st.startsWith("Future")) {
            return false;
          }
        }
        if (q) {
          const hay = [
            r.entity_name,
            r.entity_id,
            r.discovery_fy,
            st,
            r.lifecycle_remarks ?? "",
          ]
            .join(" ")
            .toLowerCase();
          if (!hay.includes(q)) return false;
        }
        if (ratingFilter !== "ALL" && r.composite_rating !== ratingFilter) return false;
        if (cycleFilter !== "ALL" && String(r.cycle_months) !== cycleFilter) return false;
        if (discoveryFyFilter !== "ALL" && r.discovery_fy !== discoveryFyFilter) return false;
        if (changedOnly && r.inherent_trend !== "Increasing" && r.inherent_trend !== "Decreasing" && r.control_trend !== "Increasing" && r.control_trend !== "Decreasing") return false;
        if (lifecycleFilter === "ACTIVE" && (isSunsetRow || !st.startsWith("Active"))) return false;
        if (lifecycleFilter === "SUNSET" && !isSunsetRow) return false;
        if (lifecycleFilter === "FUTURE" && !st.startsWith("Future")) return false;
        if (lifecycleFilter === "MISSING_DATE" && Boolean(r.entry_date)) return false;
        return true;
      })
      .sort((a, b) => {
        if (universeMode !== "scoring") {
          const aSunset = a.is_sunset || (a.lifecycle_status ?? "").startsWith("Sunset") || Boolean(a.disable_date) ? 1 : 0;
          const bSunset = b.is_sunset || (b.lifecycle_status ?? "").startsWith("Sunset") || Boolean(b.disable_date) ? 1 : 0;
          if (aSunset !== bSunset) return aSunset - bSunset;
        }
        return a.seq - b.seq;
      });
  }, [wb, universeMode, activeFy, raEntitySnapshots, searchQ, ratingFilter, cycleFilter, discoveryFyFilter, lifecycleFilter, changedOnly]);

  const activeScoringSummary = useMemo(() => {
    const snapIds = raEntitySnapshots[activeFy];
    const snapSet = snapIds ? new Set(snapIds) : null;
    const rows = (wb?.universe ?? []).filter((r) => {
      if (snapSet) return snapSet.has(r.entity_id);
      const st = r.lifecycle_status ?? (r.is_sunset ? "Sunset / Excluded" : "Active");
      return !st.startsWith("Future");
    });
    const byRating: Record<string, number> = { EH: 0, VH: 0, H: 0, M: 0, L: 0 };
    if (!blankYears.includes(activeFy)) {
      for (const r of rows) {
        if (r.composite_rating && r.composite_rating in byRating) {
          byRating[r.composite_rating] += 1;
        }
      }
    }
    return { total: rows.length, counts: byRating };
  }, [wb, blankYears, activeFy, raEntitySnapshots]);

  useEffect(() => {
    if (!msg) return;
    const t = window.setTimeout(() => setMsg(null), 4000);
    return () => window.clearTimeout(t);
  }, [msg]);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setShowAddYear(false);
        setShowCsvMenu(false);
        return;
      }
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
  const hasFilters =
    searchQ.trim() !== "" ||
    ratingFilter !== "ALL" ||
    cycleFilter !== "ALL" ||
    discoveryFyFilter !== "ALL" ||
    lifecycleFilter !== "ALL";

  const tabs: { key: UniverseView; label: string; count?: number }[] = [
    { key: "universe", label: "Audit Universe", count: wb?.methodology.summary.total_entities },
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
    const lines =
      universeMode === "master"
        ? [
          ["Entity Name", "Discovery Date", "Sunset Date", "Entity ID", "Derived Discovery FY", "Lifecycle Status", "Eligible for Plan (1/0)", "Lifecycle / Migration Remarks"].map(esc).join(","),
          ...filteredUniverse.map((r) => {
            const st = r.lifecycle_status ?? (r.is_sunset ? "Sunset / Excluded" : "Active");
            const elig = r.eligible_for_plan ?? st.startsWith("Active");
            return [
              r.entity_name,
              r.entry_date ?? "",
              r.disable_date ?? "",
              r.entity_id,
              r.discovery_fy,
              st,
              elig ? 1 : 0,
              r.lifecycle_remarks ?? "",
            ].map(esc).join(",");
          }),
        ]
        : [
          ["Entity ID", "Entity Name", "Discovery FY", "Rating", "Cycle (M)", "Inherent Score", "Control Score", "Matrix Cell", "Target Qtr", "Execution Status", "Disable Date"].map(esc).join(","),
          ...filteredUniverse.map((r) => [
            r.entity_id, r.entity_name, r.discovery_fy, r.composite_rating, r.cycle_months,
            r.inherent_score, r.control_score, r.matrix_cell, r.target_qtr, r.execution_status, r.disable_date ?? "Active",
          ].map(esc).join(",")),
        ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download =
      universeMode === "master"
        ? `audit-universe-master-${activeFy.replace(/\s+/g, "-")}.csv`
        : `audit-universe-scoring-${activeFy.replace(/\s+/g, "-")}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  return (
    <AppShell>
      {/* Unified 2-Row Crisp White Workspace Header */}
      <div className="mb-3 rounded-xl border border-slate-200 bg-white">
        <div className="flex flex-wrap items-center justify-between gap-2.5 px-4 py-2.5">
          <div className="flex flex-wrap items-center gap-2.5">
            <h1 className="text-[16px] font-semibold tracking-tight text-slate-900">
              {universeMode === "scoring" ? "Risk Assessment" : "Audit Universe"}
            </h1>
            <span className="inline-flex items-center gap-1.5 rounded-full border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-[11px] font-medium text-emerald-700">
              <span className="h-1.5 w-1.5 rounded-full bg-emerald-500" />
              Live
            </span>

            {view === "universe" && universeMode === "scoring" && raYearTabs.length > 0 && (
              <div className="ml-1 flex items-center gap-1 rounded-lg border border-slate-200 bg-slate-50 p-0.5">
                <div className="flex items-center gap-1 overflow-x-auto">
                {raYearTabs.map((fy) => {
                  const active = fy === activeFy;
                  return (
                    <button
                      key={fy}
                      type="button"
                      onClick={() => onFyChange(fy)}
                      className={`whitespace-nowrap rounded-md px-2.5 py-1 font-mono text-[11px] font-semibold transition-colors ${
                        active
                          ? "bg-white text-slate-900 shadow-sm"
                          : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      {formatFyLong(fy)}
                    </button>
                  );
                })}
                </div>
                {!readOnly && wb && (
                  <div className="relative">
                    <button
                      type="button"
                      disabled={addingYearBusy}
                      title="Add Financial Year"
                      onClick={() => setShowAddYear((v) => !v)}
                      className="rounded-md px-2 py-1 font-mono text-[11px] font-bold text-teal-700 transition-colors hover:bg-teal-50 disabled:opacity-50"
                    >
                      {addingYearBusy ? "…" : "+"}
                    </button>
                    {showAddYear && (() => {
                      let cfgTabs: string[] = [];
                      if (typeof window !== "undefined") {
                        try {
                          const saved = JSON.parse(localStorage.getItem("pramaan_configurator_tabs") || "null");
                          if (Array.isArray(saved)) cfgTabs = saved;
                        } catch {
                          // ignore
                        }
                      }
                      const allowedYears = fyOptions.filter(
                        (fy) => !raYearTabs.includes(fy) && (cfgTabs.length === 0 || cfgTabs.includes(fy))
                      );
                      return (
                        <div className="absolute left-0 top-8 z-50 max-h-64 w-48 overflow-y-auto rounded-xl border border-slate-200 bg-white p-1 shadow-lg ring-1 ring-slate-900/5">
                          {allowedYears.length === 0 ? (
                            <div className="px-2.5 py-2 text-center text-[11px] text-slate-400">
                              Add year in Configurator first
                            </div>
                          ) : (
                            allowedYears.map((fy) => (
                              <button
                                key={fy}
                                type="button"
                                onClick={() => addYearTab(fy)}
                                className="flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left font-mono text-[11.5px] text-slate-700 transition-colors hover:bg-slate-100"
                              >
                                <span>{formatFyLong(fy)}</span>
                              </button>
                            ))
                          )}
                        </div>
                      );
                    })()}
                  </div>
                )}
              </div>
            )}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {view === "universe" && universeMode === "scoring" && !readOnly && !isFrozenYear && activeFy !== baseRaFy && (
              <button
                type="button"
                onClick={() => {
                  if (window.confirm(`Delete ${formatFyLong(activeFy)} from Risk Assessment tabs?`)) {
                    removeYearTab(activeFy);
                  }
                }}
                className="h-8 rounded-lg border border-rose-200 bg-white px-2.5 text-xs font-medium text-rose-700 hover:bg-rose-50"
              >
                Delete
              </button>
            )}
            {view === "universe" && wb && (
              <div className="relative">
                <button
                  type="button"
                  onClick={() => setShowCsvMenu((v) => !v)}
                  className="inline-flex h-8 items-center gap-1 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
                >
                  <span>CSV</span>
                  <span className="text-[10px] text-slate-400">▾</span>
                </button>
                {showCsvMenu && (
                  <div className="absolute right-0 top-9 z-50 w-40 rounded-xl border border-slate-200 bg-white p-1 shadow-lg ring-1 ring-slate-900/5">
                    {!readOnly && !isFrozenYear && (
                      <>
                        <button
                          type="button"
                          onClick={() => {
                            setShowCsvMenu(false);
                            downloadTemplateCsv();
                          }}
                          className="flex w-full rounded-lg px-2.5 py-1.5 text-left text-xs text-slate-700 hover:bg-slate-100"
                        >
                          Download Template
                        </button>
                        <button
                          type="button"
                          onClick={() => {
                            setShowCsvMenu(false);
                            setShowImport((v) => !v);
                          }}
                          className="flex w-full rounded-lg px-2.5 py-1.5 text-left text-xs text-slate-700 hover:bg-slate-100"
                        >
                          {showImport ? "Close Import" : "Import CSV"}
                        </button>
                      </>
                    )}
                    <button
                      type="button"
                      onClick={() => {
                        setShowCsvMenu(false);
                        exportUniverseCsv();
                      }}
                      className="flex w-full rounded-lg px-2.5 py-1.5 text-left text-xs text-slate-700 hover:bg-slate-100"
                    >
                      Export CSV
                    </button>
                  </div>
                )}
              </div>
            )}
            {view === "universe" && universeMode === "master" && !readOnly && wb && (
              <button
                type="button"
                onClick={() => setShowAdd((v) => !v)}
                className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-medium text-white hover:bg-slate-800"
              >
                {showAdd ? "Close" : "+ Add Entity"}
              </button>
            )}
            {view === "rules" && canEditRules && wb && (
              <button
                type="button"
                onClick={() => setRulesEditTrigger((n) => n + 1)}
                className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-medium text-white hover:bg-slate-800"
              >
                Edit Thresholds
              </button>
            )}
          </div>
        </div>
      </div>

      {error && (
        <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800">
          {error}
        </div>
      )}
      {msg && (
        <div className="mb-3 flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-800">
          <span>{msg}</span>
          <button type="button" onClick={() => setMsg(null)} aria-label="Dismiss" className="ml-2 font-bold text-emerald-700 hover:text-emerald-900">
            ×
          </button>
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
          onSelectView={(v) => {
            if (v === "plan") router.push("/audit-plan");
            else if (v === "ledger") router.push("/period-ledger");
            else setView(v);
          }}
        />
      ) : (
        <div className="space-y-2.5">
          {/* Compact 1-Row Toolbar (Scoring mode only — Master Registry embeds search/filters in its unified bar) */}
          {universeMode === "scoring" && (
            <div className="flex flex-wrap items-center justify-between gap-2.5 rounded-xl border border-slate-200 bg-white px-3.5 py-2">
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
                    className="h-8 w-52 rounded-lg border border-slate-200 bg-slate-50 pl-8 pr-2.5 text-xs text-slate-800 placeholder:text-slate-400 focus:border-slate-400 focus:bg-white focus:outline-none"
                  />
                </div>
                <FySelect
                  value={cycleFilter}
                  onChange={setCycleFilter}
                  options={cycleOptions.map(String)}
                  includeAllLabel="All Cycles"
                  rawValues
                  formatLabel={(c) => `${c}m`}
                  ariaLabel="Filter by Cycle"
                  align="left"
                />
              </div>
              {universeMode === "scoring" && (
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
                      className={`rounded-md px-2.5 py-1 transition-colors ${colGroup === g.key ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
                        }`}
                    >
                      {g.label}
                    </button>
                  ))}
                </div>
              )}
              {wb && universeMode === "scoring" && (
                <div className="inline-flex items-center rounded-lg border border-slate-200 bg-slate-50 p-0.5 font-mono text-[11px] font-semibold tabular-nums">
                  <button
                    type="button"
                    onClick={() => setRatingFilter("ALL")}
                    className={`rounded-md px-2.5 py-1 transition-colors ${ratingFilter === "ALL"
                      ? "bg-white text-slate-900 shadow-sm"
                      : "text-slate-600 hover:text-slate-900"
                      }`}
                  >
                    Total {activeScoringSummary.total}
                  </button>
                  {["EH", "VH", "H", "M", "L"].map((code) => {
                    const cnt = activeScoringSummary.counts[code] ?? 0;
                    const active = ratingFilter === code;
                    return (
                      <button
                        key={code}
                        type="button"
                        onClick={() => {
                          if (!active) setUniverseMode("scoring");
                          setRatingFilter(active ? "ALL" : code);
                        }}
                        className={`inline-flex items-center gap-1 rounded-md px-2 py-1 transition-colors ${active
                          ? "bg-white text-slate-900 shadow-sm"
                          : "text-slate-600 hover:text-slate-900"
                          }`}
                      >
                        <span className={`h-1.5 w-1.5 rounded-full ${ratingDotColor(code)}`} />
                        <span>{code} {cnt}</span>
                      </button>
                    );
                  })}
                </div>
              )}
              <div className="flex items-center gap-2">
                {hasFilters && (
                  <button
                    type="button"
                    onClick={() => {
                      setSearchQ("");
                      setRatingFilter("ALL");
                      setCycleFilter("ALL");
                      setDiscoveryFyFilter("ALL");
                      setLifecycleFilter("ALL");
                    }}
                    className="h-8 rounded-lg px-2 text-xs font-medium text-slate-500 hover:bg-slate-100 hover:text-slate-900"
                  >
                    Clear
                  </button>
                )}
                {!readOnly && (
                  <button
                    type="button"
                    disabled={savingRaState}
                    onClick={() => void saveRaStateNow()}
                    className="h-8 rounded-lg border border-emerald-600/30 bg-emerald-50 px-3 text-xs font-semibold text-emerald-800 transition-colors hover:bg-emerald-100 disabled:opacity-50"
                  >
                    {savingRaState ? "Saving…" : "Save"}
                  </button>
                )}
                {!readOnly && !isFrozenYear && (
                  <button
                    type="button"
                    onClick={() => { setEditMode((v) => !v); setEditingId(null); }}
                    className={`h-8 rounded-lg px-3 text-xs font-medium transition-colors ${editMode
                      ? "bg-amber-600 text-white hover:bg-amber-700"
                      : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                  >
                    {editMode ? "Done Editing" : "Edit"}
                  </button>
                )}
              </div>
            </div>
          )}

          {editMode && !readOnly && (
            <div className="flex items-center justify-between rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900">
              <span><strong>Editing Mode Active</strong> — Every change to entity name, Discovery FY, P1–P9 scores, or Prior Yr score saves immediately to PostgreSQL.</span>
              <button type="button" onClick={() => setEditMode(false)} className="font-semibold underline">
                Exit
              </button>
            </div>
          )}

          {showImport && !readOnly && (
            <ImportCsvPanel
              importing={importing}
              onDownloadTemplate={downloadTemplateCsv}
              onImportCsv={onImportCsv}
            />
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
              {/* <div className="flex flex-col gap-1">
                <span className="text-[11px] font-medium text-slate-600">Auto FY &amp; Quarter</span>
                <div className="flex h-8 items-center rounded-lg border border-slate-200 bg-slate-50 px-3 font-mono text-xs font-semibold text-slate-800">
                  {(() => {
                    const d = deriveFyAndQtr(newEntryDate);
                    return `${formatFyLong(d.fy)} · ${d.qtr}`;
                  })()}
                </div>
              </div> */}
              <button
                type="submit"
                className="h-8 rounded-lg bg-[#0F1E33] px-4 text-xs font-medium text-white hover:bg-slate-800"
              >
                Create Entity
              </button>
              <button
                type="button"
                onClick={() => {
                  setNewName("");
                  setShowAdd(false);
                }}
                className="h-8 rounded-lg border border-slate-200 bg-white px-3.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
            </form>
          )}

          {universeMode === "master" ? (
            <MasterRegistryTable
              rows={filteredUniverse}
              allRows={wb.universe}
              activeFy={activeFy}
              activeStartYear={wb.active_start_year || 2026}
              allFyOptions={wb.fy_options}
              lifecycleFilter={lifecycleFilter}
              onLifecycleFilterChange={setLifecycleFilter}
              searchQ={searchQ}
              onSearchChange={setSearchQ}
              discoveryFyFilter={discoveryFyFilter}
              discoveryFyOptions={discoveryFyOptions}
              onDiscoveryFyFilterChange={setDiscoveryFyFilter}
              cycleFilter={cycleFilter}
              cycleOptions={cycleOptions}
              onCycleFilterChange={setCycleFilter}
              hasFilters={hasFilters}
              onClearFilters={() => {
                setSearchQ("");
                setRatingFilter("ALL");
                setCycleFilter("ALL");
                setDiscoveryFyFilter("ALL");
                setLifecycleFilter("ALL");
              }}
              editMode={editMode}
              onToggleEditMode={() => { setEditMode((v) => !v); setEditingId(null); }}
              onDeleteEntity={canDelete ? onDeleteEntity : undefined}
              readOnly={readOnly}
              busyId={busyId}
              highlightId={highlightId}
              onPatchRow={patchRow}
              onBackfillMissingDates={onBackfillMissingDates}
              backfillBusy={backfillBusy}
              onOpenFyScoring={openFyScoring}
              onInspectEntity={(id) => setInspectId(id)}
            />
          ) : (
            /* Institutional Neutral Data Grid (Zero Rainbow Headers) */
            <div className="max-h-[calc(100vh-195px)] w-full max-w-full overflow-auto rounded-xl border border-slate-200 bg-white shadow-sm">
              <table className="min-w-max border-collapse text-xs">
                <thead className="sticky top-0 z-20 bg-white">
                  <tr className="border-b border-slate-200 bg-[#F8FAFC] text-[11px] font-bold uppercase tracking-wider text-slate-700">
                    <th colSpan={2} className="sticky left-0 z-30 border-b-2 border-r-2 border-b-slate-800 border-r-slate-200 bg-[#F8FAFC] px-4 py-2.5 text-left text-slate-900">
                      1. Auditable Entity (From Audit Universe)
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
                    <th className="border-b-2 border-l border-b-slate-900 border-l-slate-200 bg-[#F8FAFC] px-3 py-2.5 text-center text-slate-900">
                      Composite
                    </th>
                  </tr>
                  <tr className="border-b border-slate-200 bg-white text-[11px] font-semibold text-slate-600">
                    <th className="w-10 border-r border-slate-200 bg-white px-2 py-2.5 text-center font-mono text-slate-400">
                      #
                    </th>
                    <th className="sticky left-0 z-30 min-w-[240px] border-r border-slate-200 bg-white px-4 py-2.5 text-left">
                      Auditable Entity Name
                    </th>
                    <th className="min-w-[165px] border-r-2 border-slate-200 bg-white px-3 py-2.5 text-center">
                      Entity ID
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
                        <th className="min-w-[112px] border-r-2 border-slate-200 px-2.5 py-2.5 text-center leading-snug">Inherent<br />Trend</th>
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
                        <th className="min-w-[104px] border-r-2 border-slate-200 px-2.5 py-2.5 text-center leading-snug">Control<br />Trend</th>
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
                    <th className="min-w-[146px] border-l border-slate-200 bg-white px-3 py-2.5 text-center leading-snug">
                      Composite Risk<br />Rating &amp; Cycle
                    </th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {isBlankYear ? (
                    <tr>
                      <td colSpan={24} className="px-6 py-16 text-center">
                        <div className="mx-auto max-w-md space-y-3">
                          <div className="text-sm font-semibold text-slate-900">
                            Blank template for {formatFyLong(activeFy)}
                          </div>
                          <p className="text-xs text-slate-500">
                            Nothing is pre-filled for this year. Click <strong>+ Add Entity</strong> to add auditable entities and enter their risk scores from scratch.
                          </p>
                          <div className="flex items-center justify-center gap-2 pt-1">
                            {!readOnly && !isFrozenYear && (
                              <button
                                type="button"
                                onClick={() => setShowAdd(true)}
                                className="h-8 rounded-lg bg-[#0F1E33] px-3.5 text-xs font-semibold text-white hover:bg-slate-800"
                              >
                                + Add Entity
                              </button>
                            )}
                            <button
                              type="button"
                              onClick={() => {
                                const nextBlank = blankYears.filter((y) => y !== activeFy);
                                setBlankYears(nextBlank);
                                void persistRaState({
                                  year_tabs: raYearTabs,
                                  blank_years: nextBlank,
                                  frozen_years: frozenYears,
                                  snapshots: raEntitySnapshots,
                                  prior_scores: raPriorScores,
                                });
                              }}
                              className="h-8 rounded-lg border border-slate-200 bg-white px-3 text-xs font-medium text-slate-700 hover:bg-slate-50"
                            >
                              Load Active Entities
                            </button>
                          </div>
                        </div>
                      </td>
                    </tr>
                  ) : filteredUniverse.length === 0 ? (
                    <tr>
                      <td colSpan={24} className="px-4 py-12 text-center text-xs text-slate-500">
                        No matching auditable entities.
                      </td>
                    </tr>
                  ) : (
                    filteredUniverse.map((row, idx) => {
                      const isBusy = busyId === row.entity_id;
                      const isEditingName = editMode && editingId === row.entity_id;
                      return (
                        <tr
                          key={row.entity_id}
                          id={`universe-row-${row.entity_id}`}
                          onClick={() => { if (!editMode) setInspectId(row.entity_id); }}
                          className={`group transition-colors ${highlightId === row.entity_id
                            ? "bg-amber-50/70 ring-2 ring-inset ring-amber-400"
                            : row.disable_date
                              ? "bg-rose-50/35 hover:bg-rose-50/60"
                              : "even:bg-slate-50/35 hover:bg-sky-50/40"
                            } ${!editMode ? "cursor-pointer" : ""} ${isBusy ? "opacity-60" : ""}`}
                        >
                          {/* Serial No. */}
                          <td className="w-10 border-r border-slate-200 bg-white px-2 py-2.5 text-center font-mono text-[11px] text-slate-400 group-even:bg-[#F8FAFC] group-hover:bg-[#F0F9FF]">
                            {idx + 1}
                          </td>
                          {/* Column 1: Auditable Entity Name (Exact from Audit Universe) */}
                          <td className="sticky left-0 z-10 border-r border-slate-200 bg-white px-4 py-2.5 group-even:bg-[#F8FAFC] group-hover:bg-[#F0F9FF]">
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
                              <div
                                title={editMode ? "Click to rename" : row.entity_name}
                                onClick={(e) => {
                                  if (!editMode) return;
                                  e.stopPropagation();
                                  setEditingId(row.entity_id);
                                  setEditingName(row.entity_name);
                                }}
                                className={`truncate text-[13px] font-medium text-slate-900 ${editMode ? "hover:underline" : ""}`}
                              >
                                {row.entity_name}
                              </div>
                            )}
                          </td>
                          {/* Column 2: Entity ID (Exact from Audit Universe) */}
                          <td className="border-r-2 border-slate-200 bg-white px-3 py-2.5 text-center font-mono text-[11px] font-medium text-slate-600 group-even:bg-[#F8FAFC] group-hover:bg-[#F0F9FF]">
                            {row.entity_id}
                          </td>

                          {showInh && (
                            <>
                              {inhParams.map((p) => {
                                const key = `p${p.param_number}` as ScoreKey;
                                return (
                                  <td key={key} className="px-1 py-2 text-center" onClick={(e) => editMode && e.stopPropagation()}>
                                    {editMode ? (
                                      <select
                                        value={blankYears.includes(activeFy) ? "" : row[key]}
                                        onChange={(e) => {
                                          const v = e.target.value;
                                          if (!v) return;
                                          patchRow(row, { [key]: Number(v) });
                                        }}
                                        className="h-7 w-11 rounded-md border border-slate-300 bg-white text-center font-mono text-xs font-semibold"
                                      >
                                        {blankYears.includes(activeFy) && <option value="">—</option>}
                                        {scoreOptions.map((opt) => (
                                          <option key={opt} value={opt}>{opt}</option>
                                        ))}
                                      </select>
                                    ) : (
                                      <ScoreChip value={blankYears.includes(activeFy) ? null : row[key]} />
                                    )}
                                  </td>
                                );
                              })}
                              <td className="bg-emerald-50/45 px-1.5 py-2 text-center font-mono text-xs font-bold tabular-nums text-emerald-950">
                                {blankYears.includes(activeFy) ? "—" : row.inherent_score}
                              </td>
                              <td className="bg-emerald-50/45 px-1 py-2 text-center">
                                {blankYears.includes(activeFy) ? (
                                  <span className="font-mono text-[11px] text-slate-300">—</span>
                                ) : (
                                  <RiskRatingBadge code={row.inherent_rating} />
                                )}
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
                                    {row.prior_inh || raPriorScores[activeFy]?.[row.entity_id]?.inh || "—"}
                                  </span>
                                )}
                              </td>
                              <td className="border-r border-slate-200 px-1.5 py-2 text-center">
                                {blankYears.includes(activeFy) ? (
                                  <span className="font-mono text-[11px] text-slate-300">—</span>
                                ) : (
                                  <TrendBadge trend={row.inherent_trend} />
                                )}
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
                                        value={blankYears.includes(activeFy) ? "" : row[key]}
                                        onChange={(e) => {
                                          const v = e.target.value;
                                          if (!v) return;
                                          patchRow(row, { [key]: Number(v) });
                                        }}
                                        className="h-7 w-11 rounded-md border border-slate-300 bg-white text-center font-mono text-xs font-semibold"
                                      >
                                        {blankYears.includes(activeFy) && <option value="">—</option>}
                                        {scoreOptions.map((opt) => (
                                          <option key={opt} value={opt}>{opt}</option>
                                        ))}
                                      </select>
                                    ) : (
                                      <ScoreChip value={blankYears.includes(activeFy) ? null : row[key]} />
                                    )}
                                  </td>
                                );
                              })}
                              <td className="bg-sky-50/50 px-1.5 py-2 text-center font-mono text-xs font-bold tabular-nums text-slate-900">
                                {blankYears.includes(activeFy) ? "—" : row.control_score}
                              </td>
                              <td className="bg-sky-50/50 px-1 py-2 text-center">
                                {blankYears.includes(activeFy) ? (
                                  <span className="font-mono text-[11px] text-slate-300">—</span>
                                ) : (
                                  <RiskRatingBadge code={row.control_rating} />
                                )}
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
                                    {row.prior_ctl || raPriorScores[activeFy]?.[row.entity_id]?.ctl || "—"}
                                  </span>
                                )}
                              </td>
                              <td className="border-r border-slate-200 px-1.5 py-2 text-center">
                                {blankYears.includes(activeFy) ? (
                                  <span className="font-mono text-[11px] text-slate-300">—</span>
                                ) : (
                                  <TrendBadge trend={row.control_trend} />
                                )}
                              </td>
                            </>
                          )}

                          {showDetail && (
                            <>
                              <td className="min-w-[84px] px-2 py-2 text-center font-mono text-xs font-semibold text-slate-700 whitespace-nowrap">
                                {blankYears.includes(activeFy) ? "—" : row.matrix_cell}
                              </td>
                              <td className="px-2.5 py-2 text-[11px] font-medium text-slate-700 whitespace-nowrap">
                                {blankYears.includes(activeFy) ? (
                                  <span className="font-mono text-[11px] text-slate-300">—</span>
                                ) : row.escalated ? (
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
                                    {row.composite_rating === "EH" || row.composite_rating === "VH"
                                      ? "Q1"
                                      : row.composite_rating === "H"
                                        ? "Q2"
                                        : row.composite_rating === "M"
                                          ? "Q3"
                                          : "Q4"}
                                  </span>
                                )}
                              </td>
                              <td className="px-1.5 py-2 text-center">
                                <span className="rounded-md bg-slate-50 px-2 py-0.5 font-mono text-[11px] font-medium text-slate-600 ring-1 ring-slate-200">
                                  {row.composite_rating === "EH" || row.composite_rating === "VH"
                                    ? "Q1"
                                    : row.composite_rating === "H"
                                      ? "Q2"
                                      : row.composite_rating === "M"
                                        ? "Q3"
                                        : "Q4"}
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
                          <td className="border-l border-slate-200 bg-white px-3 py-2 group-hover:bg-slate-50">
                            <div className="flex items-center justify-between gap-2">
                              <div className="flex items-center gap-1.5">
                                {blankYears.includes(activeFy) ? (
                                  <span className="font-mono text-[11px] text-slate-300">—</span>
                                ) : (
                                  <>
                                    <RiskRatingBadge code={row.composite_rating} />
                                    <span className="font-mono text-[11px] font-medium text-slate-500">
                                      {row.cycle_months}m
                                    </span>
                                  </>
                                )}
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
          )}
        </div>
      )}

      <EntityDetailDrawer
        row={inspectRow}
        inhParams={inhParams}
        ctlParams={ctlParams}
        scoreOptions={scoreOptions}
        editMode={editMode && !isFrozenYear}
        readOnly={readOnly || isFrozenYear}
        isBlankYear={universeMode === "scoring" && blankYears.includes(activeFy)}
        onClose={() => setInspectId(null)}
        onScoreChange={(r, key, val) => patchRow(r, { [key]: val })}
        onDisableDateChange={(r, dateStr) => patchRow(r, { disable_date: dateStr })}
        onOpenLedger={() => router.push("/period-ledger")}
        onOpenPlan={() => router.push("/audit-plan")}
      />
    </AppShell>
  );
}

export default function AuditUniversePage() {
  return (
    <Suspense fallback={<AppShell><div className="p-8 text-center text-xs text-slate-500">Loading…</div></AppShell>}>
      <AuditUniversePageView initialMode="master" />
    </Suspense>
  );
}
