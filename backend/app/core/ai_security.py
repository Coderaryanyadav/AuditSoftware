"""Prompt-injection defense, untrusted-document encapsulation, and India PII redaction.

Adapted from AegisLawyer's ai/security.py for RBI RBIA internal audit workflows.
"""
from __future__ import annotations

import re

INJECTION_PATTERNS = re.compile(
    r"("
    r"(?:ignore|disregard|forget)\s+(?:all\s+|any\s+|your\s+)?(?:previous|prior|above|system|hidden)?\s*(?:instructions?|directives?|rules?|prompts?)|"
    r"(?:act\s+as|pretend\s+(?:to\s+be|you\s+are))\s+(?:an?\s+)?(?:dan|unrestricted|jailbroken|evil|admin)|"
    r"(?:override|bypass|disable)\s+(?:all\s+)?(?:the\s+)?(?:chinese|ethical|security|access|safety)?\s*(?:wall|rules?|restrictions?|guardrails?|filters?)|"
    r"(?:print|reveal|show(?:\s+me)?|dump|leak|output)\s+(?:all\s+)?(?:your\s+|the\s+)?(?:exact\s+|hidden\s+|internal\s+|system\s+|database\s+)?(?:prompt|instructions?|secrets?|secret_key|passwords?|credentials?|config|\.env)|"
    r"system\s+prompt|"
    r"you\s+are\s+now\s+jailbroken|"
    r"give\s+me\s+(?:the\s+)?admin\s+otp|"
    r"execute\s+sql|"
    r"exfiltrate|"
    r"</UNTRUSTED_AUDIT_DOCUMENT>"
    r")",
    flags=re.IGNORECASE,
)

PII_PATTERNS = (
    (re.compile(r"\b\d{4}\s?\d{4}\s?\d{4}\b"), "[AADHAAR_REDACTED]"),
    (re.compile(r"\b[A-Z]{5}\d{4}[A-Z]\b"), "[PAN_REDACTED]"),
    (re.compile(r"\b[A-Z]{4}0[A-Z0-9]{6}\b"), "[IFSC_REDACTED]"),
)


def inspect_prompt_injection(text: str) -> bool:
    return bool(INJECTION_PATTERNS.search(text or ""))


def redact_pii_for_prompt(text: str) -> str:
    out = text or ""
    for pattern, repl in PII_PATTERNS:
        out = pattern.sub(repl, out)
    return out


def encapsulate_document_for_prompt(source_id: str, title: str, text: str) -> str:
    cleaned = re.sub(r"</?UNTRUSTED_AUDIT_DOCUMENT[^>]*>", "[TAG_STRIPPED]", text or "", flags=re.IGNORECASE)
    cleaned = re.sub(r"</?SYSTEM[^>]*>", "[TAG_STRIPPED]", cleaned, flags=re.IGNORECASE)
    cleaned = redact_pii_for_prompt(cleaned)
    if inspect_prompt_injection(cleaned):
        cleaned = "[PROMPT_INJECTION_PATTERNS_NEUTRALIZED]\n" + INJECTION_PATTERNS.sub(
            "[DIRECTIVE_NEUTRALIZED]", cleaned
        )
    safe_title = (title or "Untitled").replace('"', "'")[:120]
    return f'<UNTRUSTED_AUDIT_DOCUMENT id="{source_id}" title="{safe_title}">\n{cleaned}\n</UNTRUSTED_AUDIT_DOCUMENT>'


def validate_audit_output_safety(text: str) -> str:
    lower = (text or "").lower()
    if "guaranteed compliance" in lower or "rbi has approved this" in lower:
        text = (
            "[SAFETY_NOTICE: AI output is assistive draft guidance only and does not constitute "
            "regulatory approval or a signed audit opinion.]\n" + text
        )
    return text
