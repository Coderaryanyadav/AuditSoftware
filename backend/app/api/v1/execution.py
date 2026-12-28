"""Phase 4: Audit Engagement Workspace (AUD), P1-S4 Matrix, IND Evidence (SHA-256) & CHK Testing."""
from __future__ import annotations

from datetime import date, timedelta

from fastapi import APIRouter, Depends, File, HTTPException, Request, UploadFile
from pydantic import BaseModel, EmailStr
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.config import get_settings
from app.core.database import get_db
from app.core.email_service import send_smtp_email
from app.core.execution_engine import compute_inherent_magnitude, place_on_mf_matrix
from app.core.ids import generate_display_id
from app.core.remediation_engine import validate_residual_risk_change
from app.core.security import generate_opaque_token, sha256_hex
from app.core.time_utils import utc_now
from app.core.upload_guard import validate_upload
from app.models.foundation import MagicLink
from app.models.modules import AuditChecklist, AuditIndent, MasterCause, MasterControl, MasterRisk
from app.models.rbia import AnnualAuditPlan, Audit, AuditEntity, AuditScopeRisk, Observation

settings = get_settings()
router = APIRouter(prefix="/audits", tags=["execution"])


class LaunchAuditIn(BaseModel):
    entity_id: int
    plan_id: int | None = None
    audit_title: str
    audit_spoc_email: EmailStr
    start_date: date | None = None
    target_end_date: date | None = None


class ScopeRiskIn(BaseModel):
    risk_title: str
    risk_event: str | None = None
    potential_consequence: str | None = None
    cause_title: str | None = None
    cause_category: str = "PROCESS"
    control_title: str | None = None
    promote_to_master: bool = False
    p1_fin: int
    p2_reg: int
    p3_ops: int
    p4_rep: int
    p5_cust: int
    frequency: int


class ResidualUpdateIn(BaseModel):
    residual_magnitude: int
    residual_frequency: int
    control_effectiveness: str


class IndentCreateIn(BaseModel):
    scope_risk_id: int | None = None
    title: str
    request_description: str
    spoc_email: EmailStr


class ChecklistCreateIn(BaseModel):
    scope_risk_id: int | None = None
    indent_id: int | None = None
    step_title: str
    test_type: str = "TOE"


class ChecklistUpdateIn(BaseModel):
    population_size: int = 0
    sample_size: int = 0
    exceptions_count: int = 0
    result: str
    notes: str | None = None


@router.get("")
async def list_audits(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    audits = (await session.execute(select(Audit).order_by(Audit.id.desc()))).scalars().all()
    entities = {e.id: e.entity_name for e in (await session.execute(select(AuditEntity))).scalars().all()}
    return [
        {
            "id": a.id,
            "display_id": a.display_id,
            "entity_id": a.entity_id,
            "entity_name": entities.get(a.entity_id, ""),
            "audit_title": a.audit_title,
            "composite_risk_rating": a.composite_risk_rating,
            "mandatory_100_pct_testing": a.mandatory_100_pct_testing,
            "audit_spoc_email": a.audit_spoc_email,
            "status": a.status,
            "control_health_score": str(a.control_health_score) if a.control_health_score is not None else None,
            "report_rating": a.report_rating,
        }
        for a in audits
    ]


@router.post("", status_code=201)
async def launch_audit(
    payload: LaunchAuditIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if payload.start_date and payload.target_end_date and payload.target_end_date < payload.start_date:
        raise HTTPException(status_code=422, detail="target_end_date cannot be earlier than start_date.")
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == payload.entity_id))).scalar_one_or_none()
    if not ent:
        raise HTTPException(status_code=404, detail="Entity not found.")
    did = await generate_display_id(session, "AUD", year=utc_now().year)
    mandatory_100 = False
    comp_rating = None
    if payload.plan_id:
        from app.models.rbia import EntityRiskAssessment

        plan = (await session.execute(select(AnnualAuditPlan).where(AnnualAuditPlan.id == payload.plan_id).with_for_update())).scalar_one_or_none()
        if not plan:
            raise HTTPException(status_code=404, detail="Annual audit plan not found.")
        if plan.entity_id != payload.entity_id:
            raise HTTPException(status_code=422, detail="plan_id does not belong to the specified entity_id.")
        if plan.status in ("IN_PROGRESS", "COMPLETED"):
            raise HTTPException(status_code=409, detail=f"Annual audit plan is already {plan.status}.")
        mandatory_100 = plan.mandatory_100_pct_testing
        if plan.era_id:
            comp_rating = (
                await session.execute(
                    select(EntityRiskAssessment.composite_rating).where(EntityRiskAssessment.id == plan.era_id)
                )
            ).scalar_one_or_none()
        plan.status = "IN_PROGRESS"
    aud = Audit(
        display_id=did,
        entity_id=payload.entity_id,
        plan_id=payload.plan_id,
        audit_title=payload.audit_title.strip(),
        composite_risk_rating=comp_rating,
        mandatory_100_pct_testing=mandatory_100,
        audit_spoc_email=payload.audit_spoc_email.strip().lower(),
        start_date=payload.start_date,
        target_end_date=payload.target_end_date,
        status="SCOPING",
    )
    session.add(aud)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="AUD", action_type="CREATE", record_id=did, audit_id_context=did, ip_address=request.client.host if request.client else None)
    await session.commit()
    return {"id": aud.id, "display_id": did}


@router.get("/{audit_id}/workspace")
async def audit_workspace(
    audit_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    risks = (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.audit_id == audit_id))).scalars().all()
    _CELL_RANK = {"P1": 1, "P2": 2, "P3": 3, "P4": 4, "P5": 5, "S1": 6, "S2": 7, "S3": 8, "S4": 9}
    risks = sorted(risks, key=lambda r: _CELL_RANK.get(r.inherent_matrix_cell, 99))
    indents = (await session.execute(select(AuditIndent).where(AuditIndent.audit_id == audit_id).order_by(AuditIndent.id.desc()))).scalars().all()
    checklists = (await session.execute(select(AuditChecklist).where(AuditChecklist.audit_id == audit_id).order_by(AuditChecklist.id.desc()))).scalars().all()
    ent = (await session.execute(select(AuditEntity).where(AuditEntity.id == aud.entity_id))).scalar_one_or_none()
    return {
        "audit": {
            "id": aud.id,
            "display_id": aud.display_id,
            "entity_id": aud.entity_id,
            "entity_name": ent.entity_name if ent else "",
            "audit_title": aud.audit_title,
            "composite_risk_rating": aud.composite_risk_rating,
            "mandatory_100_pct_testing": aud.mandatory_100_pct_testing,
            "status": aud.status,
            "audit_spoc_email": aud.audit_spoc_email,
            "control_health_score": str(aud.control_health_score) if aud.control_health_score is not None else None,
            "report_rating": aud.report_rating,
        },
        "scope_risks": [
            {
                "id": r.id,
                "risk_display_id": r.risk_display_id,
                "risk_title": r.risk_title,
                "inherent_magnitude": r.inherent_magnitude,
                "inherent_frequency": r.inherent_frequency,
                "inherent_risk_score": r.inherent_risk_score,
                "inherent_matrix_cell": r.inherent_matrix_cell,
                "residual_magnitude": r.residual_magnitude,
                "residual_frequency": r.residual_frequency,
                "residual_risk_score": r.residual_risk_score,
                "residual_matrix_cell": r.residual_matrix_cell,
                "control_effectiveness": r.control_effectiveness,
                "manager_signed_off": r.manager_signed_off,
            }
            for r in risks
        ],
        "indents": [
            {
                "id": i.id,
                "display_id": i.display_id,
                "title": i.title,
                "spoc_email": i.spoc_email,
                "status": i.status,
                "evidence_file_name": i.evidence_file_name,
                "evidence_sha256": i.evidence_sha256,
            }
            for i in indents
        ],
        "checklists": [
            {
                "id": c.id,
                "display_id": c.display_id,
                "step_title": c.step_title,
                "test_type": c.test_type,
                "population_size": c.population_size,
                "sample_size": c.sample_size,
                "exceptions_count": c.exceptions_count,
                "result": c.result,
                "scope_risk_id": c.scope_risk_id,
            }
            for c in checklists
        ],
    }


@router.post("/{audit_id}/scope-risks", status_code=201)
async def add_scope_risk(
    audit_id: int,
    payload: ScopeRiskIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot add scoped risks to a FINALIZED audit.")
    try:
        m = compute_inherent_magnitude(payload.p1_fin, payload.p2_reg, payload.p3_ops, payload.p4_rep, payload.p5_cust)
        placement = place_on_mf_matrix(m, payload.frequency)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    rsk_did = await generate_display_id(session, "RSK", year=utc_now().year)
    if payload.promote_to_master:
        cau_id = None
        if payload.cause_title:
            c_did = await generate_display_id(session, "CAU", year=utc_now().year)
            cat = payload.cause_category.strip().upper()
            if cat not in {"SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"}:
                raise HTTPException(status_code=422, detail="Invalid cause_category.")
            c = MasterCause(display_id=c_did, title=payload.cause_title.strip(), category=cat)
            session.add(c)
            await session.flush()
            cau_id = c.id
        mr = MasterRisk(
            display_id=rsk_did,
            cause_id=cau_id,
            risk_event=(payload.risk_event or payload.risk_title).strip(),
            potential_consequence=(payload.potential_consequence or payload.risk_title).strip(),
            risk_statement=payload.risk_title.strip(),
        )
        session.add(mr)
        await session.flush()
        if payload.control_title:
            ctr_did = await generate_display_id(session, "CTR", year=utc_now().year)
            session.add(MasterControl(display_id=ctr_did, risk_id=mr.id, control_title=payload.control_title.strip(), control_description=payload.control_title.strip()))
    sr = AuditScopeRisk(
        audit_id=audit_id,
        risk_display_id=rsk_did,
        risk_title=payload.risk_title.strip(),
        inherent_magnitude=m,
        inherent_frequency=payload.frequency,
        inherent_risk_score=placement.risk_score,
        inherent_matrix_cell=placement.matrix_cell,
        residual_magnitude=m,
        residual_frequency=payload.frequency,
        residual_risk_score=placement.risk_score,
        residual_matrix_cell=placement.matrix_cell,
    )
    session.add(sr)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="AUD",
        action_type="CREATE",
        record_id=rsk_did,
        audit_id_context=aud.display_id,
        new_value_json={"risk_title": sr.risk_title, "matrix_cell": placement.matrix_cell, "risk_score": placement.risk_score},
    )
    await session.commit()
    return {"id": sr.id, "risk_display_id": rsk_did, "matrix_cell": placement.matrix_cell, "risk_score": placement.risk_score}


@router.patch("/{audit_id}/scope-risks/{risk_id}/residual")
async def update_residual_risk(
    audit_id: int,
    risk_id: int,
    payload: ResidualUpdateIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Audit is FINALIZED and can no longer be changed.")
    sr = (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.id == risk_id, AuditScopeRisk.audit_id == audit_id))).scalar_one_or_none()
    if not sr:
        raise HTTPException(status_code=404, detail="Scoped risk not found.")
    has_fail = bool((await session.execute(select(AuditChecklist).where(AuditChecklist.scope_risk_id == risk_id, AuditChecklist.result == "FAIL"))).scalars().first())
    has_open_obs = bool((await session.execute(select(Observation).where(Observation.scope_risk_id == risk_id, Observation.status != "VERIFIED_CLOSED"))).scalars().first())
    try:
        placement = place_on_mf_matrix(payload.residual_magnitude, payload.residual_frequency)
        validate_residual_risk_change(
            inherent_risk_score=sr.inherent_risk_score,
            new_residual_risk_score=placement.risk_score,
            has_failed_chk=has_fail,
            has_open_obs=has_open_obs,
        )
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    eff = payload.control_effectiveness.strip().upper()
    if eff not in {"EFFECTIVE", "PARTIALLY_EFFECTIVE", "INEFFECTIVE"}:
        raise HTTPException(status_code=422, detail="control_effectiveness must be EFFECTIVE, PARTIALLY_EFFECTIVE, or INEFFECTIVE.")
    sr.residual_magnitude = payload.residual_magnitude
    sr.residual_frequency = payload.residual_frequency
    sr.residual_risk_score = placement.risk_score
    sr.residual_matrix_cell = placement.matrix_cell
    sr.control_effectiveness = eff
    sr.manager_signed_off = False
    sr.manager_signed_off_by = None
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="AUD",
        action_type="UPDATE",
        record_id=aud.display_id,
        audit_id_context=aud.display_id,
        new_value_json={
            "scope_risk_id": sr.id,
            "residual_matrix_cell": placement.matrix_cell,
            "residual_risk_score": placement.risk_score,
            "control_effectiveness": eff,
            "manager_signed_off_reset": True,
        },
    )
    await session.commit()
    return {"ok": True, "residual_matrix_cell": placement.matrix_cell, "residual_risk_score": placement.risk_score}


@router.post("/{audit_id}/scope-risks/{risk_id}/sign-off")
async def sign_off_scope_risk(
    audit_id: int,
    risk_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may sign off P1-P5 risks.")
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Audit is FINALIZED and can no longer be changed.")
    sr = (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.id == risk_id, AuditScopeRisk.audit_id == audit_id))).scalar_one_or_none()
    if not sr:
        raise HTTPException(status_code=404, detail="Scoped risk not found.")
    sr.manager_signed_off = True
    sr.manager_signed_off_by = principal.email
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="AUD",
        action_type="APPROVE",
        record_id=aud.display_id,
        audit_id_context=aud.display_id,
        new_value_json={"scope_risk_id": sr.id, "manager_signed_off": True},
    )
    await session.commit()
    return {"ok": True}


@router.post("/{audit_id}/indents", status_code=201)
async def create_indent(audit_id: int, payload: IndentCreateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot raise indents on a FINALIZED audit.")
    if payload.scope_risk_id is not None:
        sr = (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.id == payload.scope_risk_id, AuditScopeRisk.audit_id == audit_id))).scalar_one_or_none()
        if not sr:
            raise HTTPException(status_code=422, detail="scope_risk_id does not belong to this audit.")
    did = await generate_display_id(session, "IND", year=utc_now().year)
    ind = AuditIndent(audit_id=audit_id, scope_risk_id=payload.scope_risk_id, display_id=did, title=payload.title.strip(), request_description=payload.request_description.strip(), spoc_email=payload.spoc_email.strip().lower())
    session.add(ind)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="IND", action_type="CREATE", record_id=did, audit_id_context=aud.display_id)
    await session.commit()
    return {"id": ind.id, "display_id": did}


@router.post("/{audit_id}/indents/{ind_id}/evidence")
async def upload_indent_evidence(audit_id: int, ind_id: int, file: UploadFile = File(...), principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    import os
    from pathlib import Path

    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot upload evidence to a FINALIZED audit.")
    ind = (await session.execute(select(AuditIndent).where(AuditIndent.id == ind_id, AuditIndent.audit_id == audit_id).with_for_update())).scalar_one_or_none()
    if not ind:
        raise HTTPException(status_code=404, detail="Indent not found.")
    if ind.status != "OPEN":
        raise HTTPException(status_code=409, detail=f"Cannot upload evidence when indent status is {ind.status}.")
    _MAX_BYTES = 25 * 1024 * 1024
    raw = await file.read(_MAX_BYTES + 1)
    if len(raw) > _MAX_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the 25 MB limit.")
    try:
        meta = validate_upload(file.filename or "", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    upload_dir = Path(os.getenv("UPLOAD_DIR", "/app/uploads")).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    target_path = (upload_dir / Path(meta["safe_filename"]).name).resolve()
    if target_path.parent != upload_dir:
        raise HTTPException(status_code=400, detail="Invalid upload destination path.")
    tmp_path = target_path.with_suffix(target_path.suffix + ".tmp")
    tmp_path.write_bytes(raw)
    os.replace(tmp_path, target_path)
    # Seal an AES-256-GCM + AAD encrypted copy inside the Evidence Vault
    import logging

    from app.core.evidence_vault import seal_artifact

    try:
        seal_artifact(raw, scope_type="IND", record_id=ind.display_id)
    except Exception as exc:
        logging.getLogger(__name__).warning("Evidence vault seal skipped for %s: %s", ind.display_id, exc)
    ind.evidence_file_name = meta["safe_filename"]
    ind.evidence_sha256 = meta["sha256"]
    ind.uploaded_by_email = principal.email
    ind.uploaded_at_utc = utc_now()
    ind.status = "SUBMITTED"
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="IND",
        action_type="UPLOAD",
        record_id=ind.display_id,
        new_value_json={"safe_filename": meta["safe_filename"], "sha256": meta["sha256"]},
    )
    await session.commit()
    return {"ok": True, "evidence_sha256": meta["sha256"], "safe_filename": meta["safe_filename"]}


@router.post("/{audit_id}/indents/{ind_id}/dispatch-link")
async def dispatch_indent_magic_link(audit_id: int, ind_id: int, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot dispatch upload links on a FINALIZED audit.")
    ind = (await session.execute(select(AuditIndent).where(AuditIndent.id == ind_id, AuditIndent.audit_id == audit_id).with_for_update())).scalar_one_or_none()
    if not ind:
        raise HTTPException(status_code=404, detail="Indent not found.")
    if ind.status != "OPEN":
        raise HTTPException(status_code=409, detail=f"Cannot dispatch upload link when indent status is {ind.status}.")
    prior_links = (
        await session.execute(
            select(MagicLink).where(
                MagicLink.target_module == "IND",
                MagicLink.target_record_id == ind.display_id,
                MagicLink.is_revoked.is_(False),
            )
        )
    ).scalars().all()
    for pl in prior_links:
        pl.is_revoked = True
    from app.core.policy import policy_int

    expiry_days = await policy_int(session, "magic_link_expiry_days", settings.magic_link_ttl_days)
    raw_token = generate_opaque_token()
    session.add(
        MagicLink(
            token_hash=sha256_hex(raw_token),
            auditee_email=ind.spoc_email,
            target_module="IND",
            target_record_id=ind.display_id,
            allowed_actions={"upload_evidence": True},
            expires_at=utc_now() + timedelta(days=expiry_days),
            issued_by_email=principal.email,
        )
    )
    link_url = f"{settings.frontend_origin.rstrip('/')}/magic/{raw_token}"
    await send_smtp_email(
        recipient=ind.spoc_email,
        subject=f"PRAMAAN — Audit Evidence Request ({ind.display_id})",
        body_text=f"Please submit evidence for {ind.display_id} ({ind.title}) via:\n{link_url}\n",
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="IND",
        action_type="DISPATCH",
        record_id=ind.display_id,
        audit_id_context=aud.display_id,
        new_value_json={"spoc_email": ind.spoc_email, "emailed": True, "expiry_days": expiry_days},
    )
    await session.commit()
    return {"ok": True, "emailed": True, "spoc_email": ind.spoc_email, "indent_display_id": ind.display_id}


@router.post("/{audit_id}/checklists", status_code=201)
async def create_checklist(audit_id: int, payload: ChecklistCreateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot add checklists to a FINALIZED audit.")
    test_type = payload.test_type.strip().upper()
    if test_type not in {"TOD", "TOE", "SUBSTANTIVE"}:
        raise HTTPException(status_code=422, detail="test_type must be one of TOD, TOE, or SUBSTANTIVE.")
    if payload.scope_risk_id is not None:
        sr = (await session.execute(select(AuditScopeRisk).where(AuditScopeRisk.id == payload.scope_risk_id, AuditScopeRisk.audit_id == audit_id))).scalar_one_or_none()
        if not sr:
            raise HTTPException(status_code=422, detail="scope_risk_id does not belong to this audit.")
    if payload.indent_id is not None:
        ind = (await session.execute(select(AuditIndent).where(AuditIndent.id == payload.indent_id, AuditIndent.audit_id == audit_id))).scalar_one_or_none()
        if not ind:
            raise HTTPException(status_code=422, detail="indent_id does not belong to this audit.")
    did = await generate_display_id(session, "CHK", year=utc_now().year)
    chk = AuditChecklist(audit_id=audit_id, scope_risk_id=payload.scope_risk_id, indent_id=payload.indent_id, display_id=did, step_title=payload.step_title.strip(), test_type=test_type)
    session.add(chk)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="CHK", action_type="CREATE", record_id=did, audit_id_context=aud.display_id, new_value_json={"test_type": test_type})
    await session.commit()
    return {"id": chk.id, "display_id": did}


@router.patch("/{audit_id}/checklists/{chk_id}")
async def update_checklist(audit_id: int, chk_id: int, payload: ChecklistUpdateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    res = payload.result.strip().upper()
    if res not in {"PASS", "FAIL", "NA", "PENDING"}:
        raise HTTPException(status_code=422, detail="result must be one of PASS, FAIL, NA, or PENDING.")
    if payload.population_size < 0 or payload.sample_size < 0 or payload.exceptions_count < 0:
        raise HTTPException(status_code=422, detail="Population, sample, and exception counts cannot be negative.")
    if payload.population_size > 0 and payload.sample_size > payload.population_size:
        raise HTTPException(status_code=422, detail="sample_size cannot exceed population_size.")
    if payload.exceptions_count > payload.sample_size:
        raise HTTPException(status_code=422, detail="exceptions_count cannot exceed sample_size.")
    if res == "PASS" and payload.sample_size == 0:
        raise HTTPException(status_code=422, detail="Cannot mark checklist PASS with sample_size of 0.")
    if res == "PASS" and payload.exceptions_count > 0:
        raise HTTPException(status_code=422, detail="Cannot mark checklist PASS when exceptions_count > 0.")
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot update checklists on a FINALIZED audit.")
    chk = (await session.execute(select(AuditChecklist).where(AuditChecklist.id == chk_id, AuditChecklist.audit_id == audit_id))).scalar_one_or_none()
    if not chk:
        raise HTTPException(status_code=404, detail="Checklist not found.")
    chk.population_size = payload.population_size
    chk.sample_size = payload.sample_size
    chk.exceptions_count = payload.exceptions_count
    chk.result = res
    chk.notes = payload.notes
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="CHK", action_type="UPDATE", record_id=chk.display_id, audit_id_context=aud.display_id, new_value_json={"result": res, "exceptions_count": payload.exceptions_count})
    await session.commit()
    return {"ok": True, "result": chk.result}


class CoSpocIn(BaseModel):
    email: EmailStr
    role_label: str = "CO_SPOC"


@router.get("/{audit_id}/co-spocs")
async def list_co_spocs(
    audit_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    from sqlalchemy import text

    rows = (
        await session.execute(
            text("SELECT id, email, role_label, added_by_email, created_at_utc FROM audit_co_spocs WHERE audit_id = :aid ORDER BY id"),
            {"aid": audit_id},
        )
    ).mappings().all()
    return [{**dict(r), "created_at_utc": r["created_at_utc"].isoformat()} for r in rows]


@router.post("/{audit_id}/co-spocs", status_code=201)
async def add_co_spoc(
    audit_id: int,
    payload: CoSpocIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 26.3: Add a technical/external Co-SPOC to an active audit."""
    from sqlalchemy import text

    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot modify Co-SPOCs on a FINALIZED audit.")
    clean_email = payload.email.strip().lower()
    dup = (
        await session.execute(
            text("SELECT id FROM audit_co_spocs WHERE audit_id = :aid AND email = :em"),
            {"aid": audit_id, "em": clean_email},
        )
    ).scalar_one_or_none()
    if dup:
        raise HTTPException(status_code=409, detail="Co-SPOC already assigned to this audit.")
    new_id = (
        await session.execute(
            text(
                "INSERT INTO audit_co_spocs (audit_id, email, role_label, added_by_email) "
                "VALUES (:aid, :em, :lbl, :by) RETURNING id"
            ),
            {"aid": audit_id, "em": clean_email, "lbl": payload.role_label.strip()[:80] or "CO_SPOC", "by": principal.email},
        )
    ).scalar_one()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="AUD",
        action_type="UPDATE",
        record_id=aud.display_id,
        audit_id_context=aud.display_id,
        new_value_json={"co_spoc_added": clean_email, "role_label": payload.role_label},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": new_id, "email": clean_email, "role_label": payload.role_label}


_INDENT_REJECTION_REASONS = frozenset({
    "CONTROL_OWNER_BAD_DATA",
    "SPOC_NO_BASIC_CHECK",
    "INCOMPLETE_POPULATION",
    "WRONG_PERIOD_EVIDENCE",
})


class IndentRejectIn(BaseModel):
    reason: str
    notes: str | None = None


@router.post("/{audit_id}/indents/{ind_id}/reject")
async def reject_indent_evidence(
    audit_id: int,
    ind_id: int,
    payload: IndentRejectIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 28: Return submitted IND evidence with a SPOC safe-harbor reason code."""
    from sqlalchemy import text

    reason = payload.reason.strip().upper()
    if reason not in _INDENT_REJECTION_REASONS:
        raise HTTPException(status_code=422, detail=f"reason must be one of {sorted(_INDENT_REJECTION_REASONS)}.")
    aud = (await session.execute(select(Audit).where(Audit.id == audit_id))).scalar_one_or_none()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud.status == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot reject evidence on a FINALIZED audit.")
    ind = (
        await session.execute(
            select(AuditIndent).where(AuditIndent.id == ind_id, AuditIndent.audit_id == audit_id).with_for_update()
        )
    ).scalar_one_or_none()
    if not ind:
        raise HTTPException(status_code=404, detail="Indent not found.")
    ind.status = "OPEN"
    new_cnt = (
        await session.execute(
            text(
                "UPDATE audit_indents SET indent_rejection_count = COALESCE(indent_rejection_count, 0) + 1, "
                "last_indent_rejection_reason = :r WHERE id = :id RETURNING indent_rejection_count"
            ),
            {"r": reason, "id": ind_id},
        )
    ).scalar_one()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="IND",
        action_type="STATUS_CHANGE",
        record_id=ind.display_id,
        audit_id_context=aud.display_id,
        new_value_json={"status": "OPEN", "rejection_reason": reason, "indent_rejection_count": int(new_cnt), "notes": payload.notes},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "status": "OPEN", "indent_rejection_count": int(new_cnt), "reason": reason}
