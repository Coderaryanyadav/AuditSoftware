/**
 * Single source of truth for Role-Based Workspace Access, default landing pages,
 * navigation visibility, and screen density modes.
 *
 * NOTE: UI filtering is UX only — real authorization & Chinese Wall enforcement
 * live on the FastAPI backend (`backend/app/api/deps.py`).
 */

export type AppRole =
  | "HIA_CAE"
  | "Audit_Manager"
  | "Auditor"
  | "ACB_Board_ReadOnly"
  | "Sys_Admin";

export const ALL_AUDIT_ROLES: readonly AppRole[] = [
  "HIA_CAE",
  "Audit_Manager",
  "Auditor",
  "ACB_Board_ReadOnly",
];

export const ROLE_HOME: Record<AppRole, string> = {
  HIA_CAE: "/governance",
  Audit_Manager: "/planning",
  Auditor: "/audits",
  ACB_Board_ReadOnly: "/governance",
  Sys_Admin: "/admin/users",
};

export const ROLE_MODE_LABEL: Record<AppRole, string> = {
  HIA_CAE: "Executive Full",
  Audit_Manager: "Manager Workspace",
  Auditor: "Focused Fieldwork",
  ACB_Board_ReadOnly: "Board Presentation (Read-Only)",
  Sys_Admin: "IT Console (Chinese Wall)",
};

const ROLE_ALLOWED_PREFIXES: Record<AppRole, readonly string[]> = {
  HIA_CAE: [
    "/",
    "/generator",
    "/governance",
    "/planning",
    "/entities",
    "/methodology",
    "/risk-assessment",
    "/audit-plan",
    "/universe-methodology",
    "/universe-plan",
    "/period-ledger",
    "/ra-scoring",
    "/configurator",
    "/audits",
    "/findings",
    "/universes",
    "/crosswalk",
    "/ingestion",
    "/ai-assistant",
    "/intelligence",
    "/admin",
  ],
  Audit_Manager: [
    "/",
    "/generator",
    "/governance",
    "/planning",
    "/entities",
    "/methodology",
    "/risk-assessment",
    "/audit-plan",
    "/universe-methodology",
    "/universe-plan",
    "/period-ledger",
    "/ra-scoring",
    "/configurator",
    "/audits",
    "/findings",
    "/universes",
    "/crosswalk",
    "/ingestion",
    "/ai-assistant",
    "/intelligence",
  ],
  Auditor: [
    "/",
    "/generator",
    "/planning",
    "/entities",
    "/methodology",
    "/risk-assessment",
    "/audit-plan",
    "/universe-methodology",
    "/universe-plan",
    "/period-ledger",
    "/ra-scoring",
    "/configurator",
    "/audits",
    "/findings",
    "/universes",
    "/crosswalk",
    "/ingestion",
    "/ai-assistant",
  ],
  ACB_Board_ReadOnly: [
    "/",
    "/generator",
    "/governance",
    "/planning",
    "/risk-assessment",
    "/audit-plan",
    "/universe-methodology",
    "/universe-plan",
    "/period-ledger",
    "/ra-scoring",
    "/configurator",
    "/findings",
    "/ai-assistant",
  ],
  Sys_Admin: ["/admin/users", "/admin/access"],
};

export function normalizeRole(role: string | null | undefined): AppRole | null {
  if (!role) return null;
  if (
    role === "HIA_CAE" ||
    role === "Audit_Manager" ||
    role === "Auditor" ||
    role === "ACB_Board_ReadOnly" ||
    role === "Sys_Admin"
  ) {
    return role;
  }
  return null;
}

export function getRoleHome(role: string | null | undefined): string {
  const r = normalizeRole(role);
  return r ? ROLE_HOME[r] : "/";
}

export function canAccessPath(role: string | null | undefined, pathname: string): boolean {
  const r = normalizeRole(role);
  if (!r) return false;
  const prefixes = ROLE_ALLOWED_PREFIXES[r];
  if (pathname === "/") return prefixes.includes("/");
  return prefixes.some((p) => p !== "/" && pathname.startsWith(p));
}

export function isRoleAllowed(role: string | null | undefined, allowed?: readonly AppRole[]): boolean {
  if (!allowed) return true;
  const r = normalizeRole(role);
  return r !== null && allowed.includes(r);
}

export function defaultCollapsedSidebar(role: string | null | undefined): boolean {
  return normalizeRole(role) === "Auditor";
}

export function isReadOnlyRole(role: string | null | undefined): boolean {
  return normalizeRole(role) === "ACB_Board_ReadOnly";
}

export function canLockOfficialDashboard(role: string | null | undefined): boolean {
  return normalizeRole(role) === "HIA_CAE";
}
