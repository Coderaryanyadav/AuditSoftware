export interface V10UniverseRow {
  seq: number;
  entity_id: string;
  entity_name: string;
  discovery_fy: string;
  composite_rating: string;
  cycle_months: number;
  cycle_label: string;
  p8: number;
  p2: number;
  p6: number;
  p3: number;
  p9: number;
  inherent_score: string;
  inherent_rating: string;
  prior_inh: string;
  inherent_trend: string;
  p1: number;
  p4: number;
  p5: number;
  p7: number;
  control_score: string;
  control_rating: string;
  prior_ctl: string;
  control_trend: string;
  matrix_cell: string;
  matrix_letter: string;
  escalated: boolean;
  escalation_label: string;
  target_qtr: string;
  next_qtr: string;
  sampling_rule: string;
  aap_seq: number | null;
  audit_id?: string | null;
  execution_status: string;
  active_fy_period: string;
  disable_date?: string | null;
  disable_reason?: string | null;
  entry_date?: string | null;
  lifecycle_remarks?: string | null;
  is_sunset?: boolean;
  lifecycle_status?: string;
  eligible_for_plan?: boolean;
}

export interface V10TableParam {
  param_number: number;
  parameter: string;
  weight_pct: string;
  weight_num: number;
  score_1: string;
  score_2: string;
  score_3: string;
}

export interface V10MatrixCellConfig {
  inherent: string;
  control: string;
  code: string;
  label: string;
  cycle_months: number;
}

export interface V10MatrixRow {
  inherent: string;
  cells: { cell: string; label: string; code: string; cycle_months: number; cycle: string }[];
}

export interface V10AnnualPlanRow {
  aap_seq: number;
  audit_id: string;
  entity_id: string;
  entity_name: string;
  scheduled_quarter: string;
  review_period: string;
  cycle_months: number;
  cycle_label: string;
  composite_rating: string;
  escalated: boolean;
  guidance: string;
  execution_status: string;
}

export interface V10LedgerRow {
  seq: number;
  entity_id: string;
  entity_name: string;
  discovery_fy: string;
  cycle_months: number;
  cycle_qtr: string;
  cells: Record<string, string>;
  cell_statuses?: Record<string, string>;
  execution_status: string;
  disable_date?: string | null;
  is_sunset?: boolean;
}

export interface V10Workbook {
  active_fy: string;
  active_start_year: number;
  fy_options: string[];
  score_options: number[];
  quarter_options: string[];
  status_options: string[];
  cycle_options: number[];
  v13_kpis?: {
    selected_fy: string;
    ra_tab: string;
    prior_ra_tab: string;
    next_ra_tab?: string;
    fy_start: string;
    fy_end: string;
    master_entities: number;
    active_entities: number;
    sunset_excluded: number;
    scheduled_audits_due: number;
    cell_c_eh: number;
    completed_in_fy: number;
    deferred_carried_forward: number;
    quarterly_breakdown?: {
      quarter: string;
      calendar_window: string;
      priority_count: number;
      standard_count: number;
      total: number;
      pct_of_plan: number | string;
    }[];
    risk_distribution?: {
      rating: string;
      active_entities: number;
      pct_universe: number | string;
      audits_due: number;
      yoy_increasing: number;
    }[];
  };
  rating_labels: Record<string, string>;
  matrix_grid: { row_label: string; keys: string[] }[];
  universe: V10UniverseRow[];
  methodology: {
    table_1a: V10TableParam[];
    table_1b: V10TableParam[];
    cutoff_low_max: string;
    cutoff_medium_max: string;
    score_ranges: { range: string; rating: string; code: string }[];
    matrix_rows: V10MatrixRow[];
    matrix_cells: Record<string, V10MatrixCellConfig>;
    active_fy: string;
    active_start_year: number;
    cycle_rule_note: string;
    summary: {
      rating_counts: Record<string, number>;
      total_entities: number;
      fy_counts: Record<string, number>;
      active_plan_due: number;
    };
  };
  annual_plan: {
    active_fy: string;
    period_label: string;
    total_due: number;
    cycle_rule_note: string;
    rows: V10AnnualPlanRow[];
  };
  ledger: {
    active_fy: string;
    fy_options: string[];
    rows: V10LedgerRow[];
  };
}

/** Option A (Excel v10-FINAL standard): normalize any FY string to "FY 2627". */
export function formatFyLong(fy: string): string {
  const s = (fy || "").trim().toUpperCase();
  const m = /^FY\s*(\d{2})(\d{2})$/.exec(s);
  if (m) return `FY ${m[1]}${m[2]}`;
  const m2 = /^FY\s*\d{2}(\d{2})[-–](\d{2})$/.exec(s);
  if (m2) return `FY ${m2[1]}${m2[2]}`;
  return s || "FY 2627";
}

/** Convert global store "FY 2026-27" -> backend API "FY 2627". */
export function globalFyToV10(globalFy: string): string {
  const m = /^FY\s*(\d{4})[-–](\d{2})$/.exec((globalFy || "").trim().toUpperCase());
  if (m) {
    const startYear = Number(m[1]);
    if (startYear < 2026) return "FY 2627";
    return `FY ${m[1].slice(2)}${m[2]}`;
  }
  const m2 = /^FY\s*(\d{4})$/.exec((globalFy || "").trim().toUpperCase());
  if (m2) {
    const code = Number(m2[1]);
    if (code < 2627) return "FY 2627";
    return `FY ${m2[1]}`;
  }
  return "FY 2627";
}

/** Convert backend API "FY 2627" -> global store "FY 2026-27". */
export function v10FyToGlobal(v10Fy: string): string {
  const m = /^FY\s*(\d{2})(\d{2})$/.exec((v10Fy || "").trim().toUpperCase());
  if (m) return `FY 20${m[1]}-${m[2]}`;
  return "FY 2026-27";
}

/** Convert "01-Apr-2025 to 31-Mar-2026" -> "Apr 25 – Mar 26" for compact Ledger cells. */
export function formatCompactDateRange(raw: string): string {
  const clean = raw
    .replace(/^Completed\s*\(/i, "")
    .replace(/\)$/, "")
    .replace(/^CARRIED FORWARD:\s*/i, "")
    .trim();
  const m = /^\d{2}-([A-Za-z]{3})-(\d{4})\s+to\s+\d{2}-([A-Za-z]{3})-(\d{4})$/.exec(clean);
  if (!m) return clean;
  return `${m[1]} ${m[2].slice(2)} – ${m[3]} ${m[4].slice(2)}`;
}

/** Convert "01-Apr-2026 to 31-Mar-2027" -> "01 Apr 2026 – 31 Mar 2027". */
export function formatCleanDateRange(raw: string): string {
  const clean = raw
    .replace(/^Completed\s*\(/i, "")
    .replace(/\)$/, "")
    .replace(/^CARRIED FORWARD:\s*/i, "")
    .trim();
  const m = /^(\d{2})-([A-Za-z]{3})-(\d{4})\s+to\s+(\d{2})-([A-Za-z]{3})-(\d{4})$/.exec(clean);
  if (!m) return clean;
  return `${m[1]} ${m[2]} ${m[3]} – ${m[4]} ${m[5]} ${m[6]}`;
}

export function getSavedV10Fy(): string {
  if (typeof window === "undefined") return "FY 2627";
  return window.localStorage.getItem("pramaan_v10_active_fy") || "FY 2627";
}

export function saveV10Fy(fy: string): void {
  if (typeof window !== "undefined") {
    window.localStorage.setItem("pramaan_v10_active_fy", fy);
  }
}

export function ratingBadgeClass(code: string): string {
  if (code === "EH") return "bg-red-50 text-red-700 border border-red-200";
  if (code === "VH") return "bg-rose-50 text-rose-700 border border-rose-200";
  if (code === "H") return "bg-amber-50 text-amber-800 border border-amber-200";
  if (code === "M") return "bg-sky-50 text-sky-800 border border-sky-200";
  return "bg-emerald-50 text-emerald-700 border border-emerald-200";
}

export function ratingDotColor(code: string): string {
  if (code === "EH") return "bg-red-600";
  if (code === "VH") return "bg-rose-600";
  if (code === "H") return "bg-amber-600";
  if (code === "M") return "bg-sky-600";
  return "bg-emerald-600";
}
