#!/usr/bin/env python3
"""Generate, acoustically profile, and verify Gemini Live voice sample clips.

Supports CLI:
  --probe                 detect candidate voice support only
  --force                 re-record all supported voices
  --only Zephyr,Kore      subset (diagnostics)
  --text "..."            explicit sample line (otherwise reads DB -> env -> default)
  --verify                verify manifest + WAV files + durations (2..13s)
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import os
import re
import sys
import wave
from datetime import datetime, timezone
from pathlib import Path

# Add project root & backend to sys.path cleanly
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if not (REPO_ROOT / "frontend" / "static").is_dir() and (SCRIPT_DIR.parent.parent / "frontend" / "static").is_dir():
    REPO_ROOT = SCRIPT_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

DEFAULT_SAMPLE_TEXT = "Hi, I am a voice assistant. This is my voice."

CANDIDATE_CATALOGUE = [
    # Female (14)
    {"id": "Zephyr", "label": "Zephyr", "gender": "female"},
    {"id": "Kore", "label": "Kore", "gender": "female"},
    {"id": "Leda", "label": "Leda", "gender": "female"},
    {"id": "Aoede", "label": "Aoede", "gender": "female"},
    {"id": "Callirrhoe", "label": "Callirrhoe", "gender": "female"},
    {"id": "Autonoe", "label": "Autonoe", "gender": "female"},
    {"id": "Despina", "label": "Despina", "gender": "female"},
    {"id": "Erinome", "label": "Erinome", "gender": "female"},
    {"id": "Laomedeia", "label": "Laomedeia", "gender": "female"},
    {"id": "Achernar", "label": "Achernar", "gender": "female"},
    {"id": "Gacrux", "label": "Gacrux", "gender": "female"},
    {"id": "Pulcherrima", "label": "Pulcherrima", "gender": "female"},
    {"id": "Vindemiatrix", "label": "Vindemiatrix", "gender": "female"},
    {"id": "Sulafat", "label": "Sulafat", "gender": "female"},
    # Male (16)
    {"id": "Puck", "label": "Puck", "gender": "male"},
    {"id": "Charon", "label": "Charon", "gender": "male"},
    {"id": "Fenrir", "label": "Fenrir", "gender": "male"},
    {"id": "Orus", "label": "Orus", "gender": "male"},
    {"id": "Enceladus", "label": "Enceladus", "gender": "male"},
    {"id": "Iapetus", "label": "Iapetus", "gender": "male"},
    {"id": "Umbriel", "label": "Umbriel", "gender": "male"},
    {"id": "Algieba", "label": "Algieba", "gender": "male"},
    {"id": "Algenib", "label": "Algenib", "gender": "male"},
    {"id": "Rasalgethi", "label": "Rasalgethi", "gender": "male"},
    {"id": "Alnilam", "label": "Alnilam", "gender": "male"},
    {"id": "Schedar", "label": "Schedar", "gender": "male"},
    {"id": "Achird", "label": "Achird", "gender": "male"},
    {"id": "Zubenelgenubi", "label": "Zubenelgenubi", "gender": "male"},
    {"id": "Sadachbia", "label": "Sadachbia", "gender": "male"},
    {"id": "Sadaltager", "label": "Sadaltager", "gender": "male"},
]


def _ensure_config_and_db() -> None:
    """Load backend settings (.env) and initialize DB connection if available."""
    try:
        from config import settings  # noqa: F401
        from core.storage import init_db

        data_dir = str(getattr(settings, "data_dir", "") or (REPO_ROOT / "backend" / "data"))
        init_db(data_dir)
    except Exception:
        pass


def resolve_sample_text(arg_text: str | None = None) -> str:
    """Resolution order: CLI arg -> DB app_settings -> env VOICE_SAMPLE_TEXT -> default."""
    if arg_text and arg_text.strip():
        return arg_text.strip()
    try:
        from core.storage import get_voice_sample_text

        db_text = get_voice_sample_text()
        if db_text and db_text.strip():
            return db_text.strip()
    except Exception:
        pass
    env_text = os.getenv("VOICE_SAMPLE_TEXT")
    if env_text and env_text.strip():
        return env_text.strip()
    return DEFAULT_SAMPLE_TEXT


def resolve_live_model() -> str:
    """Use the exact Gemini Live model used by calls."""
    try:
        from config import settings

        m = (getattr(settings, "gemini_live_model", "") or "").strip()
        if m:
            return m
    except Exception:
        pass
    env_m = (os.getenv("GEMINI_LIVE_MODEL") or "").strip()
    return env_m or "models/gemini-3.1-flash-live-preview"


def resolve_api_key() -> str:
    try:
        from config import settings

        k = (getattr(settings, "gemini_api_key", "") or "").strip()
        if k:
            return k
    except Exception:
        pass
    return (os.getenv("GEMINI_API_KEY") or "").strip()


def get_clips_dir() -> Path:
    custom = os.getenv("VOICE_CLIPS_DIR")
    if custom:
        p = Path(custom)
        if not p.is_absolute():
            p = REPO_ROOT / p
        return p
    return REPO_ROOT / "frontend" / "static" / "audio" / "voices"


def analyze_wav_acoustics(file_path: Path) -> dict:
    """Measure median F0 (40ms autocorr, 60-400 Hz), RMS loudness, ZCR, and duration."""
    try:
        import numpy as np

        with wave.open(str(file_path), "rb") as w:
            sr = w.getframerate()
            frames = w.readframes(w.getnframes())
        samples = np.frombuffer(frames, dtype=np.int16).astype(np.float32)
        if len(samples) == 0:
            return {}
        duration = round(len(samples) / float(sr), 2)
        rms = float(np.sqrt(np.mean(samples ** 2)))
        # Zero crossing rate on voiced frames
        frame_len = max(160, int(sr * 0.04))
        hop = max(80, frame_len // 2)
        min_lag = max(1, int(sr / 400.0))
        max_lag = min(frame_len - 1, int(sr / 60.0))

        f0_vals: list[float] = []
        zcr_vals: list[float] = []
        noise_floor = max(150.0, rms * 0.35)

        for start in range(0, len(samples) - frame_len, hop):
            win = samples[start : start + frame_len]
            win_rms = float(np.sqrt(np.mean(win ** 2)))
            if win_rms < noise_floor:
                continue
            zcr = float(np.mean(np.abs(np.diff(np.signbit(win)))))
            zcr_vals.append(zcr)

            centered = win - np.mean(win)
            norm = float(np.dot(centered, centered))
            if norm <= 1e-6:
                continue
            ac = np.correlate(centered, centered, mode="full")[frame_len - 1 :] / norm
            if max_lag > min_lag:
                segment = ac[min_lag : max_lag + 1]
                best_idx = int(np.argmax(segment))
                peak = float(segment[best_idx])
                if peak >= 0.35:
                    f0_vals.append(float(sr) / float(min_lag + best_idx))

        median_f0 = round(float(np.median(f0_vals)), 1) if f0_vals else 0.0
        mean_zcr = round(float(np.mean(zcr_vals)), 4) if zcr_vals else 0.0
        return {
            "duration_sec": duration,
            "median_f0_hz": median_f0,
            "rms": round(rms, 1),
            "zcr": mean_zcr,
        }
    except Exception:
        return {}


async def _ws_attempt(
    api_key: str,
    model: str,
    voice_id: str,
    text: str,
    file_path: Path,
    *,
    include_language_code: bool,
    probe_only: bool = False,
) -> tuple[bool, float, str | None]:
    """Connect to Gemini Live WebSocket for one voice and capture 16-bit mono WAV."""
    try:
        import websockets
    except ImportError:
        return False, 0.0, "websockets package not installed"

    ws_url = (
        "wss://generativelanguage.googleapis.com/ws/"
        "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
        f"?key={api_key}"
    )
    speech_cfg: dict = {
        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_id}},
    }
    if include_language_code:
        speech_cfg["languageCode"] = "en-IN"

    setup = {
        "setup": {
            "model": model,
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": speech_cfg,
            },
            "systemInstruction": {
                "parts": [
                    {
                        "text": (
                            "Speak exactly the given text in a natural Indian English accent. "
                            "Output only the spoken text."
                        )
                    }
                ]
            },
        }
    }

    audio_chunks: list[bytes] = []
    sample_rate = 24000

    try:
        async with websockets.connect(ws_url, open_timeout=15, close_timeout=10, max_size=2**23) as ws:
            await ws.send(json.dumps(setup))
            init_resp = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
            if "setupComplete" not in init_resp:
                return False, 0.0, f"Setup rejected: {json.dumps(init_resp)[:220]}"

            if probe_only:
                # Confirm the voice is accepted even with a tiny turn or setup ack
                prompt_turn = {
                    "clientContent": {
                        "turns": [{"role": "user", "parts": [{"text": "Say exactly: Hi."}]}],
                        "turnComplete": True,
                    }
                }
            else:
                prompt_turn = {
                    "clientContent": {
                        "turns": [{"role": "user", "parts": [{"text": f"Say exactly: {text}"}]}],
                        "turnComplete": True,
                    }
                }
            await ws.send(json.dumps(prompt_turn))

            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=25)
                msg = json.loads(raw)
                server = msg.get("serverContent") or {}
                turn = server.get("modelTurn") or {}
                for part in turn.get("parts", []):
                    audio = part.get("inlineData") or part.get("audio") or {}
                    data = audio.get("data")
                    if data:
                        audio_chunks.append(base64.b64decode(data))
                        mime = audio.get("mimeType", "")
                        if "rate=" in mime:
                            try:
                                sample_rate = int(re.search(r"rate=(\d+)", mime).group(1))
                            except Exception:
                                pass
                if server.get("turnComplete"):
                    break

        if not audio_chunks:
            return False, 0.0, "No audio data received from Gemini Live"

        all_pcm = b"".join(audio_chunks)
        dur = round((len(all_pcm) // 2) / float(sample_rate), 2)
        if not probe_only:
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(file_path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(sample_rate)
                wav.writeframes(all_pcm)
        return True, dur, None
    except Exception as e:
        return False, 0.0, str(e)[:220]


async def _try_rest_tts(
    api_key: str,
    model: str,
    voice_id: str,
    text: str,
    file_path: Path,
) -> tuple[bool, float, str | None]:
    """Fallback: Gemini TTS REST API with same prebuiltVoiceConfig."""
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return False, 0.0, "google-genai SDK not installed"

    client = genai.Client(api_key=api_key)
    tts_models = [model]
    if "flash" not in model.lower():
        tts_models.append("gemini-2.5-flash-preview-tts")
    else:
        tts_models.append("gemini-2.5-flash-preview-tts")

    last_err = ""
    for m in tts_models:
        model_id = m.replace("models/", "") if m.startswith("models/") else m
        try:
            response = await asyncio.to_thread(
                client.models.generate_content,
                model=model_id,
                contents=f"Speak in a natural Indian English accent: {text}",
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name=voice_id)
                        )
                    ),
                ),
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    raw_audio = part.inline_data.data
                    mime = part.inline_data.mime_type or ""
                    if isinstance(raw_audio, str):
                        raw_audio = base64.b64decode(raw_audio)
                    sample_rate = 24000
                    if "rate=" in mime:
                        try:
                            sample_rate = int(re.search(r"rate=(\d+)", mime).group(1))
                        except Exception:
                            pass
                    dur = round((len(raw_audio) // 2) / float(sample_rate), 2)
                    file_path.parent.mkdir(parents=True, exist_ok=True)
                    with wave.open(str(file_path), "wb") as wav:
                        wav.setnchannels(1)
                        wav.setsampwidth(2)
                        wav.setframerate(sample_rate)
                        wav.writeframes(raw_audio)
                    return True, dur, None
            last_err = f"REST {model_id}: no audio returned"
        except Exception as exc:
            last_err = f"REST {model_id}: {str(exc)[:180]}"
    return False, 0.0, last_err or "REST fallback failed"


async def record_single_voice(
    sem: asyncio.Semaphore,
    api_key: str,
    model: str,
    candidate: dict,
    text: str,
    hash8: str,
    output_dir: Path,
    *,
    probe_only: bool,
    force: bool,
) -> dict:
    """Record or verify one voice entry cleanly."""
    v_id = candidate["id"]
    clip_name = f"{v_id}_{hash8}.wav"
    clip_path = output_dir / clip_name

    # Cached clip reuse when not forced and not probe_only
    if not probe_only and not force and clip_path.is_file() and clip_path.stat().st_size > 44:
        try:
            with wave.open(str(clip_path), "rb") as w:
                dur = round(w.getnframes() / float(w.getframerate()), 2)
            if 2.0 <= dur <= 13.0:
                acoustics = analyze_wav_acoustics(clip_path)
                return {
                    "id": v_id,
                    "label": candidate["label"],
                    "gender": candidate["gender"],
                    "supported": True,
                    "clip": clip_name,
                    "duration_sec": dur,
                    "method": "cached",
                    "metrics": acoustics,
                    "error": None,
                }
        except Exception:
            pass

    if not api_key:
        return {
            "id": v_id,
            "label": candidate["label"],
            "gender": candidate["gender"],
            "supported": False,
            "clip": None,
            "duration_sec": 0.0,
            "method": "failed",
            "error": "GEMINI_API_KEY not configured",
        }

    async with sem:
        ok = False
        dur = 0.0
        err = None
        method = "live"
        for attempt in range(3):
            ok, dur, err = await _ws_attempt(
                api_key, model, v_id, text, clip_path, include_language_code=True, probe_only=probe_only
            )
            # If model rejected explicit languageCode inside speechConfig, retry once without it
            if not ok and err and ("language" in err.lower() or "setup rejected" in err.lower() or "1007" in err):
                ok, dur, err2 = await _ws_attempt(
                    api_key, model, v_id, text, clip_path, include_language_code=False, probe_only=probe_only
                )
                if not ok and err2:
                    err = err2
            if ok:
                break
            if err and ("1011" in err or "quota" in err.lower() or "429" in err or "unavailable" in err.lower()):
                await asyncio.sleep(2.0 * (attempt + 1))
                continue
            break

        # Fallback to Gemini TTS REST if WS unavailable
        if not ok and not probe_only:
            ok_rest, dur_rest, err_rest = await _try_rest_tts(api_key, model, v_id, text, clip_path)
            if ok_rest:
                ok = True
                dur = dur_rest
                method = "tts-rest"
                err = None
            elif err_rest:
                err = f"{err} | {err_rest}"
        await asyncio.sleep(0.25)

    if not ok:
        if clip_path.exists() and not probe_only:
            try:
                clip_path.unlink(missing_ok=True)
            except Exception:
                pass
        print(f"  [UNSUPPORTED] {v_id}: {err}")
        return {
            "id": v_id,
            "label": candidate["label"],
            "gender": candidate["gender"],
            "supported": False,
            "clip": None,
            "duration_sec": 0.0,
            "method": "failed",
            "error": err,
        }

    acoustics = analyze_wav_acoustics(clip_path) if (not probe_only and clip_path.is_file()) else {}
    print(f"  [OK:{method}] {v_id} ({candidate['gender']}): {dur}s f0={acoustics.get('median_f0_hz', 0)}Hz")
    return {
        "id": v_id,
        "label": candidate["label"],
        "gender": candidate["gender"],
        "supported": True,
        "clip": None if probe_only else clip_name,
        "duration_sec": dur,
        "method": "probe" if probe_only else method,
        "metrics": acoustics,
        "error": None,
    }


async def process_voices_async(
    sample_text: str,
    output_dir: Path,
    *,
    probe_only: bool = False,
    force: bool = False,
    only_subset: list[str] | None = None,
) -> dict:
    """Probe/record all candidate voices via Gemini Live and write manifest atomically."""
    api_key = resolve_api_key()
    model = resolve_live_model()
    text_hash = hashlib.sha256(sample_text.encode("utf-8")).hexdigest()
    hash8 = text_hash[:8]
    output_dir.mkdir(parents=True, exist_ok=True)

    candidates = CANDIDATE_CATALOGUE
    if only_subset:
        subset_lower = {s.lower() for s in only_subset}
        candidates = [c for c in candidates if c["id"].lower() in subset_lower]

    sem = asyncio.Semaphore(3)
    tasks = [
        record_single_voice(
            sem,
            api_key,
            model,
            c,
            sample_text,
            hash8,
            output_dir,
            probe_only=probe_only,
            force=force,
        )
        for c in candidates
    ]
    manifest_entries = await asyncio.gather(*tasks)

    # Preserve existing non-subset entries when --only is passed
    manifest_file = output_dir / "manifest.json"
    if only_subset and manifest_file.is_file():
        try:
            existing = json.loads(manifest_file.read_text(encoding="utf-8"))
            by_id = {e["id"]: e for e in manifest_entries}
            merged = []
            for old in existing.get("voices", []):
                merged.append(by_id.pop(old["id"], old))
            merged.extend(by_id.values())
            manifest_entries = merged
        except Exception:
            pass

    manifest = {
        "model": model,
        "text": sample_text,
        "text_hash": text_hash,
        "language": "en-IN",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "voices": manifest_entries,
    }

    temp_file = output_dir / "manifest.json.tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    temp_file.replace(manifest_file)

    # Prune old-hash clips after manifest succeeds (keep only current hash8 clips)
    if force and not probe_only and not only_subset:
        for p in output_dir.glob("*.wav"):
            if not p.name.endswith(f"_{hash8}.wav"):
                try:
                    p.unlink(missing_ok=True)
                except Exception:
                    pass

    return manifest


def verify_manifest_and_clips(output_dir: Path) -> bool:
    """Verify manifest exists, >=1 voice supported, and every supported clip is 2.0-13.0s."""
    manifest_file = output_dir / "manifest.json"
    if not manifest_file.exists():
        print(f"FAIL: Manifest does not exist at {manifest_file}", file=sys.stderr)
        return False

    with open(manifest_file, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    voices = manifest.get("voices", [])
    supported = [v for v in voices if v.get("supported")]
    if not supported:
        print("FAIL: Manifest has 0 supported voices", file=sys.stderr)
        return False

    for v in supported:
        clip_name = v.get("clip")
        if not clip_name:
            print(f"FAIL: Supported voice {v['id']} has no clip", file=sys.stderr)
            return False
        clip_path = output_dir / clip_name
        if not clip_path.exists() or clip_path.stat().st_size <= 44:
            print(f"FAIL: Clip missing or empty for {v['id']}: {clip_path}", file=sys.stderr)
            return False
        try:
            with wave.open(str(clip_path), "rb") as w:
                if w.getnchannels() != 1 or w.getsampwidth() != 2:
                    print(f"FAIL: {v['id']} must be 16-bit mono WAV", file=sys.stderr)
                    return False
                dur = w.getnframes() / float(w.getframerate())
                if dur < 2.0 or dur > 13.0:
                    print(f"FAIL: Voice {v['id']} duration out of bounds: {dur:.2f}s", file=sys.stderr)
                    return False
        except Exception as e:
            print(f"FAIL: Error reading wav for {v['id']}: {e}", file=sys.stderr)
            return False

    print(f"PASS: Verified {len(supported)} supported voices in manifest; all clips valid (2-13s).")
    return True


def main():
    parser = argparse.ArgumentParser(description="Generate and verify Gemini Live voice samples.")
    parser.add_argument("--probe", action="store_true", help="Detect candidate support only")
    parser.add_argument("--force", action="store_true", help="Force re-recording all supported voices")
    parser.add_argument("--only", type=str, default="", help="Comma-separated voice IDs subset")
    parser.add_argument("--text", type=str, default="", help="Explicit sample text")
    parser.add_argument("--verify", action="store_true", help="Verify manifest and clips")

    args = parser.parse_args()
    _ensure_config_and_db()
    clips_dir = get_clips_dir()

    if args.verify:
        ok = verify_manifest_and_clips(clips_dir)
        sys.exit(0 if ok else 1)

    text = resolve_sample_text(args.text)
    only_subset = [x.strip() for x in args.only.split(",") if x.strip()] if args.only else None

    print(f"Generating voice samples in: {clips_dir}")
    print(f"Model: {resolve_live_model()} | Language: en-IN")
    print(f"Sample text ({len(text)} chars): {text[:80]}")

    manifest = asyncio.run(
        process_voices_async(
            sample_text=text,
            output_dir=clips_dir,
            probe_only=args.probe,
            force=args.force,
            only_subset=only_subset,
        )
    )

    sup_count = len([v for v in manifest.get("voices", []) if v.get("supported")])
    print(f"Processed {len(manifest.get('voices', []))} candidates; {sup_count} supported.")
    if not args.probe:
        verify_ok = verify_manifest_and_clips(clips_dir)
        sys.exit(0 if verify_ok else 1)


if __name__ == "__main__":
    main()
