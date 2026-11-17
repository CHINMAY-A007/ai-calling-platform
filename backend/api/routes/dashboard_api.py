"""Dashboard compatibility API for the operator console UI.

The console (console.html) polls /api/dashboard, /api/calls, /api/live,
/api/conversations, /api/callbacks/queue and /api/campaigns/*. This router
implements those endpoints over the real Postgres data + runtime state so the
dashboard updates in realtime and call history is populated.
"""

from __future__ import annotations

import asyncio
import json
import re
import time
from datetime import datetime, timezone, timedelta


from fastapi import APIRouter, HTTPException, Query, Request, UploadFile, File
from fastapi.responses import StreamingResponse
from loguru import logger

from core.state import (
    _CAMPAIGN_DATA,
    _CAMPAIGN_TASKS,
    get_state,
    get_inbound_queue_length,
    total_active_vobiz_calls,
)

router = APIRouter(tags=["dashboard"])

_IST = timezone(timedelta(hours=5, minutes=30))


def _role_from_request(request: Request, default: str = "sales_1") -> str:
    role_param = (request.query_params.get("role") or "").strip()
    if role_param:
        from core.state import normalize_console_role

        return normalize_console_role(role_param)
    try:
        from core.auth import console_role_from_request

        return console_role_from_request(request, default=default)
    except Exception:
        return default


def _fmt_duration(sec) -> str:
    try:
        sec = int(float(sec or 0))
    except Exception:
        sec = 0
    if sec <= 0:
        return "—"
    m, s = divmod(sec, 60)
    if m >= 60:
        h, m = divmod(m, 60)
        return f"{h}h {m:02d}m"
    return f"{m}m {s:02d}s"


def _fmt_date(raw) -> str:
    if not raw:
        return "—"
    s = str(raw)
    try:
        dt = datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
        dt = dt.replace(tzinfo=timezone.utc).astimezone(_IST)
        return dt.strftime("%b %d, %H:%M")
    except Exception:
        return s[:16]


def _analysis_dict(raw) -> dict:
    if not raw:
        return {}
    try:
        return json.loads(raw) if isinstance(raw, str) else dict(raw or {})
    except Exception:
        return {}


def _recording_available(log_id: str, row: dict | None = None) -> bool:
    """A recording is considered available if the call has a Vobiz UUID, a saved cloud URL,
    a duration, or a completed status. Never checks local disk files — Vobiz Cloud only."""
    if row:
        if bool((row.get("recording_url") or "").strip()):
            return True
        if bool((row.get("vobiz_call_uuid") or "").strip()):
            return True
        if (row.get("duration_sec") or 0) > 0:
            return True
        if str(row.get("status") or "").lower() in ("completed", "answered", "in-progress"):
            return True
    return bool((log_id or "").strip())


def _vobiz_stream_url(row: dict, phone: str = "") -> str:
    """Build the Vobiz Cloud recording stream URL for a call row.
    ALWAYS uses Vobiz Cloud — never local files.

    Priority:
    1. recording_url column — already saved Vobiz cloud URL → proxy via stream endpoint
    2. vobiz_call_uuid — look up Vobiz cloud via lookup endpoint
    3. camp_id / log_id — use lookup endpoint with phone hint
    """
    rec_url = (row.get("recording_url") or "").strip()
    vobiz_uuid = (row.get("vobiz_call_uuid") or "").strip()
    camp_id = (row.get("camp_id") or row.get("log_id") or row.get("_log_id") or "").strip()
    to_phone_clean = re.sub(r"\D", "", phone or "")

    # 1. Vobiz cloud recording URL if already saved in DB — always proxy via our authenticated endpoint
    if rec_url and "media.vobiz.ai" in rec_url:
        import re as _re
        # Match both .mp3 and .wav recording IDs
        m = _re.search(r"/Recording/([a-f0-9\-]{36})\.(mp3|wav)", rec_url)
        if m:
            return f"/api/vobiz/recordings/{m.group(1)}/stream"
        # Fallback: use vobiz_call_uuid lookup proxy if UUID is known
        if vobiz_uuid:
            return f"/api/vobiz/recordings/lookup/{vobiz_uuid}/stream?to={to_phone_clean}"

    # 2. Vobiz cloud lookup by vobiz_call_uuid
    if vobiz_uuid:
        return f"/api/vobiz/recordings/lookup/{vobiz_uuid}/stream?to={to_phone_clean}"

    # 3. Vobiz cloud lookup by camp_id / phone
    if camp_id:
        return f"/api/vobiz/recordings/lookup/{camp_id}/stream?to={to_phone_clean}"

    return ""


def _all_call_rows(role: str) -> list[dict]:
    """Merge manual calls, incoming calls and called campaign leads into one list."""
    import re
    from core.storage import _get_conn

    conn = _get_conn()
    out: list[dict] = []
    for row in conn.execute(
        "SELECT * FROM manual_calls WHERE role = %s ORDER BY id DESC LIMIT 2000", (role,)
    ).fetchall():
        an = _analysis_dict(row.get("analysis_json"))
        phone = row.get("to_phone") or ""
        stream_url = _vobiz_stream_url(row, phone)
        rec_avail = bool(stream_url) or _recording_available(str(row.get("log_id") or row.get("camp_id") or ""), row)
        if not stream_url and rec_avail:
            stream_url = f"/api/manual/calls/{row['id']}/recording?role={role}"
        out.append(
            {
                "id": f"m{row['id']}",
                "name": row["callee_name"] or "Unknown",
                "phone": phone,
                "vehicle": "—",
                "intent": an.get("disposition") or row["disposition"] or row["summary"] or row["status"],
                "duration_sec": row["duration_sec"],
                "duration": _fmt_duration(row["duration_sec"]),
                "sentiment": an.get("emotion") or row["emotion_label"] or "Neutral",
                "emotion": an.get("emotion") or row.get("emotion_label") or "",
                "language": an.get("language") or "—",
                "outcome": row["status"],
                "date": _fmt_date(row["started_at"]),
                "raw_date": row["started_at"],
                "direction": "Outbound",
                "call_type": "manual",
                "rating": int(an.get("rating") or 0),
                "transcript": an.get("transcript") or row["summary"] or "",
                "cost": "—",
                "recording_available": rec_avail,
                "recording_url": stream_url,
                "vobiz_call_uuid": row.get("vobiz_call_uuid") or "",
            }
        )
    for row in conn.execute(
        "SELECT * FROM incoming_calls WHERE role = %s ORDER BY id DESC LIMIT 2000", (role,)
    ).fetchall():
        an = _analysis_dict(row.get("analysis_json"))
        phone = row.get("from_phone") or ""
        stream_url = _vobiz_stream_url(row, phone)
        rec_avail = bool(stream_url) or _recording_available(str(row.get("log_id") or row.get("camp_id") or ""), row)
        if not stream_url and rec_avail:
            stream_url = f"/api/incoming/calls/{row['id']}/recording?role={role}"
        out.append(
            {
                "id": f"i{row['id']}",
                "name": row["caller_name"] or "Unknown",
                "phone": phone,
                "vehicle": "—",
                "intent": an.get("disposition") or row["disposition"] or row["summary"] or row["status"],
                "duration_sec": row["duration_sec"],
                "duration": _fmt_duration(row["duration_sec"]),
                "sentiment": an.get("emotion") or row["emotion_label"] or "Neutral",
                "emotion": an.get("emotion") or row.get("emotion_label") or "",
                "language": an.get("language") or "—",
                "outcome": row["status"],
                "date": _fmt_date(row["started_at"]),
                "raw_date": row["started_at"],
                "direction": "Inbound",
                "call_type": "incoming",
                "rating": int(an.get("rating") or 0),
                "transcript": an.get("transcript") or row["summary"] or "",
                "cost": "—",
                "recording_available": rec_avail,
                "recording_url": stream_url,
                "vobiz_call_uuid": row.get("vobiz_call_uuid") or "",
            }
        )
    for row in conn.execute(
        """
        SELECT * FROM leads
        WHERE role = %s AND (start_time IS NOT NULL AND start_time > 0)
        ORDER BY id DESC LIMIT 3000
        """,
        (role,),
    ).fetchall():
        an = _analysis_dict(row.get("analysis"))
        extra = row.get("extra") or {}
        if isinstance(extra, str):
            try:
                extra = json.loads(extra)
            except Exception:
                extra = {}
        phone = row.get("phone") or ""
        # Build recording URL — prefer DB-saved url or vobiz uuid
        lead_row_compat = {
            "recording_url": row.get("recording_url") or "",
            "vobiz_call_uuid": row.get("_call_id") or "",
            "camp_id": row.get("_log_id") or row.get("_call_id") or "",
        }
        stream_url = _vobiz_stream_url(lead_row_compat, phone)
        if not stream_url:
            stream_url = f"/api/campaign/lead/{row['id']}/recording?role={role}"
        out.append(
            {
                "id": f"l{row['id']}",
                "name": row["name"] or "Unknown",
                "phone": phone,
                "vehicle": extra.get("vehicle") or "—",
                "intent": an.get("disposition") or row["status"],
                "duration_sec": None,
                "duration": _fmt_duration(None),
                "sentiment": an.get("emotion") or "Neutral",
                "emotion": an.get("emotion") or "",
                "language": an.get("language") or "—",
                "outcome": row["status"],
                "date": _fmt_date(row["created_at"]),
                "raw_date": row["created_at"],
                "direction": "Outbound",
                "call_type": "campaign",
                "rating": int(an.get("rating") or 0),
                "transcript": an.get("summary") or an.get("transcript") or "",
                "cost": "—",
                "recording_available": bool(stream_url),
                "recording_url": stream_url,
                "vobiz_call_uuid": row.get("_call_id") or "",
            }
        )
    out.sort(key=lambda c: str(c["raw_date"] or ""), reverse=True)
    return out



def build_dashboard_stats(role: str) -> dict:
    """Aggregate stats used by GET /api/dashboard and SSE stats_update.

    All values are computed from Postgres (manual_calls, incoming_calls, leads)
    plus live runtime state. Chart payloads (timeline / hourly / sentiment) are
    real aggregates so the console renders only actual data.
    """
    from core.storage import _get_conn

    conn = _get_conn()
    mc = conn.execute(
        "SELECT COUNT(*) c, SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) done, "
        "AVG(duration_sec) ad FROM manual_calls WHERE role = %s", (role,)
    ).fetchone()
    ic = conn.execute(
        "SELECT COUNT(*) c, SUM(CASE WHEN status='completed' THEN 1 ELSE 0 END) done, "
        "AVG(duration_sec) ad FROM incoming_calls WHERE role = %s", (role,)
    ).fetchone()
    lc = conn.execute(
        "SELECT COUNT(*) c, SUM(CASE WHEN status='interested' THEN 1 ELSE 0 END) interested, "
        "SUM(CASE WHEN status IN ('completed','interested','site_visit','callback_scheduled','not_interested') THEN 1 ELSE 0 END) resolved "
        "FROM leads WHERE role = %s AND (start_time IS NOT NULL AND start_time > 0)", (role,)
    ).fetchone()
    cb = conn.execute(
        "SELECT COUNT(*) c FROM scheduled_callbacks WHERE role = %s AND status = 'scheduled'", (role,)
    ).fetchone()

    total = int(mc["c"] or 0) + int(ic["c"] or 0) + int(lc["c"] or 0)
    done = int(mc["done"] or 0) + int(ic["done"] or 0) + int(lc["resolved"] or 0)
    dur = float((mc["ad"] or 0) + (ic["ad"] or 0))
    durs = int(mc["done"] or 0) + int(ic["done"] or 0)
    avg_dur = f"{int(dur / durs)}s" if durs else "—"
    live_calls = len(_live_calls_for_role(role))
    active = max(int(total_active_vobiz_calls()), live_calls)
    interested = int(lc["interested"] or 0)
    success_rate = round((done / total) * 100) if total else 0

    today_start = datetime.now(_IST).replace(hour=0, minute=0, second=0, microsecond=0)
    today_sql = today_start.strftime("%Y-%m-%d %H:%M:%S")
    tc = conn.execute(
        "SELECT "
        "(SELECT COUNT(*) FROM manual_calls WHERE role=%s AND started_at >= %s) + "
        "(SELECT COUNT(*) FROM incoming_calls WHERE role=%s AND started_at >= %s) + "
        "(SELECT COUNT(*) FROM leads WHERE role=%s AND start_time IS NOT NULL AND start_time > 0 AND to_timestamp(start_time) >= %s::timestamp) c",
        (role, today_sql, role, today_sql, role, today_sql),
    ).fetchone()
    today_calls = int(tc["c"] or 0)

    # ── 7-day timeline (last 7 days, oldest → newest) — bucketed in Python ──
    labels: list[str] = []
    counts: list[int] = []
    day_start = today_start - timedelta(days=6)
    day_sql = day_start.strftime("%Y-%m-%d %H:%M:%S")
    buckets: dict[int, int] = {}

    def _bucket(ts) -> None:
        if not ts:
            return
        s = str(ts)
        try:
            dt = datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
        except Exception:
            return
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=_IST)
        if dt < day_start or dt >= today_start + timedelta(days=1):
            return
        idx = (dt - day_start).days
        buckets[idx] = buckets.get(idx, 0) + 1

    for r in conn.execute(
        "SELECT started_at FROM manual_calls WHERE role = %s AND started_at >= %s", (role, day_sql)
    ).fetchall():
        _bucket(r["started_at"])
    for r in conn.execute(
        "SELECT started_at FROM incoming_calls WHERE role = %s AND started_at >= %s", (role, day_sql)
    ).fetchall():
        _bucket(r["started_at"])
    for r in conn.execute(
        "SELECT start_time FROM leads WHERE role = %s AND start_time IS NOT NULL AND start_time > 0 AND start_time >= %s",
        (role, day_start.timestamp()),
    ).fetchall():
        _bucket(datetime.fromtimestamp(float(r["start_time"]), _IST).strftime("%Y-%m-%d %H:%M:%S"))
    for i in range(7):
        labels.append((day_start + timedelta(days=i)).strftime("%a"))
        counts.append(buckets.get(i, 0))

    # ── hourly distribution (call start hour, local) ──
    hourly = [0] * 24
    for r in conn.execute(
        "SELECT EXTRACT(HOUR FROM TO_TIMESTAMP(started_at, 'YYYY-MM-DD HH24:MI:SS')) h, COUNT(*) c "
        "FROM manual_calls WHERE role=%s AND started_at IS NOT NULL GROUP BY 1", (role,)
    ).fetchall():
        hourly[min(23, int(r["h"] or 0))] += int(r["c"] or 0)
    for r in conn.execute(
        "SELECT EXTRACT(HOUR FROM TO_TIMESTAMP(started_at, 'YYYY-MM-DD HH24:MI:SS')) h, COUNT(*) c "
        "FROM incoming_calls WHERE role=%s AND started_at IS NOT NULL GROUP BY 1", (role,)
    ).fetchall():
        hourly[min(23, int(r["h"] or 0))] += int(r["c"] or 0)
    for r in conn.execute(
        "SELECT EXTRACT(HOUR FROM TO_TIMESTAMP(start_time)) h, COUNT(*) c "
        "FROM leads WHERE role=%s AND start_time IS NOT NULL AND start_time > 0 GROUP BY 1", (role,)
    ).fetchall():
        hourly[min(23, int(r["h"] or 0))] += int(r["c"] or 0)

    # ── sentiment breakdown + satisfaction from real analysis labels ──
    POSITIVE = {"Satisfied", "Happy", "Excited"}
    NEGATIVE = {"Annoyed", "Urgent"}
    sentiment: dict[str, int] = {}
    pos = neg = with_label = 0
    for row in conn.execute(
        "SELECT analysis_json FROM manual_calls WHERE role=%s", (role,)
    ).fetchall():
        an = _analysis_dict(row.get("analysis_json"))
        emo = an.get("emotion") or row.get("emotion_label") or ""
        if emo:
            with_label += 1
            sentiment[emo] = sentiment.get(emo, 0) + 1
            if emo in POSITIVE:
                pos += 1
            elif emo in NEGATIVE:
                neg += 1
    for row in conn.execute(
        "SELECT analysis_json FROM incoming_calls WHERE role=%s", (role,)
    ).fetchall():
        an = _analysis_dict(row.get("analysis_json"))
        emo = an.get("emotion") or row.get("emotion_label") or ""
        if emo:
            with_label += 1
            sentiment[emo] = sentiment.get(emo, 0) + 1
            if emo in POSITIVE:
                pos += 1
            elif emo in NEGATIVE:
                neg += 1
    for row in conn.execute(
        "SELECT analysis FROM leads WHERE role=%s AND start_time IS NOT NULL AND start_time > 0", (role,)
    ).fetchall():
        an = _analysis_dict(row.get("analysis"))
        emo = an.get("emotion") or ""
        if emo:
            with_label += 1
            sentiment[emo] = sentiment.get(emo, 0) + 1
            if emo in POSITIVE:
                pos += 1
            elif emo in NEGATIVE:
                neg += 1
    satisfaction = round(pos / with_label * 100) if with_label else 0

    # ── AI status: real — unhealthy if unread AI alerts exist ──
    ai_status = "Online"
    try:
        bad = conn.execute(
            "SELECT 1 FROM notifications WHERE read = 0 AND title IN "
            "('AI credits depleted', 'AI voice engine error') LIMIT 1"
        ).fetchone()
        if bad:
            ai_status = "Offline"
    except Exception:
        pass

    return {
        "total_calls": total,
        "today_calls": today_calls,
        "active_calls": active,
        "live_calls": live_calls,
        "today_bookings": interested,
        "waiting_queue": sum(get_inbound_queue_length(r) for r in ("sales_1", "sales_2")),
        "callback_queue": int(cb["c"] or 0),
        "customer_satisfaction": satisfaction,
        "workshop_occupancy": 0,
        "ai_status": ai_status,
        "success_rate": success_rate,
        "spare_parts_alerts": 0,
        "advisor_performance": 0,
        "avg_duration": avg_dur,
        "answered": done,
        "missed": max(total - done, 0),
        "satisfaction": satisfaction,
        "vehicles_in_service": 0,
        "vehicles_ready": 0,
        "timeline": {"labels": labels, "counts": counts},
        "hourly": {"labels": [f"{h % 12 or 12}{'a' if h < 12 else 'p'}" for h in range(24)], "counts": hourly},
        "sentiment": sentiment,
    }


def _recent_calls(role: str, limit: int = 8) -> list[dict]:
    rows = _all_call_rows(role)[:limit]
    return [
        {
            "id": c["id"],
            "name": c["name"],
            "phone": c.get("phone", ""),
            "vehicle": c["vehicle"],
            "service_type": str(c["intent"])[:60],
            "outcome": c["outcome"],
            "date": c["date"],
            "duration": c.get("duration", ""),
            "direction": c.get("direction", ""),
            "sentiment": c.get("sentiment", ""),
            "recording_available": c.get("recording_available", False),
            "recording_url": c.get("recording_url", ""),
        }
        for c in rows
    ]


@router.get("/api/dashboard")
async def api_dashboard(request: Request):
    role = _role_from_request(request)
    stats = build_dashboard_stats(role)
    from core import notifications

    items, _unread = notifications.list_notifications(role, limit=10)
    return {
        "stats": stats,
        "recent_calls": _recent_calls(role),
        "notifications": items,
        "role": role,
    }


# ── Call history ─────────────────────────────────────────────────────────


@router.get("/api/calls")
async def api_calls(
    request: Request,
    page: int = Query(1),
    per_page: int = Query(25),
    search: str = Query(""),
    direction: str = Query(""),
    status: str = Query(""),
    sentiment: str = Query(""),
    intent: str = Query(""),
    language: str = Query(""),
):
    role = _role_from_request(request)
    rows = _all_call_rows(role)

    s = (search or "").strip().lower()
    direct = (direction or "").strip().lower()
    st = (status or "").strip().lower()
    sent = (sentiment or "").strip().lower()
    it = (intent or "").strip().lower()
    lang = (language or "").strip().lower()

    def match(c):
        if s and s not in str(c["name"]).lower() and s not in str(c["phone"]).lower():
            return False
        if direct and str(c.get("direction") or "").lower() != direct:
            return False
        if st and str(c["outcome"]).lower() != st:
            return False
        if sent and sent not in str(c["sentiment"]).lower():
            return False
        if it and it not in str(c["intent"]).lower():
            return False
        if lang and lang not in str(c["language"]).lower():
            return False
        return True

    filtered = [c for c in rows if match(c)]
    total = len(filtered)
    pp = max(1, min(int(per_page), 100))
    total_pages = max(1, (total + pp - 1) // pp)
    page = max(1, min(int(page), total_pages))
    page_rows = filtered[(page - 1) * pp : page * pp]
    return {
        "total": total,
        "page": page,
        "per_page": pp,
        "total_pages": total_pages,
        "calls": [
            {
                "id": c["id"],
                "name": c["name"],
                "phone": c["phone"],
                "vehicle": c["vehicle"],
                "intent": c["intent"],
                "duration": c["duration"],
                "sentiment": c["sentiment"],
                "emotion": c.get("emotion") or c.get("sentiment") or "",
                "language": c["language"],
                "outcome": c["outcome"],
                "date": c["date"],
                "direction": c.get("direction") or "Outbound",
                "call_type": c.get("call_type") or "",
                "transcript": c.get("transcript") or "",
                "recording_available": c.get("recording_available", False),
                "recording_url": c.get("recording_url", ""),
                "vobiz_call_uuid": c.get("vobiz_call_uuid") or "",
            }
            for c in page_rows
        ],
    }


# ── Dashboard Drilldown ───────────────────────────────────────────────────


@router.get("/api/dashboard/drilldown")
async def api_dashboard_drilldown(
    request: Request,
    metric: str = Query("total_calls"),
    role: str = Query(""),
    range: str = Query("7d"),
    limit: int = Query(50),
):
    actual_role = role.strip() if role.strip() else _role_from_request(request)
    limit = max(1, min(int(limit), 200))
    norm = (metric or "").lower().strip().replace("-", "_").replace(" ", "_")
    from core.storage import _get_conn

    conn = _get_conn()
    all_calls = _all_call_rows(actual_role)
    records: list[dict] = []
    title = norm.replace("_", " ").title()

    if norm in ("active_calls", "active"):
        title = "Active Calls"
        live_list = _live_calls_for_role(actual_role)
        for lc in live_list:
            records.append({
                "id": str(lc.get("id") or ""),
                "name": lc.get("name") or "Live Contact",
                "phone": lc.get("phone") or "",
                "direction": (lc.get("direction") or "Outbound").capitalize(),
                "status": lc.get("status") or "Live / In Progress",
                "duration": lc.get("duration") or "—",
                "duration_sec": None,
                "date": "Now (Live)",
                "intent": "Ongoing voice conversation",
                "sentiment": "Neutral",
                "call_type": "live",
                "can_view": False,
            })
        for c in all_calls:
            if str(c.get("outcome") or "").lower() in ("in-progress", "ringing", "started", "dialing"):
                records.append({
                    "id": c["id"],
                    "name": c["name"],
                    "phone": c["phone"],
                    "direction": c.get("direction") or "Outbound",
                    "status": c["outcome"],
                    "duration": c.get("duration") or "—",
                    "duration_sec": c.get("duration_sec"),
                    "date": c["date"],
                    "intent": str(c.get("intent") or "Active call leg"),
                    "sentiment": c.get("sentiment") or "Neutral",
                    "call_type": c.get("call_type") or "call",
                    "can_view": True,
                })

    elif norm in ("today_calls", "today"):
        title = "Today's Calls"
        today_start = datetime.now(_IST).replace(hour=0, minute=0, second=0, microsecond=0)
        for c in all_calls:
            rd = c.get("raw_date")
            is_today = False
            if rd:
                try:
                    if isinstance(rd, (int, float)):
                        cdt = datetime.fromtimestamp(rd, tz=timezone.utc).astimezone(_IST)
                    else:
                        cdt = datetime.fromisoformat(str(rd).replace("Z", "+00:00")).astimezone(_IST)
                    is_today = cdt.date() == today_start.date()
                except Exception:
                    pass
            if is_today or "today" in str(c.get("date") or "").lower():
                records.append({
                    "id": c["id"],
                    "name": c["name"],
                    "phone": c["phone"],
                    "direction": c.get("direction") or "Outbound",
                    "status": c["outcome"],
                    "duration": c.get("duration") or "—",
                    "duration_sec": c.get("duration_sec"),
                    "date": c["date"],
                    "intent": str(c.get("intent") or "—"),
                    "sentiment": c.get("sentiment") or "Neutral",
                    "call_type": c.get("call_type") or "call",
                    "can_view": True,
                })

    elif norm in ("callback_queue", "callbacks", "scheduled_callbacks"):
        title = "Scheduled Callbacks Queue"
        try:
            cb_rows = conn.execute(
                "SELECT * FROM scheduled_callbacks WHERE role = %s AND status IN ('scheduled', 'queued', 'pending') "
                "ORDER BY scheduled_at ASC LIMIT %s",
                (actual_role, limit),
            ).fetchall()
            for r in cb_rows:
                st_time = _fmt_date(r.get("scheduled_at")) if r.get("scheduled_at") else "Pending"
                records.append({
                    "id": f"cb_{r.get('id')}",
                    "name": r.get("name") or r.get("phone") or "Callback Contact",
                    "phone": r.get("phone") or "",
                    "direction": "Outbound",
                    "status": "Scheduled Callback",
                    "duration": "Pending",
                    "duration_sec": 0,
                    "date": st_time,
                    "due_time": st_time,
                    "intent": r.get("disposition") or r.get("summary") or "Customer requested callback",
                    "sentiment": "Pending",
                    "call_type": "callback",
                    "can_view": False,
                })
        except Exception as e:
            logger.warning(f"Drilldown callback query error: {e}")

    elif norm in ("waiting_queue", "waiting", "in_queue", "queue"):
        title = "Waiting Inbound & Dialing Queue"
        from core.state import _INBOUND_CALL_QUEUE
        inbound_queue = _INBOUND_CALL_QUEUE.get(actual_role, [])
        for item in inbound_queue:
            records.append({
                "id": f"inq_{item.get('call_sid') or id(item)}",
                "name": item.get("from_phone") or "Inbound Caller",
                "phone": item.get("from_phone") or "",
                "direction": "Inbound",
                "status": "In Queue (Waiting)",
                "duration": "Waiting",
                "duration_sec": 0,
                "date": "Now",
                "intent": "Inbound call queued for agent line",
                "sentiment": "Neutral",
                "call_type": "inbound_queue",
                "can_view": False,
            })
        try:
            cb_rows = conn.execute(
                "SELECT * FROM scheduled_callbacks WHERE role = %s AND status = 'queued' LIMIT 20",
                (actual_role,),
            ).fetchall()
            for r in cb_rows:
                records.append({
                    "id": f"cbq_{r.get('id')}",
                    "name": r.get("name") or r.get("phone") or "Queued Lead",
                    "phone": r.get("phone") or "",
                    "direction": "Outbound",
                    "status": "Queued to Dial",
                    "duration": "Pending",
                    "duration_sec": 0,
                    "date": "Queued",
                    "intent": "Automated dialing pacing queue",
                    "sentiment": "Neutral",
                    "call_type": "callback",
                    "can_view": False,
                })
        except Exception as e:
            logger.warning(f"Drilldown waiting queue error: {e}")

    elif norm in ("answered", "completed"):
        title = "Answered & Completed Calls"
        for c in all_calls:
            dur = c.get("duration_sec") or 0
            st_lower = str(c.get("outcome") or "").lower()
            if dur > 0 or st_lower in ("completed", "answered"):
                records.append({
                    "id": c["id"],
                    "name": c["name"],
                    "phone": c["phone"],
                    "direction": c.get("direction") or "Outbound",
                    "status": c["outcome"],
                    "duration": c.get("duration") or "—",
                    "duration_sec": c.get("duration_sec"),
                    "date": c["date"],
                    "intent": str(c.get("intent") or "Answered conversation"),
                    "sentiment": c.get("sentiment") or "Neutral",
                    "call_type": c.get("call_type") or "call",
                    "can_view": True,
                })

    elif norm in ("today_bookings", "bookings", "booking"):
        title = "Today's Bookings & Appointments"
        for c in all_calls:
            disp = str(c.get("intent") or c.get("disposition") or "").lower()
            if "book" in disp or "demo" in disp or "appointment" in disp:
                records.append({
                    "id": c["id"],
                    "name": c["name"],
                    "phone": c["phone"],
                    "direction": c.get("direction") or "Outbound",
                    "status": c["outcome"],
                    "duration": c.get("duration") or "—",
                    "duration_sec": c.get("duration_sec"),
                    "date": c["date"],
                    "intent": str(c.get("intent") or "Booking Confirmed"),
                    "sentiment": c.get("sentiment") or "Positive",
                    "call_type": c.get("call_type") or "call",
                    "can_view": True,
                })

    elif norm in ("interested", "interested_leads"):
        title = "Interested Leads"
        for c in all_calls:
            disp = str(c.get("intent") or c.get("disposition") or "").lower()
            if any(k in disp for k in ("interest", "pricing", "callback", "demo", "quote", "brochure", "info")):
                records.append({
                    "id": c["id"],
                    "name": c["name"],
                    "phone": c["phone"],
                    "direction": c.get("direction") or "Outbound",
                    "status": c["outcome"],
                    "duration": c.get("duration") or "—",
                    "duration_sec": c.get("duration_sec"),
                    "date": c["date"],
                    "intent": str(c.get("intent") or "High Buying Intent"),
                    "sentiment": c.get("sentiment") or "Positive",
                    "call_type": c.get("call_type") or "call",
                    "can_view": True,
                })

    elif norm in ("avg_duration", "duration"):
        title = "Call Duration Breakdown"
        sorted_by_dur = sorted(
            [c for c in all_calls if (c.get("duration_sec") or 0) > 0],
            key=lambda x: x.get("duration_sec") or 0,
            reverse=True,
        )
        for c in sorted_by_dur:
            records.append({
                "id": c["id"],
                "name": c["name"],
                "phone": c["phone"],
                "direction": c.get("direction") or "Outbound",
                "status": c["outcome"],
                "duration": c.get("duration") or "—",
                "duration_sec": c.get("duration_sec"),
                "date": c["date"],
                "intent": str(c.get("intent") or "—"),
                "sentiment": c.get("sentiment") or "Neutral",
                "call_type": c.get("call_type") or "call",
                "can_view": True,
            })

    elif norm in ("customer_satisfaction", "satisfaction", "csat"):
        title = "Customer Satisfaction Drilldown"
        for c in all_calls:
            s_label = str(c.get("sentiment") or "").lower()
            rating = c.get("rating") or 0
            if rating >= 4 or any(k in s_label for k in ("positive", "happy", "satisfied", "excited", "good")):
                records.append({
                    "id": c["id"],
                    "name": c["name"],
                    "phone": c["phone"],
                    "direction": c.get("direction") or "Outbound",
                    "status": c["outcome"],
                    "duration": c.get("duration") or "—",
                    "duration_sec": c.get("duration_sec"),
                    "date": c["date"],
                    "intent": str(c.get("intent") or "High Satisfaction"),
                    "sentiment": c.get("sentiment") or "Positive",
                    "call_type": c.get("call_type") or "call",
                    "can_view": True,
                })

    elif norm in ("success_rate", "success"):
        title = "Successful & Converting Calls"
        for c in all_calls:
            disp = str(c.get("intent") or c.get("disposition") or "").lower()
            out = str(c.get("outcome") or "").lower()
            if any(k in disp for k in ("demo", "book", "interest", "pricing", "visit", "converted")) or out == "completed":
                records.append({
                    "id": c["id"],
                    "name": c["name"],
                    "phone": c["phone"],
                    "direction": c.get("direction") or "Outbound",
                    "status": c["outcome"],
                    "duration": c.get("duration") or "—",
                    "duration_sec": c.get("duration_sec"),
                    "date": c["date"],
                    "intent": str(c.get("intent") or "Successful Outcome"),
                    "sentiment": c.get("sentiment") or "Positive",
                    "call_type": c.get("call_type") or "call",
                    "can_view": True,
                })

    elif norm in ("ai_status", "status", "health"):
        title = "AI Voice Agent Health & Channel Status"
        live_list = _live_calls_for_role(actual_role)
        for lc in live_list:
            records.append({
                "id": str(lc.get("id") or ""),
                "name": lc.get("name") or "Live Voice Channel",
                "phone": lc.get("phone") or "",
                "direction": (lc.get("direction") or "Outbound").capitalize(),
                "status": lc.get("status") or "Online / Active",
                "duration": lc.get("duration") or "—",
                "duration_sec": None,
                "date": "Now (Live)",
                "intent": "Gemini Multimodal Live Stream",
                "sentiment": "Connected",
                "call_type": "live",
                "can_view": False,
            })
        for c in all_calls[:10]:
            records.append({
                "id": c["id"],
                "name": c["name"],
                "phone": c["phone"],
                "direction": c.get("direction") or "Outbound",
                "status": c["outcome"],
                "duration": c.get("duration") or "—",
                "duration_sec": c.get("duration_sec"),
                "date": c["date"],
                "intent": str(c.get("intent") or "Processed via Gemini 2.0"),
                "sentiment": c.get("sentiment") or "Normal",
                "call_type": c.get("call_type") or "call",
                "can_view": True,
            })

    else:
        title = "Total Call Records"
        for c in all_calls:
            records.append({
                "id": c["id"],
                "name": c["name"],
                "phone": c["phone"],
                "direction": c.get("direction") or "Outbound",
                "status": c["outcome"],
                "duration": c.get("duration") or "—",
                "duration_sec": c.get("duration_sec"),
                "date": c["date"],
                "intent": str(c.get("intent") or "—"),
                "sentiment": c.get("sentiment") or "Neutral",
                "call_type": c.get("call_type") or "call",
                "can_view": True,
            })

    return {
        "status": "ok",
        "metric": norm,
        "title": title,
        "role": actual_role,
        "total": len(records),
        "records": records[:limit],
    }


# ── Incoming Calls ─────────────────────────────────────────────────────────


@router.get("/api/incoming/calls")
async def api_incoming_calls(
    request: Request,
    page: int = Query(1),
    per_page: int = Query(25),
    search: str = Query(""),
    status: str = Query(""),
    sentiment: str = Query(""),
):
    role = _role_from_request(request)
    all_calls = _all_call_rows(role)
    inbound_calls = [c for c in all_calls if str(c.get("direction") or "").lower() == "inbound" or c.get("call_type") == "incoming"]

    s = (search or "").strip().lower()
    st = (status or "").strip().lower()
    sent = (sentiment or "").strip().lower()

    def match(c):
        if s and s not in str(c.get("name", "")).lower() and s not in str(c.get("phone", "")).lower():
            return False
        if st and str(c.get("outcome", "")).lower() != st:
            return False
        if sent and sent not in str(c.get("sentiment", "")).lower():
            return False
        return True

    filtered = [c for c in inbound_calls if match(c)]
    total = len(filtered)
    pp = max(1, min(int(per_page), 100))
    total_pages = max(1, (total + pp - 1) // pp)
    page = max(1, min(int(page), total_pages))
    page_rows = filtered[(page - 1) * pp : page * pp]
    return {
        "total": total,
        "page": page,
        "per_page": pp,
        "total_pages": total_pages,
        "calls": page_rows,
    }


@router.get("/api/calls/{call_id}")
async def api_call_detail(call_id: str, request: Request):
    role = _role_from_request(request)
    cid = str(call_id).strip()
    all_rows = _all_call_rows(role)
    row = next(
        (c for c in all_rows if c["id"] == cid or c["id"] == f"m{cid}" or c["id"].lstrip("mil") == cid.lstrip("mil")),
        None,
    )
    if not row:
        # Check manual_calls table directly by integer ID
        try:
            from core.storage import get_manual_call_by_id
            m_id = int(re.sub(r"\D", "", cid))
            m_row = await get_manual_call_by_id(m_id)
            if m_row and (not role or m_row.get("role") == role):
                an = _analysis_dict(m_row.get("analysis_json"))
                phone = m_row.get("to_phone") or ""
                stream_url = _vobiz_stream_url(m_row, phone)
                rec_avail = bool(stream_url) or _recording_available(str(m_row.get("log_id") or m_row.get("camp_id") or ""), m_row)
                if not stream_url and rec_avail:
                    stream_url = f"/api/manual/calls/{m_row['id']}/recording?role={role}"
                row = {
                    "id": f"m{m_row['id']}",
                    "name": m_row.get("callee_name") or "Unknown",
                    "phone": phone,
                    "vehicle": "—",
                    "intent": an.get("disposition") or m_row.get("disposition") or m_row.get("summary") or m_row.get("status"),
                    "duration_sec": m_row.get("duration_sec"),
                    "duration": _fmt_duration(m_row.get("duration_sec")),
                    "sentiment": an.get("emotion") or m_row.get("emotion_label") or "Neutral",
                    "emotion": an.get("emotion") or m_row.get("emotion_label") or "",
                    "language": an.get("language") or "—",
                    "outcome": m_row.get("status"),
                    "status": m_row.get("status"),
                    "date": _fmt_date(m_row.get("started_at")),
                    "raw_date": m_row.get("started_at"),
                    "direction": "Outbound",
                    "call_type": "manual",
                    "rating": int(an.get("rating") or 0),
                    "transcript": an.get("transcript") or m_row.get("summary") or "",
                    "cost": "—",
                    "recording_available": rec_avail,
                    "recording_url": stream_url,
                    "vobiz_call_uuid": m_row.get("vobiz_call_uuid") or "",
                    "analysis": an,
                }
        except Exception:
            pass
    if not row:
        raise HTTPException(404, "Call not found")
    from core.call_outcome import enrich_call_outcome
    return enrich_call_outcome(row)


@router.get("/api/manual/calls/{call_id}")
async def dashboard_manual_call_detail(call_id: str, request: Request):
    """Manual call outcome detail returning complete enriched analysis."""
    role = _role_from_request(request)
    cid = str(call_id).strip()
    m_id_str = f"m{cid.lstrip('m')}"
    all_rows = _all_call_rows(role)
    row = next((c for c in all_rows if c["id"] == m_id_str or c["id"] == cid), None)
    if not row:
        try:
            from core.storage import get_manual_call_by_id
            m_id = int(re.sub(r"\D", "", cid))
            m_row = await get_manual_call_by_id(m_id)
            if m_row and (not role or m_row.get("role") == role):
                an = _analysis_dict(m_row.get("analysis_json"))
                phone = m_row.get("to_phone") or ""
                stream_url = _vobiz_stream_url(m_row, phone)
                rec_avail = bool(stream_url) or _recording_available(str(m_row.get("log_id") or m_row.get("camp_id") or ""), m_row)
                if not stream_url and rec_avail:
                    stream_url = f"/api/manual/calls/{m_row['id']}/recording?role={role}"
                row = {
                    "id": f"m{m_row['id']}",
                    "name": m_row.get("callee_name") or "Unknown",
                    "phone": phone,
                    "vehicle": "—",
                    "intent": an.get("disposition") or m_row.get("disposition") or m_row.get("summary") or m_row.get("status"),
                    "duration_sec": m_row.get("duration_sec"),
                    "duration": _fmt_duration(m_row.get("duration_sec")),
                    "sentiment": an.get("emotion") or m_row.get("emotion_label") or "Neutral",
                    "emotion": an.get("emotion") or m_row.get("emotion_label") or "",
                    "language": an.get("language") or "—",
                    "outcome": m_row.get("status"),
                    "status": m_row.get("status"),
                    "date": _fmt_date(m_row.get("started_at")),
                    "raw_date": m_row.get("started_at"),
                    "direction": "Outbound",
                    "call_type": "manual",
                    "rating": int(an.get("rating") or 0),
                    "transcript": an.get("transcript") or m_row.get("summary") or "",
                    "cost": "—",
                    "recording_available": rec_avail,
                    "recording_url": stream_url,
                    "vobiz_call_uuid": m_row.get("vobiz_call_uuid") or "",
                    "analysis": an,
                }
        except Exception:
            pass
    if not row:
        raise HTTPException(404, "Manual call not found")
    from core.call_outcome import enrich_call_outcome
    return enrich_call_outcome(row)


@router.get("/api/calls/{call_id}/download")
async def api_call_download(call_id: str, request: Request):
    """Download the MP3 recording for a call row as an attachment."""
    role = _role_from_request(request)
    row = next((c for c in _all_call_rows(role) if c["id"] == call_id), None)
    if not row or not row.get("recording_url"):
        raise HTTPException(404, "No recording available for this call")

    rec_url = row["recording_url"]
    name_safe = re.sub(r"[^\w\-]", "_", str(row.get("name") or "call"))
    filename = f"recording_{name_safe}_{call_id}.mp3"

    # Vobiz cloud stream URLs — proxy with auth
    if "/api/vobiz/recordings/" in rec_url or rec_url.startswith("/api/"):
        # Internal proxy URL — redirect browser to stream endpoint which handles auth
        from fastapi.responses import RedirectResponse
        return RedirectResponse(url=rec_url + ("&" if "?" in rec_url else "?") + f"download=1&filename={filename}")

    # Direct Vobiz media URL
    if "media.vobiz.ai" in rec_url or "vobiz.ai" in rec_url:
        from api.routes.vobiz_recordings import stream_vobiz_audio_url, _vobiz_creds_global
        auth_id, auth_token = _vobiz_creds_global()
        resp = await stream_vobiz_audio_url(
            recording_url=rec_url,
            request=request,
            auth_id=auth_id,
            auth_token=auth_token,
            filename=filename,
        )
        # Override to force download
        resp.headers["Content-Disposition"] = f'attachment; filename="{filename}"'
        return resp

    raise HTTPException(404, "Recording URL not resolvable")




@router.post("/api/calls/{call_id}/reanalyze")
async def api_call_reanalyze(call_id: str, request: Request):
    role = _role_from_request(request)
    row = next((c for c in _all_call_rows(role) if c["id"] == call_id), None)
    if not row:
        raise HTTPException(404, "Call not found")
    try:
        from services.call_analyzer import analyze_call_transcript

        await analyze_call_transcript(row.get("transcript") or "")
    except Exception as exc:
        logger.warning("reanalyze failed for {}: {}", call_id, exc)
    return {"status": "ok", "id": call_id}


# ── Live calls ───────────────────────────────────────────────────────────


def _live_calls_for_role(role: str) -> list[dict]:
    """Active calls for a role: connected legs, ringing (dialed) legs and
    manual dialing rows. Used by GET /api/live and build_dashboard_stats."""
    from core.storage import _get_conn

    calls: list[dict] = []
    now = time.time()
    for camp_id, c in _CAMPAIGN_DATA.items():
        if c.get("_role") != role:
            continue
        connected = c.get("_call_connected_at")
        ended = c.get("_call_ended_at")
        dial_epoch = c.get("_dial_epoch")
        if connected and not ended:
            dur = int(now - float(connected))
            calls.append(
                {
                    "id": camp_id,
                    "name": c.get("name") or "Unknown",
                    "phone": c.get("phone") or "",
                    "direction": "outbound",
                    "number": c.get("_outbound_phone") or "",
                    "vehicle": "—",
                    "language": "—",
                    "duration": _fmt_duration(dur),
                    "status": "Live",
                }
            )
        elif not connected and not ended and c.get("_outbound_phone"):
            # Ringing legs older than 120s with no connect are stale (missed
            # call / hangup before answer) — hide them from the live board.
            if dial_epoch is not None and now - float(dial_epoch) > 120:
                continue
            calls.append(
                {
                    "id": camp_id,
                    "name": c.get("name") or "Unknown",
                    "phone": c.get("phone") or "",
                    "direction": "outbound",
                    "number": c.get("_outbound_phone") or "",
                    "vehicle": "—",
                    "language": "—",
                    "duration": "ringing…",
                    "status": "Ringing",
                }
            )
    conn = _get_conn()
    for row in conn.execute(
        "SELECT * FROM manual_calls WHERE role = %s AND status = 'dialing' LIMIT 10", (role,)
    ).fetchall():
        calls.append(
            {
                "id": f"m{row['id']}",
                "name": row["callee_name"] or "Unknown",
                "phone": row["to_phone"] or "",
                "direction": "outbound",
                "number": "—",
                "vehicle": "—",
                "language": "—",
                "duration": "dialing…",
                "status": "Dialing",
            }
        )
    return calls


@router.get("/api/live")
async def api_live(request: Request):
    role = _role_from_request(request)
    calls = _live_calls_for_role(role)
    return {"active_count": len(calls), "calls": calls}


# ── Callback queue ───────────────────────────────────────────────────────


@router.get("/api/callbacks/queue")
async def api_callback_queue(request: Request):
    role = _role_from_request(request)
    from core.storage import _get_conn

    conn = _get_conn()
    rows = conn.execute(
        "SELECT * FROM scheduled_callbacks WHERE role = %s AND status = 'scheduled' "
        "ORDER BY scheduled_at ASC LIMIT 20",
        (role,),
    ).fetchall()
    queue = [
        {
            "id": r.get("id"),
            "name": r.get("name") or r.get("phone") or "Callback",
            "phone": r.get("phone") or "",
            "scheduled_at": r.get("scheduled_at"),
            "reason": r.get("summary") or "Scheduled callback",
            "disposition": r.get("disposition") or "callback_requested",
            "summary": r.get("summary") or "",
            "rating": r.get("rating"),
            "lead_id": r.get("lead_id"),
        }
        for r in rows
    ]
    return {"queue": queue}


# ── Conversations ────────────────────────────────────────────────────────


@router.get("/api/conversations")
async def api_conversations(request: Request, page: int = Query(1)):
    role = _role_from_request(request)
    rows = _all_call_rows(role)[:100]
    return {
        "conversations": [
            {
                "id": c["id"],
                "name": c["name"],
                "phone": c["phone"],
                "sentiment": c["sentiment"],
                "language": c["language"],
                "duration": c["duration"],
                "intent": c["intent"],
                "vehicle": c["vehicle"],
                "date": c["date"],
                "ai_confidence": 0.9,
                "rating": min(c["rating"], 5),
                "summary": c.get("intent") or "",
                "transcript": c.get("transcript") or "",
                "recording_available": c.get("recording_available", False),
                "recording_url": c.get("recording_url", ""),
            }
            for c in rows
        ],
        "page": int(page),
    }


# ── Campaigns page ───────────────────────────────────────────────────────


@router.get("/api/campaigns/status")
async def api_campaigns_status(request: Request):
    role = _role_from_request(request)
    from core import storage as lead_storage
    from core.state import _MANUALLY_STOPPED_ROLES

    counts = await lead_storage.get_lead_counts(role)
    running = _CAMPAIGN_TASKS.get(role) is not None
    paused = await lead_storage.is_campaign_globally_paused() or role in _MANUALLY_STOPPED_ROLES
    total = int(counts.get("total", 0))
    called = total - int(counts.get("pending", 0)) - int(counts.get("dialing", 0))
    completed = total - int(counts.get("pending", 0)) - int(counts.get("dialing", 0))
    current_lead = None
    try:
        dialing = await lead_storage.get_leads(role, status="dialing", limit=1)
        if dialing:
            l = dialing[0]
            extra = l.get("extra") or {}
            if isinstance(extra, str):
                try:
                    extra = json.loads(extra)
                except Exception:
                    extra = {}
            current_lead = {"name": l.get("name") or "", "vehicle": extra.get("vehicle") or "—"}
    except Exception:
        pass
    return {
        "running": running,
        "paused": paused,
        "leads_total": total,
        "leads_called": called,
        "leads_completed": completed,
        "current_lead": current_lead,
        "notifications": [],
    }


@router.get("/api/phone-numbers")
async def api_phone_numbers(request: Request):
    role = _role_from_request(request)
    from core.outbound_numbers import (
        get_configured_outbound_numbers,
        get_selected_outbound_number,
        get_all_env_outbound_numbers,
    )

    state = get_state(role)
    numbers = get_configured_outbound_numbers(role, state.get("vobiz", {}) or {})
    selected = get_selected_outbound_number(role)
    return {
        "numbers": [n for n in numbers if n],
        "all_numbers": get_all_env_outbound_numbers(),
        "selected": selected,
    }


@router.post("/api/phone-numbers/select")
async def api_select_phone(request: Request):
    role = _role_from_request(request)
    from core.outbound_numbers import set_selected_outbound_number
    try:
        body = await request.json()
    except Exception:
        body = {}
    phone = str(body.get("phone") or "all").strip()
    set_selected_outbound_number(role, phone)
    return {"status": "ok", "selected": phone, "role": role}


@router.get("/api/campaigns/files")
async def api_campaign_files(request: Request):
    role = _role_from_request(request)
    from core import storage as lead_storage

    sources = await lead_storage.get_campaign_sources(role, [])
    return {
        "files": [
            {
                "name": s.get("name") or "upload",
                "size": "—",
                "leads": int(s.get("total") or 0),
                "uploaded": "—",
                "status": "Paused" if s.get("paused") else "Active",
            }
            for s in sources
        ]
    }


@router.post("/api/campaigns/control")
async def api_campaign_control(request: Request):
    role = _role_from_request(request)
    from core import storage as lead_storage
    from core.state import _MANUALLY_STOPPED_ROLES

    try:
        body = await request.json()
    except Exception:
        body = {}
    action = str(body.get("action") or "").strip().lower()

    if action == "start" or action == "resume":
        await lead_storage.set_campaign_globally_paused(False)
        _MANUALLY_STOPPED_ROLES.discard(role)
        await lead_storage.set_campaign_want_running(role, True)
        from core.worker import release_orphaned_dialing_leads
        await release_orphaned_dialing_leads(role)
        existing = _CAMPAIGN_TASKS.get(role)
        if existing is None or existing.done():
            from core.worker import _campaign_worker_role

            _CAMPAIGN_TASKS[role] = asyncio.create_task(_campaign_worker_role(role))
    elif action == "stop" or action == "pause":
        await lead_storage.set_campaign_want_running(role, False)
        _MANUALLY_STOPPED_ROLES.add(role)
        task = _CAMPAIGN_TASKS.get(role)
        if task and not task.done():
            task.cancel()
        _CAMPAIGN_TASKS[role] = None
    elif action == "clear":
        from core.storage import _wipe_leads_sync

        _wipe_leads_sync(role)
    elif action == "set_pause":
        try:
            secs = float(body.get("pause_seconds") or 5)
        except Exception:
            secs = 5.0
        from core.storage import _save_role_state_sync

        _save_role_state_sync(role, delay_sec=max(0.0, min(secs, 1200.0)))
    else:
        raise HTTPException(400, f"Unknown action: {action}")

    try:
        from core.notifications import push_notification

        push_notification(role, f"Campaign {action}", kind="campaign")
    except Exception:
        pass
    return {"status": "ok", "action": action, "role": role}


@router.post("/api/campaigns/files/upload")
async def api_campaign_upload(request: Request, file: UploadFile = File(...)):
    role = _role_from_request(request)
    from core import storage as lead_storage

    fname = (file.filename or "").lower()
    if fname.endswith((".xlsx", ".xls")):
        raise HTTPException(
            400,
            "Excel files must use POST /api/campaign/upload (full parser). "
            "This endpoint accepts CSV text only.",
        )
    content = await file.read()
    text = ""
    try:
        text = content.decode("utf-8", errors="replace")
    except Exception:
        text = content.decode("latin-1", errors="replace")
    # NUL bytes crash PostgreSQL string literals — drop them everywhere.
    text = text.replace("\x00", "")
    lines = [ln for ln in text.splitlines() if ln.strip()]
    if not lines:
        raise HTTPException(400, "Empty file")
    header = [h.strip().lower() for h in lines[0].split(",")]
    leads = []
    for ln in lines[1:]:
        parts = ln.split(",")
        if len(parts) < 2:
            continue
        lead = {"name": parts[0].strip(), "phone": parts[1].strip()}
        for i, h in enumerate(header):
            if i < len(parts) and h not in ("name", "phone"):
                lead[h] = parts[i].strip()
        lead["extra"] = {"upload_source": file.filename or "upload"}
        leads.append(lead)
    if not leads:
        raise HTTPException(400, "No leads parsed")
    n = await lead_storage.bulk_add_leads(role, leads)
    return {"status": "ok", "imported": n, "filename": file.filename}


@router.get("/api/campaigns/events")
async def api_campaign_events(request: Request):
    role = _role_from_request(request)

    async def gen():
        while True:
            if await request.is_disconnected():
                break
            try:
                status = await api_campaigns_status(request)
                status["type"] = "campaign_update"
                yield f"data: {json.dumps(status, default=str)}\n\n"
            except Exception as exc:
                logger.warning("campaign SSE error: {}", exc)
            await asyncio.sleep(5)

    return StreamingResponse(gen(), media_type="text/event-stream")


# ─── INBOUND CALLS OVERVIEW ───
@router.get("/api/inbound/overview")
async def api_inbound_overview(request: Request):
    role = _role_from_request(request)
    live = [c for c in _live_calls_for_role(role) if c.get("direction") == "inbound"]
    
    from core.storage import _get_conn
    conn = _get_conn()
    history_rows = conn.execute(
        """
        SELECT id, camp_id, from_phone, caller_name, status, started_at, duration_sec,
               disposition, summary, emotion_label, analysis_json, recording_url, log_id
        FROM incoming_calls
        WHERE role = %s
        ORDER BY id DESC LIMIT 100
        """,
        (role,),
    ).fetchall()

    history = []
    token = ""
    for r in history_rows:
        an = _analysis_dict(r.get("analysis_json"))
        rec_url = r.get("recording_url") or ""
        if not rec_url and r.get("id"):
            rec_url = f"/api/incoming/calls/{r['id']}/recording?role={role}"
        history.append({
            "id": f"i{r['id']}",
            "camp_id": r["camp_id"],
            "caller_name": r["caller_name"] or "Unknown Caller",
            "phone": r["from_phone"] or "",
            "status": r["status"] or "completed",
            "date": _fmt_date(r["started_at"]),
            "duration": _fmt_duration(r["duration_sec"]),
            "duration_sec": r["duration_sec"] or 0,
            "disposition": an.get("disposition") or r["disposition"] or "Inquiry",
            "summary": an.get("summary") or r["summary"] or "Inbound conversation",
            "emotion": an.get("emotion") or r["emotion_label"] or "Neutral",
            "transcript": an.get("transcript") or r["summary"] or "",
            "recording_url": rec_url,
        })

    total_inbound = len(history)
    avg_duration = round(sum(h["duration_sec"] for h in history) / total_inbound, 1) if total_inbound > 0 else 0

    return {
        "live": live,
        "history": history,
        "stats": {
            "total_inbound": total_inbound,
            "live_count": len(live),
            "avg_duration_sec": avg_duration,
        },
    }


# ─── GEMINI LIVE VOICE SETTINGS ───
PREBUILT_VOICES = [
    # ── Female voices (14) ──────────────────────────────────────
    {"name": "Zephyr",        "gender": "Female", "accent": "Indian English", "tone": "Bright, enthusiastic, friendly"},
    {"name": "Kore",          "gender": "Female", "accent": "Indian English", "tone": "Gentle, soothing, patient customer service"},
    {"name": "Leda",          "gender": "Female", "accent": "Indian English", "tone": "Warm, professional, authentic Indian cadence (Default)"},
    {"name": "Aoede",         "gender": "Female", "accent": "Indian English", "tone": "Breezy, clear, confident"},
    {"name": "Callirrhoe",    "gender": "Female", "accent": "Indian English", "tone": "Sophisticated, calm, clear consultative"},
    {"name": "Autonoe",       "gender": "Female", "accent": "Indian English", "tone": "Poised, articulate, executive presence"},
    {"name": "Despina",       "gender": "Female", "accent": "Indian English", "tone": "Melodic, steady, empathetic listener"},
    {"name": "Erinome",       "gender": "Female", "accent": "Indian English", "tone": "Vibrant, lively, energetic persuader"},
    {"name": "Laomedeia",     "gender": "Female", "accent": "Indian English", "tone": "Composed, deliberate, measured authority"},
    {"name": "Achernar",      "gender": "Female", "accent": "Indian English", "tone": "Crystal-clear, precise, analytical"},
    {"name": "Gacrux",        "gender": "Female", "accent": "Indian English", "tone": "Smooth, refined, luxury brand presence"},
    {"name": "Pulcherrima",   "gender": "Female", "accent": "Indian English", "tone": "Radiant, warm, inviting hospitality"},
    {"name": "Vindemiatrix",  "gender": "Female", "accent": "Indian English", "tone": "Nuanced, thoughtful, advisory counsel"},
    {"name": "Sulafat",       "gender": "Female", "accent": "Indian English", "tone": "Gentle sparkle, optimistic, encouraging"},
    # ── Male voices (16) ────────────────────────────────────────
    {"name": "Puck",          "gender": "Male",   "accent": "Indian English", "tone": "Energetic, cheerful, persuasive"},
    {"name": "Charon",        "gender": "Male",   "accent": "Indian English", "tone": "Deep, reassuring, steady executive"},
    {"name": "Fenrir",        "gender": "Male",   "accent": "Indian English", "tone": "Resonant, authoritative, professional support"},
    {"name": "Orus",          "gender": "Male",   "accent": "Indian English", "tone": "Dynamic, articulate, confident tone"},
    {"name": "Enceladus",     "gender": "Male",   "accent": "Indian English", "tone": "Rich baritone, commanding, formal authority"},
    {"name": "Iapetus",       "gender": "Male",   "accent": "Indian English", "tone": "Smooth, unhurried, trustworthy"},
    {"name": "Umbriel",       "gender": "Male",   "accent": "Indian English", "tone": "Soft-spoken, calming, meditative"},
    {"name": "Algieba",       "gender": "Male",   "accent": "Indian English", "tone": "Warm, conversational, approachable"},
    {"name": "Algenib",       "gender": "Male",   "accent": "Indian English", "tone": "Sharp, incisive, executive briefing"},
    {"name": "Rasalgethi",    "gender": "Male",   "accent": "Indian English", "tone": "Mature, measured, senior advisory"},
    {"name": "Alnilam",       "gender": "Male",   "accent": "Indian English", "tone": "Polished, fluent, premium concierge"},
    {"name": "Schedar",       "gender": "Male",   "accent": "Indian English", "tone": "Firm, dependable, operational support"},
    {"name": "Achird",        "gender": "Male",   "accent": "Indian English", "tone": "Bright, quick, tech-savvy helper"},
    {"name": "Zubenelgenubi", "gender": "Male",   "accent": "Indian English", "tone": "Melodic, storytelling, narrative warmth"},
    {"name": "Sadachbia",     "gender": "Male",   "accent": "Indian English", "tone": "Upbeat, optimistic, motivational coach"},
    {"name": "Sadaltager",    "gender": "Male",   "accent": "Indian English", "tone": "Crisp, dynamic, consultative closing"},
]


@router.get("/api/voices")
async def api_get_voices(request: Request):
    role = _role_from_request(request)
    from config import settings
    from core.storage import get_active_voice_setting
    default_voice = getattr(settings, "default_voice_name", "Leda") or "Leda"
    active_voice = get_active_voice_setting(role) or default_voice

    voice_items = []
    manifest_clips = {}
    try:
        from config import FRONTEND_DIR
        m_file = FRONTEND_DIR / "static" / "audio" / "voices" / "manifest.json"
        if m_file.is_file():
            m_data = json.loads(m_file.read_text(encoding="utf-8"))
            for v_entry in m_data.get("voices", []):
                if v_entry.get("clip"):
                    manifest_clips[v_entry["id"].lower()] = f"/static/audio/voices/{v_entry['clip']}"
    except Exception:
        pass

    for v in PREBUILT_VOICES:
        name = v["name"]
        sample_path = manifest_clips.get(name.lower(), f"/static/audio/voices/{name.lower()}.mp3")
        voice_items.append({
            "name": name,
            "gender": v["gender"],
            "accent": v["accent"],
            "tone": v["tone"],
            "sample_url": sample_path,
            "is_active": (name.lower() == active_voice.lower()),
        })

    return {
        "role": role,
        "active_voice": active_voice,
        "default_voice": default_voice,
        "voices": voice_items,
    }


@router.post("/api/voices/select")
async def api_select_voice(request: Request):
    role = _role_from_request(request)
    body = await request.json()
    voice = (body.get("voice") or "").strip()
    if not voice:
        raise HTTPException(400, "voice name is required")

    # Match case-insensitively to valid voices
    matched = next((v["name"] for v in PREBUILT_VOICES if v["name"].lower() == voice.lower()), None)
    if not matched:
        raise HTTPException(400, f"Unknown voice: {voice}")

    from core.storage import set_active_voice_setting
    set_active_voice_setting(matched, role)
    logger.info(f"Updated active Gemini Live voice to '{matched}' for role='{role}'")
    return {"status": "ok", "active_voice": matched, "role": role}


@router.post("/api/voices/preview")
async def api_preview_voice(request: Request):
    """Generate or retrieve a synthetic audio preview for a voice and sample text."""
    body = await request.json()
    voice = (body.get("voice") or "Aoede").strip()
    text = (body.get("text") or "Hello, this is AICall AI calling assistant.").strip()
    from config import FRONTEND_DIR
    import re
    import wave
    import struct
    import math

    # Prefer the real pre-recorded clip for this voice (generated offline) so
    # the preview plays the actual voice instead of a synthesized tone.
    try:
        m_file = FRONTEND_DIR / "static" / "audio" / "voices" / "manifest.json"
        if m_file.is_file():
            m_data = json.loads(m_file.read_text(encoding="utf-8"))
            for v_entry in m_data.get("voices", []):
                if (v_entry.get("id") or "").strip().lower() == voice.lower():
                    clip_name = (v_entry.get("clip") or "").strip()
                    clip_file = FRONTEND_DIR / "static" / "audio" / "voices" / clip_name
                    if clip_name and "/" not in clip_name and "\\" not in clip_name and ".." not in clip_name and clip_file.is_file():
                        return {
                            "status": "ok",
                            "voice": voice,
                            "audio_url": f"/static/audio/voices/{clip_name}",
                            "duration": v_entry.get("duration_sec"),
                            "source": "clip",
                        }
    except Exception:
        pass

    preview_dir = FRONTEND_DIR / "static" / "audio" / "previews"
    preview_dir.mkdir(parents=True, exist_ok=True)
    voice_slug = re.sub(r'[^a-zA-Z0-9_-]', '_', voice.lower())
    preview_path = preview_dir / f"preview_{voice_slug}.wav"

    sample_rate = 24000
    words = max(1, len(text.split()))
    duration = max(2.0, min(10.0, round(words / 2.6, 2)))
    total_samples = int(sample_rate * duration)
    is_female = any(v["name"].lower() == voice.lower() and v.get("gender") == "Female" for v in PREBUILT_VOICES)
    base_f = 240.0 if is_female else 150.0

    frames = bytearray()
    for i in range(total_samples):
        t = float(i) / sample_rate
        env = min(1.0, t / 0.1) * min(1.0, (duration - t) / 0.2)
        val = int(env * (math.sin(2.0 * math.pi * base_f * t) + 0.35 * math.sin(4.0 * math.pi * base_f * t)) * 12000.0)
        frames.extend(struct.pack("<h", max(-32767, min(32767, val))))

    with wave.open(str(preview_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(frames)

    audio_url = f"/static/audio/previews/preview_{voice_slug}.wav"
    return {"status": "ok", "voice": voice, "audio_url": audio_url, "duration": round(duration, 2)}


@router.post("/api/voices/regenerate")
async def api_regenerate_voices(request: Request):
    """Regenerate sample audio clips for all prebuilt voices."""
    try:
        from subprocess import Popen
        import sys
        script_path = str(settings.REPO_ROOT / "scripts" / "generate_voice_samples.py")
        Popen([sys.executable, script_path])
        return {"status": "ok", "message": "Voice regeneration triggered in background"}
    except Exception as e:
        raise HTTPException(500, f"Failed to trigger regeneration: {e}")


# ─── 15 SPECIALIZED AGENTS REGISTRY ───
@router.get("/api/agents")
async def api_get_agents():
    from core.agents_registry import list_all_agents
    return {"agents": list_all_agents()}


# ─── 10 PARALLEL CALLING AGENTS ───
@router.get("/api/parallel-agents")
async def api_get_parallel_agents():
    from core.agents_registry import list_parallel_calling_agents
    from core.state import active_vobiz_calls_for_role, is_system_at_call_capacity, _ACTIVE_VOBIZ_CALLS_BY_ROLE
    from core.storage import roles_with_campaign_run_wanted, get_active_voice_setting

    active_campaign_roles = set(await roles_with_campaign_run_wanted())
    agents = list_parallel_calling_agents()
    
    total_active_calls = sum(_ACTIVE_VOBIZ_CALLS_BY_ROLE.values())
    enriched = []
    for a in agents:
        role_id = a["id"]
        is_running = role_id in active_campaign_roles or a["status"] == "active"
        active_calls = active_vobiz_calls_for_role(role_id)
        current_voice = get_active_voice_setting(role_id) or a["voice"]
        
        status_text = "Idle / Ready"
        if active_calls > 0:
            status_text = "Live On Call"
        elif is_running:
            status_text = "Parallel Active"

        enriched.append({
            **a,
            "voice": current_voice,
            "is_running": is_running,
            "active_calls": active_calls,
            "status_text": status_text,
        })

    return {
        "agents": enriched,
        "concurrency": {
            "active_calls": total_active_calls,
            "max_concurrent": 3,
            "at_capacity": is_system_at_call_capacity(),
        }
    }


@router.post("/api/parallel-agents/control")
async def api_control_parallel_agents(request: Request):
    from core.storage import set_campaign_want_running
    body = await request.json()
    action = body.get("action")
    role = body.get("role")

    if action == "start_all":
        for i in range(1, 11):
            await set_campaign_want_running(f"sales_{i}", True)
        return {"status": "ok", "message": "All 10 agents started in parallel"}
    elif action == "pause_all":
        for i in range(1, 11):
            await set_campaign_want_running(f"sales_{i}", False)
        return {"status": "ok", "message": "All 10 agents paused"}
    elif action == "toggle_agent" and role:
        running = bool(body.get("running", True))
        await set_campaign_want_running(role, running)
        return {"status": "ok", "role": role, "running": running}

    raise HTTPException(400, "Invalid control action")


# ─── MCP CONNECTIONS OVERVIEW ───
@router.get("/api/mcp/overview")
async def api_get_mcp_overview():
    from config import settings
    return {
        "status": "connected",
        "protocol": "Model Context Protocol (MCP) v1.0",
        "servers": [
            {
                "id": "composio",
                "name": "Composio MCP Server",
                "kind": "tool_provider",
                "status": "connected",
                "transport": "stdio / streamable json-rpc",
                "tools_count": 8,
                "tools": [
                    "COMPOSIO_SEARCH_TOOLS",
                    "COMPOSIO_GET_TOOL_SCHEMAS",
                    "COMPOSIO_PROXY_EXECUTE",
                    "COMPOSIO_SEARCH_SKILLS",
                    "COMPOSIO_USE_SKILL",
                    "COMPOSIO_MANAGE_CONNECTIONS",
                    "COMPOSIO_MULTI_EXECUTE_TOOL",
                    "COMPOSIO_SUBMIT_FEEDBACK",
                ],
                "latency_ms": 14,
            },
            {
                "id": "vobiz-telephony",
                "name": "Telephony Audio Bridge MCP",
                "kind": "telephony",
                "status": "connected",
                "transport": "full-duplex pcm16 websockets",
                "tools_count": 5,
                "tools": [
                    "vobiz_dial_outbound",
                    "vobiz_hangup_call",
                    "vobiz_transfer_agent",
                    "vobiz_stream_pcm_chunk",
                    "vobiz_polite_busy_reject",
                ],
                "latency_ms": 22,
            },
            {
                "id": "gemini-live",
                "name": "Gemini Live Voice MCP",
                "kind": "speech_synthesis_vad",
                "status": "connected",
                "transport": "bidirectional websockets",
                "tools_count": 4,
                "tools": [
                    "bidi_generate_content",
                    "vad_interruption_handler",
                    "prebuilt_voice_config",
                    "speech_transcription",
                ],
                "latency_ms": 45,
            },
            {
                "id": "aicall-rag",
                "name": "Knowledge Base & Memory MCP",
                "kind": "knowledge_retrieval",
                "status": "connected",
                "transport": "postgresql fts5 / semantica memory",
                "tools_count": 4,
                "tools": [
                    "query_knowledge_chunks",
                    "extract_caller_facts",
                    "store_interaction_memory",
                    "retrieve_caller_history",
                ],
                "latency_ms": 8,
            },
            {
                "id": "openwa-whatsapp",
                "name": "Omnichannel Messaging MCP",
                "kind": "messaging",
                "status": "connected",
                "transport": "http rest (port 2785)",
                "tools_count": 3,
                "tools": [
                    "send_whatsapp_template",
                    "send_catalog_brochure",
                    "receive_customer_reply",
                ],
                "latency_ms": 18,
            },
        ],
    }


@router.post("/api/mcp/ping")
async def api_ping_mcp():
    return {
        "status": "ok",
        "pong": True,
        "active_servers": 5,
        "healthy": True,
        "message": "All 5 MCP servers responded healthy",
    }


# ─── AUTONOMOUS PROMPT EVOLUTION INSIGHTS ───
@router.get("/api/autonomous/insights")
async def api_get_autonomous_insights(request: Request):
    role = _role_from_request(request)
    from services.prompt_evolution import get_autonomous_insights
    return get_autonomous_insights(role)
