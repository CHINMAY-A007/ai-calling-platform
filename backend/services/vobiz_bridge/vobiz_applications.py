"""Vobiz Application management (answer/hangup/callback webhook apps) — REST API.

Provides complete management of Vobiz Applications and Phone Number bindings:
- Listing, creating, updating, retrieving, deleting applications.
- Inbound call routing, hangup events, and recording completion callbacks.
- Dual-endpoint number-to-application attachment.
"""

from __future__ import annotations

import re
from typing import Any, Optional
import httpx
from loguru import logger

VOBIZ_API_BASE = "https://api.vobiz.ai/api/v1"


async def _request(
    method: str,
    url: str,
    auth_id: str,
    auth_token: str,
    json_body: Optional[dict[str, Any]] = None,
    params: Optional[dict[str, Any]] = None,
) -> dict[str, Any] | list[Any]:
    headers = {
        "X-Auth-ID": auth_id,
        "X-Auth-Token": auth_token,
        "Content-Type": "application/json",
    }
    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.request(method, url, json=json_body, params=params, headers=headers)
    if resp.status_code >= 400:
        raise RuntimeError(f"Vobiz {method} {url} -> {resp.status_code}: {resp.text[:300]}")
    try:
        return resp.json()
    except Exception:
        return {"raw": resp.text, "status_code": resp.status_code}


async def list_applications(
    auth_id: str,
    auth_token: str,
    limit: int = 50,
    offset: int = 0,
) -> list[dict[str, Any]]:
    """List all configured Vobiz voice applications."""
    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Application/"
    try:
        data = await _request("GET", url, auth_id, auth_token, params={"limit": limit, "offset": offset})
    except Exception as exc:
        # Fallback to lowercase applications path
        alt_url = f"{VOBIZ_API_BASE}/Account/{auth_id}/applications/"
        try:
            data = await _request("GET", alt_url, auth_id, auth_token, params={"limit": limit, "offset": offset})
        except Exception:
            raise exc

    if isinstance(data, list):
        return data
    if isinstance(data, dict):
        return data.get("applications", data.get("objects", data.get("results", [])))
    return []


async def get_application(auth_id: str, auth_token: str, app_id: str) -> dict[str, Any]:
    """Retrieve details of a single Vobiz application by ID."""
    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Application/{app_id}/"
    try:
        res = await _request("GET", url, auth_id, auth_token)
        return res if isinstance(res, dict) else {"result": res}
    except Exception as exc:
        alt_url = f"{VOBIZ_API_BASE}/Account/{auth_id}/applications/{app_id}/"
        try:
            res = await _request("GET", alt_url, auth_id, auth_token)
            return res if isinstance(res, dict) else {"result": res}
        except Exception:
            raise exc


async def create_application(
    auth_id: str,
    auth_token: str,
    friendly_name: str,
    voice_url: str,
    voice_method: str = "POST",
    hangup_url: str = "",
    hangup_method: str = "POST",
    callback_url: str = "",
    callback_method: str = "POST",
    callback_events: Optional[list[str]] = None,
    record: bool | str | None = True,
    recording_callback_url: str = "",
    recording_callback_method: str = "POST",
    fallback_answer_url: str = "",
    fallback_method: str = "POST",
    **kwargs: Any,
) -> dict[str, Any]:
    """Create a new Vobiz voice application with complete webhook & recording configuration.

    Supports answer_url/voice_url, hangup_url, callback_url with events
    (Ring, Hangup, recording.completed), and recording settings.
    """
    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Application/"
    events = (
        callback_events
        if callback_events is not None
        else ["Ring", "Hangup", "recording.completed"]
    )

    body: dict[str, Any] = {
        "app_name": friendly_name,
        "friendly_name": friendly_name,
        "name": friendly_name,
        "answer_url": voice_url,
        "voice_url": voice_url,
        "answer_method": voice_method,
        "voice_method": voice_method,
    }

    if hangup_url:
        body["hangup_url"] = hangup_url
        body["hangup_method"] = hangup_method

    if callback_url:
        body["callback_url"] = callback_url
        body["callback_method"] = callback_method

    if events:
        body["callback_events"] = events

    if record is not None:
        body["record"] = record
        body["record_session"] = record

    if recording_callback_url:
        body["recording_callback_url"] = recording_callback_url
        body["recording_callback_method"] = recording_callback_method

    if fallback_answer_url:
        body["fallback_answer_url"] = fallback_answer_url
        body["fallback_method"] = fallback_method

    for k, v in kwargs.items():
        if v is not None and k not in body:
            body[k] = v

    try:
        res = await _request("POST", url, auth_id, auth_token, json_body=body)
        return res if isinstance(res, dict) else {"result": res}
    except Exception as exc:
        alt_url = f"{VOBIZ_API_BASE}/Account/{auth_id}/applications/"
        try:
            res = await _request("POST", alt_url, auth_id, auth_token, json_body=body)
            return res if isinstance(res, dict) else {"result": res}
        except Exception:
            raise exc


async def update_application(
    auth_id: str,
    auth_token: str,
    app_id: str,
    friendly_name: str = "",
    voice_url: str = "",
    voice_method: str = "POST",
    hangup_url: str = "",
    hangup_method: str = "POST",
    callback_url: str = "",
    callback_method: str = "POST",
    callback_events: Optional[list[str]] = None,
    record: bool | str | None = None,
    recording_callback_url: str = "",
    recording_callback_method: str = "POST",
    fallback_answer_url: str = "",
    fallback_method: str = "POST",
    **kwargs: Any,
) -> dict[str, Any]:
    """Update an existing Vobiz application's settings."""
    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Application/{app_id}/"
    body: dict[str, Any] = {}

    if friendly_name:
        body["app_name"] = friendly_name
        body["friendly_name"] = friendly_name
        body["name"] = friendly_name

    if voice_url:
        body["answer_url"] = voice_url
        body["voice_url"] = voice_url
        body["answer_method"] = voice_method
        body["voice_method"] = voice_method

    if hangup_url:
        body["hangup_url"] = hangup_url
        body["hangup_method"] = hangup_method

    if callback_url:
        body["callback_url"] = callback_url
        body["callback_method"] = callback_method

    if callback_events is not None:
        body["callback_events"] = callback_events

    if record is not None:
        body["record"] = record
        body["record_session"] = record

    if recording_callback_url:
        body["recording_callback_url"] = recording_callback_url
        body["recording_callback_method"] = recording_callback_method

    if fallback_answer_url:
        body["fallback_answer_url"] = fallback_answer_url
        body["fallback_method"] = fallback_method

    for k, v in kwargs.items():
        if v is not None and k not in body:
            body[k] = v

    try:
        res = await _request("POST", url, auth_id, auth_token, json_body=body)
        return res if isinstance(res, dict) else {"result": res}
    except Exception as exc:
        alt_url = f"{VOBIZ_API_BASE}/Account/{auth_id}/applications/{app_id}/"
        try:
            res = await _request("POST", alt_url, auth_id, auth_token, json_body=body)
            return res if isinstance(res, dict) else {"result": res}
        except Exception:
            raise exc


async def delete_application(auth_id: str, auth_token: str, app_id: str) -> dict[str, Any]:
    """Delete a Vobiz voice application by ID."""
    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Application/{app_id}/"
    try:
        res = await _request("DELETE", url, auth_id, auth_token)
        return res if isinstance(res, dict) else {"result": res}
    except Exception as exc:
        alt_url = f"{VOBIZ_API_BASE}/Account/{auth_id}/applications/{app_id}/"
        try:
            res = await _request("DELETE", alt_url, auth_id, auth_token)
            return res if isinstance(res, dict) else {"result": res}
        except Exception:
            raise exc


async def attach_number_to_application(
    auth_id: str,
    auth_token: str,
    app_id: str,
    number: str,
) -> dict[str, Any]:
    """Attach a phone number to a Vobiz application.

    Supports both compliant Vobiz/Plivo endpoints:
    1. POST /Account/{auth_id}/Application/{app_id}/Numbers/ with {"number": number}
    2. POST /Account/{auth_id}/numbers/{number}/application with {"application_id": app_id}
    """
    clean_num = str(number).strip()
    digits = re.sub(r"\D", "", clean_num)
    e164_num = f"+{digits}" if not clean_num.startswith("+") else clean_num

    url_app_numbers = f"{VOBIZ_API_BASE}/Account/{auth_id}/Application/{app_id}/Numbers/"
    body_app_numbers = {"number": e164_num}

    url_number_app = f"{VOBIZ_API_BASE}/Account/{auth_id}/numbers/{e164_num}/application"
    body_number_app = {"application_id": app_id}

    # Attempt Primary Endpoint: /Application/{app_id}/Numbers/
    try:
        res = await _request("POST", url_app_numbers, auth_id, auth_token, json_body=body_app_numbers)
        return res if isinstance(res, dict) else {"result": res}
    except Exception as exc1:
        logger.warning(
            "Primary attach number endpoint failed for app {}: {}. Trying alternate endpoint...",
            app_id, exc1,
        )
        # Attempt Alternate Endpoint: /numbers/{number}/application
        try:
            res = await _request("POST", url_number_app, auth_id, auth_token, json_body=body_number_app)
            return res if isinstance(res, dict) else {"result": res}
        except Exception as exc2:
            if digits != e164_num:
                try:
                    url_bare = f"{VOBIZ_API_BASE}/Account/{auth_id}/numbers/{digits}/application"
                    res = await _request("POST", url_bare, auth_id, auth_token, json_body=body_number_app)
                    return res if isinstance(res, dict) else {"result": res}
                except Exception:
                    pass
            raise RuntimeError(
                f"Failed to attach number {number} to application {app_id}: {exc1} | {exc2}"
            )


async def detach_number_from_application(
    auth_id: str,
    auth_token: str,
    app_id: str,
    number: str,
) -> dict[str, Any]:
    """Detach or unbind a phone number from a Vobiz application."""
    clean_num = str(number).strip()
    digits = re.sub(r"\D", "", clean_num)
    e164_num = f"+{digits}" if not clean_num.startswith("+") else clean_num

    url = f"{VOBIZ_API_BASE}/Account/{auth_id}/Application/{app_id}/Numbers/{e164_num}/"
    try:
        res = await _request("DELETE", url, auth_id, auth_token)
        return res if isinstance(res, dict) else {"result": res}
    except Exception as exc1:
        alt_url = f"{VOBIZ_API_BASE}/Account/{auth_id}/numbers/{e164_num}/application"
        try:
            res = await _request("DELETE", alt_url, auth_id, auth_token)
            return res if isinstance(res, dict) else {"result": res}
        except Exception:
            raise exc1
