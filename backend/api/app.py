"""Build FastAPI app: routers, static UI, OpenAPI (/docs safe)."""

from __future__ import annotations

import inspect
from typing import Any

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.openapi.utils import get_openapi
from fastapi.staticfiles import StaticFiles
from loguru import logger

from api.lifespan import lifespan
from api.routes import (
    callbacks_router,
    campaign_router,
    cases_router,
    console_router,
    events_router,
    factory_router,
    health_router,
    schedules_router,
    ui_router,
    vobiz_router,
    vobiz_recordings_router,
    web_voice_router,
    auth_router,
    whatsapp_router,
    whatsapp_proxy_router,
    notifications_router,
    dashboard_api_router,
    tenant_auth_router,
    campaign_workspace_router,
    mcp_router,
    llm_router,
    voice_settings_router,
    email_reports_router,
)
from pathlib import Path
from config import FRONTEND_DIR
from core.rate_limit import RateLimitMiddleware
from core.tenancy import set_context


def _resolve_tenant(request: Request) -> str:
    """Work out which tenant this request belongs to.

    With a token the tenant comes from the token. In open access mode the
    first tenant is used, so the console works without a sign in.
    """
    from core.auth import AUTH_REQUIRED, _decode_jwt
    from core.tenant_store import first_tenant_id

    auth = (request.headers.get("Authorization") or "").strip()
    token = ""
    if auth.startswith("Bearer "):
        token = auth[7:]
    else:
        for key in ("access_token", "token"):
            token = (request.query_params.get(key) or "").strip()
            if token:
                break
    if token:
        payload = _decode_jwt(token)
        if payload and payload.get("tenant_id"):
            return str(payload["tenant_id"])
    if not AUTH_REQUIRED:
        return first_tenant_id()
    return ""


def create_app() -> FastAPI:
    app = FastAPI(
        title="AICall Bridge",
        version="2.0.0-bridge",
        lifespan=lifespan,
        description=(
            "**Operator console (HTML):** [GET /](/) ?? [GET /ui](/ui) ?? [GET /console](/console) ?? "
            "[GET /bridge](/bridge) ??? not the same as this API explorer."
        ),
    )
    app.add_middleware(RateLimitMiddleware, default_rate="300/minute")

    # ── CORS ───────────────────────────────────────────────────
    import os
    _cors_origins = [
        o.strip() for o in os.getenv("CORS_ALLOWED_ORIGINS", "").split(",") if o.strip()
    ] or ["http://localhost:8010", "http://127.0.0.1:8010"]
    app.add_middleware(
        CORSMiddleware,
        allow_origins=_cors_origins,
        allow_credentials=True,
        allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
        allow_headers=["*"],
    )

    # ── Security headers ───────────────────────────────────────
    @app.middleware("http")
    async def security_headers(request: Request, call_next):
        response = await call_next(request)
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "DENY")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        response.headers.setdefault("Permissions-Policy", "camera=(), microphone=(self), geolocation=()")
        if (request.headers.get("x-forwarded-proto") or request.url.scheme) == "https":
            response.headers.setdefault(
                "Strict-Transport-Security", "max-age=31536000; includeSubDomains"
            )
        response.headers.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
            "connect-src 'self' ws: wss:; media-src 'self' blob:; "
            "font-src 'self';"
        )
        return response

    # -- Auth wall (active only when AUTH_REQUIRED=true) ------------------
    # Open-access mode (the default) is unchanged. When enabled, every
    # request needs a valid JWT except the auth pages, static assets,
    # /health, and the provider webhooks (which carry their own checks).
    from core.auth import AUTH_REQUIRED as _AUTH_WALL_ON, _decode_jwt as _auth_wall_decode
    from fastapi.responses import JSONResponse as _JSONResponse

    _AUTH_WALL_PUBLIC_EXACT = {
        "/health", "/api/login", "/api/auth/signin", "/api/auth/signup",
        "/api/auth/forgot", "/api/auth/reset",
        "/", "/app", "/bridge", "/login", "/signin", "/signup", "/forgot",
        "/auth", "/auth.html", "/index.html", "/ui", "/console", "/console.html",
        "/legacy", "/legacy.html", "/terms", "/terms.html", "/privacy",
        "/privacy.html", "/favicon.ico",
    }
    _AUTH_WALL_PUBLIC_PREFIXES = [
        "/static/", "/media/",
        "/api/auth/admin/credentials",
    ]
    # AUDIT-FIX: provider callbacks are only public when vendors are actually
    # wired. AUTH_WALL_OPEN_WEBHOOKS=false (used by the no-vendor test
    # deployment) fails them closed behind the auth wall so unauthenticated
    # callers cannot trigger state changes.
    if os.getenv("AUTH_WALL_OPEN_WEBHOOKS", "true").strip().lower() == "true":
        _AUTH_WALL_PUBLIC_PREFIXES += ["/vobiz/", "/api/whatsapp/webhook"]
    _AUTH_WALL_PUBLIC_PREFIXES = tuple(_AUTH_WALL_PUBLIC_PREFIXES)

    @app.middleware("http")
    async def auth_wall(request: Request, call_next):
        if not _AUTH_WALL_ON:
            return await call_next(request)
        path = request.url.path
        if path in _AUTH_WALL_PUBLIC_EXACT or path.startswith(_AUTH_WALL_PUBLIC_PREFIXES):
            return await call_next(request)
        token = ""
        auth_header = (request.headers.get("Authorization") or "").strip()
        if auth_header.startswith("Bearer "):
            token = auth_header[7:].strip()
        if not token:
            token = (
                request.query_params.get("access_token")
                or request.query_params.get("token")
                or ""
            ).strip()
        if token and _auth_wall_decode(token):
            return await call_next(request)
        return _JSONResponse({"detail": "Authentication required"}, status_code=401)

    @app.middleware("http")
    async def tenant_scope(request: Request, call_next):
        """Scope every request to one tenant before the handler runs."""
        if request.url.path == "/health":
            return await call_next(request)
        tenant_id = _resolve_tenant(request)
        set_context(tenant_id, {"tenant_id": tenant_id})
        try:
            return await call_next(request)
        finally:
            set_context("", {})

    @app.middleware("http")
    async def no_cache_static(request: Request, call_next):
        """Never serve a stale console build.

        The console is a single page app, so a cached script file would keep
        running the previous version in the browser.
        """
        response = await call_next(request)
        path = request.url.path
        if path.startswith("/static") or path.endswith((".html", ".js", ".css")):
            response.headers["Cache-Control"] = "no-store, max-age=0"
        return response

    app.include_router(ui_router)
    app.include_router(health_router)
    app.include_router(vobiz_router)
    app.include_router(vobiz_recordings_router)
    app.include_router(web_voice_router)
    app.include_router(factory_router)
    app.include_router(campaign_router)
    app.include_router(console_router)
    app.include_router(cases_router)
    app.include_router(schedules_router)
    app.include_router(callbacks_router)
    app.include_router(auth_router)
    app.include_router(whatsapp_router)
    app.include_router(whatsapp_proxy_router)
    app.include_router(events_router)
    app.include_router(notifications_router)
    app.include_router(dashboard_api_router)
    app.include_router(tenant_auth_router)
    app.include_router(campaign_workspace_router)
    app.include_router(mcp_router)
    app.include_router(llm_router)
    app.include_router(voice_settings_router)
    app.include_router(email_reports_router)

    static_dir = FRONTEND_DIR / "static"
    if static_dir.is_dir():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    media_dir = FRONTEND_DIR.parent / "backend" / "media"
    if media_dir.is_dir():
        app.mount("/media", StaticFiles(directory=str(media_dir)), name="media")

    def openapi_with_fallback() -> dict[str, Any]:
        if app.openapi_schema is not None:
            return app.openapi_schema

        hooks = getattr(app, "webhooks", None)
        webhooks_routes = getattr(hooks, "routes", []) if hooks is not None else []

        cand: dict[str, Any] = {
            "title": app.title,
            "version": app.version,
            "openapi_version": app.openapi_version,
            "description": app.description,
            "routes": app.routes,
            "webhooks": webhooks_routes,
        }
        for key, attr in (
            ("summary", "summary"),
            ("terms_of_service", "terms_of_service"),
            ("contact", "contact"),
            ("license_info", "license_info"),
            ("tags", "openapi_tags"),
            ("servers", "servers"),
            ("separate_input_output_schemas", "separate_input_output_schemas"),
            ("external_docs", "openapi_external_docs"),
        ):
            if hasattr(app, attr):
                cand[key] = getattr(app, attr)

        filtered = {k: v for k, v in cand.items() if k in inspect.signature(get_openapi).parameters}
        try:
            schema = get_openapi(**filtered)
        except Exception as exc:  # noqa: BLE001 ??? documented fallback for Swagger
            logger.exception("OpenAPI generation failed ??? Swagger will use minimal schema.")
            schema = {
                "openapi": "3.1.0",
                "info": {
                    "title": app.title,
                    "version": app.version,
                    "description": (
                        (app.description or "")
                        + "\n\n_Tip: Full OpenAPI could not be built; see server logs.\nReason: {!r}_".format(
                            exc,
                        ),
                    ),
                },
                "paths": {
                    "/health": {"get": {"summary": "Health", "responses": {"200": {"description": "OK"}}}},
                    "/vobiz/answer": {
                        "post": {"summary": "Vobiz answer POST", "responses": {"200": {"description": "XML"}}},
                        "get": {"summary": "Vobiz answer GET", "responses": {"200": {"description": "XML"}}},
                    },
                },
            }
        app.openapi_schema = schema
        return schema

    app.openapi = openapi_with_fallback  # type: ignore[method-assign]

    return app


app = create_app()


