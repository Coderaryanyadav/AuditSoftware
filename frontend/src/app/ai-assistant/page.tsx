"use client";

import Link from "next/link";
import { Fragment, useCallback, useEffect, useRef, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface AiStatus {
  llm_online: boolean;
  provider: string;
  model: string | null;
  endpoint?: string | null;
  status_message?: string;
  indexed_chunks: number;
}

interface ModelsResp {
  endpoint: string | null;
  chat_models: string[];
  embedding_models: string[];
  active_model: string | null;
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
}

interface ThreadSummary {
  id: number;
  title: string;
  compressed_context: string;
  updated_at_utc: string | null;
}

interface ChatTurn {
  id: string;
  message_id?: number;
  question: string;
  answer: string;
  provider: string;
  grounding: string;
  sources: RagSource[];
  follow_ups: string[];
  latency_ms?: number | null;
  feedback?: "UP" | "DOWN" | null;
  timestamp: string;
}

interface AuditSummary {
  id: number;
  display_id: string;
  audit_title: string;
  entity_name: string;
}

interface DiscrepancyItem {
  id: string;
  conflict_type: string;
  explanation: string;
  source_a: { doc_id: string; title: string; quote: string };
  source_b: { doc_id: string; title: string; quote: string };
}

interface DiscrepancyResponse {
  audit_display_id: string;
  documents_scanned: number;
  discrepancies: DiscrepancyItem[];
}

const ID_ROUTES: Record<string, string> = {
  ENT: "/entities",
  MTH: "/methodology",
  ERA: "/risk-assessment",
  PLN: "/planning",
  AUD: "/audits",
  OBS: "/findings",
  ACT: "/findings",
  CAU: "/universes",
  RSK: "/universes",
  CTR: "/universes",
  IND: "/universes",
  CHK: "/universes",
  STD: "/crosswalk",
  ING: "/ingestion",
  LOG: "/admin/logs",
};

const STARTER_CARDS = [
  { title: "Audit Plan Execution", prompt: "How many audit plans are executed?", desc: "Live counts of planned, active & finalized audits" },
  { title: "Full Bank Overview", prompt: "Give me a full bank audit overview", desc: "Entities, ERAs, plans, audits, findings & actions" },
  { title: "High-Severity Findings", prompt: "Show open High-severity observations", desc: "Open H-rated findings with due dates & owners" },
  { title: "Overdue Action Plans", prompt: "Which action plans are overdue?", desc: "Pending remediation past target date" },
  { title: "36-Month Ceiling Watch", prompt: "Which entities are nearing the 36-month ceiling?", desc: "Unaudited or overdue entities per RBI norms" },
  { title: "Guide Me (Workflow)", prompt: "Guide me through the full RBIA workflow", desc: "Step-by-step walkthrough across PRAMAAN" },
];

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

/** Inline Markdown with clickable PRAMAAN display ID links & clean italics. */
function renderInline(text: string): React.ReactNode[] {
  const nodes: React.ReactNode[] = [];
  const pattern = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*\n]+\*|(?<![A-Za-z0-9])_[^_\n]+_(?![A-Za-z0-9])|\b[A-Z]{3}-\d{4}-\d{9}\b)/g;
  let last = 0;
  let m: RegExpExecArray | null;
  let key = 0;
  while ((m = pattern.exec(text)) !== null) {
    if (m.index > last) nodes.push(<Fragment key={`t${key++}`}>{text.slice(last, m.index)}</Fragment>);
    const tok = m[0];
    if (tok.startsWith("**") && tok.endsWith("**")) {
      nodes.push(<strong key={`b${key++}`} className="font-semibold text-[#0F172A]">{tok.slice(2, -2)}</strong>);
    } else if (tok.startsWith("`") && tok.endsWith("`")) {
      const inner = tok.slice(1, -1);
      const idMatch = inner.match(/^([A-Z]{3})-\d{4}-\d{9}$/);
      if (idMatch && ID_ROUTES[idMatch[1]]) {
        nodes.push(
          <Link key={`cl${key++}`} href={ID_ROUTES[idMatch[1]]} className="rounded bg-sky-50 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-sky-800 underline decoration-sky-300 hover:bg-sky-100">
            {inner}
          </Link>
        );
      } else {
        nodes.push(<code key={`c${key++}`} className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-[#0F2540]">{inner}</code>);
      }
    } else if (/^[A-Z]{3}-\d{4}-\d{9}$/.test(tok) && ID_ROUTES[tok.slice(0, 3)]) {
      nodes.push(
        <Link key={`id${key++}`} href={ID_ROUTES[tok.slice(0, 3)]} className="font-mono text-[11px] font-semibold text-sky-800 underline decoration-sky-300 hover:text-sky-900">
          {tok}
        </Link>
      );
    } else if ((tok.startsWith("_") && tok.endsWith("_")) || (tok.startsWith("*") && tok.endsWith("*"))) {
      nodes.push(<em key={`i${key++}`} className="italic text-slate-600">{tok.slice(1, -1)}</em>);
    }
    last = m.index + tok.length;
  }
  if (last < text.length) nodes.push(<Fragment key={`t${key++}`}>{text.slice(last)}</Fragment>);
  return nodes;
}

function StructuredMarkdown({ content }: { content: string }) {
  const lines = content.split("\n");
  const blocks: React.ReactNode[] = [];
  let i = 0;
  let bKey = 0;
  while (i < lines.length) {
    const trimmed = lines[i].trim();
    if (!trimmed) { i++; continue; }
    if (trimmed.startsWith("### ")) {
      blocks.push(<h3 key={`h${bKey++}`} className="mt-3.5 first:mt-0 border-b border-slate-100 pb-1 text-[13.5px] font-bold text-[#0F2540]">{renderInline(trimmed.slice(4))}</h3>);
      i++; continue;
    }
    if (trimmed.startsWith("> ")) {
      blocks.push(<blockquote key={`q${bKey++}`} className="my-2 rounded-r-lg border-l-4 border-amber-400 bg-amber-50/70 px-3 py-2 text-xs text-amber-900">{renderInline(trimmed.slice(2))}</blockquote>);
      i++; continue;
    }
    if (trimmed.startsWith("|") && trimmed.endsWith("|")) {
      const tLines: string[] = [];
      while (i < lines.length && lines[i].trim().startsWith("|") && lines[i].trim().endsWith("|")) { tLines.push(lines[i].trim()); i++; }
      if (tLines.length >= 2) {
        const parse = (r: string) => r.slice(1, -1).split("|").map((c) => c.trim());
        const headers = parse(tLines[0]);
        const body = tLines.slice(2).map(parse);
        blocks.push(
          <div key={`tb${bKey++}`} className="my-2 overflow-x-auto rounded-lg border border-[#E5E9F0]">
            <table className="min-w-full divide-y divide-[#E5E9F0] text-left text-xs">
              <thead className="bg-slate-50"><tr>{headers.map((h, hi) => <th key={hi} className="whitespace-nowrap px-3 py-2 font-semibold text-slate-700">{h}</th>)}</tr></thead>
              <tbody className="divide-y divide-slate-100 bg-white">
                {body.map((row, ri) => (
                  <tr key={ri} className={ri % 2 === 1 ? "bg-slate-50/40" : "bg-white"}>
                    {row.map((cell, ci) => (
                      <td key={ci} className={`px-3 py-2 align-top ${ci === 0 && headers[0] === "Field" ? "w-44 whitespace-nowrap font-semibold text-slate-600" : "text-slate-800"}`}>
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
      while (i < lines.length && /^\d+\.\s/.test(lines[i].trim())) { items.push(lines[i].trim().replace(/^\d+\.\s/, "")); i++; }
      blocks.push(<ol key={`ol${bKey++}`} className="my-1.5 list-decimal space-y-1.5 pl-5 text-[13px] text-slate-800">{items.map((it, li) => <li key={li}>{renderInline(it)}</li>)}</ol>);
      continue;
    }
    if (trimmed.startsWith("- ") || trimmed.startsWith("* ")) {
      const items: string[] = [];
      while (i < lines.length && (lines[i].trim().startsWith("- ") || lines[i].trim().startsWith("* "))) { items.push(lines[i].trim().slice(2)); i++; }
      blocks.push(<ul key={`ul${bKey++}`} className="my-1.5 list-disc space-y-1 pl-5 text-[13px] text-slate-800">{items.map((it, li) => <li key={li}>{renderInline(it)}</li>)}</ul>);
      continue;
    }
    blocks.push(<p key={`p${bKey++}`} className="my-1 text-[13px] leading-relaxed text-slate-800">{renderInline(trimmed)}</p>);
    i++;
  }
  return <div className="space-y-1">{blocks}</div>;
}

function groundingBadge(level: string) {
  switch ((level || "").toUpperCase()) {
    case "HIGH": return { cls: "border-emerald-200 bg-emerald-50 text-emerald-800", label: "Verified · Exact" };
    case "MODERATE": return { cls: "border-sky-200 bg-sky-50 text-sky-800", label: "Grounded" };
    case "CONVERSATIONAL": return { cls: "border-indigo-200 bg-indigo-50 text-indigo-800", label: "Assistant" };
    case "LOW": return { cls: "border-amber-200 bg-amber-50 text-amber-800", label: "Low Match" };
    default: return { cls: "border-slate-200 bg-slate-100 text-slate-700", label: "Out of Scope" };
  }
}

export default function AiAssistantPage() {
  const [tab, setTab] = useState<"chat" | "discrepancy">("chat");
  const [sidebarOpen, setSidebarOpen] = useState(true);
  const [status, setStatus] = useState<AiStatus | null>(null);
  const [modelsInfo, setModelsInfo] = useState<ModelsResp | null>(null);
  const [audits, setAudits] = useState<AuditSummary[]>([]);
  const [threads, setThreads] = useState<ThreadSummary[]>([]);
  const [activeThreadId, setActiveThreadId] = useState<number | null>(null);
  const [turns, setTurns] = useState<ChatTurn[]>([]);
  const [compressedContext, setCompressedContext] = useState("");
  const [contextUsage, setContextUsage] = useState<ContextUsage | null>(null);
  const [question, setQuestion] = useState("");
  const [scopeAuditId, setScopeAuditId] = useState("");
  const [sourceType, setSourceType] = useState("");
  const [filtersOpen, setFiltersOpen] = useState(false);
  const [asking, setAsking] = useState(false);
  const [indexing, setIndexing] = useState(false);
  const [connecting, setConnecting] = useState(false);
  const [toast, setToast] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [expandedSrc, setExpandedSrc] = useState<Record<string, boolean>>({});
  const [drawerSource, setDrawerSource] = useState<RagSource | null>(null);
  const [copiedId, setCopiedId] = useState<string | null>(null);
  const [checkAuditId, setCheckAuditId] = useState("");
  const [scanning, setScanning] = useState(false);
  const [scanResult, setScanResult] = useState<DiscrepancyResponse | null>(null);
  const scrollEndRef = useRef<HTMLDivElement>(null);

  const loadMeta = useCallback(async () => {
    try {
      const [st, auds, ths, mods] = await Promise.all([
        apiFetch<AiStatus>("/api/v1/ai/status"),
        apiFetch<AuditSummary[]>("/api/v1/audits"),
        apiFetch<ThreadSummary[]>("/api/v1/ai/threads"),
        apiFetch<ModelsResp>("/api/v1/ai/models"),
      ]);
      setStatus(st);
      setAudits(auds);
      setThreads(ths);
      setModelsInfo(mods);
      if (auds.length > 0 && !checkAuditId) setCheckAuditId(String(auds[0].id));
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to load AI status.");
    }
  }, [checkAuditId]);

  useEffect(() => { loadMeta(); }, [loadMeta]);
  useEffect(() => { scrollEndRef.current?.scrollIntoView({ behavior: "smooth" }); }, [turns.length, asking]);
  useEffect(() => {
    const onEsc = (e: KeyboardEvent) => { if (e.key === "Escape") setDrawerSource(null); };
    window.addEventListener("keydown", onEsc);
    return () => window.removeEventListener("keydown", onEsc);
  }, []);

  async function openThread(threadId: number) {
    setError(null);
    try {
      const res = await apiFetch<{
        id: number; title: string; compressed_context: string;
        messages: { id: number; role: string; content: string; provider?: string; grounding?: string; sources: RagSource[]; follow_ups: string[]; context_usage?: ContextUsage; latency_ms?: number; feedback?: "UP" | "DOWN" | null; created_at_utc?: string; }[];
      }>(`/api/v1/ai/threads/${threadId}`);
      setActiveThreadId(res.id);
      setCompressedContext(res.compressed_context || "");
      const pairs: ChatTurn[] = [];
      let pendingQ = "";
      for (const m of res.messages) {
        if (m.role === "user") {
          pendingQ = m.content;
        } else {
          pairs.push({
            id: `m-${m.id}`,
            message_id: m.id,
            question: pendingQ,
            answer: m.content,
            provider: m.provider || "pramaan",
            grounding: m.grounding || "MODERATE",
            sources: m.sources || [],
            follow_ups: m.follow_ups || [],
            latency_ms: m.latency_ms,
            feedback: m.feedback ?? null,
            timestamp: m.created_at_utc ? new Date(m.created_at_utc).toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" }) : "",
          });
          if (m.context_usage?.max_tokens) setContextUsage(m.context_usage);
          pendingQ = "";
        }
      }
      setTurns(pairs);
      setTab("chat");
    } catch (e) {
      setError(e instanceof Error ? e.message : "Could not open chat.");
    }
  }

  async function onDeleteThread(threadId: number, e: React.MouseEvent) {
    e.stopPropagation();
    try {
      await apiFetch(`/api/v1/ai/threads/${threadId}`, { method: "DELETE" });
      setThreads((p) => p.filter((t) => t.id !== threadId));
      if (activeThreadId === threadId) { setActiveThreadId(null); setTurns([]); setCompressedContext(""); setContextUsage(null); }
    } catch { /* ignore */ }
  }

  async function onConnectModel() {
    setConnecting(true); setError(null);
    try {
      const res = await apiFetch<AiStatus>("/api/v1/ai/connect", { method: "POST" });
      setStatus((prev) => ({ ...(prev || { indexed_chunks: 0 }), ...res }));
      const mods = await apiFetch<ModelsResp>("/api/v1/ai/models");
      setModelsInfo(mods);
      setToast(res.llm_online ? `Connected to ${res.model}` : (res.status_message || "Local LLM offline."));
      setTimeout(() => setToast(null), 5000);
    } finally { setConnecting(false); }
  }

  async function onSelectModel(model: string) {
    const res = await apiFetch<AiStatus>("/api/v1/ai/model", { method: "POST", body: JSON.stringify({ model }) });
    setStatus((prev) => ({ ...(prev || { indexed_chunks: 0 }), ...res }));
    setToast(`Selected model: ${model}`);
    setTimeout(() => setToast(null), 3000);
  }

  async function onReindex() {
    setIndexing(true); setError(null);
    try {
      const res = await apiFetch<{ total_chunks: number }>("/api/v1/ai/index-all", { method: "POST" });
      setToast(`Indexed ${res.total_chunks.toLocaleString()} chunks.`);
      await loadMeta();
      setTimeout(() => setToast(null), 4000);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Re-index failed.");
    } finally { setIndexing(false); }
  }

  async function onAsk(e?: React.FormEvent, preset?: string) {
    if (e) e.preventDefault();
    const q = (preset ?? question).trim();
    if (q.length < 2 || asking) return;
    setError(null); setAsking(true); setFiltersOpen(false);
    const tempId = `tmp-${Date.now()}`;
    const ts = new Date().toLocaleTimeString("en-IN", { hour: "2-digit", minute: "2-digit" });
    setTurns((prev) => [...prev, { id: tempId, question: q, answer: "", provider: "streaming…", grounding: "MODERATE", sources: [], follow_ups: [], timestamp: ts }]);
    setQuestion("");

    try {
      const historyPayload = turns.flatMap((t) => [
        { role: "user", content: t.question },
        { role: "assistant", content: t.answer.slice(0, 1200) },
      ]);
      const res = await fetch(`${API_BASE}/api/v1/ai/ask/stream`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          question: q,
          thread_id: activeThreadId,
          audit_id: scopeAuditId ? Number(scopeAuditId) : null,
          source_type: sourceType || null,
          top_k: 8,
          history: historyPayload,
          compressed_context: compressedContext,
        }),
      });
      if (!res.ok || !res.body) throw new Error(`Request failed (HTTP ${res.status})`);
      const reader = res.body.getReader();
      const dec = new TextDecoder();
      let buf = "";
      while (true) {
        const { value, done } = await reader.read();
        if (done) break;
        buf += dec.decode(value, { stream: true });
        const parts = buf.split("\n\n");
        buf = parts.pop() || "";
        for (const chunk of parts) {
          if (!chunk.startsWith("data: ")) continue;
          const evt = JSON.parse(chunk.slice(6));
          if (evt.type === "delta") {
            setTurns((prev) => prev.map((t) => (t.id === tempId ? { ...t, answer: t.answer + evt.text } : t)));
          } else if (evt.type === "done") {
            setTurns((prev) =>
              prev.map((t) =>
                t.id === tempId
                  ? {
                      ...t,
                      message_id: evt.message_id,
                      provider: evt.provider,
                      grounding: evt.grounding,
                      sources: evt.sources || [],
                      follow_ups: evt.follow_ups || [],
                      latency_ms: evt.latency_ms,
                    }
                  : t
              )
            );
            if (evt.thread_id) setActiveThreadId(evt.thread_id);
            if (evt.compressed_context !== undefined) setCompressedContext(evt.compressed_context);
            if (evt.context_usage) setContextUsage(evt.context_usage);
          }
        }
      }
      const ths = await apiFetch<ThreadSummary[]>("/api/v1/ai/threads");
      setThreads(ths);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Query failed.");
      setTurns((prev) => prev.filter((t) => t.id !== tempId));
    } finally {
      setAsking(false);
    }
  }

  async function onFeedback(turn: ChatTurn, fb: "UP" | "DOWN") {
    if (!turn.message_id) return;
    await apiFetch(`/api/v1/ai/messages/${turn.message_id}/feedback`, { method: "POST", body: JSON.stringify({ feedback: fb }) });
    setTurns((prev) => prev.map((t) => (t.id === turn.id ? { ...t, feedback: fb } : t)));
  }

  function onExportMd(turn: ChatTurn) {
    const md = `# PRAMAAN AI Answer\n\n**Question:** ${turn.question}\n**Provider:** ${turn.provider}\n**Grounding:** ${turn.grounding}\n\n${turn.answer}\n`;
    const blob = new Blob([md], { type: "text/markdown" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url; a.download = `pramaan-ai-${Date.now()}.md`; a.click();
    URL.revokeObjectURL(url);
  }

  async function onCopy(turn: ChatTurn) {
    try { await navigator.clipboard.writeText(turn.answer); setCopiedId(turn.id); setTimeout(() => setCopiedId(null), 1500); } catch { /* ignore */ }
  }

  async function onScanDiscrepancies() {
    if (!checkAuditId) return;
    setScanning(true); setError(null);
    try {
      setScanResult(await apiFetch<DiscrepancyResponse>(`/api/v1/ai/audits/${Number(checkAuditId)}/discrepancies`, { method: "POST" }));
    } catch (err) { setError(err instanceof Error ? err.message : "Scan failed."); }
    finally { setScanning(false); }
  }

  const activeFilterCount = (scopeAuditId ? 1 : 0) + (sourceType ? 1 : 0);

  return (
    <AppShell>
      <div className="mx-auto flex h-[calc(100vh-5.5rem)] max-w-6xl gap-3">
        {/* Persistent Chat History Sidebar */}
        {sidebarOpen && tab === "chat" && (
          <aside className="hidden w-56 shrink-0 flex-col rounded-xl border border-[#E5E9F0] bg-white p-2.5 shadow-sm md:flex">
            <button
              type="button"
              onClick={() => { setActiveThreadId(null); setTurns([]); setCompressedContext(""); setContextUsage(null); }}
              className="mb-2 w-full rounded-lg bg-[#0F2540] px-3 py-2 text-xs font-semibold text-white hover:bg-[#1E324B]"
            >
              + New Chat
            </button>
            <div className="mb-1 px-1 text-[11px] font-bold uppercase tracking-wider text-slate-400">Saved Chats</div>
            <div className="min-h-0 flex-1 space-y-1 overflow-y-auto">
              {threads.length === 0 ? (
                <div className="px-2 py-4 text-center text-[11px] text-slate-400">No saved chats yet.</div>
              ) : (
                threads.map((t) => (
                  <div
                    key={t.id}
                    onClick={() => openThread(t.id)}
                    className={`group flex cursor-pointer items-center justify-between gap-1 rounded-lg px-2.5 py-1.5 text-[11px] ${
                      activeThreadId === t.id ? "bg-[#0F2540]/10 font-semibold text-[#0F2540]" : "text-slate-700 hover:bg-slate-100"
                    }`}
                  >
                    <span className="truncate">{t.title}</span>
                    <button type="button" onClick={(e) => onDeleteThread(t.id, e)} className="hidden text-slate-400 hover:text-rose-600 group-hover:inline">×</button>
                  </div>
                ))
              )}
            </div>
          </aside>
        )}

        {/* Main Workspace */}
        <div className="flex min-w-0 flex-1 flex-col">
          {/* Compact Top Strip */}
          <div className="mb-2.5 flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-[#E5E9F0] pb-2">
            <div className="flex items-center gap-1.5">
              {tab === "chat" && (
                <button type="button" onClick={() => setSidebarOpen((v) => !v)} title="Toggle chat history" className="hidden rounded-lg border border-[#E5E9F0] bg-white px-2 py-1.5 text-xs text-slate-600 hover:bg-slate-50 md:inline-flex">☰</button>
              )}
              <button type="button" onClick={() => setTab("chat")} className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${tab === "chat" ? "bg-[#0F2540] text-white" : "border border-[#E5E9F0] bg-white text-slate-700"}`}>Chat</button>
              <button type="button" onClick={() => setTab("discrepancy")} className={`rounded-lg px-3 py-1.5 text-xs font-semibold ${tab === "discrepancy" ? "bg-[#0F2540] text-white" : "border border-[#E5E9F0] bg-white text-slate-700"}`}>Conflict Check</button>
            </div>

            <div className="flex flex-wrap items-center gap-1.5">
              {modelsInfo && modelsInfo.chat_models.length > 0 && (
                <select
                  aria-label="Local model selector"
                  value={modelsInfo.active_model || ""}
                  onChange={(e) => onSelectModel(e.target.value)}
                  className="rounded-full border border-[#E5E9F0] bg-white px-2.5 py-1 text-[11px] text-slate-700"
                >
                  {modelsInfo.chat_models.map((m) => <option key={m} value={m}>{m}</option>)}
                </select>
              )}
              {status && (
                <button
                  type="button"
                  onClick={onConnectModel}
                  disabled={connecting}
                  title={status.status_message || "Click to reconnect local model"}
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold ${
                    status.llm_online ? "border-emerald-200 bg-emerald-50 text-emerald-800" : "border-rose-200 bg-rose-50 text-rose-800"
                  }`}
                >
                  <span className={`h-2 w-2 rounded-full ${status.llm_online ? "bg-emerald-500" : "bg-rose-500"}`} />
                  {connecting ? "Checking…" : status.llm_online ? `Model: ${status.model}` : "Local LLM Offline"}
                </button>
              )}
              {contextUsage && (
                <span className="rounded-full border border-[#E5E9F0] bg-white px-2 py-1 font-mono text-[11px] text-slate-600" title={`${contextUsage.used_tokens}/${contextUsage.max_tokens} est. tokens`}>
                  Ctx {contextUsage.pct}%{contextUsage.compressed_turns > 0 ? ` · ${contextUsage.compressed_turns}c` : ""}
                </span>
              )}
              <button type="button" onClick={onReindex} disabled={indexing} className="rounded-lg border border-[#E5E9F0] bg-white px-2.5 py-1 text-[11px] font-semibold text-[#0F2540] hover:bg-slate-50 disabled:opacity-50">
                {indexing ? "Syncing…" : "Re-Index"}
              </button>
            </div>
          </div>

          {error && <div role="alert" className="mb-2 rounded-lg border border-rose-200 bg-rose-50 px-3 py-2 text-xs text-rose-800">{error}</div>}
          {toast && <div role="status" className="mb-2 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">{toast}</div>}

          {tab === "chat" ? (
            <>
              <div className="min-h-0 flex-1 overflow-y-auto pr-1">
                {turns.length === 0 ? (
                  <div className="flex h-full flex-col items-center justify-center py-6">
                    <div className="mb-3 flex h-11 w-11 items-center justify-center rounded-2xl bg-[#0F2540] text-sky-300 shadow-sm">
                      <svg className="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}><path d="M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z" /></svg>
                    </div>
                    <h1 className="text-lg font-bold text-[#0F172A]">What can I help you check today?</h1>
                    <p className="mt-1 max-w-lg text-center text-xs text-slate-500">
                      Zero-hallucination answers strictly from live PRAMAAN PostgreSQL tables & indexed RBI PDFs—with clickable sources below every answer.
                    </p>
                    <div className="mt-5 grid w-full max-w-3xl grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-3">
                      {STARTER_CARDS.map((card) => (
                        <button key={card.title} type="button" onClick={() => onAsk(undefined, card.prompt)} className="rounded-xl border border-[#E5E9F0] bg-white p-3.5 text-left shadow-sm transition-all hover:border-[#0F2540]/40 hover:shadow">
                          <div className="text-xs font-semibold text-[#0F2540]">{card.title}</div>
                          <div className="mt-1 text-[11px] text-slate-500">{card.desc}</div>
                        </button>
                      ))}
                    </div>
                  </div>
                ) : (
                  <div className="space-y-4 pb-4">
                    {turns.map((turn) => {
                      const g = groundingBadge(turn.grounding);
                      return (
                        <div key={turn.id} className="space-y-2">
                          <div className="flex justify-end">
                            <div className="max-w-[78%] rounded-2xl rounded-br-sm bg-[#0F2540] px-4 py-2 text-[13px] text-white shadow-sm">
                              <div>{turn.question}</div>
                              <div className="mt-0.5 text-right text-[11px] text-sky-200/75">{turn.timestamp}</div>
                            </div>
                          </div>
                          <div className="rounded-2xl rounded-tl-sm border border-[#E5E9F0] bg-white p-4 shadow-sm space-y-2.5">
                            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-slate-100 pb-2">
                              <div className="flex flex-wrap items-center gap-1.5">
                                <span className={`rounded-full border px-2 py-0.5 text-[11px] font-semibold ${g.cls}`}>{g.label}</span>
                                <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] text-slate-600">{turn.provider}</span>
                                {turn.latency_ms !== undefined && turn.latency_ms !== null && (
                                  <span className="font-mono text-[11px] text-slate-400">{turn.latency_ms}ms</span>
                                )}
                              </div>
                              <div className="flex items-center gap-1">
                                <button type="button" onClick={() => onFeedback(turn, "UP")} title="Accurate" className={`rounded border px-1.5 py-0.5 text-[11px] ${turn.feedback === "UP" ? "border-emerald-300 bg-emerald-50 text-emerald-700" : "border-[#E5E9F0] text-slate-500 hover:bg-slate-50"}`}>👍</button>
                                <button type="button" onClick={() => onFeedback(turn, "DOWN")} title="Needs improvement" className={`rounded border px-1.5 py-0.5 text-[11px] ${turn.feedback === "DOWN" ? "border-rose-300 bg-rose-50 text-rose-700" : "border-[#E5E9F0] text-slate-500 hover:bg-slate-50"}`}>👎</button>
                                <button type="button" onClick={() => onExportMd(turn)} className="rounded border border-[#E5E9F0] bg-slate-50 px-2 py-0.5 text-[11px] font-semibold text-slate-600 hover:bg-slate-100">Export .md</button>
                                <button type="button" onClick={() => onCopy(turn)} className="rounded border border-[#E5E9F0] bg-slate-50 px-2 py-0.5 text-[11px] font-semibold text-slate-600 hover:bg-slate-100">{copiedId === turn.id ? "Copied" : "Copy"}</button>
                              </div>
                            </div>
                            <StructuredMarkdown content={turn.answer} />
                            {(() => {
                              const pctMatch = turn.answer.match(/\*\*(\d{1,3})%\*\*\s*execution/i);
                              if (!pctMatch) return null;
                              const pctVal = Math.min(100, Math.max(0, Number(pctMatch[1])));
                              return (
                                <div className="rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2">
                                  <div className="mb-1 flex justify-between text-[11px] font-semibold text-slate-600">
                                    <span>Audit Plan Execution Progress</span>
                                    <span className="font-mono text-[#0F2540]">{pctVal}%</span>
                                  </div>
                                  <div className="h-2 w-full overflow-hidden rounded-full bg-slate-200">
                                    <div className="h-full rounded-full bg-emerald-500 transition-all" style={{ width: `${pctVal}%` }} />
                                  </div>
                                </div>
                              );
                            })()}
                            {turn.sources.length > 0 && (
                              <div className="border-t border-slate-100 pt-2">
                                <div className="flex flex-wrap gap-1.5">
                                  {turn.sources.map((src, idx) => {
                                    const k = `${turn.id}-${idx}`;
                                    const open = !!expandedSrc[k];
                                    return (
                                      <button key={k} type="button" onClick={() => { setExpandedSrc((p) => ({ ...p, [k]: !p[k] })); setDrawerSource(src); }} className={`inline-flex items-center gap-1 rounded-full border px-2 py-0.5 font-mono text-[11px] ${open ? "border-[#0F2540] bg-[#0F2540] text-white" : "border-[#E5E9F0] bg-slate-50 text-slate-700 hover:bg-slate-100"}`}>
                                        <span>[{src.citation_num ?? idx + 1}]</span>
                                        <span className="max-w-[160px] truncate">{src.source_ref}</span>
                                        {src.relevance_pct !== undefined && <span className="opacity-75">{src.relevance_pct}%</span>}
                                      </button>
                                    );
                                  })}
                                </div>
                              </div>
                            )}
                            {turn.follow_ups.length > 0 && (
                              <div className="flex flex-wrap gap-1.5 border-t border-slate-100 pt-2">
                                <span className="self-center text-[11px] font-semibold uppercase text-slate-400">Next:</span>
                                {turn.follow_ups.map((fq) => (
                                  <button key={fq} type="button" onClick={() => onAsk(undefined, fq)} className="rounded-full border border-sky-200 bg-sky-50/70 px-2.5 py-0.5 text-[11px] font-medium text-sky-900 hover:bg-sky-100">{fq}</button>
                                ))}
                              </div>
                            )}
                          </div>
                        </div>
                      );
                    })}
                    <div ref={scrollEndRef} />
                  </div>
                )}
              </div>

              <div className="relative mt-2 shrink-0">
                {filtersOpen && (
                  <div className="mb-2 grid grid-cols-1 gap-2 rounded-xl border border-[#E5E9F0] bg-white p-3 shadow-lg sm:grid-cols-2">
                    <select value={scopeAuditId} onChange={(e) => setScopeAuditId(e.target.value)} className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-1.5 text-xs">
                      <option value="">Scope: Entire Project + RBI PDFs</option>
                      {audits.map((a) => <option key={a.id} value={String(a.id)}>{a.display_id} — {a.entity_name}</option>)}
                    </select>
                    <select value={sourceType} onChange={(e) => setSourceType(e.target.value)} className="rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-1.5 text-xs">
                      {SOURCE_TYPE_OPTIONS.map((o) => <option key={o.value} value={o.value}>Source: {o.label}</option>)}
                    </select>
                  </div>
                )}
                <form onSubmit={onAsk} className="flex items-center gap-2 rounded-2xl border border-[#CBD5E1] bg-white px-3 py-2 shadow-sm focus-within:border-[#0F2540]">
                  <button type="button" onClick={() => setFiltersOpen((v) => !v)} title="Filters" className={`relative inline-flex h-8 w-8 items-center justify-center rounded-lg border ${activeFilterCount > 0 || filtersOpen ? "border-[#0F2540] bg-[#0F2540] text-white" : "border-[#E5E9F0] bg-slate-50 text-slate-600"}`}>
                    <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}><path d="M4 6h16M7 12h10M10 18h4" strokeLinecap="round" /></svg>
                    {activeFilterCount > 0 && <span className="absolute -right-1 -top-1 flex h-3.5 w-3.5 items-center justify-center rounded-full bg-sky-400 text-[11px] font-bold text-slate-900">{activeFilterCount}</span>}
                  </button>
                  <input value={question} onChange={(e) => setQuestion(e.target.value)} placeholder="Ask anything about audits, plans, findings, RBI circulars, or type 'Guide me'…" className="flex-1 bg-transparent px-1 text-sm text-slate-900 placeholder:text-slate-400 focus:outline-none" />
                  <button type="submit" disabled={asking || question.trim().length < 2} className="inline-flex h-8 items-center rounded-xl bg-[#0F2540] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-40">{asking ? "…" : "Send"}</button>
                </form>
              </div>
            </>
          ) : (
            <div className="min-h-0 flex-1 space-y-3 overflow-y-auto">
              <div className="flex flex-col gap-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:flex-row sm:items-end">
                <label className="flex-1 text-xs font-medium text-slate-600">
                  Select Audit Engagement
                  <select value={checkAuditId} onChange={(e) => setCheckAuditId(e.target.value)} className="mt-1 block w-full rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] px-3 py-2 text-xs">
                    {audits.map((a) => <option key={a.id} value={String(a.id)}>{a.display_id} — {a.entity_name} ({a.audit_title})</option>)}
                  </select>
                </label>
                <button type="button" onClick={onScanDiscrepancies} disabled={scanning || !checkAuditId} className="rounded-lg bg-[#0F2540] px-4 py-2 text-xs font-semibold text-white disabled:opacity-50">{scanning ? "Scanning…" : "Scan for Conflicts"}</button>
              </div>
              {scanResult && (
                <div className="space-y-2">
                  <div className="flex justify-between rounded-xl border border-[#E5E9F0] bg-white px-4 py-2.5 text-xs">
                    <span className="font-semibold">{scanResult.audit_display_id}: {scanResult.discrepancies.length} conflict(s)</span>
                    <span className="text-slate-500">Scanned {scanResult.documents_scanned} document(s)</span>
                  </div>
                  {scanResult.discrepancies.length === 0 ? (
                    <div className="rounded-xl border border-emerald-200 bg-emerald-50 px-4 py-6 text-center text-xs text-emerald-800">No conflicting dates or INR monetary figures found.</div>
                  ) : (
                    scanResult.discrepancies.map((d, i) => (
                      <div key={d.id || i} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm space-y-2">
                        <div className="flex flex-wrap items-center gap-2"><span className="rounded border border-amber-200 bg-amber-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-amber-800">{d.conflict_type}</span><span className="text-xs font-semibold">{d.explanation}</span></div>
                        <div className="grid grid-cols-1 gap-2 md:grid-cols-2 text-xs">
                          <div className="rounded-lg border bg-slate-50 p-2.5"><div className="font-mono text-[11px] font-semibold text-[#0F2540]">{d.source_a.doc_id}</div><p className="mt-1">{d.source_a.quote}</p></div>
                          <div className="rounded-lg border bg-slate-50 p-2.5"><div className="font-mono text-[11px] font-semibold text-[#0F2540]">{d.source_b.doc_id}</div><p className="mt-1">{d.source_b.quote}</p></div>
                        </div>
                      </div>
                    ))
                  )}
                </div>
              )}
            </div>
          )}
        </div>

        {/* Slide-Over Source Citation Drawer */}
        {drawerSource && (
          <aside role="dialog" aria-modal="true" aria-label="Source Citation Details" className="fixed inset-y-0 right-0 z-50 flex w-full max-w-md flex-col border-l border-[#E5E9F0] bg-white p-5 shadow-2xl">
            <div className="flex items-start justify-between gap-2 border-b border-slate-100 pb-3">
              <div>
                <div className="font-mono text-[11px] font-bold text-[#0F2540]">
                  [{drawerSource.citation_num ?? "?"}] {drawerSource.source_ref}
                </div>
                <div className="mt-0.5 text-xs text-slate-500">{drawerSource.origin || drawerSource.source_type}</div>
              </div>
              <button type="button" onClick={() => setDrawerSource(null)} className="rounded-lg border border-slate-200 px-2 py-1 text-xs font-semibold text-slate-600 hover:bg-slate-50">Close</button>
            </div>
            <div className="mt-4 flex-1 overflow-y-auto space-y-3">
              <div className="flex items-center gap-2">
                <span className="rounded bg-[#0F2540] px-2 py-0.5 font-mono text-[11px] font-semibold text-white">{drawerSource.source_type}</span>
                {drawerSource.relevance_pct !== undefined && (
                  <span className="rounded bg-emerald-50 px-2 py-0.5 font-mono text-[11px] font-semibold text-emerald-700">{drawerSource.relevance_pct}% match</span>
                )}
              </div>
              <h4 className="text-sm font-bold text-[#0F172A]">{drawerSource.title}</h4>
              <div className="rounded-xl border-l-4 border-sky-400 bg-sky-50/50 p-3.5 text-xs leading-relaxed text-slate-800">
                {drawerSource.excerpt}
              </div>
            </div>
          </aside>
        )}
      </div>
    </AppShell>
  );
}
