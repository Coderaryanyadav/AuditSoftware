"use client";

import { useEffect, useState } from "react";
import { AppShell } from "@/components/AppShell";
import { PageHeader } from "@/components/ui/PageHeader";
import { apiFetch } from "@/lib/api";

interface PolicyConfig {
  version: number;
  policy_configured: boolean;
  bank_name: string;
  primary_domain: string;
  financial_year_start_month: number;
  currency_symbol: string;
  low_max: string;
  medium_max: string;
  high_max: string;
  freq_eh_vh_h_months: number;
  freq_medium_months: number;
  freq_low_months: number;
  regulatory_ceiling_months: number;
  fin_low_max_inr: string;
  fin_med_max_inr: string;
  rbi_fmr_threshold_inr: string;
  customer_high_threshold: number;
  deduct_high_obs: string;
  deduct_med_obs: string;
  deduct_low_obs: string;
  deduct_repeat_obs: string;
  deduct_chk_fail_per_pct: string;
  high_obs_anti_dilution_cap: string;
  extension_abuse_threshold: number;
  staff_tenure_min_years: number;
  otp_ttl_minutes: number;
  otp_max_attempts: number;
  session_timeout_minutes: number;
  magic_link_expiry_days: number;
  acb_resolution_note: string | null;
}

const RBI_DEFAULTS: PolicyConfig = {
  version: 0,
  policy_configured: false,
  bank_name: "Small Finance Bank",
  primary_domain: "yourbank.com",
  financial_year_start_month: 4,
  currency_symbol: "₹",
  low_max: "1.66",
  medium_max: "2.33",
  high_max: "3.00",
  freq_eh_vh_h_months: 12,
  freq_medium_months: 24,
  freq_low_months: 36,
  regulatory_ceiling_months: 36,
  fin_low_max_inr: "1000000.00",
  fin_med_max_inr: "10000000.00",
  rbi_fmr_threshold_inr: "100000.00",
  customer_high_threshold: 100,
  deduct_high_obs: "15.00",
  deduct_med_obs: "5.00",
  deduct_low_obs: "1.00",
  deduct_repeat_obs: "5.00",
  deduct_chk_fail_per_pct: "0.50",
  high_obs_anti_dilution_cap: "69.99",
  extension_abuse_threshold: 2,
  staff_tenure_min_years: 3,
  otp_ttl_minutes: 5,
  otp_max_attempts: 3,
  session_timeout_minutes: 30,
  magic_link_expiry_days: 7,
  acb_resolution_note: "",
};

const STEPS = [
  "1. Bank Profile & Security",
  "2. Frequency & Cutoffs",
  "3. Materiality & 100-Pt Rating",
  "4. Governance Thresholds",
];

export default function BankPoliciesPage() {
  const [cfg, setCfg] = useState<PolicyConfig>(RBI_DEFAULTS);
  const [loading, setLoading] = useState(true);
  const [step, setStep] = useState(0);
  const [msg, setMsg] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [saving, setSaving] = useState(false);

  useEffect(() => {
    setLoading(true);
    apiFetch<PolicyConfig>("/api/v1/admin/policy-config")
      .then((data) => setCfg({ ...RBI_DEFAULTS, ...data }))
      .catch((err) => setError(err instanceof Error ? err.message : "Failed to load policy config."))
      .finally(() => setLoading(false));
  }, []);

  function parseIntSafe(raw: string, fallback: number): number {
    const parsed = Number.parseInt(raw, 10);
    return Number.isFinite(parsed) ? parsed : fallback;
  }

  function validatePolicy(c: PolicyConfig): string | null {
    const low = Number(c.low_max);
    const med = Number(c.medium_max);
    const high = Number(c.high_max);
    if (![low, med, high].every(Number.isFinite)) {
      return "Scoring cutoffs (low_max, medium_max, high_max) must be valid finite numbers.";
    }
    if (!(low >= 1.0 && low < med && med < high && high <= 3.0)) {
      return "Scoring cutoffs must satisfy 1.00 ≤ Low Max < Medium Max < High Max ≤ 3.00.";
    }
    if (c.freq_eh_vh_h_months < 1 || c.freq_medium_months < 1 || c.freq_low_months < 1) {
      return "Audit frequency cycles must be at least 1 month.";
    }
    if (c.freq_eh_vh_h_months > 36 || c.freq_medium_months > 36 || c.freq_low_months > 36) {
      return "Audit frequency cycles cannot exceed the 36-month regulatory ceiling.";
    }
    const decimals = [
      c.deduct_high_obs,
      c.deduct_med_obs,
      c.deduct_low_obs,
      c.deduct_repeat_obs,
      c.rbi_fmr_threshold_inr,
      c.high_obs_anti_dilution_cap,
    ];
    if (decimals.some((v) => !Number.isFinite(Number(v)) || Number(v) < 0)) {
      return "All deduction and threshold values must be valid non-negative numbers.";
    }
    return null;
  }

  async function save(e?: React.FormEvent) {
    e?.preventDefault();
    setError(null); setMsg(null);
    const validationErr = validatePolicy(cfg);
    if (validationErr) {
      setError(validationErr);
      return;
    }
    setSaving(true);
    try {
      const res = await apiFetch<{ version: number }>("/api/v1/admin/policy-config", {
        method: "PUT",
        body: JSON.stringify(cfg),
      });
      setCfg((c) => ({ ...c, version: res.version, policy_configured: true }));
      setMsg(`Saved Bank Policy Config v${res.version} and logged in WORM audit trail.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to save policy config.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <AppShell>
      <PageHeader
        title="Bank Policy Engine & Guided Setup"
        code={`POLICY-v${cfg.version}`}
        subtitle="Configure every RBI scoring cutoff, frequency cycle, materiality tier, 100-pt deduction & security TTL from PostgreSQL."
        actions={
          <button
            type="button"
            onClick={() => setCfg((c) => ({ ...RBI_DEFAULTS, version: c.version }))}
            className="h-8 rounded-lg border border-[#E2E8F0] bg-white px-3 text-xs font-semibold text-slate-700 hover:bg-slate-50"
          >
            Use RBI SFB Defaults
          </button>
        }
      />

      {error && <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-[#FEF2F2] px-4 py-2 text-xs text-[#991B1B]">{error}</div>}
      {msg && <div role="status" className="mb-3 rounded-lg border border-teal-200 bg-[#F0FDFA] px-4 py-2 text-xs text-[#115E59]">{msg}</div>}

      <div className="mb-4 flex flex-wrap gap-1.5">
        {STEPS.map((label, i) => (
          <button
            key={label}
            type="button"
            onClick={() => setStep(i)}
            className={`rounded-lg border px-3 py-1.5 text-xs font-semibold ${
              step === i ? "border-[#0F2942] bg-[#0F2942] text-white" : "border-[#E2E8F0] bg-white text-slate-600 hover:bg-slate-50"
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {loading ? (
        <div className="rounded-xl border border-[#E2E8F0] bg-white p-8 text-center text-xs text-slate-500 shadow-sm">
          Loading active bank policy configuration…
        </div>
      ) : (
      <form onSubmit={save} className="space-y-4 rounded-xl border border-[#E2E8F0] bg-white p-5 shadow-sm">
        {step === 0 && (
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-xs font-medium text-slate-700">Bank Name<input value={cfg.bank_name} onChange={(e) => setCfg({ ...cfg, bank_name: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Primary Domain<input value={cfg.primary_domain} onChange={(e) => setCfg({ ...cfg, primary_domain: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">OTP Expiry (mins)<input type="number" min={1} max={15} value={cfg.otp_ttl_minutes} onChange={(e) => setCfg({ ...cfg, otp_ttl_minutes: parseIntSafe(e.target.value, cfg.otp_ttl_minutes) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Session Timeout (mins)<input type="number" min={5} max={120} value={cfg.session_timeout_minutes} onChange={(e) => setCfg({ ...cfg, session_timeout_minutes: parseIntSafe(e.target.value, cfg.session_timeout_minutes) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Magic Link Expiry (days)<input type="number" min={1} max={30} value={cfg.magic_link_expiry_days} onChange={(e) => setCfg({ ...cfg, magic_link_expiry_days: parseIntSafe(e.target.value, cfg.magic_link_expiry_days) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">OTP Max Attempts<input type="number" min={1} max={5} value={cfg.otp_max_attempts} onChange={(e) => setCfg({ ...cfg, otp_max_attempts: parseIntSafe(e.target.value, cfg.otp_max_attempts) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
          </div>
        )}

        {step === 1 && (
          <div className="grid gap-3 sm:grid-cols-3">
            <label className="text-xs font-medium text-slate-700">H / VH / EH Cycle (Months)<input type="number" min={1} max={36} value={cfg.freq_eh_vh_h_months} onChange={(e) => setCfg({ ...cfg, freq_eh_vh_h_months: parseIntSafe(e.target.value, cfg.freq_eh_vh_h_months) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Medium Cycle (Months)<input type="number" min={1} max={36} value={cfg.freq_medium_months} onChange={(e) => setCfg({ ...cfg, freq_medium_months: parseIntSafe(e.target.value, cfg.freq_medium_months) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Low Cycle (Months)<input type="number" min={1} max={36} value={cfg.freq_low_months} onChange={(e) => setCfg({ ...cfg, freq_low_months: parseIntSafe(e.target.value, cfg.freq_low_months) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Low Cutoff Max (Decimal)<input value={cfg.low_max} onChange={(e) => setCfg({ ...cfg, low_max: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Medium Cutoff Max (Decimal)<input value={cfg.medium_max} onChange={(e) => setCfg({ ...cfg, medium_max: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">High Cutoff Max (Decimal)<input value={cfg.high_max} onChange={(e) => setCfg({ ...cfg, high_max: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
          </div>
        )}

        {step === 2 && (
          <div className="grid gap-3 sm:grid-cols-3">
            <label className="text-xs font-medium text-slate-700">High OBS Deduction<input value={cfg.deduct_high_obs} onChange={(e) => setCfg({ ...cfg, deduct_high_obs: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Medium OBS Deduction<input value={cfg.deduct_med_obs} onChange={(e) => setCfg({ ...cfg, deduct_med_obs: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Low OBS Deduction<input value={cfg.deduct_low_obs} onChange={(e) => setCfg({ ...cfg, deduct_low_obs: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Repeat OBS Deduction<input value={cfg.deduct_repeat_obs} onChange={(e) => setCfg({ ...cfg, deduct_repeat_obs: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">RBI FMR Threshold (₹)<input value={cfg.rbi_fmr_threshold_inr} onChange={(e) => setCfg({ ...cfg, rbi_fmr_threshold_inr: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">High OBS Anti-Dilution Cap<input value={cfg.high_obs_anti_dilution_cap} onChange={(e) => setCfg({ ...cfg, high_obs_anti_dilution_cap: e.target.value })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
          </div>
        )}

        {step === 3 && (
          <div className="grid gap-3 sm:grid-cols-2">
            <label className="text-xs font-medium text-slate-700">Extension Abuse Watchlist Threshold (×)<input type="number" min={1} value={cfg.extension_abuse_threshold} onChange={(e) => setCfg({ ...cfg, extension_abuse_threshold: parseIntSafe(e.target.value, cfg.extension_abuse_threshold) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700">Min Staff Tenure (Years, Para 51J)<input type="number" min={1} value={cfg.staff_tenure_min_years} onChange={(e) => setCfg({ ...cfg, staff_tenure_min_years: parseIntSafe(e.target.value, cfg.staff_tenure_min_years) })} className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-xs" /></label>
            <label className="text-xs font-medium text-slate-700 sm:col-span-2">ACB Resolution Note<input value={cfg.acb_resolution_note ?? ""} onChange={(e) => setCfg({ ...cfg, acb_resolution_note: e.target.value })} placeholder="Optional ACB resolution reference for policy change" className="mt-1 h-9 w-full rounded-lg border border-slate-300 px-3 text-xs" /></label>
          </div>
        )}

        <div className="flex flex-wrap items-center justify-between gap-2 border-t border-slate-100 pt-3">
          <button type="button" disabled={step === 0} onClick={() => setStep((s) => Math.max(0, s - 1))} className="h-9 rounded-lg border border-[#E2E8F0] bg-white px-4 text-xs font-semibold text-slate-700 disabled:opacity-40">
            ← Back
          </button>
          <div className="flex gap-2">
            {step < STEPS.length - 1 ? (
              <button type="button" onClick={() => setStep((s) => Math.min(STEPS.length - 1, s + 1))} className="h-9 rounded-lg bg-[#0F2942] px-4 text-xs font-semibold text-white hover:bg-[#1E324B]">
                Next →
              </button>
            ) : (
              <button type="submit" disabled={saving} className="h-9 rounded-lg bg-[#0F2942] px-5 text-xs font-semibold text-white hover:bg-[#1E324B] disabled:opacity-50">
                {saving ? "Saving…" : "Save Policy Config"}
              </button>
            )}
          </div>
        </div>
      </form>
      )}
    </AppShell>
  );
}
