"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { IdBadge } from "@/components/IdBadge";
import { KpiSkeletonGrid } from "@/components/ui/Skeleton";
import { apiFetch } from "@/lib/api";

interface SeqRow {
  prefix: string;
  year: number;
  last_val: number;
  next_display_id: string;
}

interface FoundationSummary {
  active_tier1_users: number;
  immutable_log_events: number;
  blocked_access_events: number;
  custom_fields_active: number;
  sequences: SeqRow[];
}

interface D1Summary {
  open_obs_total: number;
  high_count: number;
  medium_count: number;
  low_count: number;
}

interface LogEntry {
  display_id: string;
  timestamp_ist: string;
  actor_email: string;
  module_name: string;
  action_type: string;
}

export default function DashboardPage() {
  const router = useRouter();
  const [data, setData] = useState<FoundationSummary | null>(null);
  const [d1, setD1] = useState<D1Summary | null>(null);
  const [logs, setLogs] = useState<LogEntry[]>([]);
  const [loading, setLoading] = useState(true);
  const [dismissed, setDismissed] = useState(false);
  const [wizardOpen, setWizardOpen] = useState(false);
  const [wizardStep, setWizardStep] = useState<1 | 2 | 3>(1);
  const [showTech, setShowTech] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [entName, setEntName] = useState("");
  const [entType, setEntType] = useState("IT_SYSTEM");
  const [entActivity, setEntActivity] = useState("");
  const [entEmail, setEntEmail] = useState("");
  const [isFraud, setIsFraud] = useState(false);
  const [isAml, setIsAml] = useState(false);
  const [isIt, setIsIt] = useState(false);
  const [isOutsourced, setIsOutsourced] = useState(false);
  const [busy, setBusy] = useState(false);

  function load() {
    Promise.all([
      apiFetch<FoundationSummary>("/api/v1/admin/foundation-summary"),
      apiFetch<D1Summary>("/api/v1/governance/metrics/D1").catch(() => null),
      apiFetch<LogEntry[]>("/api/v1/logs?limit=5").catch(() => []),
    ])
      .then(([summary, d1Res, logRes]) => {
        setData(summary);
        setD1(d1Res);
        setLogs(logRes);
        setError(null);
      })
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load dashboard."))
      .finally(() => setLoading(false));
  }

  useEffect(() => {
    if (window.localStorage.getItem("sentinel_setup_dismissed") === "1") {
      setDismissed(true);
    }
    load();
  }, []);

  const countFor = (prefix: string) =>
    data?.sequences.find((s) => s.prefix === prefix)?.last_val ?? 0;

  const entCount = countFor("ENT");
  const mthCount = countFor("MTH");
  const eraCount = countFor("ERA");
  const plnCount = countFor("PLN");
  const audCount = countFor("AUD");
  const obsCount = countFor("OBS");
  const dshCount = countFor("DSH");

  const high = d1?.high_count ?? 0;
  const med = d1?.medium_count ?? 0;
  const low = d1?.low_count ?? 0;
  const openTotal = d1?.open_obs_total ?? 0;
  const hmlDenom = Math.max(1, high + med + low);

  const setupDone = (entCount > 0 ? 1 : 0) + (mthCount > 0 ? 1 : 0);
  const showSetupBanner = !loading && !dismissed && setupDone < 2;

  async function wizardSaveEntity(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    try {
      await apiFetch("/api/v1/entities", {
        method: "POST",
        body: JSON.stringify({
          entity_name: entName,
          entity_type: entType,
          business_activity: entActivity,
          department_head_email: entEmail,
          is_fraud_prone: isFraud,
          is_aml_cft: isAml,
          is_critical_it: isIt,
          is_outsourced: isOutsourced,
        }),
      });
      setEntName(""); setEntActivity(""); setEntEmail("");
      setIsFraud(false); setIsAml(false); setIsIt(false); setIsOutsourced(false);
      load();
      setWizardStep(2);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create entity.");
    } finally {
      setBusy(false);
    }
  }

  async function wizardLoadBenchmark() {
    setBusy(true);
    setError(null);
    try {
      const mth = await apiFetch<{ id: number }>("/api/v1/methodologies", {
        method: "POST",
        body: JSON.stringify({ name: "FY 2026-27 RBIA Methodology" }),
      });
      await apiFetch(`/api/v1/methodologies/${mth.id}/load-sfb-benchmark`, { method: "POST" });
      load();
      setWizardStep(3);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load benchmark.");
    } finally {
      setBusy(false);
    }
  }

  function dismissSetup() {
    window.localStorage.setItem("sentinel_setup_dismissed", "1");
    setDismissed(true);
  }

  const kpis = [
    { label: "Auditable Entities", value: entCount, sub: "Branches, IT systems & BCs", href: "/entities", iconBg: "bg-sky-50 text-sky-700", icon: "M3 21h18M5 21V7l7-4 7 4v14", badge: entCount === 0 ? "Action" : "Active", badgeTone: entCount === 0 ? "bg-amber-50 text-amber-800 border-amber-200" : "bg-emerald-50 text-emerald-700 border-emerald-200" },
    { label: "Audit Engagements", value: audCount, sub: "Active & finalized audits", href: "/audits", iconBg: "bg-teal-50 text-teal-700", icon: "M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2M9 14l2 2 4-4", badge: audCount === 0 ? "Ready" : "Running", badgeTone: "bg-slate-50 text-slate-600 border-slate-200" },
    { label: "Open Observations", value: openTotal, sub: `${obsCount} total raised`, href: "/findings", iconBg: "bg-rose-50 text-rose-700", icon: "M12 9v4m0 4h.01M10.29 3.86L1.82 18a2 2 0 0 0 1.71 3h16.94a2 2 0 0 0 1.71-3L13.71 3.86a2 2 0 0 0-3.42 0z", badge: openTotal === 0 ? "Clear" : "Open", badgeTone: openTotal === 0 ? "bg-emerald-50 text-emerald-700 border-emerald-200" : "bg-rose-50 text-rose-700 border-rose-200" },
    { label: "Active Portal Users", value: data?.active_tier1_users ?? 0, sub: `${data?.immutable_log_events ?? 0} immutable log events`, href: "/admin/users", iconBg: "bg-indigo-50 text-indigo-700", icon: "M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2M9 7a4 4 0 1 0 0-8 4 4 0 0 0 0 8z", badge: "OTP Auth", badgeTone: "bg-indigo-50 text-indigo-700 border-indigo-200" },
  ];

  const lifecycle = [
    { step: "1. Plan", count: entCount + mthCount + eraCount + plnCount, desc: "Entities · Methodology · Matrix", href: "/planning" },
    { step: "2. Execute", count: audCount, desc: "Scoped risks · Evidence · Checks", href: "/audits" },
    { step: "3. Findings", count: obsCount, desc: "Observations · Action Plans · PDF", href: "/findings" },
    { step: "4. Board Pack", count: dshCount, desc: "5-Tab ACB Governance Portal", href: "/governance" },
  ];

  return (
    <AppShell>
      {error && (
        <div className="mb-4 rounded-lg border border-rose-200 bg-rose-50 px-4 py-2.5 text-xs text-rose-800">{error}</div>
      )}

      {showSetupBanner && (
        <div className="mb-5 rounded-xl bg-[#0F2540] px-5 py-4 text-white shadow-sm">
          <div className="flex flex-wrap items-center justify-between gap-4">
            <div className="max-w-xl">
              <div className="flex items-center gap-2.5">
                <h1 className="text-sm font-semibold">First time here? Set up your bank in 2 minutes.</h1>
                <span className="rounded-full bg-white/15 px-2 py-0.5 font-mono text-[10px] font-semibold">{setupDone} / 2 done</span>
              </div>
              <p className="mt-1 text-xs text-slate-300">Add your first auditable entity and load the RBI Paragraph 22 benchmark weights.</p>
              <div className="mt-2.5 h-1.5 w-full max-w-xs overflow-hidden rounded-full bg-white/15">
                <div style={{ width: `${(setupDone / 2) * 100}%` }} className="h-full rounded-full bg-[#0D9488] transition-all duration-300" />
              </div>
            </div>
            <div className="flex items-center gap-2">
              <button type="button" onClick={() => { setWizardStep(entCount === 0 ? 1 : 2); setWizardOpen(true); }} className="rounded-lg bg-white px-4 py-2 text-xs font-semibold text-[#0F2540] hover:bg-slate-100">
                Start Setup Wizard
              </button>
              <button type="button" onClick={dismissSetup} className="rounded-lg border border-white/25 px-3 py-2 text-xs font-medium text-white hover:bg-white/10">
                Dismiss
              </button>
            </div>
          </div>
        </div>
      )}

      {loading ? (
        <div className="mb-5"><KpiSkeletonGrid count={4} /></div>
      ) : (
        <div className="mb-5 grid grid-cols-1 gap-3.5 sm:grid-cols-2 lg:grid-cols-4">
          {kpis.map((c) => (
            <Link key={c.label} href={c.href} className="rounded-xl border border-[#E5E9F0] bg-white p-4 shadow-sm transition-all duration-150 hover:border-slate-300 hover:shadow">
              <div className="flex items-center justify-between gap-2">
                <div className={`flex h-9 w-9 items-center justify-center rounded-lg ${c.iconBg}`}>
                  <svg className="h-[18px] w-[18px]" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.85} strokeLinecap="round" strokeLinejoin="round"><path d={c.icon} /></svg>
                </div>
                <span className={`rounded-full border px-2 py-0.5 text-[10px] font-semibold ${c.badgeTone}`}>{c.badge}</span>
              </div>
              <div className="mt-3 text-xs font-medium text-slate-500">{c.label}</div>
              <div className="mt-0.5 font-mono text-2xl font-bold tabular-nums text-[#0F2540]">{c.value}</div>
              <div className="mt-1 text-[11px] text-slate-400">{c.sub}</div>
            </Link>
          ))}
        </div>
      )}

      {/* Live Risk Breakdown (H / M / L) + Lifecycle Strip */}
      <div className="mb-5 grid gap-4 lg:grid-cols-3">
        <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#0F172A]">Open Risk Breakdown</h2>
            <span className="font-mono text-[10px] text-slate-400">H / M / L</span>
          </div>
          <div className="mt-3 flex flex-wrap gap-2 font-mono text-xs font-bold tabular-nums">
            <span className="rounded-full bg-[#DC2626] px-2.5 py-0.5 text-white">H: {high}</span>
            <span className="rounded-full bg-[#D97706] px-2.5 py-0.5 text-white">M: {med}</span>
            <span className="rounded-full bg-[#0D9488] px-2.5 py-0.5 text-white">L: {low}</span>
          </div>
          <div className="mt-3 flex h-3 w-full overflow-hidden rounded-full bg-slate-100">
            {high > 0 && <div style={{ width: `${(high / hmlDenom) * 100}%` }} className="bg-[#DC2626]" />}
            {med > 0 && <div style={{ width: `${(med / hmlDenom) * 100}%` }} className="bg-[#D97706]" />}
            {low > 0 && <div style={{ width: `${(low / hmlDenom) * 100}%` }} className="bg-[#0D9488]" />}
          </div>
          <p className="mt-2.5 text-[11px] text-slate-500">
            {openTotal === 0 ? "No open observations — residual risk posture is clear." : `${openTotal} open observation(s) awaiting closure verification.`}
          </p>
        </div>

        <div className="lg:col-span-2 rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#0F172A]">Audit Lifecycle Overview</h2>
            <span className="font-mono text-[10px] text-slate-400">Live PostgreSQL counts</span>
          </div>
          <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
            {lifecycle.map((stage) => (
              <Link key={stage.step} href={stage.href} className="rounded-lg border border-slate-200/80 bg-slate-50/60 px-3.5 py-3 transition-colors hover:border-[#0F2540]/40 hover:bg-slate-50">
                <div className="flex items-center justify-between">
                  <span className="text-xs font-semibold text-[#0F2540]">{stage.step}</span>
                  <span className="rounded-md bg-white px-2 py-0.5 font-mono text-[11px] font-bold tabular-nums text-[#0F2540] ring-1 ring-slate-200">{stage.count}</span>
                </div>
                <div className="mt-1 text-[11px] text-slate-500">{stage.desc}</div>
              </Link>
            ))}
          </div>
        </div>
      </div>

      {/* Recent Activity Feed + Quick Actions (Inline Entity Modal) */}
      <div className="mb-5 grid gap-4 lg:grid-cols-3">
        <div className="lg:col-span-2 rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-sm font-semibold text-[#0F172A]">Recent Activity</h2>
            <Link href="/admin/logs" className="text-[11px] font-semibold text-[#0F2540] hover:underline">View Audit Trail →</Link>
          </div>
          {logs.length === 0 ? (
            <div className="rounded-lg border border-dashed border-slate-200 py-6 text-center text-xs text-slate-500">
              No activity recorded yet. Create an entity or methodology to see live events here.
            </div>
          ) : (
            <div className="divide-y divide-slate-100 text-xs">
              {logs.map((entry) => (
                <div key={entry.display_id} className="flex flex-wrap items-center justify-between gap-2 py-2.5">
                  <div className="flex items-center gap-2.5">
                    <span className="rounded-full border border-blue-200 bg-blue-50 px-2 py-0.5 font-mono text-[10px] font-bold text-blue-800">{entry.action_type}</span>
                    <span className="font-mono text-[11px] font-semibold text-slate-700">{entry.module_name}</span>
                    <span className="text-slate-600">{entry.actor_email}</span>
                  </div>
                  <span className="font-mono text-[11px] tabular-nums text-slate-400">{entry.timestamp_ist}</span>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="rounded-xl border border-[#E5E9F0] bg-white p-5 shadow-sm">
          <h2 className="text-sm font-semibold text-[#0F172A]">Quick Actions</h2>
          <div className="mt-3 flex flex-col gap-2">
            <button
              type="button"
              onClick={() => { setWizardStep(1); setWizardOpen(true); }}
              className="flex items-center gap-2 rounded-lg border border-[#E5E9F0] px-3 py-2 text-left text-xs font-medium text-slate-800 transition-colors hover:bg-slate-50"
            >
              <span className="font-mono text-slate-400">+</span> Add Entity (Quick Modal)
            </button>
            <Link href="/audits" className="flex items-center gap-2 rounded-lg border border-[#E5E9F0] px-3 py-2 text-xs font-medium text-slate-800 transition-colors hover:bg-slate-50">
              <span className="font-mono text-slate-400">+</span> Launch Audit
            </Link>
            <Link href="/ingestion" className="flex items-center gap-2 rounded-lg border border-[#E5E9F0] px-3 py-2 text-xs font-medium text-slate-800 transition-colors hover:bg-slate-50">
              <span className="font-mono text-slate-400">↑</span> Upload Circular
            </Link>
            <Link href="/governance" className="mt-1 rounded-lg bg-[#0F2540] px-3 py-2 text-center text-xs font-semibold text-white transition-colors hover:bg-[#1E324B]">
              Open Board Report
            </Link>
          </div>
        </div>
      </div>

      {/* Collapsible Technical Details */}
      <div className="overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-sm">
        <button type="button" onClick={() => setShowTech((v) => !v)} className="flex w-full items-center justify-between px-5 py-3 text-left transition-colors hover:bg-slate-50/70">
          <span className="text-xs font-semibold text-slate-700">Technical Details — 19-Prefix ID Sequences</span>
          <span className="rounded-md border border-[#E5E9F0] bg-slate-50 px-2.5 py-0.5 font-mono text-[11px] text-slate-600">{showTech ? "Hide" : "Show"}</span>
        </button>
        {showTech && (
          <div className="overflow-x-auto border-t border-[#E5E9F0]">
            <table className="min-w-full divide-y divide-slate-100 text-xs">
              <thead className="bg-slate-50/70 text-left text-[10px] font-bold uppercase text-slate-500">
                <tr><th className="px-5 py-2">Prefix</th><th className="px-5 py-2">Next ID</th><th className="px-5 py-2 text-right">Issued</th></tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {(data?.sequences ?? []).map((s) => (
                  <tr key={`${s.prefix}-${s.year}`} className="hover:bg-slate-50/60">
                    <td className="px-5 py-2 font-mono font-bold">{s.prefix}</td>
                    <td className="px-5 py-2"><IdBadge id={s.next_display_id} /></td>
                    <td className="px-5 py-2 text-right font-mono tabular-nums">{s.last_val}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Inline Quick-Create / Setup Wizard Modal */}
      {wizardOpen && (
        <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/50 p-4">
          <div className="w-full max-w-md rounded-2xl border border-[#E5E9F0] bg-white p-6 shadow-xl">
            <div className="mb-4 flex items-center justify-between">
              <span className="font-mono text-[11px] font-semibold uppercase text-sky-700">Quick Setup · Step {wizardStep} of 3</span>
              <button type="button" onClick={() => setWizardOpen(false)} className="text-xs text-slate-500 hover:text-slate-900">Close</button>
            </div>

            {wizardStep === 1 && (
              <form onSubmit={wizardSaveEntity} className="space-y-3">
                <h3 className="text-base font-semibold text-[#0F172A]">Add an auditable entity</h3>
                <input required value={entName} onChange={(e) => setEntName(e.target.value)} placeholder="Entity name (e.g. Core Banking System)" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs" />
                <select value={entType} onChange={(e) => setEntType(e.target.value)} className="h-9 w-full rounded-lg border border-slate-300 bg-white px-2.5 text-xs">
                  {["HO_DEPT", "BRANCH", "REGIONAL_OFFICE", "IT_SYSTEM", "PRODUCT", "OUTSOURCED_BC_VENDOR"].map((t) => <option key={t} value={t}>{t}</option>)}
                </select>
                <input required value={entActivity} onChange={(e) => setEntActivity(e.target.value)} placeholder="Business activity" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs" />
                <input required type="email" value={entEmail} onChange={(e) => setEntEmail(e.target.value)} placeholder="Department head email" className="h-9 w-full rounded-lg border border-slate-300 px-3 text-xs" />
                <div className="grid grid-cols-2 gap-2 pt-1 text-xs text-slate-700">
                  <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isFraud} onChange={(e) => setIsFraud(e.target.checked)} /> Fraud-prone</label>
                  <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isAml} onChange={(e) => setIsAml(e.target.checked)} /> AML/CFT</label>
                  <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isIt} onChange={(e) => setIsIt(e.target.checked)} /> Critical IT</label>
                  <label className="inline-flex items-center gap-1.5"><input type="checkbox" checked={isOutsourced} onChange={(e) => setIsOutsourced(e.target.checked)} /> Outsourced/BC</label>
                </div>
                <button disabled={busy} type="submit" className="h-9 w-full rounded-lg bg-[#0F2540] text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50">
                  {busy ? "Saving…" : "Save Entity →"}
                </button>
              </form>
            )}

            {wizardStep === 2 && (
              <div className="space-y-4">
                <h3 className="text-base font-semibold text-[#0F172A]">Load SFB Industry Benchmark</h3>
                <p className="text-xs text-slate-600">
                  Creates your FY 2026-27 methodology with all 9 RBI Paragraph 22 parameters weighted at exactly <strong>100.00%</strong> Inherent and <strong>100.00%</strong> Control.
                </p>
                <button disabled={busy} type="button" onClick={wizardLoadBenchmark} className="h-9 w-full rounded-lg bg-[#0F2540] text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50">
                  {busy ? "Loading…" : "Create & Load Benchmark →"}
                </button>
              </div>
            )}

            {wizardStep === 3 && (
              <div className="space-y-4">
                <h3 className="text-base font-semibold text-emerald-800">All set!</h3>
                <p className="text-xs text-slate-600">Your entity and RBI methodology are saved in PostgreSQL.</p>
                <button type="button" onClick={() => { setWizardOpen(false); router.push("/planning"); }} className="h-9 w-full rounded-lg bg-[#0F2540] text-xs font-semibold text-white hover:bg-[#1E324B]">
                  Open Matrix &amp; Plan →
                </button>
              </div>
            )}
          </div>
        </div>
      )}
    </AppShell>
  );
}
