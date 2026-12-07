"""Encrypted settings for the model key and the telephony account.

Secrets are encrypted at rest with authenticated Fernet encryption via
``core.encryption`` (AES-128-CBC + HMAC-SHA256). Legacy rows written with
pgcrypto's ``pgp_sym_encrypt`` can still be read, but only when the operator
configures a real passphrase (AICALL_ENCRYPTION_KEY). There is no hard-coded
fallback key. The browser never receives any part of a secret.
"""

from __future__ import annotations

import os
from typing import Any, Optional

from loguru import logger

LLM_TABLE = "llm_settings"
TELEPHONY_TABLE = "telephony_settings"


def _passphrase() -> str:
    """The legacy pgcrypto passphrase. Never leaves the server.

    Requires an operator-configured key; there is no repo-known default.
    """
    raw = (
        os.getenv("AICALL_ENCRYPTION_KEY")
        or os.getenv("TELEPHONY_ENCRYPTION_KEY")
        or ""
    ).strip()
    if not raw:
        try:
            from config import settings

            raw = (getattr(settings, "aicall_encryption_key", "") or "").strip()
        except Exception:
            raw = ""
    if not raw:
        raise RuntimeError(
            "AICALL_ENCRYPTION_KEY is not configured; cannot read legacy "
            "pgcrypto-encrypted rows. Set it in the environment."
        )
    return raw


def _conn():
    from core.storage import _get_conn

    return _get_conn()


def _ensure_tables() -> None:
    conn = _conn()
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS public.{LLM_TABLE} (
            tenant_id text PRIMARY KEY,
            api_key_enc bytea NOT NULL DEFAULT ''::bytea,
            live_model text NOT NULL DEFAULT '',
            transcription_model text NOT NULL DEFAULT '',
            analysis_model text NOT NULL DEFAULT '',
            voice text NOT NULL DEFAULT 'Leda',
            language_mode text NOT NULL DEFAULT 'mirror',
            allowed_languages text NOT NULL DEFAULT '',
            models_cache text NOT NULL DEFAULT '[]',
            updated_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
        )
        """
    )
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS public.{TELEPHONY_TABLE} (
            tenant_id text PRIMARY KEY,
            provider text NOT NULL DEFAULT 'vobiz',
            auth_id_enc bytea NOT NULL DEFAULT ''::bytea,
            auth_token_enc bytea NOT NULL DEFAULT ''::bytea,
            from_number text NOT NULL DEFAULT '',
            numbers text NOT NULL DEFAULT '[]',
            recording_enabled integer NOT NULL DEFAULT 1,
            updated_at text NOT NULL DEFAULT to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
        )
        """
    )


def encrypt(plain: str) -> str:
    if not plain:
        return ""
    from core.encryption import encrypt_secret
    enc_str = encrypt_secret(plain)
    return enc_str.encode("utf-8")


def decrypt(cipher: Any) -> str:
    if not cipher:
        return ""
    from core.encryption import decrypt_secret
    # If bytea or memoryview or bytes, convert to str
    raw_str = ""
    if isinstance(cipher, (bytes, bytea if 'bytea' in dir() else bytes, memoryview)):
        raw_str = bytes(cipher).decode("utf-8", errors="ignore")
    elif isinstance(cipher, str):
        raw_str = cipher

    if raw_str.startswith("enc:v1:"):
        return decrypt_secret(raw_str)

    # Legacy pgcrypto fallback
    try:
        conn = _conn()
        row = conn.execute(
            "SELECT pgp_sym_decrypt(%s::bytea, %s) AS plain", (cipher, _passphrase())
        ).fetchone()
        value = row["plain"] if isinstance(row, dict) else row[0]
        return value or ""
    except Exception:
        return decrypt_secret(raw_str)


def mask(value: str) -> str:
    """Never expose any part of a secret. Returns REDACTED."""
    if not value:
        return ""
    return "REDACTED"


def get_llm_settings() -> dict:
    _ensure_tables()
    conn = _conn()
    row = conn.execute(
        f"SELECT api_key_enc, live_model, transcription_model, analysis_model, voice, "
        f"language_mode, allowed_languages, models_cache FROM public.{LLM_TABLE} "
        f"WHERE tenant_id = %s LIMIT 1",
        (_effective_tenant_id(),),
    ).fetchone()
    if not row:
        return {
            "api_key_set": False, "api_key_masked": "", "live_model": "",
            "transcription_model": "", "analysis_model": "", "voice": "Leda",
            "language_mode": "mirror", "allowed_languages": "", "models": [],
        }
    data = dict(row) if isinstance(row, dict) else {}
    key = decrypt(data.get("api_key_enc") or "")
    import json

    try:
        models = json.loads(data.get("models_cache") or "[]")
    except Exception:
        models = []
    return {
        "api_key_set": bool(key),
        "api_key_masked": mask(key),
        "live_model": data.get("live_model") or "",
        "transcription_model": data.get("transcription_model") or "",
        "analysis_model": data.get("analysis_model") or "",
        "voice": data.get("voice") or "Leda",
        "language_mode": data.get("language_mode") or "mirror",
        "allowed_languages": data.get("allowed_languages") or "",
        "models": models,
    }


def save_llm_settings(
    api_key: Optional[str] = None,
    live_model: Optional[str] = None,
    transcription_model: Optional[str] = None,
    analysis_model: Optional[str] = None,
    voice: Optional[str] = None,
    language_mode: Optional[str] = None,
    allowed_languages: Optional[str] = None,
    models_cache: Optional[str] = None,
) -> dict:
    _ensure_tables()
    import json

    conn = _conn()
    current = get_llm_settings()
    cipher = encrypt(api_key) if api_key else ""
    if not cipher:
        # Keep the key that is already stored.
        row = conn.execute(
            f"SELECT api_key_enc FROM public.{LLM_TABLE} WHERE tenant_id = %s LIMIT 1",
            (_effective_tenant_id(),),
        ).fetchone()
        cipher = (row["api_key_enc"] if isinstance(row, dict) else row[0]) if row else ""
    conn.execute(
        f"""
        INSERT INTO public.{LLM_TABLE}
            (tenant_id, api_key_enc, live_model, transcription_model, analysis_model,
             voice, language_mode, allowed_languages, models_cache)
        VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (tenant_id) DO UPDATE SET
            api_key_enc = EXCLUDED.api_key_enc,
            live_model = EXCLUDED.live_model,
            transcription_model = EXCLUDED.transcription_model,
            analysis_model = EXCLUDED.analysis_model,
            voice = EXCLUDED.voice,
            language_mode = EXCLUDED.language_mode,
            allowed_languages = EXCLUDED.allowed_languages,
            models_cache = EXCLUDED.models_cache,
            updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
        """,
        (
            _effective_tenant_id(),
            cipher,
            live_model if live_model is not None else current.get("live_model", ""),
            transcription_model if transcription_model is not None else current.get("transcription_model", ""),
            analysis_model if analysis_model is not None else current.get("analysis_model", ""),
            voice if voice is not None else current.get("voice", "Leda"),
            language_mode if language_mode is not None else current.get("language_mode", "mirror"),
            allowed_languages if allowed_languages is not None else current.get("allowed_languages", ""),
            json.dumps(models_cache if models_cache is not None else current.get("models", [])),
        ),
    )
    return get_llm_settings()


def _tenant_id() -> str:
    from core.tenancy import current_tenant_id

    return current_tenant_id()


def _effective_tenant_id() -> str:
    """Tenant for every settings read/write (report I1).

    Settings rows are per-tenant; a query without a tenant filter would read
    whichever row comes first and bleed one tenant's keys into another.
    Background work with no request context uses the default tenant.
    """
    tid = _tenant_id()
    if not tid:
        from core.tenancy import default_tenant_id

        tid = default_tenant_id()
    return tid


def get_telephony_settings() -> dict:
    _ensure_tables()
    conn = _conn()
    row = conn.execute(
        f"SELECT provider, auth_id_enc, auth_token_enc, from_number, numbers, "
        f"recording_enabled FROM public.{TELEPHONY_TABLE} WHERE tenant_id = %s LIMIT 1",
        (_effective_tenant_id(),),
    ).fetchone()
    if not row:
        return {
            "provider": "vobiz", "connected": False, "auth_id_masked": "",
            "auth_token_masked": "", "from_number": "", "numbers": [],
            "recording_enabled": True,
        }
    data = dict(row) if isinstance(row, dict) else {}
    import json

    try:
        numbers = json.loads(data.get("numbers") or "[]")
    except Exception:
        numbers = []
    return {
        "provider": data.get("provider") or "vobiz",
        "connected": bool(data.get("auth_id_enc")),
        "auth_id_masked": mask(decrypt(data.get("auth_id_enc") or "")),
        "auth_token_masked": mask(decrypt(data.get("auth_token_enc") or "")),
        "from_number": data.get("from_number") or "",
        "numbers": numbers,
        "recording_enabled": bool(data.get("recording_enabled", 1)),
    }


def save_telephony_settings(
    auth_id: Optional[str] = None,
    auth_token: Optional[str] = None,
    from_number: Optional[str] = None,
    numbers: Optional[list] = None,
    provider: Optional[str] = None,
    recording_enabled: Optional[bool] = None,
) -> dict:
    _ensure_tables()
    conn = _conn()
    current = get_telephony_settings()
    import json

    auth_cipher = encrypt(auth_id) if auth_id else ""
    if not auth_cipher:
        row = conn.execute(
            f"SELECT auth_id_enc, auth_token_enc FROM public.{TELEPHONY_TABLE} "
            f"WHERE tenant_id = %s LIMIT 1",
            (_effective_tenant_id(),),
        ).fetchone()
        auth_cipher = (row["auth_id_enc"] if isinstance(row, dict) else row[0]) if row else ""
    token_cipher = encrypt(auth_token) if auth_token else ""
    if not token_cipher:
        row = conn.execute(
            f"SELECT auth_token_enc FROM public.{TELEPHONY_TABLE} "
            f"WHERE tenant_id = %s LIMIT 1",
            (_effective_tenant_id(),),
        ).fetchone()
        token_cipher = (row["auth_token_enc"] if isinstance(row, dict) else row[0]) if row else ""

    conn.execute(
        f"""
        INSERT INTO public.{TELEPHONY_TABLE}
            (tenant_id, provider, auth_id_enc, auth_token_enc, from_number, numbers, recording_enabled)
        VALUES (%s,%s,%s,%s,%s,%s,%s)
        ON CONFLICT (tenant_id) DO UPDATE SET
            provider = EXCLUDED.provider,
            auth_id_enc = EXCLUDED.auth_id_enc,
            auth_token_enc = EXCLUDED.auth_token_enc,
            from_number = EXCLUDED.from_number,
            numbers = EXCLUDED.numbers,
            recording_enabled = EXCLUDED.recording_enabled,
            updated_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS')
        """,
        (
            _effective_tenant_id(),
            provider or current.get("provider", "vobiz"),
            auth_cipher,
            token_cipher,
            from_number if from_number is not None else current.get("from_number", ""),
            json.dumps(numbers if numbers is not None else current.get("numbers", [])),
            1 if (recording_enabled if recording_enabled is not None else current.get("recording_enabled", True)) else 0,
        ),
    )
    return get_telephony_settings()

