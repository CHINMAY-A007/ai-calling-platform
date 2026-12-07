"""Regression tests for the December 2026 security report's CRITICAL findings.

Each test fails if the corresponding hole reopens:
- E1/E7: hard-coded fallback encryption keys (encryption.py, settings_store.py)
- A1:    cross-tenant credential takeover via the admin credential routes
- T1:    unauthenticated recording callback (SSRF + credential leak + traversal)
- T3:    unauthenticated /ws/vobiz media WebSocket

Run from repo root:  python -m pytest tests/test_security_criticals_dec2026.py
"""

import os
import sys
import time

import pytest

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(REPO_ROOT, "backend"))


def _make_request(headers=None, query_string=b""):
    from starlette.requests import Request

    raw = [
        ((k or "").lower().encode("latin-1"), (v or "").encode("latin-1"))
        for k, v in (headers or {}).items()
    ]
    return Request(
        {
            "type": "http",
            "method": "POST",
            "path": "/",
            "headers": raw,
            "query_string": query_string,
        }
    )


# --------------------------------------------------------------------------
# E1: no repo-known fallback encryption key
# --------------------------------------------------------------------------

class TestE1EncryptionFallbackRemoved:
    def test_no_hardcoded_fallback_key_exists(self):
        import core.encryption as enc

        assert not hasattr(enc, "_DEFAULT_FALLBACK_KEY")

    def test_no_keys_when_nothing_configured(self, monkeypatch):
        monkeypatch.delenv("TELEPHONY_ENCRYPTION_KEY", raising=False)
        monkeypatch.delenv("AICALL_ENCRYPTION_KEY", raising=False)
        monkeypatch.delenv("TELEPHONY_ENCRYPTION_KEYS", raising=False)
        monkeypatch.delenv("TELEPHONY_PREVIOUS_KEYS", raising=False)
        monkeypatch.delenv("TELEPHONY_ROTATION_KEYS", raising=False)
        import core.encryption as enc

        assert enc._get_all_keys() == []
        assert enc.encryption_key_configured() is False

    def test_encrypt_refuses_without_configured_key(self, monkeypatch):
        monkeypatch.delenv("TELEPHONY_ENCRYPTION_KEY", raising=False)
        monkeypatch.delenv("AICALL_ENCRYPTION_KEY", raising=False)
        import core.encryption as enc

        with pytest.raises(RuntimeError):
            enc.encrypt_secret("super-secret-vobiz-token")

    def test_roundtrip_with_configured_key(self, monkeypatch):
        monkeypatch.setenv("TELEPHONY_ENCRYPTION_KEY", "test-key-alpha-32bytes-minimum!!")
        import core.encryption as enc

        blob = enc.encrypt_secret("super-secret-vobiz-token")
        assert blob.startswith("enc:v1:")
        assert "super-secret" not in blob
        assert enc.decrypt_secret(blob) == "super-secret-vobiz-token"

    def test_ciphertext_useless_under_another_key(self, monkeypatch):
        """A ciphertext produced under one key must not decrypt under another."""
        import core.encryption as enc

        monkeypatch.setenv("TELEPHONY_ENCRYPTION_KEY", "key-tenant-context-A-00000000001")
        blob = enc.encrypt_secret("tenant-a-secret")
        monkeypatch.setenv("TELEPHONY_ENCRYPTION_KEY", "key-tenant-context-B-99999999999")
        assert enc.decrypt_secret(blob) == ""

    def test_require_encryption_key_raises(self, monkeypatch):
        monkeypatch.delenv("TELEPHONY_ENCRYPTION_KEY", raising=False)
        monkeypatch.delenv("AICALL_ENCRYPTION_KEY", raising=False)
        import core.encryption as enc

        with pytest.raises(RuntimeError):
            enc.require_encryption_key()


# --------------------------------------------------------------------------
# E7: settings store passphrase must come from the environment
# --------------------------------------------------------------------------

class TestE7SettingsStorePassphrase:
    def test_passphrase_refuses_without_env(self, monkeypatch):
        monkeypatch.delenv("AICALL_ENCRYPTION_KEY", raising=False)
        monkeypatch.delenv("TELEPHONY_ENCRYPTION_KEY", raising=False)
        import core.settings_store as ss

        with pytest.raises(RuntimeError):
            ss._passphrase()

    def test_no_hardcoded_passphrase_in_source(self):
        path = os.path.join(REPO_ROOT, "backend", "core", "settings_store.py")
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        assert "aicall-local-encryption-key" not in src


# --------------------------------------------------------------------------
# A1: admin credential routes are platform-operator only
# --------------------------------------------------------------------------

@pytest.fixture()
def admin_env(monkeypatch):
    monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-32-bytes-minimum-000")
    monkeypatch.setenv("ADMIN_API_KEY", "test-admin-api-key-0000000000000000")
    yield


class TestA1AdminAccess:
    def test_tenant_sales_token_rejected(self, admin_env):
        from core.auth import create_token
        from api.routes.tenant_auth import _require_admin_access
        from fastapi import HTTPException

        token = create_token("user@tenant-a.example", "sales_1", tenant_id="tenant-a")["token"]
        req = _make_request({"Authorization": f"Bearer {token}"})
        with pytest.raises(HTTPException) as ei:
            _require_admin_access(req)
        assert ei.value.status_code == 403

    def test_jwt_secret_not_accepted_as_admin_key(self, admin_env):
        from core.auth import SECRET_KEY
        from api.routes.tenant_auth import _require_admin_access
        from fastapi import HTTPException

        req = _make_request({"X-Admin-Key": SECRET_KEY})
        with pytest.raises(HTTPException) as ei:
            _require_admin_access(req)
        assert ei.value.status_code == 401

    def test_owner_jwt_without_operator_claim_rejected(self, admin_env):
        from core.auth import create_token
        from api.routes.tenant_auth import _require_admin_access
        from fastapi import HTTPException

        token = create_token("owner@tenant-a.example", "owner", tenant_id="tenant-a")["token"]
        req = _make_request({"Authorization": f"Bearer {token}"})
        with pytest.raises(HTTPException) as ei:
            _require_admin_access(req)
        assert ei.value.status_code == 403

    def test_admin_api_key_accepted(self, admin_env):
        from api.routes.tenant_auth import _require_admin_access

        req = _make_request({"X-Admin-Key": "test-admin-api-key-0000000000000000"})
        assert _require_admin_access(req)["auth"] == "admin_key"

    def test_fails_closed_when_admin_api_key_unset(self, monkeypatch):
        monkeypatch.setenv("JWT_SECRET_KEY", "test-jwt-secret-32-bytes-minimum-000")
        monkeypatch.delenv("ADMIN_API_KEY", raising=False)
        from api.routes.tenant_auth import _require_admin_access
        from fastapi import HTTPException

        req = _make_request({"X-Admin-Key": "anything"})
        with pytest.raises(HTTPException) as ei:
            _require_admin_access(req)
        assert ei.value.status_code == 503

    def test_upsert_sql_never_moves_user_across_tenants(self):
        from core.tenant_store import _USER_HELPER_SQL

        assert "tenant_id = EXCLUDED.tenant_id" not in _USER_HELPER_SQL


# --------------------------------------------------------------------------
# T1: recording callback hardening
# --------------------------------------------------------------------------

class TestT1RecordingCallback:
    def test_recording_host_allowlist(self):
        from core.webhook_security import is_allowed_recording_url

        assert is_allowed_recording_url("https://media.vobiz.ai/v1/Account/A/Recording/R.mp3")
        assert is_allowed_recording_url("https://api.vobiz.ai/api/v1/Account/A/Recording/R.mp3")
        assert not is_allowed_recording_url("https://evil.example.com/x.mp3")
        assert not is_allowed_recording_url("https://vobiz.ai.evil.example.com/x.mp3")
        assert not is_allowed_recording_url("http://media.vobiz.ai/v1/x.mp3")
        assert not is_allowed_recording_url("https://media.vobiz.ai@evil.example.com/x.mp3")
        assert not is_allowed_recording_url("")

    def test_camp_id_sanitisation(self):
        from core.webhook_security import sanitize_camp_id

        assert sanitize_camp_id("camp_123-ABC_def") == "camp_123-ABC_def"
        assert sanitize_camp_id("../../etc/passwd") == ""
        assert sanitize_camp_id("a/b") == ""
        assert sanitize_camp_id("..") == ""
        assert sanitize_camp_id("") == ""

    def test_webhook_token_verify(self, monkeypatch):
        from core.webhook_security import verify_vobiz_webhook

        monkeypatch.setenv("VOBIZ_WEBHOOK_SECRET", "shared-secret-0000000000000001")
        assert verify_vobiz_webhook(_make_request(query_string=b"token=shared-secret-0000000000000001"))
        assert verify_vobiz_webhook(_make_request({"X-Webhook-Secret": "shared-secret-0000000000000001"}))
        assert not verify_vobiz_webhook(_make_request(query_string=b"token=wrong"))
        assert not verify_vobiz_webhook(_make_request())

    def test_webhook_unconfigured_fail_closed(self, monkeypatch):
        from core.webhook_security import verify_vobiz_webhook

        monkeypatch.delenv("VOBIZ_WEBHOOK_SECRET", raising=False)
        monkeypatch.delenv("INBOUND_WEBHOOK_SECRET", raising=False)
        assert not verify_vobiz_webhook(_make_request(), fail_closed_when_unconfigured=True)
        assert verify_vobiz_webhook(_make_request(), fail_closed_when_unconfigured=False)

    def test_route_wires_all_guards(self):
        """The recording callback route must call every guard (static pin)."""
        path = os.path.join(REPO_ROOT, "backend", "api", "routes", "vobiz.py")
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        cb = src[src.index("def vobiz_recording_callback"):src.index("def vobiz_hangup")]
        assert "vobiz_webhook_secret_configured" in cb
        assert "verify_vobiz_webhook" in cb
        assert "sanitize_camp_id" in cb
        assert "is_allowed_recording_url" in cb
        assert "follow_redirects=False" in cb


# --------------------------------------------------------------------------
# T3: /ws/vobiz stream tokens
# --------------------------------------------------------------------------

class TestT3StreamTokens:
    def test_roundtrip(self, monkeypatch):
        monkeypatch.setenv("STREAM_TOKEN_SECRET", "stream-secret-00000000000000000")
        from core.webhook_security import mint_stream_token, verify_stream_token

        token, exp = mint_stream_token("camp_1", "agent_9")
        assert verify_stream_token(token, "camp_1", "agent_9", exp)

    def test_wrong_call_rejected(self, monkeypatch):
        monkeypatch.setenv("STREAM_TOKEN_SECRET", "stream-secret-00000000000000000")
        from core.webhook_security import mint_stream_token, verify_stream_token

        token, exp = mint_stream_token("camp_1", "agent_9")
        assert not verify_stream_token(token, "camp_2", "agent_9", exp)
        assert not verify_stream_token(token, "camp_1", "agent_8", exp)

    def test_expired_rejected(self, monkeypatch):
        monkeypatch.setenv("STREAM_TOKEN_SECRET", "stream-secret-00000000000000000")
        from core.webhook_security import mint_stream_token, verify_stream_token

        past = int(time.time()) - 1000
        token, exp = mint_stream_token("camp_1", "", now=past)
        assert not verify_stream_token(token, "camp_1", "", exp)

    def test_garbage_rejected(self, monkeypatch):
        monkeypatch.setenv("STREAM_TOKEN_SECRET", "stream-secret-00000000000000000")
        from core.webhook_security import verify_stream_token

        assert not verify_stream_token("deadbeef", "camp_1", "", "99999999999")
        assert not verify_stream_token(None, "camp_1", "", "99999999999")
        assert not verify_stream_token("x", "camp_1", "", "not-a-number")

    def test_ws_endpoint_verifies_before_accept(self):
        """The /ws/vobiz endpoint must reject unauthenticated connections."""
        path = os.path.join(REPO_ROOT, "backend", "api", "routes", "vobiz.py")
        with open(path, encoding="utf-8") as fh:
            src = fh.read()
        ep = src[src.index("def vobiz_ws_endpoint"):src.index('router.post("/vobiz/incoming")')]
        assert "verify_stream_token" in ep
        assert "websocket.close(code=4403)" in ep
        # The verification must come before the live handler runs.
        assert ep.index("verify_stream_token") < ep.index("handle_vobiz_ws_live")
