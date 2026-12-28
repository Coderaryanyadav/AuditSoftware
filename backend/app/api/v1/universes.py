"""Phase 3: 5 Master Universes (CAU, RSK, CTR, IND, CHK), Standards Crosswalk (STD, CSM), and AI Ingestion (ING)."""
from __future__ import annotations

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Request, UploadFile
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.time_utils import utc_now
from app.core.upload_guard import validate_upload
from app.models.modules import (
    ControlStandardMapping,
    IngestionStagingItem,
    MasterCause,
    MasterChecklistTemplate,
    MasterControl,
    MasterIndentTemplate,
    MasterRisk,
    RegulatoryIngestion,
    StandardClause,
)

router = APIRouter(tags=["universes"])


class CauseIn(BaseModel):
    title: str = Field(min_length=2, max_length=240)
    description: str | None = Field(default=None, max_length=2000)
    category: str = Field(min_length=2, max_length=32)


class RiskIn(BaseModel):
    cause_id: int | None = None
    risk_event: str = Field(min_length=2, max_length=500)
    potential_consequence: str = Field(min_length=2, max_length=500)


class ControlIn(BaseModel):
    cause_id: int | None = None
    risk_id: int | None = None
    control_title: str = Field(min_length=2, max_length=240)
    control_description: str = Field(min_length=2, max_length=2000)
    control_type: str = "PREVENTIVE"
    automation_level: str = "MANUAL"
    default_control_owner_email: EmailStr | None = None


class IndentTemplateIn(BaseModel):
    control_id: int | None = None
    title: str = Field(min_length=2, max_length=240)
    request_description: str = Field(min_length=2, max_length=2000)


class ChecklistTemplateIn(BaseModel):
    control_id: int | None = None
    step_title: str = Field(min_length=2, max_length=240)
    test_procedure: str = Field(min_length=2, max_length=2000)
    test_type: str = "TOE"


class StandardClauseIn(BaseModel):
    framework_name: str
    version: str = "2026"
    clause_number: str
    clause_title: str
    requirement_text: str


class MappingIn(BaseModel):
    control_id: int
    standard_clause_id: int


@router.get("/universes")
async def get_all_universes(
    q: str | None = Query(default=None, max_length=120),
    domain: str | None = Query(default=None, pattern="^[A-Z]$"),
    limit: int = Query(default=200, ge=1, le=2000),
    offset: int = Query(default=0, ge=0),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    cau_stmt = select(MasterCause)
    rsk_stmt = select(MasterRisk)
    ctr_stmt = select(MasterControl)
    ind_stmt = select(MasterIndentTemplate)
    chk_stmt = select(MasterChecklistTemplate)

    if domain:
        prefix = f"[{domain}]%"
        cau_stmt = cau_stmt.where(MasterCause.title.like(prefix))
        rsk_stmt = rsk_stmt.where(MasterRisk.risk_event.like(prefix))
        ctr_stmt = ctr_stmt.where(MasterControl.control_title.like(prefix))
        ind_stmt = ind_stmt.where(MasterIndentTemplate.title.like(prefix))
        chk_stmt = chk_stmt.where(MasterChecklistTemplate.test_procedure.ilike(f"%[{domain}]%", escape="\\") | MasterChecklistTemplate.step_title.ilike(f"%{domain}%", escape="\\"))

    if q and q.strip():
        pat = f"%{q.strip().replace(chr(92), chr(92)*2).replace('%', chr(92)+'%').replace('_', chr(92)+'_')}%"
        cau_stmt = cau_stmt.where(MasterCause.title.ilike(pat, escape="\\") | MasterCause.display_id.ilike(pat, escape="\\"))
        rsk_stmt = rsk_stmt.where(MasterRisk.risk_statement.ilike(pat, escape="\\") | MasterRisk.display_id.ilike(pat, escape="\\"))
        ctr_stmt = ctr_stmt.where(MasterControl.control_title.ilike(pat, escape="\\") | MasterControl.display_id.ilike(pat, escape="\\"))
        ind_stmt = ind_stmt.where(MasterIndentTemplate.title.ilike(pat, escape="\\") | MasterIndentTemplate.display_id.ilike(pat, escape="\\"))
        chk_stmt = chk_stmt.where(MasterChecklistTemplate.step_title.ilike(pat, escape="\\") | MasterChecklistTemplate.display_id.ilike(pat, escape="\\"))

    counts = {
        "causes": (await session.execute(select(func.count(MasterCause.id)))).scalar_one(),
        "risks": (await session.execute(select(func.count(MasterRisk.id)))).scalar_one(),
        "controls": (await session.execute(select(func.count(MasterControl.id)))).scalar_one(),
        "indent_templates": (await session.execute(select(func.count(MasterIndentTemplate.id)))).scalar_one(),
        "checklist_templates": (await session.execute(select(func.count(MasterChecklistTemplate.id)))).scalar_one(),
    }
    filtered_counts = {
        "causes": (await session.execute(select(func.count()).select_from(cau_stmt.subquery()))).scalar_one(),
        "risks": (await session.execute(select(func.count()).select_from(rsk_stmt.subquery()))).scalar_one(),
        "controls": (await session.execute(select(func.count()).select_from(ctr_stmt.subquery()))).scalar_one(),
        "indent_templates": (await session.execute(select(func.count()).select_from(ind_stmt.subquery()))).scalar_one(),
        "checklist_templates": (await session.execute(select(func.count()).select_from(chk_stmt.subquery()))).scalar_one(),
    }

    causes = (await session.execute(cau_stmt.order_by(MasterCause.id.desc()).offset(offset).limit(limit))).scalars().all()
    risks = (await session.execute(rsk_stmt.order_by(MasterRisk.id.desc()).offset(offset).limit(limit))).scalars().all()
    controls = (await session.execute(ctr_stmt.order_by(MasterControl.id.desc()).offset(offset).limit(limit))).scalars().all()
    ind_tpls = (await session.execute(ind_stmt.order_by(MasterIndentTemplate.id.desc()).offset(offset).limit(limit))).scalars().all()
    chk_tpls = (await session.execute(chk_stmt.order_by(MasterChecklistTemplate.id.desc()).offset(offset).limit(limit))).scalars().all()
    return {
        "counts": counts,
        "filtered_counts": filtered_counts,
        "causes": [{"id": c.id, "display_id": c.display_id, "title": c.title, "category": c.category, "status": c.status} for c in causes],
        "risks": [{"id": r.id, "display_id": r.display_id, "risk_event": r.risk_event, "potential_consequence": r.potential_consequence, "risk_statement": r.risk_statement, "cause_id": r.cause_id} for r in risks],
        "controls": [{"id": c.id, "display_id": c.display_id, "control_title": c.control_title, "control_type": c.control_type, "automation_level": c.automation_level, "cause_id": c.cause_id, "risk_id": c.risk_id} for c in controls],
        "indent_templates": [{"id": i.id, "display_id": i.display_id, "title": i.title, "request_description": i.request_description, "control_id": i.control_id} for i in ind_tpls],
        "checklist_templates": [{"id": c.id, "display_id": c.display_id, "step_title": c.step_title, "test_type": c.test_type, "control_id": c.control_id} for c in chk_tpls],
    }


@router.post("/universes/causes", status_code=201)
async def create_cause(payload: CauseIn, request: Request, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    cat = payload.category.strip().upper()
    if cat not in {"SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"}:
        raise HTTPException(status_code=422, detail="Invalid cause category.")
    did = await generate_display_id(session, "CAU", year=utc_now().year)
    row = MasterCause(display_id=did, title=payload.title.strip(), description=payload.description, category=cat)
    session.add(row)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="CAU", action_type="CREATE", record_id=did, ip_address=request.client.host if request.client else None)
    await session.commit()
    return {"id": row.id, "display_id": did}


@router.post("/universes/risks", status_code=201)
async def create_risk(payload: RiskIn, request: Request, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    if payload.cause_id is not None and not (await session.execute(select(MasterCause.id).where(MasterCause.id == payload.cause_id))).scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Master cause not found.")
    did = await generate_display_id(session, "RSK", year=utc_now().year)
    stmt = f"Risk of {payload.potential_consequence.strip()} due to {payload.risk_event.strip()}"
    row = MasterRisk(display_id=did, cause_id=payload.cause_id, risk_event=payload.risk_event.strip(), potential_consequence=payload.potential_consequence.strip(), risk_statement=stmt)
    session.add(row)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="RSK", action_type="CREATE", record_id=did, ip_address=request.client.host if request.client else None)
    await session.commit()
    return {"id": row.id, "display_id": did, "risk_statement": stmt}


@router.post("/universes/controls", status_code=201)
async def create_control(payload: ControlIn, request: Request, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    ctype = payload.control_type.strip().upper()
    auto = payload.automation_level.strip().upper()
    if ctype not in {"PREVENTIVE", "DETECTIVE", "CORRECTIVE"}:
        raise HTTPException(status_code=422, detail="control_type must be PREVENTIVE, DETECTIVE, or CORRECTIVE.")
    if auto not in {"MANUAL", "SEMI_AUTOMATED", "AUTOMATED"}:
        raise HTTPException(status_code=422, detail="automation_level must be MANUAL, SEMI_AUTOMATED, or AUTOMATED.")
    if payload.cause_id is not None and not (await session.execute(select(MasterCause.id).where(MasterCause.id == payload.cause_id))).scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Master cause not found.")
    if payload.risk_id is not None and not (await session.execute(select(MasterRisk.id).where(MasterRisk.id == payload.risk_id))).scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Master risk not found.")
    did = await generate_display_id(session, "CTR", year=utc_now().year)
    row = MasterControl(
        display_id=did,
        cause_id=payload.cause_id,
        risk_id=payload.risk_id,
        control_title=payload.control_title.strip(),
        control_description=payload.control_description.strip(),
        control_type=ctype,
        automation_level=auto,
        default_control_owner_email=str(payload.default_control_owner_email).lower() if payload.default_control_owner_email else None,
    )
    session.add(row)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="CTR", action_type="CREATE", record_id=did, ip_address=request.client.host if request.client else None)
    await session.commit()
    return {"id": row.id, "display_id": did}


@router.post("/universes/indents", status_code=201)
async def create_indent_template(payload: IndentTemplateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    if not (await session.execute(select(MasterControl.id).where(MasterControl.id == payload.control_id))).scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Master control not found.")
    did = await generate_display_id(session, "IND", year=utc_now().year)
    row = MasterIndentTemplate(display_id=did, control_id=payload.control_id, title=payload.title.strip(), request_description=payload.request_description.strip())
    session.add(row)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="IND", action_type="CREATE", record_id=did, new_value_json={"control_id": payload.control_id})
    await session.commit()
    return {"id": row.id, "display_id": did}


@router.post("/universes/checklists", status_code=201)
async def create_checklist_template(payload: ChecklistTemplateIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    if not (await session.execute(select(MasterControl.id).where(MasterControl.id == payload.control_id))).scalar_one_or_none():
        raise HTTPException(status_code=404, detail="Master control not found.")
    tt = payload.test_type.strip().upper()
    if tt not in {"TOD", "TOE", "SUBSTANTIVE"}:
        raise HTTPException(status_code=422, detail="test_type must be TOD, TOE, or SUBSTANTIVE.")
    did = await generate_display_id(session, "CHK", year=utc_now().year)
    row = MasterChecklistTemplate(display_id=did, control_id=payload.control_id, step_title=payload.step_title.strip(), test_procedure=payload.test_procedure.strip(), test_type=tt)
    session.add(row)
    await write_audit_log(session, actor_email=principal.email, actor_role=principal.role, module_name="CHK", action_type="CREATE", record_id=did, new_value_json={"control_id": payload.control_id, "test_type": tt})
    await session.commit()
    return {"id": row.id, "display_id": did}


@router.get("/crosswalk")
async def list_crosswalk(
    framework: str | None = None,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(StandardClause).order_by(StandardClause.framework_name, StandardClause.clause_number)
    if framework:
        stmt = stmt.where(StandardClause.framework_name == framework)
    clauses = (await session.execute(stmt)).scalars().all()
    clause_ids = [c.id for c in clauses]
    mappings = (
        (
            await session.execute(
                select(ControlStandardMapping).where(ControlStandardMapping.standard_clause_id.in_(clause_ids))
            )
        ).scalars().all()
        if clause_ids
        else []
    )
    control_ids = list({m.control_id for m in mappings})
    controls = (
        {
            c.id: c
            for c in (
                await session.execute(select(MasterControl).where(MasterControl.id.in_(control_ids)))
            ).scalars().all()
        }
        if control_ids
        else {}
    )
    map_by_clause: dict[int, list[dict]] = {}
    for m in mappings:
        ctr = controls.get(m.control_id)
        if ctr:
            map_by_clause.setdefault(m.standard_clause_id, []).append(
                {"mapping_id": m.display_id, "control_display_id": ctr.display_id, "control_title": ctr.control_title}
            )
    frameworks = sorted(
        (await session.execute(select(StandardClause.framework_name).distinct())).scalars().all()
    )
    return {
        "frameworks": frameworks,
        "clauses": [
            {
                "id": c.id,
                "display_id": c.display_id,
                "framework_name": c.framework_name,
                "version": c.version,
                "clause_number": c.clause_number,
                "clause_title": c.clause_title,
                "requirement_text": c.requirement_text,
                "mapped_controls": map_by_clause.get(c.id, []),
            }
            for c in clauses
        ],
    }


@router.post("/crosswalk/clauses", status_code=201)
async def create_standard_clause(payload: StandardClauseIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    did = await generate_display_id(session, "STD", year=utc_now().year)
    row = StandardClause(
        display_id=did,
        framework_name=payload.framework_name.strip(),
        version=payload.version.strip(),
        clause_number=payload.clause_number.strip(),
        clause_title=payload.clause_title.strip(),
        requirement_text=payload.requirement_text.strip(),
    )
    session.add(row)
    await session.commit()
    return {"id": row.id, "display_id": did}


@router.post("/crosswalk/mappings", status_code=201)
async def create_mapping(payload: MappingIn, principal: Principal = Depends(require_audit_function), session: AsyncSession = Depends(get_db)):
    ctr = (await session.execute(select(MasterControl).where(MasterControl.id == payload.control_id))).scalar_one_or_none()
    if not ctr:
        raise HTTPException(status_code=404, detail="Master control not found.")
    clause = (await session.execute(select(StandardClause).where(StandardClause.id == payload.standard_clause_id))).scalar_one_or_none()
    if not clause:
        raise HTTPException(status_code=404, detail="Standard clause not found.")
    dup = (
        await session.execute(
            select(ControlStandardMapping.id).where(
                ControlStandardMapping.control_id == payload.control_id,
                ControlStandardMapping.standard_clause_id == payload.standard_clause_id,
            )
        )
    ).scalar_one_or_none()
    if dup:
        raise HTTPException(status_code=409, detail="This control-to-clause mapping already exists.")
    did = await generate_display_id(session, "CSM", year=utc_now().year)
    row = ControlStandardMapping(display_id=did, control_id=payload.control_id, standard_clause_id=payload.standard_clause_id)
    session.add(row)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="CSM",
        action_type="CREATE",
        record_id=did,
        new_value_json={"control_display_id": ctr.display_id, "clause_display_id": clause.display_id},
    )
    await session.commit()
    return {"id": row.id, "display_id": did}


@router.get("/ingestions")
async def list_ingestions(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    ings = (await session.execute(select(RegulatoryIngestion).order_by(RegulatoryIngestion.id.desc()))).scalars().all()
    items = (await session.execute(select(IngestionStagingItem).order_by(IngestionStagingItem.id))).scalars().all()
    by_ing: dict[int, list[dict]] = {}
    for it in items:
        by_ing.setdefault(it.ingestion_id, []).append(
            {
                "id": it.id,
                "clause_number": it.clause_number,
                "requirement_text": it.requirement_text,
                "status": it.status,
                "similarity_score": int(it.similarity_score * 100) if it.similarity_score is not None and it.similarity_score <= 1 else (int(it.similarity_score) if it.similarity_score is not None else 0),
                "draft_crcic_json": it.draft_crcic_json,
                "committed_ids_json": it.committed_ids_json,
            }
        )
    return [
        {
            "id": i.id,
            "display_id": i.display_id,
            "framework_name": i.framework_name,
            "source_filename": i.source_filename,
            "source_sha256": i.source_sha256,
            "status": i.status,
            "uploaded_by_email": i.uploaded_by_email,
            "staging_items": by_ing.get(i.id, []),
        }
        for i in ings
    ]


@router.post("/ingestions/upload", status_code=201)
async def upload_circular(
    framework_name: str = Form(...),
    file: UploadFile = File(...),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if not framework_name.strip() or len(framework_name.strip()) > 160:
        raise HTTPException(status_code=422, detail="framework_name is required (max 160 chars).")
    _MAX_BYTES = 25 * 1024 * 1024
    raw = await file.read(_MAX_BYTES + 1)
    if len(raw) > _MAX_BYTES:
        raise HTTPException(status_code=413, detail="Uploaded file exceeds the 25 MB limit.")
    try:
        meta = validate_upload(file.filename or "", raw)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    if meta["extension"] not in {".pdf", ".docx"}:
        raise HTTPException(status_code=400, detail="Regulatory circulars must be .pdf or .docx files.")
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
    did = await generate_display_id(session, "ING", year=utc_now().year)
    # Seal an AES-256-GCM + AAD encrypted copy inside the Evidence Vault
    from app.core.evidence_vault import seal_artifact

    vault_algo = None
    try:
        vault_algo = seal_artifact(raw, scope_type="ING", record_id=did).get("vault_algo")
    except Exception:
        vault_algo = None
    ing = RegulatoryIngestion(
        display_id=did,
        framework_name=framework_name.strip(),
        source_filename=meta["safe_filename"],
        source_sha256=meta["sha256"],
        status="AI_DRAFT",
        uploaded_by_email=principal.email,
    )
    session.add(ing)
    await session.flush()

    # Extract text clauses from DOCX/PDF (bounded) and group wrapped lines cleanly.
    import io

    extracted_lines: list[str] = []
    try:
        if meta["extension"] == ".docx":
            from docx import Document

            doc = Document(io.BytesIO(raw))
            extracted_lines = [p.text.strip() for p in doc.paragraphs]
        elif meta["extension"] == ".pdf":
            from pypdf import PdfReader

            reader = PdfReader(io.BytesIO(raw))
            for page in reader.pages[:100]:
                txt = (page.extract_text() or "").strip()
                if txt:
                    extracted_lines.extend(line.strip() for line in txt.splitlines())
    except Exception:
        extracted_lines = []

    from decimal import Decimal

    from app.core.circular_analyzer import (
        analyze_clause_for_library,
        compute_similarity_score,
        group_clauses,
    )
    from app.core.llm_client import check_llm_status

    grouped_clauses = group_clauses(extracted_lines, max_clauses=60)
    existing_ctrs = [
        (c.display_id, c.control_title)
        for c in (await session.execute(select(MasterControl.display_id, MasterControl.control_title))).all()
    ]
    llm_st = await check_llm_status()
    staged_count = 0
    for clause_no, req_text in grouped_clauses:
        suggestion = await analyze_clause_for_library(
            framework_name=framework_name.strip(),
            clause_number=clause_no,
            requirement_text=req_text,
            llm_status=llm_st,
        )
        sim_pct, sim_ref = compute_similarity_score(req_text, existing_ctrs)
        if sim_ref:
            suggestion["similar_control_ref"] = sim_ref
        session.add(
            IngestionStagingItem(
                ingestion_id=ing.id,
                clause_number=clause_no,
                requirement_text=req_text,
                similarity_score=(Decimal(sim_pct) / Decimal("100")).quantize(Decimal("0.0001")),
                draft_crcic_json=suggestion,
                status="AI_DRAFT",
            )
        )
        staged_count += 1

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ING",
        action_type="CREATE",
        record_id=did,
        new_value_json={"filename": ing.source_filename, "sha256": meta["sha256"], "staged_clauses": staged_count, "vault_algo": vault_algo},
    )
    await session.commit()
    return {
        "id": ing.id,
        "display_id": did,
        "sha256": meta["sha256"],
        "safe_filename": meta["safe_filename"],
        "staged_clauses": staged_count,
    }


class StagingEditIn(BaseModel):
    draft_crcic_json: dict


class StagingStatusIn(BaseModel):
    status: str = Field(pattern="^(MARKED_NA|MERGED_EXISTING|AI_DRAFT)$")


class BulkStagingIn(BaseModel):
    item_ids: list[int] = Field(min_length=1, max_length=60)
    status: str | None = Field(default=None, pattern="^(MARKED_NA|MERGED_EXISTING|AI_DRAFT)$")


@router.post("/ingestions/staging/bulk-status")
async def bulk_set_staging_status(
    payload: BulkStagingIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if not payload.status:
        raise HTTPException(status_code=422, detail="status is required.")
    updated = 0
    for iid in payload.item_ids:
        item = (await session.execute(select(IngestionStagingItem).where(IngestionStagingItem.id == iid).with_for_update())).scalar_one_or_none()
        if item and item.status != "APPROVED":
            item.status = payload.status
            updated += 1
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ING",
        action_type="UPDATE",
        record_id="BULK_STG",
        new_value_json={"status": payload.status, "updated": updated},
    )
    await session.commit()
    return {"ok": True, "updated": updated}


@router.post("/ingestions/staging/bulk-commit")
async def bulk_commit_staging(
    payload: BulkStagingIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Maker-Checker: Only Audit_Manager or HIA_CAE may bulk-commit.")
    committed_all: list[dict[str, str]] = []
    skipped = 0
    for iid in payload.item_ids:
        try:
            res = await commit_staging_item(iid, principal=principal, session=session)
            committed_all.append(res["committed_ids"])
        except HTTPException:
            skipped += 1
    return {"ok": True, "committed_count": len(committed_all), "skipped_count": skipped, "committed": committed_all}


@router.patch("/ingestions/staging/{item_id}")
async def edit_staging_item(
    item_id: int,
    payload: StagingEditIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    item = (await session.execute(select(IngestionStagingItem).where(IngestionStagingItem.id == item_id).with_for_update())).scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Staging item not found.")
    if item.status == "APPROVED":
        raise HTTPException(status_code=409, detail="Cannot edit an already committed staging item.")
    merged = dict(item.draft_crcic_json or {})
    merged.update(payload.draft_crcic_json)
    item.draft_crcic_json = merged
    await session.commit()
    return {"ok": True, "draft_crcic_json": item.draft_crcic_json}


@router.post("/ingestions/staging/{item_id}/status")
async def set_staging_item_status(
    item_id: int,
    payload: StagingStatusIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    item = (await session.execute(select(IngestionStagingItem).where(IngestionStagingItem.id == item_id).with_for_update())).scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Staging item not found.")
    if item.status == "APPROVED":
        raise HTTPException(status_code=409, detail="Already committed items cannot change status.")
    item.status = payload.status
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ING",
        action_type="UPDATE",
        record_id=f"STG-{item_id}",
        new_value_json={"status": payload.status},
    )
    await session.commit()
    return {"ok": True, "status": item.status}


@router.post("/ingestions/staging/{item_id}/commit")
async def commit_staging_item(
    item_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role not in ("HIA_CAE", "Audit_Manager"):
        raise HTTPException(status_code=403, detail="Maker-Checker: Only Audit_Manager or HIA_CAE may commit.")
    item = (await session.execute(select(IngestionStagingItem).where(IngestionStagingItem.id == item_id).with_for_update())).scalar_one_or_none()
    if not item:
        raise HTTPException(status_code=404, detail="Staging item not found.")
    if item.status == "APPROVED":
        raise HTTPException(status_code=409, detail="Staging item has already been committed.")
    ing = (await session.execute(select(RegulatoryIngestion).where(RegulatoryIngestion.id == item.ingestion_id))).scalar_one_or_none()
    if ing and ing.uploaded_by_email and principal.email.lower() == ing.uploaded_by_email.lower():
        raise HTTPException(status_code=403, detail="MAKER_CHECKER_VIOLATION: Circular uploader cannot self-approve staged clauses.")

    draft = item.draft_crcic_json or {}
    yr = utc_now().year
    fw = ing.framework_name if ing else "RBI SFB 2026"

    # 1. Standard Clause (STD)
    std_did = await generate_display_id(session, "STD", year=yr)
    clause = StandardClause(
        display_id=std_did,
        framework_name=fw,
        version=str(yr),
        clause_number=item.clause_number,
        clause_title=str(draft.get("clause_title") or item.requirement_text[:120])[:240],
        requirement_text=item.requirement_text,
    )
    session.add(clause)
    await session.flush()

    committed: dict[str, str] = {"std_display_id": std_did}

    # 2. Cause (CAU)
    if draft.get("cause_title"):
        cau_cat = str(draft.get("cause_category") or "PROCESS").upper()
        if cau_cat not in {"SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"}:
            cau_cat = "PROCESS"
        cau_did = await generate_display_id(session, "CAU", year=yr)
        cau = MasterCause(display_id=cau_did, title=str(draft["cause_title"])[:240], description=item.requirement_text[:2000], category=cau_cat)
        session.add(cau)
        await session.flush()
        committed["cau_display_id"] = cau_did

        # 3. Risk (RSK)
        rsk_id = None
        if draft.get("risk_event"):
            rsk_did = await generate_display_id(session, "RSK", year=yr)
            ev = str(draft["risk_event"])[:500]
            con = str(draft.get("potential_consequence") or f"Compliance breach under {fw}")[:500]
            rsk = MasterRisk(display_id=rsk_did, cause_id=cau.id, risk_event=ev, potential_consequence=con, risk_statement=f"Risk of {con} due to {ev}"[:1000])
            session.add(rsk)
            await session.flush()
            rsk_id = rsk.id
            committed["rsk_display_id"] = rsk_did

        # 4. Control (CTR — linked to Cause!)
        if draft.get("control_title"):
            ctype = str(draft.get("control_type") or "PREVENTIVE").upper()
            if ctype not in {"PREVENTIVE", "DETECTIVE", "CORRECTIVE"}:
                ctype = "PREVENTIVE"
            auto = str(draft.get("automation_level") or "MANUAL").upper()
            if auto not in {"MANUAL", "SEMI_AUTOMATED", "AUTOMATED"}:
                auto = "MANUAL"
            ctr_did = await generate_display_id(session, "CTR", year=yr)
            ctr = MasterControl(
                display_id=ctr_did,
                cause_id=cau.id,
                risk_id=rsk_id,
                control_title=str(draft["control_title"])[:240],
                control_description=str(draft.get("control_description") or item.requirement_text)[:2000],
                control_type=ctype,
                automation_level=auto,
            )
            session.add(ctr)
            await session.flush()
            committed["ctr_display_id"] = ctr_did

            # Map Control -> Standard Clause (CSM)
            csm_did = await generate_display_id(session, "CSM", year=yr)
            session.add(ControlStandardMapping(display_id=csm_did, control_id=ctr.id, standard_clause_id=clause.id))
            committed["csm_display_id"] = csm_did

            # 5. Indent Template (IND)
            if draft.get("indent_title"):
                ind_did = await generate_display_id(session, "IND", year=yr)
                session.add(MasterIndentTemplate(display_id=ind_did, control_id=ctr.id, title=str(draft["indent_title"])[:240], request_description=str(draft.get("indent_description") or item.requirement_text)[:2000]))
                committed["ind_display_id"] = ind_did

            # 6. Checklist Template (CHK)
            if draft.get("checklist_title"):
                ttype = str(draft.get("test_type") or "TOE").upper()
                if ttype not in {"TOD", "TOE"}:
                    ttype = "TOE"
                chk_did = await generate_display_id(session, "CHK", year=yr)
                session.add(MasterChecklistTemplate(display_id=chk_did, control_id=ctr.id, step_title=str(draft["checklist_title"])[:240], test_procedure=str(draft.get("test_procedure") or item.requirement_text)[:2000], test_type=ttype))
                committed["chk_display_id"] = chk_did

    item.status = "APPROVED"
    item.committed_ids_json = committed

    # Auto-reindex committed Standard Clause into AI RAG chunks
    from app.core.rag_engine import upsert_doc_chunk

    await upsert_doc_chunk(
        session,
        source_type="STANDARD",
        source_ref=std_did,
        title=clause.clause_title,
        content=f"Standard {std_did} ({fw} {item.clause_number}): {clause.clause_title}. {item.requirement_text}",
    )

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ING",
        action_type="APPROVE",
        record_id=std_did,
        new_value_json=committed,
    )
    await session.commit()
    return {"ok": True, "committed_ids": committed}


@router.get("/standards/{framework_code}/program")
async def generate_framework_audit_program(
    framework_code: str,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Blueprint v2.1 Ch 20.4: One-click Audit Program generation for a regulatory framework."""
    fw_q = f"%{framework_code.strip()}%"
    clauses = (
        await session.execute(
            select(StandardClause)
            .where(StandardClause.framework_name.ilike(fw_q))
            .order_by(StandardClause.clause_number)
        )
    ).scalars().all()
    if not clauses:
        raise HTTPException(status_code=404, detail=f"No standard clauses found matching '{framework_code}'.")
    clause_ids = [c.id for c in clauses]
    mappings = (
        await session.execute(
            select(ControlStandardMapping).where(ControlStandardMapping.standard_clause_id.in_(clause_ids))
        )
    ).scalars().all()
    controls = {c.id: c for c in (await session.execute(select(MasterControl))).scalars().all()}
    by_clause: dict[int, list[dict]] = {}
    for m in mappings:
        ctrl = controls.get(m.control_id)
        if ctrl:
            by_clause.setdefault(m.standard_clause_id, []).append({
                "control_display_id": ctrl.display_id,
                "control_title": ctrl.control_title,
                "coverage_type": m.coverage_type,
            })
    return {
        "framework_query": framework_code,
        "clause_count": len(clauses),
        "program": [
            {
                "clause_display_id": c.display_id,
                "clause_number": c.clause_number,
                "clause_title": c.clause_title,
                "mapped_controls": by_clause.get(c.id, []),
                "gap": len(by_clause.get(c.id, [])) == 0,
            }
            for c in clauses
        ],
    }
