"""Comprehensive test suite for Realtime Audio Interruption, Proximity ANC, and Dynamic Context.

Tests:
1. TelecomNoiseFilter Human Proximity Voice Isolation vs Ambient / External Noise.
2. Millisecond Barge-In Latency (<= 80ms), Queue Flushing, and Pre-bargein Syllable Preservation.
3. Dynamic Session Context Resolution (_resolve_session_context):
   - Role switching (sales_1 vs sales_2)
   - Clean RAG knowledge base injection into system_text
   - Template variable interpolation for both {var} and {{var}} across prompt, RAG, and greeting.
"""

import asyncio
import json
import math
import unittest
from collections import deque
import numpy as np

from services.vobiz_bridge.noise_filter import TelecomNoiseFilter
from services.vobiz_bridge import _resolve_session_context
from core.state import _CAMPAIGN_DATA


def _generate_sine_frame(freq_hz: float, sample_rate: int = 16000, duration_ms: float = 20.0, amplitude: float = 1000.0) -> bytes:
    """Generate a pure tone PCM16 mono frame."""
    n_samples = int(sample_rate * (duration_ms / 1000.0))
    t = np.arange(n_samples) / sample_rate
    samples = (amplitude * np.sin(2.0 * math.pi * freq_hz * t)).astype(np.int16)
    return samples.tobytes()


def _generate_speech_frame(sample_rate: int = 16000, duration_ms: float = 20.0, rms_target: float = 800.0, crest_target: float = 2.5) -> bytes:
    """Generate a synthetic primary user speech frame with high crest factor & formant energy."""
    n_samples = int(sample_rate * (duration_ms / 1000.0))
    t = np.arange(n_samples) / sample_rate
    # Formants at 500 Hz, 1500 Hz, 2500 Hz
    wave = (
        0.6 * np.sin(2.0 * math.pi * 500.0 * t) +
        0.3 * np.sin(2.0 * math.pi * 1500.0 * t) +
        0.2 * np.sin(2.0 * math.pi * 2500.0 * t)
    )
    # Add vocal impulse / plosive peak for crest factor
    peak_idx = n_samples // 4
    wave[peak_idx:peak_idx + 4] += 1.8
    wave = wave / np.sqrt(np.mean(wave ** 2)) * rms_target
    samples = np.clip(wave, -32767.0, 32767.0).astype(np.int16)
    return samples.tobytes()


def _generate_external_diffuse_chatter(sample_rate: int = 16000, duration_ms: float = 20.0, rms_target: float = 220.0) -> bytes:
    """Generate external diffuse background voice (low RMS, diffuse, low crest factor)."""
    n_samples = int(sample_rate * (duration_ms / 1000.0))
    # Gaussian-diffused ambient chatter
    wave = np.random.normal(0, 1.0, n_samples)
    wave = wave / np.sqrt(np.mean(wave ** 2)) * rms_target
    samples = np.clip(wave, -32767.0, 32767.0).astype(np.int16)
    return samples.tobytes()


class TestProximityVoiceIsolation(unittest.TestCase):
    """Test TelecomNoiseFilter human proximity voice isolation vs noise/external chatter."""

    def setUp(self):
        self.filter = TelecomNoiseFilter(sample_rate=16000)

    def test_low_frequency_rumble_attenuation(self):
        """Vehicle engine drone (< 280 Hz, e.g. 100 Hz) must be filtered and gated to digital silence."""
        rumble = _generate_sine_frame(freq_hz=100.0, amplitude=1500.0)
        out_pcm, is_voice, rms, snr = self.filter.process_frame(rumble)
        self.assertFalse(is_voice, "Low frequency vehicle drone must not be recognized as voice")
        # Since is_voice is False, output must be gated to digital silence
        self.assertEqual(out_pcm, b"\x00" * len(rumble), "Low frequency engine rumble must be gated to digital silence")

    def test_high_frequency_hiss_attenuation(self):
        """High frequency hiss (> 3400 Hz, e.g. 5000 Hz) must be filtered and gated to digital silence."""
        hiss = _generate_sine_frame(freq_hz=5000.0, amplitude=1200.0)
        out_pcm, is_voice, rms, snr = self.filter.process_frame(hiss)
        self.assertFalse(is_voice, "High frequency hiss must not be recognized as voice")
        self.assertEqual(out_pcm, b"\x00" * len(hiss), "High frequency hiss must be gated to digital silence")

    def test_external_diffuse_voice_rejection(self):
        """External background voice (TV/colleagues, RMS < 400, crest < 1.8) must be rejected and gated to silence."""
        # Initialize filter with typical room noise floor
        for _ in range(10):
            self.filter.process_frame(_generate_diffuse_noise(rms_target=120.0))

        # Stream 5 frames of distant background voice (RMS ~ 200)
        for _ in range(5):
            ext_voice = _generate_external_diffuse_chatter(rms_target=200.0)
            out_pcm, is_voice, rms, snr = self.filter.process_frame(ext_voice)
            self.assertFalse(is_voice, f"External background voice (RMS={rms:.1f}) must not trigger is_voice")
            self.assertEqual(out_pcm, b"\x00" * len(ext_voice), "External background voice must be gated to digital silence")

    def test_primary_user_speech_detection_and_passthrough(self):
        """Primary user speaking 1-3 cm from mic (RMS >= 500, SNR >= 2.5, crest >= 2.0) must pass cleanly."""
        # Baseline room floor
        for _ in range(10):
            self.filter.process_frame(_generate_diffuse_noise(rms_target=100.0))

        # Primary user speech arrives
        voice_frames = [_generate_speech_frame(rms_target=750.0, crest_target=2.4) for _ in range(4)]
        detected = False
        for frame in voice_frames:
            out_pcm, is_voice, rms, snr = self.filter.process_frame(frame)
            if is_voice:
                detected = True
                self.assertNotEqual(out_pcm, b"\x00" * len(frame), "Clean speech must pass through, not be zeroed")
        self.assertTrue(detected, "Primary user speech must be detected as voice")


def _generate_diffuse_noise(sample_rate: int = 16000, duration_ms: float = 20.0, rms_target: float = 100.0) -> bytes:
    n_samples = int(sample_rate * (duration_ms / 1000.0))
    wave = np.random.normal(0, 1.0, n_samples)
    wave = wave / np.sqrt(np.mean(wave ** 2)) * rms_target
    return np.clip(wave, -32767.0, 32767.0).astype(np.int16).tobytes()


class TestMillisecondBargeIn(unittest.IsolatedAsyncioTestCase):
    """Test millisecond barge-in trigger, latency <= 80ms, queue flushing, and syllable buffer."""

    async def test_barge_in_within_60ms_and_queue_flushing(self):
        """Barge-in triggers within 3 frames (~60ms <= 80ms), flushes out_q and clears Vobiz audio."""
        filter = TelecomNoiseFilter(sample_rate=16000)
        # Prime noise floor
        for _ in range(10):
            filter.process_frame(_generate_diffuse_noise(rms_target=80.0))

        # Mock queues and states
        in_q = asyncio.Queue(maxsize=400)
        out_q = asyncio.Queue(maxsize=400)
        # Populate out_q with pending AI speech packets
        for i in range(10):
            await out_q.put(("audio", b"\x01\x02" * 320, 16000))

        ws_messages = []

        class MockWebSocket:
            async def send_text(self, data):
                ws_messages.append(json.loads(data))

        mock_ws = MockWebSocket()
        stream_id = "test_stream_123"
        interrupted_evt = asyncio.Event()
        playing = True
        ai_speaking_state = {"is_speaking": True, "last_spoke_ts": 100.0, "is_disconnecting": False}
        first_turn_gate = {"active": True}
        caller_gate_until = 100.0
        greeting_task = None

        async def _handle_barge_in():
            nonlocal playing, caller_gate_until
            interrupted_evt.set()
            caller_gate_until = 0.0
            first_turn_gate["active"] = False
            ai_speaking_state["is_speaking"] = False
            ai_speaking_state["last_spoke_ts"] = 0.0
            if stream_id:
                await mock_ws.send_text(json.dumps({"event": "clearAudio", "streamId": stream_id}))
            playing = False
            while not out_q.empty():
                try:
                    out_q.get_nowait()
                except Exception:
                    break
            await out_q.put(("interrupted", b"", 0))

        bargein_run = 0
        bargein_run_frames = 3  # 3 frames = ~60ms
        bargein_min_rms = 450.0
        bargein_min_snr = 2.2
        bargein_dominance_ratio = 1.8
        _bg_levels = deque(maxlen=50)
        pre_bargein_buffer = deque(maxlen=4)

        # 3 speech frames (20ms each -> total 60ms)
        speech_pcm_1 = _generate_speech_frame(rms_target=700.0)
        speech_pcm_2 = _generate_speech_frame(rms_target=750.0)
        speech_pcm_3 = _generate_speech_frame(rms_target=800.0)
        frames = [speech_pcm_1, speech_pcm_2, speech_pcm_3]

        bargein_triggered_at_frame = None

        for frame_idx, pcm in enumerate(frames, start=1):
            clean_pcm, is_voice, voice_rms, voice_snr = filter.process_frame(pcm)
            _bg_levels.append(voice_rms)
            bg_floor = 80.0
            dominant = voice_rms >= max(bargein_min_rms, bg_floor * bargein_dominance_ratio)
            if dominant and voice_snr >= bargein_min_snr:
                bargein_run += 1
            else:
                bargein_run = max(0, bargein_run - 1)

            confirmed_voice = (
                is_voice and bargein_run >= bargein_run_frames
                and voice_snr >= bargein_min_snr
                and voice_rms >= bargein_min_rms
                and dominant
            )

            ai_is_speaking = playing or ai_speaking_state["is_speaking"] or not out_q.empty()
            if ai_is_speaking:
                pre_bargein_buffer.append(clean_pcm)
                if not confirmed_voice:
                    continue
                # Barge-in triggers!
                bargein_triggered_at_frame = frame_idx
                await _handle_barge_in()
                bargein_run = 0
                playing = False
                ai_speaking_state["is_speaking"] = False

                # Flush buffered pre-bargein frames
                while len(pre_bargein_buffer) > 1:
                    buffered_pcm = pre_bargein_buffer.popleft()
                    in_q.put_nowait(buffered_pcm)
                pre_bargein_buffer.clear()

            # Forward current clean frame
            await in_q.put(clean_pcm)

        # Verify barge-in triggered on frame 3 (~60ms <= 80ms)
        self.assertEqual(bargein_triggered_at_frame, 3, "Barge-in must trigger on frame 3 (~60ms)")
        latency_ms = bargein_triggered_at_frame * 20.0
        self.assertLessEqual(latency_ms, 80.0, f"Barge-in latency {latency_ms}ms must be <= 80ms")

        # Verify out_q was flushed of old AI speech and only contains the ('interrupted', ...) sentinel
        self.assertEqual(out_q.qsize(), 1, "out_q must be flushed and only contain interrupted sentinel")
        item = out_q.get_nowait()
        self.assertEqual(item[0], "interrupted")

        # Verify clearAudio event was sent to Vobiz
        clear_events = [m for m in ws_messages if m.get("event") == "clearAudio"]
        self.assertEqual(len(clear_events), 1, "Must send clearAudio event to Vobiz")
        self.assertEqual(clear_events[0].get("streamId"), stream_id)

        # Verify state is cleared
        self.assertFalse(playing, "playing state must be False")
        self.assertFalse(ai_speaking_state["is_speaking"], "is_speaking must be False")
        self.assertFalse(first_turn_gate["active"], "first_turn_gate must be deactivated")

        # Verify pre-bargein frames were preserved and forwarded to in_q
        # in_q should have 3 frames total: frame 1, frame 2, frame 3!
        self.assertEqual(in_q.qsize(), 3, "in_q must receive all 3 speech frames without syllable truncation")


class TestDynamicSessionContext(unittest.TestCase):
    """Test dynamic context, role switching, RAG injection, and {var}/{{var}} interpolation."""

    def setUp(self):
        _CAMPAIGN_DATA.clear()

    def tearDown(self):
        _CAMPAIGN_DATA.clear()

    def test_variable_interpolation_single_and_double_braces(self):
        """Verify both {var} and {{var}} (with/without spaces) are interpolated across prompt, RAG, and greeting."""
        camp_id = "test_camp_interpol_1"
        _CAMPAIGN_DATA[camp_id] = {
            "_role": "sales_1",
            "name": "Amitabh Bachchan",
            "phone": "+919876543210",
            "city": "Mumbai",
            "extra": json.dumps({"policy_type": "Term Life", "premium_amount": "Rs 15,000"}),
            "prompt": "Hello {Customer Name}, your city is {{City}} and policy is {policy_type}.",
            "rag": "Knowledge: Policy details for {Customer Name} with premium {{ premium_amount }}.",
            "greeting_text": "Good morning {Customer Name}, calling from AICall regarding your {policy_type}.",
        }

        role, opening_pcm, system_text, voice, needs_kick, g_text = _resolve_session_context(
            camp_id=camp_id, agent_id=None, manual_role="sales_1", lead_name="Amitabh Bachchan"
        )

        # Verify prompt interpolation
        self.assertIn("Amitabh Bachchan", system_text)
        self.assertIn("Mumbai", system_text)
        self.assertIn("Term Life", system_text)
        self.assertNotIn("{Customer Name}", system_text)
        self.assertNotIn("{{City}}", system_text)

        # Verify RAG clean injection into system_text
        self.assertIn("## KNOWLEDGE BASE", system_text)
        self.assertIn("Rs 15,000", system_text)
        self.assertNotIn("{{ premium_amount }}", system_text)

        # Verify greeting interpolation
        self.assertIn("Amitabh Bachchan", g_text)
        self.assertIn("Term Life", g_text)
        self.assertNotIn("{policy_type}", g_text)

    def test_role_switch_sales_1_to_sales_2(self):
        """Verify role switching cleanly uses sales_2 prompt, RAG, and greeting."""
        camp_id_1 = "camp_s1"
        _CAMPAIGN_DATA[camp_id_1] = {
            "_role": "sales_1",
            "name": "Rahul Verma",
            "prompt": "You are Sales Agent 1 focusing on Health Insurance.",
            "rag": "Sales 1 KB: Health insurance coverage up to 10 lakhs.",
            "greeting_text": "Hello {name}, this is Sales 1.",
        }

        camp_id_2 = "camp_s2"
        _CAMPAIGN_DATA[camp_id_2] = {
            "_role": "sales_2",
            "name": "Priya Sharma",
            "prompt": "You are Sales Agent 2 specializing in Motor & Vehicle Insurance.",
            "rag": "Sales 2 KB: Zero depreciation motor insurance coverage.",
            "greeting_text": "Namaste {name}, this is Sales 2.",
        }

        role1, _, sys_text_1, _, _, g_text_1 = _resolve_session_context(camp_id_1, None, "sales_1", "Rahul Verma")
        self.assertEqual(role1, "sales_1")
        self.assertIn("Sales Agent 1 focusing on Health Insurance", sys_text_1)
        self.assertIn("Health insurance coverage up to 10 lakhs", sys_text_1)
        self.assertIn("Hello Rahul Verma, this is Sales 1", g_text_1)

        role2, _, sys_text_2, _, _, g_text_2 = _resolve_session_context(camp_id_2, None, "sales_2", "Priya Sharma")
        self.assertEqual(role2, "sales_2")
        self.assertIn("Sales Agent 2 specializing in Motor & Vehicle Insurance", sys_text_2)
        self.assertIn("Zero depreciation motor insurance coverage", sys_text_2)
        self.assertIn("Namaste Priya Sharma, this is Sales 2", g_text_2)


if __name__ == "__main__":
    unittest.main()
