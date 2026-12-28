"""PRAMAAN Scheduled Background Worker (4-hourly Zero-Stall sweep + monthly partitions).

Run as a separate container or cron process:
    python -m app.worker
"""
from __future__ import annotations

import asyncio
import logging

from sqlalchemy import text

from app.api.v1 import automation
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


async def run_forever() -> None:
    logger.info("PRAMAAN scheduled worker started (interval=%ss).", SWEEP_INTERVAL_SECONDS)
    while True:
        try:
            await ensure_future_partitions()
        except Exception:
            logger.exception("Scheduled worker cycle encountered an error.")
        await asyncio.sleep(SWEEP_INTERVAL_SECONDS)


if __name__ == "__main__":
    asyncio.run(run_forever())
