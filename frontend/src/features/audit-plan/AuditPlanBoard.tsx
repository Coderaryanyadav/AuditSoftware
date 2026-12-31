"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
import { LaunchAuditModal } from "@/features/audit-plan/LaunchAuditModal";
import { apiFetch } from "@/lib/api";
import {
  formatCleanDateRange,
  formatCompactDateRange,
  formatFyLong,
  ratingBadgeClass,
  type V10AnnualPlanRow,
  type V10Workbook,
} from "@/lib/v10";
import { useAuthStore } from "@/store/authStore";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  onWorkbookUpdated: (nextWb: V10Workbook) => void;
}

const COLUMNS = ["Planned", "In Progress", "Completed", "Deferred"] as const;
type ColumnStatus = (typeof COLUMNS)[number];

function ratingMdMultiplier(rating: string): number {
  if (rating === "EH") return 1.5;
  if (rating === "VH") return 1.25;
  if (rating === "H") return 1.0;
  if (rating === "M") return 0.85;
  return 0.7;
}

const COLUMN_META: Record<ColumnStatus, { accent: string; dot: string; bg: string }> = {
  Planned: { accent: "border-t-slate-500", dot: "bg-slate-400", bg: "bg-slate-50/70" },
  "In Progress": { accent: "border-t-sky-500", dot: "bg-sky-500", bg: "bg-sky-50/40" },
  Completed: { accent: "border-t-emerald-500", dot: "bg-emerald-500", bg: "bg-emerald-50/40" },
  Deferred: { accent: "border-t-amber-500", dot: "bg-amber-500", bg: "bg-amber-50/40" },
};

interface KanbanCard {
  entity_id: string;
  entity_name: string;
  display_id: string;
  is_launched: boolean;
  quarter: string;
  cycle_months: number;
  composite_rating: string;
  escalated: boolean;
  matrix_cell: string;
  review_period: string;
  status: ColumnStatus;
}

export function AuditPlanBoard({ wb, activeFy, onWorkbookUpdated }: Props) {
  const { role } = useAuthStore();
  // Only HIA_CAE can modify, drag-drop, add, edit, or delete Audit Plan cards
  const canManagePlan = role === "HIA_CAE";
  const readOnly = !canManagePlan;
  const canDelete = canManagePlan;

  const [viewMode, setViewMode] = useState<"board" | "table" | "calendar">("table");
  const [qtrFilter, setQtrFilter] = useState("ALL");
  const [ratingFilter, setRatingFilter] = useState("ALL");
  const [search, setSearch] = useState("");
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const justDraggedRef = useRef(false);
  const [dropTarget, setDropTarget] = useState<ColumnStatus | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
  const [raState, setRaState] = useState<{ year_tabs: string[]; blank_years: string[] } | null>(null);
  const [planEditMode, setPlanEditMode] = useState(false);
  const [savingOverrides, setSavingOverrides] = useState(false);
  const [hasUnsavedOverrides, setHasUnsavedOverrides] = useState(false);
  const [quarterOverrides, setQuarterOverrides] = useState<Record<string, Record<string, string>>>({});

  useEffect(() => {
    if (!hasUnsavedOverrides) return;
    const onBeforeUnload = (e: BeforeUnloadEvent) => {
      e.preventDefault();
      e.returnValue = "";
    };
    window.addEventListener("beforeunload", onBeforeUnload);
    return () => window.removeEventListener("beforeunload", onBeforeUnload);
  }, [hasUnsavedOverrides]);
  const [importing, setImporting] = useState(false);

  useEffect(() => {
    let active = true;
    apiFetch<{ year_tabs: string[]; blank_years: string[] }>("/api/v1/v10/ra-state", { cache: "no-store" })
      .then((res) => {
        if (!active || !res) return;
        setRaState({
          year_tabs: Array.isArray(res.year_tabs) ? res.year_tabs : ["FY 2627"],
          blank_years: Array.isArray(res.blank_years) ? res.blank_years : [],
        });
      })
      .catch(() => null);
    apiFetch<Record<string, Record<string, string>>>("/api/v1/v10/plan-overrides", { cache: "no-store" })
      .then((res) => {
        if (!active || !res || typeof res !== "object") return;
        setQuarterOverrides(res);
      })
      .catch(() => null);
    return () => { active = false; };
  }, [activeFy]);

  async function saveQuarterOverrides() {
    setSavingOverrides(true);
    setError(null);
    setMsg(null);
    try {
      const fyMap = quarterOverrides[activeFy] ?? {};
      const updated = await apiFetch<Record<string, Record<string, string>>>("/api/v1/v10/plan-overrides", {
        method: "PUT",
        body: JSON.stringify({ fy: activeFy, overrides: fyMap }),
      });
      if (updated && typeof updated === "object") setQuarterOverrides(updated);
      setPlanEditMode(false);
      setHasUnsavedOverrides(false);
      setMsg(`Saved ${formatFyLong(activeFy)} Audit Plan quarter changes to PostgreSQL.`);
    } catch (err) {
      setError(err instanceof Error ? `Failed to save overrides: ${err.message}` : "Failed to save overrides.");
    } finally {
      setSavingOverrides(false);
    }
  }

  const missingRaForFy = Boolean(
    raState && (!raState.year_tabs.includes(activeFy) || raState.blank_years.includes(activeFy))
  );
  const [showCsvMenu, setShowCsvMenu] = useState(false);
  const importInputRef = useRef<HTMLInputElement>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [highlightId, setHighlightId] = useState<string | null>(null);

  useEffect(() => {
    if (typeof window === "undefined") return;
    const ent = new URLSearchParams(window.location.search).get("entity");
    if (!ent) return;
    setHighlightId(ent);
    const el = document.getElementById(`plan-card-${ent}`);
    if (el) el.scrollIntoView({ behavior: "smooth", block: "center" });
    const t = window.setTimeout(() => setHighlightId(null), 4000);
    return () => window.clearTimeout(t);
  }, [wb.universe.length]);

  // Add Card modal
  const [showAdd, setShowAdd] = useState(false);
  const [addStatus, setAddStatus] = useState<ColumnStatus>("Planned");
  const [newName, setNewName] = useState("");
  const [newQtr, setNewQtr] = useState(wb.quarter_options[0] ?? "Q1");

  // Edit / Inspect Drawer
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [editName, setEditName] = useState("");
  const [editQtr, setEditQtr] = useState("Q1");
  const [editStatus, setEditStatus] = useState<ColumnStatus>("Planned");

  // One-Click Launch Audit modal
  const [launchCard, setLaunchCard] = useState<KanbanCard | null>(null);
  const [launchEmail, setLaunchEmail] = useState("");
  const [launchBusy, setLaunchBusy] = useState(false);

  async function onConfirmLaunch(e: React.FormEvent) {
    e.preventDefault();
    if (!launchCard || !canManagePlan) return;
    setLaunchBusy(true);
    setError(null);
    setMsg(null);
    try {
      const entities = await apiFetch<{ id: number; display_id: string }[]>("/api/v1/entities?limit=1000");
      const match = entities.find((en) => en.display_id === launchCard.entity_id);
      if (!match) throw new Error(`Entity ${launchCard.entity_id} not found in database.`);
      const fyCode = activeFy.replace(/[^0-9]/g, "");
      const startDate = fyCode.length === 4 ? `20${fyCode.slice(0, 2)}-04-01` : undefined;
      const fyLong = formatFyLong(activeFy);
      let planId: number | undefined;
      try {
        const plans = await apiFetch<{ id: number; entity_id: number; financial_year: string; status: string }[]>(
          "/api/v1/planning/plans"
        );
        const matchingPlan = plans.find(
          (p) =>
            p.entity_id === match.id &&
            (p.financial_year === activeFy || p.financial_year === fyLong) &&
            p.status !== "IN_PROGRESS" &&
            p.status !== "COMPLETED"
        );
        if (matchingPlan) planId = matchingPlan.id;
      } catch {
        // Proceed without plan_id if planning list is unavailable
      }
      const created = await apiFetch<{ display_id: string }>("/api/v1/audits", {
        method: "POST",
        body: JSON.stringify({
          entity_id: match.id,
          audit_title: launchCard.entity_name,
          audit_spoc_email: launchEmail.trim(),
          ...(startDate ? { start_date: startDate } : {}),
          ...(planId ? { plan_id: planId } : {}),
        }),
      });
      const nextWb = await apiFetch<V10Workbook>(`/api/v1/v10/workbook?active_fy=${encodeURIComponent(activeFy)}`);
      onWorkbookUpdated(nextWb);
      setMsg(`Launched live audit ${created.display_id} for ${launchCard.entity_name}.`);
      setLaunchCard(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch audit.");
    } finally {
      setLaunchBusy(false);
    }
  }

  const planByEntity = useMemo(() => {
    const map = new Map<string, V10AnnualPlanRow>();
    wb.annual_plan.rows.forEach((r) => map.set(r.entity_id, r));
    return map;
  }, [wb.annual_plan.rows]);

  const ledgerByEntity = useMemo(() => {
    const map = new Map<string, (typeof wb.ledger.rows)[number]>();
    wb.ledger.rows.forEach((r) => map.set(r.entity_id, r));
    return map;
  }, [wb.ledger.rows]);

  const hasPriorLedgerData = useMemo(() => {
    return wb.ledger.rows.some((r) =>
      Object.entries(r.cell_statuses ?? {}).some(([, st]) => st === "Completed" || st === "In Progress" || st === "Deferred") ||
      Object.values(r.cells ?? {}).some((v) => v.startsWith("Completed") || v.startsWith("CARRIED FORWARD"))
    );
  }, [wb.ledger.rows]);

  const allCards = useMemo<KanbanCard[]>(() => {
    if (missingRaForFy) return [];
    const fyDigits = activeFy.replace(/[^0-9]/g, "");
    const fyStartYear = fyDigits.length === 4 ? 2000 + Number(fyDigits.slice(0, 2)) : 2026;

    const quarterByRating = (rating: string): string => {
      if (rating === "EH" || rating === "VH") return "Q1";
      if (rating === "H") return "Q2";
      if (rating === "M") return "Q3";
      return "Q4";
    };

    const rollingLast12Months = (qtr: string): string => {
      const startMonth = qtr === "Q1" ? 4 : qtr === "Q2" ? 7 : qtr === "Q3" ? 10 : 1;
      const startYear = qtr === "Q4" ? fyStartYear + 1 : fyStartYear;
      const auditStart = new Date(Date.UTC(startYear, startMonth - 1, 1));
      const revEnd = new Date(auditStart.getTime() - 86400000);
      const revStart = new Date(Date.UTC(revEnd.getUTCFullYear() - 1, revEnd.getUTCMonth(), revEnd.getUTCDate() + 1));
      const fmt = (d: Date) =>
        d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" }).replace(/ /g, "-");
      return `${fmt(revStart)} to ${fmt(revEnd)}`;
    };

    const baseStartYear = (() => {
      const tabs = raState?.year_tabs ?? [];
      const years = tabs
        .map((t) => {
          const d = t.replace(/[^0-9]/g, "");
          return d.length === 4 ? 2000 + Number(d.slice(0, 2)) : null;
        })
        .filter((y): y is number => y !== null);
      return years.length > 0 ? Math.min(...years) : 2026;
    })();
    const yearOffset = fyStartYear - baseStartYear;
    const isDueInFy = (cycleMonths: number): boolean => {
      if (cycleMonths <= 12) return true;
      if (cycleMonths === 24) return yearOffset >= 1 && yearOffset % 2 === 1;
      if (cycleMonths === 36) return yearOffset >= 2 && yearOffset % 3 === 2;
      return false;
    };

    return wb.universe
      .filter((u) => {
        if (u.is_sunset) return false;
        return isDueInFy(u.cycle_months);
      })
      .map((u) => {
        const plan = planByEntity.get(u.entity_id);
        const rawStatus = u.execution_status;
        const status: ColumnStatus = COLUMNS.includes(rawStatus as ColumnStatus)
          ? (rawStatus as ColumnStatus)
          : "Planned";
        const seqPart = u.entity_id.split("-").pop() ?? u.entity_id;
        const baseAuditId = fyDigits.length === 4
          ? `AUD-${fyDigits}-${seqPart}`
          : (u.entity_id.startsWith("ENT-")
              ? `AUD-${u.entity_id.slice(4)}`
              : (u.audit_id || plan?.audit_id || u.entity_id));
        const suggestedQ = quarterByRating(u.composite_rating);
        const quarterVal = quarterOverrides[activeFy]?.[u.entity_id] || suggestedQ;
        const auditId = baseAuditId.endsWith(`-${quarterVal}`) ? baseAuditId : `${baseAuditId}-${quarterVal}`;
        const fmt = (d: Date) =>
          d.toLocaleDateString("en-GB", { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" }).replace(/ /g, "-");
        const qStartMonth = quarterVal === "Q1" ? 4 : quarterVal === "Q2" ? 7 : quarterVal === "Q3" ? 10 : 1;
        const qStartYear = quarterVal === "Q4" ? fyStartYear + 1 : fyStartYear;
        const qAuditStart = new Date(Date.UTC(qStartYear, qStartMonth - 1, 1));
        const qRevEnd = new Date(qAuditStart.getTime() - 86400000);
        const basePeriod = plan?.review_period ?? u.active_fy_period;
        const reviewPeriod = !hasPriorLedgerData
          ? rollingLast12Months(quarterVal)
          : basePeriod && basePeriod.includes(" to ")
            ? `${basePeriod.split(" to ")[0].trim()} to ${fmt(qRevEnd)}`
            : rollingLast12Months(quarterVal);
        return {
          entity_id: u.entity_id,
          entity_name: u.entity_name,
          display_id: auditId,
          is_launched: Boolean(u.audit_id && u.audit_id.startsWith("AUD-")),
          quarter: quarterVal,
          cycle_months: u.cycle_months,
          composite_rating: u.composite_rating,
          escalated: u.escalated || u.composite_rating === "EH",
          matrix_cell: u.matrix_cell,
          review_period: reviewPeriod,
          status,
        };
      })
      .sort((a, b) => {
        const rank: Record<string, number> = { EH: 0, VH: 1, H: 2, M: 3, L: 4 };
        const ra = rank[a.composite_rating] ?? 9;
        const rb = rank[b.composite_rating] ?? 9;
        if (ra !== rb) return ra - rb;
        return a.quarter.localeCompare(b.quarter) || a.entity_id.localeCompare(b.entity_id);
      });
  }, [wb.universe, activeFy, planByEntity, ledgerByEntity, hasPriorLedgerData, missingRaForFy, quarterOverrides]);

  const cards = useMemo<KanbanCard[]>(() => {
    const q = search.trim().toLowerCase();
    return allCards.filter((c) => {
      if (qtrFilter !== "ALL" && c.quarter !== qtrFilter) return false;
      if (ratingFilter !== "ALL" && c.composite_rating !== ratingFilter) return false;
      if (q && !c.entity_name.toLowerCase().includes(q) && !c.entity_id.toLowerCase().includes(q) && !c.display_id.toLowerCase().includes(q)) return false;
      return true;
    });
  }, [allCards, qtrFilter, ratingFilter, search]);

  const selectedCard = useMemo(
    () => allCards.find((c) => c.entity_id === selectedId) ?? null,
    [allCards, selectedId]
  );

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") {
        setShowAdd(false);
        setSelectedId(null);
        return;
      }
      const tag = (e.target as HTMLElement | null)?.tagName;
      if (tag === "INPUT" || tag === "TEXTAREA" || tag === "SELECT") return;
      if (e.key === "/") {
        e.preventDefault();
        document.querySelector<HTMLInputElement>('input[placeholder*="Search entity"]')?.focus();
      }
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  function downloadPlanTemplateCsv() {
    const header = "entity_name,entry_date,p8,p2,p6,p3,p9,p1,p4,p5,p7,disable_date";
    const sample = "Core Banking Solution (CBS),2026-04-01,3,3,2,2,2,2,2,2,1,";
    const blob = new Blob([[header, sample].join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "audit-plan-template.csv";
    a.click();
    URL.revokeObjectURL(url);
  }

  async function onImportPlanCsv(e: React.ChangeEvent<HTMLInputElement>) {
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
      onWorkbookUpdated(data);
      const sum = data.import_summary;
      if (sum) {
        setMsg(`Imported ${sum.imported} row(s)${sum.skipped ? `, skipped ${sum.skipped}` : ""}.`);
        if (sum.errors.length > 0) setError(sum.errors.join(" · "));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "CSV import failed.");
    } finally {
      setImporting(false);
    }
  }

  function exportPlanCsv() {
    const esc = (v: unknown) => {
      const s = String(v ?? "");
      const safe = /^[=+\-@\t\r]/.test(s) ? `'${s}` : s;
      return `"${safe.replace(/"/g, '""')}"`;
    };
    const headers = ["Audit/Plan ID", "Entity ID", "Entity Name", "FY", "Quarter", "Cycle (M)", "Rating", "Matrix Cell", "Status", "Review Period"];
    const lines = [
      headers.map(esc).join(","),
      ...cards.map((c) => [
        c.display_id, c.entity_id, c.entity_name, activeFy, c.quarter, c.cycle_months,
        c.composite_rating, c.matrix_cell, c.status, c.review_period,
      ].map(esc).join(",")),
    ];
    const blob = new Blob([lines.join("\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `audit-plan-${activeFy.replace(/\s+/g, "-")}.csv`;
    a.click();
    URL.revokeObjectURL(url);
  }

  function openCard(card: KanbanCard) {
    setSelectedId(card.entity_id);
    setEditName(card.entity_name);
    setEditQtr(card.quarter);
    setEditStatus(card.status);
    setError(null);
  }

  async function moveCard(entityId: string, nextStatus: ColumnStatus) {
    if (readOnly) return;
    setBusyId(entityId);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/ledger/${encodeURIComponent(entityId)}?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "PATCH", body: JSON.stringify({ execution_status: nextStatus }) }
      );
      onWorkbookUpdated(data);
      setMsg(`Moved ${entityId} → ${nextStatus} for ${formatFyLong(activeFy)}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to move card.");
    } finally {
      setBusyId(null);
    }
  }

  async function saveCardEdit(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedCard || readOnly) return;
    setBusyId(selectedCard.entity_id);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/universe/${encodeURIComponent(selectedCard.entity_id)}?active_fy=${encodeURIComponent(activeFy)}`,
        {
          method: "PATCH",
          body: JSON.stringify({
            entity_name: editName.trim(),
            target_qtr: editQtr,
            execution_status: editStatus,
          }),
        }
      );
      onWorkbookUpdated(data);
      setMsg(`Saved changes to ${selectedCard.entity_id}.`);
      setSelectedId(null);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to update card.");
    } finally {
      setBusyId(null);
    }
  }

  async function createCard(e: React.FormEvent) {
    e.preventDefault();
    if (!newName.trim() || readOnly) return;
    setBusyId("__new__");
    setError(null);
    setMsg(null);
    try {
      const nameTrimmed = newName.trim();
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/universe?active_fy=${encodeURIComponent(activeFy)}`,
        {
          method: "POST",
          body: JSON.stringify({
            entity_name: nameTrimmed,
            discovery_fy: activeFy,
            target_qtr: newQtr,
            execution_status: addStatus,
          }),
        }
      );
      onWorkbookUpdated(data);
      setNewName("");
      setNewQtr(wb.quarter_options[0] ?? "Q1");
      setShowAdd(false);
      setMsg(`Added "${nameTrimmed}" to ${addStatus}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create plan card.");
    } finally {
      setBusyId(null);
    }
  }

  async function deleteCard(card: KanbanCard) {
    if (!canDelete) return;
    setBusyId(card.entity_id);
    setError(null);
    setMsg(null);
    try {
      const data = await apiFetch<V10Workbook>(
        `/api/v1/v10/universe/${encodeURIComponent(card.entity_id)}?active_fy=${encodeURIComponent(activeFy)}`,
        { method: "DELETE" }
      );
      onWorkbookUpdated(data);
      setSelectedId(null);
      setMsg(`Removed ${card.entity_id} from the plan.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Cannot delete: linked audit engagement exists.");
    } finally {
      setBusyId(null);
    }
  }

  return (
    <div className="space-y-3">
      {/* Toolbar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-xl border border-slate-200 bg-white px-3.5 py-2 text-xs">
        <div className="flex flex-wrap items-center gap-2">
          <input
            type="search"
            placeholder="Search entity or ID…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="h-8 w-52 rounded-lg border border-slate-200 bg-slate-50 px-2.5 text-xs focus:border-slate-400 focus:bg-white focus:outline-none"
          />
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
            {["ALL", ...wb.quarter_options].map((q) => (
              <button
                key={q}
                type="button"
                onClick={() => setQtrFilter(q)}
                className={`rounded-md px-2 py-1 text-[11px] font-semibold transition-colors ${
                  qtrFilter === q ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {q === "ALL" ? "All" : q}
              </button>
            ))}
          </div>
          <select
            value={ratingFilter}
            onChange={(e) => setRatingFilter(e.target.value)}
            className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-2 text-[11px] font-semibold text-slate-700"
          >
            <option value="ALL">All Ratings</option>
            {["EH", "VH", "H", "M", "L"].map((r) => (
              <option key={r} value={r}>{r}</option>
            ))}
          </select>
        </div>
        <div className="flex items-center gap-2">
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
            {(["table", "board"] as const).map((m) => (
              <button
                key={m}
                type="button"
                onClick={() => setViewMode(m)}
                className={`rounded-md px-2.5 py-1 text-[11px] font-semibold capitalize transition-colors ${
                  viewMode === m ? "bg-white text-slate-900 shadow-sm" : "text-slate-600 hover:text-slate-900"
                }`}
              >
                {m}
              </button>
            ))}
          </div>
          {canManagePlan && (
            <>
              <button
                type="button"
                disabled={savingOverrides}
                onClick={() => void saveQuarterOverrides()}
                className="h-8 rounded-lg border border-emerald-600/30 bg-emerald-50 px-3 text-xs font-semibold text-emerald-800 transition-colors hover:bg-emerald-100 disabled:opacity-50"
              >
                {savingOverrides ? "Saving…" : "Save"}
              </button>
              <button
                type="button"
                onClick={() => setPlanEditMode((v) => !v)}
                className={`h-8 rounded-lg px-3 text-xs font-medium transition-colors ${
                  planEditMode
                    ? "bg-amber-600 text-white hover:bg-amber-700"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                }`}
              >
                {planEditMode ? "Done Editing" : "Edit"}
              </button>
            </>
          )}
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-800">{msg}</div>}
      {missingRaForFy && (
        <div role="alert" className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-xs text-amber-900">
          <strong>No completed Risk Assessment found for {formatFyLong(activeFy)}.</strong>{" "}
          Complete and save the Risk Assessment for {formatFyLong(activeFy)} in PostgreSQL before generating its Audit Plan.
        </div>
      )}

      {/* Board (Trello Kanban) or Table View */}
      {viewMode === "calendar" ? (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
          {(["Q1", "Q2", "Q3", "Q4"] as const).map((q) => {
            const months: Record<string, string> = {
              Q1: "Apr · May · Jun",
              Q2: "Jul · Aug · Sep",
              Q3: "Oct · Nov · Dec",
              Q4: "Jan · Feb · Mar",
            };
            const qCards = cards.filter((c) => c.quarter === q);
            return (
              <section key={q} className="overflow-hidden rounded-xl border border-slate-200 bg-white">
                <header className="flex items-center justify-between border-b border-slate-200 bg-[#0F1E33] px-3.5 py-2 text-xs text-white">
                  <span className="font-mono font-bold">{q}</span>
                  <span className="text-[11px] text-slate-300">{months[q]}</span>
                  <span className="rounded-full bg-white/15 px-2 py-0.5 font-mono text-[11px] font-semibold">
                    {qCards.length}
                  </span>
                </header>
                <div className="divide-y divide-slate-100 p-2">
                  {qCards.length === 0 ? (
                    <div className="py-8 text-center text-xs text-slate-400">No audits scheduled</div>
                  ) : (
                    qCards.map((c) => (
                      <div
                        key={c.entity_id}
                        id={`plan-card-${c.entity_id}`}
                        onClick={() => openCard(c)}
                        className={`cursor-pointer rounded-lg p-2.5 text-xs hover:bg-slate-50 ${
                          highlightId === c.entity_id ? "bg-amber-50/70 ring-2 ring-inset ring-amber-400" : ""
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <span className="font-medium text-slate-900">{c.entity_name}</span>
                          <span className="shrink-0 rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] font-bold text-slate-700">
                            {c.composite_rating}
                          </span>
                        </div>
                        <div className="mt-1 flex items-center justify-between font-mono text-[11px] text-slate-500">
                          <span>{c.display_id}</span>
                          <span>{c.status}</span>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              </section>
            );
          })}
        </div>
      ) : viewMode === "table" ? (
        <div className="overflow-x-auto rounded-xl border border-slate-200 bg-white">
          <table className="min-w-full border-collapse text-xs">
            <thead className="bg-[#F8FAFC] text-[11px] font-semibold text-slate-600">
              <tr className="border-b border-slate-200 text-left">
                <th className="w-10 px-2 py-2.5 text-center whitespace-nowrap">#</th>
                <th className="px-4 py-2.5 whitespace-nowrap">Audit ID<br /><span className="font-normal text-slate-400">(AUD-YYZZ-#########-Q#)</span></th>
                <th className="px-4 py-2.5">Auditable Entity</th>
                <th className="px-3 py-2.5 text-center whitespace-nowrap">Scheduled Quarter</th>
                <th className="px-3 py-2.5 whitespace-nowrap">Audit Review Period Covered (Gap-Free)</th>
                <th className="px-3 py-2.5 text-center whitespace-nowrap">Composite Risk Rating</th>
                <th className="px-3 py-2.5 whitespace-nowrap">Matrix Cell &amp; Scheduling Basis</th>
                <th className="px-3 py-2.5 whitespace-nowrap">Execution, Sampling &amp; Escalation Guidance</th>
                <th className="px-3 py-2.5 text-center whitespace-nowrap">Ledger Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cards.length === 0 ? (
                <tr>
                  <td colSpan={9} className="px-4 py-12 text-center text-xs text-slate-500">
                    No Audit Plan items match your current filters.
                  </td>
                </tr>
              ) : (
              cards.map((card, rowIdx) => {
                const samplingGuidance =
                  card.composite_rating === "EH" || card.escalated
                    ? "100% Testing | 1.50x Base Man-Days [ACB ESCALATION]"
                    : card.composite_rating === "VH"
                      ? "25% Sample (Min 30, Max 100) | 1.25x Base Man-Days"
                      : card.composite_rating === "H"
                        ? "15% Sample (Min 25, Max 60) | 1.00x Base Man-Days"
                        : card.composite_rating === "M"
                          ? "10% Sample (Min 15, Max 40) | 0.85x Base Man-Days"
                          : "5% Sample (Min 10, Max 25) | 0.70x Base Man-Days";
                return (
                <tr
                  key={card.entity_id}
                  id={`plan-card-${card.entity_id}`}
                  onClick={() => openCard(card)}
                  className={`cursor-pointer hover:bg-slate-50 ${
                    highlightId === card.entity_id ? "bg-amber-50/70 ring-2 ring-inset ring-amber-400" : ""
                  }`}
                >
                  <td className="w-10 px-2 py-2.5 text-center font-mono text-[11px] text-slate-400 whitespace-nowrap">
                    {rowIdx + 1}
                  </td>
                  <td className="px-4 py-2.5 font-mono text-[11px] font-semibold text-slate-700 whitespace-nowrap">
                    {card.display_id}
                  </td>
                  <td className="px-4 py-2.5 font-semibold text-slate-900">
                    {card.entity_name}
                  </td>
                  <td className="px-3 py-2.5 text-center font-mono font-semibold text-slate-700" onClick={(e) => planEditMode && e.stopPropagation()}>
                    {planEditMode && canManagePlan ? (
                      <select
                        value={card.quarter}
                        onChange={(e) => {
                          const nextQ = e.target.value;
                          setHasUnsavedOverrides(true);
                          setQuarterOverrides((prev) => ({
                            ...prev,
                            [activeFy]: {
                              ...(prev[activeFy] ?? {}),
                              [card.entity_id]: nextQ,
                            },
                          }));
                        }}
                        aria-label={`Scheduled quarter for ${card.entity_name}`}
                        className="h-7 rounded-md border border-slate-300 bg-white px-1.5 font-mono text-xs font-semibold text-slate-900 focus:border-slate-500 focus:outline-none"
                      >
                        {(["Q1", "Q2", "Q3", "Q4"] as const).map((q) => (
                          <option key={q} value={q}>{q}</option>
                        ))}
                      </select>
                    ) : (
                      card.quarter
                    )}
                  </td>
                  <td className="px-3 py-2.5 font-mono text-[11px] text-slate-600 whitespace-nowrap">
                    {card.review_period && card.review_period !== "—" ? card.review_period : formatFyLong(activeFy)}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-semibold ${ratingBadgeClass(card.composite_rating)}`}>
                      {card.composite_rating}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-[11px] text-slate-700 whitespace-nowrap">
                    {card.matrix_cell.startsWith("Cell ") ? card.matrix_cell : `Cell ${card.matrix_cell}`} | Scheduled
                  </td>
                  <td className={`px-3 py-2.5 text-[11px] whitespace-nowrap ${card.escalated || card.composite_rating === "EH" ? "font-semibold text-red-700" : "text-slate-600"}`}>
                    {samplingGuidance}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                      {card.is_launched && <span title="Synced from live Audits">🔒</span>}
                      {card.status}
                    </span>
                  </td>
                </tr>
                );
              })
              )}
            </tbody>
          </table>
        </div>
      ) : (
      <div className="grid grid-cols-1 gap-3 md:grid-cols-2 xl:grid-cols-4">
        {COLUMNS.map((col) => {
          const colCards = cards.filter((c) => c.status === col);
          const meta = COLUMN_META[col];
          const isOver = dropTarget === col;
          return (
            <div
              key={col}
              onDragOver={(e) => {
                if (readOnly) return;
                e.preventDefault();
                e.dataTransfer.dropEffect = "move";
                if (dropTarget !== col) setDropTarget(col);
              }}
              onDragLeave={(e) => {
                if (!e.currentTarget.contains(e.relatedTarget as Node | null)) {
                  setDropTarget(null);
                }
              }}
              onDrop={(e) => {
                e.preventDefault();
                setDropTarget(null);
                const id = e.dataTransfer.getData("text/plain") || draggedId;
                setDraggedId(null);
                if (id && canManagePlan) {
                  const found = cards.find((c) => c.entity_id === id);
                  if (found && found.status !== col) moveCard(id, col);
                }
              }}
              className={`flex min-h-[380px] flex-col rounded-xl border border-t-2 ${meta.accent} ${
                isOver ? "border-sky-400 bg-sky-50/50" : "border-slate-200 " + meta.bg
              } p-2.5 transition-colors`}
            >
              {/* Column Header */}
              <div className="mb-2.5 flex items-center justify-between px-1">
                <div className="flex items-center gap-2">
                  <span className={`h-2 w-2 rounded-full ${meta.dot}`} />
                  <h3 className="text-xs font-semibold text-slate-800">{col}</h3>
                  <span className="rounded-full bg-white px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-600 ring-1 ring-slate-200">
                    {colCards.length}
                  </span>
                  {(() => {
                    const highCount = colCards.filter((c) => c.composite_rating === "EH" || c.composite_rating === "VH").length;
                    const mult = colCards.reduce((sum, c) => sum + ratingMdMultiplier(c.composite_rating), 0);
                    return (
                      <>
                        {highCount > 0 && (
                          <span className="rounded-full border border-red-200 bg-red-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-red-700" title="EH + VH priority cards">
                            {highCount} high
                          </span>
                        )}
                        {colCards.length > 0 && (
                          <span className="rounded-full bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600" title="Relative Base Man-Days multiplier">
                            {mult.toFixed(1)}× MD
                          </span>
                        )}
                      </>
                    );
                  })()}
                </div>
                {!readOnly && (
                  <button
                    type="button"
                    title={`Add card to ${col}`}
                    onClick={() => {
                      setAddStatus(col);
                      setShowAdd(true);
                    }}
                    className="rounded px-1.5 py-0.5 text-xs font-semibold text-slate-500 hover:bg-white hover:text-slate-900"
                  >
                    +
                  </button>
                )}
              </div>

              {/* Cards */}
              <div className="flex-1 space-y-2 overflow-y-auto">
                {colCards.length === 0 ? (
                  <div className="rounded-lg border border-dashed border-slate-200 bg-white/50 px-3 py-6 text-center text-[11px] text-slate-400">
                    Drop a card here
                  </div>
                ) : (
                  colCards.map((card) => (
                    <div
                      key={card.entity_id}
                      id={`plan-card-${card.entity_id}`}
                      draggable={canManagePlan}
                      onDragStart={(e) => {
                        if (!canManagePlan) { e.preventDefault(); return; }
                        justDraggedRef.current = true;
                        setDraggedId(card.entity_id);
                        e.dataTransfer.effectAllowed = "move";
                        e.dataTransfer.setData("text/plain", card.entity_id);
                      }}
                      onDragEnd={() => {
                        setDraggedId(null);
                        setDropTarget(null);
                        setTimeout(() => { justDraggedRef.current = false; }, 120);
                      }}
                      onClick={() => {
                        if (justDraggedRef.current) return;
                        openCard(card);
                      }}
                      className={`cursor-pointer rounded-lg border p-3 shadow-sm transition hover:border-slate-300 ${
                        highlightId === card.entity_id
                          ? "border-amber-400 bg-amber-50/70 ring-2 ring-amber-400"
                          : "border-slate-200 bg-white"
                      } ${
                        busyId === card.entity_id ? "opacity-50" : ""
                      }`}
                    >
                      <div className="flex items-start justify-between gap-2">
                        <div className="min-w-0">
                          <div className="truncate text-[13px] font-semibold text-slate-900">
                            {card.entity_name}
                          </div>
                          <div className="mt-0.5 font-mono text-[11px] text-slate-500">
                            {card.display_id}
                          </div>
                        </div>
                        <span className={`shrink-0 rounded-full px-1.5 py-0.5 font-mono text-[11px] font-semibold ${ratingBadgeClass(card.composite_rating)}`}>
                          {card.composite_rating}
                        </span>
                      </div>

                      <div className="mt-2.5 flex flex-wrap items-center gap-1.5 text-[11px]">
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono font-semibold text-slate-700">
                          {card.quarter}
                        </span>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-slate-600">
                          {card.cycle_months}m
                        </span>
                        {card.is_launched && (
                          <span className="rounded border border-sky-200 bg-sky-50 px-1.5 py-0.5 font-semibold text-sky-700" title="Governed by live Audits">
                            🔒 Live
                          </span>
                        )}
                        {card.escalated && (
                          <span className="rounded border border-red-200 bg-red-50 px-1.5 py-0.5 font-semibold text-red-700">
                            {card.matrix_cell}
                          </span>
                        )}
                      </div>

                      <div className="mt-2 flex items-center justify-between gap-2 border-t border-slate-100 pt-2 text-[11px] text-slate-500">
                        {canManagePlan ? (
                          <select
                            aria-label={`Move ${card.entity_name}`}
                            value={card.status}
                            onClick={(e) => e.stopPropagation()}
                            onChange={(e) => moveCard(card.entity_id, e.target.value as ColumnStatus)}
                            className="h-6 rounded border border-slate-200 bg-slate-50 px-1 text-[11px] font-medium text-slate-700"
                          >
                            {COLUMNS.map((c) => (
                              <option key={c} value={c}>Move: {c}</option>
                            ))}
                          </select>
                        ) : (
                          <span className="font-mono tabular-nums">
                            {card.review_period && card.review_period !== "—"
                              ? formatCompactDateRange(card.review_period)
                              : formatFyLong(activeFy)}
                          </span>
                        )}
                        {card.is_launched ? (
                          <Link
                            href="/audits"
                            onClick={(e) => e.stopPropagation()}
                            className="shrink-0 font-semibold text-[#0F172A] hover:underline"
                          >
                            Open →
                          </Link>
                        ) : card.status === "Completed" ? (
                          <span className="shrink-0 font-semibold text-emerald-700">Done</span>
                        ) : canManagePlan ? (
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation();
                              setLaunchCard(card);
                            }}
                            className="shrink-0 font-semibold text-[#0F172A] hover:underline"
                          >
                            Launch →
                          </button>
                        ) : (
                          <span className="shrink-0 font-semibold text-slate-400">Planned</span>
                        )}
                      </div>
                    </div>
                  ))
                )}
              </div>
            </div>
          );
        })}
      </div>
      )}

      {/* Add Card Modal */}
      {showAdd && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/30 p-4">
          <form onSubmit={createCard} className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-5 shadow-xl">
            <h3 className="text-sm font-bold text-slate-900">Add Audit Plan Card</h3>
            <p className="mt-0.5 text-xs text-slate-500">Creates a live entity and schedules it for {formatFyLong(activeFy)}.</p>
            <div className="mt-4 space-y-3 text-xs">
              <div>
                <label className="mb-1 block font-semibold text-slate-700">Entity / Audit Name</label>
                <input
                  required
                  value={newName}
                  onChange={(e) => setNewName(e.target.value)}
                  placeholder="e.g., UPI Reconciliation Controls"
                  className="h-9 w-full rounded-lg border border-slate-200 px-3"
                />
              </div>
              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Quarter</label>
                  <select value={newQtr} onChange={(e) => setNewQtr(e.target.value)} className="h-9 w-full rounded-lg border border-slate-200 px-2">
                    {wb.quarter_options.map((q) => (
                      <option key={q} value={q}>{q}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Column</label>
                  <select value={addStatus} onChange={(e) => setAddStatus(e.target.value as ColumnStatus)} className="h-9 w-full rounded-lg border border-slate-200 px-2">
                    {COLUMNS.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>
            <div className="mt-5 flex justify-end gap-2">
              <button type="button" onClick={() => setShowAdd(false)} className="h-8 rounded-lg border border-slate-200 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                Cancel
              </button>
              <button type="submit" disabled={busyId === "__new__"} className="h-8 rounded-lg bg-[#0F172A] px-3.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50">
                {busyId === "__new__" ? "Adding…" : "Add Card"}
              </button>
            </div>
          </form>
        </div>
      )}

      {/* Card Edit / Inspect Slide-Over */}
      {selectedCard && (
        <div className="fixed inset-0 z-50 flex justify-end">
          <div className="fixed inset-0 bg-slate-900/25" onClick={() => setSelectedId(null)} />
          <aside className="relative z-10 flex h-full w-full max-w-md flex-col border-l border-slate-200 bg-white p-5 shadow-xl">
            <div className="flex items-start justify-between border-b border-slate-100 pb-3">
              <div>
                <div className="font-mono text-[11px] font-semibold text-slate-500">{selectedCard.entity_id}</div>
                <h3 className="mt-0.5 text-sm font-bold text-slate-900">{selectedCard.entity_name}</h3>
              </div>
              <button type="button" onClick={() => setSelectedId(null)} className="rounded-lg border border-slate-200 px-2 py-1 text-xs font-semibold text-slate-600 hover:bg-slate-50">
                Close
              </button>
            </div>

            <form onSubmit={saveCardEdit} className="mt-4 flex-1 space-y-4 overflow-y-auto text-xs">
              <div className="flex flex-wrap gap-2">
                <span className={`rounded-full px-2.5 py-0.5 font-mono text-[11px] font-semibold ${ratingBadgeClass(selectedCard.composite_rating)}`}>
                  {selectedCard.composite_rating} · {selectedCard.matrix_cell}
                </span>
                <span className="rounded-full bg-slate-100 px-2.5 py-0.5 font-mono text-[11px] font-semibold text-slate-700">
                  {selectedCard.cycle_months}m Cycle
                </span>
              </div>

              <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                <div className="text-[11px] font-semibold uppercase text-slate-500">Review Period ({formatFyLong(activeFy)})</div>
                <div className="mt-1 font-mono text-xs font-medium text-slate-800">
                  {selectedCard.review_period !== "—" ? formatCleanDateRange(selectedCard.review_period) : "Not scheduled"}
                </div>
              </div>

              {selectedCard.is_launched && (
                <div className="rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-[11px] text-sky-900">
                  Linked live engagement: <strong className="font-mono">{selectedCard.display_id}</strong>. Finalized/active audit status stays synced automatically from <strong>Audits</strong>.
                </div>
              )}

              <div>
                <label className="mb-1 block font-semibold text-slate-700">Entity Name</label>
                <input
                  disabled={readOnly}
                  value={editName}
                  onChange={(e) => setEditName(e.target.value)}
                  className="h-9 w-full rounded-lg border border-slate-200 px-3 disabled:bg-slate-50"
                />
              </div>

              <div className="grid grid-cols-2 gap-3">
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Quarter</label>
                  <select disabled={readOnly} value={editQtr} onChange={(e) => setEditQtr(e.target.value)} className="h-9 w-full rounded-lg border border-slate-200 px-2 disabled:bg-slate-50">
                    {wb.quarter_options.map((q) => (
                      <option key={q} value={q}>{q}</option>
                    ))}
                  </select>
                </div>
                <div>
                  <label className="mb-1 block font-semibold text-slate-700">Status Column</label>
                  <select disabled={readOnly || selectedCard.is_launched} value={editStatus} onChange={(e) => setEditStatus(e.target.value as ColumnStatus)} className="h-9 w-full rounded-lg border border-slate-200 px-2 disabled:bg-slate-50 disabled:text-slate-500">
                    {COLUMNS.map((c) => (
                      <option key={c} value={c}>{c}</option>
                    ))}
                  </select>
                </div>
              </div>

              {!readOnly && (
                <div className="flex items-center justify-between border-t border-slate-100 pt-4">
                  {canDelete && !selectedCard.is_launched ? (
                    <button
                      type="button"
                      disabled={busyId === selectedCard.entity_id}
                      onClick={() => deleteCard(selectedCard)}
                      className="rounded-lg border border-red-200 bg-red-50 px-3 py-1.5 text-xs font-semibold text-red-700 hover:bg-red-100 disabled:opacity-50"
                    >
                      Delete
                    </button>
                  ) : <span />}
                  <div className="flex gap-2">
                    <Link href={`/intelligence?entity=${encodeURIComponent(selectedCard.entity_id)}`} className="rounded-lg border border-sky-200 bg-sky-50 px-2.5 py-1.5 text-xs font-semibold text-sky-700 hover:bg-sky-100">
                      Graph →
                    </Link>
                    <Link href={`/risk-assessment/universe?entity=${encodeURIComponent(selectedCard.entity_id)}`} className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                      Scoring →
                    </Link>
                    <Link href="/audits" className="rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                      {selectedCard.is_launched ? "Open Audit →" : "Launch →"}
                    </Link>
                    <button
                      type="submit"
                      disabled={busyId === selectedCard.entity_id}
                      className="rounded-lg bg-[#0F172A] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
                    >
                      Save
                    </button>
                  </div>
                </div>
              )}
            </form>
          </aside>
        </div>
      )}
      {launchCard && (
        <LaunchAuditModal
          displayId={launchCard.display_id}
          entityId={launchCard.entity_id}
          entityName={launchCard.entity_name}
          compositeRating={launchCard.composite_rating}
          activeFy={activeFy}
          email={launchEmail}
          busy={launchBusy}
          onEmailChange={setLaunchEmail}
          onClose={() => setLaunchCard(null)}
          onSubmit={onConfirmLaunch}
        />
      )}
    </div>
  );
}
