"""Phase 5: Observations (OBS), Child Actions (ACT), RCA, 100-pt Finalization & Binary Reports."""
from __future__ import annotations

from decimal import Decimal

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, get_current_principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.execution_engine import check_p1_p5_manager_signoff
from app.core.ids import generate_display_id
from app.core.remediation_engine import (
    calculate_parent_due_date,
    compute_100_point_audit_rating,
    validate_observation_closure,
    validate_severity_hml,
)
from app.core.report_builder import (
    build_audit_report_docx,
    build_audit_report_pdf,
    build_executive_summary_pptx,
)
from app.core.time_utils import ist_today, utc_now
from app.core.upload_guard import validate_upload
from app.models.modules import AuditChecklist, MasterCause, MasterRisk, ObservationRca
from app.models.rbia import ActionPlan, AnnualAuditPlan, Audit, AuditEntity, AuditScopeRisk, Observation
from app.schemas.remediation import (
    ActionCreateIn,
    ActionRejectIn,
    ActionUpdateIn,
    ObservationCreateIn,
    OwnershipDecisionIn,
    RcaCreateIn,
)

router = APIRouter(tags=["remediation"])

WORK_STATUSES = frozenset({"OPEN", "IN_REMEDIATION", "PENDING_VERIFICATION", "VERIFIED_CLOSED"})
# Strictly mirrors PostgreSQL CHECK constraint `ck_act_status` in `models/rbia.py`
ACT_STATUSES = frozenset({"OPEN", "SUBMITTED_FOR_VERIFICATION", "VERIFIED_CLOSED", "REOPENED"})


def _normalize_status(raw: str) -> str:
    """Normalize legacy IN_PROGRESS alias onto the canonical RBIA status enum."""
    cleaned = raw.strip().upper()
    if cleaned == "IN_PROGRESS":
        return "IN_REMEDIATION"
    if cleaned not in WORK_STATUSES:
        raise HTTPException(status_code=422, detail=f"status must be one of {sorted(WORK_STATUSES)}.")
    return cleaned


# Request schemas imported from app.schemas.remediation


@router.get("/observations")
async def list_observations(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    obs_rows = (await session.execute(select(Observation).order_by(Observation.id.desc()))).scalars().all()
    acts = (await session.execute(select(ActionPlan).order_by(ActionPlan.id))).scalars().all()
    rcas = (await session.execute(select(ObservationRca))).scalars().all()
    scope_risks = {sr.id: sr for sr in (await session.execute(select(AuditScopeRisk))).scalars().all()}
    master_risks = {mr.display_id: mr for mr in (await session.execute(select(MasterRisk))).scalars().all()}
    acts_by_obs: dict[int, list[dict]] = {}
    for a in acts:
        acts_by_obs.setdefault(a.observation_id, []).append(
            {
                "id": a.id,
                "display_id": a.display_id,
                "action_description": a.action_description,
                "action_owner_email": a.action_owner_email,
                "department": a.department,
                "target_date": a.target_date.isoformat(),
                "status": a.status,
                "closure_workpaper_url": a.closure_workpaper_url,
            }
        )
    rcas_by_obs: dict[int, list[dict]] = {}
    for r in rcas:
        rcas_by_obs.setdefault(r.observation_id, []).append(
            {
                "id": r.id,
                "display_id": r.display_id,
                "category": r.category,
                "why_summary": r.why_summary,
                "promoted_cause_display_id": r.promoted_cause_display_id,
            }
        )
    result = []
    for o in obs_rows:
        sr = scope_risks.get(o.scope_risk_id) if o.scope_risk_id else None
        mr = master_risks.get(sr.risk_display_id) if sr else None
        result.append(
            {
                "id": o.id,
                "display_id": o.display_id,
                "audit_id": o.audit_id,
                "title": o.title,
                "criteria_condition": o.criteria_condition,
                "recommendation": o.recommendation,
                "severity": o.severity,
                "status": o.status,
                "observation_owner_email": o.observation_owner_email,
                "due_date": o.due_date.isoformat() if o.due_date else None,
                "extension_count": o.extension_count,
                "is_repeat_finding": o.is_repeat_finding,
                "scope_risk_display_id": sr.risk_display_id if sr else None,
                "risk_statement": (mr.risk_statement if mr else sr.risk_title) if sr else None,
                "potential_consequence": mr.potential_consequence if mr else None,
                "inherent_matrix_cell": sr.inherent_matrix_cell if sr else None,
                "residual_matrix_cell": sr.residual_matrix_cell if sr else None,
                "actions": acts_by_obs.get(o.id, []),
                "rcas": rcas_by_obs.get(o.id, []),
            }
        )
    return result


@router.post("/observations", status_code=201)
async def create_observation(
    payload: ObservationCreateIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    try:
        sev = validate_severity_hml(payload.severity)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    wp_url = payload.raising_workpaper_url.strip()
    if not wp_url or not (wp_url.startswith("upload://") or wp_url.startswith("https://")):
        raise HTTPException(status_code=422, detail="Raising Workpaper URL must be a verified upload:// or https:// reference.")
    aud = (await session.execute(select(Audit).where(Audit.id == payload.audit_id).with_for_update())).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot raise observations on a FINALIZED audit.")
    if payload.scope_risk_id is not None:
        sr = (await session.execute(select(AuditScopeRisk.id).where(AuditScopeRisk.id == payload.scope_risk_id, AuditScopeRisk.audit_id == aud.id))).scalar_one_or_none()
        if not sr:
            raise HTTPException(status_code=422, detail="scope_risk_id does not belong to this audit.")
    did = await generate_display_id(session, "OBS", year=utc_now().year)
    obs = Observation(
        display_id=did,
        audit_id=payload.audit_id,
        scope_risk_id=payload.scope_risk_id,
        title=payload.title.strip(),
        criteria_condition=payload.criteria_condition.strip(),
        recommendation=payload.recommendation.strip(),
        severity=sev,
        is_repeat_finding=payload.is_repeat_finding,
        observation_owner_email=payload.observation_owner_email.strip().lower(),
        raising_workpaper_url=wp_url,
        status="OPEN",
    )
    session.add(obs)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="OBS",
        action_type="CREATE",
        record_id=did,
        audit_id_context=aud.display_id,
        new_value_json={"severity": sev},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": obs.id, "display_id": did, "severity": sev}


@router.patch("/observations/{obs_id}/status")
async def update_observation_status(obs_id: int, status_value: str, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    obs = (await session.execute(select(Observation).where(Observation.id == obs_id).with_for_update())).scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found.")
    target = _normalize_status(status_value)
    if obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Observation is already VERIFIED_CLOSED.")
    if target == "VERIFIED_CLOSED":
        if principal.role not in ("Audit_Manager", "HIA_CAE"):
            raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may verify-close an observation.")
        if principal.email.lower() == (obs.observation_owner_email or "").lower():
            raise HTTPException(status_code=403, detail="MAKER_CHECKER_VIOLATION: Observation owner cannot verify-close their own observation.")
        acts = (await session.execute(select(ActionPlan).where(ActionPlan.observation_id == obs_id).with_for_update())).scalars().all()
        try:
            validate_observation_closure([{"status": a.status, "closure_workpaper_url": a.closure_workpaper_url} for a in acts])
        except ValueError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="OBS", action_type="STATUS_CHANGE", record_id=obs.display_id, old_value_json={"status": obs.status}, new_value_json={"status": target})
    obs.status = target
    await session.commit()
    return {"ok": True, "status": obs.status}


@router.post("/observations/{obs_id}/raising-workpaper")
async def upload_raising_workpaper(
    obs_id: int,
    file: UploadFile = File(...),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    obs = (await session.execute(select(Observation).where(Observation.id == obs_id).with_for_update())).scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found.")
    if obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot overwrite raising workpaper on a VERIFIED_CLOSED observation.")
    aud = (await session.execute(select(Audit).where(Audit.id == obs.audit_id))).scalar_one_or_none()
    if aud and aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot overwrite raising workpaper on a FINALIZED audit.")
    _MAX_BYTES = 25 * 1024 * 1024
    raw = await file.read(_MAX_BYTES + 1)
    if len(raw) > _MAX_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the 25 MB limit.")
    try:
        meta = validate_upload(file.filename or "", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    from app.core.upload_guard import save_upload_atomic

    try:
        save_upload_atomic(raw, meta, scope_type="OBS", record_id=obs.display_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    obs.raising_workpaper_url = f"upload://{meta['safe_filename']}"
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="OBS",
        action_type="UPLOAD",
        record_id=obs.display_id,
        new_value_json={"safe_filename": meta["safe_filename"], "sha256": meta["sha256"]},
    )
    await session.commit()
    return {"ok": True, "safe_filename": meta["safe_filename"], "sha256": meta["sha256"]}


@router.post("/observations/{obs_id}/ownership")
async def decide_observation_ownership(
    obs_id: int,
    payload: OwnershipDecisionIn,
    request: Request,
    principal: Principal = Depends(get_current_principal),
    session: AsyncSession = Depends(get_db),
):
    obs = (await session.execute(select(Observation).where(Observation.id == obs_id).with_for_update())).scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found.")
    if obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Observation is already VERIFIED_CLOSED.")
    if principal.session_tier != "AUDITEE_SCOPED" or principal.scoped_target_record_id != obs.display_id:
        raise HTTPException(status_code=403, detail="Forbidden: only the scoped Auditee may accept or deny observation ownership.")
    dec = payload.decision.strip().upper()
    if dec not in ("ACCEPTED", "DENIED"):
        raise HTTPException(status_code=422, detail="Decision must be ACCEPTED or DENIED.")
    if dec == "DENIED" and not (payload.reason and payload.reason.strip()):
        raise HTTPException(status_code=422, detail="Mandatory reason required when denying ownership.")
    if obs.ownership_status != "PENDING":
        raise HTTPException(status_code=409, detail=f"Ownership already decided as {obs.ownership_status}.")
    obs.ownership_status = dec
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="OBS",
        action_type="STATUS_CHANGE",
        record_id=obs.display_id,
        new_value_json={"ownership_status": dec, "reason": payload.reason},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "ownership_status": obs.ownership_status}


@router.post("/observations/{obs_id}/actions", status_code=201)
async def add_action_plan(obs_id: int, payload: ActionCreateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    obs = (await session.execute(select(Observation).where(Observation.id == obs_id))).scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found.")
    if obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot add action plan to a VERIFIED_CLOSED observation.")
    aud = (await session.execute(select(Audit).where(Audit.id == obs.audit_id))).scalar_one_or_none()
    if aud and aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot add action plan on a FINALIZED audit.")
    did = await generate_display_id(session, "ACT", year=utc_now().year)
    act = ActionPlan(
        display_id=did,
        observation_id=obs_id,
        action_description=payload.action_description.strip(),
        action_owner_email=payload.action_owner_email.strip().lower(),
        department=payload.department.strip(),
        target_date=payload.target_date,
        status="OPEN",
    )
    session.add(act)
    await session.flush()
    all_acts = (await session.execute(select(ActionPlan).where(ActionPlan.observation_id == obs_id))).scalars().all()
    obs.due_date = calculate_parent_due_date([{"status": a.status, "target_date": a.target_date} for a in all_acts])
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ACT",
        action_type="CREATE",
        record_id=did,
        audit_id_context=aud.display_id if aud else None,
        new_value_json={"observation_display_id": obs.display_id, "target_date": payload.target_date.isoformat()},
    )
    await session.commit()
    return {"id": act.id, "display_id": did, "parent_due_date": obs.due_date.isoformat() if obs.due_date else None}


@router.patch("/actions/{act_id}")
async def update_action_plan(act_id: int, payload: ActionUpdateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    act = (await session.execute(select(ActionPlan).where(ActionPlan.id == act_id).with_for_update())).scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Action plan not found.")
    obs = (await session.execute(select(Observation).where(Observation.id == act.observation_id).with_for_update())).scalar_one_or_none()
    if obs and obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot modify action plan belonging to a VERIFIED_CLOSED observation.")
    new_status = payload.status.strip().upper()
    if new_status not in ACT_STATUSES:
        raise HTTPException(status_code=422, detail=f"status must be one of {sorted(ACT_STATUSES)}.")
    if act.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Action plan is already VERIFIED_CLOSED.")
    if new_status == "VERIFIED_CLOSED":
        if principal.role not in ("Audit_Manager", "HIA_CAE"):
            raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may verify-close an action plan.")
        if principal.email.lower() == (act.action_owner_email or "").lower():
            raise HTTPException(status_code=403, detail="MAKER_CHECKER_VIOLATION: Action owner cannot verify-close their own action plan.")
        closure_ref = (payload.closure_workpaper_url or act.closure_workpaper_url or "").strip()
        if not closure_ref or not (closure_ref.startswith("upload://") or closure_ref.startswith("https://")):
            raise HTTPException(status_code=422, detail="Closure Workpaper URL must be a verified upload:// or https:// reference to verify/close an ACT.")
    if payload.closure_workpaper_url is not None:
        wp = payload.closure_workpaper_url.strip()
        if wp and not (wp.startswith("upload://") or wp.startswith("https://")):
            raise HTTPException(status_code=422, detail="closure_workpaper_url must start with upload:// or https://.")
    act.status = new_status
    if payload.management_comments is not None:
        act.management_comments = payload.management_comments
    if payload.closure_evidence_url is not None:
        act.closure_evidence_url = payload.closure_evidence_url
    if payload.closure_workpaper_url is not None:
        act.closure_workpaper_url = payload.closure_workpaper_url.strip() or None
    await session.flush()
    obs = (await session.execute(select(Observation).where(Observation.id == act.observation_id))).scalar_one_or_none()
    if obs:
        all_acts = (await session.execute(select(ActionPlan).where(ActionPlan.observation_id == obs.id))).scalars().all()
        obs.due_date = calculate_parent_due_date([{"status": a.status, "target_date": a.target_date} for a in all_acts])
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="ACT", action_type="UPDATE", record_id=act.display_id, new_value_json={"status": new_status})
    await session.commit()
    return {"ok": True, "status": act.status}


@router.post("/actions/{act_id}/closure-workpaper")
async def upload_closure_workpaper(
    act_id: int,
    file: UploadFile = File(...),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    act = (await session.execute(select(ActionPlan).where(ActionPlan.id == act_id).with_for_update())).scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Action plan not found.")
    obs = (await session.execute(select(Observation).where(Observation.id == act.observation_id))).scalar_one_or_none()
    if obs and obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot upload closure workpaper for a VERIFIED_CLOSED observation.")
    if act.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot overwrite closure workpaper on a VERIFIED_CLOSED action plan.")
    _MAX_BYTES = 25 * 1024 * 1024
    raw = await file.read(_MAX_BYTES + 1)
    if len(raw) > _MAX_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the 25 MB limit.")
    try:
        meta = validate_upload(file.filename or "", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    from app.core.upload_guard import save_upload_atomic

    try:
        save_upload_atomic(raw, meta, scope_type="ACT", record_id=act.display_id)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    act.closure_workpaper_url = f"upload://{meta['safe_filename']}"
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ACT",
        action_type="UPLOAD",
        record_id=act.display_id,
        new_value_json={"safe_filename": meta["safe_filename"], "sha256": meta["sha256"]},
    )
    await session.commit()
    return {"ok": True, "safe_filename": meta["safe_filename"], "sha256": meta["sha256"]}


@router.post("/observations/{obs_id}/rcas", status_code=201)
async def add_rca(obs_id: int, payload: RcaCreateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    obs = (await session.execute(select(Observation).where(Observation.id == obs_id))).scalar_one_or_none()
    if not obs:
        raise HTTPException(status_code=404, detail="Observation not found.")
    if obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot add RCA to a VERIFIED_CLOSED observation.")
    cat = payload.category.strip().upper()
    if cat not in {"SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"}:
        raise HTTPException(
            status_code=422,
            detail="category must be one of SYSTEM_IT, PROCESS, PEOPLE, BC_VENDOR, or GOVERNANCE.",
        )
    did = await generate_display_id(session, "RCA", year=utc_now().year)
    rca = ObservationRca(display_id=did, observation_id=obs_id, category=cat, why_summary=payload.why_summary.strip())
    session.add(rca)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="RCA", action_type="CREATE", record_id=did, new_value_json={"observation_display_id": obs.display_id, "category": rca.category})
    await session.commit()
    return {"id": rca.id, "display_id": did}


@router.post("/rcas/{rca_id}/promote-cau")
async def promote_rca_to_cau(rca_id: int, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    rca = (await session.execute(select(ObservationRca).where(ObservationRca.id == rca_id).with_for_update())).scalar_one_or_none()
    if not rca:
        raise HTTPException(status_code=404, detail="RCA not found.")
    if rca.promoted_cause_display_id:
        raise HTTPException(status_code=409, detail=f"RCA already promoted to {rca.promoted_cause_display_id}.")
    cau_did = await generate_display_id(session, "CAU", year=utc_now().year)
    session.add(MasterCause(display_id=cau_did, title=rca.why_summary[:200], description=rca.why_summary, category=rca.category))
    rca.promoted_cause_display_id = cau_did
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="CAU", action_type="CREATE", record_id=cau_did, new_value_json={"promoted_from_rca": rca.display_id})
    await session.commit()
    return {"ok": True, "cause_display_id": cau_did}


async def _rating_policy(session: AsyncSession) -> dict:
    """Deductions configured by the bank; empty (engine defaults) before the first policy save."""
    from sqlalchemy import text

    row = (await session.execute(text(
        "SELECT deduct_high_obs AS high, deduct_med_obs AS medium, deduct_low_obs AS low, deduct_repeat_obs AS repeat, "
        "deduct_chk_fail_per_pct AS chk, high_obs_anti_dilution_cap AS cap FROM bank_policy_config ORDER BY version DESC LIMIT 1"
    ))).mappings().first()
    return {"deductions": dict(row)} if row else {}


@router.post("/audits/{audit_id}/finalize")
async def finalize_audit(audit_id: int, request: Request, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    from sqlalchemy import text

    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may finalize an audit.")
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id).with_for_update())).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Audit is already FINALIZED.")
    open_notes = (
        await session.execute(
            text("SELECT COUNT(*) FROM workpaper_review_notes WHERE audit_id = :aid AND status = 'OPEN'"),
            {"aid": audit_id},
        )
    ).scalar_one()
    if int(open_notes) > 0:
        raise HTTPException(status_code=422, detail=f"Cannot finalize audit while {open_notes} OPEN review note(s) remain unresolved.")
    risks = (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.audit_id == audit_id))).scalars().all()
    unsigned = check_p1_p5_manager_signoff([{"risk_display_id": r.risk_display_id, "inherent_matrix_cell": r.inherent_matrix_cell, "manager_signed_off": r.manager_signed_off} for r in risks])
    if unsigned:
        raise HTTPException(status_code=422, detail=f"P1-P5 risks missing Audit_Manager sign-off: {', '.join(unsigned)}")

    obs_rows = (await session.execute(select(Observation).where(Observation.audit_id == audit_id))).scalars().all()
    chk_rows = (await session.execute(select(AuditChecklist).where(AuditChecklist.audit_id == audit_id))).scalars().all()
    if not chk_rows:
        raise HTTPException(status_code=422, detail="Cannot finalize an audit with zero executed checklists.")
    pending = [c.display_id for c in chk_rows if c.result == "PENDING"]
    if pending:
        raise HTTPException(status_code=422, detail=f"Checklists still PENDING: {', '.join(pending)}")
    if aud.mandatory_100_pct_testing:
        partial = [c.display_id for c in chk_rows if c.result != "NA" and (c.population_size == 0 or c.sample_size < c.population_size)]
        if partial:
            raise HTTPException(status_code=422, detail=f"100% testing is mandatory. Incomplete: {', '.join(partial)}")
    applicable = [c for c in chk_rows if c.result != "NA"]
    if not applicable:
        raise HTTPException(status_code=422, detail="Cannot finalize an audit with zero applicable (non-NA) checklists.")
    fails = sum(1 for c in applicable if c.result == "FAIL")
    fail_rate = (Decimal(fails) / Decimal(len(applicable))) * Decimal("100.00")

    try:
        rating = compute_100_point_audit_rating(
            high_obs_count=sum(1 for o in obs_rows if o.severity == "H"),
            medium_obs_count=sum(1 for o in obs_rows if o.severity == "M"),
            low_obs_count=sum(1 for o in obs_rows if o.severity == "L"),
            repeat_obs_count=sum(1 for o in obs_rows if o.is_repeat_finding),
            chk_failure_rate_pct=fail_rate,
            **await _rating_policy(session),
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    aud.control_health_score = rating["control_health_score"]
    aud.report_rating = rating["report_rating"]
    aud.status = "FINALIZED"
    aud.finalized_at_utc = utc_now()

    if aud.plan_id:
        plan = (await session.execute(select(AnnualAuditPlan).where(AnnualAuditPlan.id == aud.plan_id))).scalar_one_or_none()
        if plan:
            plan.status = "COMPLETED"

    # Closed-loop feedback to Entity
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == aud.entity_id))).scalar_one_or_none()
    if ent:
        ent.last_closed_audit_date = ist_today()

    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="AUD", action_type="LOCK", record_id=aud.display_id, audit_id_context=aud.display_id, new_value_json={"score": str(aud.control_health_score), "rating": aud.report_rating}, ip_address=request.client.host if request.client else None)
    await session.commit()
    return {"ok": True, "control_health_score": str(aud.control_health_score), "report_rating": aud.report_rating}


@router.get("/audits/{audit_id}/report/{fmt}")
async def download_audit_report(audit_id: int, fmt: str, request: Request, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == aud.entity_id))).scalar_one_or_none()
    obs_rows = (await session.execute(select(Observation).where(Observation.audit_id == audit_id))).scalars().all()
    obs_ids = [o.id for o in obs_rows]
    scope_risks = {sr.id: sr for sr in (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.audit_id == audit_id))).scalars().all()}
    risk_dids = [sr.risk_display_id for sr in scope_risks.values() if sr.risk_display_id]
    master_risks = (
        {mr.display_id: mr for mr in (await session.execute(select(MasterRisk).where(MasterRisk.display_id.in_(risk_dids)))).scalars().all()}
        if risk_dids
        else {}
    )
    rcas_by_obs: dict[int, list[str]] = {}
    if obs_ids:
        for r in (await session.execute(select(ObservationRca).where(ObservationRca.observation_id.in_(obs_ids)))).scalars().all():
            tag = f" [{r.promoted_cause_display_id}]" if r.promoted_cause_display_id else ""
            rcas_by_obs.setdefault(r.observation_id, []).append(f"{r.category}: {r.why_summary}{tag}")
    obs_payload = []
    for o in obs_rows:
        sr = scope_risks.get(o.scope_risk_id) if o.scope_risk_id else None
        mr = master_risks.get(sr.risk_display_id) if sr else None
        obs_payload.append({
            "display_id": o.display_id,
            "title": o.title,
            "severity": o.severity,
            "criteria_condition": o.criteria_condition,
            "recommendation": o.recommendation,
            "risk_statement": (mr.risk_statement if mr else sr.risk_title) if sr else "",
            "impact_summary": (mr.potential_consequence if mr else f"Severity {o.severity} (H/M/L)") if mr else f"Severity {o.severity} (H/M/L)",
            "rca_summary": "; ".join(rcas_by_obs.get(o.id, [])),
        })
    is_final = aud.status == "FINALIZED"
    data = {
        "display_id": aud.display_id,
        "entity_name": ent.entity_name if ent else "N/A",
        "audit_title": aud.audit_title if is_final else f"[DRAFT] {aud.audit_title}",
        "control_health_score": str(aud.control_health_score) if (is_final and aud.control_health_score is not None) else "PENDING",
        "report_rating": aud.report_rating if (is_final and aud.report_rating) else "DRAFT",
        "observations": obs_payload,
    }
    f = fmt.lower()
    if f not in ("pptx", "docx", "pdf"):
        raise HTTPException(status_code=400, detail="Format must be pptx, docx, or pdf.")
    if f == "pptx":
        content = build_executive_summary_pptx(data)
        media_type = "application/vnd.openxmlformats-officedocument.presentationml.presentation"
        fname = f"{aud.display_id}_Executive_Summary.pptx"
    elif f == "docx":
        content = build_audit_report_docx(data)
        media_type = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
        fname = f"{aud.display_id}_Audit_Report.docx"
    else:
        content = build_audit_report_pdf(data)
        media_type = "application/pdf"
        fname = f"{aud.display_id}_Audit_Report.pdf"
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="AUD",
        action_type="EXPORT",
        record_id=aud.display_id,
        audit_id_context=aud.display_id,
        new_value_json={"format": f},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    import hashlib

    from sqlalchemy import text

    await session.execute(
        text(
            "INSERT INTO report_exports (audit_id, export_scope, export_format, filename, sha256, exported_by_email) "
            "VALUES (:aid, 'AUDIT_REPORT', :fmt, :fname, :sha, :email)"
        ),
        {
            "aid": aud.id,
            "fmt": f.upper(),
            "fname": fname,
            "sha": hashlib.sha256(content).hexdigest(),
            "email": principal.email,
        },
    )
    await session.commit()
    return Response(content=content, media_type=media_type, headers={"Content-Disposition": f'attachment; filename="{fname}"'})


_CLOSURE_REJECTION_REASONS = frozenset({
    "INCOMPLETE_FIX",
    "CONTROL_STILL_BYPASSABLE",
    "INSUFFICIENT_PROOF",
    "UNVERIFIED_POPULATION",
    "WRONG_ENVIRONMENT_EVIDENCE",
})


@router.post("/actions/{act_id}/reject-closure")
async def reject_action_closure(
    act_id: int,
    payload: ActionRejectIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 33.2: Return an action plan with a standardized Cosmetic Closure Gap reason."""
    from sqlalchemy import text

    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may reject closure.")
    reason = payload.reason.strip().upper()
    if reason not in _CLOSURE_REJECTION_REASONS:
        raise HTTPException(status_code=422, detail=f"reason must be one of {sorted(_CLOSURE_REJECTION_REASONS)}.")
    act = (await session.execute(select(ActionPlan).where(ActionPlan.id == act_id).with_for_update())).scalar_one_or_none()
    if not act:
        raise HTTPException(status_code=404, detail="Action plan not found.")
    obs = (await session.execute(select(Observation).where(Observation.id == act.observation_id))).scalar_one_or_none()
    if obs and obs.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot reject closure on an action plan under a VERIFIED_CLOSED observation.")
    if act.status == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Action plan is already VERIFIED_CLOSED.")
    act.status = "OPEN"
    if payload.comments:
        act.management_comments = payload.comments.strip()
    new_cnt = (
        await session.execute(
            text(
                "UPDATE action_plans SET closure_rejection_count = COALESCE(closure_rejection_count, 0) + 1, "
                "last_closure_rejection_reason = :r WHERE id = :id RETURNING closure_rejection_count"
            ),
            {"r": reason, "id": act_id},
        )
    ).scalar_one()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ACT",
        action_type="STATUS_CHANGE",
        record_id=act.display_id,
        new_value_json={"status": "OPEN", "rejection_reason": reason, "closure_rejection_count": int(new_cnt)},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "closure_rejection_count": int(new_cnt), "reason": reason}
