"use client";

import { useEffect } from "react";
import { formatFyLong } from "@/lib/v10";

interface LaunchAuditModalProps {
  displayId: string;
  entityId: string;
  entityName: string;
  compositeRating: string;
  activeFy: string;
  email: string;
  busy: boolean;
  onEmailChange: (value: string) => void;
  onClose: () => void;
  onSubmit: (e: React.FormEvent) => void;
}

export function LaunchAuditModal({
  displayId,
  entityId,
  entityName,
  compositeRating,
  activeFy,
  email,
  busy,
  onEmailChange,
  onClose,
  onSubmit,
}: LaunchAuditModalProps) {
  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      if (e.key === "Escape") onClose();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [onClose]);

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
      onClick={onClose}
    >
      <form
        onSubmit={onSubmit}
        onClick={(e) => e.stopPropagation()}
        className="w-full max-w-md rounded-xl border border-slate-200 bg-white p-5 shadow-xl space-y-3"
      >
        <div className="flex items-start justify-between">
          <div>
            <h2 className="text-sm font-bold text-slate-900">Launch Live Audit</h2>
            <p className="mt-0.5 font-mono text-[11px] text-slate-500">
              {displayId} · {entityId} · {formatFyLong(activeFy)}
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="text-slate-400 hover:text-slate-700"
          >
            ✕
          </button>
        </div>
        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs space-y-1">
          <div className="font-semibold text-slate-900">{entityName}</div>
          <div className="text-slate-600">
            Rating: <span className="font-mono font-bold">{compositeRating}</span>
            {compositeRating === "EH" && (
              <span className="ml-2 rounded bg-red-100 px-1.5 py-0.5 text-[10px] font-bold text-red-700">
                100% Testing · Cell C
              </span>
            )}
          </div>
        </div>
        <div>
          <label className="block text-[11px] font-semibold text-slate-700 mb-1">
            Audit SPOC Email
          </label>
          <input
            type="email"
            required
            placeholder="spoc@bank.in"
            value={email}
            onChange={(e) => onEmailChange(e.target.value)}
            className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs text-slate-900 focus:border-[#0F172A] focus:outline-none"
          />
        </div>
        <div className="flex justify-end gap-2 pt-1">
          <button
            type="button"
            onClick={onClose}
            className="h-8 rounded-lg border border-slate-200 px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            type="submit"
            disabled={busy}
            className="h-8 rounded-lg bg-[#0F172A] px-3 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50"
          >
            {busy ? "Launching…" : "Confirm Launch"}
          </button>
        </div>
      </form>
    </div>
  );
}
