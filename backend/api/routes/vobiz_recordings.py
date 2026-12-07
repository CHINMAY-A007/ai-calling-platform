"""Direct Vobiz Recording API — fetches recordings from Vobiz's cloud and streams them to the frontend.

Telecom-grade call recordings are stored on Vobiz with mixed AI and Human audio.
This module proxies the audio stream authenticated with X-Auth-ID and X-Auth-Token headers,
supporting HTTP 206 Range requests for seamless browser playback and scrubbing.
"""

from __future__ import annotations

import re
from typing import Optional
from pathlib import Path

import httpx
from fastapi import APIRouter, Request, HTTPException, Query, Depends
from fastapi.responses import Response, StreamingResponse
from loguru import logger

from core.auth import get_current_user_optional
from core.state import normalize_console_role
from core.webhook_security import is_allowed_recording_url
from config import settings

router = APIRouter(tags=["vobiz-recordings"])

VOBIZ_API_BASE = "https://api.vobiz.ai/api/v1"
VOBIZ_MEDIA_BASE = "https://media.vobiz.ai/v1"


def _vobiz_creds_for_role(role: str) -> tuple[str, str, str]:
    """Return (auth_id, auth_token, public_url) for the given role."""
    from core.vobiz_credentials import resolve_vobiz_credentials
    from core.state import get_state

    state = get_state(role)
    vobiz_config = state.get("vobiz", {})
    auth_id, auth_token, from_number, v_base = resolve_vobiz_credentials(role, vobiz_config)
    return auth_id or "", auth_token or "", v_base or getattr(settings, "vobiz_public_base_url", "") or ""


def _vobiz_creds_global() -> tuple[str, str]:
    """Return (auth_id, auth_token) from env-level config."""
    auth_id = (
        getattr(settings, "vobiz_sales_1_auth_id", "")
        or getattr(settings, "vobiz_auth_id", "")
        or ""
    ).strip()
    auth_token = (
        getattr(settings, "vobiz_sales_1_auth_token", "")
        or getattr(settings, "vobiz_auth_token", "")
        or ""
    ).strip()
    return auth_id, auth_token


def _all_vobiz_credentials() -> list[tuple[str, str]]:
    """Return list of distinct (auth_id, auth_token) tuples configured across roles."""
    pairs: list[tuple[str, str]] = []
    for aid, tok in (
        (getattr(settings, "vobiz_sales_1_auth_id", ""), getattr(settings, "vobiz_sales_1_auth_token", "")),
        (getattr(settings, "vobiz_auth_id", ""), getattr(settings, "vobiz_auth_token", "")),
        (getattr(settings, "vobiz_sales_2_auth_id", ""), getattr(settings, "vobiz_sales_2_auth_token", "")),
    ):
        aid_s = (aid or "").strip()
        tok_s = (tok or "").strip()
        if aid_s and tok_s and (aid_s, tok_s) not in pairs:
            pairs.append((aid_s, tok_s))
    return pairs


async def stream_vobiz_audio_url(
    recording_url: str,
    request: Request,
    auth_id: str = "",
    auth_token: str = "",
    filename: str = "recording.mp3",
) -> StreamingResponse:
    """Stream audio from a Vobiz recording URL directly to the browser.

    Handles authentication headers and passes HTTP 206 Range headers so the
    HTML5 audio player can play and scrub without errors.
    """
    # Host allowlist (report T2): only Vobiz hosts may be fetched with our
    # credentials; a stored attacker URL must never see them.
    if not is_allowed_recording_url(recording_url):
        logger.warning("Recording stream refused: URL host not allowlisted")
        raise HTTPException(400, "Recording URL host not allowed")

    cred_pairs = []
    if auth_id and auth_token:
        cred_pairs.append((auth_id, auth_token))
    for p in _all_vobiz_credentials():
        if p not in cred_pairs:
            cred_pairs.append(p)
    if not cred_pairs:
        cred_pairs.append(_vobiz_creds_global())

    range_header = request.headers.get("range")

    resp = None
    client = None
    last_status = 502
    for aid, tok in cred_pairs:
        if not aid or not tok:
            continue
        headers = {
            "X-Auth-ID": aid,
            "X-Auth-Token": tok,
        }
        if range_header:
            headers["Range"] = range_header

        try:
            # follow_redirects=False: a redirect target would receive these
            # credentials (report T2). Redirects are treated as a failure.
            client = httpx.AsyncClient(timeout=60.0, follow_redirects=False)
            candidate_resp = await client.send(
                client.build_request("GET", recording_url, headers=headers),
                stream=True,
            )
            if 300 <= candidate_resp.status_code < 400:
                await candidate_resp.aclose()
                await client.aclose()
                logger.warning("Recording stream refused redirect from Vobiz URL")
                raise HTTPException(502, "Recording server tried to redirect; refused")
            if candidate_resp.status_code in (401, 403):
                await candidate_resp.aclose()
                await client.aclose()
                last_status = candidate_resp.status_code
                continue
            resp = candidate_resp
            break
        except httpx.HTTPError as exc:
            if client:
                await client.aclose()
            raise HTTPException(502, f"Could not reach Vobiz recording server: {exc}")

    if resp is None:
        raise HTTPException(last_status, f"Recording not found or unauthorized on Vobiz ({last_status})")

    if resp.status_code >= 400:
        await resp.aclose()
        if client:
            await client.aclose()
        raise HTTPException(resp.status_code, f"Recording not found on Vobiz ({resp.status_code})")

    content_length = resp.headers.get("content-length")
    content_type = resp.headers.get("content-type") or "audio/mpeg"
    content_range = resp.headers.get("content-range")
    accept_ranges = resp.headers.get("accept-ranges", "bytes")

    disposition = "attachment" if request.query_params.get("download") == "1" else "inline"
    fn = request.query_params.get("filename") or filename

    response_headers = {
        "Content-Disposition": f'{disposition}; filename="{fn}"',
        "Cache-Control": "public, max-age=3600",
        "Accept-Ranges": accept_ranges,
    }
    if content_length:
        response_headers["Content-Length"] = content_length
    if content_range:
        response_headers["Content-Range"] = content_range

    async def stream_audio():
        try:
            async for chunk in resp.aiter_bytes(16384):
                yield chunk
        finally:
            await resp.aclose()
            await client.aclose()

    return StreamingResponse(
        stream_audio(),
        status_code=resp.status_code,
        media_type=content_type,
        headers=response_headers,
    )


async def find_vobiz_recording_url(
    call_uuid: str = "",
    to_phone: str = "",
    from_phone: str = "",
    auth_id: str = "",
    auth_token: str = "",
    started_at: str = "",
    retries: int = 4,
    retry_delay: float = 1.5,
) -> str | None:
    """Find the exact recording_url on Vobiz using fast targeted queries with retries.

    ``started_at`` is an ISO/SQL timestamp string for the call start time.
    When doing phone-number fallback searches (steps 2 & 3), we only accept a
    Vobiz recording whose ``add_time`` is within ±10 minutes of ``started_at``
    so that an old historical recording for the same phone number is never
    accidentally attached to a new call row.
    """
    import asyncio
    import time as _time
    from datetime import datetime, timezone, timedelta

    _IST = timezone(timedelta(hours=5, minutes=30))
    _PROXIMITY_SEC = 600  # ±10 minutes

    def _parse_vobiz_ts(ts_str: str) -> float | None:
        """Parse Vobiz add_time (e.g. '2026-09-23 15:35:30.386426+05:30') to epoch."""
        if not ts_str:
            return None
        try:
            # Strip microseconds + tz for simple parsing then re-attach IST
            s = str(ts_str).strip()
            # Handle '+05:30' or 'Z' suffix
            for fmt in ("%Y-%m-%d %H:%M:%S.%f%z", "%Y-%m-%d %H:%M:%S%z", "%Y-%m-%dT%H:%M:%S%z"):
                try:
                    return datetime.strptime(s, fmt).timestamp()
                except ValueError:
                    pass
            # Fallback: strip tz and treat as IST
            bare = s[:19]
            return datetime.strptime(bare, "%Y-%m-%d %H:%M:%S").replace(tzinfo=_IST).timestamp()
        except Exception:
            return None

    def _parse_call_ts(ts_str: str) -> float | None:
        if not ts_str:
            return None
        try:
            s = str(ts_str).strip()
            for fmt in ("%Y-%m-%d %H:%M:%S", "%Y-%m-%dT%H:%M:%S", "%Y-%m-%d %H:%M:%S.%f"):
                try:
                    return datetime.strptime(s[:len(fmt.replace('%Y','0000').replace('%m','00').replace('%d','00').replace('%H','00').replace('%M','00').replace('%S','00').replace('%f','000000'))], fmt).replace(tzinfo=_IST).timestamp()
                except ValueError:
                    pass
            return datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S").replace(tzinfo=_IST).timestamp()
        except Exception:
            return None

    call_epoch = _parse_call_ts(started_at) if started_at else None

    def _within_proximity(rec_obj: dict) -> bool:
        """Return True if rec_obj's add_time is within ±PROXIMITY_SEC of the call start."""
        if call_epoch is None:
            return True  # No timestamp constraint — accept (legacy behaviour)
        rec_ts = _parse_vobiz_ts(rec_obj.get("add_time", ""))
        if rec_ts is None:
            return True  # Can't determine — accept
        return abs(rec_ts - call_epoch) <= _PROXIMITY_SEC

    if not auth_id or not auth_token:
        auth_id, auth_token = _vobiz_creds_global()
    if not auth_id or not auth_token:
        return None

    headers = {
        "X-Auth-ID": auth_id,
        "X-Auth-Token": auth_token,
        "Content-Type": "application/json",
    }

    for attempt in range(max(1, retries)):
        async with httpx.AsyncClient(timeout=15.0) as client:
            # 1. Search by call_uuid directly — always authoritative, no proximity check needed
            if call_uuid and call_uuid != "phone":
                try:
                    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Recording/?call_uuid={call_uuid}&limit=1"
                    resp = await client.get(url, headers=headers)
                    if resp.status_code == 200:
                        data = resp.json()
                        objects = data.get("objects") or []
                        if objects and objects[0].get("recording_url"):
                            return objects[0]["recording_url"]
                except Exception as exc:
                    logger.debug("Vobiz search by call_uuid failed (attempt {}): {}", attempt + 1, exc)

            # 2. Search by destination phone number — enforce timestamp proximity
            if to_phone:
                to_digits = re.sub(r"\D", "", to_phone)
                for search_num in (to_digits, to_digits[-10:] if len(to_digits) >= 10 else to_digits):
                    if not search_num:
                        continue
                    try:
                        url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Recording/?to_number={search_num}&limit=5"
                        resp = await client.get(url, headers=headers)
                        if resp.status_code == 200:
                            data = resp.json()
                            objects = data.get("objects") or []
                            for obj in objects:
                                if obj.get("recording_url") and _within_proximity(obj):
                                    return obj["recording_url"]
                    except Exception as exc:
                        logger.debug("Vobiz search by to_number failed (attempt {}): {}", attempt + 1, exc)

            # 3. Search by source phone number (for incoming calls) — enforce proximity
            if from_phone:
                from_digits = re.sub(r"\D", "", from_phone)
                for search_num in (from_digits, from_digits[-10:] if len(from_digits) >= 10 else from_digits):
                    if not search_num:
                        continue
                    try:
                        url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Recording/?from_number={search_num}&limit=5"
                        resp = await client.get(url, headers=headers)
                        if resp.status_code == 200:
                            data = resp.json()
                            objects = data.get("objects") or []
                            for obj in objects:
                                if obj.get("recording_url") and _within_proximity(obj):
                                    return obj["recording_url"]
                    except Exception as exc:
                        logger.debug("Vobiz search by from_number failed (attempt {}): {}", attempt + 1, exc)

        if attempt < retries - 1:
            wait_s = retry_delay * (attempt + 1)
            logger.info("Vobiz recording not ready yet (attempt {}/{}), retrying in {:.1f}s...", attempt + 1, retries, wait_s)
            await asyncio.sleep(wait_s)

    return None


@router.get("/api/vobiz/recordings")
async def list_vobiz_recordings(
    request: Request,
    role: Optional[str] = None,
    offset: int = 0,
    limit: int = 20,
    _user: dict = Depends(get_current_user_optional),
):
    """Fetch paginated recordings directly from Vobiz's Recording API.

    Returns Vobiz recording objects with our enriched fields (matched lead, etc.).
    """
    auth_id, auth_token = _vobiz_creds_global()
    if not auth_id or not auth_token:
        raise HTTPException(400, "Vobiz credentials not configured")

    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Recording/?limit={limit}&offset={offset}"
    headers = {
        "X-Auth-ID": auth_id,
        "X-Auth-Token": auth_token,
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.get(url, headers=headers)
        if resp.status_code >= 400:
            logger.warning("Vobiz recordings API error: {} {}", resp.status_code, resp.text[:200])
            raise HTTPException(resp.status_code, f"Vobiz API error: {resp.text[:200]}")
        data = resp.json()
    except httpx.HTTPError as exc:
        raise HTTPException(502, f"Could not reach Vobiz API: {exc}")

    objects = data.get("objects", [])
    total = data.get("meta", {}).get("total_count", 0)

    enriched = []
    for rec in objects:
        call_uuid = rec.get("call_uuid", "")
        matched = await _match_recording_to_call(call_uuid)
        rec_id = rec.get("recording_id", "")
        enriched.append({
            "recording_id": rec_id,
            "call_uuid": call_uuid,
            "recording_url": rec.get("recording_url", ""),
            "stream_url": f"/api/vobiz/recordings/{rec_id}/stream" if rec_id else "",
            "from_number": rec.get("from_number", ""),
            "to_number": rec.get("to_number", ""),
            "duration_ms": rec.get("recording_duration_ms", "0"),
            "rounded_duration": rec.get("rounded_recording_duration", 0),
            "format": rec.get("recording_format", "mp3"),
            "recorded_at": rec.get("add_time", ""),
            "call_type": matched.get("call_type", ""),
            "callee_name": matched.get("callee_name", ""),
            "status": matched.get("status", ""),
            "disposition": matched.get("disposition", ""),
            "summary": matched.get("summary", ""),
            "role": matched.get("role", ""),
        })

    return {
        "recordings": enriched,
        "total": total,
        "offset": offset,
        "limit": limit,
    }


@router.get("/api/vobiz/recordings/{recording_id}/stream")
async def stream_vobiz_recording(recording_id: str, request: Request):
    """Proxy a Vobiz recording directly from Vobiz Cloud to the browser.
    Tries .wav first (Vobiz stores most recordings as WAV), then .mp3.
    Always streams from Vobiz Cloud — never local files.
    """
    clean_id = re.sub(r"\.(mp3|wav)$", "", str(recording_id).strip(), flags=re.IGNORECASE)
    cred_pairs = _all_vobiz_credentials()
    if not cred_pairs:
        g_aid, g_tok = _vobiz_creds_global()
        if g_aid and g_tok:
            cred_pairs.append((g_aid, g_tok))
    if not cred_pairs:
        raise HTTPException(400, "Vobiz credentials not configured")

    range_header = request.headers.get("range")
    last_status = 404

    # Try all credential pairs across WAV and MP3 extensions
    for auth_id, auth_token in cred_pairs:
        headers = {"X-Auth-ID": auth_id, "X-Auth-Token": auth_token}
        if range_header:
            headers["Range"] = range_header

        for ext in ("wav", "mp3"):
            recording_url = f"{VOBIZ_MEDIA_BASE}/Account/{auth_id}/Recording/{clean_id}.{ext}"
            try:
                client = httpx.AsyncClient(timeout=60.0, follow_redirects=True)
                resp = await client.send(
                    client.build_request("GET", recording_url, headers=headers),
                    stream=True,
                )
            except httpx.HTTPError:
                continue

            if resp.status_code >= 400:
                await resp.aclose()
                await client.aclose()
                last_status = resp.status_code
                continue

            # Success — stream it
            content_length = resp.headers.get("content-length")
            content_type = resp.headers.get("content-type") or ("audio/wav" if ext == "wav" else "audio/mpeg")
            content_range = resp.headers.get("content-range")
            accept_ranges = resp.headers.get("accept-ranges", "bytes")

            disposition = "attachment" if request.query_params.get("download") == "1" else "inline"
            fn = request.query_params.get("filename") or f"{clean_id}.{ext}"

            response_headers = {
                "Content-Disposition": f'{disposition}; filename="{fn}"',
                "Cache-Control": "public, max-age=3600",
                "Accept-Ranges": accept_ranges,
            }
            if content_length:
                response_headers["Content-Length"] = content_length
            if content_range:
                response_headers["Content-Range"] = content_range

            async def stream_audio():
                try:
                    async for chunk in resp.aiter_bytes(16384):
                        yield chunk
                finally:
                    await resp.aclose()
                    await client.aclose()

            return StreamingResponse(
                stream_audio(),
                status_code=resp.status_code,
                media_type=content_type,
                headers=response_headers,
            )

    raise HTTPException(last_status, f"Recording {recording_id} not found on Vobiz")






@router.get("/api/vobiz/recordings/lookup/{call_uuid}/stream")
async def stream_vobiz_recording_by_uuid(call_uuid: str, request: Request):
    """Look up a recording by call_uuid (or camp_id) and stream it directly from Vobiz Cloud.
    Always streams from Vobiz Cloud only — never local files.
    """
    auth_id, auth_token = _vobiz_creds_global()
    if not auth_id or not auth_token:
        raise HTTPException(400, "Vobiz credentials not configured")

    from_number = (request.query_params.get("from") or "").strip()
    to_number = (request.query_params.get("to") or "").strip()

    actual_uuid = await _resolve_call_uuid_from_camp_id(call_uuid) or (call_uuid if call_uuid != "phone" else "")

    # 1. Primary: Check if DB already has the canonical Vobiz Cloud URL
    started_at = ""
    try:
        from core.storage import _get_conn
        conn = _get_conn()
        row = conn.execute(
            "SELECT started_at, recording_url FROM manual_calls WHERE vobiz_call_uuid = %s OR camp_id = %s LIMIT 1",
            (actual_uuid or call_uuid, actual_uuid or call_uuid),
        ).fetchone()
        if not row:
            row = conn.execute(
                "SELECT started_at, recording_url FROM incoming_calls WHERE vobiz_call_uuid = %s OR camp_id = %s LIMIT 1",
                (actual_uuid or call_uuid, actual_uuid or call_uuid),
            ).fetchone()
        if not row:
            row = conn.execute(
                "SELECT updated_at as started_at, recording_url FROM leads WHERE _call_id = %s OR _log_id = %s LIMIT 1",
                (actual_uuid or call_uuid, actual_uuid or call_uuid),
            ).fetchone()
        if row:
            if row.get("started_at"):
                started_at = str(row["started_at"])
            rec_db_url = (row.get("recording_url") or "").strip()
            if rec_db_url and "media.vobiz.ai" in rec_db_url:
                # Stream directly from Vobiz cloud
                return await stream_vobiz_audio_url(
                    recording_url=rec_db_url,
                    request=request,
                    auth_id=auth_id,
                    auth_token=auth_token,
                    filename=f"recording_{actual_uuid or 'call'}.mp3",
                )
    except Exception as exc:
        logger.debug("DB recording lookup check failed: {}", exc)

    # 2. Query Vobiz Cloud directly via Vobiz REST API (with 4 retries)
    recording_url = await find_vobiz_recording_url(
        call_uuid=actual_uuid,
        to_phone=to_number,
        from_phone=from_number,
        auth_id=auth_id,
        auth_token=auth_token,
        started_at=started_at,
        retries=4,
        retry_delay=1.5,
    )

    if recording_url:
        # Cache recording URL in DB so subsequent playback hits cache directly
        try:
            from core.storage import _get_conn
            conn = _get_conn()
            if actual_uuid:
                conn.execute(
                    "UPDATE manual_calls SET recording_url = %s WHERE vobiz_call_uuid = %s OR camp_id = %s",
                    (recording_url, actual_uuid, actual_uuid),
                )
                conn.execute(
                    "UPDATE incoming_calls SET recording_url = %s WHERE vobiz_call_uuid = %s OR camp_id = %s",
                    (recording_url, actual_uuid, actual_uuid),
                )
                conn.execute(
                    "UPDATE leads SET recording_url = %s WHERE _call_id = %s OR _log_id = %s",
                    (recording_url, actual_uuid, actual_uuid),
                )
            if call_uuid and call_uuid != actual_uuid:
                conn.execute(
                    "UPDATE manual_calls SET recording_url = %s WHERE vobiz_call_uuid = %s OR camp_id = %s",
                    (recording_url, call_uuid, call_uuid),
                )
                conn.execute(
                    "UPDATE incoming_calls SET recording_url = %s WHERE vobiz_call_uuid = %s OR camp_id = %s",
                    (recording_url, call_uuid, call_uuid),
                )
                conn.execute(
                    "UPDATE leads SET recording_url = %s WHERE _call_id = %s OR _log_id = %s",
                    (recording_url, call_uuid, call_uuid),
                )
        except Exception as _c_err:
            logger.debug("Failed to cache recording_url to DB: {}", _c_err)

        return await stream_vobiz_audio_url(
            recording_url=recording_url,
            request=request,
            auth_id=auth_id,
            auth_token=auth_token,
            filename=f"recording_{actual_uuid or 'call'}.mp3",
        )

    raise HTTPException(404, "No recording found for this call on Vobiz")


def resolve_vobiz_recording_url(call_uuid: str, from_number: str = "", to_number: str = "") -> str | None:
    """Return the Vobiz recording proxy URL for a call_uuid, or None."""
    auth_id, auth_token = _vobiz_creds_global()
    if not auth_id or not auth_token:
        return None
    if call_uuid or from_number or to_number:
        return f"/api/vobiz/recordings/lookup/{call_uuid or 'phone'}/stream?from={from_number}&to={to_number}"
    return None


async def _resolve_camp_id_from_call_uuid(call_uuid: str) -> str | None:
    """Find camp_id / log_id by Vobiz call_uuid."""
    if not call_uuid:
        return None
    try:
        from core.storage import _get_conn
        conn = _get_conn()
        row = conn.execute(
            "SELECT camp_id, log_id FROM manual_calls WHERE vobiz_call_uuid = %s OR camp_id = %s OR log_id = %s LIMIT 1",
            (call_uuid, call_uuid, call_uuid),
        ).fetchone()
        if row:
            return row.get("camp_id") or row.get("log_id")

        row = conn.execute(
            "SELECT camp_id, log_id FROM incoming_calls WHERE vobiz_call_uuid = %s OR camp_id = %s OR log_id = %s LIMIT 1",
            (call_uuid, call_uuid, call_uuid),
        ).fetchone()
        if row:
            return row.get("camp_id") or row.get("log_id")

        row = conn.execute(
            "SELECT _log_id, _call_id FROM leads WHERE _call_id = %s OR _log_id = %s LIMIT 1",
            (call_uuid, call_uuid),
        ).fetchone()
        if row:
            return row.get("_log_id") or row.get("_call_id")
    except Exception:
        pass
    return None


async def _resolve_call_uuid_from_camp_id(camp_id: str) -> str | None:
    """Try to find the actual Vobiz call_uuid from our DB by camp_id or log_id."""
    if not camp_id:
        return None
    try:
        from core.storage import _get_conn
        conn = _get_conn()
        row = conn.execute(
            "SELECT vobiz_call_uuid, log_id FROM manual_calls WHERE camp_id = %s OR log_id = %s",
            (camp_id, camp_id),
        ).fetchone()
        if row:
            if row.get("vobiz_call_uuid"):
                return row["vobiz_call_uuid"]
            if row.get("log_id"):
                return row["log_id"]

        row = conn.execute(
            "SELECT vobiz_call_uuid, log_id FROM incoming_calls WHERE camp_id = %s OR log_id = %s",
            (camp_id, camp_id),
        ).fetchone()
        if row:
            if row.get("vobiz_call_uuid"):
                return row["vobiz_call_uuid"]
            if row.get("log_id"):
                return row["log_id"]

        row = conn.execute(
            "SELECT _call_id, _log_id FROM leads WHERE _log_id = %s OR _call_id = %s",
            (camp_id, camp_id),
        ).fetchone()
        if row:
            if row.get("_call_id"):
                return row["_call_id"]
    except Exception:
        pass
    return None



async def _match_recording_to_call(call_uuid: str) -> dict:
    """Match a Vobiz call_uuid to our manual_calls, incoming_calls, or leads table."""
    if not call_uuid:
        return {}
    try:
        from core.storage import _get_conn
        conn = _get_conn()

        row = conn.execute(
            "SELECT role, callee_name, status, disposition, summary FROM manual_calls WHERE vobiz_call_uuid = %s OR camp_id LIKE %s LIMIT 1",
            (call_uuid, f"%{call_uuid}%"),
        ).fetchone()
        if row:
            return {
                "call_type": "manual",
                "callee_name": row.get("callee_name", ""),
                "status": row.get("status", ""),
                "disposition": row.get("disposition", ""),
                "summary": row.get("summary", ""),
                "role": row.get("role", ""),
            }

        row = conn.execute(
            "SELECT role, caller_name, status, disposition, summary FROM incoming_calls WHERE vobiz_call_uuid = %s OR camp_id LIKE %s LIMIT 1",
            (call_uuid, f"%{call_uuid}%"),
        ).fetchone()
        if row:
            return {
                "call_type": "incoming",
                "callee_name": row.get("caller_name", ""),
                "status": row.get("status", ""),
                "disposition": row.get("disposition", ""),
                "summary": row.get("summary", ""),
                "role": row.get("role", ""),
            }

        row = conn.execute(
            "SELECT role, name, status, analysis FROM leads WHERE _call_id = %s LIMIT 1",
            (call_uuid,),
        ).fetchone()
        if row:
            import json
            analysis = {}
            try:
                analysis = json.loads(row.get("analysis") or "{}")
            except Exception:
                pass
            return {
                "call_type": "campaign",
                "callee_name": row.get("name", ""),
                "status": row.get("status", ""),
                "disposition": analysis.get("disposition", ""),
                "summary": analysis.get("summary", ""),
                "role": row.get("role", ""),
            }
    except Exception as exc:
        logger.debug("Recording match query failed for call_uuid={}: {}", call_uuid, exc)
    return {}

