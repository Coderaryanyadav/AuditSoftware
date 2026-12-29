"""Live PostgreSQL-backed API routes for the 4-sheet RBI RBIA v10-FINAL Workbook Engine.

Zero hardcoded demo/test entities: every row is fetched live from PostgreSQL
(`audit_entities`, `entity_risk_assessments`, `annual_audit_plans`, `audits`,
and `rbia_methodologies` / `methodology_parameters`).
"""
from __future__ import annotations

import json
import os
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import delete, desc, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm.attributes import flag_modified

from app.api.deps import Principal, require_audit_function
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.rbia_engine import next_scheduled_quarter_label, q2
from app.core.v10_engine import (
    DEFAULT_ACTIVE_FY,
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
    EntityRiskAssessment,
    MethodologyParameter,
    RbiaMethodology,
)

router = APIRouter(prefix="/v10", tags=["v10-workbook"])

_UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/app/uploads"))
_CFG_FILE = _UPLOAD_DIR / "v10_methodology_config.json"

_VALID_RATINGS = ("EH", "VH", "H", "M", "L")
_VALID_CYCLES = (12, 24, 36)
_HUNDRED = Decimal("100.00")


def _load_saved_config() -> dict[str, Any] | None:
    if _CFG_FILE.exists():
        try:
            data = json.loads(_CFG_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and "table_1a" in data and "table_1b" in data:
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return None


def _save_config(cfg: dict[str, Any]) -> None:
    _CFG_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = _CFG_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps(cfg, indent=2), encoding="utf-8")
    tmp.replace(_CFG_FILE)


def _delete_saved_config() -> None:
    if _CFG_FILE.exists():
        _CFG_FILE.unlink()


def _seq_from_display_id(display_id: str) -> int:
    try:
        return int(display_id.split("-")[-1])
    except (ValueError, IndexError):
        return 0


def _discovery_fy_from_entity(entity: AuditEntity, latest_era: EntityRiskAssessment | None) -> str:
    custom = entity.custom_data or {}
    saved = str(custom.get("v10_discovery_fy") or "").strip().upper()
    if saved in FY_OPTIONS:
        return saved
    fy_str = (latest_era.financial_year if latest_era else "") or ""
    # Convert "FY 2026-27" -> "FY 2627"
    if "2027-28" in fy_str:
        return "FY 2728"
    if "2028-29" in fy_str:
        return "FY 2829"
    return "FY 2627"


def _fy_label_from_display_id(display_id: str | None) -> str | None:
    """Convert 'AUD-2026-000000001' -> 'FY 2627'."""
    if not display_id:
        return None
    parts = display_id.strip().split("-")
    if len(parts) >= 2 and len(parts[1]) == 4 and parts[1].isdigit():
        y = int(parts[1])
        return f"FY {y % 100:02d}{(y + 1) % 100:02d}"
    return None


def _status_from_db(entity: AuditEntity, latest_audit: Audit | None, active_fy: str) -> str:
    """Resolve execution status strictly for the selected `active_fy` so FY 2627 audits never leak into future years."""
    custom = entity.custom_data or {}
    by_fy = custom.get("v10_status_by_fy")
    if isinstance(by_fy, dict):
        fy_override = str(by_fy.get(active_fy) or "").strip()
        if fy_override in LEDGER_STATUS_OPTIONS:
            return fy_override
    if latest_audit is not None:
        audit_fy = _fy_label_from_display_id(latest_audit.display_id)
        if audit_fy == active_fy:
            if latest_audit.status == "FINALIZED":
                return "Completed"
            if latest_audit.status in ("SCOPING", "FIELDWORK", "REPORTING"):
                return "In Progress"
    return "Planned"


def _extract_scores(entity: AuditEntity, era: EntityRiskAssessment | None) -> dict[int, int]:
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


async def _active_methodology_and_config(session: AsyncSession) -> tuple[RbiaMethodology | None, dict[str, Any]]:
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

    saved = _load_saved_config()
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


async def _build_live_workbook(session: AsyncSession, active_fy: str) -> dict[str, Any]:
    fy = active_fy.strip().upper()
    if fy not in FY_OPTIONS:
        raise HTTPException(
            status_code=422,
            detail=f"Invalid active_fy '{active_fy}'. Expected one of {FY_OPTIONS[0]}..{FY_OPTIONS[-1]}.",
        )

    _mth, cfg = await _active_methodology_and_config(session)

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

    plans = (
        await session.execute(
            select(AnnualAuditPlan).order_by(AnnualAuditPlan.entity_id, desc(AnnualAuditPlan.id))
        )
    ).scalars().all()
    latest_plan_by_entity: dict[int, AnnualAuditPlan] = {}
    for pln in plans:
        latest_plan_by_entity.setdefault(pln.entity_id, pln)

    rows: list[dict[str, Any]] = []
    for idx, ent in enumerate(entities, start=1):
        ent_eras = eras_by_entity.get(ent.id, [])
        latest_era = ent_eras[0] if ent_eras else None
        prior_era = ent_eras[1] if len(ent_eras) > 1 else None
        ent_audits = audits_by_entity.get(ent.id, [])
        active_fy_audit = next(
            (a for a in ent_audits if _fy_label_from_display_id(a.display_id) == fy),
            None,
        )
        latest_plan = latest_plan_by_entity.get(ent.id)

        scores = _extract_scores(ent, latest_era)
        disc_fy = _discovery_fy_from_entity(ent, latest_era)
        exec_status = _status_from_db(ent, active_fy_audit, fy)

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

        # Build full per-FY status map so Completed, In Progress & Deferred persist across ALL FYs
        status_by_fy: dict[str, str] = {}
        raw_by_fy = custom.get("v10_status_by_fy")
        if isinstance(raw_by_fy, dict):
            for k, v in raw_by_fy.items():
                vs = str(v or "").strip()
                if k in FY_OPTIONS and vs in LEDGER_STATUS_OPTIONS:
                    status_by_fy[k] = vs
        for aud in ent_audits:
            aud_fy = _fy_label_from_display_id(aud.display_id)
            if aud_fy in FY_OPTIONS and aud_fy not in status_by_fy:
                if aud.status == "FINALIZED":
                    status_by_fy[aud_fy] = "Completed"
                elif aud.status in ("SCOPING", "FIELDWORK", "REPORTING"):
                    status_by_fy[aud_fy] = "In Progress"

        rows.append({
            "seq": _seq_from_display_id(ent.display_id) or idx,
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
        })

    return compute_v10_workbook(rows, active_fy=fy, config=cfg)


def _era_payload_from_scores(scores: dict[int, int], cfg: dict[str, Any]) -> list[dict[str, Any]]:
    w_inh = {int(r["param_number"]): str(q2(Decimal(str(r["weight_num"])))) for r in cfg["table_1a"]}
    w_ctl = {int(r["param_number"]): str(q2(Decimal(str(r["weight_num"])))) for r in cfg["table_1b"]}
    out: list[dict[str, Any]] = []
    for p in (8, 2, 6, 3, 9):
        out.append({"axis": "INHERENT", "param_number": p, "score": scores[p], "weightage_pct": w_inh[p]})
    for p in (1, 4, 5, 7):
        out.append({"axis": "CONTROL", "param_number": p, "score": scores[p], "weightage_pct": w_ctl[p]})
    return out


class UniverseUpdatePayload(BaseModel):
    entity_name: str | None = Field(default=None, min_length=2, max_length=240)
    discovery_fy: str | None = None
    p8: int | None = Field(default=None, ge=1, le=3)
    p2: int | None = Field(default=None, ge=1, le=3)
    p6: int | None = Field(default=None, ge=1, le=3)
    p3: int | None = Field(default=None, ge=1, le=3)
    p9: int | None = Field(default=None, ge=1, le=3)
    p1: int | None = Field(default=None, ge=1, le=3)
    p4: int | None = Field(default=None, ge=1, le=3)
    p5: int | None = Field(default=None, ge=1, le=3)
    p7: int | None = Field(default=None, ge=1, le=3)
    prior_inh: str | None = None
    prior_ctl: str | None = None
    target_qtr: str | None = None
    execution_status: str | None = None


class UniverseCreatePayload(BaseModel):
    entity_name: str = Field(min_length=2, max_length=240)
    entity_type: str = Field(default="IT_SYSTEM")
    discovery_fy: str = Field(default=DEFAULT_ACTIVE_FY)
    p8: int = Field(default=2, ge=1, le=3)
    p2: int = Field(default=2, ge=1, le=3)
    p6: int = Field(default=2, ge=1, le=3)
    p3: int = Field(default=2, ge=1, le=3)
    p9: int = Field(default=2, ge=1, le=3)
    p1: int = Field(default=2, ge=1, le=3)
    p4: int = Field(default=2, ge=1, le=3)
    p5: int = Field(default=2, ge=1, le=3)
    p7: int = Field(default=2, ge=1, le=3)
    target_qtr: str = Field(default="Q1")


class LedgerStatusPayload(BaseModel):
    execution_status: str


class MethodologyParamPayload(BaseModel):
    param_number: int
    parameter: str = Field(min_length=1, max_length=200)
    weight_num: Decimal = Field(ge=Decimal("0"), le=Decimal("100"))
    score_1: str = Field(min_length=1, max_length=500)
    score_2: str = Field(min_length=1, max_length=500)
    score_3: str = Field(min_length=1, max_length=500)


class MatrixCellPayload(BaseModel):
    inherent: str
    control: str
    code: str
    label: str = Field(min_length=1, max_length=120)
    cycle_months: int


class MethodologyUpdatePayload(BaseModel):
    table_1a: list[MethodologyParamPayload]
    table_1b: list[MethodologyParamPayload]
    cutoff_low_max: Decimal = Field(ge=Decimal("1.00"), le=Decimal("2.98"))
    cutoff_medium_max: Decimal = Field(ge=Decimal("1.01"), le=Decimal("2.99"))
    matrix_cells: dict[str, MatrixCellPayload]


@router.get("/workbook")
async def get_v10_workbook(
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    _principal: Principal = Depends(require_audit_function),
):
    return await _build_live_workbook(session, active_fy)


@router.put("/methodology")
async def update_v10_methodology(
    payload: MethodologyUpdatePayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    _principal: Principal = Depends(require_audit_function),
):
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
            raise HTTPException(status_code=422, detail=f"{ck}: cycle_months must be 12, 24, or 36.")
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
    _save_config(new_cfg)
    return await _build_live_workbook(session, active_fy)


@router.post("/methodology/reset")
async def reset_v10_methodology(
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can reset methodology overrides.")
    _delete_saved_config()
    return await _build_live_workbook(session, active_fy)


@router.patch("/universe/{entity_id}")
async def update_v10_entity(
    entity_id: str,
    payload: UniverseUpdatePayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    _principal: Principal = Depends(require_audit_function),
):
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
        st = str(data["execution_status"]).strip()
        if st not in LEDGER_STATUS_OPTIONS:
            raise HTTPException(status_code=422, detail=f"Invalid execution_status '{st}'.")
        by_fy = dict(custom.get("v10_status_by_fy") or {})
        by_fy[active_fy.strip().upper()] = st
        custom["v10_status_by_fy"] = by_fy
    if "prior_inh" in data:
        val = str(data["prior_inh"] or "").strip()
        if val == "":
            custom.pop("v10_prior_inh", None)
        else:
            p_dec = q2(Decimal(val))
            if p_dec < Decimal("1.00") or p_dec > Decimal("3.00"):
                raise HTTPException(status_code=422, detail="Prior Inherent Score must be between 1.00 and 3.00.")
            custom["v10_prior_inh"] = f"{p_dec:.2f}"
    if "prior_ctl" in data:
        val = str(data["prior_ctl"] or "").strip()
        if val == "":
            custom.pop("v10_prior_ctl", None)
        else:
            p_dec = q2(Decimal(val))
            if p_dec < Decimal("1.00") or p_dec > Decimal("3.00"):
                raise HTTPException(status_code=422, detail="Prior Control Score must be between 1.00 and 3.00.")
            custom["v10_prior_ctl"] = f"{p_dec:.2f}"
    entity.custom_data = custom
    flag_modified(entity, "custom_data")

    # Persist updated P1..P9 scores directly into PostgreSQL entity_risk_assessments
    score_updates = {int(k[1:]): v for k, v in data.items() if k in ("p8", "p2", "p6", "p3", "p9", "p1", "p4", "p5", "p7") and v is not None}
    mth, cfg = await _active_methodology_and_config(session)
    era = (
        await session.execute(
            select(EntityRiskAssessment)
            .where(EntityRiskAssessment.entity_id == entity.id)
            .order_by(desc(EntityRiskAssessment.id))
            .limit(1)
        )
    ).scalar_one_or_none()
    if score_updates or "target_qtr" in data:
        scores = _extract_scores(entity, era)
        scores.update(score_updates)
        qtr = str(custom.get("v10_target_qtr") or (era.last_audited_quarter if era else "Q1") or "Q1").upper()
        if qtr not in QUARTER_OPTIONS:
            qtr = "Q1"

        # Compute exact scores using current dynamic config (including real prior_inh / prior_ctl for trend!)
        wb_single = compute_v10_workbook(
            [{
                "seq": _seq_from_display_id(entity.display_id) or 1,
                "entity_id": entity.display_id.strip(),
                "entity_name": entity.entity_name,
                "discovery_fy": _discovery_fy_from_entity(entity, era),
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
                financial_year="FY 2026-27",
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
                parameter_inputs_json=_era_payload_from_scores(scores, cfg),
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
            era.parameter_inputs_json = _era_payload_from_scores(scores, cfg)

        # Keep latest AnnualAuditPlan row in sync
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

    await session.commit()
    return await _build_live_workbook(session, active_fy)


@router.post("/universe", status_code=201)
async def create_v10_entity(
    payload: UniverseCreatePayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    principal: Principal = Depends(require_audit_function),
):
    dfy = payload.discovery_fy.strip().upper()
    if dfy not in FY_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Invalid discovery_fy '{dfy}'.")
    q = payload.target_qtr.strip().upper()
    if q not in QUARTER_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Invalid target_qtr '{q}'.")

    ent_type = payload.entity_type.strip().upper()
    if ent_type not in ("HO_DEPT", "BRANCH", "REGIONAL_OFFICE", "IT_SYSTEM", "PRODUCT", "OUTSOURCED_BC_VENDOR"):
        ent_type = "IT_SYSTEM"

    new_did = await generate_display_id(session, "ENT")
    entity = AuditEntity(
        display_id=new_did,
        entity_name=payload.entity_name.strip(),
        entity_type=ent_type,
        business_activity=payload.entity_name.strip(),
        department_head_email=principal.email,
        custom_data={"v10_discovery_fy": dfy, "v10_target_qtr": q},
    )
    session.add(entity)
    await session.flush()

    mth, cfg = await _active_methodology_and_config(session)
    if mth is not None:
        scores = {p: int(getattr(payload, f"p{p}")) for p in (8, 2, 6, 3, 9, 1, 4, 5, 7)}
        wb_single = compute_v10_workbook(
            [{
                "seq": _seq_from_display_id(new_did) or 1,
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
                financial_year="FY 2026-27",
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
                parameter_inputs_json=_era_payload_from_scores(scores, cfg),
            )
        )

    await session.commit()
    return await _build_live_workbook(session, active_fy)


@router.patch("/ledger/{entity_id}")
async def update_v10_ledger_status(
    entity_id: str,
    payload: LedgerStatusPayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    session: AsyncSession = Depends(get_db),
    _principal: Principal = Depends(require_audit_function),
):
    st = payload.execution_status.strip()
    if st not in LEDGER_STATUS_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Status must be one of {LEDGER_STATUS_OPTIONS}.")
    target_id = entity_id.strip().upper()
    entity = (
        await session.execute(select(AuditEntity).where(AuditEntity.display_id == target_id))
    ).scalar_one_or_none()
    if entity is None:
        raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found in PostgreSQL.")

    custom = dict(entity.custom_data or {})
    by_fy = dict(custom.get("v10_status_by_fy") or {})
    by_fy[active_fy.strip().upper()] = st
    custom["v10_status_by_fy"] = by_fy
    entity.custom_data = custom
    flag_modified(entity, "custom_data")
    await session.commit()
    return await _build_live_workbook(session, active_fy)


@router.delete("/universe/{entity_id}")
async def delete_v10_entity(
    entity_id: str,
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

    await session.execute(delete(AnnualAuditPlan).where(AnnualAuditPlan.entity_id == entity.id))
    await session.execute(delete(EntityRiskAssessment).where(EntityRiskAssessment.entity_id == entity.id))
    await session.delete(entity)
    await session.commit()
    return await _build_live_workbook(session, active_fy)
