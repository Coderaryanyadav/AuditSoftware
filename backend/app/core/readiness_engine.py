"""Deterministic Audit Closure Readiness Scorecard (Pure Decimal, zero floats).

Adapted from AegisLawyer's compute_case_readiness_scorecard() for Indian bank RBIA.
Returns an explainable 0–100 Decimal score with exact PASS / PARTIAL / MISSING drivers.
"""
from __future__ import annotations

from decimal import Decimal
from typing import Any

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.modules import AuditChecklist, AuditIndent, ObservationRca
from app.models.rbia import ActionPlan, Audit, AuditScopeRisk, Observation


async def compute_audit_readiness_scorecard(session: AsyncSession, audit_id: int) -> dict[str, Any] | None:
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        return None

    scope_risks = (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.audit_id == audit_id))).scalars().all()
    indents = (await session.execute(select(AuditIndent).where(AuditIndent.audit_id == audit_id))).scalars().all()
    checklists = (await session.execute(select(AuditChecklist).where(AuditChecklist.audit_id == audit_id))).scalars().all()
    observations = (await session.execute(select(Observation).where(Observation.audit_id == audit_id))).scalars().all()

    obs_ids = [o.id for o in observations]
    actions = (await session.execute(select(ActionPlan).where(ActionPlan.observation_id.in_(obs_ids)))).scalars().all() if obs_ids else []
    rcas = (await session.execute(select(ObservationRca).where(ObservationRca.observation_id.in_(obs_ids)))).scalars().all() if obs_ids else []

    risks_ok = len(scope_risks) > 0 and all(sr.manager_signed_off_by is not None for sr in scope_risks)
    indents_ok = len(indents) > 0 and all(i.status in ("SUBMITTED", "VERIFIED") for i in indents)
    checklists_ok = len(checklists) > 0 and all(c.result in ("PASS", "FAIL", "NA") for c in checklists)
    pct_100_ok = (not aud.mandatory_100_pct_testing) or (
        len(checklists) > 0 and all(c.population_size > 0 and c.sample_size >= c.population_size for c in checklists)
    )
    obs_with_action = {a.observation_id for a in actions}
    obs_with_rca = {r.observation_id for r in rcas}
    actions_ok = len(observations) == 0 or all(o.id in obs_with_action for o in observations)
    rca_ok = len(observations) == 0 or all(o.id in obs_with_rca for o in observations)

    drivers = [
        {"driver": "Scope Risks Mapped & Manager Sign-Off", "points": Decimal("20") if risks_ok else (Decimal("10") if scope_risks else Decimal("0")), "max_points": Decimal("20"), "status": "PASS" if risks_ok else ("PARTIAL" if scope_risks else "MISSING")},
        {"driver": "All Evidence Indents Submitted / Verified", "points": Decimal("15") if indents_ok else (Decimal("7.5") if indents else Decimal("0")), "max_points": Decimal("15"), "status": "PASS" if indents_ok else ("PARTIAL" if indents else "MISSING")},
        {"driver": "All Audit Checklists Completed", "points": Decimal("20") if checklists_ok else (Decimal("10") if checklists else Decimal("0")), "max_points": Decimal("20"), "status": "PASS" if checklists_ok else ("PARTIAL" if checklists else "MISSING")},
        {"driver": "Mandatory 100% Testing Rule", "points": Decimal("15") if pct_100_ok else Decimal("0"), "max_points": Decimal("15"), "status": "PASS" if pct_100_ok else "MISSING"},
        {"driver": "Action Plans Assigned to Observations", "points": Decimal("15") if actions_ok else Decimal("0"), "max_points": Decimal("15"), "status": "PASS" if actions_ok else "MISSING"},
        {"driver": "Root Cause Analysis (RCA) Logged", "points": Decimal("15") if rca_ok else Decimal("0"), "max_points": Decimal("15"), "status": "PASS" if rca_ok else "MISSING"},
    ]

    total_score = sum((d["points"] for d in drivers), Decimal("0"))
    ready_to_finalize = total_score == Decimal("100")

    return {
        "audit_id": aud.id,
        "audit_display_id": aud.display_id,
        "audit_title": aud.audit_title,
        "audit_status": aud.status,
        "readiness_score": str(total_score.quantize(Decimal("0.01"))),
        "ready_to_finalize": ready_to_finalize,
        "blockers": [d["driver"] for d in drivers if d["status"] != "PASS"],
        "drivers": [
            {**d, "points": str(d["points"]), "max_points": str(d["max_points"])}
            for d in drivers
        ],
    }
