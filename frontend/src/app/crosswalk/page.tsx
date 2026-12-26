"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface ClauseRow {
  id: number; display_id: string; framework_name: string; version: string; clause_number: string; clause_title: string; requirement_text: string;
  mapped_controls: { mapping_id: string; control_display_id: string; control_title: string }[];
}

export default function CrosswalkPage() {
  const [frameworks, setFrameworks] = useState<string[]>([]);
  const [clauses, setClauses] = useState<ClauseRow[]>([]);
  const [selectedFw, setSelectedFw] = useState("");
  const [fwName, setFwName] = useState("");
  const [clauseNo, setClauseNo] = useState("");
  const [clauseTitle, setClauseTitle] = useState("");
  const [reqText, setReqText] = useState("");
  const [error, setError] = useState<string | null>(null);

  function load(fw = selectedFw) {
    const qs = fw ? `?framework=${encodeURIComponent(fw)}` : "";
    apiFetch<{ frameworks: string[]; clauses: ClauseRow[] }>(`/api/v1/crosswalk${qs}`)
      .then((res) => { setFrameworks(res.frameworks); setClauses(res.clauses); })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load crosswalk."));
  }

  useEffect(() => { load(); }, []);

  async function addClause(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/v1/crosswalk/clauses", {
      method: "POST",
      body: JSON.stringify({ framework_name: fwName, clause_number: clauseNo, clause_title: clauseTitle, requirement_text: reqText }),
    });
    setClauseNo(""); setClauseTitle(""); setReqText("");
    load();
  }

  return (
    <AppShell>
      <PageHeader
        title='Standards & Regulatory Crosswalk — "Test Once, Comply Many"'
        code="STD / CSM"
        subtitle="Many-to-many bridge (CSM) linking Master Controls (CTR) to clauses (STD)."
        actions={
          <select value={selectedFw} onChange={(e) => { setSelectedFw(e.target.value); load(e.target.value); }} className="h-9 rounded-lg border border-[#E5E9F0] bg-white px-3 text-xs">
            <option value="">All Frameworks</option>
            {frameworks.map((f) => <option key={f} value={f}>{f}</option>)}
          </select>
        }
      />
      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}

      <form onSubmit={addClause} className="mb-4 grid gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:grid-cols-5">
        <input required value={fwName} onChange={(e) => setFwName(e.target.value)} placeholder="Framework (e.g. RBI SFB 2026)" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <input required value={clauseNo} onChange={(e) => setClauseNo(e.target.value)} placeholder="Clause #" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <input required value={clauseTitle} onChange={(e) => setClauseTitle(e.target.value)} placeholder="Clause Title" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <input required value={reqText} onChange={(e) => setReqText(e.target.value)} placeholder="Requirement Text" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-3 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Add STD</button>
      </form>

      {clauses.length === 0 ? (
        <EmptyState title="No regulatory clauses yet" description="Add clauses from RBI SFB Directions 2026, ISO 27001:2022, or DPDPA above." />
      ) : (
        <div className="space-y-3">
          {clauses.map((c) => (
            <div key={c.display_id} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex flex-wrap items-center gap-2">
                  <IdBadge id={c.display_id} />
                  <span className="text-xs font-bold text-[#0F172A]">{c.framework_name}</span>
                  <span className="rounded border border-[#E5E9F0] bg-slate-50 px-2 py-0.5 font-mono text-[10px] text-slate-700">{c.clause_number}</span>
                </div>
                <span className="rounded-full border border-slate-200 bg-slate-50 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-slate-600">
                  {c.mapped_controls.length} Mapped CTR
                </span>
              </div>
              <p className="mt-2 text-xs text-slate-700">{c.requirement_text}</p>
              {c.mapped_controls.length > 0 && (
                <div className="mt-2.5 flex flex-wrap gap-1.5">
                  {c.mapped_controls.map((m) => (
                    <span key={m.mapping_id} className="rounded-md border border-emerald-200 bg-emerald-50 px-2 py-0.5 font-mono text-[10px] font-medium text-emerald-800">
                      {m.control_display_id}: {m.control_title}
                    </span>
                  ))}
                </div>
              )}
            </div>
          ))}
        </div>
      )}
    </AppShell>
  );
}
