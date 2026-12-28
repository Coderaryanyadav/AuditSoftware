"""Grounded Regulatory Circular Analyzer for PRAMAAN Library.

Extracts multi-line clauses cleanly from uploaded PDF/DOCX documents, auto-tags
Chapter V domains [A]–[Z], computes duplicate similarity against existing Library
controls, and generates strictly grounded STD/CAU/RSK/CTR/IND/CHK suggestions.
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
    ("GOVERNANCE", ("board", "committee", "acb", "policy", "approval", "oversight", "charter", "governance", "review annually", "reporting")),
]

_DOMAIN_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("A", ("asset inventory", "information asset", "hardware inventory", "software inventory")),
    ("B", ("data leak", "dlp", "data loss", "exfiltration")),
    ("C", ("data migration", "legacy migration", "cutover")),
    ("D", ("unauthorised software", "unauthorized software", "whitelisting", "application control")),
    ("E", ("physical", "environmental", "data centre", "data center", "biometric", "cctv", "ups")),
    ("F", ("capacity", "bandwidth", "utilisation", "utilization")),
    ("G", ("patch", "vulnerability", "hardening", "baseline config")),
    ("H", ("network segment", "firewall", "dmz", "vlan", "ids", "ips")),
    ("I", ("privileged", "admin access", "pam", "access management", "iam", "mfa")),
    ("J", ("siem", "log retention", "event log", "security monitoring")),
    ("K", ("malware", "antivirus", "edr", "ransomware")),
    ("L", ("encryption", "cryptograph", "tls", "key management", "hsm")),
    ("M", ("backup", "disaster recovery", "rto", "rpo", "tabletop", "bcp", "crisis simulation")),
    ("N", ("incident response", "cert-in", "csirt", "breach notification")),
    ("O", ("vendor", "third-party", "outsourc", "sla")),
    ("P", ("api ", "digital payment", "upi", "imps", "mobile banking", "internet banking")),
    ("Q", ("awareness", "phishing", "training", "cyber hygiene")),
    ("R", ("change management", "sdlc", "secure coding", "uat", "source code")),
    ("S", ("soc", "security operations", "threat intelligence", "24x7")),
    ("T", ("penetration test", "vapt", "red team", "vulnerability assessment")),
    ("U", ("email", "dmarc", "spf", "dkim", "spoofing")),
    ("V", ("remote access", "vpn", "work from home", "wfh")),
    ("W", ("cloud", "saas", "iaas", "paas")),
    ("X", ("database", "sql", "db audit", "masking")),
    ("Y", ("audit trail", "forensic", "compliance", "board reporting")),
    ("Z", ("crisis", "tabletop", "lessons learned", "resilience")),
]

_STOPWORDS = frozenset({"the", "and", "for", "with", "that", "this", "from", "are", "was", "shall", "must", "have", "been", "into", "their", "will", "banks", "bank"})


def _guess_category(text: str) -> str:
    low = (text or "").lower()
    for cat, kws in _CATEGORY_KEYWORDS:
        if any(k in low for k in kws):
            return cat
    return "PROCESS"


def _guess_domain(text: str) -> str:
    low = (text or "").lower()
    for code, kws in _DOMAIN_KEYWORDS:
        if any(k in low for k in kws):
            return code
    return "Y"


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


def group_clauses(raw_lines: list[str], max_clauses: int = 60) -> list[tuple[str, str]]:
    """Group wrapped multi-line PDF/DOCX lines into coherent numbered clauses."""
    clause_start_re = re.compile(
        r"^(?:(?:Clause|Para|Paragraph|Section)\s+)?([0-9]+(?:\.[0-9A-Za-z]+){0,3})[\).:\s]+(.+)$",
        flags=re.IGNORECASE,
    )
    grouped: list[tuple[str, str]] = []
    cur_no: str | None = None
    cur_parts: list[str] = []

    def _flush() -> None:
        nonlocal cur_no, cur_parts
        if cur_parts:
            text = re.sub(r"\s+", " ", " ".join(cur_parts)).strip()
            if len(text) >= 24:
                cno = (cur_no or f"C-{len(grouped) + 1}")[:60]
                grouped.append((cno, text[:2000]))
        cur_no = None
        cur_parts = []

    for ln in raw_lines:
        s = (ln or "").strip()
        if not s:
            if cur_parts and len(" ".join(cur_parts)) >= 80:
                _flush()
            continue
        m = clause_start_re.match(s)
        if m and len(m.group(1)) <= 12:
            _flush()
            cur_no = m.group(1)
            cur_parts = [m.group(2).strip()]
        else:
            if cur_parts:
                cur_parts.append(s)
                if len(" ".join(cur_parts)) >= 480 or s.endswith("."):
                    if len(" ".join(cur_parts)) >= 110:
                        _flush()
            else:
                cur_parts = [s]
        if len(grouped) >= max_clauses:
            break
    _flush()
    return grouped[:max_clauses]


def compute_similarity_score(req_text: str, existing_controls: list[tuple[str, str]]) -> tuple[int, str | None]:
    """Return (0-100 integer Jaccard-weighted similarity, best matching CTR display_id)."""
    q_toks = {t for t in re.findall(r"[a-z0-9]{4,}", (req_text or "").lower()) if t not in _STOPWORDS}
    if not q_toks or not existing_controls:
        return 0, None
    best_pct = 0
    best_ref: str | None = None
    for did, title in existing_controls:
        c_toks = {t for t in re.findall(r"[a-z0-9]{4,}", (title or "").lower()) if t not in _STOPWORDS}
        if not c_toks:
            continue
        overlap = len(q_toks & c_toks)
        if overlap == 0:
            continue
        pct = min(99, (overlap * 100) // max(1, min(len(q_toks), len(c_toks))))
        if pct > best_pct:
            best_pct = pct
            best_ref = did
    return best_pct, best_ref


def _deterministic_crcic(framework_name: str, clause_number: str, req_text: str) -> dict[str, Any]:
    clean = re.sub(r"\s+", " ", req_text).strip()
    cat = _guess_category(clean)
    domain = _guess_domain(clean)
    ctype = _guess_control_type(clean)
    auto = _guess_automation(clean)
    topic = _short(clean, 85)
    clause_label = f"{framework_name} · Clause {clause_number}"

    return {
        "source": "DETERMINISTIC_EXTRACTION",
        "domain_code": domain,
        "verbatim_quote": clean[:600],
        "clause_title": _short(f"[{domain}] {clause_number}: {topic}", 120),
        "cause_title": _short(f"[{domain}] Non-compliance with {clause_number}: {topic}", 220),
        "cause_category": cat,
        "risk_event": _short(f"[{domain}] Failure to implement {clause_label}: {topic}", 450),
        "potential_consequence": _short(
            f"Regulatory non-compliance, operational/control breakdown, or audit exposure under {framework_name}",
            450,
        ),
        "control_title": _short(f"[{domain}] Control for {clause_number}: {topic}", 220),
        "control_description": _short(f"Enforce and verify requirement stated in {clause_label}: {clean}", 1800),
        "control_type": ctype,
        "automation_level": auto,
        "indent_title": _short(f"[{domain}] Evidence for {clause_number}: {topic}", 220),
        "indent_description": _short(
            f"Provide policy/procedure extract, system configuration or execution evidence demonstrating compliance with {clause_label}.",
            1800,
        ),
        "checklist_title": _short(f"[{domain}] Verify {clause_number}: {topic}", 220),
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
                    "(SYSTEM_IT, PROCESS, PEOPLE, BC_VENDOR, GOVERNANCE), risk_event, potential_consequence, "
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
