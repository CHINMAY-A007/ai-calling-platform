from __future__ import annotations

import asyncio
import io
import json
import os
import re
import time
import uuid
import wave
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Request, HTTPException, UploadFile, File, Depends
from fastapi.responses import FileResponse, Response
from pydantic import BaseModel, Field
from loguru import logger

from core.auth import get_current_user, get_current_user_optional, _decode_jwt
from core.state import get_state, save_role_state, normalize_console_role, resolved_greeting_text, _CAMPAIGN_DATA
from core.role_sandbox import ALL_CONSOLE_ROLES, is_console_role
from core.utils import range_file_response
from config import settings
from core.outbound_numbers import resolve_outbound_from_number
from core.vobiz_credentials import resolve_vobiz_credentials


def _role_from_jwt(request: Request) -> str | None:
    """Extract role from JWT Authorization header, or None."""
    from core.auth import dashboard_role_for_token

    auth = request.headers.get("Authorization", "")
    if auth.startswith("Bearer "):
        payload = _decode_jwt(auth[7:])
        if payload and payload.get("role"):
            return dashboard_role_for_token(
                payload.get("email"),
                payload.get("role"),
            )
    return None


def _role_from_request(request: Request, default: str = "sales_1") -> str:
    """JWT role, or ``?role=sales_1|sales_2`` when the console role toggle is used."""
    from core.auth import console_role_from_request
    from core.state import normalize_console_role

    role_param = (request.query_params.get("role") or "").strip()
    if role_param:
        return normalize_console_role(role_param)
    return console_role_from_request(request, default=default)


def _verify_role_saved(role, *, prompt=None, rag=None, greeting=None):
    """Fail loudly when a DB write did not actually persist (e.g. DB down)."""
    st = get_state(role)
    bad = []
    if prompt is not None and (st.get("prompt") or "") != prompt:
        bad.append("prompt")
    if rag is not None and (st.get("rag") or "") != rag:
        bad.append("rag")
    if greeting is not None and (st.get("greeting_text") or "") != greeting:
        bad.append("greeting_text")
    if bad:
        raise HTTPException(
            500,
            "Save did not persist (" + ", ".join(bad) + ") - database unavailable. Nothing was saved.",
        )
from core.phone_norm import norm_phone_str
from core.greeting_pcm import load_recorded_greeting_pcm
from core.storage import insert_manual_call, mark_manual_call_failed
from core.utils import _build_opening_line
from core.worker import _prime_opening_audio
from services.call_recording import resolve_session_recording_path
from services.vobiz_bridge import make_vobiz_call

router = APIRouter(tags=["console"])


def _readable_transcript_lines(raw: str) -> tuple[str, list[str]]:
    """Return (joined readable text, list of lines) from JSONL or plain text."""
    lines_out: list[str] = []
    for line in (raw or "").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            obj = json.loads(line)
            role = obj.get("role") or obj.get("type", "")
            content = obj.get("content") or obj.get("text") or obj.get("message", "")
            if role in ("user", "assistant") and content:
                lines_out.append(f"{role.capitalize()}: {content.strip()}")
        except Exception:
            lines_out.append(line)
    if lines_out:
        return "\n".join(lines_out), lines_out
    return (raw or "").strip(), []


def _recommended_actions_from_analysis(analysis: dict) -> list[str]:
    bullets: list[str] = []
    disp = (analysis.get("disposition") or "").strip()
    if disp:
        bullets.append(f"Disposition: {disp}")
    ns = analysis.get("next_steps")
    if isinstance(ns, list):
        for x in ns:
            s = str(x).strip().lstrip("•-*").strip()
            if s:
                bullets.append(s)
        return bullets[:24]
    text = str(ns or "").strip()
    if text:
        parts = [p.strip().lstrip("•-*").strip() for p in re.split(r"[\n;]+", text)]
        parts = [p for p in parts if p]
        if parts:
            bullets.extend(parts)
        else:
            bullets.append(text)
    return bullets[:24]


def _manual_call_row_to_summary(row: dict) -> dict:
    log_id = row.get("log_id") or row.get("camp_id") or ""
    vobiz_uuid = (row.get("vobiz_call_uuid") or "").strip()
    db_rec_url = (row.get("recording_url") or "").strip()
    phone = row.get("to_phone") or ""
    import re as _re
    phone_clean = _re.sub(r"\D", "", phone)

    # Build the best recording URL — prefer Vobiz cloud
    if db_rec_url:
        m = _re.search(r"/Recording/([a-zA-Z0-9_\-]+)(?:\.(?:mp3|wav))?", db_rec_url)
        stream_url = f"/api/vobiz/recordings/{m.group(1)}/stream" if m else (
            f"/api/vobiz/recordings/lookup/{vobiz_uuid}/stream?to={phone_clean}" if vobiz_uuid else ""
        )
    elif vobiz_uuid:
        stream_url = f"/api/vobiz/recordings/lookup/{vobiz_uuid}/stream?to={phone_clean}"
    elif log_id:
        stream_url = f"/api/vobiz/recordings/lookup/{log_id}/stream?to={phone_clean}"
    else:
        stream_url = ""

    # A recording is available if Vobiz has a cloud URL, UUID, or the call completed
    recording_available = bool(stream_url) or bool(vobiz_uuid) or bool(db_rec_url)
    if not stream_url and recording_available:
        stream_url = f"/api/vobiz/recordings/lookup/{vobiz_uuid or log_id}/stream?to={phone_clean}"

    return {
        "id": row["id"],
        "role": row["role"],
        "camp_id": row["camp_id"],
        "to_phone": row["to_phone"],
        "callee_name": row["callee_name"],
        "status": row["status"],
        "started_at": row.get("started_at"),
        "ended_at": row.get("ended_at"),
        "duration_sec": row.get("duration_sec"),
        "disposition": row.get("disposition") or "",
        "summary": (row.get("summary") or "")[:400],
        "recording_available": recording_available,
        "recording_url": stream_url,
    }



def _manual_call_detail_response(row: dict) -> dict:
    from core.worker import _read_transcript_jsonl
    from core.call_outcome import enrich_call_outcome

    role = row["role"]
    log_id = row.get("log_id") or row.get("camp_id") or ""
    raw = _read_transcript_jsonl(role, log_id) if log_id else ""
    aj: dict = {}
    try:
        if (row.get("analysis_json") or "").strip():
            parsed = json.loads(row["analysis_json"])
            if isinstance(parsed, dict):
                aj = parsed
    except Exception:
        aj = {}
    recording_available = False
    vobiz_uuid_det = (row.get("vobiz_call_uuid") or "").strip()
    db_rec_url_det = (row.get("recording_url") or "").strip()
    if vobiz_uuid_det or db_rec_url_det or (log_id or "").strip():
        recording_available = True
    # Prefer flattened columns when present
    if not aj.get("summary") and row.get("summary"):
        aj = {**aj, "summary": row.get("summary")}
    if not aj.get("disposition") and row.get("disposition"):
        aj = {**aj, "disposition": row.get("disposition")}
    if not aj.get("next_steps") and row.get("next_steps"):
        aj = {**aj, "next_steps": row.get("next_steps")}
    if "next_action" not in aj:
        aj = {**aj, "next_action": None}
    if not aj.get("emotion_label") and row.get("emotion_label"):
        aj = {
            **aj,
            "emotion_label": row.get("emotion_label"),
            "emotion_rationale": row.get("emotion_rationale"),
            "emotion_confidence": row.get("emotion_confidence"),
        }
    rec_detail_url = ""
    if db_rec_url_det:
        m = re.search(r"/Recording/([a-zA-Z0-9_\-]+)(?:\.(?:mp3|wav))?", db_rec_url_det)
        if m:
            rec_detail_url = f"/api/vobiz/recordings/{m.group(1)}/stream"
    if not rec_detail_url and (vobiz_uuid_det or log_id):
        to_clean = re.sub(r"\D", "", row.get("to_phone") or "")
        rec_detail_url = f"/api/vobiz/recordings/lookup/{vobiz_uuid_det or log_id}/stream?to={to_clean}"

    resp = {
        "id": row["id"],
        "role": row["role"],
        "camp_id": row["camp_id"],
        "to_phone": row["to_phone"],
        "callee_name": row["callee_name"],
        "name": row.get("callee_name") or "Unknown",
        "phone": row.get("to_phone") or "",
        "status": row["status"],
        "outcome": row["status"],
        "direction": "Outbound",
        "call_type": "manual",
        "started_at": row.get("started_at"),
        "ended_at": row.get("ended_at"),
        "duration_sec": row.get("duration_sec"),
        "log_id": log_id,
        "transcript_raw": raw,
        "summary": aj.get("summary")
        or row.get("summary")
        or ((row.get("error") or "") if (row.get("status") or "") == "failed" else "")
        or "",
        "disposition": aj.get("disposition") or row.get("disposition") or "",
        "next_steps": aj.get("next_steps") or row.get("next_steps") or "",
        "analysis": aj,
        "error": row.get("error") or "",
        "recording_available": recording_available,
        "recording_url": rec_detail_url if recording_available else "",
    }
    return enrich_call_outcome(resp, raw_transcript_override=raw)


def _incoming_call_row_to_summary(row: dict) -> dict:
    log_id = row.get("log_id") or row.get("camp_id") or ""
    vobiz_uuid = (row.get("vobiz_call_uuid") or "").strip()
    db_rec_url = (row.get("recording_url") or "").strip()
    from_phone = row.get("from_phone") or ""
    import re as _re
    from_clean = _re.sub(r"\D", "", from_phone)

    stream_url = ""
    if db_rec_url:
        m = _re.search(r"/Recording/([a-zA-Z0-9_\-]+)(?:\.(?:mp3|wav))?", db_rec_url)
        stream_url = f"/api/vobiz/recordings/{m.group(1)}/stream" if m else ""
    if not stream_url and vobiz_uuid:
        stream_url = f"/api/vobiz/recordings/lookup/{vobiz_uuid}/stream?from={from_clean}"
    elif not stream_url and log_id:
        stream_url = f"/api/vobiz/recordings/lookup/{log_id}/stream?from={from_clean}"

    # Recording is available if Vobiz has a cloud URL, UUID, or call has a log
    recording_available = bool(stream_url) or bool(vobiz_uuid) or bool(db_rec_url) or bool(log_id)
    if not stream_url and recording_available:
        stream_url = f"/api/vobiz/recordings/lookup/{vobiz_uuid or log_id}/stream?from={from_clean}"

    return {
        "id": row["id"],
        "role": row["role"],
        "camp_id": row["camp_id"],
        "from_phone": row["from_phone"],
        "caller_name": row.get("caller_name") or "",
        "callee_name": row.get("caller_name") or "",
        "status": row["status"],
        "started_at": row.get("started_at"),
        "ended_at": row.get("ended_at"),
        "duration_sec": row.get("duration_sec"),
        "disposition": row.get("disposition") or "",
        "summary": (row.get("summary") or "")[:400],
        "recording_available": recording_available,
        "recording_url": stream_url,
    }


def _incoming_call_detail_response(row: dict) -> dict:
    from core.worker import _read_transcript_jsonl
    from core.call_outcome import enrich_call_outcome

    role = row["role"]
    log_id = row.get("log_id") or row.get("camp_id") or ""
    raw = _read_transcript_jsonl(role, log_id) if log_id else ""
    aj: dict = {}
    try:
        if (row.get("analysis_json") or "").strip():
            parsed = json.loads(row["analysis_json"])
            if isinstance(parsed, dict):
                aj = parsed
    except Exception:
        aj = {}
    recording_available = False
    vobiz_uuid_in = (row.get("vobiz_call_uuid") or "").strip()
    db_rec_url_in = (row.get("recording_url") or "").strip()
    if vobiz_uuid_in or db_rec_url_in or (log_id or "").strip():
        recording_available = True
    if not aj.get("summary") and row.get("summary"):
        aj = {**aj, "summary": row.get("summary")}
    if not aj.get("disposition") and row.get("disposition"):
        aj = {**aj, "disposition": row.get("disposition")}
    if not aj.get("next_steps") and row.get("next_steps"):
        aj = {**aj, "next_steps": row.get("next_steps")}
    if "next_action" not in aj:
        aj = {**aj, "next_action": None}
    if not aj.get("emotion_label") and row.get("emotion_label"):
        aj = {
            **aj,
            "emotion_label": row.get("emotion_label"),
            "emotion_rationale": row.get("emotion_rationale"),
            "emotion_confidence": row.get("emotion_confidence"),
        }

    rec_in_detail_url = ""
    if db_rec_url_in:
        m = re.search(r"/Recording/([a-zA-Z0-9_\-]+)(?:\.(?:mp3|wav))?", db_rec_url_in)
        if m:
            rec_in_detail_url = f"/api/vobiz/recordings/{m.group(1)}/stream"
    if not rec_in_detail_url and (vobiz_uuid_in or log_id):
        from_clean = re.sub(r"\D", "", row.get("from_phone") or "")
        rec_in_detail_url = f"/api/vobiz/recordings/lookup/{vobiz_uuid_in or log_id}/stream?from={from_clean}"

    resp = {
        "id": row["id"],
        "role": row["role"],
        "camp_id": row["camp_id"],
        "from_phone": row["from_phone"],
        "caller_name": row["caller_name"],
        "callee_name": row.get("caller_name") or "",
        "lead_name": row.get("caller_name") or "",
        "name": row.get("caller_name") or "Unknown",
        "phone": row.get("from_phone") or "",
        "status": row["status"],
        "outcome": row["status"],
        "direction": "Inbound",
        "call_type": "incoming",
        "started_at": row.get("started_at"),
        "ended_at": row.get("ended_at"),
        "duration_sec": row.get("duration_sec"),
        "log_id": log_id,
        "transcript_raw": raw,
        "summary": aj.get("summary")
        or row.get("summary")
        or ((row.get("error") or "") if (row.get("status") or "") == "failed" else "")
        or "",
        "disposition": aj.get("disposition") or row.get("disposition") or "",
        "next_steps": aj.get("next_steps") or row.get("next_steps") or "",
        "analysis": aj,
        "error": row.get("error") or "",
        "recording_available": recording_available,
        "recording_url": rec_in_detail_url if recording_available else "",
    }
    return enrich_call_outcome(resp, raw_transcript_override=raw)


def _pcm_s16le_to_wav(pcm: bytes, sample_rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm)
    return buf.getvalue()


@router.get("/api/tuning")
async def get_tuning(request: Request):
    role = _role_from_request(request)
    logger.info("get_tuning role={!r} qparams={}", role, dict(request.query_params))
    state = get_state(role)

    from core.opening_line import packaged_fallback_greeting
    from core.role_sandbox import coerce_role_prompt, coerce_role_rag, coerce_stored_greeting
    from prompts.priya import get_role_prompt_text, get_role_rag_source_text

    # Packaged files are first-run defaults for the built-in roles only.
    # A dynamically created sandbox must start EMPTY (not Lila/AICall).
    if role in ALL_CONSOLE_ROLES:
        file_prompt = get_role_prompt_text(role)
        file_rag = get_role_rag_source_text(role)
    else:
        file_prompt = ""
        file_rag = ""
    prompt = coerce_role_prompt(role, state.get("prompt", ""), file_prompt)
    rag = coerce_role_rag(role, state.get("rag", ""), file_rag)
    gt = coerce_stored_greeting(role, state.get("greeting_text"))
    greeting = gt if gt else packaged_fallback_greeting(role)

    # Prompt Management page — named sections stored in role_state.prompt_parts.
    try:
        parts = dict(state.get("prompt_parts") or {})
    except Exception:
        parts = {}
    prompts = {
        "system": parts.get("system") or prompt or file_prompt,
        "greeting": parts.get("greeting") or greeting,
        "fallback": parts.get("fallback") or "",
        "escalation": parts.get("escalation") or "",
        "closing": parts.get("closing") or "",
        "compliance": parts.get("compliance") or "",
        "variables": parts.get("variables") or "",
        "version": parts.get("version") or "v3.2",
        "published": bool(parts.get("published")),
        "history": parts.get("history") or [],
    }

    inbound_template = state.get("inbound_greeting_template") or "Hello, thank you for calling. My name is {agent_name}. How can I help you today?"
    agent_name = state.get("agent_name") or "Priya"
    company_name = state.get("company_name") or "AICall AI"
    prompts["inbound_greeting"] = parts.get("inbound_greeting") or inbound_template

    # Surface any custom user-added prompt sections dynamically
    _CORE_KEYS = {"system", "greeting", "inbound_greeting", "fallback", "escalation", "closing", "compliance", "variables", "version", "published", "history"}
    custom_sections = []
    for k, v in parts.items():
        if k not in prompts and isinstance(v, str):
            prompts[k] = v
        if k not in _CORE_KEYS and isinstance(v, str):
            custom_sections.append(k)

    return {
        "role": role,
        "prompt": prompt,
        "rag": rag,
        "greeting_text": greeting,
        "inbound_greeting_template": inbound_template,
        "agent_name": agent_name,
        "company_name": company_name,
        "prompts": prompts,
        "custom_sections": custom_sections,
    }

class TuningUpdate(BaseModel):
    role: str = ""
    prompt: str = ""
    rag: str = ""
    greeting_text: str = ""
    inbound_greeting_template: str = ""
    agent_name: str = ""
    company_name: str = ""

@router.post("/api/tuning")
async def update_tuning(data: TuningUpdate, request: Request):
    role = (data.role or _role_from_request(request) or "sales_1").strip().lower()
    logger.info("update_tuning role={!r} qparams={}", role, dict(request.query_params))

    if not is_console_role(role):
        logger.warning("update_tuning received invalid role={!r}", role)
        raise HTTPException(400, f"Invalid role: {role}")

    from core.greeting_text_utils import coerce_stored_greeting
    from core.role_sandbox import validate_role_tuning

    tuning_err = validate_role_tuning(
        role,
        prompt=data.prompt or "",
        rag=data.rag or "",
        greeting=data.greeting_text or "",
    )
    if tuning_err:
        raise HTTPException(400, tuning_err)

    greeting_out = coerce_stored_greeting(role, data.greeting_text or "")
    save_role_state(
        role,
        prompt=data.prompt,
        rag=data.rag,
        greeting_text=greeting_out,
        inbound_greeting_template=data.inbound_greeting_template or None,
        agent_name=data.agent_name or None,
        company_name=data.company_name or None,
    )
    _verify_role_saved(role, prompt=data.prompt or "", rag=data.rag or "", greeting=greeting_out or "")

    # Keep prompt + KB files in sync — build_role_system_prompt() prefers non-empty DB,
    # then falls back to these files when the DB field is empty.
    from prompts.priya import set_role_prompt_text, set_role_rag_source_text

    set_role_prompt_text(role, data.prompt)
    set_role_rag_source_text(role, data.rag)

    # Keep the chunked RAG index fresh after a KB save. Indexing failures must
    # never fail the tuning save itself.
    try:
        from rag import index_role_rag

        index_role_rag(role, data.rag)
    except Exception as exc:
        logger.warning("RAG chunk index refresh failed for role={}: {}", role, exc)

    try:
        from core.notifications import push_notification

        push_notification(
            role,
            "Prompt & knowledge updated",
            f"System prompt and RAG saved for {role}",
            kind="system",
        )
    except Exception as ne:
        logger.warning("Failed to push tuning notification: {}", ne)

    return {"status": "ok", "saved_role": role}


class PromptFieldUpdate(BaseModel):
    field: str = ""
    value: str = ""


class PromptSectionCreate(BaseModel):
    field: str = ""
    title: str = ""
    content: str = ""
    role: str = ""


class PromptSectionDelete(BaseModel):
    field: str = ""
    role: str = ""


_ALLOWED_PROMPT_FIELDS = frozenset(
    {"system", "greeting", "inbound_greeting", "fallback", "escalation", "closing", "compliance", "variables"}
)


@router.post("/api/tuning/prompt")
async def update_prompt_field(data: PromptFieldUpdate, request: Request):
    """Save one named prompt section (Prompt Management page) for the role."""
    role = _role_from_request(request)
    if not is_console_role(role):
        raise HTTPException(400, f"Invalid role: {role}")

    import re as _re
    field = (data.field or "").strip().lower()
    if not _re.match(r"^[a-zA-Z0-9_\-]{2,60}$", field):
        raise HTTPException(400, f"Invalid prompt field: {field}. Must be 2-60 alphanumeric characters, underscores, or dashes.")

    state = get_state(role)
    try:
        parts = dict(state.get("prompt_parts") or {})
    except Exception:
        parts = {}
    parts[field] = data.value or ""

    # Bump version + prepend a history entry (keep last 20).
    ver = str(parts.get("version") or "v3.2")
    m = _re.search(r"(\d+)$", ver)
    n = (int(m.group(1)) + 1) if m else 2
    parts["version"] = f"v3.{n}"
    from datetime import datetime, timezone, timedelta

    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    hist = parts.get("history") or []
    hist.insert(
        0,
        {
            "version": parts["version"],
            "date": now.strftime("%Y-%m-%d %H:%M"),
            "changes": f"{field} updated",
            "status": "Published" if parts.get("published") else "Draft",
        },
    )
    parts["history"] = hist[:20]

    # System prompt and greeting are the two fields that feed the live call.
    prompt_val = data.value if field == "system" else None
    greeting_val = None
    inbound_val = data.value if field == "inbound_greeting" else None
    if field == "greeting":
        from core.greeting_text_utils import coerce_stored_greeting

        greeting_val = coerce_stored_greeting(role, data.value)
    save_role_state(
        role,
        prompt=prompt_val,
        greeting_text=greeting_val,
        inbound_greeting_template=inbound_val,
        prompt_parts=parts,
    )
    if field == "system":
        _verify_role_saved(role, prompt=(data.value or ""))
    elif field == "greeting":
        _verify_role_saved(role, greeting=(greeting_val or ""))
    else:
        _parts_now = get_state(role).get("prompt_parts") or {}
        if str(_parts_now.get(field) or "") != (data.value or ""):
            raise HTTPException(500, "Save did not persist (" + field + ") - database unavailable. Nothing was saved.")

    if field == "system":
        from prompts.priya import set_role_prompt_text

        set_role_prompt_text(role, data.value)

    try:
        from core.notifications import push_notification

        push_notification(
            role,
            "Prompt updated",
            f"{field} prompt saved for {role} (v{parts['version'][2:]})",
            kind="system",
        )
    except Exception as ne:
        logger.warning("Failed to push prompt-update notification: {}", ne)

    return {"status": "ok", "field": field, "role": role, "version": parts["version"]}


@router.post("/api/tuning/prompt/section")
async def create_prompt_section(data: PromptSectionCreate, request: Request):
    """Add a new custom prompt section for the role."""
    role = data.role or _role_from_request(request)
    if not is_console_role(role):
        raise HTTPException(400, f"Invalid role: {role}")

    import re as _re
    raw_field = data.field or data.title or ""
    field = _re.sub(r"[^a-zA-Z0-9_\-]", "_", raw_field.strip().lower())
    field = _re.sub(r"_+", "_", field).strip("_")
    if len(field) < 2:
        raise HTTPException(400, "Section name must have at least 2 alphanumeric characters")
    if field in {"version", "published", "history"}:
        raise HTTPException(400, f"Reserved field name: {field}")

    state = get_state(role)
    try:
        parts = dict(state.get("prompt_parts") or {})
    except Exception:
        parts = {}
    parts[field] = data.content or ""

    ver = str(parts.get("version") or "v3.2")
    m = _re.search(r"(\d+)$", ver)
    n = (int(m.group(1)) + 1) if m else 2
    parts["version"] = f"v3.{n}"

    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    hist = parts.get("history") or []
    hist.insert(
        0,
        {
            "version": parts["version"],
            "date": now.strftime("%Y-%m-%d %H:%M"),
            "changes": f"Added section {field}",
            "status": "Published" if parts.get("published") else "Draft",
        },
    )
    parts["history"] = hist[:20]

    save_role_state(role, prompt_parts=parts)
    return {"status": "ok", "field": field, "version": parts["version"], "role": role}


@router.delete("/api/tuning/prompt/section")
async def delete_prompt_section(request: Request, field: str = "", role: str = ""):
    """Delete a prompt section for the role."""
    req_role = role or _role_from_request(request)
    if not is_console_role(req_role):
        raise HTTPException(400, f"Invalid role: {req_role}")

    target_field = (field or request.query_params.get("field") or "").strip().lower()
    if not target_field:
        try:
            body = await request.json()
            target_field = (body.get("field") or "").strip().lower()
        except Exception:
            pass
    if not target_field:
        raise HTTPException(400, "field is required")

    if target_field == "system":
        raise HTTPException(400, "Cannot delete root system prompt")

    state = get_state(req_role)
    try:
        parts = dict(state.get("prompt_parts") or {})
    except Exception:
        parts = {}

    if target_field not in parts and target_field not in {"fallback", "escalation", "closing", "compliance", "variables"}:
        raise HTTPException(404, f"Section '{target_field}' not found")

    if target_field in parts:
        del parts[target_field]

    import re as _re
    ver = str(parts.get("version") or "v3.2")
    m = _re.search(r"(\d+)$", ver)
    n = (int(m.group(1)) + 1) if m else 2
    parts["version"] = f"v3.{n}"

    from datetime import datetime, timezone, timedelta
    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    hist = parts.get("history") or []
    hist.insert(
        0,
        {
            "version": parts["version"],
            "date": now.strftime("%Y-%m-%d %H:%M"),
            "changes": f"Deleted section {target_field}",
            "status": "Published" if parts.get("published") else "Draft",
        },
    )
    parts["history"] = hist[:20]

    save_role_state(req_role, prompt_parts=parts)
    return {"status": "ok", "deleted_field": target_field, "version": parts["version"], "role": req_role}


@router.post("/api/tuning/publish")
async def publish_prompt(request: Request):
    """Mark the role's prompt set as published (Prompt Management page)."""
    role = _role_from_request(request)
    if not is_console_role(role):
        raise HTTPException(400, f"Invalid role: {role}")

    state = get_state(role)
    try:
        parts = dict(state.get("prompt_parts") or {})
    except Exception:
        parts = {}
    parts["published"] = True
    from datetime import datetime, timezone, timedelta

    now = datetime.now(timezone(timedelta(hours=5, minutes=30)))
    hist = parts.get("history") or []
    hist.insert(
        0,
        {
            "version": parts.get("version") or "v3.2",
            "date": now.strftime("%Y-%m-%d %H:%M"),
            "changes": "Published",
            "status": "Published",
        },
    )
    parts["history"] = hist[:20]
    save_role_state(role, prompt_parts=parts)
    if not bool((get_state(role).get("prompt_parts") or {}).get("published")):
        raise HTTPException(500, "Publish did not persist - database unavailable. Nothing was saved.")

    try:
        from core.notifications import push_notification

        push_notification(role, "Prompt published", f"Prompt set published for {role}", kind="system")
    except Exception as ne:
        logger.warning("Failed to push prompt-publish notification: {}", ne)

    return {"status": "ok", "role": role, "published": True}


class GreetingTextBody(BaseModel):
    greeting_text: str = ""


@router.post("/api/tuning/record-greeting")
async def record_greeting_tts(data: GreetingTextBody, request: Request):
    """Capture PCM for greeting_{role}.pcm using Gemini Live (native call voice)."""
    role = _role_from_request(request)
    text = (data.greeting_text or "").strip()
    if not text:
        raise HTTPException(400, "greeting_text is required")

    from config import settings
    from core.greeting_pcm import _generate_and_cache_greeting, greeting_pcm_paths

    try:
        result = await _generate_and_cache_greeting(
            role,
            text,
            settings.gemini_live_voice,
        )
    except Exception as exc:
        logger.exception("record-greeting failed")
        raise HTTPException(503, f"Greeting generation failed: {exc}") from exc

    if not result:
        raise HTTPException(503, "Greeting generation failed")

    pcm, sr = result
    out_path, _ = greeting_pcm_paths(role)

    return {
        "status": "ok",
        "path": str(out_path),
        "bytes": len(pcm),
        "sample_rate": sr,
        "engine": "live",
    }


@router.post("/api/tuning/capture-greeting-live")
async def capture_greeting_live(data: GreetingTextBody, request: Request):
    """Capture opening audio from Gemini Live (native voice) and save greeting_{role}.pcm.

    Returns WAV for immediate playback; PCM on disk is what calls use before Live connects.
    Query ``variant=inbound`` saves ``greeting_{role}_inbound.pcm`` (inbound DID legs).
    """
    role = _role_from_request(request)
    variant = (request.query_params.get("variant") or "").strip().lower()
    text = (data.greeting_text or "").strip()
    if not text:
        raise HTTPException(400, "greeting_text is required")

    from services.live_greeting_capture import capture_live_greeting_pcm, save_greeting_pcm_file

    logger.info(
        "capture-greeting-live: role={} variant={} text_len={}",
        role,
        variant or "(default)",
        len(text),
    )

    try:
        pcm, sr = await capture_live_greeting_pcm(role, text)
        if variant:
            out_path = save_greeting_pcm_file(
                role, pcm, sr, variant=variant, greeting_text=text
            )
        else:
            from config import settings
            from core.greeting_pcm import _write_greeting_cache_files, greeting_pcm_paths

            live_voice = (settings.gemini_live_voice or "Leda").strip()
            _write_greeting_cache_files(
                role, text, pcm, sr, source="gemini_live_capture", voice=live_voice
            )
            out_path, _ = greeting_pcm_paths(role)
    except ValueError as exc:
        raise HTTPException(400, str(exc)) from exc
    except RuntimeError as exc:
        logger.warning("capture-greeting-live failed role={}: {}", role, exc)
        raise HTTPException(503, str(exc)) from exc
    except Exception as exc:
        logger.exception("capture-greeting-live failed role={}", role)
        raise HTTPException(503, f"Live capture failed: {exc}") from exc

    wav = _pcm_s16le_to_wav(pcm, sr)
    return Response(
        content=wav,
        media_type="audio/wav",
        headers={
            "Cache-Control": "no-store",
            "X-Sample-Rate": str(sr),
            "X-Role": role,
            "X-Greeting-Bytes": str(len(pcm)),
            "X-Greeting-Path": str(out_path),
            "X-Greeting-Source": "gemini_live",
        },
    )


@router.post("/api/tuning/upload-doc")
async def upload_doc(request: Request, file: UploadFile = File(...)):
    role = _role_from_request(request)
    # extract text
    content = await file.read()
    filename = file.filename.lower()
    text = ""
    try:
        if filename.endswith(".txt"):
            text = content.decode("utf-8", errors="replace")
        elif filename.endswith(".pdf"):
            import PyPDF2
            reader = PyPDF2.PdfReader(io.BytesIO(content))
            for page in reader.pages:
                text += page.extract_text() + "\n"
        elif filename.endswith(".docx"):
            import docx
            doc = docx.Document(io.BytesIO(content))
            for para in doc.paragraphs:
                text += para.text + "\n"
        else:
            raise HTTPException(400, "Unsupported file type")
    except Exception as e:
        logger.error(f"Failed to extract document: {e}")
        raise HTTPException(500, f"Extraction failed: {e}")
        
    from prompts.priya import get_role_rag_source_text, set_role_rag_source_text

    state = get_state(role)
    current_rag = (state.get("rag") or "").strip() or get_role_rag_source_text(role)
    new_rag = (current_rag + "\n\n" + text).strip() if current_rag else text
    save_role_state(role, rag=new_rag)
    set_role_rag_source_text(role, new_rag)

    # Rebuild the chunk index for the appended document. Failures only log —
    # the upload itself already succeeded.
    try:
        from rag import index_role_rag

        index_role_rag(role, new_rag)
    except Exception as exc:
        logger.warning("RAG chunk index refresh failed after upload for role={}: {}", role, exc)

    return {"status": "ok", "filename": file.filename, "extracted_length": len(text)}


# ── RAG / Knowledge Base management (UI-driven) ─────────────────────────

import re as _re_rag
import time as _time_rag
import uuid as _uuid_rag

_DOC_MARKER_REGEX = _re_rag.compile(r"<!-- DOC id=\"([^\"]+)\" title=\"([^\"]+)\" created_at=\"([^\"]+)\" -->")


def parse_rag_documents(rag_text: str) -> list[dict]:
    """Parse a role's composite RAG markdown into structured documents."""
    text = (rag_text or "").strip()
    if not text:
        return []

    parts = list(_DOC_MARKER_REGEX.finditer(text))
    if not parts:
        lines = text.split("\n")
        title = lines[0].lstrip("#").strip() if lines and lines[0].startswith("#") else "Core Knowledge Base"
        return [{
            "id": "doc_core",
            "title": title or "Core Knowledge Base",
            "chars": len(text),
            "created_at": "Default",
            "snippet": text[:180] + ("..." if len(text) > 180 else ""),
            "content": text,
        }]

    docs = []
    if parts[0].start() > 0:
        pre_text = text[:parts[0].start()].strip()
        if pre_text:
            lines = pre_text.split("\n")
            title = lines[0].lstrip("#").strip() if lines and lines[0].startswith("#") else "Core Knowledge Base"
            docs.append({
                "id": "doc_core",
                "title": title or "Core Knowledge Base",
                "chars": len(pre_text),
                "created_at": "Default",
                "snippet": pre_text[:180] + ("..." if len(pre_text) > 180 else ""),
                "content": pre_text,
            })

    for i, m in enumerate(parts):
        doc_id = m.group(1)
        doc_title = m.group(2)
        created_at = m.group(3)
        start_idx = m.end()
        end_idx = parts[i + 1].start() if i + 1 < len(parts) else len(text)
        content = text[start_idx:end_idx].strip()
        docs.append({
            "id": doc_id,
            "title": doc_title,
            "chars": len(content),
            "created_at": created_at,
            "snippet": content[:180] + ("..." if len(content) > 180 else ""),
            "content": content,
        })
    return docs


def add_rag_document(rag_text: str, title: str, content: str) -> tuple[str, dict]:
    """Append a new structured document block into the RAG text."""
    doc_id = f"doc_{int(_time_rag.time())}_{_uuid_rag.uuid4().hex[:6]}"
    now_str = _time_rag.strftime("%Y-%m-%d %H:%M")
    marker = f'<!-- DOC id="{doc_id}" title="{title}" created_at="{now_str}" -->'
    formatted_doc = f'{marker}\n## {title}\n\n{content.strip()}'

    current = (rag_text or "").strip()
    new_rag = f'{current}\n\n{formatted_doc}' if current else formatted_doc
    doc_info = {
        "id": doc_id,
        "title": title,
        "chars": len(content),
        "created_at": now_str,
        "snippet": content.strip()[:180] + ("..." if len(content) > 180 else ""),
        "content": content,
    }
    return new_rag, doc_info


def remove_rag_document(rag_text: str, doc_id: str) -> str:
    """Remove a document by id and rebuild the composite RAG text."""
    docs = parse_rag_documents(rag_text)
    remaining = [d for d in docs if d["id"] != doc_id]

    parts = []
    for d in remaining:
        if d["id"] == "doc_core" and "<!-- DOC" not in d["content"]:
            parts.append(d["content"].strip())
        else:
            parts.append(f'<!-- DOC id="{d["id"]}" title="{d["title"]}" created_at="{d["created_at"]}" -->\n{d["content"].strip()}')
    return "\n\n".join(parts).strip()


def _current_role_rag(role: str) -> str:
    """Effective RAG text for a role: DB value first, packaged files as default."""
    from core.role_sandbox import coerce_role_rag
    from prompts.priya import get_role_rag_source_text

    state = get_state(role)
    return coerce_role_rag(role, state.get("rag", ""), get_role_rag_source_text(role))


@router.get("/api/rag")
async def get_rag(request: Request):
    """Full RAG knowledge text + chunk stats + structured documents list."""
    role = _role_from_request(request)
    rag = _current_role_rag(role)
    from rag import role_chunk_count

    docs = parse_rag_documents(rag)
    return {
        "role": role,
        "rag": rag,
        "chunks": role_chunk_count(role),
        "sources": len(docs) or 1,
        "documents": docs,
        "indexed": role_chunk_count(role) > 0,
        "engine": "keyword-fts-chunks",
    }


@router.get("/api/rag/stats")
async def get_rag_stats(request: Request):
    """Chunk and graph stats for the RAG overview."""
    role = _role_from_request(request)
    rag = _current_role_rag(role)
    from rag import role_chunk_count
    from core import graph_rag
    docs = parse_rag_documents(rag)
    g_stats = graph_rag.stats(role)
    entities = graph_rag.top_entities(role, limit=30)
    if (not g_stats.get("has_graph") or g_stats.get("chunks", 0) == 0) and (rag or "").strip():
        try:
            graph_rag.build_graph(role, rag)
            g_stats = graph_rag.stats(role)
            entities = graph_rag.top_entities(role, limit=30)
        except Exception as e:
            logger.warning("Auto build graph failed: {}", e)

    return {
        "role": role,
        "chunks": g_stats.get("chunks", role_chunk_count(role)),
        "documents": len(docs),
        "entities": g_stats.get("entities", 0),
        "edges": g_stats.get("edges", 0),
        "top_entities": entities,
    }


@router.get("/api/rag/documents")
async def get_rag_documents(request: Request):
    """Get list of knowledge documents for the selected role."""
    role = _role_from_request(request)
    rag = _current_role_rag(role)
    from rag import role_chunk_count

    docs = parse_rag_documents(rag)
    return {
        "role": role,
        "documents": docs,
        "total_chunks": role_chunk_count(role),
        "total_chars": len(rag),
    }


class RagDocCreate(BaseModel):
    title: str = ""
    content: str = ""
    role: str = ""


class RagDocDelete(BaseModel):
    id: str = ""
    role: str = ""


@router.post("/api/rag/document/add")
async def add_rag_doc(data: RagDocCreate, request: Request):
    """Add a new knowledge document or snippet and update the FTS chunk index."""
    role = data.role or _role_from_request(request)
    if not is_console_role(role):
        raise HTTPException(400, f"Invalid role: {role}")

    title = (data.title or "").strip()
    content = (data.content or "").strip()
    if not title:
        raise HTTPException(400, "Document title is required")
    if not content:
        raise HTTPException(400, "Document content is required")

    current_rag = _current_role_rag(role)
    new_rag, doc_info = add_rag_document(current_rag, title, content)

    save_role_state(role, rag=new_rag)
    from prompts.priya import set_role_rag_source_text
    set_role_rag_source_text(role, new_rag)

    chunks = 0
    try:
        from core.graph_rag import build_graph
        g_res = build_graph(role, new_rag)
        chunks = g_res.get("chunks", 0)
    except Exception as exc:
        logger.warning("GraphRAG build failed for role={}: {}", role, exc)
        try:
            from rag import index_role_rag
            chunks = index_role_rag(role, new_rag)
        except Exception:
            pass

    return {
        "status": "ok",
        "role": role,
        "document": doc_info,
        "chunks": chunks,
    }


@router.delete("/api/rag/document/delete")
async def delete_rag_doc(request: Request, id: str = "", role: str = ""):
    """Delete a document from knowledge base and update the FTS chunk index."""
    req_role = role or _role_from_request(request)
    if not is_console_role(req_role):
        raise HTTPException(400, f"Invalid role: {req_role}")

    doc_id = (id or request.query_params.get("id") or "").strip()
    if not doc_id:
        try:
            body = await request.json()
            doc_id = (body.get("id") or "").strip()
        except Exception:
            pass
    if not doc_id:
        raise HTTPException(400, "Document id is required")

    current_rag = _current_role_rag(req_role)
    new_rag = remove_rag_document(current_rag, doc_id)

    save_role_state(req_role, rag=new_rag)
    from prompts.priya import set_role_rag_source_text
    set_role_rag_source_text(req_role, new_rag)

    chunks = 0
    try:
        from core.graph_rag import build_graph
        g_res = build_graph(req_role, new_rag)
        chunks = g_res.get("chunks", 0)
    except Exception as exc:
        logger.warning("GraphRAG build failed after delete for role={}: {}", req_role, exc)
        try:
            from rag import index_role_rag
            chunks = index_role_rag(req_role, new_rag)
        except Exception:
            pass

    return {
        "status": "ok",
        "role": req_role,
        "deleted_id": doc_id,
        "chunks": chunks,
    }


class RagUpdate(BaseModel):
    role: str = ""
    rag: str = ""


@router.post("/api/rag")
async def update_rag(data: RagUpdate, request: Request):
    """Save the role's RAG knowledge from the console and rebuild its chunk index."""
    role = (data.role or _role_from_request(request) or "sales_1").strip().lower()
    if not is_console_role(role):
        raise HTTPException(400, f"Invalid role: {role}")

    save_role_state(role, rag=data.rag or "")
    _verify_role_saved(role, rag=(data.rag or ""))
    from prompts.priya import set_role_rag_source_text

    set_role_rag_source_text(role, data.rag or "")

    chunks = 0
    try:
        from core.graph_rag import build_graph
        g_res = build_graph(role, data.rag or "")
        chunks = g_res.get("chunks", 0)
    except Exception as exc:
        logger.warning("GraphRAG build failed for role={}: {}", role, exc)
        try:
            from rag import index_role_rag
            chunks = index_role_rag(role, data.rag or "")
        except Exception:
            pass

    return {"status": "ok", "saved_role": role, "chunks": chunks}


@router.post("/api/rag/reindex")
async def reindex_rag(request: Request):
    """Rebuild the chunk and graph index for a role from its currently saved RAG text."""
    role = _role_from_request(request)
    rag = _current_role_rag(role)
    chunks = 0
    try:
        from core.graph_rag import build_graph
        g_res = build_graph(role, rag)
        chunks = g_res.get("chunks", 0)
    except Exception as exc:
        logger.warning("GraphRAG reindex failed: {}", exc)
        from rag import index_role_rag
        chunks = index_role_rag(role, rag)
    return {"status": "ok", "role": role, "chunks": chunks}


@router.get("/api/rag/query")
async def query_rag(request: Request, q: str = ""):
    """Live chunk retrieval preview using hybrid search and GraphRAG."""
    role = _role_from_request(request)
    query_str = (q or "").strip()
    from core import graph_rag

    g_stats = graph_rag.stats(role)
    if not g_stats.get("has_graph"):
        rag = _current_role_rag(role)
        if (rag or "").strip():
            try:
                graph_rag.build_graph(role, rag)
            except Exception as exc:
                logger.warning("GraphRAG auto-build failed: {}", exc)

    results = []
    try:
        results = graph_rag.search(role, query_str, top_k=6)
    except Exception as exc:
        logger.warning("GraphRAG search failed: {}", exc)

    if not results:
        from rag import query_role_chunks
        raw = query_role_chunks(role, query_str, top_k=6)
        results = [
            {
                "chunk_id": i,
                "score": 1.0,
                "text": c.get("text", "") if isinstance(c, dict) else str(c),
                "entities": [],
            }
            for i, c in enumerate(raw)
        ]

    return {"role": role, "query": q, "results": results}


@router.post("/api/rag/upload")
async def upload_rag_file(request: Request, file: UploadFile = File(...)):
    """Append a document's text to the role's RAG knowledge (UI upload)."""
    role = _role_from_request(request)
    content = await file.read()
    filename = (file.filename or "").lower()
    text = ""
    try:
        if filename.endswith(".txt") or filename.endswith(".md"):
            text = content.decode("utf-8", errors="replace")
        elif filename.endswith(".csv"):
            text = content.decode("utf-8", errors="replace")
        elif filename.endswith(".pdf"):
            import PyPDF2

            reader = PyPDF2.PdfReader(io.BytesIO(content))
            for page in reader.pages:
                text += (page.extract_text() or "") + "\n"
        elif filename.endswith(".docx"):
            import docx

            doc = docx.Document(io.BytesIO(content))
            for para in doc.paragraphs:
                text += para.text + "\n"
        else:
            raise HTTPException(400, "Unsupported file type (use .txt, .md, .csv, .pdf, .docx)")
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("Failed to extract document {}: {}", file.filename, exc)
        raise HTTPException(500, f"Extraction failed: {exc}")

    current_rag = _current_role_rag(role)
    new_rag, doc_info = add_rag_document(current_rag, file.filename or "Uploaded Document", text)
    save_role_state(role, rag=new_rag)
    from prompts.priya import set_role_rag_source_text

    set_role_rag_source_text(role, new_rag)

    chunks = 0
    try:
        from core.graph_rag import build_graph
        g_res = build_graph(role, new_rag)
        chunks = g_res.get("chunks", 0)
    except Exception as exc:
        logger.warning("GraphRAG build failed after upload for role={}: {}", role, exc)
        try:
            from rag import index_role_rag
            chunks = index_role_rag(role, new_rag)
        except Exception:
            pass

    return {
        "status": "ok",
        "filename": file.filename,
        "extracted_length": len(text),
        "document": doc_info,
        "chunks": chunks,
    }

class VobizUpdate(BaseModel):
    auth_id: str
    auth_token: str
    from_number: str
    public_url: str

@router.get("/api/settings/vobiz")
async def get_vobiz_settings(request: Request):
    role = _role_from_request(request)
    state = get_state(role)
    vobiz_config = dict(state.get("vobiz", {}) or {})
    from core.encryption import mask_secret
    raw_token = vobiz_config.get("auth_token", "")
    masked_token = mask_secret(raw_token)
    return {
        "role": role,
        "auth_id": vobiz_config.get("auth_id", ""),
        "auth_token": masked_token,
        "auth_token_masked": masked_token,
        "from_number": vobiz_config.get("from_number", ""),
        "public_url": vobiz_config.get("public_url", ""),
        "is_configured": bool(vobiz_config.get("auth_id") and raw_token),
    }

@router.post("/api/settings/vobiz")
async def update_vobiz(data: VobizUpdate, request: Request):
    role = _role_from_request(request)
    state = get_state(role)
    vobiz_config = dict(state.get("vobiz", {}) or {})
    new_token = (data.auth_token or "").strip()
    # If client submitted masked token placeholder, retain existing token
    if "•" in new_token or "****" in new_token:
        new_token = vobiz_config.get("auth_token", "")
    vobiz_config.update({
        "auth_id": data.auth_id,
        "auth_token": new_token,
        "from_number": data.from_number,
        "public_url": data.public_url
    })
    save_role_state(role, vobiz_config=vobiz_config)
    return {"status": "ok"}


_MANUAL_IDEMPOTENCY_CACHE: dict[str, float] = {}


_VAR_EXTRACT_REGEX = re.compile(r"\{+\s*([a-zA-Z0-9_]+)\s*\}+")

_SYSTEM_IGNORE_KEYS = frozenset({
    "name", "phone", "first_name", "last_name", "salutation", "title",
    "salutation_gj", "salutation_hi", "address", "callee_name", "to",
    "phone_number", "contact_number", "caller_name", "role", "id",
    "agent_name", "company_name"
})


@router.get("/api/roles/{role}/variables")
async def get_role_variables(role: str, request: Request):
    norm_role = normalize_console_role(role)
    st = get_state(norm_role)
    prompt_text = str(st.get("prompt") or "")
    if not prompt_text.strip():
        try:
            from prompts.priya import get_role_prompt_text
            prompt_text = get_role_prompt_text(norm_role)
        except Exception:
            pass
    greeting_text = str(st.get("greeting_text") or "")
    inbound_greeting_template = str(st.get("inbound_greeting_template") or "")
    prompt_parts = dict(st.get("prompt_parts") or {})

    detected_sources: dict[str, set[str]] = {}

    def scan_text(txt: Any, source_name: str):
        if not txt or not isinstance(txt, str):
            return
        for m in _VAR_EXTRACT_REGEX.finditer(txt):
            k = m.group(1).strip()
            if not k or k.isdigit() or k.lower() in _SYSTEM_IGNORE_KEYS:
                continue
            if k not in detected_sources:
                detected_sources[k] = set()
            detected_sources[k].add(source_name)

    # 1. Greetings
    scan_text(greeting_text, "greeting")
    scan_text(inbound_greeting_template, "greeting")
    scan_text(prompt_parts.get("greeting"), "greeting")
    scan_text(prompt_parts.get("inbound_greeting"), "greeting")

    # 2. Prompts
    scan_text(prompt_text, "prompt")
    for pk, pv in prompt_parts.items():
        if pk in ("greeting", "inbound_greeting"):
            continue
        if pk not in ("history", "version", "published", "custom_variables") and isinstance(pv, str):
            scan_text(pv, "prompt")

    # 3. RAG / Knowledge Base
    scan_text(st.get("rag"), "rag")
    try:
        scan_text(_current_role_rag(norm_role), "rag")
    except Exception:
        pass

    # 4. Explicit variables listed in prompt_parts['variables']
    if prompt_parts.get("variables"):
        var_lines = str(prompt_parts["variables"]).split("\n")
        for line in var_lines:
            line_str = line.strip()
            if line_str.startswith("- "):
                v_name = line_str[2:].strip().replace(" ", "_")
                if re.match(r"^[a-zA-Z0-9_]+$", v_name) and not v_name.isdigit() and v_name.lower() not in _SYSTEM_IGNORE_KEYS:
                    if v_name not in detected_sources:
                        detected_sources[v_name] = set()
                    detected_sources[v_name].add("prompt")

    detected_variables = []
    for k, sources in detected_sources.items():
        source_str = ", ".join(sorted(sources))
        detected_variables.append({
            "key": k,
            "label": k.replace("_", " ").title(),
            "source": source_str,
            "required": False,
            "type": "text",
            "default": "",
        })

    # Retrieve custom variables from role state
    raw_custom = st.get("custom_variables")
    if not raw_custom:
        raw_custom = st.get("variables")
    if not raw_custom:
        raw_custom = prompt_parts.get("custom_variables")
    if not raw_custom:
        raw_custom = []

    if isinstance(raw_custom, str):
        try:
            raw_custom = json.loads(raw_custom)
        except Exception:
            raw_custom = []

    custom_vars = []
    seen_custom_keys = set()
    if isinstance(raw_custom, list):
        for item in raw_custom:
            if isinstance(item, dict):
                k = str(item.get("key") or item.get("name") or "").strip()
                if not k or k.isdigit() or k.lower() in _SYSTEM_IGNORE_KEYS or not re.match(r"^[a-zA-Z0-9_]+$", k):
                    continue
                if k in seen_custom_keys:
                    continue
                seen_custom_keys.add(k)
                lbl = str(item.get("label") or "").strip() or k.replace("_", " ").title()
                custom_vars.append({
                    "key": k,
                    "label": lbl,
                    "default": str(item.get("default") or item.get("value") or "").strip(),
                    "required": bool(item.get("required", False)),
                    "description": str(item.get("description") or "").strip(),
                    "type": str(item.get("type") or "text"),
                })
            elif isinstance(item, str):
                k = item.strip()
                if not k or k.isdigit() or k.lower() in _SYSTEM_IGNORE_KEYS or not re.match(r"^[a-zA-Z0-9_]+$", k):
                    continue
                if k in seen_custom_keys:
                    continue
                seen_custom_keys.add(k)
                custom_vars.append({
                    "key": k,
                    "label": k.replace("_", " ").title(),
                    "default": "",
                    "required": False,
                    "description": "",
                    "type": "text",
                })

    base_vars = [
        {"key": "callee_name", "label": "Full Name", "required": True, "type": "text", "default": ""},
        {"key": "to", "label": "Phone Number", "required": True, "type": "tel", "default": ""},
        {"key": "address", "label": "Address / Location", "required": False, "type": "text", "default": ""},
    ]

    # Merged deduplicated list of base + custom + detected variables
    all_vars = list(base_vars)
    merged_keys = {v["key"] for v in base_vars}

    for cv in custom_vars:
        if cv["key"] not in merged_keys:
            merged_keys.add(cv["key"])
            all_vars.append(dict(cv))

    for dv in detected_variables:
        if dv["key"] not in merged_keys:
            merged_keys.add(dv["key"])
            all_vars.append(dict(dv))

    return {
        "role": norm_role,
        "base_variables": base_vars,
        "detected_variables": detected_variables,
        "custom_variables": custom_vars,
        "all_variables": all_vars,
    }


class RoleVariableItem(BaseModel):
    key: str
    label: str = ""
    default: str = ""
    required: bool = False
    description: str = ""
    type: str = "text"


class RoleVariablesPayload(BaseModel):
    variables: list[Any] = Field(default_factory=list)


@router.post("/api/roles/{role}/variables")
async def save_role_variables(role: str, data: RoleVariablesPayload, request: Request):
    norm_role = normalize_console_role(role)
    if not is_console_role(norm_role):
        raise HTTPException(400, f"Invalid role: {role}")

    cleaned_vars = []
    seen_keys = set()
    for item in data.variables:
        if isinstance(item, RoleVariableItem):
            k = item.key.strip()
            lbl = item.label.strip() or k.replace("_", " ").title()
            dflt = item.default.strip()
            req = bool(item.required)
            desc = item.description.strip()
            vtype = item.type.strip() or "text"
        elif isinstance(item, dict):
            k = str(item.get("key") or item.get("name") or "").strip()
            lbl = str(item.get("label") or "").strip() or k.replace("_", " ").title()
            dflt = str(item.get("default") or item.get("value") or "").strip()
            req = bool(item.get("required", False))
            desc = str(item.get("description") or "").strip()
            vtype = str(item.get("type") or "text").strip() or "text"
        elif isinstance(item, str):
            k = item.strip()
            lbl = k.replace("_", " ").title()
            dflt = ""
            req = False
            desc = ""
            vtype = "text"
        else:
            continue

        if not k:
            continue
        if not re.match(r"^[a-zA-Z0-9_]+$", k):
            raise HTTPException(400, f"Invalid variable key '{k}'. Keys must contain only alphanumeric characters and underscores.")
        if k in seen_keys:
            continue
        seen_keys.add(k)
        cleaned_vars.append({
            "key": k,
            "label": lbl,
            "default": dflt,
            "required": req,
            "description": desc,
            "type": vtype,
        })

    st = get_state(norm_role)
    prompt_parts = dict(st.get("prompt_parts") or {})
    prompt_parts["variables"] = "\n".join(f"- {v['key']}" for v in cleaned_vars)
    prompt_parts["custom_variables"] = cleaned_vars

    save_role_state(
        norm_role,
        custom_variables=cleaned_vars,
        prompt_parts=prompt_parts,
    )

    return {
        "status": "ok",
        "role": norm_role,
        "custom_variables": cleaned_vars,
    }


class ManualCallReq(BaseModel):
    role: str = ""
    to: str
    callee_name: str = ""
    title: str = "Mr."
    from_number: str = ""
    model_name: str = ""
    registration_number: str = ""
    vehicle_name: str = ""
    expiry_date: str = ""
    address: str = ""
    variables: dict[str, Any] = Field(default_factory=dict)
    idempotency_key: str = ""


@router.post("/api/manual/call")
async def manual_call(
    data: ManualCallReq,
    request: Request,
    _user: dict = Depends(get_current_user_optional),
):
    role = (data.role or _role_from_request(request) or "sales_1").strip().lower()
    state = get_state(role)
    vobiz_config = state.get("vobiz", {})

    # Idempotency check to prevent duplicate dial attempts
    idem_key = (
        (data.idempotency_key or "").strip()
        or request.headers.get("Idempotency-Key", "").strip()
        or request.headers.get("X-Idempotency-Key", "").strip()
    )
    if idem_key:
        now_ts = time.time()
        for k in list(_MANUAL_IDEMPOTENCY_CACHE.keys()):
            if now_ts - _MANUAL_IDEMPOTENCY_CACHE[k] > 60.0:
                _MANUAL_IDEMPOTENCY_CACHE.pop(k, None)
        if idem_key in _MANUAL_IDEMPOTENCY_CACHE:
            raise HTTPException(409, "A call with this idempotency key was recently placed. Please wait a moment.")
        _MANUAL_IDEMPOTENCY_CACHE[idem_key] = now_ts
        data.idempotency_key = idem_key

    auth_id, auth_token, from_number, v_base = resolve_vobiz_credentials(role, vobiz_config)

    # Operator may explicitly pick the outbound line for this call; otherwise
    # use the role's selected line (round-robin across the configured set).
    requested_from = (data.from_number or "").strip()
    if requested_from:
        from core.outbound_numbers import (
            get_all_env_outbound_numbers,
            get_configured_outbound_numbers,
            _cli_same_number,
        )

        authorized_numbers = list(get_all_env_outbound_numbers())
        role_numbers = get_configured_outbound_numbers(role, vobiz_config)
        for num in role_numbers:
            if num and num not in authorized_numbers:
                authorized_numbers.append(num)
        if vobiz_config.get("from_number"):
            fn = str(vobiz_config.get("from_number")).strip()
            if fn and fn not in authorized_numbers:
                authorized_numbers.append(fn)
        for num in vobiz_config.get("phone_numbers", []):
            sn = str(num).strip()
            if sn and sn not in authorized_numbers:
                authorized_numbers.append(sn)

        match = next((n for n in authorized_numbers if _cli_same_number(n, requested_from)), "")
        if match:
            from_number = match
            logger.info("Manual call: using authorized operator-selected line {} for {}", from_number, role)
        else:
            raise HTTPException(400, f"Caller ID '{requested_from}' is not authorized. Please select from configured account numbers.")
    elif role in ("sales_1", "sales_2"):
        from core.worker import get_next_phone_number
        from_number = get_next_phone_number(role, vobiz_config)
        logger.info(f"Manual call: Using phone number {from_number} for {role} (round-robin)")

    if not auth_id or not auth_token:
        raise HTTPException(400, "Vobiz credentials not configured")
    if not from_number.strip():
        raise HTTPException(400, "Outbound caller ID (from_number) is not configured for this role")
    if not v_base:
        raise HTTPException(400, "VOBIZ_PUBLIC_BASE_URL is not configured")

    to_norm = norm_phone_str((data.to or "").strip())
    if not to_norm:
        raise HTTPException(400, "Invalid phone number — enter 10 digits (after +91), or a full number starting with + (e.g. +971…).")

    raw_title = (data.title or "Mr.").strip()
    if raw_title.lower() in ("mr", "mr."):
        title = "Mr."
    elif raw_title.lower() in ("mrs", "mrs."):
        title = "Mrs."
    elif raw_title.lower() in ("miss", "ms", "ms."):
        title = "Miss"
    else:
        title = raw_title or "Mr."

    callee_name = (data.callee_name or "").strip()
    camp_id = f"manual_{role}_{uuid.uuid4()}"

    # Build optional extra fields (only include non-empty values)
    extra_fields: dict = {}
    extra_fields["Title"] = title
    extra_fields["Salutation"] = title
    if title == "Mr.":
        extra_fields["Salutation_GJ"] = "શ્રી"
        extra_fields["Salutation_HI"] = "श्री"
    elif title == "Mrs.":
        extra_fields["Salutation_GJ"] = "શ્રીમતી"
        extra_fields["Salutation_HI"] = "श्रीमती"
    else:
        extra_fields["Salutation_GJ"] = "શ્રીમતી"
        extra_fields["Salutation_HI"] = "सुश्री"
    if (data.model_name or "").strip():
        val = data.model_name.strip()
        extra_fields["Model_Name"] = val
        extra_fields["Model Name"] = val
        extra_fields["model_name"] = val
        extra_fields["model name"] = val
    if (data.registration_number or "").strip():
        val = data.registration_number.strip()
        extra_fields["Registration_Number"] = val
        extra_fields["Registration Number"] = val
        extra_fields["registration_number"] = val
        extra_fields["Register_Number"] = val
        extra_fields["Register number"] = val
        extra_fields["Vehicle_Number"] = val
        extra_fields["Vehicle number"] = val
    if (data.vehicle_name or "").strip():
        val = data.vehicle_name.strip()
        extra_fields["Vehicle_Name"] = val
        extra_fields["Vehicle Name"] = val
        extra_fields["vehicle_name"] = val
        extra_fields["vehicle name"] = val
    if (data.expiry_date or "").strip():
        val = data.expiry_date.strip()
        extra_fields["Expiry_Date"] = val
        extra_fields["Expiry Date"] = val
        extra_fields["expiry_date"] = val
        extra_fields["Renewal_Date"] = val
        extra_fields["Renewal Date"] = val
        extra_fields["renewal_date"] = val
    if (data.address or "").strip():
        val = data.address.strip()
        extra_fields["Address"] = val
        extra_fields["address"] = val

    if data.variables and isinstance(data.variables, dict):
        for vk, vv in data.variables.items():
            if vv is not None and str(vv).strip():
                val_str = str(vv).strip()
                extra_fields[vk] = val_str
                extra_fields[vk.lower()] = val_str
                extra_fields[vk.replace(" ", "_")] = val_str

    manual_row: dict = {
        "_role": role,
        "_manual_leg": True,
        "phone": to_norm,
        "name": callee_name or "Unknown",
        "title": title,
    }
    if extra_fields:
        manual_row["extra"] = extra_fields
    from core.greeting_text_utils import coerce_stored_greeting
    from core.opening_line import _interpolate_first_name, looks_like_real_name

    gt = coerce_stored_greeting(role, (state.get("greeting_text") or "").strip())
    if gt and looks_like_real_name(callee_name):
        gt = _interpolate_first_name(gt, callee_name, title=title)
    if gt and extra_fields:
        for var_name, var_val in extra_fields.items():
            pattern = f"{{{{{var_name}}}}}"
            if pattern in gt:
                gt = gt.replace(pattern, var_val)
            pattern_spaced = f"{{{{ {var_name} }}}}"
            if pattern_spaced in gt:
                gt = gt.replace(pattern_spaced, var_val)
    if gt:
        manual_row["greeting_text"] = gt

    manual_call_id = await insert_manual_call(
        role,
        camp_id,
        to_norm,
        callee_name or "Unknown",
    )
    _CAMPAIGN_DATA[camp_id] = manual_row

    opening_text = gt or _build_opening_line(
        {"name": manual_row["name"], "phone": to_norm},
        role,
    )
    if looks_like_real_name(callee_name) and opening_text:
        opening_text = _interpolate_first_name(opening_text, callee_name, title=title)
    if opening_text and extra_fields:
        for var_name, var_val in extra_fields.items():
            pattern = f"{{{{{var_name}}}}}"
            if pattern in opening_text:
                opening_text = opening_text.replace(pattern, var_val)
            pattern_spaced = f"{{{{ {var_name} }}}}"
            if pattern_spaced in opening_text:
                opening_text = opening_text.replace(pattern_spaced, var_val)
    await _prime_opening_audio(camp_id, role, opening_text)
    if not _CAMPAIGN_DATA[camp_id].get("opening_pcm"):
        logger.info(
            "Manual call: Gemini Live will speak the opening on answer"
        )

    from core.state import phone_is_busy, acquire_phone_slot, release_phone_slot, acquire_vobiz_call_slot, release_vobiz_call_slot, total_active_vobiz_calls
    from core.worker import _GLOBAL_CALL_SEMAPHORE, get_next_free_phone_number

    # Automatic failover: if the round-robin pick is busy, check if active calls exist or switch to next free line
    if phone_is_busy(from_number):
        logger.warning(
            f"Manual call: phone line {from_number} is marked busy — checking active calls."
        )
        if total_active_vobiz_calls() == 0:
            logger.info(f"No active calls, resetting busy phone state for {from_number}")
            release_phone_slot(from_number)
        else:
            free_number = get_next_free_phone_number(role, vobiz_config)
            if free_number and free_number.strip():
                from_number = free_number
                logger.info(f"Manual call: failed over to phone number {from_number} for {role}")
            else:
                release_phone_slot(from_number)

    from core.state import can_start_outgoing_call, acquire_outgoing_call_slot, release_outgoing_call_slot

    if not can_start_outgoing_call():
        raise HTTPException(
            status_code=429,
            detail="Outgoing call concurrency limit reached (1 active call limit). Please wait for the active call to complete."
        )

    global_slot_acquired = False
    slot_acquired = False
    phone_slot_acquired = False

    try:
        try:
            await asyncio.wait_for(_GLOBAL_CALL_SEMAPHORE.acquire(), timeout=5.0)
            global_slot_acquired = True
        except (asyncio.TimeoutError, Exception) as sem_err:
            logger.warning("Semaphore acquire timeout/bypass for manual call: {}", sem_err)
            global_slot_acquired = False

        acquire_phone_slot(from_number)
        phone_slot_acquired = True
        
        acquire_outgoing_call_slot(role)
        slot_acquired = True
        
        manual_row["_outbound_phone"] = from_number
        manual_row["_dial_epoch"] = time.time()
        
        auth_tail = auth_id[-6:] if auth_id else ""
        logger.info(
            "Manual Vobiz dial context: role={} auth_id_tail={!r} from_number={!r} base_url={!r} camp_id={}",
            role,
            auth_tail,
            from_number.strip(),
            v_base or "",
            camp_id,
        )
        await make_vobiz_call(
            to=to_norm,
            from_=from_number,
            answer_url=f"{v_base}/vobiz/answer?camp_id={camp_id}&role={role}",
            hangup_url=f"{v_base}/vobiz/hangup?camp_id={camp_id}&role={role}",
            auth_id=auth_id,
            auth_token=auth_token,
        )
        return {"status": "ok", "camp_id": camp_id, "manual_call_id": manual_call_id}
    except Exception as e:
        logger.exception(f"Manual call failed")
        if phone_slot_acquired:
            release_phone_slot(from_number)
        if slot_acquired:
            release_outgoing_call_slot(role)
        await mark_manual_call_failed(camp_id, str(e))
        _CAMPAIGN_DATA.pop(camp_id, None)
        raise HTTPException(500, str(e))
    finally:
        if global_slot_acquired:
            try:
                _GLOBAL_CALL_SEMAPHORE.release()
            except Exception:
                pass


@router.get("/api/manual/calls/recent")
async def manual_calls_recent(
    request: Request,
    _user: dict = Depends(get_current_user),
    limit: int = 15,
):
    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import list_recent_manual_calls

    rows = await list_recent_manual_calls(role, limit=max(1, min(int(limit), 50)))
    return {"items": [_manual_call_row_to_summary(r) for r in rows]}


@router.get("/api/manual/calls/{call_id}")
async def manual_call_detail(
    call_id: str,
    request: Request,
    _user: dict = Depends(get_current_user),
):
    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import get_manual_call_by_id

    try:
        call_num = int(re.sub(r"\D", "", str(call_id)))
    except ValueError:
        raise HTTPException(400, "Invalid call_id")

    row = await get_manual_call_by_id(call_num)
    if not row or row.get("role") != role:
        raise HTTPException(404, "Manual call not found")
    return _manual_call_detail_response(row)


@router.post("/api/manual/calls/{call_id}/reanalyze")
async def manual_call_reanalyze(
    call_id: int,
    request: Request,
    _user: dict = Depends(get_current_user),
):
    """Re-run post-call Gemini/Gemma QA on the saved JSONL transcript and update SQLite."""
    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import get_manual_call_by_id, update_manual_call_analysis_by_id
    from core.worker import _read_transcript_jsonl
    from services.call_analyzer import analyze_call_transcript

    row = await get_manual_call_by_id(call_id)
    if not row or row.get("role") != role:
        raise HTTPException(404, "Manual call not found")

    log_id = (row.get("log_id") or row.get("camp_id") or "").strip()
    if not log_id:
        raise HTTPException(400, "Call has no log_id transcript yet")

    transcript = ""
    try:
        from services.transcriber import transcribe_audio
        transcribed = await transcribe_audio(log_id, role)
        if transcribed:
            transcript = transcribed
            logger.info("Reanalyze: audio transcription successful for call_id={}", call_id)
    except Exception as e:
        logger.warning("Reanalyze: audio transcription failed for call_id={}: {}", call_id, e)

    if not (transcript or "").strip():
        transcript = _read_transcript_jsonl(role, log_id)
        if (transcript or "").strip():
            logger.info("Reanalyze: falling back to JSONL transcript for call_id={}", call_id)

    if not (transcript or "").strip():
        raise HTTPException(400, "No transcript and no transcribable recording for this call")

    analysis = await analyze_call_transcript(transcript)
    if not await update_manual_call_analysis_by_id(call_id, analysis):
        raise HTTPException(500, "Could not persist analysis")

    refreshed = await get_manual_call_by_id(call_id)
    if not refreshed:
        raise HTTPException(500, "Row missing after update")
    return _manual_call_detail_response(refreshed)


@router.get("/api/manual/calls/{call_id}/recording")
async def manual_call_recording_download(
    call_id: int,
    request: Request,
):
    """Stream recording directly from Vobiz Cloud. Never serves local files."""
    from loguru import logger

    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import get_manual_call_by_id

    row = await get_manual_call_by_id(call_id)
    if not row or row.get("role") != role:
        raise HTTPException(404, "Manual call not found")
    log_id = (row.get("log_id") or row.get("camp_id") or "").strip()
    vobiz_uuid = (row.get("vobiz_call_uuid") or "").strip()
    to_phone = (row.get("to_phone") or "").strip()

    # 1. Primary: Vobiz cloud recording URL if already saved in DB
    from api.routes.vobiz_recordings import find_vobiz_recording_url, stream_vobiz_audio_url

    rec_url = (row.get("recording_url") or "").strip()
    if rec_url and "media.vobiz.ai" in rec_url:
        # Stream directly from Vobiz cloud
        return await stream_vobiz_audio_url(
            recording_url=rec_url,
            request=request,
            filename=f"manual_{call_id}.mp3",
        )

    # 2. Targeted Vobiz lookup by vobiz_call_uuid directly on Vobiz Cloud (with 4 retries)
    started_at = str(row.get("started_at") or "")
    if vobiz_uuid:
        rec_url = await find_vobiz_recording_url(
            call_uuid=vobiz_uuid,
            to_phone=to_phone,
            started_at=started_at,
            retries=4,
            retry_delay=1.5,
        )
        if rec_url:
            return await stream_vobiz_audio_url(
                recording_url=rec_url,
                request=request,
                filename=f"manual_{call_id}.mp3",
            )

    raise HTTPException(404, "Recording not found for this call on Vobiz")


@router.get("/api/incoming/calls/recent")
async def incoming_calls_recent(
    request: Request,
    _user: dict = Depends(get_current_user),
    limit: int = 15,
):
    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import list_recent_incoming_calls

    rows = await list_recent_incoming_calls(role, limit=max(1, min(int(limit), 5000)))
    return {"items": [_incoming_call_row_to_summary(r) for r in rows]}


@router.get("/api/incoming/calls/{call_id}")
async def incoming_call_detail(
    call_id: str,
    request: Request,
    _user: dict = Depends(get_current_user),
):
    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import get_incoming_call_by_id

    try:
        call_num = int(re.sub(r"\D", "", str(call_id)))
    except ValueError:
        raise HTTPException(400, "Invalid call_id")

    row = await get_incoming_call_by_id(call_num)
    if not row or row.get("role") != role:
        raise HTTPException(404, "Incoming call not found")
    return _incoming_call_detail_response(row)


@router.post("/api/incoming/calls/{call_id}/reanalyze")
async def incoming_call_reanalyze(
    call_id: int,
    request: Request,
    _user: dict = Depends(get_current_user),
):
    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import get_incoming_call_by_id, update_incoming_call_analysis_by_id
    from core.worker import _read_transcript_jsonl
    from services.call_analyzer import analyze_call_transcript

    row = await get_incoming_call_by_id(call_id)
    if not row or row.get("role") != role:
        raise HTTPException(404, "Incoming call not found")

    log_id = (row.get("log_id") or row.get("camp_id") or "").strip()
    if not log_id:
        raise HTTPException(400, "Call has no log_id transcript yet")

    transcript = ""
    try:
        from services.transcriber import transcribe_audio
        transcribed = await transcribe_audio(log_id, role)
        if transcribed:
            transcript = transcribed
            logger.info("Incoming reanalyze: audio transcription successful for call_id={}", call_id)
    except Exception as e:
        logger.warning("Incoming reanalyze: audio transcription failed for call_id={}: {}", call_id, e)

    if not (transcript or "").strip():
        transcript = _read_transcript_jsonl(role, log_id)
        if (transcript or "").strip():
            logger.info("Incoming reanalyze: falling back to JSONL transcript for call_id={}", call_id)

    if not (transcript or "").strip():
        raise HTTPException(400, "No transcript and no transcribable recording for this call")

    analysis = await analyze_call_transcript(transcript)
    if not await update_incoming_call_analysis_by_id(call_id, analysis):
        raise HTTPException(500, "Could not persist analysis")

    refreshed = await get_incoming_call_by_id(call_id)
    if not refreshed:
        raise HTTPException(500, "Row missing after update")
    return _incoming_call_detail_response(refreshed)


@router.get("/api/incoming/calls/{call_id}/recording")
async def incoming_call_recording_download(
    call_id: int,
    request: Request,
):
    from loguru import logger

    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )
    from core.storage import get_incoming_call_by_id

    row = await get_incoming_call_by_id(call_id)
    if not row or row.get("role") != role:
        raise HTTPException(404, "Incoming call not found")
    log_id = (row.get("log_id") or row.get("camp_id") or "").strip()
    vobiz_uuid = (row.get("vobiz_call_uuid") or "").strip()
    from_phone = (row.get("from_phone") or "").strip()

    # 1. Primary: stream directly from Vobiz cloud recording
    from api.routes.vobiz_recordings import find_vobiz_recording_url, stream_vobiz_audio_url

    rec_url = (row.get("recording_url") or "").strip()
    if not rec_url:
        rec_url = await find_vobiz_recording_url(
            call_uuid=vobiz_uuid,
            from_phone=from_phone,
            retries=4,
            retry_delay=1.5,
        )
        if rec_url:
            try:
                from core.storage import _get_conn
                _get_conn().execute(
                    "UPDATE incoming_calls SET recording_url = %s WHERE id = %s",
                    (rec_url, call_id),
                )
            except Exception:
                pass

    if rec_url:
        return await stream_vobiz_audio_url(
            recording_url=rec_url,
            request=request,
            filename=f"incoming_{call_id}.mp3",
        )

    raise HTTPException(404, "Recording not found for this call on Vobiz")


class RescheduleCampaignReq(BaseModel):
    from_date: str
    to_date: str
    outcomes: list[str]
    target_datetime: str


@router.post("/api/campaign/reschedule")
async def reschedule_campaign_calls(
    data: RescheduleCampaignReq,
    request: Request,
    _user: dict = Depends(get_current_user),
):
    """Reschedule historical campaign leads to a future callback datetime."""
    from datetime import datetime
    from core.storage import reschedule_leads

    role = normalize_console_role(
        request.query_params.get("role") or request.headers.get("X-User-Role") or "sales_1"
    )

    # Parse target datetime (ISO 8601) to epoch seconds.
    target_dt_str = (data.target_datetime or "").strip()
    if not target_dt_str:
        raise HTTPException(400, "Target date/time is required")
    try:
        # Handle both "2026-06-13T18:00" and "2026-06-13T18:00:00" plus offsets.
        if target_dt_str.endswith("Z"):
            target_dt_str = target_dt_str[:-1] + "+00:00"
        target_dt = datetime.fromisoformat(target_dt_str)
        if target_dt.tzinfo is None:
            # Assume Asia/Kolkata when no timezone is provided (matches dashboard UI).
            from zoneinfo import ZoneInfo
            target_dt = target_dt.replace(tzinfo=ZoneInfo("Asia/Kolkata"))
        target_epoch = target_dt.timestamp()
    except Exception as exc:
        logger.warning("Invalid target_datetime {}: {}", data.target_datetime, exc)
        raise HTTPException(400, f"Invalid target date/time: {data.target_datetime}")

    if target_epoch <= time.time():
        raise HTTPException(400, "Target date/time must be in the future")

    valid_outcomes = {"failed_no_answer", "interested", "cut_in_middle", "not_interested"}
    outcomes = [o for o in data.outcomes if o in valid_outcomes]
    if not outcomes:
        raise HTTPException(400, "Select at least one outcome to reschedule")

    try:
        count = await reschedule_leads(
            role,
            data.from_date,
            data.to_date,
            outcomes,
            target_epoch,
        )
    except ValueError as exc:
        raise HTTPException(400, str(exc))
    except Exception as exc:
        logger.exception("Reschedule campaign failed")
        raise HTTPException(500, f"Reschedule failed: {exc}")

    return {"status": "ok", "rescheduled_count": count}



def _safe_logs_path(date: str, name: str) -> Path:
    """Join date/name under the logs dir, rejecting traversal."""
    base = (Path(os.path.dirname(os.path.dirname(__file__))) / "data" / "logs").resolve()
    for part in (date, name):
        if not part or "/" in part or "\\" in part or ".." in part:
            raise HTTPException(status_code=403, detail="Invalid path")
    candidate = (base / date / name).resolve()
    if candidate != base and base not in candidate.parents:
        raise HTTPException(status_code=403, detail="Invalid path")
    return candidate


@router.get("/api/conversation-logs/{date}/{log_id}")
async def get_conversation_log(date: str, log_id: str):
    log_path = str(_safe_logs_path(date, f"{log_id}.txt"))
    if os.path.exists(log_path):
        return FileResponse(log_path)
    raise HTTPException(404, "Log not found")

@router.get("/api/recordings/{date}/{filename}")
async def get_recording(date: str, filename: str, request: Request):
    rec_path = str(_safe_logs_path(date, filename))
    if os.path.exists(rec_path):
        media_type = "audio/mpeg" if filename.endswith(".mp3") else "audio/wav"
        return range_file_response(Path(rec_path), request, media_type)
    raise HTTPException(404, "Recording not found")



# ── Virtual Meet API ───────────────────────────────────────────────


@router.get("/api/campaign/lead/{lead_id}/virtual-meet")
async def get_virtual_meet(lead_id: int, request: Request):
    """Return the latest virtual meet record for a lead."""
    from core.storage import get_virtual_meet_for_lead

    role = extract_role(request)
    vm = await get_virtual_meet_for_lead(lead_id)
    if vm and vm["role"] == role:
        return vm
    return {"id": None}


@router.post("/api/campaign/lead/{lead_id}/virtual-meet/reschedule")
async def reschedule_virtual_meet(lead_id: int, request: Request):
    """Reschedule a virtual meet for a lead."""
    from core.storage import (
        get_virtual_meet_for_lead,
        reschedule_virtual_meet as _reschedule_vm,
    )

    role = extract_role(request)
    body = await request.json()
    new_date = (body.get("meet_date") or "").strip()
    new_time = (body.get("meet_time") or "").strip()
    new_notes = (body.get("notes") or "").strip()
    if not new_date or not new_time:
        raise HTTPException(400, "meet_date and meet_time are required")

    vm = await get_virtual_meet_for_lead(lead_id)
    if not vm:
        # No existing meet — create a new one
        from core.storage import add_virtual_meet as _add_vm

        new_id = await _add_vm(lead_id, role, new_date, new_time, new_notes)
        return {"status": "ok", "id": new_id, "action": "created"}

    ok = await _reschedule_vm(vm["id"], new_date, new_time, new_notes)
    if not ok:
        raise HTTPException(500, "Failed to reschedule virtual meet")
    return {"status": "ok", "id": vm["id"], "action": "rescheduled"}


@router.post("/api/campaign/lead/{lead_id}/virtual-meet/cancel")
async def cancel_virtual_meet(lead_id: int, request: Request):
    """Cancel a virtual meet for a lead."""
    from core.storage import get_virtual_meet_for_lead, cancel_virtual_meet as _cancel_vm

    role = extract_role(request)
    vm = await get_virtual_meet_for_lead(lead_id)
    if not vm or vm["role"] != role:
        raise HTTPException(404, "No virtual meet found for this lead")
    ok = await _cancel_vm(vm["id"])
    if not ok:
        raise HTTPException(500, "Failed to cancel virtual meet")
    return {"status": "ok"}


# ── Dynamic agent sandboxes ("Add Sales") ──────────────────────────────────

@router.get("/api/roles")
async def list_console_roles(request: Request):
    from core.role_sandbox import ROLE_DISPLAY_NAMES
    names = {"sales_1"}
    try:
        from core.storage import _get_conn
        conn = _get_conn()
        for row in conn.execute("SELECT role FROM role_state").fetchall():
            try:
                r = str(row["role"])
            except Exception:
                r = str(row[0])
            if is_console_role(r):
                names.add(r)
    except Exception as exc:
        logger.warning("list_console_roles DB read failed: {}", exc)

    def _num(r):
        tail = r.split("_")[-1]
        return int(tail) if tail.isdigit() else 0

    return {"roles": [
        {"role": r, "display": ROLE_DISPLAY_NAMES.get(r, f"Agent {r.split('_')[-1]}" if r.startswith("sales_") else r)}
        for r in sorted(names, key=_num)
    ]}


class RoleCreate(BaseModel):
    name: str = ""


@router.post("/api/roles")
async def create_console_role(request: Request, data: RoleCreate = RoleCreate()):
    from core.storage import _get_conn
    conn = _get_conn()
    existing = set()
    for row in conn.execute("SELECT role FROM role_state").fetchall():
        try:
            existing.add(str(row["role"]))
        except Exception:
            existing.add(str(row[0]))
    n = 1
    while f"sales_{n}" in existing:
        n += 1
    role = f"sales_{n}"
    # Empty sandbox: no prompt/RAG/greeting until the operator fills them in.
    save_role_state(role, prompt="", rag="", greeting_text="")
    _verify_role_saved(role, prompt="", rag="", greeting="")
    try:
        from rag import index_role_rag
        index_role_rag(role, "")
    except Exception:
        pass
    logger.info("Created new console role {}", role)
    return {"status": "created", "role": role, "display": f"Agent {n}"}


@router.delete("/api/roles/{role}")
async def delete_console_role(role: str, request: Request):
    r = (role or "").strip().lower()
    if r in ("sales_1", "default"):
        raise HTTPException(400, "The default agent (sales_1) cannot be deleted.")
    if not is_console_role(r):
        raise HTTPException(404, f"Agent role {r} not found.")

    from core.storage import _get_conn
    conn = _get_conn()
    conn.execute("DELETE FROM role_state WHERE role = %s", (r,))
    try:
        conn.execute("DELETE FROM app_settings WHERE key LIKE %s", (f"%{r}%",))
    except Exception:
        pass
    try:
        conn.execute("DELETE FROM rag_chunks WHERE role = %s", (r,))
    except Exception:
        pass

    # Clear memory overrides and disk greeting caches
    try:
        from prompts.priya import _ROLE_PROMPT_OVERRIDES, _ROLE_RAG_OVERRIDES
        _ROLE_PROMPT_OVERRIDES.pop(r, None)
        _ROLE_RAG_OVERRIDES.pop(r, None)
    except Exception:
        pass

    try:
        from core.greeting_pcm import greeting_pcm_paths
        p1, p2 = greeting_pcm_paths(r)
        p1.unlink(missing_ok=True)
        p2.unlink(missing_ok=True)
    except Exception:
        pass

    logger.info("Successfully deleted agent role {}", r)
    return {"status": "deleted", "role": r}
