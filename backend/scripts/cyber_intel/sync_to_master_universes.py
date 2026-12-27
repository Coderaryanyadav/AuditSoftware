"""Idempotently sync Chapter V (A-Z) Cyber Intelligence into the 5 Master Universe tables.

Maps:
  cyber_causes         -> master_causes (CAU)
  cyber_risks          -> master_risks (RSK, linked via cause_id)
  cyber_controls       -> master_controls (CTR, linked via risk_id)
  cyber_audit_findings -> master_indent_templates (IND, linked via control_id)
  cyber_checklists     -> master_checklist_templates (CHK, linked via control_id)

Non-destructive & repeatable: skips any record whose title/step_title already exists.
"""
from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from sqlalchemy import func, select

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from app.core.database import AsyncSessionLocal
from app.core.ids import generate_display_id
from app.core.time_utils import utc_now
from app.models.cyber import (
    CyberAuditFinding,
    CyberCause,
    CyberChecklist,
    CyberControl,
    CyberRisk,
    cyber_control_risks,
    cyber_risk_causes,
)
from app.models.modules import (
    MasterCause,
    MasterChecklistTemplate,
    MasterControl,
    MasterIndentTemplate,
    MasterRisk,
)

_CAUSE_CAT_MAP = {
    "Human error": "PEOPLE",
    "Insider threats": "PEOPLE",
    "Process failure": "PROCESS",
    "Technology failure": "SYSTEM_IT",
    "Configuration weakness": "SYSTEM_IT",
    "Governance failure": "GOVERNANCE",
    "Third-party failure": "BC_VENDOR",
    "Physical security weakness": "PROCESS",
    "Environmental factors": "PROCESS",
    "External threats": "SYSTEM_IT",
}


async def sync_to_master() -> dict:
    year = utc_now().year
    added = {"CAU": 0, "RSK": 0, "CTR": 0, "IND": 0, "CHK": 0}

    async with AsyncSessionLocal() as s:
        # 1. Causes
        existing_cau = {
            r[0]: r[1] for r in (await s.execute(select(MasterCause.title, MasterCause.id))).all()
        }
        cyber_causes = (await s.execute(select(CyberCause).order_by(CyberCause.code))).scalars().all()
        cau_map: dict[int, int] = {}
        for c in cyber_causes:
            title = c.title[:240]
            if title in existing_cau:
                cau_map[c.id] = existing_cau[title]
                continue
            did = await generate_display_id(s, "CAU", year=year)
            row = MasterCause(
                display_id=did,
                title=title,
                description=c.description,
                category=_CAUSE_CAT_MAP.get(c.root_cause_category, "SYSTEM_IT"),
                status="ACTIVE",
            )
            s.add(row)
            await s.flush()
            existing_cau[title] = row.id
            cau_map[c.id] = row.id
            added["CAU"] += 1

        # 2. Risks
        rc_pairs = dict((await s.execute(select(cyber_risk_causes.c.risk_id, cyber_risk_causes.c.cause_id))).all())
        existing_rsk = {
            r[0]: r[1] for r in (await s.execute(select(MasterRisk.risk_event, MasterRisk.id))).all()
        }
        cyber_risks = (await s.execute(select(CyberRisk).order_by(CyberRisk.code))).scalars().all()
        rsk_map: dict[int, int] = {}
        for r in cyber_risks:
            ev = r.title[:240]
            if ev in existing_rsk:
                rsk_map[r.id] = existing_rsk[ev]
                continue
            did = await generate_display_id(s, "RSK", year=year)
            cons = f"{r.operational_impact}; {r.regulatory_impact}"
            stmt = f"Risk of {cons} due to {ev}"
            row = MasterRisk(
                display_id=did,
                cause_id=cau_map.get(rc_pairs.get(r.id)),
                risk_event=ev,
                potential_consequence=cons,
                risk_statement=stmt,
                status="ACTIVE",
            )
            s.add(row)
            await s.flush()
            existing_rsk[ev] = row.id
            rsk_map[r.id] = row.id
            added["RSK"] += 1

        # 3. Controls
        cr_pairs = dict((await s.execute(select(cyber_control_risks.c.control_id, cyber_control_risks.c.risk_id))).all())
        existing_ctr = {
            r[0]: r[1] for r in (await s.execute(select(MasterControl.control_title, MasterControl.id))).all()
        }
        cyber_controls = (await s.execute(select(CyberControl).order_by(CyberControl.code))).scalars().all()
        ctr_map: dict[int, int] = {}
        for ct in cyber_controls:
            title = ct.title[:240]
            if title in existing_ctr:
                ctr_map[ct.id] = existing_ctr[title]
                continue
            did = await generate_display_id(s, "CTR", year=year)
            auto_lvl = "AUTOMATED" if ct.control_category == "TECHNICAL" else "MANUAL"
            row = MasterControl(
                display_id=did,
                risk_id=rsk_map.get(cr_pairs.get(ct.id)),
                cause_id=cau_map.get(rc_pairs.get(cr_pairs.get(ct.id))),
                control_title=title,
                control_description=f"{ct.description}\n\nTest Methodology: {ct.testing_methodology}",
                control_type=ct.control_nature,
                automation_level=auto_lvl,
                status="ACTIVE",
            )
            s.add(row)
            await s.flush()
            existing_ctr[title] = row.id
            ctr_map[ct.id] = row.id
            added["CTR"] += 1

        # 4. Findings -> Indent Templates (evidence requests per finding indicator)
        existing_ind = set((await s.execute(select(MasterIndentTemplate.title))).scalars().all())
        cyber_findings = (await s.execute(select(CyberAuditFinding).order_by(CyberAuditFinding.code))).scalars().all()
        for f in cyber_findings:
            title = f.title[:240]
            if title in existing_ind:
                continue
            did = await generate_display_id(s, "IND", year=year)
            s.add(
                MasterIndentTemplate(
                    display_id=did,
                    control_id=ctr_map.get(f.control_id),
                    title=title,
                    request_description=f"{f.evidence_required}\n\nExpected: {f.expected_condition}",
                )
            )
            existing_ind.add(title)
            added["IND"] += 1

        # 5. Checklists -> Checklist Templates
        existing_chk = set((await s.execute(select(MasterChecklistTemplate.step_title))).scalars().all())
        cyber_checklists = (await s.execute(select(CyberChecklist).order_by(CyberChecklist.code))).scalars().all()
        for ch in cyber_checklists:
            title = ch.question[:240]
            if title in existing_chk:
                continue
            did = await generate_display_id(s, "CHK", year=year)
            s.add(
                MasterChecklistTemplate(
                    display_id=did,
                    control_id=ctr_map.get(ch.control_id),
                    step_title=title,
                    test_procedure=f"{ch.verification_procedure}\n\nAcceptance: {ch.acceptance_criteria}",
                    test_type="TOE",
                )
            )
            existing_chk.add(title)
            added["CHK"] += 1

        await s.commit()

        totals = {
            "CAU": (await s.execute(select(func.count(MasterCause.id)))).scalar_one(),
            "RSK": (await s.execute(select(func.count(MasterRisk.id)))).scalar_one(),
            "CTR": (await s.execute(select(func.count(MasterControl.id)))).scalar_one(),
            "IND": (await s.execute(select(func.count(MasterIndentTemplate.id)))).scalar_one(),
            "CHK": (await s.execute(select(func.count(MasterChecklistTemplate.id)))).scalar_one(),
        }
        return {"added": added, "master_totals": totals}


if __name__ == "__main__":
    print(json.dumps(asyncio.run(sync_to_master()), indent=2))
