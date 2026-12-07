"""Tenant authentication: sign up, sign in, forgot password, company settings.

The existing ``AUTH_REQUIRED`` switch still governs the mode. With the switch
off the console is open to anyone with the link. With it on, these endpoints
are the way in, and every issued token carries the tenant id.
"""

import csv
import hmac
import io
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from loguru import logger
from pydantic import BaseModel, Field

from core.auth import (
    AUTH_REQUIRED,
    _CONSOLE_ADMIN_ROLES,
    _decode_jwt,
    authenticate_backend_user,
    console_session_meta,
    create_token,
    get_current_user,
    limiter,
)
from core.tenant_store import (
    consume_reset_token,
    create_tenant_with_owner,
    delete_tenant_user,
    find_user,
    first_tenant_id,
    get_tenant,
    issue_reset_token,
    list_tenant_users,
    remove_from_credentials_file,
    save_credentials_file,
    set_password_with_token,
    touch_login,
    upsert_tenant_user,
    verify_password_hash,
)

router = APIRouter(tags=["tenant auth"])

DEFAULT_TIMEZONE = "Asia/Kolkata"
DEFAULT_LANGUAGE = "en"


class SignUpRequest(BaseModel):
    name: str = ""
    email: str = ""
    password: str = ""
    company: str = ""
    timezone: str = DEFAULT_TIMEZONE
    language: str = DEFAULT_LANGUAGE
    accept_terms: bool = False


class SignInRequest(BaseModel):
    email: str
    password: str


class ForgotRequest(BaseModel):
    email: str


class ResetRequest(BaseModel):
    token: str
    password: str


class CompanyRequest(BaseModel):
    name: Optional[str] = None
    agent_persona: Optional[str] = None
    timezone: Optional[str] = None
    default_language: Optional[str] = None
    language_mode: Optional[str] = None
    allowed_languages: Optional[str] = None


@router.post("/api/auth/signup")
@limiter.limit("10/minute")
async def signup(request: Request, data: SignUpRequest):
    """Create a tenant and its first owner (disabled when SIGNUP_DISABLED is true)."""
    if os.getenv("SIGNUP_DISABLED", "true").strip().lower() in ("1", "true", "yes", "on"):
        raise HTTPException(
            status_code=403,
            detail="Sign-up is disabled. Credentials are provisioned from the backend.",
        )
    email = (data.email or "").strip().lower()
    company = (data.company or "").strip()
    if not email or "@" not in email:
        raise HTTPException(status_code=400, detail="Enter a valid work email")
    if len(data.password or "") < 8:
        raise HTTPException(status_code=400, detail="Use a password of at least 8 characters")
    if not company:
        raise HTTPException(status_code=400, detail="Enter your company name")
    if not data.accept_terms:
        raise HTTPException(status_code=400, detail="Accept the terms and privacy policy")

    if find_user(email):
        raise HTTPException(status_code=409, detail="That email is already registered")

    created = create_tenant_with_owner(
        name=company,
        slug=company.lower().replace(" ", "-"),
        timezone=(data.timezone or DEFAULT_TIMEZONE).strip(),
        language=(data.language or DEFAULT_LANGUAGE).strip(),
        owner_name=(data.name or "").strip() or company,
        owner_email=email,
        password=data.password,
    )
    tenant_id = created.get("tenant_id") or ""
    from core.tenancy import set_context
    set_context(tenant_id, {"tenant_id": tenant_id})
    logger.info("Tenant created: {} ({})", company, tenant_id)

    token = create_token(email, "sales_1", tenant_id=tenant_id, user_id=created.get("user_id"))
    meta = console_session_meta(email, "sales_1")
    return {
        "token": token["token"],
        "role": "sales_1",
        "dashboard_role": meta["dashboard_role"],
        "email": email,
        "tenant_id": tenant_id,
        "company": company,
        "locked": meta["locked"],
        "can_switch_roles": meta["can_switch_roles"],
        "available_roles": meta["available_roles"],
    }


@router.post("/api/auth/signin")
@limiter.limit("10/minute")
async def signin(request: Request, data: SignInRequest):
    """Exchange backend-provisioned credentials for a tenant-scoped JWT."""
    email = (data.email or "").strip().lower()
    auth_user = authenticate_backend_user(email, data.password)
    if not auth_user:
        logger.warning("Failed sign-in attempt for {}", email or "<empty>")
        raise HTTPException(status_code=401, detail="Invalid email or password")

    tenant_id = str(auth_user.get("tenant_id") or "")
    role = auth_user.get("role") or "sales_1"
    from core.tenancy import set_context
    set_context(tenant_id, {"tenant_id": tenant_id})
    token = create_token(email, role, tenant_id=tenant_id, user_id=auth_user.get("user_id"))
    meta = console_session_meta(email, role)
    tenant = get_tenant(tenant_id) or {}
    return {
        "token": token["token"],
        "role": role,
        "dashboard_role": meta["dashboard_role"],
        "email": email,
        "tenant_id": tenant_id,
        "company": tenant.get("name", ""),
        "locked": meta["locked"],
        "can_switch_roles": meta["can_switch_roles"],
        "available_roles": meta["available_roles"],
    }


@router.post("/api/auth/forgot")
@limiter.limit("5/minute")
async def forgot_password(request: Request, data: ForgotRequest):
    """Always answers the same way, whether or not the address is known."""
    email = (data.email or "").strip().lower()
    if email and "@" in email:
        token = issue_reset_token(email)
        if token:
            # Never log the token itself; deliver it by email instead.
            logger.info("Password reset requested for {} (token issued, not logged)", email)
    return {
        "status": "sent",
        "message": "If that address is registered, a reset link is on its way.",
    }


@router.post("/api/auth/reset")
@limiter.limit("10/minute")
async def reset_password(request: Request, data: ResetRequest):
    if not data.token:
        raise HTTPException(status_code=400, detail="Reset token is required")
    if len(data.password or "") < 8:
        raise HTTPException(status_code=400, detail="Use a password of at least 8 characters")
    if not set_password_with_token(data.token, data.password):
        raise HTTPException(status_code=400, detail="That reset link is no longer valid")
    return {"status": "updated", "message": "Your password has been changed."}


@router.get("/api/tenant")
async def tenant_info(user: dict = Depends(get_current_user)):
    """The tenant of the signed in user, used by the shell and settings."""
    from core.storage import _get_conn
    from core.tenancy import current_tenant_id

    tenant_id = (user or {}).get("tenant_id") or current_tenant_id()
    tenant = get_tenant(tenant_id) or {}
    demo_data = ""
    agent_persona = ""
    try:
        conn = _get_conn()
        row = conn.execute(
            "SELECT value FROM app_meta WHERE key = 'demo_data'"
        ).fetchone()
        if row:
            demo_data = (row["value"] if isinstance(row, dict) else row[0]) or ""
        row_p = conn.execute(
            "SELECT value FROM app_meta WHERE key = 'agent_persona' AND tenant_id = %s",
            (tenant_id,),
        ).fetchone()
        if row_p:
            agent_persona = (row_p["value"] if isinstance(row_p, dict) else row_p[0]) or ""
    except Exception:
        pass
    return {
        "tenant_id": tenant_id,
        "company": tenant.get("name", "") or "AICall",
        "agent_persona": agent_persona or tenant.get("name", "") or "AICall",
        "slug": tenant.get("slug", ""),
        "timezone": tenant.get("timezone", DEFAULT_TIMEZONE),
        "default_language": tenant.get("default_language", DEFAULT_LANGUAGE),
        "language_mode": tenant.get("language_mode", "mirror"),
        "allowed_languages": tenant.get("allowed_languages", ""),
        "email": (user or {}).get("email", ""),
        "role": (user or {}).get("role", "sales_1"),
        "auth_required": AUTH_REQUIRED,
        "demo_data": demo_data,
    }


@router.post("/api/tenant")
async def update_tenant(data: CompanyRequest, user: dict = Depends(get_current_user)):
    """Update the company name, persona, and the language defaults."""
    from core.storage import _get_conn
    from core.tenancy import current_tenant_id

    tenant_id = (user or {}).get("tenant_id") or current_tenant_id()
    if not tenant_id:
        raise HTTPException(status_code=400, detail="No tenant for this session")
    conn = _get_conn()

    if data.agent_persona is not None:
        try:
            conn.execute(
                "INSERT INTO app_meta (tenant_id, key, value) VALUES (%s, 'agent_persona', %s) "
                "ON CONFLICT (tenant_id, key) DO UPDATE SET value = EXCLUDED.value",
                (tenant_id, data.agent_persona.strip()),
            )
        except Exception:
            pass

    fields = []
    values: list = []
    for column, value in (
        ("name", data.name),
        ("timezone", data.timezone),
        ("default_language", data.default_language),
        ("language_mode", data.language_mode),
        ("allowed_languages", data.allowed_languages),
    ):
        if value is None:
            continue
        fields.append(f"{column} = %s")
        values.append(value)
    if fields:
        values.append(tenant_id)
        conn.execute(
            f"UPDATE public.tenants SET {', '.join(fields)} WHERE id = %s", tuple(values)
        )
    return {"status": "saved", "tenant": get_tenant(tenant_id)}


class CredentialEntry(BaseModel):
    email: str
    password: str
    name: str = "Operator"
    role: str = "sales_1"


class CredentialsUploadRequest(BaseModel):
    users: Optional[list[CredentialEntry]] = None
    csv: Optional[str] = None


def _require_admin_access(request: Request) -> dict:
    """Validate platform-operator access for the credential admin routes.

    Two ways in, both fail closed:
    1. ``X-Admin-Key`` matching the dedicated ``ADMIN_API_KEY`` env var. The
       JWT signing secret is NOT accepted here (it is not an admin key).
    2. A Bearer JWT that carries an explicit ``operator: true`` claim AND an
       owner/admin role. Ordinary tenant logins (sales_1, etc.) never qualify:
       a tenant user must not be able to list, overwrite or delete other
       tenants' credentials.
    """
    admin_key = (request.headers.get("X-Admin-Key") or "").strip()
    if admin_key:
        expected = (os.getenv("ADMIN_API_KEY") or "").strip()
        if not expected:
            raise HTTPException(
                status_code=503,
                detail="ADMIN_API_KEY is not configured on the server",
            )
        if hmac.compare_digest(admin_key, expected):
            return {"auth": "admin_key", "role": "operator"}
        raise HTTPException(status_code=401, detail="Invalid admin key")

    auth_header = (request.headers.get("Authorization") or "").strip()
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
        payload = _decode_jwt(token)
        if not payload:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        role = (payload.get("role") or "").strip().lower()
        if role in ("owner", "admin") and payload.get("operator") is True:
            return payload
        raise HTTPException(status_code=403, detail="Platform operator access required")

    raise HTTPException(status_code=401, detail="Admin authentication required")


def _parse_csv_credentials(raw_csv: str) -> list[dict]:
    """Parse ``email,password[,name,role]`` CSV text into credential dicts."""
    text = (raw_csv or "").strip()
    if not text:
        return []
    reader = csv.DictReader(io.StringIO(text))
    if not reader.fieldnames:
        return []
    # Normalize fieldnames to lowercase
    normalized_rows: list[dict] = []
    for row in reader:
        lower_row = {(k or "").strip().lower(): (v or "").strip() for k, v in row.items() if k}
        email = lower_row.get("email", "")
        password = lower_row.get("password", "") or lower_row.get("password_hash", "")
        if not email or not password:
            continue
        normalized_rows.append(
            {
                "email": email,
                "password": password,
                "name": lower_row.get("name") or "Operator",
                "role": lower_row.get("role") or "sales_1",
            }
        )
    return normalized_rows


@router.post("/api/auth/admin/credentials")
async def upload_credentials(request: Request, data: CredentialsUploadRequest):
    """Upload or update operator credentials from the backend (JSON list or CSV text)."""
    _require_admin_access(request)

    entries: list[dict] = []
    if data.users:
        for entry in data.users:
            entries.append(
                {
                    "email": (entry.email or "").strip().lower(),
                    "password": entry.password,
                    "name": (entry.name or "Operator").strip() or "Operator",
                    "role": (entry.role or "sales_1").strip() or "sales_1",
                }
            )
    if data.csv:
        entries.extend(_parse_csv_credentials(data.csv))

    if not entries:
        raise HTTPException(status_code=400, detail="Provide at least one credential in users or csv")

    upserted: list[dict] = []
    file_entries: list[dict] = []
    for item in entries:
        try:
            saved = upsert_tenant_user(
                email=item["email"],
                password=item["password"],
                name=item["name"],
                role=item["role"],
            )
            upserted.append(saved)
            file_entries.append(item)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc)) from exc

    save_credentials_file(file_entries)
    logger.info("Provisioned {} operator credential(s) via backend admin API", len(upserted))
    return {"status": "uploaded", "count": len(upserted), "users": upserted}


@router.get("/api/auth/admin/credentials")
async def list_credentials(request: Request):
    """List provisioned operator accounts (without password hashes)."""
    _require_admin_access(request)
    return {"users": list_tenant_users()}


@router.delete("/api/auth/admin/credentials/{email}")
async def delete_credential(request: Request, email: str):
    """Remove an operator credential from DB and backend credentials file."""
    _require_admin_access(request)
    clean_email = (email or "").strip().lower()
    ok = delete_tenant_user(clean_email)
    remove_from_credentials_file(clean_email)
    return {"status": "deleted", "email": clean_email, "deleted": ok}

