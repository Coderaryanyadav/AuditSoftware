import { create } from "zustand";

interface AuthState {
  email: string | null;
  role: string | null;
  sessionTier: string | null;
  expiresAtUtc: string | null;
  financialYear: string;
  setSession: (s: { email: string; role: string; sessionTier: string; expiresAtUtc: string }) => void;
  setFinancialYear: (fy: string) => void;
  clearSession: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  email: null,
  role: null,
  sessionTier: null,
  expiresAtUtc: null,
  financialYear: "FY 2026-27",
  setSession: (s) =>
    set({
      email: s.email,
      role: s.role,
      sessionTier: s.sessionTier,
      expiresAtUtc: s.expiresAtUtc,
    }),
  setFinancialYear: (fy) => {
    if (typeof window !== "undefined") {
      window.localStorage.setItem("sentinel_fy", fy);
    }
    set({ financialYear: fy });
  },
  clearSession: () => set({ email: null, role: null, sessionTier: null, expiresAtUtc: null }),
}));
