"use client";

import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface AiStatus {
  llm_online: boolean;
  provider: string;
  model: string | null;
  indexed_chunks: number;
  chunks_by_type: Record<string, number>;
}

interface RagSource {
  citation_num?: number;
  source_type: string;
  source_ref: string;
  origin?: string;
  title: string;
  excerpt: string;
  relevance_pct?: number;
  matched_terms?: string[];
  exact_id_match?: boolean;
  chunk_index?: number;
}

interface AskResponse {
  answer: string;
  provider: string;
  grounding?: string;
  unverified_citations?: string[];
  sources: RagSource[];
}

interface ChatTurn {
  id: string;
  question: string;
  answer: string;
  provider: string;
  grounding: string;
  unverified_citations: string[];
  sources: RagSource[];
  timestamp: string;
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

/** Safe inline Markdown parser (**bold**, _italic_, `code`) — zero dangerouslySetInnerHTML. */
function renderInline(text: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\b_[^_]+_\b)/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let key = 0;
  while ((m = pattern.exec(text)) !== null) {
    if (m.index > last) {
      nodes.push(<Fragment key={`t${key++}`}>{text.slice(last, m.index)}</Fragment>);
    }
    const tok = m[0];
    if (tok.startsWith("**") && tok.endsWith("**")) {
      nodes.push(
        <strong key={`b${key++}`} className="font-semibold text-[#0F172A]">
          {tok.slice(2, -2)}
        </strong>
      );
    } else if (tok.startsWith("`") && tok.endsWith("`")) {
      nodes.push(
        <code
          key={`c${key++}`}
          className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-medium text-[#0F2540]"
        >
          {tok.slice(1, -1)}
        </code>
      );
    } else if (tok.startsWith("_") && tok.endsWith("_")) {
      nodes.push(
        <em key={`i${key++}`} className="italic text-slate-600">
          {tok.slice(1, -1)}
        </em>
      );
    }
    last = m.index + tok.length;
  }
  if (last < text.length) {
    nodes.push(<Fragment key={`t${key++}`}>{text.slice(last)}</Fragment>);
  }
  return nodes;
}

/** Clean ChatGPT-style structured Markdown renderer (headings, tables, lists, blockquotes). */
function StructuredMarkdown({ content }: { content: string }) {
  const lines = content.split("\n");
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let bKey = 0;

  while (i < lines.length) {
    const line = lines[i];
    const trimmed = line.trim();

    if (!trimmed) {
      i++;
      continue;
    }

    // Heading
    if (trimmed.startsWith("### ")) {
      blocks.push(
        <h3
          key={`h3-${bKey++}`}
          className="mt-4 first:mt-0 border-b border-slate-100 pb-1 text-[14px] font-bold text-[#0F2540]"
        >
          {renderInline(trimmed.slice(4))}
        </h3>
      );
      i++;
      continue;
    }
    if (trimmed.startsWith("## ")) {
      blocks.push(
        <h2 key={`h2-${bKey++}`} className="mt-4 first:mt-0 text-[15px] font-bold text-[#0F172A]">
          {renderInline(trimmed.slice(3))}
        </h2>
      );
      i++;
      continue;
    }

    // Blockquote
    if (trimmed.startsWith("> ")) {
      blocks.push(
        <blockquote
          key={`q-${bKey++}`}
          className="my-2 rounded-r-lg border-l-4 border-amber-400 bg-amber-50/70 px-3 py-2 text-xs text-amber-900"
        >
          {renderInline(trimmed.slice(2))}
        </blockquote>
      );
      i++;
      continue;
    }

    // Markdown table
    if (trimmed.startsWith("|") && trimmed.endsWith("|")) {
      const tableLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith("|") && lines[i].trim().endsWith("|")) {
        tableLines.push(lines[i].trim());
        i++;
      }
      if (tableLines.length >= 2) {
        const parseRow = (r: string) =>
          r
            .slice(1, -1)
            .split("|")
            .map((cell) => cell.trim());
        const headers = parseRow(tableLines[0]);
        const bodyRows = tableLines.slice(2).map(parseRow);
        blocks.push(
          <div key={`tbl-${bKey++}`} className="my-2.5 overflow-x-auto rounded-lg border border-[#E5E9F0]">
            <table className="min-w-full divide-y divide-[#E5E9F0] text-left text-xs">
              <thead className="bg-slate-50">
                <tr>
                  {headers.map((h, hi) => (
                    <th key={hi} className="whitespace-nowrap px-3 py-2 font-semibold text-slate-700">
                      {h}
                    </th>
                  ))}
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {bodyRows.map((row, ri) => (
                  <tr key={ri} className="hover:bg-slate-50/60">
                    {row.map((cell, ci) => (
                      <td key={ci} className="px-3 py-2 align-top text-slate-700">
                        {renderInline(cell)}
                      </td>
                    ))}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        );
        continue;
      }
    }

    // Bullet list
    if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      const items: string[] = [];
      while (i < lines.length && (lines[i].trim().startsWith("- ") || lines[i].trim().startsWith("* "))) {
        items.push(lines[i].trim().slice(2));
        i++;
      }
      blocks.push(
        <ul key={`ul-${bKey++}`} className="my-1.5 list-disc space-y-1.5 pl-5 text-[13px] leading-relaxed text-slate-800">
          {items.map((it, li) => (
            <li key={li}>{renderInline(it)}</li>
          ))}
        </ul>
      );
      continue;
    }

    // Paragraph
    blocks.push(
      <p key={`p-${bKey++}`} className="my-1.5 text-[13px] leading-relaxed text-slate-800">
        {renderInline(trimmed)}
      </p>
    );
    i++;
  }

  return <div className="space-y-1">{blocks}</div>;
}

function groundingBadge(level: string) {
  switch ((level || "").toUpperCase()) {
    case "HIGH":
      return { cls: "border-emerald-200 bg-emerald-50 text-emerald-800", label: "High Grounding · Verified" };
    case "MODERATE":
      return { cls: "border-sky-200 bg-sky-50 text-sky-800", label: "Moderate Grounding" };
    case "LOW":
      return { cls: "border-amber-200 bg-amber-50 text-amber-800", label: "Low Grounding · Verify Manually" };
    default:
      return { cls: "border-rose-200 bg-rose-50 text-rose-800", label: "Insufficient Evidence" };
  }
}

export default function AiAssistantPage() {
  const [tab, setTab] = useState<"ask" | "discrepancy">("ask");
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [audits, setAudits] = useState<AuditSummary[]>([]);
  const [indexing, setIndexing] = useState(false);
  const [indexMsg, setIndexMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Multi-turn chat state
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [question, setQuestion] = useState("");
  const [scopeAuditId, setScopeAuditId] = useState<string>("");
  const [sourceType, setSourceType] = useState<string>("");
  const [asking, setAsking] = useState(false);
  const [expandedMap, setExpandedMap] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const chatEndRef = useRef<HTMLDivElement>(null);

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

  useEffect(() => {
    if (turns.length > 0) {
      chatEndRef.current?.scrollIntoView({ behavior: "smooth" });
    }
  }, [turns.length, asking]);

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
    setError(null);
    setAsking(true);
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
      const turn: ChatTurn = {
        id: `${Date.now()}`,
        question: q,
        answer: res.answer,
        provider: res.provider,
        grounding: res.grounding || (res.sources.length > 0 ? "MODERATE" : "INSUFFICIENT"),
        unverified_citations: res.unverified_citations || [],
        sources: res.sources,
        timestamp: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
      };
      setTurns((prev) => [...prev, turn]);
      setQuestion("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI query failed.");
    } finally {
      setAsking(false);
    }
  }

  async function onCopyAnswer(turn: ChatTurn) {
    try {
      await navigator.clipboard.writeText(turn.answer);
      setCopiedId(turn.id);
      setTimeout(() => setCopiedId(null), 1800);
    } catch {
      // ignore clipboard errors in restricted browsers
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
          subtitle="Zero-hallucination, PII-redacted structured Q&A across RBI circulars, Library, audits, findings, and bank policy."
          actions={
            <div className="flex flex-wrap items-center gap-2">
              {status && (
                <span
                  className={`inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1.5 text-xs font-medium ${
                    status.llm_online
                      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                      : "border-sky-200 bg-sky-50 text-sky-800"
                  }`}
                >
                  <span
                    className={`h-2 w-2 rounded-full ${
                      status.llm_online ? "bg-emerald-500" : "bg-sky-500"
                    }`}
                  />
                  {status.llm_online ? `Local LLM: ${status.model}` : "Grounded Engine v2"}
                </span>
              )}
              <span className="rounded-lg border border-[#E5E9F0] bg-white px-2.5 py-1.5 font-mono text-xs text-slate-700">
                {status ? `${status.indexed_chunks.toLocaleString()} chunks` : "…"}
              </span>
              {turns.length > 0 && tab === "ask" && (
                <button
                  type="button"
                  onClick={() => setTurns([])}
                  className="rounded-lg border border-[#E5E9F0] bg-white px-3 py-1.5 text-xs font-semibold text-slate-700 hover:bg-slate-50"
                >
                  New Chat
                </button>
              )}
              <button
                type="button"
                onClick={onReindex}
                disabled={indexing}
                className="rounded-lg bg-[#0F2540] px-3 py-1.5 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-60"
              >
                {indexing ? "Indexing…" : "Re-Index"}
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
            {/* Conversation Thread */}
            {turns.length === 0 ? (
              <div className="rounded-xl border border-[#E5E9F0] bg-white p-6 text-center shadow-sm">
                <div className="mx-auto mb-2 flex h-10 w-10 items-center justify-center rounded-xl bg-[#0F2540]/10 text-[#0F2540]">
                  <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                    <path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z" />
                  </svg>
                </div>
                <h3 className="text-sm font-semibold text-[#0F172A]">Ask anything about PRAMAAN or RBI circulars</h3>
                <p className="mt-1 text-xs text-slate-500">
                  Every answer includes structured sections, exact database/PDF references, relevance scores, and verbatim source quotes.
                </p>
                <div className="mt-4 flex flex-wrap justify-center gap-2">
                  {SAMPLE_QUESTIONS.map((sq) => (
                    <button
                      key={sq}
                      type="button"
                      onClick={() => onAsk(undefined, sq)}
                      className="rounded-full border border-[#E5E9F0] bg-slate-50 px-3 py-1.5 text-[11px] font-medium text-slate-700 hover:border-slate-300 hover:bg-slate-100"
                    >
                      {sq}
                    </button>
                  ))}
                </div>
              </div>
            ) : (
              <div className="space-y-4">
                {turns.map((turn) => {
                  const gBadge = groundingBadge(turn.grounding);
                  return (
                    <div key={turn.id} className="space-y-2.5">
                      {/* User Message */}
                      <div className="flex justify-end">
                        <div className="max-w-[82%] rounded-2xl rounded-br-sm bg-[#0F2540] px-4 py-2.5 text-sm text-white shadow-sm">
                          <div>{turn.question}</div>
                          <div className="mt-1 text-right text-[10px] text-sky-200/80">{turn.timestamp}</div>
                        </div>
                      </div>

                      {/* Assistant Response Card */}
                      <div className="rounded-2xl rounded-tl-sm border border-[#E5E9F0] bg-white p-5 shadow-sm space-y-3">
                        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2.5">
                          <div className="flex flex-wrap items-center gap-2">
                            <span className="text-xs font-bold text-[#0F2540]">PRAMAAN AI</span>
                            <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${gBadge.cls}`}>
                              {gBadge.label}
                            </span>
                            <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
                              {turn.provider}
                            </span>
                          </div>
                          <button
                            type="button"
                            onClick={() => onCopyAnswer(turn)}
                            className="rounded-md border border-[#E5E9F0] bg-slate-50 px-2 py-1 text-[10px] font-semibold text-slate-700 hover:bg-slate-100"
                          >
                            {copiedId === turn.id ? "Copied" : "Copy"}
                          </button>
                        </div>

                        <StructuredMarkdown content={turn.answer} />

                        {turn.sources.length > 0 && (
                          <div className="border-t border-slate-100 pt-3">
                            <div className="mb-2 text-[11px] font-semibold uppercase tracking-wide text-slate-500">
                              Verified Source Cards ({turn.sources.length})
                            </div>
                            <div className="space-y-1.5">
                              {turn.sources.map((src, idx) => {
                                const key = `${turn.id}-${idx}`;
                                const open = !!expandedMap[key];
                                return (
                                  <div
                                    key={key}
                                    className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC]"
                                  >
                                    <button
                                      type="button"
                                      onClick={() =>
                                        setExpandedMap((prev) => ({ ...prev, [key]: !prev[key] }))
                                      }
                                      className="flex w-full items-center justify-between gap-2 px-3 py-2 text-left text-xs hover:bg-slate-100/70"
                                    >
                                      <div className="flex min-w-0 flex-wrap items-center gap-1.5">
                                        <span className="shrink-0 rounded bg-[#0F2540] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-white">
                                          [{src.citation_num ?? idx + 1}]
                                        </span>
                                        <span className="shrink-0 font-mono text-[11px] font-semibold text-slate-800">
                                          {src.source_ref}
                                        </span>
                                        <span className="truncate text-slate-600">{src.title}</span>
                                        {src.relevance_pct !== undefined && (
                                          <span className="shrink-0 rounded bg-emerald-50 px-1.5 py-0.5 font-mono text-[10px] font-medium text-emerald-700">
                                            {src.relevance_pct}%
                                          </span>
                                        )}
                                      </div>
                                      <span className="shrink-0 text-[10px] font-medium text-slate-500">
                                        {open ? "Hide" : "Quote"}
                                      </span>
                                    </button>
                                    {open && (
                                      <div className="border-t border-[#E5E9F0] bg-white px-3 py-2.5 text-xs space-y-1.5">
                                        {src.origin && (
                                          <div className="text-[11px] font-medium text-slate-500">
                                            Origin: <span className="text-slate-700">{src.origin}</span>
                                          </div>
                                        )}
                                        <p className="leading-relaxed text-slate-800">{src.excerpt}</p>
                                        {src.matched_terms && src.matched_terms.length > 0 && (
                                          <div className="flex flex-wrap gap-1 pt-1">
                                            {src.matched_terms.map((t) => (
                                              <span
                                                key={t}
                                                className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600"
                                              >
                                                {t}
                                              </span>
                                            ))}
                                          </div>
                                        )}
                                      </div>
                                    )}
                                  </div>
                                );
                              })}
                            </div>
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
                {asking && (
                  <div className="rounded-2xl border border-[#E5E9F0] bg-white px-5 py-4 text-xs font-medium text-slate-500 shadow-sm">
                    Searching verified PRAMAAN records & RBI circulars…
                  </div>
                )}
                <div ref={chatEndRef} />
              </div>
            )}

            {/* Composer */}
            <form
              onSubmit={onAsk}
              className="sticky bottom-3 rounded-xl border border-[#E5E9F0] bg-white/95 p-3.5 shadow-md backdrop-blur-sm space-y-2.5"
            >
              <div className="grid grid-cols-1 gap-2 sm:grid-cols-2">
                <select
                  aria-label="Scope"
                  value={scopeAuditId}
                  onChange={(e) => setScopeAuditId(e.target.value)}
                  className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-1.5 text-xs text-slate-800 focus:border-[#0F2540] focus:bg-white focus:outline-none"
                >
                  <option value="">Scope: All Project + RBI PDFs</option>
                  {audits.map((a) => (
                    <option key={a.id} value={String(a.id)}>
                      {a.display_id} — {a.entity_name}
                    </option>
                  ))}
                </select>
                <select
                  aria-label="Source Filter"
                  value={sourceType}
                  onChange={(e) => setSourceType(e.target.value)}
                  className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-1.5 text-xs text-slate-800 focus:border-[#0F2540] focus:bg-white focus:outline-none"
                >
                  {SOURCE_TYPE_OPTIONS.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      Source: {opt.label}
                    </option>
                  ))}
                </select>
              </div>
              <div className="flex gap-2">
                <input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask a follow-up or paste an ID (e.g., AUD-2026-000000001, OBS-2026-000000001)…"
                  className="flex-1 rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3.5 py-2.5 text-sm text-slate-900 placeholder:text-slate-400 focus:border-[#0F2540] focus:bg-white focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={asking || question.trim().length < 2}
                  className="rounded-lg bg-[#0F2540] px-5 py-2.5 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50"
                >
                  {asking ? "Thinking…" : "Send"}
                </button>
              </div>
            </form>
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
                    No conflicting dates or INR monetary figures detected across this audit&apos;s narrative text.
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
