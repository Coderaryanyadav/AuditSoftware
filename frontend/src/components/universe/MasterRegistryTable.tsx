"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import { formatFyLong, type V10UniverseRow } from "@/lib/v10";
import { FySelect } from "@/components/ui/FySelect";

export type MasterLifecycleFilter = "ALL" | "ACTIVE" | "SUNSET" | "FUTURE" | "MISSING_DATE";
type SortKey = "seq" | "name" | "discovery_date" | "sunset_date" | "status" | "remarks";

interface Props {
  rows: V10UniverseRow[];
  allRows: V10UniverseRow[];
  activeFy: string;
  activeStartYear: number;
  allFyOptions: string[];
  lifecycleFilter: MasterLifecycleFilter;
  onLifecycleFilterChange: (next: MasterLifecycleFilter) => void;
  searchQ: string;
  onSearchChange: (next: string) => void;
  discoveryFyFilter: string;
  discoveryFyOptions: string[];
  onDiscoveryFyFilterChange: (next: string) => void;
  cycleFilter: string;
  cycleOptions: number[];
  onCycleFilterChange: (next: string) => void;
  hasFilters: boolean;
  onClearFilters: () => void;
  editMode: boolean;
  onToggleEditMode: () => void;
  readOnly: boolean;
  busyId: string | null;
  highlightId: string | null;
  onPatchRow: (row: V10UniverseRow, body: Record<string, string | number | null>) => void;
  onDeleteEntity?: (row: V10UniverseRow) => void;
  onBackfillMissingDates?: () => void;
  backfillBusy?: boolean;
  onOpenFyScoring: (fy: string, entityId?: string) => void;
  onInspectEntity: (entityId: string) => void;
}

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];

function formatDdMmmYyyy(iso?: string | null): string {
  if (!iso) return "";
  const m = /^(\d{4})-(\d{2})-(\d{2})/.exec(iso);
  if (!m) return iso;
  const mon = MONTHS[Number(m[2]) - 1] ?? m[2];
  return `${m[3]}-${mon}-${m[1]}`;
}

function defaultDiscoveryIsoFromFy(fy: string): string {
  const m = /^FY\s*(\d{2})(\d{2})$/i.exec((fy || "").trim());
  if (!m) return "";
  return `20${m[1]}-04-01`;
}

export function MasterRegistryTable({
  rows,
  allRows,
  activeFy,
  activeStartYear,
  allFyOptions,
  lifecycleFilter,
  onLifecycleFilterChange,
  searchQ,
  onSearchChange,
  discoveryFyFilter,
  discoveryFyOptions,
  onDiscoveryFyFilterChange,
  cycleFilter,
  cycleOptions,
  onCycleFilterChange,
  hasFilters,
  onClearFilters,
  editMode,
  onToggleEditMode,
  readOnly,
  busyId,
  highlightId,
  onPatchRow,
  onDeleteEntity,
  onBackfillMissingDates,
  backfillBusy = false,
  onOpenFyScoring,
  onInspectEntity,
}: Props) {
  const [editingNameId, setEditingNameId] = useState<string | null>(null);
  const [editingName, setEditingName] = useState("");
  const [editingRemarkId, setEditingRemarkId] = useState<string | null>(null);
  const [editingRemark, setEditingRemark] = useState("");
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [sortKey, setSortKey] = useState<SortKey>("seq");
  const [raMenuOpen, setRaMenuOpen] = useState(false);
  const raMenuRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!raMenuOpen) return;
    const onDocClick = (e: MouseEvent) => {
      if (raMenuRef.current && !raMenuRef.current.contains(e.target as Node)) {
        setRaMenuOpen(false);
      }
    };
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") setRaMenuOpen(false);
    };
    document.addEventListener("mousedown", onDocClick);
    window.addEventListener("keydown", onKey);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      window.removeEventListener("keydown", onKey);
    };
  }, [raMenuOpen]);

  function copyEntityId(id: string) {
    if (typeof navigator !== "undefined" && navigator.clipboard) {
      navigator.clipboard.writeText(id).catch(() => {});
    }
    setCopiedId(id);
    window.setTimeout(() => setCopiedId((cur) => (cur === id ? null : cur)), 1400);
  }
  const [sortDir, setSortDir] = useState<"asc" | "desc">("asc");

  const totalCount = allRows.length;
  const metrics = useMemo(() => {
    let active = 0;
    let sunset = 0;
    let future = 0;
    let missingDates = 0;
    for (const r of allRows) {
      const status = r.lifecycle_status ?? (r.is_sunset ? "Sunset / Excluded" : "Active");
      if (Boolean(r.disable_date) || status.startsWith("Sunset")) sunset += 1;
      else if (status.startsWith("Future")) future += 1;
      else active += 1;
      if (!r.entry_date) missingDates += 1;
    }
    return { total: allRows.length, active, sunset, future, missingDates };
  }, [allRows]);

  const sortedRows = useMemo(() => {
    const list = [...rows];
    const dir = sortDir === "asc" ? 1 : -1;
    const statusOf = (r: V10UniverseRow) =>
      r.lifecycle_status ?? (r.is_sunset ? "Sunset / Excluded" : "Active");
    list.sort((a, b) => {
      if (sortKey === "name") {
        return a.entity_name.localeCompare(b.entity_name) * dir || (a.seq - b.seq);
      }
      if (sortKey === "discovery_date") {
        const da = a.entry_date || defaultDiscoveryIsoFromFy(a.discovery_fy);
        const db = b.entry_date || defaultDiscoveryIsoFromFy(b.discovery_fy);
        return da.localeCompare(db) * dir || (a.seq - b.seq);
      }
      if (sortKey === "sunset_date") {
        const sa = a.disable_date || "";
        const sb = b.disable_date || "";
        if (!sa && !sb) return a.seq - b.seq;
        if (!sa) return 1;
        if (!sb) return -1;
        return sa.localeCompare(sb) * dir || (a.seq - b.seq);
      }
      if (sortKey === "status") {
        return statusOf(a).localeCompare(statusOf(b)) * dir || (a.seq - b.seq);
      }
      if (sortKey === "remarks") {
        const ra = a.lifecycle_remarks || "";
        const rb = b.lifecycle_remarks || "";
        return ra.localeCompare(rb) * dir || (a.seq - b.seq);
      }
      // Default ("seq"): strictly continuous numeric Entity ID order (1..N)
      return (a.seq - b.seq) * dir || a.entity_id.localeCompare(b.entity_id) * dir;
    });
    return list;
  }, [rows, sortKey, sortDir]);

  function toggleSort(key: SortKey) {
    if (sortKey === key) setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    else {
      setSortKey(key);
      setSortDir("asc");
    }
  }

  function sortIndicator(key: SortKey): string {
    if (sortKey !== key) return " ↕";
    return sortDir === "asc" ? " ↑" : " ↓";
  }

  const planStart = `01-Apr-${activeStartYear}`;
  const planEnd = `31-Mar-${activeStartYear + 1}`;
  const raCode = `RA${activeFy.replace(/[^0-9]/g, "").slice(-4)}`;
  const creamBg = editMode && !readOnly ? "bg-[#FFF8E1]" : "bg-[#FFFDF5]";

  function saveName(row: V10UniverseRow) {
    const trimmed = editingName.trim();
    setEditingNameId(null);
    if (!trimmed || trimmed === row.entity_name) return;
    onPatchRow(row, { entity_name: trimmed });
  }

  function saveRemark(row: V10UniverseRow) {
    const trimmed = editingRemark.trim();
    setEditingRemarkId(null);
    if (trimmed === (row.lifecycle_remarks ?? "")) return;
    onPatchRow(row, { lifecycle_remarks: trimmed });
  }

  const metricPill = (
    key: MasterLifecycleFilter,
    label: string,
    count: number,
    dotClass: string
  ) => {
    const active = lifecycleFilter === key;
    return (
      <button
        type="button"
        onClick={() => onLifecycleFilterChange(active && key !== "ALL" ? "ALL" : key)}
        className={`inline-flex items-center gap-1 rounded-md px-2.5 py-1 font-mono text-[11px] font-semibold transition-colors ${
          active
            ? "bg-white text-slate-900 shadow-sm"
            : "text-slate-600 hover:text-slate-900"
        }`}
      >
        {key !== "ALL" && (
          <span className={`h-1.5 w-1.5 rounded-full ${dotClass}`} />
        )}
        <span>{label}</span>
        <span className="tabular-nums opacity-85">{count}</span>
      </button>
    );
  };

  return (
    <div className="rounded-xl border border-slate-200 bg-white shadow-sm">
      {/* Unified Search + Filter + Quick Filter Pills + Edit Bar */}
      <div className="flex flex-wrap items-center justify-between gap-2 rounded-t-xl border-b border-slate-200 bg-[#F8FAFC] px-3.5 py-2 text-[11px]">
        <div className="flex flex-wrap items-center gap-1.5">
          <div className="relative">
            <svg className="pointer-events-none absolute left-2 top-1.5 h-3.5 w-3.5 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <circle cx="11" cy="11" r="8" />
              <path d="m21 21-4.3-4.3" />
            </svg>
            <input
              value={searchQ}
              onChange={(e) => onSearchChange(e.target.value)}
              placeholder="Search entity or ENT ID…"
              className="h-7 w-48 rounded-md border border-slate-200 bg-white pl-7 pr-2 text-xs text-slate-800 placeholder:text-slate-400 focus:border-slate-400 focus:outline-none"
            />
          </div>
          <FySelect
            value={discoveryFyFilter}
            onChange={onDiscoveryFyFilterChange}
            options={allFyOptions}
            includeAllLabel="All FYs"
            formatLabel={formatFyLong}
            ariaLabel="Filter by Discovery FY"
            variant="compact"
            align="left"
          />
        </div>
        <div className="inline-flex flex-wrap items-center rounded-lg border border-slate-200 bg-slate-50 p-0.5">
          {metricPill("ALL", "Total", totalCount, "bg-slate-400")}
          {metricPill("ACTIVE", "Active", metrics.active, "bg-emerald-500")}
          {metricPill("SUNSET", "Sunset", metrics.sunset, "bg-rose-500")}
        </div>
        {!readOnly && (
          <div className="flex items-center gap-1.5">
            {hasFilters && (
              <button
                type="button"
                onClick={onClearFilters}
                className="h-7 rounded-md px-2 text-[11px] font-semibold text-slate-500 hover:bg-slate-200/70 hover:text-slate-900"
              >
                Clear
              </button>
            )}
            {editMode && metrics.missingDates > 0 && onBackfillMissingDates && (
              <button
                type="button"
                disabled={backfillBusy}
                onClick={onBackfillMissingDates}
                className="h-7 rounded-md border border-teal-300 bg-teal-50 px-2.5 text-[11px] font-semibold text-teal-800 hover:bg-teal-100 disabled:opacity-50"
              >
                {backfillBusy ? "Backfilling…" : `Backfill Missing Dates (${metrics.missingDates})`}
              </button>
            )}
            <button
              type="button"
              onClick={onToggleEditMode}
              className={`h-7 rounded-md px-2.5 text-[11px] font-semibold transition-colors ${
                editMode
                  ? "bg-amber-600 text-white hover:bg-amber-700"
                  : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-100"
              }`}
            >
              {editMode ? "Done Editing" : "Edit"}
            </button>
          </div>
        )}
      </div>

      {/* Master Registry Table */}
      <div className="max-h-[calc(100vh-220px)] w-full max-w-full overflow-auto">
        <table className="w-full min-w-[1160px] border-collapse text-xs">
          <thead className="sticky top-0 z-20">
            <tr className="bg-[#1B365D] text-[10.5px] font-bold uppercase tracking-wider text-white">
              <th colSpan={3} className="border-b border-r border-slate-400/50 px-3 py-1.5 text-center">
                Entity Details {editMode && !readOnly ? "(Editing)" : ""}
              </th>
              <th colSpan={1} className="border-b border-r border-slate-400/50 px-3 py-1.5 text-center">
                Entity ID
              </th>
              <th colSpan={editMode && !readOnly && onDeleteEntity ? 2 : 1} className="border-b border-slate-400/50 px-3 py-1.5 text-center">
                Notes
              </th>
            </tr>
            <tr className="border-b-2 border-slate-800 bg-[#0F2442] text-[11px] font-semibold text-white">
              <th className="w-10 border-r border-slate-500/50 bg-[#0F2442] px-2 py-2 text-center">
                #
              </th>
              <th
                onClick={() => toggleSort("name")}
                className="sticky left-0 z-30 min-w-[265px] cursor-pointer select-none border-r border-slate-500/50 bg-[#0F2442] px-3 py-2 text-left hover:bg-[#173359]"
              >
                Auditable Entity Name<span className="text-teal-300">{sortIndicator("name")}</span>
                <br />
                <span className="text-[10px] font-normal text-slate-300">(Click to {editMode && !readOnly ? "rename" : "inspect"})</span>
              </th>
              <th
                onClick={() => toggleSort("discovery_date")}
                className="min-w-[136px] cursor-pointer select-none border-r border-slate-500/50 px-2.5 py-2 text-center hover:bg-[#173359]"
              >
                Discovery Date<span className="text-teal-300">{sortIndicator("discovery_date")}</span>
                <br />
                <span className="text-[10px] font-normal text-slate-300">(dd-mmm-yyyy)</span>
              </th>
              <th
                onClick={() => toggleSort("sunset_date")}
                className="min-w-[155px] cursor-pointer select-none border-r border-slate-400 px-2.5 py-2 text-center hover:bg-[#173359]"
              >
                Sunset / Decommission<span className="text-teal-300">{sortIndicator("sunset_date")}</span>
                <br />
                <span className="text-[10px] font-normal text-slate-300">(Blank While Active)</span>
              </th>
              <th
                onClick={() => toggleSort("seq")}
                className="min-w-[175px] cursor-pointer select-none border-r-2 border-slate-400 px-2.5 py-2 text-center hover:bg-[#173359]"
              >
                Entity ID<span className="text-teal-300">{sortIndicator("seq")}</span>
                <br />
                <span className="text-[10px] font-normal text-slate-300">(Auto — Immutable)</span>
              </th>
              <th
                onClick={() => toggleSort("remarks")}
                className="min-w-[280px] cursor-pointer select-none px-3 py-2 text-left hover:bg-[#173359]"
              >
                Remarks<span className="text-teal-300">{sortIndicator("remarks")}</span>
              </th>
              {editMode && !readOnly && onDeleteEntity && (
                <th className="w-20 border-l border-slate-500/50 px-2.5 py-2 text-center">
                  Delete
                </th>
              )}
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-200">
            {sortedRows.length === 0 ? (
              <tr>
                <td colSpan={5} className="px-4 py-12 text-center text-xs text-slate-500">
                  No auditable entities match the active filters.
                </td>
              </tr>
            ) : (
              sortedRows.map((row, rowIdx) => {
                const isBusy = busyId === row.entity_id;
                const status = row.lifecycle_status ?? (row.is_sunset ? "Sunset / Excluded" : "Active");
                const isSunset = status.startsWith("Sunset");
                const discoveryIso = row.entry_date || defaultDiscoveryIsoFromFy(row.discovery_fy);
                const isEditingName = editMode && editingNameId === row.entity_id;
                const isEditingRemark = editMode && editingRemarkId === row.entity_id;
                const remarkText = row.lifecycle_remarks || "";

                return (
                  <tr
                    key={row.entity_id}
                    id={`universe-row-${row.entity_id}`}
                    className={`group transition-colors ${
                      highlightId === row.entity_id
                        ? "bg-amber-100/70 ring-2 ring-inset ring-amber-500"
                        : isBusy
                          ? "opacity-60"
                          : "even:bg-slate-50/55 hover:bg-sky-50/40"
                    }`}
                  >
                    {/* Serial No. */}
                    <td className={`w-10 border-r border-amber-200/90 ${creamBg} px-2 py-2 text-center font-mono text-[11px] text-slate-400`}>
                      {rowIdx + 1}
                    </td>
                    {/* 1A: Entity Name */}
                    <td
                      onClick={() => {
                        if (editMode && !readOnly) {
                          setEditingNameId(row.entity_id);
                          setEditingName(row.entity_name);
                        } else {
                          onInspectEntity(row.entity_id);
                        }
                      }}
                      className={`sticky left-0 z-10 cursor-pointer border-r border-amber-200/90 ${creamBg} px-3 py-2 font-medium text-slate-900 shadow-[2px_0_4px_-2px_rgba(15,23,42,0.05)] hover:bg-[#FEF0C7]`}
                    >
                      {isEditingName ? (
                        <input
                          autoFocus
                          value={editingName}
                          onClick={(e) => e.stopPropagation()}
                          onChange={(e) => setEditingName(e.target.value)}
                          onBlur={() => saveName(row)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") saveName(row);
                            if (e.key === "Escape") setEditingNameId(null);
                          }}
                          className="h-7 w-full rounded border border-slate-500 bg-white px-2 text-xs font-medium"
                        />
                      ) : (
                        <span className={isSunset ? "line-through text-slate-500" : ""}>{row.entity_name}</span>
                      )}
                    </td>

                    {/* 1B: Discovery Date */}
                    <td className={`border-r border-amber-200/90 ${creamBg} px-2 py-1.5 text-center font-mono text-[11.5px] font-semibold text-blue-900 whitespace-nowrap`}>
                      {editMode && !readOnly ? (
                        <input
                          type="date"
                          aria-label={`Discovery date for ${row.entity_name}`}
                          value={discoveryIso}
                          onChange={(e) => onPatchRow(row, { entry_date: e.target.value })}
                          className="h-7 rounded border border-amber-400 bg-white px-1.5 font-mono text-[11px] text-slate-900"
                        />
                      ) : (
                        <span title={row.entry_date ? "Exact discovery date saved" : "Derived FY start date — enter exact date in Edit mode"}>
                          {formatDdMmmYyyy(discoveryIso)}
                          {!row.entry_date && <span className="ml-1 text-[10px] text-amber-600">*</span>}
                        </span>
                      )}
                    </td>

                    {/* 1C: Sunset Date */}
                    <td className={`border-r-2 border-slate-300 ${creamBg} px-2 py-1.5 text-center font-mono text-[11.5px] whitespace-nowrap`}>
                      {editMode && !readOnly ? (
                        <div className="flex items-center justify-center gap-1">
                          <input
                            type="date"
                            aria-label={`Sunset date for ${row.entity_name}`}
                            value={row.disable_date ?? ""}
                            onChange={(e) => {
                            const nextDate = e.target.value;
                            if (nextDate && row.entry_date && nextDate < row.entry_date) {
                              window.alert(`Sunset date (${nextDate}) cannot be earlier than Discovery date (${row.entry_date}).`);
                              return;
                            }
                            onPatchRow(row, { disable_date: nextDate });
                          }}
                            className="h-7 rounded border border-amber-400 bg-white px-1.5 font-mono text-[11px] text-slate-900"
                          />
                          {row.disable_date && (
                            <button
                              type="button"
                              title="Re-enable entity"
                              onClick={() => onPatchRow(row, { disable_date: "" })}
                              className="rounded border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 text-[11px] font-semibold text-emerald-700 hover:bg-emerald-100"
                            >
                              ×
                            </button>
                          )}
                        </div>
                      ) : row.disable_date ? (
                        <span className="font-semibold text-rose-700">{formatDdMmmYyyy(row.disable_date)}</span>
                      ) : null}
                    </td>

                    {/* 2A: Immutable Entity ID with one-click copy */}
                    <td className="border-r-2 border-slate-300 bg-slate-50/80 px-2.5 py-2 text-center font-mono text-[11.5px] font-bold text-slate-900 whitespace-nowrap group-even:bg-slate-100/70">
                      <button
                        type="button"
                        onClick={(e) => {
                          e.stopPropagation();
                          copyEntityId(row.entity_id);
                        }}
                        title="Click to copy Entity ID"
                        className="inline-flex items-center gap-1.5 rounded px-1 py-0.5 transition-colors hover:bg-slate-200/70"
                      >
                        <span>{row.entity_id}</span>
                        {copiedId === row.entity_id ? (
                          <span className="text-[10px] font-semibold text-emerald-700">✓</span>
                        ) : (
                          <svg
                            className="h-3 w-3 text-slate-400 opacity-0 transition-opacity group-hover:opacity-100"
                            fill="none"
                            viewBox="0 0 24 24"
                            stroke="currentColor"
                            strokeWidth={2}
                          >
                            <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
                            <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
                          </svg>
                        )}
                      </button>
                    </td>

                    {/* 3A: Remarks */}
                    <td
                      onClick={() => {
                        if (editMode && !readOnly) {
                          setEditingRemarkId(row.entity_id);
                          setEditingRemark(remarkText);
                        }
                      }}
                      className={`px-3 py-1.5 text-[11px] ${
                        editMode && !readOnly ? "cursor-pointer hover:bg-amber-50/50" : ""
                      }`}
                    >
                      {isEditingRemark ? (
                        <input
                          autoFocus
                          value={editingRemark}
                          onChange={(e) => setEditingRemark(e.target.value)}
                          onBlur={() => saveRemark(row)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter") saveRemark(row);
                            if (e.key === "Escape") setEditingRemarkId(null);
                          }}
                          placeholder="Add lifecycle or migration remarks…"
                          className="h-7 w-full rounded border border-slate-400 bg-white px-2 text-xs text-slate-900"
                        />
                      ) : remarkText ? (
                        <span className="text-slate-700">{remarkText}</span>
                      ) : editMode && !readOnly ? (
                        <span className="italic text-slate-400">Click to add remark…</span>
                      ) : null}
                    </td>
                    {editMode && !readOnly && onDeleteEntity && (
                      <td className="border-l border-slate-200 px-2 py-1.5 text-center">
                        <button
                          type="button"
                          disabled={isBusy}
                          onClick={() => onDeleteEntity(row)}
                          className="rounded-md border border-rose-200 bg-rose-50 px-2 py-1 text-[11px] font-semibold text-rose-700 hover:bg-rose-100 disabled:opacity-50"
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

      {/* Subtle Footer Legend & Keyboard Shortcuts */}
      <div className="flex flex-wrap items-center justify-end gap-2 rounded-b-xl border-t border-slate-200 bg-[#F8FAFC] px-4 py-1.5 text-[11px] text-slate-500">
        <span className="flex flex-wrap items-center gap-2">
          <span>Click column headers to sort</span>
          <span className="text-slate-300">·</span>
          <span>
            <kbd className="rounded border border-slate-300 bg-white px-1 py-0.5 font-mono text-[10px] font-semibold text-slate-700">/</kbd> Search
          </span>
          <span>
            <kbd className="rounded border border-slate-300 bg-white px-1 py-0.5 font-mono text-[10px] font-semibold text-slate-700">E</kbd> Edit mode
          </span>
        </span>
      </div>
    </div>
  );
}
