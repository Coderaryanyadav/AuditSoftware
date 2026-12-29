"use client";

import { useMemo, useState } from "react";
import { LayoutGrid } from "@/components/LayoutGrid";
import { apiFetch } from "@/lib/api";
import { formatFyLong, type V10Workbook } from "@/lib/v10";

interface PlanGeneratorPanelProps {
  wb: V10Workbook;
  activeFy: string;
  onFyChange: (fy: string) => void;
  onNavigateView: (view: "board" | "ledger") => void;
  onWorkbookUpdated?: (next: V10Workbook) => void;
}

const EH_CYCLE_OPTIONS = [12, 6, 3] as const;
const VH_CYCLE_OPTIONS = [12, 9, 6] as const;

const TIER_META: Record<string, { label: string; cells: string; badge: string; bar: string }> = {
  EH: {
    label: "Extremely High Risk",
    cells: "Cell C",
    badge: "bg-red-700 text-white",
    bar: "bg-red-600",
  },
  VH: {
    label: "Very High Risk",
    cells: "Cell B, Cell F",
    badge: "bg-rose-600 text-white",
    bar: "bg-rose-500",
  },
  H: {
    label: "High Risk",
    cells: "Cell A, Cell E, Cell I",
    badge: "bg-amber-100 text-amber-900 border border-amber-200",
    bar: "bg-amber-500",
  },
  M: {
    label: "Medium Risk",
    cells: "Cell D, Cell H",
    badge: "bg-sky-100 text-sky-900 border border-sky-200",
    bar: "bg-sky-500",
  },
  L: {
    label: "Low Risk",
    cells: "Cell G",
    badge: "bg-emerald-100 text-emerald-900 border border-emerald-200",
    bar: "bg-emerald-500",
  },
};

export function PlanGeneratorPanel({
  wb,
  activeFy,
  onFyChange,
  onNavigateView,
  onWorkbookUpdated,
}: PlanGeneratorPanelProps) {
  const ehCycle = wb.methodology?.matrix_cells?.C?.cycle_months ?? 12;
  const vhCycle = wb.methodology?.matrix_cells?.B?.cycle_months ?? 12;
  const [savingCycle, setSavingCycle] = useState(false);
  const [cycleNotice, setCycleNotice] = useState<string | null>(null);

  async function savePolicyCycle(tier: "EH" | "VH", months: number) {
    const prevDue = wb.annual_plan.total_due;
    setSavingCycle(true);
    setCycleNotice(null);
    try {
      const cells = { ...(wb.methodology?.matrix_cells ?? {}) };
      if (tier === "EH" && cells.C) {
        cells.C = { ...cells.C, cycle_months: months };
      } else if (tier === "VH") {
        if (cells.B) cells.B = { ...cells.B, cycle_months: months };
        if (cells.F) cells.F = { ...cells.F, cycle_months: months };
      }
      const next = await apiFetch<V10Workbook>("/api/v1/v10/methodology", {
        method: "PUT",
        body: JSON.stringify({
          active_fy: activeFy,
          matrix_cells: cells,
        }),
      });
      if (onWorkbookUpdated) onWorkbookUpdated(next);
      setCycleNotice(
        `${tier} cycle updated to ${months}M in PostgreSQL — ${formatFyLong(activeFy)} Annual Plan: ${prevDue} → ${next.annual_plan.total_due} audits due.`
      );
    } finally {
      setSavingCycle(false);
    }
  }

  const fyStartYear = wb.active_start_year || 2026;
  const fyStartStr = `01-Apr-${fyStartYear}`;
  const fyEndStr = `31-Mar-${fyStartYear + 1}`;
  const raTab = wb.v13_kpis?.ra_tab ?? `RA${fyStartYear % 100}${(fyStartYear + 1) % 100}`;
  const priorRaTab =
    wb.v13_kpis?.prior_ra_tab ??
    (fyStartYear <= 2026
      ? "Baseline (FY 2526)"
      : `RA${(fyStartYear - 1) % 100}${fyStartYear % 100}`);
  const nextRaTab = `RA${(fyStartYear + 1) % 100}${(fyStartYear + 2) % 100}`;

  const activeEntities = useMemo(
    () => wb.universe.filter((u) => !u.is_sunset),
    [wb.universe]
  );
  const sunsetCount = wb.universe.length - activeEntities.length;
  const planRows = wb.annual_plan.rows;

  const kpis = useMemo(() => {
    const completed = activeEntities.filter((u) => u.execution_status === "Completed").length;
    const deferred = activeEntities.filter((u) => u.execution_status === "Deferred").length;
    const cellC = activeEntities.filter((u) => u.composite_rating === "EH").length;
    const ehVhPlan = planRows.filter(
      (r) => r.composite_rating === "EH" || r.composite_rating === "VH"
    ).length;
    return {
      master: wb.universe.length,
      active: activeEntities.length,
      sunset: sunsetCount,
      scheduledDue: planRows.length,
      ehVhPlan,
      cellC,
      completed,
      inProgress: activeEntities.filter((u) => u.execution_status === "In Progress").length,
      deferred,
    };
  }, [wb.universe.length, activeEntities, sunsetCount, planRows]);

  const quarterlyRows = useMemo(() => {
    if (wb.v13_kpis?.quarterly_breakdown?.length) {
      return wb.v13_kpis.quarterly_breakdown.map((row) => ({
        q: row.quarter,
        window: row.calendar_window,
        priority: row.priority_count,
        standard: row.standard_count,
        total: row.total,
        pct: row.pct_of_plan.toFixed(1),
      }));
    }
    return [];
  }, [wb.v13_kpis?.quarterly_breakdown]);

  const riskDistRows = useMemo(() => {
    if (wb.v13_kpis?.risk_distribution?.length) {
      return wb.v13_kpis.risk_distribution.map((row) => ({
        tier: row.rating,
        active: row.active_entities,
        pct: row.pct_universe.toFixed(1),
        due: row.audits_due,
        yoyInc: row.yoy_increasing,
      }));
    }
    return [];
  }, [wb.v13_kpis?.risk_distribution]);

  const maxRiskCount = Math.max(
    1,
    ...riskDistRows.map((r) => Math.max(r.active, r.due))
  );
  const maxQuarterCount = Math.max(1, ...quarterlyRows.map((q) => q.total));

  const cycleRows = [
    {
      tier: "EH",
      cycle: ehCycle,
      options: EH_CYCLE_OPTIONS,
      onChange: (m: number) => savePolicyCycle("EH", m),
      rowsText:
        ehCycle === 12
          ? "1 Row (Annual)"
          : ehCycle === 6
          ? "2 Rows (Semi-Annual)"
          : "4 Rows (Quarterly)",
    },
    {
      tier: "VH",
      cycle: vhCycle,
      options: VH_CYCLE_OPTIONS,
      onChange: (m: number) => savePolicyCycle("VH", m),
      rowsText:
        vhCycle === 12
          ? "1 Row (Annual)"
          : vhCycle === 9
          ? "1–2 Rows (9-Month)"
          : "2 Rows (Semi-Annual)",
    },
    { tier: "H", cycle: 12, rowsText: "1 Row (Fixed Annual)" },
    { tier: "M", cycle: 24, rowsText: "1 Row (Every 2 FYs)" },
    { tier: "L", cycle: 36, rowsText: "1 Row (Every 3 FYs)" },
  ];

  const row1 = (
    <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        {/* Section 1: Annual Audit Plan Generator & RA Roll-Forward Controls */}
        <section className="rounded-xl border border-slate-200 bg-white xl:col-span-6 overflow-hidden">
          <header className="border-b border-slate-200 bg-[#0F1E33] px-4 py-2 text-xs font-bold tracking-wide text-white">
            1. ANNUAL AUDIT PLAN GENERATOR &amp; RISK ASSESSMENT ROLL-FORWARD CONTROLS
          </header>
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <tr className="border-b border-slate-200">
                <th className="px-3 py-2 text-left">Control Parameter</th>
                <th className="px-3 py-2 text-center">Selector / Value</th>
                <th className="px-3 py-2 text-left">System Status &amp; Guidance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              <tr>
                <td className="px-3 py-2 font-medium text-slate-800">Select Financial Year</td>
                <td className="px-3 py-1.5 text-center">
                  <select
                    value={activeFy}
                    onChange={(e) => onFyChange(e.target.value)}
                    className="rounded border border-amber-300 bg-amber-50 px-2 py-0.5 font-mono text-xs font-bold text-slate-900"
                  >
                    {(wb.fy_options ?? ["FY 2627"]).map((fy) => (
                      <option key={fy} value={fy}>
                        {formatFyLong(fy)}
                      </option>
                    ))}
                  </select>
                </td>
                <td className="px-3 py-2 text-slate-500">Controls Annual Plan, KPIs &amp; Eligibility</td>
              </tr>
              <tr>
                <td className="px-3 py-2 font-medium text-slate-800">Target Risk Assessment Tab</td>
                <td className="px-3 py-2 text-center font-mono font-bold text-emerald-700">{raTab}</td>
                <td className="px-3 py-2 text-emerald-700">Live {raTab} linked to PostgreSQL</td>
              </tr>
              <tr>
                <td className="px-3 py-2 font-medium text-slate-800">Prior Year RA Reference</td>
                <td className="px-3 py-2 text-center font-mono font-semibold text-slate-700">{priorRaTab}</td>
                <td className="px-3 py-2 text-slate-500">Baseline for YoY trend &amp; roll-forward</td>
              </tr>
              <tr>
                <td className="px-3 py-2 font-medium text-slate-800">Active Plan FY Start Date</td>
                <td className="px-3 py-2 text-center font-mono text-slate-800">{fyStartStr}</td>
                <td className="px-3 py-2 text-slate-500">Sunset Date &lt; Start Date excluded</td>
              </tr>
              <tr>
                <td className="px-3 py-2 font-medium text-slate-800">Active Plan FY End Date</td>
                <td className="px-3 py-2 text-center font-mono text-slate-800">{fyEndStr}</td>
                <td className="px-3 py-2 text-slate-500">Discovery Date &gt; End Date held back</td>
              </tr>
              <tr>
                <td className="px-3 py-2 font-medium text-slate-800">Next FY Roll-Forward Tab</td>
                <td className="px-3 py-2 text-center font-mono font-semibold text-slate-700">{nextRaTab}</td>
                <td className="px-3 py-2 text-slate-500">Q4 Prep: Roll forward changed 1–3 scores</td>
              </tr>
            </tbody>
          </table>
        </section>

        {/* Section 2: Live Executive KPI Dashboard */}
        <section className="rounded-xl border border-slate-200 bg-white xl:col-span-6 overflow-hidden">
          <header className="border-b border-slate-200 bg-[#0F1E33] px-4 py-2 text-xs font-bold tracking-wide text-white">
            2. LIVE EXECUTIVE KPI DASHBOARD ({formatFyLong(activeFy)})
          </header>
          <div className="grid grid-cols-2 gap-3 p-4 sm:grid-cols-3">
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-center">
              <div className="text-[11px] font-semibold uppercase text-slate-500">Master Entities</div>
              <div className="mt-1 font-mono text-2xl font-bold tabular-nums text-slate-900">{kpis.master}</div>
              <div className="mt-0.5 text-[11px] text-emerald-700">
                Active: {kpis.active} | Sunset: {kpis.sunset}
              </div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-center">
              <div className="text-[11px] font-semibold uppercase text-slate-500">Scheduled Due</div>
              <div className="mt-1 font-mono text-2xl font-bold tabular-nums text-slate-900">{kpis.scheduledDue}</div>
              <div className="mt-0.5 text-[11px] text-slate-600">{kpis.ehVhPlan} EH/VH Priority</div>
            </div>
            <div className="rounded-lg border border-red-200 bg-red-50/60 p-3 text-center">
              <div className="text-[11px] font-semibold uppercase text-red-700">Cell C (EH)</div>
              <div className="mt-1 font-mono text-2xl font-bold tabular-nums text-red-700">{kpis.cellC}</div>
              <div className="mt-0.5 text-[11px] text-red-600">ACB Escalation Alerts</div>
            </div>
            <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-center">
              <div className="text-[11px] font-semibold uppercase text-slate-500">Sunset Excluded</div>
              <div className="mt-1 font-mono text-2xl font-bold tabular-nums text-slate-700">{kpis.sunset}</div>
              <div className="mt-0.5 text-[11px] text-slate-500">Before {fyStartStr}</div>
            </div>
            <div className="rounded-lg border border-emerald-200 bg-emerald-50/60 p-3 text-center">
              <div className="text-[11px] font-semibold uppercase text-emerald-700">Completed</div>
              <div className="mt-1 font-mono text-2xl font-bold tabular-nums text-emerald-800">{kpis.completed}</div>
              <div className="mt-0.5 text-[11px] text-emerald-700">In Progress: {kpis.inProgress}</div>
            </div>
            <div className="rounded-lg border border-amber-200 bg-amber-50/60 p-3 text-center">
              <div className="text-[11px] font-semibold uppercase text-amber-700">Deferred</div>
              <div className="mt-1 font-mono text-2xl font-bold tabular-nums text-amber-800">{kpis.deferred}</div>
              <div className="mt-0.5 text-[11px] text-amber-700">Carried Forward</div>
            </div>
          </div>
          <div className="flex items-center justify-end gap-2 border-t border-slate-100 px-4 py-2.5">
            <button
              type="button"
              onClick={() => onNavigateView("board")}
              className="rounded-lg border border-slate-200 bg-white px-3 py-1 text-xs font-semibold text-slate-800 hover:bg-slate-50"
            >
              Open Annual Plan →
            </button>
            <button
              type="button"
              onClick={() => onNavigateView("ledger")}
              className="rounded-lg bg-[#0F172A] px-3 py-1 text-xs font-semibold text-white hover:bg-slate-800"
            >
              Open 12-Year Ledger →
            </button>
          </div>
        </section>
      </div>
  );

  const row2 = (
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <section className="rounded-xl border border-slate-200 bg-white xl:col-span-6 overflow-hidden">
          <header className="border-b border-slate-200 bg-[#0F1E33] px-4 py-2 text-xs font-bold tracking-wide text-white">
            3. CONFIGURABLE RBIA POLICY CYCLE TABLE (DRIVES MULTI-ROW EXPANSION)
          </header>
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <tr className="border-b border-slate-200">
                <th className="px-3 py-2 text-center">Rating</th>
                <th className="px-3 py-2 text-left">Composite Risk Tier</th>
                <th className="px-3 py-2 text-left">Matrix Cells</th>
                <th className="px-3 py-2 text-center">Active Policy Cycle</th>
                <th className="px-3 py-2 text-left">Plan Rows / FY</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {cycleRows.map((row) => {
                const meta = TIER_META[row.tier];
                return (
                  <tr key={row.tier}>
                    <td className="px-3 py-2 text-center">
                      <span className={`inline-flex min-w-[38px] justify-center rounded px-2 py-0.5 font-mono text-[11px] font-bold ${meta.badge}`}>
                        {row.tier}
                      </span>
                    </td>
                    <td className="px-3 py-2 font-medium text-slate-800">{meta.label}</td>
                    <td className="px-3 py-2 text-slate-600">{meta.cells}</td>
                    <td className="px-3 py-1.5 text-center">
                      {row.options && row.onChange ? (
                        <select
                          disabled={savingCycle}
                          value={row.cycle}
                          onChange={(e) => row.onChange!(Number(e.target.value))}
                          className="rounded border border-amber-300 bg-amber-50 px-2 py-0.5 font-mono text-xs font-semibold text-slate-900 disabled:opacity-50"
                        >
                          {row.options.map((opt) => (
                            <option key={opt} value={opt}>
                              {opt} Months
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span className="font-mono font-semibold text-slate-700">{row.cycle} Months</span>
                      )}
                    </td>
                    <td className="px-3 py-2 text-slate-600">{row.rowsText}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white xl:col-span-6 overflow-hidden">
          <header className="border-b border-slate-200 bg-[#0F1E33] px-4 py-2 text-xs font-bold tracking-wide text-white">
            4. QUARTERLY AUDIT WORKLOAD BREAKDOWN (ACTIVE PLAN)
          </header>
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <tr className="border-b border-slate-200">
                <th className="px-3 py-2 text-center">Quarter</th>
                <th className="px-3 py-2 text-left">Calendar Window</th>
                <th className="px-3 py-2 text-right">EH / VH Priority</th>
                <th className="px-3 py-2 text-right">H / M / L Standard</th>
                <th className="px-3 py-2 text-right">Total Due</th>
                <th className="px-3 py-2 text-right">% of Plan</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {quarterlyRows.map((row) => (
                <tr key={row.q}>
                  <td className="px-3 py-2 text-center font-mono font-bold text-slate-800">{row.q}</td>
                  <td className="px-3 py-2 text-slate-600">{row.window}</td>
                  <td className="px-3 py-2 text-right font-mono font-semibold text-red-700">{row.priority}</td>
                  <td className="px-3 py-2 text-right font-mono text-slate-700">{row.standard}</td>
                  <td className="px-3 py-2 text-right font-mono font-bold text-slate-900">{row.total}</td>
                  <td className="px-3 py-2 text-right font-mono text-slate-600">{row.pct}%</td>
                </tr>
              ))}
              <tr className="bg-slate-50 font-bold text-slate-900">
                <td className="px-3 py-2 text-center">TOTAL</td>
                <td className="px-3 py-2">Full FY (Q1–Q4)</td>
                <td className="px-3 py-2 text-right font-mono text-red-700">{kpis.ehVhPlan}</td>
                <td className="px-3 py-2 text-right font-mono">{kpis.scheduledDue - kpis.ehVhPlan}</td>
                <td className="px-3 py-2 text-right font-mono">{kpis.scheduledDue}</td>
                <td className="px-3 py-2 text-right font-mono">100.0%</td>
              </tr>
            </tbody>
          </table>
        </section>
      </div>
  );

  const row3 = (
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-12">
        <section className="rounded-xl border border-slate-200 bg-white xl:col-span-6 overflow-hidden">
          <header className="border-b border-slate-200 bg-[#0F1E33] px-4 py-2 text-xs font-bold tracking-wide text-white">
            5. RISK DISTRIBUTION SUMMARY (ACTIVE UNIVERSE VS. SCHEDULED AUDITS)
          </header>
          <table className="w-full text-xs">
            <thead className="bg-slate-50 text-[11px] font-semibold uppercase tracking-wide text-slate-600">
              <tr className="border-b border-slate-200">
                <th className="px-3 py-2 text-center">Risk Tier</th>
                <th className="px-3 py-2 text-right">Active Entities</th>
                <th className="px-3 py-2 text-right">% Universe</th>
                <th className="px-3 py-2 text-right">Audits Due</th>
                <th className="px-3 py-2 text-right">YoY Increasing</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {riskDistRows.map((row) => (
                <tr key={row.tier}>
                  <td className="px-3 py-2 text-center">
                    <span className={`inline-flex min-w-[38px] justify-center rounded px-2 py-0.5 font-mono text-[11px] font-bold ${TIER_META[row.tier].badge}`}>
                      {row.tier}
                    </span>
                  </td>
                  <td className="px-3 py-2 text-right font-mono font-semibold text-slate-800">{row.active}</td>
                  <td className="px-3 py-2 text-right font-mono text-slate-600">{row.pct}%</td>
                  <td className="px-3 py-2 text-right font-mono font-bold text-slate-900">{row.due}</td>
                  <td className="px-3 py-2 text-right font-mono text-slate-600">{row.yoyInc}</td>
                </tr>
              ))}
              <tr className="bg-slate-50 font-bold text-slate-900">
                <td className="px-3 py-2 text-center">TOTAL</td>
                <td className="px-3 py-2 text-right font-mono">{kpis.active}</td>
                <td className="px-3 py-2 text-right font-mono">100.0%</td>
                <td className="px-3 py-2 text-right font-mono">{kpis.scheduledDue}</td>
                <td className="px-3 py-2 text-right font-mono">
                  {riskDistRows.reduce((s, r) => s + r.yoyInc, 0)}
                </td>
              </tr>
            </tbody>
          </table>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white xl:col-span-6 overflow-hidden">
          <header className="border-b border-slate-200 bg-[#0F1E33] px-4 py-2 text-xs font-bold tracking-wide text-white">
            6. Q4 BOARD PRESENTATION WORKFLOW — STANDARD OPERATING PROCEDURE
          </header>
          <div className="divide-y divide-slate-100 text-xs">
            {[
              ["Step 1", "Universe Lifecycle Maintenance", "On Audit Universe, add newly onboarded systems with Start Date & enter Disable/Sunset Dates for decommissioned systems."],
              ["Step 2", "Annual Risk Assessment Roll-Forward", `Review ${priorRaTab} scores and update changed 1–3 parameter ratings for ${raTab} before freezing the FY plan.`],
              ["Step 3", "Plan Configuration & KPI Review", `Select ${formatFyLong(activeFy)} above, confirm EH/VH policy cycles (${ehCycle}M / ${vhCycle}M), and verify Cell C escalations.`],
              ["Step 4", "Board Pack Approval & Ledger Update", "Freeze FY Snapshot (SHA-256) for ACB approval, export CSV/Board Pack, and track execution in 12-Year Ledger."],
            ].map(([step, phase, desc]) => (
              <div key={step} className="grid grid-cols-12 gap-2 px-4 py-2.5">
                <div className="col-span-2 font-mono font-bold text-slate-900">{step}</div>
                <div className="col-span-4 font-semibold text-slate-800">{phase}</div>
                <div className="col-span-6 text-slate-600">{desc}</div>
              </div>
            ))}
          </div>
          <div className="border-t border-amber-200 bg-amber-50/70 px-4 py-2 text-[11px] text-amber-900">
            <span className="font-bold">DATA COLOUR LEGEND:</span> Amber cell = Editable Input/Dropdown · Slate/White = Automated Formula · Red = Cell C / ACB Escalation Alert.
          </div>
        </section>
      </div>
  );

  const row4 = (
      <div className="grid grid-cols-1 gap-4 xl:grid-cols-2">
        <section className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">
              Active Universe vs. Scheduled Audits by Risk Tier
            </h3>
            <div className="flex items-center gap-3 text-[11px] text-slate-600">
              <span className="inline-flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-[#0F1E33]" /> Active</span>
              <span className="inline-flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-teal-600" /> Scheduled</span>
            </div>
          </div>
          <div className="flex h-44 items-end justify-around gap-3 border-b border-slate-200 px-2 pb-1">
            {riskDistRows.map((row) => (
              <div key={row.tier} className="flex flex-1 flex-col items-center gap-1">
                <div className="flex h-36 items-end gap-1.5">
                  <div
                    title={`Active: ${row.active}`}
                    className="w-6 rounded-t bg-[#0F1E33] transition-all"
                    style={{ height: `${Math.max(4, (row.active / maxRiskCount) * 100)}%` }}
                  />
                  <div
                    title={`Scheduled: ${row.due}`}
                    className="w-6 rounded-t bg-teal-600 transition-all"
                    style={{ height: `${row.due ? Math.max(4, (row.due / maxRiskCount) * 100) : 0}%` }}
                  />
                </div>
                <span className="font-mono text-[11px] font-bold text-slate-700">{row.tier}</span>
              </div>
            ))}
          </div>
        </section>

        <section className="rounded-xl border border-slate-200 bg-white p-4">
          <div className="mb-3 flex items-center justify-between">
            <h3 className="text-sm font-bold text-slate-900">
              Quarterly Audit Plan Workload (Priority vs. Standard)
            </h3>
            <div className="flex items-center gap-3 text-[11px] text-slate-600">
              <span className="inline-flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-red-600" /> EH / VH</span>
              <span className="inline-flex items-center gap-1"><span className="h-2.5 w-2.5 rounded-sm bg-[#2563EB]" /> H / M / L</span>
            </div>
          </div>
          <div className="flex h-44 items-end justify-around gap-6 border-b border-slate-200 px-4 pb-1">
            {quarterlyRows.map((row) => (
              <div key={row.q} className="flex flex-1 flex-col items-center gap-1">
                <div className="flex h-36 w-10 flex-col justify-end">
                  <div
                    title={`Standard: ${row.standard}`}
                    className="w-full rounded-t bg-[#2563EB] transition-all"
                    style={{ height: `${row.standard ? Math.max(4, (row.standard / maxQuarterCount) * 100) : 0}%` }}
                  />
                  <div
                    title={`EH/VH Priority: ${row.priority}`}
                    className="w-full bg-red-600 transition-all"
                    style={{ height: `${row.priority ? Math.max(4, (row.priority / maxQuarterCount) * 100) : 0}%` }}
                  />
                </div>
                <span className="font-mono text-[11px] font-bold text-slate-700">{row.q} ({row.total})</span>
              </div>
            ))}
          </div>
        </section>
      </div>
  );

  return (
    <div className="space-y-2.5">
      {cycleNotice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 font-mono text-xs text-emerald-800">
          {cycleNotice}
        </div>
      )}
      <LayoutGrid
        storageKey="pramaan_layout_generator"
        className="space-y-4"
        items={[
          { id: "controls_kpis", title: "1–2. Controls & Executive KPIs", span: "full", content: row1 },
          { id: "policy_workload", title: "3–4. Policy Cycle & Quarterly Workload", span: "full", content: row2 },
          { id: "risk_sop", title: "5–6. Risk Distribution & Q4 SOP", span: "full", content: row3 },
          { id: "charts", title: "7. Risk & Workload Bar Charts", span: "full", content: row4 },
        ]}
      />
    </div>
  );
}
