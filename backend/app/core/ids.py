import re

from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time_utils import utc_now
from app.models.foundation import IdSequence

DISPLAY_ID_REGEX = re.compile(r"^[A-Z]{3}-\d{4}-\d{9}$")

ALLOWED_PREFIXES: tuple[str, ...] = (
    "ENT", "MTH", "ERA", "PLN", "AUD", "CAU", "RSK", "CTR", "STD",
    "CSM", "ING", "IND", "CHK", "OBS", "ACT", "RCA", "USR", "DSH", "LOG",
    "KNF", "BLK", "KRA", "ESC", "AFI", "EXT", "RVN",
)


async def generate_display_id(session: AsyncSession, prefix: str, year: int | None = None) -> str:
    clean_prefix = prefix.strip().upper()
    if clean_prefix not in ALLOWED_PREFIXES:
        raise ValueError(f"Unsupported ID prefix '{prefix}'.")
    target_year = year if year is not None else utc_now().year

    seq_row = (
        await session.execute(
            select(IdSequence)
            .where(IdSequence.prefix == clean_prefix, IdSequence.year == target_year)
            .with_for_update()
        )
    ).scalar_one_or_none()

    if seq_row is None:
        await session.execute(
            pg_insert(IdSequence)
            .values(prefix=clean_prefix, year=target_year, last_val=0)
            .on_conflict_do_nothing(index_elements=["prefix", "year"])
        )
        seq_row = (
            await session.execute(
                select(IdSequence)
                .where(IdSequence.prefix == clean_prefix, IdSequence.year == target_year)
                .with_for_update()
            )
        ).scalar_one()

    seq_row.last_val += 1
    await session.flush()
    display_id = f"{clean_prefix}-{target_year:04d}-{seq_row.last_val:09d}"
    if not DISPLAY_ID_REGEX.match(display_id):
        raise ValueError(f"Invalid Display ID generated: {display_id}")
    return display_id
