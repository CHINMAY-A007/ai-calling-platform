"""LLM and language settings, and the GraphRAG knowledge base."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request
from pydantic import BaseModel

from core.auth import get_current_user
from core.llm_service import JOB_LABELS, list_models, recommend, test_key
from core.settings_store import get_llm_settings, save_llm_settings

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
    from core.settings_store import decrypt  # noqa: F401

    settings = get_llm_settings()
    cipher = settings.get("_cipher") or ""
    # The stored key is never returned to the browser, so test it in place.
    from core.settings_store import _conn, _passphrase

    conn = _conn()
    row = conn.execute(
        "SELECT pgp_sym_decrypt(api_key_enc, %s) AS plain FROM public.llm_settings LIMIT 1",
        (_passphrase(),),
    ).fetchone()
    plain = (row["plain"] if isinstance(row, dict) else row[0]) if row else ""
    if not plain:
        raise HTTPException(status_code=400, detail="No API key is stored")
    result = await test_key(plain)
    if not result.get("ok"):
        raise HTTPException(status_code=400, detail=result.get("error") or "The key was rejected")
    return {
        "ok": True,
        "model_count": result.get("model_count", 0),
        "models": result.get("models", []),
        "recommendations": result.get("recommendations", {}),
        "jobs": JOB_LABELS,
    }


@router.get("/api/llm/models")
async def api_models(user: dict = Depends(get_current_user)):
    """The models the stored key can use, with purpose and recommendation."""
    from core.settings_store import _conn, _passphrase

    settings = get_llm_settings()
    conn = _conn()
    try:
        row = conn.execute(
            "SELECT pgp_sym_decrypt(api_key_enc, %s) AS plain FROM public.llm_settings LIMIT 1",
            (_passphrase(),),
        ).fetchone()
    except Exception:
        row = None
    plain = (row["plain"] if isinstance(row, dict) else row[0]) if row else ""
    if not plain:
        return {
            "models": settings.get("models", []),
            "recommendations": {},
            "jobs": JOB_LABELS,
            "key_set": False,
        }
    try:
        models = await list_models(plain)
    except ValueError as exc:
        return {
            "models": settings.get("models", []),
            "recommendations": {},
            "jobs": JOB_LABELS,
            "key_set": True,
            "error": str(exc),
        }
    save_llm_settings(models_cache=models)
    return {
        "models": models,
        "recommendations": recommend(models),
        "jobs": JOB_LABELS,
        "key_set": True,
    }


@router.get("/api/llm/settings")
async def api_llm_settings(user: dict = Depends(get_current_user)):
    return get_llm_settings()


@router.post("/api/llm/settings")
async def api_save_llm_settings(data: LLMSettingsBody, user: dict = Depends(get_current_user)):
    saved = save_llm_settings(
        api_key=data.api_key,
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
