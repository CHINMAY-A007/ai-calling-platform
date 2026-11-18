"""Tenant authentication: sign up, sign in, forgot password, company settings.

The existing ``AUTH_REQUIRED`` switch still governs the mode. With the switch
off the console is open to anyone with the link. With it on, these endpoints
are the way in, and every issued token carries the tenant id.
"""

import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from loguru import logger
from pydantic import BaseModel, Field

from core.auth import (
    AUTH_REQUIRED,
    console_session_meta,
    create_token,
    get_current_user,
    limiter,
)
from core.tenant_store import (
    consume_reset_token,
    create_tenant_with_owner,
    find_user,
    first_tenant_id,
    get_tenant,
    issue_reset_token,
    set_password_with_token,
    touch_login,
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
    """Create a tenant and its first owner."""
    if os.getenv("SIGNUP_DISABLED", "").strip().lower() in ("1", "true", "yes", "on"):
        raise HTTPException(status_code=403, detail="Sign-up is disabled on this deployment")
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
    """Exchange credentials for a token that carries the tenant."""
    email = (data.email or "").strip().lower()
    user = find_user(email)
    if not user or not verify_password_hash(data.password, user.get("password_hash")):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    tenant_id = str(user.get("tenant_id") or "")
    from core.tenancy import set_context
    set_context(tenant_id, {"tenant_id": tenant_id})
    touch_login(user.get("id"))
    token = create_token(email, user.get("role") or "sales_1", tenant_id=tenant_id, user_id=user.get("id"))
    meta = console_session_meta(email, user.get("role") or "sales_1")
    tenant = get_tenant(tenant_id) or {}
    return {
        "token": token["token"],
        "role": user.get("role") or "sales_1",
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
            logger.info("Password reset requested for {}", email)
            logger.info(
                "Reset token (development delivery): {}", token
            )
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
