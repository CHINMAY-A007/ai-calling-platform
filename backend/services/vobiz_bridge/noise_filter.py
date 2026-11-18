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

        # 4th-order Butterworth Bandpass filter (280 Hz to 3400 Hz)
        # Strips car engine drone, driving hum, fan turbulence, and high hiss.
        if _HAVE_SCIPY:
            self.sos = signal.butter(4, [280.0, 3400.0], btype="bandpass", fs=self.fs, output="sos")
            self.zi = signal.sosfilt_zi(self.sos)
            self._use_scipy = True
        else:
            self._use_scipy = False
            # Cascade two 2nd-order highpass + two 2nd-order lowpass biquads
            self.biquads = []
            for fc, q, is_hp in [(280.0, 0.707, True), (280.0, 0.707, True), (3400.0, 0.707, False), (3400.0, 0.707, False)]:
                w0 = 2.0 * math.pi * fc / self.fs
                alpha = math.sin(w0) / (2.0 * q)
                cos_w0 = math.cos(w0)
                if is_hp:
                    b = [(1.0 + cos_w0) / 2.0, -(1.0 + cos_w0), (1.0 + cos_w0) / 2.0]
                else:
                    b = [(1.0 - cos_w0) / 2.0, (1.0 - cos_w0), (1.0 - cos_w0) / 2.0]
                a = [1.0 + alpha, -2.0 * cos_w0, 1.0 - alpha]
                self.biquads.append(PureNumPyBiquad(b, a))

        # Dynamic noise floor tracker (estimates stationary fan/car noise)
        self.noise_floor = 300.0
        self.speech_hangover = 0
        self.gate_gain = 0.05
        self.voice_run = 0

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

        # Step 1: Bandpass filter (eliminates fan rumble < 280 Hz & hiss > 3400 Hz)
        if self._use_scipy:
            filtered, self.zi = signal.sosfilt(self.sos, samples, zi=self.zi)
        else:
            filtered = samples
            for bq in self.biquads:
                filtered = bq.process(filtered)

        # Step 2: Energy calculation on voice-band filtered signal
        rms = float(np.sqrt(np.mean(filtered ** 2)))
        peak = float(np.max(np.abs(filtered)))
        crest = (peak / (rms + 1e-4)) if rms > 0 else 0.0
        # Broadband (pre-bandpass) energy: short, low-frequency acknowledgements
        # ("ha"/"hu"/"hmm") lose most energy to the 280 Hz high-pass, so keep the
        # raw level to decide whether a short utterance must still be heard.
        rms_raw = float(np.sqrt(np.mean(samples ** 2)))

        # Step 3: Adaptive noise floor tracker
        # Stationary noise (fans, engine drone) changes slowly; human speech has dynamic bursts.
        if rms < self.noise_floor * 1.5:
            # Steady ambient noise -> track noise floor
            self.noise_floor = 0.96 * self.noise_floor + 0.04 * max(rms, 40.0)
        elif rms < self.noise_floor:
            self.noise_floor = 0.90 * self.noise_floor + 0.10 * max(rms, 40.0)
        else:
            # Energy is high -> could be speech. Slowly creep noise floor up if sustained over seconds
            self.noise_floor = 0.998 * self.noise_floor + 0.002 * max(rms, 40.0)

        # Step 4: Signal-to-Noise Ratio (SNR) above background fan/car noise
        snr = rms / (self.noise_floor + 1e-4)

        # Step 5: High-Precision Human Proximity Voice Activity Isolation
        # Telecom phone audio proximity effect:
        # The primary user's mouth is 1-3 cm from the microphone.
        # Primary user speech exhibits:
        #   - Substantial in-band acoustic energy: rms >= 400.0
        #   - Distinct proximity SNR above ambient noise floor: snr >= 2.2
        #   - Sharp vocal articulation dynamics / plosives: crest >= 1.8
        # External background voices (colleagues in room, TV in background, street vendors, vehicle passengers)
        # arrive with lower energy (rms < 400), higher diffusion, lower crest factor (< 1.8), and low SNR (< 2.2).
        # Any signal failing these proximity thresholds is rejected as external background chatter or noise.
        is_proximity_voice = (rms >= 400.0) and (snr >= 2.2) and (crest >= 1.8)

        if is_proximity_voice:
            self.voice_run += 1
        else:
            self.voice_run = max(0, self.voice_run - 1)

        # Confirmed primary user voice when sustained for at least 2 frames (~40-80 ms)
        # or a very clear vocal burst (snr >= 3.2 and rms >= 600.0 and crest >= 1.8)
        is_voice = is_proximity_voice and ((self.voice_run >= 2) or (snr >= 3.2 and rms >= 600.0))

        # Step 6: Active Noise Cancellation Gate with Syllable Hangover
        # When primary user is speaking: pass clean bandpass-filtered audio with ~160ms hangover (4 frames)
        # to protect trailing consonants and soft syllable tails.
        # When primary user is silent (ambient noise, vehicle drone, AC/fans, external background chatter):
        # gate to pure digital silence (b"\x00" * len(pcm_bytes)).
        # This completely stops external chatter and environmental noise from reaching Gemini Live or triggering false barge-in.
        if is_voice:
            self.speech_hangover = 4  # ~160 ms hangover to protect syllable tails
            out_samples = np.clip(filtered, -32767.0, 32767.0).astype(np.int16)
            return out_samples.tobytes(), True, rms, snr
        elif self.speech_hangover > 0:
            self.speech_hangover -= 1
            out_samples = np.clip(filtered, -32767.0, 32767.0).astype(np.int16)
            return out_samples.tobytes(), True, rms, snr
        else:
            # External voices / steady ambient noise gated to pure digital silence
            return (b"\x00" * len(pcm_bytes)), False, rms, snr
