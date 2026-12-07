"""Regression tests for the December 2026 security report's non-critical fixes.

Covers A2/A3/A4 (auth defaults and JWT secret), T2 (stored SSRF), T5
(webhook signatures), I1/I2 (tenant isolation), T8 (HSTS), T9 (non-root
container) and T10 (committed secrets in compose files).
"""

import os
import subprocess
import sys

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "backend"))


def _read(*parts):
    with open(os.path.join(REPO_ROOT, *parts), encoding="utf-8") as fh:
        return fh.read()


class TestA2A3AuthDefaults:
    def test_auth_required_defaults_true(self, monkeypatch):
        monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-32-bytes-minimum-000")
        monkeypatch.delenv("AUTH_REQUIRED", raising=False)
        import importlib
        import core.auth as auth

        importlib.reload(auth)
        assert auth.AUTH_REQUIRED is True

    def test_missing_jwt_secret_aborts(self):
        """Importing core.auth without JWT_SECRET_KEY must fail (A3)."""
        code = (
            "import sys; sys.path.insert(0, %r);"
            "import os; os.environ.pop('JWT_SECRET_KEY', None);"
            "import core.auth"
            % os.path.join(REPO_ROOT, "backend")
        )
        env = {k: v for k, v in os.environ.items() if k != "JWT_SECRET_KEY"}
        proc = subprocess.run(
            [sys.executable, "-c", code], capture_output=True, text=True, env=env
        )
        assert proc.returncode != 0
        assert "JWT_SECRET_KEY" in proc.stderr

    def test_short_jwt_secret_aborts(self):
        code = (
            "import sys; sys.path.insert(0, %r);"
            "import os; os.environ['JWT_SECRET_KEY'] = 'short';"
            "import core.auth"
            % os.path.join(REPO_ROOT, "backend")
        )
        proc = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True)
        assert proc.returncode != 0

    def test_no_handrolled_decoder(self):
        src = _read("backend", "core", "auth.py")
        assert "hand-rolled" not in src
        assert "signature_input" not in src


class TestT2StoredSSRF:
    def test_stream_requires_allowlisted_host(self):
        src = _read("backend", "api", "routes", "vobiz_recordings.py")
        fn = src[src.index("def stream_vobiz_audio_url"):]
        assert "is_allowed_recording_url" in fn
        assert "follow_redirects=False" in fn

    def test_download_uses_allowlist_not_substring(self):
        src = _read("backend", "api", "routes", "dashboard_api.py")
        fn = src[src.index("def api_call_download"):]
        assert "is_allowed_recording_url" in fn
        assert '"vobiz.ai" in rec_url' not in fn


class TestT5WebhookSignatures:
    def test_meta_webhook_signature_enforced(self):
        src = _read("backend", "api", "routes", "whatsapp.py")
        fn = src[src.index("def whatsapp_webhook_events"):]
        assert "X-Hub-Signature-256" in fn
        assert "compare_digest" in fn
        assert "whatsapp_app_secret" in fn

    def test_verify_token_constant_time(self):
        src = _read("backend", "api", "routes", "whatsapp.py")
        fn = src[src.index("def whatsapp_webhook_verify"):]
        assert "compare_digest" in fn

    def test_proxy_fails_closed(self):
        src = _read("backend", "api", "routes", "whatsapp_proxy.py")
        fn = src[src.index("def _verify_proxy_secret"):]
        assert "503" in fn
        assert "compare_digest" in fn


class TestTenantIsolation:
    def test_settings_reads_are_tenant_scoped(self):
        src = _read("backend", "core", "settings_store.py")
        assert src.count("WHERE tenant_id = %s") >= 5
        assert "LIMIT 1\"" not in src.replace("WHERE tenant_id = %s LIMIT 1\"", "")

    def test_connection_resets_tenant_fail_closed(self):
        src = _read("backend", "core", "tenancy.py")
        assert "set_config('app.tenant_id', '', false)" in src

    def test_rls_migration_present(self):
        src = _read("scripts", "migrate_settings_rls.sql")
        assert "ENABLE ROW LEVEL SECURITY" in src
        assert "FORCE ROW LEVEL SECURITY" in src


class TestTransportAndSecrets:
    def test_hsts_header(self):
        src = _read("backend", "api", "app.py")
        assert "Strict-Transport-Security" in src

    def test_container_runs_non_root(self):
        src = _read("Dockerfile")
        assert "USER aicall" in src

    def test_no_committed_secrets_in_compose(self):
        leaked = (
            "owa_k1_",
            "REMOVED-SECRET-xxxxxxxx",
            "REMOVED-SECRET-xxxxxxxxxxxxxxxxxxxx",
            "REMOVED-SECRET-xxxxxxxxx",
        )
        for f in ("docker-compose.yml", "docker-compose.sandbox.yml", ".env.sandbox.example",
                  "scripts/test_img.py", "scripts/get_qr.py"):
            src = _read(f)
            for lit in leaked:
                assert lit not in src, f"{lit} still in {f}"

    def test_db_port_not_public(self):
        src = _read("docker-compose.yml")
        assert '"5433:5432"' not in src
        assert "127.0.0.1:5433:5432" in src
