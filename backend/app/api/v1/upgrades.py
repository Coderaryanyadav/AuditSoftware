"""Top 5 competitive upgrades: Carry-Forward, Extension Approvals, Review Notes, Timesheets, STD Lineage."""
from __future__ import annotations

from datetime import date
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.time_utils import utc_now

router = APIRouter(tags=["upgrades"])


# --- #1: Auto Carry-Forward of Unresolved Observations ---
@router.get("/audits/{audit_id}/carried-forward")
async def list_carried_forward_observations(
    audit_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (await session.execute(text("SELECT id, entity_id FROM audits WHERE id = :id"), {"id": audit_id})).mappings().first()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    rows = (
        await session.execute(
            text(
                """
                SELECT o.id, o.display_id, o.title, o.severity, o.status, o.due_date, o.extension_count, a.display_id AS origin_audit_display_id
                FROM observations o
                JOIN audits a ON a.id = o.audit_id
                WHERE a.entity_id = :entity_id AND a.id < :audit_id AND o.status != 'VERIFIED_CLOSED'
                ORDER BY o.id DESC
                """
            ),
            {"entity_id": aud["entity_id"], "audit_id": audit_id},
        )
    ).mappings().all()
    return [
        {
            "id": r["id"],
            "display_id": r["display_id"],
            "title": r["title"],
            "severity": r["severity"],
            "status": r["status"],
            "due_date": r["due_date"].isoformat() if r["due_date"] else None,
            "extension_count": r["extension_count"],
            "origin_audit_display_id": r["origin_audit_display_id"],
        }
        for r in rows
    ]


# --- #2: Formal Due-Date Extension Approval Workflow (Maker-Checker) ---
class ExtensionRequestIn(BaseModel):
    new_target_date: date
    justification: str


class ExtensionDecisionIn(BaseModel):
    decision: str
    decision_note: str | None = None


@router.post("/actions/{act_id}/request-extension", status_code=201)
async def request_extension(
    act_id: int,
    payload: ExtensionRequestIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    act = (
        await session.execute(
            text("SELECT id, display_id, target_date, status FROM action_plans WHERE id = :id FOR UPDATE"),
            {"id": act_id},
        )
    ).mappings().first()
    if not act:
        raise HTTPException(status_code=404, detail="Action plan not found.")
    if act["status"] == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot request an extension on a VERIFIED_CLOSED action plan.")
    if payload.new_target_date <= act["target_date"]:
        raise HTTPException(status_code=422, detail="new_target_date must be after current target_date.")
    if not payload.justification.strip():
        raise HTTPException(status_code=422, detail="Justification is mandatory.")
    existing_pending = (
        await session.execute(
            text("SELECT id FROM extension_requests WHERE action_plan_id = :act_id AND status = 'PENDING' LIMIT 1"),
            {"act_id": act_id},
        )
    ).scalar_one_or_none()
    if existing_pending:
        raise HTTPException(status_code=409, detail="A PENDING extension request already exists for this action plan.")

    did = await generate_display_id(session, "EXT", year=utc_now().year)
    res = await session.execute(
        text(
            """
            INSERT INTO extension_requests (display_id, action_plan_id, requested_by_email, old_target_date, new_target_date, justification, status)
            VALUES (:did, :act_id, :email, :old_d, :new_d, :just, 'PENDING')
            RETURNING id
            """
        ),
        {
            "did": did,
            "act_id": act_id,
            "email": principal.email,
            "old_d": act["target_date"],
            "new_d": payload.new_target_date,
            "just": payload.justification.strip(),
        },
    )
    ext_id = res.scalar_one()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ACT",
        action_type="CREATE",
        record_id=did,
        new_value_json={"action_plan_id": act_id, "new_target_date": payload.new_target_date.isoformat()},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": ext_id, "display_id": did, "status": "PENDING"}


@router.get("/extensions/pending")
async def list_pending_extensions(
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    rows = (
        await session.execute(
            text(
                """
                SELECT e.id, e.display_id, e.requested_by_email, e.old_target_date, e.new_target_date, e.justification,
                       a.display_id AS action_display_id, o.display_id AS observation_display_id
                FROM extension_requests e
                JOIN action_plans a ON a.id = e.action_plan_id
                JOIN observations o ON o.id = a.observation_id
                WHERE e.status = 'PENDING'
                ORDER BY e.id DESC
                """
            )
        )
    ).mappings().all()
    return [
        {
            "id": r["id"],
            "display_id": r["display_id"],
            "action_display_id": r["action_display_id"],
            "observation_display_id": r["observation_display_id"],
            "requested_by_email": r["requested_by_email"],
            "old_target_date": r["old_target_date"].isoformat(),
            "new_target_date": r["new_target_date"].isoformat(),
            "justification": r["justification"],
        }
        for r in rows
    ]


@router.post("/extensions/{ext_id}/decide")
async def decide_extension(
    ext_id: int,
    payload: ExtensionDecisionIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    ext = (
        await session.execute(
            text(
                """
                SELECT e.id, e.display_id, e.action_plan_id, e.requested_by_email, e.new_target_date, e.status,
                       a.observation_id, a.status AS action_status
                FROM extension_requests e
                JOIN action_plans a ON a.id = e.action_plan_id
                WHERE e.id = :id
                FOR UPDATE
                """
            ),
            {"id": ext_id},
        )
    ).mappings().first()
    if not ext:
        raise HTTPException(status_code=404, detail="Extension request not found.")
    if ext["status"] != "PENDING":
        raise HTTPException(status_code=409, detail="Extension request already decided.")
    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may approve or reject extension requests.")
    if principal.email.lower() == ext["requested_by_email"].lower():
        raise HTTPException(status_code=403, detail="MAKER_CHECKER_VIOLATION: Requester cannot approve their own extension.")
    dec = payload.decision.strip().upper()
    if dec not in ("APPROVED", "REJECTED"):
        raise HTTPException(status_code=422, detail="Decision must be APPROVED or REJECTED.")
    if dec == "APPROVED" and ext["action_status"] == "VERIFIED_CLOSED":
        raise HTTPException(status_code=409, detail="Cannot approve extension on a VERIFIED_CLOSED action plan.")

    await session.execute(
        text(
            """
            UPDATE extension_requests
            SET status = :dec, decided_by_email = :email, decision_note = :note, decided_at_utc = :now
            WHERE id = :id
            """
        ),
        {"dec": dec, "email": principal.email, "note": payload.decision_note, "now": utc_now(), "id": ext_id},
    )
    if dec == "APPROVED":
        await session.execute(
            text("UPDATE action_plans SET target_date = :d WHERE id = :id"),
            {"d": ext["new_target_date"], "id": ext["action_plan_id"]},
        )
        await session.execute(
            text(
                """
                UPDATE observations
                SET extension_count = extension_count + 1,
                    due_date = (SELECT MAX(target_date) FROM action_plans WHERE observation_id = :obs_id AND status != 'VERIFIED_CLOSED')
                WHERE id = :obs_id
                """
            ),
            {"obs_id": ext["observation_id"]},
        )

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="ACT",
        action_type="APPROVE" if dec == "APPROVED" else "STATUS_CHANGE",
        record_id=ext["display_id"],
        new_value_json={"decision": dec, "new_target_date": ext["new_target_date"].isoformat()},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True, "status": dec}


# --- #3: Inline Workpaper Review Notes ---
class ReviewNoteIn(BaseModel):
    target_module: str
    target_id: str
    note_text: str


@router.get("/audits/{audit_id}/review-notes")
async def list_review_notes(
    audit_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (await session.execute(text("SELECT id FROM audits WHERE id = :aid"), {"aid": audit_id})).first()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    rows = (
        await session.execute(
            text("SELECT id, target_module, target_id, author_email, note_text, status, resolved_by_email, created_at_utc FROM workpaper_review_notes WHERE audit_id = :aid ORDER BY id DESC"),
            {"aid": audit_id},
        )
    ).mappings().all()
    return [dict(r, created_at_utc=r["created_at_utc"].isoformat()) for r in rows]


@router.post("/audits/{audit_id}/review-notes", status_code=201)
async def create_review_note(
    audit_id: int,
    payload: ReviewNoteIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (
        await session.execute(text("SELECT id, display_id, status FROM audits WHERE id = :aid"), {"aid": audit_id})
    ).mappings().first()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud["status"] == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot add review notes to a FINALIZED audit.")
    mod = payload.target_module.strip().upper()
    if mod not in {"AUD", "RSK", "IND", "CHK", "OBS", "ACT"}:
        raise HTTPException(status_code=422, detail="target_module must be one of AUD, RSK, IND, CHK, OBS, or ACT.")
    if not payload.note_text.strip():
        raise HTTPException(status_code=422, detail="note_text cannot be empty.")
    res = await session.execute(
        text(
            """
            INSERT INTO workpaper_review_notes (audit_id, target_module, target_id, author_email, note_text, status)
            VALUES (:aid, :mod, :tid, :email, :txt, 'OPEN')
            RETURNING id
            """
        ),
        {"aid": audit_id, "mod": mod, "tid": payload.target_id.strip(), "email": principal.email, "txt": payload.note_text.strip()},
    )
    note_id = res.scalar_one()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="RVN",
        action_type="CREATE",
        record_id=payload.target_id.strip(),
        audit_id_context=aud["display_id"],
        new_value_json={"note_id": note_id, "target_module": mod, "status": "OPEN"},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"id": note_id, "status": "OPEN"}


@router.patch("/review-notes/{note_id}/resolve")
async def resolve_review_note(
    note_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    cur = (
        await session.execute(
            text(
                "SELECT n.id, n.status, n.target_id, n.author_email, a.status AS audit_status "
                "FROM workpaper_review_notes n JOIN audits a ON a.id = n.audit_id "
                "WHERE n.id = :id FOR UPDATE OF n"
            ),
            {"id": note_id},
        )
    ).mappings().first()
    if not cur:
        raise HTTPException(status_code=404, detail="Review note not found.")
    if cur["audit_status"] == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot resolve review notes on a FINALIZED audit.")
    if cur["status"] == "RESOLVED":
        raise HTTPException(status_code=409, detail="Review note is already RESOLVED.")
    if principal.role not in ("Audit_Manager", "HIA_CAE"):
        raise HTTPException(status_code=403, detail="Only Audit_Manager or HIA_CAE may resolve review notes.")
    if principal.role != "HIA_CAE" and principal.email.lower() == (cur["author_email"] or "").lower():
        raise HTTPException(status_code=403, detail="MAKER_CHECKER_VIOLATION: Note author cannot self-resolve their own review note.")
    await session.execute(
        text("UPDATE workpaper_review_notes SET status = 'RESOLVED', resolved_by_email = :email WHERE id = :id"),
        {"email": principal.email, "id": note_id},
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="RVN",
        action_type="APPROVE",
        record_id=cur["target_id"],
        new_value_json={"note_id": cur["id"], "status": "RESOLVED"},
    )
    await session.commit()
    return {"ok": True, "status": "RESOLVED"}


# --- #4: Auditor Man-Days Budgeting & Timesheets ---
class TimesheetIn(BaseModel):
    work_date: date
    man_days: Decimal
    notes: str | None = None


@router.get("/audits/{audit_id}/timesheets")
async def list_timesheets(
    audit_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    aud = (await session.execute(text("SELECT id FROM audits WHERE id = :aid"), {"aid": audit_id})).first()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    rows = (
        await session.execute(
            text("SELECT id, auditor_email, work_date, man_days, notes FROM audit_timesheets WHERE audit_id = :aid ORDER BY work_date DESC"),
            {"aid": audit_id},
        )
    ).mappings().all()
    return [
        {"id": r["id"], "auditor_email": r["auditor_email"], "work_date": r["work_date"].isoformat(), "man_days": str(r["man_days"]), "notes": r["notes"]}
        for r in rows
    ]


@router.post("/audits/{audit_id}/timesheets", status_code=201)
async def add_timesheet(
    audit_id: int,
    payload: TimesheetIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if not payload.man_days.is_finite() or payload.man_days <= Decimal("0") or payload.man_days > Decimal("2"):
        raise HTTPException(status_code=422, detail="man_days must be a finite decimal between 0.01 and 2.00.")
    aud = (
        await session.execute(text("SELECT id, display_id, status FROM audits WHERE id = :aid"), {"aid": audit_id})
    ).mappings().first()
    if not aud:
        raise HTTPException(status_code=404, detail="Audit not found.")
    if aud["status"] == "FINALIZED":
        raise HTTPException(status_code=409, detail="Cannot log timesheets against a FINALIZED audit.")
    await session.execute(
        text("INSERT INTO audit_timesheets (audit_id, auditor_email, work_date, man_days, notes) VALUES (:aid, :email, :wd, :md, :notes)"),
        {"aid": audit_id, "email": principal.email, "wd": payload.work_date, "md": payload.man_days, "notes": payload.notes},
    )
    total = (
        await session.execute(
            text("UPDATE audits SET actual_man_days = (SELECT COALESCE(SUM(man_days), 0) FROM audit_timesheets WHERE audit_id = :aid) WHERE id = :aid RETURNING actual_man_days"),
            {"aid": audit_id},
        )
    ).scalar_one()
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="AUD",
        action_type="UPDATE",
        record_id=aud["display_id"],
        audit_id_context=aud["display_id"],
        new_value_json={"timesheet_man_days": str(payload.man_days), "actual_man_days": str(total)},
    )
    await session.commit()
    return {"ok": True, "actual_man_days": str(total)}


# --- #5: RBI Circular Supersession Lineage ---
@router.get("/crosswalk/{clause_id}/lineage")
async def get_clause_lineage(
    clause_id: int,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    cur = (
        await session.execute(
            text("SELECT id, display_id, framework_name, clause_number, clause_title, supersedes_clause_id, superseded_at FROM standards_library WHERE id = :id"),
            {"id": clause_id},
        )
    ).mappings().first()
    if not cur:
        raise HTTPException(status_code=404, detail="Standard clause not found.")
    superseded = None
    if cur["supersedes_clause_id"]:
        prev = (
            await session.execute(
                text("SELECT id, display_id, framework_name, clause_number, clause_title FROM standards_library WHERE id = :id"),
                {"id": cur["supersedes_clause_id"]},
            )
        ).mappings().first()
        superseded = dict(prev) if prev else None
    replaced_by = (
        await session.execute(
            text("SELECT id, display_id, framework_name, clause_number, clause_title FROM standards_library WHERE supersedes_clause_id = :id"),
            {"id": clause_id},
        )
    ).mappings().all()
    return {
        "current": {**dict(cur), "superseded_at": cur["superseded_at"].isoformat() if cur["superseded_at"] else None},
        "supersedes": superseded,
        "replaced_by": [dict(r) for r in replaced_by],
    }
