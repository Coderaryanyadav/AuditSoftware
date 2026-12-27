"""Secure file upload defense: extension allowlist, magic-byte MIME check, size cap, UUID naming, SHA-256."""
from __future__ import annotations

import codecs
import hashlib
import ipaddress
import os
import socket
import struct
import uuid
from pathlib import Path
from urllib.parse import urlparse

MAX_UPLOAD_BYTES = 25 * 1024 * 1024  # 25 MB hard ceiling

ALLOWED_EXTENSIONS = frozenset({".pdf", ".docx", ".xlsx", ".csv", ".png", ".jpg", ".jpeg"})
DISALLOWED_EMBEDDED_EXTS = frozenset({".exe", ".dll", ".sh", ".bat", ".cmd", ".ps1", ".js", ".mjs", ".php", ".py", ".jsp"})

MAGIC_PREFIXES: dict[str, tuple[bytes, ...]] = {
    ".pdf": (b"%PDF-",),
    ".docx": (b"PK\x03\x04",),
    ".xlsx": (b"PK\x03\x04",),
    ".png": (b"\x89PNG\r\n\x1a\n",),
    ".jpg": (b"\xff\xd8\xff",),
    ".jpeg": (b"\xff\xd8\xff",),
}


def _clamd_scan(host: str, port: int, data: bytes) -> None:
    """Stream bytes to clamd (INSTREAM). Anything other than a clean reply rejects the file."""
    try:
        with socket.create_connection((host, port), timeout=30) as sock:
            sock.sendall(b"zINSTREAM\0")
            for i in range(0, len(data), 65536):
                chunk = data[i : i + 65536]
                sock.sendall(struct.pack("!I", len(chunk)) + chunk)
            sock.sendall(struct.pack("!I", 0))
            reply = b""
            while not reply.endswith(b"\0"):
                part = sock.recv(4096)
                if not part:
                    break
                reply += part
    except OSError as exc:
        raise ValueError("Antivirus scan unavailable (failing closed).") from exc
    if not reply.rstrip(b"\0\n").endswith(b"OK"):
        raise ValueError("File rejected by antivirus scan.")


def validate_upload(filename: str, data: bytes) -> dict[str, str]:
    """Validate uploaded bytes and return safe UUID storage name + server-side SHA-256."""
    if not filename or ".." in filename or "/" in filename or "\\" in filename or any(ord(ch) < 32 for ch in filename):
        raise ValueError("Path traversal, control characters, or invalid filename rejected.")

    suffixes = [s.lower() for s in Path(filename).suffixes]
    # Allow dots in legitimate filenames (e.g. RBI.2026.Circular.pdf) while blocking executable double extensions
    if any(s in DISALLOWED_EMBEDDED_EXTS for s in suffixes[:-1]):
        raise ValueError("Disallowed executable double file extension rejected.")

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

    # Text/binary guard for CSV uploads (block renamed executables)
    if ext == ".csv":
        if b"\x00" in data[:4096]:
            raise ValueError("CSV upload appears to contain binary data.")
        try:
            # A multi-byte character may straddle the 8 KB cut; only a complete file is "final".
            codecs.getincrementaldecoder("utf-8")().decode(data[:8192], final=len(data) <= 8192)
        except UnicodeDecodeError as exc:
            raise ValueError("CSV upload must be valid UTF-8 text.") from exc

    # Fail-closed Antivirus / ClamAV hook (controlled via AV_SCAN_ENABLED env var)
    if os.getenv("AV_SCAN_ENABLED", "false").lower() == "true":
        clamd_host = os.getenv("CLAMD_HOST", "").strip()
        if not clamd_host:
            raise ValueError("AV_SCAN_ENABLED=true but CLAMD_HOST is not configured (failing closed).")
        _clamd_scan(clamd_host, int(os.getenv("CLAMD_PORT", "3310")), data)

    safe_name = f"{uuid.uuid4().hex}{ext}"
    digest = hashlib.sha256(data).hexdigest()
    return {
        "safe_filename": safe_name,
        "extension": ext,
        "sha256": digest,
        "size_bytes": str(len(data)),
    }


def is_safe_llm_url(url: str) -> bool:
    """SSRF guardrail: require http(s) scheme and block cloud metadata / link-local IPs."""
    if not url:
        return False
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.strip().lower()
    if host in ("metadata.google.internal", "100.100.100.200", "169.254.170.2") or host.endswith(".internal"):
        return False
    try:
        ip = ipaddress.ip_address(host)
        if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
            return False
    except ValueError:
        # Handle decimal/hex obfuscated IPv4 literals like 0xa9fea9fe or 2852039166
        try:
            ip_int = int(host, 0)
            ip = ipaddress.ip_address(ip_int)
            if ip.is_link_local or ip.is_multicast or ip.is_unspecified:
                return False
        except ValueError:
            pass
    return True
