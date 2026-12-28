"""Live PostgreSQL Audit Analytics & Guided Workflow Engine for PRAMAAN AI.

Answers operational questions ("how many audit plans are executed?", "show open H observations",
"give me a full overview", "guide me through PRAMAAN") directly from live PostgreSQL tables
with ZERO hallucination, exact record citations, and contextual follow-up prompts.
"""
from __future__ import annotations

import difflib
import re
from typing import Any

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time_utils import ist_today
from app.models.foundation import DomainWhitelist, User
from app.models.modules import (
    MasterCause,
    MasterChecklistTemplate,
    MasterControl,
    MasterIndentTemplate,
    MasterRisk,
    StandardClause,
)
from app.models.rbia import (
    ActionPlan,
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    EntityRiskAssessment,
    Observation,
    RbiaMethodology,
)

_CANONICAL_TERMS = (
    "annual", "audit", "audits", "plans", "executed", "execution", "observations",
    "severity", "findings", "overdue", "action", "pending", "remediation", "policy",
    "entities", "unaudited", "branches", "methodology", "methodologies", "assessment",
    "assessments", "library", "controls", "recent", "ceiling", "kickoff", "overview",
    "nomination", "templates", "causes", "risks",
)
_QUERY_VERBS = (
    "how many", "count", "list", "show", "open", "overdue", "summary", "total", "all",
    "which", "records", "kitne", "kitna", "kaunse", "dikhao", "batao",
)


def _fuzzy_normalize_query(q: str) -> str:
    """Correct minor single/double-character typos in audit domain terms."""
    out: list[str] = []
    for tok in q.split(" "):
        clean = tok.strip("?!.,;:()[]")
        if len(clean) >= 5 and clean.isalpha() and clean not in _CANONICAL_TERMS:
            if clean in ("executive", "camera", "insurance", "controller", "prediction", "tournament", "restaurant", "comparison"):
                out.append(tok)
                continue
            matches = difflib.get_close_matches(clean, _CANONICAL_TERMS, n=1, cutoff=0.78)
            if matches:
                out.append(matches[0])
                continue
        out.append(tok)
    return " ".join(out)


def _norm(q: str) -> str:
    return re.sub(r"\s+", " ", (q or "").lower()).strip()


def _has_any(q: str, *phrases: str) -> bool:
    return any(p in q for p in phrases)


def _src(num: int, stype: str, ref: str, origin: str, title: str, excerpt: str) -> dict[str, Any]:
    return {
        "citation_num": num,
        "source_type": stype,
        "source_ref": ref,
        "origin": origin,
        "title": title,
        "excerpt": excerpt,
        "relevance_pct": 100,
        "matched_terms": ["live_db_query"],
        "exact_id_match": True,
        "chunk_index": 0,
    }


async def _answer_audit_plans(session: AsyncSession) -> dict[str, Any]:
    plans = (await session.execute(select(AnnualAuditPlan).order_by(AnnualAuditPlan.id))).scalars().all()
    audits = (await session.execute(select(Audit).order_by(Audit.id))).scalars().all()
    entities = {e.id: e.entity_name for e in (await session.execute(select(AuditEntity))).scalars().all()}

    plan_by_status: dict[str, int] = {}
    for p in plans:
        st = (p.status or "UNKNOWN").upper()
        plan_by_status[st] = plan_by_status.get(st, 0) + 1

    audit_by_status: dict[str, int] = {}
    for a in audits:
        st = (a.status or "UNKNOWN").upper()
        audit_by_status[st] = audit_by_status.get(st, 0) + 1

    executed_audits = [a for a in audits if (a.status or "").upper() == "FINALIZED"]
    in_progress_audits = [a for a in audits if (a.status or "").upper() in ("SCOPING", "FIELDWORK", "DRAFT_REPORT")]
    planned_only = [p for p in plans if (p.status or "").upper() == "PLANNED"]
    total_plans = len(plans)
    launched_count = len(audits)
    exec_pct = round((len(executed_audits) / total_plans) * 100) if total_plans else 0

    lines = [
        "### Executive Summary",
        (
            f"Out of **{total_plans}** annual audit plan(s), **{launched_count}** audit engagement(s) have been launched: "
            f"**{len(executed_audits)}** finalized (**{exec_pct}%** execution), "
            f"**{len(in_progress_audits)}** currently active (`SCOPING` / `FIELDWORK` / `DRAFT_REPORT`), and **{len(planned_only)}** still in `PLANNED` status."
        ),
        "",
        "### Audit Plan Status Breakdown",
        "| Metric | Count |",
        "| --- | --- |",
        f"| Total Annual Audit Plans (`PLN-*`) | **{total_plans}** |",
    ]
    for st, cnt in sorted(plan_by_status.items()):
        lines.append(f"| Plans in `{st}` | **{cnt}** |")
    lines.append(f"| Total Launched Audits (`AUD-*`) | **{launched_count}** |")
    for st, cnt in sorted(audit_by_status.items()):
        lines.append(f"| Audits in `{st}` | **{cnt}** |")

    if plans:
        lines.extend([
            "",
            "### Annual Audit Plans Detail",
            "| Plan ID | Entity | FY | Quarter | Tier | Status |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for p in plans[:12]:
            ename = entities.get(p.entity_id, f"Entity #{p.entity_id}")
            lines.append(f"| `{p.display_id}` | {ename} | {p.financial_year} | {p.planned_quarter} | `{p.plan_tier}` | `{p.status}` |")

    if audits:
        lines.extend([
            "",
            "### Launched Audit Engagements",
            "| Audit ID | Entity | Title | Status | Rating |",
            "| --- | --- | --- | --- | --- |",
        ])
        for a in audits[:12]:
            ename = entities.get(a.entity_id, f"Entity #{a.entity_id}")
            lines.append(
                f"| `{a.display_id}` | {ename} | {a.audit_title} | `{a.status}` | `{a.report_rating or 'DRAFT'}` |"
            )

    lines.extend([
        "",
        "### Where to Act Next",
        "- Launch remaining planned audits from **Planning → 4. Matrix & Plan** (`/planning`).",
        "- Track fieldwork, checklists, and finalization inside **Audits** (`/audits`).",
    ])

    sources = [
        _src(1, "PLAN", "annual_audit_plans", "Live PostgreSQL · annual_audit_plans", "Annual Audit Plans", f"{total_plans} plans: {plan_by_status}"),
        _src(2, "AUDIT", "audits", "Live PostgreSQL · audits", "Audit Engagements", f"{launched_count} audits: {audit_by_status}"),
    ]
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": sources,
        "follow_ups": [
            "Show all open observations",
            "Which action plans are overdue?",
            "How many auditable entities are there?",
            "Give me a full bank audit overview",
        ],
    }


async def _answer_observations(session: AsyncSession, q: str) -> dict[str, Any]:
    obs = (await session.execute(select(Observation).order_by(Observation.id.desc()))).scalars().all()
    today = ist_today()
    want_high = _has_any(q, "high", "severe", "h-rated", "h rated")
    want_open = "open" in q

    filtered = obs
    if want_high:
        filtered = [o for o in filtered if (o.severity or "").upper() == "H"]
    if want_open:
        filtered = [o for o in filtered if (o.status or "").upper() != "VERIFIED_CLOSED"]

    sev_counts = {"H": 0, "M": 0, "L": 0}
    status_counts: dict[str, int] = {}
    overdue = 0
    for o in obs:
        s = (o.severity or "L").upper()
        if s in sev_counts:
            sev_counts[s] += 1
        st = (o.status or "OPEN").upper()
        status_counts[st] = status_counts.get(st, 0) + 1
        if st != "VERIFIED_CLOSED" and o.due_date and o.due_date < today:
            overdue += 1

    lines = [
        "### Executive Summary",
        (
            f"There are **{len(obs)}** total observation(s) in PRAMAAN: "
            f"**{sev_counts['H']} High (H)**, **{sev_counts['M']} Medium (M)**, and **{sev_counts['L']} Low (L)**. "
            f"**{overdue}** open observation(s) are currently past their due date."
        ),
        "",
        "### Status Breakdown",
        "| Status | Count |",
        "| --- | --- |",
    ]
    for st, cnt in sorted(status_counts.items()):
        lines.append(f"| `{st}` | **{cnt}** |")

    if filtered:
        lines.extend([
            "",
            f"### Matching Observations ({len(filtered)})",
            "| ID | Severity | Title | Status | Due Date | Owner |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for o in filtered[:15]:
            lines.append(
                f"| `{o.display_id}` | `{o.severity}` | {o.title} | `{o.status}` | {o.due_date or '—'} | {o.observation_owner_email} |"
            )

    lines.extend([
        "",
        "### Where to Act Next",
        "- Manage remediation status, RCA, and audit reports in **Findings** (`/findings`).",
    ])

    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "OBSERVATION", "observations", "Live PostgreSQL · observations", "Observations Register", f"Total {len(obs)} (H={sev_counts['H']}, M={sev_counts['M']}, L={sev_counts['L']}, overdue={overdue})")],
        "follow_ups": [
            "Which action plans are overdue?",
            "How many audit plans are executed?",
            "Give me a full bank audit overview",
        ],
    }


async def _answer_actions(session: AsyncSession, q: str) -> dict[str, Any]:
    acts = (await session.execute(select(ActionPlan).order_by(ActionPlan.target_date.asc()))).scalars().all()
    today = ist_today()
    overdue = [a for a in acts if (a.status or "").upper() != "VERIFIED_CLOSED" and a.target_date and a.target_date < today]
    open_acts = [a for a in acts if (a.status or "").upper() != "VERIFIED_CLOSED"]
    closed_acts = [a for a in acts if (a.status or "").upper() == "VERIFIED_CLOSED"]

    show = overdue if "overdue" in q else (open_acts if ("open" in q or "pending" in q) else acts)

    lines = [
        "### Executive Summary",
        (
            f"PRAMAAN tracks **{len(acts)}** action plan(s): **{len(open_acts)}** open/active, "
            f"**{len(closed_acts)}** closed, and **{len(overdue)}** overdue (past target date as of `{today}` IST)."
        ),
        "",
        "| Metric | Count |",
        "| --- | --- |",
        f"| Total Action Plans | **{len(acts)}** |",
        f"| Open / In Progress | **{len(open_acts)}** |",
        f"| Closed | **{len(closed_acts)}** |",
        f"| Overdue | **{len(overdue)}** |",
    ]
    if show:
        lines.extend([
            "",
            f"### Action Plans ({len(show)})",
            "| ID | Action | Status | Target Date | Owner |",
            "| --- | --- | --- | --- | --- |",
        ])
        for a in show[:15]:
            lines.append(
                f"| `{a.display_id}` | {a.action_description[:70]} | `{a.status}` | {a.target_date} | {a.action_owner_email} |"
            )
    elif "overdue" in q:
        lines.append("\nNo action plans are currently overdue.")

    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "ACTION_PLAN", "action_plans", "Live PostgreSQL · action_plans", "Action Plans Register", f"Total={len(acts)}, open={len(open_acts)}, overdue={len(overdue)}")],
        "follow_ups": [
            "Show open High-severity observations",
            "How many audit plans are executed?",
            "Give me a full bank audit overview",
        ],
    }


async def _answer_entities(session: AsyncSession) -> dict[str, Any]:
    ents = (await session.execute(select(AuditEntity).order_by(AuditEntity.id))).scalars().all()
    by_type: dict[str, int] = {}
    unaudited = [e for e in ents if e.last_closed_audit_date is None]
    crit_it = [e for e in ents if e.is_critical_it]
    fraud = [e for e in ents if e.is_fraud_prone]
    for e in ents:
        by_type[e.entity_type] = by_type.get(e.entity_type, 0) + 1

    lines = [
        "### Executive Summary",
        (
            f"There are **{len(ents)}** auditable entities registered: "
            f"**{len(unaudited)}** unaudited, **{len(crit_it)}** critical IT, and **{len(fraud)}** fraud-prone."
        ),
        "",
        "| Entity Type | Count |",
        "| --- | --- |",
    ]
    for t, c in sorted(by_type.items()):
        lines.append(f"| `{t}` | **{c}** |")

    if ents:
        lines.extend([
            "",
            "### Registered Entities",
            "| ID | Name | Type | Last Closed Audit | Flags |",
            "| --- | --- | --- | --- | --- |",
        ])
        for e in ents[:15]:
            flags = [f for f, v in [("IT", e.is_critical_it), ("AML", e.is_aml_cft), ("Fraud", e.is_fraud_prone), ("Outsourced", e.is_outsourced)] if v]
            lines.append(f"| `{e.display_id}` | {e.entity_name} | `{e.entity_type}` | {e.last_closed_audit_date or 'UNAUDITED'} | {', '.join(flags) or '—'} |")

    lines.append("\nManage entities in **Planning → 1. Entities** (`/entities`).")
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "ENTITY", "audit_entities", "Live PostgreSQL · audit_entities", "Audit Universe", f"{len(ents)} entities, {len(unaudited)} unaudited")],
        "follow_ups": [
            "How many audit plans are executed?",
            "What is our bank policy for audit frequency cycles?",
            "Give me a full bank audit overview",
        ],
    }


async def _answer_library_counts(session: AsyncSession) -> dict[str, Any]:
    counts = {
        "Causes (CAU)": (await session.execute(select(func.count(MasterCause.id)))).scalar_one(),
        "Risks (RSK)": (await session.execute(select(func.count(MasterRisk.id)))).scalar_one(),
        "Controls (CTR)": (await session.execute(select(func.count(MasterControl.id)))).scalar_one(),
        "Indent Templates (IND)": (await session.execute(select(func.count(MasterIndentTemplate.id)))).scalar_one(),
        "Checklist Templates (CHK)": (await session.execute(select(func.count(MasterChecklistTemplate.id)))).scalar_one(),
        "Standard Clauses (STD)": (await session.execute(select(func.count(StandardClause.id)))).scalar_one(),
    }
    total = sum(counts.values())
    lines = [
        "### Executive Summary",
        f"Your PRAMAAN **Library** currently holds **{total:,}** reusable records across causes, risks, controls, templates, and regulatory clauses.",
        "",
        "| Module | Records |",
        "| --- | --- |",
    ]
    for k, v in counts.items():
        lines.append(f"| {k} | **{v:,}** |")
    lines.append("\nBrowse and filter by Domain A–Z inside **Libraries → Library** (`/universes`).")
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "LIBRARY", "master_*", "Live PostgreSQL · Master Universes", "Library Summary", f"{total:,} total records")],
        "follow_ups": [
            "What are the controls for stale privileged accounts in CBS?",
            "What does RBI say about digital payment security controls?",
            "Give me a full bank audit overview",
        ],
    }


async def _answer_policy(session: AsyncSession) -> dict[str, Any]:
    pol = (await session.execute(text("SELECT * FROM bank_policy_config ORDER BY version DESC LIMIT 1"))).mappings().first()
    if not pol:
        return {
            "answer": "### Bank Policy Config\n\nNo policy configuration record exists yet in `bank_policy_config`. Configure one under **Admin → Bank Policies** (`/admin/policies`).",
            "provider": "pramaan-live-db-analyst",
            "grounding": "HIGH",
            "unverified_citations": [],
            "sources": [],
            "follow_ups": ["Give me a full bank audit overview"],
        }
    lines = [
        "### Executive Summary",
        f"Active policy is **v{pol['version']}** for **{pol['bank_name']}** (domain `{pol['primary_domain']}`).",
        "",
        "| Setting | Value |",
        "| --- | --- |",
        f"| Risk Cutoffs (`low_max` / `medium_max` / `high_max`) | `{pol['low_max']}` / `{pol['medium_max']}` / `{pol['high_max']}` |",
        f"| Audit Cycle — High / EH / VH | **{pol['freq_eh_vh_h_months']} months** |",
        f"| Audit Cycle — Medium | **{pol['freq_medium_months']} months** |",
        f"| Audit Cycle — Low | **{pol['freq_low_months']} months** |",
        f"| Regulatory Ceiling (RBI) | **{pol['regulatory_ceiling_months']} months** |",
        f"| OTP TTL | **{pol['otp_ttl_minutes']} min** |",
        f"| Session Timeout | **{pol['session_timeout_minutes']} min** |",
        "",
        "Update policy settings inside **Admin → Bank Policies** (`/admin/policies`).",
    ]
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "POLICY", f"POLICY-v{pol['version']}", "Live PostgreSQL · bank_policy_config", f"{pol['bank_name']} Policy", f"v{pol['version']} live config")],
        "follow_ups": [
            "How many audit plans are executed?",
            "How many auditable entities are there?",
            "Give me a full bank audit overview",
        ],
    }


async def _answer_overview(session: AsyncSession) -> dict[str, Any]:
    entities = (await session.execute(select(func.count(AuditEntity.id)))).scalar_one()
    methodologies = (await session.execute(select(func.count(RbiaMethodology.id)))).scalar_one()
    eras = (await session.execute(select(func.count(EntityRiskAssessment.id)))).scalar_one()
    plans = (await session.execute(select(func.count(AnnualAuditPlan.id)))).scalar_one()
    audits = (await session.execute(select(Audit))).scalars().all()
    done_audits = sum(1 for a in audits if (a.status or "").upper() in ("FINALIZED", "COMPLETED", "CLOSED"))
    obs = (await session.execute(select(Observation))).scalars().all()
    open_obs = sum(1 for o in obs if (o.status or "").upper() != "VERIFIED_CLOSED")
    high_obs = sum(1 for o in obs if (o.severity or "").upper() == "H")
    acts = (await session.execute(select(ActionPlan))).scalars().all()
    open_acts = sum(1 for a in acts if (a.status or "").upper() != "VERIFIED_CLOSED")
    users = (await session.execute(select(func.count(User.id)))).scalar_one()
    domains = (await session.execute(select(func.count(DomainWhitelist.id)))).scalar_one()
    ctr_cnt = (await session.execute(select(func.count(MasterControl.id)))).scalar_one()

    lines = [
        "### Full PRAMAAN Bank Audit Overview",
        "Live snapshot queried directly from PostgreSQL (zero estimates, zero cached guesses):",
        "",
        "| Area | Live Metric | Navigate |",
        "| --- | --- | --- |",
        f"| Auditable Entities | **{entities}** | `/entities` |",
        f"| RBIA Methodologies | **{methodologies}** | `/methodology` |",
        f"| Risk Assessments (ERA) | **{eras}** | `/risk-assessment` |",
        f"| Annual Audit Plans | **{plans}** | `/planning` |",
        f"| Audits Launched / Finalized | **{len(audits)}** launched, **{done_audits}** finalized | `/audits` |",
        f"| Observations | **{len(obs)}** total (**{open_obs}** open, **{high_obs}** High) | `/findings` |",
        f"| Action Plans | **{len(acts)}** total (**{open_acts}** open) | `/findings` |",
        f"| Library Controls | **{ctr_cnt:,}** | `/universes` |",
        f"| Users & Whitelisted Domains | **{users}** users, **{domains}** domain(s) | `/admin/users` |",
        "",
        "### Recommended Next Step",
        "- Ask **\"How many audit plans are executed?\"** or **\"Show open High-severity observations\"** to drill down.",
    ]
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "OVERVIEW", "LIVE_DB_SNAPSHOT", "Live PostgreSQL · All Modules", "PRAMAAN Live Snapshot", f"entities={entities}, plans={plans}, audits={len(audits)}, obs={len(obs)}")],
        "follow_ups": [
            "How many audit plans are executed?",
            "Show open High-severity observations",
            "Which action plans are overdue?",
            "Guide me through the full RBIA workflow",
        ],
    }


def _answer_guide() -> dict[str, Any]:
    lines = [
        "### PRAMAAN End-to-End RBIA Workflow Guide",
        "Follow these steps in order to run a complete RBI-aligned internal audit:",
        "",
        "1. **Admin Setup (`/admin/users`, `/admin/policies`)** — Whitelist bank domains, provision Tier 1 users, and verify risk cutoffs & audit cycles in Bank Policies.",
        "2. **Step 1 · Entities (`/entities`)** — Register branches, IT systems, and business units (`ENT-*`).",
        "3. **Step 2 · Methodology (`/methodology`)** — Configure the 9 RBI Para 22 parameter weights (`100.00%` total), upload ACB minutes PDF, and lock the methodology (`MTH-*`).",
        "4. **Step 3 · Risk Assessment (`/risk-assessment`)** — Score each entity on all 9 parameters (`ERA-*`) against the locked methodology.",
        "5. **Step 4 · Matrix & Plan (`/planning`)** — View the 3×3 Risk Exposure Matrix (Cells A–I) and auto-generate the Annual Audit Plan (`PLN-*`).",
        "6. **Audits Execution (`/audits`)** — Launch audits (`AUD-*`), map scope risks, raise evidence indents (`IND-*`), complete checklists (`CHK-*`), and finalize ratings.",
        "7. **Findings & Remediation (`/findings`)** — Raise H/M/L observations (`OBS-*`), track action plans (`ACT-*`) & RCAs, and export PDF/DOCX/PPTX reports.",
        "8. **Libraries (`/universes`)** — Browse 6,500+ Causes, Risks, Controls, Indent & Checklist templates (Domains A–Z) and map regulatory clauses.",
        "",
        "### What You Can Ask Me Anytime",
        "- **Live Metrics:** *\"How many audit plans are executed?\"*, *\"Which action plans are overdue?\"*, *\"Give me a full overview.\"*",
        "- **Exact Records:** Paste any ID like `OBS-2026-000000001` or `AUD-2026-000000001`.",
        "- **RBI Circulars & Controls:** *\"What does RBI say about digital payment security controls?\"*",
        "- **Audit Conflicts:** Switch to the **Discrepancy Checker** to scan an audit for conflicting INR figures or dates.",
    ]
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "GUIDE", "PRAMAAN_WORKFLOW", "PRAMAAN Built-In Guide", "End-to-End RBIA Workflow", "8-step guided lifecycle across Planning, Audits, Findings, Libraries, and Admin.")],
        "follow_ups": [
            "Give me a full bank audit overview",
            "How many audit plans are executed?",
            "Show open High-severity observations",
            "How many records are in the Library?",
        ],
    }


async def _answer_exact_id(session: AsyncSession, did: str) -> dict[str, Any] | None:
    """Build a crisp, zero-repetition structured briefing for any exact PRAMAAN ID."""
    prefix = did[:3].upper()
    if prefix == "RSK":
        r = (await session.execute(select(MasterRisk).where(MasterRisk.display_id == did))).scalar_one_or_none()
        if not r:
            return None
        cau = (await session.execute(select(MasterCause).where(MasterCause.id == r.cause_id))).scalar_one_or_none() if r.cause_id else None
        ctrs = (await session.execute(select(MasterControl).where(MasterControl.risk_id == r.id).limit(5))).scalars().all()
        if not ctrs and r.cause_id:
            ctrs = (await session.execute(select(MasterControl).where(MasterControl.cause_id == r.cause_id).limit(5))).scalars().all()
        lines = [
            f"### Risk Profile · `{r.display_id}`",
            f"**{r.risk_event}** — a reusable risk entry in the PRAMAAN Library.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Risk ID | `{r.display_id}` |",
            f"| Risk Event | {r.risk_event} |",
            f"| Potential Consequence | {r.potential_consequence} |",
            f"| Risk Statement | {r.risk_statement} |",
            f"| Linked Cause | {f'`{cau.display_id}` — {cau.title} ({cau.category})' if cau else 'None linked'} |",
        ]
        if ctrs:
            lines.extend(["", "### Linked Controls"])
            for c in ctrs:
                lines.append(f"- `{c.display_id}` — **{c.control_title}** (`{c.control_type}` / `{c.automation_level}`)")
        return {
            "answer": "\n".join(lines),
            "provider": "pramaan-live-db-analyst",
            "grounding": "HIGH",
            "unverified_citations": [],
            "sources": [_src(1, "RSK", r.display_id, f"Library · Risk Register · {r.display_id}", r.risk_event, r.risk_statement)],
            "follow_ups": [
                f"Show details for {cau.display_id}" if cau else "How many records are in the Library?",
                f"Show details for {ctrs[0].display_id}" if ctrs else "Show open High-severity observations",
                "Give me a full bank audit overview",
            ],
        }

    if prefix == "CAU":
        c = (await session.execute(select(MasterCause).where(MasterCause.display_id == did))).scalar_one_or_none()
        if not c:
            return None
        rsks = (await session.execute(select(MasterRisk).where(MasterRisk.cause_id == c.id).limit(5))).scalars().all()
        ctrs = (await session.execute(select(MasterControl).where(MasterControl.cause_id == c.id).limit(5))).scalars().all()
        lines = [
            f"### Cause Profile · `{c.display_id}`",
            f"**{c.title}** — categorized under `{c.category}`.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Cause ID | `{c.display_id}` |",
            f"| Title | {c.title} |",
            f"| Category | `{c.category}` |",
            f"| Description | {c.description or '—'} |",
            f"| Status | `{c.status}` |",
        ]
        if rsks:
            lines.extend(["", "### Linked Risks"])
            for r in rsks:
                lines.append(f"- `{r.display_id}` — {r.risk_event}")
        if ctrs:
            lines.extend(["", "### Linked Controls"])
            for ct in ctrs:
                lines.append(f"- `{ct.display_id}` — {ct.control_title} (`{ct.control_type}`)")
        return {
            "answer": "\n".join(lines),
            "provider": "pramaan-live-db-analyst",
            "grounding": "HIGH",
            "unverified_citations": [],
            "sources": [_src(1, "CAU", c.display_id, f"Library · Cause Register · {c.display_id}", c.title, c.description or c.title)],
            "follow_ups": ["How many records are in the Library?", "Give me a full bank audit overview"],
        }

    if prefix == "CTR":
        ct = (await session.execute(select(MasterControl).where(MasterControl.display_id == did))).scalar_one_or_none()
        if not ct:
            return None
        cau = (await session.execute(select(MasterCause).where(MasterCause.id == ct.cause_id))).scalar_one_or_none() if ct.cause_id else None
        rsk = (await session.execute(select(MasterRisk).where(MasterRisk.id == ct.risk_id))).scalar_one_or_none() if ct.risk_id else None
        lines = [
            f"### Control Profile · `{ct.display_id}`",
            f"**{ct.control_title}** — `{ct.control_type}` / `{ct.automation_level}` control.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Control ID | `{ct.display_id}` |",
            f"| Title | {ct.control_title} |",
            f"| Type / Automation | `{ct.control_type}` / `{ct.automation_level}` |",
            f"| Description | {ct.control_description} |",
            f"| Linked Cause | {f'`{cau.display_id}` — {cau.title}' if cau else '—'} |",
            f"| Linked Risk | {f'`{rsk.display_id}` — {rsk.risk_event}' if rsk else '—'} |",
        ]
        return {
            "answer": "\n".join(lines),
            "provider": "pramaan-live-db-analyst",
            "grounding": "HIGH",
            "unverified_citations": [],
            "sources": [_src(1, "CTR", ct.display_id, f"Library · Control Register · {ct.display_id}", ct.control_title, ct.control_description)],
            "follow_ups": ["How many records are in the Library?", "Show open High-severity observations"],
        }

    if prefix == "OBS":
        o = (await session.execute(select(Observation).where(Observation.display_id == did))).scalar_one_or_none()
        if not o:
            return None
        aud = (await session.execute(select(Audit).where(Audit.id == o.audit_id))).scalar_one_or_none()
        acts = (await session.execute(select(ActionPlan).where(ActionPlan.observation_id == o.id))).scalars().all()
        lines = [
            f"### Observation · `{o.display_id}`",
            f"**{o.title}** — Severity `{o.severity}`, Status `{o.status}`.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Observation ID | `{o.display_id}` |",
            f"| Audit | {f'`{aud.display_id}` — {aud.audit_title}' if aud else f'#{o.audit_id}'} |",
            f"| Severity / Status | `{o.severity}` / `{o.status}` |",
            f"| Owner | {o.observation_owner_email} |",
            f"| Due Date | {o.due_date or '—'} |",
            f"| Condition | {o.criteria_condition} |",
            f"| Recommendation | {o.recommendation} |",
        ]
        if acts:
            lines.extend(["", "### Linked Action Plans"])
            for a in acts:
                lines.append(f"- `{a.display_id}` — {a.action_description} (`{a.status}`, target `{a.target_date}`)")
        return {
            "answer": "\n".join(lines),
            "provider": "pramaan-live-db-analyst",
            "grounding": "HIGH",
            "unverified_citations": [],
            "sources": [_src(1, "OBSERVATION", o.display_id, f"Findings · Observation · {o.display_id}", o.title, o.criteria_condition)],
            "follow_ups": ["Which action plans are overdue?", "Show open High-severity observations", "How many audit plans are executed?"],
        }

    if prefix == "AUD":
        a = (await session.execute(select(Audit).where(Audit.display_id == did))).scalar_one_or_none()
        if not a:
            return None
        ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == a.entity_id))).scalar_one_or_none()
        obs = (await session.execute(select(Observation).where(Observation.audit_id == a.id))).scalars().all()
        lines = [
            f"### Audit Engagement · `{a.display_id}`",
            f"**{a.audit_title}** — Status `{a.status}`, Rating `{a.report_rating or 'DRAFT'}`.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Audit ID | `{a.display_id}` |",
            f"| Entity | {f'`{ent.display_id}` — {ent.entity_name}' if ent else f'#{a.entity_id}'} |",
            f"| Status | `{a.status}` |",
            f"| Health Score / Rating | {a.control_health_score or 'PENDING'} / `{a.report_rating or 'DRAFT'}` |",
            f"| SPOC | {a.audit_spoc_email} |",
            f"| Observations Logged | **{len(obs)}** |",
        ]
        if obs:
            lines.extend(["", "### Observations in This Audit"])
            for o in obs:
                lines.append(f"- `{o.display_id}` (`{o.severity}` / `{o.status}`) — {o.title}")
        return {
            "answer": "\n".join(lines),
            "provider": "pramaan-live-db-analyst",
            "grounding": "HIGH",
            "unverified_citations": [],
            "sources": [_src(1, "AUDIT", a.display_id, f"Execution · Audit Engagement · {a.display_id}", a.audit_title, f"Status={a.status}, obs={len(obs)}")],
            "follow_ups": ["How many audit plans are executed?", "Show open High-severity observations"],
        }

    if prefix == "ENT":
        e = (await session.execute(select(AuditEntity).where(AuditEntity.display_id == did))).scalar_one_or_none()
        if not e:
            return None
        flags = [f for f, v in [("Critical IT", e.is_critical_it), ("AML/CFT", e.is_aml_cft), ("Fraud-Prone", e.is_fraud_prone), ("Outsourced", e.is_outsourced)] if v]
        lines = [
            f"### Entity Profile · `{e.display_id}`",
            f"**{e.entity_name}** — `{e.entity_type}` entity in the audit universe.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Entity ID | `{e.display_id}` |",
            f"| Type | `{e.entity_type}` |",
            f"| Business Activity | {e.business_activity} |",
            f"| Dept Head | {e.department_head_email} |",
            f"| Last Closed Audit | {e.last_closed_audit_date or 'UNAUDITED'} |",
            f"| Risk Flags | {', '.join(flags) or 'None'} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "ENTITY", e.display_id, f"Planning · Audit Entity · {e.display_id}", e.entity_name, e.business_activity)], "follow_ups": ["How many audit plans are executed?", "Which entities are nearing the 36-month ceiling?"]}

    if prefix == "PLN":
        p = (await session.execute(select(AnnualAuditPlan).where(AnnualAuditPlan.display_id == did))).scalar_one_or_none()
        if not p:
            return None
        ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == p.entity_id))).scalar_one_or_none()
        lines = [
            f"### Annual Audit Plan · `{p.display_id}`",
            f"**{ent.entity_name if ent else p.entity_id}** — `{p.status}` for {p.financial_year} ({p.planned_quarter}).",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Plan ID | `{p.display_id}` |",
            f"| Entity | {f'`{ent.display_id}` — {ent.entity_name}' if ent else f'#{p.entity_id}'} |",
            f"| Status / Tier | `{p.status}` / `{p.plan_tier}` |",
            f"| Cycle / Next Due | {p.cycle_months} months / {p.next_audit_due or '—'} |",
            f"| 100% Testing Required | {'Yes' if p.mandatory_100_pct_testing else 'No'} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "PLAN", p.display_id, f"Planning · Annual Audit Plan · {p.display_id}", ent.entity_name if ent else p.display_id, f"Status={p.status}, Q={p.planned_quarter}")], "follow_ups": ["How many audit plans are executed?", "Give me a full bank audit overview"]}

    if prefix == "ERA":
        er = (await session.execute(select(EntityRiskAssessment).where(EntityRiskAssessment.display_id == did))).scalar_one_or_none()
        if not er:
            return None
        ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == er.entity_id))).scalar_one_or_none()
        lines = [
            f"### Risk Assessment · `{er.display_id}`",
            f"**{ent.entity_name if ent else er.entity_id}** — Cell `{er.matrix_cell}` (`{er.composite_rating}`).",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| ERA ID | `{er.display_id}` |",
            f"| Entity / FY | {ent.entity_name if ent else er.entity_id} / {er.financial_year} |",
            f"| Inherent Score / Rating | {er.inherent_numeric_score} (`{er.inherent_rating}`) |",
            f"| Control Score / Rating | {er.control_numeric_score} (`{er.control_rating}`) |",
            f"| Matrix Cell / Composite | `{er.matrix_cell}` / `{er.composite_rating}` |",
            f"| 100% Testing Mandatory | {'Yes' if er.mandatory_100_pct_testing else 'No'} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "ERA", er.display_id, f"Planning · ERA · {er.display_id}", ent.entity_name if ent else er.display_id, f"Cell={er.matrix_cell}, Rating={er.composite_rating}")], "follow_ups": ["Show methodologies and ERAs", "How many audit plans are executed?"]}

    if prefix == "MTH":
        m = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.display_id == did))).scalar_one_or_none()
        if not m:
            return None
        lines = [
            f"### RBIA Methodology · `{m.display_id}`",
            f"**{m.name}** (v{m.version}) — Status `{m.status}`.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Methodology ID | `{m.display_id}` |",
            f"| Name / Version | {m.name} / v{m.version} |",
            f"| Status | `{m.status}` |",
            f"| ACB Ref | {m.acb_reference_number or '—'} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "METHODOLOGY", m.display_id, f"Planning · Methodology · {m.display_id}", m.name, f"v{m.version} {m.status}")], "follow_ups": ["Show methodologies and ERAs", "Give me a full bank audit overview"]}

    if prefix == "ACT":
        a = (await session.execute(select(ActionPlan).where(ActionPlan.display_id == did))).scalar_one_or_none()
        if not a:
            return None
        lines = [
            f"### Action Plan · `{a.display_id}`",
            f"**{a.action_description}** — Status `{a.status}`.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Action ID | `{a.display_id}` |",
            f"| Status | `{a.status}` |",
            f"| Owner / Dept | {a.action_owner_email} / {a.department} |",
            f"| Target Date | {a.target_date} |",
            f"| Management Comments | {a.management_comments or '—'} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "ACTION_PLAN", a.display_id, f"Findings · Action Plan · {a.display_id}", a.action_description[:80], a.action_description)], "follow_ups": ["Which action plans are overdue?", "Show open High-severity observations"]}

    if prefix == "STD":
        st = (await session.execute(select(StandardClause).where(StandardClause.display_id == did))).scalar_one_or_none()
        if not st:
            return None
        lines = [
            f"### Standard Clause · `{st.display_id}`",
            f"**{st.framework_name} {st.clause_number}** — {st.clause_title}.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Clause ID | `{st.display_id}` |",
            f"| Framework / Version | {st.framework_name} / {st.version} |",
            f"| Clause Number | `{st.clause_number}` |",
            f"| Requirement | {st.requirement_text} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "STANDARD", st.display_id, f"Crosswalk · Standard Clause · {st.display_id}", st.clause_title, st.requirement_text)], "follow_ups": ["How many records are in the Library?", "Give me a full bank audit overview"]}

    if prefix == "IND":
        it = (await session.execute(select(MasterIndentTemplate).where(MasterIndentTemplate.display_id == did))).scalar_one_or_none()
        if not it:
            return None
        lines = [
            f"### Indent Template · `{it.display_id}`",
            f"**{it.title}** — reusable evidence request template.",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Template ID | `{it.display_id}` |",
            f"| Title | {it.title} |",
            f"| Request Description | {it.request_description} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "IND_TPL", it.display_id, f"Library · Indent Template · {it.display_id}", it.title, it.request_description)], "follow_ups": ["How many records are in the Library?"]}

    if prefix == "CHK":
        ck = (await session.execute(select(MasterChecklistTemplate).where(MasterChecklistTemplate.display_id == did))).scalar_one_or_none()
        if not ck:
            return None
        lines = [
            f"### Checklist Template · `{ck.display_id}`",
            f"**{ck.step_title}** (`{ck.test_type}`).",
            "",
            "| Field | Details |",
            "| --- | --- |",
            f"| Checklist ID | `{ck.display_id}` |",
            f"| Step Title | {ck.step_title} |",
            f"| Test Type | `{ck.test_type}` |",
            f"| Procedure | {ck.test_procedure} |",
        ]
        return {"answer": "\n".join(lines), "provider": "pramaan-live-db-analyst", "grounding": "HIGH", "unverified_citations": [], "sources": [_src(1, "CHK_TPL", ck.display_id, f"Library · Checklist Template · {ck.display_id}", ck.step_title, ck.test_procedure)], "follow_ups": ["How many records are in the Library?"]}

    return None


_GREETING_RE = re.compile(
    r"^(?:hi+|hello+|hey+|hlo|hola|namaste|gm|gn|sup|what'?s\s+up|good\s+(?:morning|mrng|afternoon|aft|evening|evng|eve)|yo)"
    r"(?:\s+(?:there|again|pramaan|assistant|team|everyone|all|bot|friend|buddy|ji|bro))?[!.?,\s]*$",
    re.IGNORECASE,
)
_THANKS_RE = re.compile(
    r"^(?:ok+|okay|okie|okey|awesome|cool|great)?\s*"
    r"(?:thanks|thank\s*you|thank\s*u|thanku|thx|thnks|ty|tysm|tyvm|great(?:\s+job)?|awesome|cool|ok+|okay|okie|okey|got\s+it|nice|bye(?:\s+bye)?|goodbye|see\s+you|cya|ciao)"
    r"(?:\s+(?:so\s+much|a\s+lot|thanks|team|pramaan|assistant|buddy|bro|for\s+the\s+help))?[!.?,\s]*$",
    re.IGNORECASE,
)


def _answer_greeting(query: str) -> dict[str, Any]:
    low = (query or "").lower()
    if _THANKS_RE.match(low.strip()):
        msg = "You're welcome! Let me know anytime you want to check an audit, finding, plan, control, or RBI circular."
    elif "who are you" in low or "what are you" in low:
        msg = (
            "I'm **PRAMAAN AI**, your bank's local internal audit assistant. "
            "I only use **live data from your PRAMAAN database and indexed RBI circulars**—never outside knowledge or guesses—so every number and quote can be traced right back to its source."
        )
    else:
        msg = (
            "Hey! How can I help you today? I can pull **live numbers** from your database, look up any ID "
            "(like `RSK-2026-000001310` or `OBS-2026-000000001`), search **RBI circulars**, or walk you through the audit workflow."
        )
    return {
        "answer": msg,
        "provider": "pramaan-assistant",
        "grounding": "CONVERSATIONAL",
        "unverified_citations": [],
        "sources": [],
        "follow_ups": [
            "How many audit plans are executed?",
            "Give me a full bank audit overview",
            "Show open High-severity observations",
            "Guide me through the full RBIA workflow",
        ],
    }


async def try_answer_live_question(session: AsyncSession, query: str) -> dict[str, Any] | None:
    """Return a live DB analytics or guided response if the question matches; else None for RAG."""
    q = _norm(query)
    if not q:
        return None

    # Friendly human greetings, thanks, and identity questions (never trigger compliance error!)
    if _GREETING_RE.match(q) or _THANKS_RE.match(q) or _has_any(q, "who are you", "who r u", "what are you"):
        return _answer_greeting(q)

    # Exact display ID lookup -> crisp structured card with zero repetition
    id_match = re.search(r"\b([A-Z]{3}-\d{4}-\d{9})\b", (query or "").upper())
    if id_match:
        exact = await _answer_exact_id(session, id_match.group(1))
        if exact is not None:
            return exact
        return None

    # Apply light fuzzy typo healing only for intent routing
    qf = _fuzzy_normalize_query(q)

    if q.strip("?!. ") == "help" or _has_any(
        qf,
        "guide me", "how do i", "how to use", "how to start", "how to launch",
        "what can you do", "what can u do", "help me", "workflow", "steps to", "getting started",
    ):
        return _answer_guide()

    if _has_any(qf, "overview", "full summary", "bank summary", "status summary", "everything", "dashboard summary", "executive snapshot"):
        return await _answer_overview(session)

    if _has_any(
        qf,
        "audit plan", "plans are executed", "plan executed", "plans executed", "plan execution",
        "annual plan", "execution status", "how many plans", "how many audits",
        "kitne audits", "total audits", "planned audits", "launched audits",
        "finalized audits", "audits exist", "audits count", "pending launch",
        "plan is done", "engagements are wrapped up", "health check of audits",
    ):
        return await _answer_audit_plans(session)

    if _has_any(
        qf,
        "action plan", "overdue action", "pending action", "remediation",
        "missed deadlines", "delayed closures", "follow-up tasks",
    ):
        return await _answer_actions(session, qf)

    if _has_any(
        qf,
        "observation", "finding", "high severity", "high-severity",
        "unresolved issues", "open issues", "awaiting closure", "h m l", "h/m/l",
    ):
        if _has_any(qf, *_QUERY_VERBS, "unresolved", "awaiting", "h m l", "h/m/l"):
            return await _answer_observations(session, qf)

    if _has_any(qf, "entit", "branches", "unaudited", "haven't been audited", "need attention due to aging"):
        if _has_any(qf, *_QUERY_VERBS, "unaudited", "haven't been audited", "aging"):
            return await _answer_entities(session)

    if _has_any(qf, "policy", "cutoff", "frequency cycle", "otp ttl", "session timeout", "session expiry", "timeout settings", "max cycle rule", "regulatory max cycle"):
        if not _has_any(qf, "car insurance", "health insurance", "life insurance", "travel insurance", "bike insurance"):
            return await _answer_policy(session)

    if _has_any(qf, "library", "universe", "how many controls", "how many risks", "how many causes", "templates", "risk register size", "clauses are in our repository"):
        if _has_any(qf, *_QUERY_VERBS, "size", "store", "repository"):
            return await _answer_library_counts(session)

    if _has_any(qf, "methodolog", "mth-", "risk assessment", "matrix", "cell ", "locked frameworks") or re.search(r"\beras?\b", qf):
        return await _answer_methodologies_and_eras(session)

    if _has_any(qf, "ceiling", "36 month", "36-month", "overdue entity", "last closed audit"):
        return await _answer_ceiling_watch(session)

    if _has_any(qf, "kickoff", "knf", "blocker", "blk", "kra", "consequence", "zero stall", "zero-stall"):
        return await _answer_v21_workflows(session)

    if _has_any(qf, "audit log", "who did", "who touched", "recent activity", "recent log", "trail"):
        return await _answer_audit_logs(session)

    return None


async def _answer_methodologies_and_eras(session: AsyncSession) -> dict[str, Any]:
    mths = (await session.execute(select(RbiaMethodology).order_by(RbiaMethodology.id.desc()))).scalars().all()
    eras = (await session.execute(select(EntityRiskAssessment).order_by(EntityRiskAssessment.id.desc()))).scalars().all()
    entities = {e.id: e.entity_name for e in (await session.execute(select(AuditEntity))).scalars().all()}
    cell_counts: dict[str, int] = {}
    for er in eras:
        c = (er.matrix_cell or "?").upper()
        cell_counts[c] = cell_counts.get(c, 0) + 1

    lines = [
        "### Executive Summary",
        f"There are **{len(mths)}** RBIA methodology version(s) and **{len(eras)}** Entity Risk Assessment(s) (`ERA-*`).",
        "",
        "### Methodologies",
        "| ID | Name | Version | Status | ACB Ref |",
        "| --- | --- | --- | --- | --- |",
    ]
    for m in mths[:10]:
        lines.append(f"| `{m.display_id}` | {m.name} | v{m.version} | `{m.status}` | {m.acb_reference_number or '—'} |")
    if eras:
        lines.extend([
            "",
            "### Risk Assessments (`ERA-*`)",
            "| ERA ID | Entity | FY | Cell | Rating | Mandatory 100% |",
            "| --- | --- | --- | --- | --- | --- |",
        ])
        for er in eras[:12]:
            lines.append(
                f"| `{er.display_id}` | {entities.get(er.entity_id, er.entity_id)} | {er.financial_year} | `{er.matrix_cell}` | `{er.composite_rating}` | {'Yes' if er.mandatory_100_pct_testing else 'No'} |"
            )
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "METHODOLOGY", "rbia_methodologies", "Live PostgreSQL · rbia_methodologies", "RBIA Methodologies & ERAs", f"{len(mths)} methodologies, {len(eras)} ERAs, cells={cell_counts}")],
        "follow_ups": ["How many audit plans are executed?", "Which entities are nearing the 36-month ceiling?", "Give me a full bank audit overview"],
    }


async def _answer_ceiling_watch(session: AsyncSession) -> dict[str, Any]:
    ents = (await session.execute(select(AuditEntity).order_by(AuditEntity.last_closed_audit_date.asc().nullsfirst()))).scalars().all()
    today = ist_today()
    flagged = []
    for e in ents:
        if e.last_closed_audit_date is None:
            flagged.append((e, None))
        else:
            months = round(((today - e.last_closed_audit_date).days * 12) // 365)
            if months >= 24:
                flagged.append((e, months))
    lines = [
        "### 36-Month Regulatory Ceiling Watch",
        f"As of `{today}` IST, **{len(flagged)}** entity/entities are either unaudited or >= 24 months since last closed audit.",
        "",
        "| Entity ID | Name | Last Closed Audit | Age (Months) |",
        "| --- | --- | --- | --- |",
    ]
    for e, m in flagged[:15]:
        lines.append(f"| `{e.display_id}` | {e.entity_name} | {e.last_closed_audit_date or 'UNAUDITED'} | {m if m is not None else 'UNAUDITED'} |")
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "ENTITY", "audit_entities", "Live PostgreSQL · audit_entities", "Ceiling Watch", f"{len(flagged)} entities flagged")],
        "follow_ups": ["How many audit plans are executed?", "Give me a full bank audit overview"],
    }


async def _answer_v21_workflows(session: AsyncSession) -> dict[str, Any]:
    knf_cnt = (await session.execute(text("SELECT COUNT(*) FROM kickoff_nominations"))).scalar_one()
    blk_cnt = (await session.execute(text("SELECT COUNT(*) FROM blocker_shifts"))).scalar_one()
    kra_cnt = (await session.execute(text("SELECT COUNT(*) FROM kra_scorecards"))).scalar_one()
    lines = [
        "### v2.1 Zero-Stall & KRA Consequence Summary",
        "| Workflow Table | Records |",
        "| --- | --- |",
        f"| Kickoff Nominations (`KNF-*`) | **{knf_cnt}** |",
        f"| Blocker Shifts (`BLK-*`) | **{blk_cnt}** |",
        f"| KRA Scorecards (`KRA-*`) | **{kra_cnt}** |",
    ]
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "V21", "kickoff_nominations/blocker_shifts/kra_scorecards", "Live PostgreSQL · v2.1 Tables", "Zero-Stall & KRA", f"KNF={knf_cnt}, BLK={blk_cnt}, KRA={kra_cnt}")],
        "follow_ups": ["Show recent audit logs", "Give me a full bank audit overview"],
    }


async def _answer_audit_logs(session: AsyncSession) -> dict[str, Any]:
    rows = (
        await session.execute(
            text("SELECT display_id, actor_email, module_name, action_type, record_id, timestamp_utc FROM audit_logs ORDER BY timestamp_utc DESC LIMIT 10")
        )
    ).mappings().all()
    lines = [
        "### Latest Immutable Audit Log Events",
        "| Log ID | Actor | Module | Action | Record |",
        "| --- | --- | --- | --- | --- |",
    ]
    for r in rows:
        lines.append(f"| `{r['display_id']}` | {r['actor_email']} | `{r['module_name']}` | `{r['action_type']}` | `{r['record_id'] or '—'}` |")
    return {
        "answer": "\n".join(lines),
        "provider": "pramaan-live-db-analyst",
        "grounding": "HIGH",
        "unverified_citations": [],
        "sources": [_src(1, "AUDIT_LOG", "audit_logs", "Live PostgreSQL · audit_logs (WORM)", "Recent Audit Trail", f"Showing latest {len(rows)} events")],
        "follow_ups": ["Give me a full bank audit overview", "How many audit plans are executed?"],
    }


def resolve_coreference(query: str, compressed_context: str, history: list[dict[str, str]]) -> str:
    """Resolve pronouns like 'which ones' or 'those' using the previous user topic."""
    q = (query or "").strip()
    low = q.lower()
    if not any(w in low for w in ("which ones", "those", "them", "these", "the same", "same for", "more about it")):
        return q
    prev_user = next((m["content"] for m in reversed(history or []) if m.get("role") == "user"), "")
    if prev_user:
        return f"{q} (referring to: {prev_user[:140]})"
    if compressed_context:
        last_line = compressed_context.splitlines()[-1][:140]
        return f"{q} (context: {last_line})"
    return q
