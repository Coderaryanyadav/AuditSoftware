"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface IngestionRow {
  id: number; display_id: string; framework_name: string; source_filename: string; source_sha256: string; status: string;
}

export default function IngestionPage() {
  const [rows, setRows] = useState<IngestionRow[]>([]);
  const [framework, setFramework] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<IngestionRow[]>("/api/v1/ingestions")
      .then(setRows)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load ingestions."));
  }

  useEffect(() => { load(); }, []);

  async function onUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setError(null);
    const fd = new FormData();
    fd.append("framework_name", framework);
    fd.append("file", file);
    const res = await fetch(`${API_BASE}/api/v1/ingestions/upload`, { method: "POST", body: fd, credentials: "include" });
    if (!res.ok) {
      setError(`Upload failed (HTTP ${res.status})`);
      return;
    }
    const data = await res.json();
    setMsg(`Uploaded ${data.display_id} (SHA-256: ${data.sha256.slice(0, 12)}…)`);
    setFramework(""); setFile(null);
    load();
  }

  return (
    <AppShell>
      <PageHeader
        title="AI Regulatory-to-CRCIC Ingestion Engine"
        code="ING-YYYY-000000001"
        subtitle="Upload real PDF/DOCX circulars. Private on-prem LLM only (HTTP 503 when unconfigured). Zero public training retention."
        actions={<span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 font-mono text-[10px] font-bold text-emerald-800">ZERO_RETENTION_ENTERPRISE</span>}
      />
      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}

      <form onSubmit={onUpload} className="mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
        <input required value={framework} onChange={(e) => setFramework(e.target.value)} placeholder="Framework Name (e.g. RBI Cyber Security Framework)" className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-xs" />
        <input required type="file" accept=".pdf,.docx,.txt" onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="text-xs text-slate-600" />
        <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">Upload Circular</button>
      </form>

      {rows.length === 0 ? (
        <EmptyState title="No regulatory circulars uploaded" description="Upload a real PDF, DOCX, or TXT circular to compute its SHA-256 digest and stage clauses." />
      ) : (
        <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
          <table className="min-w-full divide-y divide-slate-100 text-xs">
            <thead className="bg-slate-50/70 text-left text-[10px] font-bold uppercase tracking-wider text-slate-500">
              <tr><th className="px-5 py-2.5">ING ID</th><th className="px-5 py-2.5">Framework</th><th className="px-5 py-2.5">File</th><th className="px-5 py-2.5">SHA-256</th><th className="px-5 py-2.5">Status</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {rows.map((r) => (
                <tr key={r.display_id} className="hover:bg-slate-50/60">
                  <td className="px-5 py-2.5"><IdBadge id={r.display_id} /></td>
                  <td className="px-5 py-2.5 font-medium">{r.framework_name}</td>
                  <td className="px-5 py-2.5 font-mono text-[11px]">{r.source_filename}</td>
                  <td className="px-5 py-2.5 font-mono text-[11px] text-slate-500">{r.source_sha256.slice(0, 16)}…</td>
                  <td className="px-5 py-2.5 font-mono text-[11px] font-semibold">{r.status}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
