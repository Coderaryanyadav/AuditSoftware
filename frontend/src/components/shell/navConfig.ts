import { type AppRole } from "@/lib/rbac";

export interface NavItem {
  href: string;
  label: string;
  group: "OVERVIEW" | "RBIA ENGINE" | "AUDIT LIFECYCLE" | "SYSTEM";
  matchPrefixes: string[];
  icon: string;
  allowedRoles: readonly AppRole[];
}

export interface SearchHit {
  module: string;
  display_id: string;
  label: string;
}

export const MODULE_ROUTES: Record<string, string> = {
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

export const NAV_ITEMS: NavItem[] = [
  { href: "/", label: "Dashboard", group: "OVERVIEW", matchPrefixes: ["/"], icon: "M3 12l9-9 9 9M5 10v10a1 1 0 0 0 1 1h4v-6h4v6h4a1 1 0 0 0 1-1V10", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/governance", label: "Board Report", group: "OVERVIEW", matchPrefixes: ["/governance"], icon: "M3 3v18h18M7 16v-4m4 4V8m4 8v-6", allowedRoles: ["HIA_CAE", "Audit_Manager", "ACB_Board_ReadOnly"] },
  { href: "/configurator", label: "Configurator", group: "RBIA ENGINE", matchPrefixes: ["/configurator"], icon: "M4 21v-7M4 10V3M12 21v-9M12 8V3M20 21v-5M20 12V3M1 14h6M9 8h6M17 16h6", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/risk-assessment/universe", label: "Audit Universe", group: "RBIA ENGINE", matchPrefixes: ["/risk-assessment/universe", "/universe-methodology"], icon: "M3 5h18M3 10h18M3 15h18M3 20h18M9 5v15M15 5v15", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/ra-scoring", label: "Risk Assessment", group: "RBIA ENGINE", matchPrefixes: ["/ra-scoring"], icon: "M9 17v-2m3 2v-4m3 4v-6m2 10H7a2 2 0 0 1-2-2V5a2 2 0 0 1 2-2h5.586a1 1 0 0 1 .707.293l5.414 5.414a1 1 0 0 1 .293.707V19a2 2 0 0 1-2 2z", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/audit-plan", label: "Audit Plan", group: "RBIA ENGINE", matchPrefixes: ["/audit-plan", "/universe-plan"], icon: "M4 5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H5a1 1 0 0 1-1-1V5zm6 0a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v9a1 1 0 0 1-1 1h-4a1 1 0 0 1-1-1V5zm6 0a1 1 0 0 1 1-1h2a1 1 0 0 1 1 1v12a1 1 0 0 1-1 1h-2a1 1 0 0 1-1-1V5z", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/period-ledger", label: "12-Year Ledger", group: "RBIA ENGINE", matchPrefixes: ["/period-ledger"], icon: "M4 6h16M4 12h16M4 18h16M8 6v12m8-12v12", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/generator", label: "Generator", group: "RBIA ENGINE", matchPrefixes: ["/generator"], icon: "M12 2v4m0 12v4M4.93 4.93l2.83 2.83m8.48 8.48l2.83 2.83M2 12h4m12 0h4M4.93 19.07l2.83-2.83m8.48-8.48l2.83-2.83", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/entities", label: "Planning", group: "AUDIT LIFECYCLE", matchPrefixes: ["/planning", "/entities", "/methodology", "/risk-assessment"], icon: "M8 2v4m8-4v4M3 10h18M5 6h14a2 2 0 0 1 2 2v11a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2z", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/audits", label: "Audits", group: "AUDIT LIFECYCLE", matchPrefixes: ["/audits"], icon: "M9 5H7a2 2 0 0 0-2 2v12a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V7a2 2 0 0 0-2-2h-2M9 5a2 2 0 0 1 2-2h2a2 2 0 0 1 2 2M9 14l2 2 4-4", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
  { href: "/findings", label: "Findings", group: "AUDIT LIFECYCLE", matchPrefixes: ["/findings"], icon: "M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8zM14 2v6h6M16 13H8M16 17H8", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/universes", label: "Libraries", group: "AUDIT LIFECYCLE", matchPrefixes: ["/universes", "/crosswalk", "/ingestion"], icon: "M12 2L2 7l10 5 10-5-10-5zM2 17l10 5 10-5M2 12l10 5 10-5", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
  { href: "/ai-assistant", label: "AI Assistant", group: "SYSTEM", matchPrefixes: ["/ai-assistant"], icon: "M12 3l1.9 5.8a2 2 0 0 0 1.3 1.3L21 12l-5.8 1.9a2 2 0 0 0-1.3 1.3L12 21l-1.9-5.8a2 2 0 0 0-1.3-1.3L3 12l5.8-1.9a2 2 0 0 0 1.3-1.3L12 3z", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor", "ACB_Board_ReadOnly"] },
  { href: "/intelligence", label: "Intelligence", group: "SYSTEM", matchPrefixes: ["/intelligence"], icon: "M12 2a4 4 0 0 1 4 4v1h1a3 3 0 0 1 0 6h-1v2a4 4 0 0 1-8 0v-2H7a3 3 0 0 1 0-6h1V6a4 4 0 0 1 4-4z", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
  { href: "/admin/users", label: "Admin", group: "SYSTEM", matchPrefixes: ["/admin"], icon: "M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z", allowedRoles: ["HIA_CAE", "Sys_Admin"] },
];

export const SECTION_TABS: { prefixes: string[]; tabs: { href: string; label: string; allowedRoles?: readonly AppRole[] }[] }[] = [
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

export const QUICK_CREATE_LINKS: { href: string; label: string; desc: string; allowedRoles: readonly AppRole[] }[] = [
  { href: "/entities", label: "New Entity", desc: "Branch, IT system, or BC", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
  { href: "/audits", label: "New Audit", desc: "Launch an engagement", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
  { href: "/findings", label: "New Finding", desc: "View or export reports", allowedRoles: ["HIA_CAE", "Audit_Manager", "Auditor"] },
  { href: "/ingestion", label: "Upload Circular", desc: "PDF or DOCX regulation", allowedRoles: ["HIA_CAE", "Audit_Manager"] },
];

export const PAGE_TITLES: Record<string, string> = {
  "/": "Dashboard",
  "/generator": "RBIA Plan Generator",
  "/governance": "Board Report",
  "/entities": "Planning · Entities",
  "/methodology": "Planning · Methodology",
  "/risk-assessment": "Planning · Risk Assessment",
  "/risk-assessment/universe": "Audit Universe",
  "/universe-methodology": "Thresholds & Rules",
  "/universe-plan": "Annual Audit Plan",
  "/period-ledger": "12-Yr Period Ledger",
  "/ra-scoring": "Risk Assessment",
  "/configurator": "Configurator",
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
  "/admin/policies": "Admin · Bank Policies",
  "/admin/custom-fields": "Admin · Custom Fields",
  "/admin/logs": "Admin · Audit Trail",
};
