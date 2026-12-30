"use client";
import { TabD1, TabD2, TabD3, TabD4, TabD5 } from "@/features/governance/BoardTabs";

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
    const qs = `?financial_year=${encodeURIComponent(financialYear)}`;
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
      .catch((err) => {
        setStudioWidgets([]);
        setError(err instanceof Error ? err.message : "Failed to load dashboard widget catalog.");
      });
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
              {quarter} {financialYear} • Cover + 5 Board slides/pages • Live PostgreSQL metrics • Strictly H / M / L
              <span className="ml-2 inline-flex items-center gap-1 rounded-full border border-emerald-400/30 bg-emerald-500/15 px-2 py-0.5 font-mono text-[10px] font-semibold text-emerald-200">
                <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                Live {quarter} View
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

