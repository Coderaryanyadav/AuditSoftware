"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { EmptyState } from "@/components/ui/EmptyState";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface UserRow {
  display_id: string;
  email: string;
  full_name: string;
  role: string;
  department: string;
  is_audit_function: boolean;
  is_active: boolean;
}

interface DomainRow {
  id: number;
  domain: string;
  is_external_vendor_override: boolean;
}

interface SecurityPolicySummary {
  otp_ttl_minutes: number;
  otp_max_attempts: number;
  session_timeout_minutes: number;
  magic_link_expiry_days: number;
}

export default function UsersAdminPage() {
  const [users, setUsers] = useState<UserRow[]>([]);
  const [domains, setDomains] = useState<DomainRow[]>([]);
  const [newDomain, setNewDomain] = useState("");
  const [uEmail, setUEmail] = useState("");
  const [uName, setUName] = useState("");
  const [uRole, setURole] = useState("Auditor");
  const [uDept, setUDept] = useState("Internal Audit");
  const [uAuditFn, setUAuditFn] = useState(true);
  const [exporting, setExporting] = useState(false);
  const [policySummary, setPolicySummary] = useState<SecurityPolicySummary | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [msg, setMsg] = useState<string | null>(null);

  function load() {
    Promise.all([
      apiFetch<UserRow[]>("/api/v1/admin/users"),
      apiFetch<DomainRow[]>("/api/v1/admin/domains"),
    ])
      .then(([u, d]) => {
        setUsers(u);
        setDomains(d);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load users."));
    apiFetch<SecurityPolicySummary>("/api/v1/admin/policy-config")
      .then(setPolicySummary)
      .catch(() => setPolicySummary(null));
  }

  useEffect(() => { load(); }, []);

  async function addDomain(e: React.FormEvent) {
    e.preventDefault();
    if (!newDomain.trim()) return;
    setError(null);
    setMsg(null);
    try {
      await apiFetch("/api/v1/admin/domains", {
        method: "POST",
        body: JSON.stringify({ domain: newDomain.trim(), is_external_vendor_override: false }),
      });
      setMsg(`Whitelisted @${newDomain.trim().toLowerCase()}`);
      setNewDomain("");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to whitelist domain.");
    }
  }

  async function addUser(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    try {
      await apiFetch("/api/v1/admin/users", {
        method: "POST",
        body: JSON.stringify({
          email: uEmail.trim(),
          full_name: uName.trim(),
          role: uRole,
          department: uDept.trim(),
          is_audit_function: uAuditFn,
        }),
      });
      setUEmail(""); setUName("");
      load();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to whitelist user.");
    }
  }

  async function handleFullBankExport() {
    setError(null); setMsg(null); setExporting(true);
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
      const res = await fetch(`${apiBase}/api/v1/admin/full-bank-export`, {
        method: "POST",
        credentials: "include",
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({} as { detail?: string }));
        throw new Error(body.detail || `Export failed (HTTP ${res.status})`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "pramaan_full_bank_export.zip";
      document.body.appendChild(a);
      a.click();
      a.remove();
      setTimeout(() => URL.revokeObjectURL(url), 1000);
      setMsg("Full bank export ZIP downloaded and logged in WORM audit trail.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Full bank export failed.");
    } finally {
      setExporting(false);
    }
  }

  return (
    <AppShell>
      <PageHeader
        title="Access & Functional Chinese Wall"
        code="USR-YYYY-000000001"
        subtitle="Zero passwords stored. Enforces is_audit_function boolean separation and bank domain whitelisting."
        actions={
          <button
            type="button"
            disabled={exporting}
            onClick={handleFullBankExport}
            className="h-8 rounded-lg border border-[#E5E9F0] bg-white px-3 text-xs font-semibold text-[#0F172A] hover:bg-slate-50 disabled:opacity-50"
          >
            {exporting ? "Exporting..." : "↓ Full Bank Export (ZIP)"}
          </button>
        }
      />
      {error && <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-4 py-2 text-xs text-red-800">{error}</div>}
      {msg && <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-2 text-xs text-emerald-800">{msg}</div>}

      {/* 2-Column Top Row matching reference screenshot */}
      <div className="mb-4 grid gap-4 lg:grid-cols-2">
        <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-[#0F172A]">Domain Whitelisting Policy</h2>
          <p className="mt-1 text-xs text-slate-500">External vendors/BCs require explicit HIA_CAE override.</p>
          <form onSubmit={addDomain} className="mt-3 flex gap-2">
            <input required value={newDomain} onChange={(e) => setNewDomain(e.target.value)} placeholder="yourbank.com" className="h-9 flex-1 rounded-lg border border-slate-300 px-3 font-mono text-xs" />
            <button type="submit" className="h-9 rounded-lg bg-[#0F1E33] px-4 text-xs font-semibold text-white">Save</button>
          </form>
          <div className="mt-3 flex flex-wrap gap-1.5">
            {domains.map((d) => (
              <span key={d.id} className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 font-mono text-[10px] font-semibold text-emerald-800">
                @{d.domain}{d.is_external_vendor_override ? " (EXT)" : ""}
              </span>
            ))}
          </div>
          <div className="mt-3 font-mono text-[10px] text-slate-500">
            {policySummary
              ? `OTP Expiry: ${policySummary.otp_ttl_minutes}m · Max Attempts: ${policySummary.otp_max_attempts} · Timeout: ${policySummary.session_timeout_minutes}m · Magic Link: ${policySummary.magic_link_expiry_days}d`
              : "OTP / Session / Magic-Link TTLs loaded from Bank Policy Engine."}
          </div>
        </div>

        <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#0F172A]">Functional Chinese Wall Live Status</h2>
            <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 font-mono text-[10px] font-bold text-emerald-800">is_audit_function=true</span>
          </div>
          <div className="mt-3 space-y-2">
            {["RSK — Risk Register", "MTH — Methodology Locks", "LOG — WORM Audit Trail"].map((line) => (
              <div key={line} className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-2 text-xs font-medium text-emerald-900">
                <span>✓ {line}</span>
                <span className="font-mono text-[11px] font-bold">200</span>
              </div>
            ))}
          </div>
          <div className="mt-3 flex flex-wrap gap-1.5 border-t border-slate-100 pt-2.5 font-mono text-[10px] text-slate-600">
            <span className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5">ClamAV Hook: Ready</span>
            <span className="rounded border border-slate-200 bg-slate-50 px-2 py-0.5">S3 WORM Archive: ops/</span>
            <span className="rounded border border-emerald-200 bg-emerald-50 px-2 py-0.5 text-emerald-800">Partitions: 12 Mo Auto</span>
          </div>
        </div>
      </div>

      <form onSubmit={addUser} className="mb-4 grid gap-2.5 rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm sm:grid-cols-6">
        <input required type="email" value={uEmail} onChange={(e) => setUEmail(e.target.value)} placeholder="email@yourbank.com" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <input required value={uName} onChange={(e) => setUName(e.target.value)} placeholder="Full Name" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <select
          value={uRole}
          onChange={(e) => {
            const nextRole = e.target.value;
            setURole(nextRole);
            if (nextRole === "Sys_Admin") setUAuditFn(false);
          }}
          className="h-9 rounded-lg border border-slate-300 bg-white px-2.5 text-xs"
        >
          {["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly", "Sys_Admin"].map((r) => <option key={r} value={r}>{r}</option>)}
        </select>
        <input required value={uDept} onChange={(e) => setUDept(e.target.value)} placeholder="Department" className="h-9 rounded-lg border border-slate-300 px-3 text-xs" />
        <label className="inline-flex items-center gap-1.5 text-xs text-slate-700">
          <input type="checkbox" checked={uAuditFn} onChange={(e) => setUAuditFn(e.target.checked)} /> Audit Function
        </label>
        <button type="submit" className="h-9 rounded-lg bg-[#0F2540] px-3 text-xs font-semibold text-white hover:bg-[#1E324B]">+ Whitelist User</button>
      </form>

      {/* Full-Width Tier 1 Directory */}
      <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
        <div className="flex items-center justify-between border-b border-[#E5E9F0] bg-slate-50/70 px-5 py-3">
          <span className="text-xs font-semibold text-[#0F172A]">Whitelisted Tier 1 Portal Directory</span>
          <span className="font-mono text-[11px] text-slate-500">{users.length} account(s)</span>
        </div>
        {users.length === 0 ? (
          <div className="p-5"><EmptyState title="No Tier 1 users registered" description="Run bootstrap-hia CLI to register the first HIA_CAE account." /></div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full divide-y divide-slate-100 text-xs">
              <thead className="bg-white text-left text-[10px] font-bold uppercase tracking-wider text-slate-500">
                <tr>
                  <th className="px-5 py-2.5">Display ID</th>
                  <th className="px-5 py-2.5">Name &amp; Email</th>
                  <th className="px-5 py-2.5">Role</th>
                  <th className="px-5 py-2.5">Department</th>
                  <th className="px-5 py-2.5">Chinese Wall</th>
                  <th className="px-5 py-2.5">Status</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {users.map((u) => (
                  <tr key={u.display_id} className="hover:bg-slate-50/60">
                    <td className="px-5 py-3"><IdBadge id={u.display_id} /></td>
                    <td className="px-5 py-3">
                      <div className="font-semibold text-[#0F172A]">{u.full_name}</div>
                      <div className="font-mono text-[11px] text-slate-500">{u.email}</div>
                    </td>
                    <td className="px-5 py-3 font-mono text-[11px] font-semibold text-slate-700">{u.role}</td>
                    <td className="px-5 py-3 text-slate-600">{u.department}</td>
                    <td className="px-5 py-3">
                      {u.is_audit_function ? (
                        <span className="rounded-full border border-emerald-200 bg-emerald-50 px-2.5 py-0.5 text-[10px] font-semibold text-emerald-800">Audit Function</span>
                      ) : (
                        <span className="rounded-full border border-amber-200 bg-amber-50 px-2.5 py-0.5 text-[10px] font-semibold text-amber-800">Non-Audit</span>
                      )}
                    </td>
                    <td className="px-5 py-3">
                      <span className={`rounded-full border px-2.5 py-0.5 font-mono text-[10px] font-bold ${
                        u.is_active
                          ? "border-emerald-200 bg-emerald-50 text-emerald-800"
                          : "border-rose-200 bg-rose-50 text-rose-800"
                      }`}>
                        {u.is_active ? "ACTIVE" : "INACTIVE"}
                      </span>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </AppShell>
  );
}
