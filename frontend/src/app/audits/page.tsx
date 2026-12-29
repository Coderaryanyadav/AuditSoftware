"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface AuditRow { id: number; display_id: string; audit_title: string; entity_name: string; status: string; }
interface EntityRow { id: number; display_id: string; entity_name: string; }
interface ScopeRisk {
  id: number; risk_display_id: string; risk_title: string;
  inherent_magnitude: number; inherent_frequency: number; inherent_risk_score: number; inherent_matrix_cell: string;
  residual_magnitude: number | null; residual_frequency: number | null; residual_risk_score: number | null; residual_matrix_cell: string | null;
  manager_signed_off: boolean;
}
interface IndentRow { id: number; display_id: string; title: string; spoc_email: string; status: string; evidence_file_name: string | null; }
interface ChecklistRow {
  id: number;
  display_id: string;
  step_title: string;
  test_type: string;
  result: string;
  population_size?: number;
  sample_size?: number;
  exceptions_count?: number;
}
interface ChecklistDraft { population_size: number; sample_size: number; exceptions_count: number; result: "PENDING" | "PASS" | "FAIL" | "NA"; }
interface WorkspaceData { audit: AuditRow; scope_risks: ScopeRisk[]; indents?: IndentRow[]; checklists?: ChecklistRow[]; }
interface CarriedObs { id: number; display_id: string; title: string; severity: string; origin_audit_display_id: string; }
interface ReviewNote { id: number; target_module: string; target_id: string; author_email: string; note_text: string; status: string; }
interface TimesheetRow { id: number; auditor_email: string; work_date: string; man_days: string; notes: string | null; }

const MF_CELLS = [
  { key: "P4", label: "Tail-Risk · 3 · 100%", zone: "PINK" }, { key: "P2", label: "6 · 50–75%", zone: "PINK" }, { key: "P1", label: "9 · 100%", zone: "PINK" },
  { key: "S1", label: "2 · 10–15%", zone: "WHITE" }, { key: "P5", label: "4 · 25–40%", zone: "PINK" }, { key: "P3", label: "6 · CAATs", zone: "PINK" },
  { key: "S4", label: "1 · Never excl.", zone: "WHITE" }, { key: "S3", label: "2 · Walkthrough", zone: "WHITE" }, { key: "S2", label: "3 · Spot-Check", zone: "WHITE" },
];

export default function AuditsWorkspacePage() {
  const [audits, setAudits] = useState<AuditRow[]>([]);
  const [entities, setEntities] = useState<EntityRow[]>([]);
  const [selectedId, setSelectedId] = useState<number | null>(null);
  const [ws, setWs] = useState<WorkspaceData | null>(null);
  const [viewMode, setViewMode] = useState<"INHERENT" | "RESIDUAL">("INHERENT");
  const [showLaunch, setShowLaunch] = useState(false);
  const [launchTitle, setLaunchTitle] = useState("");
  const [launchEntityId, setLaunchEntityId] = useState<number>(0);
  const [launchSpoc, setLaunchSpoc] = useState("");
  const [riskTitle, setRiskTitle] = useState("");
  const [p1, setP1] = useState(2); const [p2, setP2] = useState(2); const [p3, setP3] = useState(2); const [p4, setP4] = useState(1); const [p5, setP5] = useState(1);
  const [freq, setFreq] = useState(2);
  const [indTitle, setIndTitle] = useState("");
  const [indDesc, setIndDesc] = useState("");
  const [indSpoc, setIndSpoc] = useState("");
  const [chkTitle, setChkTitle] = useState("");
  const [chkType, setChkType] = useState<"TOD" | "TOE" | "SUBSTANTIVE">("TOE");
  const [carried, setCarried] = useState<CarriedObs[]>([]);
  const [notes, setNotes] = useState<ReviewNote[]>([]);
  const [timesheets, setTimesheets] = useState<TimesheetRow[]>([]);
  const [noteText, setNoteText] = useState("");
  const [tsDate, setTsDate] = useState("");
  const [tsDays, setTsDays] = useState("1.00");
  const [chkDrafts, setChkDrafts] = useState<Record<number, ChecklistDraft>>({});
  const [secondaryError, setSecondaryError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [readiness, setReadiness] = useState<{ readiness_score: string; ready_to_finalize: boolean; blockers: string[] } | null>(null);

  useEffect(() => {
    if (!selectedId) { setReadiness(null); return; }
    apiFetch<{ readiness_score: string; ready_to_finalize: boolean; blockers: string[] }>(`/api/v1/enterprise/readiness/${selectedId}`)
      .then(setReadiness)
      .catch(() => setReadiness(null));
  }, [selectedId, ws]);

  const isFinalized = ws?.audit.status === "FINALIZED";

  useEffect(() => {
    Promise.all([apiFetch<AuditRow[]>("/api/v1/audits"), apiFetch<EntityRow[]>("/api/v1/entities")])
      .then(([a, e]) => {
        setAudits(a); setEntities(e);
        const requestedId = Number(new URLSearchParams(window.location.search).get("auditId") || 0);
        const picked = a.find((x) => x.id === requestedId)?.id ?? (a.length > 0 ? a[0].id : null);
        if (picked) setSelectedId(picked);
        if (e.length > 0) setLaunchEntityId(e[0].id);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load audits."));
  }, []);

  useEffect(() => {
    setError(null);
    setMsg(null);
    setSecondaryError(null);
    setChkDrafts({});
    if (!selectedId) { setWs(null); setCarried([]); setNotes([]); setTimesheets([]); return; }
    apiFetch<WorkspaceData>(`/api/v1/audits/${selectedId}/workspace`)
      .then((data) => {
        setWs(data);
        const drafts: Record<number, ChecklistDraft> = {};
        for (const c of data.checklists ?? []) {
          drafts[c.id] = {
            population_size: c.population_size ?? 0,
            sample_size: c.sample_size ?? 0,
            exceptions_count: c.exceptions_count ?? 0,
            result: (["PENDING", "PASS", "FAIL", "NA"].includes(c.result) ? c.result : "PENDING") as ChecklistDraft["result"],
          };
        }
        setChkDrafts(drafts);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load audit workspace."));

    const errs: string[] = [];
    Promise.all([
      apiFetch<CarriedObs[]>(`/api/v1/audits/${selectedId}/carried-forward`)
        .then(setCarried)
        .catch(() => { setCarried([]); errs.push("carried-forward"); }),
      apiFetch<ReviewNote[]>(`/api/v1/audits/${selectedId}/review-notes`)
        .then(setNotes)
        .catch(() => { setNotes([]); errs.push("review-notes"); }),
      apiFetch<TimesheetRow[]>(`/api/v1/audits/${selectedId}/timesheets`)
        .then(setTimesheets)
        .catch(() => { setTimesheets([]); errs.push("timesheets"); }),
    ]).then(() => {
      if (errs.length > 0) {
        setSecondaryError(`Could not load secondary panel(s): ${errs.join(", ")}.`);
      }
    });
  }, [selectedId]);

  async function addReviewNote(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || !noteText.trim()) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/audits/${selectedId}/review-notes`, {
        method: "POST",
        body: JSON.stringify({ target_module: "AUD", target_id: ws?.audit.display_id ?? String(selectedId), note_text: noteText.trim() }),
      });
      setNoteText("");
      setNotes(await apiFetch<ReviewNote[]>(`/api/v1/audits/${selectedId}/review-notes`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to post review note.");
    }
  }

  async function resolveNote(noteId: number) {
    if (!selectedId) return;
    setError(null);
    try {
      await apiFetch(`/api/v1/review-notes/${noteId}/resolve`, { method: "PATCH" });
      setNotes(await apiFetch<ReviewNote[]>(`/api/v1/audits/${selectedId}/review-notes`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to resolve review note.");
    }
  }

  async function addTimesheet(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || !tsDate) return;
    setError(null); setMsg(null);
    try {
      await apiFetch(`/api/v1/audits/${selectedId}/timesheets`, {
        method: "POST",
        body: JSON.stringify({ work_date: tsDate, man_days: tsDays }),
      });
      setTsDate("");
      setTimesheets(await apiFetch<TimesheetRow[]>(`/api/v1/audits/${selectedId}/timesheets`));
      setMsg("Timesheet entry logged.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to log timesheet entry.");
    }
  }

  async function launchAudit(e: React.FormEvent) {
    e.preventDefault();
    setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ id: number; display_id: string }>("/api/v1/audits", {
        method: "POST",
        body: JSON.stringify({ entity_id: launchEntityId, audit_title: launchTitle, audit_spoc_email: launchSpoc }),
      });
      setShowLaunch(false);
      setLaunchTitle("");
      setLaunchSpoc("");
      setMsg(`Launched ${res.display_id}`);
      const list = await apiFetch<AuditRow[]>("/api/v1/audits");
      setAudits(list);
      setSelectedId(res.id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to launch audit.");
    }
  }

  async function addInlineRisk(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId) return;
    setError(null); setMsg(null);
    try {
      await apiFetch(`/api/v1/audits/${selectedId}/scope-risks`, {
        method: "POST",
        body: JSON.stringify({ risk_title: riskTitle, promote_to_master: true, p1_fin: p1, p2_reg: p2, p3_ops: p3, p4_rep: p4, p5_cust: p5, frequency: freq }),
      });
      setRiskTitle("");
      setMsg("Scoped risk added to audit workspace.");
      setWs(await apiFetch<WorkspaceData>(`/api/v1/audits/${selectedId}/workspace`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add scoped risk.");
    }
  }

  async function signOff(riskId: number) {
    if (!selectedId) return;
    setError(null); setMsg(null);
    try {
      await apiFetch(`/api/v1/audits/${selectedId}/scope-risks/${riskId}/sign-off`, { method: "POST" });
      setMsg("Manager sign-off recorded.");
      setWs(await apiFetch<WorkspaceData>(`/api/v1/audits/${selectedId}/workspace`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to sign off scoped risk.");
    }
  }

  async function addIndent(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || isFinalized) return;
    setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ display_id: string }>(`/api/v1/audits/${selectedId}/indents`, {
        method: "POST",
        body: JSON.stringify({ title: indTitle, request_description: indDesc, spoc_email: indSpoc }),
      });
      setIndTitle(""); setIndDesc(""); setIndSpoc("");
      setMsg(`Created Indent ${res.display_id}`);
      setWs(await apiFetch<WorkspaceData>(`/api/v1/audits/${selectedId}/workspace`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create indent.");
    }
  }

  async function addChecklist(e: React.FormEvent) {
    e.preventDefault();
    if (!selectedId || isFinalized) return;
    setError(null); setMsg(null);
    try {
      const res = await apiFetch<{ id: number; display_id: string }>(`/api/v1/audits/${selectedId}/checklists`, {
        method: "POST",
        body: JSON.stringify({ step_title: chkTitle, test_type: chkType }),
      });
      setChkTitle("");
      setMsg(`Created Checklist Step ${res.display_id}`);
      const updated = await apiFetch<WorkspaceData>(`/api/v1/audits/${selectedId}/workspace`);
      setWs(updated);
      setChkDrafts((prev) => ({
        ...prev,
        [res.id]: { population_size: 0, sample_size: 0, exceptions_count: 0, result: "PENDING" },
      }));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create checklist step.");
    }
  }

  async function saveChecklist(chkId: number) {
    if (!selectedId || isFinalized) return;
    const draft = chkDrafts[chkId];
    if (!draft) return;
    setError(null); setMsg(null);
    try {
      await apiFetch(`/api/v1/audits/${selectedId}/checklists/${chkId}`, {
        method: "PATCH",
        body: JSON.stringify(draft),
      });
      setMsg("Checklist result saved.");
      setWs(await apiFetch<WorkspaceData>(`/api/v1/audits/${selectedId}/workspace`));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save checklist result.");
    }
  }

  const countForCell = (cellKey: string) =>
    (ws?.scope_risks ?? []).filter((r) => (viewMode === "INHERENT" ? r.inherent_matrix_cell : r.residual_matrix_cell) === cellKey).length;

  return (
    <AppShell>
      <PageHeader
        title="Audit Execution Workspace"
        code="AUD-YYYY-000000001"
        subtitle="Per-Audit Risk Prioritisation Matrix (P1–S4) • 5-Parameter MAX Rule • Residual Risk Anti-Override Lock."
        actions={
          <>
            <select
              value={selectedId ?? ""}
              onChange={(e) => setSelectedId(Number(e.target.value) || null)}
              className="h-8 rounded-lg border border-[#E5E9F0] bg-white px-2.5 font-mono text-[11px]"
            >
              {audits.length === 0 && <option value="">No audits</option>}
              {audits.map((a) => <option key={a.id} value={a.id}>{a.display_id} — {a.audit_title}</option>)}
            </select>
            <button type="button" onClick={() => setShowLaunch((v) => !v)} className="h-8 rounded-lg bg-[#0F1E33] px-3.5 text-xs font-semibold text-white hover:bg-[#1E324B]">
              + Launch New Audit
            </button>
            {selectedId && readiness && (
              <span
                title={readiness.blockers.length > 0 ? `Blockers: ${readiness.blockers.join(", ")}` : "All closure gates passed"}
                className={`inline-flex h-8 items-center rounded-lg border px-2.5 font-mono text-[11px] font-bold ${
                  readiness.ready_to_finalize
                    ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                    : "border-amber-200 bg-amber-50 text-amber-800"
                }`}
              >
                Readiness {readiness.readiness_score}/100
              </span>
            )}
            {selectedId && (
              <button
                type="button"
                disabled={isFinalized}
                onClick={async () => {
                  setError(null); setMsg(null);
                  try {
                    const res = await apiFetch<{ control_health_score: string; report_rating: string }>(`/api/v1/audits/${selectedId}/finalize`, { method: "POST" });
                    setMsg(`Audit finalized — Score: ${res.control_health_score} / 100.00 (${res.report_rating})`);
                    setWs(await apiFetch<WorkspaceData>(`/api/v1/audits/${selectedId}/workspace`));
                  } catch (err) {
                    setError(err instanceof Error ? err.message : "Finalize audit failed.");
                  }
                }}
                className="h-8 rounded-lg bg-emerald-700 px-3.5 text-xs font-semibold text-white hover:bg-emerald-800 disabled:cursor-not-allowed disabled:opacity-50"
              >
                {isFinalized ? "Finalized (Locked)" : "Finalize Audit"}
              </button>
            )}
          </>
        }
      />

      {error && <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}
      {secondaryError && <div role="alert" className="mb-3 rounded-lg border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">{secondaryError}</div>}
      {msg && <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}
      {isFinalized && (
        <div className="mb-3 rounded-lg border border-slate-300 bg-slate-100 px-4 py-2 text-xs font-medium text-slate-700">
          This audit is <strong>FINALIZED</strong>. Scoped risks, indents, checklists, and sign-offs are locked read-only.
        </div>
      )}

      {carried.length > 0 && (
        <div className="mb-4 rounded-xl border border-amber-200 bg-amber-50/70 px-4 py-3 text-xs text-amber-900">
          <div className="font-semibold">Carried Forward ({carried.length}) — Unresolved Prior-Cycle Observations</div>
          <div className="mt-1.5 flex flex-wrap gap-2">
            {carried.map((c) => (
              <span key={c.display_id} className="inline-flex items-center gap-1.5 rounded-md border border-amber-300 bg-white px-2 py-0.5 font-mono text-[11px]">
                <IdBadge id={c.display_id} /> [{c.severity}] {c.title} (from {c.origin_audit_display_id})
              </span>
            ))}
          </div>
        </div>
      )}

      {showLaunch && (
        <form onSubmit={launchAudit} className="mb-4 grid gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:grid-cols-5">
          <select value={launchEntityId} onChange={(e) => setLaunchEntityId(Number(e.target.value))} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
            {entities.map((e) => <option key={e.id} value={e.id}>{e.display_id} — {e.entity_name}</option>)}
          </select>
          <input required value={launchTitle} onChange={(e) => setLaunchTitle(e.target.value)} placeholder="Audit Title" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          <input required type="email" value={launchSpoc} onChange={(e) => setLaunchSpoc(e.target.value)} placeholder="Audit SPOC Email" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          <button type="button" onClick={() => setShowLaunch(false)} className="h-9 rounded-lg border border-slate-300 bg-white text-xs font-semibold text-slate-700 hover:bg-slate-50">Cancel</button>
          <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] text-xs font-semibold text-white">Create AUD</button>
        </form>
      )}

      <div className="mb-4 rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
        <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-semibold text-[#0F172A]">Risk Audit Matrix (M × F) — Risk Priority Rating ({viewMode === "INHERENT" ? "Inherent" : "Residual"})</h2>
            <p className="text-[11px] text-slate-500">Priority Zone (P1–P5) vs. Standard Zone (S1–S4) — distinct from the Macro Entity Composite Risk Rating (Cells A–I).</p>
          </div>
          <div className="flex items-center gap-2">
            <div className="inline-flex rounded-lg border border-[#E5E9F0] bg-slate-50 p-0.5 text-xs">
              <button type="button" onClick={() => setViewMode("INHERENT")} className={`rounded-md px-3 py-1 font-medium ${viewMode === "INHERENT" ? "bg-white text-[#0F172A] shadow-sm" : "text-slate-600"}`}>Inherent</button>
              <button type="button" onClick={() => setViewMode("RESIDUAL")} className={`rounded-md px-3 py-1 font-medium ${viewMode === "RESIDUAL" ? "bg-white text-[#0F172A] shadow-sm" : "text-slate-600"}`}>Residual</button>
            </div>
            <span className="font-mono text-[11px] text-slate-400">P1–P5 require Manager Sign-Off</span>
          </div>
        </div>
        <div className="mb-1.5 flex items-center justify-between font-mono text-[11px] font-semibold uppercase tracking-wider text-slate-500">
          <span>Y-Axis: Magnitude (3 = High → 1 = Low)</span>
          <span>X-Axis: Frequency (1 = Low → 3 = High)</span>
        </div>
        <div className="grid grid-cols-3 gap-2.5">
          {MF_CELLS.map((c) => (
            <div key={c.key} className={`rounded-xl border p-3.5 ${c.zone === "PINK" ? "border-rose-200 bg-rose-50/70" : "border-[#E5E9F0] bg-white"}`}>
              <div className="flex items-center justify-between font-mono">
                <span className={`text-xs font-bold ${c.zone === "PINK" ? "text-rose-800" : "text-slate-800"}`}>{c.key}</span>
                <span className="text-base font-bold tabular-nums text-[#0F172A]">{countForCell(c.key)}</span>
              </div>
              <div className="mt-1 font-mono text-[11px] text-slate-500">{c.label}</div>
            </div>
          ))}
        </div>
      </div>

      {selectedId && (
        <form onSubmit={addInlineRisk} className="mb-4 grid gap-2 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:grid-cols-8">
          <input disabled={isFinalized} required value={riskTitle} onChange={(e) => setRiskTitle(e.target.value)} placeholder="+ Inline RSK Title (promotes to Master)" className="h-9 rounded-lg border border-slate-300 px-3 text-xs disabled:bg-slate-50 sm:col-span-2" />
          {[ [p1, setP1, "Fin"], [p2, setP2, "Reg"], [p3, setP3, "Ops"], [p4, setP4, "Rep"], [p5, setP5, "Cust"], [freq, setFreq, "Freq"] ].map(([v, s, lbl]) => (
            <label key={lbl as string} className="flex items-center gap-1 text-[11px] font-semibold uppercase text-slate-500">
              {lbl as string}
              <select disabled={isFinalized} value={v as number} onChange={(e) => (s as (n: number) => void)(Number(e.target.value))} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-1.5 text-xs text-slate-900 disabled:bg-slate-50">
                <option value={1}>1</option><option value={2}>2</option><option value={3}>3</option>
              </select>
            </label>
          ))}
          <button disabled={isFinalized} type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-3 text-xs font-semibold text-white disabled:cursor-not-allowed disabled:opacity-50 sm:col-span-8">Add Scoped Risk (MAX Rule)</button>
        </form>
      )}

      {selectedId && (
        <div className="mb-4 grid gap-4 md:grid-cols-2">
          <form onSubmit={addIndent} className="space-y-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <h3 className="text-xs font-semibold text-[#0F172A]">+ Raise Indent (IND)</h3>
            <input disabled={isFinalized} required value={indTitle} onChange={(e) => setIndTitle(e.target.value)} placeholder="Indent title (e.g., CBS User Access Dump)" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs disabled:bg-slate-50" />
            <input disabled={isFinalized} required value={indDesc} onChange={(e) => setIndDesc(e.target.value)} placeholder="Evidence requested from SPOC" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs disabled:bg-slate-50" />
            <div className="flex gap-2">
              <input disabled={isFinalized} required type="email" value={indSpoc} onChange={(e) => setIndSpoc(e.target.value)} placeholder="spoc@yourbank.com" className="h-9 flex-1 rounded-lg border border-slate-300 px-3 text-xs disabled:bg-slate-50" />
              <button disabled={isFinalized} type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:cursor-not-allowed disabled:opacity-50">Create IND</button>
            </div>
          </form>

          <form onSubmit={addChecklist} className="space-y-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <h3 className="text-xs font-semibold text-[#0F172A]">+ Add Checklist Step (CHK)</h3>
            <input disabled={isFinalized} required value={chkTitle} onChange={(e) => setChkTitle(e.target.value)} placeholder="Test step description" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs disabled:bg-slate-50" />
            <div className="flex gap-2">
              <select disabled={isFinalized} value={chkType} onChange={(e) => setChkType(e.target.value as "TOD" | "TOE" | "SUBSTANTIVE")} className="h-9 flex-1 rounded-lg border border-slate-300 bg-white px-2.5 text-xs disabled:bg-slate-50">
                <option value="TOD">ToD — Test of Design</option>
                <option value="TOE">ToE — Test of Effectiveness</option>
                <option value="SUBSTANTIVE">Substantive Risk Test</option>
              </select>
              <button disabled={isFinalized} type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:cursor-not-allowed disabled:opacity-50">Add CHK</button>
            </div>
          </form>
        </div>
      )}

      {(ws?.scope_risks ?? []).length === 0 ? (
        <EmptyState title="No scoped risks in this audit" description="Launch an audit above and add inline CAU → RSK → CTR entries using the MAX rule scorer." />
      ) : (
        <div className="overflow-x-auto rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
          <div className="border-b border-[#E5E9F0] bg-slate-50/70 px-5 py-3 text-xs font-semibold text-[#0F172A]">
            Scoped Risks (Auto-Sorted P1 → S4) — {ws?.scope_risks.length ?? 0}
          </div>
          <table className="min-w-full divide-y divide-slate-100 text-[13px]">
            <thead className="bg-white text-left text-[11px] font-bold uppercase tracking-wider text-slate-500">
              <tr><th className="px-5 py-2.5">Risk ID</th><th className="px-5 py-2.5">Title</th><th className="px-5 py-2.5">Inherent</th><th className="px-5 py-2.5">Residual</th><th className="px-5 py-2.5">Sign-Off</th></tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {(ws?.scope_risks ?? []).map((r) => (
                <tr key={r.id} className="hover:bg-slate-50/60">
                  <td className="px-5 py-2.5"><IdBadge id={r.risk_display_id} /></td>
                  <td className="px-5 py-2.5 font-medium">{r.risk_title}</td>
                  <td className="px-5 py-2.5 font-mono tabular-nums">{r.inherent_matrix_cell} ({r.inherent_risk_score})</td>
                  <td className="px-5 py-2.5 font-mono tabular-nums">{r.residual_matrix_cell ? `${r.residual_matrix_cell} (${r.residual_risk_score})` : "—"}</td>
                  <td className="px-5 py-2.5">
                    {r.manager_signed_off ? (
                      <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 font-mono text-[11px] font-bold text-emerald-800">SIGNED</span>
                    ) : r.inherent_matrix_cell.startsWith("P") ? (
                      <button disabled={isFinalized} type="button" onClick={() => signOff(r.id)} className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-[11px] font-medium hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-50">
                        Manager Sign-Off
                      </button>
                    ) : (
                      <span className="font-mono text-[11px] text-slate-400">N/A (S-Zone)</span>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
      {selectedId && (
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <h3 className="mb-2 text-xs font-semibold text-[#0F172A]">Indents / PBC Requests ({ws?.indents?.length ?? 0})</h3>
            {(ws?.indents?.length ?? 0) === 0 ? (
              <p className="text-xs text-slate-500">No indents raised yet.</p>
            ) : (
              <div className="space-y-1.5 text-xs">
                {ws?.indents?.map((ind) => (
                  <div key={ind.id} className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2">
                    <div className="min-w-0">
                      <span className="font-mono font-semibold text-[#0F172A]">{ind.display_id}</span> · {ind.title}
                      <div className="text-[11px] text-slate-500">{ind.spoc_email}{ind.evidence_file_name ? ` · ✓ ${ind.evidence_file_name}` : ""}</div>
                    </div>
                    <span className="rounded border border-slate-200 bg-white px-2 py-0.5 font-mono text-[11px] font-semibold text-slate-700">{ind.status}</span>
                  </div>
                ))}
              </div>
            )}
          </div>
          <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <h3 className="mb-2 text-xs font-semibold text-[#0F172A]">Audit Checklist Steps ({ws?.checklists?.length ?? 0})</h3>
            {(ws?.checklists?.length ?? 0) === 0 ? (
              <p className="text-xs text-slate-500">No checklist steps added yet.</p>
            ) : (
              <div className="space-y-2 text-xs">
                {ws?.checklists?.map((chk) => {
                  const d = chkDrafts[chk.id] ?? {
                    population_size: chk.population_size ?? 0,
                    sample_size: chk.sample_size ?? 0,
                    exceptions_count: chk.exceptions_count ?? 0,
                    result: (["PENDING", "PASS", "FAIL", "NA"].includes(chk.result) ? chk.result : "PENDING") as ChecklistDraft["result"],
                  };
                  return (
                    <div key={chk.id} className="space-y-1.5 rounded-lg border border-slate-100 bg-slate-50/70 px-3 py-2">
                      <div className="flex flex-wrap items-center justify-between gap-2">
                        <div className="min-w-0">
                          <span className="font-mono font-semibold text-[#0F172A]">{chk.display_id}</span> [{chk.test_type}] · {chk.step_title}
                        </div>
                        <span className={`rounded px-2 py-0.5 font-mono text-[11px] font-bold ${chk.result === "PASS" ? "bg-emerald-100 text-emerald-800" : chk.result === "FAIL" ? "bg-rose-100 text-rose-800" : "bg-slate-200 text-slate-700"}`}>{chk.result}</span>
                      </div>
                      <div className="flex flex-wrap items-center gap-1.5 font-mono text-[11px]">
                        <label className="flex items-center gap-1 text-slate-600">
                          Pop
                          <input disabled={isFinalized} type="number" min={0} value={d.population_size} onChange={(e) => setChkDrafts((p) => ({ ...p, [chk.id]: { ...d, population_size: Math.max(0, Number.parseInt(e.target.value, 10) || 0) } }))} className="h-7 w-14 rounded border border-slate-300 bg-white px-1.5" />
                        </label>
                        <label className="flex items-center gap-1 text-slate-600">
                          Samp
                          <input disabled={isFinalized} type="number" min={0} value={d.sample_size} onChange={(e) => setChkDrafts((p) => ({ ...p, [chk.id]: { ...d, sample_size: Math.max(0, Number.parseInt(e.target.value, 10) || 0) } }))} className="h-7 w-14 rounded border border-slate-300 bg-white px-1.5" />
                        </label>
                        <label className="flex items-center gap-1 text-slate-600">
                          Exc
                          <input disabled={isFinalized} type="number" min={0} value={d.exceptions_count} onChange={(e) => setChkDrafts((p) => ({ ...p, [chk.id]: { ...d, exceptions_count: Math.max(0, Number.parseInt(e.target.value, 10) || 0) } }))} className="h-7 w-14 rounded border border-slate-300 bg-white px-1.5" />
                        </label>
                        <select disabled={isFinalized} aria-label={`Checklist result for ${chk.display_id}`} value={d.result} onChange={(e) => setChkDrafts((p) => ({ ...p, [chk.id]: { ...d, result: e.target.value as ChecklistDraft["result"] } }))} className="h-7 rounded border border-slate-300 bg-white px-1.5">
                          <option value="PENDING">PENDING</option>
                          <option value="PASS">PASS</option>
                          <option value="FAIL">FAIL</option>
                          <option value="NA">NA</option>
                        </select>
                        <button disabled={isFinalized} type="button" onClick={() => saveChecklist(chk.id)} className="h-7 rounded bg-[#0F1E33] px-2.5 font-sans text-[11px] font-semibold text-white hover:bg-[#1E324B] disabled:cursor-not-allowed disabled:opacity-50">
                          Save
                        </button>
                      </div>
                    </div>
                  );
                })}
              </div>
            )}
          </div>
        </div>
      )}
      {selectedId && (
        <div className="mt-4 grid gap-4 md:grid-cols-2">
          <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <h3 className="text-xs font-semibold text-[#0F172A]">Workpaper Review Notes ({notes.filter((n) => n.status === "OPEN").length} Open)</h3>
            <form onSubmit={addReviewNote} className="mt-2 flex gap-2">
              <input required value={noteText} onChange={(e) => setNoteText(e.target.value)} placeholder="Add manager coaching / review note..." className="h-8 flex-1 rounded-lg border border-slate-300 px-2.5 text-xs" />
              <button type="submit" className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-semibold text-white">Post</button>
            </form>
            <div className="mt-2.5 space-y-1.5">
              {notes.map((n) => (
                <div key={n.id} className="flex items-center justify-between gap-2 rounded-lg border border-slate-100 bg-slate-50 px-2.5 py-1.5 text-xs">
                  <span>{n.note_text} <span className="font-mono text-[11px] text-slate-400">({n.status})</span></span>
                  {n.status === "OPEN" && (
                    <button type="button" onClick={() => resolveNote(n.id)} className="rounded border border-emerald-300 bg-emerald-50 px-2 py-0.5 text-[11px] font-semibold text-emerald-800">Resolve</button>
                  )}
                </div>
              ))}
            </div>
          </div>

          <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <h3 className="text-xs font-semibold text-[#0F172A]">Auditor Timesheets ({timesheets.length} Entries)</h3>
            <form onSubmit={addTimesheet} className="mt-2 flex gap-2">
              <input required type="date" aria-label="Work date" value={tsDate} onChange={(e) => setTsDate(e.target.value)} className="h-8 rounded-lg border border-slate-300 px-2 text-xs" />
              <input required type="number" step="0.25" min="0.25" max="2" aria-label="Man days" value={tsDays} onChange={(e) => setTsDays(e.target.value)} className="h-8 w-20 rounded-lg border border-slate-300 px-2 font-mono text-xs" />
              <button type="submit" className="h-8 rounded-lg bg-[#0F1E33] px-3 text-xs font-semibold text-white">Log Days</button>
            </form>
            <div className="mt-2.5 space-y-1 font-mono text-[11px] text-slate-600">
              {timesheets.map((t) => (
                <div key={t.id} className="flex justify-between border-b border-slate-100 py-1">
                  <span>{t.work_date} · {t.auditor_email}</span>
                  <span className="font-semibold text-[#0F172A]">{t.man_days}d</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
