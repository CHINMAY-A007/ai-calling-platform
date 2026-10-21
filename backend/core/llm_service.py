"""Gemini model discovery, purpose and recommendations.

The model list comes from the Gemini API, so the dropdown is never a hard
coded guess. Each model is then given a purpose, and the best model for each
job is recommended.
"""

from __future__ import annotations

import re
from typing import Any, Optional

import httpx

GEMINI_LIST_URL = "https://generativelanguage.googleapis.com/v1beta/models"

# What each model family is for. The live models speak, the flash models
# transcribe and analyse, the pro models reason.
PURPOSE_RULES: list[tuple[str, str, str]] = [
    (r"live", "Live voice, speech to speech", "A voice agent that listens and answers in real time"),
    (r"tts", "Text to speech", "Turns text into audio"),
    (r"embedding", "Embeddings", "Turns text into vectors for retrieval"),
    (r"image|nano-banana", "Image understanding", "Reads images and screenshots"),
    (r"pro", "Deep analysis and reasoning", "Slower, stronger. Used for post call analysis and summaries"),
    (r"flash-lite", "Fast and light", "The cheapest and quickest model for light work"),
    (r"flash", "Transcription and analysis", "Fast and cheap. Transcribes audio and reads transcripts"),
    (r"gemma", "General text and vision", "An open weight model that runs anywhere"),
]

# Which model we would use for which job, best first.
RECOMMENDATIONS: dict[str, list[str]] = {
    "live_audio": [
        "models/gemini-3.1-flash-live-preview",
        "models/gemini-2.5-flash-native-audio-preview",
        "models/gemini-2.0-flash-live-001",
    ],
    "transcription": [
        "models/gemini-3.5-flash",
        "models/gemini-3.1-flash-lite",
        "models/gemini-2.5-flash",
        "models/gemini-2.0-flash",
    ],
    "analysis": [
        "models/gemini-3.5-flash",
        "models/gemini-3.1-pro-preview",
        "models/gemini-2.5-pro",
        "models/gemini-2.5-flash",
    ],
}


async def list_models(api_key: str) -> list[dict]:
    """Ask the Gemini API which models this key can use."""
    key = (api_key or "").strip()
    if not key:
        raise ValueError("No API key")
    url = f"{GEMINI_LIST_URL}?key={key}"
    async with httpx.AsyncClient(timeout=25) as client:
        response = await client.get(url)
    if response.status_code >= 400:
        try:
            detail = response.json().get("error", {}).get("message") or response.text
        except Exception:
            detail = response.text
        raise ValueError(f"Gemini rejected the key: {detail}")
    payload = response.json()
    models = payload.get("models") or []
    return [_describe(m) for m in models]


async def test_key(api_key: str) -> dict:
    """Check a key and report what it can reach."""
    try:
        models = await list_models(api_key)
    except ValueError as exc:
        return {"ok": False, "error": str(exc), "model_count": 0}
    except Exception as exc:
        return {"ok": False, "error": f"Could not reach the Gemini API: {exc}", "model_count": 0}
    return {
        "ok": True,
        "error": "",
        "model_count": len(models),
        "models": models,
        "recommendations": recommend(models),
    }


def _describe(model: dict) -> dict:
    """Give one model a purpose, based on its id, name and methods."""
    model_id = str(model.get("name") or "").strip()
    short = model_id.split("/")[-1]
    title = str(model.get("displayName") or short)
    description = str(model.get("description") or "").strip()
    methods = model.get("supportedGenerationMethods") or []
    input_limit = int(model.get("inputTokenLimit") or 0)
    output_limit = int(model.get("outputTokenLimit") or 0)

    purpose = "General text and vision"
    use = "Suitable for text, vision and reasoning tasks"
    for pattern, label, note in PURPOSE_RULES:
        if re.search(pattern, short, re.IGNORECASE):
            purpose = label
            use = note
            break

    if not description:
        description = f"{title}. {use}."

    return {
        "id": model_id,
        "title": title,
        "description": description[:320],
        "purpose": purpose,
        "use": use,
        "methods": methods,
        "input_token_limit": input_limit,
        "output_token_limit": output_limit,
    }


def recommend(models: list[dict]) -> dict:
    """Pick the best model for each job from the models the key can use."""
    available = {m["id"]: m for m in models}
    short_available = {m["id"].split("/")[-1]: m for m in models}
    out: dict[str, Optional[dict]] = {}

    for job, preferences in RECOMMENDATIONS.items():
        chosen = None
        for preferred in preferences:
            if preferred in available:
                chosen = available[preferred]
                break
            short = preferred.split("/")[-1]
            if short in short_available:
                chosen = short_available[short]
                break
        if chosen is None:
            # Fall back on the purpose we derived.
            wanted = {
                "live_audio": "Live voice, speech to speech",
                "transcription": "Transcription and analysis",
                "analysis": "Transcription and analysis",
            }[job]
            for model in models:
                if model["purpose"] == wanted:
                    chosen = model
                    break
        if chosen is None and job == "live_audio":
            # The Gemini model list does not publish the Live models for most
            # keys, so we point at the one the bridge is configured with and
            # say plainly that the API did not list it.
            configured = _configured_live_model()
            if configured:
                return {
                    **{
                        key: (value if not isinstance(value, dict) else value)
                        for key, value in out.items()
                    },
                    "live_audio": {
                        "id": configured,
                        "title": configured.split("/")[-1],
                        "purpose": "Live voice, speech to speech",
                        "use": "A voice agent that listens and answers in real time",
                        "listed_by_api": False,
                    },
                }
        if chosen is None and models:
            chosen = models[0]
        out[job] = {
            "id": chosen["id"],
            "title": chosen["title"],
            "purpose": chosen["purpose"],
            "use": chosen["use"],
            "listed_by_api": True,
        } if chosen else None
    return out


def _configured_live_model() -> str:
    """The Live model the voice bridge is configured with."""
    try:
        from config import settings

        return (getattr(settings, "gemini_live_model", "") or "").strip()
    except Exception:
        return ""


JOB_LABELS = {
    "live_audio": "Live voice agent, speech to speech",
    "transcription": "Transcription of call audio",
    "analysis": "Post call analysis and summaries",
}
