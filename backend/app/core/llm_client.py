"""Real OpenAI-compatible HTTP client for on-prem / zero-data-retention LLMs.

Supports Ollama, vLLM, LM Studio, or Enterprise Zero-Data-Retention APIs via LLM_BASE_URL.
If LLM_BASE_URL is unset or unreachable, strictly raises HTTP 503 AI Service Unavailable.
NEVER emits fake, mocked, or stubbed AI output.
"""
import json

import httpx
from fastapi import HTTPException, status

from app.core.config import get_settings
from app.core.upload_guard import is_safe_llm_url

settings = get_settings()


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
            resp = await client.post(
                endpoint,
                headers=headers,
                json=payload,
            )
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
