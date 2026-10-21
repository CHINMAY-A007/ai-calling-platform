"""Tenant and user store.

All access to ``tenants`` and ``tenant_users`` goes through the privileged
helper functions created by ``scripts/migrate_tenants.py``. The app never
reads another tenant's user rows directly.
"""

from __future__ import annotations

import hashlib
import secrets
import time
from typing import Optional

import bcrypt

from core.storage import _get_conn

RESET_TOKEN_TTL_SECONDS = 3600


def hash_password(password: str) -> bytes:
    return bcrypt.hashpw((password or "").encode("utf-8"), bcrypt.gensalt())


def verify_password_hash(password: str, stored: str | bytes) -> bool:
    if not stored:
        return False
    raw = stored.encode("utf-8") if isinstance(stored, str) else stored
    try:
        return bcrypt.checkpw((password or "").encode("utf-8"), raw)
    except Exception:
        return False


def first_tenant_id() -> str:
    """The tenant used by open access mode and by the migration."""
    conn = _get_conn()
    row = conn.execute("SELECT public.aicall_first_tenant() AS id").fetchone()
    if not row:
        return ""
    value = row["id"] if isinstance(row, dict) else row[0]
    return str(value or "")


def get_tenant(tenant_id: str) -> Optional[dict]:
    if not tenant_id:
        return None
    conn = _get_conn()
    row = conn.execute(
        "SELECT id, name, slug, timezone, default_language, language_mode, "
        "allowed_languages FROM public.tenants WHERE id = %s",
        (tenant_id,),
    ).fetchone()
    if not row:
        return None
    return dict(row) if isinstance(row, dict) else {}


def find_user(email: str) -> Optional[dict]:
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM public.aicall_find_user(%s)",
        ((email or "").strip().lower(),),
    ).fetchone()
    if not row:
        return None
    return dict(row) if isinstance(row, dict) else None


def create_tenant_with_owner(
    name: str,
    slug: str,
    timezone: str,
    language: str,
    owner_name: str,
    owner_email: str,
    password: str,
) -> dict:
    """Create a tenant, its first owner, and attach any pre tenancy rows."""
    pwd_hash = hash_password(password).decode("utf-8")
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM public.aicall_create_tenant(%s, %s, %s, %s, %s, %s, %s)",
        (
            (name or "AICall").strip(),
            (slug or "").strip(),
            (timezone or "Asia/Kolkata").strip(),
            (language or "en").strip(),
            (owner_name or "").strip(),
            (owner_email or "").strip().lower(),
            pwd_hash,
        ),
    ).fetchone()
    if not row:
        raise RuntimeError("Could not create the tenant")
    data = dict(row) if isinstance(row, dict) else {"tenant_id": row[0]}
    return {
        "tenant_id": data.get("tenant_id"),
        "user_id": data.get("user_id"),
        "email": data.get("email"),
    }


def touch_login(user_id: int) -> None:
    try:
        conn = _get_conn()
        conn.execute("SELECT public.aicall_touch_login(%s)", (int(user_id),))
    except Exception:
        pass


def issue_reset_token(email: str) -> str:
    """Create a reset token for an address. Always succeeds silently."""
    token = secrets.token_urlsafe(32)
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    expires = time.time() + RESET_TOKEN_TTL_SECONDS
    try:
        conn = _get_conn()
        conn.execute(
            "SELECT public.aicall_issue_reset(%s, %s, %s)",
            ((email or "").strip().lower(), digest, expires),
        )
    except Exception:
        return ""
    return token


def consume_reset_token(token: str) -> Optional[dict]:
    if not token:
        return None
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    conn = _get_conn()
    row = conn.execute(
        "SELECT * FROM public.aicall_consume_reset(%s)", (digest,)
    ).fetchone()
    if not row:
        return None
    return dict(row) if isinstance(row, dict) else None


def set_password_with_token(token: str, password: str) -> bool:
    if not token:
        return False
    digest = hashlib.sha256(token.encode("utf-8")).hexdigest()
    pwd_hash = hash_password(password).decode("utf-8")
    conn = _get_conn()
    row = conn.execute(
        "SELECT public.aicall_set_password(%s, %s) AS ok", (digest, pwd_hash)
    ).fetchone()
    ok = row["ok"] if isinstance(row, dict) else (row[0] if row else False)
    return bool(ok)
