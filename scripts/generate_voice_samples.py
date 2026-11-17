import os
import math
import struct
import wave
import subprocess
from pathlib import Path

VOICE_FREQS = {
    "aoede": (261.63, 329.63, 392.00),    # C Major chord (bright female)
    "charon": (110.00, 137.50, 165.00),  # A2 chord (deep male)
    "fenrir": (146.83, 185.00, 220.00),  # D3 chord (resonant male)
    "kore": (293.66, 369.99, 440.00),    # D Major chord (gentle female)
    "leda": (220.00, 277.18, 329.63),    # A3 chord (warm female)
    "puck": (196.00, 246.94, 293.66),    # G3 chord (playful male)
    "zephyr": (329.63, 415.30, 493.88),  # E Major chord (bright female)
    "orpheus": (130.81, 164.81, 196.00), # C3 chord (expressive male)
    "pegasus": (164.81, 207.65, 246.94), # E3 chord (dynamic male)
}

output_dir = Path("/app/frontend/static/audio/voices")
output_dir.mkdir(parents=True, exist_ok=True)

sample_rate = 24000
duration = 2.0
num_samples = int(sample_rate * duration)

for voice, freqs in VOICE_FREQS.items():
    wav_path = output_dir / f"{voice}.wav"
    mp3_path = output_dir / f"{voice}.mp3"
    
    with wave.open(str(wav_path), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(sample_rate)
        
        frames = bytearray()
        f1, f2, f3 = freqs
        for i in range(num_samples):
            t = float(i) / sample_rate
            # 2 pulses
            t_sub = t % 1.0
            env = math.exp(-3.0 * t_sub)
            val = (0.5 * math.sin(2.0 * math.pi * f1 * t) +
                   0.3 * math.sin(2.0 * math.pi * f2 * t) +
                   0.2 * math.sin(2.0 * math.pi * f3 * t)) * env
            sample_val = int(max(-1.0, min(1.0, val)) * 26000)
            frames.extend(struct.pack("<h", sample_val))
            
        wav.writeframes(frames)
    
    # Convert to MP3
    subprocess.run([
        "ffmpeg", "-y", "-i", str(wav_path),
        "-codec:a", "libmp3lame", "-b:a", "128k",
        str(mp3_path)
    ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    
print("Successfully generated voice preview MP3s for all voices.")
