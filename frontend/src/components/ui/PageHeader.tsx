"use client";

import type { ReactNode } from "react";
import { useRouter } from "next/navigation";

interface PageHeaderProps {
  title: string;
  code?: string;
  subtitle: string;
  actions?: ReactNode;
}

export function PageHeader({ title, code, subtitle, actions }: PageHeaderProps) {
  const router = useRouter();
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E2E8F0] bg-white px-5 py-4 shadow-sm">
      <div className="flex min-w-0 items-start gap-3">
        <button
          type="button"
          onClick={() => router.back()}
          aria-label="Go back"
          title="Go back"
          className="mt-0.5 inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border border-[#E2E8F0] bg-[#F4F6F9] text-slate-600 hover:bg-slate-200/70 hover:text-[#0F2942] print:hidden"
        >
          ←
        </button>
        <div className="min-w-0">
          <h1 className="flex flex-wrap items-center gap-2 text-base font-semibold text-[#0F172A]">
            <span>{title}</span>
            {code && <span className="font-mono text-xs font-medium text-slate-500">({code})</span>}
          </h1>
          <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>
        </div>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 text-xs">{actions}</div>}
    </div>
  );
}
