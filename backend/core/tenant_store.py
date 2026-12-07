"""Tenant and user store.

All access to ``tenants`` and ``tenant_users`` goes through the privileged
helper functions created by ``scripts/migrate_tenants.py``. The app never
reads another tenant's user rows directly.
"""

from __future__ import annotations

import hashlib
import json
import os
import secrets
import time
from pathlib import Path
from typing import Optional

import bcrypt
from loguru import logger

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


_USER_HELPER_SQL = """
CREATE OR REPLACE FUNCTION public.aicall_upsert_user(
    p_tenant_id text, p_name text, p_email text, p_password_hash text, p_role text
)
RETURNS TABLE (user_id integer, tenant_id text, email text, role text)
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
#variable_conflict use_column
DECLARE
    v_tid text;
BEGIN
    v_tid := coalesce(nullif(p_tenant_id, ''), public.aicall_first_tenant());
    IF v_tid IS NULL OR v_tid = '' THEN
        RAISE EXCEPTION 'No tenant exists';
    END IF;
    RETURN QUERY
    INSERT INTO public.tenant_users (tenant_id, name, email, password_hash, role)
    VALUES (
        v_tid,
        coalesce(nullif(p_name, ''), 'Operator'),
        lower(p_email),
        p_password_hash,
        coalesce(nullif(p_role, ''), 'sales_1')
    )
    ON CONFLICT (email) DO UPDATE
       SET password_hash = EXCLUDED.password_hash,
           name = coalesce(nullif(EXCLUDED.name, ''), public.tenant_users.name),
           role = coalesce(nullif(EXCLUDED.role, ''), public.tenant_users.role)
       -- tenant_id is deliberately NOT updated: an upsert must never move an
       -- existing user into a different tenant (cross-tenant takeover).
    RETURNING id, public.tenant_users.tenant_id, public.tenant_users.email, public.tenant_users.role;
END;
$$;

CREATE OR REPLACE FUNCTION public.aicall_list_users()
RETURNS TABLE (user_id integer, tenant_id text, name text, email text, role text, created_at text, last_login_at text)
LANGUAGE sql
SECURITY DEFINER
SET search_path = public
AS $$
    SELECT id, tenant_id, name, email, role, created_at, last_login_at
    FROM public.tenant_users
    ORDER BY id ASC
$$;

CREATE OR REPLACE FUNCTION public.aicall_delete_user(p_email text)
RETURNS boolean
LANGUAGE plpgsql
SECURITY DEFINER
SET search_path = public
AS $$
BEGIN
    DELETE FROM public.tenant_users WHERE email = lower(p_email);
    RETURN FOUND;
END;
$$;
"""


def _exec_ddl(sql: str, params=None) -> None:
    """Run a statement using ADMIN_DATABASE_URL when present, else app connection."""
    admin_dsn = (os.getenv("ADMIN_DATABASE_URL") or "").strip()
    if admin_dsn:
        import psycopg2

        pg = psycopg2.connect(admin_dsn, connect_timeout=10)
        pg.autocommit = True
        try:
            with pg.cursor() as cur:
                cur.execute(sql, params or ())
        finally:
            pg.close()
        return

    conn = _get_conn()
    conn.execute(sql, params or ())


def ensure_user_helper_functions() -> None:
    """Install privileged user-management SQL helpers if missing."""
    try:
        _exec_ddl(_USER_HELPER_SQL)
        app_role = (os.getenv("AICALL_DB_ROLE", "aicall_app") or "").strip()
        if app_role:
            for fn, args in (
                ("aicall_upsert_user", "(text,text,text,text,text)"),
                ("aicall_list_users", ""),
                ("aicall_delete_user", "(text)"),
            ):
                try:
                    _exec_ddl(
                        f"DO $$ BEGIN IF EXISTS (SELECT 1 FROM pg_roles WHERE rolname = %s) THEN "
                        f"GRANT EXECUTE ON FUNCTION public.{fn}{args} TO {app_role}; END IF; END $$;",
                        (app_role,),
                    )
                except Exception as exc:
                    logger.debug("Grant on {} skipped: {}", fn, exc)
    except Exception as exc:
        logger.debug("ensure_user_helper_functions skipped/deferred: {}", exc)


def _credentials_file_path() -> Path:
    custom = (os.getenv("CREDENTIALS_FILE") or "").strip()
    if custom:
        return Path(custom)
    return Path(__file__).resolve().parent.parent / "data" / "credentials.json"


def load_credentials_file() -> list[dict]:
    """Read operator credentials from backend/data/credentials.json."""
    path = _credentials_file_path()
    if not path.is_file():
        return []
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except Exception as exc:
        logger.warning("Failed to parse credentials file {}: {}", path, exc)
        return []
    items = raw.get("users", []) if isinstance(raw, dict) else raw
    if not isinstance(items, list):
        return []
    out: list[dict] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        email = (item.get("email") or "").strip().lower()
        secret = str(item.get("password_hash") or item.get("password") or "").strip()
        if not email or not secret:
            continue
        out.append(
            {
                "email": email,
                "secret": secret,
                "name": (item.get("name") or "Operator").strip(),
                "role": (item.get("role") or "sales_1").strip() or "sales_1",
                "tenant_id": (item.get("tenant_id") or "").strip(),
            }
        )
    return out


def save_credentials_file(users: list[dict]) -> None:
    """Persist operator credential list to backend/data/credentials.json with hashed passwords."""
    path = _credentials_file_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    existing_by_email: dict[str, dict] = {}
    if path.is_file():
        try:
            raw = json.loads(path.read_text(encoding="utf-8"))
            existing_items = raw.get("users", []) if isinstance(raw, dict) else raw
            if isinstance(existing_items, list):
                for item in existing_items:
                    if isinstance(item, dict) and item.get("email"):
                        existing_by_email[item["email"].strip().lower()] = item
        except Exception:
            pass

    for u in users:
        email = (u.get("email") or "").strip().lower()
        if not email:
            continue
        secret = str(u.get("password_hash") or u.get("password") or "").strip()
        if not secret:
            continue
        pwd_hash = (
            secret
            if secret.startswith(("$2b$", "$2a$", "$2y$"))
            else hash_password(secret).decode("utf-8")
        )
        existing_by_email[email] = {
            "email": email,
            "password_hash": pwd_hash,
            "name": (u.get("name") or "Operator").strip(),
            "role": (u.get("role") or "sales_1").strip() or "sales_1",
        }

    payload = {"users": sorted(existing_by_email.values(), key=lambda x: x["email"])}
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def remove_from_credentials_file(email: str) -> None:
    """Remove an email entry from backend/data/credentials.json if present."""
    clean = (email or "").strip().lower()
    path = _credentials_file_path()
    if not clean or not path.is_file():
        return
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
        items = raw.get("users", []) if isinstance(raw, dict) else raw
        if not isinstance(items, list):
            return
        filtered = [
            it
            for it in items
            if not (isinstance(it, dict) and (it.get("email") or "").strip().lower() == clean)
        ]
        path.write_text(json.dumps({"users": filtered}, indent=2) + "\n", encoding="utf-8")
    except Exception as exc:
        logger.warning("Could not remove {} from credentials file: {}", clean, exc)


def upsert_tenant_user(
    email: str,
    password: str,
    name: str = "Operator",
    role: str = "sales_1",
    tenant_id: str = "",
) -> dict:
    """Create or update an operator account attached to the primary tenant."""
    clean_email = (email or "").strip().lower()
    if not clean_email or "@" not in clean_email:
        raise ValueError("Valid email address is required")
    secret = (password or "").strip()
    if not secret:
        raise ValueError("Password is required")
    pwd_hash = (
        secret
        if secret.startswith(("$2b$", "$2a$", "$2y$"))
        else hash_password(secret).decode("utf-8")
    )
    clean_name = (name or "Operator").strip() or "Operator"
    clean_role = (role or "sales_1").strip() or "sales_1"
    tid = (tenant_id or "").strip() or first_tenant_id()

    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM public.aicall_upsert_user(%s, %s, %s, %s, %s)",
            (tid, clean_name, clean_email, pwd_hash, clean_role),
        ).fetchone()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        ensure_user_helper_functions()
        row = conn.execute(
            "SELECT * FROM public.aicall_upsert_user(%s, %s, %s, %s, %s)",
            (tid, clean_name, clean_email, pwd_hash, clean_role),
        ).fetchone()

    data = dict(row) if isinstance(row, dict) else {}
    return {
        "user_id": data.get("user_id"),
        "tenant_id": data.get("tenant_id") or tid,
        "email": data.get("email") or clean_email,
        "name": clean_name,
        "role": data.get("role") or clean_role,
    }


def list_tenant_users() -> list[dict]:
    """List provisioned operator accounts (without password hashes)."""
    conn = _get_conn()
    try:
        rows = conn.execute("SELECT * FROM public.aicall_list_users()").fetchall()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        ensure_user_helper_functions()
        rows = conn.execute("SELECT * FROM public.aicall_list_users()").fetchall()
    return [dict(r) for r in rows]


def delete_tenant_user(email: str) -> bool:
    """Remove an operator account by email."""
    clean_email = (email or "").strip().lower()
    if not clean_email:
        return False
    conn = _get_conn()
    try:
        row = conn.execute(
            "SELECT public.aicall_delete_user(%s) AS ok",
            (clean_email,),
        ).fetchone()
    except Exception:
        try:
            conn.rollback()
        except Exception:
            pass
        ensure_user_helper_functions()
        row = conn.execute(
            "SELECT public.aicall_delete_user(%s) AS ok",
            (clean_email,),
        ).fetchone()
    ok = row["ok"] if isinstance(row, dict) else (row[0] if row else False)
    return bool(ok)


def sync_backend_credentials_on_startup() -> int:
    """Sync backend-configured credentials (.env and credentials.json) into Postgres."""
    ensure_user_helper_functions()
    synced = 0

    file_users = load_credentials_file()
    file_emails = {u["email"] for u in file_users}

    op_email = (os.getenv("OPERATOR_EMAIL") or "").strip().lower()
    op_secret = (os.getenv("OPERATOR_PASSWORD_HASH") or os.getenv("OPERATOR_PASSWORD") or "").strip()
    op_role = (os.getenv("OPERATOR_ROLE") or "sales_1").strip() or "sales_1"
    op_name = (os.getenv("OPERATOR_NAME") or "Admin Operator").strip() or "Admin Operator"

    if op_email and op_secret and op_email not in file_emails:
        existing = find_user(op_email)
        if not existing:
            upsert_tenant_user(
                email=op_email,
                password=op_secret,
                name=op_name,
                role=op_role,
            )
            synced += 1

    for u in file_users:
        email = u["email"]
        secret = u["secret"]
        existing = find_user(email)
        already_matches = False
        if existing:
            stored_hash = str(existing.get("password_hash") or "")
            if secret.startswith(("$2b$", "$2a$", "$2y$")):
                already_matches = stored_hash == secret
            else:
                already_matches = verify_password_hash(secret, stored_hash)
            if (
                already_matches
                and existing.get("role") == u["role"]
                and existing.get("name") == u["name"]
            ):
                continue
        upsert_tenant_user(
            email=email,
            password=secret,
            name=u["name"],
            role=u["role"],
            tenant_id=u.get("tenant_id") or "",
        )
        synced += 1

    return synced

