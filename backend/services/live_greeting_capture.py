"""Live greeting PCM capture from Gemini 3.1 Flash (same model/voice as the call).

Connects to Gemini Live WebSocket, asks the model to speak the greeting text
word-for-word, and returns the raw 24 kHz PCM so it can be cached as the
pre-recorded opening audio (``greeting_{role}.pcm``).
"""

from __future__ import annotations

import asyncio
import base64
import json

import websockets

from loguru import logger

from config import settings


def _role_voice(role: str, campaign_id: str = "") -> str:
    """Pick the live voice for a role/campaign (campaign -> per-role -> global -> env -> Leda)."""
    try:
        from core.storage import get_live_voice
        return get_live_voice(role, campaign_id=campaign_id)
    except Exception:
        return "Leda"


async def capture_live_greeting_pcm(role: str, text: str, voice_override: str = "", campaign_id: str = ""):
    """Speak ``text`` via Gemini 3.1 Flash and return ``(pcm, sample_rate)``.

    Sample rate is Gemini Live's native 24 kHz; callers resample to 16 kHz
    before caching/playing. Raises RuntimeError on failure.
    """
    api_key = (settings.gemini_api_key or "").strip()
    model = (settings.gemini_live_model or "models/gemini-3.1-flash-live-preview").strip()
    voice = (voice_override or "").strip() or _role_voice(role, campaign_id=campaign_id)
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY not set — cannot capture greeting")

    ws_url = (
        "wss://generativelanguage.googleapis.com/ws/"
        "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
        f"?key={api_key}"
    )
    system_text = (
        f"You are an authentic, warm, articulate Indian AI voice agent speaking on a phone call with a prospect. Your voice is {voice}. "
        "MANDATORY INDIAN ACCENT: Whatever language you speak (English, Kannada, Malayalam, Hindi, Bengali), you MUST speak with a distinct, 100% authentic INDIAN ACCENT. "
        "Absolutely ZERO American, British, or Western accent. "
        "If the text is in Kannada (ಕನ್ನಡ), speak in warm, natural spoken Kannada (authentic Bengaluru / Karnataka conversational pronunciation and rhythm). "
        "If the text is in Malayalam (മലയാളം), speak in warm, natural spoken Malayalam (authentic Kerala conversational pronunciation and rhythm). "
        "If the text is in Bengali (বাংলা), speak in authentic, native Indian Bengali (Kolkata / West Bengal) with melodic cadence and sweetness. "
        "If the text is in English, speak in clear, natural Indian English with Indian phonology and cadence. "
        "Do NOT sound robotic, synthetic, flat, or American. Sound 100% like a real Indian speaker on the phone. "
        "Speak the greeting EXACTLY as written below, word for word, at a fluid, warm, natural human pace without robotic breaks. "
        "Do not add any extra words, filler, or commentary. Output only the spoken greeting."
    )

    chunks: list[bytes] = []
    setup_done = asyncio.Event()
    turn_done = asyncio.Event()

    async def reader(ws):
        async for raw in ws:
            try:
                msg = json.loads(raw)
            except Exception:
                continue
            if msg.get("setupComplete") is not None:
                setup_done.set()
                continue
            server = msg.get("serverContent") or {}
            turn = server.get("modelTurn") or {}
            for part in turn.get("parts", []):
                audio = part.get("inlineData") or part.get("audio") or {}
                data = audio.get("data")
                if data:
                    chunks.append(base64.b64decode(data))
            if server.get("turnComplete"):
                turn_done.set()
                break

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
                    },
                },
                "systemInstruction": {"parts": [{"text": system_text}]},
            }
        }
        await ws.send(json.dumps(setup))
        reader_task = asyncio.create_task(reader(ws))
        try:
            await asyncio.wait_for(setup_done.wait(), timeout=20)
        except asyncio.TimeoutError:
            reader_task.cancel()
            raise RuntimeError("Gemini Live did not complete setup for greeting capture")
        capture_directive = (
            "[SYSTEM DIRECTIVE - THIS IS NOT CALLER SPEECH. You are the voice agent; "
            "a clean recording of your scripted opening line is being created.]\n"
            "Speak the following line EXACTLY, word for word, as your entire response. "
            "Do NOT respond to it, do NOT translate it, do NOT add, omit, or rephrase any word:\n"
            f'"{text}"'
        )
        await ws.send(
            json.dumps(
                {
                    "clientContent": {
                        "turns": [{"role": "user", "parts": [{"text": capture_directive}]}],
                        "turnComplete": True,
                    }
                }
            )
        )
        try:
            await asyncio.wait_for(turn_done.wait(), timeout=60)
        except asyncio.TimeoutError:
            reader_task.cancel()
            raise RuntimeError("Timed out waiting for Gemini greeting audio")
        reader_task.cancel()

    pcm = b"".join(chunks)
    if not pcm:
        raise RuntimeError("Gemini returned no audio for greeting capture")
    # Sanity-check the capture length against the text: a much-too-short clip
    # means Gemini said something else (e.g. a stray "I'm busy / thank you"
    # line) instead of the greeting. Reject it so a bad recording is never
    # cached and played.
    duration_sec = len(pcm) / 2 / 24000
    words = len((text or "").split())
    min_sec = max(1.0, words * 0.30)
    if duration_sec < min_sec:
        raise RuntimeError(
            f"Greeting capture too short: {duration_sec:.1f}s for {words} words "
            f"(expected >= {min_sec:.1f}s) — model did not speak the greeting verbatim"
        )
    logger.info(
        "Captured greeting via Gemini 3.1 Flash: role={} model={} voice={} ({} bytes, {:.1f}s)",
        role,
        model,
        voice,
        len(pcm),
        duration_sec,
    )
    return pcm, 24000


async def save_greeting_pcm_file(
    role: str,
    pcm: bytes,
    sr: int,
    *,
    variant: str = "",
    greeting_text: str = "",
):
    """Persist greeting PCM + meta to ``greeting_{role}[_variant].pcm``. Returns the path."""
    import hashlib

    from core.greeting_pcm import greeting_pcm_paths

    pcm_path, meta_path = greeting_pcm_paths(role, variant)
    pcm_path.parent.mkdir(parents=True, exist_ok=True)
    h = hashlib.md5((greeting_text or "").strip().encode()).hexdigest()[:16]
    meta = {
        "text_hash": h,
        "voice": _role_voice(role),
        "sr": int(sr),
        "source": "gemini_live_capture",
        "model": (settings.gemini_live_model or "models/gemini-3.1-flash-live-preview").strip(),
    }
    pcm_path.write_bytes(pcm)
    meta_path.write_text(json.dumps(meta, indent=0), encoding="utf-8")
    logger.info("Saved greeting PCM role={} variant={} ({} bytes)", role, variant or "(default)", len(pcm))
    return pcm_path
