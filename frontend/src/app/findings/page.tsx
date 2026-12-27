"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface AuditRow { id: number; display_id: string; audit_title: string; }
interface PendingExt { id: number; display_id: string; action_display_id: string; observation_display_id: string; requested_by_email: string; old_target_date: string; new_target_date: string; justification: string; }
interface ObsRow {
  id: number; display_id: string; audit_id: number; title: string; severity: string; status: string;
  criteria_condition?: string; recommendation?: string;
  scope_risk_display_id?: string | null; risk_statement?: string | null; potential_consequence?: string | null;
  inherent_matrix_cell?: string | null; residual_matrix_cell?: string | null;
  observation_owner_email: string; due_date: string | null; extension_count: number;
  actions: { id: number; display_id: string; action_description: string; status: string; target_date: string }[];
  rcas?: { id: number; display_id: string; category: string; why_summary: string; promoted_cause_display_id: string | null }[];
}

export default function FindingsPage() {
  const [rows, setRows] = useState<ObsRow[]>([]);
  const [audits, setAudits] = useState<AuditRow[]>([]);
  const [pendingExts, setPendingExts] = useState<PendingExt[]>([]);
  const [selectedAuditId, setSelectedAuditId] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [showObsForm, setShowObsForm] = useState(false);
  const [obsTitle, setObsTitle] = useState("");
  const [obsCriteria, setObsCriteria] = useState("");
  const [obsRec, setObsRec] = useState("");
  const [obsSeverity, setObsSeverity] = useState<"H" | "M" | "L">("M");
  const [obsOwner, setObsOwner] = useState("");
  const [obsWorkpaper, setObsWorkpaper] = useState("");
  const [actObsId, setActObsId] = useState<number | null>(null);
  const [actDesc, setActDesc] = useState("");
  const [actOwner, setActOwner] = useState("");
  const [actDept, setActDept] = useState("");
  const [actDate, setActDate] = useState("");

  async function refresh() {
    const [o, a, ex] = await Promise.all([
      apiFetch<ObsRow[]>("/api/v1/observations"),
      apiFetch<AuditRow[]>("/api/v1/audits"),
      apiFetch<PendingExt[]>("/api/v1/extensions/pending").catch(() => []),
    ]);
    setRows(o);
    setAudits(a);
    setPendingExts(ex);
    if (!selectedAuditId && a.length > 0) setSelectedAuditId(a[0].id);
  }

  async function decideExtension(extId: number, decision: "APPROVED" | "REJECTED") {
    setError(null); setMsg(null);
    try {
      await apiFetch(`/api/v1/extensions/${extId}/decide`, { method: "POST", body: JSON.stringify({ decision }) });
      setMsg(`Extension ${decision.toLowerCase()} and logged in audit trail.`);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not decide extension.");
    }
  }

  useEffect(() => {
    refresh().catch((err) => setError(err instanceof Error ? err.message : "Failed to load observations."));
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function createObs(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedAuditId) return;
    setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string }>("/api/v1/observations", {
        method: "POST",
        body: JSON.stringify({
          audit_id: selectedAuditId,
          title: obsTitle,
          criteria_condition: obsCriteria,
          recommendation: obsRec,
          severity: obsSeverity,
          observation_owner_email: obsOwner,
          raising_workpaper_url: obsWorkpaper,
        }),
      });
      setShowObsForm(false);
      setObsTitle(""); setObsCriteria(""); setObsRec(""); setObsOwner(""); setObsWorkpaper("");
      setMsg(`Raised Observation ${res.display_id}`);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to raise observation.");
    }
  }

  async function createAct(e: React.FormEvent) {
    e.preventDefault();
    if (!actObsId) return;
    setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string }>(`/api/v1/observations/${actObsId}/actions`, {
        method: "POST",
        body: JSON.stringify({
          action_description: actDesc,
          action_owner_email: actOwner,
          department: actDept,
          target_date: actDate,
        }),
      });
      setActObsId(null);
      setActDesc(""); setActOwner(""); setActDept(""); setActDate("");
      setMsg(`Added Action Plan ${res.display_id}`);
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add action plan.");
    }
  }

  return (
    <AppShell>
      <div className="mb-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#E5E9F0] bg-white px-5 py-4 shadow-sm">
        <div>
          <h1 className="text-base font-semibold text-[#0F172A]">Findings (OBS/ACT), 100-Point Rating &amp; Multi-Format Reports</h1>
          <p className="mt-0.5 text-xs text-slate-500">Strictly 3-level ratings (H / M / L) • 100% Roll-Up Lock • Numbered strictly as AUD-YYYY-000000001.</p>
        </div>
        <div className="flex flex-wrap items-center gap-2 text-xs">
          <select
            value={selectedAuditId ?? ""}
            onChange={(e) => setSelectedAuditId(Number(e.target.value) || null)}
            className="h-8 rounded-lg border border-[#E5E9F0] bg-white px-2.5 font-mono text-[11px]"
          >
            {audits.length === 0 && <option value="">No audits</option>}
            {audits.map((a) => <option key={a.id} value={a.id}>{a.display_id}</option>)}
          </select>
          <button type="button" onClick={() => setShowObsForm((v) => !v)} className="rounded-lg border border-[#E5E9F0] bg-white px-3 py-1.5 font-semibold text-[#0F172A] hover:bg-slate-50">+ Raise OBS</button>
          <a href={selectedAuditId ? `${API_BASE}/api/v1/audits/${selectedAuditId}/report/pptx` : "#"} className="rounded-lg bg-[#EA580C] px-3 py-1.5 font-semibold text-white hover:bg-[#C2410C]">↓ PPTX</a>
          <a href={selectedAuditId ? `${API_BASE}/api/v1/audits/${selectedAuditId}/report/docx` : "#"} className="rounded-lg bg-[#1D4ED8] px-3 py-1.5 font-semibold text-white hover:bg-[#1E40AF]">↓ DOCX</a>
          <a href={selectedAuditId ? `${API_BASE}/api/v1/audits/${selectedAuditId}/report/pdf` : "#"} className="rounded-lg bg-[#0F1E33] px-3 py-1.5 font-semibold text-white hover:bg-[#1E324B]">↓ PDF</a>
        </div>
      </div>

      {error && <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2 text-xs text-emerald-800">{msg}</div>}

      {pendingExts.length > 0 && (
        <div className="mb-4 space-y-2 rounded-xl border border-amber-200 bg-amber-50/70 p-4 text-xs text-amber-950">
          <div className="font-semibold">Pending Due-Date Extensions ({pendingExts.length}) — Maker-Checker Approval</div>
          {pendingExts.map((ex) => (
            <div key={ex.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-amber-200 bg-white px-3 py-2">
              <div>
                <span className="font-mono font-semibold">{ex.action_display_id}</span> ({ex.observation_display_id}): {ex.old_target_date} → <strong>{ex.new_target_date}</strong> · {ex.justification}
              </div>
              <div className="flex gap-1.5">
                <button type="button" onClick={() => decideExtension(ex.id, "APPROVED")} className="rounded bg-emerald-700 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-800">Approve</button>
                <button type="button" onClick={() => decideExtension(ex.id, "REJECTED")} className="rounded border border-rose-300 bg-rose-50 px-2.5 py-1 text-[11px] font-semibold text-rose-800 hover:bg-rose-100">Reject</button>
              </div>
            </div>
          ))}
        </div>
      )}

      {showObsForm && (
        <form onSubmit={createObs} className="mb-4 grid gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:grid-cols-2">
          <div className="flex items-center justify-between sm:col-span-2">
            <h3 className="text-xs font-semibold text-[#0F172A]">Raise New Observation (OBS)</h3>
            <button type="button" onClick={() => setShowObsForm(false)} className="rounded-lg border border-slate-300 bg-white px-3 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50">Cancel</button>
          </div>
          <input required value={obsTitle} onChange={(e) => setObsTitle(e.target.value)} placeholder="Observation Title" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          <select value={obsSeverity} onChange={(e) => setObsSeverity(e.target.value as "H" | "M" | "L")} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
            <option value="H">H — High</option>
            <option value="M">M — Medium</option>
            <option value="L">L — Low</option>
          </select>
          <input required value={obsCriteria} onChange={(e) => setObsCriteria(e.target.value)} placeholder="Criteria & Condition" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          <input required value={obsRec} onChange={(e) => setObsRec(e.target.value)} placeholder="Recommendation" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          <input required type="email" value={obsOwner} onChange={(e) => setObsOwner(e.target.value)} placeholder="Observation Owner Email (Dept Head)" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          <input required value={obsWorkpaper} onChange={(e) => setObsWorkpaper(e.target.value)} placeholder="Raising Workpaper URL / Ref" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] sm:col-span-2">Submit Observation</button>
        </form>
      )}

      <div className="space-y-3">
        {rows.length === 0 ? (
          <div className="rounded-xl border border-[#E5E9F0] bg-white px-5 py-10 text-center text-xs text-slate-500 shadow-sm">
            No observations raised yet. Raise observations from an active Audit Workspace (AUD).
          </div>
        ) : (
          rows.map((o) => (
            <div key={o.display_id} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2.5">
                  <IdBadge id={o.display_id} />
                  <span className={`rounded-full px-2.5 py-0.5 font-mono text-[10px] font-bold ${o.severity === "H" ? "bg-rose-100 text-rose-800" : o.severity === "M" ? "bg-amber-100 text-amber-800" : "bg-emerald-100 text-emerald-800"}`}>{o.severity}</span>
                  <span className="text-[13px] font-semibold text-[#0F172A]">{o.title}</span>
                </div>
                <span className="rounded-full border border-[#E5E9F0] bg-slate-50 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-slate-700">{o.status}</span>
              </div>
              {/* 4-Section Audit Report Structure (Observation → Risk → Impact → RCA) */}
              <div className="mt-3 grid gap-2.5 border-t border-slate-100 pt-3 sm:grid-cols-2">
                <div className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] p-3 text-xs">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-slate-500">1. Observation (Criteria + Condition)</div>
                  <p className="mt-1 text-slate-800">{o.criteria_condition || "Not recorded yet."}</p>
                  {o.recommendation && (
                    <p className="mt-1.5 text-[11px] text-slate-600"><strong className="text-slate-800">Recommendation:</strong> {o.recommendation}</p>
                  )}
                </div>
                <div className="rounded-lg border border-sky-200 bg-sky-50/50 p-3 text-xs">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-[10px] font-bold uppercase tracking-wider text-sky-900">2. Risk (Linked RSK Statement)</span>
                    {o.scope_risk_display_id && <IdBadge id={o.scope_risk_display_id} />}
                  </div>
                  <p className="mt-1 font-medium text-slate-900">
                    {o.risk_statement || "Link this observation to a Scoped Risk (RSK) to display the full risk statement."}
                  </p>
                  {(o.inherent_matrix_cell || o.residual_matrix_cell) && (
                    <div className="mt-1.5 font-mono text-[10px] text-sky-900">
                      Risk Priority Rating: Inherent <strong>{o.inherent_matrix_cell ?? "—"}</strong> → Residual <strong>{o.residual_matrix_cell ?? "—"}</strong>
                    </div>
                  )}
                </div>
                <div className="rounded-lg border border-amber-200 bg-amber-50/50 p-3 text-xs">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-amber-900">3. Impact (Quantified Severity Breakdown)</div>
                  <div className="mt-1 flex flex-wrap gap-1.5 font-mono text-[10px]">
                    <span className="rounded border border-amber-300 bg-white px-2 py-0.5 font-semibold text-amber-900">Rating: {o.severity} ({o.severity === "H" ? "High" : o.severity === "M" ? "Medium" : "Low"})</span>
                    <span className="rounded border border-slate-200 bg-white px-2 py-0.5 text-slate-700">Regulatory</span>
                    <span className="rounded border border-slate-200 bg-white px-2 py-0.5 text-slate-700">Financial</span>
                    <span className="rounded border border-slate-200 bg-white px-2 py-0.5 text-slate-700">Operational / IT</span>
                    <span className="rounded border border-slate-200 bg-white px-2 py-0.5 text-slate-700">Customer</span>
                  </div>
                  {o.potential_consequence && <p className="mt-1.5 text-[11px] text-amber-950">{o.potential_consequence}</p>}
                </div>
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-3 text-xs">
                  <div className="text-[10px] font-bold uppercase tracking-wider text-emerald-900">4. Root Cause Analysis (RCA → CAU)</div>
                  {(o.rcas?.length ?? 0) === 0 ? (
                    <p className="mt-1 text-[11px] text-slate-600">No confirmed RCA logged yet.</p>
                  ) : (
                    <div className="mt-1 space-y-1">
                      {o.rcas?.map((r) => (
                        <div key={r.display_id} className="text-[11px] text-slate-800">
                          <span className="font-mono font-semibold text-emerald-900">{r.display_id}</span> [{r.category}]: {r.why_summary}
                          {r.promoted_cause_display_id && (
                            <span className="ml-1.5 font-mono text-[10px] text-slate-600">← {r.promoted_cause_display_id}</span>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              </div>

              <div className="mt-2.5 flex flex-wrap items-center justify-between gap-2 text-[11px] text-slate-500">
                <div className="flex flex-wrap items-center gap-2">
                  <span>Owner: <span className="font-mono text-slate-700">{o.observation_owner_email}</span></span>
                  <span>· Child ACTs: <span className="font-mono font-semibold text-slate-700">{o.actions.length}</span></span>
                  <span>· Due: <span className="font-mono text-slate-700">{o.due_date ?? "—"}</span></span>
                  {o.extension_count >= 2 && (
                    <span className="rounded-full border border-amber-300 bg-amber-50 px-2 py-0.5 font-mono text-[10px] font-bold text-amber-900">
                      EXT {o.extension_count}× Watchlist
                    </span>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => {
                    const next = actObsId === o.id ? null : o.id;
                    setActObsId(next);
                    setActDesc(""); setActOwner(""); setActDept(""); setActDate("");
                  }}
                  className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium text-slate-700 hover:bg-slate-50"
                >
                  {actObsId === o.id ? "Cancel" : "+ Add ACT"}
                </button>
              </div>
              {actObsId === o.id && (
                <form onSubmit={createAct} className="mt-3 grid gap-2 border-t border-slate-100 pt-3 sm:grid-cols-4">
                  <input required value={actDesc} onChange={(e) => setActDesc(e.target.value)} placeholder="Action plan description" className="h-8 rounded-lg border border-slate-300 px-2.5 text-xs sm:col-span-2" />
                  <input required type="email" value={actOwner} onChange={(e) => setActOwner(e.target.value)} placeholder="Action owner email" className="h-8 rounded-lg border border-slate-300 px-2.5 text-xs" />
                  <input required value={actDept} onChange={(e) => setActDept(e.target.value)} placeholder="Department" className="h-8 rounded-lg border border-slate-300 px-2.5 text-xs" />
                  <input required type="date" value={actDate} onChange={(e) => setActDate(e.target.value)} className="h-8 rounded-lg border border-slate-300 px-2.5 text-xs" />
                  <button type="submit" className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-semibold text-white hover:bg-[#1E324B]">Save ACT</button>
                </form>
              )}
            </div>
          ))
        )}
      </div>
    </AppShell>
  );
}

