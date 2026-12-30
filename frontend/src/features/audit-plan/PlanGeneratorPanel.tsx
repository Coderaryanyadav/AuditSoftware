"use client";

import { useMemo, useState } from "react";
import { LayoutGrid } from "@/components/LayoutGrid";
import { FySelect } from "@/components/ui/FySelect";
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

const TIER_META: Record<string, { label: string; cells: string; cellBg: string }> = {
  EH: {
    label: "Extremely High Risk",
    cells: "Cell C",
    cellBg: "bg-[#991B1B] text-white",
  },
  VH: {
    label: "Very High Risk",
    cells: "Cell B, Cell F",
    cellBg: "bg-[#FEE2E2] text-[#991B1B]",
  },
  H: {
    label: "High Risk",
    cells: "Cell A, Cell E, Cell I",
    cellBg: "bg-[#FEF3C7] text-[#92400E]",
  },
  M: {
    label: "Medium Risk",
    cells: "Cell D, Cell H",
    cellBg: "bg-[#E0F2FE] text-[#075985]",
  },
  L: {
    label: "Low Risk",
    cells: "Cell G",
    cellBg: "bg-[#DCFCE7] text-[#166534]",
  },
};

function computeTicks(maxVal: number): number[] {
  const top = Math.max(4, maxVal);
  const step = top <= 10 ? 2 : Math.ceil(top / 5);
  const niceTop = Math.ceil(top / step) * step;
  const ticks: number[] = [];
  for (let v = niceTop; v >= 0; v -= step) ticks.push(v);
  return ticks;
}

export function PlanGeneratorPanel({
  wb,
  activeFy,
  onFyChange,
  onWorkbookUpdated,
}: PlanGeneratorPanelProps) {
  const ehCycle = wb.methodology?.matrix_cells?.["Cell C"]?.cycle_months ?? 12;
  const vhCycle = wb.methodology?.matrix_cells?.["Cell B"]?.cycle_months ?? 12;
  const hCycle = wb.methodology?.matrix_cells?.["Cell A"]?.cycle_months ?? 12;
  const mCycle = wb.methodology?.matrix_cells?.["Cell D"]?.cycle_months ?? 24;
  const lCycle = wb.methodology?.matrix_cells?.["Cell G"]?.cycle_months ?? 36;
  const [savingCycle, setSavingCycle] = useState(false);
  const [cycleNotice, setCycleNotice] = useState<string | null>(null);
  const [cycleError, setCycleError] = useState<string | null>(null);

  async function savePolicyCycle(tier: "EH" | "VH", months: number) {
    const prevDue = wb.annual_plan.total_due;
    setSavingCycle(true);
    setCycleNotice(null);
    setCycleError(null);
    try {
      const cells = { ...(wb.methodology?.matrix_cells ?? {}) };
      if (tier === "EH" && cells["Cell C"]) {
        cells["Cell C"] = { ...cells["Cell C"], cycle_months: months };
      } else if (tier === "VH") {
        if (cells["Cell B"]) cells["Cell B"] = { ...cells["Cell B"], cycle_months: months };
        if (cells["Cell F"]) cells["Cell F"] = { ...cells["Cell F"], cycle_months: months };
      }
      const next = await apiFetch<V10Workbook>(
        `/api/v1/v10/methodology?active_fy=${encodeURIComponent(activeFy)}`,
        {
          method: "PUT",
          body: JSON.stringify({
            table_1a: (wb.methodology?.table_1a ?? []).map((r) => ({
              param_number: r.param_number,
              parameter: r.parameter,
              weight_num: Number(r.weight_num),
              score_1: r.score_1,
              score_2: r.score_2,
              score_3: r.score_3,
            })),
            table_1b: (wb.methodology?.table_1b ?? []).map((r) => ({
              param_number: r.param_number,
              parameter: r.parameter,
              weight_num: Number(r.weight_num),
              score_1: r.score_1,
              score_2: r.score_2,
              score_3: r.score_3,
            })),
            cutoff_low_max: wb.methodology?.cutoff_low_max ?? "1.66",
            cutoff_medium_max: wb.methodology?.cutoff_medium_max ?? "2.33",
            matrix_cells: cells,
          }),
        }
      );
      if (onWorkbookUpdated) onWorkbookUpdated(next);
      setCycleNotice(
        `${tier} cycle updated to ${months}M in PostgreSQL — ${formatFyLong(activeFy)} Annual Plan: ${prevDue} → ${next.annual_plan.total_due} audits due.`
      );
    } catch (err) {
      setCycleError(err instanceof Error ? err.message : `Failed to update ${tier} policy cycle.`);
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
  const sunsetCount = wb.universe.filter((u) => (u.lifecycle_status ?? "").startsWith("Sunset")).length;
  const futureCount = wb.universe.filter((u) => (u.lifecycle_status ?? "").startsWith("Future")).length;
  const planRows = wb.annual_plan.rows;

  const kpis = useMemo(() => {
    const completed = activeEntities.filter((u) => u.execution_status === "Completed").length;
    const inProgress = activeEntities.filter((u) => u.execution_status === "In Progress").length;
    const planned = activeEntities.filter((u) => u.execution_status === "Planned").length;
    const deferred = activeEntities.filter((u) => u.execution_status === "Deferred").length;
    const cellC = activeEntities.filter((u) => u.composite_rating === "EH").length;
    const ehVhPlan = planRows.filter(
      (r) => r.composite_rating === "EH" || r.composite_rating === "VH"
    ).length;
    return {
      master: wb.universe.length,
      active: activeEntities.length,
      inactive: wb.universe.length - activeEntities.length,
      sunset: sunsetCount,
      future: futureCount,
      scheduledDue: planRows.length,
      ehVhPlan,
      cellC,
      completed,
      inProgress,
      planned,
      deferred,
    };
  }, [wb.universe.length, activeEntities, sunsetCount, futureCount, planRows]);

  const quarterlyRows = useMemo(() => {
    if (wb.v13_kpis?.quarterly_breakdown?.length) {
      return wb.v13_kpis.quarterly_breakdown.map((row) => ({
        q: row.quarter,
        window: row.calendar_window,
        priority: row.priority_count,
        standard: row.standard_count,
        total: row.total,
        pct: Number(row.pct_of_plan).toFixed(1),
      }));
    }
    return [];
  }, [wb.v13_kpis?.quarterly_breakdown]);

  const riskDistRows = useMemo(() => {
    if (wb.v13_kpis?.risk_distribution?.length) {
      return wb.v13_kpis.risk_distribution.map((row) => ({
        tier: row.rating,
        active: row.active_entities,
        pct: Number(row.pct_universe).toFixed(1),
        due: row.audits_due,
        yoyInc: row.yoy_increasing,
      }));
    }
    return [];
  }, [wb.v13_kpis?.risk_distribution]);

  const riskTicks = computeTicks(Math.max(1, ...riskDistRows.map((r) => Math.max(r.active, r.due))));
  const riskChartMax = riskTicks[0] || 10;
  const qtrTicks = computeTicks(Math.max(1, ...quarterlyRows.map((q) => q.total)));
  const qtrChartMax = qtrTicks[0] || 8;

  const cycleRows = [
    {
      tier: "EH",
      cycle: ehCycle,
      options: EH_CYCLE_OPTIONS,
      onChange: (m: number) => savePolicyCycle("EH", m),
      rowsText: ehCycle === 12 ? "1 Row (Annual)" : ehCycle === 6 ? "2 Rows (Semi-Annual)" : "4 Rows (Quarterly)",
    },
    {
      tier: "VH",
      cycle: vhCycle,
      options: VH_CYCLE_OPTIONS,
      onChange: (m: number) => savePolicyCycle("VH", m),
      rowsText: vhCycle === 12 ? "1 Row (Annual)" : vhCycle === 9 ? "1–2 Rows (9-Month)" : "2 Rows (Semi-Annual)",
    },
    { tier: "H", cycle: hCycle, rowsText: "1 Row (Fixed Annual)" },
    { tier: "M", cycle: mCycle, rowsText: mCycle === 24 ? "1 Row (Every 2 FYs)" : `1 Row (Every ${mCycle}M)` },
    { tier: "L", cycle: lCycle, rowsText: lCycle === 36 ? "1 Row (Every 3 FYs)" : `1 Row (Every ${lCycle}M)` },
  ];

  return (
    <div className="space-y-3">
      {/* Master Command Center Banner */}
      <header className="overflow-hidden rounded-lg border border-[#0F1E33] bg-[#0F1E33] text-white shadow-sm">
        <div className="px-4 py-2.5">
          <h1 className="text-sm font-bold tracking-wide">
            RBI RBIA AUDIT UNIVERSE &amp; DYNAMIC AUDIT PLANNING ENGINE — MASTER COMMAND CENTER
          </h1>
          <p className="mt-0.5 text-[11px] text-slate-300">
            Small Finance Bank (SFB) Risk-Based Internal Audit Framework (FY 2026–27 to FY 2037–38) | Board-Ready Plan Generator &amp; Live Executive Dashboard
          </p>
        </div>
      </header>

      {cycleError && (
        <div role="alert" className="rounded-lg border border-red-200 bg-red-50 px-4 py-2 font-mono text-xs text-red-800">
          {cycleError}
        </div>
      )}
      {cycleNotice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 font-mono text-xs text-emerald-800">
          {cycleNotice}
        </div>
      )}

      <LayoutGrid
        storageKey="pramaan_layout_generator_v2"
        items={[
          {
            id: "controls",
            title: "1. Plan Controls",
            span: "half",
            content: (
        <section className="overflow-hidden border border-slate-300 bg-white">
          <div className="bg-[#0F1E33] px-3 py-1.5 text-[11px] font-bold tracking-wide text-white">
            1. ANNUAL AUDIT PLAN GENERATOR &amp; RISK ASSESSMENT ROLL-FORWARD CONTROLS
          </div>
          <table className="w-full border-collapse text-[11.5px]">
            <thead className="bg-[#1B365D] text-white">
              <tr>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-left font-semibold">Control Parameter</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Selector / Value</th>
                <th className="px-3 py-1.5 text-left font-semibold">System Status &amp; Governance Guidance</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Select Financial Year (Generate Audit Plan)</td>
                <td className="border-r border-slate-200 bg-[#FFF8E1] px-2 py-1 text-center">
                  <FySelect
                    value={activeFy}
                    onChange={onFyChange}
                    options={wb.fy_options}
                    formatLabel={formatFyLong}
                    variant="amber"
                    align="left"
                  />
                </td>
                <td className="px-3 py-1.5 italic text-slate-600">Controls Annual Plan, KPIs &amp; Eligibility Filter.</td>
              </tr>
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Target Risk Assessment Tab (Auto-Derived)</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{raTab}</td>
                <td className="px-3 py-1.5 font-semibold text-emerald-700">✓ Live PostgreSQL data linked for {raTab}</td>
              </tr>
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Prior Year Risk Assessment Reference</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-800">{priorRaTab}</td>
                <td className="px-3 py-1.5 italic text-slate-600">Baseline reference for YoY risk trend.</td>
              </tr>
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Active Plan FY Start Date (Indian FY)</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{fyStartStr}</td>
                <td className="px-3 py-1.5 italic text-slate-600">Sunset Exclusion: Entities with Sunset Date &lt; Start Date are excluded.</td>
              </tr>
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Active Plan FY End Date (Indian FY)</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{fyEndStr}</td>
                <td className="px-3 py-1.5 italic text-slate-600">Discovery Cutoff: Entities with Discovery Date &gt; End Date are held back.</td>
              </tr>
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Active Plan Start Year (Numeric)</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{fyStartYear}</td>
                <td className="px-3 py-1.5 italic text-slate-600">Used internally for dynamic quarterly review date calculations.</td>
              </tr>
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Next FY Roll-Forward Tab Name (Q4 Prep)</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{nextRaTab}</td>
                <td className="px-3 py-1.5 italic text-slate-600">Q4 Prep: Roll forward changed 1–3 parameter scores.</td>
              </tr>
              <tr>
                <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">Effective Source RA Sheet (Live Engine)</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{raTab}</td>
                <td className="px-3 py-1.5 italic text-slate-600">Auto-switches dynamically with selected FY.</td>
              </tr>
            </tbody>
          </table>
        </section>
            ),
          },
          {
            id: "kpis",
            title: "2. Executive KPIs",
            span: "half",
            content: (
        <section className="flex h-full flex-col overflow-hidden border border-slate-300 bg-white">
          <div className="bg-[#0F1E33] px-3 py-1.5 text-[11px] font-bold tracking-wide text-white">
            2. LIVE EXECUTIVE KPI DASHBOARD (SELECTED FINANCIAL YEAR)
          </div>
          <div className="grid flex-1 grid-cols-3 border-collapse divide-x divide-y divide-slate-300">
            <div className="flex flex-col items-center justify-center bg-[#F8FAFC] p-3 text-center">
              <div className="text-[10.5px] font-bold uppercase tracking-wide text-[#0F1E33]">Master Universe Entities</div>
              <div className="my-2 font-mono text-3xl font-bold tabular-nums text-[#0F1E33]">{kpis.master}</div>
              <div className="text-[10.5px] italic text-slate-600">Active: {kpis.active} | Inactive: {kpis.inactive}</div>
            </div>
            <div className="flex flex-col items-center justify-center bg-[#F0FDFA] p-3 text-center">
              <div className="text-[10.5px] font-bold uppercase tracking-wide text-[#0F1E33]">Scheduled Audits Due (Plan)</div>
              <div className="my-2 font-mono text-3xl font-bold tabular-nums text-teal-800">{kpis.scheduledDue}</div>
              <div className="text-[10.5px] italic text-slate-600">For {formatFyLong(activeFy)} ({kpis.ehVhPlan} EH/VH Priority)</div>
            </div>
            <div className="flex flex-col items-center justify-center bg-[#FEF2F2] p-3 text-center">
              <div className="text-[10.5px] font-bold uppercase tracking-wide text-[#991B1B]">Cell C (EH) / Escalations</div>
              <div className="my-2 font-mono text-3xl font-bold tabular-nums text-[#991B1B]">{kpis.cellC}</div>
              <div className="text-[10.5px] italic text-red-700">Immediate ACB Escalation Alerts</div>
            </div>
            <div className="flex flex-col items-center justify-center bg-[#F8FAFC] p-3 text-center">
              <div className="text-[10.5px] font-bold uppercase tracking-wide text-[#0F1E33]">Sunset / Future Excluded</div>
              <div className="my-2 font-mono text-3xl font-bold tabular-nums text-[#0F1E33]">{kpis.sunset + kpis.future}</div>
              <div className="text-[10.5px] italic text-slate-600">Sunset: {kpis.sunset} | Future: {kpis.future}</div>
            </div>
            <div className="flex flex-col items-center justify-center bg-[#F0FDF4] p-3 text-center">
              <div className="text-[10.5px] font-bold uppercase tracking-wide text-[#166534]">Completed in Active FY</div>
              <div className="my-2 font-mono text-3xl font-bold tabular-nums text-[#15803D]">{kpis.completed}</div>
              <div className="text-[10.5px] italic text-slate-600">In Progress: {kpis.inProgress} | Planned: {kpis.planned}</div>
            </div>
            <div className="flex flex-col items-center justify-center bg-[#FFFBEB] p-3 text-center">
              <div className="text-[10.5px] font-bold uppercase tracking-wide text-[#92400E]">Deferred / Carried Forward</div>
              <div className="my-2 font-mono text-3xl font-bold tabular-nums text-[#C2410C]">{kpis.deferred}</div>
              <div className="text-[10.5px] italic text-slate-600">Carried Forward in Ledger</div>
            </div>
          </div>
        </section>
            ),
          },
          {
            id: "policy_cycle",
            title: "3. Policy Cycle Table",
            span: "half",
            content: (
        <section className="overflow-hidden border border-slate-300 bg-white">
          <div className="bg-[#0F1E33] px-3 py-1.5 text-[11px] font-bold tracking-wide text-white">
            3. CONFIGURABLE RBIA POLICY CYCLE TABLE (DRIVES MULTI-ROW EXPANSION)
          </div>
          <table className="w-full border-collapse text-[11.5px]">
            <thead className="bg-[#1B365D] text-white">
              <tr>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Rating</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-left font-semibold">Composite Risk Tier</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Matrix Cells</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Active Policy Cycle</th>
                <th className="px-3 py-1.5 text-center font-semibold">Plan Rows / FY</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {cycleRows.map((row) => {
                const meta = TIER_META[row.tier];
                return (
                  <tr key={row.tier}>
                    <td className={`border-r border-slate-300 px-3 py-1.5 text-center font-mono font-bold ${meta.cellBg}`}>
                      {row.tier}
                    </td>
                    <td className="border-r border-slate-200 px-3 py-1.5 font-semibold text-slate-900">{meta.label}</td>
                    <td className="border-r border-slate-200 px-3 py-1.5 text-center text-slate-700">{meta.cells}</td>
                    <td className={`border-r border-slate-200 px-2 py-1 text-center ${row.options ? "bg-[#FFF8E1]" : ""}`}>
                      {row.options && row.onChange ? (
                        <select
                          disabled={savingCycle}
                          value={row.cycle}
                          onChange={(e) => row.onChange!(Number(e.target.value))}
                          className="rounded border border-amber-400 bg-white px-2 py-0.5 font-mono text-[11px] font-bold text-[#1B365D] disabled:opacity-50"
                        >
                          {row.options.map((opt) => (
                            <option key={opt} value={opt}>
                              {opt} Months
                            </option>
                          ))}
                        </select>
                      ) : (
                        <span className="font-mono font-bold text-slate-800">{row.cycle} Months</span>
                      )}
                    </td>
                    <td className="px-3 py-1.5 text-center text-slate-700">{row.rowsText}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </section>
            ),
          },
          {
            id: "quarterly_workload",
            title: "4. Quarterly Workload",
            span: "half",
            content: (
        <section className="overflow-hidden border border-slate-300 bg-white">
          <div className="bg-[#0F1E33] px-3 py-1.5 text-[11px] font-bold tracking-wide text-white">
            4. QUARTERLY AUDIT WORKLOAD BREAKDOWN (ACTIVE PLAN)
          </div>
          <table className="w-full border-collapse text-[11.5px]">
            <thead className="bg-[#1B365D] text-white">
              <tr>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Quarter</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Calendar Window</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">EH / VH Priority</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">H / M / L Standard</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Total Audits Due</th>
                <th className="px-3 py-1.5 text-center font-semibold">% of Plan</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {quarterlyRows.map((row) => (
                <tr key={row.q}>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{row.q}</td>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center text-slate-700">{row.window}</td>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-semibold text-slate-800">{row.priority}</td>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono text-slate-800">{row.standard}</td>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{row.total}</td>
                  <td className="px-3 py-1.5 text-center font-mono text-slate-700">{row.pct}%</td>
                </tr>
              ))}
              <tr className="border-t-2 border-slate-800 bg-slate-100 font-bold text-slate-900">
                <td className="border-r border-slate-200 px-3 py-1.5 text-center">TOTAL</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center">Full FY (Q1–Q4)</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono">{kpis.ehVhPlan}</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono">{kpis.scheduledDue - kpis.ehVhPlan}</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono">{kpis.scheduledDue}</td>
                <td className="px-3 py-1.5 text-center font-mono">100.0%</td>
              </tr>
            </tbody>
          </table>
        </section>
            ),
          },
          {
            id: "risk_distribution",
            title: "5. Risk Distribution",
            span: "half",
            content: (
        <section className="overflow-hidden border border-slate-300 bg-white">
          <div className="bg-[#0F1E33] px-3 py-1.5 text-[11px] font-bold tracking-wide text-white">
            5. RISK DISTRIBUTION SUMMARY (ACTIVE UNIVERSE VS. SCHEDULED AUDITS)
          </div>
          <table className="w-full border-collapse text-[11.5px]">
            <thead className="bg-[#1B365D] text-white">
              <tr>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Risk Tier</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Active Entities</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">% Universe</th>
                <th className="border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Audits Due in Plan</th>
                <th className="px-3 py-1.5 text-center font-semibold">YoY Risk Increasing</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {riskDistRows.map((row) => (
                <tr key={row.tier}>
                  <td className={`border-r border-slate-300 px-3 py-1.5 text-center font-mono font-bold ${TIER_META[row.tier].cellBg}`}>
                    {row.tier}
                  </td>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{row.active}</td>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-semibold text-slate-700">{row.pct}%</td>
                  <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono font-bold text-slate-900">{row.due}</td>
                  <td className="px-3 py-1.5 text-center font-mono text-slate-700">{row.yoyInc}</td>
                </tr>
              ))}
              <tr className="border-t-2 border-slate-800 bg-slate-100 font-bold text-slate-900">
                <td className="border-r border-slate-200 px-3 py-1.5 text-center">TOTAL</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono">{kpis.active}</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono">100.0%</td>
                <td className="border-r border-slate-200 px-3 py-1.5 text-center font-mono">{kpis.scheduledDue}</td>
                <td className="px-3 py-1.5 text-center font-mono">
                  {riskDistRows.reduce((s, r) => s + r.yoyInc, 0)}
                </td>
              </tr>
            </tbody>
          </table>
        </section>
            ),
          },
          {
            id: "q4_sop",
            title: "6. Q4 Board SOP",
            span: "half",
            content: (
        <section className="flex h-full flex-col overflow-hidden border border-slate-300 bg-white">
          <div className="bg-[#0F1E33] px-3 py-1.5 text-[11px] font-bold tracking-wide text-white">
            6. Q4 BOARD PRESENTATION WORKFLOW — STANDARD OPERATING PROCEDURE (MARCH)
          </div>
          <table className="w-full flex-1 border-collapse text-[11.5px]">
            <thead className="bg-[#1B365D] text-white">
              <tr>
                <th className="w-16 border-r border-slate-400/50 px-3 py-1.5 text-center font-semibold">Step</th>
                <th className="w-48 border-r border-slate-400/50 px-3 py-1.5 text-left font-semibold">Governance Phase</th>
                <th className="px-3 py-1.5 text-left font-semibold">Action Required</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-200">
              {[
                ["Step 1", "Universe Lifecycle Maintenance", "On Audit Universe, add newly onboarded systems with Discovery Dates & enter Sunset Dates for decommissioned systems."],
                ["Step 2", "Annual Risk Assessment Roll-Forward", `Review ${priorRaTab} scores and update changed 1–3 parameter ratings for ${raTab} before freezing the FY plan.`],
                ["Step 3", "Plan Configuration & KPI Review", `Select ${formatFyLong(activeFy)} above, confirm EH/VH policy cycles (${ehCycle}M / ${vhCycle}M), and verify Cell C escalations.`],
                ["Step 4", "Board Pack Approval & Ledger Update", "Freeze FY Snapshot (SHA-256) for ACB approval, export CSV/Board Pack, and track execution in 12-Year Ledger."],
              ].map(([step, phase, desc]) => (
                <tr key={step}>
                  <td className="border-r border-slate-200 px-2 py-2 text-center font-mono font-bold text-slate-900">{step}</td>
                  <td className="border-r border-slate-200 px-3 py-2 font-semibold text-slate-900">{phase}</td>
                  <td className="px-3 py-2 text-slate-700">{desc}</td>
                </tr>
              ))}
            </tbody>
          </table>
          <div className="border-t-2 border-amber-400 bg-[#FFF8E1] px-3 py-2 text-center text-[10.5px] font-semibold italic text-amber-950">
            DATA COLOUR LEGEND: [Cream Cell = User Editable Input / Dropdown] &nbsp;|&nbsp; [White / Light Slate = Automated Formula — Do Not Overwrite] &nbsp;|&nbsp; [Red Highlight = Cell C / Escalation Alert]
          </div>
        </section>
            ),
          },
          {
            id: "chart_risk",
            title: "7a. Risk Tier Chart",
            span: "half",
            content: (
        <section className="border border-slate-300 bg-white p-4">
          <h3 className="mb-3 text-center text-sm font-bold text-slate-900">
            Active Universe vs. Scheduled Audits by Risk Tier
          </h3>
          <div className="flex items-stretch gap-2">
            <div className="flex w-5 items-center justify-center">
              <span className="-rotate-90 whitespace-nowrap text-[10.5px] font-semibold text-slate-600">Count</span>
            </div>
            <div className="relative flex-1 pb-6">
              <div className="relative h-48 border-b border-l border-slate-300">
                {riskTicks.map((t) => {
                  const bottomPct = (t / riskChartMax) * 100;
                  return (
                    <div
                      key={t}
                      className="absolute inset-x-0 flex items-center"
                      style={{ bottom: `${bottomPct}%` }}
                    >
                      <span className="absolute -left-6 w-5 text-right font-mono text-[10px] text-slate-500">{t}</span>
                      <div className="w-full border-t border-slate-200/80" />
                    </div>
                  );
                })}
                <div className="relative z-10 flex h-full items-end justify-around px-3">
                  {riskDistRows.map((row) => (
                    <div key={row.tier} className="flex flex-1 flex-col items-center">
                      <div className="flex h-48 items-end gap-1">
                        <div
                          title={`Active: ${row.active}`}
                          className="w-6 bg-[#1B365D] transition-all"
                          style={{ height: `${row.active ? (row.active / riskChartMax) * 100 : 0}%` }}
                        />
                        <div
                          title={`Audits Due: ${row.due}`}
                          className="w-6 bg-[#0F766E] transition-all"
                          style={{ height: `${row.due ? (row.due / riskChartMax) * 100 : 0}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              </div>
              <div className="mt-1.5 flex justify-around px-3">
                {riskDistRows.map((row) => (
                  <span key={row.tier} className="flex-1 text-center font-mono text-[11px] font-bold text-slate-700">
                    {row.tier}
                  </span>
                ))}
              </div>
              <div className="mt-1 text-center text-[10.5px] font-semibold text-slate-600">Composite Risk Rating</div>
            </div>
          </div>
          <div className="mt-2 flex items-center justify-center gap-5 text-[11px] text-slate-700">
            <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 bg-[#1B365D]" /> Active Entities</span>
            <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 bg-[#0F766E]" /> Audits Due in Plan</span>
          </div>
        </section>
            ),
          },
          {
            id: "chart_workload",
            title: "7b. Quarterly Workload Chart",
            span: "half",
            content: (
        <section className="border border-slate-300 bg-white p-4">
          <h3 className="mb-3 text-center text-sm font-bold text-slate-900">
            Quarterly Audit Plan Workload (Priority vs. Standard)
          </h3>
          <div className="flex items-stretch gap-2">
            <div className="flex w-5 items-center justify-center">
              <span className="-rotate-90 whitespace-nowrap text-[10.5px] font-semibold text-slate-600">Audits Due</span>
            </div>
            <div className="relative flex-1 pb-6">
              <div className="relative h-48 border-b border-l border-slate-300">
                {qtrTicks.map((t) => {
                  const bottomPct = (t / qtrChartMax) * 100;
                  return (
                    <div
                      key={t}
                      className="absolute inset-x-0 flex items-center"
                      style={{ bottom: `${bottomPct}%` }}
                    >
                      <span className="absolute -left-6 w-5 text-right font-mono text-[10px] text-slate-500">{t}</span>
                      <div className="w-full border-t border-slate-200/80" />
                    </div>
                  );
                })}
                <div className="relative z-10 flex h-full items-end justify-around px-6">
                  {quarterlyRows.map((row) => (
                    <div key={row.q} className="flex h-48 w-14 flex-col justify-end">
                      <div
                        title={`H/M/L Standard: ${row.standard}`}
                        className="w-full bg-[#1B365D] transition-all"
                        style={{ height: `${row.standard ? (row.standard / qtrChartMax) * 100 : 0}%` }}
                      />
                      <div
                        title={`EH/VH Priority: ${row.priority}`}
                        className="w-full bg-[#B91C1C] transition-all"
                        style={{ height: `${row.priority ? (row.priority / qtrChartMax) * 100 : 0}%` }}
                      />
                    </div>
                  ))}
                </div>
              </div>
              <div className="mt-1.5 flex justify-around px-6">
                {quarterlyRows.map((row) => (
                  <span key={row.q} className="w-14 text-center font-mono text-[11px] font-bold text-slate-700">
                    {row.q}
                  </span>
                ))}
              </div>
              <div className="mt-1 text-center text-[10.5px] font-semibold text-slate-600">Execution Quarter</div>
            </div>
          </div>
          <div className="mt-2 flex items-center justify-center gap-5 text-[11px] text-slate-700">
            <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 bg-[#B91C1C]" /> EH / VH Priority</span>
            <span className="inline-flex items-center gap-1.5"><span className="h-2.5 w-2.5 bg-[#1B365D]" /> H / M / L Standard</span>
          </div>
        </section>
            ),
          },
        ]}
      />
    </div>
  );
}
