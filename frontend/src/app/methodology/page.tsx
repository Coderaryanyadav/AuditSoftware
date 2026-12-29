"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface MthParam { param_number: number; parameter_name: string; rbi_reference: string; axis: string; weightage_pct: string; scoring_mode: string; }
interface MthRow {
  id: number; display_id: string; name: string; version: number; status: string;
  inherent_sum: string; control_sum: string; weights_valid: boolean; parameters: MthParam[];
}

export default function MethodologyPage() {
  const [rows, setRows] = useState<MthRow[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [name, setName] = useState("");
  const [resDate, setResDate] = useState("");
  const [refNo, setRefNo] = useState("");
  const [pdfUrl, setPdfUrl] = useState("");
  const [uploadingPdf, setUploadingPdf] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<MthRow[]>("/api/v1/methodologies")
      .then((list) => {
        setRows(list);
        if (list.length > 0 && !selectedId) setSelectedId(list[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load methodologies."));
  }

  useEffect(() => { load(); }, []);

  async function createMth(e: React.FormEvent) {
    e.preventDefault();
    setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ id: number; display_id: string }>("/api/v1/methodologies", {
        method: "POST",
        body: JSON.stringify({ name }),
      });
      setName("");
      setSelectedId(res.id);
      setMsg(`Created draft methodology ${res.display_id}.`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create methodology.");
    }
  }

  async function loadBenchmark(id: number) {
    setError(null); setMsg(null);
    await apiFetch(`/api/v1/methodologies/${id}/load-sfb-benchmark`, { method: "POST" });
    setMsg("Loaded SFB Industry Benchmark (Inherent 100.00% / Control 100.00%).");
    load();
  }

  async function uploadMinutes(file: File | null) {
    if (!file || !active) return;
    setError(null); setMsg(null); setUploadingPdf(true);
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${apiBase}/api/v1/methodologies/${active.id}/upload-minutes`, {
        method: "POST",
        credentials: "include",
        body: fd,
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({} as { detail?: string }));
        throw new Error(body.detail || `Upload failed (HTTP ${res.status})`);
      }
      const data = (await res.json()) as { safe_filename: string; sha256: string };
      setPdfUrl(`upload://${data.safe_filename}`);
      setMsg(`Minutes PDF verified (SHA-256: ${data.sha256.slice(0, 12)}…)`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Minutes PDF upload failed.");
    } finally {
      setUploadingPdf(false);
    }
  }

  async function lockMth(e: React.FormEvent) {
    e.preventDefault();
    if (!active) return;
    setError(null); setMsg(null);
    try {
      await apiFetch(`/api/v1/methodologies/${active.id}/lock`, {
        method: "POST",
        body: JSON.stringify({
          acb_resolution_date: resDate,
          acb_reference_number: refNo,
          acb_minutes_pdf_url: pdfUrl,
        }),
      });
      setMsg(`Locked ${active.display_id} (ACB Approved).`);
      setResDate(""); setRefNo(""); setPdfUrl("");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to lock methodology.");
    }
  }

  async function cloneMth(id: number) {
    setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ id: number; display_id: string; version: number }>(`/api/v1/methodologies/${id}/clone`, { method: "POST" });
      setMsg(`Cloned to ${res.display_id} (v${res.version}.0 DRAFT).`);
      setSelectedId(res.id);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to clone methodology.");
    }
  }

  const active = rows.find((r) => r.id === selectedId) ?? rows[0] ?? null;

  return (
    <AppShell>
      <PageHeader
        title="RBIA Methodology & ACB Approval Lock"
        code="MTH-YYYY-000000001"
        subtitle="9 mandatory RBI Paragraph 22 parameters • Maker-Checker-ACB Lock • Open High (H) OBS metric • Versioned immutability."
        actions={
          rows.length > 0 ? (
            <select value={active?.id ?? ""} onChange={(e) => setSelectedId(Number(e.target.value))} className="h-9 rounded-lg border border-[#E5E9F0] bg-white px-3 font-mono text-[11px]">
              {rows.map((m) => <option key={m.id} value={m.id}>v{m.version}.0 — {m.display_id} ({m.status})</option>)}
            </select>
          ) : undefined
        }
      />
      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}

      <form onSubmit={createMth} className="mb-4 flex flex-wrap gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-3.5 shadow-sm">
        <input required value={name} onChange={(e) => setName(e.target.value)} placeholder="New Methodology Name (e.g. FY 2026-27 RBIA)" className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-xs" />
        {name.trim() && (
          <button type="button" onClick={() => setName("")} className="h-9 rounded-lg border border-slate-300 bg-white px-4 text-xs font-semibold text-slate-700 hover:bg-slate-50">Cancel</button>
        )}
        <button type="submit" className="h-9 rounded-lg bg-[#0F2540] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Spawn Draft Version</button>
      </form>

      {!active ? (
        <EmptyState title="No methodology versions yet" description="Spawn a DRAFT methodology to configure the 9 RBI Paragraph 22 parameters and load the SFB Industry Benchmark." />
      ) : (
        <div className="space-y-4">
          <div className="grid gap-4 md:grid-cols-3">
            <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="flex items-center justify-between gap-2">
                <IdBadge id={active.display_id} />
                <span className="rounded-full border border-[#E5E9F0] bg-slate-50 px-2.5 py-0.5 font-mono text-[11px] font-bold text-slate-700">{active.status}</span>
              </div>
              <div className="mt-2.5 text-sm font-semibold text-[#0F172A]">v{active.version}.0 — {active.name}</div>
              <button type="button" onClick={() => cloneMth(active.id)} className="mt-3 rounded-lg border border-slate-300 bg-white px-3 py-1 text-[11px] font-semibold text-slate-800 hover:bg-slate-50">
                Clone to v{active.version + 1}.0
              </button>
            </div>
            <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Locked L/M/H Rating Cutoffs</div>
              <div className="mt-2 space-y-1 font-mono text-xs text-slate-800">
                <div>1.00 – 1.66 = Low (L)</div>
                <div>1.67 – 2.33 = Medium (M)</div>
                <div>2.34 – 3.00 = High (H)</div>
              </div>
            </div>
            <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="text-[11px] font-bold uppercase tracking-wider text-slate-500">Board Audit Frequency Policy</div>
              <div className="mt-2 space-y-1 text-xs text-slate-800">
                <div><strong>H / VH / EH:</strong> 12 Months (Annual)</div>
                <div><strong>Medium (M):</strong> 24 Months</div>
                <div><strong>Low (L):</strong> 36 Months (Hard Ceiling)</div>
              </div>
            </div>
          </div>

          {active.status !== "ACB_APPROVED_LOCKED" && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-2.5 text-xs text-amber-900">
              <strong>Pending Approval (Maker-Checker):</strong> {rows.filter((r) => r.status !== "ACB_APPROVED_LOCKED").length} draft version(s) awaiting ACB Approval &amp; Lock.
            </div>
          )}

          {active.status !== "ACB_APPROVED_LOCKED" && (
            <form onSubmit={lockMth} className="grid gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:grid-cols-4">
              <input required type="date" aria-label="ACB Resolution Date" value={resDate} onChange={(e) => setResDate(e.target.value)} className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
              <input required aria-label="ACB Resolution Reference" value={refNo} onChange={(e) => setRefNo(e.target.value)} placeholder="ACB Resolution Ref #" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
              <label className="flex h-9 cursor-pointer items-center justify-center rounded-lg border border-dashed border-slate-300 bg-slate-50 px-3 text-xs font-medium text-slate-700 hover:bg-slate-100">
                <input
                  type="file"
                  accept=".pdf"
                  className="sr-only"
                  onChange={(e) => uploadMinutes(e.target.files?.[0] ?? null)}
                />
                {uploadingPdf ? "Uploading PDF…" : pdfUrl ? "✓ Minutes PDF Uploaded" : "↑ Upload Signed PDF"}
              </label>
              <button disabled={!active.weights_valid || !pdfUrl || uploadingPdf} type="submit" className="h-9 rounded-lg bg-[#0F2540] px-3 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-40">
                Lock Methodology (ACB)
              </button>
            </form>
          )}

          <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E5E9F0] px-5 py-3">
              <div className="flex gap-2">
                <span className={`rounded-md border px-2.5 py-1 font-mono text-xs font-semibold tabular-nums ${active.inherent_sum === "100.00" ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-amber-200 bg-amber-50 text-amber-800"}`}>
                  Inherent Sum: {active.inherent_sum}%
                </span>
                <span className={`rounded-md border px-2.5 py-1 font-mono text-xs font-semibold tabular-nums ${active.control_sum === "100.00" ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-amber-200 bg-amber-50 text-amber-800"}`}>
                  Control Sum: {active.control_sum}%
                </span>
              </div>
              {active.status !== "ACB_APPROVED_LOCKED" && (
                <button type="button" onClick={() => loadBenchmark(active.id)} className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-semibold text-slate-800 hover:bg-slate-50">
                  Load SFB Industry Benchmark
                </button>
              )}
            </div>
            <div className="overflow-x-auto">
              <table className="min-w-full divide-y divide-slate-100 text-xs">
                <thead className="bg-slate-50/70 text-left text-[11px] font-bold uppercase tracking-wider text-slate-500">
                  <tr><th className="px-5 py-2.5">#</th><th className="px-5 py-2.5">RBI Paragraph 22 Parameter</th><th className="px-5 py-2.5">Axis</th><th className="px-5 py-2.5 text-right">Inherent %</th><th className="px-5 py-2.5 text-right">Control %</th><th className="px-5 py-2.5">Mode</th></tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {active.parameters.map((p) => (
                    <tr key={p.param_number} className="hover:bg-slate-50/60">
                      <td className="px-5 py-2.5 font-mono text-slate-500">({p.param_number})</td>
                      <td className="px-5 py-2.5">
                        <div className="font-semibold text-[#0F172A]">{p.parameter_name}</div>
                        <div className="text-[11px] text-slate-500">{p.param_number === 1 ? "Open High (H) OBS Count" : p.rbi_reference}</div>
                      </td>
                      <td className="px-5 py-2.5"><span className="rounded-md border border-[#E5E9F0] bg-slate-50 px-2 py-0.5 font-mono text-[11px]">{p.axis === "INHERENT" ? "Inherent Risk" : "Control Risk"}</span></td>
                      <td className="px-5 py-2.5 text-right font-mono font-semibold tabular-nums">{p.axis === "INHERENT" ? p.weightage_pct : "0.00"}</td>
                      <td className="px-5 py-2.5 text-right font-mono font-semibold tabular-nums">{p.axis === "CONTROL" ? p.weightage_pct : "0.00"}</td>
                      <td className="px-5 py-2.5"><span className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-[11px] text-slate-600">{p.scoring_mode}</span></td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
