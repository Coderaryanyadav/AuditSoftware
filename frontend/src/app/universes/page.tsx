"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface UniversesData {
  causes: { id: number; display_id: string; title: string; category: string }[];
  risks: { id: number; display_id: string; risk_statement: string }[];
  controls: { id: number; display_id: string; control_title: string; control_type: string }[];
  indent_templates: { id: number; display_id: string; title: string }[];
  checklist_templates: { id: number; display_id: string; step_title: string; test_type: string }[];
}

export default function UniversesPage() {
  const [data, setData] = useState<UniversesData | null>(null);
  const [title, setTitle] = useState("");
  const [category, setCategory] = useState("PROCESS");
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<UniversesData>("/api/v1/universes")
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load universes."));
  }

  useEffect(() => { load(); }, []);

  async function addCause(e: React.FormEvent) {
    e.preventDefault();
    await apiFetch("/api/v1/universes/causes", {
      method: "POST",
      body: JSON.stringify({ title, category }),
    });
    setTitle("");
    load();
  }

  const sections = [
    { label: `Causes (CAU)`, count: data?.causes.length ?? 0, rows: (data?.causes ?? []).map((r) => ({ id: r.display_id, text: `${r.title} [${r.category}]` })) },
    { label: `Risks (RSK)`, count: data?.risks.length ?? 0, rows: (data?.risks ?? []).map((r) => ({ id: r.display_id, text: r.risk_statement })) },
    { label: `Controls (CTR)`, count: data?.controls.length ?? 0, rows: (data?.controls ?? []).map((r) => ({ id: r.display_id, text: `${r.control_title} [${r.control_type}]` })) },
    { label: `Templates (IND / CHK)`, count: (data?.indent_templates.length ?? 0) + (data?.checklist_templates.length ?? 0), rows: [
      ...(data?.indent_templates ?? []).map((r) => ({ id: r.display_id, text: r.title })),
      ...(data?.checklist_templates ?? []).map((r) => ({ id: r.display_id, text: `${r.step_title} [${r.test_type}]` })),
    ]},
  ];

  return (
    <AppShell>
      <PageHeader
        title="5 Reusable Master Universes"
        code="CRCIC Chain"
        subtitle="Cause (CAU) → Risk (RSK) → Control (CTR) → Indent Template (IND) → Checklist Template (CHK)."
      />
      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}

      <form onSubmit={addCause} className="mb-4 flex flex-wrap gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
        <input required value={title} onChange={(e) => setTitle(e.target.value)} placeholder="New Master Cause (CAU) title" className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-xs focus:border-[#0F1E33] focus:outline-none" />
        <select value={category} onChange={(e) => setCategory(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
          {["SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"].map((c) => <option key={c} value={c}>{c}</option>)}
        </select>
        <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Add CAU</button>
      </form>

      <div className="grid gap-4 lg:grid-cols-2">
        {sections.map((sec) => (
          <div key={sec.label} className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            <div className="flex items-center justify-between border-b border-[#E5E9F0] bg-slate-50/70 px-4 py-3 text-xs font-semibold text-[#0F172A]">
              <span>{sec.label}</span>
              <span className="rounded-md border border-[#E5E9F0] bg-white px-2 py-0.5 font-mono text-[10px]">{sec.count}</span>
            </div>
            <div className="divide-y divide-slate-100 text-xs">
              {sec.rows.length === 0 ? (
                <div className="p-4">
                  <EmptyState title={`No ${sec.label} yet`} description="Add records here or promote inline entries from an Audit Workspace (AUD)." />
                </div>
              ) : (
                sec.rows.map((r) => (
                  <div key={r.id} className="flex items-center justify-between gap-2 px-4 py-2.5 hover:bg-slate-50/60">
                    <span className="truncate font-medium text-slate-800">{r.text}</span>
                    <IdBadge id={r.id} />
                  </div>
                ))
              )}
            </div>
          </div>
        ))}
      </div>
    </AppShell>
  );
}
