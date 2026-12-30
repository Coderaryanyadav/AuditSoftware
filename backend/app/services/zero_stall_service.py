"""Zero-Stall 4-hourly sweep service (Hour-73 KNF, 48h revert, Day-5 deemed OBS)."""
from __future__ import annotations

from datetime import timedelta

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.audit_logger import write_audit_log
from app.core.ids import generate_display_id
from app.core.time_utils import ist_today, utc_now
from app.models.rbia import ActionPlan, Audit, Observation
from app.models.v21 import KickoffNomination


async def execute_zero_stall_sweep(
    session: AsyncSession,
    *,
    actor_email: str,
    actor_role: str,
    ip_address: str | None = None,
    user_agent: str | None = None,
) -> dict[str, int]:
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
            actor_email=actor_email,
            actor_role=actor_role,
            module_name="KNF",
            action_type="DEEMED_OWNERSHIP",
            record_id=knf.display_id,
            new_value_json={"status": knf.status, "fallback_spoc": knf.primary_spoc_email},
            ip_address=ip_address,
            user_agent=user_agent,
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
            actor_email=actor_email,
            actor_role=actor_role,
            module_name="KNF",
            action_type="AUTO_REVERT",
            record_id=knf.display_id,
            new_value_json={"status": knf.status, "reverted_to": knf.dept_head_email},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    # (c) Day-5 Deemed OBS Acceptance + Fallback ACT-001 spawn (skip closed OBS & FINALIZED audits)
    day5_cutoff = now - timedelta(days=5)
    pending_obs = (
        await session.execute(
            select(Observation)
            .join(Audit, Audit.id == Observation.audit_id)
            .where(
                Observation.ownership_status == "PENDING",
                Observation.status != "VERIFIED_CLOSED",
                Audit.status != "FINALIZED",
                Observation.issued_at_utc < day5_cutoff,
            )
            .with_for_update(of=Observation, skip_locked=True)
        )
    ).scalars().all()
    today = ist_today()
    for obs in pending_obs:
        obs.ownership_status = "OPEN_DEEMED_ACCEPTED"
        deemed_obs += 1
        existing_act = (
            await session.execute(select(ActionPlan.id).where(ActionPlan.observation_id == obs.id))
        ).scalars().first()
        if not existing_act and obs.observation_owner_email:
            act_id = await generate_display_id(session, "ACT")
            sla_days = 30 if obs.severity == "H" else 60 if obs.severity == "M" else 90
            target_date = today + timedelta(days=sla_days)
            act_obj = ActionPlan(
                display_id=act_id,
                observation_id=obs.id,
                action_description="Fallback ACT-001 auto-spawned on Day-5 deemed acceptance.",
                action_owner_email=obs.observation_owner_email,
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
            actor_email=actor_email,
            actor_role=actor_role,
            module_name="OBS",
            action_type="DEEMED_OWNERSHIP",
            record_id=obs.display_id,
            new_value_json={"ownership_status": "OPEN_DEEMED_ACCEPTED"},
            ip_address=ip_address,
            user_agent=user_agent,
        )

    await session.commit()
    return {
        "ok": True,
        "knf_fallbacks": knf_fallbacks,
        "wrong_tag_reverts": wrong_tag_reverts,
        "deemed_obs_accepted": deemed_obs,
        "fallback_acts_spawned": fallback_acts,
    }


