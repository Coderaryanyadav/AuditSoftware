"""PostgreSQL-only service layer for the 4-sheet RBI RBIA v10-FINAL engine.

Architectural invariants:
1. Single source of truth: methodology config lives strictly in `v10_methodology_configs`
   (zero local JSON files).
2. Audits-first lifecycle: live PostgreSQL `audits` rows are the sole authority for
   `Completed` (FINALIZED) and `In Progress` (SCOPING/FIELDWORK/REPORTING).
3. Normalized schedule overrides: pre-launch `Deferred` / manual statuses live in
   `audit_schedule_overrides` (entity_id, financial_year).
"""
from __future__ import annotations

from datetime import datetime, timezone
from decimal import Decimal
from typing import Any

from fastapi import HTTPException
from sqlalchemy import desc, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.rbia_engine import q2
from app.core.v10_engine import (
    FY_OPTIONS,
    LEDGER_STATUS_OPTIONS,
    QUARTER_OPTIONS,
    compute_v10_workbook,
    default_methodology_config,
)
from app.models.rbia import (
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    AuditScheduleOverride,
    EntityRiskAssessment,
    MethodologyParameter,
    RbiaMethodology,
    V10MethodologyConfig,
)

DEFAULT_CONFIG_KEY = "default"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def seq_from_display_id(display_id: str) -> int:
    try:
        return int(display_id.split("-")[-1])
    except (ValueError, IndexError):
        return 0


def fy_label_from_display_id(display_id: str | None) -> str | None:
    """Convert 'AUD-2627-000000001' or legacy 'AUD-2026-000000001' -> 'FY 2627'."""
    if not display_id:
        return None
    parts = display_id.strip().split("-")
    if len(parts) >= 2 and len(parts[1]) == 4 and parts[1].isdigit():
        mid = parts[1]
        if mid.startswith("20"):
            y = int(mid)
            return f"FY {y % 100:02d}{(y + 1) % 100:02d}"
        return f"FY {mid}"
    return None


def era_fy_label(fy_str: str | None) -> str:
    """Normalize 'FY 2627' or 'FY 2026-27' into canonical ERA format 'FY 20YY-ZZ'."""
    s = (fy_str or "").strip().upper()
    if len(s) == 7 and s.startswith("FY ") and s[3:].isdigit():
        return f"FY 20{s[3:5]}-{s[5:7]}"
    if len(s) == 10 and s.startswith("FY 20") and s[7] == "-":
        return s
    return "FY 2026-27"


def discovery_fy_from_entity(entity: AuditEntity, latest_era: EntityRiskAssessment | None) -> str:
    custom = entity.custom_data or {}
    saved = str(custom.get("v10_discovery_fy") or "").strip().upper()
    if saved in FY_OPTIONS:
        return saved
    fy_str = (latest_era.financial_year if latest_era else "") or ""
    normalized = fy_str.strip().upper()
    if normalized in FY_OPTIONS:
        return normalized
    if len(normalized) == 10 and normalized.startswith("FY 20") and normalized[7] == "-":
        short = f"FY {normalized[5:7]}{normalized[8:10]}"
        if short in FY_OPTIONS:
            return short
    return "FY 2627"


def extract_scores(entity: AuditEntity, era: EntityRiskAssessment | None) -> dict[int, int]:
    day1 = entity.last_closed_audit_date is None
    defaults: dict[int, int] = {
        8: 2, 2: 2, 6: 2, 3: 2, 9: 2,
        1: 3 if day1 else 2,
        4: 2, 5: 2,
        7: 3 if day1 else 2,
    }
    if era and isinstance(era.parameter_inputs_json, list):
        for item in era.parameter_inputs_json:
            try:
                pnum = int(item["param_number"])
                score = int(item["score"])
                if pnum in defaults and score in (1, 2, 3):
                    defaults[pnum] = score
            except (KeyError, TypeError, ValueError):
                continue
    return defaults


def resolve_status_audits_first(
    fy: str,
    audit_for_fy: Audit | None,
    override_status: str | None,
) -> str:
    """Resolve authoritative execution status: FINALIZED `audits` always win; otherwise Deferred/live overrides apply."""
    if audit_for_fy is not None and audit_for_fy.status == "FINALIZED":
        return "Completed"
    if override_status in ("Deferred", "Planned"):
        return override_status
    if audit_for_fy is not None and audit_for_fy.status in ("SCOPING", "FIELDWORK", "REPORTING"):
        return "In Progress"
    if override_status and override_status in LEDGER_STATUS_OPTIONS:
        return override_status
    return "Planned"


async def load_config_from_pg(session: AsyncSession, config_key: str = DEFAULT_CONFIG_KEY) -> dict[str, Any] | None:
    row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == config_key)
        )
    ).scalar_one_or_none()
    if row and isinstance(row.config_json, dict) and "table_1a" in row.config_json and "table_1b" in row.config_json:
        return dict(row.config_json)
    return None


async def save_config_to_pg(
    session: AsyncSession,
    cfg: dict[str, Any],
    *,
    config_key: str = DEFAULT_CONFIG_KEY,
    updated_by_email: str | None = None,
) -> None:
    row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == config_key)
        )
    ).scalar_one_or_none()
    if row is None:
        session.add(
            V10MethodologyConfig(
                config_key=config_key,
                config_json=cfg,
                updated_by_email=updated_by_email,
                updated_at_utc=_utc_now(),
            )
        )
    else:
        from sqlalchemy.orm.attributes import flag_modified

        row.config_json = cfg
        flag_modified(row, "config_json")
        row.updated_by_email = updated_by_email
        row.updated_at_utc = _utc_now()
    await session.flush()


async def delete_config_from_pg(session: AsyncSession, config_key: str = DEFAULT_CONFIG_KEY) -> None:
    row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == config_key)
        )
    ).scalar_one_or_none()
    if row is not None:
        await session.delete(row)


async def active_methodology_and_config(
    session: AsyncSession,
    config_key: str = DEFAULT_CONFIG_KEY,
) -> tuple[RbiaMethodology | None, dict[str, Any]]:
    mth = (
        await session.execute(
            select(RbiaMethodology)
            .where(RbiaMethodology.status == "ACB_APPROVED_LOCKED")
            .order_by(desc(RbiaMethodology.id))
            .limit(1)
        )
    ).scalar_one_or_none()
    if mth is None:
        mth = (
            await session.execute(select(RbiaMethodology).order_by(desc(RbiaMethodology.id)).limit(1))
        ).scalar_one_or_none()

    saved = await load_config_from_pg(session, config_key=config_key)
    if saved is not None:
        return mth, saved

    cfg = default_methodology_config()
    if mth is not None:
        cfg["cutoff_low_max"] = f"{q2(mth.cutoff_low_max):.2f}"
        cfg["cutoff_medium_max"] = f"{q2(mth.cutoff_medium_max):.2f}"
        params = (
            await session.execute(
                select(MethodologyParameter).where(MethodologyParameter.methodology_id == mth.id)
            )
        ).scalars().all()
        weight_by_num = {p.param_number: str(q2(p.weightage_pct)) for p in params}
        for row in cfg["table_1a"]:
            if row["param_number"] in weight_by_num:
                row["weight_num"] = weight_by_num[row["param_number"]]
        for row in cfg["table_1b"]:
            if row["param_number"] in weight_by_num:
                row["weight_num"] = weight_by_num[row["param_number"]]
    return mth, cfg


async def upsert_schedule_override(
    session: AsyncSession,
    entity_id: int,
    financial_year: str,
    status: str,
    *,
    updated_by_email: str | None = None,
) -> None:
    fy = financial_year.strip().upper()
    existing = (
        await session.execute(
            select(AuditScheduleOverride).where(
                AuditScheduleOverride.entity_id == entity_id,
                AuditScheduleOverride.financial_year == fy,
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        session.add(
            AuditScheduleOverride(
                entity_id=entity_id,
                financial_year=fy,
                status=status,
                updated_by_email=updated_by_email,
                updated_at_utc=_utc_now(),
            )
        )
    else:
        existing.status = status
        existing.updated_by_email = updated_by_email
        existing.updated_at_utc = _utc_now()


async def delete_schedule_override(
    session: AsyncSession,
    entity_id: int,
    financial_year: str,
) -> bool:
    fy = financial_year.strip().upper()
    existing = (
        await session.execute(
            select(AuditScheduleOverride).where(
                AuditScheduleOverride.entity_id == entity_id,
                AuditScheduleOverride.financial_year == fy,
            )
        )
    ).scalar_one_or_none()
    if existing is None:
        return False
    await session.delete(existing)
    return True


async def build_live_workbook(session: AsyncSession, active_fy: str) -> dict[str, Any]:
    """Assemble the complete 4-sheet workbook strictly from PostgreSQL tables."""
    fy = active_fy.strip().upper()
    if fy not in FY_OPTIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid active_fy '{active_fy}'. Expected one of {FY_OPTIONS[0]}..{FY_OPTIONS[-1]}.",
        )

    _mth, cfg = await active_methodology_and_config(session, config_key=active_fy)

    entities = (
        await session.execute(select(AuditEntity).order_by(AuditEntity.display_id))
    ).scalars().all()

    eras = (
        await session.execute(
            select(EntityRiskAssessment).order_by(EntityRiskAssessment.entity_id, desc(EntityRiskAssessment.id))
        )
    ).scalars().all()
    eras_by_entity: dict[int, list[EntityRiskAssessment]] = {}
    for era in eras:
        eras_by_entity.setdefault(era.entity_id, []).append(era)

    audits = (
        await session.execute(select(Audit).order_by(Audit.entity_id, desc(Audit.id)))
    ).scalars().all()
    audits_by_entity: dict[int, list[Audit]] = {}
    for aud in audits:
        audits_by_entity.setdefault(aud.entity_id, []).append(aud)

    overrides = (await session.execute(select(AuditScheduleOverride))).scalars().all()
    overrides_by_entity: dict[int, dict[str, str]] = {}
    for ov in overrides:
        overrides_by_entity.setdefault(ov.entity_id, {})[ov.financial_year] = ov.status

    plans = (
        await session.execute(
            select(AnnualAuditPlan).order_by(AnnualAuditPlan.entity_id, desc(AnnualAuditPlan.id))
        )
    ).scalars().all()
    latest_plan_by_entity: dict[int, AnnualAuditPlan] = {}
    for pln in plans:
        latest_plan_by_entity.setdefault(pln.entity_id, pln)

    # Compute exact prior financial year label (e.g. "FY 2829" -> "FY 2728")
    _fy_digits = "".join(ch for ch in (active_fy or "") if ch.isdigit())
    _prev_fy: str | None = None
    if len(_fy_digits) >= 4:
        _start_yy = int(_fy_digits[-4:-2])
        _prev_fy = f"FY {_start_yy - 1:02d}{_start_yy:02d}"

    rows: list[dict[str, Any]] = []
    for idx, ent in enumerate(entities, start=1):
        ent_eras = eras_by_entity.get(ent.id, [])
        era_by_fy = {e.financial_year: e for e in ent_eras}
        latest_era = era_by_fy.get(active_fy) or (ent_eras[0] if ent_eras else None)
        prior_era = era_by_fy.get(_prev_fy) if _prev_fy else None
        ent_audits = audits_by_entity.get(ent.id, [])
        ent_overrides = overrides_by_entity.get(ent.id, {})
        latest_plan = latest_plan_by_entity.get(ent.id)

        scores = extract_scores(ent, latest_era)
        disc_fy = discovery_fy_from_entity(ent, latest_era)

        # Map most recent audit per FY (audits query is ordered DESC by id)
        audit_by_fy: dict[str, Audit] = {}
        for aud in ent_audits:
            aud_fy = fy_label_from_display_id(aud.display_id)
            if aud_fy in FY_OPTIONS and aud_fy not in audit_by_fy:
                audit_by_fy[aud_fy] = aud

        active_fy_audit = audit_by_fy.get(fy)
        exec_status = resolve_status_audits_first(fy, active_fy_audit, ent_overrides.get(fy))

        # Full per-FY status map (audits ALWAYS win over pre-launch overrides)
        status_by_fy: dict[str, str] = {}
        for fy_lbl in FY_OPTIONS:
            resolved = resolve_status_audits_first(
                fy_lbl,
                audit_by_fy.get(fy_lbl),
                ent_overrides.get(fy_lbl),
            )
            if resolved != "Planned" or fy_lbl in ent_overrides or fy_lbl in audit_by_fy:
                status_by_fy[fy_lbl] = resolved

        custom = ent.custom_data or {}
        custom_prior_inh = custom.get("v10_prior_inh")
        custom_prior_ctl = custom.get("v10_prior_ctl")
        prior_inh_val = (
            f"{q2(prior_era.inherent_numeric_score):.2f}"
            if prior_era
            else (str(custom_prior_inh).strip() if custom_prior_inh not in (None, "") else None)
        )
        prior_ctl_val = (
            f"{q2(prior_era.control_numeric_score):.2f}"
            if prior_era
            else (str(custom_prior_ctl).strip() if custom_prior_ctl not in (None, "") else None)
        )

        qtr = str(
            custom.get("v10_target_qtr")
            or (latest_era.last_audited_quarter if latest_era else None)
            or (latest_plan.planned_quarter if latest_plan else None)
            or "Q1"
        ).strip().upper()
        if qtr not in QUARTER_OPTIONS:
            qtr = "Q1"

        rows.append({
            "seq": seq_from_display_id(ent.display_id) or idx,
            "entity_id": ent.display_id.strip(),
            "entity_name": ent.entity_name,
            "discovery_fy": disc_fy,
            "is_baseline": bool(custom.get("v10_is_baseline", disc_fy == FY_OPTIONS[0])),
            "p8": scores[8],
            "p2": scores[2],
            "p6": scores[6],
            "p3": scores[3],
            "p9": scores[9],
            "prior_inh": prior_inh_val,
            "p1": scores[1],
            "p4": scores[4],
            "p5": scores[5],
            "p7": scores[7],
            "prior_ctl": prior_ctl_val,
            "target_qtr": qtr,
            "execution_status": exec_status,
            "status_by_fy": status_by_fy,
            "audit_id": active_fy_audit.display_id.strip() if active_fy_audit else None,
            "disable_date": ent.disable_date.isoformat() if ent.disable_date else None,
            "disable_reason": ent.disable_reason,
            "entry_date": str(custom.get("v10_entry_date")).strip() if custom.get("v10_entry_date") else None,
            "lifecycle_remarks": str(custom.get("v10_lifecycle_remarks")).strip() if custom.get("v10_lifecycle_remarks") else (ent.disable_reason or None),
        })

    return compute_v10_workbook(rows, active_fy=fy, config=cfg)


def era_payload_from_scores(scores: dict[int, int], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    w_inh = {int(r["param_number"]): str(q2(Decimal(str(r["weight_num"])))) for r in cfg["table_1a"]}
    w_ctl = {int(r["param_number"]): str(q2(Decimal(str(r["weight_num"])))) for r in cfg["table_1b"]}
    out: list[dict[str, Any]] = []
    for p in (8, 2, 6, 3, 9):
        out.append({"axis": "INHERENT", "param_number": p, "score": scores[p], "weightage_pct": w_inh[p]})
    for p in (1, 4, 5, 7):
        out.append({"axis": "CONTROL", "param_number": p, "score": scores[p], "weightage_pct": w_ctl[p]})
    return out
