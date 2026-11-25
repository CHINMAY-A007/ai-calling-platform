"""Serve operator / VPS console HTML under ``frontend/``."""

from __future__ import annotations

from pathlib import Path
from typing import Optional

from fastapi import APIRouter
from fastapi.responses import FileResponse, HTMLResponse
from loguru import logger
from starlette.responses import RedirectResponse

from config import FRONTEND_DIR

router = APIRouter(tags=["ui"])

# Main page order: canonical AICall app, then fallback.
_MAIN_PAGE_CANDIDATES = ("app.html", "console.html", "index.html")

_HTML_NAMES = frozenset(
    {
        "app.html",
        "console.html",
        "auth.html",
        "login.html",
        "privacy.html",
        "terms.html",
        "index.html",
        "voice_test.html",
    }
)


def _resolve_main_path() -> Optional[Path]:
    for name in _MAIN_PAGE_CANDIDATES:
        p = FRONTEND_DIR / "templates" / name
        if p.is_file():
            return p
    return None


def _stub_response() -> HTMLResponse:
    return HTMLResponse(
        "<!DOCTYPE html><html><body><h1>AICall Bridge</h1>"
        "<p>No console HTML — add <code>frontend/templates/app.html</code> "
        "(or <code>frontend/templates/console.html</code>). Try <code>GET /health</code>.</p></body></html>",
        headers={"Cache-Control": "no-store, max-age=0"},
    )


def _html_response_from_file(path: Path) -> HTMLResponse:
    html = path.read_text(encoding="utf-8")
    return HTMLResponse(
        content=html,
        media_type="text/html; charset=utf-8",
        headers={"Cache-Control": "no-store, max-age=0"},
    )


def html_main_dashboard():
    """`GET /` / `/app`: prefer ``app.html`` (the canonical AICall console)."""
    main = _resolve_main_path()
    if not main:
        logger.warning("No main frontend at {} ([app.html | console.html | index.html]).", FRONTEND_DIR)
        return _stub_response()
    return _html_response_from_file(main)


async def html_whitelisted_file(name: str):
    """Serve a template *.html without path traversal."""
    if name not in _HTML_NAMES:
        return HTMLResponse("Not found", status_code=404)
    path = FRONTEND_DIR / "templates" / name
    if not path.is_file():
        return HTMLResponse("Not found", status_code=404)
    return FileResponse(
        path,
        media_type="text/html; charset=utf-8",
        headers={"Cache-Control": "no-store, max-age=0"},
    )


@router.get("/")
async def serve_home():
    return html_main_dashboard()


@router.get("/app")
async def serve_app():
    return await html_whitelisted_file("app.html")


@router.get("/bridge")
async def serve_bridge_alias():
    return html_main_dashboard()


@router.get("/login")
async def serve_login_alias():
    """Sign-in page."""
    login_path = FRONTEND_DIR / "templates" / "auth.html"
    if login_path.is_file():
        return await html_whitelisted_file("auth.html")
    return await html_whitelisted_file("login.html")


@router.get("/signin")
@router.get("/forgot")
async def serve_signin_alias():
    """Auth page aliases (the console redirects 401s to /login or /signin)."""
    return await html_whitelisted_file("auth.html")


@router.get("/signup")
async def serve_signup_redirect():
    """Sign-up is disabled; redirect to login."""
    return RedirectResponse(url="/login", status_code=307)


@router.get("/auth")
@router.get("/auth.html")
async def serve_auth_alias():
    return await html_whitelisted_file("auth.html")


@router.get("/index.html")
async def serve_index_html_explicit():
    path = FRONTEND_DIR / "index.html"
    if path.is_file():
        return _html_response_from_file(path)
    return html_main_dashboard()


@router.get("/ui")
async def serve_ui_alias():
    return html_main_dashboard()


@router.get("/console")
async def serve_console_alias():
    """Canonical AICall console from repo (app.html)."""
    app_path = FRONTEND_DIR / "templates" / "app.html"
    if app_path.is_file():
        return await html_whitelisted_file("app.html")
    return await html_whitelisted_file("console.html")


@router.get("/console.html", include_in_schema=False)
async def serve_console_explicit():
    return await serve_console_alias()


@router.get("/legacy")
@router.get("/legacy.html")
async def serve_legacy_console():
    """Legacy single-file console."""
    return await html_whitelisted_file("console.html")


@router.get("/dashboard", include_in_schema=False)
async def redirect_dashboard_to_console():
    """Canonical console is `/console`."""
    return RedirectResponse(url="/console", status_code=307)


@router.get("/login.html", include_in_schema=False)
async def serve_login_explicit():
    return await serve_login_alias()


@router.get("/privacy")
@router.get("/privacy.html")
async def serve_privacy():
    return await html_whitelisted_file("privacy.html")


@router.get("/terms")
@router.get("/terms.html")
async def serve_terms():
    return await html_whitelisted_file("terms.html")


@router.get("/voice_test.html", include_in_schema=False)
async def serve_voice_test_explicit():
    return await html_whitelisted_file("voice_test.html")


@router.get("/voice-test")
@router.get("/voice_test")
async def serve_voice_test_alias():
    return await html_whitelisted_file("voice_test.html")

