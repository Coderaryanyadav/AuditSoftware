"""API routes serving the 4-sheet RBI RBIA v10-FINAL Workbook Engine."""
from __future__ import annotations

import copy
import json
import os
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field

from app.api.deps import Principal, require_audit_function
from app.core.rbia_engine import q2
from app.core.v10_engine import (
    DEFAULT_ACTIVE_FY,
    DEFAULT_V10_ENTITIES,
    FY_OPTIONS,
    LEDGER_STATUS_OPTIONS,
    QUARTER_OPTIONS,
    compute_v10_workbook,
    default_methodology_config,
    entity_id_for,
)

router = APIRouter(prefix="/v10", tags=["v10-workbook"])

_UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "/app/uploads"))
_STATE_FILE = _UPLOAD_DIR / "v10_workbook_state.json"

_VALID_RATINGS = ("EH", "VH", "H", "M", "L")
_VALID_CYCLES = (12, 24, 36)
_HUNDRED = Decimal("100.00")


def _load_bundle() -> tuple[list[dict[str, Any]], dict[str, Any]]:
    if _STATE_FILE.exists():
        try:
            data = json.loads(_STATE_FILE.read_text(encoding="utf-8"))
            if isinstance(data, dict) and isinstance(data.get("entities"), list):
                cfg = data.get("config") or default_methodology_config()
                return data["entities"], cfg
            if isinstance(data, list) and data:
                return data, default_methodology_config()
        except (OSError, json.JSONDecodeError):
            pass
    return copy.deepcopy(DEFAULT_V10_ENTITIES), default_methodology_config()


def _save_bundle(rows: list[dict[str, Any]], cfg: dict[str, Any]) -> None:
    _STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    tmp = _STATE_FILE.with_suffix(".tmp")
    tmp.write_text(json.dumps({"entities": rows, "config": cfg}, indent=2), encoding="utf-8")
    tmp.replace(_STATE_FILE)


def _find_row(rows: list[dict[str, Any]], entity_id: str) -> dict[str, Any]:
    target = entity_id.strip().upper()
    for row in rows:
        eid = entity_id_for(str(row["discovery_fy"]), int(row["seq"]))
        if eid == target:
            return row
    raise HTTPException(status_code=404, detail=f"Entity '{entity_id}' not found in v10 workbook.")


class UniverseUpdatePayload(BaseModel):
    entity_name: str | None = Field(default=None, min_length=2, max_length=200)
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
    entity_name: str = Field(min_length=2, max_length=200)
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
    _principal: Principal = Depends(require_audit_function),
):
    rows, cfg = _load_bundle()
    fy = active_fy.strip().upper()
    if fy not in FY_OPTIONS:
        fy = DEFAULT_ACTIVE_FY
    return compute_v10_workbook(rows, active_fy=fy, config=cfg)


@router.put("/methodology")
async def update_v10_methodology(
    payload: MethodologyUpdatePayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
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

    rows, _ = _load_bundle()
    _save_bundle(rows, new_cfg)
    return compute_v10_workbook(rows, active_fy=active_fy.strip().upper(), config=new_cfg)


@router.post("/methodology/reset")
async def reset_v10_methodology(
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can reset methodology defaults.")
    rows, _ = _load_bundle()
    cfg = default_methodology_config()
    _save_bundle(rows, cfg)
    return compute_v10_workbook(rows, active_fy=active_fy.strip().upper(), config=cfg)


@router.patch("/universe/{entity_id}")
async def update_v10_entity(
    entity_id: str,
    payload: UniverseUpdatePayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    _principal: Principal = Depends(require_audit_function),
):
    rows, cfg = _load_bundle()
    row = _find_row(rows, entity_id)
    data = payload.model_dump(exclude_unset=True)
    if "discovery_fy" in data and data["discovery_fy"] is not None:
        dfy = str(data["discovery_fy"]).strip().upper()
        if dfy not in FY_OPTIONS:
            raise HTTPException(status_code=422, detail=f"Invalid discovery_fy '{dfy}'.")
        row["discovery_fy"] = dfy
        del data["discovery_fy"]
    if "target_qtr" in data and data["target_qtr"] is not None:
        q = str(data["target_qtr"]).strip().upper()
        if q not in QUARTER_OPTIONS:
            raise HTTPException(status_code=422, detail=f"Invalid target_qtr '{q}'.")
        row["target_qtr"] = q
        del data["target_qtr"]
    if "execution_status" in data and data["execution_status"] is not None:
        st = str(data["execution_status"]).strip()
        if st not in LEDGER_STATUS_OPTIONS:
            raise HTTPException(status_code=422, detail=f"Invalid execution_status '{st}'.")
        row["execution_status"] = st
        del data["execution_status"]
    for k, v in data.items():
        if k in ("prior_inh", "prior_ctl"):
            row[k] = None if v in (None, "") else str(v).strip()
        else:
            row[k] = v
    _save_bundle(rows, cfg)
    return compute_v10_workbook(rows, active_fy=active_fy.strip().upper(), config=cfg)


@router.post("/universe", status_code=201)
async def create_v10_entity(
    payload: UniverseCreatePayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    _principal: Principal = Depends(require_audit_function),
):
    dfy = payload.discovery_fy.strip().upper()
    if dfy not in FY_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Invalid discovery_fy '{dfy}'.")
    q = payload.target_qtr.strip().upper()
    if q not in QUARTER_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Invalid target_qtr '{q}'.")
    rows, cfg = _load_bundle()
    next_seq = max((int(r["seq"]) for r in rows), default=0) + 1
    rows.append({
        "seq": next_seq,
        "entity_name": payload.entity_name.strip(),
        "discovery_fy": dfy,
        "p8": payload.p8,
        "p2": payload.p2,
        "p6": payload.p6,
        "p3": payload.p3,
        "p9": payload.p9,
        "prior_inh": None,
        "p1": payload.p1,
        "p4": payload.p4,
        "p5": payload.p5,
        "p7": payload.p7,
        "prior_ctl": None,
        "target_qtr": q,
        "execution_status": "Planned",
    })
    _save_bundle(rows, cfg)
    return compute_v10_workbook(rows, active_fy=active_fy.strip().upper(), config=cfg)


@router.patch("/ledger/{entity_id}")
async def update_v10_ledger_status(
    entity_id: str,
    payload: LedgerStatusPayload,
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    _principal: Principal = Depends(require_audit_function),
):
    st = payload.execution_status.strip()
    if st not in LEDGER_STATUS_OPTIONS:
        raise HTTPException(status_code=422, detail=f"Status must be one of {LEDGER_STATUS_OPTIONS}.")
    rows, cfg = _load_bundle()
    row = _find_row(rows, entity_id)
    row["execution_status"] = st
    _save_bundle(rows, cfg)
    return compute_v10_workbook(rows, active_fy=active_fy.strip().upper(), config=cfg)


@router.post("/reset")
async def reset_v10_workbook(
    active_fy: str = Query(default=DEFAULT_ACTIVE_FY),
    principal: Principal = Depends(require_audit_function),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE can reset the v10 workbook baseline.")
    rows = copy.deepcopy(DEFAULT_V10_ENTITIES)
    cfg = default_methodology_config()
    _save_bundle(rows, cfg)
    return compute_v10_workbook(rows, active_fy=active_fy.strip().upper(), config=cfg)
