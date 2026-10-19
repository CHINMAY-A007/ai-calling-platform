"""Call-duration guard — kills runaway/abandoned Vobiz calls.

A stuck or orphaned call bills indefinitely: a call whose audio stream ended
but was never hung up stayed live for 114 minutes and billed $43.70. There was
no time-based limit anywhere.

This module sweeps the Vobiz account for live calls on a timer and terminates
any call that exceeds MAX_CALL_SECONDS via the documented endpoint:

    DELETE https://api.vobiz.ai/api/v1/Account/{auth_id}/Call/{call_uuid}/

Start time comes from `mark_started()` (called on the StartStream webhook) and
falls back to first-observation time, so it also catches calls this process
never saw start.
"""
from __future__ import annotations

import asyncio
import time

from loguru import logger

from config import settings

_API = "https://api.vobiz.ai/api/v1"

_started: dict[str, float] = {}
_first_seen: dict[str, float] = {}


def _auth() -> tuple[str, str]:
    aid = (getattr(settings, "vobiz_auth_id", "") or "").strip()
    tok = (getattr(settings, "vobiz_auth_token", "") or "").strip()
    return aid, tok


def _max_seconds() -> int:
    try:
        return max(30, int(getattr(settings, "max_call_seconds", 300) or 300))
    except Exception:
        return 300


def mark_started(call_uuid: str) -> None:
    if call_uuid:
        _started.setdefault(call_uuid, time.monotonic())
        _first_seen.setdefault(call_uuid, time.monotonic())


def mark_ended(call_uuid: str) -> None:
    if call_uuid:
        _started.pop(call_uuid, None)
        _first_seen.pop(call_uuid, None)


async def sweep_once() -> int:
    aid, tok = _auth()
    if not aid or not tok:
        return 0
    import httpx

    killed = 0
    limit = _max_seconds()
    now = time.monotonic()
    headers = {"X-Auth-ID": aid, "X-Auth-Token": tok}
    async with httpx.AsyncClient() as client:
        try:
            r = await client.get(
                f"{_API}/Account/{aid}/Call/", params={"status": "live"},
                headers=headers, timeout=15,
            )
            r.raise_for_status()
            live = list((r.json() or {}).get("calls") or [])
        except Exception as e:
            logger.warning("call_guard: live-call list failed: {}", str(e)[:120])
            return 0

        for u in live:
            start = _started.get(u)
            if start is None:
                start = _first_seen.setdefault(u, now)
            age = now - start
            if age > limit:
                try:
                    hr = await client.delete(
                        f"{_API}/Account/{aid}/Call/{u}/", headers=headers, timeout=15
                    )
                    logger.warning(
                        "call_guard: hung up call {} after {:.0f}s (limit {}s) -> HTTP {}",
                        u[:8], age, limit, hr.status_code,
                    )
                    killed += 1
                except Exception as e:
                    logger.warning("call_guard: hangup {} failed: {}", u[:8], str(e)[:120])
                _started.pop(u, None)
                _first_seen.pop(u, None)

        live_set = set(live)
        for d in (_started, _first_seen):
            for k in list(d):
                if k not in live_set:
                    d.pop(k, None)
    return killed


async def guard_loop() -> None:
    try:
        interval = max(10, int(getattr(settings, "call_guard_interval_sec", 45) or 45))
    except Exception:
        interval = 45
    logger.info("call_guard: started (every {}s, max call {}s)", interval, _max_seconds())
    while True:
        try:
            await asyncio.sleep(interval)
            await sweep_once()
        except asyncio.CancelledError:
            raise
        except Exception as e:
            logger.warning("call_guard: loop error: {}", str(e)[:140])


if __name__ == "__main__":
    import asyncio as _a

    print("max_call_seconds =", _max_seconds())
    print("auth configured  =", bool(_auth()[0] and _auth()[1]))
    _a.run(sweep_once())
