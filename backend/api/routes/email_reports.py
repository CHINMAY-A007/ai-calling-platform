"""Email automation settings and multi-format AICall report API endpoints."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import re
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, Field

from core.auth import AUTH_REQUIRED, _decode_jwt, get_current_user
from services.email_leads import (
    generate_format_bytes,
    get_email_settings,
    parse_recipients,
    save_email_settings,
    send_report_email,
    test_smtp_connection,
)
from services.excel_report import build_report_dataset

router = APIRouter(tags=["email_reports"])

_IST = timezone(timedelta(hours=5, minutes=30))


def _require_query_or_header_auth(request: Request) -> dict:
    """Authenticate via Authorization Bearer header OR ?access_token= / ?token= for direct downloads."""
    auth_header = (request.headers.get("Authorization") or "").strip()
    token = ""
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
    if not token:
        token = (
            request.query_params.get("access_token")
            or request.query_params.get("token")
            or ""
        ).strip()
    if token:
        payload = _decode_jwt(token)
        if payload:
            return payload
    if not AUTH_REQUIRED:
        return {"email": "open-access", "role": "sales_1"}
    raise HTTPException(status_code=401, detail="Not authenticated")


class EmailSettingsUpdate(BaseModel):
    sender_email: Optional[str] = None
    app_password: Optional[str] = None
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = Field(default=None, ge=1, le=65535)
    brand_name: Optional[str] = None
    default_recipients: Optional[str] = None
    auto_eod_enabled: Optional[bool] = None
    auto_send_time: Optional[str] = None
    auto_scope_type: Optional[str] = None
    auto_scope_id: Optional[str] = None
    auto_date_mode: Optional[str] = None
    auto_outcomes: Optional[list[str]] = None
    default_formats: Optional[list[str]] = None


class EmailTestRequest(BaseModel):
    recipient_email: str = ""


class ReportFilterRequest(BaseModel):
    scope_type: str = "all"
    scope_id: str = ""
    date_mode: str = "all"
    date_from: str = ""
    date_to: str = ""
    outcomes: list[str] = Field(default_factory=lambda: ["all"])
    limit: int = Field(default=2000, ge=1, le=10000)


class ReportSendRequest(ReportFilterRequest):
    recipients: Any = None
    formats: list[str] = Field(default_factory=lambda: ["excel", "pdf"])
    subject: str = ""
    custom_note: str = ""


@router.get("/api/settings/email")
async def api_get_email_settings(_user: dict = Depends(get_current_user)):
    """Return non-secret SMTP & report automation settings."""
    return get_email_settings(include_secret=False)


@router.post("/api/settings/email")
async def api_save_email_settings(
    body: EmailSettingsUpdate,
    _user: dict = Depends(get_current_user),
):
    """Save SMTP sender credentials (encrypted App Password) and EOD preferences."""
    return save_email_settings(
        sender_email=body.sender_email,
        app_password=body.app_password,
        smtp_host=body.smtp_host,
        smtp_port=body.smtp_port,
        brand_name=body.brand_name,
        default_recipients=body.default_recipients,
        auto_eod_enabled=body.auto_eod_enabled,
        auto_send_time=body.auto_send_time,
        auto_scope_type=body.auto_scope_type,
        auto_scope_id=body.auto_scope_id,
        auto_date_mode=body.auto_date_mode,
        auto_outcomes=body.auto_outcomes,
        default_formats=body.default_formats,
    )


@router.post("/api/settings/email/test")
async def api_test_email_settings(
    body: EmailTestRequest,
    _user: dict = Depends(get_current_user),
):
    """Verify Gmail SMTP authentication and optionally send a verification email."""
    res = await test_smtp_connection(recipient_email=body.recipient_email)
    if not res.get("ok"):
        raise HTTPException(status_code=400, detail=res.get("error") or "SMTP test failed")
    return res


@router.post("/api/reports/preview")
async def api_preview_report(
    body: ReportFilterRequest,
    _user: dict = Depends(get_current_user),
):
    """Return filtered AICall KPIs, funnel summary, follow-up actions, hourly cadence, and call rows."""
    cfg = get_email_settings(include_secret=False)
    ds = build_report_dataset(
        scope_type=body.scope_type,
        scope_id=body.scope_id,
        date_mode=body.date_mode,
        date_from=body.date_from,
        date_to=body.date_to,
        outcomes=body.outcomes,
        brand_name=cfg.get("brand_name") or "AICall",
        limit=body.limit,
    )
    rows = ds.get("rows") or []
    return {
        "brand_name": ds["brand_name"],
        "title": ds["title"],
        "scope_type": ds["scope_type"],
        "scope_id": ds["scope_id"],
        "scope_label": ds["scope_label"],
        "date_label": ds["date_label"],
        "generated_at": ds["generated_at"],
        "window_str": ds["window_str"],
        "outcomes_filter": ds["outcomes_filter"],
        "kpis": ds["kpis"],
        "funnel_rows": ds["funnel_rows"],
        "followup_rows": ds["followup_rows"],
        "hourly_rows": ds["hourly_rows"],
        "highlights": ds["highlights"],
        "flags": ds["flags"],
        "total_rows": len(rows),
        "rows": rows[:150],
    }


@router.get("/api/reports/download")
async def api_download_report(request: Request):
    """Stream Excel (.xlsx), PDF (.pdf), CSV (.csv), or Word (.docx) AICall report."""
    _require_query_or_header_auth(request)
    qp = request.query_params
    fmt = (qp.get("format") or "excel").strip().lower()
    scope_type = (qp.get("scope_type") or "all").strip().lower()
    scope_id = (qp.get("scope_id") or "").strip()
    date_mode = (qp.get("date_mode") or "all").strip().lower()
    date_from = (qp.get("date_from") or "").strip()
    date_to = (qp.get("date_to") or "").strip()
    outcomes_raw = (qp.get("outcomes") or "all").strip()
    outcomes = [o.strip() for o in outcomes_raw.split(",") if o.strip()] or ["all"]

    cfg = get_email_settings(include_secret=False)
    brand = cfg.get("brand_name") or "AICall"
    ds = build_report_dataset(
        scope_type=scope_type,
        scope_id=scope_id,
        date_mode=date_mode,
        date_from=date_from,
        date_to=date_to,
        outcomes=outcomes,
        brand_name=brand,
    )
    try:
        ext, blob, mime = generate_format_bytes(ds, fmt)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))

    slug_scope = re.sub(r"[^A-Za-z0-9_-]+", "_", (ds.get("scope_label") or "All")).strip("_")[:48] or "All"
    date_slug = datetime.now(_IST).strftime("%Y-%m-%d")
    filename = f"{brand}_{slug_scope}_{date_slug}.{ext}"
    return Response(
        content=blob,
        media_type=mime,
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "Cache-Control": "no-store",
        },
    )


@router.post("/api/reports/send")
async def api_send_report(
    body: ReportSendRequest,
    _user: dict = Depends(get_current_user),
):
    """Generate selected AICall reports and send them via Gmail SMTP to specified recipients."""
    rcpts = parse_recipients(body.recipients)
    if not rcpts:
        cfg = get_email_settings(include_secret=False)
        rcpts = parse_recipients(cfg.get("default_recipients"))
    if not rcpts:
        raise HTTPException(status_code=400, detail="Enter at least one valid recipient email address.")

    if not body.formats:
        raise HTTPException(status_code=400, detail="Select at least one report format (Excel, PDF, CSV, Word).")

    res = await send_report_email(
        recipients=rcpts,
        scope_type=body.scope_type,
        scope_id=body.scope_id,
        date_mode=body.date_mode,
        date_from=body.date_from,
        date_to=body.date_to,
        outcomes=body.outcomes or ["all"],
        formats=body.formats,
        subject_override=body.subject,
        custom_note=body.custom_note,
    )
    if not res.get("sent"):
        raise HTTPException(status_code=502, detail=res.get("error") or "Failed to send email report.")
    return res
