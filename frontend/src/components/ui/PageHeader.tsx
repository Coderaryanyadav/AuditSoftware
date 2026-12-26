import type { ReactNode } from "react";

interface PageHeaderProps {
  title: string;
  code?: string;
  subtitle: string;
  actions?: ReactNode;
}

export function PageHeader({ title, code, subtitle, actions }: PageHeaderProps) {
  return (
    <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E5E9F0] bg-white px-5 py-4 shadow-sm">
      <div className="min-w-0">
        <h1 className="flex flex-wrap items-center gap-2 text-base font-semibold text-[#0F172A]">
          <span>{title}</span>
          {code && <span className="font-mono text-xs font-medium text-slate-500">({code})</span>}
        </h1>
        <p className="mt-0.5 text-xs text-slate-500">{subtitle}</p>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2 text-xs">{actions}</div>}
    </div>
  );
}
