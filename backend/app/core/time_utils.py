from datetime import UTC, datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def utc_now() -> datetime:
    """Return timezone-aware UTC datetime for PostgreSQL TIMESTAMPTZ storage."""
    return datetime.now(UTC)


def format_ist(dt: datetime | None) -> str | None:
    """Render any UTC/aware datetime in IST (Asia/Kolkata) for display."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S IST")
