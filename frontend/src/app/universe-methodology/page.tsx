"use client";

import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";
import { getSavedV10Fy, saveV10Fy, type V10Workbook } from "@/lib/v10";

export default function UniverseMethodologyPage() {
  const [activeFy, setActiveFy] = useState("FY 2728");
  const [wb, setWb] = useState<V10Workbook | null>(null);
  const [error, setError] = useState<string | null>(null);

  const load = useCallback(async (fy: string) => {
    setError(null);
    try {
      const data = await apiFetch<V10Workbook>(`/api/v1/v10/workbook?active_fy=${encodeURIComponent(fy)}`);
      setWb(data);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load methodology thresholds.");
    }
  }, []);

  useEffect(() => {
    const initial = getSavedV10Fy();
    setActiveFy(initial);
    load(initial);
  }, [load]);

  function onFyChange(nextFy: string) {
    setActiveFy(nextFy);
    saveV10Fy(nextFy);
    load(nextFy);
  }

  const m = wb?.methodology;
  const rc = m?.summary.rating_counts ?? {};
  const fyCounts = m?.summary.fy_counts ?? {};

  return (
    <AppShell>
      <div className="mb-3 border border-[#1B365D] bg-[#1B365D] px-3 py-2 text-white">
        <h1 className="text-xs font-bold uppercase tracking-wide">
          RBI RBIA Scoring Methodology, Thresholds &amp; Audit Plan Generator
        </h1>
        <p className="text-[10px] text-sky-100">
          Methodology_Thresholds · Tables 1A, 1B, 2, and Table 3 linked live with Annual Audit Plan &amp; 12-Year Period Ledger
        </p>
      </div>

      {error && <div className="mb-3 border border-rose-300 bg-rose-50 px-3 py-2 text-xs text-rose-900">{error}</div>}

      <div className="space-y-4">
        {/* Table 1A */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="border-b border-slate-400 bg-[#1E4E3D] px-3 py-1.5 text-xs font-bold uppercase text-white">
            Table 1A: Inherent Risk Methodology - Quantitative Scoring Thresholds &amp; Weights (Sum = 100%)
          </div>
          <table className="min-w-full border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100 text-left text-[11px] font-bold text-slate-900">
                <th className="w-20 border border-slate-300 px-2.5 py-2 text-center">Param #</th>
                <th className="min-w-[230px] border border-slate-300 px-2.5 py-2">RBI Paragraph 22 Parameter</th>
                <th className="w-20 border border-slate-300 px-2.5 py-2 text-center">Weight</th>
                <th className="border border-slate-300 px-2.5 py-2">Score 1 - Low</th>
                <th className="border border-slate-300 px-2.5 py-2">Score 2 - Medium</th>
                <th className="border border-slate-300 px-2.5 py-2">Score 3 - High</th>
              </tr>
            </thead>
            <tbody>
              {(m?.table_1a ?? []).map((r) => (
                <tr key={r.param_number} className="hover:bg-[#E6F4EA]/40">
                  <td className="border border-slate-300 px-2.5 py-2 text-center font-mono font-bold">{r.param_number}</td>
                  <td className="border border-slate-300 px-2.5 py-2 font-medium text-slate-900">{r.parameter}</td>
                  <td className="border border-slate-300 bg-[#E6F4EA] px-2.5 py-2 text-center font-mono font-bold text-[#1E4E3D]">{r.weight_pct}</td>
                  <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.score_1}</td>
                  <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.score_2}</td>
                  <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.score_3}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Table 1B */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="border-b border-slate-400 bg-[#1A365D] px-3 py-1.5 text-xs font-bold uppercase text-white">
            Table 1B: Control Risk Methodology - Quantitative Scoring Thresholds &amp; Weights (Sum = 100%)
          </div>
          <table className="min-w-full border-collapse text-xs">
            <thead>
              <tr className="bg-slate-100 text-left text-[11px] font-bold text-slate-900">
                <th className="w-20 border border-slate-300 px-2.5 py-2 text-center">Param #</th>
                <th className="min-w-[230px] border border-slate-300 px-2.5 py-2">RBI Paragraph 22 Parameter</th>
                <th className="w-20 border border-slate-300 px-2.5 py-2 text-center">Weight</th>
                <th className="border border-slate-300 px-2.5 py-2">Score 1 - Strong Controls / Low Risk</th>
                <th className="border border-slate-300 px-2.5 py-2">Score 2 - Moderate Controls / Medium Risk</th>
                <th className="border border-slate-300 px-2.5 py-2">Score 3 - Weak Controls / High Risk</th>
              </tr>
            </thead>
            <tbody>
              {(m?.table_1b ?? []).map((r) => (
                <tr key={r.param_number} className="hover:bg-[#EBF8FF]/50">
                  <td className="border border-slate-300 px-2.5 py-2 text-center font-mono font-bold">{r.param_number}</td>
                  <td className="border border-slate-300 px-2.5 py-2 font-medium text-slate-900">{r.parameter}</td>
                  <td className="border border-slate-300 bg-[#EBF8FF] px-2.5 py-2 text-center font-mono font-bold text-[#1A365D]">{r.weight_pct}</td>
                  <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.score_1}</td>
                  <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.score_2}</td>
                  <td className="border border-slate-300 px-2.5 py-2 text-slate-700">{r.score_3}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>

        {/* Table 2 */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="border-b border-slate-400 bg-[#4A2545] px-3 py-1.5 text-xs font-bold uppercase text-white">
            Table 2: Score Classification &amp; RBI 9-Cell Risk Exposure Matrix
          </div>
          <div className="grid gap-4 p-3 lg:grid-cols-12">
            <table className="w-full border-collapse text-xs lg:col-span-3">
              <thead>
                <tr className="bg-[#1B365D] text-left text-[11px] font-bold text-white">
                  <th className="border border-slate-400 px-2.5 py-1.5">Weighted Score Range</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">Rating</th>
                </tr>
              </thead>
              <tbody className="font-mono tabular-nums">
                {(m?.score_ranges ?? []).map((sr) => (
                  <tr key={sr.code}>
                    <td className="border border-slate-300 px-2.5 py-1.5">{sr.range}</td>
                    <td className={`border border-slate-300 px-2.5 py-1.5 font-semibold ${sr.code === "H" ? "text-rose-800" : sr.code === "M" ? "text-amber-800" : "text-emerald-800"}`}>
                      {sr.rating}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>

            <table className="w-full border-collapse text-xs lg:col-span-6">
              <thead>
                <tr className="bg-[#4A2545] text-left text-[11px] font-bold text-white">
                  <th className="border border-slate-400 px-2.5 py-1.5">Inherent \ Control</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">Low Control Risk (L)</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">Medium Control Risk (M)</th>
                  <th className="border border-slate-400 px-2.5 py-1.5">High Control Risk (H)</th>
                </tr>
              </thead>
              <tbody className="font-mono text-[11px]">
                {(m?.matrix_rows ?? []).map((mr) => (
                  <tr key={mr.inherent}>
                    <td className="border border-slate-300 bg-slate-50 px-2.5 py-1.5 font-bold">{mr.inherent}</td>
                    {mr.cells.map((c) => (
                      <td
                        key={c.cell}
                        className={`border border-slate-300 px-2.5 py-1.5 ${c.code === "EH" ? "bg-rose-50 font-bold text-rose-900" : c.code === "L" ? "bg-emerald-50 text-emerald-900" : ""}`}
                      >
                        {c.cell}: {c.label}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>

            <div className="grid grid-cols-2 gap-2 lg:col-span-3">
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="bg-[#1B365D] text-center text-[11px] font-bold text-white">
                    <th className="border border-slate-400 px-2 py-1.5">Scores</th>
                  </tr>
                </thead>
                <tbody className="text-center font-mono">
                  {(wb?.score_options ?? [1, 2, 3]).map((s) => (
                    <tr key={s}><td className="border border-slate-300 py-1.5">{s}</td></tr>
                  ))}
                </tbody>
              </table>
              <table className="w-full border-collapse text-xs">
                <thead>
                  <tr className="bg-[#1B365D] text-center text-[11px] font-bold text-white">
                    <th className="border border-slate-400 px-2 py-1.5">Quarters</th>
                  </tr>
                </thead>
                <tbody className="text-center font-mono">
                  {(wb?.quarter_options ?? ["Q1", "Q2", "Q3", "Q4"]).map((q) => (
                    <tr key={q}><td className="border border-slate-300 py-1">{q}</td></tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>

        {/* Table 3: Annual Audit Plan Generator */}
        <div className="overflow-x-auto border border-slate-400 bg-white">
          <div className="border-b border-slate-400 bg-[#0F4C5C] px-3 py-1.5 text-xs font-bold uppercase text-white">
            Table 3: Annual Audit Plan Generator (12-Year Cycle: FY 2627 to FY 3738)
          </div>
          <table className="min-w-full border-collapse text-xs">
            <thead>
              <tr className="bg-[#4A2545] text-left text-[11px] font-bold text-white">
                <th className="w-72 border border-slate-400 px-2.5 py-2">Audit Plan Control Parameter</th>
                <th className="w-44 border border-slate-400 px-2.5 py-2">Value / Selector</th>
                <th className="border border-slate-400 px-2.5 py-2">How It Works (Checks BOTH Audit Universe &amp; Audit Period Ledger)</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td className="border border-slate-300 px-2.5 py-2 font-semibold text-slate-900">
                  Select Financial Year (Generate Audit Plan)
                </td>
                <td className="border border-slate-300 bg-[#FEF3C7] px-2.5 py-1.5">
                  <select
                    value={activeFy}
                    onChange={(e) => onFyChange(e.target.value)}
                    className="h-7 w-full border border-amber-400 bg-white px-2 font-mono text-xs font-bold"
                  >
                    {(wb?.fy_options ?? []).map((fy) => (
                      <option key={fy} value={fy}>{fy}</option>
                    ))}
                  </select>
                </td>
                <td className="border border-slate-300 px-2.5 py-2 text-slate-700">
                  Select FY (FY 2627 to FY 3738) →{" "}
                  <Link href="/universe-plan" className="font-semibold text-[#1B365D] underline">
                    Annual Audit Plan
                  </Link>{" "}
                  filters due entities from Universe &amp; skips any marked &quot;Completed&quot; in{" "}
                  <Link href="/period-ledger" className="font-semibold text-[#0F4C5C] underline">
                    12-Yr Period Ledger
                  </Link>.
                </td>
              </tr>
              <tr>
                <td className="border border-slate-300 px-2.5 py-2 font-semibold text-slate-900">
                  Active Plan Start Year &amp; Code
                </td>
                <td className="border border-slate-300 bg-[#FAF5FF] px-2.5 py-2 font-mono font-bold text-[#4A2545]">
                  {m?.active_start_year ?? "—"}
                </td>
                <td className="border border-slate-300 bg-[#FAF5FF] px-2.5 py-2 font-mono text-[11px] text-slate-800">
                  {m?.cycle_rule_note ?? ""}
                </td>
              </tr>
              <tr className="bg-[#E6F4EA]">
                <td className="border border-slate-300 px-2.5 py-2 font-bold text-slate-900">
                  Universe Summary
                </td>
                <td className="border border-slate-300 px-2.5 py-2 font-mono text-[11px] font-bold text-[#1E4E3D]">
                  EH: {rc.EH ?? 0} | VH: {rc.VH ?? 0} | H: {rc.H ?? 0} | M: {rc.M ?? 0} | L: {rc.L ?? 0} | Total: {m?.summary.total_entities ?? 0}
                </td>
                <td className="border border-slate-300 px-2.5 py-2 font-mono text-[11px] font-semibold text-slate-900">
                  {Object.entries(fyCounts)
                    .sort(([a], [b]) => a.localeCompare(b))
                    .map(([k, v]) => `${k}: ${v}`)
                    .join(" | ")}{" "}
                  | Active Plan Due: <strong>{m?.summary.active_plan_due ?? 0}</strong>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </AppShell>
  );
}
