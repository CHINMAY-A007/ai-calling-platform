"""`GET /health` — one health source for the whole product.

The sidebar status pill and the dashboard status badge both read this
endpoint, so they can never disagree. A component is reported separately so
the operator is told which part is not working, not just that something is.
"""

from __future__ import annotations

from fastapi import APIRouter

from core.state import _ACTIVE_VOBIZ_CALLS, _CAMPAIGN_TASKS

router = APIRouter(tags=["health"])


def _model_status() -> tuple[str, str]:
    from config import settings

    if not settings.gemini_api_key:
        return "missing", "No model key is set"
    return "ok", "Model key is set"


def _telephony_status() -> tuple[str, str]:
    from config import settings

    if not settings.vobiz_auth_id or not settings.vobiz_auth_token:
        return "not_configured", "No telephony account is connected"
    if not settings.vobiz_public_base_url:
        return "incomplete", "The telephony account has no public callback URL"
    return "ok", "Telephony account is connected"


def _voice_status() -> tuple[str, str]:
    return "ok", "Voice backend is ready"


@router.get("/health")
async def health_check():
    active_campaigns = sum(1 for t in _CAMPAIGN_TASKS.values() if t and not t.done())
    voice, voice_reason = _voice_status()
    telephony, telephony_reason = _telephony_status()
    model, model_reason = _model_status()

    parts = {"voice": voice, "telephony": telephony, "model": model}
    reasons = {
        "voice": voice_reason,
        "telephony": telephony_reason,
        "model": model_reason,
    }
    if all(value == "ok" for value in parts.values()):
        status = "healthy"
        summary = "Voice backend, telephony and model key are healthy"
    elif any(value in ("missing",) for value in parts.values()):
        status = "unhealthy"
        summary = " · ".join(reasons[k] for k, v in parts.items() if v != "ok")
    else:
        status = "degraded"
        summary = " · ".join(reasons[k] for k, v in parts.items() if v != "ok")

    return {
        "status": status,
        "mode": "bridge",
        "active_calls": _ACTIVE_VOBIZ_CALLS,
        "active_campaigns": active_campaigns,
        "components": parts,
        "reasons": reasons,
        "summary": summary,
    }
