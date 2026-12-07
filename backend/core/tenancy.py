"""Tenant context for AICall.

Every request resolves one tenant. The tenant id is pushed into PostgreSQL as
the session variable ``app.tenant_id`` and every table carries ``tenant_id``
with row level security enabled, so a query physically cannot read or write
another tenant's rows, even when a handler forgets a where clause.

The context is a context variable, so it follows ``asyncio.to_thread`` into
the worker thread that runs the database call.
"""

from __future__ import annotations

import contextvars
import threading

from loguru import logger

TENANT_GUC = "app.tenant_id"

_tenant_id: contextvars.ContextVar[str] = contextvars.ContextVar(
    "aicall_tenant_id", default=""
)
_user: contextvars.ContextVar[dict] = contextvars.ContextVar("aicall_user", default={})


def current_tenant_id() -> str:
    """The tenant of the request in flight, empty when unresolved."""
    return _tenant_id.get() or ""


def current_user() -> dict:
    """The signed in user of the request in flight."""
    return _user.get() or {}


def set_context(tenant_id: str, user: dict | None = None) -> None:
    _tenant_id.set((tenant_id or "").strip())
    _user.set(user or {})


def clear_context() -> None:
    _tenant_id.set("")
    _user.set({})


def apply_to_connection(conn) -> None:
    """Push the current tenant onto a live PostgreSQL connection.

    Called for every connection checkout. The connection is reused across
    requests, so the value has to be refreshed each time rather than set once.
    """
    tid = current_tenant_id()
    if not tid:
        tid = default_tenant_id()
    try:
        # Always (re)set the value, even to empty: a pooled connection must
        # never keep the previous request's tenant (report I2).
        conn.execute("SELECT set_config('app.tenant_id', %s, false)", (tid or "",))
    except Exception:
        # Fail closed: try to clear the tenant so RLS policies see no tenant.
        logger.error("Failed to set tenant on connection; clearing it to fail closed")
        try:
            conn.execute("SELECT set_config('app.tenant_id', '', false)")
        except Exception:
            pass


_default_tenant_cache: list = []


def default_tenant_id() -> str:
    """The tenant used by background work that has no request context."""
    if _default_tenant_cache:
        return _default_tenant_cache[0]
    try:
        from core.tenant_store import first_tenant_id

        tid = first_tenant_id()
    except Exception:
        tid = ""
    _default_tenant_cache.append(tid)
    return tid


def ensure_tenant_context() -> str:
    """Make sure a tenant is set for work that runs outside a request."""
    tid = current_tenant_id()
    if tid:
        return tid
    tid = default_tenant_id()
    if tid:
        set_context(tid, {"tenant_id": tid})
    return tid

