"use client";

import { ratingBadgeClass, type V10Workbook } from "@/lib/v10";

interface Props {
  wb: V10Workbook;
  activeFy: string;
  onFyChange: (nextFy: string) => void;
  onOpenLedger: () => void;
}

export function AnnualAuditPlanPanel({ wb, activeFy, onFyChange, onOpenLedger }: Props) {
  const plan = wb.annual_plan;

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center justify-between gap-2 border border-slate-400 bg-[#FAF5FF] px-3 py-2 text-xs">
        <div className="flex flex-wrap items-center gap-3">
          <label className="flex items-center gap-1.5">
            <span className="font-bold text-slate-800">Selected FY:</span>
            <select
              value={activeFy}
              onChange={(e) => onFyChange(e.target.value)}
              className="h-7 border border-amber-400 bg-[#FEF3C7] px-2 font-mono text-xs font-bold text-slate-900"
            >
              {wb.fy_options.map((fy) => (
                <option key={fy} value={fy}>{fy}</option>
              ))}
            </select>
          </label>
          <span className="rounded border border-purple-300 bg-white px-2.5 py-1 font-mono text-xs font-bold text-[#4A2545]">
            Total Audits Due: {plan.total_due}
          </span>
          <span className="font-mono text-[10px] text-slate-700">{plan.cycle_rule_note}</span>
        </div>
        <button
          type="button"
          onClick={onOpenLedger}
          className="h-7 rounded border border-[#0F4C5C] bg-[#0F4C5C] px-2.5 text-[11px] font-semibold text-white hover:opacity-90"
        >
          Update Status in 12-Year Ledger →
        </button>
      </div>

      <div className="max-h-[calc(100vh-235px)] w-full max-w-full overflow-auto border border-slate-400 bg-white">
        <table className="min-w-full border-collapse text-[11px]">
          <thead className="sticky top-0 z-10 text-left text-[10px] font-bold uppercase text-white">
            <tr>
              <th className="w-12 border border-slate-500 bg-[#4A2545] px-2 py-2 text-center">#</th>
              <th className="min-w-[165px] border border-slate-500 bg-[#4A2545] px-2.5 py-2">Audit ID</th>
              <th className="min-w-[240px] border border-slate-500 bg-[#1B365D] px-2.5 py-2">Auditable Entity</th>
              <th className="w-24 border border-slate-500 bg-[#4A2545] px-2 py-2 text-center">Scheduled<br />Quarter</th>
              <th className="min-w-[240px] border border-slate-500 bg-[#4A2545] px-2.5 py-2">Audit Review Period Covered<br />(From Ledger - Gap-Free)</th>
              <th className="w-24 border border-slate-500 bg-[#1B365D] px-2 py-2 text-center">Audit Cycle</th>
              <th className="w-24 border border-slate-500 bg-[#1B365D] px-2 py-2 text-center">Composite<br />Rating</th>
              <th className="min-w-[260px] border border-slate-500 bg-[#1B365D] px-2.5 py-2">Execution &amp; Escalation Guidance</th>
            </tr>
          </thead>
          <tbody>
            {plan.rows.length === 0 ? (
              <tr>
                <td colSpan={8} className="px-4 py-8 text-center text-xs text-slate-500">
                  No audits due for {activeFy} (all due items are either completed or outside cycle offset).
                </td>
              </tr>
            ) : (
              plan.rows.map((r) => {
                const isCarried = r.review_period.startsWith("CARRIED FORWARD");
                return (
                  <tr key={`${r.entity_id}-${r.aap_seq}`} className="hover:bg-slate-50/80">
                    <td className="border border-slate-300 bg-slate-50 px-2 py-1.5 text-center font-mono font-bold text-slate-700">
                      {r.aap_seq}
                    </td>
                    <td className="border border-slate-300 bg-[#FAF5FF] px-2.5 py-1.5 font-mono font-bold text-[#4A2545]">
                      {r.audit_id}
                    </td>
                    <td className="border border-slate-300 px-2.5 py-1.5 font-medium text-slate-900">
                      {r.entity_name}
                    </td>
                    <td className={`border border-slate-300 px-2 py-1.5 text-center font-mono font-bold ${isCarried ? "bg-amber-100 text-amber-900" : "bg-[#FAF5FF] text-[#4A2545]"}`}>
                      {r.scheduled_quarter}
                    </td>
                    <td className={`border border-slate-300 px-2.5 py-1.5 font-mono text-[11px] ${isCarried ? "bg-amber-50 font-bold text-amber-900" : "bg-[#FAF5FF] text-slate-800"}`}>
                      {r.review_period}
                    </td>
                    <td className="border border-slate-300 px-2 py-1.5 text-center font-mono text-slate-800">
                      {r.cycle_label}
                    </td>
                    <td className="border border-slate-300 px-2 py-1.5 text-center">
                      <span className={`inline-block rounded px-1.5 py-0.5 font-mono text-[10px] font-bold ${ratingBadgeClass(r.composite_rating)}`}>
                        {r.composite_rating}
                      </span>
                    </td>
                    <td className={`border border-slate-300 px-2.5 py-1.5 font-mono text-[10px] ${r.escalated ? "font-bold text-rose-800" : "text-slate-800"}`}>
                      {r.guidance}
                    </td>
                  </tr>
                );
              })
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
