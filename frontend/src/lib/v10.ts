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
  execution_status: string;
  active_fy_period: string;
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
  execution_status: string;
}

export interface V10Workbook {
  active_fy: string;
  active_start_year: number;
  fy_options: string[];
  score_options: number[];
  quarter_options: string[];
  status_options: string[];
  cycle_options: number[];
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
  if (code === "EH") return "bg-rose-700 text-white";
  if (code === "VH") return "bg-rose-100 text-rose-900 border border-rose-300";
  if (code === "H") return "bg-amber-100 text-amber-900 border border-amber-300";
  if (code === "M") return "bg-sky-100 text-sky-900 border border-sky-300";
  return "bg-emerald-100 text-emerald-900 border border-emerald-300";
}
