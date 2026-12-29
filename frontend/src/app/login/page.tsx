"use client";

import { useRouter } from "next/navigation";
import { useState } from "react";
import { apiFetch } from "@/lib/api";
import { getRoleHome } from "@/lib/rbac";

export default function LoginPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [otp, setOtp] = useState("");
  const [step, setStep] = useState<"email" | "otp">("email");
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  async function requestOtp(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setMessage(null);
    setBusy(true);
    try {
      const res = await apiFetch<{ expires_at_ist: string }>("/api/v1/auth/request-otp", {
        method: "POST",
        body: JSON.stringify({ email }),
      });
      setStep("otp");
      setMessage(`6-digit OTP sent via SMTP. Expires at ${res.expires_at_ist}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP request failed.");
    } finally {
      setBusy(false);
    }
  }

  async function verifyOtp(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const res = await apiFetch<{ role?: string }>("/api/v1/auth/verify-otp", {
        method: "POST",
        body: JSON.stringify({ email, otp }),
      });
      router.push(getRoleHome(res.role));
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid OTP.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen bg-[#F5F7FA]">
      <div className="hidden w-1/2 flex-col justify-between bg-[#0F1E33] p-12 text-white lg:flex">
        <div className="flex items-center gap-3">
          <div className="flex h-10 w-10 items-center justify-center rounded-xl border border-sky-400/40 bg-sky-500/15 text-sky-300">
            <svg className="h-5 w-5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            </svg>
          </div>
          <div>
            <div className="text-sm font-bold tracking-wider">PRAMAAN</div>
            <div className="text-[11px] font-semibold tracking-widest text-slate-400">SFB RBIA PLATFORM</div>
          </div>
        </div>

        <div className="max-w-md space-y-4">
          <h1 className="text-2xl font-semibold leading-snug tracking-tight">
            Institutional Risk-Based Internal Audit &amp; Governance
          </h1>
          <p className="text-sm text-slate-300">
            Compliant with RBI (Small Finance Banks – Internal Audit Function) Directions, 2026. Zero passwords stored, immutable WORM audit trail, and strict functional Chinese Wall enforcement.
          </p>
          <div className="grid grid-cols-2 gap-3 pt-2 text-xs">
            <div className="rounded-xl border border-white/10 bg-white/5 p-3">
              <div className="font-mono text-[11px] font-semibold text-sky-300">CHAR(18) IDs</div>
              <div className="mt-1 text-slate-300">19 annual sequences</div>
            </div>
            <div className="rounded-xl border border-white/10 bg-white/5 p-3">
              <div className="font-mono text-[11px] font-semibold text-emerald-300">H / M / L Only</div>
              <div className="mt-1 text-slate-300">Strict 3-level scale</div>
            </div>
          </div>
        </div>

        <div className="font-mono text-[11px] text-slate-400">
          PRAMAAN · Passwordless SFB RBIA Platform
        </div>
      </div>

      <div className="flex flex-1 items-center justify-center p-6">
        <div className="w-full max-w-md rounded-2xl border border-[#E5E9F0] bg-white p-8 shadow-sm">
          <div className="mb-6">
            <div className="text-[11px] font-semibold uppercase tracking-wider text-sky-700">
              Passwordless Portal Access
            </div>
            <h2 className="mt-1 text-xl font-semibold text-[#0F172A]">Sign in to PRAMAAN</h2>
            <p className="mt-1 text-xs text-slate-500">Enter your whitelisted bank email to receive a 6-digit OTP.</p>
          </div>

          {error && (
            <div className="mb-4 rounded-lg border border-red-200 bg-red-50 px-3.5 py-2.5 text-xs text-red-800">
              {error}
            </div>
          )}
          {message && (
            <div className="mb-4 rounded-lg border border-emerald-200 bg-emerald-50 px-3.5 py-2.5 text-xs text-emerald-800">
              {message}
            </div>
          )}

          {step === "email" ? (
            <form onSubmit={requestOtp} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-700">Whitelisted Bank Email</label>
                <input
                  type="email"
                  required
                  maxLength={320}
                  autoComplete="email"
                  value={email}
                  onChange={(e) => setEmail(e.target.value)}
                  placeholder="hia@yourbank.com"
                  className="mt-1.5 h-10 w-full rounded-lg border border-slate-300 px-3.5 text-sm focus:border-[#0F172A] focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="h-10 w-full rounded-lg bg-[#0F1E33] text-sm font-medium text-white hover:bg-[#1E324B] disabled:opacity-50"
              >
                {busy ? "Sending OTP…" : "Request 6-Digit OTP"}
              </button>
            </form>
          ) : (
            <form onSubmit={verifyOtp} className="space-y-4">
              <div>
                <label className="block text-xs font-medium text-slate-700">6-Digit Verification Code</label>
                <input
                  type="text"
                  inputMode="numeric"
                  autoComplete="one-time-code"
                  pattern="\d{6}"
                  maxLength={6}
                  required
                  value={otp}
                  onChange={(e) => setOtp(e.target.value.replace(/\D/g, "").slice(0, 6))}
                  placeholder="000000"
                  className="mt-1.5 h-11 w-full rounded-lg border border-slate-300 px-3.5 text-center font-mono text-lg tracking-[0.4em] tabular-nums focus:border-[#0F172A] focus:outline-none"
                />
              </div>
              <button
                type="submit"
                disabled={busy}
                className="h-10 w-full rounded-lg bg-[#0F1E33] text-sm font-medium text-white hover:bg-[#1E324B] disabled:opacity-50"
              >
                {busy ? "Verifying…" : "Verify & Enter Portal"}
              </button>
              <button
                type="button"
                onClick={() => { setStep("email"); setOtp(""); setError(null); setMessage(null); }}
                className="w-full text-xs font-medium text-slate-600 hover:text-slate-900 hover:underline"
              >
                Change email address
              </button>
            </form>
          )}
        </div>
      </div>
    </div>
  );
}

