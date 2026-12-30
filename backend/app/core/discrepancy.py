"""Pure-Decimal Evidence Discrepancy & Contradiction Engine (Zero floats).

Adapted from AegisLawyer's contradiction.py for banking internal audits.
Compares audit observations, action plans, workpapers, and indents to surface
divergent dates and INR/Lakhs/Crores monetary figures with verbatim quotes.
"""
from __future__ import annotations

import re
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any

_DATE_RE = re.compile(
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|\d{1,2}(?:st|nd|rd|th)?\s+"
    r"(?:January|February|March|April|May|June|July|August|September|October|November|December),?\s+\d{4})\b",
    re.IGNORECASE,
)

_AMOUNT_RE = re.compile(
    r"(?:Rs\.?|INR|₹)\s*([0-9,]+(?:\.[0-9]{1,2})?(?:\s*(?:lakh|lakhs|crore|crores))?)",
    re.IGNORECASE,
)


def _normalize_inr_decimal(raw_num: str) -> Decimal | None:
    cleaned = raw_num.lower().replace(",", "").strip()
    multiplier = Decimal("1")
    if "crore" in cleaned:
        multiplier = Decimal("10000000")
        cleaned = re.sub(r"crores?", "", cleaned).strip()
    elif "lakh" in cleaned:
        multiplier = Decimal("100000")
        cleaned = re.sub(r"lakhs?", "", cleaned).strip()
    try:
        dec = Decimal(cleaned) * multiplier
        if not dec.is_finite() or dec < Decimal("0.00"):
            return None
        return dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
    except (InvalidOperation, ValueError):
        return None


def analyze_audit_discrepancies(documents: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Return up to 20 side-by-side temporal and monetary discrepancies for auditor review."""
    results: list[dict[str, Any]] = []

    date_mentions: list[dict[str, Any]] = []
    amount_mentions: list[dict[str, Any]] = []

    for d in documents:
        text = str(d.get("text") or "")
        doc_id = str(d.get("doc_id") or "")
        title = str(d.get("title") or "Untitled")

        for m in _DATE_RE.finditer(text):
            date_mentions.append({
                "val": m.group(1).strip(),
                "norm": m.group(1).strip().lower(),
                "doc_id": doc_id,
                "title": title,
                "quote": text[max(0, m.start() - 45) : min(len(text), m.end() + 45)].strip(),
            })

        for m in _AMOUNT_RE.finditer(text):
            dec_val = _normalize_inr_decimal(m.group(1))
            amount_mentions.append({
                "val": m.group(0).strip(),
                "dec": dec_val,
                "norm": re.sub(r"[\s,]", "", m.group(1).lower()),
                "doc_id": doc_id,
                "title": title,
                "quote": text[max(0, m.start() - 45) : min(len(text), m.end() + 45)].strip(),
            })

    seen_dates: set[tuple[str, str, str, str]] = set()
    for i in range(len(date_mentions)):
        for j in range(i + 1, len(date_mentions)):
            a, b = date_mentions[i], date_mentions[j]
            if a["doc_id"] == b["doc_id"] or a["norm"] == b["norm"]:
                continue
            key = (min(a["doc_id"], b["doc_id"]), max(a["doc_id"], b["doc_id"]), min(a["norm"], b["norm"]), max(a["norm"], b["norm"]))
            if key in seen_dates:
                continue
            seen_dates.add(key)
            results.append({
                "id": f"disc_date_{len(results) + 1}",
                "conflict_type": "TEMPORAL_CONFLICT",
                "explanation": f"'{a['title']}' cites date '{a['val']}' while '{b['title']}' cites '{b['val']}'.",
                "source_a": {"doc_id": a["doc_id"], "title": a["title"], "quote": a["quote"]},
                "source_b": {"doc_id": b["doc_id"], "title": b["title"], "quote": b["quote"]},
                "limitations": "Dates may refer to different milestones (detection vs. due date). Verify manually.",
                "review_status": "PENDING_AUDITOR_REVIEW",
            })
            if len(results) >= 10:
                break
        if len(results) >= 10:
            break

    seen_amts: set[tuple[str, str, str, str]] = set()
    for i in range(len(amount_mentions)):
        for j in range(i + 1, len(amount_mentions)):
            a, b = amount_mentions[i], amount_mentions[j]
            if a["doc_id"] == b["doc_id"]:
                continue
            if a["dec"] is not None and b["dec"] is not None and a["dec"] == b["dec"]:
                continue
            if a["norm"] == b["norm"]:
                continue
            key = (min(a["doc_id"], b["doc_id"]), max(a["doc_id"], b["doc_id"]), min(a["norm"], b["norm"]), max(a["norm"], b["norm"]))
            if key in seen_amts:
                continue
            seen_amts.add(key)
            results.append({
                "id": f"disc_inr_{len(results) + 1}",
                "conflict_type": "MONETARY_DISCREPANCY",
                "explanation": f"'{a['title']}' cites '{a['val']}' while '{b['title']}' cites '{b['val']}'.",
                "source_a": {"doc_id": a["doc_id"], "title": a["title"], "quote": a["quote"]},
                "source_b": {"doc_id": b["doc_id"], "title": b["title"], "quote": b["quote"]},
                "limitations": "Amounts may represent exposure vs. sanction limit or distinct tranches. Verify manually.",
                "review_status": "PENDING_AUDITOR_REVIEW",
            })
            if len(results) >= 20:
                return results

    return results
