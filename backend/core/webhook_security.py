"""Shared authentication helpers for provider webhooks and media streams.

Covers:
- Shared-secret verification for Vobiz HTTP callbacks (recording callback,
  incoming, hangup, stream-status).
- Short-lived HMAC stream tokens that authenticate the ``/ws/vobiz``
  WebSocket: the token is minted when the answer XML is built and is bound to
  the call id, so only the call we just answered can open the media stream.
- Recording-URL host allowlisting and call-id sanitisation for the recording
  download path.
"""

from __future__ import annotations

import hashlib
import hmac
import os
import re
import time
from typing import Optional, Tuple

# Recording downloads may only ever go to Vobiz's own hosts.
_ALLOWED_RECORDING_HOST_SUFFIXES = ("vobiz.ai",)

# camp_id / call ids are used in file paths; keep them strictly path-safe.
_CAMP_ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,128}$")

STREAM_TOKEN_TTL_SECONDS = 120


def sanitize_camp_id(raw: object) -> str:
    """Return the call id if it is path-safe, else an empty string."""
    s = str(raw or "").strip()
    return s if _CAMP_ID_RE.match(s) else ""


def is_allowed_recording_url(url: str) -> bool:
    """True only for https URLs on Vobiz's own hosts (exact host or subdomain)."""
    from urllib.parse import urlparse

    try:
        parsed = urlparse((url or "").strip())
    except Exception:
        return False
    if (parsed.scheme or "").lower() != "https":
        return False
    host = (parsed.hostname or "").lower()
    if not host:
        return False
    return any(
        host == suffix or host.endswith("." + suffix)
        for suffix in _ALLOWED_RECORDING_HOST_SUFFIXES
    )


def _vobiz_webhook_secret() -> str:
    for env_name in ("VOBIZ_WEBHOOK_SECRET", "INBOUND_WEBHOOK_SECRET"):
        val = (os.getenv(env_name) or "").strip()
        if val:
            return val
    try:
        from config import settings

        for attr in ("vobiz_webhook_secret", "inbound_webhook_secret"):
            val = (getattr(settings, attr, "") or "").strip()
            if val:
                return val
    except Exception:
        pass
    return ""


def vobiz_webhook_secret_configured() -> bool:
    return bool(_vobiz_webhook_secret())


def verify_vobiz_webhook(request, *, fail_closed_when_unconfigured: bool = False) -> bool:
    """Verify a Vobiz HTTP callback against the configured shared secret.

    The operator sets VOBIZ_WEBHOOK_SECRET and adds ``?token=<secret>`` to each
    callback URL registered in the Vobiz dashboard. When the secret is
    configured, a missing or wrong token fails closed. When it is not
    configured, the caller decides: sensitive routes pass
    ``fail_closed_when_unconfigured=True`` and are rejected until configured.
    """
    secret = _vobiz_webhook_secret()
    if not secret:
        return not fail_closed_when_unconfigured
    supplied = (
        request.headers.get("X-Webhook-Secret")
        or request.headers.get("X-Vobiz-Signature")
        or request.query_params.get("token")
        or ""
    ).strip()
    if not supplied:
        return False
    return hmac.compare_digest(supplied, secret)


def _stream_signing_secret() -> str:
    val = (os.getenv("STREAM_TOKEN_SECRET") or "").strip()
    if val:
        return val
    # Fall back to the JWT secret so a single configured secret is enough.
    val = (os.getenv("JWT_SECRET_KEY") or "").strip()
    if val:
        return val
    try:
        from core.auth import SECRET_KEY

        return SECRET_KEY or ""
    except Exception:
        return ""


def _stream_signature(camp_id: str, agent_id: str, exp: int) -> str:
    msg = f"{camp_id}|{agent_id or ''}|{int(exp)}".encode("utf-8")
    return hmac.new(
        _stream_signing_secret().encode("utf-8"), msg, hashlib.sha256
    ).hexdigest()


def mint_stream_token(camp_id: str, agent_id: str = "", *, now: Optional[int] = None) -> Tuple[str, int]:
    """Mint a short-lived token authorising one ``/ws/vobiz`` connection."""
    exp = int(now if now is not None else time.time()) + STREAM_TOKEN_TTL_SECONDS
    return _stream_signature(camp_id or "", agent_id or "", exp), exp


def verify_stream_token(
    token: object,
    camp_id: str,
    agent_id: str = "",
    exp: object = None,
    *,
    now: Optional[int] = None,
) -> bool:
    """Verify a stream token: right signature, right call, not expired."""
    try:
        exp_i = int(exp)  # type: ignore[arg-type]
    except (TypeError, ValueError):
        return False
    current = int(now if now is not None else time.time())
    if exp_i < current:
        return False
    supplied = str(token or "").strip()
    if not supplied:
        return False
    expected = _stream_signature(camp_id or "", agent_id or "", exp_i)
    return hmac.compare_digest(supplied, expected)
