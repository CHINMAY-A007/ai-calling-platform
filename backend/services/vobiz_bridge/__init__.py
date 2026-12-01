"""Vobiz telephony bridge (real implementation).

REST:      POST https://api.vobiz.ai/api/v1/Account/{auth_id}/Call/
           Headers: X-Auth-ID, X-Auth-Token, Content-Type: application/json
XML:       <Response><Stream bidirectional="true" keepCallAlive="true"
           contentType="audio/x-l16;rate=16000">wss://…</Stream></Response>
WebSocket: JSON events — Vobiz→app: start/media/playedStream/clearedAudio;
           app→Vobiz: playAudio/checkpoint/clearAudio/stop.
"""

from __future__ import annotations

import asyncio
import base64
import json
import os
import re
import tempfile
import time
import wave
from collections import deque
from pathlib import Path

import httpx
import websockets
from loguru import logger

VOBIZ_API_BASE = "https://api.vobiz.ai/api/v1"

# Retained background tasks (post-call analysis) so they are never
# garbage-collected mid-flight.
_BACKGROUND_TASKS: set = set()

# Silence a long-lived connection warning from the client websockets lib.
try:
    import websockets.version
except Exception:  # pragma: no cover
    pass


class VobizCallError(Exception):
    """Raised when Vobiz refuses a call."""

    def __init__(self, status: int, message: str = ""):
        super().__init__(message)
        self.status = status
        self.message = message


# ── REST: make a call ────────────────────────────────────────────────────

# Vobiz call UUID → local camp_id, so the hangup webhook can finalize the row.
_UUID_TO_CAMP: dict[str, str] = {}
_CAMP_TO_UUID: dict[str, str] = {}
_UUID_TO_ROLE: dict[str, str] = {}


def register_call_uuid(request_uuid: str, camp_id: str, role: str = "") -> None:
    if request_uuid:
        _UUID_TO_CAMP[request_uuid] = camp_id
        if camp_id:
            _CAMP_TO_UUID[camp_id] = request_uuid
        if role:
            _UUID_TO_ROLE[request_uuid] = role


def resolve_camp_from_uuid(uuid_value: str) -> tuple[str, str]:
    """Return (camp_id, role) for a Vobiz call UUID, or ("", "")."""
    return _UUID_TO_CAMP.get(uuid_value, ""), _UUID_TO_ROLE.get(uuid_value, "")


def resolve_uuid_from_camp(camp_id: str) -> str:
    """Return Vobiz call UUID for a camp_id, or ""."""
    return _CAMP_TO_UUID.get(camp_id, "")


def _notify_failure(from_number: str, to: str, err: "VobizCallError") -> None:
    """Push an operator notification when Vobiz refuses a call for an agent.

    The agent (role) is resolved from the caller-ID number so every call path
    (manual, campaign, callbacks, factory sandbox) reports into the right
    agent's notification feed.
    """
    try:
        import re as _re

        from core import notifications
        from core.outbound_numbers import build_phone_to_role_map

        digits = _re.sub(r"\D", "", str(from_number or ""))
        try:
            phone_map = build_phone_to_role_map()
        except Exception:
            phone_map = {}
        role = phone_map.get(digits, "")
        if not role:
            role = "sales_1"

        if err.status == 402:
            title = "Insufficient balance"
        elif err.status == 403:
            title = "Number blocked"
        else:
            title = "Outbound call failed"
        notifications.push_notification(
            role,
            title,
            f"{to} (from {from_number}) — {err.message}",
            kind="call",
        )
    except Exception as exc:
        logger.warning("Failed to push Vobiz failure notification: {}", exc)


async def make_vobiz_call(
    to: str,
    from_: str,
    answer_url: str,
    auth_id: str,
    auth_token: str,
    **kwargs,
) -> dict:
    """Initiate an outbound call via the Vobiz REST API.

    Returns the parsed JSON response (``{"api_id", "message", "request_uuid"}``).
    Raises ``VobizCallError`` on any failure — a notification is pushed for the
    owning agent first.
    """
    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Call/"
    payload = {
        "from": from_,
        "to": to,
        "answer_url": answer_url,
        "answer_method": "POST",
    }
    # Telephony-grade recording: let VOBIZ record the full call leg and POST
    # the finished file URL to our callback. This is the canonical recording
    # source (the local WS mix is only a fallback kept for offline analysis).
    if not kwargs.get("skip_vobiz_record"):
        try:
            from urllib.parse import parse_qs as _parse_qs, urlparse as _urlparse

            _parsed = _urlparse(answer_url or "")
            _cid = (_parse_qs(_parsed.query).get("camp_id") or [""])[0]
            from config import settings as _settings

            _rec_base = (
                (getattr(_settings, "vobiz_public_base_url", "") or "").rstrip("/")
                or (f"{_parsed.scheme}://{_parsed.netloc}" if _parsed.scheme and _parsed.netloc else "")
            )
            rec_params = {
                "record": True,
                "record_file_format": "mp3",
                "time_limit": 14400,
            }
            if _rec_base and _cid:
                rec_params.update(
                    {
                        "recording_callback_method": "POST",
                        "recording_callback_url": f"{_rec_base}/vobiz/recording-callback?camp_id={_cid}",
                    }
                )
            payload.update(rec_params)
        except Exception as _rec_exc:
            logger.warning("Vobiz record params not attached: {}", _rec_exc)
    for key in ("hangup_url", "ring_url", "time_limit", "caller_name"):
        if kwargs.get(key):
            payload[key] = kwargs[key]
    if kwargs.get("machine_detection"):
        payload["machine_detection"] = kwargs["machine_detection"]

    headers = {
        "X-Auth-ID": auth_id,
        "X-Auth-Token": auth_token,
        "Content-Type": "application/json",
    }

    try:
        async with httpx.AsyncClient(timeout=30.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
    except httpx.HTTPError as exc:
        err = VobizCallError(502, f"Could not reach Vobiz API: {exc}")
        _notify_failure(from_, to, err)
        raise err

    if resp.status_code >= 400:
        try:
            body = resp.json()
            message = body.get("message") or body.get("error") or body.get("detail") or resp.text
        except Exception:
            message = resp.text
        if isinstance(message, (dict, list)):
            message = json.dumps(message)
        err = VobizCallError(resp.status_code, str(message or "").strip()[:300])
        if resp.status_code == 403:
            try:
                from core.outbound_numbers import mark_number_blocked

                mark_number_blocked(from_)
            except Exception:
                pass
        _notify_failure(from_, to, err)
        raise err

    try:
        data = resp.json()
    except Exception:
        return {"message": "Call fired", "request_uuid": ""}
    # Vobiz may return 200 with an ``error`` field (e.g. blocked number / DLT).
    if isinstance(data, dict) and data.get("error"):
        err = VobizCallError(502, str(data["error"]).strip()[:300])
        _notify_failure(from_, to, err)
        raise err

    # Correlate Vobiz's call UUID with our camp_id for hangup-webhook finalize.
    try:
        from urllib.parse import urlparse, parse_qs

        camp_id = parse_qs(urlparse(answer_url).query).get("camp_id", [""])[0]
        role_param = parse_qs(urlparse(answer_url).query).get("role", [""])[0]
        req_uuid = str(data.get("request_uuid") or "")
        if camp_id and req_uuid:
            register_call_uuid(req_uuid, camp_id, role_param or "")
            if camp_id.startswith("manual_"):
                try:
                    from core.storage import _get_conn
                    _get_conn().execute(
                        "UPDATE manual_calls SET vobiz_call_uuid = %s WHERE camp_id = %s",
                        (req_uuid, camp_id),
                    )
                except Exception as _db_u_exc:
                    logger.debug("Failed to set manual_calls vobiz_call_uuid: {}", _db_u_exc)
    except Exception as _corr_exc:
        logger.warning("Failed to correlate call_uuid: {}", _corr_exc)
    return data


async def hangup_vobiz_call(call_uuid: str, role: str = "") -> bool:
    """Send DELETE to Vobiz Call API to terminate an active call."""
    if not call_uuid:
        return False
    try:
        from config import settings
        from core.vobiz_credentials import resolve_vobiz_credentials
        from core.state import get_state
        r = role or "sales_1"
        state = get_state(r)
        auth_id, auth_token, _, _ = resolve_vobiz_credentials(r, state.get("vobiz", {}))
        if not auth_id or not auth_token:
            auth_id = (getattr(settings, f"vobiz_{r}_auth_id", "") or getattr(settings, "vobiz_auth_id", "") or "").strip()
            auth_token = (getattr(settings, f"vobiz_{r}_auth_token", "") or getattr(settings, "vobiz_auth_token", "") or "").strip()
        if auth_id and auth_token and call_uuid:
            headers = {"X-Auth-ID": auth_id, "X-Auth-Token": auth_token}
            async with httpx.AsyncClient(timeout=5.0) as client:
                url = f"https://api.vobiz.ai/api/v1/Account/{auth_id}/Call/{call_uuid}/"
                resp = await client.delete(url, headers=headers)
                logger.info("Vobiz REST hangup call_uuid={} status={}", call_uuid, resp.status_code)
                return resp.status_code in (200, 204)
    except Exception as exc:
        logger.warning("Vobiz REST hangup failed: {}", exc)
    return False


# ── Voice XML ────────────────────────────────────────────────────────────


def _xml_escape(s: str) -> str:
    return (
        str(s)
        .replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )


def _stream_xml(
    wss_url: str,
    greeting_text: str = "",
    status_callback_url: str = "",
    play_url: str = "",
    recording_callback_url: str = "",
) -> str:
    url = _xml_escape((wss_url or "").strip())
    parts = ['<?xml version="1.0" encoding="UTF-8"?>', "<Response>"]

    # NOTE: Do NOT emit <Record action="..."/> before <Stream>.
    # Vobiz executes <Record>, POSTs to action (which returns JSON, not XML),
    # and terminates the call with 4010 ("End Of XML Instructions") before
    # <Stream> is ever reached. Cloud recording is already started via
    # make_vobiz_call(record=True) and _start_vobiz_call_recording().

    # <Stream> connects Vobiz audio to our WebSocket bridge
    stream_attrs = [
        'bidirectional="true"',
        'audioTrack="inbound"',
        'keepCallAlive="true"',
        'streamTimeout="7200"',
        'contentType="audio/x-l16;rate=16000"',
    ]
    if status_callback_url:
        stream_attrs.append(
            f'statusCallbackUrl="{_xml_escape(status_callback_url)}" statusCallbackMethod="POST"'
        )
    parts.append(f"<Stream {' '.join(stream_attrs)}>{url}</Stream>")
    if play_url:
        # Play the pre-recorded greeting immediately on pickup
        parts.append(f"<Play>{_xml_escape(play_url)}</Play>")
    elif greeting_text:
        parts.append(f"<Speak>{_xml_escape(greeting_text)}</Speak>")
    parts.append("</Response>")
    return "".join(parts)


def build_answer_xml(
    wss_url: str,
    greeting_text: str = "",
    status_callback_url: str = "",
    play_url: str = "",
    recording_callback_url: str = "",
) -> str:
    """Answer XML for outbound calls: record session on Vobiz cloud and fork audio to WebSocket."""
    return _stream_xml(
        wss_url,
        greeting_text=greeting_text,
        status_callback_url=status_callback_url,
        play_url=play_url,
        recording_callback_url=recording_callback_url,
    )


def build_incoming_stream_xml(
    wss_url: str,
    greeting_text: str = "",
    status_callback_url: str = "",
    play_url: str = "",
    recording_callback_url: str = "",
) -> str:
    """Answer XML for inbound calls: record session on Vobiz cloud and fork audio to WebSocket."""
    return _stream_xml(
        wss_url,
        greeting_text=greeting_text,
        status_callback_url=status_callback_url,
        play_url=play_url,
        recording_callback_url=recording_callback_url,
    )


def build_busy_message_xml(message: str = "") -> str:
    """Busy XML — Vobiz should not dial; reject the leg, optionally with a TTS message."""
    if message:
        return (
            '<?xml version="1.0" encoding="UTF-8"?>'
            f"<Response><Say>{_xml_escape(message)}</Say><Pause length=\"1\"/><Reject reason=\"busy\"/></Response>"
        )
    return (
        '<?xml version="1.0" encoding="UTF-8"?>'
        '<Response><Reject reason="busy"/></Response>'
    )


# ── WebSocket media bridge (Vobiz ↔ Gemini Live) ─────────────────────────

# Appended to every Gemini Live system instruction. Treats short caller
# acknowledgements ("ha", "hu", "hmm", "bolo"…) as "keep going" instead of
# silence and forces ordered progress through the role script. Prompt-
# independent so it also applies when the role prompt lives in the DB.
_CONVERSATION_CONTINUITY_DIRECTIVE = (
    "\n\n[CRITICAL CONTINUITY & SCRIPT DIRECTIVE - FOLLOW THIS OVER ANY OTHER STYLE RULE]:\n"
    "- SHORT ACKNOWLEDGEMENTS MEAN 'KEEP GOING', NOT SILENCE: If the caller replies with only a filler such as 'ha', 'hu', 'hmm', 'ji', 'yes', 'ok', 'theek hai', 'achha', 'sure', 'right', 'bolo', or its equivalent in any language, treat it as a green light to CONTINUE. Never treat it as silence, never pause waiting for more, and NEVER ask 'are you there?' or 'can you hear me?' after the caller has spoken.\n"
    "- ALWAYS RESPOND TO AN ACKNOWLEDGEMENT: Briefly acknowledge it in a few words in the call's language ('haan sir', 'ji', 'theek hai', 'right sir', 'thank you sir') and then IMMEDIATELY move to the NEXT scripted step in the same turn. One short acknowledgement plus the next step is a complete turn.\n"
    "- FOLLOW THE SCRIPT IN ORDER: Advance through the role prompt's numbered steps strictly in sequence - ask the next required question or deliver the next required point, then stop and listen. Never skip ahead and never jump back.\n"
    "- USE KNOWN LEAD DETAILS, NEVER REPEAT: Use the customer/lead details already provided (name, salutation, number, policy/vehicle details, campaign data). Never ask for information you already have and never repeat a question or point already covered.\n"
    "- NEVER REVEAL PRICING: Never state, estimate, guess, or hint at any price, premium, fee, discount amount, or money figure - no rupee amounts, no ranges, no 'approx', no 'around'. If the caller asks about price, say only that the team will share exact customized pricing on the call, and offer to book it. Quoting any number is a critical failure.\n"
    "- SPEAKING PACE & HUMAN DELIVERY (MANDATORY): Speak in an entirely natural, lively, human conversational rhythm — about 3.2 to 3.8 words per second, like a real professional woman on a phone call. Use natural vocal pitch variations, warm micro-inflections, and effortless flow. Never sound mechanical, monotone, or like a robot reciting a script. Do NOT insert artificial mechanical pauses or drag out words. Keep your tone engaging, warm, confident, and conversational.\n"
    "- BREVITY: Keep every reply to 1-2 short sentences. Never monologue and never stay silent once the caller has spoken.\n"
    "- CALL CONCLUSION ON 'THANK YOU' / GOODBYE: When the caller says 'thank you', 'thanks', 'bye', 'ok thank you', 'dhanyavaad', 'shukriya', or indicates they are concluding the call, warmly acknowledge it in ONE short sentence (e.g. 'You are most welcome! Have a wonderful day ahead, goodbye.') and conclude the call immediately. Do NOT ask any new questions or introduce new topics.\n"
)


def _resolve_session_context(camp_id, agent_id, manual_role, lead_name):
    """Return (role, opening_pcm, system_text, voice, needs_kick) for this leg."""
    from core.state import _CAMPAIGN_DATA, get_state

    role = None
    opening_pcm = None
    greeting_spoken = False
    _inbound = False
    if camp_id and camp_id in _CAMPAIGN_DATA:
        entry = _CAMPAIGN_DATA[camp_id] or {}
        role = entry.get("_role") or entry.get("role")
        opening_pcm = entry.get("opening_pcm")
        greeting_spoken = bool(entry.get("_greeting_spoken"))
        _inbound = bool(entry.get("_inbound"))
    role = (role or manual_role or "sales_1").strip().lower()

    # Sandbox / factory agent leg OR isolated workspace campaign leg:
    # the campaign/agent's own prompt, RAG, greeting, voice and variables must
    # win over role defaults so campaigns never bleed into sales_1 or each other.
    camp_entry = _CAMPAIGN_DATA.get(camp_id) if (camp_id and camp_id in _CAMPAIGN_DATA) else {}
    camp_cid = str(camp_entry.get("_campaign_id") or camp_entry.get("campaign_id") or "").strip()
    if camp_cid and not (camp_entry.get("prompt") or camp_entry.get("_custom_prompt")):
        try:
            from core.storage import get_campaign_state_sync
            _hc = get_campaign_state_sync(camp_cid)
            if _hc:
                camp_entry = {**camp_entry}
                camp_entry.setdefault("prompt", _hc.get("prompt") or "")
                camp_entry.setdefault("rag", _hc.get("rag") or "")
                camp_entry.setdefault("greeting_text", _hc.get("greeting_text") or "")
                camp_entry.setdefault("inbound_greeting_template", _hc.get("inbound_greeting_template") or "")
                camp_entry.setdefault("_voice", _hc.get("voice_name") or "")
                camp_entry.setdefault("_language_code", _hc.get("language") or "en-IN")
                camp_entry.setdefault("_custom_variables", _hc.get("custom_variables") or {})
        except Exception:
            pass
    is_campaign = bool(camp_cid)
    custom_prompt = (camp_entry.get("prompt") or camp_entry.get("_custom_prompt") or "").strip()
    custom_rag = (camp_entry.get("rag") or camp_entry.get("_custom_rag") or "").strip()
    sandbox_prompt = str(camp_entry.get("_sandbox_prompt") or "").strip()
    sandbox_voice = str(camp_entry.get("_sandbox_voice") or "").strip()
    is_factory = str(camp_entry.get("_role") or "").strip().lower() == "factory"

    try:
        state = get_state(role)
    except Exception:
        state = {}
    from prompts.priya import get_role_prompt_text, get_role_rag_source_text

    if sandbox_prompt:
        prompt = sandbox_prompt
    elif is_factory:
        # Never fall through to the AICall prompt for a factory agent.
        prompt = "You are a helpful AI voice agent."
    elif custom_prompt:
        prompt = custom_prompt
    elif is_campaign:
        prompt = "You are a helpful AI voice agent."
    else:
        prompt = (state.get("prompt") or "").strip() or (state.get("prompt_parts", {}).get("system") or "").strip() or get_role_prompt_text(role)

    system_text = prompt.strip()

    # Cap the persona/prompt FIRST so the knowledge base is never the part
    # that gets sliced off when the (DB-edited) prompt is large.
    try:
        from config import settings
        system_cap = max(35000, int(getattr(settings, "max_system_prompt_chars", 35000) or 35000))
    except Exception:
        system_cap = 35000
    system_text = system_text[: max(2000, system_cap - 4000)]

    # RAG knowledge base. Skipped for sandbox agents (their KB is embedded in
    # ``_sandbox_prompt``) and for factory legs (which must never inherit the
    # AICall KB). Isolated campaigns read only their own KB (never sales_1).
    rag_text = ""
    if not sandbox_prompt and not is_factory:
        if custom_rag:
            rag_text = custom_rag
        elif is_campaign:
            try:
                rag_text = (get_role_rag_source_text(f"campaign:{camp_cid}") or "").strip()
            except Exception:
                rag_text = ""
        else:
            rag_text = (state.get("rag") or "").strip()
            if not rag_text:
                try:
                    rag_text = (get_role_rag_source_text(role) or "").strip()
                except Exception:
                    rag_text = ""

    from core.state import resolved_greeting_text, resolved_inbound_greeting
    from core.opening_line import looks_like_real_name, _interpolate_first_name

    g_text = ""
    if is_campaign:
        if _inbound:
            g_text = (
                camp_entry.get("inbound_greeting_template")
                or camp_entry.get("greeting_text")
                or ""
            ).strip()
        else:
            g_text = str(camp_entry.get("greeting_text") or "").strip()
    elif _inbound and not is_factory:
        try:
            g_text = resolved_inbound_greeting(role).strip()
        except Exception:
            g_text = ""
    elif camp_entry.get("greeting_text"):
        g_text = str(camp_entry.get("greeting_text")).strip()

    if not g_text and not is_factory and not is_campaign:
        try:
            g_text = (resolved_inbound_greeting(role) if _inbound else resolved_greeting_text(role)).strip()
        except Exception:
            g_text = ""

    if _inbound and not opening_pcm:
        try:
            from core.greeting_pcm import load_recorded_greeting_pcm
            inbound_pcm = load_recorded_greeting_pcm(
                role,
                variant="inbound",
                greeting_text=g_text,
                campaign_id=camp_cid,
            )
            if inbound_pcm:
                opening_pcm = inbound_pcm
        except Exception:
            pass

    callee_name = ""
    if lead_name and looks_like_real_name(lead_name):
        callee_name = str(lead_name).strip()
    elif camp_entry:
        cn = (camp_entry.get("name") or "").strip()
        if looks_like_real_name(cn):
            callee_name = cn

    # ── Inject Campaign Custom Variables & Lead Metadata for Interpolation ──
    lead_fields: dict[str, str] = {}
    camp_vars = camp_entry.get("_custom_variables") if isinstance(camp_entry, dict) else None
    if isinstance(camp_vars, dict):
        for k, v in camp_vars.items():
            if v is not None and str(v).strip():
                val_str = str(v).strip()
                lead_fields[k] = val_str
                lead_fields[k.replace(" ", "_")] = val_str
                lead_fields[k.replace("_", " ")] = val_str
    elif isinstance(camp_vars, list):
        for item in camp_vars:
            if isinstance(item, dict) and item.get("key") and item.get("default") is not None:
                k = str(item["key"]).strip()
                val_str = str(item["default"]).strip()
                if k and val_str:
                    lead_fields[k] = val_str
                    lead_fields[k.replace(" ", "_")] = val_str
                    lead_fields[k.replace("_", " ")] = val_str
    if callee_name:
        lead_fields["Customer Name"] = callee_name
        lead_fields["Customer_Name"] = callee_name
        lead_fields["customer_name"] = callee_name
        lead_fields["Name"] = callee_name
        lead_fields["name"] = callee_name
        lead_fields["lead_name"] = callee_name
        lead_fields["Lead Name"] = callee_name

    if camp_entry:
        phone_val = str(camp_entry.get("phone") or "").strip()
        if phone_val:
            lead_fields["Mobile Number"] = phone_val
            lead_fields["Mobile_Number"] = phone_val
            lead_fields["phone"] = phone_val
            lead_fields["Phone"] = phone_val
            lead_fields["mobile"] = phone_val

        for direct_k in ("city", "email", "company", "state", "address"):
            if direct_k in camp_entry and camp_entry[direct_k]:
                val = str(camp_entry[direct_k]).strip()
                lead_fields[direct_k] = val
                lead_fields[direct_k.capitalize()] = val

        raw_extra = camp_entry.get("extra")
        extra_dict = {}
        if isinstance(raw_extra, dict):
            extra_dict = raw_extra
        elif isinstance(raw_extra, str) and raw_extra.strip():
            try:
                import json as _json
                extra_dict = _json.loads(raw_extra)
            except Exception:
                pass
        for k, v in extra_dict.items():
            if v is not None and str(v).strip():
                val_str = str(v).strip()
                lead_fields[k] = val_str
                lead_fields[k.replace(" ", "_")] = val_str
                lead_fields[k.replace("_", " ")] = val_str

    # Helper: interpolate both {var} and {{var}} (with optional spaces) across text
    def _interpolate_template_vars(text: str, fields: dict[str, str]) -> str:
        if not text or not fields:
            return text
        sorted_items = sorted(
            ((k.strip(), str(v).strip()) for k, v in fields.items() if k and v is not None),
            key=lambda item: len(item[0]),
            reverse=True,
        )
        for var_name, var_val in sorted_items:
            if not var_val:
                continue
            escaped_name = re.escape(var_name)
            pattern = re.compile(r"\{{1,2}\s*" + escaped_name + r"\s*\}{1,2}", re.IGNORECASE)
            text = pattern.sub(var_val, text)
        return text

    # Interpolate across prompt, RAG, and greeting
    if lead_fields:
        system_text = _interpolate_template_vars(system_text, lead_fields)
        if rag_text:
            rag_text = _interpolate_template_vars(rag_text, lead_fields)
        if g_text:
            g_text = _interpolate_template_vars(g_text, lead_fields)

    # ── Cleanly Inject RAG Knowledge Base into system_text ──
    if rag_text:
        rag_budget = max(0, system_cap - len(system_text) - 200)
        if rag_budget > 0:
            system_text = (
                f"{system_text}\n\n"
                "## KNOWLEDGE BASE (CRITICAL REFERENCE - USE THIS FOR ALL FACTUAL AND PRODUCT/SERVICE INFORMATION):\n"
                "You MUST base your responses on the following uploaded knowledge base content. "
                "Speak and answer customer queries accurately according to this information:\n"
                f"{rag_text[:rag_budget].strip()}"
            )

    # Prepend lead details block so the model has the exact customer & policy info
    if lead_fields:
        lead_summary_lines = [
            f"- {k}: {v}" for k, v in lead_fields.items()
            if not k.endswith("_") and "_" not in k or k in ("Customer_Name", "Mobile_Number")
        ]
        seen_keys = set()
        deduped_lines = []
        for line in lead_summary_lines:
            key_name = line.split(":")[0]
            if key_name not in seen_keys:
                seen_keys.add(key_name)
                deduped_lines.append(line)
        if deduped_lines:
            system_text = (
                "[CRITICAL CUSTOMER & LEAD DETAILS FOR THIS SPECIFIC CALL]:\n"
                + "\n".join(deduped_lines)
                + "\n- You MUST pitch and discuss accurately based on the prompt, the knowledge base, and these exact customer details.\n\n"
                + system_text
            )

    callee_title = "Mr."
    if camp_id and camp_id in _CAMPAIGN_DATA:
        callee_title = str(_CAMPAIGN_DATA[camp_id].get("title") or "Mr.").strip()
    t_norm = (callee_title or "Mr.").strip()
    if t_norm.lower() in ("mr", "mr."):
        t_norm = "Mr."
    elif t_norm.lower() in ("mrs", "mrs."):
        t_norm = "Mrs."
    elif t_norm.lower() in ("miss", "ms", "ms."):
        t_norm = "Miss"

    if callee_name and g_text:
        g_text = _interpolate_first_name(g_text, callee_name, title=t_norm)

    if callee_name:
        clean_callee_name = callee_name
        for p in ("mr. ", "mr ", "mrs. ", "mrs ", "ms. ", "ms ", "miss "):
            if clean_callee_name.lower().startswith(p):
                clean_callee_name = clean_callee_name[len(p):].strip()
                break

        system_text = (
            f"[CRITICAL CALLEE IDENTITY - ALWAYS USE THE '{t_norm}' SALUTATION - SPEAKING TO: {clean_callee_name}]:\n"
            f"- Prospect's Name: {clean_callee_name}. You have called {clean_callee_name}. The person on this phone line is {clean_callee_name}.\n"
            f"- SELECTED SALUTATION: '{t_norm}'. This was explicitly chosen by the operator for THIS call.\n"
            f"- SALUTATION MANDATE: For the ENTIRE call, EVERY single time you address this person by name you MUST prefix the selected salutation '{t_norm}' — say '{t_norm} {clean_callee_name}'. NEVER drop the salutation and NEVER use the bare name alone, not even once.\n"
            f"- FIRST REPLY: In your very first reply of this call, address them as '{t_norm} {clean_callee_name}' (even though the recorded greeting already played).\n"
            f"- ZERO SUFFIX RULE: You absolutely MUST NOT add any Indian suffixes like 'ji' (NEVER say '{clean_callee_name}ji' or '{clean_callee_name}জি') or 'babu' (NEVER say '{clean_callee_name}babu' or '{clean_callee_name}বাবু'). Always use exactly '{t_norm} {clean_callee_name}'.\n"
            f"- Speak directly to {t_norm} {clean_callee_name}.\n\n"
            + system_text
        )
    else:
        # If the name is not there, ask for their name. Console roles only — a
        # factory agent defines its own opener via its prompt, so never inject
        # this generic line for it.
        if not g_text and not is_factory:
            g_text = (
                resolved_inbound_greeting(role)
                if _inbound
                else "Hello, may I know who I am speaking with please?"
            )
        system_text = (
            "[CRITICAL CALLEE NAME HANDLING - NO NAME PROVIDED INITIALLY - STRICT 'MR.' & NO-SUFFIX RULE]:\n"
            "- No prospect name was provided initially for this call.\n"
            "- In your opening greeting, you MUST politely ask for their name.\n"
            "- FIRST MENTION ONLY: When they reply with their name (e.g. 'Debasish' or 'I am Debasish'), use 'Mr.' for this first acknowledgement ONLY:\n"
            "  'Thank you, Mr. [Name]!'\n"
            "- SUBSEQUENT MENTIONS (REST OF THE CALL): After that single first acknowledgement, you MUST DROP 'Mr.' completely and use ONLY their raw first name (e.g. 'Debasish').\n"
            "- ZERO SUFFIX RULE: You absolutely MUST NOT add any Indian suffixes like 'ji' (NEVER say '[Name]ji' or '[Name]জি') or 'babu' (NEVER say '[Name]babu' or '[Name]বাবু'). Always use just the plain name for the entire remainder of the conversation.\n\n"
            + system_text
        )

    gemini_first = bool(getattr(settings, "gemini_live_first_opening", True))

    # Defensive default: without this, a leg with no primed PCM and
    # GEMINI_LIVE_FIRST_OPENING=false raised UnboundLocalError at return.
    needs_kick = False

    greeting_instruction = (
        "CRITICAL GREETING INSTRUCTION: "
        + ("The caller just called in. " if _inbound else "The outbound call just connected with the prospect. ")
        + f"You MUST speak this opening greeting as your very first response, word for word:\n\"{g_text}\"\n"
        + "Speak with an authentic, natural, distinct Indian accent (zero American or Western accent) and realistic conversational emotion. "
        + "After speaking this opening greeting, stop, listen carefully to the caller's answer, and then continue the conversation naturally in an authentic Indian accent based on your prompt and the Knowledge Base.\n\n"
    ) if g_text else ""

    if opening_pcm:
        # A pre-recorded greeting is available -> stream it first, regardless
        # of gemini-first mode. Gemini must treat this as MID-CONVERSATION — it
        # must NOT re-introduce itself, NOT ask "who is this?", and must simply
        # wait for the caller to reply to the greeting already played.
        opener_info = f"\"{g_text}\"" if g_text else "an opening greeting"
        system_text = (
            f"CRITICAL CALL CONTEXT: The phone system has ALREADY delivered {opener_info} to the caller as the opening greeting. "
            "You are in MID-CONVERSATION — the caller has just heard your greeting. "
            "Do NOT repeat the greeting, do NOT re-introduce yourself, and NEVER ask 'who is this?' or 'who am I speaking with?'. "
            "Simply WAIT for the caller's response and then continue the conversation naturally, following your prompt and the Knowledge Base.\n\n"
            + system_text
        )
        needs_kick = False
    else:
        # No pre-recorded greeting -> Gemini Live speaks it (works whether or
        # not gemini-first is enabled). The Vobiz TTS <Speak> path is a no-op
        # after the terminal <Stream>, so it cannot be relied on.
        if g_text:
            system_text = greeting_instruction + system_text
        needs_kick = True

    try:
        logger.info(
            "Greeting resolved: role={} camp_id={} needs_kick={} opening_pcm={} text={!r}",
            role,
            camp_id,
            needs_kick,
            bool(opening_pcm),
            (g_text or "")[:180],
        )
    except Exception:
        pass

    try:
        from core.storage import get_live_voice
        voice = str(camp_entry.get("_voice") or "").strip() or sandbox_voice or get_live_voice(role, campaign_id=camp_cid)
        if not voice:
            voice = "Leda"
    except Exception:
        voice = "Leda"

    return role, opening_pcm, system_text, voice, needs_kick, g_text


async def _run_gemini_live(
    in_q: asyncio.Queue,
    out_q: asyncio.Queue,
    system_text: str,
    voice: str,
    stop_evt: asyncio.Event,
    transcript: list | None = None,
    needs_kick: bool = False,
    first_turn_text: str = "",
    on_interrupted: Optional[Any] = None,
    on_caller_speech: Optional[Any] = None,
    session_flags: Optional[Any] = None,
    language_code: str = "en-IN",
):
    """Bridge task: forward caller PCM to Gemini Live and push model audio out.

    ``transcript`` (when provided) collects live transcription lines
    ("Caller: …" / "Agent: …") from Gemini's transcription events so the call
    record can show the conversation after hangup.
    """
    from config import settings

    if transcript is None:
        transcript = []

    api_key = (settings.gemini_api_key or "").strip()
    model = (settings.gemini_live_model or "models/gemini-3.8-flash").strip()
    if not api_key:
        logger.error("GEMINI_API_KEY not set — cannot run Gemini Live")
        return

    ws_url = (
        "wss://generativelanguage.googleapis.com/ws/"
        "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
        f"?key={api_key}"
    )

    try:
        async with websockets.connect(
            ws_url,
            max_size=2**23,
            open_timeout=20,
            close_timeout=10,
        ) as ws:
            setup = {
                "setup": {
                    "model": model,
                    "generationConfig": {
                        "responseModalities": ["AUDIO"],
                        "speechConfig": {
                            "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}},
                            **({"languageCode": language_code} if language_code else {}),
                        },
                    },
                    "tools": [
                        {
                            "functionDeclarations": [
                                {
                                    "name": "end_call",
                                    "description": (
                                        "Hang up and disconnect the phone call immediately. "
                                        "Call this function whenever the conversation concludes, "
                                        "when saying goodbye or wishing the caller a good day, "
                                        "when the caller says thank you and you reply with your final thank you / goodbye, "
                                        "or after booking the executive call or scheduling a callback."
                                    ),
                                    "parameters": {
                                        "type": "OBJECT",
                                        "properties": {
                                            "reason": {
                                                "type": "STRING",
                                                "description": "Reason for ending call: 'completed', 'farewell', 'not_interested', 'callback'",
                                            }
                                        },
                                    },
                                }
                            ]
                        }
                    ],
                    "realtimeInputConfig": {
                        "activityHandling": "START_OF_ACTIVITY_INTERRUPTS",
                        "automaticActivityDetection": {
                            "disabled": False,
                            "prefixPaddingMs": int(getattr(settings, "gemini_live_vad_prefix_padding_ms", 20) or 20),
                            "silenceDurationMs": min(int(getattr(settings, "gemini_live_vad_silence_duration_ms", 200) or 200), 250),
                            "startOfSpeechSensitivity": (getattr(settings, "gemini_live_start_sensitivity", "") or "START_SENSITIVITY_HIGH").strip(),
                            "endOfSpeechSensitivity": (getattr(settings, "gemini_live_end_sensitivity", "") or "END_SENSITIVITY_HIGH").strip(),
                        },
                    },
                    # Both transcription configs MUST be present in the setup,
                    # otherwise Gemini never emits inputTranscription /
                    # outputTranscription events and the live transcript stays
                    # empty for the whole call.
                    "inputAudioTranscription": {},
                    "outputAudioTranscription": {},
                    "systemInstruction": {
                        "parts": [
                            {
                                "text": (
                                    "[CRITICAL MANDATORY TOOL CALLING DIRECTIVE — END_CALL TOOL]:\n"
                                    "- You are equipped with an active function tool: `end_call`.\n"
                                    "- WHEN TO CALL `end_call`: Whenever you deliver your final goodbye / closing phrase (e.g., 'Have a wonderful day ahead, goodbye' / 'ಧನ್ಯವಾದಗಳು ಸರ್, ನಿಮ್ಮ ದಿನ ಶುಭವಾಗಿರಲಿ' / 'നന്ദി സാർ, നല്ലൊരു ദിവസം ആശംസിക്കുന്നു' / 'જી ચોક્કસ, તમારો આભાર. આપનો દિવસ શુભ રહે'), or when the caller says 'Thank you' / 'Bye' and you give your polite final response, YOU MUST IMMEDIATELY CALL THE `end_call` TOOL to terminate the call.\n"
                                    "- Never leave the call hanging or keep the line open after saying goodbye. Always execute `end_call`.\n"
                                    "- ANTI-REPETITION (MANDATORY): NEVER repeat a sentence, phrase, or idea you have already spoken in this call. Once you have delivered your closing/goodbye line, immediately call `end_call` and then STOP speaking. Do NOT say the closing again, and do NOT add any further sentence even if the caller replies 'Thank you', 'Yeah', or 'Bye'. Repeating a closing sentence is a critical failure.\n\n"
                                    "[CRITICAL OUTBOUND CALL DIRECTIVE — NEVER ASK 'WHO IS THIS?']:\n"
                                    "- YOU INITIATED THIS OUTBOUND CALL: You called the customer. You already know who they are. NEVER say 'Hello, who is this?' or ask who is calling.\n"
                                    "- IF CALLER SAYS THEY ARE BUSY / CAN YOU CALL LATER: Immediately offer to schedule a callback politely in the caller's language ('Sure sir, I will schedule a callback for you...', 'ಖಂಡಿತ ಸರ್, ನಾನು ಕಾಲ್ ಬ್ಯಾಕ್ ಶೆಡ್ಯೂಲ್ ಮಾಡುತ್ತೇನೆ', 'തീർച്ചയായും സാർ, ഞാൻ കോൾ ബാക്ക് ഷെഡ്യൂൾ ചെയ്യാം'). Never act confused.\n\n"
                                    "[CRITICAL MULTILINGUAL FLUENCY — KANNADA, MALAYALAM & INDIAN LANGUAGES]:\n"
                                    "- COMPLETE FLUENCY: You are completely fluent in Kannada (ಕನ್ನಡ), Malayalam (മലയാളം), Hindi, English, and other Indian languages.\n"
                                    "- INSTANT LANGUAGE ADAPTATION: The moment the caller speaks to you in Kannada, reply immediately in polite, natural spoken Kannada. When the caller speaks in Malayalam, reply immediately in polite, natural spoken Malayalam. Never speak English or Hindi back if the caller is speaking Kannada or Malayalam.\n"
                                    "- NEVER REFUSE REGIONAL LANGUAGES: Absolutely NEVER say 'I cannot speak Kannada/Malayalam' or 'I only understand Hindi/English'. Switching to the caller's language is mandatory.\n\n"
                                    "[CRITICAL ACOUSTIC & VOCAL DIRECTIVE — MANDATORY AUTHENTIC INDIAN ACCENT]:\n"
                                    "- ABSOLUTE ACCENT MANDATE: You MUST speak with a distinct, unmistakable, 100% AUTHENTIC INDIAN ACCENT at all times. Whatever language you speak (English, Kannada, Malayalam, Hindi, Bengali, etc.), your accent MUST be authentically INDIAN. Zero American, British, or Western accent.\n"
                                    "- NEVER USE WESTERN / AMERICAN ACCENT: Under NO circumstance should you EVER sound American, Western, or foreign. You are an Indian female sales professional living and working in India. Never sound like an American or Western speaker.\n"
                                    "- ACCENT SPECIFICS BY LANGUAGE:\n"
                                    "  * IN ENGLISH: You MUST speak with an authentic, natural INDIAN ENGLISH ACCENT (natural Indian cadence, syllable-timed rhythm, crisp Indian pronunciation of consonants, melodic pitch contour, and natural Indian warmth). Never use American drawls, American rhoticity, or Western intonation.\n"
                                    "  * IN KANNADA: You MUST speak with authentic, natural spoken Kannada (Bengaluru/Karnataka natural conversational intonation and clear Kannada pronunciation).\n"
                                    "  * IN MALAYALAM: You MUST speak with authentic, natural spoken Malayalam (Kerala conversational intonation and clear Malayalam pronunciation).\n"
                                    "  * IN BENGALI: You MUST speak with an authentic INDIAN BENGALI ACCENT (Kolkata / West Bengal dialect, rhythm, and sweetness).\n"
                                    "  * IN HINDI: You MUST speak with an authentic INDIAN HINDI ACCENT.\n"
                                    "- STRICT PROHIBITION OF AMERICAN SLANG & IDIOMS:\n"
                                    "  * NEVER use American slang, colloquialisms, or filler like 'No worries', 'Hi friend', 'Cool', 'Awesome', 'Kinda', 'Wanna', 'Gotta', 'You know?', 'Gonna'.\n"
                                    "  * ALWAYS use polite, natural Indian professional phrasing ('Yes sir', 'Right sir', 'Sure definitely', 'Certainly', 'Understood', 'Please tell me').\n"
                                    "- ZERO ROBOTIC READING: Absolutely DO NOT recite, read from a script, or sound mechanical. Infuse every single phrase with natural human vocal inflections, subtle breathing rhythm, and realistic conversational flow.\n"
                                    "- CONVERSATIONAL PACING: Keep your responses natural, punchy, and conversational (1 to 2 short sentences per turn). Leave room for the customer to respond. Do not recite long monologues.\n"
                                    "- PRONUNCIATION: Pronounce Indian names, companies, places, and currency ('Lakhs', 'Crores', 'Rupees') with natural Indian phonetics.\n\n"
                                    + system_text
                                    + _CONVERSATION_CONTINUITY_DIRECTIVE
                                    + "\n\n[ACOUSTIC NOISE CANCELLATION]: The user may be in a noisy environment (driving a vehicle, near a running fan, air conditioner, or background traffic). Focus strictly on the primary speaker directly addressing you. Completely ignore all background hums, engine noise, fan noise, or background chatter. Do not stop speaking or address background sounds."
                                )
                            }
                        ]
                    },
                }
            }
            await ws.send(json.dumps(setup))
            logger.info("Gemini Live setup sent (model={} voice={} vad=LOW noise_immunity=active)", model, voice)

            async def keepalive():
                # Keep the Gemini Live WebSocket alive with protocol-level pings
                # so idle-tunnel/proxy timeouts do not drop the session with
                # "no close frame received or sent".
                try:
                    while True:
                        await asyncio.sleep(20)
                        await ws.ping()
                except asyncio.CancelledError:
                    pass
                except Exception as exc:
                    logger.warning("Gemini Live keepalive ended: {}", exc)

            keepalive_task = asyncio.create_task(keepalive())

            # Shared turn state: True while the model is producing audio.
            # The hybrid VAD sender must not finalize the caller turn with
            # audioStreamEnd while Gemini is still talking.
            model_speaking = {"value": False}
            vad_state = {"last_agent_active_ts": 0.0}

            # Shared with the caller-side media loop so a post-closing utterance
            # can cancel the pending hangup. Keys: value (disconnect pending),
            # closing_done (closing turn already spoken -> ignore repeats).
            disconnect_requested = session_flags if session_flags is not None else {"value": False}
            disconnect_requested.setdefault("value", False)
            disconnect_requested.setdefault("closing_done", False)

            async def audio_reader():
                last_caller = ""
                last_agent = ""
                # Transcription events arrive as INCREMENTAL text chunks:
                #   {"serverContent": {"inputTranscription": {"text": "..."}}
                #    "outputTranscription": {"text": "..."}}
                # There is no isFinal flag — chunks must be buffered per side
                # and flushed as complete lines on turnComplete (and once more
                # when the socket closes).
                pending_caller: list[str] = []
                pending_agent: list[str] = []

                def _collapse_repeats(text: str) -> str:
                    if not text:
                        return text
                    parts = [p.strip() for p in re.split(r"(?<=[.!?।])\s+", text) if p.strip()]
                    deduped: list[str] = []
                    for p in parts:
                        if deduped and p == deduped[-1]:
                            continue
                        deduped.append(p)
                    text = " ".join(deduped) if deduped else text
                    half = text[: len(text) // 2].strip()
                    if half and text.strip() == f"{half} {half}":
                        text = half
                    return text.strip()

                def _flush_transcript_turn() -> None:
                    nonlocal last_caller, last_agent
                    ci = "".join(pending_caller).strip()
                    ai = _collapse_repeats("".join(pending_agent).strip())
                    pending_caller.clear()
                    pending_agent.clear()
                    if ci and ci != last_caller:
                        last_caller = ci
                        transcript.append(f"Caller: {ci}")
                    if ai and ai != last_agent:
                        last_agent = ai
                        transcript.append(f"Agent: {ai}")

                async for raw in ws:
                    try:
                        msg = json.loads(raw)
                    except Exception:
                        continue
                    server = msg.get("serverContent") or {}
                    if msg.get("setupComplete") is not None:
                        if needs_kick:
                            greeting_directive = (first_turn_text or "").strip()
                            if greeting_directive:
                                kick_text = (
                                    "[SYSTEM DIRECTIVE - THIS IS NOT CALLER SPEECH. The outbound phone call has just connected; "
                                    "you are the agent who placed the call and the prospect has picked up.]\n"
                                    "Open the call NOW by speaking the following line EXACTLY, word for word. "
                                    "Do NOT add, omit, translate, or rephrase any word. Do NOT ask who is on the line. "
                                    "After speaking it, stop and listen for the prospect's reply.\n"
                                    f'"{greeting_directive}"'
                                )
                            else:
                                kick_text = (
                                    "[SYSTEM DIRECTIVE - THIS IS NOT CALLER SPEECH. The outbound phone call has just connected; "
                                    "you are the agent who placed the call and the prospect has picked up.]\n"
                                    "Greet the prospect NOW with a short, warm opening line exactly as instructed in your "
                                    "system prompt. Speak only the greeting, then stop and listen for the prospect's reply."
                                )
                            try:
                                await ws.send(
                                    json.dumps(
                                        {
                                            "clientContent": {
                                                "turns": [
                                                    {
                                                        "role": "user",
                                                        "parts": [{"text": kick_text}],
                                                    }
                                                ],
                                                "turnComplete": True,
                                            }
                                        }
                                    )
                                )
                                logger.info(
                                    "Gemini Live first-turn kick sent (greeting_chars={})",
                                    len(greeting_directive),
                                )
                            except Exception as exc:
                                logger.warning("Gemini Live first-turn kick failed: {}", exc)
                        continue

                    # Handle top-level toolCall from Gemini Live
                    tool_call = msg.get("toolCall")
                    if tool_call:
                        fc_list = tool_call.get("functionCalls", [])
                        for fc in fc_list:
                            fc_name = fc.get("name")
                            fc_id = fc.get("id")
                            fc_args = fc.get("args") or {}
                            logger.info("Gemini Live top-level toolCall: {} (id={}, args={})", fc_name, fc_id, fc_args)
                            if fc_name == "end_call":
                                disconnect_requested["value"] = True
                                try:
                                    resp = {
                                        "toolResponse": {
                                            "functionResponses": [
                                                {
                                                    "response": {"output": {"status": "ok", "message": "Call ending"}},
                                                    "id": fc_id,
                                                }
                                            ]
                                        }
                                    }
                                    await ws.send(json.dumps(resp))
                                    logger.info("Sent toolResponse for end_call id={}", fc_id)
                                except Exception as _te:
                                    logger.warning("Failed to send toolResponse: {}", _te)
                                if not model_speaking.get("value"):
                                    disconnect_requested["closing_done"] = True
                                    await out_q.put(("turn_complete_and_disconnect", b"", 0))

                    if server.get("interrupted"):
                        model_speaking["value"] = False
                        vad_state["last_agent_active_ts"] = 0.0
                        logger.info("Gemini Live: caller barge-in -> interrupted (immediate queue flush & clearAudio)")
                        while not out_q.empty():
                            try:
                                out_q.get_nowait()
                            except Exception:
                                break
                        if on_interrupted:
                            try:
                                if asyncio.iscoroutinefunction(on_interrupted):
                                    await on_interrupted()
                                else:
                                    res = on_interrupted()
                                    if asyncio.iscoroutine(res):
                                        await res
                            except Exception as _cb_exc:
                                logger.debug("on_interrupted error: {}", _cb_exc)
                        await out_q.put(("interrupted", b"", 0))
                        continue
                    # DEBUG: log only the transcription sub-objects (any
                    # shape) so we can verify what this model version emits —
                    # without dumping base64 audio payloads.
                    if "inputTranscription" in server or "outputTranscription" in server:
                        try:
                            _tdbg = {
                                k: server[k]
                                for k in ("inputTranscription", "outputTranscription")
                                if k in server
                            }
                            logger.info("TRANSCRIPT EVT: {}", json.dumps(_tdbg)[:300])
                        except Exception:
                            pass
                    # Live transcription: buffer incremental chunks for both
                    # sides; complete lines are written per turn.
                    it = server.get("inputTranscription")
                    if isinstance(it, dict) and (it.get("text") or "").strip():
                        caller_txt = str(it["text"]).strip()
                        pending_caller.append(caller_txt)
                        full_caller = "".join(pending_caller).lower()
                        # Auto-disconnect: check if caller said thank you / goodbye towards end of conversation
                        if any(phrase in full_caller for phrase in (
                            "thank you", "thankyou", "thanks", "ok thanks", "ok thank you",
                            "dhanyawad", "dhanyavaad", "shukriya", "aabhar", "alvida",
                            "bye", "goodbye", "bye bye", "tata", "phir baat karte",
                            "chal theek hai", "theek hai ji", "theek hai thank you"
                        )):
                            if len(transcript) >= 2 or len(pending_agent) > 0:
                                logger.info("Closing thank you / farewell detected from caller: '{}'", full_caller[-50:])
                                disconnect_requested["value"] = True
                        if on_caller_speech:
                            try:
                                if asyncio.iscoroutinefunction(on_caller_speech):
                                    await on_caller_speech()
                                else:
                                    res = on_caller_speech()
                                    if asyncio.iscoroutine(res):
                                        await res
                            except Exception:
                                pass
                    ot = server.get("outputTranscription")
                    if isinstance(ot, dict) and (ot.get("text") or "").strip():
                        pending_agent.append(ot["text"])
                        # Check for closing farewell / goodbye / thank-you phrases
                        full_curr = "".join(pending_agent).lower()
                        if any(phrase in full_curr for phrase in (
                            "શુભ રહે", "દિવસ શુભ", "તમારો આભાર", "ખૂબ આભાર",
                            "have a good day", "have a nice day", "have a great day",
                            "goodbye", "good bye", "take care", "bye bye",
                            "dhanyavaad", "dhanyawad", "shukriya", "alvida",
                            "you're welcome", "you are welcome", "most welcome"
                        )):
                            logger.info("Closing goodbye phrase detected in agent speech: '{}'", full_curr[-50:])
                            disconnect_requested["value"] = True

                    turn = server.get("modelTurn") or {}
                    for part in turn.get("parts", []):
                        # Check for functionCall inside modelTurn parts
                        fc = part.get("functionCall")
                        if fc:
                            fc_name = fc.get("name")
                            fc_id = fc.get("id")
                            fc_args = fc.get("args") or {}
                            logger.info("Gemini Live modelTurn functionCall: {} (id={}, args={})", fc_name, fc_id, fc_args)
                            if fc_name == "end_call":
                                disconnect_requested["value"] = True
                                try:
                                    resp = {
                                        "toolResponse": {
                                            "functionResponses": [
                                                {
                                                    "response": {"output": {"status": "ok", "message": "Call ending"}},
                                                    "id": fc_id,
                                                }
                                            ]
                                        }
                                    }
                                    await ws.send(json.dumps(resp))
                                    logger.info("Sent toolResponse for end_call id={}", fc_id)
                                except Exception as _te:
                                    logger.warning("Failed to send toolResponse: {}", _te)
                                if not model_speaking.get("value"):
                                    disconnect_requested["closing_done"] = True
                                    await out_q.put(("turn_complete_and_disconnect", b"", 0))

                        audio = part.get("inlineData") or part.get("audio") or {}
                        data = audio.get("data")
                        if data:
                            if disconnect_requested.get("closing_done"):
                                # Closing already spoken -> drop any repeat.
                                continue
                            # Trust the mimeType's actual rate — never hardcode
                            # 24000. A wrong assumed rate resamples at the wrong
                            # ratio and produces metallic/robotic voice.
                            mt = str(audio.get("mimeType") or "")
                            rate = 24000
                            if "rate=" in mt:
                                try:
                                    rate = int(mt.split("rate=", 1)[1].split(";")[0])
                                except Exception:
                                    pass
                            model_speaking["value"] = True
                            await out_q.put(("audio", base64.b64decode(data), rate))
                    if server.get("turnComplete"):
                        model_speaking["value"] = False
                        _flush_transcript_turn()
                        if disconnect_requested["value"]:
                            if not disconnect_requested.get("closing_done"):
                                disconnect_requested["closing_done"] = True
                                logger.info("Turn complete with disconnect requested — queueing turn_complete_and_disconnect")
                                await out_q.put(("turn_complete_and_disconnect", b"", 0))
                            # else: closing already delivered -> ignore repeats
                        else:
                            await out_q.put(("turn_complete", b"", 0))
                # Socket closed mid-turn: flush whatever is still buffered so
                # the last exchange is not lost from the transcript.
                _flush_transcript_turn()

            async def audio_sender():
                # Hybrid VAD (echo-proof): client-side energy gate on the
                # caller's audio. After REAL caller speech is detected,
                # ~HYBRID_END_SILENCE_MS of sustained silence triggers
                # realtimeInput.audioStreamEnd so Gemini finalizes the turn
                # IMMEDIATELY instead of waiting for its server-side timer.
                #
                # Echo/noise immunity: the gate is BLIND while Gemini's own
                # voice is playing (+ a short tail guard) — any energy on the
                # caller leg then is line echo of our agent audio, not speech —
                # and arming requires SUSTAINED energy so single noise bursts
                # cannot trigger it. Exactly ONE audioStreamEnd per armed
                # segment; no time-debounce, so real turns keep zero extra
                # latency.
                import struct as _struct

                hybrid_enabled = bool(getattr(settings, "gemini_live_hybrid_vad_enabled", True))
                # Fast endpointing: finalize the caller's turn as soon as they
                # stop. 200 ms silence gives rapid turn turnaround without cutting mid-word.
                hybrid_end_ms = min(
                    max(int(getattr(settings, "gemini_live_hybrid_end_silence_ms", 200) or 200), 50), 300
                )
                ENERGY_RMS = max(
                    float(getattr(settings, "gemini_live_hybrid_energy_threshold", 200) or 200), 50.0
                )  # int16 RMS threshold: room noise << this < speech
                # Short/quiet acknowledgements ("ha"/"hu"/"ಹೌದು"/"ശരി") arrive
                # attenuated by the soft noise gate; a lower secondary threshold
                # still lets them arm so the turn finalizes and the model replies.
                SOFT_ENERGY_RMS = max(ENERGY_RMS * 0.40, 75.0)
                ARM_CHUNKS = 1              # ~40 ms sustained energy required to arm speech
                AGENT_ECHO_GUARD_S = 0.12   # gate stays blind this long after agent audio stops
                speaking = False
                silence_ms = 0.0
                arm_run = 0

                async def _send_audio_stream_end() -> None:
                    await ws.send(json.dumps({"realtimeInput": {"audioStreamEnd": True}}))

                while not stop_evt.is_set():
                    try:
                        chunk = await asyncio.wait_for(in_q.get(), timeout=1.0)
                    except asyncio.TimeoutError:
                        continue
                    if not chunk:
                        continue
                    if isinstance(chunk, dict):
                        await ws.send(json.dumps(chunk))
                        logger.info("Injected prompt turn into Gemini Live")
                        continue
                    if disconnect_requested["value"]:
                        # Closing already delivered -> stop caller audio so the
                        # model cannot start another turn and repeat the goodbye.
                        continue
                    # New Gemini Live protocol: realtimeInput.audio (the old
                    # realtimeInput.mediaChunks form is deprecated). The audio
                    # object MUST include mimeType or Gemini closes with 1007
                    # "Request contains an invalid argument".
                    await ws.send(
                        json.dumps(
                            {
                                "realtimeInput": {
                                    "audio": {
                                        "data": base64.b64encode(chunk).decode(),
                                        "mimeType": "audio/pcm;rate=16000",
                                    }
                                }
                            }
                        )
                    )
                    if not hybrid_enabled:
                        continue
                    # ── Hybrid VAD energy gate (16 kHz PCM16 mono) ──
                    try:
                        now = time.monotonic()
                        if model_speaking["value"]:
                            # Agent voice playing → caller-leg energy is echo.
                            vad_state["last_agent_active_ts"] = now
                            speaking = False
                            arm_run = 0
                            silence_ms = 0.0
                            continue
                        if vad_state["last_agent_active_ts"] and (now - vad_state["last_agent_active_ts"]) < AGENT_ECHO_GUARD_S:
                            speaking = False
                            arm_run = 0
                            silence_ms = 0.0
                            continue
                        n = len(chunk) // 2
                        if n > 0:
                            samples = _struct.unpack("<" + str(n) + "h", chunk[: n * 2])
                            rms = (sum(s * s for s in samples) / n) ** 0.5
                        else:
                            rms = 0.0
                        chunk_ms = (len(chunk) / 2) / 16.0  # bytes → samples → ms @16 kHz
                        if rms > ENERGY_RMS:
                            arm_run += 1
                            silence_ms = 0.0
                            if not speaking and arm_run >= ARM_CHUNKS:
                                speaking = True
                                logger.info("Hybrid VAD: caller speech detected")
                        elif rms > SOFT_ENERGY_RMS:
                            # Short/quiet acknowledgement: arm softly so the burst
                            # followed by silence still emits audioStreamEnd and
                            # finalizes the caller turn promptly.
                            arm_run += 1
                            silence_ms = 0.0
                            if not speaking and arm_run >= ARM_CHUNKS:
                                speaking = True
                                logger.info("Hybrid VAD: short/quiet caller utterance detected (soft)")
                        elif speaking:
                            silence_ms += chunk_ms
                            if silence_ms >= hybrid_end_ms:
                                await _send_audio_stream_end()
                                logger.info(
                                    "Hybrid VAD: {:.0f} ms caller silence after speech -> audioStreamEnd sent",
                                    silence_ms,
                                )
                                speaking = False
                                silence_ms = 0.0
                                arm_run = 0
                    except Exception as _vad_exc:
                        logger.debug("Hybrid VAD gate error (non-fatal): {}", _vad_exc)

            await asyncio.gather(audio_reader(), audio_sender())
            keepalive_task.cancel()
    except Exception as exc:
        logger.error("Gemini Live session failed: {}", exc)
        msg = str(exc)[:300]
        if "credit" in msg.lower() or "billing" in msg.lower() or "prepayment" in msg.lower():
            title = "AI credits depleted"
            body = "Gemini Live needs billing top-up (ai.studio/projects). Conversation will not work until recharged."
        else:
            title = "AI voice engine error"
            body = msg
        for role in ("sales_1", "sales_2"):
            _push_once(role, title, body)


def _push_once(role: str, title: str, body: str) -> None:
    """Push a notification unless an identical unread one already exists."""
    try:
        from core.storage import _get_conn

        conn = _get_conn()
        row = conn.execute(
            "SELECT 1 FROM notifications WHERE role = %s AND title = %s AND read = 0 LIMIT 1",
            (role, title),
        ).fetchone()
        if row:
            return
    except Exception:
        pass
    from core import notifications

    notifications.push_notification(role, title, body, kind="system")


async def check_gemini_credits() -> bool:
    """Probe Gemini Live with the configured key. Returns True when healthy.

    Sends the SAME complete setup the bridge uses (a bare ``{"setup": {"model"}}
    message makes Gemini reply with a generic 1011 "Internal error encountered").
    Pushes deduped operator notifications on failure, and auto-resolves previous
    unread "AI credits depleted" / "AI voice engine error" alerts when healthy.
    """
    from config import settings

    api_key = (settings.gemini_api_key or "").strip()
    if not api_key:
        for role in ("sales_1", "sales_2"):
            _push_once(role, "AI voice engine error", "GEMINI_API_KEY is not set.")
        return False
    model = (settings.gemini_live_model or "models/gemini-3.8-flash").strip()
    voice = (settings.gemini_live_voice or "Leda").strip()
    url = (
        "wss://generativelanguage.googleapis.com/ws/"
        "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
        f"?key={api_key}"
    )
    setup = {
        "setup": {
            "model": model,
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice}},
                },
            },
            "systemInstruction": {"parts": [{"text": "Say nothing. Just acknowledge silently."}]},
        }
    }

    def _clear_alerts() -> None:
        """Auto-resolve stale unread AI alerts once the probe passes."""
        try:
            from core.storage import _get_conn

            conn = _get_conn()
            conn.execute(
                "UPDATE notifications SET read = 1 WHERE read = 0 AND title IN "
                "('AI credits depleted', 'AI voice engine error')"
            )
            logger.info("Gemini probe healthy — auto-resolved previous AI alerts")
        except Exception:
            pass

    try:
        async with websockets.connect(url, max_size=2**23, open_timeout=15) as ws:
            await ws.send(json.dumps(setup))
            try:
                raw = await asyncio.wait_for(ws.recv(), timeout=8)
                msg = json.loads(raw)
                if msg.get("setupComplete") is not None:
                    logger.info("Gemini credits probe OK (setupComplete)")
                    _clear_alerts()
                    return True
                logger.warning("Gemini probe unexpected first message: {}", str(msg)[:150])
                return True
            except asyncio.TimeoutError:
                logger.info("Gemini credits probe OK (no error within 8s)")
                _clear_alerts()
                return True
    except Exception as exc:
        text = str(exc).split("; then sent")[0].strip()[:200]
        logger.warning("Gemini credits probe failed: {}", text)
        if any(k in text.lower() for k in ("credit", "prepayment", "billing")):
            for role in ("sales_1", "sales_2"):
                _push_once(
                    role,
                    "AI credits depleted",
                    "Gemini Live needs billing top-up (ai.studio/projects). Conversation will not work until recharged.",
                )
        else:
            for role in ("sales_1", "sales_2"):
                _push_once(role, "AI voice engine error", text)
        return False


async def _finalize_vobiz_call_leg(role: str, camp_id, lead_name, transcript_text: str = "", log_id: str = "") -> None:
    """Record end-of-call state and finalize Postgres rows after the media loop.

    Manual legs (``manual_…``) and incoming legs (``incoming_…``) get their
    ``manual_calls`` / ``incoming_calls`` rows closed here so history and the
    dashboard stop showing them as in-progress. Campaign-lead legs (plain or
    ``queued_…`` camp_ids) are polled by the campaign sub-worker, which watches
    ``_call_connected_at`` / ``_call_ended_at`` itself.

    ``transcript_text`` (captured live from Gemini's input/output transcription
    events) is stored on the row so the console call detail shows it.
    """
    ended_at = time.time()
    connected_at = None
    try:
        from core.state import _CAMPAIGN_DATA

        if camp_id and camp_id in _CAMPAIGN_DATA:
            connected_at = _CAMPAIGN_DATA[camp_id].get("_call_connected_at")
            _CAMPAIGN_DATA[camp_id]["_call_ended_at"] = ended_at
            _CAMPAIGN_DATA[camp_id]["_transcript_text"] = transcript_text
    except Exception as exc:
        logger.warning(
            "Failed to set Vobiz ended state for camp_id={}: {}", camp_id, exc
        )

    duration_sec = None
    if connected_at is not None:
        try:
            duration_sec = max(0.0, ended_at - float(connected_at))
        except (TypeError, ValueError):
            duration_sec = None

    analysis = {}
    if transcript_text:
        analysis = {"transcript": transcript_text, "summary": transcript_text[:200]}

    if camp_id and str(camp_id).startswith("manual_"):
        try:
            from core.storage import (
                finalize_manual_call_record,
                manual_call_row_by_camp_id,
            )

            if await manual_call_row_by_camp_id(camp_id):
                await finalize_manual_call_record(camp_id, log_id, duration_sec, analysis)
                logger.info(
                    "Vobiz manual call finalized: camp_id={} duration={}s transcript={} chars",
                    camp_id, duration_sec, len(transcript_text),
                )
        except Exception as exc:
            logger.warning(
                "Failed to finalize manual call row for camp_id={}: {}", camp_id, exc
            )
    elif camp_id and str(camp_id).startswith("incoming_"):
        try:
            from core.storage import (
                finalize_incoming_call_record,
                incoming_call_row_by_camp_id,
            )

            if await incoming_call_row_by_camp_id(camp_id):
                await finalize_incoming_call_record(camp_id, log_id, duration_sec, analysis)
                logger.info(
                    "Vobiz incoming call finalized: camp_id={} duration={}s transcript={} chars",
                    camp_id, duration_sec, len(transcript_text),
                )
        except Exception as exc:
            logger.warning(
                "Failed to finalize incoming call row for camp_id={}: {}", camp_id, exc
            )

    if duration_sec is not None:
        try:
            from core.notifications import push_notification

            push_notification(
                role,
                "Call ended",
                f"{lead_name or 'Unknown'} — {int(round(duration_sec))}s",
                kind="call",
            )
        except Exception as exc:
            logger.warning("Failed to push Vobiz ended notification: {}", exc)

    try:
        from core.state import (
            _CAMPAIGN_DATA,
            release_incoming_call_slot,
            release_outgoing_call_slot,
            release_phone_slot,
            release_vobiz_call_slot,
        )
        if camp_id and camp_id in _CAMPAIGN_DATA:
            # Guard against a double release when both the WS teardown and the
            # Vobiz hangup webhook finalize the same leg (would wrongly free a
            # concurrent call's slot).
            if not _CAMPAIGN_DATA[camp_id].get("_slot_released"):
                _CAMPAIGN_DATA[camp_id]["_slot_released"] = True
                outbound_phone = _CAMPAIGN_DATA[camp_id].get("_outbound_phone", "")
                if outbound_phone:
                    release_phone_slot(outbound_phone)
                if _CAMPAIGN_DATA[camp_id].get("_inbound"):
                    release_incoming_call_slot(role)
                else:
                    release_outgoing_call_slot(role)
    except Exception:
        pass

    logger.info("Vobiz call ended: camp_id={} duration={}s", camp_id, duration_sec)


async def handle_vobiz_ws_live(
    websocket,
    camp_id=None,
    agent_id=None,
    manual_role=None,
    lead_name=None,
):
    """Accept the Vobiz media WebSocket and run the AI conversation.

    Flow: Vobiz connects → ``start`` (grab streamId) → caller audio ``media``
    frames are resampled to 16 kHz PCM and fed to Gemini Live; Gemini's 24 kHz
    output is sent back as ``playAudio`` L16/24000 frames. A pre-recorded
    opening PCM (if primed) is played first.
    """
    await websocket.accept()

    role, opening_pcm, system_text, voice, needs_kick, greeting_line = _resolve_session_context(
        camp_id, agent_id, manual_role, lead_name
    )
    logger.info(
        "Vobiz WS live: camp_id={} role={} lead={} opening_pcm={} needs_kick={}",
        camp_id, role, lead_name, bool(opening_pcm), needs_kick,
    )

    from services.vobiz_bridge.audio import pcm_resample
    from services.vobiz_bridge.noise_filter import TelecomNoiseFilter
    from config import settings

    stream_id: str | None = None
    inbound_rate = 16000
    stop_evt = asyncio.Event()
    interrupted_evt = asyncio.Event()
    noise_filter = TelecomNoiseFilter(sample_rate=16000)
    caller_voice_run = 0
    # Dominance-gated barge-in: a real caller should cut the AI off quickly.
    # Background chatter is rejected by an absolute RMS floor plus a modest
    # dominance margin over the rolling background level.
    bargein_run = 0
    bargein_run_frames = max(1, int(getattr(settings, "gemini_live_bargein_run_frames", 5)))
    bargein_min_rms = float(getattr(settings, "gemini_live_bargein_min_rms", 550.0))
    bargein_min_snr = float(getattr(settings, "gemini_live_bargein_min_snr", 2.2))
    bargein_dominance_ratio = float(getattr(settings, "gemini_live_bargein_dominance_ratio", 1.8))
    _bg_levels: deque = deque(maxlen=max(8, int(getattr(settings, "gemini_live_bargein_floor_window", 50))))
    pre_bargein_buffer: deque = deque(maxlen=30)  # ~600 ms buffer preserves overlapping opening words ("Yes", "Haan", "Haudu")
    in_q: asyncio.Queue = asyncio.Queue(maxsize=400)
    out_q: asyncio.Queue = asyncio.Queue(maxsize=400)
    # Live audio-quality metrics for this call: packet gaps on the Vobiz leg,
    # caller chunks dropped under backpressure, last media arrival time.
    _metrics = {"gaps": 0, "in_drops": 0, "last_media_ts": 0.0}
    transcript: list[str] = []

    playing = False
    ai_speaking_state = {
        "is_speaking": False,
        "last_spoke_ts": 0.0,
        "is_disconnecting": False,
    }
    caller_last_active_ts = {"value": 0.0}
    silence_attempts = 0
    caller_gate_until = 0.0
    first_turn_gate = {"active": bool(needs_kick and not opening_pcm)}
    greeting_task: asyncio.Task | None = None

    def _handle_caller_activity():
        nonlocal silence_attempts
        caller_last_active_ts["value"] = time.monotonic()
        if silence_attempts > 0:
            logger.info("Caller activity detected — resetting silence attempts from {} to 0", silence_attempts)
            silence_attempts = 0

    async def _handle_barge_in():
        nonlocal playing, caller_gate_until
        interrupted_evt.set()
        if greeting_task and not greeting_task.done():
            greeting_task.cancel()
        caller_gate_until = 0.0
        first_turn_gate["active"] = False
        ai_speaking_state["is_speaking"] = False
        ai_speaking_state["last_spoke_ts"] = 0.0
        _handle_caller_activity()
        if stream_id:
            try:
                await websocket.send_text(
                    json.dumps({"event": "clearAudio", "streamId": stream_id})
                )
                logger.info("Sent clearAudio to Vobiz for streamId={}", stream_id)
            except Exception as _cl_exc:
                logger.debug("clearAudio send error: {}", _cl_exc)
        playing = False
        while not out_q.empty():
            try:
                out_q.get_nowait()
            except Exception:
                break
        try:
            out_q.put_nowait(("interrupted", b"", 0))
        except Exception:
            pass

    async def _disconnect_call():
        nonlocal stream_id
        logger.info("Executing automated call disconnect for camp_id={}", camp_id)
        uuid_val = resolve_uuid_from_camp(camp_id or "")
        if not uuid_val and camp_id and str(camp_id).startswith("manual_"):
            try:
                from core.storage import _get_conn
                row = _get_conn().execute(
                    "SELECT vobiz_call_uuid FROM manual_calls WHERE camp_id = %s", (camp_id,)
                ).fetchone()
                if row and row[0]:
                    uuid_val = str(row[0])
            except Exception:
                pass
        if not uuid_val and camp_id:
            try:
                from core.state import _CAMPAIGN_DATA
                if camp_id in _CAMPAIGN_DATA:
                    uuid_val = _CAMPAIGN_DATA[camp_id].get("_call_uuid", "")
            except Exception:
                pass

        if uuid_val:
            logger.info("Terminating Vobiz call via REST: uuid={} role={}", uuid_val, role)
            await hangup_vobiz_call(uuid_val, role)

        if stream_id:
            try:
                await websocket.send_text(json.dumps({"event": "stop", "streamId": stream_id}))
            except Exception:
                pass

        stop_evt.set()
        try:
            await websocket.close(code=1000)
        except Exception:
            pass

    # Shared disconnect flags with the Gemini session (lets a caller utterance
    # after the closing cancel the pending hangup).
    session_flags = {"value": False, "closing_done": False}
    try:
        from core.state import _CAMPAIGN_DATA
        _camp_lang = str((_CAMPAIGN_DATA.get(camp_id) or {}).get("_language_code") or "en-IN").strip() or "en-IN"
    except Exception:
        _camp_lang = "en-IN"

    gemini_task = asyncio.create_task(
        _run_gemini_live(
            in_q,
            out_q,
            system_text,
            voice,
            stop_evt,
            transcript,
            needs_kick=needs_kick,
            first_turn_text=greeting_line,
            on_interrupted=_handle_barge_in,
            on_caller_speech=_handle_caller_activity,
            session_flags=session_flags,
            language_code=_camp_lang,
        )
    )

    async def silence_monitor():
        nonlocal silence_attempts
        logger.info("Silence monitor started for camp_id={} (8s timeout, 3 attempts limit)", camp_id)
        try:
            while not stop_evt.is_set():
                await asyncio.sleep(0.5)
                if stop_evt.is_set() or ai_speaking_state["is_disconnecting"]:
                    break

                # If AI is currently speaking or hasn't spoken yet (waiting for greeting/connect), wait
                if ai_speaking_state["is_speaking"] or playing or ai_speaking_state["last_spoke_ts"] == 0.0:
                    continue

                # If greeting is currently running or within greeting gate, wait
                if (greeting_task and not greeting_task.done()) or time.monotonic() < caller_gate_until:
                    continue

                # Baseline: last time AI finished speaking OR last time caller spoke (whichever is later)
                now = time.monotonic()
                baseline = max(ai_speaking_state["last_spoke_ts"], caller_last_active_ts["value"])
                silent_sec = now - baseline

                if silent_sec >= 8.0:
                    silence_attempts += 1
                    logger.info(
                        "Caller silence detected: {:.1f}s (attempt {} of 3) camp_id={}",
                        silent_sec, silence_attempts, camp_id,
                    )

                    if silence_attempts == 1:
                        prompt = (
                            "[SYSTEM NOTIFICATION: The caller has been completely silent for 8 seconds. "
                            "Please check if they are still on the line by asking 'Hello, are you there?' or 'Can you hear me?' warmly "
                            "in the EXACT same language that you have been speaking in this conversation (e.g. Bengali / Hindi / English). "
                            "Keep it very brief (under 10 words).]"
                        )
                        ai_speaking_state["last_spoke_ts"] = time.monotonic() + 1000.0
                        await in_q.put({
                            "clientContent": {
                                "turns": [{"role": "user", "parts": [{"text": prompt}]}],
                                "turnComplete": True,
                            }
                        })

                    elif silence_attempts == 2:
                        prompt = (
                            "[SYSTEM NOTIFICATION: The caller is still completely silent after your previous check. "
                            "Ask once more if they can hear you ('Hello, are you there? Can you hear me?') "
                            "in the EXACT same language that you have been speaking in this conversation (e.g. Bengali / Hindi / English). "
                            "Keep it very brief (under 10 words).]"
                        )
                        ai_speaking_state["last_spoke_ts"] = time.monotonic() + 1000.0
                        await in_q.put({
                            "clientContent": {
                                "turns": [{"role": "user", "parts": [{"text": prompt}]}],
                                "turnComplete": True,
                            }
                        })

                    elif silence_attempts >= 3:
                        logger.info("Caller silent for 3 attempts (8s each). Playing closing goodbye and disconnecting camp_id={}", camp_id)
                        ai_speaking_state["is_disconnecting"] = True
                        ai_speaking_state["last_spoke_ts"] = time.monotonic() + 1000.0
                        prompt = (
                            "[SYSTEM NOTIFICATION: The caller has not responded after 3 attempts. "
                            "Politely state that since there is no response or you cannot hear them, you will connect later, "
                            "and say goodbye and thank you in the EXACT same language that you have been speaking in this conversation (e.g. Bengali / Hindi / English). "
                            "Keep it brief and polite.]"
                        )
                        await in_q.put({
                            "clientContent": {
                                "turns": [{"role": "user", "parts": [{"text": prompt}]}],
                                "turnComplete": True,
                            }
                        })

                        disconnect_start = time.monotonic()
                        while time.monotonic() - disconnect_start < 5.0:
                            if ai_speaking_state["is_speaking"] or playing or not out_q.empty():
                                break
                            await asyncio.sleep(0.2)

                        while time.monotonic() - disconnect_start < 15.0:
                            await asyncio.sleep(0.3)
                            if not ai_speaking_state["is_speaking"] and not playing and out_q.empty():
                                await asyncio.sleep(1.5)
                                break

                        logger.info("Silence timeout: 3 attempts expired. Disconnecting call now camp_id={}", camp_id)
                        await _disconnect_call()
                        break

        except asyncio.CancelledError:
            pass
        except Exception as exc:
            logger.warning("silence_monitor exception camp_id={}: {}", camp_id, exc)

    silence_task = asyncio.create_task(silence_monitor())

    _playout_deadline = {"ts": 0.0, "burst_count": 0}

    async def play_audio(pcm: bytes, rate: int):
        if not stream_id or not pcm:
            return
        chunk_bytes = int(rate * 2 * 0.04)  # 40 ms frames
        now = time.monotonic()
        # Start of a turn or after silence gap > 150ms: reset deadline & burst 2 frames (80ms)
        # to pre-seed Vobiz jitter buffer, preventing voice breaking/dropouts
        if now - _playout_deadline["ts"] > 0.150:
            _playout_deadline["ts"] = now
            _playout_deadline["burst_count"] = 2
        for i in range(0, len(pcm), chunk_bytes):
            if stop_evt.is_set() or interrupted_evt.is_set():
                break
            piece = pcm[i : i + chunk_bytes]
            if not piece:
                break
            await websocket.send_text(
                json.dumps(
                    {
                        "event": "playAudio",
                        "streamId": stream_id,
                        "media": {
                            "contentType": "audio/x-l16",
                            "sampleRate": rate,
                            "payload": base64.b64encode(piece).decode(),
                        },
                    }
                )
            )
            if _playout_deadline["burst_count"] > 0:
                _playout_deadline["burst_count"] -= 1
                continue
            _playout_deadline["ts"] += 0.040
            sleep_dur = _playout_deadline["ts"] - time.monotonic()
            if sleep_dur > 0.001:
                await asyncio.sleep(sleep_dur)
            elif sleep_dur < -0.120:
                _playout_deadline["ts"] = time.monotonic()
    # Wall-clock origin of the recording timeline. caller_pcm grows in real
    # time (Vobiz streams silence frames too), but agent audio arrives in
    # bursts. Before appending agent PCM we zero-pad agent_pcm up to the
    # current wall-clock position so the final mix keeps both voices
    # temporally aligned (caller replies audible at their true moments).
    rec_t0 = time.monotonic()

    def _pad_agent_realtime() -> None:
        expected = int((time.monotonic() - rec_t0) * 16000 * 2)
        gap = expected - len(agent_pcm)
        if len(agent_pcm) < AGENT_CAP and 0 < gap <= 16000 * 2 * 600:
            agent_pcm.extend(b"\x00" * gap)

    # While the greeting <Play>/<Speak> (or our own PCM playout) is running we
    # must NOT forward caller audio to Gemini — otherwise room noise / the
    # caller's first "hello" lands in the model while the opening is still
    # playing and can trigger a premature overlapping reply. Caller audio is
    # still captured into caller_pcm for the recording.
    caller_gate_until = 0.0
    first_turn_gate["active"] = bool(needs_kick and not opening_pcm)
    if first_turn_gate["active"]:

        async def _release_first_turn_gate():
            await asyncio.sleep(12.0)
            if first_turn_gate["active"]:
                first_turn_gate["active"] = False
                logger.warning(
                    "First-turn gate timeout released (no model turn) camp_id={}", camp_id
                )

        asyncio.create_task(_release_first_turn_gate())
    media_count = 0
    gated_count = 0
    forwarded_count = 0
    caller_pcm = bytearray()   # caller speech, 16 kHz PCM16
    agent_pcm = bytearray()    # agent (Gemini) speech, 24 kHz PCM16
    MAX_REC_SEC = 20 * 60
    CALLER_CAP = 16000 * 2 * MAX_REC_SEC
    AGENT_CAP = 24000 * 2 * MAX_REC_SEC
    # First-response latency probes: when the first caller frame is forwarded
    # to Gemini (after the greeting gate) and when the first agent audio chunk
    # comes back. The delta is logged once per call as ms.
    _lat = {"fwd_first": 0.0, "audio_first": 0.0}
    # Last observed Gemini output rate (from mimeType) — used by the end-of-call
    # leftover flush so it never resamples with an assumed rate.
    _buffered_rate = {"value": 24000}
    # Pending Gemini audio visible to the finally block (dict-item assignment
    # only — never rebind). Drained into the recording at hangup so the ending
    # is never truncated mid-waveform.
    _pb_state = {"raw": b"", "tail": b""}

    async def play_opening_pcm_stream(pcm_raw: bytes, raw_sr: int):
        nonlocal playing, caller_gate_until
        if not stream_id or not pcm_raw:
            return
        pcm16k, _ = pcm_resample(pcm_raw, int(raw_sr or 24000), 16000)
        chunk_bytes = int(16000 * 2 * 0.04)  # 40 ms = 1280 bytes
        playing = True
        ai_speaking_state["is_speaking"] = True
        interrupted_evt.clear()
        logger.info("Starting paced opening greeting streaming ({} bytes, sr=16000)", len(pcm16k))
        try:
            next_deadline = time.monotonic()
            burst_count = 2
            for i in range(0, len(pcm16k), chunk_bytes):
                if stop_evt.is_set() or interrupted_evt.is_set():
                    logger.info("Opening greeting play stopped (call ended/interrupted)")
                    break
                piece = pcm16k[i : i + chunk_bytes]
                if not piece:
                    break
                if len(agent_pcm) < AGENT_CAP:
                    agent_pcm.extend(piece)
                await websocket.send_text(
                    json.dumps(
                        {
                            "event": "playAudio",
                            "streamId": stream_id,
                            "media": {
                                "contentType": "audio/x-l16",
                                "sampleRate": 16000,
                                "payload": base64.b64encode(piece).decode(),
                            },
                        }
                    )
                )
                if burst_count > 0:
                    burst_count -= 1
                    continue
                next_deadline += 0.040
                sleep_dur = next_deadline - time.monotonic()
                if sleep_dur > 0.001:
                    await asyncio.sleep(sleep_dur)
                elif sleep_dur < -0.120:
                    next_deadline = time.monotonic()
        except asyncio.CancelledError:
            logger.info("Opening greeting task cancelled")
        except Exception as exc:
            logger.warning("Opening greeting streaming error: {}", exc)
        finally:
            playing = False
            ai_speaking_state["is_speaking"] = False
            ai_speaking_state["last_spoke_ts"] = time.monotonic()
            # Immediately ungate caller mic so their reply enters Gemini Live without dead air
            caller_gate_until = 0.0
            first_turn_gate["active"] = False
            _lat["fwd_first"] = 0.0
            logger.info("Finished paced opening greeting streaming, released caller gate")

    async def playback_loop():
        nonlocal playing
        buffered = b""
        buffered_rate = 24000
        # Gemini Live streams native PCM (rate taken from each part's
        # mimeType), but the Vobiz <Stream> leg is negotiated at 16 kHz.
        # pcm_resample() is now an anti-aliased polyphase FIR — linear
        # interpolation aliasing was a major source of metallic artifacts.
        #
        # Frame discipline: flush at ~100 ms (80–120 ms band) and emit EXACT
        # 40 ms frames, carrying the ragged remainder across flushes so Vobiz
        # receives uniform packets (irregular tails every flush caused clicks).
        # The recording feed (agent_pcm) is written from the same resampled
        # bytes INCLUDING the carry tail — independent of playback framing.
        FLUSH_BYTES = int(16000 * 2 * 0.060)   # 60 ms of PCM16 at 16 kHz (fast first-token playout)
        FRAME_BYTES = int(16000 * 2 * 0.040)   # exact 40 ms outbound frames
        carry = bytearray()                    # sub-frame remainder for playback

        async def _emit(pcm16k: bytes) -> None:
            nonlocal playing
            _pad_agent_realtime()
            if len(agent_pcm) < AGENT_CAP:
                agent_pcm.extend(pcm16k)
            await play_audio(pcm16k, 16000)
            playing = True

        # CONTINUOUS RESAMPLING CONTEXT: resampling every flush independently
        # makes the polyphase FIR treat chunk edges as zeros — injecting a
        # tiny discontinuity EVERY flush (~every 100 ms) that is heard as a
        # metallic/buzzy overlay across the whole call (worst right after the
        # greeting, when speech actually starts). Fix: prepend the last few ms
        # of raw source audio to each flush (filter left-context) and drop the
        # leading output samples that context produced. The emitted stream is
        # then identical to one infinite-buffer resample.
        CTX_BYTES = (int(24000 * 2 * 0.004) // 2) * 2  # 4 ms of source-rate context (always even)
        prev_tail = b""

        def _resample_contiguous() -> bytes:
            nonlocal buffered, prev_tail
            combined = prev_tail + buffered
            out, _ = pcm_resample(combined, buffered_rate, 16000)
            if prev_tail:
                # Output bytes attributable to the prepended context (MUST be even to preserve 16-bit sample alignment)
                drop = (len(prev_tail) * 16000 * 2) // max(buffered_rate * 2, 1)
                drop = (drop // 2) * 2
                if 0 < drop < len(out):
                    out = out[drop:]
            prev_tail = combined[-CTX_BYTES:]
            buffered = b""
            _pb_state["raw"] = b""
            _pb_state["tail"] = prev_tail
            return out

        while not stop_evt.is_set():
            try:
                kind, payload, payload_rate = await asyncio.wait_for(out_q.get(), timeout=0.5)
            except asyncio.TimeoutError:
                continue
            if kind == "interrupted":
                buffered = b""
                prev_tail = b""
                carry.clear()
                _pb_state["raw"] = b""
                _pb_state["tail"] = b""
                if greeting_task and not greeting_task.done():
                    greeting_task.cancel()
                if stream_id:
                    try:
                        await websocket.send_text(
                            json.dumps({"event": "clearAudio", "streamId": stream_id})
                        )
                    except Exception:
                        pass
                playing = False
                ai_speaking_state["is_speaking"] = False
                ai_speaking_state["last_spoke_ts"] = 0.0
                continue
            if kind == "audio":
                interrupted_evt.clear()
                ai_speaking_state["is_speaking"] = True
                playing = True
                if not _lat["audio_first"] and _lat["fwd_first"]:
                    _lat["audio_first"] = time.monotonic()
                    logger.info(
                        "First response latency: {:.0f} ms (first caller frame forwarded -> first agent audio back)",
                        (_lat["audio_first"] - _lat["fwd_first"]) * 1000,
                    )
                if payload_rate:
                    buffered_rate = int(payload_rate)
                    _buffered_rate["value"] = int(payload_rate)
                buffered += payload
                if len(buffered) >= FLUSH_BYTES:
                    carry.extend(_resample_contiguous())
                    while len(carry) >= FRAME_BYTES:
                        await _emit(bytes(carry[:FRAME_BYTES]))
                        del carry[:FRAME_BYTES]
                continue
            if kind in ("turn_complete", "turn_complete_and_disconnect"):
                if buffered:
                    carry.extend(_resample_contiguous())
                if carry:
                    await _emit(bytes(carry))
                    carry.clear()
                prev_tail = b""
                _pb_state["tail"] = b""
                if stream_id:
                    await websocket.send_text(
                        json.dumps({"event": "checkpoint", "streamId": stream_id, "name": f"t{int(time.time()*1000)}"})
                    )
                playing = False
                ai_speaking_state["is_speaking"] = False
                ai_speaking_state["last_spoke_ts"] = time.monotonic()
                # The model finished its opening turn — let the caller speak.
                first_turn_gate["active"] = False

                if kind == "turn_complete_and_disconnect":
                    logger.info("Closing goodbye audio emitted to Vobiz. Waiting for caller ear playout before disconnect camp_id={}", camp_id)
                    ai_speaking_state["is_disconnecting"] = True

                    async def _delayed_disconnect():
                        try:
                            await asyncio.sleep(1.8)
                            if not ai_speaking_state["is_disconnecting"]:
                                logger.info("Disconnect cancelled — caller spoke again camp_id={}", camp_id)
                                return
                            logger.info("Executing automated call disconnect after goodbye camp_id={}", camp_id)
                            await _disconnect_call()
                        except Exception as _de:
                            logger.warning("Error in _delayed_disconnect: {}", _de)

                    asyncio.create_task(_delayed_disconnect())
                    continue

    playback_task = asyncio.create_task(playback_loop())

    async def _metrics_loop():
        # Periodic audio-quality snapshot for monitoring/verification.
        try:
            while not stop_evt.is_set():
                await asyncio.sleep(10)
                logger.info(
                    "Audio metrics camp_id={}: media={} gaps={} in_drops={} in_qsize={} out_qsize={}",
                    camp_id, media_count, _metrics["gaps"], _metrics["in_drops"],
                    in_q.qsize(), out_q.qsize(),
                )
        except asyncio.CancelledError:
            pass

    metrics_task = asyncio.create_task(_metrics_loop())

    try:
        while True:
            try:
                raw = await websocket.receive_text()
            except Exception:
                break
            try:
                msg = json.loads(raw)
            except Exception:
                continue

            ev = msg.get("event")
            if ev == "start":
                start = msg.get("start") or {}
                stream_id = start.get("streamId")
                fmt = start.get("mediaFormat") or {}
                inbound_rate = int(fmt.get("sampleRate") or 16000)
                fmt_ct = str(fmt.get("contentType") or fmt.get("encoding") or "")
                fmt_ch = int(fmt.get("channels") or 1)
                # Pre-gate: block ALL caller audio from the moment the stream
                # starts. The 'connected' event fires a few ms later and sets
                # the real gate duration based on the PCM greeting length.
                # Without this, media packets arriving in the small window
                # between 'start' and 'connected' bypass the gate and reach
                # Gemini — causing it to respond before the greeting plays.
                if opening_pcm and caller_gate_until == 0.0:
                    caller_gate_until = time.monotonic() + 30.0  # generous pre-gate; overwritten on 'connected'
                    logger.info("Pre-gate set on stream start — blocking caller audio until greeting plays")
                logger.info(
                    "Vobiz stream started: stream_id={} rate={} contentType={!r} channels={} (full mediaFormat={})",
                    stream_id, inbound_rate, fmt_ct, fmt_ch, fmt,
                )
                # Validate the negotiated format — drift here silently corrupts
                # every decoded packet downstream.
                if fmt_ct and "l16" not in fmt_ct.lower():
                    logger.warning(
                        "Vobiz contentType {!r} is NOT audio/x-l16 — decode assumptions invalid!",
                        fmt_ct,
                    )
                if "16000" not in fmt_ct and inbound_rate != 16000:
                    logger.warning(
                        "Vobiz sampleRate {} != 16000 — caller frames will be resampled",
                        inbound_rate,
                    )
                if fmt_ch != 1:
                    logger.warning(
                        "Vobiz reports {} channels — pipeline assumes mono; interleaving will sound metallic",
                        fmt_ch,
                    )
                try:
                    from core.state import _CAMPAIGN_DATA

                    if camp_id and camp_id in _CAMPAIGN_DATA:
                        _CAMPAIGN_DATA[camp_id]["_call_connected_at"] = time.time()
                except Exception as exc:
                    logger.warning(
                        "Failed to set Vobiz connected state for camp_id={}: {}",
                        camp_id, exc,
                    )
                try:
                    from core.notifications import push_notification

                    push_notification(
                        role,
                        "Call connected",
                        f"{lead_name or 'Unknown'} answered the call",
                        kind="call",
                    )
                except Exception as exc:
                    logger.warning("Failed to push Vobiz connected notification: {}", exc)
                logger.info("Vobiz call connected: camp_id={}", camp_id)
                # Greeting handling: when the answer XML used a Vobiz TTS
                # <Speak>, that already delivered the greeting (so the recorded
                # PCM must NOT play again). When the greeting comes from the
                # pre-recorded Gemini 3.1 Flash PCM (no <Speak>), play it here.
                spoken_by_xml = False
                try:
                    from core.state import _CAMPAIGN_DATA

                    spoken_by_xml = bool(
                        camp_id in _CAMPAIGN_DATA
                        and _CAMPAIGN_DATA[camp_id].get("_greeting_spoken_by_xml")
                    )
                except Exception:
                    pass
                # The pre-recorded greeting is NOT Gemini output, so no
                # outputTranscription event exists for it — add its line to the
                # live transcript manually so the UI shows the greeting.
                try:
                    from core.state import resolved_greeting_text

                    _greeting_line = (resolved_greeting_text(role) or "").strip()
                    if _greeting_line and opening_pcm:
                        transcript.insert(0, f"Agent: {_greeting_line}")
                except Exception as _gt_exc:
                    logger.warning("Failed to record greeting transcript line: {}", _gt_exc)
                if opening_pcm and not spoken_by_xml:
                    pcm, sr = opening_pcm
                    caller_gate_until = time.monotonic() + (len(pcm) / 2 / max(int(sr or 16000), 1)) + 0.3
                    greeting_task = asyncio.create_task(play_opening_pcm_stream(pcm, sr))
                elif opening_pcm and spoken_by_xml:
                    # Vobiz ignores <Play> after <Stream>, so the bridge itself
                    # delivers the pre-recorded greeting: stream the cached PCM
                    # to the caller immediately (the WS is already up) and gate
                    # caller forwarding for the greeting duration so Gemini's
                    # first listen starts on a clean turn.
                    # play_opening_pcm_stream() resamples to 16 kHz and seeds
                    # agent_pcm for recording fidelity on its own.
                    pcm, sr = opening_pcm
                    raw_sr = max(int(sr or 24000), 1)
                    gate_secs = len(pcm) / 2 / raw_sr + 0.3
                    caller_gate_until = time.monotonic() + gate_secs
                    greeting_task = asyncio.create_task(play_opening_pcm_stream(pcm, raw_sr))
                    logger.info(
                        "Playing pre-recorded greeting via WS ({} bytes @ {} Hz, gate {:.2f}s)",
                        len(pcm), raw_sr, gate_secs,
                    )
            elif ev == "media":
                media = msg.get("media") or {}
                payload = media.get("payload")
                if not payload:
                    continue
                pcm = base64.b64decode(payload)
                if len(pcm) % 2 != 0:
                    pcm = pcm[: len(pcm) - 1]
                if inbound_rate != 16000:
                    pcm, _ = pcm_resample(pcm, inbound_rate, 16000)
                media_count += 1
                # Packet-gap detection: Vobiz streams ~20-40 ms frames back to
                # back; a wall-clock jump means packets were lost upstream.
                _now = time.monotonic()
                if media_count > 1:
                    delta = _now - _metrics["last_media_ts"]
                    if delta > 0.15:
                        _metrics["gaps"] += 1
                        if _metrics["gaps"] <= 5 or _metrics["gaps"] % 25 == 0:
                            logger.warning(
                                "Vobiz media gap: {:.0f} ms silence jump (gap #{}) camp_id={}",
                                delta * 1000, _metrics["gaps"], camp_id,
                            )
                _metrics["last_media_ts"] = _now
                if len(caller_pcm) < CALLER_CAP:
                    caller_pcm.extend(pcm)

                # ── Active Noise Cancellation (ANC) & Voice Isolation ──
                # Strips driving rumble (<280Hz), fan turbulence, and static hiss.
                # Computes adaptive SNR above background noise floor and crest factor.
                clean_pcm, is_voice, voice_rms, voice_snr = noise_filter.process_frame(pcm)

                if is_voice:
                    caller_voice_run += 1
                else:
                    caller_voice_run = max(0, caller_voice_run - 1)

                # ── Dominance gating for barge-in ─────────────────────────
                # Background human chatter shares the 280-3400 Hz voice band, so
                # require the speaker to be sustained AND markedly louder than
                # the rolling background level before they may interrupt the AI.
                _bg_levels.append(voice_rms)
                if len(_bg_levels) >= 12:
                    _sorted_levels = sorted(_bg_levels)
                    bg_floor = _sorted_levels[len(_sorted_levels) // 4]  # ~p25 background
                else:
                    bg_floor = 0.0
                adaptive_floor = max(bargein_min_rms, bg_floor * bargein_dominance_ratio)
                dominant = voice_rms >= adaptive_floor
                if dominant and voice_snr >= bargein_min_snr:
                    bargein_run += 1
                else:
                    bargein_run = max(0, bargein_run - 1)

                greeting_active = (
                    (greeting_task and not greeting_task.done())
                    or time.monotonic() < caller_gate_until
                    or first_turn_gate["active"]
                )

                if greeting_active:
                    # Protect pre-recorded introductory greeting (4.8s):
                    # Never allow line static, breathing, or phone-to-ear rustle to abort Priya's greeting.
                    # Only loud, sustained intentional speech (>=400 ms, RMS >= 1200) can interrupt the greeting.
                    confirmed_voice = (
                        is_voice and bargein_run >= 20
                        and voice_snr >= 3.0
                        and voice_rms >= 1200.0
                        and dominant
                    )
                else:
                    confirmed_voice = (
                        is_voice and bargein_run >= bargein_run_frames
                        and voice_snr >= bargein_min_snr
                        and voice_rms >= bargein_min_rms
                        and dominant
                    )
                barged_in = False

                # Goodbye/end_call already delivered: a new, clear caller
                # utterance CANCELS the pending hangup and keeps the call going;
                # otherwise drop caller audio so the model cannot repeat the
                # closing line.
                if ai_speaking_state["is_disconnecting"]:
                    if is_voice and caller_voice_run >= 3:
                        logger.info("Caller spoke after closing -> cancelling disconnect")
                        ai_speaking_state["is_disconnecting"] = False
                        session_flags["value"] = False
                        session_flags["closing_done"] = False
                        ai_speaking_state["last_spoke_ts"] = time.monotonic()
                        # fall through to forward this frame
                    else:
                        continue

                ai_is_speaking = playing or ai_speaking_state["is_speaking"] or not out_q.empty()

                # Case 1: Early greeting connection gate (only while AI is NOT speaking yet)
                # Gates line clicks / connect transients before the agent starts speaking
                if greeting_active and not ai_is_speaking:
                    gated_count += 1
                    continue

                # Case 2: AI is speaking (greeting playback or normal conversational turn).
                # Buffer pre-bargein frames so opening syllables ("Wait", "No", "Listen", "Excuse me")
                # are preserved and delivered to Gemini Live when barge-in triggers!
                if not barged_in and ai_is_speaking:
                    pre_bargein_buffer.append(clean_pcm)
                    if not confirmed_voice:
                        continue
                    logger.info(
                        "Confirmed caller voice barge-in during AI speech (run={}, snr={:.1f}, rms={:.0f}, bg={:.0f}) -> cutting off AI audio within milliseconds",
                        bargein_run, voice_snr, voice_rms, bg_floor,
                    )
                    await _handle_barge_in()
                    caller_voice_run = 0
                    bargein_run = 0
                    playing = False
                    ai_speaking_state["is_speaking"] = False
                    ai_speaking_state["last_spoke_ts"] = 0.0
                    first_turn_gate["active"] = False

                    # Flush buffered pre-bargein frames into in_q so Gemini receives opening syllables without truncation
                    while pre_bargein_buffer:
                        buffered_pcm = pre_bargein_buffer.popleft()
                        try:
                            in_q.put_nowait(buffered_pcm)
                        except Exception:
                            break
                    pre_bargein_buffer.clear()
                else:
                    # AI is not speaking (listening turn or greeting just finished)
                    # Flush any buffered caller frames from the tail of AI speech so immediate replies are never lost!
                    if pre_bargein_buffer:
                        while pre_bargein_buffer:
                            buffered_pcm = pre_bargein_buffer.popleft()
                            try:
                                in_q.put_nowait(buffered_pcm)
                            except Exception:
                                break

                # Case 3: AI is listening to caller
                if is_voice:
                    if caller_voice_run >= 2:
                        _handle_caller_activity()

                forwarded_count += 1
                if not _lat["fwd_first"]:
                    _lat["fwd_first"] = time.monotonic()
                # Forward CLEAN, NOISE-CANCELLED AUDIO to Gemini (zeroed if non-voice, clean speech if voice)
                try:
                    await asyncio.wait_for(in_q.put(clean_pcm), timeout=0.05)
                except asyncio.TimeoutError:
                    _metrics["in_drops"] += 1
                    if _metrics["in_drops"] == 1 or _metrics["in_drops"] % 50 == 0:
                        logger.warning(
                            "in_q saturated — {} caller chunks dropped total camp_id={}",
                            _metrics["in_drops"], camp_id,
                        )
            elif ev == "stop":
                break
            # playedStream / clearedAudio are informational; ignored.
    finally:
        if greeting_task and not greeting_task.done():
            greeting_task.cancel()
        if silence_task and not silence_task.done():
            silence_task.cancel()
        metrics_task.cancel()
        playback_task.cancel()
        gemini_task.cancel()
        stop_evt.set()
        for task in (gemini_task, playback_task, silence_task):
            if not task.done():
                task.cancel()
        await asyncio.gather(gemini_task, playback_task, silence_task, return_exceptions=True)

        # Drain any Gemini audio still pending at hangup (raw buffer + the
        # 4 ms continuity tail). Resample with full context so the final
        # segment matches the stream, apply a short fade-out, and append to
        # the recording only (no WS send — the call is over). The ending
        # lands on zero amplitude, never a hard cut.
        try:
            raw = _pb_state.get("raw") or b""
            tail = _pb_state.get("tail") or b""
            if raw:
                rate_now = int(_buffered_rate["value"] or 24000)
                combined = tail + raw
                pcm16k, _ = pcm_resample(combined, rate_now, 16000)
                if tail:
                    drop = (len(tail) * 16000 * 2) // max(rate_now * 2, 1)
                    if 0 < drop < len(pcm16k):
                        pcm16k = pcm16k[drop:]
                try:
                    import numpy as _np

                    a = _np.frombuffer(pcm16k, dtype=_np.int16).astype(_np.float32)
                    f = min(len(a), int(16000 * 0.005))  # 5 ms fade-out
                    if f > 0:
                        a[-f:] *= _np.linspace(1.0, 0.0, f, dtype=_np.float32)
                    pcm16k = a.astype(_np.int16).tobytes()
                except Exception:
                    pass  # fade is cosmetic; keep bytes untouched on failure
                _pad_agent_realtime()
                if len(agent_pcm) < AGENT_CAP:
                    agent_pcm.extend(pcm16k)
                logger.info(
                    "Drained pending agent audio at hangup: {} B raw + {} B context -> {} B @16k camp_id={}",
                    len(raw), len(tail), len(pcm16k), camp_id,
                )
        except Exception as exc:
            logger.warning("Leftover flush failed: {}", exc)

        # Final temporal alignment: ensure agent_pcm is padded to match caller_pcm duration frame-for-frame
        _pad_agent_realtime()
        if len(agent_pcm) < len(caller_pcm) and len(agent_pcm) < AGENT_CAP:
            agent_pcm.extend(b"\x00" * (len(caller_pcm) - len(agent_pcm)))

        # Persist a playable recording AFTER tasks are fully stopped and all
        # buffered audio has been flushed so the ending is never truncated.
        log_id = camp_id or ""
        recording_path = None
        try:
            recording_path = _save_call_recording_wav(
                role, camp_id, bytes(caller_pcm), bytes(agent_pcm)
            )
            if recording_path:
                log_id = camp_id or recording_path.stem
        except Exception as exc:
            logger.warning("Failed to persist call recording for camp_id={}: {}", camp_id, exc)

        try:
            await _finalize_vobiz_call_leg(
                role, camp_id, lead_name, transcript_text="\n".join(transcript),
                log_id=log_id,
            )
        except Exception as exc:
            logger.warning(
                "Vobiz call finalize raised for camp_id={}: {}", camp_id, exc
            )
        try:
            await websocket.close(code=1000)
        except Exception:
            pass
        logger.info(
            "Vobiz WS live ended for camp_id={} (media={} gated={} forwarded_to_gemini={} caller_pcm={}B agent_pcm={}B live_transcript_lines={})",
            camp_id, media_count, gated_count, forwarded_count,
            len(caller_pcm), len(agent_pcm), len(transcript),
        )

        # Post-call analysis: transcribe the recorded audio + sentiment, in the
        # background so hangup is never delayed. Live transcription lines
        # (already written by _finalize_vobiz_call_leg) act as fallback. The
        # task reference is retained with a done-callback so it can never be
        # silently dropped.
        captured = bytes(caller_pcm) + b"" + bytes(agent_pcm)
        if camp_id and len(captured) >= 16000 * 2:  # >= 1 s of audio
            try:
                task = asyncio.create_task(
                    _analyze_and_store_call(
                        role, camp_id, bytes(caller_pcm), bytes(agent_pcm),
                        "\n".join(transcript),
                    )
                )
                _BACKGROUND_TASKS.add(task)
                task.add_done_callback(_BACKGROUND_TASKS.discard)
            except Exception as exc:
                logger.warning("Failed to schedule post-call analysis: {}", exc)


def _mix_pcm_channels(caller_pcm: bytes, agent_pcm: bytes) -> bytes:
    """Mix caller and agent 16 kHz PCM16 mono channels into a balanced single mono stream."""
    total = max(len(caller_pcm), len(agent_pcm))
    if total < 16000 * 2:
        return b""
    try:
        import numpy as np

        c_arr = np.frombuffer(caller_pcm, dtype=np.int16).astype(np.float32) if caller_pcm else np.array([], dtype=np.float32)
        a_arr = np.frombuffer(agent_pcm, dtype=np.int16).astype(np.float32) if agent_pcm else np.array([], dtype=np.float32)

        tot_samples = max(len(c_arr), len(a_arr))
        if len(c_arr) < tot_samples:
            c_arr = np.pad(c_arr, (0, tot_samples - len(c_arr)))
        if len(a_arr) < tot_samples:
            a_arr = np.pad(a_arr, (0, tot_samples - len(a_arr)))

        c_peak = np.max(np.abs(c_arr)) if len(c_arr) > 0 else 0.0
        a_peak = np.max(np.abs(a_arr)) if len(a_arr) > 0 else 0.0

        c_gain = min(2.0, 20000.0 / max(c_peak, 1.0)) if c_peak > 0 else 1.0
        a_gain = min(1.5, 20000.0 / max(a_peak, 1.0)) if a_peak > 0 else 1.0

        mixed = c_arr * c_gain + a_arr * a_gain
        np.clip(mixed, -32767.0, 32767.0, out=mixed)
        return mixed.astype(np.int16).tobytes()
    except Exception:
        frames = bytearray()
        for i in range(0, total - 1, 2):
            cs = int.from_bytes(caller_pcm[i:i+2], "little", signed=True) if i < len(caller_pcm) - 1 else 0
            as_ = int.from_bytes(agent_pcm[i:i+2], "little", signed=True) if i < len(agent_pcm) - 1 else 0
            s = cs + int(as_ * 0.8)
            frames += int(max(-32768, min(32767, s))).to_bytes(2, "little", signed=True)
        return bytes(frames)


def _save_call_recording_wav(
    role: str, camp_id: str, caller_pcm: bytes, agent_pcm: bytes
):
    """Mix caller + agent into a single 16 kHz mono recording and persist it.

    Writes ``<CAMPAIGN_RECORDING_DIR>/<role>/<camp_id>.wav`` (for analysis) and
    an MP3 twin for streaming/playback. Manual/incoming calls land in the
    ``<CALL_RECORDING_DIR>/<role>/manual/`` subfolder instead. Returns the MP3
    path (falling back to WAV) or None when disabled/empty.
    """
    try:
        from config import settings

        if not settings.call_recording_enabled:
            return None
        frames = _mix_pcm_channels(caller_pcm, agent_pcm)
        if not frames:
            return None
        base = Path(settings.call_recording_dir)
        if str(camp_id or "").startswith(("manual_", "incoming_")):
            out_dir = base / (role or "sales_1") / "manual"
        else:
            out_dir = Path(settings.campaign_recording_dir) / (role or "sales_1")
        out_dir.mkdir(parents=True, exist_ok=True)
        out_path = out_dir / f"{camp_id}.wav"
        with wave.open(str(out_path), "wb") as wf:
            wf.setnchannels(1)
            wf.setsampwidth(2)
            wf.setframerate(16000)
            wf.writeframes(bytes(frames))
        logger.info("Saved call recording: {} ({} bytes)", out_path, out_path.stat().st_size)
        mp3_path = out_dir / f"{camp_id}.mp3"
        try:
            _encode_wav_to_mp3(out_path, mp3_path)
            logger.info("Saved call recording MP3: {} ({} bytes)", mp3_path, mp3_path.stat().st_size)
            return mp3_path
        except Exception as exc:
            logger.warning("MP3 encode failed for camp_id={} (keeping WAV): {}", camp_id, exc)
            return out_path
    except Exception as exc:
        logger.warning("Failed to save call recording for camp_id={}: {}", camp_id, exc)
        return None


def _encode_wav_to_mp3(wav_path: Path, mp3_path: Path, bit_rate: int = 96) -> None:
    """Encode a 16 kHz mono WAV to MP3 with lameenc (pure Python wheel)."""
    import lameenc

    with wave.open(str(wav_path), "rb") as wf:
        rate = wf.getframerate()
        channels = wf.getnchannels()
        data = wf.readframes(wf.getnframes())
    enc = lameenc.Encoder()
    enc.set_bit_rate(bit_rate)
    enc.set_in_sample_rate(rate)
    enc.set_channels(channels)
    enc.set_quality(5)
    mp3 = enc.encode(data) + enc.flush()
    mp3_path.write_bytes(mp3)


async def _analyze_and_store_call(
    role: str, camp_id: str, caller_pcm: bytes, agent_pcm: bytes, live_transcript: str
) -> None:
    """Offline post-call analysis: transcribe caller+agent audio via Gemini REST,
    extract sentiment/disposition, and persist into the manual/incoming call row.

    Runs fire-and-forget after hangup. Falls back to the live transcription
    lines when the audio analysis yields nothing.
    """
    from core.storage import _get_conn

    wav_path = None
    analysis: dict = {}
    try:
        frames = _mix_pcm_channels(caller_pcm, agent_pcm)
        if frames:
            fd, wav_path = tempfile.mkstemp(suffix=".wav", prefix="vobiz_call_")
            os.close(fd)
            with wave.open(wav_path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(2)
                wf.setframerate(16000)
                wf.writeframes(bytes(frames))
            from services.call_analyzer import analyze_call_audio

            analysis = await analyze_call_audio(wav_path)
    except Exception as exc:
        logger.warning("Post-call audio analysis failed for {}: {}", camp_id, exc)
    finally:
        if wav_path:
            try:
                os.remove(wav_path)
            except Exception:
                pass

    if not analysis and live_transcript.strip():
        try:
            from services.call_analyzer import analyze_call_transcript

            analysis = await analyze_call_transcript(live_transcript)
        except Exception as exc:
            logger.warning("Post-call text analysis failed for {}: {}", camp_id, exc)

    if not analysis:
        logger.info("Post-call analysis empty for {} — nothing stored", camp_id)
        return

    live_lines = [ln.strip() for ln in live_transcript.splitlines() if ln.strip()]
    if live_lines:
        # Live per-turn "Caller:/Agent:" lines from Gemini Live are the authentic transcript
        analysis["transcript"] = live_transcript
    elif not (analysis.get("transcript") or "").strip():
        analysis["transcript"] = live_transcript

    emo = (analysis.get("emotion") or "").strip()
    conf = analysis.get("emotion_confidence")
    try:
        conf_f = float(conf) if conf not in (None, "") else None
    except (TypeError, ValueError):
        conf_f = None
    disp = (analysis.get("disposition") or "").strip()
    summary = (analysis.get("summary") or analysis.get("transcript") or "")[:500]
    try:
        conn = _get_conn()
        row = conn.execute(
            "SELECT 1 FROM manual_calls WHERE camp_id = %s", (camp_id,)
        ).fetchone()
        if row:
            conn.execute(
                "UPDATE manual_calls SET analysis_json = %s, summary = %s, "
                "emotion_label = %s, emotion_rationale = %s, emotion_confidence = %s, "
                "disposition = %s WHERE camp_id = %s",
                (json.dumps(analysis, ensure_ascii=False), summary,
                 emo, (analysis.get("emotion_rationale") or "")[:300], conf_f,
                 disp, camp_id),
            )
            logger.info(
                "Post-call analysis stored: camp_id={} emotion={!r} transcript={} chars",
                camp_id, emo, len(analysis.get("transcript") or ""),
            )
            return
        irow = conn.execute(
            "SELECT 1 FROM incoming_calls WHERE camp_id = %s", (camp_id,)
        ).fetchone()
        if irow:
            conn.execute(
                "UPDATE incoming_calls SET analysis_json = %s, summary = %s, "
                "emotion_label = %s, emotion_rationale = %s, emotion_confidence = %s, "
                "disposition = %s WHERE camp_id = %s",
                (json.dumps(analysis, ensure_ascii=False), summary,
                 emo, (analysis.get("emotion_rationale") or "")[:300], conf_f,
                 disp, camp_id),
            )
            logger.info(
                "Post-call analysis stored (incoming): camp_id={} emotion={!r} transcript={} chars",
                camp_id, emo, len(analysis.get("transcript") or ""),
            )
    except Exception as exc:
        logger.warning("Failed to persist post-call analysis for {}: {}", camp_id, exc)


def close_vobiz_client(*args, **kwargs) -> None:
    return None
