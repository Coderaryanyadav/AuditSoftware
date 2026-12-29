"use client";

import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { apiFetch } from "@/lib/api";
import { useAuthStore } from "@/store/authStore";

import {
  type AppRole,
  canAccessPath,
  defaultCollapsedSidebar,
  getRoleHome,
  isReadOnlyRole,
  isRoleAllowed,
  ROLE_MODE_LABEL,
  normalizeRole,
} from "@/lib/rbac";

interface NavItem {
  href: string;
  label: string;
  group: "OVERVIEW" | "RBIA ENGINE" | "AUDIT LIFECYCLE" | "SYSTEM";
  matchPrefixes: string[];
  icon: string;
  allowedRoles: readonly AppRole[];
}

interface SearchHit {
  module: string;
  display_id: string;
  label: string;
}

const MODULE_ROUTES: Record<string, string> = {
  ENT: "/entities",
  MTH: "/methodology",
  ERA: "/risk-assessment",
  PLN: "/planning",
  AUD: "/audits",
  OBS: "/findings",
  STD: "/crosswalk",
  ING: "/ingestion",
  CAU: "/universes",
  RSK: "/universes",
  CTR: "/universes",
  LOG: "/admin/logs",
  USR: "/admin/access",
};

// Role-scoped core navigation enforcing Chinese Wall & least-privilege UX
const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "Dashboard", group: "OVERVIEW", matchPrefixes: ["/"], icon: "M3 12l9-9 9 9M5 10v10a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V10", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/governance", label: "Board Report", group: "OVERVIEW", matchPrefixes: ["/governance"], icon: "M3 3v18h18M7 16v-4m4 4V8m4 8v-6", allowedRoles: ["HIA_CAE", "Audit_Manager", "ACB_Board_ReadOnly"] },
  { href: "/audit-plan?view=generator", label: "Generator", group: "RBIA ENGINE", matchPrefixes: ["/audit-plan?view=generator"], icon: "M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48l2.83-2.83", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/risk-assessment/universe", label: "Audit Universe", group: "RBIA ENGINE", matchPrefixes: ["/risk-assessment/universe", "/universe-methodology"], icon: "M3 5h18M3 10h18M3 15h18M3 20h18M9 5v15M15 5v15", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/audit-plan", label: "Audit Plan", group: "RBIA ENGINE", matchPrefixes: ["/audit-plan", "/universe-plan"], icon: "M4 5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5zm6 0a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-4a1 1 0 0 1-1-1V5zm6 0a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-2a1 1 0 0 1-1-1V5z", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/audit-plan?view=ledger", label: "12-Year Ledger", group: "RBIA ENGINE", matchPrefixes: ["/audit-plan?view=ledger", "/period-ledger"], icon: "M4 6h16M4 12h16M4 18h16M8 6v12m8-12v12", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/entities", label: "Planning", group: "AUDIT LIFECYCLE", matchPrefixes: ["/planning", "/entities", "/methodology", "/risk-assessment"], icon: "M8 2v4m8-4v4M3 10h18M5 6h14a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/audits", label: "Audits", group: "AUDIT LIFECYCLE", matchPrefixes: ["/audits"], icon: "M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2M9 5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2M9 14l2 2 4-4", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
  { href: "/findings", label: "Findings", group: "AUDIT LIFECYCLE", matchPrefixes: ["/findings"], icon: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M16 13H8M16 17H8", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/universes", label: "Libraries", group: "AUDIT LIFECYCLE", matchPrefixes: ["/universes", "/crosswalk", "/ingestion"], icon: "M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
  { href: "/ai-assistant", label: "AI Assistant", group: "SYSTEM", matchPrefixes: ["/ai-assistant"], icon: "M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/intelligence", label: "Intelligence", group: "SYSTEM", matchPrefixes: ["/intelligence"], icon: "M12 2a4 4 0 0 1 4 4v1h1a3 3 0 0 1 0 6h-1v2a4 4 0 0 1-8 0v-2H7a3 3 0 0 1 0-6h1V6a4 4 0 0 1 4-4z", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
  { href: "/admin/users", label: "Admin", group: "SYSTEM", matchPrefixes: ["/admin"], icon: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z", allowedRoles: ["HIA_CAE", "Sys_Admin"] },
];

const SECTION_TABS: { prefixes: string[]; tabs: { href: string; label: string; allowedRoles?: readonly AppRole[] }[] }[] = [
  {
    prefixes: ["/planning", "/entities", "/methodology", "/risk-assessment"],
    tabs: [
      { href: "/entities", label: "1. Entities", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
      { href: "/methodology", label: "2. Methodology", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
      { href: "/risk-assessment", label: "3. Risk Assessment", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
      { href: "/planning", label: "4. Matrix & Plan", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
    ],
  },
  {
    prefixes: ["/universes", "/crosswalk", "/ingestion"],
    tabs: [
      { href: "/universes", label: "Library", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
      // { href: "/crosswalk", label: "Regulations" }, // Hidden per request
      { href: "/ingestion", label: "Upload Circulars", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
    ],
  },
  {
    prefixes: ["/admin"],
    tabs: [
      { href: "/admin/users", label: "Users & Domains", allowedRoles: ["HIA_CAE", "Sys_Admin"] },
      { href: "/admin/policies", label: "Bank Policies", allowedRoles: ["HIA_CAE"] },
      { href: "/admin/custom-fields", label: "Custom Fields", allowedRoles: ["HIA_CAE"] },
      { href: "/admin/logs", label: "Audit Trail", allowedRoles: ["HIA_CAE"] },
    ],
  },
];

const QUICK_CREATE_LINKS: { href: string; label: string; desc: string; allowedRoles: readonly AppRole[] }[] = [
  { href: "/entities", label: "New Entity", desc: "Branch, IT system, or BC", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
  { href: "/audits", label: "New Audit", desc: "Launch an engagement", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
  { href: "/findings", label: "New Finding", desc: "View or export reports", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
  { href: "/ingestion", label: "Upload Circular", desc: "PDF or DOCX regulation", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
];

const PAGE_TITLES: Record<string, string> = {
  "/": "Dashboard",
  "/governance": "Board Report",
  "/entities": "Planning · Entities",
  "/methodology": "Planning · Methodology",
  "/risk-assessment": "Planning · Risk Assessment",
  "/risk-assessment/universe": "Audit Universe",
  "/universe-methodology": "Thresholds & Rules",
  "/universe-plan": "Annual Audit Plan",
  "/period-ledger": "12-Yr Period Ledger",
  "/planning": "Planning · Matrix & Plan",
  "/universes": "Libraries · Library",
  "/crosswalk": "Libraries · Regulations",
  "/ingestion": "Libraries · Upload Circulars",
  "/audits": "Audits",
  "/findings": "Findings & Reports",
  "/ai-assistant": "AI Assistant",
  "/intelligence": "Enterprise Intelligence",
  "/admin/users": "Admin · Users & Domains",
  "/admin/access": "Admin · Users & Domains",
  "/admin/custom-fields": "Admin · Custom Fields",
  "/admin/logs": "Admin · Audit Trail",
};

export function AppShell({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const router = useRouter();
  const searchInputRef = useRef<HTMLInputElement>(null);
  const searchWrapRef = useRef<HTMLDivElement>(null);
  const createWrapRef = useRef<HTMLDivElement>(null);

  const { email, role, expiresAtUtc, financialYear, setSession, setFinancialYear, clearSession } = useAuthStore();
  const [authChecked, setAuthChecked] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const [mobileOpen, setMobileOpen] = useState(false);
  const [remaining, setRemaining] = useState<string>("30:00");
  const [searchQ, setSearchQ] = useState("");
  const [searchHits, setSearchHits] = useState<SearchHit[]>([]);
  const [searchOpen, setSearchOpen] = useState(false);
  const [createOpen, setCreateOpen] = useState(false);
  const [alertsOpen, setAlertsOpen] = useState(false);
  const [alerts, setAlerts] = useState<{ type: string; severity: string; title: string; detail: string; href: string }[]>([]);
  const [searching, setSearching] = useState(false);

  useEffect(() => {
    const savedCol = window.localStorage.getItem("pramaan_sidebar_collapsed");
    if (savedCol === "1") setCollapsed(true);
    const savedFy = window.localStorage.getItem("pramaan_fy");
    if (savedFy) setFinancialYear(savedFy);
  }, [setFinancialYear]);

  const toggleCollapsed = useCallback(() => {
    setCollapsed((prev) => {
      const next = !prev;
      window.localStorage.setItem("pramaan_sidebar_collapsed", next ? "1" : "0");
      return next;
    });
  }, []);

  useEffect(() => {
    let active = true;
    apiFetch<{ email: string; role: string; session_tier: string; expires_at_utc: string }>("/api/v1/auth/me")
      .then((me) => {
        if (!active) return;
        setSession({
          email: me.email,
          role: me.role,
          sessionTier: me.session_tier,
          expiresAtUtc: me.expires_at_utc,
        });
        setAuthChecked(true);
        // Role-specific default sidebar state (Auditors get wider fieldwork tables)
        if (window.localStorage.getItem("pramaan_sidebar_collapsed") === null && defaultCollapsedSidebar(me.role)) {
          setCollapsed(true);
        }
        // Redirect if user lands on a route outside their role workspace
        if (!canAccessPath(me.role, pathname)) {
          router.replace(getRoleHome(me.role));
          return;
        }
        // Only audit-function roles query audit SLA alerts (respects Chinese Wall)
        if (me.role !== "Sys_Admin") {
          apiFetch<{ alerts: { type: string; severity: string; title: string; detail: string; href: string }[] }>("/api/v1/enterprise/alerts")
            .then((res) => { if (active) setAlerts(res.alerts || []); })
            .catch(() => {});
        }
      })
      .catch(() => {
        if (!active) return;
        clearSession();
        router.replace("/login");
      });
    return () => {
      active = false;
    };
  }, [setSession, clearSession, router]);

  useEffect(() => {
    setMobileOpen(false);
    setSearchOpen(false);
    setCreateOpen(false);
  }, [pathname]);

  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
        e.preventDefault();
        searchInputRef.current?.focus();
        setSearchOpen(true);
      } else if (e.key === "Escape") {
        setSearchOpen(false);
        setCreateOpen(false);
        setMobileOpen(false);
      }
    };
    const onClickOutside = (e: MouseEvent) => {
      if (searchWrapRef.current && !searchWrapRef.current.contains(e.target as Node)) setSearchOpen(false);
      if (createWrapRef.current && !createWrapRef.current.contains(e.target as Node)) setCreateOpen(false);
    };
    window.addEventListener("keydown", onKeyDown);
    window.addEventListener("mousedown", onClickOutside);
    return () => {
      window.removeEventListener("keydown", onKeyDown);
      window.removeEventListener("mousedown", onClickOutside);
    };
  }, []);

  useEffect(() => {
    if (!expiresAtUtc) return;
    const timer = setInterval(() => {
      const ms = new Date(expiresAtUtc).getTime() - Date.now();
      if (ms <= 0) {
        clearInterval(timer);
        setRemaining("00:00");
        clearSession();
        router.replace("/login");
        return;
      }
      const mins = Math.floor(ms / 60000);
      const secs = Math.floor((ms % 60000) / 1000);
      setRemaining(`${String(mins).padStart(2, "0")}:${String(secs).padStart(2, "0")}`);
    }, 1000);
    return () => clearInterval(timer);
  }, [expiresAtUtc, clearSession, router]);

  async function onLogout() {
    try {
      await apiFetch("/api/v1/auth/logout", { method: "POST" });
    } finally {
      clearSession();
      router.replace("/login");
    }
  }

  async function onSearch(e: React.FormEvent) {
    e.preventDefault();
    const q = searchQ.trim();
    if (!q) {
      setSearchHits([]);
      return;
    }
    setSearching(true);
    setSearchOpen(true);
    try {
      const res = await apiFetch<{ results: SearchHit[] }>(`/api/v1/search?q=${encodeURIComponent(q)}`);
      setSearchHits(res.results);
    } catch {
      setSearchHits([]);
    } finally {
      setSearching(false);
    }
  }

  const visibleNavItems = NAV_ITEMS.filter((item) => isRoleAllowed(role, item.allowedRoles)).map((item) =>
    item.href === "/entities" && role === "ACB_Board_ReadOnly"
      ? { ...item, href: "/planning" }
      : item
  );
  const visibleQuickCreate = QUICK_CREATE_LINKS.filter((item) => isRoleAllowed(role, item.allowedRoles));
  const boardMode = isReadOnlyRole(role);
  const roleKey = normalizeRole(role);
  const roleModeLabel = roleKey ? ROLE_MODE_LABEL[roleKey] : null;

  const isNavActive = (item: NavItem) => {
    if (item.href === "/") return pathname === "/";
    if (item.href === "/entities" && pathname.startsWith("/risk-assessment/universe")) return false;
    return item.matchPrefixes.some((p) => pathname.startsWith(p));
  };

  const pageTitle = PAGE_TITLES[pathname] ?? "PRAMAAN";
  const isTtlWarning = remaining !== "30:00" && remaining < "05:00";

  const initials = (email ? email.split("@")[0].slice(0, 2) : "PR").toUpperCase();
  const navGroups: ("OVERVIEW" | "RBIA ENGINE" | "AUDIT LIFECYCLE" | "SYSTEM")[] = ["OVERVIEW", "RBIA ENGINE", "AUDIT LIFECYCLE", "SYSTEM"];

  const sidebarContent = (isCompact: boolean) => (
    <>
      {/* Brand Header with Custom Geometric PRAMAAN Mark */}
      <div className={`flex h-14 items-center border-b border-white/[0.08] ${isCompact ? "justify-center px-2" : "justify-between px-4"}`}>
        <Link href="/risk-assessment/universe" className="flex items-center gap-2.5 overflow-hidden group">
          <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-gradient-to-br from-sky-400 to-blue-600 shadow-sm ring-1 ring-white/20">
            <svg className="h-[18px] w-[18px] text-white" viewBox="0 0 24 24" fill="none">
              <path
                d="M12 2.5L4.5 5.8v5.9c0 4.8 3.2 8.9 7.5 10.3 4.3-1.4 7.5-5.5 7.5-10.3V5.8L12 2.5z"
                fill="currentColor"
                fillOpacity="0.18"
                stroke="currentColor"
                strokeWidth="1.75"
                strokeLinejoin="round"
              />
              <path
                d="M8.7 12.1l2.2 2.2 4.6-4.7"
                stroke="currentColor"
                strokeWidth="2.1"
                strokeLinecap="round"
                strokeLinejoin="round"
              />
            </svg>
          </div>
          {!isCompact && (
            <div className="leading-none">
              <div className="text-[14px] font-bold tracking-[0.12em] text-white">PRAMAAN</div>
              <div className="mt-1 text-[9.5px] font-semibold tracking-[0.18em] text-slate-400">SFB RBIA SUITE</div>
            </div>
          )}
        </Link>
        {!isCompact && (
          <button
            type="button"
            onClick={toggleCollapsed}
            title="Collapse sidebar"
            aria-label="Collapse sidebar"
            className="hidden rounded-md p-1.5 text-slate-400 transition-colors hover:bg-white/10 hover:text-white lg:inline-flex"
          >
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M15 19l-7-7 7-7" />
            </svg>
          </button>
        )}
      </div>

      {isCompact && (
        <div className="flex justify-center border-b border-white/[0.06] py-1.5">
          <button
            type="button"
            onClick={toggleCollapsed}
            title="Expand sidebar"
            aria-label="Expand sidebar"
            className="hidden rounded-md p-1 text-slate-400 transition-colors hover:bg-white/10 hover:text-white lg:inline-flex"
          >
            <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 5l7 7-7 7" />
            </svg>
          </button>
        </div>
      )}

      {/* Grouped Institutional Navigation */}
      <nav className="flex-1 overflow-y-auto px-2.5 py-3">
        {navGroups.map((grp, gi) => {
          const items = visibleNavItems.filter((i) => i.group === grp);
          if (items.length === 0) return null;
          return (
            <div key={grp} className={gi > 0 ? "mt-4" : ""}>
              {!isCompact ? (
                <div className="mb-1.5 px-2.5 text-[11px] font-semibold tracking-[0.14em] text-slate-500">
                  {grp}
                </div>
              ) : (
                gi > 0 && <div className="mx-2 mb-2 border-t border-white/[0.08]" />
              )}
              <div className="space-y-0.5">
                {items.map((item) => {
                  const active = isNavActive(item);
                  return (
                    <Link
                      key={item.href}
                      href={item.href}
                      title={isCompact ? item.label : undefined}
                      className={`group relative flex items-center gap-2.5 rounded-md px-2.5 py-2 text-[13px] font-medium transition-colors ${
                        active
                          ? "bg-white/[0.1] text-white before:absolute before:left-0 before:top-1.5 before:bottom-1.5 before:w-[2.5px] before:rounded-r before:bg-sky-400"
                          : "text-slate-300/90 hover:bg-white/[0.06] hover:text-white"
                      } ${isCompact ? "justify-center px-2" : ""}`}
                    >
                      <svg
                        className={`h-4 w-4 shrink-0 transition-colors ${active ? "text-sky-400" : "text-slate-400 group-hover:text-slate-200"}`}
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                        strokeWidth={1.75}
                        strokeLinecap="round"
                        strokeLinejoin="round"
                      >
                        <path d={item.icon} />
                      </svg>
                      {!isCompact && <span className="truncate">{item.label}</span>}
                    </Link>
                  );
                })}
              </div>
            </div>
          );
        })}
      </nav>

      {/* Minimal User Profile Footer */}
      <div className="border-t border-white/[0.08] p-2.5">
        {isCompact ? (
          <button
            type="button"
            onClick={onLogout}
            title="Sign out"
            className="flex w-full items-center justify-center rounded-md py-2 text-slate-400 hover:bg-white/10 hover:text-white"
          >
            <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
              <path strokeLinecap="round" strokeLinejoin="round" d="M9 21H5a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h4M16 17l5-5-5-5M21 12H9" />
            </svg>
          </button>
        ) : (
          <div className="rounded-lg bg-white/[0.04] p-2.5 ring-1 ring-white/[0.07]">
            <div className="flex items-center gap-2.5">
              <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-full bg-gradient-to-br from-slate-600 to-slate-800 text-[11px] font-bold text-white ring-1 ring-white/15">
                {initials}
              </div>
              <div className="min-w-0 flex-1">
                <div className="truncate text-[12px] font-medium text-slate-100">{email ?? "—"}</div>
                <div className="mt-0.5 flex items-center gap-1.5">
                  <span className={`h-1.5 w-1.5 rounded-full ${isTtlWarning ? "bg-amber-400" : "bg-emerald-400"}`} />
                  <span className="font-mono text-[11px] font-medium text-sky-300/90">{role ?? "UNAUTH"}</span>
                </div>
              </div>
            </div>
            <div className="mt-2 flex items-center justify-between border-t border-white/[0.07] pt-2">
              <span className={`font-mono text-[10.5px] tabular-nums ${isTtlWarning ? "text-amber-300" : "text-slate-400"}`}>
                Session {remaining}
              </span>
              <button
                type="button"
                onClick={onLogout}
                className="inline-flex items-center gap-1 text-[11px] font-medium text-slate-300 transition-colors hover:text-white"
              >
                <svg className="h-3.5 w-3.5" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                  <path strokeLinecap="round" strokeLinejoin="round" d="M17 16l4-4m0 0l-4-4m4 4H7m6 4v1a2 2 0 0 1-2 2H6a2 2 0 0 1-2-2V7a2 2 0 0 1 2-2h5a2 2 0 0 1 2 2v1" />
                </svg>
                Sign out
              </button>
            </div>
          </div>
        )}
      </div>
    </>
  );

  return (
    <div className="flex h-screen overflow-hidden bg-[#F1F5F9] text-[#0F172A]">
      <aside className={`${collapsed ? "w-16" : "w-[240px]"} hidden h-screen shrink-0 flex-col overflow-y-auto border-r border-slate-800/80 bg-[#0A1628] text-slate-100 transition-all duration-150 lg:flex print:hidden`}>
        {sidebarContent(collapsed)}
      </aside>

      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div className="fixed inset-0 bg-slate-900/50" onClick={() => setMobileOpen(false)} />
          <aside className="relative z-10 flex w-[228px] flex-col bg-[#0F1E33] text-slate-200">
            {sidebarContent(false)}
          </aside>
        </div>
      )}

      <div className="flex h-screen min-w-0 flex-1 flex-col overflow-hidden">
        <header className="z-30 flex h-14 shrink-0 min-w-0 items-center justify-between gap-2 border-b border-[#E5E9F0] bg-white/95 px-4 backdrop-blur-sm">
          <div className="flex min-w-0 items-center gap-2.5">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              aria-label="Open menu"
              className="inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#E5E9F0] text-slate-700 lg:hidden"
            >
              <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                <path d="M4 6h16M4 12h16M4 18h16" />
              </svg>
            </button>
            <h2 className="truncate text-[15px] font-semibold text-[#0F172A]">{pageTitle}</h2>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            {/* Global + New Quick-Create Button (hidden for Read-Only & Sys_Admin) */}
            {visibleQuickCreate.length > 0 && (
              <div ref={createWrapRef} className="relative">
                <button
                  type="button"
                  onClick={() => setCreateOpen((v) => !v)}
                  className="inline-flex h-8 items-center gap-1.5 rounded-lg bg-[#0F2540] px-3 text-xs font-semibold text-white hover:bg-[#1E324B]"
                >
                  <span>+ New</span>
                  <kbd className="rounded border border-white/20 bg-white/10 px-1 py-0.5 font-mono text-[11px] text-slate-200">
                    N
                  </kbd>
                </button>
                {createOpen && (
                  <div className="absolute right-0 top-9 z-40 w-56 overflow-hidden rounded-xl border border-[#E5E9F0] bg-white py-1 shadow-lg">
                    {visibleQuickCreate.map((item) => (
                      <Link
                        key={item.href}
                        href={item.href}
                        onClick={() => setCreateOpen(false)}
                        className="block px-3.5 py-2 hover:bg-slate-50"
                      >
                        <div className="text-xs font-semibold text-[#0F172A]">{item.label}</div>
                        <div className="text-[11px] text-slate-500">{item.desc}</div>
                      </Link>
                    ))}
                  </div>
                )}
              </div>
            )}

            <div ref={searchWrapRef} className="relative">
              <form onSubmit={onSearch} className="relative flex items-center">
                <svg className="pointer-events-none absolute left-2.5 h-3.5 w-3.5 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={2}>
                  <circle cx="11" cy="11" r="8" />
                  <path d="m21 21-4.3-4.3" />
                </svg>
                <input
                  ref={searchInputRef}
                  value={searchQ}
                  onChange={(e) => setSearchQ(e.target.value)}
                  onFocus={() => searchHits.length > 0 && setSearchOpen(true)}
                  placeholder="Search IDs"
                  className="h-8 w-36 rounded-lg border border-[#E5E9F0] bg-[#F8FAFC] pl-8 pr-9 text-[12px] text-slate-800 placeholder:text-slate-400 focus:border-[#0F172A] focus:bg-white focus:outline-none sm:w-44"
                />
                <kbd className="pointer-events-none absolute right-2 rounded border border-slate-200 bg-white px-1 py-0.5 font-mono text-[11px] text-slate-400">
                  ⌘K
                </kbd>
              </form>

              {searchOpen && (
                <div className="absolute right-0 top-9 z-40 w-80 overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-lg">
                  <div className="border-b border-slate-100 bg-slate-50 px-3 py-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    {searching ? "Searching…" : `${searchHits.length} result(s)`}
                  </div>
                  <div className="max-h-64 overflow-y-auto divide-y divide-slate-100">
                    {searchHits.length === 0 && !searching ? (
                      <div className="px-3 py-4 text-center text-xs text-slate-500">No matching ID found.</div>
                    ) : (
                      searchHits.map((hit) => (
                        <Link
                          key={hit.display_id}
                          href={MODULE_ROUTES[hit.module] ?? "/"}
                          onClick={() => setSearchOpen(false)}
                          className="flex items-center justify-between gap-2 px-3 py-2 text-xs hover:bg-slate-50"
                        >
                          <div className="min-w-0">
                            <div className="font-mono text-[11px] font-semibold text-[#0F172A]">{hit.display_id}</div>
                            <div className="truncate text-[11px] text-slate-500">{hit.label}</div>
                          </div>
                          <span className="rounded bg-slate-100 px-1.5 py-0.5 font-mono text-[11px] font-semibold text-slate-600">
                            {hit.module}
                          </span>
                        </Link>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <div className="relative">
              <button
                type="button"
                onClick={() => setAlertsOpen((v) => !v)}
                aria-label="SLA Notifications"
                className="relative inline-flex h-8 w-8 items-center justify-center rounded-lg border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
              >
                <svg className="h-4 w-4" fill="none" viewBox="0 0 24 24" stroke="currentColor" strokeWidth={1.8}>
                  <path d="M18 8a6 6 0 1 0-12 0c0 7-3 9-3 9h18s-3-2-3-9M13.73 21a2 2 0 0 1-3.46 0" strokeLinecap="round" strokeLinejoin="round" />
                </svg>
                {alerts.length > 0 && (
                  <span className="absolute -right-1 -top-1 flex h-4 w-4 items-center justify-center rounded-full bg-rose-600 text-[11px] font-bold text-white">
                    {alerts.length}
                  </span>
                )}
              </button>
              {alertsOpen && (
                <div className="absolute right-0 top-9 z-40 w-80 overflow-hidden rounded-xl border border-[#E5E9F0] bg-white shadow-lg">
                  <div className="border-b border-slate-100 bg-slate-50 px-3 py-2 text-[11px] font-bold uppercase tracking-wider text-slate-600">
                    Live SLA & Governance Alerts ({alerts.length})
                  </div>
                  <div className="max-h-72 divide-y divide-slate-100 overflow-y-auto">
                    {alerts.length === 0 ? (
                      <div className="px-3 py-4 text-center text-xs text-slate-500">All clear — zero pending SLA alerts.</div>
                    ) : (
                      alerts.map((al) => (
                        <Link
                          key={al.type}
                          href={al.href}
                          onClick={() => setAlertsOpen(false)}
                          className="block px-3 py-2.5 hover:bg-slate-50"
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-[#0F172A]">{al.title}</span>
                            <span className={`rounded px-1.5 py-0.5 font-mono text-[11px] font-bold ${al.severity === "H" ? "bg-rose-100 text-rose-700" : al.severity === "M" ? "bg-amber-100 text-amber-800" : "bg-sky-100 text-sky-800"}`}>{al.severity}</span>
                          </div>
                          <div className="mt-0.5 text-[11px] text-slate-500">{al.detail}</div>
                        </Link>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            <select
              aria-label="Financial Year"
              value={financialYear}
              onChange={(e) => setFinancialYear(e.target.value)}
              className="hidden h-8 rounded-lg border border-[#E5E9F0] bg-white px-2.5 font-mono text-[11px] font-medium text-slate-700 focus:outline-none md:block"
            >
              <option value="FY 2026-27">FY 2627</option>
              <option value="FY 2025-26">FY 2526</option>
              <option value="FY 2027-28">FY 2728</option>
            </select>

            <span className="hidden rounded-lg border border-[#E5E9F0] bg-slate-50 px-2.5 py-1 font-mono text-[11px] font-semibold text-[#0F172A] sm:inline-block">
              {role ?? "UNAUTH"}
            </span>

            <span
              className={`hidden h-8 items-center gap-1.5 rounded-lg border px-2.5 font-mono text-[11px] font-medium tabular-nums sm:inline-flex ${
                isTtlWarning ? "border-amber-300 bg-amber-50 text-amber-800" : "border-[#E5E9F0] bg-[#F8FAFC] text-slate-700"
              }`}
            >
              {remaining}
            </span>
          </div>
        </header>

        <main className={`min-h-0 min-w-0 flex-1 overflow-y-auto overflow-x-hidden ${boardMode ? "p-7 text-[15px]" : "p-5"}`}>
          {boardMode && (
            <div className="mb-4 flex items-center justify-between rounded-xl border border-sky-200 bg-sky-50 px-4 py-2.5 text-xs text-sky-900">
              <span><strong>Board Presentation Mode (Read-Only):</strong> {roleModeLabel} — mutations, uploads, and layout edits are disabled.</span>
              <span className="font-mono text-[11px] font-semibold uppercase text-sky-700">GET ONLY</span>
            </div>
          )}
          {roleKey === "Sys_Admin" && (
            <div className="mb-4 flex items-center justify-between rounded-xl border border-amber-200 bg-amber-50 px-4 py-2 text-xs text-amber-900">
              <span><strong>RBI Chinese Wall Active:</strong> IT Administration Console only (`is_audit_function = FALSE`). Audit engagements and findings are hidden.</span>
              <span className="font-mono text-[11px] font-semibold uppercase text-amber-700">SYS_ADMIN</span>
            </div>
          )}
          {(() => {
            if (pathname.startsWith("/risk-assessment/universe")) return null;
            const group = SECTION_TABS.find((g) => g.prefixes.some((p) => pathname.startsWith(p)));
            if (!group) return null;
            const visibleTabs = group.tabs.filter((t) => isRoleAllowed(role, t.allowedRoles));
            if (visibleTabs.length === 0) return null;
            return (
              <div className="mb-4 flex flex-wrap gap-1.5 border-b border-[#E5E9F0] pb-2.5">
                {visibleTabs.map((t) => {
                  const active = pathname === t.href || (t.href === "/admin/users" && pathname === "/admin/access");
                  return (
                    <Link
                      key={t.href}
                      href={t.href}
                      className={`rounded-lg px-3.5 py-1.5 text-xs font-semibold transition-colors ${
                        active
                          ? "bg-[#0F2540] text-white shadow-sm"
                          : "border border-[#E5E9F0] bg-white text-slate-700 hover:bg-slate-50"
                      }`}
                    >
                      {t.label}
                    </Link>
                  );
                })}
              </div>
            );
          })()}
          {authChecked ? (
            children
          ) : (
            <div className="flex min-h-[240px] items-center justify-center rounded-xl border border-[#E5E9F0] bg-white text-xs font-medium text-slate-500">
              Verifying session…
            </div>
          )}
        </main>
      </div>
    </div>
  );
}
