"""Grounded Regulatory Circular Analyzer for PRAMAAN Library.

Extracts clauses from uploaded PDF/DOCX documents and produces strictly grounded,
editable Library suggestions for:
  - Standard Clause (STD)
  - Cause (CAU)
  - Risk (RSK)
  - Control (CTR — linked to its Cause)
  - Indent Template (IND)
  - Checklist Template (CHK)
Uses the connected local LLM when online (with strict zero-outside-knowledge rules);
falls back to deterministic clause-to-CRCIC extraction when offline.
"""
from __future__ import annotations

import json
import re
from typing import Any

import httpx

from app.core.ai_security import redact_pii_for_prompt
from app.core.llm_client import check_llm_status

_CATEGORY_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("SYSTEM_IT", ("system", "cyber", "server", "network", "patch", "password", "privileged", "access", "encryption", "firewall", "siem", "backup", "cloud", "api", "malware", "log", "cbs", "endpoint", "software", "mfa")),
    ("BC_VENDOR", ("vendor", "outsourc", "third party", "third-party", "cloud provider", "sla", "business correspondent", "bc ", "service provider")),
    ("PEOPLE", ("training", "awareness", "employee", "staff", "role", "segregation of duties", "insider", "hr", "background check", "phishing")),
    ("GOVERNANCE", ("board", "committee", "acb", "policy", "approval", "oversight", "charter", "governance", "charters", "review annually", "reporting")),
]


def _guess_category(text: str) -> str:
    low = (text or "").lower()
    for cat, kws in _CATEGORY_KEYWORDS:
        if any(k in low for k in kws):
            return cat
    return "PROCESS"


def _guess_control_type(text: str) -> str:
    low = (text or "").lower()
    if any(k in low for k in ("monitor", "detect", "alert", "log", "audit", "siem", "reconcil", "review", "scan")):
        return "DETECTIVE"
    if any(k in low for k in ("remediat", "patch", "recover", "restore", "incident", "containment", "backup", "rollback")):
        return "CORRECTIVE"
    return "PREVENTIVE"


def _guess_automation(text: str) -> str:
    low = (text or "").lower()
    if any(k in low for k in ("automated", "siem", "firewall", "encryption", "mfa", "tool", "dlp", "edr", "waf", "script")):
        return "AUTOMATED"
    if any(k in low for k in ("log", "monitor", "dashboard", "alert", "scan", "reconcil")):
        return "SEMI_AUTOMATED"
    return "MANUAL"


def _short(text: str, limit: int) -> str:
    cleaned = re.sub(r"\s+", " ", (text or "")).strip()
    if len(cleaned) <= limit:
        return cleaned
    cut = cleaned[:limit].rsplit(" ", 1)[0]
    return (cut or cleaned[:limit]).rstrip(" ,.;:") + "…"


def _deterministic_crcic(framework_name: str, clause_number: str, req_text: str) -> dict[str, Any]:
    clean = re.sub(r"\s+", " ", req_text).strip()
    cat = _guess_category(clean)
    ctype = _guess_control_type(clean)
    auto = _guess_automation(clean)
    topic = _short(clean, 90)
    clause_label = f"{framework_name} · Clause {clause_number}"

    return {
        "source": "DETERMINISTIC_EXTRACTION",
        "verbatim_quote": clean[:600],
        "clause_title": _short(f"{clause_number}: {topic}", 120),
        "cause_title": _short(f"Non-compliance with {clause_number}: {topic}", 220),
        "cause_category": cat,
        "risk_event": _short(f"Failure to implement requirement under {clause_label}: {topic}", 450),
        "potential_consequence": _short(
            f"Regulatory non-compliance, operational/control breakdown, or audit exposure under {framework_name}",
            450,
        ),
        "control_title": _short(f"Control for {clause_number}: {topic}", 220),
        "control_description": _short(f"Enforce and verify requirement stated in {clause_label}: {clean}", 1800),
        "control_type": ctype,
        "automation_level": auto,
        "indent_title": _short(f"Evidence for {clause_number}: {topic}", 220),
        "indent_description": _short(
            f"Provide policy/procedure extract, system configuration or execution evidence demonstrating compliance with {clause_label}.",
            1800,
        ),
        "checklist_title": _short(f"Verify {clause_number}: {topic}", 220),
        "test_procedure": _short(
            f"Inspect submitted evidence against verbatim requirement in {clause_label} and verify operating effectiveness on sampled records.",
            1800,
        ),
        "test_type": "TOE",
    }


async def analyze_clause_for_library(
    *,
    framework_name: str,
    clause_number: str,
    requirement_text: str,
    llm_status: dict[str, object] | None = None,
) -> dict[str, Any]:
    """Generate a grounded STD/CAU/RSK/CTR/IND/CHK suggestion strictly from requirement_text."""
    base = _deterministic_crcic(framework_name, clause_number, requirement_text)
    st = llm_status if llm_status is not None else await check_llm_status()
    if not (st.get("llm_online") and st.get("endpoint") and st.get("model")):
        return base

    base_url = str(st["endpoint"]).rstrip("/")
    model_id = str(st["model"])
    endpoint = f"{base_url}/chat/completions" if base_url.endswith("/v1") else f"{base_url}/v1/chat/completions"
    safe_req = redact_pii_for_prompt(requirement_text[:3000])

    payload = {
        "model": model_id,
        "temperature": 0.0,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": (
                    "You are a banking RBIA specialist converting ONE regulatory clause into Library suggestions. "
                    "Use ONLY the text inside <CLAUSE_TEXT>. NEVER invent outside facts or circular numbers. "
                    "Return strict JSON with keys: clause_title, cause_title, cause_category "
                    "(one of SYSTEM_IT, PROCESS, PEOPLE, BC_VENDOR, GOVERNANCE), risk_event, potential_consequence, "
                    "control_title, control_description, control_type (PREVENTIVE, DETECTIVE, CORRECTIVE), "
                    "automation_level (MANUAL, SEMI_AUTOMATED, AUTOMATED), indent_title, indent_description, "
                    "checklist_title, test_procedure, test_type (TOD or TOE)."
                ),
            },
            {
                "role": "user",
                "content": f"Framework: {framework_name}\nClause: {clause_number}\n<CLAUSE_TEXT>\n{safe_req}\n</CLAUSE_TEXT>",
            },
        ],
    }
    try:
        async with httpx.AsyncClient(timeout=25.0) as client:
            r = await client.post(endpoint, json=payload)
            r.raise_for_status()
            parsed = json.loads(str(r.json()["choices"][0]["message"]["content"]))
            if isinstance(parsed, dict):
                merged = dict(base)
                for k in (
                    "clause_title", "cause_title", "cause_category", "risk_event", "potential_consequence",
                    "control_title", "control_description", "control_type", "automation_level",
                    "indent_title", "indent_description", "checklist_title", "test_procedure", "test_type",
                ):
                    if parsed.get(k) and isinstance(parsed.get(k), str):
                        merged[k] = parsed[k].strip()[:1800]
                if merged["cause_category"].upper() not in {"SYSTEM_IT", "PROCESS", "PEOPLE", "BC_VENDOR", "GOVERNANCE"}:
                    merged["cause_category"] = base["cause_category"]
                if merged["control_type"].upper() not in {"PREVENTIVE", "DETECTIVE", "CORRECTIVE"}:
                    merged["control_type"] = base["control_type"]
                if merged["automation_level"].upper() not in {"MANUAL", "SEMI_AUTOMATED", "AUTOMATED"}:
                    merged["automation_level"] = base["automation_level"]
                if merged["test_type"].upper() not in {"TOD", "TOE"}:
                    merged["test_type"] = "TOE"
                merged["source"] = f"LOCAL_LLM:{model_id}"
                return merged
    except Exception:
        return base
    return base
