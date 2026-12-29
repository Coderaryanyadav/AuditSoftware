"use client";

import Link from "next/link";

export interface ModuleJumpLink {
  href: string;
  label: string;
}

interface ModuleIntroProps {
  title: string;
  description: string;
  links?: ModuleJumpLink[];
}

/**
 * Compact left-accented module intro strip with one-click jump pills to related screens.
 * Hidden automatically when printing executive PDFs (@media print).
 */
export function ModuleIntro({ title, description, links = [] }: ModuleIntroProps) {
  return (
    <div className="print:hidden flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-200 border-l-4 border-l-[#0F1E33] bg-white px-4 py-2.5 text-xs">
      <div className="min-w-0">
        <span className="font-bold text-slate-900">{title}</span>
        <span className="mx-2 text-slate-300">·</span>
        <span className="text-slate-600">{description}</span>
      </div>
      {links.length > 0 && (
        <div className="flex flex-wrap items-center gap-1.5">
          {links.map((lk) => (
            <Link
              key={lk.href}
              href={lk.href}
              className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 text-[11px] font-semibold text-[#0F1E33] hover:bg-slate-100 whitespace-nowrap"
            >
              {lk.label} →
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
