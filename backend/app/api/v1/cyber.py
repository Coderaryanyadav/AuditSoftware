"""Chapter V (Sections A-Z) Cybersecurity GRC Intelligence API."""
from __future__ import annotations

import csv
from decimal import Decimal
from io import StringIO

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.time_utils import utc_now
from app.models.cyber import (
    CyberAuditFinding,
    CyberCause,
    CyberChecklist,
    CyberChecklistResponse,
    CyberControl,
    CyberDomain,
    CyberRisk,
    CyberSeedRun,
    cyber_control_risks,
)

router = APIRouter(prefix="/cyber", tags=["cybersecurity"])


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def _csv_safe(value: object) -> str:
    s = "" if value is None else str(value)
    stripped = s.lstrip()
    if s and (s[0] in ("\t", "\r", "\n") or (stripped and stripped[0] in ("=", "+", "-", "@"))):
        return f"'{s}"
    return s


def _residual_from_effectiveness(inherent_score: Decimal, effectiveness: str) -> tuple[Decimal, str]:
    """Pure-Decimal residual calculation: controls NEVER eliminate risk, missing evidence never reduces risk."""
    factors = {
        "EFFECTIVE": Decimal("0.50"),
        "PARTIALLY_EFFECTIVE": Decimal("0.75"),
        "INEFFECTIVE": Decimal("1.00"),
        "NOT_EVALUATED": Decimal("1.00"),
    }
    factor = factors.get(effectiveness, Decimal("1.00"))
    res = max(Decimal("1.00"), (inherent_score * factor).quantize(Decimal("0.01")))
    if res >= Decimal("6.00"):
        rating = "H"
    elif res >= Decimal("3.00"):
        rating = "M"
    else:
        rating = "L"
    return res, rating


@router.get("/summary")
async def cyber_summary(
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    domains = (await session.execute(select(func.count(CyberDomain.id)))).scalar_one()
    causes = (await session.execute(select(func.count(CyberCause.id)))).scalar_one()
    risks = (await session.execute(select(func.count(CyberRisk.id)))).scalar_one()
    controls = (await session.execute(select(func.count(CyberControl.id)))).scalar_one()
    findings = (await session.execute(select(func.count(CyberAuditFinding.id)))).scalar_one()
    checklists = (await session.execute(select(func.count(CyberChecklist.id)))).scalar_one()
    h_risks = (await session.execute(select(func.count(CyberRisk.id)).where(CyberRisk.inherent_rating_hml == "H"))).scalar_one()
    m_risks = (await session.execute(select(func.count(CyberRisk.id)).where(CyberRisk.inherent_rating_hml == "M"))).scalar_one()
    l_risks = (await session.execute(select(func.count(CyberRisk.id)).where(CyberRisk.inherent_rating_hml == "L"))).scalar_one()
    mapped_risks = (await session.execute(select(func.count(func.distinct(cyber_control_risks.c.risk_id))))).scalar_one()
    assessed = (await session.execute(select(func.count(CyberChecklistResponse.id)).where(CyberChecklistResponse.response_status != "NOT_ASSESSED"))).scalar_one()
    evidence_gaps = (
        await session.execute(
            select(func.count(CyberChecklistResponse.id)).where(
                CyberChecklistResponse.response_status.in_(["COMPLIANT", "PARTIAL"]),
                (CyberChecklistResponse.evidence_url.is_(None)) | (CyberChecklistResponse.evidence_url == ""),
            )
        )
    ).scalar_one()
    seed_run = (await session.execute(select(CyberSeedRun).order_by(CyberSeedRun.id.desc()).limit(1))).scalar_one_or_none()
    return {
        "domains": domains,
        "causes": causes,
        "risks": risks,
        "controls": controls,
        "findings": findings,
        "checklists": checklists,
        "total_records": causes + risks + controls + findings + checklists,
        "risk_ratings_hml": {"H": h_risks, "M": m_risks, "L": l_risks},
        "mapped_risks": mapped_risks,
        "unmitigated_risks": max(0, risks - mapped_risks),
        "checklists_assessed": assessed,
        "evidence_gaps": evidence_gaps,
        "seed_version": seed_run.seed_version if seed_run else None,
        "dataset_sha256": seed_run.dataset_sha256 if seed_run else None,
    }


@router.get("/domains")
async def list_cyber_domains(
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    domains = (await session.execute(select(CyberDomain).order_by(CyberDomain.code))).scalars().all()
    cause_cnt = dict((await session.execute(select(CyberCause.domain_id, func.count()).group_by(CyberCause.domain_id))).all())
    risk_cnt = dict((await session.execute(select(CyberRisk.domain_id, func.count()).group_by(CyberRisk.domain_id))).all())
    high_cnt = dict((await session.execute(select(CyberRisk.domain_id, func.count()).where(CyberRisk.inherent_rating_hml == "H").group_by(CyberRisk.domain_id))).all())
    ctl_cnt = dict((await session.execute(select(CyberControl.domain_id, func.count()).group_by(CyberControl.domain_id))).all())
    fnd_cnt = dict((await session.execute(select(CyberAuditFinding.domain_id, func.count()).group_by(CyberAuditFinding.domain_id))).all())
    chk_cnt = dict((await session.execute(select(CyberChecklist.domain_id, func.count()).group_by(CyberChecklist.domain_id))).all())
    done_cnt = dict(
        (
            await session.execute(
                select(CyberChecklist.domain_id, func.count())
                .join(CyberChecklistResponse, CyberChecklistResponse.checklist_id == CyberChecklist.id)
                .where(CyberChecklistResponse.response_status != "NOT_ASSESSED")
                .group_by(CyberChecklist.domain_id)
            )
        ).all()
    )
    return [
        {
            "id": d.id,
            "code": d.code,
            "title": d.title,
            "section_ref": d.section_ref,
            "description": d.description,
            "regulatory_status": d.regulatory_status,
            "causes": cause_cnt.get(d.id, 0),
            "risks": risk_cnt.get(d.id, 0),
            "high_risks": high_cnt.get(d.id, 0),
            "controls": ctl_cnt.get(d.id, 0),
            "findings": fnd_cnt.get(d.id, 0),
            "checklists": chk_cnt.get(d.id, 0),
            "checklists_assessed": done_cnt.get(d.id, 0),
        }
        for d in domains
    ]


@router.get("/domains/{code}")
async def get_domain_records(
    code: str,
    tab: str = Query(default="risks", pattern="^(causes|risks|controls|findings|checklists)$"),
    q: str | None = Query(default=None, max_length=120),
    rating: str | None = Query(default=None, pattern="^[HML]$"),
    nature: str | None = Query(default=None, pattern="^(PREVENTIVE|DETECTIVE|CORRECTIVE)$"),
    limit: int = Query(default=50, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    dom = (await session.execute(select(CyberDomain).where(CyberDomain.code == code.strip().upper()))).scalar_one_or_none()
    if not dom:
        raise HTTPException(status_code=404, detail="Cybersecurity domain not found.")

    search_pat = f"%{_escape_like(q.strip())}%" if q and q.strip() else None
    items: list[dict] = []

    if tab == "causes":
        stmt = select(CyberCause).where(CyberCause.domain_id == dom.id)
        if search_pat:
            stmt = stmt.where(CyberCause.title.ilike(search_pat, escape="\\") | CyberCause.code.ilike(search_pat, escape="\\"))
        rows = (await session.execute(stmt.order_by(CyberCause.code).offset(offset).limit(limit))).scalars().all()
        items = [
            {
                "id": r.id,
                "code": r.code,
                "title": r.title,
                "category": r.root_cause_category,
                "description": r.description,
                "technical_explanation": r.technical_explanation,
                "operational_explanation": r.operational_explanation,
                "asset_types": r.applicable_asset_types,
            }
            for r in rows
        ]
    elif tab == "risks":
        stmt = select(CyberRisk).where(CyberRisk.domain_id == dom.id)
        if rating:
            stmt = stmt.where(CyberRisk.inherent_rating_hml == rating)
        if search_pat:
            stmt = stmt.where(CyberRisk.title.ilike(search_pat, escape="\\") | CyberRisk.code.ilike(search_pat, escape="\\"))
        rows = (await session.execute(stmt.order_by(CyberRisk.code).offset(offset).limit(limit))).scalars().all()
        items = [
            {
                "id": r.id,
                "code": r.code,
                "title": r.title,
                "threat_actor": r.threat_actor,
                "affected_assets": r.affected_assets,
                "likelihood": r.likelihood,
                "impact_severity": r.impact_severity,
                "inherent_score": str(r.inherent_score),
                "matrix_cell": r.matrix_cell,
                "inherent_rating_hml": r.inherent_rating_hml,
                "residual_score": str(r.residual_score) if r.residual_score is not None else None,
                "residual_rating_hml": r.residual_rating_hml,
            }
            for r in rows
        ]
    elif tab == "controls":
        stmt = select(CyberControl).where(CyberControl.domain_id == dom.id)
        if nature:
            stmt = stmt.where(CyberControl.control_nature == nature)
        if search_pat:
            stmt = stmt.where(CyberControl.title.ilike(search_pat, escape="\\") | CyberControl.code.ilike(search_pat, escape="\\"))
        rows = (await session.execute(stmt.order_by(CyberControl.code).offset(offset).limit(limit))).scalars().all()
        items = [
            {
                "id": r.id,
                "code": r.code,
                "title": r.title,
                "nature": r.control_nature,
                "category": r.control_category,
                "responsible_role": r.responsible_role,
                "frequency": r.implementation_frequency,
                "required_evidence": r.required_evidence,
                "testing_methodology": r.testing_methodology,
                "standards_map": r.standards_map_json,
                "mapping_type": r.mapping_type,
            }
            for r in rows
        ]
    elif tab == "findings":
        stmt = select(CyberAuditFinding).where(CyberAuditFinding.domain_id == dom.id)
        if rating:
            stmt = stmt.where(CyberAuditFinding.severity_hml == rating)
        if search_pat:
            stmt = stmt.where(CyberAuditFinding.title.ilike(search_pat, escape="\\") | CyberAuditFinding.code.ilike(search_pat, escape="\\"))
        rows = (await session.execute(stmt.order_by(CyberAuditFinding.code).offset(offset).limit(limit))).scalars().all()
        items = [
            {
                "id": r.id,
                "code": r.code,
                "title": r.title,
                "severity_hml": r.severity_hml,
                "detection_method": r.detection_method,
                "expected_condition": r.expected_condition,
                "observed_condition_placeholder": r.observed_condition_placeholder,
                "audit_recommendation": r.audit_recommendation,
            }
            for r in rows
        ]
    else:
        stmt = select(CyberChecklist).where(CyberChecklist.domain_id == dom.id)
        if search_pat:
            stmt = stmt.where(CyberChecklist.question.ilike(search_pat, escape="\\") | CyberChecklist.code.ilike(search_pat, escape="\\"))
        rows = (await session.execute(stmt.order_by(CyberChecklist.code).offset(offset).limit(limit))).scalars().all()
        chk_ids = [r.id for r in rows]
        resps = (
            {
                resp.checklist_id: resp
                for resp in (
                    await session.execute(
                        select(CyberChecklistResponse).where(
                            CyberChecklistResponse.checklist_id.in_(chk_ids),
                            CyberChecklistResponse.assessment_scope == "BANK_WIDE",
                        )
                    )
                ).scalars().all()
            }
            if chk_ids
            else {}
        )
        items = [
            {
                "id": r.id,
                "code": r.code,
                "question": r.question,
                "verification_procedure": r.verification_procedure,
                "evidence_to_collect": r.evidence_to_collect,
                "acceptance_criteria": r.acceptance_criteria,
                "frequency": r.applicable_frequency,
                "mandatory_flag": r.mandatory_flag,
                "response_status": resps[r.id].response_status if r.id in resps else "NOT_ASSESSED",
                "effectiveness": resps[r.id].effectiveness if r.id in resps else "NOT_EVALUATED",
                "evidence_url": resps[r.id].evidence_url if r.id in resps else None,
            }
            for r in rows
        ]

    return {
        "domain": {
            "code": dom.code,
            "title": dom.title,
            "section_ref": dom.section_ref,
            "description": dom.description,
            "regulatory_status": dom.regulatory_status,
        },
        "tab": tab,
        "count": len(items),
        "items": items,
    }


class ChecklistRespondIn(BaseModel):
    assessment_scope: str = Field(default="BANK_WIDE", min_length=2, max_length=80)
    response_status: str = Field(pattern="^(COMPLIANT|PARTIAL|NON_COMPLIANT|NA)$")
    effectiveness: str = Field(pattern="^(EFFECTIVE|PARTIALLY_EFFECTIVE|INEFFECTIVE|NOT_EVALUATED)$")
    evidence_url: str | None = Field(default=None, max_length=500)
    notes: str | None = Field(default=None, max_length=2000)


@router.post("/checklists/{checklist_id}/respond")
async def respond_cyber_checklist(
    checklist_id: int,
    payload: ChecklistRespondIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    chk = (await session.execute(select(CyberChecklist).where(CyberChecklist.id == checklist_id))).scalar_one_or_none()
    if not chk:
        raise HTTPException(status_code=404, detail="Checklist question not found.")

    clean_ev = (payload.evidence_url or "").strip() or None
    if payload.response_status == "COMPLIANT" and not clean_ev:
        raise HTTPException(status_code=422, detail="COMPLIANT status requires a verified evidence_url.")
    if payload.effectiveness == "EFFECTIVE" and not clean_ev:
        raise HTTPException(status_code=422, detail="Missing evidence cannot be marked EFFECTIVE.")

    await session.execute(
        pg_insert(CyberChecklistResponse)
        .values(
            checklist_id=chk.id,
            assessment_scope=payload.assessment_scope.strip(),
            response_status=payload.response_status,
            effectiveness=payload.effectiveness,
            evidence_url=clean_ev,
            notes=payload.notes,
            assessed_by_email=principal.email,
            updated_at_utc=utc_now(),
        )
        .on_conflict_do_update(
            constraint="uq_cyber_resp_chk_scope",
            set_={
                "response_status": payload.response_status,
                "effectiveness": payload.effectiveness,
                "evidence_url": clean_ev,
                "notes": payload.notes,
                "assessed_by_email": principal.email,
                "updated_at_utc": utc_now(),
            },
        )
    )

    risk = (await session.execute(select(CyberRisk).where(CyberRisk.id == chk.risk_id).with_for_update())).scalar_one_or_none()
    if risk:
        res_score, res_hml = _residual_from_effectiveness(Decimal(str(risk.inherent_score)), payload.effectiveness)
        risk.residual_score = res_score
        risk.residual_rating_hml = res_hml

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="CHK",
        action_type="UPDATE",
        record_id=chk.code,
        new_value_json={"status": payload.response_status, "effectiveness": payload.effectiveness, "has_evidence": bool(clean_ev)},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {
        "ok": True,
        "checklist_code": chk.code,
        "residual_score": str(risk.residual_score) if risk and risk.residual_score is not None else None,
        "residual_rating_hml": risk.residual_rating_hml if risk else None,
    }


@router.get("/export.csv")
async def export_cyber_csv(
    request: Request,
    domain: str | None = Query(default=None, pattern="^[A-Z]$"),
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    stmt = select(CyberDomain.code, CyberRisk.code, CyberRisk.title, CyberRisk.inherent_score, CyberRisk.inherent_rating_hml, CyberRisk.matrix_cell, CyberRisk.residual_score, CyberRisk.residual_rating_hml, CyberRisk.threat_actor).join(CyberRisk, CyberRisk.domain_id == CyberDomain.id)
    if domain:
        stmt = stmt.where(CyberDomain.code == domain)
    rows = (await session.execute(stmt.order_by(CyberDomain.code, CyberRisk.code))).all()

    buf = StringIO()
    writer = csv.writer(buf)
    writer.writerow(["domain", "risk_code", "risk_title", "inherent_score", "inherent_hml", "matrix_cell", "residual_score", "residual_hml", "threat_actor"])
    for r in rows:
        writer.writerow([_csv_safe(v) for v in r])

    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="RSK",
        action_type="EXPORT",
        record_id=f"CYBER_CSV_{domain or 'ALL'}",
        new_value_json={"row_count": len(rows)},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="pramaan_cyber_chapter_v_{domain or "all"}.csv"'},
    )
