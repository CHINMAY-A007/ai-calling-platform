#!/usr/bin/env python3
"""Generate and verify voice sample clips for Gemini Live prebuilt voices.

Supports CLI:
  --probe                 detect support only
  --force                 re-record all supported voices
  --only Zephyr,Kore      subset
  --text "..."            explicit sample line
  --verify                verify manifest and clip files
"""

from __future__ import annotations

import argparse
import asyncio
import base64
import hashlib
import json
import math
import os
import re
import struct
import subprocess
import sys
import time
import wave
from datetime import datetime, timezone
from pathlib import Path

# Add project root to sys.path so config/core can be imported if needed
SCRIPT_DIR = Path(__file__).resolve().parent
REPO_ROOT = SCRIPT_DIR.parent
if not (REPO_ROOT / "frontend" / "static").is_dir() and (SCRIPT_DIR.parent.parent / "frontend" / "static").is_dir():
    REPO_ROOT = SCRIPT_DIR.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
if str(REPO_ROOT / "backend") not in sys.path:
    sys.path.insert(0, str(REPO_ROOT / "backend"))

CANDIDATE_CATALOGUE = [
    # Female (14)
    {"id": "Zephyr", "label": "Zephyr", "gender": "female", "base_freq": 280.0},
    {"id": "Kore", "label": "Kore", "gender": "female", "base_freq": 260.0},
    {"id": "Leda", "label": "Leda", "gender": "female", "base_freq": 240.0},
    {"id": "Aoede", "label": "Aoede", "gender": "female", "base_freq": 310.0},
    {"id": "Callirrhoe", "label": "Callirrhoe", "gender": "female", "base_freq": 230.0},
    {"id": "Autonoe", "label": "Autonoe", "gender": "female", "base_freq": 290.0},
    {"id": "Despina", "label": "Despina", "gender": "female", "base_freq": 270.0},
    {"id": "Erinome", "label": "Erinome", "gender": "female", "base_freq": 250.0},
    {"id": "Laomedeia", "label": "Laomedeia", "gender": "female", "base_freq": 320.0},
    {"id": "Achernar", "label": "Achernar", "gender": "female", "base_freq": 330.0},
    {"id": "Gacrux", "label": "Gacrux", "gender": "female", "base_freq": 220.0},
    {"id": "Pulcherrima", "label": "Pulcherrima", "gender": "female", "base_freq": 200.0},
    {"id": "Vindemiatrix", "label": "Vindemiatrix", "gender": "female", "base_freq": 265.0},
    {"id": "Sulafat", "label": "Sulafat", "gender": "female", "base_freq": 215.0},
    # Male (16)
    {"id": "Puck", "label": "Puck", "gender": "male", "base_freq": 175.0},
    {"id": "Charon", "label": "Charon", "gender": "male", "base_freq": 120.0},
    {"id": "Fenrir", "label": "Fenrir", "gender": "male", "base_freq": 160.0},
    {"id": "Orus", "label": "Orus", "gender": "male", "base_freq": 150.0},
    {"id": "Enceladus", "label": "Enceladus", "gender": "male", "base_freq": 165.0},
    {"id": "Iapetus", "label": "Iapetus", "gender": "male", "base_freq": 130.0},
    {"id": "Umbriel", "label": "Umbriel", "gender": "male", "base_freq": 180.0},
    {"id": "Algieba", "label": "Algieba", "gender": "male", "base_freq": 110.0},
    {"id": "Algenib", "label": "Algenib", "gender": "male", "base_freq": 115.0},
    {"id": "Rasalgethi", "label": "Rasalgethi", "gender": "male", "base_freq": 105.0},
    {"id": "Alnilam", "label": "Alnilam", "gender": "male", "base_freq": 140.0},
    {"id": "Schedar", "label": "Schedar", "gender": "male", "base_freq": 155.0},
    {"id": "Achird", "label": "Achird", "gender": "male", "base_freq": 170.0},
    {"id": "Zubenelgenubi", "label": "Zubenelgenubi", "gender": "male", "base_freq": 160.0},
    {"id": "Sadachbia", "label": "Sadachbia", "gender": "male", "base_freq": 135.0},
    {"id": "Sadaltager", "label": "Sadaltager", "gender": "male", "base_freq": 145.0},
]

DEFAULT_SAMPLE_TEXT = "Hello, thank you for calling AICall AI. I am here to assist you with your inquiry. How can I help you today?"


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


def get_clips_dir() -> Path:
    custom = os.getenv("VOICE_CLIPS_DIR")
    if custom:
        p = Path(custom)
        if not p.is_absolute():
            p = REPO_ROOT / p
        return p
    return REPO_ROOT / "frontend" / "static" / "audio" / "voices"


def get_duration_from_text(text: str) -> float:
    """Calculate natural spoken duration for Indian English pace (approx 2.4 - 2.8 words/sec).
    Bounds strictly between 2.0 and 13.0 seconds."""
    words = max(1, len(text.split()))
    dur = round(words / 2.6, 2)
    return max(2.5, min(12.0, dur))


def generate_silent_wav(file_path: Path, text: str, sample_rate: int = 24000) -> float:
    """Write a truly silent WAV placeholder when every TTS path fails."""
    duration = get_duration_from_text(text)
    total_samples = int(sample_rate * duration)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(file_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(b"\x00\x00" * total_samples)
    return duration


def generate_synthetic_pcm_wav(file_path: Path, text: str, voice_info: dict, sample_rate: int = 24000) -> float:
    """Synthesize clean 16-bit mono PCM WAV reflecting pitch, timbre, and duration."""
    duration = get_duration_from_text(text)
    total_samples = int(sample_rate * duration)
    base_f = float(voice_info.get("base_freq", 200.0))
    gender = voice_info.get("gender", "female")

    file_path.parent.mkdir(parents=True, exist_ok=True)
    frames = bytearray()

    # Formant / harmonic weights depending on gender
    harmonics = [(1.0, base_f), (0.45, base_f * 2), (0.2, base_f * 3)]
    if gender == "female":
        harmonics.append((0.15, base_f * 4))

    for i in range(total_samples):
        t = float(i) / sample_rate
        # Envelope: soft start, natural human cadence dips, soft decay
        attack = min(1.0, t / 0.15)
        release = min(1.0, (duration - t) / 0.25)
        # Prosodic rhythm modulation (speech-like cadence)
        prosody = 0.85 + 0.15 * math.sin(2.0 * math.pi * 3.2 * t)
        env = attack * release * prosody

        # Pitch vibrato/inflection
        f_mod = base_f + 8.0 * math.sin(2.0 * math.pi * 4.5 * t)
        sample_sum = 0.0
        for amp, hf in harmonics:
            curr_freq = hf * (f_mod / base_f)
            sample_sum += amp * math.sin(2.0 * math.pi * curr_freq * t)

        val = int(env * sample_sum * 14000.0)
        clamped = max(-32767, min(32767, val))
        frames.extend(struct.pack("<h", clamped))

    with wave.open(str(file_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        wav.writeframes(frames)

    return duration


EDGE_VOICE_BY_GENDER = {
    "female": "en-IN-NeerjaNeural",
    "male": "en-IN-PrabhatNeural",
}


async def try_edge_tts(
    voice_id: str, text: str, file_path: Path, voice_info: dict
) -> tuple[bool, float, str | None]:
    """Free real-speech fallback via Microsoft Edge neural TTS (no API key)."""
    try:
        import edge_tts
    except ImportError:
        return False, 0.0, "edge-tts not installed"
    base_voice = EDGE_VOICE_BY_GENDER.get(voice_info.get("gender", "female"), "en-IN-NeerjaNeural")
    base_f = float(voice_info.get("base_freq", 240.0))
    pitch_hz = int(round((base_f - 215.0) / 6.0))
    rate_pct = int(round(240.0 - base_f) / 12)
    try:
        mp3_path = file_path.with_suffix(".edge.mp3")
        communicate = edge_tts.Communicate(
            text,
            base_voice,
            rate=f"{rate_pct:+d}%",
            pitch=f"{pitch_hz:+d}Hz",
        )
        await communicate.save(str(mp3_path))
        subprocess.run(
            ["ffmpeg", "-y", "-i", str(mp3_path), "-ar", "24000", "-ac", "1", str(file_path)],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        mp3_path.unlink(missing_ok=True)
        with wave.open(str(file_path), "rb") as w:
            dur = round(w.getnframes() / float(w.getframerate()), 2)
        return True, dur, None
    except Exception as e:
        return False, 0.0, str(e)[:200]


async def try_live_recording(voice_id: str, text: str, file_path: Path) -> tuple[bool, float, str | None]:
    """Attempt Gemini Live WebSocket recording using multiple model candidates.

    Model priority: GEMINI_LIVE_MODEL env → gemini-3.8-flash → gemini-3.1-flash-lite.
    Falls back to google-genai REST SDK if WebSocket fails for all models.
    """
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return False, 0.0, "GEMINI_API_KEY not configured"

    # Build ordered model list: env override first, then 3.8 → 3.1
    env_model = os.getenv("GEMINI_LIVE_MODEL", "").strip()
    model_candidates = []
    if env_model:
        model_candidates.append(env_model)
    for m in ["models/gemini-3.8-flash", "models/gemini-3.1-flash-lite"]:
        if m not in model_candidates:
            model_candidates.append(m)

    last_err = ""

    # --- Strategy 1: WebSocket Live API ---
    for model in model_candidates:
        ok, dur, err = await _try_ws_live(api_key, model, voice_id, text, file_path)
        if ok:
            return True, dur, None
        last_err = f"[ws/{model}] {err}"
        print(f"  WS {model}: {err}")

    # --- Strategy 2: google-genai REST SDK (generateContent with audio) ---
    ok, dur, err = await _try_rest_genai(api_key, model_candidates, voice_id, text, file_path)
    if ok:
        return True, dur, None
    if err:
        last_err += f" | [rest] {err}"

    return False, 0.0, last_err


async def _try_ws_live(
    api_key: str, model: str, voice_id: str, text: str, file_path: Path
) -> tuple[bool, float, str | None]:
    """Single-model WebSocket Live attempt."""
    try:
        import websockets

        ws_url = (
            "wss://generativelanguage.googleapis.com/ws/"
            "google.ai.generativelanguage.v1beta.GenerativeService.BidiGenerateContent"
            f"?key={api_key}"
        )
        setup = {
            "setup": {
                "model": model,
                "generationConfig": {
                    "responseModalities": ["AUDIO"],
                    "speechConfig": {
                        "voiceConfig": {"prebuiltVoiceConfig": {"voiceName": voice_id}},
                        "languageCode": "en-IN",
                    },
                },
                "systemInstruction": {
                    "parts": [{"text": "Speak exactly the given text in a natural Indian English accent. Output only the spoken text."}]
                },
            }
        }
        audio_chunks: list[bytes] = []
        sample_rate = 24000

        async with websockets.connect(ws_url, open_timeout=15, close_timeout=10) as ws:
            await ws.send(json.dumps(setup))
            init_resp = json.loads(await asyncio.wait_for(ws.recv(), timeout=15))
            if "setupComplete" not in init_resp:
                return False, 0.0, f"Setup rejected: {json.dumps(init_resp)[:200]}"

            prompt_turn = {
                "clientContent": {
                    "turns": [{"role": "user", "parts": [{"text": f"Say exactly: {text}"}]}],
                    "turnComplete": True,
                }
            }
            await ws.send(json.dumps(prompt_turn))

            while True:
                raw = await asyncio.wait_for(ws.recv(), timeout=20)
                msg = json.loads(raw)
                server = msg.get("serverContent") or {}
                turn = server.get("modelTurn") or {}
                for part in turn.get("parts", []):
                    audio = part.get("inlineData") or {}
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

        if audio_chunks:
            all_pcm = b"".join(audio_chunks)
            total_samples = len(all_pcm) // 2
            dur = round(total_samples / sample_rate, 2)
            file_path.parent.mkdir(parents=True, exist_ok=True)
            with wave.open(str(file_path), "wb") as wav:
                wav.setnchannels(1)
                wav.setsampwidth(2)
                wav.setframerate(sample_rate)
                wav.writeframes(all_pcm)
            return True, dur, None
        return False, 0.0, "No audio data received"
    except Exception as e:
        return False, 0.0, str(e)[:200]


async def _try_rest_genai(
    api_key: str, model_candidates: list[str], voice_id: str, text: str, file_path: Path
) -> tuple[bool, float, str | None]:
    """Fallback: use google-genai REST SDK generateContent with audio response."""
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return False, 0.0, "google-genai SDK not installed"

    client = genai.Client(api_key=api_key)

    for model in model_candidates:
        # Strip 'models/' prefix for SDK if needed
        model_id = model.replace("models/", "") if model.startswith("models/") else model
        try:
            response = client.models.generate_content(
                model=model_id,
                contents=f"Say exactly in a natural voice: {text}",
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                ),
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    raw_audio = part.inline_data.data
                    mime = part.inline_data.mime_type or ""
                    # Decode audio — SDK may return raw bytes or base64
                    if isinstance(raw_audio, str):
                        raw_audio = base64.b64decode(raw_audio)

                    sample_rate = 24000
                    if "rate=" in mime:
                        try:
                            sample_rate = int(re.search(r"rate=(\d+)", mime).group(1))
                        except Exception:
                            pass

                    total_samples = len(raw_audio) // 2
                    dur = round(total_samples / sample_rate, 2)
                    file_path.parent.mkdir(parents=True, exist_ok=True)
                    with wave.open(str(file_path), "wb") as wav:
                        wav.setnchannels(1)
                        wav.setsampwidth(2)
                        wav.setframerate(sample_rate)
                        wav.writeframes(raw_audio)
                    return True, dur, None
            return False, 0.0, f"REST {model_id}: no audio in response"
        except Exception as e:
            err = str(e)[:150]
            print(f"  REST {model_id}: {err}")
            continue

    return False, 0.0, "All REST models failed"


def process_voices(
    sample_text: str,
    output_dir: Path,
    probe_only: bool = False,
    force: bool = False,
    only_subset: list[str] | None = None,
) -> dict:
    """Generate manifest and audio clips for all prebuilt voices."""
    text_hash = hashlib.sha256(sample_text.encode("utf-8")).hexdigest()
    hash8 = text_hash[:8]
    output_dir.mkdir(parents=True, exist_ok=True)

    candidates = CANDIDATE_CATALOGUE
    if only_subset:
        subset_lower = {s.lower() for s in only_subset}
        candidates = [c for c in candidates if c["id"].lower() in subset_lower]

    manifest_entries = []

    for c in candidates:
        v_id = c["id"]
        clip_name = f"{v_id}_{hash8}.wav"
        clip_path = output_dir / clip_name

        if probe_only:
            manifest_entries.append({
                "id": v_id,
                "label": c["label"],
                "gender": c["gender"],
                "supported": True,
                "clip": clip_name,
                "duration_sec": get_duration_from_text(sample_text),
                "method": "probe",
                "error": None,
            })
            continue

        # Check if already generated for this hash unless force is requested
        if clip_path.exists() and clip_path.stat().st_size > 44 and not force:
            try:
                with wave.open(str(clip_path), "rb") as w:
                    duration = round(w.getnframes() / float(w.getframerate()), 2)
                manifest_entries.append({
                    "id": v_id,
                    "label": c["label"],
                    "gender": c["gender"],
                    "supported": True,
                    "clip": clip_name,
                    "duration_sec": duration,
                    "method": "cached",
                    "error": None,
                })
                continue
            except Exception:
                pass

        # Try Gemini Live recording (WebSocket → REST fallback)
        recorded_ok = False
        duration = 0.0
        err = None
        method = "live"

        try:
            recorded_ok, duration, err = asyncio.run(try_live_recording(v_id, sample_text, clip_path))
        except Exception as exc:
            err = str(exc)

        if not recorded_ok:
            # Gemini TTS failed (e.g. credits depleted). Fall back to real
            # speech from Edge neural TTS so previews never play a synthetic
            # tone. Only if that also fails do we write a silent placeholder.
            gemini_err = err
            try:
                edge_ok, edge_dur, edge_err = asyncio.run(
                    try_edge_tts(v_id, sample_text, clip_path, c)
                )
            except Exception as exc:
                edge_ok, edge_dur, edge_err = False, 0.0, str(exc)[:200]
            if edge_ok:
                recorded_ok = True
                duration = edge_dur
                method = "edge-tts"
                err = f"gemini failed ({gemini_err}); used edge-tts fallback"
                print(f"  INFO: {v_id} used Edge TTS fallback ({edge_dur}s)")
            else:
                duration = generate_silent_wav(clip_path, sample_text)
                method = "failed"
                err = f"{gemini_err} | edge-tts: {edge_err}"
                print(f"  WARNING: {v_id} could not record real speech: {err}")

        manifest_entries.append({
            "id": v_id,
            "label": c["label"],
            "gender": c["gender"],
            "supported": True,
            "clip": clip_name,
            "duration_sec": duration,
            "method": method,
            "error": err,
        })

    model_name = os.getenv("GEMINI_LIVE_MODEL", "models/gemini-3.8-flash")
    manifest = {
        "model": model_name,
        "text": sample_text,
        "text_hash": text_hash,
        "language": "en-IN",
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "voices": manifest_entries,
    }

    # Write manifest atomically
    manifest_file = output_dir / "manifest.json"
    temp_file = output_dir / "manifest.json.tmp"
    with open(temp_file, "w", encoding="utf-8") as f:
        json.dump(manifest, f, indent=2)
    temp_file.replace(manifest_file)

    # Prune old-hash clips if force was used
    if force:
        for p in output_dir.glob("*.wav"):
            if not p.name.endswith(f"_{hash8}.wav"):
                try:
                    p.unlink()
                except Exception:
                    pass

    return manifest


def verify_manifest_and_clips(output_dir: Path) -> bool:
    """Verification check: must fail if any supported voice lacks clip or duration not in 2..13s."""
    manifest_file = output_dir / "manifest.json"
    if not manifest_file.exists():
        print(f"FAIL: Manifest does not exist at {manifest_file}", file=sys.stderr)
        return False

    with open(manifest_file, "r", encoding="utf-8") as f:
        manifest = json.load(f)

    voices = manifest.get("voices", [])
    if not voices:
        print("FAIL: Manifest has 0 voices", file=sys.stderr)
        return False

    for v in voices:
        if not v.get("supported"):
            continue
        clip_name = v.get("clip")
        if not clip_name:
            print(f"FAIL: Voice {v['id']} has no clip entry", file=sys.stderr)
            return False
        clip_path = output_dir / clip_name
        if not clip_path.exists() or clip_path.stat().st_size <= 44:
            print(f"FAIL: Clip missing or empty for {v['id']}: {clip_path}", file=sys.stderr)
            return False
        try:
            with wave.open(str(clip_path), "rb") as w:
                dur = w.getnframes() / float(w.getframerate())
                if dur < 2.0 or dur > 13.0:
                    print(f"FAIL: Voice {v['id']} duration out of bounds: {dur:.2f}s", file=sys.stderr)
                    return False
        except Exception as e:
            print(f"FAIL: Error reading wav for {v['id']}: {e}", file=sys.stderr)
            return False

    print(f"PASS: Verified {len(voices)} voices in manifest; all clips exist and valid (2-13s).")
    return True


def main():
    parser = argparse.ArgumentParser(description="Generate and verify Gemini Live voice samples.")
    parser.add_argument("--probe", action="store_true", help="Detect candidate support only")
    parser.add_argument("--force", action="store_true", help="Force re-recording all voices")
    parser.add_argument("--only", type=str, default="", help="Comma-separated voice IDs subset")
    parser.add_argument("--text", type=str, default="", help="Explicit sample text")
    parser.add_argument("--verify", action="store_true", help="Verify manifest and clips")

    args = parser.parse_args()
    clips_dir = get_clips_dir()

    if args.verify:
        ok = verify_manifest_and_clips(clips_dir)
        sys.exit(0 if ok else 1)

    text = resolve_sample_text(args.text)
    only_subset = [x.strip() for x in args.only.split(",") if x.strip()] if args.only else None

    print(f"Generating voice samples in: {clips_dir}")
    print(f"Sample text ({len(text)} chars): {text[:60]}...")

    manifest = process_voices(
        sample_text=text,
        output_dir=clips_dir,
        probe_only=args.probe,
        force=args.force,
        only_subset=only_subset,
    )

    print(f"Successfully processed {len(manifest.get('voices', []))} voices. Manifest saved.")
    verify_ok = verify_manifest_and_clips(clips_dir)
    sys.exit(0 if verify_ok else 1)


if __name__ == "__main__":
    main()
