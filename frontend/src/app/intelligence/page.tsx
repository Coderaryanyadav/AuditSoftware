"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

interface AuditItem { id: number; display_id: string; audit_title: string; entity_name: string; status: string; }
interface ReadinessDriver { driver: string; points: string; max_points: string; status: string; }
interface ReadinessResp {
  audit_display_id: string;
  audit_title: string;
  readiness_score: string;
  ready_to_finalize: boolean;
  blockers: string[];
  drivers: ReadinessDriver[];
}
interface GraphSubgraph {
  center: string;
  nodes: { id: string; type: string; label: string }[];
  edges: { id: string; source: string; target: string; rel: string }[];
  stats: { node_count: number; edge_count: number };
}
interface GraphPath { source_id: string; target_id: string; found: boolean; path: { node_id: string; label: string; rel: string | null }[]; }
interface DeltaResp {
  total_clauses: number;
  delta_count: number;
  deltas: {
    old_clause: { display_id: string; framework: string; clause_number: string; title: string };
    new_clause: { display_id: string; framework: string; clause_number: string; title: string };
    status: string;
  }[];
}

export default function IntelligencePage() {
  const [tab, setTab] = useState<"readiness" | "graph" | "deltas" | "vault">("readiness");
  const [audits, setAudits] = useState<AuditItem[]>([]);
  const [auditId, setAuditId] = useState("");
  const [readiness, setReadiness] = useState<ReadinessResp | null>(null);
  const [graphStats, setGraphStats] = useState<Record<string, number> | null>(null);
  const [centerId, setCenterId] = useState("AUD-2026-000000001");
  const [hops, setHops] = useState(2);
  const [subgraph, setSubgraph] = useState<GraphSubgraph | null>(null);
  const [pathSrc, setPathSrc] = useState("ENT-2026-000000001");
  const [pathDst, setPathDst] = useState("OBS-2026-000000001");
  const [pathRes, setPathRes] = useState<GraphPath | null>(null);
  const [deltas, setDeltas] = useState<DeltaResp | null>(null);
  const [vaultMsg, setVaultMsg] = useState<string | null>(null);
  const [certIndentId, setCertIndentId] = useState("1");
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    apiFetch<AuditItem[]>("/api/v1/audits").then((a) => {
      setAudits(a);
      if (a.length > 0) setAuditId(String(a[0].id));
    }).catch(() => {});
    apiFetch<Record<string, number>>("/api/v1/enterprise/graph/stats").then(setGraphStats).catch(() => {});
    apiFetch<DeltaResp>("/api/v1/enterprise/crosswalk-deltas").then(setDeltas).catch(() => {});
  }, []);

  async function onCheckReadiness() {
    if (!auditId) return;
    setError(null);
    try {
      setReadiness(await apiFetch<ReadinessResp>(`/api/v1/enterprise/readiness/${Number(auditId)}`));
    } catch (e) { setError(e instanceof Error ? e.message : "Failed to load readiness."); }
  }

  async function onLoadSubgraph() {
    setError(null);
    try {
      setSubgraph(await apiFetch<GraphSubgraph>(`/api/v1/enterprise/graph/subgraph?center_id=${encodeURIComponent(centerId)}&hops=${hops}`));
    } catch (e) { setError(e instanceof Error ? e.message : "Graph lookup failed."); }
  }

  async function onFindPath() {
    setError(null);
    try {
      setPathRes(await apiFetch<GraphPath>(`/api/v1/enterprise/graph/path?source_id=${encodeURIComponent(pathSrc)}&target_id=${encodeURIComponent(pathDst)}`));
    } catch (e) { setError(e instanceof Error ? e.message : "Path lookup failed."); }
  }

  async function onSealTest() {
    setError(null); setVaultMsg(null);
    try {
      const res = await apiFetch<{ rel_path: string; sha256: string; vault_algo: string; verified: boolean }>("/api/v1/enterprise/vault/seal-verify", {
        method: "POST",
        body: JSON.stringify({ scope_type: "IND", record_id: "VAULT-SELF-CHECK", sample_text: "PRAMAAN AES-256-GCM+AAD integrity check" }),
      });
      setVaultMsg(`${res.vault_algo} sealed & verified=${String(res.verified)} (SHA-256: ${res.sha256.slice(0, 16)}…)`);
    } catch (e) { setError(e instanceof Error ? e.message : "Vault check failed."); }
  }

  return (
    <AppShell>
      <PageHeader
        title="Enterprise Intelligence Hub"
        subtitle="6 Aegis-adapted banking engines: Audit Readiness Scorecard, Impact Graph, Regulatory Deltas, AES-256-GCM Vault & Evidence Certificates."
      />
      {error && <div role="alert" className="mb-3 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2 text-xs text-rose-800">{error}</div>}
      {vaultMsg && <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{vaultMsg}</div>}

      <div className="mb-4 flex flex-wrap gap-2 border-b border-[#E5E9F0] pb-2">
        {[
          { k: "readiness", l: "Readiness Scorecard" },
          { k: "graph", l: "Impact Graph" },
          { k: "deltas", l: "Regulatory Deltas" },
          { k: "vault", l: "Vault & Certificates" },
        ].map((t) => (
          <button key={t.k} type="button" onClick={() => setTab(t.k as typeof tab)} className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold ${tab === t.k ? "bg-[#0F2540] text-white" : "border border-[#E5E9F0] bg-white text-slate-700"}`}>{t.l}</button>
        ))}
      </div>

      {tab === "readiness" && (
        <div className="space-y-3">
          <div className="flex flex-wrap items-end gap-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <label className="min-w-[260px] flex-1 text-xs font-medium text-slate-600">
              Select Audit Engagement
              <select value={auditId} onChange={(e) => setAuditId(e.target.value)} className="mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-xs">
                {audits.map((a) => <option key={a.id} value={String(a.id)}>{a.display_id} — {a.entity_name} ({a.audit_title})</option>)}
              </select>
            </label>
            <button type="button" onClick={onCheckReadiness} className="h-9 rounded-lg bg-[#0F2540] px-4 text-xs font-semibold text-white">Compute Readiness</button>
          </div>
          {readiness && (
            <div className="space-y-3 rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div>
                  <div className="font-mono text-xs font-bold text-[#0F2540]">{readiness.audit_display_id}</div>
                  <div className="text-sm font-bold text-[#0F172A]">{readiness.audit_title}</div>
                </div>
                <div className="text-right">
                  <div className="font-mono text-2xl font-bold text-[#0F2540]">{readiness.readiness_score} / 100</div>
                  <span className={`rounded-full px-2.5 py-0.5 text-[11px] font-bold ${readiness.ready_to_finalize ? "bg-emerald-100 text-emerald-800" : "bg-amber-100 text-amber-800"}`}>
                    {readiness.ready_to_finalize ? "READY TO FINALIZE" : `${readiness.blockers.length} BLOCKER(S)`}
                  </span>
                </div>
              </div>
              <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-200">
                <div className="h-full rounded-full bg-emerald-500" style={{ width: `${Math.min(100, Number(readiness.readiness_score))}%` }} />
              </div>
              <div className="overflow-x-auto rounded-lg border border-slate-200">
                <table className="min-w-full divide-y divide-slate-100 text-xs">
                  <thead className="bg-slate-50"><tr><th className="px-3 py-2 text-left">Closure Gate</th><th className="px-3 py-2 text-left">Status</th><th className="px-3 py-2 text-right">Points</th></tr></thead>
                  <tbody className="divide-y divide-slate-100">
                    {readiness.drivers.map((d) => (
                      <tr key={d.driver}>
                        <td className="px-3 py-2 font-medium text-slate-800">{d.driver}</td>
                        <td className="px-3 py-2"><span className={`rounded px-2 py-0.5 font-mono text-[11px] font-semibold ${d.status === "PASS" ? "bg-emerald-50 text-emerald-700" : d.status === "PARTIAL" ? "bg-amber-50 text-amber-700" : "bg-rose-50 text-rose-700"}`}>{d.status}</span></td>
                        <td className="px-3 py-2 text-right font-mono">{d.points} / {d.max_points}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}

      {tab === "graph" && (
        <div className="space-y-3">
          {graphStats && (
            <div className="flex flex-wrap gap-2">
              {Object.entries(graphStats).map(([k, v]) => (
                <div key={k} className="rounded-lg border border-[#E5E9F0] bg-white px-3 py-2 text-xs"><span className="text-slate-500">{k}: </span><span className="font-mono font-bold text-[#0F2540]">{v}</span></div>
              ))}
            </div>
          )}
          <div className="grid grid-cols-1 gap-3 lg:grid-cols-2">
            <div className="space-y-2 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="text-xs font-bold text-[#0F2540]">K-Hop Blast Radius</div>
              <div className="flex gap-2">
                <input value={centerId} onChange={(e) => setCenterId(e.target.value)} className="flex-1 rounded-lg border px-3 py-1.5 font-mono text-xs" placeholder="AUD-2026-000000001" />
                <select value={hops} onChange={(e) => setHops(Number(e.target.value))} className="rounded-lg border px-2 py-1.5 text-xs">{[1, 2, 3].map((h) => <option key={h} value={h}>{h} hop</option>)}</select>
                <button type="button" onClick={onLoadSubgraph} className="rounded-lg bg-[#0F2540] px-3 py-1.5 text-xs font-semibold text-white">Explore</button>
              </div>
              {subgraph && (
                <div className="mt-2 space-y-2 text-xs">
                  <div className="text-[11px] text-slate-500">{subgraph.stats.node_count} nodes · {subgraph.stats.edge_count} links (click a node to re-center)</div>
                  {subgraph.nodes.length > 0 && (() => {
                    const cx = 220; const cy = 125; const r = 92;
                    const shown = subgraph.nodes.slice(0, 12);
                    const pos = new Map<string, { x: number; y: number }>();
                    shown.forEach((n, idx) => {
                      if (n.id === subgraph.center) {
                        pos.set(n.id, { x: cx, y: cy });
                      } else {
                        const angle = (idx / Math.max(1, shown.length)) * Math.PI * 2;
                        pos.set(n.id, { x: cx + r * Math.cos(angle), y: cy + r * Math.sin(angle) });
                      }
                    });
                    const colorFor = (t: string) => t === "AUDIT" ? "#0F2540" : t === "OBSERVATION" ? "#DC2626" : t === "CONTROL" ? "#059669" : t === "ENTITY" ? "#0284C7" : "#475569";
                    return (
                      <svg viewBox="0 0 440 250" className="h-56 w-full rounded-lg border border-slate-200 bg-slate-50/70">
                        {subgraph.edges.map((e) => {
                          const p1 = pos.get(e.source); const p2 = pos.get(e.target);
                          if (!p1 || !p2) return null;
                          return <line key={e.id} x1={p1.x} y1={p1.y} x2={p2.x} y2={p2.y} stroke="#94A3B8" strokeWidth={1.2} />;
                        })}
                        {shown.map((n) => {
                          const p = pos.get(n.id)!;
                          const isCenter = n.id === subgraph.center;
                          return (
                            <g key={n.id} onClick={() => setCenterId(n.id)} className="cursor-pointer">
                              <circle cx={p.x} cy={p.y} r={isCenter ? 16 : 11} fill={colorFor(n.type)} stroke="#FFFFFF" strokeWidth={2} />
                              <text x={p.x} y={p.y + (isCenter ? 27 : 21)} textAnchor="middle" fontSize="8" fill="#0F172A" fontFamily="monospace">{n.id.slice(0, 12)}</text>
                            </g>
                          );
                        })}
                      </svg>
                    );
                  })()}
                  <div className="max-h-48 space-y-1 overflow-y-auto">
                    {subgraph.nodes.map((n) => (
                      <div key={n.id} className="flex items-center justify-between rounded border border-slate-100 px-2 py-1">
                        <button type="button" onClick={() => setCenterId(n.id)} className="font-mono text-[11px] font-semibold text-[#0F2540] underline decoration-slate-300">{n.id}</button>
                        <span className="truncate px-2 text-[11px] text-slate-600">{n.label}</span>
                        <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px]">{n.type}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>
            <div className="space-y-2 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
              <div className="text-xs font-bold text-[#0F2540]">BFS Shortest Path</div>
              <div className="flex flex-wrap gap-2">
                <input value={pathSrc} onChange={(e) => setPathSrc(e.target.value)} className="flex-1 rounded-lg border px-3 py-1.5 font-mono text-xs" placeholder="Source ID" />
                <input value={pathDst} onChange={(e) => setPathDst(e.target.value)} className="flex-1 rounded-lg border px-3 py-1.5 font-mono text-xs" placeholder="Target ID" />
                <button type="button" onClick={onFindPath} className="rounded-lg bg-[#0F2540] px-3 py-1.5 text-xs font-semibold text-white">Trace</button>
              </div>
              {pathRes && (
                <div className="mt-2 text-xs">
                  {!pathRes.found ? (
                    <div className="text-slate-500">No path found between {pathRes.source_id} and {pathRes.target_id}.</div>
                  ) : (
                    <div className="space-y-1">
                      {pathRes.path.map((step, i) => (
                        <div key={step.node_id} className="flex items-center gap-2">
                          <span className="font-mono text-[11px] text-slate-400">{i + 1}.</span>
                          {step.rel && <span className="rounded bg-sky-50 px-1.5 py-0.5 font-mono text-[11px] text-sky-800">{step.rel}</span>}
                          <span className="font-mono text-[11px] font-semibold text-[#0F2540]">{step.node_id}</span>
                          <span className="truncate text-[11px] text-slate-600">{step.label}</span>
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              )}
            </div>
          </div>
        </div>
      )}

      {tab === "deltas" && (
        <div className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm text-xs">
          <div className="mb-2 font-semibold text-[#0F2540]">Regulatory Crosswalk Deltas ({deltas?.delta_count ?? 0} superseded links out of {deltas?.total_clauses ?? 0} clauses)</div>
          {!deltas || deltas.deltas.length === 0 ? (
            <div className="text-slate-500">No superseded regulatory clauses linked yet. Link older clauses to newer circulars via supersession lineage to see side-by-side deltas.</div>
          ) : (
            <div className="space-y-2">
              {deltas.deltas.map((d, idx) => (
                <div key={idx} className="grid grid-cols-1 gap-2 rounded-lg border p-3 md:grid-cols-2">
                  <div><div className="font-mono text-[11px] text-rose-700">OLD · {d.old_clause.display_id}</div><div className="font-semibold">{d.old_clause.title}</div></div>
                  <div><div className="font-mono text-[11px] text-emerald-700">NEW · {d.new_clause.display_id}</div><div className="font-semibold">{d.new_clause.title}</div></div>
                </div>
              ))}
            </div>
          )}
        </div>
      )}

      {tab === "vault" && (
        <div className="grid grid-cols-1 gap-3 md:grid-cols-2">
          <div className="space-y-2 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <div className="text-xs font-bold text-[#0F2540]">AES-256-GCM + AAD Evidence Vault</div>
            <p className="text-xs text-slate-600">Verify authenticated encryption at rest, atomic fsync write, O_NOFOLLOW symlink guard, and AAD anti-transplant binding.</p>
            <button type="button" onClick={onSealTest} className="rounded-lg bg-[#0F2540] px-4 py-2 text-xs font-semibold text-white">Run Vault Self-Check</button>
          </div>
          <div className="space-y-2 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
            <div className="text-xs font-bold text-[#0F2540]">Electronic Evidence Integrity Certificate (A4 PDF)</div>
            <p className="text-xs text-slate-600">Download a styled A4 SHA-256 custody & integrity certificate for any uploaded evidence indent.</p>
            <div className="flex gap-2">
              <input value={certIndentId} onChange={(e) => setCertIndentId(e.target.value)} className="w-28 rounded-lg border px-3 py-1.5 font-mono text-xs" placeholder="Indent ID" />
              <a href={`${API_BASE}/api/v1/enterprise/evidence/${encodeURIComponent(certIndentId)}/certificate.pdf`} target="_blank" rel="noreferrer" className="inline-flex items-center rounded-lg bg-emerald-600 px-4 py-1.5 text-xs font-semibold text-white hover:bg-emerald-700">Download PDF</a>
            </div>
          </div>
        </div>
      )}
    </AppShell>
  );
}
