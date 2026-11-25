from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel
from core.auth import (
    authenticate_backend_user,
    console_session_meta,
    create_token,
    get_current_user,
    limiter,
)
from core.tenant_store import get_tenant
from loguru import logger

router = APIRouter(tags=["auth"])

class LoginRequest(BaseModel):
    email: str
    password: str

@router.post("/api/login")
@limiter.limit("5/minute")
async def login(request: Request, data: LoginRequest):
    email = (data.email or "").strip().lower()
    logger.info(f"Login attempt for: {email}")
    auth_user = authenticate_backend_user(email, data.password)
    if not auth_user:
        logger.warning(f"Invalid login for: {email}")
        raise HTTPException(status_code=401, detail="Invalid email or password")
    tenant_id = str(auth_user.get("tenant_id") or "")
    role = auth_user.get("role") or "sales_1"
    from core.tenancy import set_context
    set_context(tenant_id, {"tenant_id": tenant_id})
    token_data = create_token(
        email,
        role,
        tenant_id=tenant_id,
        user_id=auth_user.get("user_id"),
    )
    meta = console_session_meta(email, role)
    tenant = get_tenant(tenant_id) or {}
    return {
        "token": token_data["token"],
        "role": role,
        "dashboard_role": meta["dashboard_role"],
        "email": email,
        "tenant_id": tenant_id,
        "company": tenant.get("name", ""),
        "locked": meta["locked"],
        "can_switch_roles": meta["can_switch_roles"],
        "available_roles": meta["available_roles"],
    }


@router.get("/api/me")
async def session_me(user: dict = Depends(get_current_user)):
    """Tell the console which campaign dataset to load (authoritative; ignores stale ?role=)."""
    return console_session_meta(user.get("email"), user.get("role"))
