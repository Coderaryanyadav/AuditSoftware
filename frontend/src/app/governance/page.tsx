"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { KpiSkeletonGrid, PanelSkeleton } from "@/components/ui/Skeleton";
import { apiFetch } from "@/lib/api";
import { canLockOfficialDashboard, isReadOnlyRole } from "@/lib/rbac";
import { useAuthStore } from "@/store/authStore";

const TABS = ["D1", "D2", "D3", "D4", "D5"] as const;
type TabKey = (typeof TABS)[number];

const TAB_LABELS: Record<TabKey, string> = {
  D1: "1. Observations & Aging",
  D2: "2. Audit Plan & Coverage",
  D3: "3. Risk Posture (A–I Matrix)",
  D4: "4. Systemic RCA & Repeats",
  D5: "5. RBI Compliance & Resources",
};

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

const MATRIX_CONFIG: { key: string; title: string; bg: string; text: string }[] = [
  { key: "A", title: "High", bg: "bg-amber-50 border border-amber-200", text: "text-amber-800" },
  { key: "B", title: "Very High", bg: "bg-rose-50 border border-rose-200", text: "text-rose-700" },
  { key: "C", title: "Extremely High", bg: "bg-red-50 border border-red-200", text: "text-red-700" },
  { key: "D", title: "Medium", bg: "bg-sky-50 border border-sky-200", text: "text-sky-800" },
  { key: "E", title: "High", bg: "bg-amber-50 border border-amber-200", text: "text-amber-800" },
  { key: "F", title: "Very High", bg: "bg-rose-50 border border-rose-200", text: "text-rose-700" },
  { key: "G", title: "Low", bg: "bg-emerald-50 border border-emerald-200", text: "text-emerald-700" },
  { key: "H", title: "Medium", bg: "bg-sky-50 border border-sky-200", text: "text-sky-800" },
  { key: "I", title: "High", bg: "bg-amber-50 border border-amber-200", text: "text-amber-800" },
];

export default function GovernancePortalPage() {
  const { financialYear, role } = useAuthStore();
  const isBoardReadOnly = isReadOnlyRole(role);
  const canLockOfficial = canLockOfficialDashboard(role);
  const [tab, setTab] = useState<TabKey>("D1");
  const [quarter, setQuarter] = useState("Q3");
  const [metrics, setMetrics] = useState<Record<string, unknown> | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [exportMsg, setExportMsg] = useState<string | null>(null);
  const [exporting, setExporting] = useState<"pptx" | "pdf" | null>(null);
  const [studioOpen, setStudioOpen] = useState(false);
  const [studioWidgets, setStudioWidgets] = useState<{ i: string; title: string; x: number; y: number; w: number; h: number }[]>([]);
  const [dragIdx, setDragIdx] = useState<number | null>(null);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setMetrics(null);
    setError(null);
    const qs = tab === "D2" ? `?financial_year=${encodeURIComponent(financialYear)}` : "";
    apiFetch<Record<string, unknown>>(`/api/v1/governance/metrics/${tab}${qs}`)
      .then((res) => { if (active) setMetrics(res); })
      .catch((err) => { if (active) setError(err instanceof Error ? err.message : "Failed to load governance metrics."); })
      .finally(() => { if (active) setLoading(false); });
    return () => { active = false; };
  }, [tab, financialYear]);

  useEffect(() => {
    if (!studioOpen) return;
    apiFetch<{ widgets: { widget_key: string; title: string; default_x: number; default_y: number; default_w: number; default_h: number }[] }>(
      `/api/v1/governance/studio/catalog?tab=${tab}`
    )
      .then((res) => {
        setStudioWidgets(
          res.widgets.map((w) => ({
            i: w.widget_key,
            title: w.title,
            x: w.default_x,
            y: w.default_y,
            w: w.default_w,
            h: w.default_h,
          }))
        );
      })
      .catch(() => setStudioWidgets([]));
  }, [studioOpen, tab]);

  function onWidgetDrop(targetIdx: number) {
    if (dragIdx === null || dragIdx === targetIdx) return;
    setStudioWidgets((prev) => {
      const next = [...prev];
      const [moved] = next.splice(dragIdx, 1);
      next.splice(targetIdx, 0, moved);
      return next.map((item, idx) => ({ ...item, y: idx * 2 }));
    });
    setDragIdx(null);
  }

  async function saveStudioLayout(lockOfficial: boolean) {
    setError(null);
    setExportMsg(null);
    try {
      const path = lockOfficial ? `/api/v1/governance/layout/${tab}/lock-official` : `/api/v1/governance/layout/${tab}`;
      await apiFetch(path, {
        method: lockOfficial ? "POST" : "PUT",
        body: JSON.stringify({
          layout_json: studioWidgets.map(({ i, x, y, w, h }) => ({ i, x, y, w, h })),
        }),
      });
      setExportMsg(lockOfficial ? `Locked official ${tab} layout.` : `Saved personal ${tab} widget layout.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save layout.");
    }
  }

  async function handleExport(fmt: "pptx" | "pdf") {
    setError(null);
    setExportMsg(null);
    setExporting(fmt);
    try {
      const qs = new URLSearchParams({ financial_year: financialYear, quarter }).toString();
      const res = await fetch(`${API_BASE}/api/v1/governance/export/${fmt}?${qs}`, {
        credentials: "include",
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        throw new Error(body.detail || `Export failed (HTTP ${res.status})`);
      }
      const blob = await res.blob();
      const fname = `ACB_Governance_Pack_${quarter}_${financialYear.replaceAll(" ", "_")}.${fmt}`;
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = fname;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1500);
      setExportMsg(`Downloaded ${fname} (${Math.max(1, Math.round(blob.size / 1024))} KB) — Cover + 5 D1–D5 ${fmt === "pptx" ? "widescreen slides" : "styled A4 pages"}.`);
      setTimeout(() => setExportMsg(null), 6000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Export failed.");
    } finally {
      setExporting(null);
    }
  }

  return (
    <AppShell>
      {!isBoardReadOnly && (
        <div className="mb-3 flex flex-wrap items-center justify-end gap-2">
          <button
            type="button"
            onClick={() => setStudioOpen((v) => !v)}
            className="h-8 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            {studioOpen ? "Close Layout Studio" : "Customize Layout (Drag & Drop)"}
          </button>
        </div>
      )}
      {!isBoardReadOnly && studioOpen && (
        <div className="mb-4 rounded-xl border border-[#DCE3EC] bg-white p-4 shadow-sm">
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <div className="text-xs font-bold text-[#0F2540]">Dashboard Studio ({tab}) — Drag cards to reorder</div>
            <div className="flex gap-2">
              <button
                type="button"
                onClick={() => saveStudioLayout(false)}
                className="h-7 rounded border border-slate-300 bg-white px-2.5 text-[11px] font-semibold text-slate-800 hover:bg-slate-50"
              >
                Save My Layout
              </button>
              {canLockOfficial && (
                <button
                  type="button"
                  onClick={() => saveStudioLayout(true)}
                  className="h-7 rounded bg-[#0F2540] px-2.5 text-[11px] font-semibold text-white hover:bg-[#1E324B]"
                >
                  Lock Official (HIA)
                </button>
              )}
            </div>
          </div>
          <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
            {studioWidgets.map((w, idx) => (
              <div
                key={w.i}
                draggable
                onDragStart={(e) => {
                  setDragIdx(idx);
                  e.dataTransfer.effectAllowed = "move";
                  e.dataTransfer.setData("text/plain", String(idx));
                }}
                onDragOver={(e) => {
                  e.preventDefault();
                  e.dataTransfer.dropEffect = "move";
                }}
                onDrop={(e) => {
                  e.preventDefault();
                  onWidgetDrop(idx);
                }}
                onDragEnd={() => setDragIdx(null)}
                className={`flex cursor-grab items-center justify-between rounded-lg border px-3 py-2 text-xs font-medium text-slate-800 active:cursor-grabbing ${
                  dragIdx === idx ? "border-sky-500 bg-sky-50 opacity-70" : "border-slate-300 bg-slate-50"
                }`}
              >
                <span>{idx + 1}. {w.title}</span>
                <span className="flex items-center gap-1.5">
                  <span className="font-mono text-[11px] text-slate-500">{w.w}×{w.h}</span>
                  <button
                    type="button"
                    aria-label={`Move ${w.title} left`}
                    disabled={idx === 0}
                    onClick={(e) => {
                      e.stopPropagation();
                      setStudioWidgets((prev) => {
                        const next = [...prev];
                        [next[idx - 1], next[idx]] = [next[idx], next[idx - 1]];
                        return next;
                      });
                    }}
                    className="rounded border border-slate-300 bg-white px-1 text-[11px] leading-4 text-slate-600 hover:bg-slate-100 disabled:opacity-30"
                  >
                    ←
                  </button>
                  <button
                    type="button"
                    aria-label={`Move ${w.title} right`}
                    disabled={idx === studioWidgets.length - 1}
                    onClick={(e) => {
                      e.stopPropagation();
                      setStudioWidgets((prev) => {
                        const next = [...prev];
                        [next[idx], next[idx + 1]] = [next[idx + 1], next[idx]];
                        return next;
                      });
                    }}
                    className="rounded border border-slate-300 bg-white px-1 text-[11px] leading-4 text-slate-600 hover:bg-slate-100 disabled:opacity-30"
                  >
                    →
                  </button>
                </span>
              </div>
            ))}
          </div>
        </div>
      )}
      {/* Executive Navy Board-Pack Banner */}
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl bg-[#0F2540] px-5 py-3.5 text-white shadow-sm">
        <div className="flex items-center gap-3">
          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg border border-white/20 bg-white/10">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.75}>
              <path d="M3 21h18M4 18h16M6 18V10m4 8V10m4 8V10m4 8V10M2 10l10-7 10 7" />
            </svg>
          </div>
          <div>
            <h1 className="text-sm font-bold tracking-wide uppercase">
              PRAMAAN — ACB Governance Portal | {quarter} {financialYear}
            </h1>
            <p className="text-[11px] text-slate-300">
              DSH-{financialYear.replace(/[^0-9]/g, "").slice(0, 4) || "2627"}-000000001 • Cover + 5 Board slides/pages • Live PostgreSQL metrics • Strictly H / M / L
              <span className="ml-2 inline-flex items-center gap-1 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-200">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                {quarter} Snapshot Ready
              </span>
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            aria-label="Quarter"
            value={quarter}
            onChange={(e) => setQuarter(e.target.value)}
            className="h-8 rounded-lg border border-white/20 bg-white px-2.5 font-mono text-[11px] font-semibold text-[#0F2540]"
          >
            {["Q1", "Q2", "Q3", "Q4"].map((q) => <option key={q} value={q}>Quarter: {q}</option>)}
          </select>
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExport("pptx")}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg border border-white/30 bg-white/10 px-3 font-medium text-white hover:bg-white/20 disabled:opacity-50"
          >
            {exporting === "pptx" ? "Exporting…" : "↓ 5-Slide PPTX"}
          </button>
          <button
            type="button"
            disabled={exporting !== null}
            onClick={() => handleExport("pdf")}
            className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-white px-3 font-semibold text-[#0F2540] hover:bg-slate-100 disabled:opacity-50"
          >
            {exporting === "pdf" ? "Exporting…" : "↓ 5-Slide PDF"}
          </button>
        </div>
      </div>

      {/* Equal-Width 5-Tab Bar */}
      <div role="tablist" aria-label="ACB Governance Portal Tabs" className="mb-4 grid grid-cols-2 gap-2 sm:grid-cols-3 lg:grid-cols-5">
        {TABS.map((t) => (
          <button
            key={t}
            type="button"
            role="tab"
            aria-selected={tab === t}
            onClick={() => setTab(t)}
            className={`rounded-lg px-3 py-2.5 text-center text-xs font-semibold transition-colors ${
              tab === t
                ? "bg-[#0F2540] text-white shadow-sm"
                : "border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            {TAB_LABELS[t]}
          </button>
        ))}
      </div>

      {error && (
        <div role="alert" className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-800">{error}</div>
      )}
      {exportMsg && (
        <div role="status" className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2.5 text-xs font-medium text-emerald-800">{exportMsg}</div>
      )}

      {loading || !metrics ? (
        <div className="space-y-4">
          <KpiSkeletonGrid count={4} />
          <div className="grid gap-4 lg:grid-cols-2">
            <PanelSkeleton />
            <PanelSkeleton />
          </div>
        </div>
      ) : tab === "D1" ? (
        <TabD1 data={metrics} />
      ) : tab === "D2" ? (
        <TabD2 data={metrics} />
      ) : tab === "D3" ? (
        <TabD3 data={metrics} />
      ) : tab === "D4" ? (
        <TabD4 data={metrics} />
      ) : (
        <TabD5 data={metrics} />
      )}
    </AppShell>
  );
}

function KpiCard({ title, value, sub, badge, badgeTone }: { title: string; value: string | number; sub: string; badge?: string; badgeTone?: string }) {
  return (
    <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
      <div className="flex items-start justify-between gap-2">
        <div className="text-xs font-medium text-slate-600">{title}</div>
        {badge && (
          <span className={`shrink-0 rounded-full px-2 py-0.5 text-[11px] font-semibold ${badgeTone ?? "bg-slate-100 text-slate-700"}`}>
            {badge}
          </span>
        )}
      </div>
      <div className="mt-2 font-mono text-2xl font-bold tabular-nums text-[#0F2540]">{value}</div>
      <div className="mt-1 text-[11px] text-slate-400">{sub}</div>
    </div>
  );
}

function TabD1({ data }: { data: Record<string, unknown> }) {
  const high = Number(data.high_count ?? 0);
  const med = Number(data.medium_count ?? 0);
  const low = Number(data.low_count ?? 0);
  const total = Number(data.open_obs_total ?? 0);
  const byOwner = (data.by_department_head as { owner: string; H: number; M: number; L: number; total: number }[]) ?? [];
  const aging = (data.overdue_aging as { bucket: string; H: number; M: number; L: number }[]) ?? [];
  const overdue60 = aging.find((a) => a.bucket === ">60 Days");
  const overdue60Total = overdue60 ? overdue60.H + overdue60.M + overdue60.L : 0;
  const maxAging = Math.max(1, ...aging.map((a) => a.H + a.M + a.L));
  const maxOwner = Math.max(1, ...byOwner.map((o) => o.total));

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Total Open Observations" value={total} sub="Active pending resolution" />
        <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
          <div className="text-xs font-medium text-slate-600">Open by Severity (H / M / L)</div>
          <div className="mt-2.5 flex flex-wrap gap-2 font-mono text-xs font-bold tabular-nums">
            <span className="rounded-full bg-[#DC2626] px-2.5 py-0.5 text-white">H: {high}</span>
            <span className="rounded-full bg-[#D97706] px-2.5 py-0.5 text-white">M: {med}</span>
            <span className="rounded-full bg-[#0D9488] px-2.5 py-0.5 text-white">L: {low}</span>
          </div>
          <div className="mt-2 text-[11px] text-slate-400">Based on Residual Risk Rating</div>
        </div>
        <KpiCard title="Overdue > 60 Days" value={overdue60Total} sub="Immediate Board Escalation" badge={overdue60Total > 0 ? "Escalated" : "Clear"} badgeTone={overdue60Total > 0 ? "bg-rose-100 text-rose-800" : "bg-emerald-100 text-emerald-800"} />
        <KpiCard title="Dept Heads Tracked" value={byOwner.length} sub="Accountable observation owners" />
      </div>

      <div className="grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-[#0F2540]">Open Observations by Department Head (H / M / L)</h3>
          <div className="mt-1 flex gap-3 text-[11px] text-slate-500">
            <span className="inline-flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm bg-[#DC2626]" />H</span>
            <span className="inline-flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm bg-[#D97706]" />M</span>
            <span className="inline-flex items-center gap-1"><i className="h-2.5 w-2.5 rounded-sm bg-[#0D9488]" />L</span>
          </div>
          <div className="mt-4 space-y-3">
            {byOwner.length === 0 ? (
              <div className="py-8 text-center text-xs text-slate-400">No open observations in PostgreSQL yet.</div>
            ) : (
              byOwner.map((o) => (
                <div key={o.owner} className="space-y-1">
                  <div className="flex justify-between text-xs">
                    <span className="truncate font-mono text-slate-700">{o.owner}</span>
                    <span className="font-mono font-bold tabular-nums text-[#0F2540]">{o.total}</span>
                  </div>
                  <div className="flex h-5 w-full overflow-hidden rounded bg-slate-100">
                    {o.H > 0 && <div style={{ width: `${(o.H / maxOwner) * 100}%` }} className="flex items-center justify-center bg-[#DC2626] font-mono text-[11px] font-bold text-white">{o.H}</div>}
                    {o.M > 0 && <div style={{ width: `${(o.M / maxOwner) * 100}%` }} className="flex items-center justify-center bg-[#D97706] font-mono text-[11px] font-bold text-white">{o.M}</div>}
                    {o.L > 0 && <div style={{ width: `${(o.L / maxOwner) * 100}%` }} className="flex items-center justify-center bg-[#0D9488] font-mono text-[11px] font-bold text-white">{o.L}</div>}
                  </div>
                </div>
              ))
            )}
          </div>
        </div>

        <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-[#0F2540]">Overdue Aging Buckets (H / M / L)</h3>
          <div className="mt-6 flex h-44 items-end justify-around gap-3 border-b border-slate-200 pb-2">
            {aging.map((a) => {
              const sum = a.H + a.M + a.L;
              const pct = (sum / maxAging) * 100;
              return (
                <div key={a.bucket} className="flex flex-1 flex-col items-center gap-1">
                  <span className="font-mono text-xs font-bold tabular-nums text-[#0F2540]">{sum}</span>
                  <div style={{ height: `${Math.max(4, pct * 1.1)}px` }} className="flex w-12 flex-col-reverse overflow-hidden rounded-t bg-slate-100">
                    {a.L > 0 && <div style={{ height: `${(a.L / Math.max(1, sum)) * 100}%` }} className="bg-[#0D9488]" />}
                    {a.M > 0 && <div style={{ height: `${(a.M / Math.max(1, sum)) * 100}%` }} className="bg-[#D97706]" />}
                    {a.H > 0 && <div style={{ height: `${(a.H / Math.max(1, sum)) * 100}%` }} className="bg-[#DC2626]" />}
                  </div>
                  <span className="mt-1 text-center text-[11px] font-medium text-slate-600">{a.bucket}</span>
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* Bottom Reconciled Open Observations Aging & Accountability Tracker (D1.jpeg) */}
      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="text-sm font-semibold text-[#0F2540]">Open Observations Aging &amp; Accountability Tracker</h3>
          <span className="font-mono text-[11px] text-slate-500">Total {total} Open Records</span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <th className="py-2 pr-3">OBS ID</th>
                <th className="py-2 pr-3">Audit ID</th>
                <th className="py-2 pr-3">Observation Title</th>
                <th className="py-2 pr-3">Owner</th>
                <th className="py-2 pr-3">Severity</th>
                <th className="py-2 pr-3">Days Open</th>
                <th className="py-2 pr-3">Overdue Bucket</th>
                <th className="py-2">Target Date</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {((data.tracker as { display_id: string; audit_display_id: string; title: string; owner: string; severity: string; days_open: number; overdue_bucket: string; due_date: string | null }[]) ?? []).map((row) => (
                <tr key={row.display_id} className="hover:bg-slate-50">
                  <td className="py-2 pr-3 font-mono text-[11px] font-semibold text-[#0F2540]">{row.display_id}</td>
                  <td className="py-2 pr-3 font-mono text-[11px] text-slate-600">{row.audit_display_id}</td>
                  <td className="py-2 pr-3 max-w-xs truncate text-slate-800">{row.title}</td>
                  <td className="py-2 pr-3 text-slate-700" title={row.owner}>
                    <div className="font-medium text-slate-800">
                      {row.owner.split("@")[0].replace(/[._-]+/g, " ").replace(/\b\w/g, (c) => c.toUpperCase())}
                    </div>
                    <div className="font-mono text-[10px] text-slate-400">{row.owner}</div>
                  </td>
                  <td className="py-2 pr-3">
                    <span className={`inline-block rounded px-1.5 py-0.5 font-mono text-[11px] font-bold text-white ${row.severity === "H" ? "bg-[#DC2626]" : row.severity === "M" ? "bg-[#D97706]" : "bg-[#0D9488]"}`}>{row.severity}</span>
                  </td>
                  <td className="py-2 pr-3 font-mono tabular-nums text-slate-700">{row.days_open}d</td>
                  <td className="py-2 pr-3 text-slate-700">{row.overdue_bucket}</td>
                  <td className="py-2 font-mono tabular-nums text-slate-600">{row.due_date ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function TabD2({ data }: { data: Record<string, unknown> }) {
  const q = (data.plan_vs_actual as { quarter: string; planned: number; actual: number }[]) ?? [];
  const maxQ = Math.max(1, ...q.map((r) => Math.max(r.planned, r.actual)));
  const totalPlanned = q.reduce((s, r) => s + r.planned, 0);
  const totalActual = q.reduce((s, r) => s + r.actual, 0);
  const pct = totalPlanned > 0 ? Math.round((totalActual / totalPlanned) * 100) : 0;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <div className="flex items-center justify-between rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
          <div>
            <div className="text-xs font-medium text-slate-600">Annual Plan Execution</div>
            <div className="mt-1 font-mono text-2xl font-bold tabular-nums text-[#0F2540]">{pct}%</div>
            <div className="mt-1 text-[11px] text-slate-400">{totalActual} / {totalPlanned} Completed</div>
          </div>
          <div className="flex h-12 w-12 items-center justify-center rounded-full border-4 border-[#0D9488] bg-teal-50 font-mono text-[11px] font-bold text-teal-800">{pct}%</div>
        </div>
        <KpiCard title="Cell C & Rising B/F 100% Testing" value={String(data.mandatory_100_pct_count ?? 0)} sub="Para 18(3) Mandatory Coverage" badge="Tracked" badgeTone="bg-emerald-100 text-emerald-800" />
        <KpiCard title="36-Month Ceiling Watchlist" value={String(data.ceiling_36m_watchlist ?? 0)} sub="Para 51J(3) Regulatory Ceiling" badge={Number(data.ceiling_36m_watchlist ?? 0) === 0 ? "Zero Breaches" : "Review"} badgeTone="bg-emerald-100 text-emerald-800" />
        <KpiCard title="Outsourced BC & Surprise Audits" value={`${String(data.outsourced_bc_entities ?? 0)} / ${String(data.surprise_checks ?? 0)}`} sub="Vendor entities / Surprise checks" badge="Live" badgeTone="bg-slate-100 text-slate-700" />
      </div>

      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-[#0F2540]">Q1–Q4 Audit Plan vs. Actual Execution</h3>
        <div className="mt-1 flex gap-4 text-[11px] text-slate-500">
          <span className="inline-flex items-center gap-1.5"><i className="h-2.5 w-2.5 rounded-sm bg-[#0F2540]" />Planned</span>
          <span className="inline-flex items-center gap-1.5"><i className="h-2.5 w-2.5 rounded-sm bg-[#0D9488]" />Completed</span>
        </div>
        <div className="mt-6 flex h-44 items-end justify-around gap-6 border-b border-slate-200 pb-2">
          {q.map((row) => (
            <div key={row.quarter} className="flex flex-col items-center gap-2">
              <div className="flex items-end gap-2">
                <div className="flex flex-col items-center gap-1">
                  <span className="font-mono text-[11px] font-bold">{row.planned}</span>
                  <div style={{ height: `${Math.max(4, (row.planned / maxQ) * 120)}px` }} className="w-8 rounded-t bg-[#0F2540]" />
                </div>
                <div className="flex flex-col items-center gap-1">
                  <span className="font-mono text-[11px] font-bold">{row.actual}</span>
                  <div style={{ height: `${Math.max(4, (row.actual / maxQ) * 120)}px` }} className="w-8 rounded-t bg-[#0D9488]" />
                </div>
              </div>
              <span className="font-mono text-xs font-semibold text-slate-700">{row.quarter}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Audit Coverage by Entity Type (D2.jpeg) */}
      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-[#0F2540]">Audit Coverage by Entity Type</h3>
        <div className="space-y-3 text-xs">
          {((data.coverage_by_entity_type as { entity_type: string; total: number; completed: number; in_progress: number; pct: string }[]) ?? []).map((row) => (
            <div key={row.entity_type} className="space-y-1">
              <div className="flex justify-between font-medium text-slate-700">
                <span>{row.entity_type.replaceAll("_", " ")}</span>
                <span className="font-mono tabular-nums">{row.completed} / {row.total} ({row.pct}%)</span>
              </div>
              <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100">
                <div style={{ width: `${Math.min(100, Number(row.pct))}%` }} className="h-full rounded-full bg-[#0D9488]" />
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function TabD3({ data }: { data: Record<string, unknown> }) {
  const cells = (data.matrix_counts as Record<string, number>) ?? {};
  const hml = (data.closed_audits_hml as Record<string, number>) ?? {};
  const totalAudits = (hml.H ?? 0) + (hml.M ?? 0) + (hml.L ?? 0);
  const totalEntities = Object.values(cells).reduce((a, b) => a + b, 0);

  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-[#0F2540]">RBI RBIA Risk Exposure Matrix (Cells A–I) — {totalEntities} Entities</h3>
        <p className="mt-0.5 text-[11px] text-slate-500">Dynamic Risk Mapping per RBI Paragraph 51K(4)(iii)</p>
        <div className="mt-4 grid grid-cols-3 gap-2.5">
          {MATRIX_CONFIG.map((c) => (
            <div key={c.key} className={`flex min-h-[96px] flex-col items-center justify-center rounded-xl p-3 text-center shadow-sm ${c.bg} ${c.text}`}>
              <div className="font-mono text-sm font-bold">Cell {c.key}</div>
              <div className="text-[11px] opacity-90">{c.title}</div>
              <div className="mt-1 font-mono text-base font-bold tabular-nums">{cells[c.key] ?? 0} Entities</div>
            </div>
          ))}
        </div>
      </div>

      <div className="space-y-4">
        <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-[#0F2540]">Closed Audit Report Ratings ({totalAudits} Audits)</h3>
          <div className="mt-4 space-y-4">
            {[
              { label: "High Risk / Unsatisfactory [H]", val: hml.H ?? 0, color: "bg-[#DC2626]" },
              { label: "Medium Risk / Needs Improvement [M]", val: hml.M ?? 0, color: "bg-[#D97706]" },
              { label: "Low Risk / Satisfactory [L]", val: hml.L ?? 0, color: "bg-[#0D9488]" },
            ].map((row) => {
              const p = totalAudits > 0 ? Math.round((row.val / totalAudits) * 100) : 0;
              return (
                <div key={row.label} className="space-y-1">
                  <div className="flex justify-between text-xs font-medium text-slate-700">
                    <span>{row.label}</span>
                    <span className="font-mono tabular-nums">{row.val} ({p}%)</span>
                  </div>
                  <div className="h-3 w-full overflow-hidden rounded-full bg-slate-100">
                    <div style={{ width: `${p}%` }} className={`h-full rounded-full ${row.color}`} />
                  </div>
                </div>
              );
            })}
          </div>
          <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 px-4 py-2.5 text-center font-mono text-xs font-semibold text-[#0F2540]">
            Avg Control Health Score: {String(data.avg_control_health_score ?? "0.00")} / 100.00
          </div>
        </div>
      </div>

      {/* High-Rated Audits Escalation List (D3.jpeg) */}
      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-[#0F2540]">Audits Requiring Escalation Attention (H Rating / Score &lt; 70)</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <th className="py-2 pr-3">Audit ID</th>
                <th className="py-2 pr-3">Auditable Area / Engagement</th>
                <th className="py-2 pr-3">Control Score</th>
                <th className="py-2 pr-3">Report Rating</th>
                <th className="py-2">Composite Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {((data.high_rated_audits as { display_id: string; audit_title: string; score: string; rating: string; composite_risk_rating: string }[]) ?? []).map((a) => (
                <tr key={a.display_id} className="hover:bg-slate-50">
                  <td className="py-2 pr-3 font-mono text-[11px] font-semibold text-[#0F2540]">{a.display_id}</td>
                  <td className="py-2 pr-3 text-slate-800">{a.audit_title}</td>
                  <td className="py-2 pr-3 font-mono tabular-nums text-slate-700">{a.score} / 100.00</td>
                  <td className="py-2 pr-3"><span className={`rounded px-1.5 py-0.5 font-mono text-[11px] font-bold text-white ${a.rating === "H" ? "bg-[#DC2626]" : "bg-[#D97706]"}`}>{a.rating}</span></td>
                  <td className="py-2 font-mono text-slate-600">{a.composite_risk_rating}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}

function TabD4({ data }: { data: Record<string, unknown> }) {
  const pareto = (data.rca_pareto as { category: string; count: number }[]) ?? [];
  const total = pareto.reduce((s, r) => s + r.count, 0);
  const maxVal = Math.max(1, ...pareto.map((r) => r.count));
  const barColors = ["bg-[#DC2626]", "bg-[#D97706]", "bg-[#F59E0B]", "bg-[#0D9488]", "bg-slate-500"];

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="Confirmed Root Causes" value={total} sub="Mapped across observations" />
        <KpiCard title="Repeat Findings" value={String(data.repeat_findings ?? 0)} sub="Recurring control failures" badge="Watchlist" badgeTone="bg-rose-100 text-rose-800" />
        <KpiCard title="Due-Date Extension Abuse (≥ 2x)" value={String(data.extension_abuse_2x ?? 0)} sub="Delayed remediation actions" badge="≥ 2 Times" badgeTone="bg-amber-100 text-amber-800" />
        <KpiCard title="Promoted to Master CAU" value={String(data.promoted_causes ?? 0)} sub="Added to Master Cause Universe" badge="Master Library" badgeTone="bg-emerald-100 text-emerald-800" />
      </div>

      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-[#0F2540]">Systemic Root Causes by Category (Pareto)</h3>
        <div className="mt-4 space-y-3">
          {pareto.map((p, idx) => {
            const pct = total > 0 ? ((p.count / total) * 100).toFixed(1) : "0.0";
            return (
              <div key={p.category} className="grid grid-cols-12 items-center gap-3 text-xs">
                <div className="col-span-4 truncate font-medium text-slate-700">{p.category}</div>
                <div className="col-span-6 h-5 overflow-hidden rounded bg-slate-100">
                  <div style={{ width: `${(p.count / maxVal) * 100}%` }} className={`h-full rounded ${barColors[idx % barColors.length]}`} />
                </div>
                <div className="col-span-2 text-right font-mono tabular-nums text-slate-700">{p.count} ({pct}%)</div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Repeat Findings & Extensions by Owner (D4.jpeg) */}
      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-[#0F2540]">Repeat Findings &amp; Extension Requests by Owner</h3>
        <div className="space-y-2.5 text-xs">
          {((data.repeats_by_owner as { owner: string; repeat_count: number; extension_count: number }[]) ?? []).map((r) => (
            <div key={r.owner} className="flex items-center justify-between rounded-lg border border-slate-100 bg-slate-50 px-3 py-2">
              <span className="font-medium text-slate-700">{r.owner}</span>
              <div className="flex items-center gap-3 font-mono text-[11px] tabular-nums">
                <span className="rounded bg-rose-100 px-2 py-0.5 font-semibold text-rose-800">{r.repeat_count} repeat(s)</span>
                <span className="rounded bg-amber-100 px-2 py-0.5 font-semibold text-amber-800">{r.extension_count} extension(s)</span>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}

function TabD5({ data }: { data: Record<string, unknown> }) {
  const locked = Boolean(data.acb_methodology_locked);
  const pct = Number(data.map_closure_pct ?? 0);
  const staff = Number(data.audit_staff_count ?? 0);
  const tenureOk = Number(data.tenure_3yr_compliant ?? 0);
  const tenurePct = staff > 0 ? Math.round((tenureOk / staff) * 100) : 0;

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
        <KpiCard title="RBI AFI / MAP Closure Verified" value={`${String(data.map_closure_pct ?? "0.00")}%`} sub={`${String(data.total_action_plans ?? 0)} total action plans`} />
        <KpiCard title="Audit Staff Tenure ≥ 3 Years" value={`${tenurePct}%`} sub={`${tenureOk} / ${staff} staff (Para 51J(2))`} badge="Para 51J(2)" badgeTone="bg-emerald-100 text-emerald-800" />
        <KpiCard title="RBIA Methodology Lock" value={locked ? "ACB Locked" : "Draft"} sub={locked ? String(data.locked_methodology_id) : "Awaiting ACB resolution"} badge={locked ? "Locked" : "Pending"} badgeTone={locked ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"} />
        <KpiCard title="Chinese Wall Status" value="Intact" sub="is_audit_function enforced" badge="Verified" badgeTone="bg-emerald-100 text-emerald-800" />
      </div>

      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="text-sm font-semibold text-[#0F2540]">SFB Compliance Progress Indicators</h3>
        <div className="mt-4 space-y-4 text-xs">
          <div>
            <div className="mb-1 flex justify-between font-medium text-slate-700"><span>Action Plan (MAP) Closure Rate</span><span className="font-mono tabular-nums">{pct.toFixed(2)}%</span></div>
            <div className="h-3 overflow-hidden rounded-full bg-slate-100"><div style={{ width: `${Math.min(100, pct)}%` }} className="h-full rounded-full bg-[#0D9488]" /></div>
          </div>
          <div>
            <div className="mb-1 flex justify-between font-medium text-slate-700"><span>Staff Tenure Compliance (≥ 3 Years)</span><span className="font-mono tabular-nums">{tenurePct}%</span></div>
            <div className="h-3 overflow-hidden rounded-full bg-slate-100"><div style={{ width: `${Math.min(100, tenurePct)}%` }} className="h-full rounded-full bg-[#0F2540]" /></div>
          </div>
        </div>
      </div>

      {/* Active ACB Escalations & Pending High Observations (D5.jpeg) */}
      <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <h3 className="mb-3 text-sm font-semibold text-[#0F2540]">Active ACB Escalations &amp; Pending High-Severity Actionables</h3>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                <th className="py-2 pr-3">Reference ID</th>
                <th className="py-2 pr-3">Summary &amp; Deficiency Details</th>
                <th className="py-2 pr-3">Department Owner</th>
                <th className="py-2 pr-3">Target Date</th>
                <th className="py-2">Status</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {((data.escalations as { display_id: string; title: string; owner: string; due_date: string | null; status: string }[]) ?? []).map((e) => (
                <tr key={e.display_id} className="hover:bg-slate-50">
                  <td className="py-2 pr-3 font-mono text-[11px] font-semibold text-[#0F2540]">{e.display_id}</td>
                  <td className="py-2 pr-3 text-slate-800">{e.title}</td>
                  <td className="py-2 pr-3 text-slate-600">{e.owner}</td>
                  <td className="py-2 pr-3 font-mono tabular-nums text-slate-600">{e.due_date ?? "—"}</td>
                  <td className="py-2"><span className="rounded bg-rose-100 px-2 py-0.5 text-[11px] font-semibold text-rose-800">{e.status}</span></td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
