const API_BASE = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

type ErrorDetail = string | { msg?: string; loc?: unknown[] }[] | undefined;

function formatErrorDetail(detail: ErrorDetail, fallback: string): string {
  if (typeof detail === "string" && detail.trim()) return detail;
  if (Array.isArray(detail)) {
    const parts = detail
      .map((d) => (d && typeof d === "object" && typeof d.msg === "string" ? d.msg : ""))
      .filter(Boolean);
    if (parts.length) return parts.join("; ");
  }
  return fallback;
}

export async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const isFormData = typeof FormData !== "undefined" && init.body instanceof FormData;
  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      ...(isFormData ? {} : { "Content-Type": "application/json" }),
      ...(init.headers ?? {}),
    },
  });
  if (!res.ok) {
    let detail: ErrorDetail = undefined;
    try {
      const data = (await res.json()) as { detail?: ErrorDetail };
      detail = data.detail;
    } catch {
      // ignore non-JSON error bodies
    }
    throw new Error(formatErrorDetail(detail, `HTTP ${res.status}`));
  }
  return (await res.json()) as T;
}

export function formatIst(isoUtc: string | null | undefined): string {
  if (!isoUtc) return "—";
  const d = new Date(isoUtc);
  if (Number.isNaN(d.getTime())) return isoUtc;
  return new Intl.DateTimeFormat("en-IN", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "short",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).format(d) + " IST";
}
