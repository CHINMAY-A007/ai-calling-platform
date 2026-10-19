"""Callback-time helpers: resolve relative callback requests ("after 2 hours",
"kal shaam") to an absolute epoch, and timezone helpers."""

from __future__ import annotations

import re
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

# Words that imply the caller asked for a callback (gate before parsing).
_CB_HINTS = (
    "call back", "callback", "call me", "call later", "later", "busy",
    "after", "tomorrow", "kal", "baad", "bad", "follow up", "follow-up",
    "next week", "shaam", "subah", "evening", "morning",
)

_HOUR = r"(?:hour|hr|ghant|ghanta|ghante|ghanto)"
_MIN = r"(?:min|minute|minutes|minit)"


def zoneinfo_safe(name: str):
    """Return a tzinfo for ``name``, falling back to UTC."""
    try:
        return ZoneInfo(name)
    except Exception:
        return ZoneInfo("UTC")


def parse_relative_callback_epoch(text: str, now: datetime | None = None, tz=None):
    """Parse a relative callback time from free text. Returns epoch float or None."""
    if not text:
        return None
    t = str(text).lower()
    now = now or datetime.now(tz or ZoneInfo("UTC"))

    # "after 2 hours" / "in 2 hours" / "2 hours later" / "2 ghante baad"
    m = re.search(r"(?:after|in|within)\s*(\d+)\s*" + _HOUR, t) or re.search(
        r"(\d+)\s*" + _HOUR + r"\s*(?:later|baad|bad)", t
    )
    if m:
        return (now + timedelta(hours=int(m.group(1)))).timestamp()

    # "after 30 minutes" / "in 20 mins"
    m = re.search(r"(?:after|in|within)\s*(\d+)\s*" + _MIN, t) or re.search(
        r"(\d+)\s*" + _MIN + r"\s*(?:later|baad|bad)", t
    )
    if m:
        return (now + timedelta(minutes=int(m.group(1)))).timestamp()

    # "tomorrow" / "kal" (+ optional clock time or part of day) — check BEFORE
    # the plain clock-time branch so "tomorrow at 5pm" means tomorrow.
    if "tomorrow" in t or re.search(r"\bkal\b", t):
        base = now + timedelta(days=1)
        hm = re.search(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)", t)
        if hm:
            h = int(hm.group(1))
            mi = int(hm.group(2) or 0)
            ap = hm.group(3)
            if ap == "pm" and h < 12:
                h += 12
            if ap == "am" and h == 12:
                h = 0
            return base.replace(hour=h, minute=mi, second=0, microsecond=0).timestamp()
        return _apply_part_of_day(base, t).timestamp()

    # explicit clock time today, e.g. "at 5 pm", "5:30pm"
    hm = re.search(r"(?:at\s*)?(\d{1,2})(?::(\d{2}))?\s*(am|pm)", t)
    if hm:
        h = int(hm.group(1))
        mi = int(hm.group(2) or 0)
        ap = hm.group(3)
        if ap == "pm" and h < 12:
            h += 12
        if ap == "am" and h == 12:
            h = 0
        cand = now.replace(hour=h, minute=mi, second=0, microsecond=0)
        if cand.timestamp() <= now.timestamp():
            cand += timedelta(days=1)
        return cand.timestamp()

    # part-of-day words without a date → today (or tomorrow if already past)
    part = _part_of_day_hour(t)
    if part is not None:
        cand = now.replace(hour=part, minute=0, second=0, microsecond=0)
        if cand.timestamp() <= now.timestamp():
            cand += timedelta(days=1)
        return cand.timestamp()

    # "next week"
    if "next week" in t:
        return (now + timedelta(days=7)).timestamp()

    return None


def _part_of_day_hour(t: str):
    if "morning" in t or "subah" in t:
        return 10
    if "evening" in t or "shaam" in t or "sham" in t:
        return 17
    if "afternoon" in t or "dopahar" in t:
        return 14
    if "night" in t or "raat" in t:
        return 20
    return None


def _apply_part_of_day(base: datetime, t: str) -> datetime:
    h = _part_of_day_hour(t)
    if h is not None:
        return base.replace(hour=h, minute=0, second=0, microsecond=0)
    return base


def annotate_analysis_callback_epoch(analysis, tz_name: str = "Asia/Kolkata", transcript_text: str = "", **kwargs):
    """If the analysis implies a callback but has no epoch, resolve a relative
    time from the summary/next_action/transcript and set ``callback_reminder_epoch``."""
    if not isinstance(analysis, dict):
        return analysis
    try:
        if analysis.get("callback_reminder_epoch"):
            return analysis
        blob = " ".join(
            str(analysis.get(k) or "")
            for k in ("summary", "next_action", "requested_callback_datetime_iso", "disposition")
        ) + " " + str(transcript_text or "")
        low = blob.lower()
        if not any(h in low for h in _CB_HINTS):
            return analysis
        tz = zoneinfo_safe(tz_name)
        now = datetime.now(tz)
        ep = parse_relative_callback_epoch(blob, now=now, tz=tz)
        if ep:
            analysis["callback_reminder_epoch"] = ep
            analysis["requested_callback_datetime_iso"] = datetime.fromtimestamp(ep, tz).isoformat()
    except Exception:
        pass
    return analysis
