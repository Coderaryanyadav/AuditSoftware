"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface CauseRow {
  id: number;
  display_id: string;
  title: string;
  category: string;
  status?: string;
}

interface RiskRow {
  id: number;
  display_id: string;
  risk_event?: string;
  potential_consequence?: string;
  risk_statement: string;
  cause_id: number | null;
}

interface ControlRow {
  id: number;
  display_id: string;
  control_title: string;
  control_type: string;
  automation_level?: string;
  cause_id: number | null;
  risk_id: number | null;
}

interface IndentTemplateRow {
  id: number;
  display_id: string;
  title: string;
  request_description?: string;
  control_id: number | null;
}

interface ChecklistTemplateRow {
  id: number;
  display_id: string;
  step_title: string;
  test_type: string;
  control_id: number | null;
}

interface UniversesData {
  counts?: {
    causes: number;
    risks: number;
    controls: number;
    indent_templates: number;
    checklist_templates: number;
  };
  filtered_counts?: {
    causes: number;
    risks: number;
    controls: number;
    indent_templates: number;
    checklist_templates: number;
  };
  causes: CauseRow[];
  risks: RiskRow[];
  controls: ControlRow[];
  indent_templates: IndentTemplateRow[];
  checklist_templates: ChecklistTemplateRow[];
}

const PAGE_SIZE = 10;

type TabKey = "CAU" | "RSK" | "CTR" | "IND" | "CHK";

const TABS: { key: TabKey; label: string; badge: string }[] = [
  { key: "CAU", label: "Causes (CAU)", badge: "CAU" },
  { key: "RSK", label: "Risks (RSK)", badge: "RSK" },
  { key: "CTR", label: "Controls (CTR)", badge: "CTR" },
  { key: "IND", label: "Indent Templates (IND)", badge: "IND" },
  { key: "CHK", label: "Checklist Templates (CHK)", badge: "CHK" },
];

export default function UniversesPage() {
  const [data, setData] = useState<UniversesData | null>(null);
  const [activeTab, setActiveTab] = useState<TabKey>("RSK");
  const [page, setPage] = useState(1);
  const [searchQ, setSearchQ] = useState("");
  const [domainFilter, setDomainFilter] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  // CAU form
  const [cauTitle, setCauTitle] = useState("");
  const [cauDesc, setCauDesc] = useState("");
  const [cauCategory, setCauCategory] = useState("PROCESS");

  // RSK form (strictly separated Risk Event + Consequence -> auto-generated Risk Statement)
  const [rskCauseId, setRskCauseId] = useState<string>("");
  const [rskEvent, setRskEvent] = useState("");
  const [rskConsequence, setRskConsequence] = useState("");

  // CTR form (maps directly to Cause CAU)
  const [ctrCauseId, setCtrCauseId] = useState<string>("");
  const [ctrTitle, setCtrTitle] = useState("");
  const [ctrDesc, setCtrDesc] = useState("");
  const [ctrType, setCtrType] = useState("PREVENTIVE");
  const [ctrAuto, setCtrAuto] = useState("MANUAL");

  // IND template form
  const [indCtrId, setIndCtrId] = useState<string>("");
  const [indTitle, setIndTitle] = useState("");
  const [indDesc, setIndDesc] = useState("");

  // CHK template form
  const [chkCtrId, setChkCtrId] = useState<string>("");
  const [chkTitle, setChkTitle] = useState("");
  const [chkProcedure, setChkProcedure] = useState("");
  const [chkType, setChkType] = useState("TOE");

  function load(nextQ?: string, nextDomain?: string, nextPage?: number) {
    const p = Math.max(1, nextPage ?? page);
    const qs = new URLSearchParams({
      limit: String(PAGE_SIZE),
      offset: String((p - 1) * PAGE_SIZE),
    });
    const qVal = (nextQ ?? searchQ).trim();
    const dVal = (nextDomain ?? domainFilter).trim();
    if (qVal) qs.set("q", qVal);
    if (dVal) qs.set("domain", dVal);
    apiFetch<UniversesData>(`/api/v1/universes?${qs.toString()}`)
      .then(setData)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load universes."));
  }

  useEffect(() => {
    load(searchQ, domainFilter, page);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [domainFilter, page]);

  const causeById = new Map((data?.causes ?? []).map((c) => [c.id, c]));
  const riskById = new Map((data?.risks ?? []).map((r) => [r.id, r]));
  const controlById = new Map((data?.controls ?? []).map((c) => [c.id, c]));

  const generatedStatement =
    rskEvent.trim() && rskConsequence.trim()
      ? `Risk of ${rskConsequence.trim()} due to ${rskEvent.trim()}`
      : "";

  async function addCause(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string }>("/api/v1/universes/causes", {
        method: "POST",
        body: JSON.stringify({
          title: cauTitle,
          description: cauDesc.trim() || null,
          category: cauCategory,
        }),
      });
      setCauTitle("");
      setCauDesc("");
      setMsg(`Created Master Cause ${res.display_id}`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create cause.");
    }
  }

  async function addRisk(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string; risk_statement: string }>("/api/v1/universes/risks", {
        method: "POST",
        body: JSON.stringify({
          cause_id: rskCauseId ? Number(rskCauseId) : null,
          risk_event: rskEvent,
          potential_consequence: rskConsequence,
        }),
      });
      setRskEvent("");
      setRskConsequence("");
      setRskCauseId("");
      setMsg(`Created ${res.display_id}: "${res.risk_statement}"`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create risk.");
    }
  }

  async function addControl(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string }>("/api/v1/universes/controls", {
        method: "POST",
        body: JSON.stringify({
          cause_id: ctrCauseId ? Number(ctrCauseId) : null,
          control_title: ctrTitle,
          control_description: ctrDesc,
          control_type: ctrType,
          automation_level: ctrAuto,
        }),
      });
      setCtrTitle("");
      setCtrDesc("");
      setCtrCauseId("");
      setMsg(`Created Master Control ${res.display_id}`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create control.");
    }
  }

  async function addIndentTemplate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string }>("/api/v1/universes/indents", {
        method: "POST",
        body: JSON.stringify({
          control_id: indCtrId ? Number(indCtrId) : null,
          title: indTitle,
          request_description: indDesc,
        }),
      });
      setIndTitle("");
      setIndDesc("");
      setIndCtrId("");
      setMsg(`Created Indent Template ${res.display_id}`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create indent template.");
    }
  }

  async function addChecklistTemplate(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string }>("/api/v1/universes/checklists", {
        method: "POST",
        body: JSON.stringify({
          control_id: chkCtrId ? Number(chkCtrId) : null,
          step_title: chkTitle,
          test_procedure: chkProcedure,
          test_type: chkType,
        }),
      });
      setChkTitle("");
      setChkProcedure("");
      setChkCtrId("");
      setMsg(`Created Checklist Template ${res.display_id}`);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create checklist template.");
    }
  }

  const counts: Record<TabKey, number> = {
    CAU: data?.counts?.causes ?? data?.causes.length ?? 0,
    RSK: data?.counts?.risks ?? data?.risks.length ?? 0,
    CTR: data?.counts?.controls ?? data?.controls.length ?? 0,
    IND: data?.counts?.indent_templates ?? data?.indent_templates.length ?? 0,
    CHK: data?.counts?.checklist_templates ?? data?.checklist_templates.length ?? 0,
  };

  const filteredCounts: Record<TabKey, number> = {
    CAU: data?.filtered_counts?.causes ?? counts.CAU,
    RSK: data?.filtered_counts?.risks ?? counts.RSK,
    CTR: data?.filtered_counts?.controls ?? counts.CTR,
    IND: data?.filtered_counts?.indent_templates ?? counts.IND,
    CHK: data?.filtered_counts?.checklist_templates ?? counts.CHK,
  };

  const totalForTab = filteredCounts[activeTab];
  const totalPages = Math.max(1, Math.ceil(totalForTab / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);

  function buildPageNumbers(cur: number, total: number): (number | "...")[] {
    if (total <= 7) return Array.from({ length: total }, (_, i) => i + 1);
    const pages: (number | "...")[] = [1];
    if (cur > 3) pages.push("...");
    for (let p = Math.max(2, cur - 1); p <= Math.min(total - 1, cur + 1); p++) {
      pages.push(p);
    }
    if (cur < total - 2) pages.push("...");
    pages.push(total);
    return pages;
  }

  return (
    <AppShell>
      <PageHeader
        title="Library (CRCIC Chain)"
        code="CAU → CTR → IND / CHK"
        subtitle="Cause (CAU) → Controls (CTR) mapped directly to Causes, plus Risks (RSK) and Audit Templates (IND/CHK)."
      />
      {error && <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}

      {/* Simple Filter Bar */}
      <div className="mb-3 flex flex-wrap items-center gap-2 rounded-xl border border-[#E5E9F0] bg-white p-3 shadow-sm">
        <input
          value={searchQ}
          onChange={(e) => setSearchQ(e.target.value)}
          onKeyDown={(e) => {
            if (e.key === "Enter") {
              setPage(1);
              load(e.currentTarget.value, domainFilter, 1);
            }
          }}
          placeholder="Search causes, risks, controls, templates, or ID…"
          className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-xs focus:border-[#0F1E33] focus:outline-none"
        />
        <select
          aria-label="Filter by Cybersecurity Domain A–Z"
          value={domainFilter}
          onChange={(e) => { setDomainFilter(e.target.value); setPage(1); }}
          className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
        >
          <option value="">All Domains (A–Z + Bank)</option>
          {"ABCDEFGHIJKLMNOPQRSTUVWXYZ".split("").map((letter) => (
            <option key={letter} value={letter}>Domain [{letter}]</option>
          ))}
        </select>
        <button type="button" onClick={() => { setPage(1); load(searchQ, domainFilter, 1); }} className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">
          Search
        </button>
        {(searchQ || domainFilter) && (
          <button
            type="button"
            onClick={() => { setSearchQ(""); setDomainFilter(""); setPage(1); load("", "", 1); }}
            className="h-9 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-600 hover:bg-slate-50"
          >
            Clear
          </button>
        )}
      </div>

      {/* 5-Tab Switcher matching Reference UI */}
      <div className="mb-4 flex flex-wrap gap-2">
        {TABS.map((t) => {
          const active = activeTab === t.key;
          return (
            <button
              key={t.key}
              type="button"
              onClick={() => { setActiveTab(t.key); setPage(1); setError(null); setMsg(null); }}
              className={`inline-flex items-center gap-2 rounded-lg px-3.5 py-2 text-xs font-semibold transition-colors ${
                active
                  ? "bg-[#0F1E33] text-white shadow-sm"
                  : "border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              <span>{t.label}</span>
              <span
                className={`rounded px-1.5 py-0.5 font-mono text-[10px] tabular-nums ${
                  active ? "bg-white/15 text-sky-200" : "bg-slate-100 text-slate-600"
                }`}
              >
                {counts[t.key]}
              </span>
            </button>
          );
        })}
      </div>

      {/* TAB 1: CAUSES (CAU) */}
      {activeTab === "CAU" && (
        <div className="space-y-4">
          <form onSubmit={addCause} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <div className="mb-3 text-[11px] font-bold uppercase tracking-wider text-slate-500">+ Add Master Cause (CAU) Record</div>
            <div className="grid gap-2.5 sm:grid-cols-4">
              <input required value={cauTitle} onChange={(e) => setCauTitle(e.target.value)} placeholder="Cause title (underlying vulnerability / control weakness)" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px] focus:border-[#0F1E33] focus:outline-none sm:col-span-2" />
              <select value={cauCategory} onChange={(e) => setCauCategory(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                {["SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"].map((c) => <option key={c} value={c}>{c}</option>)}
              </select>
              <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Add CAU</button>
              <input value={cauDesc} onChange={(e) => setCauDesc(e.target.value)} placeholder="Optional description / root-cause guidance" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px] focus:border-[#0F1E33] focus:outline-none sm:col-span-4" />
            </div>
          </form>
          <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-4 py-2.5 text-xs font-semibold text-[#0F172A]">
              Master Causes Library (CAU) — {counts.CAU} records
            </div>
            <div className="divide-y divide-slate-100">
              {counts.CAU === 0 ? (
                <div className="p-4"><EmptyState title="No Master Causes yet" description="Add underlying vulnerabilities (CAU) above to anchor your risk taxonomy." /></div>
              ) : (
                data?.causes.map((c) => (
                  <div key={c.display_id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-[13px] hover:bg-slate-50/60">
                    <div className="min-w-0">
                      <span className="font-medium text-slate-900">{c.title}</span>
                      <span className="ml-2 rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-slate-600">{c.category}</span>
                    </div>
                    <IdBadge id={c.display_id} />
                  </div>
                ))
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 2: RISKS (RSK) */}
      {activeTab === "RSK" && (
        <div className="space-y-4">
          <form onSubmit={addRisk} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <div className="mb-3 text-[11px] font-bold uppercase tracking-wider text-slate-500">+ Add Master RSK Record</div>
            <div className="grid gap-3 sm:grid-cols-3">
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">Upstream Cause (CAU)</label>
                <select value={rskCauseId} onChange={(e) => setRskCauseId(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                  <option value="">— Optional Link to CAU —</option>
                  {(data?.causes ?? []).map((c) => (
                    <option key={c.id} value={c.id}>{c.display_id} — {c.title}</option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">Risk Event (Short Title) *</label>
                <input required value={rskEvent} onChange={(e) => setRskEvent(e.target.value)} placeholder="e.g. Unauthorized CBS Emergency Deployment" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-[13px] focus:border-[#0F1E33] focus:outline-none" />
              </div>
              <div>
                <label className="mb-1 block text-[11px] font-semibold text-slate-600">Consequence / Impact *</label>
                <input required value={rskConsequence} onChange={(e) => setRskConsequence(e.target.value)} placeholder="e.g. CBS downtime or customer ledger corruption" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-[13px] focus:border-[#0F1E33] focus:outline-none" />
              </div>
            </div>
            {generatedStatement && (
              <div className="mt-3 rounded-lg border border-sky-200 bg-sky-50 px-3 py-2 text-xs text-sky-950">
                <span className="font-semibold">Auto-Generated Risk Statement:</span> &ldquo;{generatedStatement}&rdquo;
              </div>
            )}
            <div className="mt-3 flex justify-end">
              <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Add Master RSK</button>
            </div>
          </form>

          <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-4 py-2.5 text-xs font-semibold text-[#0F172A]">
              Master Risks Library (RSK) — {counts.RSK} records
            </div>
            <div className="divide-y divide-slate-100">
              {counts.RSK === 0 ? (
                <div className="p-4"><EmptyState title="No Master Risks yet" description="Link a Cause (CAU) and enter Risk Event + Consequence/Impact above." /></div>
              ) : (
                data?.risks.map((r) => {
                  const parentCause = r.cause_id ? causeById.get(r.cause_id) : null;
                  return (
                    <div key={r.display_id} className="px-4 py-3 text-[13px] hover:bg-slate-50/60">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="flex flex-wrap items-center gap-2">
                          <IdBadge id={r.display_id} />
                          {parentCause && (
                            <span className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-mono text-[10px] font-medium text-slate-600">
                              ← {parentCause.display_id}
                            </span>
                          )}
                        </div>
                      </div>
                      <p className="mt-1.5 font-medium text-slate-900">{r.risk_statement}</p>
                      {(r.risk_event || r.potential_consequence) && (
                        <div className="mt-1 flex flex-wrap gap-4 text-[11px] text-slate-500">
                          {r.risk_event && <span><strong className="text-slate-700">Event:</strong> {r.risk_event}</span>}
                          {r.potential_consequence && <span><strong className="text-slate-700">Impact:</strong> {r.potential_consequence}</span>}
                        </div>
                      )}
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 3: CONTROLS (CTR) */}
      {activeTab === "CTR" && (
        <div className="space-y-4">
          <form onSubmit={addControl} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <div className="mb-3 text-[11px] font-bold uppercase tracking-wider text-slate-500">+ Add Master Control (CTR) Record</div>
            <div className="grid gap-2.5 sm:grid-cols-4">
              <select value={ctrCauseId} onChange={(e) => setCtrCauseId(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                <option value="">— Link to Cause (CAU) —</option>
                {(data?.causes ?? []).map((c) => <option key={c.id} value={c.id}>{c.display_id} — {c.title.slice(0, 48)}</option>)}
              </select>
              <input required value={ctrTitle} onChange={(e) => setCtrTitle(e.target.value)} placeholder="Control Title" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px]" />
              <select value={ctrType} onChange={(e) => setCtrType(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                <option value="PREVENTIVE">PREVENTIVE</option>
                <option value="DETECTIVE">DETECTIVE</option>
                <option value="CORRECTIVE">CORRECTIVE</option>
              </select>
              <select value={ctrAuto} onChange={(e) => setCtrAuto(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                <option value="MANUAL">MANUAL</option>
                <option value="SEMI_AUTOMATED">SEMI_AUTOMATED</option>
                <option value="AUTOMATED">AUTOMATED</option>
              </select>
              <input required value={ctrDesc} onChange={(e) => setCtrDesc(e.target.value)} placeholder="Control description & frequency" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px] sm:col-span-3" />
              <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Add CTR</button>
            </div>
          </form>
          <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-4 py-2.5 text-xs font-semibold text-[#0F172A]">
              Master Controls Library (CTR) — {counts.CTR} records
            </div>
            <div className="divide-y divide-slate-100">
              {counts.CTR === 0 ? (
                <div className="p-4"><EmptyState title="No Master Controls yet" description="Add preventive, detective, or corrective controls mapped to Causes (CAU)." /></div>
              ) : (
                data?.controls.map((c) => {
                  const parentCause = c.cause_id ? causeById.get(c.cause_id) : null;
                  return (
                    <div key={c.display_id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-[13px] hover:bg-slate-50/60">
                      <div className="min-w-0">
                        <span className="font-medium text-slate-900">{c.control_title}</span>
                        <span className="ml-2 rounded border border-emerald-200 bg-emerald-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-800">{c.control_type}</span>
                        {c.automation_level && <span className="ml-1.5 rounded border border-slate-200 bg-slate-50 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">{c.automation_level}</span>}
                        {parentCause && <span className="ml-2 font-mono text-[10px] text-slate-500">← {parentCause.display_id}</span>}
                      </div>
                      <IdBadge id={c.display_id} />
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 4: INDENT TEMPLATES (IND) */}
      {activeTab === "IND" && (
        <div className="space-y-4">
          <form onSubmit={addIndentTemplate} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <div className="mb-3 text-[11px] font-bold uppercase tracking-wider text-slate-500">+ Add Indent Template (IND)</div>
            <div className="grid gap-2.5 sm:grid-cols-4">
              <select value={indCtrId} onChange={(e) => setIndCtrId(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                <option value="">— Optional Link to CTR —</option>
                {(data?.controls ?? []).map((c) => <option key={c.id} value={c.id}>{c.display_id} — {c.control_title}</option>)}
              </select>
              <input required value={indTitle} onChange={(e) => setIndTitle(e.target.value)} placeholder="Indent / PBC Request Title" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px]" />
              <input required value={indDesc} onChange={(e) => setIndDesc(e.target.value)} placeholder="Evidence required from auditee" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px]" />
              <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Add IND</button>
            </div>
          </form>
          <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-4 py-2.5 text-xs font-semibold text-[#0F172A]">
              Indent / PBC Templates (IND) — {counts.IND} records
            </div>
            <div className="divide-y divide-slate-100">
              {counts.IND === 0 ? (
                <div className="p-4"><EmptyState title="No Indent Templates yet" description="Define reusable PBC evidence requests linked to controls (CTR)." /></div>
              ) : (
                data?.indent_templates.map((i) => {
                  const parentCtr = i.control_id ? controlById.get(i.control_id) : null;
                  return (
                    <div key={i.display_id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-[13px] hover:bg-slate-50/60">
                      <div className="min-w-0">
                        <div className="font-medium text-slate-900">{i.title}</div>
                        {i.request_description && <div className="text-[11px] text-slate-500">{i.request_description}</div>}
                        {parentCtr && <span className="font-mono text-[10px] text-slate-500">← {parentCtr.display_id}</span>}
                      </div>
                      <IdBadge id={i.display_id} />
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}

      {/* TAB 5: CHECKLIST TEMPLATES (CHK) */}
      {activeTab === "CHK" && (
        <div className="space-y-4">
          <form onSubmit={addChecklistTemplate} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <div className="mb-3 text-[11px] font-bold uppercase tracking-wider text-slate-500">+ Add Checklist Template (CHK)</div>
            <div className="grid gap-2.5 sm:grid-cols-4">
              <select value={chkCtrId} onChange={(e) => setChkCtrId(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                <option value="">— Optional Link to CTR —</option>
                {(data?.controls ?? []).map((c) => <option key={c.id} value={c.id}>{c.display_id} — {c.control_title}</option>)}
              </select>
              <input required value={chkTitle} onChange={(e) => setChkTitle(e.target.value)} placeholder="Test Step Title" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px]" />
              <select value={chkType} onChange={(e) => setChkType(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-[13px]">
                <option value="TOD">TOD (Test of Design)</option>
                <option value="TOE">TOE (Test of Effectiveness)</option>
                <option value="SUBSTANTIVE">SUBSTANTIVE</option>
              </select>
              <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Add CHK</button>
              <input required value={chkProcedure} onChange={(e) => setChkProcedure(e.target.value)} placeholder="Detailed audit test procedure" className="h-9 rounded-lg border border-slate-300 px-3 text-[13px] sm:col-span-4" />
            </div>
          </form>
          <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-4 py-2.5 text-xs font-semibold text-[#0F172A]">
              Checklist Templates (CHK) — {counts.CHK} records
            </div>
            <div className="divide-y divide-slate-100">
              {counts.CHK === 0 ? (
                <div className="p-4"><EmptyState title="No Checklist Templates yet" description="Define reusable ToD/ToE/Substantive test steps linked to controls (CTR)." /></div>
              ) : (
                data?.checklist_templates.map((c) => {
                  const parentCtr = c.control_id ? controlById.get(c.control_id) : null;
                  return (
                    <div key={c.display_id} className="flex flex-wrap items-center justify-between gap-2 px-4 py-3 text-[13px] hover:bg-slate-50/60">
                      <div className="min-w-0">
                        <span className="font-medium text-slate-900">{c.step_title}</span>
                        <span className="ml-2 rounded border border-sky-200 bg-sky-50 px-1.5 py-0.5 font-mono text-[10px] font-semibold text-sky-800">{c.test_type}</span>
                        {parentCtr && <span className="ml-2 font-mono text-[10px] text-slate-500">← {parentCtr.display_id}</span>}
                      </div>
                      <IdBadge id={c.display_id} />
                    </div>
                  );
                })
              )}
            </div>
          </div>
        </div>
      )}
      {/* Numbered Pagination Bar */}
      {totalForTab > 0 && (
        <div className="sticky bottom-3 z-20 mt-4 flex flex-wrap items-center justify-between gap-3 rounded-xl border border-[#DCE3EC] bg-white/95 px-4 py-2.5 text-xs shadow-md backdrop-blur-sm">
          <div className="font-mono text-[11px] text-slate-600">
            Showing{" "}
            <strong className="text-[#0F172A]">
              {(safePage - 1) * PAGE_SIZE + 1}–{Math.min(safePage * PAGE_SIZE, totalForTab)}
            </strong>{" "}
            of <strong className="text-[#0F172A]">{totalForTab}</strong> records (Page {safePage} of {totalPages})
          </div>
          <div className="flex flex-wrap items-center gap-1">
            <button
              type="button"
              disabled={safePage <= 1}
              onClick={() => setPage((p) => Math.max(1, p - 1))}
              className="h-8 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              ← Prev
            </button>
            {buildPageNumbers(safePage, totalPages).map((num, idx) =>
              num === "..." ? (
                <span key={`gap-${idx}`} className="px-1.5 font-mono text-slate-400">
                  …
                </span>
              ) : (
                <button
                  key={num}
                  type="button"
                  onClick={() => setPage(num)}
                  className={`h-8 min-w-[32px] rounded-lg border px-2 font-mono text-xs font-semibold transition-colors ${
                    num === safePage
                      ? "border-[#0F1E33] bg-[#0F1E33] text-white"
                      : "border-slate-200 bg-white text-slate-700 hover:bg-slate-50"
                  }`}
                >
                  {num}
                </button>
              )
            )}
            <button
              type="button"
              disabled={safePage >= totalPages}
              onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
              className="h-8 rounded-lg border border-slate-300 bg-white px-2.5 text-xs font-semibold text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
            >
              Next →
            </button>
          </div>
        </div>
      )}
    </AppShell>
  );
}
