from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal
from io import BytesIO
from textwrap import wrap

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.ids import generate_display_id
from app.core.policy import policy_row
from app.core.time_utils import ist_today, utc_now
from app.models.foundation import User
from app.models.modules import ObservationRca
from app.models.rbia import (
    ActionPlan,
    AnnualAuditPlan,
    Audit,
    AuditEntity,
    DashboardLayout,
    EntityRiskAssessment,
    Observation,
    RbiaMethodology,
)

router = APIRouter(prefix="/governance", tags=["governance"])


class LayoutWidgetItem(BaseModel):
    i: str = Field(min_length=1, max_length=64)
    x: int = Field(ge=0, le=24)
    y: int = Field(ge=0, le=200)
    w: int = Field(ge=1, le=24)
    h: int = Field(ge=1, le=50)


class LayoutSaveIn(BaseModel):
    layout_json: list[LayoutWidgetItem] = Field(max_length=50)


_VALID_TABS = frozenset({"D1", "D2", "D3", "D4", "D5"})


def _valid_tab(tab: str) -> str:
    key = tab.strip().upper()
    if key not in _VALID_TABS:
        raise HTTPException(status_code=400, detail="Tab must be one of D1, D2, D3, D4, D5.")
    return key


@router.get("/metrics/{tab}")
async def governance_metrics(
    tab: str,
    financial_year: str | None = None,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    key = _valid_tab(tab)
    fy = financial_year.strip() if financial_year and financial_year.strip() else None
    pol = await policy_row(session)
    ext_threshold = int(pol.get("extension_abuse_threshold") or 2)
    watch_months = int(pol.get("ceiling_watch_months") or 30)
    raw_buckets = pol.get("overdue_buckets_days") or [30, 60]
    b1 = int(raw_buckets[0]) if len(raw_buckets) >= 1 else 30
    b2 = int(raw_buckets[1]) if len(raw_buckets) >= 2 else 60
    bucket_1 = f"0-{b1} Days"
    bucket_2 = f"{b1 + 1}-{b2} Days"
    bucket_3 = f">{b2} Days"

    if key == "D1":
        obs_stmt = select(Observation)
        if fy:
            fy_plan_ids = select(AnnualAuditPlan.id).where(AnnualAuditPlan.financial_year == fy)
            fy_audit_ids = select(Audit.id).where(Audit.plan_id.in_(fy_plan_ids))
            obs_stmt = obs_stmt.where(Observation.audit_id.in_(fy_audit_ids))
        obs_rows = (await session.execute(obs_stmt)).scalars().all()
        open_obs = [o for o in obs_rows if o.status != "VERIFIED_CLOSED"]
        today = ist_today()
        by_owner: dict[str, dict[str, int]] = {}
        aging = {
            "Not Due": {"H": 0, "M": 0, "L": 0},
            bucket_1: {"H": 0, "M": 0, "L": 0},
            bucket_2: {"H": 0, "M": 0, "L": 0},
            bucket_3: {"H": 0, "M": 0, "L": 0},
        }
        for o in open_obs:
            owner_bucket = by_owner.setdefault(o.observation_owner_email, {"H": 0, "M": 0, "L": 0, "total": 0})
            if o.severity in ("H", "M", "L"):
                owner_bucket[o.severity] += 1
                owner_bucket["total"] += 1
            if not o.due_date or o.due_date >= today:
                b = "Not Due"
            else:
                delta = (today - o.due_date).days
                b = bucket_1 if delta <= b1 else (bucket_2 if delta <= b2 else bucket_3)
            if o.severity in ("H", "M", "L"):
                aging[b][o.severity] += 1
        return {
            "tab": "D1",
            "financial_year": fy,
            "open_obs_total": len(open_obs),
            "by_department_head": [{"owner": k, **v} for k, v in by_owner.items()],
            "overdue_aging": [{"bucket": k, **v} for k, v in aging.items()],
            "high_count": sum(1 for o in open_obs if o.severity == "H"),
            "medium_count": sum(1 for o in open_obs if o.severity == "M"),
            "low_count": sum(1 for o in open_obs if o.severity == "L"),
        }

    if key == "D2":
        plan_stmt = select(AnnualAuditPlan)
        if fy:
            plan_stmt = plan_stmt.where(AnnualAuditPlan.financial_year == fy)
        plans = (await session.execute(plan_stmt)).scalars().all()
        aud_stmt = select(Audit)
        if fy:
            aud_stmt = aud_stmt.where(Audit.plan_id.in_(select(AnnualAuditPlan.id).where(AnnualAuditPlan.financial_year == fy)))
        audits = (await session.execute(aud_stmt)).scalars().all()
        entities = (await session.execute(select(AuditEntity))).scalars().all()
        today = ist_today()
        ceiling_watch = sum(
            1
            for e in entities
            if e.last_closed_audit_date is None or ((today - e.last_closed_audit_date).days / 30.4375) >= watch_months
        )
        q_summary = []
        for q in ("Q1", "Q2", "Q3", "Q4"):
            planned = sum(1 for p in plans if p.planned_quarter == q)
            actual = sum(1 for p in plans if p.planned_quarter == q and p.status == "COMPLETED")
            q_summary.append({"quarter": q, "planned": planned, "actual": actual})
        return {
            "tab": "D2",
            "financial_year": fy,
            "plan_vs_actual": q_summary,
            "mandatory_100_pct_count": sum(1 for p in plans if p.mandatory_100_pct_testing),
            "surprise_checks": sum(1 for p in plans if p.is_surprise_check),
            "outsourced_bc_entities": sum(1 for e in entities if e.is_outsourced),
            "total_audits": len(audits),
            "ceiling_36m_watchlist": ceiling_watch,
        }

    if key == "D3":
        era_stmt = select(EntityRiskAssessment)
        if fy:
            era_stmt = era_stmt.where(EntityRiskAssessment.financial_year == fy)
        era_rows = (await session.execute(era_stmt.order_by(EntityRiskAssessment.id.desc()))).scalars().all()
        latest_by_entity: dict[int, EntityRiskAssessment] = {}
        for era in era_rows:
            if era.entity_id not in latest_by_entity:
                latest_by_entity[era.entity_id] = era
        aud_stmt = select(Audit).where(Audit.status == "FINALIZED")
        if fy:
            aud_stmt = aud_stmt.where(Audit.plan_id.in_(select(AnnualAuditPlan.id).where(AnnualAuditPlan.financial_year == fy)))
        audits = (await session.execute(aud_stmt)).scalars().all()
        cells = {c: 0 for c in ("A", "B", "C", "D", "E", "F", "G", "H", "I")}
        for era in latest_by_entity.values():
            effective_cell = "C" if era.escalated_to_cell_c else era.matrix_cell
            if effective_cell in cells:
                cells[effective_cell] += 1
        escalated_count = sum(1 for era in latest_by_entity.values() if era.escalated_to_cell_c)
        scores = [Decimal(str(a.control_health_score)) for a in audits if a.control_health_score is not None]
        avg_score = (
            (sum(scores, Decimal("0.00")) / Decimal(len(scores))).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
            if scores
            else Decimal("0.00")
        )
        return {
            "tab": "D3",
            "financial_year": fy,
            "matrix_counts": cells,
            "escalated_to_cell_c_count": escalated_count,
            "closed_audits_hml": {
                "H": sum(1 for a in audits if a.report_rating == "H"),
                "M": sum(1 for a in audits if a.report_rating == "M"),
                "L": sum(1 for a in audits if a.report_rating == "L"),
            },
            "avg_control_health_score": str(avg_score),
        }

    if key == "D4":
        obs_stmt = select(Observation)
        rca_stmt = select(ObservationRca)
        if fy:
            fy_audit_ids = select(Audit.id).where(
                Audit.plan_id.in_(select(AnnualAuditPlan.id).where(AnnualAuditPlan.financial_year == fy))
            )
            obs_stmt = obs_stmt.where(Observation.audit_id.in_(fy_audit_ids))
            rca_stmt = rca_stmt.where(ObservationRca.observation_id.in_(select(Observation.id).where(Observation.audit_id.in_(fy_audit_ids))))
        rcas = (await session.execute(rca_stmt)).scalars().all()
        obs_rows = (await session.execute(obs_stmt)).scalars().all()
        cats = {c: 0 for c in ("SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE")}
        for r in rcas:
            if r.category in cats:
                cats[r.category] += 1
        return {
            "tab": "D4",
            "financial_year": fy,
            "rca_pareto": [{"category": k, "count": v} for k, v in cats.items()],
            "repeat_findings": sum(1 for o in obs_rows if o.is_repeat_finding),
            "extension_abuse_2x": sum(1 for o in obs_rows if o.extension_count >= ext_threshold),
            "promoted_causes": sum(1 for r in rcas if r.promoted_cause_display_id is not None),
        }

    if key == "D5":
        actions = (await session.execute(select(ActionPlan))).scalars().all()
        closed_acts = sum(1 for a in actions if a.status == "VERIFIED_CLOSED")
        closure_pct = (
            ((Decimal(closed_acts) / Decimal(len(actions))) * Decimal("100.00")).quantize(
                Decimal("0.01"), rounding=ROUND_HALF_UP
            )
            if actions
            else Decimal("0.00")
        )
        users = (
            await session.execute(
                select(User).where(
                    User.is_audit_function.is_(True),
                    User.is_active.is_(True),
                    User.role != "ACB_Board_ReadOnly",
                )
            )
        ).scalars().all()
        today = ist_today()
        tenure_ok = sum(
            1 for u in users if u.audit_tenure_start_date and (today - u.audit_tenure_start_date).days >= 3 * 365
        )
        mths = (await session.execute(select(RbiaMethodology).order_by(RbiaMethodology.id.desc()))).scalars().all()
        locked_mth = next((m for m in mths if m.status == "ACB_APPROVED_LOCKED"), None)
        return {
            "tab": "D5",
            "map_closure_pct": str(closure_pct),
            "total_action_plans": len(actions),
            "audit_staff_count": len(users),
            "tenure_3yr_compliant": tenure_ok,
            "acb_methodology_locked": bool(locked_mth),
            "locked_methodology_id": locked_mth.display_id if locked_mth else None,
        }

    raise HTTPException(status_code=400, detail="Tab must be one of D1, D2, D3, D4, D5.")


@router.get("/layout/{tab}")
async def get_layout(
    tab: str,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    key = _valid_tab(tab)
    personal = (
        await session.execute(
            select(DashboardLayout)
            .where(DashboardLayout.tab_key == key, DashboardLayout.user_email == principal.email)
            .order_by(DashboardLayout.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    if personal:
        return {"source": "PERSONAL", "layout_json": personal.layout_json}
    official = (
        await session.execute(
            select(DashboardLayout)
            .where(DashboardLayout.tab_key == key, DashboardLayout.is_official_default.is_(True))
            .order_by(DashboardLayout.id.desc())
            .limit(1)
        )
    ).scalar_one_or_none()
    return {"source": "OFFICIAL" if official else "DEFAULT", "layout_json": official.layout_json if official else []}


@router.put("/layout/{tab}")
async def save_personal_layout(
    tab: str,
    payload: LayoutSaveIn,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    key = _valid_tab(tab)
    layout_data = [item.model_dump() for item in payload.layout_json]
    existing = (
        await session.execute(
            select(DashboardLayout)
            .where(DashboardLayout.tab_key == key, DashboardLayout.user_email == principal.email)
            .with_for_update()
        )
    ).scalar_one_or_none()
    if existing:
        existing.layout_json = layout_data
        existing.updated_at_utc = utc_now()
    else:
        did = await generate_display_id(session, "DSH", year=utc_now().year)
        session.add(
            DashboardLayout(
                display_id=did,
                user_email=principal.email,
                tab_key=key,
                is_official_default=False,
                layout_json=layout_data,
            )
        )
    await session.commit()
    return {"ok": True}


@router.delete("/layout/{tab}")
async def reset_layout(
    tab: str,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    key = _valid_tab(tab)
    rows = (
        await session.execute(
            select(DashboardLayout).where(DashboardLayout.tab_key == key, DashboardLayout.user_email == principal.email)
        )
    ).scalars().all()
    for r in rows:
        await session.delete(r)
    await session.commit()
    return {"ok": True}


@router.post("/layout/{tab}/lock-official")
async def lock_official_layout(
    tab: str,
    payload: LayoutSaveIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    if principal.role != "HIA_CAE":
        raise HTTPException(status_code=403, detail="Only HIA_CAE may lock the Official ACB Default Layout.")
    key = _valid_tab(tab)
    layout_data = [item.model_dump() for item in payload.layout_json]
    existing = (
        await session.execute(
            select(DashboardLayout)
            .where(DashboardLayout.tab_key == key, DashboardLayout.is_official_default.is_(True))
            .with_for_update()
        )
    ).scalar_one_or_none()
    old_layout = existing.layout_json if existing else None
    if existing:
        existing.layout_json = layout_data
        existing.updated_at_utc = utc_now()
    else:
        did = await generate_display_id(session, "DSH", year=utc_now().year)
        session.add(
            DashboardLayout(
                display_id=did,
                user_email=None,
                tab_key=key,
                is_official_default=True,
                layout_json=layout_data,
            )
        )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="DSH",
        action_type="LOCK",
        record_id=key,
        old_value_json={"layout_json": old_layout} if old_layout is not None else None,
        new_value_json={"layout_json": layout_data},
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return {"ok": True}


def _format_metric_value(val: object) -> str:
    if isinstance(val, dict):
        return ", ".join(f"{k}: {v}" for k, v in val.items())
    if isinstance(val, list):
        if not val:
            return "None"
        return "; ".join(_format_metric_value(item) for item in val[:8])
    return str(val)


async def _enforce_export_rate_limit(session: AsyncSession, actor_email: str) -> None:
    from datetime import timedelta

    from sqlalchemy import func

    from app.models.foundation import AuditLog

    recent = (
        await session.execute(
            select(func.count(AuditLog.id)).where(
                AuditLog.actor_email == actor_email,
                AuditLog.action_type == "EXPORT",
                AuditLog.timestamp_utc >= utc_now() - timedelta(minutes=5),
            )
        )
    ).scalar_one()
    if recent >= 15:
        raise HTTPException(status_code=429, detail="Export rate limit exceeded (max 15 exports per 5 minutes).")


@router.get("/export/pptx")
async def export_acb_pack_pptx(
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    from pptx import Presentation

    await _enforce_export_rate_limit(session, principal.email)
    prs = Presentation()
    for tab in ("D1", "D2", "D3", "D4", "D5"):
        data = await governance_metrics(tab, None, principal, session)
        slide = prs.slides.add_slide(prs.slide_layouts[1])
        slide.shapes.title.text = f"ACB Governance Pack — {tab}"
        tf = slide.placeholders[1].text_frame
        tf.text = f"Live PostgreSQL Metrics ({tab})"
        for k, v in data.items():
            if k == "tab":
                continue
            p = tf.add_paragraph()
            p.text = f"{k.replace('_', ' ').title()}: {_format_metric_value(v)}"
    buf = BytesIO()
    prs.save(buf)
    buf.seek(0)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="DSH",
        action_type="EXPORT",
        record_id="ACB_5_SLIDE_PPTX",
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
        headers={"Content-Disposition": 'attachment; filename="ACB_Governance_5_Slide_Pack.pptx"'},
    )


@router.get("/export/pdf")
async def export_acb_pack_pdf(
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.pdfgen import canvas

    await _enforce_export_rate_limit(session, principal.email)

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=landscape(A4))
    for tab in ("D1", "D2", "D3", "D4", "D5"):
        data = await governance_metrics(tab, None, principal, session)
        c.setFont("Helvetica-Bold", 16)
        c.drawString(40, 540, f"ACB Governance Pack — {tab}")
        y = 500
        c.setFont("Helvetica", 11)
        for k, v in data.items():
            if k == "tab":
                continue
            for line in wrap(f"{k}: {v}", 120):
                if y < 60:
                    c.showPage()
                    c.setFont("Helvetica", 11)
                    y = 540
                c.drawString(40, y, line)
                y -= 20
        c.showPage()
    c.save()
    buf.seek(0)
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="DSH",
        action_type="EXPORT",
        record_id="ACB_5_SLIDE_PDF",
        ip_address=request.client.host if request.client else None,
        user_agent=request.headers.get("user-agent"),
    )
    await session.commit()
    return StreamingResponse(
        buf,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="ACB_Governance_5_Slide_Pack.pdf"'},
    )
