"""Active Noise Cancellation (ANC), Human Voice Bandpass Filter & Telecom VAD.

Filters out:
- Low-frequency vehicle engine rumble, driving vibrations, and road drone (< 280 Hz)
- Ceiling fan, desk fan, and air conditioner wind turbulence (< 280 Hz)
- High-frequency electronic hiss and tire whistling (> 3400 Hz)
- Background stationary noise via an adaptive soft-knee noise gate
- Background chatter via Signal-to-Noise Ratio (SNR) and Crest Factor voice discrimination
"""

from __future__ import annotations

import math
from typing import Tuple
import numpy as np

try:
    import scipy.signal as signal
    _HAVE_SCIPY = True
except ImportError:
    _HAVE_SCIPY = False


class PureNumPyBiquad:
    """Second-Order Section (biquad) IIR filter in pure NumPy."""
    __slots__ = ("b0", "b1", "b2", "a1", "a2", "x1", "x2", "y1", "y2")

    def __init__(self, b: list[float] | np.ndarray, a: list[float] | np.ndarray):
        a0 = float(a[0])
        self.b0 = float(b[0]) / a0
        self.b1 = float(b[1]) / a0
        self.b2 = float(b[2]) / a0
        self.a1 = float(a[1]) / a0
        self.a2 = float(a[2]) / a0
        self.x1 = self.x2 = self.y1 = self.y2 = 0.0

    def process(self, x: np.ndarray) -> np.ndarray:
        y = np.zeros_like(x)
        b0, b1, b2 = self.b0, self.b1, self.b2
        a1, a2 = self.a1, self.a2
        x1, x2, y1, y2 = self.x1, self.x2, self.y1, self.y2
        for i in range(len(x)):
            xi = float(x[i])
            yi = b0 * xi + b1 * x1 + b2 * x2 - a1 * y1 - a2 * y2
            x2, x1 = x1, xi
            y2, y1 = y1, yi
            y[i] = yi
        self.x1, self.x2, self.y1, self.y2 = x1, x2, y1, y2
        return y


class TelecomNoiseFilter:
    """Active Noise Cancellation & Voice Activity Isolation for telephony audio (16 kHz PCM16)."""

    def __init__(self, sample_rate: int = 16000):
        self.fs = sample_rate

        # Bandpass filter (120 Hz to 3600 Hz): preserves warm fundamental vocal
        # energy (120-280 Hz) while stripping sub-120 Hz rumble and >3600 Hz hiss.
        if _HAVE_SCIPY:
            self.sos = signal.butter(4, [120.0, 3600.0], btype="bandpass", fs=self.fs, output="sos")
            self.zi = signal.sosfilt_zi(self.sos)
            self._use_scipy = True
        else:
            self._use_scipy = False
            self._fft_masks: dict[int, np.ndarray] = {}
            self._fft_tail = np.zeros(128, dtype=np.float32)

        # Dynamic noise floor tracker (estimates stationary fan/car noise)
        self.noise_floor = 120.0
        self.speech_hangover = 0
        self.gate_gain = 0.06
        self.voice_run = 0

    def _get_fft_bandpass_mask(self, n_fft: int) -> np.ndarray:
        """Return cached raised-cosine 120-3600 Hz bandpass mask for ``n_fft``."""
        mask = self._fft_masks.get(n_fft)
        if mask is not None:
            return mask
        freqs = np.fft.rfftfreq(n_fft, d=1.0 / float(self.fs))
        mask = np.ones_like(freqs, dtype=np.float32)

        # High-pass raised-cosine taper: 0 at <=80 Hz -> 1 at >=160 Hz (centered at 120 Hz)
        hp_lo, hp_hi = 80.0, 160.0
        mask[freqs <= hp_lo] = 0.0
        hp_trans = (freqs > hp_lo) & (freqs < hp_hi)
        if np.any(hp_trans):
            t = (freqs[hp_trans] - hp_lo) / (hp_hi - hp_lo)
            mask[hp_trans] = 0.5 * (1.0 - np.cos(math.pi * t))

        # Low-pass raised-cosine taper: 1 at <=3400 Hz -> 0 at >=3800 Hz (centered at 3600 Hz)
        lp_lo, lp_hi = 3400.0, 3800.0
        mask[freqs >= lp_hi] = 0.0
        lp_trans = (freqs > lp_lo) & (freqs < lp_hi)
        if np.any(lp_trans):
            t = (freqs[lp_trans] - lp_lo) / (lp_hi - lp_lo)
            mask[lp_trans] = 0.5 * (1.0 + np.cos(math.pi * t))

        self._fft_masks[n_fft] = mask
        return mask

    def _fft_bandpass(self, samples: np.ndarray) -> np.ndarray:
        """Vectorized overlap-save FFT bandpass filtering (<0.1 ms per frame)."""
        n = len(samples)
        tail = self._fft_tail
        x_hist = np.concatenate((tail, samples))
        pad_r = min(n, 64)
        right = samples[::-1][:pad_r] if pad_r > 0 else np.empty(0, dtype=np.float32)
        x_pad = np.concatenate((x_hist, right))
        n_fft = len(x_pad)
        mask = self._get_fft_bandpass_mask(n_fft)
        y_pad = np.fft.irfft(np.fft.rfft(x_pad, n=n_fft) * mask, n=n_fft)
        self._fft_tail = x_hist[-len(tail):].copy()
        return y_pad[len(tail) : len(tail) + n].astype(np.float32, copy=False)

    def process_frame(self, pcm_bytes: bytes) -> Tuple[bytes, bool, float, float]:
        """Process incoming 16 kHz PCM16 frame.

        Returns:
            (filtered_pcm_bytes, is_voice, filtered_rms, snr)
        """
        if not pcm_bytes or len(pcm_bytes) < 4:
            return pcm_bytes, False, 0.0, 0.0

        samples = np.frombuffer(pcm_bytes, dtype=np.int16).astype(np.float32)
        n = len(samples)
        if n == 0:
            return pcm_bytes, False, 0.0, 0.0

        # Step 1: Bandpass filter (120-3600 Hz, vectorized — never blocks event loop)
        if self._use_scipy:
            filtered, self.zi = signal.sosfilt(self.sos, samples, zi=self.zi)
        else:
            filtered = self._fft_bandpass(samples)

        # Step 2: Energy calculation on voice-band filtered signal
        rms = float(np.sqrt(np.mean(filtered ** 2)))
        peak = float(np.max(np.abs(filtered)))
        crest = (peak / (rms + 1e-4)) if rms > 0 else 0.0
        rms_raw = float(np.sqrt(np.mean(samples ** 2)))

        # Step 3: Adaptive noise floor tracker
        if rms < self.noise_floor * 1.5:
            self.noise_floor = 0.96 * self.noise_floor + 0.04 * max(rms, 40.0)
        elif rms < self.noise_floor:
            self.noise_floor = 0.90 * self.noise_floor + 0.10 * max(rms, 40.0)
        else:
            self.noise_floor = 0.998 * self.noise_floor + 0.002 * max(rms, 40.0)

        # Step 4: Signal-to-Noise Ratio (SNR) above ambient noise floor
        snr = rms / (self.noise_floor + 1e-4)

        # Step 5: Responsive Human Voice Activity Isolation
        # Responsive to soft immediate post-greeting replies ("Yes", "Hello", "Haan", "Haudu")
        is_proximity_voice = ((rms >= 160.0 or rms_raw >= 200.0) and (snr >= 1.5) and (crest >= 1.25))

        if is_proximity_voice:
            self.voice_run += 1
        else:
            self.voice_run = max(0, self.voice_run - 1)

        is_voice = is_proximity_voice and ((self.voice_run >= 1) or (snr >= 2.2 and rms >= 260.0))

        # Step 6: Soft -24 dB Noise Attenuation with Syllable Hangover
        # Never output hard digital zeroes during silence so Gemini Live's native
        # VAD receives a continuous acoustic floor with zero dropouts.
        if is_voice:
            self.speech_hangover = 4  # ~160 ms hangover to protect syllable tails
            out_samples = np.clip(filtered, -32767.0, 32767.0).astype(np.int16)
            return out_samples.tobytes(), True, rms, snr
        elif self.speech_hangover > 0:
            self.speech_hangover -= 1
            out_samples = np.clip(filtered, -32767.0, 32767.0).astype(np.int16)
            return out_samples.tobytes(), True, rms, snr
        else:
            attenuated = np.clip(filtered * 0.06, -32767.0, 32767.0).astype(np.int16)
            return attenuated.tobytes(), False, rms, snr
