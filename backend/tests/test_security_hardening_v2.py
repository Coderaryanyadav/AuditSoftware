"""Pure-stdlib security hardening regression tests (Red-Team / VAPT Phase 2)."""
from __future__ import annotations

import ast
import importlib
import os
import sys
import unittest
from pathlib import Path
from unittest import mock

BACKEND_DIR = Path(__file__).resolve().parents[1]
REPO_ROOT = BACKEND_DIR.parent
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

_upload_guard = importlib.import_module("app.core.upload_guard")
is_safe_llm_url = _upload_guard.is_safe_llm_url
validate_upload = _upload_guard.validate_upload


def _load_security_headers() -> dict[str, str]:
    src = (BACKEND_DIR / "app" / "core" / "security_headers.py").read_text(encoding="utf-8")
    tree = ast.parse(src)
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name) and target.id == "SECURITY_HEADERS":
                    return ast.literal_eval(node.value)
    raise AssertionError("SECURITY_HEADERS dict not found in security_headers.py")


SECURITY_HEADERS = _load_security_headers()


class TestSecurityHeadersAndCSP(unittest.TestCase):
    def test_backend_security_headers_include_form_action_coop_corp(self) -> None:
        csp = SECURITY_HEADERS["Content-Security-Policy"]
        self.assertIn("form-action 'self'", csp)
        self.assertIn("frame-ancestors 'none'", csp)
        self.assertIn("object-src 'none'", csp)
        self.assertEqual(SECURITY_HEADERS["Cross-Origin-Opener-Policy"], "same-origin")
        self.assertEqual(SECURITY_HEADERS["Cross-Origin-Resource-Policy"], "same-site")

    def test_frontend_next_config_csp_includes_form_action_and_frame_ancestors(self) -> None:
        content = (REPO_ROOT / "frontend" / "next.config.mjs").read_text(encoding="utf-8")
        self.assertIn("form-action 'self'", content)
        self.assertIn("frame-ancestors 'none'", content)

    def test_middleware_sets_hsts_conditionally(self) -> None:
        content = (BACKEND_DIR / "app" / "core" / "security_headers.py").read_text(encoding="utf-8")
        self.assertIn('Strict-Transport-Security', content)
        self.assertIn("max-age=31536000; includeSubDomains", content)


class TestInfraAndDbWormHardening(unittest.TestCase):
    def test_docker_compose_drops_all_capabilities_on_app_services(self) -> None:
        content = (REPO_ROOT / "docker-compose.yml").read_text(encoding="utf-8")
        for svc in ("migrator:", "backend:", "frontend:"):
            self.assertIn(svc, content)
        self.assertGreaterEqual(content.count("cap_drop:"), 3)
        self.assertGreaterEqual(content.count("- ALL"), 3)

    def test_init_db_roles_revokes_create_and_audit_log_partition_mutations(self) -> None:
        sql = (REPO_ROOT / "ops" / "init_db_roles.sql").read_text(encoding="utf-8")
        self.assertIn("REVOKE CREATE ON SCHEMA public FROM PUBLIC", sql)
        self.assertIn("REVOKE CREATE ON SCHEMA public FROM rbia_app_runtime", sql)
        self.assertIn("ALTER DEFAULT PRIVILEGES FOR ROLE rbia_migrator", sql)
        self.assertIn("REVOKE UPDATE, DELETE, TRUNCATE ON TABLE", sql)
        self.assertIn("audit_logs", sql)


class TestAuthAndMagicLinkHardening(unittest.TestCase):
    def test_deps_fails_closed_when_portal_session_has_no_user_id(self) -> None:
        src = (BACKEND_DIR / "app" / "api" / "deps.py").read_text(encoding="utf-8")
        self.assertIn('if sess.session_tier == "PORTAL":', src)
        self.assertIn("if sess.user_id is None:", src)
        self.assertIn("HTTP_401_UNAUTHORIZED", src)

    def test_auth_magic_link_audit_lock_and_closed_guard(self) -> None:
        src = (BACKEND_DIR / "app" / "api" / "v1" / "auth.py").read_text(encoding="utf-8")
        otp_start = src.index("async def magic_request_otp(")
        otp_end = src.index("async def magic_verify_otp(")
        otp_block = src[otp_start:otp_end]
        self.assertIn("write_audit_log(", otp_block)
        self.assertIn('action_type="OTP_REQUEST"', otp_block)

        upload_start = src.index("async def magic_upload_evidence(")
        upload_end = src.index("async def magic_refine_map(")
        upload_block = src[upload_start:upload_end]
        self.assertIn(".with_for_update()", upload_block)

        refine_start = src.index("async def magic_refine_map(")
        refine_block = src[refine_start:]
        self.assertIn('act_row.status == "VERIFIED_CLOSED"', refine_block)
        self.assertIn('parent_obs.status == "VERIFIED_CLOSED"', refine_block)


class TestUploadAndSsrfGuards(unittest.TestCase):
    def test_validate_upload_blocks_path_traversal_double_ext_bad_magic_and_empty(self) -> None:
        with self.assertRaises(ValueError):
            validate_upload("../evil.pdf", b"%PDF-1.4\nbody")
        with self.assertRaises(ValueError):
            validate_upload("report.exe.pdf", b"%PDF-1.4\nbody")
        with self.assertRaises(ValueError):
            validate_upload("fake.pdf", b"NOT_A_PDF")
        with self.assertRaises(ValueError):
            validate_upload("empty.pdf", b"")

    def test_validate_upload_blocks_non_ooxml_zip_renamed_to_docx(self) -> None:
        with self.assertRaises(ValueError):
            validate_upload("evil.docx", b"PK\x03\x04not-a-real-zip")

    def test_is_safe_llm_url_blocks_metadata_ipv4_mapped_and_obfuscated_ips(self) -> None:
        with mock.patch.dict(os.environ, {"APP_ENV": "production", "LLM_ALLOWED_HOSTS": ""}, clear=False):
            for bad_url in (
                "http://169.254.169.254/latest/meta-data/",
                "http://[::ffff:169.254.169.254]/latest/meta-data/",
                "http://metadata.google.internal/computeMetadata/v1/",
                "http://0xa9fea9fe/latest/meta-data/",
                "http://2852039166/latest/meta-data/",
                "http://127.0.0.1:11434/api/generate",
                "http://host.docker.internal:11434/api/generate",
                "file:///etc/passwd",
            ):
                with self.subTest(bad_url=bad_url):
                    self.assertFalse(is_safe_llm_url(bad_url))


if __name__ == "__main__":
    unittest.main()
