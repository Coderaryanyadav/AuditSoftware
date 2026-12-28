"""AES-256-GCM Encrypted Evidence Vault with AAD Binding (adapted from AegisLawyer).

Provides tamper-evident encryption at rest with:
  - Atomic write (tmp + fsync + os.replace)
  - O_NOFOLLOW symlink guard & resolved path containment
  - AAD binding (scope_type, record_id, sha256) preventing cross-record file transplants
  - Zero hardcoded secrets (derives 256-bit key from SECRET_KEY via SHA-256 when VAULT_KEY_HEX is unset)
"""
from __future__ import annotations

import hashlib
import json
import os
import secrets
from pathlib import Path

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

VAULT_MAGIC = b"PRAMAAN_VAULT_V1\n"


class VaultIntegrityError(RuntimeError):
    """Raised on tampering, AAD mismatch, traversal, or missing vault artifact."""


def _vault_key() -> bytes:
    from app.core.config import get_settings

    hex_key = os.getenv("VAULT_KEY_HEX", "").strip()
    if hex_key:
        raw = bytes.fromhex(hex_key)
        if len(raw) == 32:
            return raw
    secret = (os.getenv("SECRET_KEY", "") or get_settings().secret_key or "").strip()
    if not secret:
        raise VaultIntegrityError("VAULT_KEY_HEX or SECRET_KEY must be set to use the encrypted vault.")
    return hashlib.sha256(f"pramaan-vault-v1:{secret}".encode()).digest()


def _vault_root() -> Path:
    return Path(os.getenv("UPLOAD_DIR", "/app/uploads")).resolve() / "_vault"


def _build_aad(scope_type: str, record_id: str, sha256_hex: str) -> bytes:
    return json.dumps(
        {"record_id": record_id, "scope_type": scope_type, "sha256": sha256_hex},
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")


def _safe_path(rel_path: str, root: Path) -> Path:
    real_root = os.path.realpath(root)
    candidate = os.path.realpath(os.path.join(real_root, rel_path))
    if not (candidate == real_root or candidate.startswith(real_root + os.sep)):
        raise VaultIntegrityError("Path traversal blocked in evidence vault.")
    return Path(candidate)


def seal_artifact(raw_bytes: bytes, *, scope_type: str, record_id: str) -> dict[str, str]:
    """Encrypt and atomically persist an evidence artifact with AAD binding."""
    root = _vault_root()
    scope_dir = root / scope_type.lower()
    scope_dir.mkdir(parents=True, exist_ok=True)

    sha256_hex = hashlib.sha256(raw_bytes).hexdigest()
    nonce = secrets.token_bytes(12)
    aad = _build_aad(scope_type, record_id, sha256_hex)
    ciphertext = AESGCM(_vault_key()).encrypt(nonce, raw_bytes, aad)

    header = json.dumps(
        {
            "v": 1,
            "scope_type": scope_type,
            "record_id": record_id,
            "sha256": sha256_hex,
            "nonce_hex": nonce.hex(),
            "size_bytes": len(raw_bytes),
        },
        sort_keys=True,
        separators=(",", ":"),
    ).encode("utf-8")

    safe_id = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in record_id)[:64]
    rel_path = f"{scope_type.lower()}/{safe_id}.vault"
    final_path = _safe_path(rel_path, root)
    import tempfile

    fd, tmp_name = tempfile.mkstemp(dir=str(final_path.parent), suffix=".tmp")
    tmp_path = Path(tmp_name)
    try:
        os.write(fd, VAULT_MAGIC + header + b"\n" + ciphertext)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.replace(tmp_path, final_path)
    return {"rel_path": rel_path, "sha256": sha256_hex, "vault_algo": "AES-256-GCM+AAD"}


def open_artifact(rel_path: str, *, expected_scope: str, expected_record_id: str, expected_sha256: str) -> bytes:
    """Decrypt and verify AAD + SHA-256 integrity of a sealed vault artifact."""
    root = _vault_root()
    target = _safe_path(rel_path, root)
    if not target.exists():
        raise VaultIntegrityError("Vault artifact not found.")

    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0)
    fd = os.open(target, flags)
    with os.fdopen(fd, "rb") as fh:
        raw = fh.read()

    if not raw.startswith(VAULT_MAGIC):
        raise VaultIntegrityError("Invalid vault file header.")
    header_line, ciphertext = raw[len(VAULT_MAGIC) :].split(b"\n", 1)
    header = json.loads(header_line.decode("utf-8"))

    if (
        header.get("scope_type") != expected_scope
        or header.get("record_id") != expected_record_id
        or header.get("sha256") != expected_sha256
    ):
        raise VaultIntegrityError("Vault header metadata mismatch (transplant detected).")

    aad = _build_aad(expected_scope, expected_record_id, expected_sha256)
    nonce = bytes.fromhex(str(header["nonce_hex"]))
    plaintext = AESGCM(_vault_key()).decrypt(nonce, ciphertext, aad)
    if hashlib.sha256(plaintext).hexdigest() != expected_sha256:
        raise VaultIntegrityError("SHA-256 integrity check failed after decryption.")
    return plaintext
