"""Exact pure-Decimal engine replicating RBI_RBIA_Audit_Universe_Scoring_Engine-v10-FINAL.xlsx.

Implements all 4 workbook sheets verbatim:
1. Audit_Universe_RBIA (Columns A-AB, 36 baseline entities = 26 FY 2627 + 10 FY 2728)
2. Methodology_Thresholds (Tables 1A, 1B, 2, and Table 3 Annual Audit Plan Generator)
3. Annual_Audit_Plan (Dynamic AAP for active FY, excluding Completed & carrying forward Deferred)
4. Audit_Period_Ledger (12-year rolling execution tracker FY 2627 to FY 3738)
"""
from __future__ import annotations

import calendar
import copy
from datetime import date, timedelta
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from app.core.rbia_engine import RISK_EXPOSURE_MATRIX, q2

TWO_DP = Decimal("0.01")
HUNDRED = Decimal("100.00")

FY_START_YEARS = list(range(2026, 2038))
FY_OPTIONS: list[str] = [f"FY {y % 100:02d}{(y + 1) % 100:02d}" for y in FY_START_YEARS]
DEFAULT_ACTIVE_FY = "FY 2728"

SCORE_OPTIONS = (1, 2, 3)
QUARTER_OPTIONS = ("Q1", "Q2", "Q3", "Q4")
LEDGER_STATUS_OPTIONS = ("Planned", "In Progress", "Completed", "Deferred")

INHERENT_WEIGHTS: dict[int, Decimal] = {
    8: Decimal("35.00"),
    2: Decimal("25.00"),
    6: Decimal("15.00"),
    3: Decimal("15.00"),
    9: Decimal("10.00"),
}

CONTROL_WEIGHTS: dict[int, Decimal] = {
    1: Decimal("35.00"),
    4: Decimal("30.00"),
    5: Decimal("20.00"),
    7: Decimal("15.00"),
}

TABLE_1A: list[dict[str, Any]] = [
    {
        "param_number": 8,
        "parameter": "Volume of business and complexity of activities",
        "weight_pct": "35%",
        "score_1": "Low volume, limited activities and no critical system dependencies",
        "score_2": "Moderate volume, multiple activities and moderate system dependencies",
        "score_3": "High volume, complex activities or critical dependencies involving CBS, UPI, IMPS, digital banking etc.",
    },
    {
        "param_number": 2,
        "parameter": "Proposed changes in business lines / focus",
        "weight_pct": "25%",
        "score_1": "No significant changes planned",
        "score_2": "Limited changes to existing products/services or moderate expansion",
        "score_3": "New business lines, significant product launches, major technology-enabled expansion or strategic transformation",
    },
    {
        "param_number": 6,
        "parameter": "Industry trends and environmental factors",
        "weight_pct": "15%",
        "score_1": "Stable environment with limited relevant external developments",
        "score_2": "Moderate industry changes, emerging threats or regulatory developments",
        "score_3": "Significant industry disruption, emerging cyber threats, material regulatory changes or substantial external dependencies",
    },
    {
        "param_number": 3,
        "parameter": "Significant change in management / key personnel",
        "weight_pct": "15%",
        "score_1": "Stable management and key personnel; no significant vacancies",
        "score_2": "Limited changes in key personnel or manageable resource gaps",
        "score_3": "Significant management turnover, critical vacancies, loss of key specialists or major organisational restructuring",
    },
    {
        "param_number": 9,
        "parameter": "Substantial performance variations from budget",
        "weight_pct": "10%",
        "score_1": "Variance <=10%",
        "score_2": "Variance above 10% and up to 25%",
        "score_3": "Variance above 25%",
    },
]

TABLE_1B: list[dict[str, Any]] = [
    {
        "param_number": 1,
        "parameter": "Previous internal audit reports and compliance",
        "weight_pct": "35%",
        "score_1": "Zero Critical/High open OBS; zero repeat findings; CHK failure below 5%",
        "score_2": "1-2 High OBS open within 90 days; zero Critical OBS; CHK failure 5%-15%",
        "score_3": "Any Critical OBS OR 3 or more High OBS OR any repeat OBS OR CHK failure above 15%",
    },
    {
        "param_number": 4,
        "parameter": "Results of latest regulatory examination report",
        "weight_pct": "30%",
        "score_1": "Zero open RBI observations applicable to the entity",
        "score_2": "1-2 minor/procedural observations within closure timelines",
        "score_3": "Any major RBI observation OR any overdue actionable RBI observation",
    },
    {
        "param_number": 5,
        "parameter": "Reports of external auditors",
        "weight_pct": "20%",
        "score_1": "Zero open High-severity external audit observations",
        "score_2": "1-2 Medium-severity observations within closure timelines",
        "score_3": "Any High-severity observation OR overdue actionable Concurrent/IS/Cyber audit observation",
    },
    {
        "param_number": 7,
        "parameter": "Time elapsed since last audit",
        "weight_pct": "15%",
        "score_1": "12 months or less",
        "score_2": "More than 12 months and up to 24 months",
        "score_3": "More than 24 months or never audited",
    },
]

SCORE_RANGES: list[dict[str, str]] = [
    {"range": "1.00 - 1.66", "rating": "Low (L)", "code": "L"},
    {"range": "1.67 - 2.33", "rating": "Medium (M)", "code": "M"},
    {"range": "2.34 - 3.00", "rating": "High (H)", "code": "H"},
]

MATRIX_ROWS: list[dict[str, Any]] = [
    {
        "inherent": "High Inherent Risk (H)",
        "cells": [
            {"cell": "Cell A", "label": "High Risk (H)", "code": "H", "cycle": "12 Months"},
            {"cell": "Cell B", "label": "Very High Risk (VH)", "code": "VH", "cycle": "12 Months"},
            {"cell": "Cell C", "label": "Extremely High Risk (EH)", "code": "EH", "cycle": "12 Months"},
        ],
    },
    {
        "inherent": "Medium Inherent Risk (M)",
        "cells": [
            {"cell": "Cell D", "label": "Medium Risk (M)", "code": "M", "cycle": "24 Months"},
            {"cell": "Cell E", "label": "High Risk (H)", "code": "H", "cycle": "12 Months"},
            {"cell": "Cell F", "label": "Very High Risk (VH)", "code": "VH", "cycle": "12 Months"},
        ],
    },
    {
        "inherent": "Low Inherent Risk (L)",
        "cells": [
            {"cell": "Cell G", "label": "Low Risk (L)", "code": "L", "cycle": "36 Months"},
            {"cell": "Cell H", "label": "Medium Risk (M)", "code": "M", "cycle": "24 Months"},
            {"cell": "Cell I", "label": "High Risk (H)", "code": "H", "cycle": "12 Months"},
        ],
    },
]

# Exact 36 baseline entities from Audit_Universe_RBIA rows 6-41
DEFAULT_V10_ENTITIES: list[dict[str, Any]] = [
    {"seq": 1, "entity_name": "Inventory Management", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "1.25", "p1": 1, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.15", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 2, "entity_name": "Data Leak Prevention", "discovery_fy": "FY 2627", "p8": 3, "p2": 2, "p6": 3, "p3": 2, "p9": 2, "prior_inh": "2.50", "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": "1.85", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 3, "entity_name": "Data Migration Controls", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "2.45", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 4, "entity_name": "Preventing Execution of Unauthorised Software", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "1.85", "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.20", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 5, "entity_name": "Physical and Environmental Controls", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 1, "p3": 2, "p9": 2, "prior_inh": "1.25", "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.20", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 6, "entity_name": "Capacity Management", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "2.00", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 7, "entity_name": "Secure Configuration", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "2.00", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 8, "entity_name": "Network Management and Security", "discovery_fy": "FY 2627", "p8": 3, "p2": 2, "p6": 3, "p3": 3, "p9": 2, "prior_inh": "2.65", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 9, "entity_name": "Application Security Life Cycle", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 1, "prior_inh": "2.50", "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.50", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 10, "entity_name": "Maintenance, Monitoring, and Analysis of Audit Logs", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.05", "p1": 2, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.55", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 11, "entity_name": "IT Change Management(Patch, Vulnerability, etc)", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.65", "p1": 2, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.70", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 12, "entity_name": "User Access Management", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 3, "p9": 2, "prior_inh": "2.75", "p1": 3, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": "2.55", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 13, "entity_name": "Controls on Teleworking", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 2, "p3": 2, "p9": 1, "prior_inh": "1.30", "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": "1.20", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 14, "entity_name": "Authentication Framework for Customers", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 3, "p3": 3, "p9": 2, "prior_inh": "2.90", "p1": 3, "p4": 2, "p5": 2, "p7": 3, "prior_ctl": "2.50", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 15, "entity_name": "Secure Mail and Messaging Systems", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "1.40", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 16, "entity_name": "Removable Media", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 1, "p3": 1, "p9": 2, "prior_inh": "1.10", "p1": 1, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.15", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 17, "entity_name": "Third-Party Arrangements", "discovery_fy": "FY 2627", "p8": 3, "p2": 2, "p6": 3, "p3": 2, "p9": 2, "prior_inh": "2.50", "p1": 2, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": "2.20", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 18, "entity_name": "Cryptographic Controls", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 2, "p3": 1, "p9": 2, "prior_inh": "1.85", "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": "1.35", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 19, "entity_name": "Straight Through Processing", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 2, "prior_inh": "2.60", "p1": 1, "p4": 2, "p5": 1, "p7": 2, "prior_ctl": "1.45", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 20, "entity_name": "Continuous Surveillance", "discovery_fy": "FY 2627", "p8": 2, "p2": 1, "p6": 2, "p3": 1, "p9": 1, "prior_inh": "1.50", "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": "1.85", "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 21, "entity_name": "Advanced Real-time Threat Defence and Management", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.05", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 22, "entity_name": "Anti-Phishing", "discovery_fy": "FY 2627", "p8": 1, "p2": 1, "p6": 3, "p3": 1, "p9": 2, "prior_inh": "1.40", "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.50", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 23, "entity_name": "Vulnerability Assessment and Penetration Test", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "2.05", "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": "1.85", "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 24, "entity_name": "Red Teaming Exercises", "discovery_fy": "FY 2627", "p8": 2, "p2": 1, "p6": 3, "p3": 2, "p9": 1, "prior_inh": "1.80", "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": "1.50", "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 25, "entity_name": "Business Continuity and Disaster Recovery", "discovery_fy": "FY 2627", "p8": 3, "p2": 3, "p6": 2, "p3": 3, "p9": 2, "prior_inh": "2.75", "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": "2.00", "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 26, "entity_name": "Cyber Incident Response and Recovery Management", "discovery_fy": "FY 2627", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 2, "prior_inh": "2.15", "p1": 2, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": "2.20", "target_qtr": "Q4", "execution_status": "Planned"},
    # FY 2728 newly discovered applications (rows 32-41)
    {"seq": 27, "entity_name": "Core Banking Solution (CBS)", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 3, "p3": 3, "p9": 2, "prior_inh": None, "p1": 3, "p4": 2, "p5": 3, "p7": 2, "prior_ctl": None, "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 28, "entity_name": "UPI & Digital Payment Switch", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 3, "p3": 2, "p9": 2, "prior_inh": None, "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": None, "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 29, "entity_name": "Loan Origination System (LOS)", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 1, "prior_inh": None, "p1": 2, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": None, "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 30, "entity_name": "Loan Management System (LMS)", "discovery_fy": "FY 2728", "p8": 3, "p2": 3, "p6": 2, "p3": 2, "p9": 2, "prior_inh": None, "p1": 2, "p4": 2, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 31, "entity_name": "Treasury & Forex Management System", "discovery_fy": "FY 2728", "p8": 2, "p2": 2, "p6": 3, "p3": 2, "p9": 1, "prior_inh": None, "p1": 2, "p4": 2, "p5": 2, "p7": 2, "prior_ctl": None, "target_qtr": "Q4", "execution_status": "Planned"},
    {"seq": 32, "entity_name": "Customer Relationship Management (CRM)", "discovery_fy": "FY 2728", "p8": 2, "p2": 2, "p6": 2, "p3": 1, "p9": 2, "prior_inh": None, "p1": 1, "p4": 1, "p5": 2, "p7": 2, "prior_ctl": None, "target_qtr": "Q1", "execution_status": "Planned"},
    {"seq": 33, "entity_name": "Anti-Money Laundering (AML) & Sanction Screening", "discovery_fy": "FY 2728", "p8": 2, "p2": 2, "p6": 2, "p3": 2, "p9": 2, "prior_inh": None, "p1": 2, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 34, "entity_name": "Human Resource Management System (HRMS)", "discovery_fy": "FY 2728", "p8": 1, "p2": 1, "p6": 2, "p3": 1, "p9": 2, "prior_inh": None, "p1": 1, "p4": 1, "p5": 1, "p7": 2, "prior_ctl": None, "target_qtr": "Q2", "execution_status": "Planned"},
    {"seq": 35, "entity_name": "Fixed Asset & Expense Management System", "discovery_fy": "FY 2728", "p8": 1, "p2": 1, "p6": 1, "p3": 1, "p9": 2, "prior_inh": None, "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q3", "execution_status": "Planned"},
    {"seq": 36, "entity_name": "Intranet & Document Repository Portal", "discovery_fy": "FY 2728", "p8": 1, "p2": 1, "p6": 2, "p3": 2, "p9": 1, "prior_inh": None, "p1": 1, "p4": 1, "p5": 2, "p7": 1, "prior_ctl": None, "target_qtr": "Q4", "execution_status": "Planned"},
]


def fy_start_year(fy_label: str) -> int:
    """Parse 'FY 2728' -> 2027."""
    s = (fy_label or "").strip().upper()
    if s.startswith("FY"):
        digits = s[2:].strip()
        if len(digits) == 4 and digits.isdigit():
            return 2000 + int(digits[:2])
    raise ValueError(f"Invalid FY label '{fy_label}'. Expected format 'FY YYZZ' (e.g. 'FY 2728').")


def fy_code(start_year: int) -> str:
    return f"{start_year % 100:02d}{(start_year + 1) % 100:02d}"


def entity_id_for(discovery_fy: str, seq: int) -> str:
    return f"ENT-{fy_code(fy_start_year(discovery_fy))}-{seq:09d}"


def audit_id_for(active_fy: str, seq: int) -> str:
    return f"AUD-{fy_code(fy_start_year(active_fy))}-{seq:09d}"


def edate(d: date, months: int) -> date:
    """Excel EDATE(date, months) semantics."""
    month_idx = (d.month - 1) + months
    year = d.year + month_idx // 12
    month = month_idx % 12 + 1
    day = min(d.day, calendar.monthrange(year, month)[1])
    return date(year, month, day)


def fmt_date(d: date) -> str:
    """Exact Excel format dd-mmm-yyyy (e.g. '01-Apr-2026')."""
    return d.strftime("%d-%b-%Y")


def quarter_start_date(fy_year: int, qtr: str) -> date:
    """Exact v10 quarter anchor dates: Q1=01-Apr-Y, Q2=01-Jul-Y, Q3=01-Oct-Y, Q4=01-Jan-(Y+1)."""
    q = (qtr or "Q1").strip().upper()
    if q == "Q1":
        return date(fy_year, 4, 1)
    if q == "Q2":
        return date(fy_year, 7, 1)
    if q == "Q3":
        return date(fy_year, 10, 1)
    return date(fy_year + 1, 1, 1)


def default_methodology_config() -> dict[str, Any]:
    """Return a mutable copy of the default RBI v10-FINAL methodology config."""
    return {
        "table_1a": [
            {**r, "weight_num": str(q2(Decimal(r["weight_pct"].rstrip("%"))))}
            for r in copy.deepcopy(TABLE_1A)
        ],
        "table_1b": [
            {**r, "weight_num": str(q2(Decimal(r["weight_pct"].rstrip("%"))))}
            for r in copy.deepcopy(TABLE_1B)
        ],
        "cutoff_low_max": "1.66",
        "cutoff_medium_max": "2.33",
        "matrix_cells": {
            "Cell A": {"inherent": "H", "control": "L", "code": "H", "label": "High Risk (H)", "cycle_months": 12},
            "Cell B": {"inherent": "H", "control": "M", "code": "VH", "label": "Very High Risk (VH)", "cycle_months": 12},
            "Cell C": {"inherent": "H", "control": "H", "code": "EH", "label": "Extremely High Risk (EH)", "cycle_months": 12},
            "Cell D": {"inherent": "M", "control": "L", "code": "M", "label": "Medium Risk (M)", "cycle_months": 24},
            "Cell E": {"inherent": "M", "control": "M", "code": "H", "label": "High Risk (H)", "cycle_months": 12},
            "Cell F": {"inherent": "M", "control": "H", "code": "VH", "label": "Very High Risk (VH)", "cycle_months": 12},
            "Cell G": {"inherent": "L", "control": "L", "code": "L", "label": "Low Risk (L)", "cycle_months": 36},
            "Cell H": {"inherent": "L", "control": "M", "code": "M", "label": "Medium Risk (M)", "cycle_months": 24},
            "Cell I": {"inherent": "L", "control": "H", "code": "H", "label": "High Risk (H)", "cycle_months": 12},
        },
    }


def _fmt_weight_pct(val: Decimal) -> str:
    q = q2(val)
    if q == q.to_integral_value():
        return f"{int(q)}%"
    return f"{q.normalize()}%"


def _build_score_ranges(low_max: Decimal, med_max: Decimal) -> list[dict[str, str]]:
    lo = q2(low_max)
    med = q2(med_max)
    m_start = q2(lo + TWO_DP)
    h_start = q2(med + TWO_DP)
    return [
        {"range": f"1.00 - {lo:.2f}", "rating": "Low (L)", "code": "L"},
        {"range": f"{m_start:.2f} - {med:.2f}", "rating": "Medium (M)", "code": "M"},
        {"range": f"{h_start:.2f} - 3.00", "rating": "High (H)", "code": "H"},
    ]


def _build_matrix_rows(matrix_cells: dict[str, dict[str, Any]]) -> list[dict[str, Any]]:
    row_defs = [
        ("High Inherent Risk (H)", ["Cell A", "Cell B", "Cell C"]),
        ("Medium Inherent Risk (M)", ["Cell D", "Cell E", "Cell F"]),
        ("Low Inherent Risk (L)", ["Cell G", "Cell H", "Cell I"]),
    ]
    out: list[dict[str, Any]] = []
    for inh_label, cell_keys in row_defs:
        cells = []
        for ck in cell_keys:
            mc = matrix_cells[ck]
            cells.append({
                "cell": ck,
                "label": mc["label"],
                "code": mc["code"],
                "cycle_months": int(mc["cycle_months"]),
                "cycle": f"{int(mc['cycle_months'])} Months",
            })
        out.append({"inherent": inh_label, "cells": cells})
    return out


def v10_rating(
    score: Decimal,
    cutoff_low_max: Decimal | None = None,
    cutoff_medium_max: Decimal | None = None,
) -> str:
    s = q2(score)
    lo = q2(cutoff_low_max) if cutoff_low_max is not None else Decimal("1.66")
    med = q2(cutoff_medium_max) if cutoff_medium_max is not None else Decimal("2.33")
    if s > med:
        return "H"
    if s > lo:
        return "M"
    return "L"


def v10_trend(curr: Decimal, prior_raw: str | None) -> str:
    """Exact v10 Col N / Col V formula."""
    if prior_raw is None or str(prior_raw).strip() == "":
        return "New / Baseline"
    prev = q2(Decimal(str(prior_raw)))
    c = q2(curr)
    if c > prev:
        return "Increasing"
    if c < prev:
        return "Decreasing"
    return "Stable"


def v10_weighted_score(scores: dict[int, int], weights: dict[int, Decimal]) -> Decimal:
    total = Decimal("0.00")
    for pnum, wt in weights.items():
        val = int(scores[pnum])
        if val not in (1, 2, 3):
            raise ValueError(f"Parameter P{pnum} score must be 1, 2, or 3; got {val}.")
        total += Decimal(val) * (wt / HUNDRED)
    return total.quantize(TWO_DP, rounding=ROUND_HALF_UP)


def v10_escalation_text(composite: str, inh_trend: str, ctl_trend: str) -> tuple[bool, str]:
    """Exact v10 Col X formula."""
    if composite == "EH":
        return False, "Cell C - Immediate Audit & Top Mgmt Monitoring"
    if composite == "VH" and (inh_trend == "Increasing" or ctl_trend == "Increasing"):
        return True, "ESCALATED: Treat as Cell C Urgency (100% Testing)"
    return False, "Standard Matrix Treatment"


def v10_sampling_text(composite: str, escalated: bool) -> str:
    """Exact v10 Col AA formula."""
    if composite == "EH" or (composite == "VH" and escalated):
        return "100% Testing | 1.50x Base Man-Days"
    if composite == "VH":
        return "25% Sample (Min 30, Max 100) | 1.25x Base Man-Days"
    if composite == "H":
        return "15% Sample (Min 25, Max 60) | 1.00x Base Man-Days"
    if composite == "M":
        return "10% Sample (Min 15, Max 40) | 0.85x Base Man-Days"
    return "5% Sample + Surprise Check | 0.70x Base Man-Days"


def cycle_rule_note(active_fy: str) -> str:
    return (
        f"{active_fy} Active: Repeats every 6 yrs "
        "(Yr1:12 | Yr2:12+24 | Yr3:12+36 | Yr4:12+24 | Yr5:12 | Yr6:12+24+36) "
        "per entity Discovery FY & Ledger status."
    )


def compute_base_ledger_period(
    discovery_year: int,
    cycle_months: int,
    qtr: str,
    target_year: int,
) -> str:
    """Exact v10 Audit_Period_Ledger cell formula without status override."""
    offset = target_year - discovery_year
    if offset < 0:
        return "—"
    due = (
        cycle_months == 12
        or (cycle_months == 24 and offset % 2 == 1)
        or (cycle_months == 36 and offset % 3 == 2)
    )
    if not due:
        return "—"

    disc_start = date(discovery_year, 4, 1)
    q_start = quarter_start_date(target_year, qtr)
    p_end = q_start - timedelta(days=1)
    # FY 2627 baseline entities track full historical lookback cycles without stubbing;
    # newly discovered entities (FY 2728+) start strictly from 01-Apr-{discovery_year}.
    if discovery_year == 2026:
        p_start = edate(q_start, -cycle_months)
        return f"{fmt_date(p_start)} to {fmt_date(p_end)}"

    if p_end < disc_start:
        stub_end = edate(q_start, 3) - timedelta(days=1)
        return f"{fmt_date(disc_start)} to {fmt_date(stub_end)}"

    p_start = max(disc_start, edate(q_start, -cycle_months))
    return f"{fmt_date(p_start)} to {fmt_date(p_end)}"


def compute_ledger_row(
    discovery_year: int,
    cycle_months: int,
    qtr: str,
    active_fy: str,
    execution_status: str,
) -> dict[str, str]:
    """Compute all 12 FY cells (FY 2627..FY 3738) applying Completed & Deferred rules."""
    status = (execution_status or "Planned").strip()
    active_year = fy_start_year(active_fy)
    cells: dict[str, str] = {}
    prev_cell = "—"

    for fy_label, y in zip(FY_OPTIONS, FY_START_YEARS, strict=True):
        base = compute_base_ledger_period(discovery_year, cycle_months, qtr, y)
        # Apply active FY status override
        if y == active_year and base != "—" and status == "Completed":
            cell_val = f"Completed ({base})"
        # If prior FY (which equals active_fy) was Deferred and had a review period, carry forward into next FY
        elif (y == active_year + 1) and status == "Deferred" and prev_cell != "—":
            prev_clean = prev_cell.replace("CARRIED FORWARD: ", "")
            prev_start = prev_clean.split(" to ", 1)[0]
            cell_val = f"CARRIED FORWARD: {prev_start} to 31-Mar-{y}"
        else:
            cell_val = base
        cells[fy_label] = cell_val
        prev_cell = cell_val

    return cells


def compute_v10_workbook(
    rows: list[dict[str, Any]],
    active_fy: str = DEFAULT_ACTIVE_FY,
    config: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Compute all 4 v10 workbook sheets from the entity rows and dynamic methodology config."""
    if active_fy not in FY_OPTIONS:
        active_fy = DEFAULT_ACTIVE_FY
    active_year = fy_start_year(active_fy)

    cfg = config if config is not None else default_methodology_config()
    t1a = cfg["table_1a"]
    t1b = cfg["table_1b"]
    low_max = q2(Decimal(str(cfg["cutoff_low_max"])))
    med_max = q2(Decimal(str(cfg["cutoff_medium_max"])))
    matrix_cells = cfg["matrix_cells"]

    inh_weights = {int(r["param_number"]): q2(Decimal(str(r["weight_num"]))) for r in t1a}
    ctl_weights = {int(r["param_number"]): q2(Decimal(str(r["weight_num"]))) for r in t1b}
    pair_to_cell: dict[tuple[str, str], tuple[str, str, int]] = {
        (str(mc["inherent"]), str(mc["control"])): (
            ck.replace("Cell ", ""),
            str(mc["code"]),
            int(mc["cycle_months"]),
        )
        for ck, mc in matrix_cells.items()
    }

    universe_out: list[dict[str, Any]] = []
    ledger_out: list[dict[str, Any]] = []
    annual_plan_out: list[dict[str, Any]] = []

    rating_counts = {"EH": 0, "VH": 0, "H": 0, "M": 0, "L": 0}
    fy_counts: dict[str, int] = {}
    aap_seq_counter = 0

    for raw in rows:
        seq = int(raw["seq"])
        disc_fy = str(raw.get("discovery_fy") or "FY 2627").strip().upper()
        disc_year = fy_start_year(disc_fy)
        ent_id = entity_id_for(disc_fy, seq)
        entity_name = str(raw["entity_name"]).strip()
        target_qtr = str(raw.get("target_qtr") or "Q1").strip().upper()
        if target_qtr not in QUARTER_OPTIONS:
            target_qtr = "Q1"
        exec_status = str(raw.get("execution_status") or "Planned").strip()
        if exec_status not in LEDGER_STATUS_OPTIONS:
            exec_status = "Planned"

        inh_scores = {p: int(raw[f"p{p}"]) for p in (8, 2, 6, 3, 9)}
        ctl_scores = {p: int(raw[f"p{p}"]) for p in (1, 4, 5, 7)}

        inh_score = v10_weighted_score(inh_scores, inh_weights)
        ctl_score = v10_weighted_score(ctl_scores, ctl_weights)
        inh_rating = v10_rating(inh_score, cutoff_low_max=low_max, cutoff_medium_max=med_max)
        ctl_rating = v10_rating(ctl_score, cutoff_low_max=low_max, cutoff_medium_max=med_max)

        prior_inh = raw.get("prior_inh")
        prior_ctl = raw.get("prior_ctl")
        inh_trend = v10_trend(inh_score, prior_inh)
        ctl_trend = v10_trend(ctl_score, prior_ctl)

        cell_letter, composite, cycle_months = pair_to_cell.get(
            (inh_rating, ctl_rating),
            RISK_EXPOSURE_MATRIX[(inh_rating, ctl_rating)],
        )
        escalated, esc_label = v10_escalation_text(composite, inh_trend, ctl_trend)
        sampling_rule = v10_sampling_text(composite, escalated)
        next_qtr = target_qtr if target_qtr in QUARTER_OPTIONS else "Q1"

        ledger_cells = compute_ledger_row(disc_year, cycle_months, next_qtr, active_fy, exec_status)
        active_cell = ledger_cells[active_fy]
        is_due = active_cell != "—" and not active_cell.startswith("Completed")

        aap_seq: int | None = None
        if is_due:
            aap_seq_counter += 1
            aap_seq = aap_seq_counter
            sched_qtr = "Q1" if active_cell.startswith("CARRIED FORWARD") else next_qtr
            guidance = f"{sampling_rule} [CELL C URGENCY]" if (composite == "EH" or escalated) else sampling_rule
            annual_plan_out.append({
                "aap_seq": aap_seq,
                "audit_id": audit_id_for(active_fy, seq),
                "entity_id": ent_id,
                "entity_name": entity_name,
                "scheduled_quarter": sched_qtr,
                "review_period": active_cell,
                "cycle_months": cycle_months,
                "cycle_label": f"{cycle_months} Months",
                "composite_rating": composite,
                "escalated": composite == "EH" or escalated,
                "guidance": guidance,
                "execution_status": exec_status,
            })

        rating_counts[composite] = rating_counts.get(composite, 0) + 1
        fy_counts[disc_fy] = fy_counts.get(disc_fy, 0) + 1

        universe_out.append({
            "seq": seq,
            "entity_id": ent_id,
            "entity_name": entity_name,
            "discovery_fy": disc_fy,
            "composite_rating": composite,
            "cycle_months": cycle_months,
            "cycle_label": f"{cycle_months} Months",
            "p8": inh_scores[8],
            "p2": inh_scores[2],
            "p6": inh_scores[6],
            "p3": inh_scores[3],
            "p9": inh_scores[9],
            "inherent_score": f"{inh_score:.2f}",
            "inherent_rating": inh_rating,
            "prior_inh": f"{q2(Decimal(str(prior_inh))):.2f}" if prior_inh not in (None, "") else "",
            "inherent_trend": inh_trend,
            "p1": ctl_scores[1],
            "p4": ctl_scores[4],
            "p5": ctl_scores[5],
            "p7": ctl_scores[7],
            "control_score": f"{ctl_score:.2f}",
            "control_rating": ctl_rating,
            "prior_ctl": f"{q2(Decimal(str(prior_ctl))):.2f}" if prior_ctl not in (None, "") else "",
            "control_trend": ctl_trend,
            "matrix_cell": f"Cell {cell_letter}",
            "matrix_letter": cell_letter,
            "escalated": escalated,
            "escalation_label": esc_label,
            "target_qtr": target_qtr,
            "next_qtr": next_qtr,
            "sampling_rule": sampling_rule,
            "aap_seq": aap_seq,
            "execution_status": exec_status,
            "active_fy_period": active_cell,
        })

        ledger_out.append({
            "seq": seq,
            "entity_id": ent_id,
            "entity_name": entity_name,
            "discovery_fy": disc_fy,
            "cycle_months": cycle_months,
            "cycle_qtr": f"{cycle_months}M | {next_qtr}",
            "cells": ledger_cells,
            "execution_status": exec_status,
        })

    return {
        "active_fy": active_fy,
        "active_start_year": active_year,
        "fy_options": FY_OPTIONS,
        "score_options": list(SCORE_OPTIONS),
        "quarter_options": list(QUARTER_OPTIONS),
        "status_options": list(LEDGER_STATUS_OPTIONS),
        "universe": universe_out,
        "methodology": {
            "table_1a": [
                {**r, "weight_pct": _fmt_weight_pct(Decimal(str(r["weight_num"])))}
                for r in t1a
            ],
            "table_1b": [
                {**r, "weight_pct": _fmt_weight_pct(Decimal(str(r["weight_num"])))}
                for r in t1b
            ],
            "cutoff_low_max": f"{low_max:.2f}",
            "cutoff_medium_max": f"{med_max:.2f}",
            "score_ranges": _build_score_ranges(low_max, med_max),
            "matrix_rows": _build_matrix_rows(matrix_cells),
            "matrix_cells": matrix_cells,
            "active_fy": active_fy,
            "active_start_year": active_year,
            "cycle_rule_note": cycle_rule_note(active_fy),
            "summary": {
                "rating_counts": rating_counts,
                "total_entities": len(universe_out),
                "fy_counts": fy_counts,
                "active_plan_due": len(annual_plan_out),
            },
        },
        "annual_plan": {
            "active_fy": active_fy,
            "period_label": f"Apr {active_year} to Mar {active_year + 1}",
            "total_due": len(annual_plan_out),
            "cycle_rule_note": cycle_rule_note(active_fy),
            "rows": annual_plan_out,
        },
        "ledger": {
            "active_fy": active_fy,
            "fy_options": FY_OPTIONS,
            "rows": ledger_out,
        },
    }
