"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface EntityRow {
  id: number;
  display_id: string;
  entity_name: string;
  entity_type: string;
  business_activity: string;
  department_head_email: string;
  is_fraud_prone: boolean;
  is_aml_cft: boolean;
  is_critical_it: boolean;
  is_outsourced: boolean;
  last_closed_audit_date: string | null;
}

const CATEGORIES = ["HO_DEPT", "BRANCH", "REGIONAL_OFFICE", "IT_SYSTEM", "PRODUCT", "OUTSOURCED_BC_VENDOR"];
const PAGE_SIZE = 10;

export default function EntitiesPage() {
  const [rows, setRows] = useState<EntityRow[]>([]);
  const [catFilter, setCatFilter] = useState("");
  const [page, setPage] = useState(1);
  const [showAdd, setShowAdd] = useState(false);
  const [entityName, setEntityName] = useState("");
  const [entityType, setEntityType] = useState("IT_SYSTEM");
  const [activity, setActivity] = useState("");
  const [ownerEmail, setOwnerEmail] = useState("");
  const [isFraud, setIsFraud] = useState(false);
  const [isAml, setIsAml] = useState(false);
  const [isIt, setIsIt] = useState(false);
  const [isOutsourced, setIsOutsourced] = useState(false);
  const [lastClosedDate, setLastClosedDate] = useState("");
  const [error, setError] = useState<string | null>(null);

  function load() {
    apiFetch<EntityRow[]>("/api/v1/entities")
      .then(setRows)
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load entities."));
  }

  useEffect(() => { load(); }, []);

  async function addEntity(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/api/v1/entities", {
        method: "POST",
        body: JSON.stringify({
          entity_name: entityName,
          entity_type: entityType,
          business_activity: activity,
          department_head_email: ownerEmail,
          is_fraud_prone: isFraud,
          is_aml_cft: isAml,
          is_critical_it: isIt,
          is_outsourced: isOutsourced,
          last_closed_audit_date: lastClosedDate || null,
        }),
      });
      setEntityName(""); setActivity(""); setOwnerEmail(""); setLastClosedDate("");
      setIsFraud(false); setIsAml(false); setIsIt(false); setIsOutsourced(false);
      setShowAdd(false);
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create entity.");
    }
  }

  function cancelAdd() {
    setShowAdd(false);
    setEntityName("");
    setActivity("");
    setOwnerEmail("");
    setLastClosedDate("");
    setIsFraud(false);
    setIsAml(false);
    setIsIt(false);
    setIsOutsourced(false);
  }

  const filtered = catFilter ? rows.filter((r) => r.entity_type === catFilter) : rows;
  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  const safePage = Math.min(page, totalPages);
  const pageRows = filtered.slice((safePage - 1) * PAGE_SIZE, safePage * PAGE_SIZE);

  return (
    <AppShell>
      <PageHeader
        title="Master Audit Universe"
        code="ENT-YYYY-000000001"
        subtitle="Business-activity granularity per RBI SFB Directions Para 51J(1) & 51K(4)(iii)(f) — including outsourced BCs & vendors."
        actions={
          <>
            <select value={catFilter} onChange={(e) => { setCatFilter(e.target.value); setPage(1); }} className="h-9 rounded-lg border border-[#E5E9F0] bg-white px-3 text-xs">
              <option value="">All Categories</option>
              {CATEGORIES.map((c) => <option key={c} value={c}>{c}</option>)}
            </select>
            <button type="button" onClick={() => setShowAdd((v) => !v)} className="h-9 rounded-lg bg-[#0F1E33] px-3.5 text-xs font-semibold text-white hover:bg-[#1E324B]">
              + Add Entity
            </button>
          </>
        }
      />

      {error && <div className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}

      {showAdd && (
        <form onSubmit={addEntity} className="mb-4 space-y-3 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm">
          <div className="grid gap-2.5 sm:grid-cols-4">
            <input required value={entityName} onChange={(e) => setEntityName(e.target.value)} placeholder="Entity Name" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
            <select value={entityType} onChange={(e) => setEntityType(e.target.value)} className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
              {CATEGORIES.map((t) => <option key={t} value={t}>{t}</option>)}
            </select>
            <input required value={activity} onChange={(e) => setActivity(e.target.value)} placeholder="Business Activity" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
            <input required type="email" value={ownerEmail} onChange={(e) => setOwnerEmail(e.target.value)} placeholder="Dept Head Email" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
          </div>
          <div className="flex flex-wrap items-center justify-between gap-3 text-xs text-slate-700">
            <div className="flex flex-wrap gap-4">
              <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isFraud} onChange={(e) => setIsFraud(e.target.checked)} /> Fraud-prone</label>
              <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isAml} onChange={(e) => setIsAml(e.target.checked)} /> AML/CFT</label>
              <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isIt} onChange={(e) => setIsIt(e.target.checked)} /> Core IT/System</label>
              <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isOutsourced} onChange={(e) => setIsOutsourced(e.target.checked)} /> Outsourced/BC</label>
            </div>
            <div className="flex gap-2">
              <button type="button" onClick={cancelAdd} className="h-8 rounded-lg border border-slate-300 bg-white px-4 text-xs font-semibold text-slate-700 hover:bg-slate-50">Cancel</button>
              <button type="submit" className="h-8 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white">Save ENT</button>
            </div>
          </div>
        </form>
      )}

      {filtered.length === 0 ? (
        <EmptyState title="No auditable entities found" description="Click '+ Add Entity' above to register your first auditable business activity." />
      ) : (
        <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100 text-[13px]">
              <thead className="bg-slate-50/70 text-left text-[11px] font-bold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-3">Entity ID</th>
                  <th className="px-5 py-3">Entity &amp; Business Activity</th>
                  <th className="px-5 py-3">Category</th>
                  <th className="px-5 py-3">RBI Domain Tags</th>
                  <th className="px-5 py-3">Last Closed AUD</th>
                  <th className="px-5 py-3">Cycle Alert</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {pageRows.map((e) => (
                  <tr key={e.display_id} className="hover:bg-slate-50/70">
                    <td className="px-5 py-3"><IdBadge id={e.display_id} /></td>
                    <td className="px-5 py-3">
                      <div className="font-semibold text-[#0F172A]">{e.entity_name}</div>
                      <div className="text-[11px] text-slate-500">{e.business_activity}</div>
                    </td>
                    <td className="px-5 py-3 text-slate-700">{e.entity_type}</td>
                    <td className="px-5 py-3">
                      <div className="flex flex-wrap gap-1.5">
                        {e.is_fraud_prone && <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700">Fraud-prone</span>}
                        {e.is_aml_cft && <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700">AML/CFT</span>}
                        {e.is_critical_it && <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700">Core IT/System</span>}
                        {e.is_outsourced && <span className="rounded-full bg-indigo-50 px-2.5 py-0.5 text-[10px] font-semibold text-indigo-700">Outsourced/BC</span>}
                        {!e.is_fraud_prone && !e.is_aml_cft && !e.is_critical_it && !e.is_outsourced && <span className="text-[11px] text-slate-400">—</span>}
                      </div>
                    </td>
                    <td className="px-5 py-3 font-mono text-[11px] tabular-nums text-slate-700">{e.last_closed_audit_date ?? "Never (Day-1)"}</td>
                    <td className="px-5 py-3">
                      {(() => {
                        if (!e.last_closed_audit_date) {
                          return <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 font-mono text-[10px] font-bold text-amber-800">DAY1_UNAUDITED</span>;
                        }
                        const months = Math.floor((Date.now() - new Date(e.last_closed_audit_date).getTime()) / (1000 * 60 * 60 * 24 * 30.4375));
                        if (months >= 36) {
                          return <span className="rounded-full border border-rose-300 bg-rose-50 px-2.5 py-0.5 font-mono text-[10px] font-bold text-rose-800">BREACH_36M</span>;
                        }
                        if (months >= 30) {
                          return <span className="rounded-full border border-amber-300 bg-amber-50 px-2.5 py-0.5 font-mono text-[10px] font-bold text-amber-800">WATCH_{months}M</span>;
                        }
                        return <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-800">ACTIVE</span>;
                      })()}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          {totalPages > 1 && (
            <div className="flex flex-wrap items-center justify-between gap-3 border-t border-slate-100 bg-slate-50/50 px-5 py-3 text-xs">
              <span className="text-slate-600">
                Showing <span className="font-semibold text-slate-900">{(safePage - 1) * PAGE_SIZE + 1}–{Math.min(safePage * PAGE_SIZE, filtered.length)}</span> of <span className="font-semibold text-slate-900">{filtered.length}</span> entities
              </span>
              <div className="flex items-center gap-1.5">
                <button
                  type="button"
                  disabled={safePage <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="h-8 rounded-lg border border-slate-200 bg-white px-3 font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Prev
                </button>
                {Array.from({ length: totalPages }, (_, idx) => idx + 1).map((n) => (
                  <button
                    key={n}
                    type="button"
                    onClick={() => setPage(n)}
                    className={`h-8 w-8 rounded-lg font-mono text-xs font-semibold ${n === safePage ? "bg-[#0F1E33] text-white" : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50"}`}
                  >
                    {n}
                  </button>
                ))}
                <button
                  type="button"
                  disabled={safePage >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="h-8 rounded-lg border border-slate-200 bg-white px-3 font-medium text-slate-700 hover:bg-slate-50 disabled:cursor-not-allowed disabled:opacity-40"
                >
                  Next
                </button>
              </div>
            </div>
          )}
        </div>
      )}
    </AppShell>
  );
}
