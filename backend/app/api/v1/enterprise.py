"""PRAMAAN Enterprise Intelligence Router (6 Aegis-adapted systems).

  1. AES-256-GCM Encrypted Evidence Vault (seal / verify)
  2. Pure-Python RBIA Relationship & Impact Graph (stats / subgraph / shortest path)
  3. Deterministic Audit Closure Readiness Scorecard (0-100, Decimal)
  4. Regulatory Crosswalk Delta Engine (superseded vs. new RBI clauses)
  5. Styled A4 PDF Report Layout
  6. Electronic Evidence Integrity Certificate PDF (IND-*)
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import Response
from pydantic import BaseModel, Field
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import Principal, require_audit_function
from app.core.audit_logger import write_audit_log
from app.core.database import get_db
from app.core.evidence_vault import VaultIntegrityError, open_artifact, seal_artifact
from app.core.pdf_layout import build_evidence_certificate_pdf
from app.core.rbia_graph import build_live_rbia_graph
from app.core.readiness_engine import compute_audit_readiness_scorecard
from app.models.modules import AuditIndent, StandardClause
from app.models.rbia import Audit

router = APIRouter(prefix="/enterprise", tags=["enterprise"])


class VaultSealTestIn(BaseModel):
    scope_type: str = Field(default="IND", min_length=2, max_length=16)
    record_id: str = Field(min_length=2, max_length=64)
    sample_text: str = Field(min_length=1, max_length=4000)


@router.get("/readiness/{audit_id}")
async def audit_readiness(
    audit_id: int,
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    card = await compute_audit_readiness_scorecard(session, audit_id)
    if not card:
        raise HTTPException(status_code=404, detail="Audit not found.")
    return card


@router.get("/graph/stats")
async def graph_stats(
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    g = await build_live_rbia_graph(session)
    return g.stats()


@router.get("/graph/subgraph")
async def graph_subgraph(
    center_id: str = Query(min_length=3, max_length=32),
    hops: int = Query(default=2, ge=1, le=4),
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    g = await build_live_rbia_graph(session)
    return g.k_hop_subgraph(center_id.strip().upper(), k=hops)


@router.get("/graph/path")
async def graph_shortest_path(
    source_id: str = Query(min_length=3, max_length=32),
    target_id: str = Query(min_length=3, max_length=32),
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    g = await build_live_rbia_graph(session)
    path = g.shortest_path(source_id.strip().upper(), target_id.strip().upper())
    return {"source_id": source_id.upper(), "target_id": target_id.upper(), "found": path is not None, "path": path or []}


@router.get("/crosswalk-deltas")
async def crosswalk_deltas(
    _principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    clauses = (await session.execute(select(StandardClause).order_by(StandardClause.id))).scalars().all()
    by_id = {c.id: c for c in clauses}
    deltas = []
    for c in clauses:
        sup_id = getattr(c, "superseded_by_clause_id", None) or getattr(c, "superseded_by_id", None)
        if sup_id and sup_id in by_id:
            new_c = by_id[sup_id]
            deltas.append({
                "old_clause": {
                    "display_id": c.display_id,
                    "framework": c.framework_name,
                    "clause_number": c.clause_number,
                    "title": c.clause_title,
                    "requirement_text": c.requirement_text[:300],
                },
                "new_clause": {
                    "display_id": new_c.display_id,
                    "framework": new_c.framework_name,
                    "clause_number": new_c.clause_number,
                    "title": new_c.clause_title,
                    "requirement_text": new_c.requirement_text[:300],
                },
                "status": "SUPERSEDED",
            })
    return {"total_clauses": len(clauses), "delta_count": len(deltas), "deltas": deltas}


@router.post("/vault/seal-verify")
async def vault_seal_and_verify(
    payload: VaultSealTestIn,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    """Seal an artifact with AES-256-GCM+AAD and immediately verify decrypt + SHA-256."""
    raw = payload.sample_text.encode("utf-8")
    try:
        sealed = seal_artifact(raw, scope_type=payload.scope_type, record_id=payload.record_id)
        restored = open_artifact(
            sealed["rel_path"],
            expected_scope=payload.scope_type,
            expected_record_id=payload.record_id,
            expected_sha256=sealed["sha256"],
        )
    except VaultIntegrityError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="IND",
        action_type="CREATE",
        record_id=payload.record_id[:18],
        new_value_json={"vault_algo": sealed["vault_algo"], "sha256": sealed["sha256"], "verified": restored == raw},
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return {**sealed, "verified": restored == raw}


@router.get("/evidence/{indent_id}/certificate.pdf")
async def evidence_certificate_pdf(
    indent_id: int,
    request: Request,
    principal: Principal = Depends(require_audit_function),
    session: AsyncSession = Depends(get_db),
):
    ind = (await session.execute(select(AuditIndent).where(AuditIndent.id == indent_id))).scalar_one_or_none()
    if not ind:
        raise HTTPException(status_code=404, detail="Evidence indent not found.")
    aud = (await session.execute(select(Audit).where(Audit.id == ind.audit_id))).scalar_one_or_none()
    pdf_bytes = build_evidence_certificate_pdf(
        indent_display_id=ind.display_id,
        audit_display_id=aud.display_id if aud else f"AUD-{ind.audit_id}",
        title=ind.title,
        spoc_email=ind.spoc_email,
        evidence_sha256=ind.evidence_sha256 or "",
        evidence_filename=ind.evidence_file_name or "",
        vault_status="AES-256-GCM+AAD READY" if ind.evidence_sha256 else "AWAITING UPLOAD",
    )
    await write_audit_log(
        session,
        actor_email=principal.email,
        actor_role=principal.role,
        module_name="IND",
        action_type="EXPORT",
        record_id=ind.display_id,
        ip_address=request.client.host if request.client else None,
    )
    await session.commit()
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="certificate-{ind.display_id}.pdf"'},
    )
