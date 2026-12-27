"""Read live values from the latest bank_policy_config row (.env is only the fallback)."""
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

_COLUMNS = frozenset({"otp_ttl_minutes", "otp_max_attempts", "session_timeout_minutes"})


async def policy_int(session: AsyncSession, column: str, default: int) -> int:
    if column not in _COLUMNS:
        raise ValueError(f"Unsupported policy column: {column}")
    value = (
        await session.execute(text(f"SELECT {column} FROM bank_policy_config ORDER BY version DESC LIMIT 1"))  # noqa: S608
    ).scalar_one_or_none()
    return int(value) if value is not None else default
