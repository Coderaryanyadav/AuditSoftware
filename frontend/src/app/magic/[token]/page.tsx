"use client";

import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { apiFetch } from "@/lib/api";
import { IdBadge } from "@/components/IdBadge";

interface LandingData {
  valid: boolean;
  target_module: string;
  target_record_id: string;
  message: string;
}

export default function MagicLinkPage() {
  const params = useParams<{ token: string }>();
  const token = params.token;
  const [landing, setLanding] = useState<LandingData | null>(null);
  const [otpSent, setOtpSent] = useState(false);
  const [otp, setOtp] = useState("");
  const [verifiedId, setVerifiedId] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Neutral GET only — never consumes token or issues a session (Email-Bot Immunity)
  useEffect(() => {
    apiFetch<LandingData>(`/api/v1/auth/magic/${encodeURIComponent(token)}`)
      .then(setLanding)
      .catch((err) => setError(err instanceof Error ? err.message : "Magic link invalid or expired."));
  }, [token]);

  async function onSendOtp() {
    setError(null);
    setBusy(true);
    try {
      await apiFetch(`/api/v1/auth/magic/${encodeURIComponent(token)}/request-otp`, { method: "POST" });
      setOtpSent(true);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not dispatch OTP.");
    } finally {
      setBusy(false);
    }
  }

  async function onVerify(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setBusy(true);
    try {
      const res = await apiFetch<{ target_record_id: string }>(
        `/api/v1/auth/magic/${encodeURIComponent(token)}/verify-otp`,
        {
          method: "POST",
          body: JSON.stringify({ otp }),
        }
      );
      setVerifiedId(res.target_record_id);
    } catch (err) {
      setError(err instanceof Error ? err.message : "OTP verification failed.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] p-4">
      <div className="w-full max-w-md rounded border border-slate-200 bg-white p-6">
        <div className="mb-4 border-b border-slate-200 pb-3">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Auditee Scoped Access
          </div>
          <h1 className="text-base font-semibold text-slate-900">
            Verify Identity to Access Audit Item
          </h1>
        </div>

        {error && (
          <div className="mb-3 rounded border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {error}
          </div>
        )}

        {verifiedId ? (
          <div className="space-y-2 text-xs text-slate-700">
            <p className="font-medium text-emerald-800">Identity verified. Scoped session issued strictly for:</p>
            <IdBadge id={verifiedId} />
          </div>
        ) : landing ? (
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
              <span className="text-slate-600">Target Record ({landing.target_module})</span>
              <IdBadge id={landing.target_record_id} />
            </div>
            {!otpSent ? (
              <button
                type="button"
                onClick={onSendOtp}
                disabled={busy}
                className="h-9 w-full rounded bg-slate-900 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
              >
                {busy ? "Sending OTP…" : "Send 6-Digit OTP"}
              </button>
            ) : (
              <form onSubmit={onVerify} className="space-y-3">
                <input
                  type="text"
                  inputMode="numeric"
                  pattern="\d{6}"
                  maxLength={6}
                  required
                  value={otp}
                  onChange={(e) => setOtp(e.target.value)}
                  placeholder="Enter 6-digit OTP"
                  className="h-9 w-full rounded border border-slate-300 px-3 font-mono text-sm tracking-widest tabular-nums"
                />
                <button
                  type="submit"
                  disabled={busy}
                  className="h-9 w-full rounded bg-slate-900 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
                >
                  {busy ? "Verifying…" : "Verify & Open Record"}
                </button>
              </form>
            )}
          </div>
        ) : !error ? (
          <p className="text-xs text-slate-500">Validating scoped link…</p>
        ) : null}
      </div>
    </div>
  );
}
