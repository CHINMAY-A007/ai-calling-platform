"""Post-call analysis via Gemini REST (audio + transcript)."""

from __future__ import annotations

import base64
import json
import re
from pathlib import Path

import httpx
from loguru import logger

from config import settings

_TIMEOUT_SECONDS = 90.0
_MIN_WAV_BYTES = 16000  # ~0.5s of PCM16 mono 16kHz audio

_ALLOWED_DISPOSITIONS = frozenset(
    {
        "demo_booked",
        "interested",
        "pricing_inquiry",
        "inquiry",
        "callback_requested",
        "service_booking",
        "complaint",
        "not_interested",
        "other",
    }
)


def _system_prompt() -> str:
    """System prompt for call analysis — configured via .env, never hardcoded."""
    return (settings.gemini_call_analysis_prompt or "").strip()


def _parse_model_json(text) -> dict:
    """Strip ``` fences, json.loads, require a JSON object ({} on failure)."""
    text = str(text or "").strip()
    if text.startswith("```"):
        first_nl = text.find("\n")
        if first_nl != -1:
            text = text[first_nl + 1 :]
        text = text.strip()
        if text.endswith("```"):
            text = text[:-3].strip()
    try:
        result = json.loads(text)
    except (ValueError, TypeError) as e:
        logger.warning("Analysis returned invalid JSON: {}", e)
        return {}
    if not isinstance(result, dict):
        logger.warning("Analysis returned a non-object JSON payload")
        return {}
    return result


async def analyze_call_audio(wav_path: str) -> dict:
    """Analyze a WAV call recording via Gemini (inline audio). Empty for bad audio."""
    try:
        size = Path(wav_path).stat().st_size
    except Exception as e:
        logger.warning("WAV not readable: {} — {}", wav_path, e)
        return {}
    if size < _MIN_WAV_BYTES:
        logger.info("WAV too short to analyze ({} bytes): {}", size, wav_path)
        return {}
    try:
        data = base64.b64encode(Path(wav_path).read_bytes()).decode("ascii")
    except Exception as e:
        logger.warning("Failed to read WAV {}: {}", wav_path, e)
        return {}
    return await _gemini_analyze(
        [{"inline_data": {"mime_type": "audio/wav", "data": data}}],
        _system_prompt(),
    )


async def analyze_call_transcript(transcript, *args, **kwargs) -> dict:
    """Analyze a call transcript (text) via Gemini. Empty dict for empty input."""
    if transcript is None or not str(transcript).strip():
        return {}
    sysp = _system_prompt()
    try:
        from datetime import datetime

        from services.callback_time import zoneinfo_safe

        tz = zoneinfo_safe(getattr(settings, "transcript_callback_tz", "Asia/Kolkata"))
        now = datetime.now(tz)
        sysp += (
            "\n\nCURRENT DATE AND TIME (resolve every callback request against this): "
            + now.strftime("%Y-%m-%d %H:%M:%S %Z (%A)")
            + ".\nWhen the caller asks to be called back, ALSO include the key "
            '"callback_reminder_epoch": integer Unix epoch SECONDS for the exact moment '
            "to call back. For relative times like 'after 2 hours' add that duration to "
            "the current time. If no callback is requested, set it to null."
        )
    except Exception:
        pass
    if (settings.deepseek_api_key or "").strip():
        logger.info("Post-call transcript analysis engine: deepseek")
        return await _deepseek_analyze(str(transcript), sysp)
    logger.info("Post-call transcript analysis engine: gemini")
    return await _gemini_analyze([{"text": str(transcript)}], sysp)


async def _deepseek_analyze(text: str, system_prompt: str) -> dict:
    """Analyze text via DeepSeek chat completions. Empty dict on any failure."""
    api_key = (settings.deepseek_api_key or "").strip()
    if not api_key:
        logger.warning("DeepSeek analysis skipped: no DEEPSEEK_API_KEY configured")
        return {}
    if not system_prompt:
        logger.warning("DeepSeek analysis skipped: system prompt not set in .env")
        return {}
    model = (settings.deepseek_model or "deepseek-flash").strip()
    base_url = (settings.deepseek_base_url or "https://api.deepseek.com").strip().rstrip("/")
    url = f"{base_url}/chat/completions"
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": text},
        ],
        "response_format": {"type": "json_object"},
        "stream": False,
    }
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        logger.warning("DeepSeek analysis request failed: {}", e)
        return {}
    try:
        content = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as e:
        logger.warning("DeepSeek analysis response missing content: {}", e)
        return {}
    return _parse_model_json(content)


async def _gemini_analyze(parts: list, system_prompt: str) -> dict:
    """Send parts to Gemini generateContent and parse the JSON response."""
    api_key = (settings.gemini_api_key or "").strip()
    if not api_key:
        logger.warning("Gemini analysis skipped: no GEMINI_API_KEY configured")
        return {}
    if not system_prompt:
        logger.warning("Gemini analysis skipped: GEMINI_CALL_ANALYSIS_PROMPT not set in .env")
        return {}
    model = (settings.gemini_call_analysis_model or "gemini-2.5-flash").strip()
    endpoint = settings.gemini_endpoint or ""
    if not endpoint:
        logger.warning("Gemini analysis skipped: GEMINI_ENDPOINT not set")
        return {}
    url = endpoint.format(model=model)
    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "systemInstruction": {"parts": [{"text": system_prompt}]},
        "generationConfig": {"responseMimeType": "application/json"},
    }
    try:
        async with httpx.AsyncClient(timeout=_TIMEOUT_SECONDS) as client:
            resp = await client.post(url, params={"key": api_key}, json=payload)
            resp.raise_for_status()
            data = resp.json()
    except Exception as e:
        logger.warning("Gemini analysis request failed: {}", e)
        return {}
    try:
        text = data["candidates"][0]["content"]["parts"][0]["text"]
    except (KeyError, IndexError, TypeError) as e:
        logger.warning("Gemini analysis response missing text: {}", e)
        return {}
    return _parse_model_json(text)


def canonical_disposition(disposition, *args, **kwargs) -> str:
    """Normalize any disposition string to the allowed set (default not_interested)."""
    if disposition is None:
        return "not_interested"
    raw = str(disposition).strip().lower()
    if not raw:
        return "not_interested"
    if raw in _ALLOWED_DISPOSITIONS:
        return raw
    norm = re.sub(r"[^a-z]", "", raw)
    if "notinterested" in norm:
        return "not_interested"
    if "demo" in norm:
        return "demo_booked"
    if "pricing" in norm:
        return "pricing_inquiry"
    if "callback" in norm:
        return "callback_requested"
    if "interested" in norm:
        return "interested"
    if "inquiry" in norm or "enquiry" in norm or "interest" in norm:
        return "inquiry"
    if "booking" in norm or "service" in norm:
        return "service_booking"
    if "complaint" in norm:
        return "complaint"
    return "other"