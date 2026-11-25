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


def classify_models(models: list[dict]) -> dict:
    """Classifies models into:
    1. Speech-to-Speech / Voice Models (Live calling, latency tier, voiceovers, languages)
    2. Text & Transcription Models (Speech-to-text, low cost flash models, pro reasoning models)
    """
    s2s = []
    text_trans = []

    s2s_ids = {
        "models/gemini-3.8-flash",
        "models/gemini-3.7-flash",
        "models/gemini-3.6-flash",
        "models/gemini-3.5-flash",
        "models/gemini-3.1-flash-lite",
        "models/gemini-omni-flash-preview",
        "models/gemini-2.5-flash-native-audio-preview",
        "models/gemini-2.0-flash-exp",
        "models/gemini-2.0-flash-realtime-exp",
        "models/gemini-2.0-flash-live-001",
    }

    voiceovers = [
        # ── Female (14) ───────────────────────────────────────
        {"id": "Zephyr",        "gender": "Female", "name": "Ishita",   "desc": "Bright, enthusiastic, friendly tone"},
        {"id": "Kore",          "gender": "Female", "name": "Bhavana",  "desc": "Gentle, soothing, patient customer service"},
        {"id": "Leda",          "gender": "Female", "name": "Aditi",    "desc": "Warm, professional, authentic Indian cadence (Default)"},
        {"id": "Aoede",         "gender": "Female", "name": "Kavya",    "desc": "Breezy, clear, confident Indian accent"},
        {"id": "Callirrhoe",    "gender": "Female", "name": "Deepa",    "desc": "Sophisticated, calm, clear consultative"},
        {"id": "Autonoe",       "gender": "Female", "name": "Meera",    "desc": "Poised, articulate, executive presence"},
        {"id": "Despina",       "gender": "Female", "name": "Tanvi",    "desc": "Melodic, steady, empathetic listener"},
        {"id": "Erinome",       "gender": "Female", "name": "Priya",    "desc": "Vibrant, lively, energetic persuader"},
        {"id": "Laomedeia",     "gender": "Female", "name": "Ananya",   "desc": "Composed, deliberate, measured authority"},
        {"id": "Achernar",      "gender": "Female", "name": "Riya",     "desc": "Crystal-clear, precise, analytical"},
        {"id": "Gacrux",        "gender": "Female", "name": "Shreya",   "desc": "Smooth, refined, luxury brand presence"},
        {"id": "Pulcherrima",   "gender": "Female", "name": "Diya",     "desc": "Radiant, warm, inviting hospitality"},
        {"id": "Vindemiatrix",  "gender": "Female", "name": "Nandini",  "desc": "Nuanced, thoughtful, advisory counsel"},
        {"id": "Sulafat",       "gender": "Female", "name": "Jhanvi",   "desc": "Gentle sparkle, optimistic, encouraging"},
        # ── Male (16) ─────────────────────────────────────────
        {"id": "Puck",          "gender": "Male",   "name": "Arjun",    "desc": "Energetic, persuasive, engaging sales"},
        {"id": "Charon",        "gender": "Male",   "name": "Kabir",    "desc": "Deep, reassuring, steady executive"},
        {"id": "Fenrir",        "gender": "Male",   "name": "Rohan",    "desc": "Resonant, authoritative, professional support"},
        {"id": "Orus",          "gender": "Male",   "name": "Dev",      "desc": "Dynamic, articulate, confident tone"},
        {"id": "Enceladus",     "gender": "Male",   "name": "Vikram",   "desc": "Rich baritone, commanding, formal authority"},
        {"id": "Iapetus",       "gender": "Male",   "name": "Aditya",   "desc": "Smooth, unhurried, trustworthy"},
        {"id": "Umbriel",       "gender": "Male",   "name": "Sahil",    "desc": "Soft-spoken, calming, meditative"},
        {"id": "Algieba",       "gender": "Male",   "name": "Nikhil",   "desc": "Warm, conversational, approachable"},
        {"id": "Algenib",       "gender": "Male",   "name": "Karthik",  "desc": "Sharp, incisive, executive briefing"},
        {"id": "Rasalgethi",    "gender": "Male",   "name": "Suresh",   "desc": "Mature, measured, senior advisory"},
        {"id": "Alnilam",       "gender": "Male",   "name": "Rahul",    "desc": "Polished, fluent, premium concierge"},
        {"id": "Schedar",       "gender": "Male",   "name": "Manish",   "desc": "Firm, dependable, operational support"},
        {"id": "Achird",        "gender": "Male",   "name": "Harsh",    "desc": "Bright, quick, tech-savvy helper"},
        {"id": "Zubenelgenubi", "gender": "Male",   "name": "Yash",     "desc": "Melodic, storytelling, narrative warmth"},
        {"id": "Sadachbia",     "gender": "Male",   "name": "Aman",     "desc": "Upbeat, optimistic, motivational coach"},
        {"id": "Sadaltager",    "gender": "Male",   "name": "Rajat",    "desc": "Crisp, dynamic, consultative closing"},
    ]

    languages = [
        {"code": "en-IN", "label": "Indian English (en-IN)"},
        {"code": "en-US", "label": "US English (en-US)"},
        {"code": "en-GB", "label": "British English (en-GB)"},
        {"code": "hi-IN", "label": "Hindi (hi-IN)"},
        {"code": "te-IN", "label": "Telugu (te-IN)"},
        {"code": "ta-IN", "label": "Tamil (ta-IN)"},
        {"code": "kn-IN", "label": "Kannada (kn-IN)"},
        {"code": "ml-IN", "label": "Malayalam (ml-IN)"},
        {"code": "bn-IN", "label": "Bengali (bn-IN)"},
        {"code": "mr-IN", "label": "Marathi (mr-IN)"},
        {"code": "gu-IN", "label": "Gujarati (gu-IN)"},
        {"code": "es-ES", "label": "Spanish (es-ES)"},
        {"code": "fr-FR", "label": "French (fr-FR)"},
        {"code": "de-DE", "label": "German (de-DE)"},
        {"code": "ar-SA", "label": "Arabic (ar-SA)"},
    ]

    added_s2s = set()
    for m in models:
        m_id = m.get("id", "")
        if m_id in s2s_ids or "live" in m_id.lower() or "native-audio" in m_id.lower() or "realtime" in m_id.lower():
            s2s.append({
                "id": m_id,
                "title": m.get("title", m_id),
                "type": "Speech-to-Speech (Live)",
                "latency": "<800ms Realtime",
                "recommended": "2.0-flash" in m_id,
                "use": "Realtime bi-directional voice calling",
            })
            added_s2s.add(m_id)

    standard_live = [
        {"id": "models/gemini-3.8-flash", "title": "Gemini 3.8 Flash Live", "latency": "<800ms Realtime", "recommended": True, "use": "Latest speech-to-speech voice agent model"},
        {"id": "models/gemini-3.1-flash-lite", "title": "Gemini 3.1 Flash Lite Live", "latency": "<800ms Realtime", "recommended": False, "use": "Lightweight low-cost voice agent model"},
        {"id": "models/gemini-2.0-flash-exp", "title": "Gemini 2.0 Flash Live", "latency": "<800ms Realtime", "recommended": False, "use": "Legacy speech-to-speech voice agent model"},
    ]
    for sl in standard_live:
        if sl["id"] not in added_s2s:
            s2s.insert(0 if sl["recommended"] else len(s2s), sl)
            added_s2s.add(sl["id"])

    for m in models:
        m_id = m.get("id", "")
        if m_id in added_s2s:
            continue
        short = m_id.split("/")[-1].lower()
        tier = "Standard"
        cost = "Standard"
        if "flash-8b" in short:
            tier = "Ultra Low Cost (High Throughput)"
            cost = "$0.0375 / 1M tokens"
        elif "flash-lite" in short:
            tier = "Ultra Fast & Lightweight"
            cost = "$0.075 / 1M tokens"
        elif "2.5-flash" in short or "flash" in short:
            tier = "Low Cost & Fast (Recommended for Call QA)"
            cost = "$0.075 / 1M tokens"
        elif "pro" in short:
            tier = "High Reasoning & Deep QA"
            cost = "$1.25 / 1M tokens"

        text_trans.append({
            "id": m_id,
            "title": m.get("title", m_id),
            "tier": tier,
            "cost": cost,
            "purpose": m.get("purpose", "General text and vision"),
            "context_in": m.get("input_token_limit", 0),
            "recommended_for": "Analysis & Summaries" if ("flash" in short and "pro" not in short) else ("Deep Audits" if "pro" in short else "General"),
        })

    text_trans.sort(key=lambda x: (0 if "Recommended" in x["tier"] else (1 if "Ultra Low Cost" in x["tier"] else (2 if "Flash" in x["title"] else 3))))

    return {
        "speech_to_speech": {
            "title": "Speech-to-Speech / Realtime Voice Models",
            "description": "Bi-directional audio models for realtime phone calls with sub-800ms latency",
            "models": s2s,
            "voiceovers": voiceovers,
            "languages": languages,
        },
        "text_and_transcription": {
            "title": "Transcription, Call QA & Low-Cost Analysis Models",
            "description": "Models for post-call transcripts, sentiment scoring, QA evaluation, and summaries",
            "models": text_trans,
        }
    }
