"""PRAMAAN Scheduled Background Worker (4-hourly Zero-Stall sweep + monthly partitions).

Run as a separate container or cron process:
    python -m app.worker
"""
from __future__ import annotations

import asyncio
import logging

from sqlalchemy import text

from app.api.deps import Principal
from app.api.v1 import automation, v21_workflows
from app.core.database import AsyncSessionLocal
from app.core.time_utils import utc_now

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
logger = logging.getLogger("pramaan.worker")
SWEEP_INTERVAL_SECONDS = 4 * 60 * 60  # 4 hours


async def ensure_future_partitions() -> None:
    now = utc_now()
    async with AsyncSessionLocal() as session:
        for i in range(12):
            y1, m1 = automation._month_add(now.year, now.month, i)
            y2, m2 = automation._month_add(now.year, now.month, i + 1)
            part_name = f"audit_logs_{y1}_{m1:02d}"
            await session.execute(
                text(
                    f"CREATE TABLE IF NOT EXISTS {part_name} PARTITION OF audit_logs "
                    f"FOR VALUES FROM ('{y1}-{m1:02d}-01 00:00:00+00') TO ('{y2}-{m2:02d}-01 00:00:00+00');"
                )
            )
        await session.commit()
    logger.info("Verified 12 monthly audit_logs WORM partitions.")


async def run_zero_stall_cycle() -> dict[str, int]:
    """Execute the 4-hourly Zero-Stall sweep (Hour-73 KNF, 48h revert, Day-5 deemed OBS)."""
    class _DummyReq:
        client = None
        headers: dict[str, str] = {"user-agent": "pramaan-worker"}

    system_principal = Principal(
        session_id=0,
        email="system-worker@pramaan.local",
        role="HIA_CAE",
        session_tier="PORTAL",
        is_audit_function=True,
        scoped_target_module=None,
        scoped_target_record_id=None,
        expires_at_utc=utc_now(),
    )
    async with AsyncSessionLocal() as session:
        res = await v21_workflows.run_zero_stall_sweep(
            request=_DummyReq(),  # type: ignore[arg-type]
            principal=system_principal,
            session=session,
        )
    logger.info("Zero-Stall sweep completed: %s", res)
    return res


async def run_forever() -> None:
    logger.info("PRAMAAN scheduled worker started (interval=%ss).", SWEEP_INTERVAL_SECONDS)
    while True:
        try:
            await ensure_future_partitions()
            await run_zero_stall_cycle()
        except Exception:
            logger.exception("Scheduled worker cycle encountered an error.")
        await asyncio.sleep(SWEEP_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(run_forever())
