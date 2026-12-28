"use client";

import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

interface AiStatus {
  llm_online: boolean;
  provider: string;
  model: string | null;
  endpoint?: string | null;
  status_message?: string;
  indexed_chunks: number;
  chunks_by_type: Record<string, number>;
}

interface ContextUsage {
  used_tokens: number;
  max_tokens: number;
  pct: number;
  compressed_turns: number;
  kept_verbatim_messages: number;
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
}

interface AskResponse {
  answer: string;
  provider: string;
  grounding?: string;
  unverified_citations?: string[];
  sources: RagSource[];
  follow_ups?: string[];
  compressed_context?: string;
  context_usage?: ContextUsage;
}

interface ChatTurn {
  id: string;
  question: string;
  answer: string;
  provider: string;
  grounding: string;
  sources: RagSource[];
  follow_ups: string[];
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
  { value: "ENTITY", label: "Entities" },
  { value: "AUDIT", label: "Audits" },
  { value: "OBSERVATION", label: "Observations" },
  { value: "ACTION_PLAN", label: "Action Plans" },
  { value: "STANDARD", label: "Standards" },
  { value: "POLICY", label: "Bank Policy" },
];

const STARTER_CARDS = [
  {
    title: "Audit Plan Execution",
    prompt: "How many audit plans are executed?",
    desc: "Live counts of planned, in-progress & finalized audits",
  },
  {
    title: "Full Bank Overview",
    prompt: "Give me a full bank audit overview",
    desc: "Entities, ERAs, plans, audits, observations & actions",
  },
  {
    title: "High-Severity Findings",
    prompt: "Show open High-severity observations",
    desc: "Open H-rated findings with due dates & owners",
  },
  {
    title: "Overdue Action Plans",
    prompt: "Which action plans are overdue?",
    desc: "Check pending remediation past target date",
  },
  {
    title: "Guide Me (Workflow)",
    prompt: "Guide me through the full RBIA workflow",
    desc: "Step-by-step walkthrough across PRAMAAN modules",
  },
  {
    title: "RBI Guidelines",
    prompt: "What does RBI say about digital payment security controls?",
    desc: "Search indexed RBI PDFs with exact page citations",
  },
];

/** Safe inline Markdown parser (**bold**, _italic_, `code`). */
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

/** ChatGPT-style structured Markdown renderer (headings, tables, ul/ol lists, blockquotes). */
function StructuredMarkdown({ content }: { content: string }) {
  const lines = content.split("\n");
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let bKey = 0;

  while (i < lines.length) {
    const trimmed = lines[i].trim();
    if (!trimmed) {
      i++;
      continue;
    }

    if (trimmed.startsWith("### ")) {
      blocks.push(
        <h3
          key={`h3-${bKey++}`}
          className="mt-3.5 first:mt-0 border-b border-slate-100 pb-1 text-[13.5px] font-bold text-[#0F2540]"
        >
          {renderInline(trimmed.slice(4))}
        </h3>
      );
      i++;
      continue;
    }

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
          <div key={`tbl-${bKey++}`} className="my-2 overflow-x-auto rounded-lg border border-[#E5E9F0]">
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
                      <td key={ci} className="px-3 py-1.5 align-top text-slate-700">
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

    if (/^\d+\.\s/.test(trimmed)) {
      const items: string[] = [];
      while (i < lines.length && /^\d+\.\s/.test(lines[i].trim())) {
        items.push(lines[i].trim().replace(/^\d+\.\s/, ""));
        i++;
      }
      blocks.push(
        <ol key={`ol-${bKey++}`} className="my-1.5 list-decimal space-y-1.5 pl-5 text-[13px] leading-relaxed text-slate-800">
          {items.map((it, li) => (
            <li key={li}>{renderInline(it)}</li>
          ))}
        </ol>
      );
      continue;
    }

    if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      const items: string[] = [];
      while (i < lines.length && (lines[i].trim().startsWith("- ") || lines[i].trim().startsWith("* "))) {
        items.push(lines[i].trim().slice(2));
        i++;
      }
      blocks.push(
        <ul key={`ul-${bKey++}`} className="my-1.5 list-disc space-y-1 pl-5 text-[13px] leading-relaxed text-slate-800">
          {items.map((it, li) => (
            <li key={li}>{renderInline(it)}</li>
          ))}
        </ul>
      );
      continue;
    }

    blocks.push(
      <p key={`p-${bKey++}`} className="my-1 text-[13px] leading-relaxed text-slate-800">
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
      return { cls: "border-emerald-200 bg-emerald-50 text-emerald-800", label: "Verified · Exact" };
    case "MODERATE":
      return { cls: "border-sky-200 bg-sky-50 text-sky-800", label: "Grounded" };
    case "LOW":
      return { cls: "border-amber-200 bg-amber-50 text-amber-800", label: "Low Match" };
    default:
      return { cls: "border-rose-200 bg-rose-50 text-rose-800", label: "Insufficient Data" };
  }
}

export default function AiAssistantPage() {
  const [tab, setTab] = useState<"chat" | "discrepancy">("chat");
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [audits, setAudits] = useState<AuditSummary[]>([]);
  const [indexing, setIndexing] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  // Chat state
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [compressedContext, setCompressedContext] = useState<string>("");
  const [contextUsage, setContextUsage] = useState<ContextUsage | null>(null);
  const [connecting, setConnecting] = useState(false);
  const [question, setQuestion] = useState("");
  const [scopeAuditId, setScopeAuditId] = useState<string>("");
  const [sourceType, setSourceType] = useState<string>("");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [asking, setAsking] = useState(false);
  const [expandedSrc, setExpandedSrc] = useState<Record<string, boolean>>({});
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const scrollEndRef = useRef<HTMLDivElement>(null);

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
      setError(e instanceof Error ? e.message : "Failed to load AI status.");
    }
  }, [checkAuditId]);

  useEffect(() => {
    loadMeta();
  }, [loadMeta]);

  useEffect(() => {
    scrollEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [turns.length, asking]);

  async function onReindex() {
    setError(null);
    setToast(null);
    setIndexing(true);
    try {
      const res = await apiFetch<{ total_chunks: number }>("/api/v1/ai/index-all", { method: "POST" });
      setToast(`Index updated: ${res.total_chunks.toLocaleString()} chunks ready.`);
      await loadMeta();
      setTimeout(() => setToast(null), 4000);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to rebuild index.");
    } finally {
      setIndexing(false);
    }
  }

  async function onConnectModel() {
    setError(null);
    setConnecting(true);
    try {
      const res = await apiFetch<AiStatus>("/api/v1/ai/connect", { method: "POST" });
      setStatus((prev) => ({
        ...(prev || { indexed_chunks: 0, chunks_by_type: {} }),
        ...res,
      }));
      if (res.llm_online) {
        setToast(`Connected to local model: ${res.model}`);
        setTimeout(() => setToast(null), 4000);
      } else if (res.status_message) {
        setToast(res.status_message);
        setTimeout(() => setToast(null), 8000);
      }
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to check local model.");
    } finally {
      setConnecting(false);
    }
  }

  async function onAsk(e?: React.FormEvent, preset?: string) {
    if (e) e.preventDefault();
    const q = (preset ?? question).trim();
    if (q.length < 2 || asking) return;
    setError(null);
    setAsking(true);
    setFiltersOpen(false);
    try {
      const historyPayload = turns.flatMap((t) => [
        { role: "user", content: t.question },
        { role: "assistant", content: t.answer.slice(0, 1200) },
      ]);
      const res = await apiFetch<AskResponse>("/api/v1/ai/ask", {
        method: "POST",
        body: JSON.stringify({
          question: q,
          audit_id: scopeAuditId ? Number(scopeAuditId) : null,
          source_type: sourceType || null,
          top_k: 8,
          history: historyPayload,
          compressed_context: compressedContext,
        }),
      });
      if (res.compressed_context !== undefined) setCompressedContext(res.compressed_context);
      if (res.context_usage) setContextUsage(res.context_usage);
      setTurns((prev) => [
        ...prev,
        {
          id: `${Date.now()}`,
          question: q,
          answer: res.answer,
          provider: res.provider,
          grounding: res.grounding || (res.sources.length > 0 ? "MODERATE" : "INSUFFICIENT"),
          sources: res.sources,
          follow_ups: res.follow_ups || [],
          timestamp: new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }),
        },
      ]);
      setQuestion("");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Query failed.");
    } finally {
      setAsking(false);
    }
  }

  async function onCopy(turn: ChatTurn) {
    try {
      await navigator.clipboard.writeText(turn.answer);
      setCopiedId(turn.id);
      setTimeout(() => setCopiedId(null), 1500);
    } catch {
      // clipboard unavailable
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

  const activeFilterCount = (scopeAuditId ? 1 : 0) + (sourceType ? 1 : 0);

  return (
    <AppShell>
      <div className="mx-auto flex h-[calc(100vh-5.5rem)] max-w-5xl flex-col">
        {/* Compact Top Strip */}
        <div className="mb-3 flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[#E5E9F0] pb-2.5">
          <div className="flex items-center gap-2">
            <button
              type="button"
              onClick={() => setTab("chat")}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                tab === "chat"
                  ? "bg-[#0F2540] text-white"
                  : "border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              Chat
            </button>
            <button
              type="button"
              onClick={() => setTab("discrepancy")}
              className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                tab === "discrepancy"
                  ? "bg-[#0F2540] text-white"
                  : "border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
              }`}
            >
              Conflict Check
            </button>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {status && (
              <button
                type="button"
                onClick={onConnectModel}
                disabled={connecting}
                title={status.status_message || (status.llm_online ? "Local AI model connected" : "Local AI model offline — click to retry")}
                className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold transition-colors ${
                  status.llm_online
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800 hover:bg-emerald-100"
                    : "border-rose-200 bg-rose-50 text-rose-800 hover:bg-rose-100"
                }`}
              >
                <span className={`h-2 w-2 rounded-full ${status.llm_online ? "bg-emerald-500" : "bg-rose-500"}`} />
                {connecting
                  ? "Checking…"
                  : status.llm_online
                  ? `Model: ${status.model}`
                  : "Local LLM Offline"}
              </button>
            )}
            {contextUsage && (
              <span
                title={`Rolling context window: ${contextUsage.used_tokens} / ${contextUsage.max_tokens} est. tokens (${contextUsage.compressed_turns} older turn(s) compressed)`}
                className="rounded-full border border-[#E5E9F0] bg-white px-2.5 py-1 font-mono text-[10px] font-medium text-slate-600"
              >
                Ctx {contextUsage.pct}%{contextUsage.compressed_turns > 0 ? ` · ${contextUsage.compressed_turns}c` : ""}
              </span>
            )}
            {status && (
              <span className="hidden rounded-full border border-[#E5E9F0] bg-white px-2.5 py-1 font-mono text-[10px] text-slate-600 sm:inline-flex">
                {status.indexed_chunks.toLocaleString()} chunks
              </span>
            )}
            {turns.length > 0 && tab === "chat" && (
              <button
                type="button"
                onClick={() => {
                  setTurns([]);
                  setCompressedContext("");
                  setContextUsage(null);
                }}
                className="rounded-lg border border-[#E5E9F0] bg-white px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50"
              >
                New Chat
              </button>
            )}
            <button
              type="button"
              onClick={onReindex}
              disabled={indexing}
              className="rounded-lg border border-[#E5E9F0] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#0F2540] hover:bg-slate-50 disabled:opacity-50"
            >
              {indexing ? "Syncing…" : "Re-Index"}
            </button>
          </div>
        </div>

        {error && (
          <div role="alert" className="mb-2 shrink-0 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">
            {error}
          </div>
        )}
        {toast && (
          <div role="status" className="mb-2 shrink-0 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
            {toast}
          </div>
        )}

        {tab === "chat" ? (
          <>
            {/* Scrollable Chat Thread */}
            <div className="min-h-0 flex-1 overflow-y-auto pr-1">
              {turns.length === 0 ? (
                <div className="flex h-full flex-col items-center justify-center py-6">
                  <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-[#0F2540] text-sky-300 shadow-sm">
                    <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                      <path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z" />
                    </svg>
                  </div>
                  <h1 className="text-lg font-bold text-[#0F172A]">What can I help you check today?</h1>
                  <p className="mt-1 max-w-lg text-center text-xs text-slate-500">
                    Ask live questions about your audits, plans, observations, action plans, workflows, or RBI circulars. Every answer cites exact database tables or PDF pages.
                  </p>

                  <div className="mt-6 grid w-full max-w-3xl grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                    {STARTER_CARDS.map((card) => (
                      <button
                        key={card.title}
                        type="button"
                        onClick={() => onAsk(undefined, card.prompt)}
                        className="group rounded-xl border border-[#E5E9F0] bg-white p-3.5 text-left shadow-sm transition-all hover:border-[#0F2540]/40 hover:shadow"
                      >
                        <div className="text-xs font-semibold text-[#0F2540] group-hover:text-sky-700">
                          {card.title}
                        </div>
                        <div className="mt-1 text-[11px] leading-snug text-slate-500">{card.desc}</div>
                      </button>
                    ))}
                  </div>
                </div>
              ) : (
                <div className="space-y-4 pb-4">
                  {turns.map((turn) => {
                    const g = groundingBadge(turn.grounding);
                    return (
                      <div key={turn.id} className="space-y-2.5">
                        {/* User Bubble */}
                        <div className="flex justify-end">
                          <div className="max-w-[78%] rounded-2xl rounded-br-sm bg-[#0F2540] px-4 py-2.5 text-[13px] text-white shadow-sm">
                            <div>{turn.question}</div>
                            <div className="mt-0.5 text-right text-[10px] text-sky-200/75">{turn.timestamp}</div>
                          </div>
                        </div>

                        {/* Assistant Card */}
                        <div className="flex gap-2.5">
                          <div className="mt-0.5 flex h-7 w-7 shrink-0 items-center justify-center rounded-lg bg-[#0F2540] text-sky-300">
                            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                              <path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z" />
                            </svg>
                          </div>
                          <div className="min-w-0 flex-1 rounded-2xl rounded-tl-sm border border-[#E5E9F0] bg-white p-4 shadow-sm space-y-3">
                            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${g.cls}`}>
                                  {g.label}
                                </span>
                                <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[10px] text-slate-600">
                                  {turn.provider}
                                </span>
                              </div>
                              <button
                                type="button"
                                onClick={() => onCopy(turn)}
                                className="rounded border border-[#E5E9F0] bg-slate-50 px-2 py-0.5 text-[10px] font-semibold text-slate-600 hover:bg-slate-100"
                              >
                                {copiedId === turn.id ? "Copied" : "Copy"}
                              </button>
                            </div>

                            <StructuredMarkdown content={turn.answer} />

                            {/* Compact Expandable Sources */}
                            {turn.sources.length > 0 && (
                              <div className="border-t border-slate-100 pt-2.5">
                                <div className="mb-1.5 flex flex-wrap gap-1.5">
                                  {turn.sources.map((src, idx) => {
                                    const key = `${turn.id}-${idx}`;
                                    const open = !!expandedSrc[key];
                                    return (
                                      <button
                                        key={key}
                                        type="button"
                                        onClick={() => setExpandedSrc((p) => ({ ...p, [key]: !p[key] }))}
                                        className={`inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-medium transition-colors ${
                                          open
                                            ? "border-[#0F2540] bg-[#0F2540] text-white"
                                            : "border-[#E5E9F0] bg-slate-50 text-slate-700 hover:bg-slate-100"
                                        }`}
                                      >
                                        <span>[{src.citation_num ?? idx + 1}]</span>
                                        <span className="max-w-[160px] truncate">{src.source_ref}</span>
                                        {src.relevance_pct !== undefined && <span className="opacity-75">{src.relevance_pct}%</span>}
                                      </button>
                                    );
                                  })}
                                </div>
                                {turn.sources.map((src, idx) => {
                                  const key = `${turn.id}-${idx}`;
                                  if (!expandedSrc[key]) return null;
                                  return (
                                    <div key={`exp-${key}`} className="mt-1.5 rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] p-2.5 text-xs">
                                      <div className="font-medium text-[#0F2540]">
                                        [{src.citation_num ?? idx + 1}] {src.origin || src.source_type}
                                      </div>
                                      <p className="mt-1 text-slate-700">{src.excerpt}</p>
                                    </div>
                                  );
                                })}
                              </div>
                            )}

                            {/* Guided Follow-Up Suggestions */}
                            {turn.follow_ups.length > 0 && (
                              <div className="flex flex-wrap gap-1.5 border-t border-slate-100 pt-2.5">
                                <span className="self-center text-[10px] font-semibold uppercase tracking-wide text-slate-400 mr-1">
                                  Next:
                                </span>
                                {turn.follow_ups.map((fq) => (
                                  <button
                                    key={fq}
                                    type="button"
                                    onClick={() => onAsk(undefined, fq)}
                                    className="rounded-full border border-sky-200 bg-sky-50/70 px-2.5 py-1 text-[11px] font-medium text-sky-900 hover:bg-sky-100"
                                  >
                                    {fq}
                                  </button>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      </div>
                    );
                  })}

                  {asking && (
                    <div className="flex items-center gap-2.5 text-xs text-slate-500">
                      <div className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#0F2540] text-sky-300">…</div>
                      <span>Checking live PRAMAAN database & RBI circulars…</span>
                    </div>
                  )}
                  <div ref={scrollEndRef} />
                </div>
              )}
            </div>

            {/* Slim Bottom ChatGPT-style Composer */}
            <div className="relative mt-2 shrink-0">
              {filtersOpen && (
                <div className="mb-2 grid grid-cols-1 gap-2 rounded-xl border border-[#E5E9F0] bg-white p-3 shadow-lg sm:grid-cols-2">
                  <select
                    aria-label="Audit Scope"
                    value={scopeAuditId}
                    onChange={(e) => setScopeAuditId(e.target.value)}
                    className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-1.5 text-xs text-slate-800"
                  >
                    <option value="">Scope: Entire Project + RBI PDFs</option>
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
                    className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-1.5 text-xs text-slate-800"
                  >
                    {SOURCE_TYPE_OPTIONS.map((o) => (
                      <option key={o.value} value={o.value}>
                        Source: {o.label}
                      </option>
                    ))}
                  </select>
                </div>
              )}

              <form
                onSubmit={onAsk}
                className="flex items-center gap-2 rounded-2xl border border-[#CBD5E1] bg-white px-3 py-2 shadow-sm focus-within:border-[#0F2540] focus-within:ring-2 focus-within:ring-[#0F2540]/10"
              >
                <button
                  type="button"
                  onClick={() => setFiltersOpen((v) => !v)}
                  title="Scope & source filters"
                  className={`relative inline-flex h-8 w-8 shrink-0 items-center justify-center rounded-lg border transition-colors ${
                    activeFilterCount > 0 || filtersOpen
                      ? "border-[#0F2540] bg-[#0F2540] text-white"
                      : "border-[#E5E9F0] bg-slate-50 text-slate-600 hover:bg-slate-100"
                  }`}
                >
                  <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                    <path d="M4 6h16M7 12h10M10 18h4" strokeLinecap="round" />
                  </svg>
                  {activeFilterCount > 0 && (
                    <span className="absolute -right-1 -top-1 flex h-3.5 w-3.5 items-center justify-center rounded-full bg-sky-400 text-[9px] font-bold text-slate-900">
                      {activeFilterCount}
                    </span>
                  )}
                </button>
                <input
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask anything — e.g. 'How many audit plans are executed?' or 'Guide me'"
                  className="flex-1 bg-transparent px-1 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={asking || question.trim().length < 2}
                  className="inline-flex h-8 items-center rounded-xl bg-[#0F2540] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-40"
                >
                  Send
                </button>
              </form>
            </div>
          </>
        ) : (
          <div className="min-h-0 flex-1 space-y-3 overflow-y-auto">
            <div className="flex flex-col gap-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:flex-row sm:items-end">
              <label className="flex-1 text-xs font-medium text-slate-600">
                Select Audit Engagement
                <select
                  value={checkAuditId}
                  onChange={(e) => setCheckAuditId(e.target.value)}
                  className="mt-1 block w-full rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-2 text-xs text-slate-800"
                >
                  {audits.map((a) => (
                    <option key={a.id} value={String(a.id)}>
                      {a.display_id} — {a.entity_name} ({a.audit_title})
                    </option>
                  ))}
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
              <div className="space-y-2.5">
                <div className="flex items-center justify-between rounded-xl border border-[#E5E9F0] bg-white px-4 py-2.5 text-xs">
                  <span className="font-semibold text-[#0F172A]">
                    {scanResult.audit_display_id}: {scanResult.discrepancies.length} conflict(s) found
                  </span>
                  <span className="text-slate-500">Scanned {scanResult.documents_scanned} document(s)</span>
                </div>
                {scanResult.discrepancies.length === 0 ? (
                  <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-6 text-center text-xs font-medium text-emerald-800">
                    No conflicting dates or INR monetary figures found in this audit&apos;s narrative text.
                  </div>
                ) : (
                  scanResult.discrepancies.map((d, i) => (
                    <div key={d.id || i} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm space-y-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="rounded border border-amber-200 bg-amber-50 px-2 py-0.5 font-mono text-[10px] font-semibold text-amber-800">
                          {d.conflict_type}
                        </span>
                        <span className="text-xs font-semibold text-[#0F172A]">{d.explanation}</span>
                      </div>
                      <div className="grid grid-cols-1 gap-2 md:grid-cols-2">
                        <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                          <div className="font-mono text-[10px] font-semibold text-[#0F2540]">{d.source_a.doc_id}</div>
                          <p className="mt-1 text-slate-800">{d.source_a.quote}</p>
                        </div>
                        <div className="rounded-lg border border-slate-200 bg-slate-50 p-2.5 text-xs">
                          <div className="font-mono text-[10px] font-semibold text-[#0F2540]">{d.source_b.doc_id}</div>
                          <p className="mt-1 text-slate-800">{d.source_b.quote}</p>
                        </div>
                      </div>
                    </div>
                  ))
                )}
              </div>
            )}
          </div>
        )}
      </div>
    </AppShell>
  );
}
