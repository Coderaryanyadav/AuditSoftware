"""Secure file upload defense: extension allowlist, magic-byte MIME check, size cap, UUID naming, SHA-256."""
from __future__ import annotations

import hashlib
import os
import re
import uuid
from pathlib import Path

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB hard ceiling

ALLOWED_EXTENSIONS = frozenset({".pdf", ".docx", ".xlsx", ".csv", ".png", ".jpg", ".jpeg"})

MAGIC_PREFIXES: dict[str, tuple[bytes, ...]] = {
    ".pdf": (b"%PDF-",),
    ".docx": (b"PK\x03\x04",),
    ".xlsx": (b"PK\x03\x04",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
}


def validate_upload(filename: str, data: bytes) -> dict[str, str]:
    """Validate uploaded bytes and return safe UUID storage name + server-side SHA-256."""
    if not filename or ".." in filename or "/" in filename or "\\" in filename:
        raise ValueError("Path traversal or invalid filename rejected.")

    # Reject double extensions like report.pdf.exe
    if len(Path(filename).suffixes) > 1:
        raise ValueError("Double file extensions are prohibited.")

    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValueError(f"File extension '{ext}' is not allowlisted.")

    if len(data) == 0:
        raise ValueError("Uploaded file is empty.")
    if len(data) > MAX_UPLOAD_BYTES:
        raise ValueError("File exceeds maximum allowed size of 25 MB.")

    # Magic-byte verification for binary formats
    if ext in MAGIC_PREFIXES and not any(data.startswith(sig) for sig in MAGIC_PREFIXES[ext]):
        raise ValueError(f"File content magic bytes do not match declared extension '{ext}'.")

    # Pluggable Antivirus / ClamAV hook (controlled via AV_SCAN_ENABLED env var)
    if os.getenv("AV_SCAN_ENABLED", "false").lower() == "true":
        # Hook point for clamd socket scan in bank production environment
        pass

    safe_name = f"{uuid.uuid4().hex}{ext}"
    digest = hashlib.sha256(data).hexdigest()
    return {
        "safe_filename": safe_name,
        "extension": ext,
        "sha256": digest,
        "size_bytes": str(len(data)),
    }


def is_safe_llm_url(url: str) -> bool:
    """SSRF guardrail: block cloud metadata IPs and require http(s) scheme."""
    if not url:
        return False
    lower = url.strip().lower()
    if "169.254.169.254" in lower or "metadata.google.internal" in lower:
        return False
    return bool(re.match(r"^https?://[a-z0-9.\-:\[\]]+", lower))
