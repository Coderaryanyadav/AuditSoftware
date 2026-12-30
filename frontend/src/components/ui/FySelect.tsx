"use client";

import { useEffect, useRef, useState } from "react";
import { globalFyToV10 } from "@/lib/v10";

export const DEFAULT_FY_OPTIONS: readonly string[] = Array.from({ length: 12 }, (_, i) => {
  const yy = 26 + i;
  return `FY ${yy}${yy + 1}`;
});

export interface FySelectProps {
  value: string;
  onChange: (fy: string) => void;
  options?: readonly string[];
  includeAllLabel?: string;
  rawValues?: boolean;
  formatLabel?: (fy: string) => string;
  ariaLabel?: string;
  align?: "left" | "right";
  variant?: "default" | "amber" | "slate" | "compact";
  className?: string;
  disabled?: boolean;
}

export function FySelect({
  value,
  onChange,
  options,
  includeAllLabel,
  rawValues = false,
  formatLabel,
  ariaLabel = "Financial Year",
  align = "right",
  variant = "default",
  className = "",
  disabled = false,
}: FySelectProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  const baseList = options && options.length > 0 ? options : DEFAULT_FY_OPTIONS;
  const list = includeAllLabel ? ["ALL", ...baseList] : baseList;
  const normalizedValue = value === "ALL" || rawValues ? value : globalFyToV10(value);
  const labelFor = (fy: string) => {
    if (fy === "ALL") return includeAllLabel ?? "All FYs";
    return formatLabel ? formatLabel(fy) : fy;
  };

  useEffect(() => {
    if (!open) return;
    function onDocClick(e: MouseEvent) {
      if (rootRef.current && !rootRef.current.contains(e.target as Node)) {
        setOpen(false);
      }
    }
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") setOpen(false);
    }
    document.addEventListener("mousedown", onDocClick);
    document.addEventListener("keydown", onKeyDown);
    return () => {
      document.removeEventListener("mousedown", onDocClick);
      document.removeEventListener("keydown", onKeyDown);
    };
  }, [open]);

  const triggerStyles =
    variant === "amber"
      ? "h-7 border-amber-400 bg-white px-2.5 text-[11.5px] font-bold text-[#1B365D] hover:bg-amber-50/60"
      : variant === "slate"
        ? "h-8 border-slate-200 bg-slate-50 px-2.5 text-xs font-semibold text-slate-800 hover:bg-slate-100"
        : variant === "compact"
          ? "h-7 border-slate-200 bg-white px-2 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
          : "h-8 border-[#E5E9F0] bg-white px-2.5 text-[11px] font-medium text-slate-700 hover:border-slate-300 hover:bg-slate-50";

  return (
    <div ref={rootRef} className={`relative inline-block ${className}`}>
      <button
        type="button"
        disabled={disabled}
        aria-label={ariaLabel}
        aria-haspopup="listbox"
        aria-expanded={open}
        onClick={() => setOpen((v) => !v)}
        className={`inline-flex items-center gap-1.5 rounded-lg border font-mono transition-colors focus:outline-none focus:ring-2 focus:ring-[#0F1E33]/15 disabled:opacity-50 ${triggerStyles}`}
      >
        <span className="whitespace-nowrap">{labelFor(normalizedValue)}</span>
        <svg
          className={`h-3 w-3 shrink-0 text-slate-400 transition-transform ${open ? "rotate-180" : ""}`}
          viewBox="0 0 12 12"
          fill="none"
          aria-hidden="true"
        >
          <path
            d="M3 4.5L6 7.5L9 4.5"
            stroke="currentColor"
            strokeWidth="1.5"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </button>

      {open && (
        <div
          role="listbox"
          aria-label={ariaLabel}
          className={`absolute top-full z-[60] mt-1.5 max-h-72 w-36 overflow-y-auto rounded-xl border border-slate-200 bg-white p-1 shadow-lg ring-1 ring-slate-900/5 ${
            align === "left" ? "left-0" : "right-0"
          }`}
        >
          {list.map((fy) => {
            const active = (fy === "ALL" || rawValues ? fy : globalFyToV10(fy)) === normalizedValue;
            return (
              <button
                key={fy}
                type="button"
                role="option"
                aria-selected={active}
                onClick={() => {
                  onChange(fy);
                  setOpen(false);
                }}
                className={`flex w-full items-center justify-between rounded-lg px-2.5 py-1.5 text-left font-mono text-[11.5px] transition-colors ${
                  active
                    ? "bg-[#0F1E33] font-semibold text-white"
                    : "text-slate-700 hover:bg-slate-100"
                }`}
              >
                <span className="whitespace-nowrap">{labelFor(fy)}</span>
                {active && (
                  <svg className="h-3 w-3 shrink-0" viewBox="0 0 12 12" fill="none" aria-hidden="true">
                    <path
                      d="M2.5 6.5L5 9L9.5 3.5"
                      stroke="currentColor"
                      strokeWidth="1.6"
                      strokeLinecap="round"
                      strokeLinejoin="round"
                    />
                  </svg>
                )}
              </button>
            );
          })}
        </div>
      )}
    </div>
  );
}
