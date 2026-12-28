"""PostgreSQL Hybrid RBIA RAG Engine (tsvector FTS + TF-IDF Cosine + RRF).

Adapted from AegisLawyer's ai/rag.py using PostgreSQL 16 instead of SQLite.
Indexes RBI PDFs, all 6,500+ Library records, Entities, Audits, Observations,
Action Plans, RCAs, Standards, Methodologies, and Policy Config.
"""
from __future__ import annotations

import logging
import math
import os
import re
from collections import Counter
from pathlib import Path
from typing import Any

from sqlalchemy import delete, or_, select, text
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.ai_rag import AiDocChunk
from app.models.modules import ObservationRca, StandardClause
from app.models.rbia import ActionPlan, Audit, AuditEntity, Observation, RbiaMethodology

logger = logging.getLogger(__name__)

CHUNK_SIZE = 900
CHUNK_OVERLAP = 150
RRF_K = 60

_STOPWORDS = frozenset({
    "and", "the", "are", "for", "with", "that", "this", "from", "what", "which",
    "when", "where", "who", "how", "why", "into", "have", "has", "had", "was",
    "were", "will", "can", "could", "should", "would", "about", "there", "their",
    "is", "in", "on", "of", "to", "at", "by", "or", "as", "be", "me", "my", "tell",
    "show", "give", "all", "any", "does", "do", "happening", "explain", "describe",
    "details", "detail", "please", "brief", "going", "want", "know", "need", "like",
    "something", "everything", "anything", "status", "check", "find", "get", "help",
    "summarize", "summary", "info", "information", "currently", "right", "now", "audit",
    "search", "lookup", "list", "view", "display", "pull", "fetch", "regarding", "required",
})


def _chunk_text(raw: str, size: int = CHUNK_SIZE, overlap: int = CHUNK_OVERLAP) -> list[str]:
    clean = re.sub(r"\s+", " ", raw or "").strip()
    if not clean:
        return []
    if len(clean) <= size:
        return [clean]
    out: list[str] = []
    start = 0
    n = len(clean)
    while start < n:
        end = min(n, start + size)
        part = clean[start:end].strip()
        if part:
            out.append(part)
        if end >= n:
            break
        start = max(start + 1, end - overlap)
    return out


def _tokenize(raw: str) -> list[str]:
    return [t for t in re.findall(r"[a-z0-9]{2,}", (raw or "").lower()) if t not in _STOPWORDS]


async def index_entire_project(session: AsyncSession) -> dict[str, int]:
    """Idempotently index RBI PDFs + live PRAMAAN DB records into ai_doc_chunks."""
    stats = {"rbi_pdf_chunks": 0, "library_chunks": 0, "audit_chunks": 0, "governance_chunks": 0}

    # Clear & rebuild cleanly in one transaction so stale deleted records never linger
    await session.execute(delete(AiDocChunk))

    # 1. Index RBI PDFs if present (supports both RBI/ and AuditSoftwareManual/0 - RBI/)
    rbi_dir_env = os.getenv("RBI_DOCS_DIR")
    root = Path(__file__).resolve().parents[3]
    candidates = (
        [Path(rbi_dir_env)]
        if rbi_dir_env
        else [
            Path("/app/RBI"),
            Path("/app/AuditSoftwareManual/0 - RBI"),
            root / "RBI",
            root / "AuditSoftwareManual" / "0 - RBI",
        ]
    )
    rbi_dir = next((p for p in candidates if p.exists() and p.is_dir() and any(p.rglob("*.pdf"))), None)
    if rbi_dir:
        from pypdf import PdfReader

        for pdf_path in sorted(rbi_dir.rglob("*.pdf")):
            try:
                reader = PdfReader(str(pdf_path))
                for p_idx, page in enumerate(reader.pages, start=1):
                    txt = (page.extract_text() or "").strip()
                    if len(txt) < 30:
                        continue
                    stats["rbi_pdf_chunks"] += await _insert_chunks_fast(
                        session,
                        source_type="RBI_PDF",
                        source_ref=f"{pdf_path.name}#p{p_idx}",
                        title=f"{pdf_path.stem} (Page {p_idx})",
                        content=txt[:4000],
                    )
            except Exception as exc:
                logger.warning("Skipping unreadable RBI PDF %s: %s", pdf_path.name, exc)
                continue

    # 2. Index Entities, Methodologies, Standards, Policy
    for e in (await session.execute(select(AuditEntity))).scalars().all():
        txt = (
            f"Entity {e.display_id}: {e.entity_name} ({e.entity_type}). "
            f"Activity: {e.business_activity}. Head: {e.department_head_email}. "
            f"Flags: fraud_prone={e.is_fraud_prone}, aml_cft={e.is_aml_cft}, critical_it={e.is_critical_it}, "
            f"outsourced={e.is_outsourced}. Last closed audit: {e.last_closed_audit_date or 'UNAUDITED'}."
        )
        stats["governance_chunks"] += await _insert_chunks_fast(session, source_type="ENTITY", source_ref=e.display_id, title=e.entity_name, content=txt)

    for m in (await session.execute(select(RbiaMethodology))).scalars().all():
        txt = f"Methodology {m.display_id}: {m.name} v{m.version} status={m.status} ref={m.acb_reference_number or 'N/A'}."
        stats["governance_chunks"] += await _insert_chunks_fast(session, source_type="METHODOLOGY", source_ref=m.display_id, title=m.name, content=txt)

    for st in (await session.execute(select(StandardClause))).scalars().all():
        txt = f"Standard {st.display_id} ({st.framework_name} {st.clause_number}): {st.clause_title}. {st.requirement_text}"
        stats["governance_chunks"] += await _insert_chunks_fast(session, source_type="STANDARD", source_ref=st.display_id, title=f"{st.framework_name} {st.clause_number}", content=txt)

    pol_row = (await session.execute(text("SELECT * FROM bank_policy_config ORDER BY version DESC LIMIT 1"))).mappings().first()
    if pol_row:
        ptxt = (
            f"Bank Policy v{pol_row['version']}: {pol_row['bank_name']} (domain {pol_row['primary_domain']}). "
            f"Cutoffs: low_max={pol_row['low_max']}, medium_max={pol_row['medium_max']}, high_max={pol_row['high_max']}. "
            f"Cycles: high={pol_row['freq_eh_vh_h_months']}m, med={pol_row['freq_medium_months']}m, low={pol_row['freq_low_months']}m. "
            f"Ceiling={pol_row['regulatory_ceiling_months']}m. OTP TTL={pol_row['otp_ttl_minutes']}m, session={pol_row['session_timeout_minutes']}m."
        )
        stats["governance_chunks"] += await _insert_chunks_fast(session, source_type="POLICY", source_ref=f"POLICY-v{pol_row['version']}", title=f"{pol_row['bank_name']} Policy Config", content=ptxt)

    # 3. Index Audits, Observations, Action Plans, RCAs
    for a in (await session.execute(select(Audit))).scalars().all():
        txt = (
            f"Audit {a.display_id}: {a.audit_title}. Status={a.status}. "
            f"Score={a.control_health_score or 'PENDING'}, Rating={a.report_rating or 'DRAFT'}. SPOC={a.audit_spoc_email}."
        )
        stats["audit_chunks"] += await _insert_chunks_fast(session, source_type="AUDIT", source_ref=a.display_id, title=a.audit_title, content=txt, audit_id=a.id)

    for o in (await session.execute(select(Observation))).scalars().all():
        txt = (
            f"Observation {o.display_id} [Severity {o.severity}]: {o.title}. Status={o.status}. "
            f"Owner={o.observation_owner_email}. Condition: {o.criteria_condition}. Recommendation: {o.recommendation}"
        )
        stats["audit_chunks"] += await _insert_chunks_fast(session, source_type="OBSERVATION", source_ref=o.display_id, title=o.title, content=txt, audit_id=o.audit_id)

    for act in (await session.execute(select(ActionPlan))).scalars().all():
        txt = (
            f"Action Plan {act.display_id}: {act.action_description}. Status={act.status}. "
            f"Owner={act.action_owner_email}, Dept={act.department}, Target={act.target_date}."
        )
        stats["audit_chunks"] += await _insert_chunks_fast(session, source_type="ACTION_PLAN", source_ref=act.display_id, title=act.action_description[:120], content=txt)

    for rca in (await session.execute(select(ObservationRca))).scalars().all():
        txt = f"RCA {rca.display_id} ({rca.category}): {rca.why_summary}. Promoted={rca.promoted_cause_display_id or 'None'}."
        stats["audit_chunks"] += await _insert_chunks_fast(session, source_type="RCA", source_ref=rca.display_id, title=f"RCA {rca.category}", content=txt)

    # 4. Bulk-index Library (CAU, RSK, CTR, IND, CHK) via fast SQL INSERT ... SELECT
    stats["library_chunks"] += await _bulk_index_library(session)

    await session.commit()
    stats["total_chunks"] = sum(stats.values())
    return stats


async def _insert_chunks_fast(
    session: AsyncSession,
    *,
    source_type: str,
    source_ref: str,
    title: str,
    content: str,
    audit_id: int | None = None,
) -> int:
    chunks = _chunk_text(content)
    for idx, ch in enumerate(chunks):
        await session.execute(
            text(
                "INSERT INTO ai_doc_chunks (source_type, source_ref, audit_id, title, chunk_index, content, search_vec) "
                "VALUES (:st, :sr, :aid, :title, :idx, :content, to_tsvector('english', :vec_text))"
            ),
            {
                "st": source_type,
                "sr": source_ref,
                "aid": audit_id,
                "title": title[:240],
                "idx": idx,
                "content": ch,
                "vec_text": f"{source_ref} {title} {ch}",
            },
        )
    return len(chunks)


async def _bulk_index_library(session: AsyncSession) -> int:
    sqls = [
        """
        INSERT INTO ai_doc_chunks (source_type, source_ref, title, chunk_index, content, search_vec)
        SELECT 'CAU', display_id, LEFT(title, 240), 0,
               'Cause ' || display_id || ' [' || category || ']: ' || title || ' ' || COALESCE(description, ''),
               to_tsvector('english', display_id || ' ' || category || ' ' || title || ' ' || COALESCE(description, ''))
        FROM master_causes
        """,
        """
        INSERT INTO ai_doc_chunks (source_type, source_ref, title, chunk_index, content, search_vec)
        SELECT 'RSK', display_id, LEFT(risk_event, 240), 0,
               'Risk ' || display_id || ': ' || risk_statement,
               to_tsvector('english', display_id || ' ' || risk_statement)
        FROM master_risks
        """,
        """
        INSERT INTO ai_doc_chunks (source_type, source_ref, title, chunk_index, content, search_vec)
        SELECT 'CTR', display_id, LEFT(control_title, 240), 0,
               'Control ' || display_id || ' [' || control_type || '/' || automation_level || ']: ' || control_title || ' ' || control_description,
               to_tsvector('english', display_id || ' ' || control_type || ' ' || control_title || ' ' || control_description)
        FROM master_controls
        """,
        """
        INSERT INTO ai_doc_chunks (source_type, source_ref, title, chunk_index, content, search_vec)
        SELECT 'IND_TPL', display_id, LEFT(title, 240), 0,
               'Indent Template ' || display_id || ': ' || title || ' ' || request_description,
               to_tsvector('english', display_id || ' ' || title || ' ' || request_description)
        FROM master_indent_templates
        """,
        """
        INSERT INTO ai_doc_chunks (source_type, source_ref, title, chunk_index, content, search_vec)
        SELECT 'CHK_TPL', display_id, LEFT(step_title, 240), 0,
               'Checklist ' || display_id || ' [' || test_type || ']: ' || step_title || ' ' || test_procedure,
               to_tsvector('english', display_id || ' ' || step_title || ' ' || test_procedure)
        FROM master_checklist_templates
        """,
    ]
    total = 0
    for q in sqls:
        res = await session.execute(text(q))
        total += int(res.rowcount or 0)
    return total


_DISPLAY_ID_RE = re.compile(r"\b[A-Z]{3}-\d{4}-\d{9}\b")

_SOURCE_ORIGIN_LABELS: dict[str, str] = {
    "RBI_PDF": "RBI Regulatory Circular (PDF)",
    "CAU": "Library · Cause Register (CAU)",
    "RSK": "Library · Risk Register (RSK)",
    "CTR": "Library · Control Register (CTR)",
    "IND_TPL": "Library · Indent Template (IND)",
    "CHK_TPL": "Library · Checklist Template (CHK)",
    "ENTITY": "Planning · Auditable Entity",
    "METHODOLOGY": "Planning · RBIA Methodology",
    "STANDARD": "Crosswalk · Standard Clause",
    "POLICY": "Admin · Bank Policy Config",
    "AUDIT": "Execution · Audit Engagement",
    "OBSERVATION": "Findings · Observation",
    "ACTION_PLAN": "Findings · Action Plan",
    "RCA": "Findings · Root Cause Analysis",
}


def _origin_description(source_type: str, source_ref: str) -> str:
    base = _SOURCE_ORIGIN_LABELS.get(source_type, f"PRAMAAN · {source_type}")
    if source_type == "RBI_PDF" and "#p" in source_ref:
        fname, pno = source_ref.rsplit("#p", 1)
        return f"{base} · {fname} (Page {pno})"
    return f"{base} · {source_ref}"


async def hybrid_rag_search(
    session: AsyncSession,
    *,
    query: str,
    audit_id: int | None = None,
    source_type: str | None = None,
    top_k: int = 8,
) -> list[dict[str, Any]]:
    """Combine exact ID match + PostgreSQL tsvector ranking + TF-IDF cosine via RRF."""
    q_clean = (query or "").strip()
    if not q_clean:
        return []

    exact_ids = list(dict.fromkeys(_DISPLAY_ID_RE.findall(q_clean.upper())))
    exact_rows: list[Any] = []
    if exact_ids:
        stmt_exact = select(
            AiDocChunk.id,
            AiDocChunk.source_type,
            AiDocChunk.source_ref,
            AiDocChunk.title,
            AiDocChunk.content,
            AiDocChunk.chunk_index,
        ).where(AiDocChunk.source_ref.in_(exact_ids))
        if audit_id is not None:
            stmt_exact = stmt_exact.where(AiDocChunk.audit_id == audit_id)
        if source_type:
            stmt_exact = stmt_exact.where(AiDocChunk.source_type == source_type)
        exact_rows = (await session.execute(stmt_exact.limit(10))).mappings().all()

    # 1. PostgreSQL FTS candidate retrieval (strict AND first, then flexible OR over meaningful tokens)
    fts_rows = (
        await session.execute(
            text(
                "SELECT id, source_type, source_ref, title, content, chunk_index, "
                "ts_rank_cd(search_vec, websearch_to_tsquery('english', :q)) AS rank "
                "FROM ai_doc_chunks "
                "WHERE (CAST(:aid AS integer) IS NULL OR audit_id = CAST(:aid AS integer)) "
                "  AND (CAST(:st AS text) IS NULL OR source_type = CAST(:st AS text)) "
                "  AND search_vec @@ websearch_to_tsquery('english', :q) "
                "ORDER BY rank DESC LIMIT 40"
            ),
            {"q": q_clean, "aid": audit_id, "st": source_type},
        )
    ).mappings().all()

    # Flexible OR FTS using meaningful domain keywords (handles natural questions like "what is happening in core banking itgc explain me")
    if not fts_rows:
        or_tokens = [t for t in _tokenize(q_clean) if len(t) >= 2 and not t.isdigit()][:8]
        if or_tokens:
            or_query = " | ".join(or_tokens)
            fts_rows = (
                await session.execute(
                    text(
                        "SELECT id, source_type, source_ref, title, content, chunk_index, "
                        "ts_rank_cd(search_vec, to_tsquery('english', :oq)) AS rank "
                        "FROM ai_doc_chunks "
                        "WHERE (CAST(:aid AS integer) IS NULL OR audit_id = CAST(:aid AS integer)) "
                        "  AND (CAST(:st AS text) IS NULL OR source_type = CAST(:st AS text)) "
                        "  AND search_vec @@ to_tsquery('english', :oq) "
                        "ORDER BY rank DESC LIMIT 40"
                    ),
                    {"oq": or_query, "aid": audit_id, "st": source_type},
                )
            ).mappings().all()

    # Fallback ILIKE if natural-language query has strict stem mismatch
    if not fts_rows:
        tokens = [t for t in _tokenize(q_clean) if len(t) >= 4 and not t.isdigit()][:5]
        if tokens:
            stmt = select(
                AiDocChunk.id,
                AiDocChunk.source_type,
                AiDocChunk.source_ref,
                AiDocChunk.title,
                AiDocChunk.content,
                AiDocChunk.chunk_index,
            ).where(or_(*[AiDocChunk.content.ilike(f"%{tok}%") for tok in tokens]))
            if audit_id is not None:
                stmt = stmt.where(AiDocChunk.audit_id == audit_id)
            if source_type:
                stmt = stmt.where(AiDocChunk.source_type == source_type)
            fts_rows = (await session.execute(stmt.limit(40))).mappings().all()

    # Merge exact ID matches + FTS candidates without duplicates
    seen_ids: set[int] = set()
    candidates: list[Any] = []
    exact_id_set = {int(r["id"]) for r in exact_rows}
    for r in list(exact_rows) + list(fts_rows):
        rid = int(r["id"])
        if rid not in seen_ids:
            seen_ids.add(rid)
            candidates.append(r)

    if not candidates:
        return []

    # 2. Compute TF-IDF cosine over candidates
    q_tokens = _tokenize(q_clean)
    doc_toks = [_tokenize(f"{r['title']} {r['content']}") for r in candidates]
    n_docs = len(candidates)
    df: Counter[str] = Counter()
    for toks in doc_toks:
        for t in set(toks):
            df[t] += 1

    def tfidf_vec(toks: list[str]) -> dict[str, float]:
        tf = Counter(toks)
        return {t: (1.0 + math.log(c)) * (math.log((n_docs + 1) / (df.get(t, 0) + 1)) + 1.0) for t, c in tf.items()}

    qv = tfidf_vec(q_tokens)
    qnorm = math.sqrt(sum(v * v for v in qv.values())) or 1.0

    cos_scores: dict[int, float] = {}
    matched_map: dict[int, list[str]] = {}
    q_tok_set = set(q_tokens)
    for row, dt in zip(candidates, doc_toks, strict=True):
        rid = int(row["id"])
        dv = tfidf_vec(dt)
        dnorm = math.sqrt(sum(v * v for v in dv.values())) or 1.0
        cos_scores[rid] = sum(qv[t] * dv.get(t, 0.0) for t in qv) / (qnorm * dnorm)
        matched_map[rid] = sorted(q_tok_set & set(dt))[:8]

    # 3. Filter weak noise when no exact ID match exists
    meaningful_candidates = [
        r for r in candidates
        if int(r["id"]) in exact_id_set or (cos_scores.get(int(r["id"]), 0.0) >= 0.08 and len(matched_map.get(int(r["id"]), [])) >= 1)
    ]
    if not meaningful_candidates:
        return []

    fts_order = {int(r["id"]): idx + 1 for idx, r in enumerate(meaningful_candidates)}
    cos_order = {rid: idx + 1 for idx, (rid, _) in enumerate(sorted(cos_scores.items(), key=lambda x: x[1], reverse=True))}

    # Optional LM Studio embedding semantic rerank (auto-uses nomic-embed-text-v1.5 when online)
    embed_scores = await _maybe_embedding_rerank(q_clean, meaningful_candidates[:16])

    def _rrf_score(row: Any) -> float:
        rid = int(row["id"])
        base = (1.0 / (RRF_K + fts_order[rid])) + (1.0 / (RRF_K + cos_order[rid]))
        if rid in embed_scores:
            base += 0.08 * embed_scores[rid]
        if rid in exact_id_set:
            base += 1.0
        return base

    ranked = sorted(meaningful_candidates, key=_rrf_score, reverse=True)[:top_k]
    q_count = max(1, len(set(q_tokens)))

    # If an AUDIT chunk matched directly, pull its linked OBSERVATION chunks so the AI can explain what's inside!
    linked_obs_ids: set[int] = set()
    matched_audit_refs = [str(r["source_ref"]) for r in ranked if r["source_type"] == "AUDIT"][:2]
    if matched_audit_refs:
        aud_ids = (
            await session.execute(select(Audit.id).where(Audit.display_id.in_(matched_audit_refs)))
        ).scalars().all()
        if aud_ids:
            obs_chunks = (
                await session.execute(
                    select(
                        AiDocChunk.id,
                        AiDocChunk.source_type,
                        AiDocChunk.source_ref,
                        AiDocChunk.title,
                        AiDocChunk.content,
                        AiDocChunk.chunk_index,
                    ).where(AiDocChunk.audit_id.in_(aud_ids), AiDocChunk.source_type == "OBSERVATION").limit(5)
                )
            ).mappings().all()
            existing_rids = {int(x["id"]) for x in ranked}
            for oc in obs_chunks:
                oid = int(oc["id"])
                if oid not in existing_rids:
                    ranked.append(oc)
                    existing_rids.add(oid)
                    linked_obs_ids.add(oid)

    out: list[dict[str, Any]] = []
    for r in ranked:
        rid = int(r["id"])
        cos_val = cos_scores.get(rid, 0.0)
        term_cov = len(matched_map.get(rid, [])) / q_count
        if rid in exact_id_set:
            rel_pct = 100
        elif rid in linked_obs_ids:
            rel_pct = 75
        else:
            rel_pct = min(98, max(20, round(((0.55 * term_cov) + (0.45 * min(1.0, cos_val * 2.2))) * 100)))
            if rel_pct < 35:
                continue
        out.append({
            "citation_num": len(out) + 1,
            "source_type": r["source_type"],
            "source_ref": r["source_ref"],
            "origin": _origin_description(r["source_type"], r["source_ref"]),
            "title": r["title"],
            "excerpt": r["content"][:560],
            "relevance_pct": rel_pct,
            "matched_terms": matched_map.get(rid, []),
            "exact_id_match": rid in exact_id_set,
            "chunk_index": int(r["chunk_index"]),
        })
    return out


async def _maybe_embedding_rerank(query: str, rows: list[Any]) -> dict[int, float]:
    """Best-effort cosine rerank using local LM Studio embedding model if reachable."""
    import httpx

    bases = ("http://host.docker.internal:1234/v1", "http://127.0.0.1:1234/v1")
    for base in bases:
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                mr = await client.get(f"{base}/models")
                if mr.status_code != 200:
                    continue
                embed_models = [
                    str(m.get("id"))
                    for m in mr.json().get("data", [])
                    if any(k in str(m.get("id", "")).lower() for k in ("embed", "nomic-embed", "bge-", "minilm"))
                ]
                if not embed_models:
                    return {}
                texts = [query[:500]] + [str(r["content"])[:500] for r in rows]
                er = await client.post(f"{base}/embeddings", json={"model": embed_models[0], "input": texts})
                if er.status_code != 200:
                    return {}
                vecs = [item["embedding"] for item in er.json().get("data", [])]
                if len(vecs) != len(texts):
                    return {}
                qv = vecs[0]
                qnorm = math.sqrt(sum(x * x for x in qv)) or 1.0
                scores: dict[int, float] = {}
                for row, dv in zip(rows, vecs[1:], strict=True):
                    dnorm = math.sqrt(sum(x * x for x in dv)) or 1.0
                    scores[int(row["id"])] = sum(a * b for a, b in zip(qv, dv, strict=True)) / (qnorm * dnorm)
                return scores
        except Exception as exc:
            logger.debug("Embedding rerank skipped for %s: %s", base, exc)
            continue
    return {}


async def upsert_doc_chunk(
    session: AsyncSession,
    *,
    source_type: str,
    source_ref: str,
    title: str,
    content: str,
    audit_id: int | None = None,
) -> None:
    """Auto-reindex a single created/updated record into ai_doc_chunks."""
    await session.execute(
        delete(AiDocChunk).where(AiDocChunk.source_type == source_type, AiDocChunk.source_ref == source_ref)
    )
    await _insert_chunks_fast(
        session,
        source_type=source_type,
        source_ref=source_ref,
        title=title,
        content=content,
        audit_id=audit_id,
    )
