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
            while not reply.endswith(b"\0") and len(reply) < 4096:
                part = sock.recv(4096 - len(reply))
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

    # OOXML / ZIP central-directory & zip-bomb verification for .docx and .xlsx
    if ext in (".docx", ".xlsx"):
        import io
        import zipfile

        try:
            with zipfile.ZipFile(io.BytesIO(data)) as zf:
                names = set(zf.namelist())
                if "[Content_Types].xml" not in names:
                    raise ValueError(f"Uploaded '{ext}' archive is missing [Content_Types].xml.")
                expected_part = "word/document.xml" if ext == ".docx" else "xl/workbook.xml"
                if expected_part not in names:
                    raise ValueError(f"Uploaded '{ext}' archive is missing {expected_part}.")
                if sum(info.file_size for info in zf.infolist()) > 100 * 1024 * 1024:
                    raise ValueError(f"Uploaded '{ext}' exceeds 100 MB uncompressed limit (zip-bomb guard).")
        except zipfile.BadZipFile as exc:
            raise ValueError(f"File content is not a valid OOXML/ZIP archive for '{ext}'.") from exc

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
    """SSRF guardrail: require http(s), optional LLM_ALLOWED_HOSTS allowlist, block metadata/reserved/private IPs on remote hosts, and fail closed on DNS errors."""
    if not url:
        return False
    parsed = urlparse(url.strip())
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        return False
    host = parsed.hostname.strip().lower()
    blocked_ips = {"169.254.169.254", "169.254.170.2", "100.100.100.200"}

    # Optional strict host allowlist from environment (comma-separated)
    allowed_env = os.getenv("LLM_ALLOWED_HOSTS", "").strip()
    if allowed_env:
        allowset = {h.strip().lower() for h in allowed_env.split(",") if h.strip()}
        if host not in allowset:
            return False

    app_env = os.getenv("APP_ENV", "production").strip().lower()
    is_local_env = app_env in ("development", "dev", "local", "test")

    # Explicitly allow Docker's host bridge and loopback only in local dev environments
    is_local_dev_host = host in ("host.docker.internal", "127.0.0.1", "localhost")
    if host == "host.docker.internal" and is_local_env:
        return True
    if host in ("metadata.google.internal", *blocked_ips) or host.endswith(".internal"):
        return False

    def _is_ip_allowed(ip_obj: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
        if isinstance(ip_obj, ipaddress.IPv6Address) and ip_obj.ipv4_mapped is not None:
            ip_obj = ip_obj.ipv4_mapped
        if str(ip_obj) in blocked_ips:
            return False
        if ip_obj.is_link_local or ip_obj.is_multicast or ip_obj.is_unspecified or ip_obj.is_reserved:
            return False
        if not is_local_env and (ip_obj.is_private or ip_obj.is_loopback):
            return False
        return True

    try:
        return _is_ip_allowed(ipaddress.ip_address(host))
    except ValueError:
        # Handle decimal/hex obfuscated IPv4 literals like 0xa9fea9fe or 2852039166
        try:
            ip_int = int(host, 0)
            return _is_ip_allowed(ipaddress.ip_address(ip_int))
        except ValueError:
            pass

    if is_local_dev_host and is_local_env:
        return True

    # Resolve DNS to guard against metadata / link-local / private DNS aliases (fail closed in non-local envs)
    try:
        infos = socket.getaddrinfo(host, parsed.port or (443 if parsed.scheme == "https" else 80), proto=socket.IPPROTO_TCP)
        for info in infos:
            addr = info[4][0]
            try:
                if not _is_ip_allowed(ipaddress.ip_address(addr)):
                    return False
            except ValueError:
                return False
    except OSError:
        return is_local_env
    return True


def save_upload_atomic(raw: bytes, meta: dict[str, str], *, scope_type: str, record_id: str) -> str | None:
    """Atomically write validated upload bytes inside UPLOAD_DIR (mkstemp + fsync + replace) and seal in Evidence Vault."""
    import logging
    import tempfile

    upload_dir = Path(os.getenv("UPLOAD_DIR", "/app/uploads")).resolve()
    upload_dir.mkdir(parents=True, exist_ok=True)
    dest = (upload_dir / Path(meta["safe_filename"]).name).resolve()
    if dest.parent != upload_dir:
        raise ValueError("Invalid upload destination path.")
    fd, tmp_name = tempfile.mkstemp(dir=str(upload_dir), suffix=".tmp")
    try:
        os.write(fd, raw)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp_name, dest)

    try:
        from app.core.evidence_vault import seal_artifact

        return seal_artifact(raw, scope_type=scope_type, record_id=record_id).get("vault_algo")
    except Exception as exc:
        logging.getLogger(__name__).warning("Evidence vault seal skipped for %s/%s: %s", scope_type, record_id, exc)
        return None
