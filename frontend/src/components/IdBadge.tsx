"use client";

import { useState } from "react";

const PREFIX_STYLES: Record<string, string> = {
  ENT: "border-sky-200 bg-sky-50 text-sky-800 hover:bg-sky-100",
  MTH: "border-purple-200 bg-purple-50 text-purple-800 hover:bg-purple-100",
  ERA: "border-indigo-200 bg-indigo-50 text-indigo-800 hover:bg-indigo-100",
  PLN: "border-blue-200 bg-blue-50 text-blue-800 hover:bg-blue-100",
  AUD: "border-cyan-200 bg-cyan-50 text-cyan-800 hover:bg-cyan-100",
  CAU: "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100",
  RSK: "border-rose-200 bg-rose-50 text-rose-800 hover:bg-rose-100",
  CTR: "border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100",
  STD: "border-teal-200 bg-teal-50 text-teal-800 hover:bg-teal-100",
  CSM: "border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100",
  ING: "border-violet-200 bg-violet-50 text-violet-800 hover:bg-violet-100",
  IND: "border-amber-200 bg-amber-50 text-amber-800 hover:bg-amber-100",
  CHK: "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100",
  OBS: "border-amber-200 bg-amber-50 text-amber-900 hover:bg-amber-100",
  ACT: "border-orange-200 bg-orange-50 text-orange-800 hover:bg-orange-100",
  RCA: "border-fuchsia-200 bg-fuchsia-50 text-fuchsia-800 hover:bg-fuchsia-100",
  USR: "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100",
  DSH: "border-indigo-200 bg-indigo-50 text-indigo-800 hover:bg-indigo-100",
  LOG: "border-slate-200 bg-slate-50 text-slate-700 hover:bg-slate-100",
};

export function IdBadge({ id }: { id: string }) {
  const [copied, setCopied] = useState(false);
  const prefix = id.slice(0, 3).toUpperCase();
  const tone = PREFIX_STYLES[prefix] ?? "border-slate-200 bg-slate-50 text-slate-800 hover:bg-slate-100";

  async function onCopy() {
    try {
      await navigator.clipboard.writeText(id);
      setCopied(true);
      setTimeout(() => setCopied(false), 1200);
    } catch {
      // clipboard blocked
    }
  }

  return (
    <button
      type="button"
      onClick={onCopy}
      aria-label={copied ? `Copied ${id}` : `Copy ID ${id}`}
      title="Click to copy 18-character ID"
      className={`inline-flex items-center gap-1.5 rounded-md border px-2 py-0.5 font-mono text-[11px] font-medium tabular-nums transition-colors duration-150 ${tone}`}
    >
      <span>{id}</span>
      {copied ? (
        <svg className="h-3 w-3" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2.5} aria-hidden="true">
          <path strokeLinecap="round" strokeLinejoin="round" d="M5 13l4 4L19 7" />
        </svg>
      ) : (
        <svg className="h-3 w-3 opacity-60" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2} aria-hidden="true">
          <rect x="9" y="9" width="13" height="13" rx="2" ry="2" />
          <path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />
        </svg>
      )}
    </button>
  );
}
