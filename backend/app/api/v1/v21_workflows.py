"""v2.1 Zero-Stall, Kickoff Nomination (KNF), Blocker-Shift (BLK) & HR KRA Scorecard APIs."""
from __future__ import annotations

from datetime import timedelta
from decimal import ROUND_HALF_UP, Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.time_utils import format_ist, ist_today, utc_now
from app.models.rbia import ActionPlan, Audit, Observation
from app.models.v21 import BlockerShift, KickoffNomination, KraScorecard

router = APIRouter(prefix="/v21", tags=["v21-zero-stall-kra"])


# ---------------------------------------------------------------------------
# Schemas
# ---------------------------------------------------------------------------
class KickoffCreateIn(BaseModel):
    audit_id: int
    dept_head_email: EmailStr


class KickoffRespondIn(BaseModel):
    primary_spoc_email: EmailStr
    co_spoc_email: EmailStr | None = None
    risk_owner_email: EmailStr | None = None
    control_owner_email: EmailStr | None = None


class WrongTagIn(BaseModel):
    reason: str = Field(..., min_length=5, max_length=1000)


class BlockerCreateIn(BaseModel):
    target_module: str = Field(..., pattern="^(IND|OBS|ACT)$")
    target_record_id: str = Field(..., min_length=5, max_length=18)
    blocking_dept_head_email: EmailStr
    reason: str = Field(..., min_length=5, max_length=2000)


class KraComputeIn(BaseModel):
    financial_year: str = Field(..., min_length=7, max_length=12)
    quarter: str = Field(..., pattern="^Q[1-4]$")
    owner_email: EmailStr
    role_bucket: str = Field(..., min_length=2, max_length=32)
    tat_delay_deduction: Decimal = Decimal("0.00")
    design_gap_deduction: Decimal = Decimal("0.00")
    operating_gap_deduction: Decimal = Decimal("0.00")
    data_quality_deduction: Decimal = Decimal("0.00")
    cosmetic_closure_deduction: Decimal = Decimal("0.00")


def _kra_band(
    score: Decimal,
    *,
    green_min: Decimal = Decimal("90.00"),
    amber_min: Decimal = Decimal("75.00"),
    orange_min: Decimal = Decimal("60.00"),
) -> tuple[str, str, Decimal]:
    if score >= green_min:
        return "GREEN_ON_TRACK", "NONE", Decimal("0.00")
    if score >= amber_min:
        return "AMBER_WATCH", "MEETS_MAX", Decimal("5.00")
    if score >= orange_min:
        return "ORANGE_CONSEQUENCE", "PARTIAL_CAP", Decimal("15.00")
    return "RED_ESCALATION", "NEEDS_IMPROVEMENT", Decimal("25.00")


# ---------------------------------------------------------------------------
# 1. KNF — Kickoff Nomination (72h SLA) & 48h Wrong-Tag Flag
# ---------------------------------------------------------------------------
@router.post("/kickoff")
async def create_kickoff_nomination(
    payload: KickoffCreateIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (await session.execute(select(Audit).where(Audit.id == payload.audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot create kickoff nomination for a FINALIZED audit.")
    dup_knf = (
        await session.execute(
            select(KickoffNomination.id).where(
                KickoffNomination.audit_id == aud.id,
                KickoffNomination.status == "PENDING_NOMINATION",
            )
        )
    ).scalar_one_or_none()
    if dup_knf:
        raise HTTPException(status_code=409, detail="A PENDING kickoff nomination already exists for this audit.")
    now = utc_now()
    sla_due = now + timedelta(hours=72)
    knf_id = await generate_display_id(session, "KNF")
    row = KickoffNomination(
        display_id=knf_id,
        audit_id=aud.id,
        dept_head_email=str(payload.dept_head_email).lower(),
        status="PENDING_NOMINATION",
        sent_at_utc=now,
        sla_due_utc=sla_due,
        created_by_email=principal.email,
    )
    session.add(row)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="KNF",
        action_type="CREATE",
        record_id=knf_id,
        audit_id_context=aud.display_id,
        new_value_json={"dept_head_email": row.dept_head_email, "sla_due_utc": sla_due.isoformat()},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": row.id, "display_id": knf_id, "status": row.status, "sla_due_ist": format_ist(sla_due)}


@router.get("/kickoff")
async def list_kickoff_nominations(
    audit_id: int | None = None,
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(KickoffNomination).order_by(KickoffNomination.id.desc()).limit(200)
    if audit_id is not None:
        stmt = stmt.where(KickoffNomination.audit_id == audit_id)
    rows = (await session.execute(stmt)).scalars().all()
    return [
        {
            "id": r.id,
            "display_id": r.display_id,
            "audit_id": r.audit_id,
            "dept_head_email": r.dept_head_email,
            "primary_spoc_email": r.primary_spoc_email,
            "co_spoc_email": r.co_spoc_email,
            "risk_owner_email": r.risk_owner_email,
            "control_owner_email": r.control_owner_email,
            "status": r.status,
            "sla_due_ist": format_ist(r.sla_due_utc),
            "deemed_fallback_applied": r.deemed_fallback_applied,
        }
        for r in rows
    ]


@router.post("/kickoff/{knf_db_id}/respond")
async def respond_kickoff_nomination(
    knf_db_id: int,
    payload: KickoffRespondIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    row = (await session.execute(select(KickoffNomination).where(KickoffNomination.id == knf_db_id).with_for_update())).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Kickoff nomination not found.")
    if row.status != "PENDING_NOMINATION":
        raise HTTPException(status_code=409, detail=f"Cannot respond when kickoff status is {row.status}.")
    if principal.role not in ("Audit_Manager", "HIA_CAE") and principal.email.lower() != row.dept_head_email.lower():
        raise HTTPException(status_code=403, detail="Only Audit_Manager, HIA_CAE, or the nominated Dept Head may respond.")
    row.primary_spoc_email = str(payload.primary_spoc_email).lower()
    row.co_spoc_email = str(payload.co_spoc_email).lower() if payload.co_spoc_email else None
    row.risk_owner_email = str(payload.risk_owner_email).lower() if payload.risk_owner_email else None
    row.control_owner_email = str(payload.control_owner_email).lower() if payload.control_owner_email else None
    row.status = "NOMINATED"
    row.responded_at_utc = utc_now()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="KNF",
        action_type="UPDATE",
        record_id=row.display_id,
        new_value_json={"status": "NOMINATED", "primary_spoc_email": row.primary_spoc_email},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "display_id": row.display_id, "status": row.status}


@router.post("/kickoff/{knf_db_id}/wrong-tag")
async def flag_wrong_tag(
    knf_db_id: int,
    payload: WrongTagIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    row = (await session.execute(select(KickoffNomination).where(KickoffNomination.id == knf_db_id).with_for_update())).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Kickoff nomination not found.")
    if row.status not in ("PENDING_NOMINATION", "NOMINATED"):
        raise HTTPException(status_code=409, detail=f"Cannot flag wrong-tag when kickoff status is {row.status}.")
    if principal.role not in ("Audit_Manager", "HIA_CAE") and principal.email.lower() != row.dept_head_email.lower():
        raise HTTPException(status_code=403, detail="Only Audit_Manager, HIA_CAE, or the nominated Dept Head may flag wrong-tag.")
    row.status = "WRONG_TAG_PENDING_REVERT"
    row.wrong_tag_flagged_at_utc = utc_now()
    row.wrong_tag_reason = payload.reason.strip()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="KNF",
        action_type="UPDATE",
        record_id=row.display_id,
        new_value_json={"status": row.status, "wrong_tag_reason": row.wrong_tag_reason},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "display_id": row.display_id, "status": row.status}


# ---------------------------------------------------------------------------
# 2. BLK — Universal Blocker-Shift
# ---------------------------------------------------------------------------
@router.post("/blockers")
async def create_blocker_shift(
    payload: BlockerCreateIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    target_rec = payload.target_record_id.strip().upper()
    if payload.target_module == "OBS":
        exists_q = select(Observation.id).where(Observation.display_id == target_rec)
    elif payload.target_module == "ACT":
        exists_q = select(ActionPlan.id).where(ActionPlan.display_id == target_rec)
    else:
        from app.models.modules import AuditIndent

        exists_q = select(AuditIndent.id).where(AuditIndent.display_id == target_rec)
    if not (await session.execute(exists_q)).scalar_one_or_none():
        raise HTTPException(status_code=404, detail=f"Target {payload.target_module} record '{target_rec}' not found.")
    blk_id = await generate_display_id(session, "BLK")
    row = BlockerShift(
        display_id=blk_id,
        target_module=payload.target_module,
        target_record_id=target_rec,
        raised_by_email=principal.email,
        blocking_dept_head_email=str(payload.blocking_dept_head_email).lower(),
        reason=payload.reason.strip(),
        status="PENDING_VERIFICATION",
        sla_clock_paused=False,
    )
    session.add(row)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="BLK",
        action_type="CREATE",
        record_id=blk_id,
        new_value_json={"target": f"{row.target_module}:{row.target_record_id}", "blocking_dept": row.blocking_dept_head_email},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": row.id, "display_id": blk_id, "status": row.status}


@router.get("/blockers")
async def list_blocker_shifts(
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (await session.execute(select(BlockerShift).order_by(BlockerShift.id.desc()).limit(200))).scalars().all()
    return [
        {
            "id": r.id,
            "display_id": r.display_id,
            "target_module": r.target_module,
            "target_record_id": r.target_record_id,
            "raised_by_email": r.raised_by_email,
            "blocking_dept_head_email": r.blocking_dept_head_email,
            "reason": r.reason,
            "status": r.status,
            "sla_clock_paused": r.sla_clock_paused,
            "verified_by_email": r.verified_by_email,
        }
        for r in rows
    ]


@router.post("/blockers/{blk_db_id}/verify")
async def verify_blocker_shift(
    blk_db_id: int,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may verify blocker shifts.")
    row = (await session.execute(select(BlockerShift).where(BlockerShift.id == blk_db_id).with_for_update())).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="Blocker shift not found.")
    if row.status != "PENDING_VERIFICATION":
        raise HTTPException(status_code=409, detail=f"Blocker shift is already {row.status}.")
    if row.raised_by_email.lower() == principal.email.lower():
        raise HTTPException(status_code=409, detail="Maker-Checker violation: blocker creator cannot self-verify.")
    row.status = "VERIFIED_SHIFTED"
    row.sla_clock_paused = True
    row.verified_by_email = principal.email
    row.verified_at_utc = utc_now()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="BLK",
        action_type="APPROVE",
        record_id=row.display_id,
        new_value_json={"status": row.status, "sla_clock_paused": True},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "display_id": row.display_id, "status": row.status, "sla_clock_paused": True}


# ---------------------------------------------------------------------------
# 3. KRA — Pure-Decimal 0-100 HR Consequence Scorecard
# ---------------------------------------------------------------------------
@router.post("/kra/compute")
async def compute_kra_scorecard(
    payload: KraComputeIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may compute HR KRA scorecards.")
    for val in (
        payload.tat_delay_deduction,
        payload.design_gap_deduction,
        payload.operating_gap_deduction,
        payload.data_quality_deduction,
        payload.cosmetic_closure_deduction,
    ):
        if not val.is_finite() or val < Decimal("0.00"):
            raise HTTPException(status_code=422, detail="Deductions must be finite non-negative Decimals.")

    shield_count = len(
        (
            await session.execute(
                select(BlockerShift.id).where(
                    BlockerShift.raised_by_email == str(payload.owner_email).lower(),
                    BlockerShift.status == "VERIFIED_SHIFTED",
                )
            )
        ).scalars().all()
    )
    base = Decimal("100.00")
    total_deduct = (
        payload.tat_delay_deduction
        + payload.design_gap_deduction
        + payload.operating_gap_deduction
        + payload.data_quality_deduction
        + payload.cosmetic_closure_deduction
    )
    final_score = max(Decimal("0.00"), (base - total_deduct).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP))
    from app.core.policy import policy_decimal

    green_min = await policy_decimal(session, "kra_green_min", Decimal("90.00"))
    amber_min = await policy_decimal(session, "kra_amber_min", Decimal("75.00"))
    orange_min = await policy_decimal(session, "kra_orange_min", Decimal("60.00"))
    band, cap, bonus_pct = _kra_band(final_score, green_min=green_min, amber_min=amber_min, orange_min=orange_min)
    kra_id = await generate_display_id(session, "KRA")
    row = KraScorecard(
        display_id=kra_id,
        financial_year=payload.financial_year.strip(),
        quarter=payload.quarter,
        owner_email=str(payload.owner_email).lower(),
        role_bucket=payload.role_bucket.strip().upper(),
        base_score=base,
        tat_delay_deduction=payload.tat_delay_deduction,
        design_gap_deduction=payload.design_gap_deduction,
        operating_gap_deduction=payload.operating_gap_deduction,
        data_quality_deduction=payload.data_quality_deduction,
        cosmetic_closure_deduction=payload.cosmetic_closure_deduction,
        blocker_shield_count=shield_count,
        final_score=final_score,
        consequence_band=band,
        appraisal_cap=cap,
        bonus_deduction_pct=bonus_pct,
    )
    session.add(row)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="KRA",
        action_type="CREATE",
        record_id=kra_id,
        new_value_json={"owner": row.owner_email, "final_score": str(final_score), "band": band},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {
        "display_id": kra_id,
        "final_score": str(final_score),
        "consequence_band": band,
        "appraisal_cap": cap,
        "bonus_deduction_pct": str(bonus_pct),
        "blocker_shield_count": shield_count,
    }


@router.get("/kra")
async def list_kra_scorecards(
    financial_year: str | None = Query(default=None),
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(KraScorecard).order_by(KraScorecard.id.desc()).limit(200)
    if financial_year:
        stmt = stmt.where(KraScorecard.financial_year == financial_year.strip())
    rows = (await session.execute(stmt)).scalars().all()
    return [
        {
            "display_id": r.display_id,
            "financial_year": r.financial_year,
            "quarter": r.quarter,
            "owner_email": r.owner_email,
            "role_bucket": r.role_bucket,
            "final_score": str(r.final_score),
            "consequence_band": r.consequence_band,
            "appraisal_cap": r.appraisal_cap,
            "bonus_deduction_pct": str(r.bonus_deduction_pct),
            "blocker_shield_count": r.blocker_shield_count,
        }
        for r in rows
    ]


# ---------------------------------------------------------------------------
# 4. 4-Hourly Zero-Stall Cron Pass
#    (Hour-73 KNF auto-fallback + 48h Wrong-Tag Revert + Day-5 Deemed OBS + Fallback ACT-001)
# ---------------------------------------------------------------------------
@router.post("/zero-stall/run")
async def run_zero_stall_sweep(
    request: Request | None = None,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may trigger the Zero-Stall sweep.")
    now = utc_now()
    knf_fallbacks = 0
    wrong_tag_reverts = 0
    deemed_obs = 0
    fallback_acts = 0

    # (a) Hour-73 KNF deemed auto-fallback to Dept Head
    overdue_knfs = (
        await session.execute(
            select(KickoffNomination)
            .where(
                KickoffNomination.status == "PENDING_NOMINATION",
                KickoffNomination.sla_due_utc < now,
            )
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()
    for knf in overdue_knfs:
        knf.primary_spoc_email = knf.primary_spoc_email or knf.dept_head_email
        knf.status = "DEEMED_AUTO_FALLBACK"
        knf.deemed_fallback_applied = True
        knf_fallbacks += 1
        await write_audit_log(
            session,
            actor_email=principal.email,
            actor_role=principal.role,
            module_name="KNF",
            action_type="DEEMED_OWNERSHIP",
            record_id=knf.display_id,
            new_value_json={"status": knf.status, "fallback_spoc": knf.primary_spoc_email},
            ip_address=request.client.host if (request and request.client) else None,
            user_agent=request.headers.get("user-agent") if request else "pramaan-worker",
        )

    # (b) 48-Hr Wrong-Tagging auto-revert to Dept Head
    revert_cutoff = now - timedelta(hours=48)
    wrong_tags = (
        await session.execute(
            select(KickoffNomination)
            .where(
                KickoffNomination.status == "WRONG_TAG_PENDING_REVERT",
                KickoffNomination.wrong_tag_flagged_at_utc < revert_cutoff,
            )
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()
    for knf in wrong_tags:
        knf.primary_spoc_email = knf.dept_head_email
        knf.status = "REVERTED_TO_DEPT_HEAD"
        knf.deemed_fallback_applied = True
        wrong_tag_reverts += 1
        await write_audit_log(
            session,
            actor_email=principal.email,
            actor_role=principal.role,
            module_name="KNF",
            action_type="AUTO_REVERT",
            record_id=knf.display_id,
            new_value_json={"status": knf.status, "reverted_to": knf.dept_head_email},
            ip_address=request.client.host if (request and request.client) else None,
            user_agent=request.headers.get("user-agent") if request else "pramaan-worker",
        )

    # (c) Day-5 Deemed OBS Acceptance + Fallback ACT-001 spawn
    day5_cutoff = now - timedelta(days=5)
    pending_obs = (
        await session.execute(
            select(Observation)
            .where(
                Observation.ownership_status == "PENDING",
                Observation.issued_at_utc < day5_cutoff,
            )
            .with_for_update(skip_locked=True)
        )
    ).scalars().all()
    today = ist_today()
    for obs in pending_obs:
        obs.ownership_status = "OPEN_DEEMED_ACCEPTED"
        deemed_obs += 1
        existing_act = (
            await session.execute(select(ActionPlan.id).where(ActionPlan.observation_id == obs.id))
        ).scalars().first()
        if not existing_act:
            act_id = await generate_display_id(session, "ACT")
            sla_days = 30 if obs.severity == "H" else 60 if obs.severity == "M" else 90
            target_date = today + timedelta(days=sla_days)
            act_obj = ActionPlan(
                display_id=act_id,
                observation_id=obs.id,
                action_description="Fallback ACT-001 auto-spawned on Day-5 deemed acceptance.",
                action_owner_email=obs.observation_owner_email or "dept.head@bank.in",
                department="Department Head (Fallback)",
                target_date=target_date,
                status="OPEN",
            )
            session.add(act_obj)
            await session.flush()
            from sqlalchemy import text

            await session.execute(
                text("UPDATE action_plans SET is_deemed_fallback_act = TRUE WHERE id = :id"),
                {"id": act_obj.id},
            )
            obs.due_date = target_date
            fallback_acts += 1
        await write_audit_log(
            session,
            actor_email=principal.email,
            actor_role=principal.role,
            module_name="OBS",
            action_type="DEEMED_OWNERSHIP",
            record_id=obs.display_id,
            new_value_json={"ownership_status": "OPEN_DEEMED_ACCEPTED"},
            ip_address=request.client.host if (request and request.client) else None,
            user_agent=request.headers.get("user-agent") if request else "pramaan-worker",
        )

    await session.commit()
    return {
        "ok": True,
        "knf_fallbacks": knf_fallbacks,
        "wrong_tag_reverts": wrong_tag_reverts,
        "deemed_obs_accepted": deemed_obs,
        "fallback_acts_spawned": fallback_acts,
    }


@router.post("/kra/{kra_db_id}/lock-hr")
async def lock_kra_for_hr(
    kra_db_id: int,
    hold_malus: bool = False,
    request: Request = None,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 34.2: HIA_CAE locks a quarterly KRA scorecard for HR appraisal/bonus export."""
    from sqlalchemy import text

    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE may lock KRA scorecards for HR.")
    row = (await session.execute(select(KraScorecard).where(KraScorecard.id == kra_db_id).with_for_update())).scalar_one_or_none()
    if not row:
        raise HTTPException(status_code=404, detail="KRA scorecard not found.")
    await session.execute(
        text(
            "UPDATE kra_scorecards SET is_locked_for_hr = TRUE, hold_malus_flag = :hm, "
            "locked_by_email = :by, locked_at_utc = :now WHERE id = :id"
        ),
        {"hm": hold_malus, "by": principal.email, "now": utc_now(), "id": kra_db_id},
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="KRA",
        action_type="LOCK",
        record_id=row.display_id,
        new_value_json={"is_locked_for_hr": True, "hold_malus_flag": hold_malus},
        ip_address=request.client.host if (request and request.client) else None,
        user_agent=request.headers.get("user-agent") if request else None,
    )
    await session.commit()
    return {"ok": True, "display_id": row.display_id, "is_locked_for_hr": True, "hold_malus_flag": hold_malus}


@router.get("/kra/export.csv")
async def export_kra_csv(
    financial_year: str | None = None,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Export HR consequence scorecards as CSV."""
    import csv
    from io import StringIO

    from fastapi.responses import StreamingResponse
    from sqlalchemy import text

    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager may export KRA scorecards.")
    q = "SELECT display_id, financial_year, quarter, owner_email, role_bucket, final_kra_score, consequence_band, appraisal_cap, bonus_deduction_pct, hold_malus_flag, is_locked_for_hr FROM kra_scorecards"
    params: dict[str, str] = {}
    if financial_year:
        q += " WHERE financial_year = :fy"
        params["fy"] = financial_year.strip()
    q += " ORDER BY id DESC"
    rows = (await session.execute(text(q), params)).mappings().all()
    buf = StringIO()
    w = csv.writer(buf)
    w.writerow(["display_id", "financial_year", "quarter", "owner_email", "role_bucket", "final_kra_score", "consequence_band", "appraisal_cap", "bonus_deduction_pct", "hold_malus_flag", "is_locked_for_hr"])
    for r in rows:
        w.writerow([r[k] for k in ("display_id", "financial_year", "quarter", "owner_email", "role_bucket", "final_kra_score", "consequence_band", "appraisal_cap", "bonus_deduction_pct", "hold_malus_flag", "is_locked_for_hr")])
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="kra_scorecards.csv"'},
    )
