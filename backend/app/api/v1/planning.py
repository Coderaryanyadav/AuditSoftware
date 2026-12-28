from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.policy import policy_decimal, policy_int
from app.core.rbia_engine import (
    RBI_PARA_22_PARAMETERS,
    SFB_INDUSTRY_BENCHMARK_WEIGHTS,
    cycle_months_for_composite,
    escalation_label,
    evaluate_risk_exposure,
    next_scheduled_quarter_label,
    q2,
    sampling_manday_rule,
    validate_methodology_weights,
)
from app.core.time_utils import ist_today, utc_now
from app.core.upload_guard import validate_upload
from app.models.foundation import AuditLog, User
from app.models.rbia import (
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    CustomFieldDefinition,
    EntityRiskAssessment,
    MethodologyParameter,
    Observation,
    RbiaMethodology,
)

router = APIRouter(tags=["planning"])


class EntityCreateIn(BaseModel):
    entity_name: str = Field(min_length=2, max_length=240)
    entity_type: str = Field(min_length=2, max_length=40)
    business_activity: str = Field(min_length=2, max_length=240)
    department_head_email: EmailStr
    parent_entity_id: int | None = None
    is_fraud_prone: bool = False
    is_aml_cft: bool = False
    is_critical_it: bool = False
    is_new_business_line: bool = False
    is_outsourced: bool = False
    last_closed_audit_date: date | None = None
    custom_data: dict | None = None


class MethodologyCreateIn(BaseModel):
    name: str = Field(min_length=2, max_length=160)


class ParamWeightUpdateIn(BaseModel):
    param_number: int = Field(ge=1, le=99)
    axis: str = Field(min_length=3, max_length=16)
    weightage_pct: Decimal = Field(ge=Decimal("0.00"), le=Decimal("100.00"))


@router.get("/overview")
async def hub_overview(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    active_users = (await session.execute(select(func.count(User.id)).where(User.is_active.is_(True)))).scalar_one()
    log_count = (await session.execute(select(func.count(AuditLog.id)))).scalar_one()
    blocked_count = (await session.execute(select(func.count(AuditLog.id)).where(AuditLog.action_type.in_(["LOGIN_FAIL", "ACCESS_BLOCKED"])))).scalar_one()
    custom_fields = (await session.execute(select(func.count(CustomFieldDefinition.id)).where(CustomFieldDefinition.is_active.is_(True)))).scalar_one()
    entities = (await session.execute(select(func.count(AuditEntity.id)))).scalar_one()
    audits = (await session.execute(select(func.count(Audit.id)))).scalar_one()
    open_obs = (await session.execute(select(func.count(Observation.id)).where(Observation.status != "VERIFIED_CLOSED"))).scalar_one()
    return {
        "active_tier1_users": active_users,
        "immutable_log_events": log_count,
        "blocked_access_events": blocked_count,
        "custom_fields_active": custom_fields,
        "auditable_entities": entities,
        "audit_engagements": audits,
        "open_observations": open_obs,
    }


@router.get("/entities")
async def list_entities(
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (
        await session.execute(select(AuditEntity).order_by(AuditEntity.id.desc()).offset(offset).limit(limit))
    ).scalars().all()
    return [
        {
            "id": e.id,
            "display_id": e.display_id,
            "entity_name": e.entity_name,
            "entity_type": e.entity_type,
            "business_activity": e.business_activity,
            "department_head_email": e.department_head_email,
            "parent_entity_id": e.parent_entity_id,
            "custom_data": e.custom_data,
            "is_fraud_prone": e.is_fraud_prone,
            "is_aml_cft": e.is_aml_cft,
            "is_critical_it": e.is_critical_it,
            "is_new_business_line": e.is_new_business_line,
            "is_outsourced": e.is_outsourced,
            "last_closed_audit_date": e.last_closed_audit_date.isoformat() if e.last_closed_audit_date else None,
        }
        for e in rows
    ]


@router.post("/entities", status_code=201)
async def create_entity(
    payload: EntityCreateIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    valid_entity_types = {"HO_DEPT", "BRANCH", "REGIONAL_OFFICE", "IT_SYSTEM", "PRODUCT", "OUTSOURCED_BC_VENDOR"}
    clean_entity_type = payload.entity_type.strip().upper()
    if clean_entity_type not in valid_entity_types:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid entity_type '{payload.entity_type}'. Must be one of: {', '.join(sorted(valid_entity_types))}.",
        )
    if payload.last_closed_audit_date and payload.last_closed_audit_date > ist_today():
        raise HTTPException(status_code=422, detail="last_closed_audit_date cannot be in the future.")
    clean_name = payload.entity_name.strip()
    dup_ent = (
        await session.execute(select(AuditEntity.id).where(func.lower(AuditEntity.entity_name) == clean_name.lower()))
    ).scalar_one_or_none()
    if dup_ent:
        raise HTTPException(status_code=409, detail="An auditable entity with this name already exists.")
    if payload.parent_entity_id is not None:
        parent = (await session.execute(select(AuditEntity.id).where(AuditEntity.id == payload.parent_entity_id))).scalar_one_or_none()
        if not parent:
            raise HTTPException(status_code=422, detail="parent_entity_id does not exist.")
    did = await generate_display_id(session, "ENT", year=utc_now().year)
    ent = AuditEntity(
        display_id=did,
        entity_name=clean_name,
        entity_type=clean_entity_type,
        business_activity=payload.business_activity.strip(),
        department_head_email=payload.department_head_email.strip().lower(),
        parent_entity_id=payload.parent_entity_id,
        custom_data=payload.custom_data or {},
        is_fraud_prone=payload.is_fraud_prone,
        is_aml_cft=payload.is_aml_cft,
        is_critical_it=payload.is_critical_it,
        is_new_business_line=payload.is_new_business_line,
        is_outsourced=payload.is_outsourced,
        last_closed_audit_date=payload.last_closed_audit_date,
    )
    session.add(ent)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ENT",
        action_type="CREATE",
        record_id=did,
        new_value_json={"entity_name": ent.entity_name, "entity_type": ent.entity_type},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": ent.id, "display_id": did}


@router.post("/methodologies", status_code=201)
async def create_methodology(
    payload: MethodologyCreateIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Creates a clean DRAFT methodology with the 9 RBI Para 22 params and BLANK (0.00) weightages."""
    did = await generate_display_id(session, "MTH", year=utc_now().year)
    low_max = await policy_decimal(session, "low_max", Decimal("1.66"))
    med_max = await policy_decimal(session, "medium_max", Decimal("2.33"))
    mth = RbiaMethodology(
        display_id=did,
        name=payload.name.strip(),
        version=1,
        status="DRAFT",
        cutoff_low_max=low_max,
        cutoff_medium_max=med_max,
    )
    session.add(mth)
    await session.flush()
    for p in RBI_PARA_22_PARAMETERS:
        session.add(
            MethodologyParameter(
                methodology_id=mth.id,
                param_number=p["param_number"],
                parameter_name=p["parameter_name"],
                rbi_reference=p["rbi_reference"],
                axis=p["default_axis"],
                scoring_mode=p["default_scoring_mode"],
                weightage_pct=Decimal("0.00"),
            )
        )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="CREATE",
        record_id=did,
        new_value_json={"name": mth.name, "status": "DRAFT"},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": mth.id, "display_id": did, "status": "DRAFT"}


@router.get("/methodologies")
async def list_methodologies(
    limit: int = Query(default=100, ge=1, le=500),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (
        await session.execute(select(RbiaMethodology).order_by(RbiaMethodology.id.desc()).offset(offset).limit(limit))
    ).scalars().all()
    if not rows:
        return []
    mth_ids = [m.id for m in rows]
    all_params = (
        await session.execute(
            select(MethodologyParameter)
            .where(MethodologyParameter.methodology_id.in_(mth_ids))
            .order_by(MethodologyParameter.methodology_id, MethodologyParameter.param_number)
        )
    ).scalars().all()
    params_by_mth: dict[int, list[MethodologyParameter]] = {}
    for p in all_params:
        params_by_mth.setdefault(p.methodology_id, []).append(p)
    out = []
    for m in rows:
        params = params_by_mth.get(m.id, [])
        validation = validate_methodology_weights([(p.axis, p.weightage_pct) for p in params])
        out.append(
            {
                "id": m.id,
                "display_id": m.display_id,
                "name": m.name,
                "version": m.version,
                "status": m.status,
                "inherent_sum": str(validation["inherent_sum"]),
                "control_sum": str(validation["control_sum"]),
                "cutoff_low_max": str(q2(m.cutoff_low_max)),
                "cutoff_medium_max": str(q2(m.cutoff_medium_max)),
                "weights_valid": validation["is_valid"],
                "parameters": [
                    {
                        "param_number": p.param_number,
                        "parameter_name": p.parameter_name,
                        "rbi_reference": p.rbi_reference,
                        "axis": p.axis,
                        "scoring_mode": p.scoring_mode,
                        "weightage_pct": str(q2(p.weightage_pct)),
                    }
                    for p in params
                ],
            }
        )
    return out


@router.post("/methodologies/{methodology_id}/load-sfb-benchmark")
async def load_sfb_benchmark(
    methodology_id: int,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    mth = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.id == methodology_id))).scalar_one_or_none()
    if not mth:
        raise HTTPException(status_code=404, detail="Methodology not found.")
    if mth.status != "DRAFT":
        raise HTTPException(status_code=409, detail="Only DRAFT methodologies can update weights.")
    params = (
        await session.execute(select(MethodologyParameter).where(MethodologyParameter.methodology_id == mth.id))
    ).scalars().all()
    for p in params:
        if p.param_number in SFB_INDUSTRY_BENCHMARK_WEIGHTS:
            axis, weight = SFB_INDUSTRY_BENCHMARK_WEIGHTS[p.param_number]
            p.axis = axis
            p.weightage_pct = weight
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="UPDATE",
        record_id=mth.display_id,
        new_value_json={"action": "LOAD_SFB_INDUSTRY_BENCHMARK"},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "display_id": mth.display_id}


@router.patch("/methodologies/{methodology_id}/weights")
async def update_methodology_weights(
    methodology_id: int,
    updates: list[ParamWeightUpdateIn],
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    mth = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.id == methodology_id))).scalar_one_or_none()
    if not mth:
        raise HTTPException(status_code=404, detail="Methodology not found.")
    if mth.status != "DRAFT":
        raise HTTPException(status_code=409, detail="Only DRAFT methodologies can update weights.")
    params = (
        await session.execute(select(MethodologyParameter).where(MethodologyParameter.methodology_id == mth.id))
    ).scalars().all()
    by_num = {p.param_number: p for p in params}
    old_weights = [
        {"param_number": p.param_number, "axis": p.axis, "weightage_pct": str(p.weightage_pct)}
        for p in sorted(params, key=lambda x: x.param_number)
    ]
    for u in updates:
        if u.param_number not in by_num:
            raise HTTPException(status_code=422, detail=f"Unknown param_number {u.param_number} for methodology.")
        by_num[u.param_number].axis = u.axis.upper()
        by_num[u.param_number].weightage_pct = q2(u.weightage_pct)
    try:
        validation = validate_methodology_weights([(p.axis, p.weightage_pct) for p in params])
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    new_weights = [
        {"param_number": p.param_number, "axis": p.axis, "weightage_pct": str(p.weightage_pct)}
        for p in sorted(params, key=lambda x: x.param_number)
    ]
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="UPDATE",
        record_id=mth.display_id,
        old_value_json={"weights": old_weights},
        new_value_json={"weights": new_weights},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {
        "inherent_sum": str(validation["inherent_sum"]),
        "control_sum": str(validation["control_sum"]),
        "weights_valid": validation["is_valid"],
    }


@router.get("/planning/matrix")
async def get_risk_exposure_matrix(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    eras = (await session.execute(select(EntityRiskAssessment).order_by(EntityRiskAssessment.id.desc()))).scalars().all()
    plans = (await session.execute(select(AnnualAuditPlan).order_by(AnnualAuditPlan.id.desc()))).scalars().all()
    entities = {e.id: e for e in (await session.execute(select(AuditEntity))).scalars().all()}
    cells: dict[str, list[dict]] = {c: [] for c in ("A", "B", "C", "D", "E", "F", "G", "H", "I")}
    seen_entities: set[int] = set()
    for era in eras:
        if era.entity_id in seen_entities:
            continue
        seen_entities.add(era.entity_id)
        cell_key = "C" if era.escalated_to_cell_c else era.matrix_cell
        if cell_key not in cells:
            continue
        ent = entities.get(era.entity_id)
        cells[cell_key].append(
            {
                "era_display_id": era.display_id,
                "entity_display_id": ent.display_id if ent else "",
                "entity_name": ent.entity_name if ent else "",
                "inherent_score": str(era.inherent_numeric_score),
                "control_score": str(era.control_numeric_score),
                "composite_rating": era.composite_rating,
                "inherent_trend": era.inherent_trend,
                "control_trend": era.control_trend,
                "escalated_to_cell_c": era.escalated_to_cell_c,
            }
        )
    return {
        "cells": cells,
        "plans": [
            {
                "id": p.id,
                "display_id": p.display_id,
                "financial_year": p.financial_year,
                "entity_id": p.entity_id,
                "entity_name": entities[p.entity_id].entity_name if p.entity_id in entities else "",
                "cycle_months": p.cycle_months,
                "planned_quarter": p.planned_quarter,
                "plan_tier": p.plan_tier,
                "mandatory_100_pct_testing": p.mandatory_100_pct_testing,
                "is_surprise_check": p.is_surprise_check,
                "status": p.status,
            }
            for p in plans
        ],
    }


@router.post("/planning/auto-generate-plan", status_code=201)
async def auto_generate_annual_plan(
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Auto-generate PLN-YYYY-000000001 rows from ERA records into Q1-Q4 tiers."""
    from sqlalchemy import text

    await session.execute(text("SELECT pg_advisory_xact_lock(724092)"))
    eras = (await session.execute(select(EntityRiskAssessment).order_by(EntityRiskAssessment.id.desc()))).scalars().all()
    existing_fy_entity = set(
        (await session.execute(select(AnnualAuditPlan.financial_year, AnnualAuditPlan.entity_id))).all()
    )
    created: list[str] = []
    for era in eras:
        if (era.financial_year, era.entity_id) in existing_fy_entity:
            continue
        existing_fy_entity.add((era.financial_year, era.entity_id))
        f_high = await policy_int(session, "freq_eh_vh_h_months", 12)
        f_med = await policy_int(session, "freq_medium_months", 24)
        f_low = await policy_int(session, "freq_low_months", 36)
        if era.matrix_cell == "C" or era.escalated_to_cell_c:
            tier, quarter, cycle = "TIER_1", "Q1", f_high
        elif era.matrix_cell in ("B", "F"):
            tier, quarter, cycle = "TIER_2", "Q2", f_high
        elif era.matrix_cell in ("A", "E", "I"):
            tier, quarter, cycle = "TIER_3", "Q3", f_high
        elif era.matrix_cell in ("D", "H"):
            tier, quarter, cycle = "CYCLE_24M", "Q4", f_med
        else:
            tier, quarter, cycle = "CYCLE_36M", "Q4", f_low

        did = await generate_display_id(session, "PLN", year=utc_now().year)
        session.add(
            AnnualAuditPlan(
                display_id=did,
                financial_year=era.financial_year,
                entity_id=era.entity_id,
                era_id=era.id,
                cycle_months=cycle,
                planned_quarter=quarter,
                plan_tier=tier,
                mandatory_100_pct_testing=era.mandatory_100_pct_testing,
                is_surprise_check=(era.matrix_cell == "G"),
                status="PLANNED",
            )
        )
        created.append(did)

    if created:
        await write_audit_log(
            session,
            actor_email=principal.email,
            actor_role=principal.role,
            module_name="PLN",
            action_type="CREATE",
            new_value_json={"generated_count": len(created), "plan_ids": created},
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
        await session.commit()
    return {"created_count": len(created), "plan_ids": created}


class MethodologyLockIn(BaseModel):
    acb_resolution_date: date
    acb_reference_number: str
    acb_minutes_pdf_url: str


class EraParamScoreIn(BaseModel):
    param_number: int
    score: int
    raw_fact: str = ""


class EraCreateIn(BaseModel):
    entity_id: int
    methodology_id: int
    financial_year: str = "FY 2026-27"
    last_audited_quarter: str | None = None
    scores: list[EraParamScoreIn]


def _normalize_quarter(raw: str | None) -> str | None:
    if raw is None or not raw.strip():
        return None
    q = raw.strip().upper()
    if q not in ("Q1", "Q2", "Q3", "Q4"):
        raise HTTPException(status_code=422, detail="last_audited_quarter must be Q1, Q2, Q3, Q4, or empty.")
    return q


@router.post("/methodologies/{methodology_id}/lock")
async def lock_methodology(
    methodology_id: int,
    payload: MethodologyLockIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE may lock an RBIA Methodology.")
    mth = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.id == methodology_id).with_for_update())).scalar_one_or_none()
    if not mth:
        raise HTTPException(status_code=404, detail="Methodology not found.")
    if mth.status == "ACB_APPROVED_LOCKED":
        raise HTTPException(status_code=409, detail="Methodology is already locked.")
    pdf_url = payload.acb_minutes_pdf_url.strip()
    if not pdf_url.startswith("upload://") and not (mth.acb_minutes_pdf_url and mth.acb_minutes_pdf_url.startswith("upload://")):
        raise HTTPException(status_code=422, detail="Upload a verified ACB Minutes PDF before locking methodology.")
    params = (await session.execute(select(MethodologyParameter).where(MethodologyParameter.methodology_id == mth.id))).scalars().all()
    validation = validate_methodology_weights([(p.axis, p.weightage_pct) for p in params])
    if not validation["is_valid"]:
        raise HTTPException(status_code=422, detail="Inherent and Control weights must each sum to exactly 100.00% before locking.")
    mth.status = "ACB_APPROVED_LOCKED"
    mth.acb_resolution_date = payload.acb_resolution_date
    mth.acb_reference_number = payload.acb_reference_number.strip()
    mth.acb_minutes_pdf_url = mth.acb_minutes_pdf_url if (mth.acb_minutes_pdf_url and mth.acb_minutes_pdf_url.startswith("upload://")) else pdf_url
    mth.locked_at_utc = utc_now()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="LOCK",
        record_id=mth.display_id,
        new_value_json={"acb_reference_number": mth.acb_reference_number},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "display_id": mth.display_id, "status": mth.status}


@router.post("/methodologies/{methodology_id}/upload-minutes")
async def upload_methodology_minutes(
    methodology_id: int,
    request: Request,
    file: UploadFile = File(...),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    mth = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.id == methodology_id))).scalar_one_or_none()
    if not mth:
        raise HTTPException(status_code=404, detail="Methodology not found.")
    if mth.status == "ACB_APPROVED_LOCKED":
        raise HTTPException(status_code=409, detail="Locked methodology minutes cannot be overwritten.")
    raw = await file.read(25 * 1024 * 1024 + 1)
    try:
        meta = validate_upload(file.filename or "", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if meta["extension"] != ".pdf":
        raise HTTPException(status_code=400, detail="ACB Minutes must be a valid PDF file.")

    # Row-locked re-read prevents overwriting minutes if a concurrent lock committed during file.read()
    mth_locked = (
        await session.execute(
            select(RbiaMethodology)
            .where(RbiaMethodology.id == methodology_id)
            .with_for_update()
            .execution_options(populate_existing=True)
        )
    ).scalar_one_or_none()
    if not mth_locked or mth_locked.status != "DRAFT":
        raise HTTPException(status_code=409, detail="Only DRAFT methodology minutes can be uploaded or replaced.")

    import os
    from pathlib import Path

    upload_dir = Path(os.getenv("UPLOAD_DIR", "/app/uploads")).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = (upload_dir / Path(meta["safe_filename"]).name).resolve()
    if dest.parent != upload_dir:
        raise HTTPException(status_code=400, detail="Invalid upload destination path.")
    tmp = dest.with_suffix(dest.suffix + ".tmp")
    tmp.write_bytes(raw)
    os.replace(tmp, dest)

    # Seal an AES-256-GCM + AAD encrypted copy inside the Evidence Vault
    import logging

    from app.core.evidence_vault import seal_artifact

    try:
        seal_artifact(raw, scope_type="MTH", record_id=mth_locked.display_id)
    except Exception as exc:
        logging.getLogger(__name__).warning("Evidence vault seal skipped for %s: %s", mth_locked.display_id, exc)

    mth_locked.acb_minutes_pdf_url = f"upload://{meta['safe_filename']}"
    mth_locked.acb_minutes_sha256 = meta["sha256"]
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="UPDATE",
        record_id=mth_locked.display_id,
        new_value_json={"acb_minutes_file": meta["safe_filename"], "sha256": meta["sha256"]},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "safe_filename": meta["safe_filename"], "sha256": meta["sha256"]}


@router.post("/methodologies/{methodology_id}/clone", status_code=201)
async def clone_methodology(
    methodology_id: int,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    src = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.id == methodology_id))).scalar_one_or_none()
    if not src:
        raise HTTPException(status_code=404, detail="Methodology not found.")
    max_ver = (
        await session.execute(select(func.coalesce(func.max(RbiaMethodology.version), 0)).where(RbiaMethodology.name == src.name))
    ).scalar_one()
    did = await generate_display_id(session, "MTH", year=utc_now().year)
    cloned = RbiaMethodology(
        display_id=did,
        name=src.name,
        version=int(max_ver) + 1,
        status="DRAFT",
        cutoff_low_max=src.cutoff_low_max,
        cutoff_medium_max=src.cutoff_medium_max,
    )
    session.add(cloned)
    await session.flush()
    src_params = (await session.execute(select(MethodologyParameter).where(MethodologyParameter.methodology_id == src.id))).scalars().all()
    for p in src_params:
        session.add(
            MethodologyParameter(
                methodology_id=cloned.id,
                param_number=p.param_number,
                parameter_name=p.parameter_name,
                rbi_reference=p.rbi_reference,
                axis=p.axis,
                scoring_mode=p.scoring_mode,
                weightage_pct=p.weightage_pct,
                band_criteria_json=p.band_criteria_json,
            )
        )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="CREATE",
        record_id=did,
        new_value_json={"cloned_from": src.display_id, "version": cloned.version},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": cloned.id, "display_id": did, "version": cloned.version}


@router.get("/eras")
async def list_eras(
    limit: int = Query(default=200, ge=1, le=1000),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (
        await session.execute(select(EntityRiskAssessment).order_by(EntityRiskAssessment.id.desc()).offset(offset).limit(limit))
    ).scalars().all()
    ent_ids = list({r.entity_id for r in rows})
    entities = (
        {e.id: e.entity_name for e in (await session.execute(select(AuditEntity).where(AuditEntity.id.in_(ent_ids)))).scalars().all()}
        if ent_ids
        else {}
    )
    return [
        {
            "id": r.id,
            "display_id": r.display_id,
            "entity_id": r.entity_id,
            "entity_name": entities.get(r.entity_id, ""),
            "methodology_id": r.methodology_id,
            "financial_year": r.financial_year,
            "inherent_numeric_score": str(r.inherent_numeric_score),
            "control_numeric_score": str(r.control_numeric_score),
            "inherent_rating": r.inherent_rating,
            "control_rating": r.control_rating,
            "matrix_cell": r.matrix_cell,
            "composite_rating": r.composite_rating,
            "inherent_trend": r.inherent_trend,
            "control_trend": r.control_trend,
            "escalated_to_cell_c": r.escalated_to_cell_c,
            "mandatory_100_pct_testing": r.mandatory_100_pct_testing,
            "cycle_months": cycle_months_for_composite(r.composite_rating),
            "escalation_label": escalation_label(r.matrix_cell, r.composite_rating, r.escalated_to_cell_c),
            "sampling_rule": sampling_manday_rule(r.composite_rating, r.escalated_to_cell_c),
            "last_audited_quarter": r.last_audited_quarter,
            "next_scheduled_quarter": r.next_scheduled_quarter or next_scheduled_quarter_label(r.last_audited_quarter),
            "is_hia_override": r.is_hia_override,
            "parameter_inputs_json": r.parameter_inputs_json,
        }
        for r in rows
    ]


def _compute_era_payload(
    ent: AuditEntity,
    mth: RbiaMethodology,
    params: list[MethodologyParameter],
    payload: EraCreateIn,
    prior: EntityRiskAssessment | None,
) -> tuple[list[tuple[int, Decimal]], list[tuple[int, Decimal]], list[dict], object]:
    score_map = {s.param_number: s.score for s in payload.scores}
    raw_fact_map = {s.param_number: s.raw_fact for s in payload.scores}
    inh_entries: list[tuple[int, Decimal]] = []
    ctl_entries: list[tuple[int, Decimal]] = []
    inputs_log: list[dict] = []

    for p in sorted(params, key=lambda x: x.param_number):
        # Day-1 Unaudited Default Rule: Params (1) & (7) auto-default to 3
        if ent.last_closed_audit_date is None and p.param_number in (1, 7):
            raw_score = 3
        elif p.param_number not in score_map:
            raise HTTPException(
                status_code=422,
                detail=f"Missing required score for RBI Para 22 parameter {p.param_number}.",
            )
        else:
            raw_score = score_map[p.param_number]
        if not (1 <= raw_score <= 3):
            raise HTTPException(status_code=422, detail=f"Parameter {p.param_number} score must be between 1 and 3.")
        if p.axis == "INHERENT":
            inh_entries.append((raw_score, p.weightage_pct))
        elif p.axis == "CONTROL":
            ctl_entries.append((raw_score, p.weightage_pct))
        elif p.axis == "SPLIT":
            half = q2(p.weightage_pct / Decimal("2"))
            inh_entries.append((raw_score, half))
            ctl_entries.append((raw_score, p.weightage_pct - half))
        weighted_score = q2(Decimal(raw_score) * (q2(p.weightage_pct) / Decimal("100.00")))
        inputs_log.append({
            "param_number": p.param_number,
            "score": raw_score,
            "axis": p.axis,
            "weight": str(q2(p.weightage_pct)),
            "weighted_score": str(weighted_score),
            "raw_fact": raw_fact_map.get(p.param_number, ""),
        })

    res = evaluate_risk_exposure(
        inh_entries,
        ctl_entries,
        prior_inherent_score=prior.inherent_numeric_score if prior else None,
        prior_control_score=prior.control_numeric_score if prior else None,
        cutoff_low_max=mth.cutoff_low_max,
        cutoff_medium_max=mth.cutoff_medium_max,
    )
    return inh_entries, ctl_entries, inputs_log, res


@router.post("/eras/preview")
async def preview_era(
    payload: EraCreateIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Pure-Decimal server-side preview matching RBI_RBIA_Audit_Universe_Scoring_Engine-v4.xlsx."""
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == payload.entity_id))).scalar_one_or_none()
    if not ent:
        raise HTTPException(status_code=404, detail="Entity not found.")
    mth = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.id == payload.methodology_id))).scalar_one_or_none()
    if not mth:
        raise HTTPException(status_code=404, detail="Methodology not found.")
    params = (await session.execute(select(MethodologyParameter).where(MethodologyParameter.methodology_id == mth.id))).scalars().all()
    validation = validate_methodology_weights([(p.axis, p.weightage_pct) for p in params])
    if not validation["is_valid"]:
        raise HTTPException(status_code=422, detail="Methodology weights must sum to 100.00% / 100.00%.")
    prior = (
        await session.execute(
            select(EntityRiskAssessment)
            .where(EntityRiskAssessment.entity_id == ent.id)
            .order_by(EntityRiskAssessment.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    last_q = _normalize_quarter(payload.last_audited_quarter)
    next_q = next_scheduled_quarter_label(last_q)
    _, _, inputs_log, res = _compute_era_payload(ent, mth, list(params), payload, prior)
    return {
        "entity_display_id": ent.display_id,
        "inherent_numeric_score": str(res.inherent_score),
        "control_numeric_score": str(res.control_score),
        "inherent_rating": res.inherent_rating,
        "control_rating": res.control_rating,
        "matrix_cell": res.matrix_cell,
        "composite_rating": res.composite_rating,
        "cycle_months": res.cycle_months,
        "inherent_trend": res.inherent_trend,
        "control_trend": res.control_trend,
        "escalated_to_cell_c": res.escalated_to_cell_c,
        "mandatory_100_pct_testing": res.mandatory_100_pct_testing,
        "escalation_label": escalation_label(res.matrix_cell, res.composite_rating, res.escalated_to_cell_c),
        "sampling_rule": sampling_manday_rule(res.composite_rating, res.escalated_to_cell_c),
        "last_audited_quarter": last_q,
        "next_scheduled_quarter": next_q,
        "prior_inherent_score": str(prior.inherent_numeric_score) if prior else None,
        "prior_control_score": str(prior.control_numeric_score) if prior else None,
        "parameters": inputs_log,
    }


@router.post("/eras", status_code=201)
async def create_era(
    payload: EraCreateIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == payload.entity_id))).scalar_one_or_none()
    if not ent:
        raise HTTPException(status_code=404, detail="Entity not found.")
    mth = (await session.execute(select(RbiaMethodology).where(RbiaMethodology.id == payload.methodology_id))).scalar_one_or_none()
    if not mth:
        raise HTTPException(status_code=404, detail="Methodology not found.")
    if mth.status != "ACB_APPROVED_LOCKED":
        raise HTTPException(status_code=409, detail="ERA scoring requires an ACB_APPROVED_LOCKED methodology.")
    existing_era = (
        await session.execute(
            select(EntityRiskAssessment.id).where(
                EntityRiskAssessment.entity_id == ent.id,
                EntityRiskAssessment.methodology_id == mth.id,
                EntityRiskAssessment.financial_year == payload.financial_year,
            )
        )
    ).scalar_one_or_none()
    if existing_era:
        raise HTTPException(status_code=409, detail="An ERA already exists for this entity, methodology, and financial year.")
    params = (await session.execute(select(MethodologyParameter).where(MethodologyParameter.methodology_id == mth.id))).scalars().all()
    validation = validate_methodology_weights([(p.axis, p.weightage_pct) for p in params])
    if not validation["is_valid"]:
        raise HTTPException(status_code=422, detail="Methodology weights must sum to 100.00% / 100.00% before scoring an ERA.")

    prior = (
        await session.execute(
            select(EntityRiskAssessment)
            .where(EntityRiskAssessment.entity_id == ent.id)
            .order_by(EntityRiskAssessment.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()

    last_q = _normalize_quarter(payload.last_audited_quarter)
    next_q = next_scheduled_quarter_label(last_q)
    _, _, inputs_log, res = _compute_era_payload(ent, mth, list(params), payload, prior)
    did = await generate_display_id(session, "ERA", year=utc_now().year)
    era = EntityRiskAssessment(
        display_id=did,
        entity_id=ent.id,
        methodology_id=mth.id,
        financial_year=payload.financial_year,
        inherent_numeric_score=res.inherent_score,
        control_numeric_score=res.control_score,
        inherent_rating=res.inherent_rating,
        control_rating=res.control_rating,
        matrix_cell=res.matrix_cell,
        composite_rating=res.composite_rating,
        inherent_trend=res.inherent_trend,
        control_trend=res.control_trend,
        escalated_to_cell_c=res.escalated_to_cell_c,
        mandatory_100_pct_testing=res.mandatory_100_pct_testing,
        last_audited_quarter=last_q,
        next_scheduled_quarter=next_q,
        parameter_inputs_json=inputs_log,
    )
    session.add(era)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ERA",
        action_type="CREATE",
        record_id=did,
        new_value_json={"entity": ent.display_id, "cell": res.matrix_cell, "composite": res.composite_rating},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {
        "id": era.id,
        "display_id": did,
        "inherent_numeric_score": str(res.inherent_score),
        "control_numeric_score": str(res.control_score),
        "inherent_rating": res.inherent_rating,
        "control_rating": res.control_rating,
        "matrix_cell": res.matrix_cell,
        "composite_rating": res.composite_rating,
        "cycle_months": res.cycle_months,
        "inherent_trend": res.inherent_trend,
        "control_trend": res.control_trend,
        "escalated_to_cell_c": res.escalated_to_cell_c,
        "mandatory_100_pct_testing": res.mandatory_100_pct_testing,
        "escalation_label": escalation_label(res.matrix_cell, res.composite_rating, res.escalated_to_cell_c),
        "sampling_rule": sampling_manday_rule(res.composite_rating, res.escalated_to_cell_c),
        "last_audited_quarter": last_q,
        "next_scheduled_quarter": next_q,
        "parameter_inputs_json": inputs_log,
    }


@router.post("/entities/bulk-import", status_code=201)
async def bulk_import_entities(
    request: Request,
    file: UploadFile = File(...),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 7: Bulk CSV import of auditable entities."""
    import csv
    from io import StringIO

    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager may bulk-import entities.")
    raw = await file.read(2 * 1024 * 1024 + 1)
    if len(raw) > 2 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="CSV exceeds 2 MB limit.")
    try:
        text_body = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=400, detail="CSV must be UTF-8 encoded.") from exc
    reader = csv.DictReader(StringIO(text_body))
    valid_types = {"HO_DEPT", "BRANCH", "REGIONAL_OFFICE", "IT_SYSTEM", "PRODUCT", "OUTSOURCED_BC_VENDOR"}
    created: list[str] = []
    skipped = 0
    for row in reader:
        name = (row.get("entity_name") or "").strip()
        etype = (row.get("entity_type") or "").strip().upper()
        activity = (row.get("business_activity") or "General Banking").strip()
        head = (row.get("department_head_email") or "").strip().lower()
        if not name or etype not in valid_types or "@" not in head:
            skipped += 1
            continue
        did = await generate_display_id(session, "ENT", year=utc_now().year)
        session.add(
            AuditEntity(
                display_id=did,
                entity_name=name[:200],
                entity_type=etype,
                business_activity=activity[:200],
                department_head_email=head[:320],
            )
        )
        created.append(did)
    if created:
        await write_audit_log(
            session,
            actor_email=principal.email,
            actor_role=principal.role,
            module_name="ENT",
            action_type="CREATE",
            record_id="BULK_IMPORT",
            new_value_json={"created_count": len(created), "skipped_count": skipped},
            ip_address=request.client.host if request.client else None,
            user_agent=request.headers.get("user-agent"),
        )
    await session.commit()
    return {"created_count": len(created), "skipped_count": skipped, "display_ids": created[:50]}


class EntityRetireIn(BaseModel):
    reason: str


@router.post("/entities/{entity_id}/retire")
async def retire_entity(
    entity_id: int,
    payload: EntityRetireIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 7: Soft-retire an auditable entity."""
    from sqlalchemy import text

    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager may retire entities.")
    if not payload.reason.strip():
        raise HTTPException(status_code=422, detail="A retirement reason is required.")
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == entity_id).with_for_update())).scalar_one_or_none()
    if not ent:
        raise HTTPException(status_code=404, detail="Entity not found.")
    await session.execute(
        text("UPDATE audit_entities SET is_retired = TRUE, retired_at_utc = :now, retired_reason = :r WHERE id = :id"),
        {"now": utc_now(), "r": payload.reason.strip(), "id": entity_id},
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ENT",
        action_type="STATUS_CHANGE",
        record_id=ent.display_id,
        new_value_json={"is_retired": True, "reason": payload.reason.strip()},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "display_id": ent.display_id, "is_retired": True}


class ParameterScoreIn(BaseModel):
    parameter_number: int
    raw_metric_value: str
    evidence_ref: str | None = None


@router.post("/eras/{era_id}/parameter-scores", status_code=201)
async def add_era_parameter_score(
    era_id: int,
    payload: ParameterScoreIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 13: Record raw MIS evidence value for an RBI Para 22 parameter."""
    from sqlalchemy import text

    era = (await session.execute(select(EntityRiskAssessment).where(EntityRiskAssessment.id == era_id))).scalar_one_or_none()
    if not era:
        raise HTTPException(status_code=404, detail="ERA not found.")
    if not (1 <= payload.parameter_number <= 20):
        raise HTTPException(status_code=422, detail="parameter_number must be between 1 and 20.")
    await session.execute(
        text(
            "INSERT INTO entity_parameter_scores (era_id, parameter_number, raw_metric_value, evidence_ref, verified_by_email) "
            "VALUES (:eid, :pn, :val, :ref, :by) "
            "ON CONFLICT (era_id, parameter_number) DO UPDATE SET raw_metric_value = EXCLUDED.raw_metric_value, "
            "evidence_ref = EXCLUDED.evidence_ref, verified_by_email = EXCLUDED.verified_by_email"
        ),
        {
            "eid": era_id,
            "pn": payload.parameter_number,
            "val": payload.raw_metric_value.strip()[:200],
            "ref": (payload.evidence_ref or "").strip()[:500] or None,
            "by": principal.email,
        },
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ERA",
        action_type="UPDATE",
        record_id=era.display_id,
        new_value_json={"parameter_number": payload.parameter_number, "raw_metric_value": payload.raw_metric_value.strip()},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "era_display_id": era.display_id, "parameter_number": payload.parameter_number}


class PlanDeferIn(BaseModel):
    new_quarter: str
    justification: str


@router.post("/plans/{plan_id}/defer")
async def defer_annual_plan(
    plan_id: int,
    payload: PlanDeferIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 16: Defer a planned audit to another quarter with justification."""
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager may defer annual plan items.")
    q = payload.new_quarter.strip().upper()
    if q not in {"Q1", "Q2", "Q3", "Q4"}:
        raise HTTPException(status_code=422, detail="new_quarter must be Q1, Q2, Q3, or Q4.")
    if not payload.justification.strip():
        raise HTTPException(status_code=422, detail="Deferral justification is mandatory.")
    plan = (await session.execute(select(AnnualAuditPlan).where(AnnualAuditPlan.id == plan_id).with_for_update())).scalar_one_or_none()
    if not plan:
        raise HTTPException(status_code=404, detail="Annual audit plan not found.")
    if plan.status in ("IN_PROGRESS", "COMPLETED"):
        raise HTTPException(status_code=409, detail=f"Cannot defer plan in status {plan.status}.")
    old_q = plan.planned_quarter
    plan.planned_quarter = q
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="PLN",
        action_type="UPDATE",
        record_id=plan.display_id,
        old_value_json={"planned_quarter": old_q},
        new_value_json={"planned_quarter": q, "justification": payload.justification.strip()},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "display_id": plan.display_id, "planned_quarter": q}


@router.post("/eras/{era_id}/send-fact-check")
async def send_era_fact_check(
    era_id: int,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 13: Email Department Head with ERA scores & matrix cell for factual confirmation."""
    from app.core.email_service import send_smtp_email

    era = (await session.execute(select(EntityRiskAssessment).where(EntityRiskAssessment.id == era_id))).scalar_one_or_none()
    if not era:
        raise HTTPException(status_code=404, detail="ERA not found.")
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == era.entity_id))).scalar_one_or_none()
    if not ent:
        raise HTTPException(status_code=404, detail="Entity not found.")
    body = (
        f"Dear {ent.department_head_email},\n\n"
        f"Please review and confirm factual accuracy of the Entity Risk Assessment ({era.display_id}) "
        f"for {ent.entity_name} ({ent.display_id}) — {era.financial_year}:\n\n"
        f"  Inherent Risk : {era.inherent_numeric_score} ({era.inherent_rating}) — {era.inherent_trend}\n"
        f"  Control Risk  : {era.control_numeric_score} ({era.control_rating}) — {era.control_trend}\n"
        f"  Matrix Cell   : Cell {era.matrix_cell} ({era.composite_rating})\n"
        f"  Last Qtr / Next Qtr: {era.last_audited_quarter or 'New'} / {era.next_scheduled_quarter or 'Q1 (New Entity - Assign Slot)'}\n\n"
        f"Reply to Internal Audit within 5 business days if any underlying MIS metric needs correction.\n"
    )
    await send_smtp_email(
        recipient=ent.department_head_email,
        subject=f"PRAMAAN — ERA Fact-Check Confirmation ({era.display_id})",
        body_text=body,
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ERA",
        action_type="DISPATCH",
        record_id=era.display_id,
        new_value_json={"fact_check_sent_to": ent.department_head_email},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "era_display_id": era.display_id, "sent_to": ent.department_head_email}
