"""Gmail SMTP email automation & AICall multi-format report delivery."""

from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from email.mime.application import MIMEApplication
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
import os
import re
import smtplib
from typing import Any, Optional

from loguru import logger

from core.encryption import decrypt_secret, encrypt_secret, mask_secret
from core.storage import get_app_setting, set_app_setting
from services.excel_report import build_report_dataset, generate_excel_report
from services.report_generators import (
    build_email_html,
    generate_csv_report,
    generate_pdf_report,
    generate_word_report,
    render_hourly_chart_png,
)

_IST = timezone(timedelta(hours=5, minutes=30))
_EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")

_FORMAT_META = {
    "excel": ("xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"),
    "pdf": ("pdf", "application/pdf"),
    "csv": ("csv", "text/csv; charset=utf-8"),
    "word": ("docx", "application/vnd.openxmlformats-officedocument.wordprocessingml.document"),
}


def parse_recipients(raw: str | list[str] | None) -> list[str]:
    """Parse and validate comma/semicolon-separated recipient email addresses."""
    if not raw:
        return []
    parts: list[str] = []
    if isinstance(raw, (list, tuple, set)):
        for item in raw:
            parts.extend(re.split(r"[,;\s]+", str(item or "").strip()))
    else:
        parts = re.split(r"[,;\s]+", str(raw or "").strip())
    out: list[str] = []
    seen: set[str] = set()
    for p in parts:
        addr = p.strip()
        if addr and _EMAIL_RE.match(addr) and addr.lower() not in seen:
            seen.add(addr.lower())
            out.append(addr)
    return out


def _safe_slug(text: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", (text or "").strip()).strip("_")
    return cleaned[:48] or "All"


def get_email_settings(*, include_secret: bool = False) -> dict[str, Any]:
    """Read SMTP & AICall email automation configuration from DB with env fallback."""
    sender = (
        get_app_setting("email_sender", "")
        or os.getenv("EMAIL_SENDER", "")
        or os.getenv("SMTP_USER", "")
    ).strip()

    raw_pw = get_app_setting("email_app_password", "")
    if raw_pw:
        app_password = decrypt_secret(raw_pw)
    else:
        app_password = (
            os.getenv("EMAIL_APP_PASSWORD", "")
            or os.getenv("SMTP_PASSWORD", "")
            or os.getenv("SMTP_PASS", "")
        ).strip()

    smtp_host = (
        get_app_setting("email_smtp_host", "")
        or os.getenv("SMTP_HOST", "")
        or "smtp.gmail.com"
    ).strip()
    port_raw = (
        get_app_setting("email_smtp_port", "")
        or os.getenv("SMTP_PORT", "")
        or "465"
    ).strip()
    try:
        smtp_port = int(port_raw)
    except ValueError:
        smtp_port = 465

    brand_name = (
        get_app_setting("email_brand_name", "")
        or os.getenv("EMAIL_BRAND_NAME", "")
        or "AICall"
    ).strip() or "AICall"
    default_recipients = get_app_setting("email_default_recipients", "").strip()
    auto_eod = get_app_setting("email_auto_eod_enabled", "false").strip().lower() in ("1", "true", "yes")
    auto_send_time = get_app_setting("email_auto_send_time", "19:30").strip() or "19:30"
    if not re.match(r"^\d{2}:\d{2}$", auto_send_time):
        auto_send_time = "19:30"
    default_formats_raw = get_app_setting("email_default_formats", "excel,pdf").strip()
    default_formats = [f.strip().lower() for f in default_formats_raw.split(",") if f.strip().lower() in _FORMAT_META]
    if not default_formats:
        default_formats = ["excel", "pdf"]

    auto_scope_type = get_app_setting("email_auto_scope_type", "all").strip() or "all"
    auto_scope_id = get_app_setting("email_auto_scope_id", "").strip()
    auto_date_mode = get_app_setting("email_auto_date_mode", "today").strip() or "today"
    auto_outcomes_raw = get_app_setting("email_auto_outcomes", "all").strip()
    auto_outcomes = [o.strip().lower() for o in auto_outcomes_raw.split(",") if o.strip()] or ["all"]

    res: dict[str, Any] = {
        "configured": bool(sender and app_password),
        "sender_email": sender,
        "has_app_password": bool(app_password),
        "app_password_masked": mask_secret(app_password, prefix_len=2, suffix_len=2) if app_password else "",
        "smtp_host": smtp_host,
        "smtp_port": smtp_port,
        "brand_name": brand_name,
        "default_recipients": default_recipients,
        "auto_eod_enabled": auto_eod,
        "auto_send_time": auto_send_time,
        "auto_scope_type": auto_scope_type,
        "auto_scope_id": auto_scope_id,
        "auto_date_mode": auto_date_mode,
        "auto_outcomes": auto_outcomes,
        "last_auto_sent_date": get_app_setting("email_last_auto_sent_date", "").strip(),
        "default_formats": default_formats,
    }
    if include_secret:
        res["app_password"] = app_password
    return res


def save_email_settings(
    *,
    sender_email: Optional[str] = None,
    app_password: Optional[str] = None,
    smtp_host: Optional[str] = None,
    smtp_port: Optional[int] = None,
    brand_name: Optional[str] = None,
    default_recipients: Optional[str] = None,
    auto_eod_enabled: Optional[bool] = None,
    auto_send_time: Optional[str] = None,
    auto_scope_type: Optional[str] = None,
    auto_scope_id: Optional[str] = None,
    auto_date_mode: Optional[str] = None,
    auto_outcomes: Optional[list[str]] = None,
    default_formats: Optional[list[str]] = None,
) -> dict[str, Any]:
    """Persist SMTP & report automation settings to DB (encrypting the Gmail App Password)."""
    if sender_email is not None:
        set_app_setting("email_sender", sender_email.strip())
    if app_password is not None:
        pw_clean = app_password.strip()
        if pw_clean and "*" not in pw_clean:
            set_app_setting("email_app_password", encrypt_secret(pw_clean, force=True))
    if smtp_host is not None and smtp_host.strip():
        set_app_setting("email_smtp_host", smtp_host.strip())
    if smtp_port is not None:
        set_app_setting("email_smtp_port", str(int(smtp_port)))
    if brand_name is not None:
        bn = brand_name.strip() or "AICall"
        set_app_setting("email_brand_name", bn)
    if default_recipients is not None:
        set_app_setting("email_default_recipients", default_recipients.strip())
    if auto_eod_enabled is not None:
        set_app_setting("email_auto_eod_enabled", "true" if auto_eod_enabled else "false")
    if auto_send_time is not None:
        t_clean = auto_send_time.strip()
        if re.match(r"^\d{2}:\d{2}$", t_clean):
            hh, mm = int(t_clean[:2]), int(t_clean[3:5])
            if 0 <= hh <= 23 and 0 <= mm <= 59:
                set_app_setting("email_auto_send_time", f"{hh:02d}:{mm:02d}")
    if default_formats is not None:
        valid = [f.strip().lower() for f in default_formats if f and f.strip().lower() in _FORMAT_META]
        set_app_setting("email_default_formats", ",".join(valid or ["excel", "pdf"]))
    if auto_scope_type is not None:
        set_app_setting("email_auto_scope_type", (auto_scope_type or "all").strip().lower())
    if auto_scope_id is not None:
        set_app_setting("email_auto_scope_id", (auto_scope_id or "").strip())
    if auto_date_mode is not None:
        set_app_setting("email_auto_date_mode", (auto_date_mode or "today").strip().lower())
    if auto_outcomes is not None:
        valid_o = [o.strip().lower() for o in auto_outcomes if o and o.strip()]
        set_app_setting("email_auto_outcomes", ",".join(valid_o or ["all"]))
    return get_email_settings(include_secret=False)


def _send_smtp_sync(
    *,
    sender_email: str,
    app_password: str,
    smtp_host: str,
    smtp_port: int,
    brand_name: str,
    recipients: list[str],
    subject: str,
    html_body: str,
    text_body: str = "",
    inline_images: Optional[list[tuple[str, bytes]]] = None,
    attachments: Optional[list[tuple[str, bytes, str]]] = None,
) -> dict[str, Any]:
    """Blocking SMTP send helper invoked via asyncio.to_thread."""
    if not sender_email or not app_password:
        return {"sent": False, "error": "Email sender or Gmail App Password is not configured."}
    if not recipients:
        return {"sent": False, "error": "At least one valid recipient email address is required."}

    # Strip spaces from Google 16-char App Passwords ("xxxx xxxx ...") cleanly
    clean_pw = re.sub(r"\s+", "", app_password)

    root = MIMEMultipart("mixed")
    root["Subject"] = subject
    root["From"] = f"{brand_name} Reports <{sender_email}>"
    root["To"] = ", ".join(recipients)

    related = MIMEMultipart("related")
    alt = MIMEMultipart("alternative")
    if not text_body:
        text_body = f"{brand_name} Call Operations Report. Please view in an HTML-capable email client."
    alt.attach(MIMEText(text_body, "plain", "utf-8"))
    alt.attach(MIMEText(html_body, "html", "utf-8"))
    related.attach(alt)

    for cid_name, img_bytes in (inline_images or []):
        if img_bytes:
            img_part = MIMEImage(img_bytes, _subtype="png")
            img_part.add_header("Content-ID", f"<{cid_name}>")
            img_part.add_header("Content-Disposition", "inline", filename=f"{cid_name}.png")
            related.attach(img_part)

    root.attach(related)

    for filename, data_bytes, mime_type in (attachments or []):
        maintype, subtype = (mime_type.split(";")[0].split("/", 1) if "/" in mime_type else ("application", "octet-stream"))
        part = MIMEApplication(data_bytes, _subtype=subtype)
        part.add_header("Content-Disposition", "attachment", filename=filename)
        root.attach(part)

    if int(smtp_port) == 465:
        with smtplib.SMTP_SSL(smtp_host, int(smtp_port), timeout=25) as srv:
            srv.login(sender_email, clean_pw)
            srv.sendmail(sender_email, recipients, root.as_string())
    else:
        with smtplib.SMTP(smtp_host, int(smtp_port), timeout=25) as srv:
            srv.ehlo()
            srv.starttls()
            srv.ehlo()
            srv.login(sender_email, clean_pw)
            srv.sendmail(sender_email, recipients, root.as_string())

    return {"sent": True, "recipients": recipients, "subject": subject}


def generate_format_bytes(dataset: dict, fmt: str) -> tuple[str, bytes, str]:
    """Generate (extension, bytes, mime_type) for excel | pdf | csv | word."""
    f = (fmt or "").strip().lower()
    if f == "excel":
        return ("xlsx", generate_excel_report(dataset), _FORMAT_META["excel"][1])
    if f == "pdf":
        return ("pdf", generate_pdf_report(dataset), _FORMAT_META["pdf"][1])
    if f == "csv":
        return ("csv", generate_csv_report(dataset), _FORMAT_META["csv"][1])
    if f == "word":
        return ("docx", generate_word_report(dataset), _FORMAT_META["word"][1])
    raise ValueError(f"Unsupported report format: {fmt}")


async def test_smtp_connection(recipient_email: str = "") -> dict[str, Any]:
    """Verify Gmail SMTP authentication and optionally send a AICall test email."""
    cfg = get_email_settings(include_secret=True)
    if not cfg["configured"]:
        return {"ok": False, "error": "Configure sender Gmail and App Password first."}

    rcpts = parse_recipients(recipient_email or cfg["sender_email"])
    brand = cfg["brand_name"] or "AICall"
    now_str = datetime.now(_IST).strftime("%d-%b-%Y %I:%M %p IST")

    def _run() -> dict[str, Any]:
        clean_pw = re.sub(r"\s+", "", cfg["app_password"])
        if recipient_email.strip():
            html_body = (
                f"<div style='font-family:Segoe UI,Arial,sans-serif;padding:20px;border:1px solid #CBD5E1;border-radius:8px;max-width:520px;'>"
                f"<div style='color:#1E3A5F;font-size:18px;font-weight:700;'>{brand} Email Automation — SMTP Verified</div>"
                f"<p style='color:#334155;font-size:13px;'>This confirms <strong>{cfg['sender_email']}</strong> can deliver {brand} Call &amp; Campaign reports.</p>"
                f"<p style='color:#64748B;font-size:11.5px;'>Verified at {now_str}</p></div>"
            )
            return _send_smtp_sync(
                sender_email=cfg["sender_email"],
                app_password=clean_pw,
                smtp_host=cfg["smtp_host"],
                smtp_port=cfg["smtp_port"],
                brand_name=brand,
                recipients=rcpts,
                subject=f"{brand} Email Automation Test — Connected",
                html_body=html_body,
                text_body=f"{brand} SMTP test succeeded at {now_str}.",
            )
        if int(cfg["smtp_port"]) == 465:
            with smtplib.SMTP_SSL(cfg["smtp_host"], int(cfg["smtp_port"]), timeout=20) as srv:
                srv.login(cfg["sender_email"], clean_pw)
        else:
            with smtplib.SMTP(cfg["smtp_host"], int(cfg["smtp_port"]), timeout=20) as srv:
                srv.ehlo()
                srv.starttls()
                srv.ehlo()
                srv.login(cfg["sender_email"], clean_pw)
        return {"sent": False, "verified_login": True}

    try:
        res = await asyncio.to_thread(_run)
        return {"ok": True, **res}
    except Exception as exc:
        logger.warning("SMTP test failed: {}", exc)
        return {"ok": False, "error": str(exc)}


async def send_report_email(
    *,
    recipients: str | list[str] | None = None,
    scope_type: str = "all",
    scope_id: str = "",
    date_mode: str = "today",
    date_from: str = "",
    date_to: str = "",
    outcomes: Optional[list[str]] = None,
    formats: Optional[list[str]] = None,
    subject_override: str = "",
    custom_note: str = "",
    is_eod_auto: bool = False,
) -> dict[str, Any]:
    """Build dynamic AICall report(s) and email them via configured Gmail SMTP."""
    cfg = get_email_settings(include_secret=True)
    if not cfg["configured"]:
        return {"sent": False, "error": "SMTP sender credentials are not configured."}

    # When called with no explicit recipients from worker EOD hook, respect auto_eod toggle
    if recipients is None:
        if not cfg["auto_eod_enabled"]:
            return {"sent": False, "skipped": "Auto EOD email is disabled in Email & Reports settings."}
        recipients = cfg["default_recipients"]
        is_eod_auto = True

    rcpt_list = parse_recipients(recipients)
    if not rcpt_list:
        return {"sent": False, "skipped": "No valid recipient email configured.", "error": "No valid recipient email address provided."}

    brand = cfg["brand_name"] or "AICall"
    selected_formats = [f.strip().lower() for f in (formats or cfg["default_formats"] or ["excel", "pdf"]) if f and f.strip().lower() in _FORMAT_META]

    def _build_and_send() -> dict[str, Any]:
        dataset = build_report_dataset(
            scope_type=scope_type,
            scope_id=scope_id,
            date_mode=date_mode,
            date_from=date_from,
            date_to=date_to,
            outcomes=outcomes or ["all"],
            brand_name=brand,
        )

        # Render inline chart for HTML email body
        inline_imgs: list[tuple[str, bytes]] = []
        try:
            chart_png = render_hourly_chart_png(dataset)
            inline_imgs.append(("hourly_chart", chart_png))
        except Exception as e:
            logger.warning("Inline chart generation skipped: {}", e)

        html_body = build_email_html(dataset, inline_cid=bool(inline_imgs))
        if custom_note.strip():
            safe_note = custom_note.strip().replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            note_banner = (
                f"<div style='max-width:680px;margin:0 auto 12px auto;background:#EFF6FF;"
                f"border:1px solid #BFDBFE;border-radius:8px;padding:12px 16px;font-size:13px;color:#1E3A5F;'>"
                f"<strong>Note:</strong> {safe_note}</div>"
            )
            html_body = html_body.replace("<table role=\"presentation\" width=\"100%\"", note_banner + "<table role=\"presentation\" width=\"100%\"", 1)

        slug_scope = _safe_slug(dataset.get("scope_label") or scope_type)
        slug_date = datetime.now(_IST).strftime("%Y-%m-%d")
        attachments: list[tuple[str, bytes, str]] = []
        attached_names: list[str] = []

        for fmt in selected_formats:
            try:
                ext, raw_bytes, mime = generate_format_bytes(dataset, fmt)
                fname = f"{brand}_{slug_scope}_{slug_date}.{ext}"
                attachments.append((fname, raw_bytes, mime))
                attached_names.append(fname)
            except Exception as e:
                logger.exception("Failed generating {} report attachment: {}", fmt, e)

        kpis = dataset["kpis"]
        default_subj = (
            f"{brand} Call Report: {dataset['scope_label']} ({dataset['date_label']}) "
            f"— {kpis['total']} Calls, {kpis['interested']} Interested"
        )
        if is_eod_auto:
            default_subj = f"[EOD] {default_subj}"
        subject = subject_override.strip() or default_subj

        res = _send_smtp_sync(
            sender_email=cfg["sender_email"],
            app_password=cfg["app_password"],
            smtp_host=cfg["smtp_host"],
            smtp_port=cfg["smtp_port"],
            brand_name=brand,
            recipients=rcpt_list,
            subject=subject,
            html_body=html_body,
            inline_images=inline_imgs,
            attachments=attachments,
        )
        res["attachments"] = attached_names
        res["kpis"] = kpis
        res["row_count"] = len(dataset.get("rows") or [])
        return res

    try:
        return await asyncio.to_thread(_build_and_send)
    except Exception as exc:
        logger.exception("Failed to send report email: {}", exc)
        return {"sent": False, "error": str(exc)}


async def send_email_project_details(to_email: str, summary: str = "", lead_name: str = "") -> dict[str, Any]:
    """Send post-call follow-up email to a lead via configured Gmail SMTP."""
    cfg = get_email_settings(include_secret=True)
    if not cfg["configured"]:
        return {"sent": False, "error": "SMTP not configured"}
    rcpts = parse_recipients(to_email)
    if not rcpts:
        return {"sent": False, "error": "Invalid recipient email"}
    brand = cfg["brand_name"] or "AICall"
    greeting = f"Hi {lead_name.strip()}," if lead_name.strip() else "Hello,"
    safe_summary = (summary or "Thank you for speaking with us today.").replace("<", "&lt;").replace(">", "&gt;")
    html_body = (
        f"<div style='font-family:Segoe UI,Arial,sans-serif;max-width:600px;padding:20px;border:1px solid #CBD5E1;border-radius:8px;'>"
        f"<h2 style='color:#1E3A5F;margin-top:0;'>{brand} — Follow-Up Details</h2>"
        f"<p>{greeting}</p><p>{safe_summary}</p>"
        f"<p style='color:#64748B;font-size:12px;'>Sent by {brand}</p></div>"
    )
    try:
        return await asyncio.to_thread(
            _send_smtp_sync,
            sender_email=cfg["sender_email"],
            app_password=cfg["app_password"],
            smtp_host=cfg["smtp_host"],
            smtp_port=cfg["smtp_port"],
            brand_name=brand,
            recipients=rcpts,
            subject=f"{brand} — Follow-Up Details",
            html_body=html_body,
            text_body=f"{greeting}\n\n{summary}",
        )
    except Exception as exc:
        logger.warning("send_email_project_details failed: {}", exc)
        return {"sent": False, "error": str(exc)}


async def send_bulk_project_email(to_email: str, summary: str = "", lead_name: str = "") -> dict[str, Any]:
    """Send campaign follow-up email to a lead."""
    return await send_email_project_details(to_email, summary=summary, lead_name=lead_name)


async def maybe_run_scheduled_email_report() -> Optional[dict[str, Any]]:
    """Scheduler tick helper: send daily report once per IST day when clock hits auto_send_time."""
    cfg = get_email_settings(include_secret=False)
    if not cfg["configured"] or not cfg["auto_eod_enabled"]:
        return None
    if not parse_recipients(cfg["default_recipients"]):
        return None

    now_ist = datetime.now(_IST)
    today_str = now_ist.strftime("%Y-%m-%d")
    if cfg.get("last_auto_sent_date") == today_str:
        return None

    try:
        sh, sm = [int(x) for x in (cfg.get("auto_send_time") or "19:30").split(":")]
    except Exception:
        sh, sm = 19, 30

    sched_mins = sh * 60 + sm
    now_mins = now_ist.hour * 60 + now_ist.minute
    if not (sched_mins <= now_mins < sched_mins + 15):
        return None

    res = await send_report_email(
        recipients=cfg["default_recipients"],
        scope_type=cfg.get("auto_scope_type") or "all",
        scope_id=cfg.get("auto_scope_id") or "",
        date_mode=cfg.get("auto_date_mode") or "today",
        outcomes=cfg.get("auto_outcomes") or ["all"],
        formats=cfg.get("default_formats") or ["excel", "pdf"],
        is_eod_auto=True,
    )
    if res.get("sent"):
        set_app_setting("email_last_auto_sent_date", today_str)
        logger.info("Scheduled daily AICall report sent at {} IST -> {}", cfg.get("auto_send_time"), res.get("recipients"))
    return res
