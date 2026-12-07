"""JWT-based authentication for production use."""

from __future__ import annotations

import os
import secrets
import time
from typing import Optional

import jwt
import bcrypt
from fastapi import Request, HTTPException, Depends
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from loguru import logger
from core.rate_limit import limiter


def _resolve_jwt_secret() -> str:
    """JWT signing secret, from ``JWT_SECRET_KEY`` only (report A3).

    No file or time-based fallback: a deployment without the secret must fail
    at startup instead of signing tokens with a guessable or per-worker key.
    """
    raw = os.getenv("JWT_SECRET_KEY", "").strip()
    if len(raw) < 32:
        raise RuntimeError(
            "JWT_SECRET_KEY must be set to at least 32 random bytes. "
            "Generate one with: python -c \"import secrets; print(secrets.token_hex(32))\""
        )
    return raw


SECRET_KEY = _resolve_jwt_secret()

ALGORITHM = "HS256"
TOKEN_EXPIRY_HOURS = 24

security = HTTPBearer(auto_error=False)

# --- Open-access mode -------------------------------------------------------
# AUTH_REQUIRED=false: the console is open to anyone who has the URL. The
# default is true (report A2); open mode must now be chosen explicitly.
# The full JWT/bcrypt machinery below is kept intact and is re-enabled simply by
# setting AUTH_REQUIRED=true in .env.production. In open mode every request is
# attributed to a default operator account so role scoping keeps working.
AUTH_REQUIRED = os.getenv("AUTH_REQUIRED", "true").strip().lower() in (
    "1",
    "true",
    "yes",
    "on",
)
OPEN_ACCESS_EMAIL = os.getenv("OPEN_ACCESS_EMAIL", "operator@aicall.local").strip().lower()

# Roles that map to independent agent sandboxes.
_SANDBOX_ROLES = frozenset({"sales_1", "sales_2", "sales_3", "sales_4", "sales_5", "sales_6"})
# Admin / master login can flip between sandboxes.
_CONSOLE_ADMIN_ROLES = frozenset({"sales_1", "owner", "admin"})
_CONSOLE_SWITCHABLE_ROLES = frozenset({"sales_1", "owner", "admin"})
_CONSOLE_LOCKED_ROLES = frozenset()  # no role is hard-locked; admins can switch

# User store: no built-in logins. Protected deployments provide operator
# credentials through OPERATOR_EMAIL / OPERATOR_PASSWORD[_HASH] or credentials.json
# so no fixed secrets are hardcoded in source.
_VALID_USERS = {}
_operator_email = os.getenv("OPERATOR_EMAIL", "").strip().lower()
_operator_hash = os.getenv("OPERATOR_PASSWORD_HASH", "").strip()
_operator_pass = os.getenv("OPERATOR_PASSWORD", "").strip()
_operator_role = os.getenv("OPERATOR_ROLE", "sales_1").strip() or "sales_1"
if _operator_email and _operator_hash:
    _VALID_USERS[_operator_email] = {
        "password_hash": _operator_hash.encode("utf-8"),
        "role": _operator_role,
    }
elif _operator_email and _operator_pass:
    _VALID_USERS[_operator_email] = {
        "password_hash": bcrypt.hashpw(_operator_pass.encode("utf-8"), bcrypt.gensalt()),
        "role": _operator_role,
    }



def dashboard_role_for_token(email: str | None, jwt_role: str | None) -> str:
    """Canonical console dataset role for this login.

    Sandbox logins (sales_1 / sales_2) stay in their own sandbox.
    Admin logins default to sales_1 but the UI may switch.
    """
    from core.state import normalize_console_role

    r = normalize_console_role(jwt_role)
    if r in _SANDBOX_ROLES:
        return r
    # Admin / unknown → start at sales_1 so the toggle is meaningful.
    return "sales_1"


def console_session_meta(email: str | None, jwt_role: str | None) -> dict[str, object]:
    """Payload for ``GET /api/me`` — single source of truth for the operator UI."""
    from core.state import normalize_console_role

    r = normalize_console_role(jwt_role)
    is_admin = r in _CONSOLE_ADMIN_ROLES
    return {
        "email": (email or "").strip().lower(),
        "jwt_role": r,
        "dashboard_role": dashboard_role_for_token(email, jwt_role),
        "locked": not is_admin,
        "can_switch_roles": is_admin,
        "available_roles": sorted(_SANDBOX_ROLES),
    }


def jwt_payload_from_request(request: Request) -> dict | None:
    """Decode Bearer JWT or ``access_token`` / ``token`` query param."""
    auth = (request.headers.get("Authorization") or "").strip()
    if auth.startswith("Bearer "):
        payload = _decode_jwt(auth[7:])
        if payload:
            return payload
    for key in ("access_token", "token"):
        raw = (request.query_params.get(key) or "").strip()
        if raw:
            payload = _decode_jwt(raw)
            if payload:
                return payload
    return None


def console_role_from_request(request: Request, *, default: str = "sales_1") -> str:
    """Resolve campaign/console role from JWT."""
    from core.state import normalize_console_role

    payload = jwt_payload_from_request(request)
    if payload:
        return dashboard_role_for_token(
            payload.get("email"),
            payload.get("role"),
        )
    return normalize_console_role(default)


def _encode_jwt(payload: dict) -> str:
    """Encode payload as a JWT using PyJWT."""
    payload["exp"] = int(time.time()) + (TOKEN_EXPIRY_HOURS * 3600)
    payload["iat"] = int(time.time())
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def _decode_jwt(token: str) -> Optional[dict]:
    """Decode and verify a JWT with PyJWT (pinned algorithm)."""
    try:
        return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        return None


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    if not AUTH_REQUIRED:
        payload = _decode_jwt(credentials.credentials) if credentials else None
        if payload:
            return {
                "email": payload.get("email"),
                "role": payload.get("role"),
                "tenant_id": payload.get("tenant_id") or "",
                "user_id": payload.get("user_id"),
            }
        from core.tenancy import current_tenant_id

        return {
            "email": OPEN_ACCESS_EMAIL,
            "role": "sales_1",
            "tenant_id": current_tenant_id(),
            "user_id": None,
        }

    if not credentials:
        raise HTTPException(status_code=401, detail="Not authenticated")

    payload = _decode_jwt(credentials.credentials)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid or expired token")

    return {
        "email": payload.get("email"),
        "role": payload.get("role"),
        "tenant_id": payload.get("tenant_id") or "",
        "user_id": payload.get("user_id"),
    }


async def get_current_user_optional(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> Optional[dict]:
    """Optional auth — returns None if no token (for public endpoints)."""
    if credentials:
        payload = _decode_jwt(credentials.credentials)
        if payload:
            return {
                "email": payload.get("email"),
                "role": payload.get("role"),
                "tenant_id": payload.get("tenant_id") or "",
                "user_id": payload.get("user_id"),
            }
    if not AUTH_REQUIRED:
        from core.tenancy import current_tenant_id

        return {
            "email": OPEN_ACCESS_EMAIL,
            "role": "sales_1",
            "tenant_id": current_tenant_id(),
            "user_id": None,
        }
    return None


def create_token(email: str, role: str, tenant_id: str = "", user_id=None) -> dict:
    """Create a JWT token and return it.

    The token carries the tenant, so every request is scoped without the
    client having to name the tenant anywhere.
    """
    payload = {"email": email, "role": role}
    if tenant_id:
        payload["tenant_id"] = tenant_id
    if user_id is not None:
        payload["user_id"] = user_id
    token = _encode_jwt(payload)
    return {"token": token, "expires_in": TOKEN_EXPIRY_HOURS * 3600}


def verify_password(email: str, password: str) -> Optional[str]:
    """Verify user credentials and return role, or None if invalid."""
    if not AUTH_REQUIRED:
        return "sales_1"
    user = _VALID_USERS.get(email.lower())
    if not user:
        return None
    stored_hash = user["password_hash"]
    if isinstance(stored_hash, str):
        stored_hash = stored_hash.encode()
    if bcrypt.checkpw(password.encode(), stored_hash):
        return user["role"]
    return None


def _normalize_auth_role(raw_role: Optional[str]) -> str:
    r = (raw_role or "sales_1").strip().lower()
    if r in ("owner", "admin", ""):
        return "sales_1"
    return r


def authenticate_backend_user(email: str, password: str) -> Optional[dict]:
    """Authenticate an operator against Postgres tenant_users or backend config.

    Always verifies the password hash regardless of AUTH_REQUIRED so login
    endpoints never accept invalid passwords.
    """
    from core.tenant_store import (
        find_user,
        first_tenant_id,
        load_credentials_file,
        touch_login,
        verify_password_hash,
    )

    clean_email = (email or "").strip().lower()
    raw_password = password or ""
    if not clean_email or not raw_password:
        return None

    try:
        db_user = find_user(clean_email)
    except Exception as exc:
        logger.debug("DB user lookup skipped for {}: {}", clean_email, exc)
        db_user = None

    if db_user is not None:
        if not verify_password_hash(raw_password, db_user.get("password_hash") or ""):
            return None
        uid = db_user.get("user_id") or db_user.get("id")
        if uid:
            touch_login(uid)
        tid = str(db_user.get("tenant_id") or "").strip()
        if not tid:
            try:
                tid = first_tenant_id()
            except Exception:
                tid = ""
        return {
            "email": clean_email,
            "role": _normalize_auth_role(db_user.get("role")),
            "tenant_id": tid,
            "user_id": uid,
            "name": db_user.get("name") or "",
        }

    # Fallback: env credentials or backend/data/credentials.json
    tid = ""
    try:
        tid = first_tenant_id()
    except Exception:
        tid = ""

    env_user = _VALID_USERS.get(clean_email)
    if env_user:
        stored_hash = env_user["password_hash"]
        if isinstance(stored_hash, str):
            stored_hash = stored_hash.encode("utf-8")
        try:
            if bcrypt.checkpw(raw_password.encode("utf-8"), stored_hash):
                return {
                    "email": clean_email,
                    "role": _normalize_auth_role(env_user.get("role")),
                    "tenant_id": tid,
                    "user_id": None,
                    "name": os.getenv("OPERATOR_NAME", "Admin Operator").strip() or "Admin Operator",
                }
        except Exception:
            pass
        return None

    for item in load_credentials_file():
        if item["email"] == clean_email:
            secret = item["secret"]
            matched = (
                verify_password_hash(raw_password, secret)
                if secret.startswith(("$2b$", "$2a$", "$2y$"))
                else secrets.compare_digest(raw_password, secret)
            )
            if matched:
                return {
                    "email": clean_email,
                    "role": _normalize_auth_role(item.get("role")),
                    "tenant_id": item.get("tenant_id") or tid,
                    "user_id": None,
                    "name": item.get("name") or "Operator",
                }
            return None

    return None


def require_role(role: str):
    """Dependency factory that validates the JWT role matches the requested role."""
    async def _require_role(
        credentials: HTTPAuthorizationCredentials = Depends(security),
    ) -> dict:
        if not credentials:
            raise HTTPException(status_code=401, detail="Not authenticated")
        payload = _decode_jwt(credentials.credentials)
        if not payload:
            raise HTTPException(status_code=401, detail="Invalid or expired token")
        user_role = payload.get("role")
        if user_role != role:
            raise HTTPException(
                status_code=403, detail=f"Role '{role}' required"
            )
        return {
            "email": payload.get("email"),
            "role": user_role,
        }

    return _require_role

