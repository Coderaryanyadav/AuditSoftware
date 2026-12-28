"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface DraftCrcic {
  source?: string;
  verbatim_quote?: string;
  clause_title?: string;
  cause_title?: string;
  cause_category?: string;
  risk_event?: string;
  potential_consequence?: string;
  control_title?: string;
  control_description?: string;
  control_type?: string;
  automation_level?: string;
  indent_title?: string;
  indent_description?: string;
  checklist_title?: string;
  test_procedure?: string;
  test_type?: string;
}

interface StagingItem {
  id: number;
  clause_number: string;
  requirement_text: string;
  status: string;
  similarity_score: number | null;
  draft_crcic_json: DraftCrcic;
  committed_ids_json: Record<string, string> | null;
}

interface IngestionRow {
  id: number;
  display_id: string;
  framework_name: string;
  source_filename: string;
  source_sha256: string;
  status: string;
  uploaded_by_email: string | null;
  staging_items: StagingItem[];
}

export default function IngestionPage() {
  const [rows, setRows] = useState<IngestionRow[]>([]);
  const [framework, setFramework] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [expandedIng, setExpandedIng] = useState<number | null>(null);
  const [editingItem, setEditingItem] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState<DraftCrcic>({});
  const [busyItem, setBusyItem] = useState<number | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<IngestionRow[]>("/api/v1/ingestions")
      .then((data) => {
        setRows(data);
        if (data.length > 0 && expandedIng === null) {
          setExpandedIng(data[0].id);
        }
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load ingestions."));
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  async function onUpload(e: React.FormEvent) {
    e.preventDefault();
    if (!file) return;
    setError(null);
    setMsg(null);
    setUploading(true);
    try {
      const fd = new FormData();
      fd.append("framework_name", framework);
      fd.append("file", file);
      const res = await fetch(`${API_BASE}/api/v1/ingestions/upload`, {
        method: "POST",
        body: fd,
        credentials: "include",
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setError(body.detail || `Upload failed (HTTP ${res.status})`);
        return;
      }
      const data = await res.json();
      setMsg(
        `Uploaded ${data.display_id} (SHA-256: ${data.sha256.slice(0, 12)}…) — auto-analyzed ${data.staged_clauses} clause suggestion(s) for the Library.`
      );
      setFramework("");
      setFile(null);
      setExpandedIng(data.id);
      load();
    } finally {
      setUploading(false);
    }
  }

  async function onSaveEdit(itemId: number) {
    setBusyItem(itemId);
    setError(null);
    try {
      await apiFetch(`/api/v1/ingestions/staging/${itemId}`, {
        method: "PATCH",
        body: JSON.stringify({ draft_crcic_json: editDraft }),
      });
      setEditingItem(null);
      setMsg("Updated Library suggestion.");
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed to save edit.");
    } finally {
      setBusyItem(null);
    }
  }

  async function onCommit(itemId: number) {
    setBusyItem(itemId);
    setError(null);
    setMsg(null);
    try {
      const res = await apiFetch<{ committed_ids: Record<string, string> }>(
        `/api/v1/ingestions/staging/${itemId}/commit`,
        { method: "POST" }
      );
      const ids = Object.values(res.committed_ids || {}).join(", ");
      setMsg(`Approved & added to Library: ${ids}`);
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Commit failed.");
    } finally {
      setBusyItem(null);
    }
  }

  async function onSetStatus(itemId: number, status: "MARKED_NA" | "MERGED_EXISTING") {
    setBusyItem(itemId);
    setError(null);
    try {
      await apiFetch(`/api/v1/ingestions/staging/${itemId}/status`, {
        method: "POST",
        body: JSON.stringify({ status }),
      });
      setMsg(`Marked staging item as ${status}.`);
      load();
    } catch (e) {
      setError(e instanceof Error ? e.message : "Status update failed.");
    } finally {
      setBusyItem(null);
    }
  }

  function statusCls(st: string) {
    if (st === "APPROVED") return "bg-emerald-50 text-emerald-700 border-emerald-200";
    if (st === "MARKED_NA") return "bg-slate-100 text-slate-500 border-slate-200";
    if (st === "MERGED_EXISTING") return "bg-sky-50 text-sky-700 border-sky-200";
    return "bg-amber-50 text-amber-800 border-amber-200";
  }

  return (
    <AppShell>
      <PageHeader
        title="Upload Circulars → Auto Library Suggestions"
        code="ING-YYYY-000000001"
        subtitle="Upload an RBI circular or regulatory PDF/DOCX. PRAMAAN extracts clauses and proposes STD, CAU, RSK, CTR (linked to Cause), IND & CHK items with verbatim quotes."
        actions={
          <span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 font-mono text-[10px] font-bold text-emerald-800">
            STRICT_MAKER_CHECKER
          </span>
        }
      />

      {error && (
        <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">
          {error}
        </div>
      )}
      {msg && (
        <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">
          {msg}
        </div>
      )}

      <form
        onSubmit={onUpload}
        className="mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm"
      >
        <input
          required
          value={framework}
          onChange={(e) => setFramework(e.target.value)}
          placeholder="Framework Name (e.g. RBI Cyber Security Framework)"
          className="h-9 min-w-[240px] flex-1 rounded-lg border border-slate-300 px-3 text-xs"
        />
        <input
          required
          type="file"
          accept=".pdf,.docx"
          onChange={(e) => setFile(e.target.files?.[0] ?? null)}
          className="text-xs text-slate-600"
        />
        <button
          type="submit"
          disabled={uploading}
          className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50"
        >
          {uploading ? "Analyzing Document…" : "Upload & Analyze"}
        </button>
      </form>

      {rows.length === 0 ? (
        <EmptyState
          title="No regulatory circulars uploaded"
          description="Upload a PDF or DOCX circular to automatically generate editable Clause, Cause, Risk, Control, Indent & Checklist suggestions for your Library."
        />
      ) : (
        <div className="space-y-3">
          {rows.map((r) => {
            const isOpen = expandedIng === r.id;
            return (
              <div key={r.id} className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
                <button
                  type="button"
                  onClick={() => setExpandedIng(isOpen ? null : r.id)}
                  className="flex w-full flex-wrap items-center justify-between gap-2 px-4 py-3 text-left hover:bg-slate-50/70"
                >
                  <div className="flex flex-wrap items-center gap-2.5">
                    <IdBadge id={r.display_id} />
                    <span className="text-xs font-bold text-[#0F172A]">{r.framework_name}</span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[10px] text-slate-600">
                      {r.staging_items.length} suggestion(s)
                    </span>
                  </div>
                  <div className="flex items-center gap-2 text-[11px] text-slate-500">
                    <span className="font-mono">{r.source_sha256.slice(0, 12)}…</span>
                    <span className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-semibold text-slate-700">
                      {isOpen ? "Hide Suggestions" : "Review Suggestions"}
                    </span>
                  </div>
                </button>

                {isOpen && (
                  <div className="divide-y divide-slate-100 border-t border-[#E5E9F0] bg-[#F8FAFC] p-3 space-y-2.5">
                    {r.staging_items.length === 0 ? (
                      <div className="p-3 text-xs text-slate-500">No text clauses extracted from this file.</div>
                    ) : (
                      r.staging_items.map((it) => {
                        const d = editingItem === it.id ? editDraft : (it.draft_crcic_json || {});
                        const isEditing = editingItem === it.id;
                        const locked = it.status === "APPROVED";
                        return (
                          <div key={it.id} className="rounded-xl border border-[#E5E9F0] bg-white p-3.5 space-y-2.5">
                            <div className="flex flex-wrap items-center justify-between gap-2">
                              <div className="flex flex-wrap items-center gap-2">
                                <span className="rounded bg-[#0F2540] px-2 py-0.5 font-mono text-[10px] font-semibold text-white">
                                  {it.clause_number}
                                </span>
                                <span className={`rounded-full border px-2 py-0.5 font-mono text-[10px] font-semibold ${statusCls(it.status)}`}>
                                  {it.status}
                                </span>
                                {d.source && (
                                  <span className="font-mono text-[10px] text-slate-500">{d.source}</span>
                                )}
                              </div>
                              {!locked && (
                                <div className="flex flex-wrap items-center gap-1.5">
                                  {isEditing ? (
                                    <>
                                      <button
                                        type="button"
                                        disabled={busyItem === it.id}
                                        onClick={() => onSaveEdit(it.id)}
                                        className="rounded-md bg-[#0F2540] px-2.5 py-1 text-[10px] font-semibold text-white"
                                      >
                                        Save
                                      </button>
                                      <button
                                        type="button"
                                        onClick={() => setEditingItem(null)}
                                        className="rounded-md border border-slate-200 px-2.5 py-1 text-[10px] font-semibold text-slate-600"
                                      >
                                        Cancel
                                      </button>
                                    </>
                                  ) : (
                                    <button
                                      type="button"
                                      onClick={() => {
                                        setEditingItem(it.id);
                                        setEditDraft({ ...(it.draft_crcic_json || {}) });
                                      }}
                                      className="rounded-md border border-slate-200 px-2.5 py-1 text-[10px] font-semibold text-slate-700 hover:bg-slate-50"
                                    >
                                      Edit
                                    </button>
                                  )}
                                  <button
                                    type="button"
                                    disabled={busyItem === it.id}
                                    onClick={() => onCommit(it.id)}
                                    className="rounded-md bg-emerald-600 px-2.5 py-1 text-[10px] font-semibold text-white hover:bg-emerald-700 disabled:opacity-50"
                                  >
                                    Approve & Add to Library
                                  </button>
                                  <button
                                    type="button"
                                    disabled={busyItem === it.id}
                                    onClick={() => onSetStatus(it.id, "MERGED_EXISTING")}
                                    className="rounded-md border border-sky-200 bg-sky-50 px-2 py-1 text-[10px] font-semibold text-sky-800"
                                  >
                                    Merge
                                  </button>
                                  <button
                                    type="button"
                                    disabled={busyItem === it.id}
                                    onClick={() => onSetStatus(it.id, "MARKED_NA")}
                                    className="rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-[10px] font-semibold text-slate-600"
                                  >
                                    N/A
                                  </button>
                                </div>
                              )}
                            </div>

                            {/* Verbatim Quote from Uploaded Document */}
                            <div className="rounded-lg border-l-4 border-sky-400 bg-sky-50/50 px-3 py-2 text-[11px] text-slate-700">
                              <span className="font-semibold text-[#0F2540]">Verbatim Source Quote: </span>
                              {d.verbatim_quote || it.requirement_text}
                            </div>

                            {/* Proposed Library Chain */}
                            <div className="grid grid-cols-1 gap-2 md:grid-cols-2 lg:grid-cols-3 text-[11px]">
                              <div className="rounded-lg border border-slate-200 p-2">
                                <div className="font-bold text-[#0F2540]">STD · Standard Clause</div>
                                {isEditing ? (
                                  <input
                                    value={d.clause_title || ""}
                                    onChange={(e) => setEditDraft({ ...editDraft, clause_title: e.target.value })}
                                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-[11px]"
                                  />
                                ) : (
                                  <div className="mt-0.5 text-slate-700">{d.clause_title || it.requirement_text.slice(0, 90)}</div>
                                )}
                              </div>
                              <div className="rounded-lg border border-slate-200 p-2">
                                <div className="font-bold text-[#0F2540]">
                                  CAU · Cause ({d.cause_category || "PROCESS"})
                                </div>
                                {isEditing ? (
                                  <input
                                    value={d.cause_title || ""}
                                    onChange={(e) => setEditDraft({ ...editDraft, cause_title: e.target.value })}
                                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-[11px]"
                                  />
                                ) : (
                                  <div className="mt-0.5 text-slate-700">{d.cause_title || "—"}</div>
                                )}
                              </div>
                              <div className="rounded-lg border border-slate-200 p-2">
                                <div className="font-bold text-[#0F2540]">RSK · Risk Event</div>
                                {isEditing ? (
                                  <input
                                    value={d.risk_event || ""}
                                    onChange={(e) => setEditDraft({ ...editDraft, risk_event: e.target.value })}
                                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-[11px]"
                                  />
                                ) : (
                                  <div className="mt-0.5 text-slate-700">{d.risk_event || "—"}</div>
                                )}
                              </div>
                              <div className="rounded-lg border border-slate-200 p-2">
                                <div className="font-bold text-[#0F2540]">
                                  CTR · Control ({d.control_type || "PREVENTIVE"} / {d.automation_level || "MANUAL"})
                                </div>
                                {isEditing ? (
                                  <input
                                    value={d.control_title || ""}
                                    onChange={(e) => setEditDraft({ ...editDraft, control_title: e.target.value })}
                                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-[11px]"
                                  />
                                ) : (
                                  <div className="mt-0.5 text-slate-700">{d.control_title || "—"}</div>
                                )}
                              </div>
                              <div className="rounded-lg border border-slate-200 p-2">
                                <div className="font-bold text-[#0F2540]">IND · Indent Template</div>
                                {isEditing ? (
                                  <input
                                    value={d.indent_title || ""}
                                    onChange={(e) => setEditDraft({ ...editDraft, indent_title: e.target.value })}
                                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-[11px]"
                                  />
                                ) : (
                                  <div className="mt-0.5 text-slate-700">{d.indent_title || "—"}</div>
                                )}
                              </div>
                              <div className="rounded-lg border border-slate-200 p-2">
                                <div className="font-bold text-[#0F2540]">CHK · Checklist ({d.test_type || "TOE"})</div>
                                {isEditing ? (
                                  <input
                                    value={d.checklist_title || ""}
                                    onChange={(e) => setEditDraft({ ...editDraft, checklist_title: e.target.value })}
                                    className="mt-1 w-full rounded border border-slate-300 px-2 py-1 text-[11px]"
                                  />
                                ) : (
                                  <div className="mt-0.5 text-slate-700">{d.checklist_title || "—"}</div>
                                )}
                              </div>
                            </div>

                            {it.committed_ids_json && Object.keys(it.committed_ids_json).length > 0 && (
                              <div className="flex flex-wrap gap-1.5 pt-1">
                                <span className="text-[10px] font-semibold text-emerald-700">Committed to Library:</span>
                                {Object.entries(it.committed_ids_json).map(([k, v]) => (
                                  <span key={k} className="rounded bg-emerald-50 px-1.5 py-0.5 font-mono text-[10px] text-emerald-800">
                                    {v}
                                  </span>
                                ))}
                              </div>
                            )}
                          </div>
                        );
                      })
                    )}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </AppShell>
  );
}
