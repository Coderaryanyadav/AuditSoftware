"""One-time safe transaction script to align `audits.display_id` 9-digit sequences
with their linked `audit_entities.display_id` (`ENT-YYZZ-#########` -> `AUD-YYZZ-#########`).

Run inside the backend container (when PostgreSQL is up):
    python3 scripts/sync_audit_display_ids.py
"""
from __future__ import annotations

import asyncio
import re

from sqlalchemy import text

from app.core.database import AsyncSessionLocal

ENT_RE = re.compile(r"^ENT-(\d{4})-(\d{9})$")
AUD_RE = re.compile(r"^AUD-(\d{4})-(\d{9})$")


async def sync_ids() -> None:
    async with AsyncSessionLocal() as session:
        rows = (
            await session.execute(
                text(
                    """
                    SELECT a.id, a.display_id AS aud_id, e.display_id AS ent_id, e.entity_name AS name
                    FROM audits a
                    JOIN audit_entities e ON e.id = a.entity_id
                    ORDER BY e.display_id, a.id
                    """
                )
            )
        ).mappings().all()

        updates: list[tuple[int, str, str, str]] = []
        for r in rows:
            em = ENT_RE.match(r["ent_id"])
            am = AUD_RE.match(r["aud_id"])
            if not em or not am:
                continue
            target_aud_id = f"AUD-{am.group(1)}-{em.group(2)}"
            if target_aud_id != r["aud_id"]:
                updates.append((r["id"], r["aud_id"], target_aud_id, r["name"]))

        if not updates:
            print("All audits.display_id values are already aligned with their ENT sequences.")
            return

        # Pass 1: move to temporary unique IDs to prevent collisions on swaps
        for idx, (aid, old_id, _new_id, _name) in enumerate(updates, start=1):
            tmp_id = f"AUD-9999-{idx:09d}"
            await session.execute(
                text("UPDATE audits SET display_id = :tmp WHERE id = :id"),
                {"tmp": tmp_id, "id": aid},
            )
            print(f"[stage] {old_id} -> {tmp_id}")

        # Pass 2: assign final aligned AUD-YYZZ-#########
        for aid, old_id, new_id, name in updates:
            await session.execute(
                text("UPDATE audits SET display_id = :new WHERE id = :id"),
                {"new": new_id, "id": aid},
            )
            print(f"[align] {name}: {old_id} -> {new_id}")

        await session.commit()
        print(f"Done. Aligned {len(updates)} audit display IDs in PostgreSQL.")


if __name__ == "__main__":
    asyncio.run(sync_ids())
