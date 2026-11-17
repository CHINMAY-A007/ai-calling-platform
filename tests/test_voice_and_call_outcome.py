"""Test suite verifying Voice Settings playback and Call Outcome enrichment pipeline."""

import hashlib
import json
import unittest
from starlette.testclient import TestClient

from api.app import create_app
from core.storage import get_app_setting, set_live_voice, set_voice_sample_text


class TestVoiceAndCallOutcome(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app()
        cls.client = TestClient(cls.app)

    # ── Checklist Item 1: Voice Settings Verification ───────────────────────────

    def test_get_settings_voices(self):
        """GET /api/settings/voices returns 30 voices, supported_count=30, stale=False."""
        res = self.client.get("/api/settings/voices")
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()
        self.assertEqual(len(data["voices"]), 30)
        self.assertEqual(data["supported_count"], 30)
        self.assertFalse(data["stale"])
        self.assertIn("selected", data)
        self.assertIn("text", data)
        self.assertIn("text_hash", data)

    def test_get_voice_samples_play_stream(self):
        """GET /api/settings/voice-samples/{voice_id}/play streams WAV audio clips."""
        for voice_id in ["Zephyr", "Aoede", "Charon", "Puck", "Kore"]:
            res = self.client.get(f"/api/settings/voice-samples/{voice_id}/play")
            self.assertEqual(res.status_code, 200, f"Failed playing sample for {voice_id}")
            self.assertIn("audio/wav", res.headers.get("Content-Type", ""))
            self.assertGreater(len(res.content), 10000)

    def test_post_settings_voice_updates_db(self):
        """POST /api/settings/voice selects a voice and updates app_settings.live_voice."""
        res1 = self.client.post("/api/settings/voice", json={"voice": "Aoede"})
        self.assertEqual(res1.status_code, 200)
        self.assertEqual(res1.json(), {"status": "ok", "selected": "Aoede"})
        self.assertEqual(get_app_setting("live_voice"), "Aoede")

        res2 = self.client.post("/api/settings/voice", json={"voice": "Zephyr"})
        self.assertEqual(res2.status_code, 200)
        self.assertEqual(res2.json(), {"status": "ok", "selected": "Zephyr"})
        self.assertEqual(get_app_setting("live_voice"), "Zephyr")

    def test_post_settings_voice_sample_text_hash(self):
        """POST /api/settings/voice-sample-text updates sample text and generates SHA256 hash."""
        test_text = "Hello, thank you for calling AICall AI. I am here to assist you with your inquiry. How can I help you today?"
        expected_hash = hashlib.sha256(test_text.strip().encode("utf-8")).hexdigest()

        res = self.client.post("/api/settings/voice-sample-text", json={"text": test_text})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "ok")
        self.assertEqual(data["text_hash"], expected_hash)
        self.assertEqual(get_app_setting("voice_sample_text_hash"), expected_hash)

    def test_post_settings_voices_refresh(self):
        """POST /api/settings/voices/refresh triggers catalogue probe."""
        res = self.client.post("/api/settings/voices/refresh", json={})
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertEqual(data["status"], "ok")
        self.assertIn("Re-recording all voices", data["message"])

    # ── Checklist Item 2: Call Outcome Pipeline Verification ───────────────────

    def test_api_call_detail_enrichment(self):
        """Check GET /api/calls/{call_id} and ensure all 7 required enrichment fields are present."""
        list_res = self.client.get("/api/calls?role=sales_1")
        self.assertEqual(list_res.status_code, 200)
        calls = list_res.json().get("calls", [])
        self.assertGreater(len(calls), 0, "No calls available in test dataset")

        call_id = calls[0]["id"]
        res = self.client.get(f"/api/calls/{call_id}?role=sales_1")
        self.assertEqual(res.status_code, 200, res.text)
        data = res.json()

        # 1. share_of_voice object ({assistant_pct, prospect_pct, assistant_sec, prospect_sec, basis})
        self.assertIn("share_of_voice", data)
        sov = data["share_of_voice"]
        self.assertIsInstance(sov, dict)
        self.assertIn("assistant_pct", sov)
        self.assertIn("prospect_pct", sov)
        self.assertIn("assistant_sec", sov)
        self.assertIn("prospect_sec", sov)
        self.assertIn("basis", sov)

        # 2. suggested_action dict ({label, text})
        self.assertIn("suggested_action", data)
        sa = data["suggested_action"]
        self.assertIsInstance(sa, dict)
        self.assertTrue(bool(sa.get("label")))
        self.assertTrue(bool(sa.get("text")))

        # 3. emotion dict ({label, confidence, rationale})
        self.assertIn("emotion", data)
        emo = data["emotion"]
        self.assertIsInstance(emo, dict)
        self.assertTrue(bool(emo.get("label")))
        self.assertGreaterEqual(float(emo.get("confidence", 0)), 0.0)
        self.assertLessEqual(float(emo.get("confidence", 0)), 1.0)
        self.assertTrue(bool(emo.get("rationale")))

        # 4. qa_rating (1-5)
        self.assertIn("qa_rating", data)
        self.assertIsInstance(data["qa_rating"], int)
        self.assertGreaterEqual(data["qa_rating"], 1)
        self.assertLessEqual(data["qa_rating"], 5)

        # 5. qa_rating_basis
        self.assertIn("qa_rating_basis", data)
        self.assertIsInstance(data["qa_rating_basis"], str)
        self.assertGreater(len(data["qa_rating_basis"]), 0)

        # 6. recommended_actions (list of strings)
        self.assertIn("recommended_actions", data)
        self.assertIsInstance(data["recommended_actions"], list)
        self.assertGreater(len(data["recommended_actions"]), 0)
        self.assertTrue(all(isinstance(x, str) for x in data["recommended_actions"]))

        # 7. transcript_lines (list of turns)
        self.assertIn("transcript_lines", data)
        self.assertIsInstance(data["transcript_lines"], list)
        for line in data["transcript_lines"]:
            self.assertIsInstance(line, dict)
            self.assertIn(line["speaker"], ("assistant", "prospect"))
            self.assertIn("text", line)

    def test_api_manual_call_detail_enrichment(self):
        """Check GET /api/manual/calls/{call_id} and ensure all 7 required enrichment fields are present."""
        from core.storage import _get_conn
        from core.tenancy import set_context
        from core.tenant_store import first_tenant_id

        tid = first_tenant_id()
        set_context(tid, {"tenant_id": tid})
        conn = _get_conn()
        row = conn.execute("SELECT id, role FROM manual_calls ORDER BY id DESC LIMIT 1").fetchone()
        self.assertIsNotNone(row, "No manual_calls in test database")

        call_id = row["id"]
        role = row["role"]

        for test_id in (str(call_id), f"m{call_id}"):
            res = self.client.get(f"/api/manual/calls/{test_id}?role={role}")
            self.assertEqual(res.status_code, 200, res.text)
            data = res.json()

            self.assertIn("share_of_voice", data)
            self.assertIn("assistant_pct", data["share_of_voice"])
            self.assertIn("suggested_action", data)
            self.assertIn("label", data["suggested_action"])
            self.assertIn("text", data["suggested_action"])
            self.assertIn("emotion", data)
            self.assertIn("label", data["emotion"])
            self.assertIn("confidence", data["emotion"])
            self.assertIn("rationale", data["emotion"])
            self.assertIn("qa_rating", data)
            self.assertGreaterEqual(data["qa_rating"], 1)
            self.assertLessEqual(data["qa_rating"], 5)
            self.assertIn("qa_rating_basis", data)
            self.assertIn("recommended_actions", data)
            self.assertIsInstance(data["recommended_actions"], list)
            self.assertIn("transcript_lines", data)
            self.assertIsInstance(data["transcript_lines"], list)


if __name__ == "__main__":
    unittest.main()
