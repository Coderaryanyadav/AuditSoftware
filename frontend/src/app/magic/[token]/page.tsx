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
  const [msg, setMsg] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  // Scoped workspace state
  const [reason, setReason] = useState("");
  const [mapText, setMapText] = useState("");
  const [refinedMap, setRefinedMap] = useState<string | null>(null);
  const [refining, setRefining] = useState(false);
  const [evidenceFile, setEvidenceFile] = useState<File | null>(null);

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

  async function onRefineMap() {
    setError(null); setMsg(null); setRefining(true);
    try {
      const res = await apiFetch<{ refined_map?: string }>(`/api/v1/auth/magic/${encodeURIComponent(token)}/refine-map`, {
        method: "POST",
        body: JSON.stringify({ draft_comment: mapText }),
      });
      setRefinedMap(res.refined_map ?? mapText);
      setMsg("AI refined your Management Action Plan draft.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "AI service not configured.");
    } finally {
      setRefining(false);
    }
  }

  async function onSubmitEvidence(e: React.FormEvent) {
    e.preventDefault();
    if (!evidenceFile) return;
    setError(null); setMsg(null); setBusy(true);
    try {
      const apiBase = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
      const fd = new FormData();
      fd.append("file", evidenceFile);
      const res = await fetch(`${apiBase}/api/v1/auth/magic/${encodeURIComponent(token)}/evidence`, {
        method: "POST",
        credentials: "include",
        body: fd,
      });
      if (!res.ok) {
        const body = await res.json().catch(() => ({} as { detail?: string }));
        throw new Error(body.detail || `Upload failed (HTTP ${res.status})`);
      }
      const data = (await res.json()) as { safe_filename: string; sha256: string };
      setEvidenceFile(null);
      setMsg(`Uploaded & SHA-256 verified: ${data.safe_filename} (${data.sha256.slice(0, 12)}…)`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Evidence upload failed.");
    } finally {
      setBusy(false);
    }
  }

  async function onOwnershipDecision(decision: "ACCEPTED" | "DENIED") {
    if (decision === "DENIED" && !reason.trim()) {
      setError("Mandatory reason required when denying ownership.");
      return;
    }
    setError(null); setMsg(null); setBusy(true);
    try {
      await apiFetch(`/api/v1/auth/magic/${encodeURIComponent(token)}/ownership`, {
        method: "POST",
        body: JSON.stringify({ decision, reason: reason.trim() || undefined }),
      });
      setMsg(`Ownership ${decision.toLowerCase()} and logged in audit trail.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not record ownership decision.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-[#F8FAFC] p-4">
      <div className="w-full max-w-lg rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
        <div className="mb-4 border-b border-slate-200 pb-3">
          <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
            Auditee Scoped Access
          </div>
          <h1 className="text-base font-semibold text-slate-900">
            {verifiedId ? "Scoped Auditee Workspace" : "Verify Identity to Access Audit Item"}
          </h1>
        </div>

        {error && (
          <div role="alert" className="mb-3 rounded-lg border border-red-200 bg-red-50 px-3 py-2 text-xs text-red-800">
            {error}
          </div>
        )}
        {msg && (
          <div role="status" className="mb-3 rounded-lg border border-emerald-200 bg-emerald-50 px-3 py-2 text-xs text-emerald-800">
            {msg}
          </div>
        )}

        {verifiedId && landing ? (
          <div className="space-y-4 text-xs text-slate-700">
            <div className="flex items-center justify-between rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-2">
              <span className="font-medium text-emerald-900">Scoped Session ({landing.target_module})</span>
              <IdBadge id={verifiedId} />
            </div>

            {landing.target_module === "IND" && (
              <form onSubmit={onSubmitEvidence} className="space-y-3 rounded-lg border border-slate-200 p-4">
                <label htmlFor="ind-evidence-file" className="block text-xs font-semibold text-slate-900">Upload Requested Evidence (SHA-256 Verified)</label>
                <input
                  id="ind-evidence-file"
                  type="file"
                  accept=".pdf,.docx,.xlsx,.csv,.png,.jpg,.jpeg"
                  onChange={(e) => setEvidenceFile(e.target.files?.[0] ?? null)}
                  className="block w-full text-xs text-slate-600 file:mr-3 file:rounded file:border-0 file:bg-slate-900 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-white"
                />
                <button type="submit" disabled={!evidenceFile || busy} className="h-9 w-full rounded-lg bg-slate-900 text-xs font-semibold text-white hover:bg-slate-800 disabled:opacity-50">
                  {busy ? "Uploading…" : "Submit Evidence"}
                </button>
              </form>
            )}

            {landing.target_module === "OBS" && (
              <div className="space-y-3 rounded-lg border border-slate-200 p-4">
                <label htmlFor="obs-denial-reason" className="block text-xs font-semibold text-slate-900">Observation Ownership Confirmation</label>
                <textarea
                  id="obs-denial-reason"
                  rows={2}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  placeholder="Reason (mandatory only if denying ownership)"
                  className="w-full rounded-lg border border-slate-300 p-2 text-xs"
                />
                <div className="flex gap-2">
                  <button type="button" disabled={busy} onClick={() => onOwnershipDecision("ACCEPTED")} className="h-9 flex-1 rounded-lg bg-emerald-700 text-xs font-semibold text-white hover:bg-emerald-800 disabled:opacity-50">
                    Accept Ownership
                  </button>
                  <button type="button" disabled={busy} onClick={() => onOwnershipDecision("DENIED")} className="h-9 flex-1 rounded-lg border border-rose-300 bg-rose-50 text-xs font-semibold text-rose-800 hover:bg-rose-100 disabled:opacity-50">
                    Deny Ownership
                  </button>
                </div>
              </div>
            )}

            {landing.target_module === "ACT" && (
              <div className="space-y-3 rounded-lg border border-slate-200 p-4">
                <label htmlFor="act-map-draft" className="block text-xs font-semibold text-slate-900">Management Action Plan (MAP) &amp; Closure Evidence</label>
                <textarea
                  id="act-map-draft"
                  rows={3}
                  value={mapText}
                  onChange={(e) => setMapText(e.target.value)}
                  placeholder="Enter remediation details or management comments..."
                  className="w-full rounded-lg border border-slate-300 p-2 text-xs"
                />
                <button type="button" onClick={onRefineMap} disabled={refining || !mapText.trim()} className="h-8 rounded-lg border border-slate-300 bg-white px-3 text-xs font-medium text-slate-800 hover:bg-slate-50 disabled:opacity-50">
                  {refining ? "Refining…" : "Refine with AI"}
                </button>
                {refinedMap && (
                  <div className="rounded border border-slate-200 bg-slate-50 p-2.5 text-[11px] text-slate-700">{refinedMap}</div>
                )}
              </div>
            )}

            <p className="text-[11px] text-slate-500">
              Access is strictly restricted to <span className="font-mono font-semibold">{verifiedId}</span>. All other internal audit routes return <span className="font-mono">403 Forbidden</span>.
            </p>
          </div>
        ) : landing ? (
          <div className="space-y-4">
            <div className="flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
              <span className="text-slate-600">Target Record ({landing.target_module})</span>
              <IdBadge id={landing.target_record_id} />
            </div>
            {!otpSent ? (
              <button
                type="button"
                onClick={onSendOtp}
                disabled={busy}
                className="h-9 w-full rounded-lg bg-slate-900 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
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
                  className="h-9 w-full rounded-lg border border-slate-300 px-3 font-mono text-sm tracking-widest tabular-nums"
                />
                <button
                  type="submit"
                  disabled={busy}
                  className="h-9 w-full rounded-lg bg-slate-900 text-xs font-medium text-white hover:bg-slate-800 disabled:opacity-50"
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
