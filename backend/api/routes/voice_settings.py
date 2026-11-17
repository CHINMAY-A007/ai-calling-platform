"""Voice Settings endpoints for Gemini Live voices catalogue & audio sample management."""

from __future__ import annotations

import asyncio
import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse, Response
from loguru import logger

from config import FRONTEND_DIR
from core.storage import (
    get_live_voice,
    set_live_voice,
    get_voice_sample_text,
    set_voice_sample_text,
    invalidate_cached_greetings,
    get_active_voice_setting,
)

router = APIRouter(tags=["voice_settings"])

# Track background re-recording process
_REGEN_PROCESS: Optional[subprocess.Popen] = None


def _is_regenerating() -> bool:
    global _REGEN_PROCESS
    if _REGEN_PROCESS is not None:
        poll = _REGEN_PROCESS.poll()
        if poll is None:
            return True
        _REGEN_PROCESS = None
    return False


def _load_manifest() -> dict:
    manifest_path = FRONTEND_DIR / "static" / "audio" / "voices" / "manifest.json"
    if manifest_path.is_file():
        try:
            return json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning("Failed to parse manifest.json: {}", e)
    return {}


def _get_clips_dir() -> Path:
    return FRONTEND_DIR / "static" / "audio" / "voices"


@router.get("/api/settings/voices")
async def get_settings_voices(request: Request):
    """Return catalogue of all Gemini Live supported voices, sample text, and selection state."""
    role = (request.query_params.get("role") or "").strip()
    selected_voice = get_live_voice(role) or "Leda"
    sample_text = get_voice_sample_text()
    text_hash = hashlib.sha256(sample_text.strip().encode("utf-8")).hexdigest()

    manifest = _load_manifest()
    manifest_hash = manifest.get("text_hash", "")
    stale = bool(manifest_hash and manifest_hash != text_hash)
    regenerating = _is_regenerating()

    voices = manifest.get("voices", [])
    if not voices:
        # Fallback candidate catalogue if manifest not yet written
        from scripts.generate_voice_samples import CANDIDATE_CATALOGUE
        for c in CANDIDATE_CATALOGUE:
            cid = c["id"]
            clip_name = f"{cid}_{text_hash[:8]}.wav"
            clip_path = _get_clips_dir() / clip_name
            voices.append({
                "id": cid,
                "label": c.get("label", cid),
                "gender": c.get("gender", "female"),
                "supported": True,
                "clip": clip_name if clip_path.exists() else None,
                "duration_sec": 6.0,
                "method": "live",
                "error": None,
            })

    return {
        "selected": selected_voice,
        "text": sample_text,
        "text_hash": text_hash,
        "stale": stale,
        "regenerating": regenerating,
        "voices": voices,
        "supported_count": len([v for v in voices if v.get("supported")]),
        "language": manifest.get("language", "en-IN"),
    }


@router.post("/api/settings/voice")
async def post_settings_voice(request: Request):
    """Set the active voice used by every new call and invalidate cached greetings."""
    body = await request.json()
    voice = (body.get("voice") or "").strip()
    role = (body.get("role") or request.query_params.get("role") or "").strip()
    if not voice:
        raise HTTPException(400, "voice name is required")

    set_live_voice(voice, role)
    logger.info("Updated active Gemini Live voice to '{}' (role='{}')", voice, role)
    return {"status": "ok", "selected": voice}


@router.post("/api/settings/voice-sample-text")
async def post_settings_voice_sample_text(request: Request):
    """Update sample text, save hash, and trigger re-recording of all voices."""
    body = await request.json()
    text = (body.get("text") or "").strip()
    if not text:
        raise HTTPException(400, "text is required")

    text_hash = set_voice_sample_text(text)

    # Spawn background re-recording process
    global _REGEN_PROCESS
    script_path = FRONTEND_DIR.parent / "scripts" / "generate_voice_samples.py"
    if not script_path.exists():
        script_path = Path("/app/scripts/generate_voice_samples.py")

    if script_path.exists():
        try:
            _REGEN_PROCESS = subprocess.Popen(
                [sys.executable, str(script_path), "--force", "--text", text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info("Spawned voice sample generation with text hash {}", text_hash[:8])
        except Exception as e:
            logger.warning("Failed to spawn voice sample generator: {}", e)

    return {
        "status": "ok",
        "message": "Saved. Re-recording all voices.",
        "text_hash": text_hash,
    }


@router.post("/api/settings/voices/refresh")
async def post_settings_voices_refresh(request: Request):
    """Trigger background re-recording for all candidate voices."""
    sample_text = get_voice_sample_text()
    global _REGEN_PROCESS
    script_path = FRONTEND_DIR.parent / "scripts" / "generate_voice_samples.py"
    if not script_path.exists():
        script_path = Path("/app/scripts/generate_voice_samples.py")

    if script_path.exists():
        try:
            _REGEN_PROCESS = subprocess.Popen(
                [sys.executable, str(script_path), "--force", "--text", sample_text],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info("Spawned voice sample refresh")
        except Exception as e:
            logger.warning("Failed to spawn voice sample generator: {}", e)

    return {"status": "ok", "message": "Re-recording all voices."}


def _reject_bad_voice_id(voice_id: str) -> None:
    if not voice_id or "/" in voice_id or "\\" in voice_id or ".." in voice_id:
        raise HTTPException(status_code=403, detail="Invalid voice id")


@router.get("/api/settings/voice-samples/{voice_id}/play")
async def play_voice_sample(voice_id: str, request: Request):
    """Stream audio sample clip for a voice (supports audio/wav and audio/mpeg)."""
    _reject_bad_voice_id(voice_id)
    voice_clean = voice_id.strip()
    clips_dir = _get_clips_dir()

    # 1. Check manifest for exact clip filename
    manifest = _load_manifest()
    clip_filename = None
    for v in manifest.get("voices", []):
        if v.get("id", "").lower() == voice_clean.lower():
            clip_filename = v.get("clip")
            break

    target_file: Optional[Path] = None
    if clip_filename:
        cand = clips_dir / clip_filename
        if cand.is_file():
            target_file = cand

    # 2. Check glob pattern for hash-tagged wav
    if not target_file:
        cands = list(clips_dir.glob(f"{voice_clean}_*.wav")) + list(clips_dir.glob(f"{voice_clean.capitalize()}_*.wav"))
        if cands:
            target_file = cands[0]

    # 3. Check legacy .wav and .mp3
    if not target_file:
        for ext in (".wav", ".mp3"):
            cand = clips_dir / f"{voice_clean.lower()}{ext}"
            if cand.is_file():
                target_file = cand
                break

    if not target_file or not target_file.is_file():
        logger.warning("Voice sample clip not found for '{}' in {}", voice_clean, clips_dir)
        raise HTTPException(404, f"Voice sample not found for '{voice_clean}'")

    media_type = "audio/wav" if target_file.suffix.lower() == ".wav" else "audio/mpeg"
    return FileResponse(
        target_file,
        media_type=media_type,
        headers={
            "Cache-Control": "public, max-age=3600",
            "Accept-Ranges": "bytes",
        },
    )
