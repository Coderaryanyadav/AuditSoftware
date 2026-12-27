"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { RatingBadge } from "@/components/ui/RatingBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface CyberSummary {
  domains: number;
  causes: number;
  risks: number;
  controls: number;
  findings: number;
  checklists: number;
  total_records: number;
  risk_ratings_hml: { H: number; M: number; L: number };
  mapped_risks: number;
  unmitigated_risks: number;
  checklists_assessed: number;
  evidence_gaps: number;
  seed_version: string | null;
}

interface CyberDomainRow {
  code: string;
  title: string;
  section_ref: string;
  description: string;
  causes: number;
  risks: number;
  high_risks: number;
  controls: number;
  findings: number;
  checklists: number;
  checklists_assessed: number;
}

type CyberTab = "causes" | "risks" | "controls" | "findings" | "checklists";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function CybersecurityIntelPage() {
  const [summary, setSummary] = useState<CyberSummary | null>(null);
  const [domains, setDomains] = useState<CyberDomainRow[]>([]);
  const [activeCode, setActiveCode] = useState("A");
  const [tab, setTab] = useState<CyberTab>("risks");
  const [query, setQuery] = useState("");
  const [rating, setRating] = useState("");
  const [nature, setNature] = useState("");
  const [items, setItems] = useState<Record<string, unknown>[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  // Inline checklist response state
  const [evMap, setEvMap] = useState<Record<number, string>>({});

  useEffect(() => {
    Promise.all([
      apiFetch<CyberSummary>("/api/v1/cyber/summary"),
      apiFetch<CyberDomainRow[]>("/api/v1/cyber/domains"),
    ])
      .then(([s, d]) => {
        setSummary(s);
        setDomains(d);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load cybersecurity dataset."));
  }, []);

  function loadDomain() {
    setLoading(true);
    setError(null);
    const qs = new URLSearchParams({ tab, limit: "50" });
    if (query.trim()) qs.set("q", query.trim());
    if (rating && (tab === "risks" || tab === "findings")) qs.set("rating", rating);
    if (nature && tab === "controls") qs.set("nature", nature);
    apiFetch<{ items: Record<string, unknown>[] }>(`/api/v1/cyber/domains/${activeCode}?${qs.toString()}`)
      .then((res) => setItems(res.items))
      .catch((err) => {
        setItems([]);
        setError(err instanceof Error ? err.message : "Failed to load domain records.");
      })
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    loadDomain();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [activeCode, tab, rating, nature]);

  async function submitChecklist(id: number, status: string, eff: string) {
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ checklist_code: string; residual_score: string; residual_rating_hml: string }>(
        `/api/v1/cyber/checklists/${id}/respond`,
        {
          method: "POST",
          body: JSON.stringify({
            assessment_scope: "BANK_WIDE",
            response_status: status,
            effectiveness: eff,
            evidence_url: (evMap[id] ?? "").trim() || null,
          }),
        }
      );
      setMsg(`Saved ${res.checklist_code} — Residual Risk: ${res.residual_score} (${res.residual_rating_hml}).`);
      loadDomain();
      apiFetch<CyberSummary>("/api/v1/cyber/summary").then(setSummary).catch(() => undefined);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to record checklist response.");
    }
  }

  async function exportCsv() {
    setError(null);
    try {
      const res = await fetch(`${API_BASE}/api/v1/cyber/export.csv?domain=${activeCode}`, { credentials: "include" });
      if (!res.ok) throw new Error(`Export failed (HTTP ${res.status})`);
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = `pramaan_cyber_chapter_v_${activeCode}.csv`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to export CSV.");
    }
  }

  const activeDom = domains.find((d) => d.code === activeCode);

  return (
    <AppShell>
      <PageHeader
        title="Chapter V Cybersecurity Intelligence (A–Z)"
        code={summary?.seed_version ? `CYBER-v${summary.seed_version}` : "CHAPTER-V"}
        subtitle="Interconnected Causes → Risks → Controls → Audit Findings → Checklists (Pure Decimal M×F Matrix • Strictly H/M/L)."
        actions={
          <button
            type="button"
            onClick={exportCsv}
            className="h-8 rounded-lg bg-[#0F1E33] px-3.5 text-xs font-semibold text-white hover:bg-[#1E324B]"
          >
            ↓ Export Domain {activeCode} CSV
          </button>
        }
      />

      {error && <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}

      {summary && (
        <div className="mb-4 grid gap-3 sm:grid-cols-3 lg:grid-cols-6">
          {[
            ["Domains", summary.domains, "Sections A–Z"],
            ["Total Records", summary.total_records, `${summary.causes} per type`],
            ["High Risks (H)", summary.risk_ratings_hml.H, `M:${summary.risk_ratings_hml.M} · L:${summary.risk_ratings_hml.L}`],
            ["Unmitigated", summary.unmitigated_risks, `${summary.mapped_risks} mapped`],
            ["CHK Assessed", summary.checklists_assessed, `of ${summary.checklists}`],
            ["Evidence Gaps", summary.evidence_gaps, "Missing proof"],
          ].map(([lbl, val, sub]) => (
            <div key={String(lbl)} className="rounded-xl border border-[#E5E9F0] bg-white p-3.5 shadow-sm">
              <div className="text-[11px] font-medium text-slate-500">{lbl}</div>
              <div className="mt-1 font-mono text-xl font-bold tabular-nums text-[#0F172A]">{String(val)}</div>
              <div className="font-mono text-[10px] text-slate-400">{sub}</div>
            </div>
          ))}
        </div>
      )}

      <div className="grid gap-4 lg:grid-cols-4">
        {/* Domain A–Z Selector */}
        <div className="max-h-[70vh] overflow-y-auto rounded-xl border border-[#E5E9F0] bg-white p-2 shadow-sm">
          <div className="px-2 py-1.5 text-[10px] font-bold uppercase tracking-wider text-slate-500">26 Domains (A–Z)</div>
          {domains.map((d) => (
            <button
              key={d.code}
              type="button"
              onClick={() => setActiveCode(d.code)}
              className={`mb-0.5 flex w-full items-start justify-between gap-2 rounded-lg px-2.5 py-2 text-left text-xs ${
                activeCode === d.code ? "bg-[#0F1E33] text-white" : "text-slate-700 hover:bg-slate-50"
              }`}
            >
              <span className="truncate">
                <strong className="font-mono">{d.code}.</strong> {d.title}
              </span>
              <span className={`shrink-0 rounded px-1.5 py-0.5 font-mono text-[10px] ${activeCode === d.code ? "bg-white/20 text-white" : "bg-rose-50 text-rose-700"}`}>
                {d.high_risks}H
              </span>
            </button>
          ))}
        </div>

        {/* Main Intelligence Panel */}
        <div className="lg:col-span-3 space-y-3">
          {activeDom && (
            <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <h2 className="text-sm font-semibold text-[#0F172A]">Section {activeDom.code}: {activeDom.title}</h2>
                  <p className="mt-0.5 text-xs text-slate-500">{activeDom.description}</p>
                </div>
                <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-amber-800">
                  DERIVED GUIDANCE
                </span>
              </div>
              <div className="mt-3 flex flex-wrap items-center gap-2">
                {(["causes", "risks", "controls", "findings", "checklists"] as CyberTab[]).map((t) => (
                  <button
                    key={t}
                    type="button"
                    onClick={() => setTab(t)}
                    className={`rounded-lg border px-3 py-1 text-xs font-semibold capitalize ${
                      tab === t ? "border-[#0F1E33] bg-[#0F1E33] text-white" : "border-slate-200 bg-white text-slate-600 hover:bg-slate-50"
                    }`}
                  >
                    {t}
                  </button>
                ))}
                <input
                  value={query}
                  onChange={(e) => setQuery(e.target.value)}
                  onKeyDown={(e) => e.key === "Enter" && loadDomain()}
                  placeholder="Search code or title…"
                  className="ml-auto h-8 w-44 rounded-lg border border-slate-300 px-2.5 text-xs"
                />
                {(tab === "risks" || tab === "findings") && (
                  <select value={rating} onChange={(e) => setRating(e.target.value)} className="h-8 rounded-lg border border-slate-300 bg-white px-2 text-xs">
                    <option value="">All H/M/L</option>
                    <option value="H">H — High</option>
                    <option value="M">M — Medium</option>
                    <option value="L">L — Low</option>
                  </select>
                )}
                {tab === "controls" && (
                  <select value={nature} onChange={(e) => setNature(e.target.value)} className="h-8 rounded-lg border border-slate-300 bg-white px-2 text-xs">
                    <option value="">All Natures</option>
                    <option value="PREVENTIVE">PREVENTIVE</option>
                    <option value="DETECTIVE">DETECTIVE</option>
                    <option value="CORRECTIVE">CORRECTIVE</option>
                  </select>
                )}
                <button type="button" onClick={loadDomain} className="h-8 rounded-lg border border-slate-300 bg-white px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50">
                  Go
                </button>
              </div>
            </div>
          )}

          <div className="rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
            {loading ? (
              <div className="p-8 text-center text-xs text-slate-500">Loading {activeCode} · {tab}…</div>
            ) : items.length === 0 ? (
              <div className="p-5"><EmptyState title="No matching records" description="Try clearing filters or selecting another domain." /></div>
            ) : (
              <div className="divide-y divide-slate-100">
                {items.map((it) => {
                  const id = Number(it.id);
                  const code = String(it.code ?? "");
                  return (
                    <div key={code} className="p-3.5 text-xs hover:bg-slate-50/60">
                      <div className="flex flex-wrap items-start justify-between gap-2">
                        <div className="min-w-0 flex-1">
                          <span className="font-mono text-[11px] font-bold text-[#0F1E33]">{code}</span>{" "}
                          <span className="font-semibold text-[#0F172A]">{String(it.title ?? it.question ?? "")}</span>
                        </div>
                        {typeof it.inherent_rating_hml === "string" && (
                          <div className="flex items-center gap-1.5 font-mono text-[10px]">
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 text-slate-700">{String(it.matrix_cell)} ({String(it.inherent_score)})</span>
                            <RatingBadge rating={it.inherent_rating_hml} />
                          </div>
                        )}
                        {typeof it.severity_hml === "string" && <RatingBadge rating={it.severity_hml} />}
                        {typeof it.nature === "string" && (
                          <span className="rounded border border-blue-200 bg-blue-50 px-2 py-0.5 font-mono text-[10px] font-semibold text-blue-800">{it.nature}</span>
                        )}
                      </div>

                      {tab === "causes" && (
                        <div className="mt-1 text-[11px] text-slate-600">
                          <span className="font-semibold">{String(it.category)}</span> — {String(it.technical_explanation)}
                        </div>
                      )}
                      {tab === "risks" && (
                        <div className="mt-1 text-[11px] text-slate-600">
                          Actor: <strong>{String(it.threat_actor)}</strong> · Asset: {String(it.affected_assets)}
                          {it.residual_score ? ` · Residual: ${String(it.residual_score)} (${String(it.residual_rating_hml)})` : ""}
                        </div>
                      )}
                      {tab === "controls" && (
                        <div className="mt-1 text-[11px] text-slate-600">
                          Owner: <strong>{String(it.responsible_role)}</strong> ({String(it.frequency)}) · Test: {String(it.testing_methodology)}
                        </div>
                      )}
                      {tab === "findings" && (
                        <div className="mt-1 text-[11px] text-slate-600">
                          <strong>Expected:</strong> {String(it.expected_condition)} · <strong>Rec:</strong> {String(it.audit_recommendation)}
                        </div>
                      )}
                      {tab === "checklists" && (
                        <div className="mt-2 space-y-1.5">
                          <div className="text-[11px] text-slate-600"><strong>Verify:</strong> {String(it.verification_procedure)}</div>
                          <div className="flex flex-wrap items-center gap-2">
                            <input
                              value={evMap[id] ?? String(it.evidence_url ?? "")}
                              onChange={(e) => setEvMap((m) => ({ ...m, [id]: e.target.value }))}
                              placeholder="upload://evidence.pdf or https://..."
                              className="h-7 w-64 rounded border border-slate-300 px-2 font-mono text-[10px]"
                            />
                            <button type="button" onClick={() => submitChecklist(id, "COMPLIANT", "EFFECTIVE")} className="h-7 rounded bg-emerald-700 px-2.5 text-[10px] font-semibold text-white">Compliant</button>
                            <button type="button" onClick={() => submitChecklist(id, "PARTIAL", "PARTIALLY_EFFECTIVE")} className="h-7 rounded bg-amber-600 px-2.5 text-[10px] font-semibold text-white">Partial</button>
                            <button type="button" onClick={() => submitChecklist(id, "NON_COMPLIANT", "INEFFECTIVE")} className="h-7 rounded bg-rose-700 px-2.5 text-[10px] font-semibold text-white">Non-Compliant</button>
                            <span className="font-mono text-[10px] text-slate-500">Status: {String(it.response_status)}</span>
                          </div>
                        </div>
                      )}
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      </div>
    </AppShell>
  );
}
