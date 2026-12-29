"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface DraftCrcic {
  source?: string;
  domain_code?: string;
  similar_control_ref?: string;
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
  const { email: currentEmail } = useAuthStore();
  const [rows, setRows] = useState<IngestionRow[]>([]);
  const [framework, setFramework] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [uploading, setUploading] = useState(false);
  const [expandedIng, setExpandedIng] = useState<number | null>(null);
  const [editingItem, setEditingItem] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState<DraftCrcic>({});
  const [selectedIds, setSelectedIds] = useState<number[]>([]);
  const [busyItem, setBusyItem] = useState<number | null>(null);
  const [bulkBusy, setBulkBusy] = useState(false);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<IngestionRow[]>("/api/v1/ingestions")
      .then((data) => {
        setRows(data);
        if (data.length > 0 && expandedIng === null) setExpandedIng(data[0].id);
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
    setError(null); setMsg(null); setUploading(true);
    try {
      const fd = new FormData();
      fd.append("framework_name", framework);
      fd.append("file", file);
      const res = await fetch(`${API_BASE}/api/v1/ingestions/upload`, { method: "POST", body: fd, credentials: "include" });
      if (!res.ok) {
        const body = await res.json().catch(() => ({}));
        setError(body.detail || `Upload failed (HTTP ${res.status})`);
        return;
      }
      const data = await res.json();
      setMsg(`Uploaded ${data.display_id} — auto-analyzed ${data.staged_clauses} clause suggestion(s) with Domain tags & duplicate similarity.`);
      setFramework(""); setFile(null); setExpandedIng(data.id); setSelectedIds([]);
      load();
    } finally { setUploading(false); }
  }

  async function onSaveEdit(itemId: number) {
    setBusyItem(itemId); setError(null);
    try {
      await apiFetch(`/api/v1/ingestions/staging/${itemId}`, { method: "PATCH", body: JSON.stringify({ draft_crcic_json: editDraft }) });
      setEditingItem(null); setMsg("Saved edits to Library suggestion."); load();
    } catch (e) { setError(e instanceof Error ? e.message : "Save failed."); }
    finally { setBusyItem(null); }
  }

  async function onCommit(itemId: number) {
    setBusyItem(itemId); setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ committed_ids: Record<string, string> }>(`/api/v1/ingestions/staging/${itemId}/commit`, { method: "POST" });
      setMsg(`Approved & added to Library: ${Object.values(res.committed_ids || {}).join(", ")}`);
      setSelectedIds((p) => p.filter((x) => x !== itemId));
      load();
    } catch (e) { setError(e instanceof Error ? e.message : "Commit failed."); }
    finally { setBusyItem(null); }
  }

  async function onSetStatus(itemId: number, status: "MARKED_NA" | "MERGED_EXISTING") {
    setBusyItem(itemId); setError(null);
    try {
      await apiFetch(`/api/v1/ingestions/staging/${itemId}/status`, { method: "POST", body: JSON.stringify({ status }) });
      setMsg(`Marked item as ${status}.`); load();
    } catch (e) { setError(e instanceof Error ? e.message : "Update failed."); }
    finally { setBusyItem(null); }
  }

  async function onBulkCommit() {
    if (selectedIds.length === 0) return;
    setBulkBusy(true); setError(null);
    try {
      const res = await apiFetch<{ committed_count: number; skipped_count: number }>("/api/v1/ingestions/staging/bulk-commit", {
        method: "POST",
        body: JSON.stringify({ item_ids: selectedIds }),
      });
      setMsg(`Bulk approved ${res.committed_count} item(s) (${res.skipped_count} skipped due to Maker-Checker or already approved).`);
      setSelectedIds([]); load();
    } catch (e) { setError(e instanceof Error ? e.message : "Bulk commit failed."); }
    finally { setBulkBusy(false); }
  }

  async function onBulkStatus(status: "MARKED_NA" | "MERGED_EXISTING") {
    if (selectedIds.length === 0) return;
    setBulkBusy(true); setError(null);
    try {
      const res = await apiFetch<{ updated: number }>("/api/v1/ingestions/staging/bulk-status", {
        method: "POST",
        body: JSON.stringify({ item_ids: selectedIds, status }),
      });
      setMsg(`Updated ${res.updated} selected item(s) to ${status}.`);
      setSelectedIds([]); load();
    } catch (e) { setError(e instanceof Error ? e.message : "Bulk update failed."); }
    finally { setBulkBusy(false); }
  }

  function toggleSelect(id: number) {
    setSelectedIds((p) => (p.includes(id) ? p.filter((x) => x !== id) : [...p, id]));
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
        subtitle="Multi-line clause grouping, Domain [A–Z] auto-tagging, duplicate similarity check, bulk review, and full STD → CAU → RSK → CTR → IND → CHK editing."
        actions={<span className="rounded-full border border-emerald-200 bg-emerald-50 px-3 py-1 font-mono text-[11px] font-bold text-emerald-800">STRICT_MAKER_CHECKER</span>}
      />
      {error && <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}

      <form onSubmit={onUpload} className="mb-4 flex flex-wrap items-center gap-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
        <input required value={framework} onChange={(e) => setFramework(e.target.value)} placeholder="Framework Name (e.g. RBI Cyber Security Framework)" className="h-9 min-w-[240px] flex-1 rounded-lg border border-slate-300 px-3 text-xs" />
        <input required type="file" accept=".pdf,.docx" onChange={(e) => setFile(e.target.files?.[0] ?? null)} className="text-xs text-slate-600" />
        <button type="submit" disabled={uploading} className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50">
          {uploading ? "Analyzing…" : "Upload & Analyze"}
        </button>
      </form>

      {selectedIds.length > 0 && (
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded-xl border border-[#0F2540]/20 bg-sky-50 px-4 py-2.5 text-xs">
          <span className="font-semibold text-[#0F2540]">{selectedIds.length} suggestion(s) selected</span>
          <div className="flex flex-wrap gap-2">
            <button type="button" disabled={bulkBusy} onClick={onBulkCommit} className="rounded-md bg-emerald-600 px-3 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700">Approve Selected</button>
            <button type="button" disabled={bulkBusy} onClick={() => onBulkStatus("MERGED_EXISTING")} className="rounded-md border border-sky-300 bg-white px-3 py-1 text-[11px] font-semibold text-sky-800">Merge Selected</button>
            <button type="button" disabled={bulkBusy} onClick={() => onBulkStatus("MARKED_NA")} className="rounded-md border border-slate-300 bg-white px-3 py-1 text-[11px] font-semibold text-slate-700">Mark N/A</button>
            <button type="button" onClick={() => setSelectedIds([])} className="text-[11px] text-slate-500 underline">Clear</button>
          </div>
        </div>
      )}

      {rows.length === 0 ? (
        <EmptyState title="No regulatory circulars uploaded" description="Upload a PDF or DOCX circular to automatically generate editable Library suggestions." />
      ) : (
        <div className="space-y-3">
          {rows.map((r) => {
            const isOpen = expandedIng === r.id;
            return (
              <div key={r.id} className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
                <button type="button" onClick={() => setExpandedIng(isOpen ? null : r.id)} className="flex w-full flex-wrap items-center justify-between gap-2 px-4 py-3 text-left hover:bg-slate-50/70">
                  <div className="flex flex-wrap items-center gap-2.5">
                    <IdBadge id={r.display_id} />
                    <span className="text-xs font-bold text-[#0F172A]">{r.framework_name}</span>
                    <span className="rounded bg-slate-100 px-2 py-0.5 font-mono text-[11px] text-slate-600">{r.staging_items.length} suggestion(s)</span>
                    {r.uploaded_by_email && (
                      <span className="text-[11px] text-slate-500">by {r.uploaded_by_email}</span>
                    )}
                    {r.uploaded_by_email && currentEmail && r.uploaded_by_email.toLowerCase() === currentEmail.toLowerCase() && (
                      <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[11px] font-medium text-amber-800">
                        Needs another approver (Maker-Checker)
                      </span>
                    )}
                  </div>
                  <div className="flex items-center gap-2 text-[11px] text-slate-500">
                    <span className="font-mono">{r.source_sha256.slice(0, 12)}…</span>
                    <span className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5 font-semibold text-slate-700">{isOpen ? "Hide" : "Review"}</span>
                  </div>
                </button>
                {isOpen && (
                  <div className="space-y-2.5 border-t border-[#E5E9F0] bg-[#F8FAFC] p-3">
                    {r.staging_items.map((it) => {
                      const d = editingItem === it.id ? editDraft : (it.draft_crcic_json || {});
                      const isEditing = editingItem === it.id;
                      const locked = it.status === "APPROVED";
                      const sim = it.similarity_score ?? 0;
                      return (
                        <div key={it.id} className="space-y-2.5 rounded-xl border border-[#E5E9F0] bg-white p-3.5">
                          <div className="flex flex-wrap items-center justify-between gap-2">
                            <div className="flex flex-wrap items-center gap-1.5">
                              {!locked && (
                                <input type="checkbox" checked={selectedIds.includes(it.id)} onChange={() => toggleSelect(it.id)} className="h-3.5 w-3.5 accent-[#0F2540]" />
                              )}
                              <span className="rounded bg-[#0F2540] px-2 py-0.5 font-mono text-[11px] font-semibold text-white">{it.clause_number}</span>
                              {d.domain_code && <span className="rounded bg-indigo-50 px-1.5 py-0.5 font-mono text-[11px] font-bold text-indigo-700">[{d.domain_code}]</span>}
                              <span className={`rounded-full border px-2 py-0.5 font-mono text-[11px] font-semibold ${statusCls(it.status)}`}>{it.status}</span>
                              {sim > 0 && (
                                <span className={`rounded-full border px-2 py-0.5 font-mono text-[11px] font-semibold ${sim >= 60 ? "border-amber-300 bg-amber-50 text-amber-800" : "border-slate-200 bg-slate-50 text-slate-600"}`}>
                                  {sim}% similar{d.similar_control_ref ? ` · ${d.similar_control_ref}` : ""}
                                </span>
                              )}
                            </div>
                            {!locked && (
                              <div className="flex flex-wrap items-center gap-1.5">
                                {isEditing ? (
                                  <>
                                    <button type="button" disabled={busyItem === it.id} onClick={() => onSaveEdit(it.id)} className="rounded-md bg-[#0F2540] px-2.5 py-1 text-[11px] font-semibold text-white">Save</button>
                                    <button type="button" onClick={() => setEditingItem(null)} className="rounded-md border border-slate-200 px-2.5 py-1 text-[11px] text-slate-600">Cancel</button>
                                  </>
                                ) : (
                                  <button type="button" onClick={() => { setEditingItem(it.id); setEditDraft({ ...(it.draft_crcic_json || {}) }); }} className="rounded-md border border-slate-200 px-2.5 py-1 text-[11px] font-semibold text-slate-700 hover:bg-slate-50">Edit</button>
                                )}
                                <button
                                  type="button"
                                  disabled={busyItem === it.id || (!!r.uploaded_by_email && !!currentEmail && r.uploaded_by_email.toLowerCase() === currentEmail.toLowerCase())}
                                  title={r.uploaded_by_email && currentEmail && r.uploaded_by_email.toLowerCase() === currentEmail.toLowerCase() ? "Maker-Checker: another Audit_Manager or HIA_CAE must approve" : "Approve & add full chain to Library"}
                                  onClick={() => onCommit(it.id)}
                                  className="rounded-md bg-emerald-600 px-2.5 py-1 text-[11px] font-semibold text-white hover:bg-emerald-700 disabled:cursor-not-allowed disabled:opacity-40"
                                >
                                  Approve & Add
                                </button>
                                <button type="button" disabled={busyItem === it.id} onClick={() => onSetStatus(it.id, "MERGED_EXISTING")} className="rounded-md border border-sky-200 bg-sky-50 px-2 py-1 text-[11px] font-semibold text-sky-800">Merge</button>
                                <button type="button" disabled={busyItem === it.id} onClick={() => onSetStatus(it.id, "MARKED_NA")} className="rounded-md border border-slate-200 bg-slate-50 px-2 py-1 text-[11px] text-slate-600">N/A</button>
                              </div>
                            )}
                          </div>

                          <div className="rounded-lg border-l-4 border-sky-400 bg-sky-50/50 px-3 py-2 text-[11px] text-slate-700">
                            <span className="font-semibold text-[#0F2540]">Verbatim Quote: </span>{d.verbatim_quote || it.requirement_text}
                          </div>

                          <div className="grid grid-cols-1 gap-2 md:grid-cols-2 lg:grid-cols-3 text-[11px]">
                            <div className="rounded-lg border border-slate-200 p-2 space-y-1">
                              <div className="font-bold text-[#0F2540]">STD · Standard Clause</div>
                              {isEditing ? <input value={d.clause_title || ""} onChange={(e) => setEditDraft({ ...editDraft, clause_title: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" /> : <div className="text-slate-700">{d.clause_title}</div>}
                            </div>
                            <div className="rounded-lg border border-slate-200 p-2 space-y-1">
                              <div className="flex items-center justify-between font-bold text-[#0F2540]">
                                <span>CAU · Cause</span>
                                {isEditing ? (
                                  <select value={d.cause_category || "PROCESS"} onChange={(e) => setEditDraft({ ...editDraft, cause_category: e.target.value })} className="rounded border px-1 py-0.5 text-[11px] font-normal">
                                    {["SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"].map((c) => <option key={c} value={c}>{c}</option>)}
                                  </select>
                                ) : <span className="font-mono text-[11px] text-slate-500">{d.cause_category}</span>}
                              </div>
                              {isEditing ? <input value={d.cause_title || ""} onChange={(e) => setEditDraft({ ...editDraft, cause_title: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" /> : <div className="text-slate-700">{d.cause_title}</div>}
                            </div>
                            <div className="rounded-lg border border-slate-200 p-2 space-y-1">
                              <div className="font-bold text-[#0F2540]">RSK · Risk Event</div>
                              {isEditing ? (
                                <>
                                  <input value={d.risk_event || ""} onChange={(e) => setEditDraft({ ...editDraft, risk_event: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" placeholder="Risk event" />
                                  <textarea rows={2} value={d.potential_consequence || ""} onChange={(e) => setEditDraft({ ...editDraft, potential_consequence: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" placeholder="Consequence" />
                                </>
                              ) : <div className="text-slate-700">{d.risk_event}</div>}
                            </div>
                            <div className="rounded-lg border border-slate-200 p-2 space-y-1">
                              <div className="flex flex-wrap items-center justify-between gap-1 font-bold text-[#0F2540]">
                                <span>CTR · Control</span>
                                {isEditing ? (
                                  <div className="flex gap-1">
                                    <select value={d.control_type || "PREVENTIVE"} onChange={(e) => setEditDraft({ ...editDraft, control_type: e.target.value })} className="rounded border px-1 py-0.5 text-[11px] font-normal">
                                      {["PREVENTIVE", "DETECTIVE", "CORRECTIVE"].map((x) => <option key={x} value={x}>{x}</option>)}
                                    </select>
                                    <select value={d.automation_level || "MANUAL"} onChange={(e) => setEditDraft({ ...editDraft, automation_level: e.target.value })} className="rounded border px-1 py-0.5 text-[11px] font-normal">
                                      {["MANUAL", "SEMI_AUTOMATED", "AUTOMATED"].map((x) => <option key={x} value={x}>{x}</option>)}
                                    </select>
                                  </div>
                                ) : <span className="font-mono text-[11px] text-slate-500">{d.control_type} / {d.automation_level}</span>}
                              </div>
                              {isEditing ? (
                                <>
                                  <input value={d.control_title || ""} onChange={(e) => setEditDraft({ ...editDraft, control_title: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" />
                                  <textarea rows={2} value={d.control_description || ""} onChange={(e) => setEditDraft({ ...editDraft, control_description: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" />
                                </>
                              ) : <div className="text-slate-700">{d.control_title}</div>}
                            </div>
                            <div className="rounded-lg border border-slate-200 p-2 space-y-1">
                              <div className="font-bold text-[#0F2540]">IND · Indent Template</div>
                              {isEditing ? (
                                <>
                                  <input value={d.indent_title || ""} onChange={(e) => setEditDraft({ ...editDraft, indent_title: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" />
                                  <textarea rows={2} value={d.indent_description || ""} onChange={(e) => setEditDraft({ ...editDraft, indent_description: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" />
                                </>
                              ) : <div className="text-slate-700">{d.indent_title}</div>}
                            </div>
                            <div className="rounded-lg border border-slate-200 p-2 space-y-1">
                              <div className="flex items-center justify-between font-bold text-[#0F2540]">
                                <span>CHK · Checklist</span>
                                {isEditing ? (
                                  <select value={d.test_type || "TOE"} onChange={(e) => setEditDraft({ ...editDraft, test_type: e.target.value })} className="rounded border px-1 py-0.5 text-[11px] font-normal">
                                    <option value="TOD">TOD</option><option value="TOE">TOE</option>
                                  </select>
                                ) : <span className="font-mono text-[11px] text-slate-500">{d.test_type}</span>}
                              </div>
                              {isEditing ? (
                                <>
                                  <input value={d.checklist_title || ""} onChange={(e) => setEditDraft({ ...editDraft, checklist_title: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" />
                                  <textarea rows={2} value={d.test_procedure || ""} onChange={(e) => setEditDraft({ ...editDraft, test_procedure: e.target.value })} className="w-full rounded border px-2 py-1 text-[11px]" />
                                </>
                              ) : <div className="text-slate-700">{d.checklist_title}</div>}
                            </div>
                          </div>

                          {it.committed_ids_json && Object.keys(it.committed_ids_json).length > 0 && (
                            <div className="flex flex-wrap gap-1.5 pt-1">
                              <span className="text-[11px] font-semibold text-emerald-700">Committed:</span>
                              {Object.entries(it.committed_ids_json).map(([k, v]) => (
                                <span key={k} className="rounded bg-emerald-50 px-1.5 py-0.5 font-mono text-[11px] text-emerald-800">{v}</span>
                              ))}
                            </div>
                          )}
                        </div>
                      );
                    })}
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
