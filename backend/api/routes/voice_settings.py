"""Voice Settings endpoints for Gemini Live voices catalogue & audio sample management."""

from __future__ import annotations

import hashlib
import json
import os
import subprocess
import sys
from pathlib import Path
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from loguru import logger

from config import FRONTEND_DIR, settings
from core.auth import AUTH_REQUIRED, _decode_jwt, get_current_user
from core.storage import (
    get_live_voice,
    get_voice_sample_text,
    set_live_voice,
    set_voice_sample_text,
)

router = APIRouter(tags=["voice_settings"])

# Single-job tracker for sample re-recording
_REGEN_PROCESS: Optional[subprocess.Popen] = None
_PID_FILE = Path("/tmp/voice_regen.pid")
_LOG_FILE = Path("/tmp/voice_regen.log")


def _find_generator_script() -> Optional[Path]:
    candidates = [
        FRONTEND_DIR.parent / "scripts" / "generate_voice_samples.py",
        Path(__file__).resolve().parent.parent.parent / "scripts" / "generate_voice_samples.py",
        Path("/app/scripts/generate_voice_samples.py"),
        Path("/app/backend/scripts/generate_voice_samples.py"),
    ]
    for p in candidates:
        if p.is_file():
            return p
    return None


def _is_pid_running_generator(pid: int) -> bool:
    """Confirm PID is alive and its cmdline is generate_voice_samples.py (anti-zombie/PID-reuse guard)."""
    if pid <= 0:
        return False
    cmdline_path = Path(f"/proc/{pid}/cmdline")
    if cmdline_path.is_file():
        try:
            cmd = cmdline_path.read_bytes().replace(b"\x00", b" ").decode("utf-8", errors="ignore")
            if "generate_voice_samples.py" not in cmd:
                return False
            stat_path = Path(f"/proc/{pid}/stat")
            if stat_path.is_file():
                stat_txt = stat_path.read_text(encoding="utf-8", errors="ignore")
                # Process state Z indicates a zombie child
                if ") Z " in stat_txt:
                    return False
            return True
        except Exception:
            return False
    return False


def _is_regenerating() -> bool:
    global _REGEN_PROCESS
    if _REGEN_PROCESS is not None:
        if _REGEN_PROCESS.poll() is None:
            return True
        _REGEN_PROCESS = None
        try:
            _PID_FILE.unlink(missing_ok=True)
        except Exception:
            pass
        return False

    if _PID_FILE.is_file():
        try:
            pid = int(_PID_FILE.read_text(encoding="utf-8").strip())
            if _is_pid_running_generator(pid):
                return True
        except Exception:
            pass
        try:
            _PID_FILE.unlink(missing_ok=True)
        except Exception:
            pass
    return False


def _spawn_regeneration_job(text: str) -> bool:
    """Spawn generate_voice_samples.py --force --text <text> if no job is currently running."""
    global _REGEN_PROCESS
    if _is_regenerating():
        return False

    script_path = _find_generator_script()
    if not script_path:
        raise HTTPException(500, "Voice sample generator script not found")

    try:
        _LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
        log_fh = open(_LOG_FILE, "ab")
        proc = subprocess.Popen(
            [sys.executable, str(script_path), "--force", "--text", text],
            stdout=log_fh,
            stderr=subprocess.STDOUT,
            cwd=str(FRONTEND_DIR.parent),
        )
        log_fh.close()
        _REGEN_PROCESS = proc
        try:
            _PID_FILE.write_text(str(proc.pid), encoding="utf-8")
        except Exception:
            pass
        return True
    except Exception as exc:
        logger.warning("Failed to spawn voice sample generator: {}", exc)
        raise HTTPException(500, f"Failed to start voice regeneration: {exc}")


def _get_clips_dir() -> Path:
    custom = (os.getenv("VOICE_CLIPS_DIR") or "").strip()
    if custom:
        p = Path(custom)
        if not p.is_absolute():
            p = FRONTEND_DIR.parent / p
        return p
    return FRONTEND_DIR / "static" / "audio" / "voices"


def _load_manifest() -> dict:
    manifest_path = _get_clips_dir() / "manifest.json"
    if manifest_path.is_file():
        try:
            return json.loads(manifest_path.read_text(encoding="utf-8"))
        except Exception as e:
            logger.warning("Failed to parse manifest.json: {}", e)
    return {}


def _require_query_or_header_auth(request: Request) -> dict:
    """Authenticate via Authorization Bearer header OR ?access_token= / ?token= (for <audio>)."""
    auth_header = (request.headers.get("Authorization") or "").strip()
    token = ""
    if auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()
    if not token:
        token = (
            request.query_params.get("access_token")
            or request.query_params.get("token")
            or ""
        ).strip()
    if token:
        payload = _decode_jwt(token)
        if payload:
            return payload
    if not AUTH_REQUIRED:
        return {"email": "open-access", "role": "sales_1"}
    raise HTTPException(status_code=401, detail="Not authenticated")


@router.get("/api/settings/voices")
async def get_settings_voices(request: Request, _user: dict = Depends(get_current_user)):
    """Return catalogue of all Gemini Live supported voices, sample text, and selection state."""
    role = (request.query_params.get("role") or "").strip()
    campaign_id = (request.query_params.get("campaign_id") or "").strip()
    selected_voice = get_live_voice(role, campaign_id=campaign_id) or "Leda"
    sample_text = get_voice_sample_text()
    text_hash = hashlib.sha256(sample_text.strip().encode("utf-8")).hexdigest()

    manifest = _load_manifest()
    manifest_hash = manifest.get("text_hash", "")
    stale = bool(not manifest_hash or manifest_hash != text_hash)
    regenerating = _is_regenerating()

    all_voices = manifest.get("voices", [])
    supported_voices = [v for v in all_voices if v.get("supported")]

    female_count = len([v for v in supported_voices if (v.get("gender") or "").lower() == "female"])
    male_count = len([v for v in supported_voices if (v.get("gender") or "").lower() == "male"])

    return {
        "model": manifest.get("model") or getattr(settings, "gemini_live_model", "models/gemini-3.1-flash-live-preview"),
        "language": manifest.get("language") or "en-IN",
        "text": sample_text,
        "hash": text_hash,
        "text_hash": text_hash,
        "manifest_hash": manifest_hash,
        "stale": stale,
        "selected": selected_voice,
        "supported_count": len(supported_voices),
        "counts": {
            "all": len(supported_voices),
            "female": female_count,
            "male": male_count,
        },
        "regenerating": regenerating,
        "voices": supported_voices,
    }


@router.post("/api/settings/voice")
async def post_settings_voice(request: Request, _user: dict = Depends(get_current_user)):
    """Validate voice against supported manifest and persist selection."""
    body = await request.json()
    voice_raw = (body.get("voice") or "").strip()
    role = (body.get("role") or request.query_params.get("role") or "").strip()
    campaign_id = (body.get("campaign_id") or request.query_params.get("campaign_id") or "").strip()
    if not voice_raw:
        raise HTTPException(400, "voice name is required")

    manifest = _load_manifest()
    supported_voices = [v for v in manifest.get("voices", []) if v.get("supported")]
    matched_id = None
    if supported_voices:
        for v in supported_voices:
            if str(v.get("id", "")).strip().lower() == voice_raw.lower():
                matched_id = str(v["id"]).strip()
                break
        if not matched_id:
            raise HTTPException(400, f"Voice '{voice_raw}' is not supported by the active model")
    else:
        matched_id = voice_raw

    set_live_voice(matched_id, role=role, campaign_id=campaign_id)
    logger.info("Updated active Gemini Live voice to '{}' (role='{}', campaign='{}')", matched_id, role, campaign_id)
    return {"status": "ok", "selected": matched_id}


@router.post("/api/settings/voice-sample-text")
async def post_settings_voice_sample_text(request: Request, _user: dict = Depends(get_current_user)):
    """Save 1..600 char sample text + sha256 and queue background re-record."""
    body = await request.json()
    text = (body.get("text") or "").strip()
    if not text or len(text) > 600:
        raise HTTPException(400, "Sample text must be between 1 and 600 characters")

    current_text = get_voice_sample_text()
    current_hash = hashlib.sha256(current_text.strip().encode("utf-8")).hexdigest()
    new_hash = hashlib.sha256(text.encode("utf-8")).hexdigest()
    manifest = _load_manifest()
    manifest_matches = (manifest.get("text_hash") == new_hash) and bool(
        [v for v in manifest.get("voices", []) if v.get("supported")]
    )

    if new_hash == current_hash and manifest_matches:
        return {
            "status": "ok",
            "queued": False,
            "already_current": True,
            "text_hash": new_hash,
            "message": "Sample line unchanged; existing recordings are up to date.",
        }

    text_hash = set_voice_sample_text(text)
    queued = _spawn_regeneration_job(text)
    return {
        "status": "ok",
        "queued": queued,
        "text_hash": text_hash,
        "message": "Saved. Re-recording all voices." if queued else "A recording job is already running.",
    }


@router.post("/api/settings/voices/refresh")
async def post_settings_voices_refresh(_user: dict = Depends(get_current_user)):
    """Re-probe catalogue and re-record all supported voices using saved DB text."""
    sample_text = get_voice_sample_text()
    queued = _spawn_regeneration_job(sample_text)
    return {
        "status": "ok",
        "queued": queued,
        "message": "Re-recording all voices." if queued else "A recording job is already running.",
    }


def _reject_bad_voice_id(voice_id: str) -> None:
    if not voice_id or "/" in voice_id or "\\" in voice_id or ".." in voice_id:
        raise HTTPException(status_code=403, detail="Invalid voice id")


@router.get("/api/settings/voice-samples/{voice_id}/play")
async def play_voice_sample(voice_id: str, request: Request):
    """Stream WAV sample for current text hash (authenticated via Bearer header or ?access_token=)."""
    _require_query_or_header_auth(request)
    _reject_bad_voice_id(voice_id)
    voice_clean = voice_id.strip()
    clips_dir = _get_clips_dir()

    sample_text = get_voice_sample_text()
    text_hash = hashlib.sha256(sample_text.strip().encode("utf-8")).hexdigest()
    hash8 = text_hash[:8]

    manifest = _load_manifest()
    target_file: Optional[Path] = None

    # 1. Exact current hash match
    for v in manifest.get("voices", []):
        if str(v.get("id", "")).strip().lower() == voice_clean.lower() and v.get("supported"):
            canon = clips_dir / f"{v['id']}_{hash8}.wav"
            if canon.is_file():
                target_file = canon
                break
            clip_name = (v.get("clip") or "").strip()
            if clip_name and "/" not in clip_name and "\\" not in clip_name and ".." not in clip_name:
                cand = clips_dir / clip_name
                if cand.is_file():
                    target_file = cand
                    break

    # 2. Direct hash filename lookup if manifest hasn't refreshed yet
    if not target_file:
        for cand_name in (f"{voice_clean}_{hash8}.wav", f"{voice_clean.capitalize()}_{hash8}.wav"):
            cand = clips_dir / cand_name
            if cand.is_file():
                target_file = cand
                break

    if not target_file or not target_file.is_file():
        raise HTTPException(404, f"Voice sample not available for '{voice_clean}'")

    return FileResponse(
        target_file,
        media_type="audio/wav",
        headers={
            "Cache-Control": "private, max-age=300",
            "Accept-Ranges": "bytes",
        },
    )
