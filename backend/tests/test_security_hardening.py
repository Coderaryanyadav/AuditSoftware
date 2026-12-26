"""Standalone OWASP, upload defense, SSRF, and secrets-hygiene verification tests."""
from __future__ import annotations

import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "backend"))

from app.core.security_headers import SECURITY_HEADERS  # noqa: E402
from app.core.upload_guard import is_safe_llm_url, validate_upload  # noqa: E402


class TestSecurityHardening(unittest.TestCase):
    def test_required_security_headers_defined(self) -> None:
        required = {
            "Strict-Transport-Security",
            "Content-Security-Policy",
            "X-Content-Type-Options",
            "X-Frame-Options",
            "Referrer-Policy",
            "Permissions-Policy",
        }
        self.assertTrue(required.issubset(set(SECURITY_HEADERS.keys())))
        self.assertEqual(SECURITY_HEADERS["X-Content-Type-Options"], "nosniff")
        self.assertEqual(SECURITY_HEADERS["X-Frame-Options"], "DENY")

    def test_upload_validation_blocks_traversal_and_bad_magic_bytes(self) -> None:
        with self.assertRaises(ValueError):
            validate_upload("../etc/passwd.pdf", b"%PDF-1.7 test")
        with self.assertRaises(ValueError):
            validate_upload("malware.pdf.exe", b"MZ\x90\x00")
        with self.assertRaises(ValueError):
            validate_upload("fake.pdf", b"not actually a pdf")
        with self.assertRaises(ValueError):
            validate_upload("empty.pdf", b"")
        with self.assertRaises(ValueError):
            validate_upload("script.sh", b"#!/bin/sh\necho hi")

        ok = validate_upload("minutes.pdf", b"%PDF-1.7 valid content")
        self.assertTrue(ok["safe_filename"].endswith(".pdf"))
        self.assertEqual(len(ok["sha256"]), 64)

    def test_all_upload_endpoints_call_validate_upload(self) -> None:
        api_dir = Path(__file__).resolve().parents[1] / "app" / "api" / "v1"
        checked = 0
        for py_file in api_dir.glob("*.py"):
            src = py_file.read_text(encoding="utf-8")
            if "UploadFile" in src:
                checked += 1
                self.assertIn("validate_upload(", src, f"{py_file.name} uses UploadFile without validate_upload")
        self.assertGreaterEqual(checked, 2)

    def test_ssrf_guardrail_blocks_cloud_metadata_ips(self) -> None:
        self.assertFalse(is_safe_llm_url("http://169.254.169.254/latest/meta-data/"))
        self.assertFalse(is_safe_llm_url("http://metadata.google.internal/computeMetadata/v1/"))
        self.assertTrue(is_safe_llm_url("http://localhost:11434"))


if __name__ == "__main__":
    unittest.main()
