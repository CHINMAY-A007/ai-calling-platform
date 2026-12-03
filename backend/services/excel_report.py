"""Unified Call History dataset builder and AICall 2-sheet Excel report generator."""

from __future__ import annotations

import io
import json
import re
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

from loguru import logger

try:
    from zoneinfo import ZoneInfo

    _IST = ZoneInfo("Asia/Kolkata")
except Exception:
    _IST = timezone(timedelta(hours=5, minutes=30))


_TRANSCRIPT_CUST_RE = re.compile(r"(?:^|\n)\s*(?:Customer|Caller|User)\s*:", re.IGNORECASE)
_NO_TRANSCRIPT_MSG = "No transcript available — call not connected / no customer speech."


def _parse_json(raw: Any) -> dict:
    if not raw:
        return {}
    if isinstance(raw, dict):
        return dict(raw)
    try:
        val = json.loads(raw)
        return val if isinstance(val, dict) else {}
    except Exception:
        return {}


def _to_ist_dt(raw: Any) -> Optional[datetime]:
    """Parse float epoch or ISO/SQL timestamp string cleanly into Asia/Kolkata."""
    if raw is None or raw == "":
        return None
    if isinstance(raw, (int, float)):
        ts = float(raw)
        if ts <= 0:
            return None
        if ts > 1e12:
            ts = ts / 1000.0
        return datetime.fromtimestamp(ts, tz=timezone.utc).astimezone(_IST)
    s = str(raw).strip()
    if not s:
        return None
    if re.fullmatch(r"\d+(?:\.\d+)?", s):
        return _to_ist_dt(float(s))
    try:
        # Standard SQLite/Postgres UTC timestamp without offset
        dt = datetime.fromisoformat(s.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(_IST)
    except Exception:
        pass
    for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d"):
        try:
            dt = datetime.strptime(s[:19], fmt).replace(tzinfo=timezone.utc)
            return dt.astimezone(_IST)
        except Exception:
            continue
    return None


def _fmt_hour_range(hour: int) -> str:
    h0 = hour % 24
    h1 = (hour + 1) % 24

    def _lbl(h: int) -> str:
        suf = "AM" if h < 12 else "PM"
        hr12 = h % 12
        if hr12 == 0:
            hr12 = 12
        return f"{hr12}:00 {suf}"

    return f"{_lbl(h0)}–{_lbl(h1)}"


def _normalize_date_bounds(
    date_mode: str = "all",
    date_from: str = "",
    date_to: str = "",
) -> tuple[Optional[datetime], Optional[datetime], str]:
    now_ist = datetime.now(_IST)
    today = now_ist.date()
    mode = (date_mode or "all").strip().lower()

    if mode == "today":
        d0 = d1 = today
        label = today.strftime("%d-%b-%Y")
    elif mode == "yesterday":
        d0 = d1 = today - timedelta(days=1)
        label = d0.strftime("%d-%b-%Y")
    elif mode in ("last_7d", "7d"):
        d0 = today - timedelta(days=6)
        d1 = today
        label = f"{d0.strftime('%d-%b-%Y')} to {d1.strftime('%d-%b-%Y')}"
    elif mode in ("single", "single_date", "particular") and date_from:
        try:
            d0 = d1 = datetime.strptime(date_from.strip()[:10], "%Y-%m-%d").date()
            label = d0.strftime("%d-%b-%Y")
        except Exception:
            return None, None, "All Dates"
    elif mode == "range" or (date_from or date_to):
        try:
            d0 = datetime.strptime(date_from.strip()[:10], "%Y-%m-%d").date() if date_from else None
        except Exception:
            d0 = None
        try:
            d1 = datetime.strptime(date_to.strip()[:10], "%Y-%m-%d").date() if date_to else None
        except Exception:
            d1 = None
        if d0 and d1:
            if d0 > d1:
                d0, d1 = d1, d0
            label = d0.strftime("%d-%b-%Y") if d0 == d1 else f"{d0.strftime('%d-%b-%Y')} to {d1.strftime('%d-%b-%Y')}"
        elif d0:
            label = f"From {d0.strftime('%d-%b-%Y')}"
        elif d1:
            label = f"Until {d1.strftime('%d-%b-%Y')}"
        else:
            return None, None, "All Dates"
    else:
        return None, None, "All Dates"

    start_dt = datetime(d0.year, d0.month, d0.day, 0, 0, 0, tzinfo=_IST) if d0 else None
    end_dt = datetime(d1.year, d1.month, d1.day, 23, 59, 59, tzinfo=_IST) if d1 else None
    return start_dt, end_dt, label


def _classify_call(
    raw_status: str,
    raw_disp: str,
    transcript: str,
    duration_sec: Optional[float],
    callback_window: str = "",
) -> dict:
    st_l = (raw_status or "").strip().lower()
    disp_l = (raw_disp or "").strip().lower()
    tr = (transcript or "").strip()
    dur = float(duration_sec or 0.0)

    has_customer_speech = bool(_TRANSCRIPT_CUST_RE.search(tr)) or (
        disp_l in ("interested", "not interested", "not_interested", "callback", "call back", "insurance done", "converted", "renewed outside", "booked", "confirmed")
    )

    is_voicemail = ("voice mail" in disp_l or "voicemail" in disp_l or st_l == "voicemail")
    if is_voicemail:
        has_customer_speech = False

    is_connected = (
        dur > 0
        or bool(tr and tr != _NO_TRANSCRIPT_MSG)
        or st_l in ("completed", "answered", "interested", "not_interested", "callback_scheduled", "site_visit", "connected")
        or bool(disp_l and disp_l not in ("failed", "busy", "no answer", "no_answer", "pending", "dialing"))
    )
    if st_l in ("failed", "busy", "no_answer", "no answer") and not tr and dur <= 0:
        is_connected = False

    conn_label = "Connected" if is_connected else "Failed"
    spoke_label = "Yes" if (is_connected and has_customer_speech) else "No"

    if not is_connected:
        eng_cat = "Failed"
        disp = "Failed"
        priority = "P3 - Retry Failed"
        next_action = "Retry failed / unanswered attempt at a different time"
        bucket = "failed"
    elif not has_customer_speech:
        eng_cat = "Connected - No Speech"
        if is_voicemail or "voicemail" in tr.lower() or "voice mail" in tr.lower():
            disp = "Voice Mail"
            next_action = "Retry and leave a brief callback message"
            bucket = "voice_mail"
        else:
            disp = "No Response"
            next_action = "Retry connected no-speech lead with improved opening"
            bucket = "no_response"
        priority = "P2 - Retry Connected"
    else:
        eng_cat = "Customer Engaged"
        if "not interested" in disp_l or st_l == "not_interested" or "not_interested" in disp_l:
            disp = "Not Interested"
            priority = "Closed - No Follow-up"
            next_action = "No further follow-up"
            bucket = "not_interested"
        elif any(k in disp_l for k in ("insurance done", "renewed outside", "converted", "booked", "completed_sale", "site_visit")) or st_l == "site_visit":
            disp = raw_disp.strip() or "Converted"
            priority = "Closed - No Follow-up"
            next_action = "No further follow-up; action completed"
            bucket = "converted"
        elif "callback" in disp_l or "call back" in disp_l or st_l == "callback_scheduled":
            disp = "Call Back"
            priority = "P1 - Callback"
            next_action = "Call customer at requested callback window"
            bucket = "callback"
        elif "interested" in disp_l or st_l == "interested":
            disp = "Interested"
            priority = "P1 - Immediate"
            next_action = "Follow up immediately with quote / advisor call"
            bucket = "interested"
        else:
            disp = (raw_disp or raw_status or "Completed").replace("_", " ").title()
            priority = "Closed - No Follow-up"
            next_action = "Review call summary; close or assign if needed"
            bucket = "connected"

    tags = {"all"}
    tags.add(bucket)
    if is_connected:
        tags.add("connected")
    if has_customer_speech and is_connected:
        tags.add("engaged")
    if bucket == "interested" or bucket == "callback":
        tags.add("hot")

    return {
        "connection_status": conn_label,
        "customer_spoke": spoke_label,
        "engagement_category": eng_cat,
        "disposition": disp,
        "follow_up_priority": priority,
        "next_action": next_action,
        "callback_window": callback_window or ("Not required" if priority.startswith("Closed") else "Not scheduled"),
        "bucket": bucket,
        "tags": tags,
        "is_connected": is_connected,
        "is_engaged": is_connected and has_customer_speech,
    }


def _load_transcript_file(log_id: str) -> str:
    if not log_id:
        return ""
    try:
        from config import settings
        from pathlib import Path

        cand_dirs = [
            Path(settings.call_recording_dir),
            Path(settings.campaign_recording_dir),
            Path(settings.call_recording_dir).parent / "transcripts",
        ]
        for base in cand_dirs:
            if not base.exists():
                continue
            for fn in (f"{log_id}.txt", f"{log_id}.jsonl"):
                p = base / fn
                if p.is_file():
                    return p.read_text(encoding="utf-8", errors="ignore").strip()
    except Exception:
        pass
    return ""


def build_report_dataset(
    *,
    scope_type: str = "all",
    scope_id: str = "",
    date_mode: str = "all",
    date_from: str = "",
    date_to: str = "",
    outcomes: Optional[list[str]] = None,
    brand_name: str = "AICall",
    limit: int = 5000,
) -> dict:
    """Query Call History & Campaigns from Postgres and build normalized summary + call rows."""
    from core.storage import _get_conn
    from core.tenancy import ensure_tenant_context, current_tenant_id

    if not current_tenant_id():
        ensure_tenant_context()

    conn = _get_conn()
    s_type = (scope_type or "all").strip().lower()
    s_id = (scope_id or "").strip()
    want_outcomes = {str(o).strip().lower() for o in (outcomes or ["all"]) if str(o).strip()}
    if not want_outcomes:
        want_outcomes = {"all"}

    start_dt, end_dt, date_label = _normalize_date_bounds(date_mode, date_from, date_to)

    # Load campaigns for display names
    campaigns_map: dict[str, str] = {}
    try:
        for cr in conn.execute("SELECT id, name FROM campaigns").fetchall():
            campaigns_map[str(cr["id"])] = str(cr["name"] or cr["id"])
    except Exception:
        pass

    if s_type == "campaign" and s_id:
        report_title = f"{campaigns_map.get(s_id, s_id)} — Call Summary"
        scope_label = campaigns_map.get(s_id, s_id)
    elif s_type == "role" and s_id:
        report_title = f"{s_id.replace('_', ' ').title()} Campaign — Call Summary"
        scope_label = s_id
    else:
        report_title = f"{brand_name} Call History — Executive Summary"
        scope_label = "All Calls & Campaigns"

    raw_records: list[dict] = []

    # 1. Campaign & Dialed Leads
    lead_sql = """
        SELECT l.* FROM leads l
        WHERE ((l.start_time IS NOT NULL AND l.start_time > 0)
           OR COALESCE(l._log_id, '') != ''
           OR COALESCE(l._call_id, '') != ''
           OR LOWER(COALESCE(l.status, 'pending')) NOT IN ('pending', 'queued', ''))
    """
    lead_params: list[Any] = []
    if s_type == "campaign" and s_id:
        lead_sql += " AND l.campaign_id = %s"
        lead_params.append(s_id)
    elif s_type == "role" and s_id:
        lead_sql += " AND l.role = %s"
        lead_params.append(s_id)
    lead_sql += f" ORDER BY COALESCE(l.start_time, 0) DESC, l.id DESC LIMIT {int(limit)}"

    for row in conn.execute(lead_sql, tuple(lead_params)).fetchall():
        an = _parse_json(row.get("analysis"))
        dt = _to_ist_dt(row.get("start_time") or row.get("last_called_at") or row.get("updated_at") or row.get("created_at"))
        camp_id = str(row.get("campaign_id") or "").strip()
        camp_name = campaigns_map.get(camp_id) or (row.get("role") or "Campaign").replace("_", " ").title()
        tr_text = (an.get("transcript") or an.get("summary") or _load_transcript_file(str(row.get("_log_id") or ""))).strip()
        cb_win = str(an.get("requested_callback_datetime_iso") or an.get("callback_time") or "").strip()
        raw_records.append({
            "source": "campaign",
            "id": f"L-{row['id']}",
            "name": str(row.get("name") or "Unknown").strip(),
            "phone": str(row.get("phone") or "").strip(),
            "dt": dt,
            "campaign": camp_name,
            "raw_status": str(row.get("status") or ""),
            "raw_disp": str(an.get("disposition") or ""),
            "duration_sec": an.get("duration_sec"),
            "emotion": str(an.get("emotion") or "Neutral").strip() or "Neutral",
            "transcript": tr_text or _NO_TRANSCRIPT_MSG,
            "summary": str(an.get("summary") or "").strip(),
            "callback_window": cb_win,
            "recording_url": str(row.get("recording_url") or "").strip(),
            "direction": "Outbound",
        })

    # 2. Manual Calls + Incoming Calls (excluded only when scoped strictly to one isolated campaign unless campaign_id matches)
    if s_type != "campaign":
        mc_sql = "SELECT * FROM manual_calls WHERE 1=1"
        mc_params: list[Any] = []
        if s_type == "role" and s_id:
            mc_sql += " AND role = %s"
            mc_params.append(s_id)
        mc_sql += f" ORDER BY id DESC LIMIT {int(limit)}"
        for row in conn.execute(mc_sql, tuple(mc_params)).fetchall():
            an = _parse_json(row.get("analysis_json"))
            dt = _to_ist_dt(row.get("started_at"))
            tr_text = (an.get("transcript") or row.get("summary") or "").strip()
            raw_records.append({
                "source": "manual",
                "id": f"M-{row['id']}",
                "name": str(row.get("lead_name") or "Manual Contact").strip(),
                "phone": str(row.get("phone") or "").strip(),
                "dt": dt,
                "campaign": f"Direct Call ({row.get('role') or 'sales_1'})",
                "raw_status": str(row.get("status") or ""),
                "raw_disp": str(an.get("disposition") or row.get("disposition") or ""),
                "duration_sec": row.get("duration_sec"),
                "emotion": str(an.get("emotion") or row.get("emotion_label") or "Neutral").strip() or "Neutral",
                "transcript": tr_text or _NO_TRANSCRIPT_MSG,
                "summary": str(row.get("summary") or an.get("summary") or "").strip(),
                "callback_window": str(an.get("requested_callback_datetime_iso") or "").strip(),
                "recording_url": str(row.get("recording_url") or "").strip(),
                "direction": "Outbound",
            })

        ic_sql = "SELECT * FROM incoming_calls WHERE 1=1"
        ic_params: list[Any] = []
        if s_type == "role" and s_id:
            ic_sql += " AND role = %s"
            ic_params.append(s_id)
        ic_sql += f" ORDER BY id DESC LIMIT {int(limit)}"
        for row in conn.execute(ic_sql, tuple(ic_params)).fetchall():
            an = _parse_json(row.get("analysis_json"))
            dt = _to_ist_dt(row.get("started_at"))
            tr_text = (an.get("transcript") or row.get("summary") or "").strip()
            raw_records.append({
                "source": "incoming",
                "id": f"I-{row['id']}",
                "name": str(row.get("caller_name") or "Inbound Caller").strip(),
                "phone": str(row.get("from_phone") or "").strip(),
                "dt": dt,
                "campaign": f"Inbound ({row.get('role') or 'sales_1'})",
                "raw_status": str(row.get("status") or ""),
                "raw_disp": str(an.get("disposition") or row.get("disposition") or ""),
                "duration_sec": row.get("duration_sec"),
                "emotion": str(an.get("emotion") or row.get("emotion_label") or "Neutral").strip() or "Neutral",
                "transcript": tr_text or _NO_TRANSCRIPT_MSG,
                "summary": str(row.get("summary") or an.get("summary") or "").strip(),
                "callback_window": str(an.get("requested_callback_datetime_iso") or "").strip(),
                "recording_url": str(row.get("recording_url") or "").strip(),
                "direction": "Inbound",
            })

    # Apply Date Filter + Classification + Outcome Filter
    filtered_rows: list[dict] = []
    for item in raw_records:
        dt = item["dt"]
        if start_dt or end_dt:
            if dt is None:
                continue
            if start_dt and dt < start_dt:
                continue
            if end_dt and dt > end_dt:
                continue

        cls = _classify_call(
            item["raw_status"],
            item["raw_disp"],
            item["transcript"],
            item["duration_sec"],
            item["callback_window"],
        )
        if "all" not in want_outcomes:
            if not (want_outcomes & cls["tags"]):
                continue

        dur_s = item["duration_sec"]
        try:
            dur_val = round(float(dur_s), 1) if dur_s is not None else None
        except Exception:
            dur_val = None

        filtered_rows.append({
            "orig_id": item["id"],
            "name": item["name"],
            "phone": item["phone"],
            "call_date": dt.strftime("%Y-%m-%d") if dt else "—",
            "call_time": dt.strftime("%I:%M %p").lstrip("0") if dt else "—",
            "call_hour": dt.hour if dt else None,
            "campaign": item["campaign"],
            "connection_status": cls["connection_status"],
            "customer_spoke": cls["customer_spoke"],
            "engagement_category": cls["engagement_category"],
            "disposition": cls["disposition"],
            "follow_up_priority": cls["follow_up_priority"],
            "next_action": cls["next_action"],
            "callback_window": cls["callback_window"],
            "emotion": item["emotion"],
            "transcript": item["transcript"] if (cls["is_connected"] and item["transcript"]) else _NO_TRANSCRIPT_MSG,
            "summary": item["summary"],
            "duration_sec": dur_val,
            "recording_url": item["recording_url"],
            "bucket": cls["bucket"],
            "is_connected": cls["is_connected"],
            "is_engaged": cls["is_engaged"],
            "sort_ts": dt.timestamp() if dt else 0.0,
        })

    filtered_rows.sort(key=lambda r: r["sort_ts"], reverse=True)
    for idx, r in enumerate(filtered_rows, start=1):
        r["record_id"] = idx

    total = len(filtered_rows)
    connected = sum(1 for r in filtered_rows if r["is_connected"])
    engaged = sum(1 for r in filtered_rows if r["is_engaged"])
    conn_no_speech = sum(1 for r in filtered_rows if r["engagement_category"] == "Connected - No Speech")
    no_response = sum(1 for r in filtered_rows if r["bucket"] == "no_response")
    voice_mail = sum(1 for r in filtered_rows if r["bucket"] == "voice_mail")
    interested = sum(1 for r in filtered_rows if r["bucket"] == "interested")
    not_interested = sum(1 for r in filtered_rows if r["bucket"] == "not_interested")
    callback = sum(1 for r in filtered_rows if r["bucket"] == "callback")
    converted = sum(1 for r in filtered_rows if r["bucket"] == "converted")
    other_connected = sum(1 for r in filtered_rows if r["bucket"] == "connected")
    failed = sum(1 for r in filtered_rows if r["bucket"] == "failed")
    connect_rate = round((connected / total) * 100.0, 1) if total else 0.0

    def _pct(c: int) -> float:
        return round((c / total), 4) if total else 0.0

    funnel_rows = [
        {"outcome": "Total Dialed", "count": total, "pct": _pct(total), "indent": 0},
        {"outcome": "Connected", "count": connected, "pct": _pct(connected), "indent": 0},
        {"outcome": "- Connected, No Speech", "count": conn_no_speech, "pct": _pct(conn_no_speech), "indent": 1},
        {"outcome": "- No Response", "count": no_response, "pct": _pct(no_response), "indent": 1},
        {"outcome": "- Voice Mail", "count": voice_mail, "pct": _pct(voice_mail), "indent": 1},
        {"outcome": "- Customer Engaged", "count": engaged, "pct": _pct(engaged), "indent": 1},
        {"outcome": "- Interested", "count": interested, "pct": _pct(interested), "indent": 1},
        {"outcome": "- Not Interested", "count": not_interested, "pct": _pct(not_interested), "indent": 1},
        {"outcome": "- Call Back", "count": callback, "pct": _pct(callback), "indent": 1},
        {"outcome": "- Converted / Completed", "count": converted + other_connected, "pct": _pct(converted + other_connected), "indent": 1},
        {"outcome": "Failed", "count": failed, "pct": _pct(failed), "indent": 0},
    ]

    p1_imm = interested
    p1_cb = callback
    p2_ret = conn_no_speech
    p3_fail = failed
    closed_cnt = not_interested + converted + other_connected

    followup_rows = [
        {"priority": "P1 - Immediate", "count": p1_imm, "action": "Call interested customers with quote / next steps"},
        {"priority": "P1 - Callback", "count": p1_cb, "action": "Call at the requested callback time"},
        {"priority": "P2 - Retry Connected", "count": p2_ret, "action": "Retry connected-no-speech & voicemail leads"},
        {"priority": "P3 - Retry Failed", "count": p3_fail, "action": "Retry attempts where customer did not pick up"},
        {"priority": "Closed", "count": closed_cnt, "action": "No further follow-up"},
    ]

    # Hourly breakdown covering active call hours
    hour_counts: dict[int, int] = {}
    for r in filtered_rows:
        if r["call_hour"] is not None:
            h = int(r["call_hour"])
            hour_counts[h] = hour_counts.get(h, 0) + 1
    if hour_counts:
        min_h = min(hour_counts.keys())
        max_h = max(hour_counts.keys())
        hourly_rows = [
            {"hour": h, "label": _fmt_hour_range(h), "calls": hour_counts.get(h, 0)}
            for h in range(min_h, max_h + 1)
        ]
    else:
        hourly_rows = [
            {"hour": h, "label": _fmt_hour_range(h), "calls": 0}
            for h in range(10, 19)
        ]

    # Highlighted high-priority leads for email & PDF table
    highlights = [
        {
            "time": r["call_time"],
            "date": r["call_date"],
            "outcome": r["disposition"],
            "customer": f"{r['name']} ({r['phone']})" if r["phone"] else r["name"],
            "notes": (r["summary"] or r["transcript"] or r["next_action"])[:180],
        }
        for r in filtered_rows
        if r["bucket"] in ("interested", "callback")
    ][:50]

    # Operational insight flags (strictly derived from real dataset counts)
    flags: list[str] = []
    if p1_imm:
        flags.append(f"{p1_imm} Interested lead(s) require immediate executive follow-up.")
    if p1_cb:
        flags.append(f"{p1_cb} Call Back request(s) queued at customer-specified times.")
    if conn_no_speech:
        flags.append(f"{conn_no_speech} Connected calls had no customer speech (recommended for retry).")
    if voice_mail:
        flags.append(f"{voice_mail} call(s) reached voicemail.")
    if not_interested:
        flags.append(f"{not_interested} lead(s) marked Not Interested and suppressed from retries.")

    window_times = [r["call_time"] for r in filtered_rows if r["call_time"] != "—"]
    window_str = f"{window_times[-1]} – {window_times[0]} IST" if len(window_times) >= 2 else (window_times[0] + " IST" if window_times else "—")

    return {
        "brand_name": brand_name or "AICall",
        "title": report_title,
        "scope_type": s_type,
        "scope_id": s_id,
        "scope_label": scope_label,
        "date_label": date_label,
        "generated_at": datetime.now(_IST).strftime("%d-%b-%Y %I:%M %p IST"),
        "window_str": window_str,
        "outcomes_filter": sorted(want_outcomes),
        "kpis": {
            "total": total,
            "connected": connected,
            "connect_rate": connect_rate,
            "engaged": engaged,
            "interested": interested,
            "callback": callback,
            "converted": converted + other_connected,
            "not_interested": not_interested,
            "no_response": no_response,
            "voice_mail": voice_mail,
            "failed": failed,
        },
        "funnel_rows": funnel_rows,
        "followup_rows": followup_rows,
        "hourly_rows": hourly_rows,
        "highlights": highlights,
        "flags": flags,
        "rows": filtered_rows,
    }


def generate_excel_report(dataset: dict) -> bytes:
    """Build a styled 2-sheet AICall Excel workbook matching the executive summary + data layout."""
    from openpyxl import Workbook
    from openpyxl.chart import BarChart, DoughnutChart, Reference
    from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
    from openpyxl.utils import get_column_letter

    wb = Workbook()

    # Palette
    NAVY = "1E3A5F"
    BLUE = "1D4ED8"
    GREEN = "15803D"
    AMBER = "B45309"
    SLATE = "475569"
    SOFT_BLUE = "EFF6FF"
    SOFT_GRAY = "F8FAFC"
    SOFT_GREEN = "ECFDF5"
    SOFT_RED = "FEF2F2"
    SOFT_AMBER = "FFFBEB"
    BORDER_CLR = "CBD5E1"

    thin = Side(border_style="thin", color=BORDER_CLR)
    cell_border = Border(left=thin, right=thin, top=thin, bottom=thin)

    # ── Sheet 1: Executive Summary ─────────────────────────────────────────
    ws = wb.active
    ws.title = "Executive Summary"
    ws.views.sheetView[0].showGridLines = True

    brand = dataset.get("brand_name") or "AICall"
    title = dataset.get("title") or f"{brand} — Call Summary"
    kpis = dataset.get("kpis") or {}

    # Top Title Banner
    ws.merge_cells("B2:K2")
    ws["B2"] = f"{brand.upper()}  |  {title}"
    ws["B2"].font = Font(name="Calibri", size=16, bold=True, color=NAVY)

    ws.merge_cells("B3:K3")
    ws["B3"] = (
        f"Report period: {dataset.get('date_label', 'All Dates')}   |   "
        f"Total records: {kpis.get('total', 0)}   |   "
        f"Connect rate: {kpis.get('connect_rate', 0.0):.1f}%   |   "
        f"Generated: {dataset.get('generated_at', '')}"
    )
    ws["B3"].font = Font(name="Calibri", size=10, italic=True, color=SLATE)

    # KPI Strip (Row 5 header, Row 6 big values)
    kpi_cards = [
        ("B", "C", "Total Calls", kpis.get("total", 0), BLUE),
        ("E", "F", "Connected", kpis.get("connected", 0), BLUE),
        ("H", "I", "Customer Engaged", kpis.get("engaged", 0), GREEN),
        ("J", "K", "Interested / Actionable", kpis.get("interested", 0) + kpis.get("callback", 0), AMBER),
    ]
    ws.row_dimensions[5].height = 22
    ws.row_dimensions[6].height = 30
    for c1, c2, lbl, val, color_hex in kpi_cards:
        ws.merge_cells(f"{c1}5:{c2}5")
        ws.merge_cells(f"{c1}6:{c2}6")
        hdr = ws[f"{c1}5"]
        hdr.value = lbl
        hdr.font = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
        hdr.fill = PatternFill("solid", fgColor=color_hex)
        hdr.alignment = Alignment(horizontal="center", vertical="center")

        num = ws[f"{c1}6"]
        num.value = int(val or 0)
        num.font = Font(name="Calibri", size=16, bold=True, color="0F172A")
        num.fill = PatternFill("solid", fgColor=SOFT_GRAY)
        num.alignment = Alignment(horizontal="center", vertical="center")
        num.number_format = "#,##0"
        ws[f"{c1}6"].border = cell_border
        ws[f"{c2}6"].border = cell_border

    # Call Outcome Funnel Table (Rows 9..21, Columns B..D)
    ws["B9"] = "Call Outcome Funnel"
    ws["B9"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)
    for col_idx, text in ((2, "Call Outcome"), (3, "Count"), (4, "% of Total")):
        c = ws.cell(row=10, column=col_idx, value=text)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="left" if col_idx == 2 else "right", vertical="center")

    funnel_start = 11
    for i, fr in enumerate(dataset.get("funnel_rows") or []):
        r = funnel_start + i
        c_name = ws.cell(row=r, column=2, value=fr["outcome"])
        c_cnt = ws.cell(row=r, column=3, value=int(fr["count"]))
        c_pct = ws.cell(row=r, column=4, value=float(fr["pct"]))
        is_main = fr.get("indent", 0) == 0
        c_name.font = Font(name="Calibri", size=10, bold=is_main, color="0F172A")
        c_cnt.font = Font(name="Calibri", size=10, bold=is_main)
        c_pct.font = Font(name="Calibri", size=10, bold=is_main)
        c_cnt.number_format = "#,##0"
        c_pct.number_format = "0.00%"
        bg = SOFT_BLUE if is_main else ("FFFFFF" if i % 2 == 0 else SOFT_GRAY)
        for c in (c_name, c_cnt, c_pct):
            c.fill = PatternFill("solid", fgColor=bg)
            c.border = cell_border

    # Recommended Follow-up Actions Table (Rows 9..15, Columns F..K)
    ws["F9"] = "Recommended Follow-up Actions"
    ws["F9"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)
    ws.cell(row=10, column=6, value="Priority")
    ws.cell(row=10, column=7, value="Count")
    ws.merge_cells("H10:K10")
    ws.cell(row=10, column=8, value="Recommended Action")
    for col_idx in range(6, 12):
        c = ws.cell(row=10, column=col_idx)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="right" if col_idx == 7 else "left", vertical="center")

    for i, fa in enumerate(dataset.get("followup_rows") or []):
        r = 11 + i
        ws.merge_cells(f"H{r}:K{r}")
        c_pr = ws.cell(row=r, column=6, value=fa["priority"])
        c_cnt = ws.cell(row=r, column=7, value=int(fa["count"]))
        c_act = ws.cell(row=r, column=8, value=fa["action"])
        c_cnt.number_format = "#,##0"
        bg = SOFT_GREEN if "P1" in fa["priority"] else (SOFT_AMBER if "P2" in fa["priority"] else SOFT_GRAY)
        for col_idx in range(6, 12):
            cell = ws.cell(row=r, column=col_idx)
            cell.fill = PatternFill("solid", fgColor=bg)
            cell.border = cell_border
            cell.font = Font(name="Calibri", size=10, bold=("P1" in fa["priority"] and col_idx == 6))

    # Call Volume by Hour Table (Rows 24+, Columns B..C)
    hr_header_row = 24
    ws[f"B{hr_header_row - 1}"] = "Call Volume by Hour"
    ws[f"B{hr_header_row - 1}"].font = Font(name="Calibri", size=12, bold=True, color=NAVY)
    ws[f"B{hr_header_row}"] = "Hour"
    ws[f"C{hr_header_row}"] = "Calls"
    for col_idx in (2, 3):
        c = ws.cell(row=hr_header_row, column=col_idx)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY)

    hourly_rows = dataset.get("hourly_rows") or []
    for i, hr in enumerate(hourly_rows):
        r = hr_header_row + 1 + i
        c_h = ws.cell(row=r, column=2, value=hr["label"])
        c_v = ws.cell(row=r, column=3, value=int(hr["calls"]))
        c_v.number_format = "#,##0"
        bg = "FFFFFF" if i % 2 == 0 else SOFT_GRAY
        c_h.fill = PatternFill("solid", fgColor=bg)
        c_v.fill = PatternFill("solid", fgColor=bg)
        c_h.border = cell_border
        c_v.border = cell_border

    hr_end_row = hr_header_row + max(1, len(hourly_rows))

    # Chart 1: Call Volume by Hour Bar Chart
    if hourly_rows:
        bar = BarChart()
        bar.type = "col"
        bar.style = 10
        bar.title = "Calls by Hour (IST)"
        bar.y_axis.title = "Calls"
        bar.x_axis.title = "Hour"
        data_ref = Reference(ws, min_col=3, min_row=hr_header_row, max_row=hr_end_row)
        cats_ref = Reference(ws, min_col=2, min_row=hr_header_row + 1, max_row=hr_end_row)
        bar.add_data(data_ref, titles_from_data=True)
        bar.set_categories(cats_ref)
        bar.width = 16
        bar.height = 9
        ws.add_chart(bar, "E23")

    # Small hidden/helper block or compact Doughnut chart data (F17..G20) for Outcome Split
    ws["F17"] = "Engagement Split"
    ws["F17"].font = Font(name="Calibri", size=11, bold=True, color=NAVY)
    split_rows = [
        ("Customer Engaged", kpis.get("engaged", 0)),
        ("Connected, No Speech", max(0, kpis.get("connected", 0) - kpis.get("engaged", 0))),
        ("Failed / Unanswered", kpis.get("failed", 0)),
    ]
    ws.cell(row=18, column=6, value="Category").font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    ws.cell(row=18, column=6).fill = PatternFill("solid", fgColor=NAVY)
    ws.cell(row=18, column=7, value="Calls").font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
    ws.cell(row=18, column=7).fill = PatternFill("solid", fgColor=NAVY)
    for idx, (s_lbl, s_cnt) in enumerate(split_rows):
        r = 19 + idx
        c1 = ws.cell(row=r, column=6, value=s_lbl)
        c2 = ws.cell(row=r, column=7, value=int(s_cnt))
        c1.border = cell_border
        c2.border = cell_border
        c2.number_format = "#,##0"

    donut = DoughnutChart()
    donut.title = "Call Engagement Split"
    donut.style = 10
    d_ref = Reference(ws, min_col=7, min_row=18, max_row=21)
    c_ref = Reference(ws, min_col=6, min_row=19, max_row=21)
    donut.add_data(d_ref, titles_from_data=True)
    donut.set_categories(c_ref)
    donut.width = 12
    donut.height = 8.5
    ws.add_chart(donut, "K23")

    col_widths = {1: 3, 2: 26, 3: 12, 4: 12, 5: 4, 6: 24, 7: 10, 8: 16, 9: 16, 10: 14, 11: 18}
    for ci, w in col_widths.items():
        ws.column_dimensions[get_column_letter(ci)].width = w

    # ── Sheet 2: Structured Call Data ──────────────────────────────────────
    ws2 = wb.create_sheet("Structured Call Data")
    headers = [
        "Record ID",
        "Customer Name",
        "Phone",
        "Call Date",
        "Call Time",
        "Call Hour",
        "Campaign",
        "Connection Status",
        "Customer Spoke?",
        "Engagement Category",
        "Disposition",
        "Follow-up Priority",
        "Standard Next Action",
        "Callback Window",
        "Emotion",
        "Duration (s)",
        "Transcript",
    ]
    ws2.row_dimensions[1].height = 28
    for ci, h in enumerate(headers, start=1):
        c = ws2.cell(row=1, column=ci, value=h)
        c.font = Font(name="Calibri", size=10, bold=True, color="FFFFFF")
        c.fill = PatternFill("solid", fgColor=NAVY)
        c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        c.border = cell_border

    ws2.freeze_panes = "A2"
    rows = dataset.get("rows") or []
    for r_idx, row in enumerate(rows, start=2):
        vals = [
            row["record_id"],
            row["name"],
            row["phone"],
            row["call_date"],
            row["call_time"],
            row["call_hour"] if row["call_hour"] is not None else "",
            row["campaign"],
            row["connection_status"],
            row["customer_spoke"],
            row["engagement_category"],
            row["disposition"],
            row["follow_up_priority"],
            row["next_action"],
            row["callback_window"],
            row["emotion"],
            row["duration_sec"] if row["duration_sec"] is not None else "",
            row["transcript"],
        ]
        bg = "FFFFFF" if r_idx % 2 == 0 else SOFT_GRAY
        if row["bucket"] in ("interested", "callback"):
            bg = SOFT_GREEN
        elif row["bucket"] == "failed":
            bg = SOFT_RED

        for ci, val in enumerate(vals, start=1):
            c = ws2.cell(row=r_idx, column=ci, value=val)
            c.font = Font(name="Calibri", size=10)
            c.fill = PatternFill("solid", fgColor=bg)
            c.border = cell_border
            c.alignment = Alignment(
                vertical="top",
                horizontal="center" if ci in (1, 4, 6, 8, 9, 16) else "left",
                wrap_text=(ci in (13, 17)),
            )

    ws2.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(1, len(rows) + 1)}"
    s2_widths = [11, 24, 16, 12, 11, 10, 22, 16, 15, 22, 16, 19, 34, 16, 12, 12, 68]
    for ci, w in enumerate(s2_widths, start=1):
        ws2.column_dimensions[get_column_letter(ci)].width = w

    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def get_report_kpi_summary(
    from_date: str = "",
    to_date: str = "",
    role: str = "sales_1",
) -> dict:
    """Dashboard KPI summary helper backed by real Call History / Postgres data."""
    try:
        date_mode = "range" if (from_date or to_date) else "all"
        ds = build_report_dataset(
            scope_type="role" if role else "all",
            scope_id=role,
            date_mode=date_mode,
            date_from=from_date,
            date_to=to_date,
        )
        return {
            "role": role,
            "date_label": ds["date_label"],
            **ds["kpis"],
        }
    except Exception as exc:
        logger.warning("get_report_kpi_summary failed: {}", exc)
        return {"role": role, "total": 0, "connected": 0, "engaged": 0, "interested": 0, "failed": 0}
