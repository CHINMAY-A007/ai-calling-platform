"""Silero VAD (ONNX) — accurate caller speech detection for barge-in.

Runs the Silero v5 voice-activity model on the caller leg (16 kHz PCM16 mono)
so barge-in can be detected locally and instantly, instead of relying solely on
Gemini's server-side VAD. Pure CPU via onnxruntime; ~1 ms per 32 ms window.
"""

from __future__ import annotations

import threading
from pathlib import Path
from typing import Optional

import numpy as np

try:
    import onnxruntime as _ort
except Exception:  # pragma: no cover - optional dependency
    _ort = None

_SAMPLE_RATE = 16000
_WINDOW = 256  # samples per inference @ 16 kHz for this Silero model (16 ms)
_WINDOW_MS = _WINDOW * 1000.0 / _SAMPLE_RATE


class SileroVAD:
    """Streaming Silero VAD. Feed PCM16 bytes, read ``prob`` / ``is_speech``."""

    def __init__(
        self,
        model_path: str | Path,
        threshold: float = 0.5,
        sample_rate: int = _SAMPLE_RATE,
    ) -> None:
        if _ort is None:
            raise RuntimeError("onnxruntime is not installed")
        model_path = Path(model_path)
        if not model_path.is_file():
            raise FileNotFoundError(f"Silero VAD model not found: {model_path}")
        opts = _ort.SessionOptions()
        opts.inter_op_num_threads = 1
        opts.intra_op_num_threads = 1
        self._session = _ort.InferenceSession(
            str(model_path), sess_options=opts, providers=["CPUExecutionProvider"]
        )
        self._inputs = {i.name for i in self._session.get_inputs()}
        self._threshold = float(threshold)
        self._sr = np.array(int(sample_rate), dtype=np.int64)
        self._state = np.zeros((2, 1, 128), dtype=np.float32)
        self._buf = np.zeros(0, dtype=np.float32)
        self._lock = threading.Lock()

    def reset(self) -> None:
        with self._lock:
            self._state = np.zeros((2, 1, 128), dtype=np.float32)
            self._buf = np.zeros(0, dtype=np.float32)

    def prob(self, pcm16: bytes) -> float:
        """Return the highest speech probability over the complete windows in
        this chunk, or -1.0 when no full window was processed yet (so callers
        can distinguish "no speech" from "not enough audio")."""
        if not pcm16:
            return -1.0
        x = np.frombuffer(pcm16, dtype=np.int16).astype(np.float32) / 32768.0
        best = -1.0
        with self._lock:
            self._buf = np.concatenate([self._buf, x])
            while len(self._buf) >= _WINDOW:
                chunk = self._buf[:_WINDOW].reshape(1, -1)
                self._buf = self._buf[_WINDOW:]
                feed = {"input": chunk, "state": self._state}
                if "sr" in self._inputs:
                    feed["sr"] = self._sr
                out, self._state = self._session.run(None, feed)
                p = float(out.reshape(-1)[0])
                if p > best:
                    best = p
        return best

    def is_speech(self, pcm16: bytes) -> bool:
        return self.prob(pcm16) >= self._threshold
