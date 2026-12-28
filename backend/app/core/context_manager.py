"""Rolling Context Window & Automatic Conversation Compressor for PRAMAAN AI.

Keeps recent turns verbatim for accurate follow-ups and automatically compresses older
turns into a compact summary so the local LLM context window never overflows.
"""
from __future__ import annotations

import re
from typing import Any

MAX_CONTEXT_TOKENS = 8192
COMPRESS_TRIGGER_TOKENS = 1800
KEEP_VERBATIM_TURNS = 4  # Keep last 4 Q&A turns (8 messages) verbatim
MAX_SUMMARY_CHARS = 1800


def estimate_tokens(text: str) -> int:
    """Deterministic integer token estimate (~4 chars/token)."""
    if not text:
        return 0
    return max(1, (len(text) + 3) // 4)


def _compact_turn_line(role: str, content: str) -> str:
    clean = re.sub(r"\s+", " ", (content or "")).strip()
    # Extract display IDs & key sentences without bloating the summary
    ids = re.findall(r"\b[A-Z]{3}-\d{4}-\d{9}\b", clean)
    prefix = "User" if role == "user" else "PRAMAAN"
    snippet = clean[:160] + ("…" if len(clean) > 160 else "")
    id_note = f" [refs: {', '.join(dict.fromkeys(ids))}]" if ids else ""
    return f"- {prefix}: {snippet}{id_note}"


def compress_conversation(
    history: list[dict[str, str]],
    existing_summary: str = "",
) -> dict[str, Any]:
    """Maintain rolling verbatim window + auto-compressed older memory.

    Returns dict with:
      - compressed_context: str
      - recent_messages: list[dict[str, str]]
      - context_usage: dict[str, int]
    """
    valid_msgs = [
        {"role": str(m.get("role", "user")), "content": str(m.get("content", ""))[:4000]}
        for m in (history or [])
        if m.get("role") in ("user", "assistant") and str(m.get("content", "")).strip()
    ]

    keep_count = KEEP_VERBATIM_TURNS * 2
    summary = (existing_summary or "").strip()

    total_hist_tokens = estimate_tokens(summary) + sum(estimate_tokens(m["content"]) for m in valid_msgs)
    compressed_turns = 0

    if len(valid_msgs) > keep_count or total_hist_tokens > COMPRESS_TRIGGER_TOKENS:
        split_at = max(0, len(valid_msgs) - keep_count)
        older = valid_msgs[:split_at]
        recent = valid_msgs[split_at:]
        if older:
            new_bullets = [_compact_turn_line(m["role"], m["content"]) for m in older]
            combined = "\n".join(filter(None, [summary, *new_bullets]))
            # Keep the most recent summary lines within MAX_SUMMARY_CHARS
            if len(combined) > MAX_SUMMARY_CHARS:
                lines = combined.splitlines()
                trimmed: list[str] = []
                used = 0
                for ln in reversed(lines):
                    if used + len(ln) + 1 > MAX_SUMMARY_CHARS:
                        break
                    trimmed.append(ln)
                    used += len(ln) + 1
                combined = "\n".join(reversed(trimmed))
            summary = combined
            compressed_turns = (len(older) + 1) // 2
    else:
        recent = valid_msgs

    used_tokens = estimate_tokens(summary) + sum(estimate_tokens(m["content"]) for m in recent)
    pct = min(100, (used_tokens * 100) // MAX_CONTEXT_TOKENS) if MAX_CONTEXT_TOKENS else 0

    return {
        "compressed_context": summary,
        "recent_messages": recent,
        "context_usage": {
            "used_tokens": used_tokens,
            "max_tokens": MAX_CONTEXT_TOKENS,
            "pct": pct,
            "compressed_turns": compressed_turns,
            "kept_verbatim_messages": len(recent),
        },
    }
