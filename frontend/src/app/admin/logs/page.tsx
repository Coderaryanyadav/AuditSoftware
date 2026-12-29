"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface LogRow {
  display_id: string;
  timestamp_ist: string;
  timestamp_utc: string;
  actor_email: string;
  actor_role: string;
  module_name: string;
  record_id: string | null;
  action_type: string;
  old_value_json: Record<string, unknown> | null;
  new_value_json: Record<string, unknown> | null;
  ip_address: string | null;
}

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function AuditLogsPage() {
  const [rows, setRows] = useState<LogRow[]>([]);
  const [selected, setSelected] = useState<LogRow | null>(null);
  const [actor, setActor] = useState("");
  const [actionType, setActionType] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [exporting, setExporting] = useState(false);

  function buildFilterQs() {
    const qs = new URLSearchParams();
    if (actor.trim()) qs.set("actor_email", actor.trim());
    if (actionType.trim()) qs.set("action_type", actionType.trim());
    return qs;
  }

  function loadLogs() {
    setError(null);
    const qs = buildFilterQs();
    apiFetch<LogRow[]>(`/api/v1/logs?${qs.toString()}`)
      .then(setRows)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load audit logs."));
  }

  async function handleExportCsv() {
    setError(null);
    setExporting(true);
    try {
      const qs = buildFilterQs();
      const suffix = qs.toString() ? `?${qs.toString()}` : "";
      const res = await fetch(`${API_BASE}/api/v1/logs/export.csv${suffix}`, {
        credentials: "include",
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({} as { detail?: string }));
        throw new Error(body.detail || `CSV export failed (HTTP ${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "pramaan_audit_logs.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export audit logs CSV.");
    } finally {
      setExporting(false);
    }
  }

  useEffect(() => {
    loadLogs();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <AppShell>
      <PageHeader
        title="Immutable Append-Only Audit Trail"
        code="LOG-YYYY-000000001"
        subtitle="Partitioned by Year/Month for 10+ year WORM archival • DB-level triggers block UPDATE & DELETE even for Sys_Admin."
        actions={
          <button
            type="button"
            disabled={exporting}
            onClick={handleExportCsv}
            className="rounded-lg bg-[#0F1E33] px-3.5 py-1.5 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50"
          >
            {exporting ? "Exporting…" : "↓ CSV"}
          </button>
        }
      />

      <div className="mb-4 flex flex-wrap items-center gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-3.5 shadow-sm">
        <input value={actor} onChange={(e) => setActor(e.target.value)} placeholder="Search actor email…" className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-xs" />
        <input value={actionType} onChange={(e) => setActionType(e.target.value)} placeholder="Action (e.g. CREATE)" className="h-9 w-48 rounded-lg border border-slate-300 px-3 text-xs" />
        <button type="button" onClick={loadLogs} className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">
          Apply Filter
        </button>
      </div>

      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}

      <div className="grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
          <div className="flex items-center justify-between border-b border-[#E5E9F0] bg-slate-50/70 px-5 py-3 text-xs font-semibold text-[#0F172A]">
            <span>Showing {rows.length} immutable log entries</span>
            <button type="button" onClick={loadLogs} className="text-[11px] font-semibold text-blue-700 hover:underline">Refresh</button>
          </div>
          {rows.length === 0 ? (
            <div className="p-5"><EmptyState title="No audit log records yet" description="Every CREATE, VIEW, UPDATE, APPROVE, LOCK, and OTP event will appear here automatically." /></div>
          ) : (
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-100 text-[13px]">
                <thead className="bg-white text-left text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <tr><th className="px-4 py-2.5">Log ID</th><th className="px-4 py-2.5">Timestamp (IST)</th><th className="px-4 py-2.5">Action</th><th className="px-4 py-2.5">Module / Record</th><th className="px-4 py-2.5">Actor</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {rows.map((r) => (
                    <tr
                      key={r.display_id}
                      onClick={() => setSelected(r)}
                      className={`cursor-pointer hover:bg-slate-50 ${selected?.display_id === r.display_id ? "bg-sky-50/60" : ""}`}
                    >
                      <td className="px-4 py-2.5"><IdBadge id={r.display_id} /></td>
                      <td className="px-4 py-2.5 font-mono text-[11px] tabular-nums text-slate-600">{r.timestamp_ist}</td>
                      <td className="px-4 py-2.5"><span className="rounded-full border border-blue-200 bg-blue-50 px-2.5 py-0.5 font-mono text-[11px] font-bold text-blue-800">{r.action_type}</span></td>
                      <td className="px-4 py-2.5 font-mono text-[11px]"><div>{r.module_name}</div><div className="text-slate-500">{r.record_id ?? "—"}</div></td>
                      <td className="px-4 py-2.5 text-[11px]"><div>{r.actor_email}</div><div className="font-mono text-slate-500">{r.actor_role}</div></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Event Forensics Panel */}
        <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
          <h3 className="text-sm font-semibold text-[#0F172A]">Event Forensics &amp; JSON Diff</h3>
          {!selected ? (
            <p className="mt-6 text-center text-xs text-slate-400">Click any log row to inspect full metadata and JSON diff.</p>
          ) : (
            <div className="mt-3 space-y-3 text-xs">
              <IdBadge id={selected.display_id} />
              <div className="rounded-lg bg-slate-50 p-3 font-mono text-[11px] text-slate-700">
                <div><strong>UTC:</strong> {selected.timestamp_utc}</div>
                <div><strong>IP:</strong> {selected.ip_address ?? "—"}</div>
                <div><strong>Role:</strong> {selected.actor_role}</div>
              </div>
              <div>
                <div className="mb-1 text-[11px] font-bold uppercase text-slate-500">Old Value JSON</div>
                <pre className="max-h-40 overflow-auto rounded-lg bg-slate-100 p-3 font-mono text-[11px] text-slate-800">
                  {selected.old_value_json ? JSON.stringify(selected.old_value_json, null, 2) : "— (none)"}
                </pre>
              </div>
              <div>
                <div className="mb-1 text-[11px] font-bold uppercase text-slate-500">New Value JSON</div>
                <pre className="max-h-48 overflow-auto rounded-lg bg-[#0F1E33] p-3 font-mono text-[11px] text-slate-100">
                  {JSON.stringify(selected.new_value_json ?? {}, null, 2)}
                </pre>
              </div>
            </div>
          )}
        </div>
      </div>
    </AppShell>
  );
}
