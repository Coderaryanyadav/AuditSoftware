"use client";

import { useCallback, useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface AiStatus {
  llm_online: boolean;
  provider: string;
  model: string;
  indexed_chunks: number;
  chunks_by_type: Record<string, number>;
}

interface RagSource {
  source_type: string;
  source_ref: string;
  title: string;
  excerpt: string;
}

interface AskResponse {
  answer: string;
  provider: string;
  sources: RagSource[];
}

interface AuditSummary {
  id: number;
  display_id: string;
  audit_title: string;
  entity_name: string;
  status: string;
}

interface DiscrepancySource {
  doc_id: string;
  title: string;
  quote: string;
}

interface DiscrepancyItem {
  id: string;
  conflict_type: string;
  explanation: string;
  source_a: DiscrepancySource;
  source_b: DiscrepancySource;
  limitations?: string;
  review_status?: string;
}

interface DiscrepancyResponse {
  audit_display_id: string;
  documents_scanned: number;
  discrepancies: DiscrepancyItem[];
}

const SOURCE_TYPE_OPTIONS = [
  { value: "", label: "All Sources" },
  { value: "RBI_PDF", label: "RBI PDFs" },
  { value: "CAU", label: "Causes (CAU)" },
  { value: "RSK", label: "Risks (RSK)" },
  { value: "CTR", label: "Controls (CTR)" },
  { value: "IND_TPL", label: "Indent Templates" },
  { value: "CHK_TPL", label: "Checklist Templates" },
  { value: "ENTITY", label: "Entities" },
  { value: "AUDIT", label: "Audits" },
  { value: "OBSERVATION", label: "Observations" },
  { value: "ACTION_PLAN", label: "Action Plans" },
  { value: "STANDARD", label: "Standards" },
  { value: "METHODOLOGY", label: "Methodologies" },
  { value: "POLICY", label: "Bank Policy" },
];

const SAMPLE_QUESTIONS = [
  "What are the controls for stale privileged accounts in CBS?",
  "Summarize open observations for Mumbai Fort branch",
  "What does RBI say about digital payment security controls?",
  "What is our bank policy for audit frequency cycles?",
];

export default function AiAssistantPage() {
  const [tab, setTab] = useState<"ask" | "discrepancy">("ask");
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [audits, setAudits] = useState<AuditSummary[]>([]);
  const [indexing, setIndexing] = useState(false);
  const [indexMsg, setIndexMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Ask state
  const [question, setQuestion] = useState("");
  const [scopeAuditId, setScopeAuditId] = useState<string>("");
  const [sourceType, setSourceType] = useState<string>("");
  const [asking, setAsking] = useState(false);
  const [askResult, setAskResult] = useState<AskResponse | null>(null);
  const [expandedSources, setExpandedSources] = useState<Record<number, boolean>>({});

  // Discrepancy state
  const [checkAuditId, setCheckAuditId] = useState<string>("");
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState<DiscrepancyResponse | null>(null);

  const loadMeta = useCallback(async () => {
    try {
      const [st, auds] = await Promise.all([
        apiFetch<AiStatus>("/api/v1/ai/status"),
        apiFetch<AuditSummary[]>("/api/v1/audits"),
      ]);
      setStatus(st);
      setAudits(auds);
      if (auds.length > 0 && !checkAuditId) {
        setCheckAuditId(String(auds[0].id));
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load AI assistant status.");
    }
  }, [checkAuditId]);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  async function onReindex() {
    setError(null);
    setIndexMsg(null);
    setIndexing(true);
    try {
      const res = await apiFetch<{
        ok: boolean;
        total_chunks: number;
        rbi_pdf_chunks: number;
        library_chunks: number;
        audit_chunks: number;
        governance_chunks: number;
      }>("/api/v1/ai/index-all", { method: "POST" });
      setIndexMsg(
        `Indexed ${res.total_chunks.toLocaleString()} chunks (RBI PDFs: ${res.rbi_pdf_chunks}, Library: ${res.library_chunks}, Audits: ${res.audit_chunks}, Governance: ${res.governance_chunks}).`
      );
      await loadMeta();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to rebuild knowledge index.");
    } finally {
      setIndexing(false);
    }
  }

  async function onAsk(e?: React.FormEvent, presetQuestion?: string) {
    if (e) e.preventDefault();
    const q = (presetQuestion ?? question).trim();
    if (q.length < 2) return;
    if (presetQuestion) setQuestion(presetQuestion);
    setError(null);
    setAsking(true);
    setExpandedSources({});
    try {
      const res = await apiFetch<AskResponse>("/api/v1/ai/ask", {
        method: "POST",
        body: JSON.stringify({
          question: q,
          audit_id: scopeAuditId ? Number(scopeAuditId) : null,
          source_type: sourceType || null,
          top_k: 8,
        }),
      });
      setAskResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI query failed.");
    } finally {
      setAsking(false);
    }
  }

  async function onScanDiscrepancies() {
    if (!checkAuditId) return;
    setError(null);
    setScanning(true);
    try {
      const res = await apiFetch<DiscrepancyResponse>(
        `/api/v1/ai/audits/${Number(checkAuditId)}/discrepancies`,
        { method: "POST" }
      );
      setScanResult(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Discrepancy scan failed.");
    } finally {
      setScanning(false);
    }
  }

  function conflictBadge(conflictType: string) {
    if ((conflictType || "").includes("MONETARY")) {
      return "bg-rose-50 text-rose-700 border-rose-200";
    }
    return "bg-amber-50 text-amber-700 border-amber-200";
  }

  return (
    <AppShell>
      <div className="mx-auto max-w-5xl space-y-4">
        <PageHeader
          title="AI Assistant"
          subtitle="Local, PII-redacted hybrid search across RBI circulars, the Library, audits, findings, and bank policy."
          actions={
            <div className="flex flex-wrap items-center gap-2">
              {status && (
                <span
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
                    status.llm_online
                      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                      : "border-amber-200 bg-amber-50 text-amber-800"
                  }`}
                >
                  <span
                    className={`h-2 w-2 rounded-full ${
                      status.llm_online ? "bg-emerald-500" : "bg-amber-500"
                    }`}
                  />
                  {status.llm_online ? `LLM: ${status.model}` : "Grounded Search Fallback"}
                </span>
              )}
              <span className="rounded-lg border border-[#E5E9F0] bg-white px-2.5 py-1.5 font-mono text-xs text-slate-700">
                {status ? `${status.indexed_chunks.toLocaleString()} chunks` : "…"}
              </span>
              <button
                type="button"
                onClick={onReindex}
                disabled={indexing}
                className="rounded-lg bg-[#0F2540] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-60"
              >
                {indexing ? "Indexing…" : "Re-Index Knowledge Base"}
              </button>
            </div>
          }
        />

        {error && (
          <div
            role="alert"
            className="rounded-xl border border-rose-200 bg-rose-50 px-4 py-3 text-xs font-medium text-rose-800"
          >
            {error}
          </div>
        )}

        {indexMsg && (
          <div
            role="status"
            className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-3 text-xs font-medium text-emerald-800"
          >
            {indexMsg}
          </div>
        )}

        {/* Tabs */}
        <div className="flex gap-2 border-b border-[#E5E9F0] pb-2">
          <button
            type="button"
            onClick={() => setTab("ask")}
            className={`rounded-lg px-4 py-1.5 text-xs font-semibold transition-colors ${
              tab === "ask"
                ? "bg-[#0F2540] text-white"
                : "border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            Ask PRAMAAN
          </button>
          <button
            type="button"
            onClick={() => setTab("discrepancy")}
            className={`rounded-lg px-4 py-1.5 text-xs font-semibold transition-colors ${
              tab === "discrepancy"
                ? "bg-[#0F2540] text-white"
                : "border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
            }`}
          >
            Discrepancy Checker
          </button>
        </div>

        {tab === "ask" ? (
          <div className="space-y-4">
            <form
              onSubmit={onAsk}
              className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm space-y-3"
            >
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <label className="text-xs font-medium text-slate-600">
                  Scope
                  <select
                    value={scopeAuditId}
                    onChange={(e) => setScopeAuditId(e.target.value)}
                    className="mt-1 block w-full rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-2 text-xs text-slate-800 focus:border-[#0F2540] focus:bg-white focus:outline-none"
                  >
                    <option value="">All Project + RBI PDFs</option>
                    {audits.map((a) => (
                      <option key={a.id} value={String(a.id)}>
                        {a.display_id} — {a.entity_name} ({a.audit_title})
                      </option>
                    ))}
                  </select>
                </label>

                <label className="text-xs font-medium text-slate-600">
                  Source Filter
                  <select
                    value={sourceType}
                    onChange={(e) => setSourceType(e.target.value)}
                    className="mt-1 block w-full rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-2 text-xs text-slate-800 focus:border-[#0F2540] focus:bg-white focus:outline-none"
                  >
                    {SOURCE_TYPE_OPTIONS.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </label>
              </div>

              <div className="flex flex-col gap-2 sm:flex-row">
                <input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask anything about RBI circulars, risks, controls, entities, audits, or policies…"
                  className="flex-1 rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#0F2540] focus:bg-white focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={asking || question.trim().length < 2}
                  className="rounded-lg bg-[#0F2540] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50"
                >
                  {asking ? "Searching…" : "Ask"}
                </button>
              </div>

              <div className="flex flex-wrap gap-1.5">
                {SAMPLE_QUESTIONS.map((sq) => (
                  <button
                    key={sq}
                    type="button"
                    onClick={() => onAsk(undefined, sq)}
                    className="rounded-full border border-[#E5E9F0] bg-slate-50 px-2.5 py-1 text-[11px] text-slate-600 hover:border-slate-300 hover:bg-slate-100"
                  >
                    {sq}
                  </button>
                ))}
              </div>
            </form>

            {askResult && (
              <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
                  <div className="text-sm font-semibold text-[#0F172A]">Answer</div>
                  <span className="rounded-md bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">
                    {askResult.provider}
                  </span>
                </div>

                <div className="whitespace-pre-wrap text-sm leading-relaxed text-slate-800">
                  {askResult.answer}
                </div>

                <div className="border-t border-slate-100 pt-3">
                  <div className="mb-2 text-xs font-semibold text-slate-600">
                    Sources ({askResult.sources.length})
                  </div>
                  {askResult.sources.length === 0 ? (
                    <div className="text-xs text-slate-500">
                      No matching indexed records found. Try re-indexing the knowledge base or broadening your filters.
                    </div>
                  ) : (
                    <div className="space-y-2">
                      {askResult.sources.map((src, idx) => {
                        const open = !!expandedSources[idx];
                        return (
                          <div
                            key={`${src.source_type}-${src.source_ref}-${idx}`}
                            className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC]"
                          >
                            <button
                              type="button"
                              onClick={() =>
                                setExpandedSources((prev) => ({ ...prev, [idx]: !prev[idx] }))
                              }
                              className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs hover:bg-slate-100/70"
                            >
                              <div className="flex min-w-0 items-center gap-2">
                                <span className="shrink-0 rounded bg-[#0F2540] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white">
                                  {src.source_type}
                                </span>
                                <span className="shrink-0 font-mono text-[11px] font-semibold text-slate-700">
                                  {src.source_ref}
                                </span>
                                <span className="truncate text-slate-600">{src.title}</span>
                              </div>
                              <span className="shrink-0 text-[10px] text-slate-500">
                                {open ? "Hide" : "Show"}
                              </span>
                            </button>
                            {open && (
                              <div className="border-t border-[#E5E9F0] bg-white px-3 py-2.5 text-xs leading-relaxed text-slate-700">
                                {src.excerpt}
                              </div>
                            )}
                          </div>
                        );
                      })}
                    </div>
                  )}
                </div>
              </div>
            )}
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex flex-col gap-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:flex-row sm:items-end">
              <label className="flex-1 text-xs font-medium text-slate-600">
                Select Audit Engagement
                <select
                  value={checkAuditId}
                  onChange={(e) => setCheckAuditId(e.target.value)}
                  className="mt-1 block w-full rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-2 text-xs text-slate-800 focus:border-[#0F2540] focus:bg-white focus:outline-none"
                >
                  {audits.length === 0 ? (
                    <option value="">No audits available</option>
                  ) : (
                    audits.map((a) => (
                      <option key={a.id} value={String(a.id)}>
                        {a.display_id} — {a.entity_name} ({a.audit_title})
                      </option>
                    ))
                  )}
                </select>
              </label>
              <button
                type="button"
                onClick={onScanDiscrepancies}
                disabled={scanning || !checkAuditId}
                className="rounded-lg bg-[#0F2540] px-4 py-2 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50"
              >
                {scanning ? "Scanning…" : "Scan for Conflicts"}
              </button>
            </div>

            {scanResult && (
              <div className="space-y-3">
                <div className="flex items-center justify-between rounded-xl border border-[#E5E9F0] bg-white px-4 py-3 text-xs">
                  <span className="font-semibold text-[#0F172A]">
                    {scanResult.audit_display_id}: {scanResult.discrepancies.length} conflict(s) found
                  </span>
                  <span className="text-slate-500">
                    Scanned {scanResult.documents_scanned} document(s)
                  </span>
                </div>

                {scanResult.discrepancies.length === 0 ? (
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-6 text-center text-xs font-medium text-emerald-800">
                    No conflicting dates or INR monetary figures detected across this audit&apos;s records.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {scanResult.discrepancies.map((d, i) => (
                      <div
                        key={d.id || `${d.source_a.doc_id}-${d.source_b.doc_id}-${i}`}
                        className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm space-y-3"
                      >
                        <div className="flex flex-wrap items-center gap-2">
                          <span
                            className={`rounded border px-2 py-0.5 font-mono text-[10px] font-semibold ${conflictBadge(
                              d.conflict_type
                            )}`}
                          >
                            {d.conflict_type}
                          </span>
                          <span className="text-xs font-semibold text-[#0F172A]">{d.explanation}</span>
                        </div>
                        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
                          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                            <div className="font-mono text-[11px] font-semibold text-[#0F2540]">
                              {d.source_a.doc_id}
                            </div>
                            <div className="text-[11px] font-medium text-slate-600">
                              {d.source_a.title}
                            </div>
                            <p className="mt-1.5 text-xs text-slate-800">{d.source_a.quote}</p>
                          </div>
                          <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                            <div className="font-mono text-[11px] font-semibold text-[#0F2540]">
                              {d.source_b.doc_id}
                            </div>
                            <div className="text-[11px] font-medium text-slate-600">
                              {d.source_b.title}
                            </div>
                            <p className="mt-1.5 text-xs text-slate-800">{d.source_b.quote}</p>
                          </div>
                        </div>
                        {d.limitations && (
                          <div className="text-[11px] text-slate-500">{d.limitations}</div>
                        )}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
