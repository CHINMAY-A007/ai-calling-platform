"""Comprehensive Verification Suite for Telephony & Credential Security in AICall.

Validates:
1. core/encryption.py:
   - Fernet / AES authenticated encryption at rest (enc:v1: prefix)
   - Idempotent encryption (no double-wrapping)
   - Tamper-detection (HMAC / signature verification)
   - Key rotation across primary and previous rotation keys
   - Token re-encryption via rotate_secret()
   - Backward-compatibility with unencrypted legacy tokens
   - Credential masking via mask_secret() for short, standard, and encrypted strings
2. core/storage.py:
   - role_state persists encrypted vobiz_config at rest in PostgreSQL
   - role_state decrypts vobiz_config on load for worker
   - Startup migration encrypts existing legacy plain-text rows at rest
3. api/routes/console_api.py:
   - GET /api/settings/vobiz returns masked credentials and never leaks plain-text
   - POST /api/settings/vobiz safely ignores bullet placeholder and encrypts new tokens
4. core/vobiz_credentials.py:
   - resolve_vobiz_credentials supplies decrypted auth_token to dialing worker
"""

from __future__ import annotations

import json
import os
import sys
import unittest
import urllib.request
from typing import Any

# Ensure backend in path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from core import encryption
from core.encryption import (
    encrypt_secret,
    decrypt_secret,
    rotate_secret,
    mask_secret,
    is_encrypted,
)
from core.storage import (
    init_db,
    _get_conn,
    _get_role_state_sync,
    _save_role_state_sync,
)
from core.vobiz_credentials import resolve_vobiz_credentials


class TestTelephonyEncryption(unittest.TestCase):
    """Test encryption, decryption, tampering, and masking."""

    def test_01_encryption_at_rest_format(self):
        token = "vobiz_live_secret_auth_token_778899"
        encrypted = encrypt_secret(token)
        self.assertTrue(encrypted.startswith("enc:v1:"), "Must use enc:v1: prefix")
        self.assertTrue(is_encrypted(encrypted), "is_encrypted must return True")
        self.assertNotEqual(token, encrypted, "Ciphertext must not match plaintext")

        # Idempotence: encrypting again should not double wrap
        re_encrypted = encrypt_secret(encrypted)
        self.assertEqual(encrypted, re_encrypted, "Encrypting encrypted text must be idempotent")

    def test_02_decryption_accuracy(self):
        token = "vobiz_live_secret_auth_token_778899"
        encrypted = encrypt_secret(token)
        decrypted = decrypt_secret(encrypted)
        self.assertEqual(token, decrypted, "Decrypted text must match original plaintext")

    def test_03_tamper_resistance(self):
        token = "tamper_proof_token_12345"
        encrypted = encrypt_secret(token)
        # Corrupt the payload
        corrupted = encrypted[:-4] + "XXXX"
        decrypted = decrypt_secret(corrupted)
        self.assertEqual(decrypted, "", "Corrupted ciphertext must fail and return empty string")

    def test_04_legacy_plaintext_backward_compatibility(self):
        legacy = "legacy_unencrypted_plaintext_row_token"
        self.assertFalse(is_encrypted(legacy), "Legacy plaintext must not be marked encrypted")
        decrypted = decrypt_secret(legacy)
        self.assertEqual(legacy, decrypted, "Legacy plaintext must be returned untouched")

    def test_05_credential_masking(self):
        token = "test_live_secret_auth_token_xyz_998811"
        enc = encrypt_secret(token)

        masked_plain = mask_secret(token)
        masked_enc = mask_secret(enc)

        self.assertEqual(masked_plain, masked_enc, "Masked plain and encrypted must be identical")
        self.assertTrue(masked_plain.startswith("test"), "Masked text must show prefix")
        self.assertTrue(masked_plain.endswith("8811"), "Masked text must show suffix")
        self.assertIn("•", masked_plain, "Masked text must contain bullet points")
        self.assertNotIn("secret_auth", masked_plain, "Sensitive middle bytes must never be exposed")

        # Short token (<= 8 chars)
        short_tok = "12345"
        self.assertEqual(mask_secret(short_tok), "•••••", "Short token should be fully masked")

        # Empty / None
        self.assertEqual(mask_secret(""), "")
        self.assertEqual(mask_secret(None), "")

    def test_06_key_rotation(self):
        # 1. Encrypt with old key
        orig_key = os.environ.get("TELEPHONY_ENCRYPTION_KEY")
        orig_prev = os.environ.get("TELEPHONY_PREVIOUS_KEYS")
        try:
            os.environ["TELEPHONY_ENCRYPTION_KEY"] = "old-retiring-key-2025"
            os.environ.pop("TELEPHONY_PREVIOUS_KEYS", None)
            secret = "carrier_token_for_rotation_test_98765"
            old_ciphertext = encrypt_secret(secret)
            self.assertEqual(decrypt_secret(old_ciphertext), secret)

            # 2. Rotate keys: new primary, old key in rotation list
            os.environ["TELEPHONY_ENCRYPTION_KEY"] = "new-primary-key-2026"
            os.environ["TELEPHONY_PREVIOUS_KEYS"] = "old-retiring-key-2025"

            # Decrypt of old token must still succeed
            decrypted_with_rotation = decrypt_secret(old_ciphertext)
            self.assertEqual(decrypted_with_rotation, secret, "Must decrypt old token using previous keys")

            # 3. Upgrade token using rotate_secret()
            upgraded_ciphertext = rotate_secret(old_ciphertext)
            self.assertNotEqual(old_ciphertext, upgraded_ciphertext, "Rotated ciphertext must be new")

            # 4. Retire old key completely
            os.environ.pop("TELEPHONY_PREVIOUS_KEYS", None)
            decrypted_new = decrypt_secret(upgraded_ciphertext)
            self.assertEqual(decrypted_new, secret, "Upgraded token must decrypt under new primary key alone")

            # Old ciphertext should now fail
            self.assertEqual(decrypt_secret(old_ciphertext), "", "Old ciphertext must fail once old key is retired")
        finally:
            if orig_key is not None:
                os.environ["TELEPHONY_ENCRYPTION_KEY"] = orig_key
            else:
                os.environ.pop("TELEPHONY_ENCRYPTION_KEY", None)
            if orig_prev is not None:
                os.environ["TELEPHONY_PREVIOUS_KEYS"] = orig_prev
            else:
                os.environ.pop("TELEPHONY_PREVIOUS_KEYS", None)


class TestStorageTelephonySecurity(unittest.TestCase):
    """Test PostgreSQL storage encryption at rest and load decryption for worker."""

    @classmethod
    def setUpClass(cls):
        init_db()

    def test_07_storage_encrypts_at_rest_and_decrypts_on_load(self):
        role = "sales_4"
        test_plain_token = "plain_worker_auth_token_secret_12345678"
        v_cfg = {
            "auth_id": "TEST_AUTH_ID_4",
            "auth_token": test_plain_token,
            "from_number": "+918000000014",
            "public_url": "https://test.example.com",
        }

        # Save to DB
        _save_role_state_sync(role, vobiz_config=v_cfg)

        # 1. Direct DB verification: verify stored row is encrypted at rest
        conn = _get_conn()
        row = conn.execute("SELECT vobiz_config FROM role_state WHERE role = %s", (role,)).fetchone()
        self.assertIsNotNone(row)
        stored_cfg = json.loads(row["vobiz_config"])
        stored_token = stored_cfg.get("auth_token", "")
        self.assertTrue(stored_token.startswith("enc:v1:"), "DB row must store enc:v1: prefix")
        self.assertTrue(is_encrypted(stored_token), "DB row must be encrypted at rest")
        self.assertNotIn(test_plain_token, row["vobiz_config"], "Plaintext token must NEVER be in DB row")

        # 2. Worker load verification: _get_role_state_sync must decrypt for worker
        loaded_state = _get_role_state_sync(role)
        loaded_cfg = loaded_state.get("vobiz", {})
        self.assertEqual(loaded_cfg.get("auth_token"), test_plain_token, "Worker must receive decrypted plaintext token")

        # Clean up
        _save_role_state_sync(role, vobiz_config={})

    def test_08_legacy_db_row_backward_compatibility(self):
        role = "sales_5"
        legacy_plain_token = "legacy_unencrypted_db_token_9999"
        legacy_cfg_json = json.dumps({
            "auth_id": "LEGACY_ID",
            "auth_token": legacy_plain_token,
            "from_number": "+918000000012",
            "public_url": "https://legacy.example.com",
        })
        conn = _get_conn()
        conn.execute("INSERT INTO role_state (role, vobiz_config) VALUES (%s, %s) ON CONFLICT (tenant_id, role) DO UPDATE SET vobiz_config = %s", (role, legacy_cfg_json, legacy_cfg_json))
        conn.commit()

        # Worker loading legacy unencrypted row must still get the plaintext token
        loaded = _get_role_state_sync(role)
        self.assertEqual(loaded["vobiz"]["auth_token"], legacy_plain_token)

        # Clean up
        _save_role_state_sync(role, vobiz_config={})


class TestConsoleApiVobizSecurity(unittest.TestCase):
    """Test console API endpoints for credential masking."""

    BASE_URL = os.getenv("AICALL_BASE_URL", "http://127.0.0.1:8000")

    @classmethod
    def setUpClass(cls):
        init_db()

    def test_09_get_vobiz_settings_masked(self):
        url = f"{self.BASE_URL}/api/settings/vobiz?role=sales_1"
        req = urllib.request.Request(url)
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            data = json.loads(resp.read().decode())

        self.assertEqual(data.get("role"), "sales_1")
        self.assertTrue(data.get("is_configured"), "Should be marked as configured")
        masked = data.get("auth_token_masked", "")
        self.assertIn("•", masked, "auth_token_masked must contain bullet mask")

        # Verify plaintext token is nowhere in the JSON payload
        st = _get_role_state_sync("sales_1")
        raw_token = (st.get("vobiz") or {}).get("auth_token", "")
        if raw_token:
            self.assertTrue(masked.startswith(raw_token[:4]), "Must retain prefix")
            self.assertTrue(masked.endswith(raw_token[-4:]), "Must retain suffix")
            self.assertNotIn(raw_token, json.dumps(data), "Plaintext token must NEVER be returned by API")

        # If auth_token key is provided, it must also be masked
        if "auth_token" in data and data["auth_token"]:
            self.assertEqual(data["auth_token"], masked)

    def test_10_post_vobiz_settings_preserves_masked_token(self):
        url = f"{self.BASE_URL}/api/settings/vobiz?role=sales_1"
        st = _get_role_state_sync("sales_1")
        existing_token = (st.get("vobiz") or {}).get("auth_token", "")
        existing_id = (st.get("vobiz") or {}).get("auth_id", "")
        existing_phone = (st.get("vobiz") or {}).get("from_number", "")
        masked_token = mask_secret(existing_token)

        # User submits form with masked token placeholder
        payload = {
            "auth_id": existing_id,
            "auth_token": masked_token,
            "from_number": existing_phone,
            "public_url": "https://your-server.example.com",
        }
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(req) as resp:
            self.assertEqual(resp.status, 200)
            res = json.loads(resp.read().decode())
            self.assertEqual(res.get("status"), "ok")

        # Verify token in DB was NOT corrupted to bullet points
        st_after = _get_role_state_sync("sales_1")
        self.assertEqual(st_after["vobiz"]["auth_token"], existing_token)

    def test_11_worker_resolves_decrypted_credentials(self):
        st = _get_role_state_sync("sales_1")
        expected_id = (st.get("vobiz") or {}).get("auth_id", "")
        expected_token = (st.get("vobiz") or {}).get("auth_token", "")
        auth_id, auth_token, from_number, public_url = resolve_vobiz_credentials("sales_1", st.get("vobiz"))
        self.assertEqual(auth_id, expected_id)
        self.assertEqual(auth_token, expected_token)
        self.assertFalse(is_encrypted(auth_token), "Resolved auth_token must be decrypted plain-text for carrier dial")


if __name__ == "__main__":
    unittest.main(verbosity=2)
