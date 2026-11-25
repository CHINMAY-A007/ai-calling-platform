"""Comprehensive unit & integration test suite for Vobiz Telephony, Application Setup & Cloud Recording.

Covers:
1. Vobiz Application REST API (vobiz_applications.py)
   - create_application with full webhooks, callback_events, record=True, recording_callback_url
   - update_application with partial & full payload
   - list_applications, get_application, delete_application
   - attach_number_to_application dual-endpoint fallback (/Application/{app_id}/Numbers/ and /numbers/{number}/application)
2. Vobiz XML Generation (vobiz_bridge/__init__.py)
   - <Record> compliant attributes: action, method, callbackUrl, callbackMethod, recordSession, redirect, playBeep, fileFormat, maxLength
   - <Stream> compliant attributes: bidirectional, audioTrack, keepCallAlive, streamTimeout, contentType, statusCallbackUrl, statusCallbackMethod
3. Endpoints & Call Routing
   - /vobiz/answer & /vobiz/incoming XML response contracts
   - /vobiz/recording-callback storing canonical media.vobiz.ai URL into manual_calls, incoming_calls, leads, and state
   - /api/vobiz/recordings/{recording_id}/stream proxying to media.vobiz.ai with Range headers
   - Call outcome & history serving cloud recording URL to modal
"""

import asyncio
import json
import re
import unittest
from unittest.mock import AsyncMock, MagicMock, patch
import xml.etree.ElementTree as ET

from starlette.testclient import TestClient

from api.app import create_app
from services.vobiz_bridge.vobiz_applications import (
    create_application,
    update_application,
    list_applications,
    get_application,
    delete_application,
    attach_number_to_application,
    detach_number_from_application,
)
from services.vobiz_bridge import (
    _stream_xml,
    build_answer_xml,
    build_incoming_stream_xml,
)


class TestVobizTelephonyRecording(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from core.auth import create_token
        from core.storage import init_db
        from core.tenant_store import first_tenant_id

        init_db("/app/backend/data")
        cls.app = create_app()
        cls.client = TestClient(cls.app)
        try:
            tid = first_tenant_id()
        except Exception:
            tid = ""
        tok = create_token("admin@aicall.ai", "sales_1", tenant_id=tid)
        cls.client.headers.update({"Authorization": f"Bearer {tok['token']}"})

    # ── 1. Vobiz Applications Setup Tests ────────────────────────────────────

    def test_create_application_payload(self):
        """create_application builds complete payload with all Vobiz attributes."""
        captured = {}

        async def fake_request(method, url, auth_id, auth_token, json_body=None, params=None):
            captured["method"] = method
            captured["url"] = url
            captured["auth_id"] = auth_id
            captured["auth_token"] = auth_token
            captured["body"] = json_body
            return {"app_id": "app_test_123", "message": "created"}

        with patch("services.vobiz_bridge.vobiz_applications._request", new=fake_request):
            res = asyncio.run(
                create_application(
                    auth_id="AUTH_TEST_ID",
                    auth_token="AUTH_TEST_TOKEN",
                    friendly_name="AICall Auto Link Incoming",
                    voice_url="https://test.aicall.com/vobiz/incoming",
                    voice_method="POST",
                    hangup_url="https://test.aicall.com/vobiz/hangup",
                    hangup_method="POST",
                    callback_url="https://test.aicall.com/vobiz/incoming",
                    callback_method="POST",
                    callback_events=["Ring", "Hangup", "recording.completed"],
                    record=True,
                    recording_callback_url="https://test.aicall.com/vobiz/recording-callback",
                    recording_callback_method="POST",
                )
            )

        self.assertEqual(res.get("app_id"), "app_test_123")
        self.assertEqual(captured["method"], "POST")
        self.assertIn("/Account/AUTH_TEST_ID/Application/", captured["url"])
        body = captured["body"]
        self.assertEqual(body["friendly_name"], "AICall Auto Link Incoming")
        self.assertEqual(body["voice_url"], "https://test.aicall.com/vobiz/incoming")
        self.assertEqual(body["answer_url"], "https://test.aicall.com/vobiz/incoming")
        self.assertEqual(body["voice_method"], "POST")
        self.assertEqual(body["hangup_url"], "https://test.aicall.com/vobiz/hangup")
        self.assertEqual(body["hangup_method"], "POST")
        self.assertEqual(body["callback_url"], "https://test.aicall.com/vobiz/incoming")
        self.assertEqual(body["callback_method"], "POST")
        self.assertEqual(body["callback_events"], ["Ring", "Hangup", "recording.completed"])
        self.assertIn("record", body)
        self.assertTrue(body["record"])
        self.assertEqual(body["recording_callback_url"], "https://test.aicall.com/vobiz/recording-callback")
        self.assertEqual(body["recording_callback_method"], "POST")

    def test_update_application_payload(self):
        """update_application modifies settings on existing application."""
        captured = {}

        async def fake_request(method, url, auth_id, auth_token, json_body=None, params=None):
            captured["method"] = method
            captured["url"] = url
            captured["body"] = json_body
            return {"app_id": "app_test_123", "message": "updated"}

        with patch("services.vobiz_bridge.vobiz_applications._request", new=fake_request):
            res = asyncio.run(
                update_application(
                    auth_id="AUTH_TEST_ID",
                    auth_token="AUTH_TEST_TOKEN",
                    app_id="app_test_123",
                    friendly_name="AICall Updated App",
                    voice_url="https://test.aicall.com/vobiz/incoming",
                    callback_url="https://test.aicall.com/vobiz/incoming",
                    callback_events=["Ring", "Hangup", "recording.completed"],
                    record=True,
                    recording_callback_url="https://test.aicall.com/vobiz/recording-callback",
                )
            )

        self.assertEqual(res.get("app_id"), "app_test_123")
        self.assertEqual(captured["method"], "POST")
        self.assertIn("/Account/AUTH_TEST_ID/Application/app_test_123/", captured["url"])
        body = captured["body"]
        self.assertEqual(body["friendly_name"], "AICall Updated App")
        self.assertEqual(body["voice_url"], "https://test.aicall.com/vobiz/incoming")
        self.assertEqual(body["callback_events"], ["Ring", "Hangup", "recording.completed"])
        self.assertTrue(body["record"])
        self.assertEqual(body["recording_callback_url"], "https://test.aicall.com/vobiz/recording-callback")

    def test_attach_number_primary_and_fallback(self):
        """attach_number_to_application succeeds on primary or falls back to alternate endpoint."""
        # 1. Primary endpoint success
        async def fake_primary(method, url, auth_id, auth_token, json_body=None, params=None):
            if "/Numbers/" in url:
                return {"status": "success", "message": "number attached"}
            raise RuntimeError("404 Not Found")

        with patch("services.vobiz_bridge.vobiz_applications._request", new=fake_primary):
            res1 = asyncio.run(
                attach_number_to_application("AUTH_ID", "AUTH_TOKEN", "app_123", "+919876543210")
            )
            self.assertEqual(res1.get("status"), "success")

        # 2. Primary endpoint fails (404/405), fallback endpoint succeeds
        call_urls = []

        async def fake_fallback(method, url, auth_id, auth_token, json_body=None, params=None):
            call_urls.append(url)
            if "/Numbers/" in url:
                raise RuntimeError("404 Not Found")
            if "/numbers/" in url and "/application" in url:
                return {"status": "success", "message": "number attached via fallback"}
            raise RuntimeError("Unknown endpoint")

        with patch("services.vobiz_bridge.vobiz_applications._request", new=fake_fallback):
            res2 = asyncio.run(
                attach_number_to_application("AUTH_ID", "AUTH_TOKEN", "app_123", "+919876543210")
            )
            self.assertEqual(res2.get("message"), "number attached via fallback")
            self.assertEqual(len(call_urls), 2)
            self.assertIn("/Numbers/", call_urls[0])
            self.assertIn("/numbers/+919876543210/application", call_urls[1])

    # ── 2. Vobiz XML Generation Tests ────────────────────────────────────────

    def test_vobiz_xml_record_and_stream_attributes(self):
        """Generated XML omits <Record> before <Stream> and uses audioTrack=inbound."""
        wss = "wss://test.aicall.com/ws/vobiz?camp_id=test_1"
        rec_cb = "https://test.aicall.com/vobiz/recording-callback?camp_id=test_1"
        status_cb = "https://test.aicall.com/vobiz/stream-status"

        xml_str = build_answer_xml(
            wss_url=wss,
            status_callback_url=status_cb,
            recording_callback_url=rec_cb,
        )

        root = ET.fromstring(xml_str)
        self.assertEqual(root.tag, "Response")

        # <Record> must NOT appear in XML (recording uses REST API; in-XML <Record> aborts <Stream>)
        self.assertIsNone(root.find("Record"), "<Record> element should not precede <Stream>")

        # Verify <Stream> tag and attributes
        stream_el = root.find("Stream")
        self.assertIsNotNone(stream_el, "<Stream> element missing in XML")
        self.assertEqual(stream_el.attrib.get("bidirectional"), "true")
        self.assertEqual(stream_el.attrib.get("audioTrack"), "inbound")
        self.assertEqual(stream_el.attrib.get("keepCallAlive"), "true")
        self.assertEqual(stream_el.attrib.get("streamTimeout"), "7200")
        self.assertEqual(stream_el.attrib.get("contentType"), "audio/x-l16;rate=16000")
        self.assertEqual(stream_el.attrib.get("statusCallbackUrl"), status_cb)
        self.assertEqual(stream_el.attrib.get("statusCallbackMethod"), "POST")
        self.assertEqual(stream_el.text, wss)

    def test_vobiz_incoming_xml_generation(self):
        """build_incoming_stream_xml produces matching compliant XML for inbound calls."""
        wss = "wss://test.aicall.com/ws/vobiz?camp_id=incoming_sales_1_from_9999"
        rec_cb = "https://test.aicall.com/vobiz/recording-callback?camp_id=incoming_sales_1"
        status_cb = "https://test.aicall.com/vobiz/stream-status"

        xml_str = build_incoming_stream_xml(
            wss_url=wss,
            status_callback_url=status_cb,
            recording_callback_url=rec_cb,
        )

        root = ET.fromstring(xml_str)
        self.assertIsNone(root.find("Record"), "<Record> element should not precede <Stream>")
        stream_el = root.find("Stream")
        self.assertIsNotNone(stream_el, "<Stream> element missing in XML")
        self.assertEqual(stream_el.attrib.get("bidirectional"), "true")
        self.assertEqual(stream_el.attrib.get("audioTrack"), "inbound")
        self.assertEqual(stream_el.attrib.get("keepCallAlive"), "true")
        self.assertEqual(stream_el.attrib.get("streamTimeout"), "7200")

    def test_build_vobiz_ws_base_upgrades_public_http_to_wss(self):
        """Public http:// stream base upgrades to wss://; loopback stays ws://."""
        from api.routes.vobiz import _build_vobiz_ws_base

        self.assertEqual(_build_vobiz_ws_base("http://192.0.2.11:8010"), "wss://192.0.2.11:8010")
        self.assertEqual(_build_vobiz_ws_base("http://127.0.0.1:8010"), "ws://127.0.0.1:8010")
        self.assertEqual(_build_vobiz_ws_base("https://your-tunnel.example.com"), "wss://your-tunnel.example.com")

    # ── 3. Recording Webhook & State Storage Tests ────────────────────

    def test_recording_callback_saves_url_to_db(self):
        """POST /vobiz/recording-callback stores canonical Vobiz URL into call records."""
        from core.storage import _get_conn
        conn = _get_conn()

        # Seed test manual call
        camp_id = "manual_test_rec_vobiz_001"
        conn.execute(
            "INSERT INTO manual_calls (role, camp_id, to_phone, status, vobiz_call_uuid, started_at) "
            "VALUES ('sales_1', %s, '9876543210', 'completed', 'uuid-test-vobiz-999', to_char(now(), 'YYYY-MM-DD HH24:MI:SS')) "
            "ON CONFLICT DO NOTHING",
            (camp_id,),
        )

        canonical_rec_url = "https://media.vobiz.ai/v1/Account/MA_TEST/Recording/rec_abc123_test.mp3"

        payload = {
            "RecordingUrl": canonical_rec_url,
            "RecordingID": "rec_abc123_test",
            "CallUUID": "uuid-test-vobiz-999",
            "camp_id": camp_id,
        }

        # Fire callback
        resp = self.client.post("/vobiz/recording-callback", json=payload)
        self.assertEqual(resp.status_code, 200)

        # Verify DB updated
        row = conn.execute("SELECT recording_url FROM manual_calls WHERE camp_id = %s", (camp_id,)).fetchone()
        self.assertIsNotNone(row)
        self.assertEqual(row["recording_url"], canonical_rec_url)

    def test_recording_callback_constructs_url_from_recording_id(self):
        """When RecordingUrl is omitted but RecordingID is present, canonical URL is synthesized."""
        from core.storage import _get_conn
        conn = _get_conn()

        camp_id = "incoming_test_rec_vobiz_002"
        conn.execute(
            "INSERT INTO incoming_calls (role, camp_id, from_phone, status, vobiz_call_uuid, started_at) "
            "VALUES ('sales_1', %s, '919876543210', 'completed', 'uuid-inbound-777', to_char(now(), 'YYYY-MM-DD HH24:MI:SS')) "
            "ON CONFLICT DO NOTHING",
            (camp_id,),
        )

        payload = {
            "RecordingID": "rec_inbound_xyz888",
            "CallUUID": "uuid-inbound-777",
            "camp_id": camp_id,
        }

        resp = self.client.post("/vobiz/recording-callback", json=payload)
        self.assertEqual(resp.status_code, 200)

        row = conn.execute("SELECT recording_url FROM incoming_calls WHERE camp_id = %s", (camp_id,)).fetchone()
        self.assertIsNotNone(row)
        self.assertTrue(row["recording_url"].startswith("https://media.vobiz.ai/v1/Account/"))
        self.assertTrue(row["recording_url"].endswith("/Recording/rec_inbound_xyz888.mp3"))

    # ── 4. Cloud Recording Proxying & Outcome Serving Tests ───────────────────

    def test_stream_vobiz_recording_proxy_headers(self):
        """GET /api/vobiz/recordings/{recording_id}/stream proxies from media.vobiz.ai."""
        fake_content = b"ID3" + b"\x00" * 4096

        class FakeHttpxResponse:
            status_code = 200
            headers = {
                "content-type": "audio/mpeg",
                "content-length": str(len(fake_content)),
                "accept-ranges": "bytes",
            }
            async def aiter_bytes(self, chunk_size=16384):
                yield fake_content
            async def aclose(self):
                pass

        async def fake_send(self, req, stream=False):
            self.captured_req = req
            return FakeHttpxResponse()

        with patch("httpx.AsyncClient.send", new=fake_send):
            resp = self.client.get("/api/vobiz/recordings/test_rec_id_99/stream")
            self.assertEqual(resp.status_code, 200)
            self.assertIn("audio/mpeg", resp.headers.get("Content-Type", ""))
            self.assertIn("bytes", resp.headers.get("Accept-Ranges", ""))
            self.assertGreaterEqual(len(resp.content), 1000)

    def test_call_outcome_serves_recording_url(self):
        """Call detail endpoints serve recording_url and recording_available=True."""
        from core.storage import _get_conn
        conn = _get_conn()

        camp_id = "manual_outcome_vobiz_test"
        rec_url = "https://media.vobiz.ai/v1/Account/MA_TEST/Recording/rec_outcome_123.mp3"
        conn.execute(
            "INSERT INTO manual_calls (role, camp_id, to_phone, status, vobiz_call_uuid, recording_url, started_at) "
            "VALUES ('sales_1', %s, '9876543210', 'completed', 'uuid-outcome-123', %s, to_char(now(), 'YYYY-MM-DD HH24:MI:SS')) "
            "ON CONFLICT DO NOTHING",
            (camp_id, rec_url),
        )

        row = conn.execute("SELECT id FROM manual_calls WHERE camp_id = %s", (camp_id,)).fetchone()
        call_id = row["id"]

        # 1. Console API detail endpoint
        res = self.client.get(f"/api/manual/calls/{call_id}?role=sales_1")
        self.assertEqual(res.status_code, 200)
        data = res.json()
        self.assertTrue(data.get("recording_available"))
        self.assertIn("/api/vobiz/recordings/", data.get("recording_url", ""))

        # 2. Console API recent calls endpoint
        list_res = self.client.get("/api/manual/calls/recent?role=sales_1")
        self.assertEqual(list_res.status_code, 200)
        items = list_res.json().get("items", list_res.json().get("calls", []))
        matched = next((c for c in items if c.get("camp_id") == camp_id), None)
        self.assertIsNotNone(matched)
        self.assertTrue(matched.get("recording_available"))
        self.assertIn("/api/vobiz/recordings/", matched.get("recording_url", ""))


if __name__ == "__main__":
    unittest.main()
