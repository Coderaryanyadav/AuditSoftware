"""Read live values from the latest bank_policy_config row with short TTL caching (.env is fallback)."""
from __future__ import annotations

import time
from decimal import Decimal
from typing import Any

from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

_INT_COLUMNS = frozenset({
    "otp_ttl_minutes",
    "otp_max_attempts",
    "session_timeout_minutes",
    "magic_link_expiry_days",
    "freq_eh_vh_h_months",
    "freq_medium_months",
    "freq_low_months",
    "regulatory_ceiling_months",
    "ceiling_watch_months",
    "ceiling_warn_months",
    "customer_high_threshold",
    "extension_abuse_threshold",
    "staff_tenure_min_years",
})
_DECIMAL_COLUMNS = frozenset({
    "low_max",
    "medium_max",
    "high_max",
    "fin_low_max_inr",
    "fin_med_max_inr",
    "rbi_fmr_threshold_inr",
    "deduct_high_obs",
    "deduct_med_obs",
    "deduct_low_obs",
    "deduct_repeat_obs",
    "deduct_chk_fail_per_pct",
    "high_obs_anti_dilution_cap",
    "kra_green_min",
    "kra_amber_min",
    "kra_orange_min",
})

_CACHE_TTL_SECONDS = 15.0
_cache: dict[str, Any] = {"ts": 0.0, "row": None}


def invalidate_policy_cache() -> None:
    _cache["ts"] = 0.0
    _cache["row"] = None


async def policy_row(session: AsyncSession) -> dict[str, Any]:
    now = time.monotonic()
    cached = _cache.get("row")
    if cached is not None and (now - _cache["ts"]) < _CACHE_TTL_SECONDS:
        return cached
    res = await session.execute(text("SELECT * FROM bank_policy_config ORDER BY version DESC LIMIT 1"))
    mapping = res.mappings().first()
    row = dict(mapping) if mapping else {}
    _cache["row"] = row
    _cache["ts"] = now
    return row


async def policy_int(session: AsyncSession, column: str, default: int) -> int:
    if column not in _INT_COLUMNS:
        raise ValueError(f"Unsupported policy integer column: {column}")
    row = await policy_row(session)
    value = row.get(column)
    return int(value) if value is not None else default


async def policy_decimal(session: AsyncSession, column: str, default: Decimal) -> Decimal:
    if column not in _DECIMAL_COLUMNS:
        raise ValueError(f"Unsupported policy decimal column: {column}")
    row = await policy_row(session)
    value = row.get(column)
    if value is None:
        return default
    from decimal import InvalidOperation

    try:
        dec = Decimal(str(value))
    except (InvalidOperation, ValueError, TypeError):
        return default
    return dec if dec.is_finite() else default
