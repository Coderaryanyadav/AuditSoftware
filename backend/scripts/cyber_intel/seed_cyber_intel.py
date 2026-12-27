"""Idempotent, transaction-safe seeder & integrity validator for Chapter V (A-Z) Cyber Intelligence.

Inserts 26 domains x 50 causes, risks, controls, finding scenarios, and checklists
= 6,500 distinct, relationally connected records using PRAMAAN's existing 3x3 M x F
execution_engine (Decimal / NUMERIC, strictly H/M/L, zero floats, zero destructive ops).
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import sys
from decimal import Decimal
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert as pg_insert

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.database import AsyncSessionLocal
from app.core.execution_engine import place_on_mf_matrix
from app.models.cyber import (
    CyberAuditFinding,
    CyberCause,
    CyberChecklist,
    CyberControl,
    CyberDomain,
    CyberRisk,
    CyberSeedRun,
    cyber_control_causes,
    cyber_control_risks,
    cyber_risk_causes,
)
from scripts.cyber_intel.catalog import DOMAINS, build_domain_records

SEED_VERSION = "1.0.0"


def _compute_dataset_sha256(all_built: list[dict]) -> str:
    h = hashlib.sha256()
    for pack in all_built:
        h.update(pack["domain"].code.encode("utf-8"))
        for bucket in ("causes", "risks", "controls", "findings", "checklists"):
            for item in pack[bucket]:
                h.update(item["code"].encode("utf-8"))
                h.update((item.get("title") or item.get("question") or "").encode("utf-8"))
    return h.hexdigest()


async def seed_and_validate() -> dict:
    all_built = [build_domain_records(d) for d in DOMAINS]
    assert len(all_built) == 26, f"Expected 26 domains, got {len(all_built)}"

    # Pre-insert uniqueness & quality validation
    seen_codes: set[str] = set()
    seen_titles: set[str] = set()
    for pack in all_built:
        for bucket in ("causes", "risks", "controls", "findings", "checklists"):
            items = pack[bucket]
            assert len(items) >= 50, f"{pack['domain'].code} {bucket} < 50"
            for it in items:
                assert it["code"] not in seen_codes, f"Duplicate code: {it['code']}"
                seen_codes.add(it["code"])
                text_key = f"{bucket}:{(it.get('title') or it.get('question')).strip().lower()}"
                assert text_key not in seen_titles, f"Duplicate title/question: {text_key}"
                seen_titles.add(text_key)

    dataset_sha = _compute_dataset_sha256(all_built)

    async with AsyncSessionLocal() as session:
        # 1. Upsert 26 domains (idempotent, non-destructive)
        for pack in all_built:
            d = pack["domain"]
            await session.execute(
                pg_insert(CyberDomain)
                .values(
                    code=d.code,
                    title=d.title,
                    section_ref=f"Chapter V - Section {d.code}",
                    description=d.description,
                    regulatory_status="REGULATORY_REVIEW_REQUIRED",
                    is_reference_data=True,
                    seed_version=SEED_VERSION,
                )
                .on_conflict_do_nothing(index_elements=["code"])
            )
        await session.flush()
        dom_id_by_code = {
            row[0]: row[1] for row in (await session.execute(select(CyberDomain.code, CyberDomain.id))).all()
        }

        # 2. Insert causes, risks, controls, findings, checklists idempotently
        for pack in all_built:
            dom_id = dom_id_by_code[pack["domain"].code]

            # Causes
            await session.execute(
                pg_insert(CyberCause)
                .values([{**c, "domain_id": dom_id, "is_reference_data": True, "seed_version": SEED_VERSION} for c in pack["causes"]])
                .on_conflict_do_nothing(index_elements=["code"])
            )
            await session.flush()
            cause_id = {
                r[0]: r[1]
                for r in (await session.execute(select(CyberCause.code, CyberCause.id).where(CyberCause.domain_id == dom_id))).all()
            }

            # Risks (scored using existing PRAMAAN 3x3 M x F Matrix + Decimal!)
            risk_rows = []
            for rk in pack["risks"]:
                placement = place_on_mf_matrix(rk["impact_severity"], rk["likelihood"])
                risk_rows.append({
                    k: v for k, v in rk.items() if k != "cause_code"
                } | {
                    "domain_id": dom_id,
                    "inherent_score": Decimal(placement.risk_score).quantize(Decimal("0.01")),
                    "matrix_cell": placement.matrix_cell,
                    "inherent_rating_hml": placement.severity_hml,
                    "is_reference_data": True,
                    "seed_version": SEED_VERSION,
                })
            await session.execute(pg_insert(CyberRisk).values(risk_rows).on_conflict_do_nothing(index_elements=["code"]))
            await session.flush()
            risk_id = {
                r[0]: r[1]
                for r in (await session.execute(select(CyberRisk.code, CyberRisk.id).where(CyberRisk.domain_id == dom_id))).all()
            }

            # Controls
            ctl_rows = [
                {k: v for k, v in ct.items() if k not in ("cause_code", "risk_code")} | {
                    "domain_id": dom_id,
                    "is_reference_data": True,
                    "seed_version": SEED_VERSION,
                }
                for ct in pack["controls"]
            ]
            await session.execute(pg_insert(CyberControl).values(ctl_rows).on_conflict_do_nothing(index_elements=["code"]))
            await session.flush()
            ctl_id = {
                r[0]: r[1]
                for r in (await session.execute(select(CyberControl.code, CyberControl.id).where(CyberControl.domain_id == dom_id))).all()
            }

            # M:N relationships (idempotent)
            rc_links = [{"risk_id": risk_id[rk["code"]], "cause_id": cause_id[rk["cause_code"]]} for rk in pack["risks"]]
            await session.execute(pg_insert(cyber_risk_causes).values(rc_links).on_conflict_do_nothing())
            cr_links = [{"control_id": ctl_id[ct["code"]], "risk_id": risk_id[ct["risk_code"]]} for ct in pack["controls"]]
            await session.execute(pg_insert(cyber_control_risks).values(cr_links).on_conflict_do_nothing())
            cc_links = [{"control_id": ctl_id[ct["code"]], "cause_id": cause_id[ct["cause_code"]]} for ct in pack["controls"]]
            await session.execute(pg_insert(cyber_control_causes).values(cc_links).on_conflict_do_nothing())

            # Audit finding scenarios
            fnd_rows = [
                {k: v for k, v in fn.items() if k not in ("cause_code", "risk_code", "control_code")} | {
                    "domain_id": dom_id,
                    "cause_id": cause_id[fn["cause_code"]],
                    "risk_id": risk_id[fn["risk_code"]],
                    "control_id": ctl_id[fn["control_code"]],
                    "is_scenario_indicator": True,
                    "seed_version": SEED_VERSION,
                }
                for fn in pack["findings"]
            ]
            await session.execute(pg_insert(CyberAuditFinding).values(fnd_rows).on_conflict_do_nothing(index_elements=["code"]))

            # Checklists
            chk_rows = [
                {k: v for k, v in ch.items() if k not in ("control_code", "risk_code")} | {
                    "domain_id": dom_id,
                    "control_id": ctl_id[ch["control_code"]],
                    "risk_id": risk_id[ch["risk_code"]],
                    "is_reference_data": True,
                    "seed_version": SEED_VERSION,
                }
                for ch in pack["checklists"]
            ]
            await session.execute(pg_insert(CyberChecklist).values(chk_rows).on_conflict_do_nothing(index_elements=["code"]))

        await session.flush()

        # Validation counts from live PostgreSQL
        stats = {
            "domains": (await session.execute(select(func.count(CyberDomain.id)))).scalar_one(),
            "causes": (await session.execute(select(func.count(CyberCause.id)))).scalar_one(),
            "risks": (await session.execute(select(func.count(CyberRisk.id)))).scalar_one(),
            "controls": (await session.execute(select(func.count(CyberControl.id)))).scalar_one(),
            "findings": (await session.execute(select(func.count(CyberAuditFinding.id)))).scalar_one(),
            "checklists": (await session.execute(select(func.count(CyberChecklist.id)))).scalar_one(),
            "risk_cause_links": (await session.execute(select(func.count()).select_from(cyber_risk_causes))).scalar_one(),
            "control_risk_links": (await session.execute(select(func.count()).select_from(cyber_control_risks))).scalar_one(),
            "control_cause_links": (await session.execute(select(func.count()).select_from(cyber_control_causes))).scalar_one(),
            "dataset_sha256": dataset_sha,
            "seed_version": SEED_VERSION,
        }
        stats["total_intelligence_records"] = (
            stats["causes"] + stats["risks"] + stats["controls"] + stats["findings"] + stats["checklists"]
        )

        # Record seed run idempotently
        await session.execute(
            pg_insert(CyberSeedRun)
            .values(seed_version=SEED_VERSION, dataset_sha256=dataset_sha, stats_json=stats)
            .on_conflict_do_update(
                index_elements=["seed_version"],
                set_={"dataset_sha256": dataset_sha, "stats_json": stats},
            )
        )
        await session.commit()
        return stats


if __name__ == "__main__":
    result = asyncio.run(seed_and_validate())
    print(json.dumps(result, indent=2))
