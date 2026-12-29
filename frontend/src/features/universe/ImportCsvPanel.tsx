"use client";

import type { ChangeEvent } from "react";

interface ImportCsvPanelProps {
  importing: boolean;
  onDownloadTemplate: () => void;
  onImportCsv: (e: ChangeEvent<HTMLInputElement>) => void;
}

export function ImportCsvPanel({
  importing,
  onDownloadTemplate,
  onImportCsv,
}: ImportCsvPanelProps) {
  return (
    <div className="rounded-xl border border-slate-200 bg-white p-4 text-xs shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
        <div>
          <h3 className="font-semibold text-slate-900">Import Auditable Entities (CSV)</h3>
          <p className="mt-0.5 text-[11px] text-slate-500">
            Use <code className="rounded bg-slate-100 px-1 font-mono">entry_date</code> (<code className="font-mono">YYYY-MM-DD</code>) to auto-compute <strong>Discovery FY</strong> &amp; <strong>Quarter</strong>. Leave <code className="rounded bg-slate-100 px-1 font-mono">disable_date</code> blank for Active entities.
          </p>
        </div>
        <button
          type="button"
          onClick={onDownloadTemplate}
          className="h-8 rounded-lg border border-slate-200 bg-slate-50 px-3 text-[11px] font-semibold text-slate-800 hover:bg-slate-100"
        >
          Download Template CSV
        </button>
      </div>
      <div className="mt-2.5 rounded-lg bg-slate-50 px-3 py-2 font-mono text-[11px] text-slate-600 overflow-x-auto">
        entity_name,entry_date,p8,p2,p6,p3,p9,p1,p4,p5,p7,disable_date
      </div>
      <div className="mt-3 flex items-center gap-3">
        <label className="inline-flex h-8 cursor-pointer items-center rounded-lg bg-[#0F1E33] px-3.5 text-xs font-medium text-white hover:bg-slate-800">
          {importing ? "Importing…" : "Choose CSV File & Import"}
          <input
            type="file"
            accept=".csv,text/csv"
            disabled={importing}
            onChange={onImportCsv}
            className="hidden"
          />
        </label>
        <span className="text-[11px] text-slate-500">UTF-8 CSV · P1–P9 values must be 1, 2, or 3</span>
      </div>
    </div>
  );
}
