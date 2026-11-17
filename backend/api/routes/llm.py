"""LLM and language settings, and the GraphRAG knowledge base."""

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from core.auth import get_current_user
from core.llm_service import JOB_LABELS, list_models, recommend, test_key, classify_models
from core.settings_store import get_llm_settings, save_llm_settings, decrypt

router = APIRouter(tags=["llm"])


class TestKeyBody(BaseModel):
    api_key: str = ""


class LLMSettingsBody(BaseModel):
    api_key: Optional[str] = None
    live_model: Optional[str] = None
    transcription_model: Optional[str] = None
    analysis_model: Optional[str] = None
    voice: Optional[str] = None
    language_mode: Optional[str] = None
    allowed_languages: Optional[str] = None


@router.post("/api/llm/test-key")
async def api_test_key(data: TestKeyBody, user: dict = Depends(get_current_user)):
    """Check a Gemini key and return the models it can use, with a purpose
    for each and a recommendation for every job."""
    key = (data.api_key or "").strip()
    if not key:
        # Test the key that is already stored.
        stored = get_llm_settings()
        if not stored.get("api_key_set"):
            raise HTTPException(status_code=400, detail="Paste a Gemini API key first")
        from core.settings_store import decrypt  # noqa: F401
        result = await _test_stored()
        return result
    result = await test_key(key)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error") or "The key was rejected")
    return {
        "ok": True,
        "model_count": result.get("model_count", 0),
        "models": result.get("models", []),
        "recommendations": result.get("recommendations", {}),
        "jobs": JOB_LABELS,
    }


async def _test_stored() -> dict:
    from config import settings
    plain = settings.gemini_api_key
    if not plain:
        # Fall back to decrypting llm_settings table
        from core.settings_store import _conn
        conn = _conn()
        try:
            row = conn.execute("SELECT api_key_enc FROM public.llm_settings LIMIT 1").fetchone()
            if row:
                plain = decrypt(row["api_key_enc"] if isinstance(row, dict) else row[0])
        except Exception:
            pass

    if not plain:
        raise HTTPException(status_code=400, detail="No API key is stored")
    result = await test_key(plain)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error") or "The key was rejected")
    models = result.get("models", [])
    return {
        "ok": True,
        "model_count": result.get("model_count", 0),
        "models": models,
        "classifications": classify_models(models),
        "recommendations": result.get("recommendations", {}),
        "jobs": JOB_LABELS,
    }


@router.get("/api/llm/models")
async def api_models(user: dict = Depends(get_current_user)):
    """The models the stored key can use, with purpose and recommendation."""
    from config import settings
    plain = settings.gemini_api_key
    if not plain:
        from core.settings_store import _conn
        conn = _conn()
        try:
            row = conn.execute("SELECT api_key_enc FROM public.llm_settings LIMIT 1").fetchone()
            if row:
                plain = decrypt(row["api_key_enc"] if isinstance(row, dict) else row[0])
        except Exception:
            pass

    llm_s = get_llm_settings()
    if not plain:
        models = llm_s.get("models", [])
        return {
            "models": models,
            "classifications": classify_models(models),
            "recommendations": {},
            "jobs": JOB_LABELS,
            "key_set": False,
        }
    try:
        models = await list_models(plain)
    except ValueError as exc:
        models = llm_s.get("models", [])
        return {
            "models": models,
            "classifications": classify_models(models),
            "recommendations": {},
            "jobs": JOB_LABELS,
            "key_set": True,
            "error": str(exc),
        }
    save_llm_settings(models_cache=models)
    return {
        "models": models,
        "classifications": classify_models(models),
        "recommendations": recommend(models),
        "jobs": JOB_LABELS,
        "key_set": True,
    }


@router.get("/api/llm/settings")
async def api_llm_settings(user: dict = Depends(get_current_user)):
    return get_llm_settings()


@router.post("/api/llm/settings")
async def api_save_llm_settings(data: LLMSettingsBody, user: dict = Depends(get_current_user)):
    key = (data.api_key or "").strip()
    if key and key != "REDACTED" and not key.startswith("•"):
        # Encrypt immediately and save to storage & app_settings
        from core.encryption import encrypt_secret
        from core.storage import set_app_setting
        enc = encrypt_secret(key)
        set_app_setting("gemini_api_key", enc)

    saved = save_llm_settings(
        api_key=key if (key and key != "REDACTED" and not key.startswith("•")) else None,
        live_model=data.live_model,
        transcription_model=data.transcription_model,
        analysis_model=data.analysis_model,
        voice=data.voice,
        language_mode=data.language_mode,
        allowed_languages=data.allowed_languages,
    )
    return {"status": "saved", "settings": saved}


# ── GraphRAG ───────────────────────────────────────────────────────────────
# The knowledge base endpoints live in console_api.py so that there is one
# route per path. The graph index is built and queried from there.
