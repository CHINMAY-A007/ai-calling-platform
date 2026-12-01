"""HTTP client for Gemini greeting pre-cache — prefer Live capture so opener matches the call."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Optional, Tuple

from loguru import logger

from config import settings
from core.state import _CAMPAIGN_DATA


def _greetings_base_dir() -> Path:
    return Path(__file__).resolve().parent.parent / "data" / "greetings"


# Live bridge assumes 16 kHz for ``greeting_{role}.pcm`` unless a sidecar meta gives ``sr``.
STORED_GREETING_DEFAULT_SR = 16000


def _text_hash(text: str) -> str:
    return hashlib.md5((text or "").strip().encode()).hexdigest()[:16]


def greeting_pcm_paths(role: str, variant: str = "", campaign_id: str = "") -> tuple[Path, Path]:
    """PCM + meta paths; ``campaign_id`` scopes greetings per campaign."""
    cid = (campaign_id or "").strip()
    v = (variant or "").strip().lower()
    suffix = f"_{v}" if v else ""
    base = _greetings_base_dir()
    if cid:
        safe_cid = "".join(ch for ch in cid if ch.isalnum() or ch in ("_", "-"))
        stem = f"greeting_{safe_cid}{suffix}"
    else:
        r = (role or "sales_1").strip().lower()
        stem = f"greeting_{r}{suffix}"
    return base / f"{stem}.pcm", base / f"{stem}.pcm.meta"


def _greeting_meta_matches(meta: dict, text: str, voice: str = "") -> bool:
    """Require stored text_hash AND stored voice to match the current greeting text and voice."""
    want = _text_hash(text)
    if want:
        stored = str(meta.get("text_hash") or "").strip()
        if not stored or stored != want:
            return False
    if voice:
        stored_voice = str(meta.get("voice") or "").strip().lower()
        want_voice = voice.strip().lower()
        if not stored_voice or stored_voice != want_voice:
            return False
    return True


def clear_all_greeting_caches() -> None:
    """Delete all cached greeting files across all roles/campaigns so voice switch takes effect immediately."""
    try:
        base = _greetings_base_dir()
        if base.exists():
            for p in base.glob("greeting_*"):
                if p.is_file():
                    try:
                        p.unlink(missing_ok=True)
                    except Exception:
                        pass
        from core.state import _CAMPAIGN_DATA, _OPENING_PCM_CACHE
        _OPENING_PCM_CACHE.clear()
        for _cid, data in list(_CAMPAIGN_DATA.items()):
            if isinstance(data, dict):
                data.pop("opening_pcm", None)
                data.pop("opening_voice", None)
        logger.info("Cleared all greeting PCM and meta caches")
    except Exception as e:
        logger.warning("clear_all_greeting_caches failed: {}", e)


def load_recorded_greeting_pcm(
    role: str,
    variant: str = "",
    *,
    greeting_text: str = "",
    voice: str = "",
    campaign_id: str = "",
) -> Optional[Tuple[bytes, int]]:
    """Read ``greeting_{role|campaign_id}[_variant].pcm`` if present and text+voice still match."""
    path, meta_path = greeting_pcm_paths(role, variant, campaign_id=campaign_id)
    if not path.is_file() or path.stat().st_size == 0:
        return None
    if not voice:
        try:
            from core.storage import get_live_voice
            voice = get_live_voice(role, campaign_id=campaign_id)
        except Exception:
            voice = ""
    meta: dict = {}
    if meta_path.is_file():
        try:
            meta = json.loads(meta_path.read_text(encoding="utf-8"))
        except Exception as exc:
            logger.warning("Invalid greeting meta {}: {}", meta_path, exc)
    matches = _greeting_meta_matches(meta, greeting_text, voice=voice)
    if not matches and role and not campaign_id:
        try:
            from core.state import resolved_greeting_text
            template_text = resolved_greeting_text(role)
            if template_text:
                matches = _greeting_meta_matches(meta, template_text, voice=voice)
        except Exception as err:
            logger.warning("Failed to check template text hash in load_recorded_greeting_pcm: {}", err)
    if (greeting_text.strip() or voice.strip()) and not matches:
        logger.info(
            "Greeting text or voice changed for role={} campaign={} (stored voice={}), ignoring stale cached PCM.",
            role,
            campaign_id,
            meta.get("voice"),
        )
        return None
    sr = int(meta.get("sr", STORED_GREETING_DEFAULT_SR))
    try:
        pcm = path.read_bytes()
        if not pcm:
            return None
        # Reject a recording that is far too short for the greeting text — a
        # strong signal that the capture captured the wrong utterance (e.g. a
        # stray "I'm busy / thank you" line) rather than the greeting.
        _words = len((greeting_text or "").split())
        if _words:
            _min_sec = max(1.0, _words * 0.30)
            _dur = len(pcm) / 2 / max(int(sr or 16000), 1)
            if _dur < _min_sec:
                logger.warning(
                    "Cached greeting for role={} is too short ({:.1f}s for {} words, "
                    "expected >= {:.1f}s) — treating as stale and ignoring it.",
                    role, _dur, _words, _min_sec,
                )
                return None
        label = f"{role}" + (f" ({variant})" if variant else "")
        logger.info(
            "Loaded recorded greeting for role={} ({} bytes, sr={}, source={})",
            label,
            len(pcm),
            sr,
            meta.get("source", "unknown"),
        )
        return pcm, sr
    except Exception as exc:
        logger.warning("Failed to read greeting PCM for role={}: {}", role, exc)
        return None


def _get_greeting_cache_path(role: str, campaign_id: str = "") -> Path:
    base_dir = _greetings_base_dir()
    base_dir.mkdir(parents=True, exist_ok=True)
    key = (campaign_id or role or "sales_1").strip().lower()
    safe_key = "".join(ch for ch in key if ch.isalnum() or ch in ("_", "-"))
    return base_dir / f"greeting_{safe_key}_latest.pcm"


def _get_greeting_cache_metadata_path(role: str, campaign_id: str = "") -> Path:
    key = (campaign_id or role or "sales_1").strip().lower()
    safe_key = "".join(ch for ch in key if ch.isalnum() or ch in ("_", "-"))
    return _greetings_base_dir() / f"greeting_{safe_key}_latest.meta"


def _write_greeting_cache_files(
    role: str,
    text: str,
    pcm: bytes,
    sr: int,
    *,
    source: str,
    voice: str,
    campaign_id: str = "",
) -> None:
    """Persist to both ``greeting_{role|campaign_id}.pcm`` (calls use this) and ``_latest`` cache."""
    h = _text_hash(text)
    meta = {
        "text_hash": h,
        "voice": voice,
        "sr": int(sr),
        "source": source,
        "model": settings.gemini_live_model,
        "campaign_id": campaign_id,
    }
    pcm_path, meta_path = greeting_pcm_paths(role, campaign_id=campaign_id)
    latest_pcm = _get_greeting_cache_path(role, campaign_id=campaign_id)
    latest_meta = _get_greeting_cache_metadata_path(role, campaign_id=campaign_id)
    pcm_path.parent.mkdir(parents=True, exist_ok=True)
    pcm_path.write_bytes(pcm)
    meta_path.write_text(json.dumps(meta, indent=0), encoding="utf-8")
    latest_pcm.write_bytes(pcm)
    latest_meta.write_text(json.dumps(meta, indent=0), encoding="utf-8")
    logger.info(
        "Wrote greeting cache for role={} campaign={} source={} voice={} ({} bytes)",
        role,
        campaign_id,
        source,
        voice,
        len(pcm),
    )


async def _generate_and_cache_greeting(
    role: str, text: str, voice: str, *, campaign_id: str = ""
) -> Optional[Tuple[bytes, int]]:
    """Cache opening audio using Gemini Live capture (same voice as the call)."""
    text = (text or "").strip()
    if not text:
        return None

    try:
        from services.live_greeting_capture import _role_voice, capture_live_greeting_pcm

        live_voice = (voice or "").strip() or _role_voice(role, campaign_id=campaign_id) or "Leda"

        logger.info("Capturing greeting via Gemini Live for role={} campaign={} voice={}", role, campaign_id, live_voice)
        pcm, sr = await capture_live_greeting_pcm(role, text, voice_override=live_voice)
        if sr != 16000:
            from services.vobiz_bridge.audio import pcm_resample
            logger.info("Resampling captured greeting from {} Hz to 16000 Hz", sr)
            pcm, _ = pcm_resample(pcm, sr, 16000)
            sr = 16000
        _write_greeting_cache_files(
            role, text, pcm, sr, source="gemini_live_capture", voice=live_voice, campaign_id=campaign_id
        )
        return pcm, sr
    except Exception as e:
        logger.error("Failed to generate/cache greeting for {} (campaign={}): {}", role, campaign_id, e)
        return None


def _load_cached_greeting(
    role: str, text: str, voice: str = "", *, campaign_id: str = ""
) -> Optional[Tuple[bytes, int]]:
    """Prefer on-disk ``greeting_{role|campaign_id}.pcm``, then ``_latest`` cache."""
    on_disk = load_recorded_greeting_pcm(role, greeting_text=text, voice=voice, campaign_id=campaign_id)
    if on_disk:
        return on_disk

    try:
        cache_path = _get_greeting_cache_path(role, campaign_id=campaign_id)
        meta_path = _get_greeting_cache_metadata_path(role, campaign_id=campaign_id)
        if not cache_path.exists() or not meta_path.exists():
            return None
        with open(meta_path, encoding="utf-8") as f:
            meta = json.load(f)
        if not _greeting_meta_matches(meta, text, voice=voice):
            logger.info("Greeting text or voice changed for role={} campaign={}, will regenerate", role, campaign_id)
            return None
        with open(cache_path, "rb") as f:
            pcm = f.read()
        sr = int(meta.get("sr", 24000))
        return pcm, sr
    except Exception as e:
        logger.warning("Failed to load cached greeting for {}: {}", role, e)
        return None


async def prewarm_opening(
    call_id: str, text: str, voice: str, *, allow_generate: bool = True, campaign_id: str = ""
) -> None:
    """Attach a pre-recorded greeting PCM to this leg when one is available."""
    try:
        role = "sales_1"
        if call_id in _CAMPAIGN_DATA:
            role = _CAMPAIGN_DATA[call_id].get("_role", "sales_1")
            if not campaign_id:
                campaign_id = str(_CAMPAIGN_DATA[call_id].get("_campaign_id") or "")

        cached = _load_cached_greeting(role, text, voice=voice, campaign_id=campaign_id)
        if cached:
            pcm, sr = cached
            if call_id in _CAMPAIGN_DATA:
                _CAMPAIGN_DATA[call_id]["opening_pcm"] = (pcm, sr)
                _CAMPAIGN_DATA[call_id]["opening_voice"] = voice
                logger.info("Pre-warmed opening for {} from cache: {} bytes", call_id, len(pcm))
            return

        if not allow_generate:
            logger.info(
                "No pre-recorded greeting for {} — Gemini Live will speak the opener",
                call_id,
            )
            return

        result = await _generate_and_cache_greeting(role, text, voice, campaign_id=campaign_id)
        if result and call_id in _CAMPAIGN_DATA:
            pcm, sr = result
            _CAMPAIGN_DATA[call_id]["opening_pcm"] = (pcm, sr)
            _CAMPAIGN_DATA[call_id]["opening_voice"] = voice
            logger.info("Pre-warmed opening for {} (newly cached): {} bytes", call_id, len(pcm))
    except Exception as e:
        logger.warning("Pre-warm failed for {}: {}", call_id, e)
