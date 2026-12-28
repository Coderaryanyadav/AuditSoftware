"""Local-first AI Provider client (LM Studio / Ollama / vLLM + Grounded Fallback).

Supports OpenAI-compatible HTTP endpoints via LLM_BASE_URL (SSRF-guarded).
For JSON drafting endpoints (`/draft-crcic`, `/refine-map`), preserves strict HTTP 503
when LLM_BASE_URL is unconfigured. For `/ai/ask` RAG Q&A, falls back transparently
to Aegis-style grounded deterministic synthesis (`pramaan-grounded-synthesizer-v1`).
"""
from __future__ import annotations

import json
import logging
import re
import shutil
import subprocess
from pathlib import Path
from typing import Any

import httpx
from fastapi import HTTPException, status

from app.core.ai_security import validate_audit_output_safety
from app.core.config import get_settings
from app.core.upload_guard import is_safe_llm_url

logger = logging.getLogger(__name__)
settings = get_settings()

_CITATION_TAG_RE = re.compile(r"\[([A-Z]{3}-\d{4}-\d{9}|[^\]]+\.pdf#p\d+|POLICY-v\d+)\]")
_EMBED_KEYWORDS = ("embed", "nomic-embed", "bge-", "minilm")
_ACTIVE_MODEL_OVERRIDE: str | None = None


async def list_available_chat_models() -> dict[str, Any]:
    """List installed/loaded local chat models (and embedding models separately)."""
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
    for base_url in _candidate_local_bases():
        if not is_safe_llm_url(base_url):
            continue
        endpoint = f"{base_url}/models" if base_url.endswith("/v1") else f"{base_url}/v1/models"
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                r = await client.get(endpoint, headers=headers)
                if r.status_code == 200:
                    chat, embed = _split_chat_and_embed_models(r.json().get("data", []))
                    return {
                        "endpoint": base_url,
                        "chat_models": chat,
                        "embedding_models": embed,
                        "active_model": _ACTIVE_MODEL_OVERRIDE or (chat[0] if chat else None),
                    }
        except Exception as exc:
            logger.debug("Model listing failed for %s: %s", base_url, exc)
            continue
    return {"endpoint": None, "chat_models": [], "embedding_models": [], "active_model": None}


def set_active_chat_model(model_id: str | None) -> str | None:
    global _ACTIVE_MODEL_OVERRIDE
    _ACTIVE_MODEL_OVERRIDE = model_id.strip() if model_id and model_id.strip() else None
    return _ACTIVE_MODEL_OVERRIDE


def _candidate_local_bases() -> list[str]:
    configured = (settings.llm_base_url or "").rstrip("/")
    bases: list[str] = []
    if configured:
        bases.append(configured)
    for b in (
        "http://host.docker.internal:1234/v1",
        "http://127.0.0.1:1234/v1",
        "http://host.docker.internal:11434/v1",
        "http://127.0.0.1:11434/v1",
    ):
        if b not in bases:
            bases.append(b)
    return bases


def _split_chat_and_embed_models(models_data: list[dict[str, Any]]) -> tuple[list[str], list[str]]:
    chat: list[str] = []
    embed: list[str] = []
    for m in models_data:
        mid = str(m.get("id") or "").strip()
        if not mid:
            continue
        if any(k in mid.lower() for k in _EMBED_KEYWORDS):
            embed.append(mid)
        else:
            chat.append(mid)
    return chat, embed


def _find_lms_cli() -> str | None:
    found = shutil.which("lms")
    if found:
        return found
    for candidate in (
        Path.home() / ".lmstudio" / "bin" / "lms",
        Path("/Applications/LM Studio.app/Contents/Resources/app/.webpack/lms"),
    ):
        if candidate.exists():
            return str(candidate)
    return None


async def check_llm_status() -> dict[str, object]:
    """Probe configured LLM_BASE_URL or local LM Studio/Ollama ports for a live chat LLM."""
    headers = {"Authorization": f"Bearer {settings.llm_api_key}"} if settings.llm_api_key else {}
    embed_only_seen: list[str] = []
    reachable_endpoint: str | None = None

    for base_url in _candidate_local_bases():
        if not is_safe_llm_url(base_url):
            continue
        endpoint = f"{base_url}/models" if base_url.endswith("/v1") else f"{base_url}/v1/models"
        try:
            async with httpx.AsyncClient(timeout=1.5) as client:
                r = await client.get(endpoint, headers=headers)
                if r.status_code != 200:
                    continue
                reachable_endpoint = base_url
                chat_models, embed_models = _split_chat_and_embed_models(r.json().get("data", []))
                if chat_models:
                    preferred = _ACTIVE_MODEL_OVERRIDE or settings.llm_model
                    selected = preferred if (preferred in chat_models) else chat_models[0]
                    return {
                        "llm_online": True,
                        "provider": f"local-llm:{selected}",
                        "model": selected,
                        "endpoint": base_url,
                        "status_message": f"Connected to local model `{selected}` at {base_url}.",
                    }
                embed_only_seen.extend(embed_models)
        except Exception as exc:
            logger.debug("Probe failed for %s: %s", base_url, exc)

    if reachable_endpoint and embed_only_seen:
        return {
            "llm_online": False,
            "provider": "pramaan-grounded-synthesizer-v2",
            "model": None,
            "endpoint": reachable_endpoint,
            "status_message": (
                f"LM Studio server is running at {reachable_endpoint}, but only embedding model(s) "
                f"({', '.join(dict.fromkeys(embed_only_seen))}) are loaded. Load a chat model (e.g. `lms get qwen2.5-7b-instruct`)."
            ),
        }

    return {
        "llm_online": False,
        "provider": "pramaan-grounded-synthesizer-v2",
        "model": None,
        "endpoint": None,
        "status_message": (
            "Local LLM offline. Running strictly in zero-hallucination Live DB + RBI RAG mode. "
            "Start LM Studio (or run ./run_docker_xyz.command) with a chat model loaded to get a green light."
        ),
    }


async def connect_local_llm() -> dict[str, object]:
    """Best-effort auto-start of LM Studio when running natively, then re-probe live endpoints."""
    lms = _find_lms_cli()
    if lms:
        try:
            subprocess.run([lms, "server", "start", "--port", "1234"], capture_output=True, text=True, timeout=15)  # noqa: S603
            ls = subprocess.run([lms, "ls", "--json"], capture_output=True, text=True, timeout=10)  # noqa: S603
            if ls.returncode == 0 and ls.stdout.strip():
                items = [
                    m for m in json.loads(ls.stdout)
                    if m.get("type") == "llm" and not any(k in str(m.get("modelKey", "")).lower() for k in _EMBED_KEYWORDS)
                ]
                if items:
                    items.sort(key=lambda m: int(m.get("sizeBytes") or 0), reverse=True)
                    key = str(items[0].get("modelKey") or items[0].get("path") or "")
                    if key:
                        subprocess.run([lms, "load", key, "-y"], capture_output=True, text=True, timeout=90)  # noqa: S603
        except Exception as exc:
            logger.debug("Auto-start via lms failed: %s", exc)
    return await check_llm_status()


def _compute_grounding_level(sources: list[dict[str, Any]]) -> str:
    if not sources:
        return "INSUFFICIENT"
    top_rel = max(int(s.get("relevance_pct", 0)) for s in sources)
    if any(s.get("exact_id_match") for s in sources) or (top_rel >= 75 and len(sources) >= 2):
        return "HIGH"
    if top_rel >= 45:
        return "MODERATE"
    return "LOW"


def _verify_llm_citations(answer: str, sources: list[dict[str, Any]]) -> tuple[str, list[str]]:
    """Flag any inline [REF] citations generated by an LLM that do not exist in retrieved sources."""
    allowed = {str(s.get("source_ref", "")) for s in sources}
    found = _CITATION_TAG_RE.findall(answer)
    unverified = sorted({ref for ref in found if ref not in allowed})
    if unverified:
        notice = (
            "\n\n> **Citation Check Warning:** The following reference(s) were mentioned by the model "
            f"but were not present in the verified retrieved sources: {', '.join(f'`{u}`' for u in unverified)}. "
            "Verify manually before relying on them."
        )
        return answer + notice, unverified
    return answer, []


def _deterministic_rag_synthesis(query: str, sources: list[dict[str, Any]]) -> str:
    """Produce a structured, ChatGPT-quality Markdown briefing strictly from verified sources."""
    if not sources:
        return (
            "### Insufficient Verified Data\n\n"
            f"I could not find any matching records in your indexed PRAMAAN database or RBI circulars for **\"{query}\"**.\n\n"
            "**What I refuse to do:** I will not guess, speculate, or invent facts outside verified project data.\n\n"
            "**Recommended Next Steps:**\n"
            "- Click **Re-Index Knowledge Base** if records or PDFs were recently added.\n"
            "- Try exact identifiers (e.g., `AUD-2026-000000001`, `OBS-2026-000000001`, `ENT-2026-000000002`).\n"
            "- Use broader domain terms (e.g., `CBS`, `KYC`, `digital payment`, `privileged accounts`, `policy`)."
        )

    grouped: dict[str, list[dict[str, Any]]] = {}
    for s in sources:
        grouped.setdefault(str(s["source_type"]), []).append(s)

    primary = sources[0]
    source_summary = ", ".join(
        f"**{len(v)}** {k.replace('_', ' ')}" for k, v in grouped.items()
    )

    lines: list[str] = [
        "### Executive Summary",
        (
            f"For **\"{query}\"**, PRAMAAN verified **{len(sources)}** matching record(s) "
            f"({source_summary}) directly from your indexed database and RBI circulars. "
            f"Top match: **[{primary.get('citation_num', 1)}]** `{primary['source_ref']}` — "
            f"**{primary['title']}** ({primary.get('origin', primary['source_type'])})."
        ),
        "",
        "### Evidence Breakdown (Strictly Verified Excerpts)",
    ]

    for stype, items in grouped.items():
        label = stype.replace("_", " ").title()
        lines.append(f"\n**{label} ({len(items)})**")
        for it in items:
            cnum = it.get("citation_num", "?")
            rel = it.get("relevance_pct", 0)
            origin = it.get("origin", stype)
            excerpt = str(it["excerpt"]).replace("\n", " ").strip()
            lines.append(f"- **[{cnum}]** `{it['source_ref']}` — **{it['title']}** ({origin}, {rel}% match): {excerpt}")

    lines.extend([
        "",
        "### Source Provenance Table",
        "| # | Reference | Where It Comes From | Match | Matched Terms |",
        "| --- | --- | --- | --- | --- |",
    ])
    for it in sources:
        terms = ", ".join(it.get("matched_terms") or []) or "exact/stem"
        lines.append(
            f"| [{it.get('citation_num', '?')}] | `{it['source_ref']}` | "
            f"{it.get('origin', it['source_type'])} | {it.get('relevance_pct', 0)}% | {terms} |"
        )

    lines.extend([
        "",
        "### Accuracy & Verification Checklist",
        "- Every quote above is copied verbatim from PostgreSQL / RBI PDFs — **zero invented facts**.",
        "- Cross-check regulatory PDF page numbers directly against the original circular before citing in an ACB/Board report.",
        "- _Engine: `pramaan-grounded-synthesizer-v2` (100% local, zero cloud egress). Connect LM Studio or Ollama via `LLM_BASE_URL` for conversational synthesis with automatic citation checking._",
    ])

    return validate_audit_output_safety("\n".join(lines))


async def generate_rag_answer(
    query: str,
    sources: list[dict[str, Any]],
    *,
    compressed_context: str = "",
    recent_messages: list[dict[str, str]] | None = None,
) -> tuple[str, str, str, list[str]]:
    """Return (answer_markdown, provider_label, grounding_level, unverified_citations)."""
    grounding = _compute_grounding_level(sources)
    if not sources:
        return _deterministic_rag_synthesis(query, sources), "pramaan-grounded-synthesizer-v2", grounding, []

    status_info = await check_llm_status()
    if status_info.get("llm_online") and status_info.get("endpoint") and status_info.get("model"):
        base_url = str(status_info["endpoint"]).rstrip("/")
        model_id = str(status_info["model"])
        context_block = "\n\n".join(
            f"[{s.get('citation_num', i + 1)}] ({s.get('origin', s['source_type'])} | {s['source_ref']}) "
            f"{s['title']}\n{s['excerpt']}"
            for i, s in enumerate(sources)
        )
        headers = {"Content-Type": "application/json"}
        if settings.llm_api_key:
            headers["Authorization"] = f"Bearer {settings.llm_api_key}"

        sys_prompt = (
            "You are PRAMAAN, an internal audit AI assistant for Indian banks. "
            "Answer in clean, ChatGPT-quality Markdown with these exact sections:\n"
            "### Executive Summary\n"
            "### Evidence & Verbatim Quotes\n"
            "### Source Provenance\n"
            "### Verification & Limitations\n\n"
            "STRICT ZERO-HALLUCINATION RULES:\n"
            "1. Use ONLY facts explicitly present inside <UNTRUSTED_AUDIT_DOCUMENT>. NEVER use outside knowledge.\n"
            "2. Quote the exact text from the PDF or database record and cite it inline using [SOURCE_REF].\n"
            "3. If a detail is NOT in the provided sources, say: 'Not present in retrieved PRAMAAN/RBI records.'\n"
            "4. Never invent dates, INR amounts, circular clauses, or regulatory approvals."
        )
        if compressed_context:
            sys_prompt += f"\n\n<CONVERSATION_MEMORY>\n{compressed_context}\n</CONVERSATION_MEMORY>"

        messages: list[dict[str, str]] = [{"role": "system", "content": sys_prompt}]
        for m in (recent_messages or [])[-8:]:
            messages.append({"role": m["role"], "content": m["content"]})
        messages.append({
            "role": "user",
            "content": f"Question: {query}\n\n<UNTRUSTED_AUDIT_DOCUMENT>\n{context_block}\n</UNTRUSTED_AUDIT_DOCUMENT>",
        })

        payload = {"model": model_id, "temperature": 0.0, "messages": messages}
        endpoint = f"{base_url}/chat/completions" if base_url.endswith("/v1") else f"{base_url}/v1/chat/completions"
        try:
            async with httpx.AsyncClient(timeout=min(settings.llm_timeout_seconds, 60)) as client:
                r = await client.post(endpoint, headers=headers, json=payload)
                r.raise_for_status()
                raw_content = str(r.json()["choices"][0]["message"]["content"])
                verified_content, unverified = _verify_llm_citations(raw_content, sources)
                return validate_audit_output_safety(verified_content), f"local-llm:{model_id}", grounding, unverified
        except Exception as exc:
            logger.warning("Local LLM generation failed, falling back to grounded synthesizer: %s", exc)

    return _deterministic_rag_synthesis(query, sources), "pramaan-grounded-synthesizer-v2", grounding, []


async def invoke_llm_json(system_prompt: str, user_prompt: str) -> dict:
    base_url = (settings.llm_base_url or "").rstrip("/")
    if not base_url:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="AI Service Unavailable: LLM_BASE_URL is not configured in environment.",
        )
    if not is_safe_llm_url(base_url):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Blocked unsafe LLM_BASE_URL (SSRF guardrail).",
        )

    headers = {"Content-Type": "application/json"}
    if settings.llm_api_key:
        headers["Authorization"] = f"Bearer {settings.llm_api_key}"

    payload = {
        "model": settings.llm_model,
        "temperature": 0,
        "response_format": {"type": "json_object"},
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
    }

    endpoint = f"{base_url}/chat/completions" if base_url.endswith("/v1") else f"{base_url}/v1/chat/completions"
    try:
        async with httpx.AsyncClient(timeout=settings.llm_timeout_seconds) as client:
            resp = await client.post(endpoint, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
            content = data["choices"][0]["message"]["content"]
            parsed = json.loads(content)
            if not isinstance(parsed, dict):
                raise HTTPException(
                    status_code=status.HTTP_502_BAD_GATEWAY,
                    detail="AI Service returned non-object JSON payload.",
                )
            return parsed
    except HTTPException:
        raise
    except (json.JSONDecodeError, KeyError, IndexError, TypeError) as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"AI Service returned malformed JSON response ({type(exc).__name__}).",
        ) from exc
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"AI Service Unavailable: Unable to reach LLM_BASE_URL ({type(exc).__name__}).",
        ) from exc
