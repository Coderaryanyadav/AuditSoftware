"""Thin HTTP router for the 4-sheet RBI RBIA v10-FINAL Workbook Engine.

Delegates all PostgreSQL persistence, config management, and audits-first lifecycle
resolution to `app.services.v10_service` (zero local JSON files).
"""
from __future__ import annotations

import csv
import io
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.rbia_engine import next_scheduled_quarter_label, q2
from app.core.upload_guard import MAX_UPLOAD_BYTES, validate_upload
from app.core.v10_engine import (
    DEFAULT_ACTIVE_FY,
    FY_OPTIONS,
    LEDGER_STATUS_OPTIONS,
    QUARTER_OPTIONS,
    compute_v10_workbook,
)
from app.models.rbia import (
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    AuditScheduleOverride,
    EntityRiskAssessment,
    V10MethodologyConfig,
)
from app.schemas.v10 import (
    LedgerStatusPayload,
    MethodologyUpdatePayload,
    UniverseCreatePayload,
    UniverseUpdatePayload,
)
from app.services.v10_service import (
    active_methodology_and_config,
    build_live_workbook,
    delete_config_from_pg,
    load_config_from_pg,
    delete_schedule_override,
    discovery_fy_from_entity,
    era_fy_label,
    era_payload_from_scores,
    extract_scores,
    fy_label_from_display_id,
    save_config_to_pg,
    seq_from_display_id,
    upsert_schedule_override,
)

router = APIRouter(prefix="/v10", tags=["v10-workbook"])

_VALID_RATINGS = ("EH", "VH", "H", "M", "L")
_VALID_CYCLES = (3, 6, 9, 12, 24, 36)
_HUNDRED = Decimal("100.00")


@router.get("/workbook")
async def get_v10_workbook(
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    _principal: Principal = Depends(require_audit_function),
):
    return await build_live_workbook(session, active_fy)


@router.put("/methodology")
async def update_v10_methodology(
    payload: MethodologyUpdatePayload,
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can modify methodology rules and cycles.")
    inh_nums = {p.param_number for p in payload.table_1a}
    ctl_nums = {p.param_number for p in payload.table_1b}
    if inh_nums != {8, 2, 6, 3, 9}:
        raise HTTPException(status_code=422, detail="Table 1A must contain exactly parameters 8, 2, 6, 3, 9.")
    if ctl_nums != {1, 4, 5, 7}:
        raise HTTPException(status_code=422, detail="Table 1B must contain exactly parameters 1, 4, 5, 7.")

    inh_sum = q2(sum((p.weight_num for p in payload.table_1a), Decimal("0.00")))
    ctl_sum = q2(sum((p.weight_num for p in payload.table_1b), Decimal("0.00")))
    if inh_sum != _HUNDRED:
        raise HTTPException(status_code=422, detail=f"Table 1A (Inherent) weights must sum to 100%; got {inh_sum}%.")
    if ctl_sum != _HUNDRED:
        raise HTTPException(status_code=422, detail=f"Table 1B (Control) weights must sum to 100%; got {ctl_sum}%.")

    lo = q2(payload.cutoff_low_max)
    med = q2(payload.cutoff_medium_max)
    if lo >= med:
        raise HTTPException(status_code=422, detail=f"Low max ({lo}) must be strictly less than Medium max ({med}).")

    expected_cells = {f"Cell {c}" for c in "ABCDEFGHI"}
    if set(payload.matrix_cells.keys()) != expected_cells:
        raise HTTPException(status_code=422, detail="Matrix must contain all 9 cells: Cell A through Cell I.")

    new_matrix: dict[str, dict[str, Any]] = {}
    for ck, mc in payload.matrix_cells.items():
        code = mc.code.strip().upper()
        if code not in _VALID_RATINGS:
            raise HTTPException(status_code=422, detail=f"{ck}: rating code must be one of {_VALID_RATINGS}.")
        if mc.cycle_months not in _VALID_CYCLES:
            raise HTTPException(status_code=422, detail=f"{ck}: cycle_months must be one of {_VALID_CYCLES}.")
        new_matrix[ck] = {
            "inherent": mc.inherent,
            "control": mc.control,
            "code": code,
            "label": mc.label.strip(),
            "cycle_months": mc.cycle_months,
        }

    new_cfg: dict[str, Any] = {
        "table_1a": [
            {
                "param_number": p.param_number,
                "parameter": p.parameter.strip(),
                "weight_num": str(q2(p.weight_num)),
                "score_1": p.score_1.strip(),
                "score_2": p.score_2.strip(),
                "score_3": p.score_3.strip(),
            }
            for p in payload.table_1a
        ],
        "table_1b": [
            {
                "param_number": p.param_number,
                "parameter": p.parameter.strip(),
                "weight_num": str(q2(p.weight_num)),
                "score_1": p.score_1.strip(),
                "score_2": p.score_2.strip(),
                "score_3": p.score_3.strip(),
            }
            for p in payload.table_1b
        ],
        "cutoff_low_max": f"{lo:.2f}",
        "cutoff_medium_max": f"{med:.2f}",
        "matrix_cells": new_matrix,
    }
    existing_row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == "default")
        )
    ).scalar_one_or_none()
    if existing_row and isinstance(existing_row.config_json, dict):
        if "ra_state" in existing_row.config_json:
            new_cfg["ra_state"] = existing_row.config_json["ra_state"]
        if "plan_quarter_overrides" in existing_row.config_json:
            new_cfg["plan_quarter_overrides"] = existing_row.config_json["plan_quarter_overrides"]
    await save_config_to_pg(session, new_cfg, config_key=active_fy, updated_by_email=principal.email)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="UPDATE",
        record_id="V10_METHODOLOGY",
        new_value_json={"cutoff_low_max": f"{lo:.2f}", "cutoff_medium_max": f"{med:.2f}", "matrix_cycles": {k: v["cycle_months"] for k, v in new_matrix.items()}},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return await build_live_workbook(session, active_fy)


@router.post("/methodology/reset")
async def reset_v10_methodology(
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    force: bool = Query(default=False),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can reset methodology overrides.")
    existing_row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == "default")
        )
    ).scalar_one_or_none()
    if existing_row and isinstance(existing_row.config_json, dict) and not force:
        ra_tabs = set((existing_row.config_json.get("ra_state") or {}).get("year_tabs") or [])
        if active_fy in ra_tabs:
            raise HTTPException(
                status_code=409,
                detail=f"Cannot reset methodology for {active_fy}: active Risk Assessment exists for this year.",
            )
    preserved: dict[str, Any] = {}
    if existing_row and isinstance(existing_row.config_json, dict):
        for k in ("ra_state", "plan_quarter_overrides"):
            if k in existing_row.config_json:
                preserved[k] = existing_row.config_json[k]
    await delete_config_from_pg(session, config_key=active_fy)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="MTH",
        action_type="DELETE",
        record_id="V10_METHODOLOGY_RESET",
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return await build_live_workbook(session, active_fy)


@router.patch("/universe/{entity_id}")
async def update_v10_entity(
    entity_id: str,
    payload: UniverseUpdatePayload,
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager can modify Audit Universe entities.")
    target_id = entity_id.strip().upper()
    entity = (
        await session.execute(select(AuditEntity).where(AuditEntity.display_id == target_id))
    ).scalar_one_or_none()
    if entity is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found in PostgreSQL.")

    data = payload.model_dump(exclude_unset=True)
    custom = dict(entity.custom_data or {})

    if "entity_name" in data and data["entity_name"]:
        entity.entity_name = str(data["entity_name"]).strip()
    if "discovery_fy" in data and data["discovery_fy"]:
        dfy = str(data["discovery_fy"]).strip().upper()
        if dfy not in FY_OPTIONS:
            raise HTTPException(status_code=422, detail=f"Invalid discovery_fy '{dfy}'.")
        custom["v10_discovery_fy"] = dfy
    if "target_qtr" in data and data["target_qtr"]:
        q = str(data["target_qtr"]).strip().upper()
        if q not in QUARTER_OPTIONS:
            raise HTTPException(status_code=422, detail=f"Invalid target_qtr '{q}'.")
        custom["v10_target_qtr"] = q
    if "execution_status" in data and data["execution_status"]:
        if principal.role != "HIA_CAE":
            raise HTTPException(status_code=403, detail="Only HIA_CAE can change Audit Plan status.")
        st = str(data["execution_status"]).strip()
        if st not in LEDGER_STATUS_OPTIONS:
            raise HTTPException(status_code=422, detail=f"Invalid execution_status '{st}'.")
        await upsert_schedule_override(
            session, entity.id, active_fy, st, updated_by_email=principal.email
        )
    if "disable_date" in data:
        raw_dd = str(data["disable_date"] or "").strip()
        if raw_dd == "":
            entity.disable_date = None
            entity.disable_reason = None
        else:
            if len(raw_dd) != 10:
                raise HTTPException(
                    status_code=422,
                    detail="disable_date must be YYYY-MM-DD (or empty to re-enable).",
                )
            try:
                entity.disable_date = date.fromisoformat(raw_dd)
            except ValueError as exc:
                raise HTTPException(
                    status_code=422,
                    detail="disable_date must be YYYY-MM-DD (or empty to re-enable).",
                ) from exc
    if "disable_reason" in data:
        raw_dr = str(data["disable_reason"] or "")
        if "\x00" in raw_dr:
            raise HTTPException(status_code=422, detail="disable_reason must not contain null bytes.")
        entity.disable_reason = raw_dr.strip() or None
    if "entry_date" in data:
        raw_ed = str(data["entry_date"] or "").strip()
        if raw_ed == "":
            custom.pop("v10_entry_date", None)
        else:
            if len(raw_ed) != 10:
                raise HTTPException(
                    status_code=422,
                    detail="entry_date must be YYYY-MM-DD.",
                )
            try:
                ed = date.fromisoformat(raw_ed)
            except ValueError as exc:
                raise HTTPException(
                    status_code=422,
                    detail="entry_date must be YYYY-MM-DD.",
                ) from exc
            fy_start = ed.year if ed.month >= 4 else ed.year - 1
            calc_fy = f"FY {fy_start % 100:02d}{(fy_start + 1) % 100:02d}"
            if calc_fy not in FY_OPTIONS:
                raise HTTPException(
                    status_code=422,
                    detail=f"entry_date '{raw_ed}' maps to out-of-range FY '{calc_fy}'.",
                )
            custom["v10_entry_date"] = ed.isoformat()
            custom["v10_discovery_fy"] = calc_fy
            if 4 <= ed.month <= 6:
                custom["v10_target_qtr"] = "Q1"
            elif 7 <= ed.month <= 9:
                custom["v10_target_qtr"] = "Q2"
            elif 10 <= ed.month <= 12:
                custom["v10_target_qtr"] = "Q3"
            else:
                custom["v10_target_qtr"] = "Q4"
    if "lifecycle_remarks" in data:
        raw_rem = str(data["lifecycle_remarks"] or "")
        if "\x00" in raw_rem:
            raise HTTPException(status_code=422, detail="lifecycle_remarks must not contain null bytes.")
        rem = raw_rem.strip()
        if rem:
            custom["v10_lifecycle_remarks"] = rem
        else:
            custom.pop("v10_lifecycle_remarks", None)
    if "prior_inh" in data:
        val = str(data["prior_inh"] or "").strip()
        if val == "":
            custom.pop("v10_prior_inh", None)
        else:
            try:
                raw_dec = Decimal(val)
            except InvalidOperation as exc:
                raise HTTPException(status_code=422, detail="Prior Inherent Score must be a valid decimal.") from exc
            if not raw_dec.is_finite():
                raise HTTPException(status_code=422, detail="Prior Inherent Score must be finite.")
            p_dec = q2(raw_dec)
            if p_dec < Decimal("1.00") or p_dec > Decimal("3.00"):
                raise HTTPException(status_code=422, detail="Prior Inherent Score must be between 1.00 and 3.00.")
            custom["v10_prior_inh"] = f"{p_dec:.2f}"
    if "prior_ctl" in data:
        val = str(data["prior_ctl"] or "").strip()
        if val == "":
            custom.pop("v10_prior_ctl", None)
        else:
            try:
                raw_dec = Decimal(val)
            except InvalidOperation as exc:
                raise HTTPException(status_code=422, detail="Prior Control Score must be a valid decimal.") from exc
            if not raw_dec.is_finite():
                raise HTTPException(status_code=422, detail="Prior Control Score must be finite.")
            p_dec = q2(raw_dec)
            if p_dec < Decimal("1.00") or p_dec > Decimal("3.00"):
                raise HTTPException(status_code=422, detail="Prior Control Score must be between 1.00 and 3.00.")
            custom["v10_prior_ctl"] = f"{p_dec:.2f}"
    entity.custom_data = custom
    flag_modified(entity, "custom_data")

    # Sanity guard: Sunset / Decommission date cannot precede Discovery date
    effective_entry_raw = custom.get("v10_entry_date") or (
        entity.entry_date.isoformat() if getattr(entity, "entry_date", None) else None
    )
    if not effective_entry_raw:
        fy_digits = "".join(ch for ch in str(active_fy) if ch.isdigit())
        if len(fy_digits) >= 2:
            effective_entry_raw = f"20{fy_digits[:2]}-04-01"
    if effective_entry_raw and entity.disable_date is not None:
        try:
            effective_entry_dt = date.fromisoformat(str(effective_entry_raw)[:10])
        except ValueError:
            effective_entry_dt = None
        if effective_entry_dt is not None and entity.disable_date < effective_entry_dt:
            raise HTTPException(
                status_code=422,
                detail=f"Sunset date ({entity.disable_date.isoformat()}) cannot be earlier than Discovery date ({effective_entry_dt.isoformat()}).",
            )

    score_updates = {
        int(k[1:]): v
        for k, v in data.items()
        if k in ("p8", "p2", "p6", "p3", "p9", "p1", "p4", "p5", "p7") and v is not None
    }
    mth, cfg = await active_methodology_and_config(session, config_key=active_fy)
    era = (
        await session.execute(
            select(EntityRiskAssessment)
            .where(EntityRiskAssessment.entity_id == entity.id)
            .order_by(desc(EntityRiskAssessment.id))
            .limit(1)
        )
    ).scalar_one_or_none()
    if score_updates or "target_qtr" in data:
        scores = extract_scores(entity, era)
        scores.update(score_updates)
        qtr = str(custom.get("v10_target_qtr") or (era.last_audited_quarter if era else "Q1") or "Q1").upper()
        if qtr not in QUARTER_OPTIONS:
            qtr = "Q1"

        wb_single = compute_v10_workbook(
            [{
                "seq": seq_from_display_id(entity.display_id) or 1,
                "entity_id": entity.display_id.strip(),
                "entity_name": entity.entity_name,
                "discovery_fy": discovery_fy_from_entity(entity, era),
                "target_qtr": qtr,
                "execution_status": "Planned",
                "prior_inh": custom.get("v10_prior_inh"),
                "prior_ctl": custom.get("v10_prior_ctl"),
                **{f"p{k}": v for k, v in scores.items()},
            }],
            active_fy=active_fy,
            config=cfg,
        )
        u = wb_single["universe"][0]
        db_inh_trend = "New / Baseline" if u["inherent_trend"] == "New / Baseline" else u["inherent_trend"].upper()
        db_ctl_trend = "New / Baseline" if u["control_trend"] == "New / Baseline" else u["control_trend"].upper()
        if era is None:
            if mth is None:
                raise HTTPException(status_code=409, detail="No RBIA methodology exists in PostgreSQL yet.")
            era = EntityRiskAssessment(
                display_id=await generate_display_id(session, "ERA"),
                entity_id=entity.id,
                methodology_id=mth.id,
                financial_year=era_fy_label(discovery_fy_from_entity(entity, era)),
                inherent_numeric_score=Decimal(u["inherent_score"]),
                control_numeric_score=Decimal(u["control_score"]),
                inherent_rating=u["inherent_rating"],
                control_rating=u["control_rating"],
                matrix_cell=u["matrix_letter"],
                composite_rating=u["composite_rating"],
                inherent_trend=db_inh_trend,
                control_trend=db_ctl_trend,
                escalated_to_cell_c=bool(u["escalated"]),
                mandatory_100_pct_testing=bool(u["composite_rating"] == "EH" or u["escalated"]),
                last_audited_quarter=qtr,
                next_scheduled_quarter=next_scheduled_quarter_label(qtr),
                parameter_inputs_json=era_payload_from_scores(scores, cfg),
            )
            session.add(era)
        else:
            era.inherent_numeric_score = Decimal(u["inherent_score"])
            era.control_numeric_score = Decimal(u["control_score"])
            era.inherent_rating = u["inherent_rating"]
            era.control_rating = u["control_rating"]
            era.matrix_cell = u["matrix_letter"]
            era.composite_rating = u["composite_rating"]
            era.inherent_trend = db_inh_trend
            era.control_trend = db_ctl_trend
            era.escalated_to_cell_c = bool(u["escalated"])
            era.mandatory_100_pct_testing = bool(u["composite_rating"] == "EH" or u["escalated"])
            era.last_audited_quarter = qtr
            era.next_scheduled_quarter = next_scheduled_quarter_label(qtr)
            era.parameter_inputs_json = era_payload_from_scores(scores, cfg)

        plan = (
            await session.execute(
                select(AnnualAuditPlan)
                .where(AnnualAuditPlan.entity_id == entity.id)
                .order_by(desc(AnnualAuditPlan.id))
                .limit(1)
            )
        ).scalar_one_or_none()
        if plan is not None:
            plan.cycle_months = int(u["cycle_months"])
            plan.planned_quarter = qtr
            plan.mandatory_100_pct_testing = bool(u["composite_rating"] == "EH" or u["escalated"])

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ENT",
        action_type="UPDATE",
        record_id=entity.display_id,
        new_value_json={k: str(v) for k, v in data.items()},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return await build_live_workbook(session, active_fy)


@router.post("/universe", status_code=201)
async def create_v10_entity(
    payload: UniverseCreatePayload,
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager can create Audit Universe entities.")
    dfy = payload.discovery_fy.strip().upper()
    if dfy not in FY_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Invalid discovery_fy '{dfy}'.")
    q = payload.target_qtr.strip().upper()
    if q not in QUARTER_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Invalid target_qtr '{q}'.")

    ent_type = payload.entity_type.strip().upper()
    if ent_type not in ("HO_DEPT", "BRANCH", "REGIONAL_OFFICE", "IT_SYSTEM", "PRODUCT", "OUTSOURCED_BC_VENDOR"):
        ent_type = "IT_SYSTEM"

    fy_num = int(dfy.replace("FY ", "").strip())
    new_did = await generate_display_id(session, "ENT", year=fy_num)
    custom_data: dict[str, Any] = {"v10_discovery_fy": dfy, "v10_target_qtr": q}
    if payload.entry_date:
        try:
            custom_data["v10_entry_date"] = date.fromisoformat(payload.entry_date[:10]).isoformat()
        except ValueError as exc:
            raise HTTPException(status_code=422, detail="entry_date must be YYYY-MM-DD.") from exc
    entity = AuditEntity(
        display_id=new_did,
        entity_name=payload.entity_name.strip(),
        entity_type=ent_type,
        business_activity=payload.entity_name.strip(),
        department_head_email=principal.email,
        custom_data=custom_data,
    )
    session.add(entity)
    await session.flush()
    init_status = str(payload.execution_status or "Planned").strip()
    if init_status in LEDGER_STATUS_OPTIONS and init_status != "Planned":
        await upsert_schedule_override(
            session, entity.id, active_fy.strip().upper(), init_status, updated_by_email=principal.email
        )

    mth, cfg = await active_methodology_and_config(session, config_key=active_fy)
    if mth is not None:
        scores = {p: int(getattr(payload, f"p{p}")) for p in (8, 2, 6, 3, 9, 1, 4, 5, 7)}
        wb_single = compute_v10_workbook(
            [{
                "seq": seq_from_display_id(new_did) or 1,
                "entity_id": new_did,
                "entity_name": entity.entity_name,
                "discovery_fy": dfy,
                "target_qtr": q,
                "execution_status": "Planned",
                "prior_inh": None,
                "prior_ctl": None,
                **{f"p{k}": v for k, v in scores.items()},
            }],
            active_fy=active_fy,
            config=cfg,
        )
        u = wb_single["universe"][0]
        session.add(
            EntityRiskAssessment(
                display_id=await generate_display_id(session, "ERA"),
                entity_id=entity.id,
                methodology_id=mth.id,
                financial_year=era_fy_label(dfy),
                inherent_numeric_score=Decimal(u["inherent_score"]),
                control_numeric_score=Decimal(u["control_score"]),
                inherent_rating=u["inherent_rating"],
                control_rating=u["control_rating"],
                matrix_cell=u["matrix_letter"],
                composite_rating=u["composite_rating"],
                inherent_trend="New / Baseline",
                control_trend="New / Baseline",
                escalated_to_cell_c=bool(u["escalated"]),
                mandatory_100_pct_testing=bool(u["composite_rating"] == "EH" or u["escalated"]),
                last_audited_quarter=q,
                next_scheduled_quarter=next_scheduled_quarter_label(q),
                parameter_inputs_json=era_payload_from_scores(scores, cfg),
            )
        )

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ENT",
        action_type="CREATE",
        record_id=new_did,
        new_value_json={"entity_name": entity.entity_name, "discovery_fy": dfy, "target_qtr": q},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return await build_live_workbook(session, active_fy)


@router.patch("/ledger/{entity_id}")
async def update_v10_ledger_status(
    entity_id: str,
    payload: LedgerStatusPayload,
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can modify the Audit Plan or Ledger status.")
    st = payload.execution_status.strip()
    if st not in LEDGER_STATUS_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Status must be one of {LEDGER_STATUS_OPTIONS}.")
    target_id = entity_id.strip().upper()
    entity = (
        await session.execute(select(AuditEntity).where(AuditEntity.display_id == target_id))
    ).scalar_one_or_none()
    if entity is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found in PostgreSQL.")

    fy_upper = active_fy.strip().upper()
    # Guard post-finalization immutability: never force-finalize or revert FINALIZED audits from the Ledger
    ent_audits = (
        await session.execute(
            select(Audit)
            .where(Audit.entity_id == entity.id)
            .order_by(desc(Audit.id))
            .with_for_update()
        )
    ).scalars().all()
    for aud in ent_audits:
        if fy_label_from_display_id(aud.display_id) == fy_upper:
            if aud.status == "FINALIZED" and st != "Completed":
                raise HTTPException(
                    status_code=409,
                    detail=f"Cannot change status of FINALIZED audit {aud.display_id} via Ledger override.",
                )
            if aud.status != "FINALIZED" and st == "Completed":
                raise HTTPException(
                    status_code=409,
                    detail=f"Audit {aud.display_id} must be finalized through /api/v1/audits/{aud.id}/finalize before marking Completed.",
                )
            break

    await upsert_schedule_override(
        session, entity.id, fy_upper, st, updated_by_email=principal.email
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="PLN",
        action_type="STATUS_CHANGE",
        record_id=entity.display_id,
        new_value_json={"financial_year": fy_upper, "execution_status": st},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return await build_live_workbook(session, active_fy)


@router.delete("/ledger/{entity_id}")
async def reset_v10_ledger_status(
    entity_id: str,
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can reset a manual Ledger override.")
    target_id = entity_id.strip().upper()
    entity = (
        await session.execute(select(AuditEntity).where(AuditEntity.display_id == target_id))
    ).scalar_one_or_none()
    if entity is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found in PostgreSQL.")
    fy_upper = active_fy.strip().upper()
    removed = await delete_schedule_override(session, entity.id, fy_upper)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="PLN",
        action_type="DELETE",
        record_id=entity.display_id,
        new_value_json={"financial_year": fy_upper, "reset_to_auto": True, "override_removed": removed},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return await build_live_workbook(session, active_fy)


@router.post("/universe/import")
async def import_v10_csv(
    request: Request,
    file: UploadFile = File(...),
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager can bulk-import entities.")

    raw = await file.read(MAX_UPLOAD_BYTES + 1)
    if len(raw) > MAX_UPLOAD_BYTES:
        raise HTTPException(status_code=413, detail="CSV file exceeds maximum allowed size of 25 MB.")
    try:
        meta = validate_upload(file.filename or "", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if meta["extension"] != ".csv":
        raise HTTPException(status_code=400, detail="Only .csv files are accepted for universe import.")
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError as exc:
        raise HTTPException(status_code=422, detail="CSV file must be UTF-8 encoded.") from exc

    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        raise HTTPException(status_code=422, detail="CSV file is empty or missing headers.")

    mth, cfg = await active_methodology_and_config(session, config_key=active_fy)
    imported = 0
    errors: list[str] = []

    for row_idx, raw_row in enumerate(reader, start=2):
        row = {str(k or "").strip().lower(): str(v or "").strip() for k, v in raw_row.items()}
        name = row.get("entity_name") or row.get("auditable_entity") or row.get("name") or ""
        if not name or len(name) < 2:
            errors.append(f"Row {row_idx}: missing entity_name.")
            continue

        entry_date_str = row.get("entry_date", "")
        entry_dt: date | None = None
        disc_fy = row.get("discovery_fy", "").upper()
        qtr = row.get("target_qtr", "").upper()
        if entry_date_str:
            try:
                entry_dt = date.fromisoformat(entry_date_str[:10])
                fy_start = entry_dt.year if entry_dt.month >= 4 else entry_dt.year - 1
                calc_fy = f"FY {fy_start % 100:02d}{(fy_start + 1) % 100:02d}"
                if calc_fy not in FY_OPTIONS:
                    errors.append(f"Row {row_idx}: entry_date '{entry_date_str}' maps to out-of-range FY '{calc_fy}'.")
                    continue
                disc_fy = calc_fy
                if 4 <= entry_dt.month <= 6:
                    qtr = "Q1"
                elif 7 <= entry_dt.month <= 9:
                    qtr = "Q2"
                elif 10 <= entry_dt.month <= 12:
                    qtr = "Q3"
                else:
                    qtr = "Q4"
            except ValueError:
                errors.append(f"Row {row_idx}: invalid entry_date '{entry_date_str}' (expected YYYY-MM-DD).")
                continue
        if disc_fy not in FY_OPTIONS:
            disc_fy = active_fy.strip().upper()
        if qtr not in QUARTER_OPTIONS:
            qtr = "Q1"

        disable_dt: date | None = None
        dd_str = row.get("disable_date", "")
        if dd_str:
            try:
                disable_dt = date.fromisoformat(dd_str[:10])
            except ValueError:
                errors.append(f"Row {row_idx}: invalid disable_date '{dd_str}' (expected YYYY-MM-DD).")
                continue
        if disable_dt is not None and entry_dt is not None and disable_dt < entry_dt:
            errors.append(
                f"Row {row_idx}: disable_date '{disable_dt.isoformat()}' cannot be earlier than entry_date '{entry_dt.isoformat()}'."
            )
            continue

        scores: dict[int, int] = {}
        bad_score = False
        for p in (8, 2, 6, 3, 9, 1, 4, 5, 7):
            val = row.get(f"p{p}", "")
            if not val:
                scores[p] = 2
            else:
                try:
                    n = int(val)
                    if n not in (1, 2, 3):
                        raise ValueError("out of range")
                    scores[p] = n
                except ValueError:
                    errors.append(f"Row {row_idx}: P{p} must be 1, 2, or 3 (got '{val}').")
                    bad_score = True
                    break
        if bad_score:
            continue

        fy_num = int(disc_fy.replace("FY ", "").strip())
        new_did = await generate_display_id(session, "ENT", year=fy_num)
        custom_data_row: dict[str, Any] = {"v10_discovery_fy": disc_fy, "v10_target_qtr": qtr}
        if entry_dt is not None:
            custom_data_row["v10_entry_date"] = entry_dt.isoformat()
        remarks_val = row.get("lifecycle_remarks") or row.get("remarks") or ""
        if remarks_val:
            custom_data_row["v10_lifecycle_remarks"] = remarks_val[:1000]
        entity = AuditEntity(
            display_id=new_did,
            entity_name=name[:240],
            entity_type="IT_SYSTEM",
            business_activity=name[:240],
            department_head_email=principal.email,
            disable_date=disable_dt,
            custom_data=custom_data_row,
        )
        session.add(entity)
        await session.flush()

        if mth is not None:
            wb_single = compute_v10_workbook(
                [{
                    "seq": seq_from_display_id(new_did) or 1,
                    "entity_id": new_did,
                    "entity_name": entity.entity_name,
                    "discovery_fy": disc_fy,
                    "target_qtr": qtr,
                    "execution_status": "Planned",
                    "prior_inh": None,
                    "prior_ctl": None,
                    **{f"p{k}": v for k, v in scores.items()},
                }],
                active_fy=active_fy,
                config=cfg,
            )
            u = wb_single["universe"][0]
            session.add(
                EntityRiskAssessment(
                    display_id=await generate_display_id(session, "ERA"),
                    entity_id=entity.id,
                    methodology_id=mth.id,
                    financial_year=disc_fy,
                    inherent_numeric_score=Decimal(u["inherent_score"]),
                    control_numeric_score=Decimal(u["control_score"]),
                    inherent_rating=u["inherent_rating"],
                    control_rating=u["control_rating"],
                    matrix_cell=u["matrix_letter"],
                    composite_rating=u["composite_rating"],
                    inherent_trend="New / Baseline",
                    control_trend="New / Baseline",
                    escalated_to_cell_c=bool(u["escalated"]),
                    mandatory_100_pct_testing=bool(u["composite_rating"] == "EH" or u["escalated"]),
                    last_audited_quarter=qtr,
                    next_scheduled_quarter=next_scheduled_quarter_label(qtr),
                    parameter_inputs_json=era_payload_from_scores(scores, cfg),
                )
            )
        imported += 1

    await session.commit()
    wb = await build_live_workbook(session, active_fy)
    wb["import_summary"] = {"imported": imported, "skipped": len(errors), "errors": errors[:10]}
    return wb


@router.get("/universe/{entity_id}/suggestions")
async def get_entity_score_suggestions(
    entity_id: str,
    session: AsyncSession = Depends(get_db),
    _principal: Principal = Depends(require_audit_function),
):
    """Continuous risk monitoring: compute recommended P1 (open OBS) & P7 (months elapsed)."""
    from app.core.time_utils import ist_today
    from app.models.rbia import Observation

    target_id = entity_id.strip().upper()
    entity = (
        await session.execute(select(AuditEntity).where(AuditEntity.display_id == target_id))
    ).scalar_one_or_none()
    if entity is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found.")

    # P7: Time elapsed since last closed audit
    today = ist_today()
    if entity.last_closed_audit_date is None:
        p7_rec, p7_reason = 3, "Never audited (Day-1 default)"
    else:
        months = (today.year - entity.last_closed_audit_date.year) * 12 + (today.month - entity.last_closed_audit_date.month)
        if months <= 12:
            p7_rec, p7_reason = 1, f"{months} months since last audit (≤12m)"
        elif months <= 24:
            p7_rec, p7_reason = 2, f"{months} months since last audit (13–24m)"
        else:
            p7_rec, p7_reason = 3, f"{months} months since last audit (>24m)"

    # P1: Previous internal audit reports & open high/repeat observations
    aud_ids = (
        await session.execute(select(Audit.id).where(Audit.entity_id == entity.id))
    ).scalars().all()
    open_high = 0
    repeat_cnt = 0
    if aud_ids:
        obs_rows = (
            await session.execute(
                select(Observation).where(
                    Observation.audit_id.in_(aud_ids),
                    Observation.status != "VERIFIED_CLOSED",
                )
            )
        ).scalars().all()
        open_high = sum(1 for o in obs_rows if o.severity == "H")
        repeat_cnt = sum(1 for o in obs_rows if o.is_repeat_finding)

    if repeat_cnt > 0 or open_high >= 3:
        p1_rec, p1_reason = 3, f"{open_high} open High OBS, {repeat_cnt} repeat"
    elif open_high >= 1:
        p1_rec, p1_reason = 2, f"{open_high} open High OBS within review window"
    else:
        p1_rec, p1_reason = 1, "Zero open High or repeat observations"

    return {
        "entity_id": target_id,
        "p1": {"suggested": p1_rec, "reason": p1_reason},
        "p7": {"suggested": p7_rec, "reason": p7_reason},
    }


@router.post("/plan/snapshot")
async def freeze_fy_plan_snapshot(
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    """Seal an immutable SHA-256 snapshot receipt of the FY Audit Plan into WORM audit_logs."""
    import hashlib
    import json

    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can freeze an official FY snapshot.")

    wb = await build_live_workbook(session, active_fy)
    digest_payload = json.dumps(
        {
            "fy": active_fy,
            "total_entities": wb["methodology"]["summary"]["total_entities"],
            "rating_counts": wb["methodology"]["summary"]["rating_counts"],
            "annual_plan_due": wb["annual_plan"]["total_due"],
        },
        sort_keys=True,
    ).encode("utf-8")
    snapshot_hash = hashlib.sha256(digest_payload).hexdigest()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="PLN",
        action_type="FREEZE_SNAPSHOT",
        record_id=active_fy,
        audit_id_context=f"{active_fy}:{snapshot_hash[:12]}",
        new_value_json={
            "snapshot_hash": snapshot_hash,
            "total_entities": wb["methodology"]["summary"]["total_entities"],
            "annual_plan_due": wb["annual_plan"]["total_due"],
        },
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {
        "active_fy": active_fy,
        "snapshot_hash": snapshot_hash,
        "frozen_by": principal.email,
        "total_entities": wb["methodology"]["summary"]["total_entities"],
        "annual_plan_due": wb["annual_plan"]["total_due"],
    }


@router.delete("/universe/{entity_id}")
async def delete_v10_entity(
    entity_id: str,
    request: Request,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager can remove auditable entities.")
    target_id = entity_id.strip().upper()
    entity = (
        await session.execute(select(AuditEntity).where(AuditEntity.display_id == target_id))
    ).scalar_one_or_none()
    if entity is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found in PostgreSQL.")

    audit_count = (
        await session.execute(select(func.count(Audit.id)).where(Audit.entity_id == entity.id))
    ).scalar_one()
    if audit_count > 0:
        raise HTTPException(
            status_code=409,
            detail=f"Cannot delete {target_id}: {audit_count} linked audit engagement(s) exist. Archive or close them first.",
        )

    await session.execute(delete(AuditScheduleOverride).where(AuditScheduleOverride.entity_id == entity.id))
    await session.execute(delete(AnnualAuditPlan).where(AnnualAuditPlan.entity_id == entity.id))
    await session.execute(delete(EntityRiskAssessment).where(EntityRiskAssessment.entity_id == entity.id))
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ENT",
        action_type="DELETE",
        record_id=entity.display_id,
        old_value_json={"entity_name": entity.entity_name},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    cfg_row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == "default")
        )
    ).scalar_one_or_none()
    if cfg_row and isinstance(cfg_row.config_json, dict):
        snaps = (cfg_row.config_json.get("ra_state") or {}).get("snapshots") or {}
        if isinstance(snaps, dict):
            used_in = [fy for fy, ids in snaps.items() if isinstance(ids, list) and entity.display_id in ids]
            if used_in:
                raise HTTPException(
                    status_code=409,
                    detail=f"Cannot delete {entity.display_id}: referenced in Risk Assessment ({', '.join(sorted(used_in))}). Set a Sunset / Disable date instead.",
                )
    await session.delete(entity)
    await session.commit()
    return await build_live_workbook(session, active_fy)


@router.get("/ra-state")
async def get_ra_state(
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == "default")
        )
    ).scalar_one_or_none()
    cfg = row.config_json if row and isinstance(row.config_json, dict) else {}
    state = cfg.get("ra_state")
    cfg_rows = (
        await session.execute(
            select(V10MethodologyConfig.config_key).where(V10MethodologyConfig.config_key != "default")
        )
    ).scalars().all()
    configured_years = sorted(list(cfg_rows))
    if not isinstance(state, dict):
        return {
            "year_tabs": ["FY 2627"],
            "blank_years": [],
            "frozen_years": [],
            "snapshots": {},
            "prior_scores": {},
            "configured_years": configured_years,
        }
    return {
        "year_tabs": state.get("year_tabs") or ["FY 2627"],
        "blank_years": state.get("blank_years") or [],
        "frozen_years": state.get("frozen_years") or [],
        "snapshots": state.get("snapshots") or {},
        "prior_scores": state.get("prior_scores") or {},
        "configured_years": configured_years,
    }


@router.put("/ra-state")
async def put_ra_state(
    payload: dict[str, Any],
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Only HIA_CAE or Audit_Manager can update RA state.")
    row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == "default")
        )
    ).scalar_one_or_none()
    next_cfg = dict(row.config_json) if row and isinstance(row.config_json, dict) else {}
    prev_tabs = set((next_cfg.get("ra_state") or {}).get("year_tabs") or [])
    new_tabs = list(payload.get("year_tabs") or ["FY 2627"])
    removed_tabs = [t for t in prev_tabs if t not in set(new_tabs)]
    if removed_tabs and principal.role != "HIA_CAE":
        raise HTTPException(
            status_code=403,
            detail=f"Only HIA_CAE can remove Financial Year tabs ({', '.join(removed_tabs)}).",
        )
    added_tabs = [t for t in new_tabs if t not in prev_tabs]
    extra_keys = set((payload.get("snapshots") or {}).keys()) | set((payload.get("prior_scores") or {}).keys())
    check_keys = set(added_tabs) | {k for k in extra_keys if k not in prev_tabs}
    if check_keys:
        cfg_rows = set(
            (
                await session.execute(
                    select(V10MethodologyConfig.config_key).where(V10MethodologyConfig.config_key.in_(list(check_keys)))
                )
            ).scalars().all()
        )
        missing = sorted([t for t in check_keys if t not in cfg_rows])
        if missing:
            raise HTTPException(
                status_code=422,
                detail=f"Cannot create Risk Assessment for {', '.join(missing)}: save its Configurator methodology first.",
            )
    next_cfg["ra_state"] = {
        "year_tabs": new_tabs,
        "blank_years": list(payload.get("blank_years") or []),
        "frozen_years": list(payload.get("frozen_years") or []),
        "snapshots": dict(payload.get("snapshots") or {}),
        "prior_scores": dict(payload.get("prior_scores") or {}),
    }
    await save_config_to_pg(session, next_cfg, updated_by_email=principal.email)
    await session.commit()
    return next_cfg["ra_state"]


@router.get("/plan-overrides")
async def get_plan_overrides(
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == "default")
        )
    ).scalar_one_or_none()
    cfg = row.config_json if row and isinstance(row.config_json, dict) else {}
    overrides = cfg.get("plan_quarter_overrides")
    return overrides if isinstance(overrides, dict) else {}


@router.put("/plan-overrides")
async def put_plan_overrides(
    payload: dict[str, Any],
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can modify Audit Plan quarter overrides.")
    row = (
        await session.execute(
            select(V10MethodologyConfig).where(V10MethodologyConfig.config_key == "default")
        )
    ).scalar_one_or_none()
    next_cfg = dict(row.config_json) if row and isinstance(row.config_json, dict) else {}
    cur_overrides = dict(next_cfg.get("plan_quarter_overrides") or {})
    fy = str(payload.get("fy") or "").strip()
    fy_map = payload.get("overrides")
    if fy and isinstance(fy_map, dict):
        ra_tabs = set((next_cfg.get("ra_state") or {}).get("year_tabs") or [])
        if fy not in ra_tabs:
            raise HTTPException(
                status_code=422,
                detail=f"Cannot save Audit Plan overrides for {fy}: create its Risk Assessment first.",
            )
        valid_q = {"Q1", "Q2", "Q3", "Q4"}
        bad_q = [f"{k}={v}" for k, v in fy_map.items() if str(v) not in valid_q]
        if bad_q:
            raise HTTPException(
                status_code=422,
                detail=f"Invalid quarter values: {', '.join(bad_q)}. Must be one of Q1, Q2, Q3, Q4.",
            )
        cur_overrides[fy] = {str(k): str(v) for k, v in fy_map.items()}
    next_cfg["plan_quarter_overrides"] = cur_overrides
    await save_config_to_pg(session, next_cfg, updated_by_email=principal.email)
    await session.commit()
    return next_cfg["plan_quarter_overrides"]
