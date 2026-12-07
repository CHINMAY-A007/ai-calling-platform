"""Vobiz answer URL + incoming call webhook + media WebSocket."""

from __future__ import annotations

import re
import asyncio
import ipaddress
from collections import deque
from typing import Optional
from urllib.parse import quote, urlparse

from fastapi import APIRouter, HTTPException, Request, Response, WebSocket
from fastapi.responses import StreamingResponse
from loguru import logger

from config import settings
from core.webhook_security import (
    is_allowed_recording_url,
    mint_stream_token,
    sanitize_camp_id,
    verify_stream_token,
    verify_vobiz_webhook,
    vobiz_webhook_secret_configured,
)
from core.outbound_numbers import build_phone_to_role_map
from core.state import (
    role_has_active_vobiz_call,
    _CAMPAIGN_DATA,
    _ACTIVE_VOBIZ_CALLS_BY_ROLE,
    acquire_vobiz_call_slot,
    release_vobiz_call_slot,
    acquire_incoming_call_slot,
    release_incoming_call_slot,
    acquire_outgoing_call_slot,
    release_outgoing_call_slot,
    can_accept_incoming_call,
    can_start_outgoing_call,
    is_system_at_call_capacity,
    acquire_phone_slot,
    release_phone_slot,
    get_state,
    normalize_console_role,
    parse_manual_camp_role_suffix,
)
from core.storage import find_lead_by_phone, insert_incoming_call
from services.vobiz_bridge import (
    build_answer_xml,
    build_busy_message_xml,
    build_incoming_stream_xml,
    handle_vobiz_ws_live,
    register_call_uuid,
)

router = APIRouter(tags=["vobiz"])

VOBIZ_API_BASE = "https://api.vobiz.ai/api/v1"
VOBIZ_MEDIA_BASE = "https://media.vobiz.ai/v1"

_SEEN_WS_CAMP_IDS: set[str] = set()
_SEEN_WS_ORDER: deque[str] = deque()
_SEEN_WS_MAX = 500


def _mark_ws_seen(camp_id: str) -> None:
    if not camp_id:
        return
    if camp_id not in _SEEN_WS_CAMP_IDS:
        _SEEN_WS_CAMP_IDS.add(camp_id)
        _SEEN_WS_ORDER.append(camp_id)
        while len(_SEEN_WS_CAMP_IDS) > _SEEN_WS_MAX and _SEEN_WS_ORDER:
            old = _SEEN_WS_ORDER.popleft()
            _SEEN_WS_CAMP_IDS.discard(old)


async def _watch_ws_connect(camp_id: str, xml_content: str, delay_sec: float = 5.0) -> None:
    await asyncio.sleep(delay_sec)
    if camp_id and camp_id not in _SEEN_WS_CAMP_IDS:
        logger.warning(
            "Vobiz WS watchdog: no /ws/vobiz connection received within {:.0f}s for camp_id={} xml={}",
            delay_sec,
            camp_id,
            xml_content,
        )


def _is_local_or_private_host(host: str) -> bool:
    h = (host or "").strip().lower().strip("[]")
    if not h or h in ("localhost", "localhost.localdomain"):
        return True
    try:
        ip = ipaddress.ip_address(h)
        return ip.is_loopback or ip.is_private or ip.is_link_local
    except ValueError:
        return False


def _build_vobiz_ws_base(wss_base: str, use_ws: bool = False) -> str:
    raw = (wss_base or "").strip().rstrip("/")
    if not raw:
        return ""
    parsed = urlparse(raw)
    scheme = (parsed.scheme or "").lower()
    netloc = parsed.netloc
    path = parsed.path.rstrip("/")
    if not netloc:
        return raw.replace("https://", "wss://").replace("http://", "ws://")

    if use_ws:
        return f"ws://{netloc}{path}"
    if scheme in ("https", "wss"):
        return f"wss://{netloc}{path}"
    if scheme in ("http", "ws"):
        if _is_local_or_private_host(parsed.hostname or ""):
            return f"ws://{netloc}{path}"
        logger.warning(
            "Upgraded public stream base {} from http/ws to wss (Vobiz requires wss:// in production)",
            raw,
        )
        return f"wss://{netloc}{path}"
    return f"wss://{netloc}{path}"


def _build_busy_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Response><Reject reason="busy"/></Response>'
    )


async def _vobiz_answer_impl(
    camp_id: Optional[str] = None,
    role: Optional[str] = None,
    request: Optional[Request] = None,
    campaign_id: Optional[str] = None,
) -> Response:
    normalized_role = normalize_console_role(role) if role else None
    if not campaign_id and request is not None:
        try:
            campaign_id = (request.query_params.get("campaign_id") or "").strip() or None
        except Exception:
            campaign_id = None
    if camp_id and campaign_id and (camp_id not in _CAMPAIGN_DATA or not _CAMPAIGN_DATA[camp_id].get("_campaign_id")):
        try:
            from core.storage import get_campaign_state_sync
            camp_cfg = get_campaign_state_sync(campaign_id)
            if camp_cfg:
                entry = _CAMPAIGN_DATA.setdefault(camp_id, {"_role": normalized_role or camp_cfg.get("role") or "sales_1"})
                entry.update({
                    "_campaign_id": campaign_id,
                    "campaign_id": campaign_id,
                    "prompt": (camp_cfg.get("prompt") or entry.get("prompt") or "").strip(),
                    "rag": (camp_cfg.get("rag") or entry.get("rag") or "").strip(),
                    "greeting_text": (camp_cfg.get("greeting_text") or entry.get("greeting_text") or "").strip(),
                    "inbound_greeting_template": (camp_cfg.get("inbound_greeting_template") or "").strip(),
                    "_voice": (camp_cfg.get("voice_name") or "").strip(),
                    "_language_code": (camp_cfg.get("language") or "en-IN").strip(),
                    "_custom_variables": camp_cfg.get("custom_variables") or {},
                })
        except Exception as _hyd_err:
            logger.debug("Campaign hydration skipped in answer for {}: {}", campaign_id, _hyd_err)

    # If camp_id is in _CAMPAIGN_DATA, WE initiated this call (manual or campaign).
    # The slot was already acquired by the campaign worker before dial — skip the
    # busy check so the campaign's own answer URL doesn't block its own call.
    known_call = bool(camp_id and camp_id in _CAMPAIGN_DATA)

    is_busy = False
    if normalized_role and not known_call:
        if role_has_active_vobiz_call(normalized_role):
            is_busy = True

    if is_busy:
        return Response(content=_build_busy_xml(), media_type="application/xml")

    role_base = None
    if camp_id and camp_id in _CAMPAIGN_DATA:
        camp_role = _CAMPAIGN_DATA[camp_id].get("_role")
        if camp_role:
            state = get_state(camp_role)
            role_base = state.get("vobiz", {}).get("public_url")
    elif normalized_role:
        try:
            state = get_state(normalized_role)
            role_base = state.get("vobiz", {}).get("public_url")
        except Exception:
            role_base = None

    # Resolve the stream (WebSocket) base URL.
    # Priority: explicit stream URL > request Host header (auto-detect) > server_url > public callback URL.
    explicit_stream = (settings.vobiz_stream_public_base_url or "").strip().rstrip("/")
    wss_base = explicit_stream
    if not wss_base and request is not None:
        try:
            host_header = request.headers.get("host", "")
            if host_header:
                scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
                wss_base = f"{scheme}://{host_header}"
        except Exception:
            pass
    if not wss_base:
        wss_base = settings.server_url.rstrip("/")
    if not wss_base:
        wss_base = (role_base or settings.vobiz_public_base_url or "").rstrip("/")

    use_ws = False
    if request is not None:
        try:
            use_ws = request.query_params.get("use_ws", "").strip().lower() in ("1", "true", "yes")
        except Exception:
            pass

    wss_url = _build_vobiz_ws_base(wss_base, use_ws=use_ws) + "/ws/vobiz"

    params = []
    agent_id = None
    resolved_manual_role = None
    if camp_id:
        params.append(f"camp_id={camp_id}")
        if camp_id in _CAMPAIGN_DATA:
            agent_id = _CAMPAIGN_DATA[camp_id].get("_agent_id")
            c_name = (_CAMPAIGN_DATA[camp_id].get("name") or "").strip()
            if c_name and c_name.lower() not in ("unknown", "none", "null", ""):
                params.append(f"lead_name={quote(c_name, safe='')}")
        elif camp_id.startswith("sandbox-"):
            parts = camp_id.split("-")
            if len(parts) >= 2:
                agent_id = parts[1]

    if agent_id:
        params.append(f"agent_id={agent_id}")

    if camp_id and str(camp_id).startswith("manual_"):
        suffix = str(camp_id)[len("manual_") :]
        mr, _ = parse_manual_camp_role_suffix(suffix)
        if mr:
            resolved_manual_role = mr
    elif normalized_role:
        resolved_manual_role = normalized_role

    if resolved_manual_role:
        params.append(f"manual_role={quote(resolved_manual_role, safe='')}")

    if use_ws:
        params.append("use_ws=true")

    # Authenticate the media WebSocket: mint a short-lived HMAC token bound to
    # this call (verified in the /ws/vobiz endpoint before accepting).
    _st, _se = mint_stream_token(camp_id or "", agent_id or "")
    params.append(f"st={_st}")
    params.append(f"se={_se}")

    if params:
        wss_url += "?" + "&".join(params)

    if wss_base and (
        "trycloudflare.com" in wss_base
        or "trycloudflare.dev" in wss_base
        or "cfargotunnel.com" in wss_base
    ):
        logger.info(
            "Vobiz <Stream> URL uses a Cloudflare quick tunnel ({}…) — note that quick-tunnel URLs change on container restart.",
            wss_base.split("//")[-1][:48],
        )

    if request is not None:
        try:
            logger.info(
                "Vobiz answer: method={} qs={}",
                request.method, dict(request.query_params),
            )
        except Exception:
            pass

    logger.info(
        "Vobiz answer: camp={} role={} wss_url={}",
        camp_id,
        normalized_role,
        wss_url,
    )
    # Greeting source selection:
    #   * GEMINI_LIVE_FIRST_OPENING on  → Gemini Live speaks the greeting itself
    #     (single consistent voice). No <Speak>, no recorded PCM.
    #   * A pre-recorded greeting PCM was primed (generated from Gemini 3.1
    #     Flash) → play that PCM on the media leg, skip Vobiz TTS <Speak>, and
    #     tell Gemini the greeting was already spoken so it doesn't repeat it.
    #   * Otherwise → speak the role greeting instantly via Vobiz TTS <Speak>
    #     (zero Gemini latency) and tell Gemini not to repeat it.
    greeting_text = ""
    play_url = ""
    try:
        gemini_first = bool(settings.gemini_live_first_opening)
    except Exception:
        gemini_first = False

    opening_primed = bool(
        camp_id and camp_id in _CAMPAIGN_DATA and _CAMPAIGN_DATA[camp_id].get("opening_pcm")
    )
    if opening_primed:
        # A pre-recorded greeting exists -> the WS bridge streams it to the
        # caller first (Vobiz treats <Stream> as terminal, so a <Play>/<Speak>
        # after it never executes). Take precedence over Gemini-first so the
        # recorded greeting actually plays.
        _CAMPAIGN_DATA[camp_id]["_greeting_spoken"] = True
        _CAMPAIGN_DATA[camp_id]["_greeting_spoken_by_xml"] = True
        logger.info("Vobiz answer: pre-recorded greeting will play for camp_id={}", camp_id)
    elif gemini_first and camp_id and camp_id in _CAMPAIGN_DATA:
        # No recording -> the model speaks the greeting via the first-turn kick.
        _CAMPAIGN_DATA[camp_id]["_greeting_spoken"] = True
        _CAMPAIGN_DATA[camp_id]["_greeting_spoken_by_xml"] = False
    elif camp_id and camp_id in _CAMPAIGN_DATA:
        # Last-resort Vobiz TTS <Speak> (best-effort).
        try:
            from core.state import resolved_greeting_text

            g_role = normalized_role or resolved_manual_role or "sales_1"
            greeting_text = (
                (_CAMPAIGN_DATA.get(camp_id, {}).get("greeting_text") or "").strip()
                or resolved_greeting_text(g_role)
            )
            _CAMPAIGN_DATA[camp_id]["_greeting_spoken"] = True
            _CAMPAIGN_DATA[camp_id]["_greeting_spoken_by_xml"] = True
        except Exception as ge:
            logger.warning("Failed to resolve greeting for role={}: {}", normalized_role, ge)

    rec_callback_url = ""
    public_base = (
        (settings.vobiz_public_base_url or "").rstrip("/")
        or (role_base or "").rstrip("/")
        or (f"{request.url.scheme}://{request.headers.get('host')}" if request and request.headers.get("host") else "")
    )
    if public_base:
        if camp_id:
            rec_callback_url = f"{public_base}/vobiz/recording-callback?camp_id={camp_id}"
        elif normalized_role:
            rec_callback_url = f"{public_base}/vobiz/recording-callback?role={normalized_role}"

    xml_content = build_answer_xml(
        wss_url,
        greeting_text=greeting_text,
        play_url=play_url,
        status_callback_url=(
            (settings.vobiz_public_base_url or "").rstrip("/") + "/vobiz/stream-status"
            if settings.vobiz_public_base_url
            else ""
        ),
        recording_callback_url=rec_callback_url,
    )
    logger.info("Vobiz answer returned XML: {}", xml_content)

    call_uuid = ""
    if request is not None:
        try:
            form = await request.form()
            call_uuid = str(form.get("CallUUID") or form.get("RequestUUID") or "").strip()
        except Exception:
            pass
        if not call_uuid:
            call_uuid = str(request.query_params.get("CallUUID") or request.query_params.get("RequestUUID") or "").strip()

    if call_uuid:
        asyncio.create_task(_start_vobiz_call_recording(call_uuid, camp_id or ""))
    if camp_id:
        asyncio.create_task(_watch_ws_connect(camp_id, xml_content))

    return Response(
        content=xml_content,
        media_type="application/xml",
    )


async def _start_vobiz_call_recording(call_uuid: str, camp_id: str = ""):
    """Call Vobiz REST API to explicitly start recording this call in stereo on Vobiz cloud."""
    if not call_uuid:
        return
    import httpx
    try:
        from api.routes.vobiz_recordings import _vobiz_creds_global
        auth_id, auth_token = _vobiz_creds_global()
        if not auth_id or not auth_token:
            return
        rec_callback = ""
        if settings.vobiz_public_base_url and camp_id:
            rec_callback = f"{settings.vobiz_public_base_url.rstrip('/')}/vobiz/recording-callback?camp_id={camp_id}"
        payload = {
            "time_limit": 14400,
            "file_format": (__import__("os").getenv("VOBIZ_RECORDING_FORMAT", "wav") or "wav"),
            "record_channel_type": "stereo",
        }
        if rec_callback:
            payload["callback_url"] = rec_callback
        headers = {
            "X-Auth-ID": auth_id,
            "X-Auth-Token": auth_token,
            "Content-Type": "application/json",
        }
        url = f"https://api.vobiz.ai/api/v1/Account/{auth_id}/Call/{call_uuid}/Record/"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            logger.info("Vobiz start recording API for uuid={}: status={} body={}", call_uuid, resp.status_code, resp.text[:150])
    except Exception as exc:
        logger.warning("Vobiz start recording API failed for uuid={}: {}", call_uuid, exc)



@router.post("/vobiz/answer")
async def vobiz_answer_post(request: Request, camp_id: Optional[str] = None, role: Optional[str] = None, campaign_id: Optional[str] = None):
    return await _vobiz_answer_impl(camp_id=camp_id, role=role, request=request, campaign_id=campaign_id)


@router.get("/vobiz/answer")
async def vobiz_answer_get(request: Request, camp_id: Optional[str] = None, role: Optional[str] = None, campaign_id: Optional[str] = None):
    return await _vobiz_answer_impl(camp_id=camp_id, role=role, request=request, campaign_id=campaign_id)


@router.websocket("/ws/vobiz")
async def vobiz_ws_endpoint(
    websocket: WebSocket,
    camp_id: Optional[str] = None,
    agent_id: Optional[str] = None,
    manual_role: Optional[str] = None,
    lead_name: Optional[str] = None,
):
    logger.info(
        "Vobiz WS connect: camp_id={} agent_id={} manual_role={} lead_name={}",
        camp_id, agent_id, manual_role, lead_name,
    )
    # Authenticate before accepting: the stream token is minted into the
    # <Stream> URL when we answer the call, bound to this camp_id/agent_id and
    # valid for 120s. Without it anyone could open Gemini Live sessions on our
    # key and steer the agent (report T3).
    _st = websocket.query_params.get("st")
    _se = websocket.query_params.get("se")
    if not verify_stream_token(_st, camp_id or "", agent_id or "", _se):
        logger.warning(
            "Rejected unauthenticated /ws/vobiz connection: camp_id={} agent_id={}",
            camp_id, agent_id,
        )
        await websocket.close(code=4403)
        return
    if camp_id:
        _mark_ws_seen(camp_id)
        if camp_id in _CAMPAIGN_DATA:
            _CAMPAIGN_DATA[camp_id]["_ws_connected"] = True
    await handle_vobiz_ws_live(
        websocket,
        camp_id=camp_id,
        agent_id=agent_id,
        manual_role=manual_role,
        lead_name=lead_name,
    )


@router.post("/vobiz/incoming")
@router.get("/vobiz/incoming")
async def vobiz_incoming(request: Request):
    """
    Vobiz Application answer URL for incoming calls.
    Called when someone dials one of our phone numbers.
    """
    # Verify the inbound webhook shared secret when configured (report T4).
    # Constant-time compare; the Vobiz account auth token is NOT accepted as a
    # webhook credential, and a missing token no longer skips the check.
    if vobiz_webhook_secret_configured():
        if not verify_vobiz_webhook(request):
            logger.warning("Inbound webhook authentication failed: invalid or missing token")
            return Response(
                content='<?xml version="1.0" encoding="UTF-8"?><Response><Reject reason="busy"/></Response>',
                media_type="application/xml",
                status_code=401,
            )
    else:
        logger.warning(
            "VOBIZ_WEBHOOK_SECRET not configured: /vobiz/incoming is unauthenticated"
        )

    # Check global combined concurrency limit (3 calls) & inbound limit (1 call)
    from core.state import can_accept_incoming_call, is_system_at_call_capacity
    if not can_accept_incoming_call():
        logger.info("System at full incoming or combined capacity. Playing polite busy message and hanging up.")
        return Response(
            content=(
                '<?xml version="1.0" encoding="UTF-8"?>\n'
                '<Response>\n'
                '    <Speak voice="woman" language="en-IN">'
                'Thank you for calling. All our agents are currently busy assisting other callers. '
                'Please call back shortly. Have a good day.'
                '</Speak>\n'
                '    <Hangup/>\n'
                '</Response>'
            ),
            media_type="application/xml",
        )

    try:
        form = await request.form()
    except Exception:
        form = {}
    from_num = str(form.get("From") or form.get("from") or request.query_params.get("From", "")).strip()
    to_num = str(form.get("To") or form.get("to") or request.query_params.get("To", "")).strip()
    caller_id = str(form.get("CallUUID") or "").strip()

    logger.info("Vobiz incoming call: CallUUID={} From={} To={}", caller_id, from_num, to_num)

    # Determine role from the dialed number
    phone_map = build_phone_to_role_map()
    to_digits = re.sub(r"\D", "", to_num)
    role = phone_map.get(to_digits, "")

    if not role:
        logger.warning("Incoming call to unknown number To={} (digits={})", to_num, to_digits)
        return Response(
            content=build_busy_message_xml(
                "માફ કરશો, આ નંબર ઓળખાયો નથી. કૃપા કરીને પછીથી ફરી પ્રયાસ કરો. Sorry, this number is not recognized."
            ),
            media_type="application/xml",
        )

    role = normalize_console_role(role)
    logger.info("Incoming call routed to role={} (dialed number {})", role, to_num)

    # Look up caller as a known lead — try the resolved role first, then cross-role
    lead = await find_lead_by_phone(role, from_num)
    if not lead:
        for alt_role in ("sales_1", "sales_2"):
            if alt_role == role:
                continue
            lead = await find_lead_by_phone(alt_role, from_num)
            if lead:
                role = alt_role
                logger.info("Incoming call matched to role={} from cross-role lead lookup", role)
                break
    lead_name = (lead or {}).get("name", "") if lead else ""

    # Build WebSocket URL with incoming camp_id format
    from_digits = re.sub(r"\D", "", from_num) if from_num else "unknown"

    # Only a genuinely in-progress call should queue/reject an inbound call.
    # A merely-enabled outbound campaign (a live _CAMPAIGN_TASKS entry) is NOT
    # a live call; treating it as "busy" made every inbound call hear the queue
    # message instead of the greeting.
    if role_has_active_vobiz_call(role):
        # Queue the call instead of rejecting
        from core.state import enqueue_inbound_call, get_inbound_queue_length
        queue_position = enqueue_inbound_call(
            role=role,
            from_num=from_num,
            from_digits=from_digits,
            lead_name=lead_name,
            call_uuid=caller_id,
        )
        logger.info("Role={} busy, queued inbound call from={} at position={}", role, from_num, queue_position)
        return Response(
            content=build_busy_message_xml(
                f"કૉલબેક માટે આભાર. હું હાલમાં બીજા કૉલ પર છું. "
                f"તમારો ઓવર કૉલ {queue_position} માં છે. જલ્દી માં કૉલ કરીશ. "
                f"Thank you for calling back. You are position {queue_position} in queue. I will call you shortly."
            ),
            media_type="application/xml",
        )

    explicit_stream = (settings.vobiz_stream_public_base_url or "").strip().rstrip("/")
    wss_base = explicit_stream
    if not wss_base:
        try:
            host_header = request.headers.get("host", "")
            if host_header:
                scheme = request.headers.get("x-forwarded-proto", request.url.scheme)
                wss_base = f"{scheme}://{host_header}"
        except Exception:
            pass
    if not wss_base:
        wss_base = settings.server_url.rstrip("/")
    if not wss_base:
        wss_base = (settings.vobiz_public_base_url or "").rstrip("/")
    wss_url = _build_vobiz_ws_base(wss_base) + "/ws/vobiz"
    camp_id = f"incoming_{role}_from_{from_digits}"
    # Register the inbound leg so the media bridge resolves the correct role
    # (prompt/greeting/voice) instead of defaulting to sales_1, and so the
    # call slot is released on teardown.
    _CAMPAIGN_DATA[camp_id] = {
        "_role": role,
        "_inbound": True,
        "phone": from_digits,
        "name": lead_name or "Unknown",
    }
    matched_camp_id = str((lead or {}).get("campaign_id") or "").strip() if lead else ""
    if matched_camp_id:
        try:
            from core.storage import get_campaign_state_sync
            camp_cfg = get_campaign_state_sync(matched_camp_id)
            if camp_cfg:
                inb_gt = (camp_cfg.get("inbound_greeting_template") or camp_cfg.get("greeting_text") or "").strip()
                _CAMPAIGN_DATA[camp_id].update({
                    **lead,
                    "_role": role,
                    "_inbound": True,
                    "_lead_id": lead.get("id"),
                    "_campaign_id": matched_camp_id,
                    "campaign_id": matched_camp_id,
                    "prompt": (camp_cfg.get("prompt") or "").strip(),
                    "rag": (camp_cfg.get("rag") or "").strip(),
                    "greeting_text": inb_gt,
                    "inbound_greeting_template": inb_gt,
                    "_voice": (camp_cfg.get("voice_name") or "").strip(),
                    "_language_code": (camp_cfg.get("language") or "en-IN").strip(),
                    "_custom_variables": camp_cfg.get("custom_variables") or {},
                })
        except Exception as _ce:
            logger.debug("Failed to hydrate inbound campaign context {}: {}", matched_camp_id, _ce)
    try:
        from core.state import resolved_inbound_greeting, resolved_greeting_text

        if not _CAMPAIGN_DATA[camp_id].get("_campaign_id"):
            inbound_gt = resolved_inbound_greeting(role)
            _CAMPAIGN_DATA[camp_id]["greeting_text"] = (inbound_gt or resolved_greeting_text(role) or "").strip()
    except Exception:
        pass
    _st, _se = mint_stream_token(camp_id, "")
    wss_url += f"?camp_id={quote(camp_id, safe='')}&st={_st}&se={_se}"
    if lead_name:
        wss_url += f"&lead_name={quote(lead_name, safe='')}"

    if wss_base and (
        "trycloudflare.com" in wss_base
        or "trycloudflare.dev" in wss_base
        or "cfargotunnel.com" in wss_base
    ):
        logger.info(
            "Incoming call WSS uses a Cloudflare quick tunnel ({}…) — note that quick-tunnel URLs change on container restart.",
            wss_base.split("//")[-1][:48],
        )

    # Acquire a dedicated incoming Vobiz call slot
    acquire_incoming_call_slot(role)

    # Create a persistent record in the incoming_calls table
    try:
        await insert_incoming_call(role, camp_id, from_num, lead_name or "")
        if caller_id and camp_id:
            register_call_uuid(caller_id, camp_id, role)
    except Exception as e:
        logger.warning("Failed to insert incoming call record: {}", e)

    try:
        from core.notifications import push_notification

        push_notification(
            role,
            "Incoming call",
            f"{from_num} ({lead_name or 'Unknown caller'})",
            kind="call",
        )
    except Exception as ne:
        logger.warning("Failed to push incoming-call notification: {}", ne)

    logger.info("Incoming call: routing to wss_url={} lead={}", wss_url, lead_name or "unknown")

    # Greeting selection must mirror the outbound answer path: when Gemini Live
    # speaks first (default) the model delivers the greeting via the first-turn
    # kick, so we must NOT also emit a <Speak> (it would double-greet / is a
    # no-op after the terminal <Stream>). Only fall back to Vobiz TTS when
    # GEMINI_LIVE_FIRST_OPENING is disabled, and tell Gemini it was spoken.
    try:
        gemini_first = bool(settings.gemini_live_first_opening)
    except Exception:
        gemini_first = True

    greeting_text = ""
    if not gemini_first:
        try:
            from core.state import resolved_greeting_text

            greeting_text = resolved_greeting_text(role)
            if camp_id in _CAMPAIGN_DATA:
                _CAMPAIGN_DATA[camp_id]["_greeting_spoken"] = True
                _CAMPAIGN_DATA[camp_id]["_greeting_spoken_by_xml"] = True
        except Exception as ge:
            logger.warning("Failed to resolve greeting for inbound role={}: {}", role, ge)
    elif camp_id in _CAMPAIGN_DATA:
        _CAMPAIGN_DATA[camp_id]["_greeting_spoken"] = True
        _CAMPAIGN_DATA[camp_id]["_greeting_spoken_by_xml"] = False

    rec_callback_url = ""
    status_callback_url = ""
    public_base = (
        (settings.vobiz_public_base_url or "").rstrip("/")
        or (f"{request.url.scheme}://{request.headers.get('host')}" if request and request.headers.get("host") else "")
    )
    if public_base:
        rec_callback_url = f"{public_base}/vobiz/recording-callback?camp_id={camp_id}"
        status_callback_url = f"{public_base}/vobiz/stream-status"

    if caller_id:
        asyncio.create_task(_start_vobiz_call_recording(caller_id, camp_id or ""))

    return Response(
        content=build_incoming_stream_xml(
            wss_url,
            greeting_text=greeting_text,
            status_callback_url=status_callback_url,
            recording_callback_url=rec_callback_url,
        ),
        media_type="application/xml",
    )


@router.get("/vobiz/greeting/{role}.wav")
async def vobiz_greeting_wav(role: str, variant: str = ""):
    """Serve the pre-recorded greeting PCM as a 16 kHz mono WAV so Vobiz can
    play it instantly via the <Play> verb in the answer XML (no WS latency)."""
    try:
        from core.greeting_pcm import load_recorded_greeting_pcm
        from services.vobiz_bridge.audio import pcm_resample
        import io
        import wave

        pcm, sr = load_recorded_greeting_pcm(role, variant=variant) or (b"", 16000)
        if not pcm:
            return Response(content=b"", media_type="audio/x-wav", status_code=404)
        pcm16, _ = pcm_resample(pcm, int(sr or 16000), 16000)
        buf = io.BytesIO()
        with wave.open(buf, "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(pcm16)
        return Response(content=buf.getvalue(), media_type="audio/x-wav")
    except Exception as exc:
        logger.warning("Failed to serve greeting WAV for role={}: {}", role, exc)
        return Response(content=b"", media_type="audio/x-wav", status_code=500)


@router.post("/vobiz/recording-callback")
@router.get("/vobiz/recording-callback")
async def vobiz_recording_callback(request: Request, camp_id: Optional[str] = None):
    """Vobiz posts the finished telephony recording URL here (``record=true``).

    The file is downloaded and stored OVER the local WS mix so the UI serves
    the canonical Vobiz-side recording. The local mix is kept as fallback.
    """
    # Authentication first (report T1): this endpoint fetches a URL while
    # holding every configured Vobiz credential pair, so an unauthenticated
    # caller could leak them via a redirect to their own host. The callback is
    # rejected until VOBIZ_WEBHOOK_SECRET is configured, and every call must
    # then carry the secret (X-Webhook-Secret header or ?token= query param,
    # as registered in the Vobiz dashboard).
    if not vobiz_webhook_secret_configured():
        logger.critical(
            "Recording callback rejected: VOBIZ_WEBHOOK_SECRET is not configured. "
            "Set it and add ?token=<secret> to the recording callback URL in Vobiz."
        )
        raise HTTPException(status_code=503, detail="Webhook authentication not configured")
    if not verify_vobiz_webhook(request, fail_closed_when_unconfigured=True):
        logger.warning("Recording callback rejected: invalid or missing webhook token")
        raise HTTPException(status_code=401, detail="Invalid webhook token")

    data: dict = {}
    try:
        body = await request.json()
        if isinstance(body, dict):
            data = body
    except Exception:
        try:
            form = await request.form()
            data = dict(form)
        except Exception:
            data = {}
    qp = request.query_params
    rec_url = (
        data.get("RecordingUrl")
        or data.get("recording_url")
        or data.get("RecordFile")
        or data.get("RecordUrl")
        or qp.get("RecordingUrl")
        or qp.get("RecordFile")
        or qp.get("RecordUrl")
        or ""
    ).strip()
    rec_id = str(data.get("RecordingID") or data.get("recording_id") or "").strip()
    if not rec_url and rec_id:
        from api.routes.vobiz_recordings import _vobiz_creds_global
        auth_id, _ = _vobiz_creds_global()
        rec_url = f"{VOBIZ_MEDIA_BASE}/Account/{auth_id}/Recording/{rec_id}.mp3"
    elif rec_url and not rec_url.startswith("http"):
        rec_url = f"{VOBIZ_MEDIA_BASE}/{rec_url.lstrip('/')}"

    cid = (
        (camp_id or "").strip()
        or str(data.get("camp_id") or "").strip()
        or (qp.get("camp_id") or "").strip()
    )
    # Path safety (report T1): cid is used in file names below; reject anything
    # that is not a plain call id so it cannot traverse directories.
    if cid:
        cid = sanitize_camp_id(cid)
    call_uuid = str(
        data.get("CallUUID")
        or data.get("call_uuid")
        or data.get("CallUuid")
        or qp.get("CallUUID")
        or qp.get("call_uuid")
        or ""
    ).strip()

    if not cid and call_uuid:
        from services.vobiz_bridge import resolve_camp_from_uuid
        cid, _ = resolve_camp_from_uuid(call_uuid)
        if not cid:
            try:
                from api.routes.vobiz_recordings import _resolve_camp_id_from_call_uuid
                cid = await _resolve_camp_id_from_call_uuid(call_uuid) or ""
            except Exception:
                cid = ""

    # Only Vobiz's own hosts may be fetched or stored (report T1): an attacker
    # URL here would receive our X-Auth-ID / X-Auth-Token credentials.
    if rec_url and not is_allowed_recording_url(rec_url):
        logger.warning(
            "Recording callback rejected: recording URL host not allowlisted: {}",
            rec_url.split("://", 1)[-1].split("/", 1)[0],
        )
        raise HTTPException(status_code=400, detail="Recording URL host not allowed")

    if not rec_url or (not cid and not call_uuid):
        if "response" in data and not rec_url:
            logger.debug(
                "Vobiz recording callback async ack ignored: camp_id={!r} keys={}",
                cid, list(data)[:8],
            )
            return {"ok": True, "ignored": "async_ack"}
        logger.warning(
            "Vobiz recording callback missing fields: has_url={} camp_id={!r} call_uuid={!r} keys={}",
            bool(rec_url), cid, call_uuid, list(data)[:8],
        )
        return {"ok": False}

    # Save the canonical Vobiz recording URL directly into DB records immediately
    try:
        from core.storage import _get_conn
        conn = _get_conn()
        if cid:
            conn.execute(
                "UPDATE manual_calls SET recording_url = %s WHERE camp_id = %s OR log_id = %s OR (vobiz_call_uuid != '' AND vobiz_call_uuid = %s)",
                (rec_url, cid, cid, call_uuid or cid),
            )
            conn.execute(
                "UPDATE incoming_calls SET recording_url = %s WHERE camp_id = %s OR log_id = %s OR (vobiz_call_uuid != '' AND vobiz_call_uuid = %s)",
                (rec_url, cid, cid, call_uuid or cid),
            )
            conn.execute(
                "UPDATE leads SET recording_url = %s WHERE (_log_id != '' AND _log_id = %s) OR (_call_id != '' AND _call_id = %s)",
                (rec_url, cid, call_uuid or cid),
            )
        elif call_uuid:
            conn.execute("UPDATE manual_calls SET recording_url = %s WHERE vobiz_call_uuid = %s", (rec_url, call_uuid))
            conn.execute("UPDATE incoming_calls SET recording_url = %s WHERE vobiz_call_uuid = %s", (rec_url, call_uuid))
            conn.execute("UPDATE leads SET recording_url = %s WHERE _call_id = %s", (rec_url, call_uuid))
    except Exception as _db_rec_err:
        logger.warning("Failed to update database recording_url: {}", _db_rec_err)

    if cid and cid in _CAMPAIGN_DATA:
        _CAMPAIGN_DATA[cid]["recording_url"] = rec_url

    if not cid:
        return {"ok": True, "recording_url": rec_url}

    import httpx
    import pathlib

    role = normalize_console_role((_CAMPAIGN_DATA.get(cid) or {}).get("_role") or "")
    base = pathlib.Path(settings.call_recording_dir)
    camp_base = pathlib.Path(getattr(settings, "campaign_recording_dir", "") or "")

    # Locate existing recording directory for this call ID across campaign and manual trees
    target_dir = None
    if camp_base and camp_base.is_dir():
        for p in camp_base.rglob(f"{cid}.*"):
            if p.is_file() and p.suffix in (".mp3", ".wav"):
                target_dir = p.parent
                break
    if not target_dir and base.is_dir():
        for p in base.rglob(f"{cid}.*"):
            if p.is_file() and p.suffix in (".mp3", ".wav"):
                target_dir = p.parent
                break

    if not target_dir:
        if cid.startswith(("manual_", "incoming_")):
            target_dir = base / (role or "sales_1") / "manual"
        elif camp_base and camp_base.is_dir():
            target_dir = camp_base / (role or "sales_1")
        else:
            target_dir = base / (role or "sales_1")

    target_dir.mkdir(parents=True, exist_ok=True)
    dest = target_dir / f"{cid}.mp3"

    # Vobiz recording URLs require X-Auth-ID and X-Auth-Token headers
    pairs: list[tuple] = []
    for aid, tok in (
        (getattr(settings, "vobiz_sales_1_auth_id", ""), getattr(settings, "vobiz_sales_1_auth_token", "")),
        (getattr(settings, "vobiz_auth_id", ""), getattr(settings, "vobiz_auth_token", "")),
        (getattr(settings, "vobiz_sales_2_auth_id", ""), getattr(settings, "vobiz_sales_2_auth_token", "")),
    ):
        if aid and tok and (aid, tok) not in pairs:
            pairs.append((aid, tok))
    pairs.append((None, None))

    saved = False
    # follow_redirects=False: a redirect target would receive these credentials
    # (report T1). A redirect is treated as a failed attempt.
    async with httpx.AsyncClient(timeout=60.0, follow_redirects=False) as client:
        for aid, tok in pairs:
            headers = {}
            if aid and tok:
                headers = {
                    "X-Auth-ID": aid,
                    "X-Auth-Token": tok,
                }
            try:
                resp = await client.get(rec_url, headers=headers)
                if 300 <= resp.status_code < 400:
                    logger.warning(
                        "Vobiz recording download refused redirect to {}",
                        resp.headers.get("location", "")[:120],
                    )
                    continue
                # Ensure response is valid MP3 audio (>1 KB) and not an HTTP error page
                if resp.status_code == 200 and resp.content and len(resp.content) >= 1000:
                    if dest.exists() and not dest.with_suffix(".local.mp3").exists():
                        try:
                            dest.rename(dest.with_suffix(".local.mp3"))
                        except Exception:
                            pass
                    tmp = dest.with_suffix(".part")
                    tmp.write_bytes(resp.content)
                    tmp.replace(dest)
                    saved = True
                    break
            except Exception as exc:
                logger.warning("Vobiz recording download attempt failed (auth={}): {}", bool(aid), exc)

    if saved:
        logger.info(
            "Stored VOBIZ recording camp_id={} -> {} ({} bytes) uuid={}",
            cid, dest, dest.stat().st_size, call_uuid,
        )
        try:
            from core.storage import _get_conn
            conn = _get_conn()
            conn.execute("UPDATE manual_calls SET recording_url = %s WHERE camp_id = %s OR log_id = %s OR vobiz_call_uuid = %s", (rec_url, cid, cid, call_uuid))
            conn.execute("UPDATE incoming_calls SET recording_url = %s WHERE camp_id = %s OR log_id = %s OR vobiz_call_uuid = %s", (rec_url, cid, cid, call_uuid))
            conn.execute("UPDATE leads SET recording_url = %s WHERE _log_id = %s OR _call_id = %s", (rec_url, cid, call_uuid))
        except Exception as dbe:
            logger.warning("Could not update recording_url in DB: {}", dbe)
        return {"ok": True, "path": str(dest)}
    logger.warning(
        "Could not fetch Vobiz recording for camp_id={} ({} auth attempts) — keeping local mix",
        cid, len(pairs),
    )
    return {"ok": False}


@router.post("/vobiz/hangup")
async def vobiz_hangup(request: Request):
    """Vobiz Hangup URL — triggered when a call ends."""
    if vobiz_webhook_secret_configured() and not verify_vobiz_webhook(request):
        logger.warning("Hangup webhook rejected: invalid or missing token")
        raise HTTPException(status_code=401, detail="Invalid webhook token")
    try:
        form = await request.form()
    except Exception:
        form = {}
    logger.info("Vobiz hangup: {}", dict(form))

    # Finalize manual/incoming call rows via the call-UUID registry.
    try:
        from services.vobiz_bridge import resolve_camp_from_uuid

        uuidv = str(form.get("CallUUID") or form.get("RequestUUID") or "").strip()
        camp_id_mapped, _role_mapped = resolve_camp_from_uuid(uuidv)
        if camp_id_mapped:
            await _finalize_from_hangup(camp_id_mapped, form)
    except Exception as exc:
        logger.warning("hangup finalize failed: {}", exc)

    # Try to process the next queued inbound call
    camp_id = camp_id_mapped or str(form.get("camp_id") or request.query_params.get("camp_id") or form.get("CallUUID") or "").strip()
    if camp_id and camp_id in _CAMPAIGN_DATA:
        role = _CAMPAIGN_DATA[camp_id].get("_role", "sales_1")
        is_queued = _CAMPAIGN_DATA[camp_id].get("_queued_call", False)
        # Release the call slot (once only — the WS teardown may have done it).
        if not _CAMPAIGN_DATA[camp_id].get("_slot_released"):
            _CAMPAIGN_DATA[camp_id]["_slot_released"] = True
            if _CAMPAIGN_DATA[camp_id].get("_inbound"):
                release_incoming_call_slot(role)
            else:
                release_outgoing_call_slot(role)
            outbound_phone = _CAMPAIGN_DATA[camp_id].get("_outbound_phone", "")
            if outbound_phone:
                release_phone_slot(outbound_phone)
        # Clean up campaign data
        del _CAMPAIGN_DATA[camp_id]
        # If this was a queued call, try to process the next one in queue
        if is_queued:
            logger.info("Queued call ended, processing next in queue for role={}", role)
            asyncio.create_task(_trigger_queue_processing(role))
    else:
        # For non-campaign calls (e.g., regular incoming), try to process queue
        role = normalize_console_role(form.get("role") or form.get("manual_role") or "sales_1")
        asyncio.create_task(_trigger_queue_processing(role))

    return Response(content="OK", status_code=200)


async def _trigger_queue_processing(role: str):
    """Background task to process the inbound call queue."""
    try:
        from core.state import process_inbound_queue
        await process_inbound_queue(role)
    except Exception as e:
        logger.error(f"Failed to process inbound queue for role={role}: {e}")


def _parse_ts_epoch(raw) -> float | None:
    """Parse Vobiz's 'yyyy-MM-dd HH:mm:ss' (local) timestamps to epoch."""
    try:
        from datetime import datetime, timezone, timedelta

        s = str(raw or "").strip()
        if not s:
            return None
        dt = datetime.strptime(s[:19], "%Y-%m-%d %H:%M:%S")
        return dt.replace(tzinfo=timezone(timedelta(hours=5, minutes=30))).timestamp()
    except Exception:
        return None


async def _finalize_from_hangup(camp_id: str, form: dict) -> None:
    """Finalize a manual/incoming call row when Vobiz reports the hangup."""
    import time

    from core.storage import _get_conn, manual_call_row_by_camp_id, incoming_call_row_by_camp_id

    answer_ts = _parse_ts_epoch(form.get("AnswerTime"))
    end_ts = _parse_ts_epoch(form.get("EndTime"))
    duration = None
    if answer_ts is not None and end_ts is not None:
        duration = round(max(end_ts - answer_ts, 0.0), 2)
    status = "completed" if answer_ts is not None else "failed"

    # Store the Vobiz CallUUID so recording lookup works after restarts
    vobiz_uuid = str(form.get("CallUUID") or form.get("RequestUUID") or "").strip()

    # Immediate capture of recording URL if attached to hangup payload
    rec_url_hangup = (
        form.get("RecordingUrl")
        or form.get("RecordUrl")
        or form.get("RecordFile")
        or form.get("recording_url")
        or ""
    ).strip()
    rec_id_hangup = str(form.get("RecordingID") or form.get("recording_id") or "").strip()
    if not rec_url_hangup and rec_id_hangup:
        from api.routes.vobiz_recordings import _vobiz_creds_global
        aid, _ = _vobiz_creds_global()
        rec_url_hangup = f"{VOBIZ_MEDIA_BASE}/Account/{aid}/Recording/{rec_id_hangup}.mp3"

    conn = _get_conn()
    if rec_url_hangup:
        try:
            conn.execute("UPDATE manual_calls SET recording_url = %s WHERE camp_id = %s OR (vobiz_call_uuid != '' AND vobiz_call_uuid = %s)", (rec_url_hangup, camp_id, vobiz_uuid))
            conn.execute("UPDATE incoming_calls SET recording_url = %s WHERE camp_id = %s OR (vobiz_call_uuid != '' AND vobiz_call_uuid = %s)", (rec_url_hangup, camp_id, vobiz_uuid))
            conn.execute("UPDATE leads SET recording_url = %s WHERE (_log_id != '' AND _log_id = %s) OR (_call_id != '' AND _call_id = %s)", (rec_url_hangup, camp_id, vobiz_uuid))
        except Exception as _hrec_err:
            logger.debug("Failed to set hangup recording_url: {}", _hrec_err)

    row = await manual_call_row_by_camp_id(camp_id)
    if row and row.get("status") == "dialing":
        conn.execute(
            "UPDATE manual_calls SET status = %s, ended_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS'), "
            "duration_sec = %s, vobiz_call_uuid = %s WHERE camp_id = %s",
            (status, duration, vobiz_uuid, camp_id),
        )
        logger.info("Manual call finalized via hangup webhook: camp_id={} status={} duration={} vobiz_uuid={}", camp_id, status, duration, vobiz_uuid)

        # Fire post-call analysis in background for manual calls that connected
        if status == "completed" and (vobiz_uuid or row.get("to_phone")):
            asyncio.create_task(
                _run_post_call_analysis(
                    call_id=str(row.get("id") or ""),
                    table="manual_calls",
                    vobiz_uuid=vobiz_uuid,
                    to_phone=str(row.get("to_phone") or ""),
                    from_phone=str(row.get("outbound_phone") or ""),
                    started_at=str(row.get("started_at") or ""),
                    role=str(row.get("role") or "sales_1"),
                )
            )

    irow = await incoming_call_row_by_camp_id(camp_id)
    if irow and irow.get("status") != "completed":
        conn.execute(
            "UPDATE incoming_calls SET status = %s, ended_at = to_char(now(), 'YYYY-MM-DD HH24:MI:SS'), "
            "duration_sec = %s, vobiz_call_uuid = %s WHERE camp_id = %s",
            (status, duration, vobiz_uuid, camp_id),
        )
        if status == "completed" and (vobiz_uuid or irow.get("from_phone")):
            asyncio.create_task(
                _run_post_call_analysis(
                    call_id=str(irow.get("id") or ""),
                    table="incoming_calls",
                    vobiz_uuid=vobiz_uuid,
                    to_phone=str(irow.get("to_phone") or ""),
                    from_phone=str(irow.get("from_phone") or ""),
                    started_at=str(irow.get("started_at") or ""),
                    role=str(irow.get("role") or "sales_1"),
                )
            )

    if camp_id in _CAMPAIGN_DATA:
        _CAMPAIGN_DATA[camp_id]["_call_ended_at"] = time.time()

    try:
        from core.notifications import push_notification

        role = (_CAMPAIGN_DATA.get(camp_id) or {}).get("_role") or (
            (row or {}).get("role") or "sales_1"
        )
        if status == "failed":
            push_notification(role, "Call ended — no answer", f"camp_id={camp_id}", kind="call")
    except Exception:
        pass


async def _run_post_call_analysis(
    call_id: str,
    table: str,
    vobiz_uuid: str,
    to_phone: str = "",
    from_phone: str = "",
    started_at: str = "",
    role: str = "",
) -> None:
    """Background task: fetch Vobiz recording → Gemini transcription + emotion → save to DB.

    This runs after every completed manual/incoming call so that transcription
    and emotion show up in the Call History dashboard without manual intervention.
    """
    import asyncio
    import base64
    import json as _json

    await asyncio.sleep(8)  # Give Vobiz ~8s to finish processing the recording

    try:
        from api.routes.vobiz_recordings import find_vobiz_recording_url, _vobiz_creds_global
        auth_id, auth_token = _vobiz_creds_global()
        rec_url = await find_vobiz_recording_url(
            call_uuid=vobiz_uuid,
            to_phone=to_phone,
            from_phone=from_phone,
            auth_id=auth_id,
            auth_token=auth_token,
            started_at=started_at,
        )
        if not rec_url:
            logger.info("post-call analysis: no recording found for call_id={} uuid={}", call_id, vobiz_uuid)
            return

        # Save recording_url into the DB immediately
        from core.storage import _get_conn
        conn = _get_conn()
        conn.execute(
            f"UPDATE {table} SET recording_url = %s WHERE id = %s",
            (rec_url, call_id),
        )
        logger.info("post-call analysis: saved recording_url for call_id={}", call_id)

        # Download audio
        import httpx
        headers = {"X-Auth-ID": auth_id, "X-Auth-Token": auth_token}
        async with httpx.AsyncClient(timeout=60.0, follow_redirects=True) as client:
            audio_resp = await client.get(rec_url, headers=headers)
        if audio_resp.status_code != 200 or len(audio_resp.content) < 1000:
            logger.warning("post-call analysis: audio download failed for call_id={} status={}", call_id, audio_resp.status_code)
            return

        # Transcribe + emotion via Gemini
        from config import settings
        api_key = getattr(settings, "gemini_api_key", "") or getattr(settings, "google_api_key", "") or ""
        if not api_key:
            logger.warning("post-call analysis: no Gemini API key configured")
            return

        import urllib.request
        b64_audio = base64.b64encode(audio_resp.content).decode("utf-8")
        prompt = (
            "Transcribe this phone call verbatim, turn-by-turn. "
            "Label each turn as 'Agent:' or 'Customer:'. "
            "After the full transcript, on a new section starting with '--- ANALYSIS ---', output valid JSON with keys: "
            "transcript (string with full dialogue), emotion (single word: Satisfied/Happy/Neutral/Annoyed/Urgent/Excited/Concerned), "
            "disposition (one of: interested/not_interested/callback_requested/pricing_inquiry/complaint/other), "
            "summary (2-sentence summary in English). "
            "If multiple languages are spoken, include English translations in brackets."
        )
        payload = {
            "contents": [{"role": "user", "parts": [
                {"inline_data": {"mime_type": "audio/mp3", "data": b64_audio}},
                {"text": prompt},
            ]}],
            "generationConfig": {"temperature": 0.1},
        }
        model = "gemini-2.0-flash"
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent?key={api_key}"
        req = urllib.request.Request(url, data=_json.dumps(payload).encode(), headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(req, timeout=120) as resp:
                res_data = _json.loads(resp.read().decode())
            text = res_data.get("candidates", [{}])[0].get("content", {}).get("parts", [{}])[0].get("text", "")
        except Exception as exc:
            logger.warning("post-call analysis: Gemini call failed for call_id={}: {}", call_id, exc)
            return

        # Parse analysis section
        analysis: dict = {}
        if "--- ANALYSIS ---" in text:
            parts = text.split("--- ANALYSIS ---", 1)
            transcript_text = parts[0].strip()
            try:
                analysis = _json.loads(parts[1].strip())
            except Exception:
                analysis = {}
            if not analysis.get("transcript"):
                analysis["transcript"] = transcript_text
        else:
            analysis = {"transcript": text.strip()}

        # Save into DB
        analysis_json_str = _json.dumps(analysis, ensure_ascii=False)
        emotion = analysis.get("emotion") or ""
        disposition = analysis.get("disposition") or ""
        summary = analysis.get("summary") or ""
        conn.execute(
            f"UPDATE {table} SET analysis_json = %s, emotion_label = %s, disposition = %s, summary = %s WHERE id = %s",
            (analysis_json_str, emotion, disposition, summary, call_id),
        )
        logger.info("post-call analysis complete for call_id={} emotion={} disposition={}", call_id, emotion, disposition)

    except Exception as exc:
        logger.warning("post-call analysis failed for call_id={}: {}", call_id, exc)




@router.post("/vobiz/stream-status")
async def vobiz_stream_status(request: Request):
    """Stream status callback (StartStream / PlayedStream / StopStream)."""
    try:
        form = await request.form()
    except Exception:
        form = {}
    logger.info("Vobiz stream status: {}", dict(form))
    return Response(content="OK", status_code=200)


@router.get("/vobiz/hangup")
async def vobiz_hangup_get(request: Request):
    """Vobiz Hangup URL (GET fallback)."""
    try:
        form = await request.form()
    except Exception:
        form = {}
    logger.info("Vobiz hangup (GET): {}", dict(form))
    # Try to process the next queued inbound call
    role = normalize_console_role(request.query_params.get("role") or request.query_params.get("manual_role") or "sales_1")
    asyncio.create_task(_trigger_queue_processing(role))
    return Response(content="OK", status_code=200)

