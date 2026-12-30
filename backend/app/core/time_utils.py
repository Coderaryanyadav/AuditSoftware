from datetime import UTC, datetime
from zoneinfo import ZoneInfo

IST = ZoneInfo("Asia/Kolkata")


def utc_now() -> datetime:
    """Return timezone-aware UTC datetime for PostgreSQL TIMESTAMPTZ storage."""
    return datetime.now(UTC)


def ist_today():
    """Business date in India (the UTC date lags until 05:30 IST)."""
    return datetime.now(IST).date()


def ist_date(dt: datetime | None):
    """Convert any UTC/aware datetime to its India business date (Asia/Kolkata)."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(IST).date()


def format_ist(dt: datetime | None) -> str | None:
    """Render any UTC/aware datetime in IST (Asia/Kolkata) for display."""
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=UTC)
    return dt.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S IST")
