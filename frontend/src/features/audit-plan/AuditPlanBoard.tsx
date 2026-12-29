"use client";

import Link from "next/link";
import { useEffect, useMemo, useRef, useState } from "react";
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

  const [viewMode, setViewMode] = useState<"board" | "table" | "calendar">("board");
  const [qtrFilter, setQtrFilter] = useState("ALL");
  const [ratingFilter, setRatingFilter] = useState("ALL");
  const [search, setSearch] = useState("");
  const [draggedId, setDraggedId] = useState<string | null>(null);
  const justDraggedRef = useRef(false);
  const [dropTarget, setDropTarget] = useState<ColumnStatus | null>(null);
  const [busyId, setBusyId] = useState<string | null>(null);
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
      const entities = await apiFetch<{ id: number; display_id: string }[]>("/api/v1/entities");
      const match = entities.find((en) => en.display_id === launchCard.entity_id);
      if (!match) throw new Error(`Entity ${launchCard.entity_id} not found in database.`);
      const created = await apiFetch<{ display_id: string }>("/api/v1/audits", {
        method: "POST",
        body: JSON.stringify({
          entity_id: match.id,
          audit_title: launchCard.entity_name,
          audit_spoc_email: launchEmail.trim(),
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

  const allCards = useMemo<KanbanCard[]>(() => {
    return wb.universe
      .filter((u) => {
        if (u.is_sunset) return false;
        const ledgerRow = ledgerByEntity.get(u.entity_id);
        const period = ledgerRow?.cells[activeFy] ?? u.active_fy_period;
        return period !== "—" || u.execution_status !== "Planned";
      })
      .map((u) => {
        const plan = planByEntity.get(u.entity_id);
        const rawStatus = u.execution_status;
        const status: ColumnStatus = COLUMNS.includes(rawStatus as ColumnStatus)
          ? (rawStatus as ColumnStatus)
          : "Planned";
        const auditId = u.audit_id || plan?.audit_id || u.entity_id;
        return {
          entity_id: u.entity_id,
          entity_name: u.entity_name,
          display_id: auditId,
          is_launched: auditId.startsWith("AUD-"),
          quarter: plan?.scheduled_quarter ?? u.next_qtr ?? u.target_qtr,
          cycle_months: u.cycle_months,
          composite_rating: u.composite_rating,
          escalated: u.escalated || u.composite_rating === "EH",
          matrix_cell: u.matrix_cell,
          review_period: plan?.review_period ?? u.active_fy_period,
          status,
        };
      });
  }, [wb.universe, activeFy, planByEntity, ledgerByEntity]);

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
          <button
            type="button"
            onClick={exportPlanCsv}
            className="h-8 rounded-lg border border-slate-200 bg-white px-2.5 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
          >
            Export CSV
          </button>
          <div className="inline-flex rounded-lg border border-slate-200 bg-slate-50 p-0.5">
            {(["board", "table", "calendar"] as const).map((m) => (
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
          {!readOnly && (
            <button
              type="button"
              onClick={() => {
                setAddStatus("Planned");
                setShowAdd(true);
              }}
              className="h-8 rounded-lg bg-[#0F172A] px-3 text-xs font-semibold text-white hover:bg-slate-800"
            >
              + Add Card
            </button>
          )}
        </div>
      </div>

      {error && <div className="rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-800">{msg}</div>}

      {/* Q1–Q4 Auditor Capacity & Man-Day Load Bar */}
      <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
        {wb.quarter_options.map((q) => {
          const qCards = allCards.filter((c) => c.quarter === q);
          const qMd = qCards.reduce((sum, c) => {
            const m = c.composite_rating === "EH" ? 1.5 : c.composite_rating === "VH" ? 1.25 : c.composite_rating === "H" ? 1.0 : c.composite_rating === "M" ? 0.85 : 0.7;
            return sum + m;
          }, 0);
          return (
            <button
              key={q}
              type="button"
              onClick={() => setQtrFilter(qtrFilter === q ? "ALL" : q)}
              className={`flex items-center justify-between rounded-lg border px-3 py-2 text-left text-xs transition ${
                qtrFilter === q
                  ? "border-slate-900 bg-slate-900 text-white"
                  : "border-slate-200 bg-white text-slate-800 hover:bg-slate-50"
              }`}
            >
              <div>
                <div className="font-mono font-bold">{q}</div>
                <div className={`text-[11px] ${qtrFilter === q ? "text-slate-300" : "text-slate-500"}`}>
                  {qCards.length} audit{qCards.length === 1 ? "" : "s"}
                </div>
              </div>
              <div className={`rounded-md px-2 py-0.5 font-mono text-[11px] font-semibold ${qtrFilter === q ? "bg-white/15 text-white" : "bg-slate-100 text-slate-700"}`}>
                {qMd.toFixed(1)}× MD
              </div>
            </button>
          );
        })}
      </div>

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
                      <div key={c.entity_id} className="p-2.5 text-xs hover:bg-slate-50 rounded-lg">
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
                <th className="px-4 py-2.5">Entity &amp; ID</th>
                <th className="px-3 py-2.5 text-center">Qtr</th>
                <th className="px-3 py-2.5 text-center">Cycle</th>
                <th className="px-3 py-2.5 text-center">Rating</th>
                <th className="px-3 py-2.5">Review Period</th>
                <th className="px-3 py-2.5 text-center">Status</th>
                <th className="px-3 py-2.5 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cards.length === 0 ? (
                <tr>
                  <td colSpan={7} className="px-4 py-12 text-center text-xs text-slate-500">
                    No Audit Plan items match your current filters.
                  </td>
                </tr>
              ) : (
              cards.map((card) => (
                <tr
                  key={card.entity_id}
                  id={`plan-card-${card.entity_id}`}
                  onClick={() => openCard(card)}
                  className={`cursor-pointer hover:bg-slate-50 ${
                    highlightId === card.entity_id ? "bg-amber-50/70 ring-2 ring-inset ring-amber-400" : ""
                  }`}
                >
                  <td className="px-4 py-2.5">
                    <div className="font-semibold text-slate-900">{card.entity_name}</div>
                    <div className="font-mono text-[11px] text-slate-500">{card.display_id}</div>
                  </td>
                  <td className="px-3 py-2.5 text-center font-mono font-semibold text-slate-700">{card.quarter}</td>
                  <td className="px-3 py-2.5 text-center font-mono text-slate-600">{card.cycle_months}m</td>
                  <td className="px-3 py-2.5 text-center">
                    <span className={`rounded-full px-2 py-0.5 font-mono text-[11px] font-semibold ${ratingBadgeClass(card.composite_rating)}`}>
                      {card.composite_rating}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 font-mono text-[11px] text-slate-600 whitespace-nowrap">
                    {card.review_period && card.review_period !== "—" ? formatCompactDateRange(card.review_period) : formatFyLong(activeFy)}
                  </td>
                  <td className="px-3 py-2.5 text-center">
                    <span className="inline-flex items-center gap-1 rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[11px] font-semibold text-slate-700">
                      {card.is_launched && <span title="Synced from live Audits">🔒</span>}
                      {card.status}
                    </span>
                  </td>
                  <td className="px-3 py-2.5 text-right whitespace-nowrap" onClick={(e) => e.stopPropagation()}>
                    <Link href={`/risk-assessment/universe?entity=${encodeURIComponent(card.entity_id)}`} className="mr-3 text-[11px] font-semibold text-slate-600 hover:underline">
                      Scoring →
                    </Link>
                    {card.is_launched ? (
                      <Link href="/audits" className="text-[11px] font-semibold text-[#0F172A] hover:underline">
                        Open →
                      </Link>
                    ) : card.status === "Completed" ? (
                      <span className="text-[11px] font-semibold text-emerald-700">Done</span>
                    ) : canManagePlan ? (
                      <button
                        type="button"
                        onClick={() => setLaunchCard(card)}
                        className="text-[11px] font-semibold text-[#0F172A] hover:underline"
                      >
                        Launch →
                      </button>
                    ) : (
                      <Link href="/audits" className="text-[11px] font-semibold text-slate-400">
                        Planned
                      </Link>
                    )}
                  </td>
                </tr>
              ))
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
                    const mult = colCards.reduce((sum, c) => {
                      const m = c.composite_rating === "EH" ? 1.5 : c.composite_rating === "VH" ? 1.25 : c.composite_rating === "H" ? 1.0 : c.composite_rating === "M" ? 0.85 : 0.7;
                      return sum + m;
                    }, 0);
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
                      className={`cursor-pointer rounded-lg border border-slate-200 bg-white p-3 shadow-sm transition hover:border-slate-300 ${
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
                        <Link
                          href="/audits"
                          onClick={(e) => e.stopPropagation()}
                          className="shrink-0 font-semibold text-[#0F172A] hover:underline"
                        >
                          {card.is_launched ? "Open →" : "Launch →"}
                        </Link>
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
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4">
          <form
            onSubmit={onConfirmLaunch}
            className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-5 shadow-xl space-y-3"
          >
            <div className="flex items-start justify-between">
              <div>
                <h2 className="text-sm font-bold text-slate-900">Launch Live Audit</h2>
                <p className="mt-0.5 font-mono text-[11px] text-slate-500">
                  {launchCard.display_id} · {launchCard.entity_id} · {formatFyLong(activeFy)}
                </p>
              </div>
              <button
                type="button"
                onClick={() => setLaunchCard(null)}
                className="text-slate-400 hover:text-slate-700"
              >
                ✕
              </button>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
              <div className="font-semibold text-slate-900">{launchCard.entity_name}</div>
              <div className="text-slate-600">
                Rating: <span className="font-mono font-bold">{launchCard.composite_rating}</span>
                {launchCard.composite_rating === "EH" && (
                  <span className="ml-2 rounded bg-red-100 px-1.5 py-0.5 text-[10px] font-bold text-red-700">
                    100% Testing · Cell C
                  </span>
                )}
              </div>
            </div>
            <div>
              <label className="block text-[11px] font-semibold text-slate-700 mb-1">
                Audit SPOC Email
              </label>
              <input
                type="email"
                required
                value={launchEmail}
                onChange={(e) => setLaunchEmail(e.target.value)}
                className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs text-slate-900 focus:border-[#0F172A] focus:outline-none"
              />
            </div>
            <div className="flex justify-end gap-2 pt-1">
              <button
                type="button"
                onClick={() => setLaunchCard(null)}
                className="h-8 rounded-lg border border-slate-200 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
              >
                Cancel
              </button>
              <button
                type="submit"
                disabled={launchBusy}
                className="h-8 rounded-lg bg-[#0F172A] px-3 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {launchBusy ? "Launching…" : "Confirm Launch"}
              </button>
            </div>
          </form>
        </div>
      )}
    </div>
  );
}
