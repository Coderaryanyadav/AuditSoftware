import re

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.time_utils import utc_now

DISPLAY_ID_REGEX = re.compile(r"^[A-Z]{3}-\d{4}-\d{9}$")

ALLOWED_PREFIXES: tuple[str, ...] = (
    "ENT", "MTH", "ERA", "PLN", "AUD", "CAU", "RSK", "CTR", "STD",
    "CSM", "ING", "IND", "CHK", "OBS", "ACT", "RCA", "USR", "DSH", "LOG",
    "KNF", "BLK", "KRA", "ESC", "AFI", "EXT", "RVN",
    "PRM", "LKP", "CFD", "EPS", "PLI",
)


async def generate_display_id(session: AsyncSession, prefix: str, year: int | None = None) -> str:
    clean_prefix = prefix.strip().upper()
    if clean_prefix not in ALLOWED_PREFIXES:
        raise ValueError(f"Unsupported ID prefix '{prefix}'.")
    target_year = year if year is not None else utc_now().year

    # Single atomic upsert-increment avoids prior SELECT FOR UPDATE round-trip and minimizes lock hold time.
    next_val = (
        await session.execute(
            text(
                "INSERT INTO id_sequences (prefix, year, last_val) "
                "VALUES (:prefix, :year, 1) "
                "ON CONFLICT (prefix, year) "
                "DO UPDATE SET last_val = id_sequences.last_val + 1 "
                "RETURNING last_val"
            ),
            {"prefix": clean_prefix, "year": target_year},
        )
    ).scalar_one()
    display_id = f"{clean_prefix}-{target_year:04d}-{int(next_val):09d}"
    if not DISPLAY_ID_REGEX.match(display_id):
        raise ValueError(f"Invalid Display ID generated: {display_id}")
    return display_id
