"""Verification script for Voice Settings and Call Outcome pipeline."""

import hashlib
import json
import urllib.request

print("==================================================")
print("AICALL CALLING PLATFORM: LIVE ENDPOINT VERIFICATION")
print("==================================================")

# 1. GET /api/settings/voices
req1 = urllib.request.urlopen("http://localhost:8000/api/settings/voices")
d1 = json.loads(req1.read())
print("[TEST 1] GET /api/settings/voices:")
print(f"  Status: {req1.status}")
print(f"  Voices count: {len(d1['voices'])}")
print(f"  Supported count: {d1['supported_count']}")
print(f"  Stale: {d1['stale']}")
print(f"  Selected voice: {d1['selected']}")
assert len(d1["voices"]) == 30 and d1["supported_count"] == 30 and d1["stale"] is False

# 2. GET /api/settings/voice-samples/{voice_id}/play
req2 = urllib.request.urlopen("http://localhost:8000/api/settings/voice-samples/Zephyr/play")
print("[TEST 2] GET /api/settings/voice-samples/Zephyr/play:")
print(f"  Status: {req2.status}")
print(f"  Content-Type: {req2.headers.get('Content-Type')}")
bytes_len = len(req2.read())
print(f"  Bytes streamed: {bytes_len}")
assert req2.status == 200 and "audio/wav" in req2.headers.get("Content-Type") and bytes_len > 10000

# 3. POST /api/settings/voice
data_v = json.dumps({"voice": "Leda"}).encode()
req3 = urllib.request.Request(
    "http://localhost:8000/api/settings/voice",
    data=data_v,
    headers={"Content-Type": "application/json"},
)
res3 = urllib.request.urlopen(req3)
d3 = json.loads(res3.read())
print("[TEST 3] POST /api/settings/voice (Leda):")
print(f"  Status: {res3.status}, Response: {d3}")
from core.storage import get_app_setting

print(f"  DB app_settings.live_voice: {get_app_setting('live_voice')}")
assert d3["selected"] == "Leda" and get_app_setting("live_voice") == "Leda"

# Reset back to Zephyr
urllib.request.urlopen(
    urllib.request.Request(
        "http://localhost:8000/api/settings/voice",
        data=json.dumps({"voice": "Zephyr"}).encode(),
        headers={"Content-Type": "application/json"},
    )
)

# 4. POST /api/settings/voice-sample-text
sample_txt = "Hello, thank you for calling AICall AI. I am here to assist you with your inquiry. How can I help you today?"
req4 = urllib.request.Request(
    "http://localhost:8000/api/settings/voice-sample-text",
    data=json.dumps({"text": sample_txt}).encode(),
    headers={"Content-Type": "application/json"},
)
res4 = urllib.request.urlopen(req4)
d4 = json.loads(res4.read())
print("[TEST 4] POST /api/settings/voice-sample-text:")
print(f"  Status: {res4.status}, text_hash: {d4['text_hash']}")
assert d4["text_hash"] == hashlib.sha256(sample_txt.strip().encode("utf-8")).hexdigest()

# 5. POST /api/settings/voices/refresh
req5 = urllib.request.Request(
    "http://localhost:8000/api/settings/voices/refresh",
    data=b"{}",
    headers={"Content-Type": "application/json"},
)
res5 = urllib.request.urlopen(req5)
d5 = json.loads(res5.read())
print("[TEST 5] POST /api/settings/voices/refresh:")
print(f"  Status: {res5.status}, Response: {d5}")
assert d5["status"] == "ok"

# 6. GET /api/calls/m5400?role=sales_1
req6 = urllib.request.urlopen("http://localhost:8000/api/calls/m5400?role=sales_1")
d6 = json.loads(req6.read())
print("[TEST 6] GET /api/calls/m5400?role=sales_1:")
print(f"  id: {d6.get('id')}")
print(f"  qa_rating (1-5): {d6.get('qa_rating')}")
print(f"  qa_rating_basis: {d6.get('qa_rating_basis')}")
print(f"  share_of_voice: {d6.get('share_of_voice')}")
print(f"  suggested_action: {d6.get('suggested_action')}")
print(f"  emotion: {d6.get('emotion')}")
print(f"  recommended_actions count: {len(d6.get('recommended_actions', []))}")
print(f"  transcript_lines count: {len(d6.get('transcript_lines', []))}")
for key in [
    "share_of_voice",
    "suggested_action",
    "emotion",
    "qa_rating",
    "qa_rating_basis",
    "recommended_actions",
    "transcript_lines",
]:
    assert key in d6, f"Missing {key} in /api/calls/m5400"

# 7. GET /api/manual/calls/5400?role=sales_1
req7 = urllib.request.urlopen("http://localhost:8000/api/manual/calls/5400?role=sales_1")
d7 = json.loads(req7.read())
print("[TEST 7] GET /api/manual/calls/5400?role=sales_1:")
print(f"  id: {d7.get('id')}")
print(f"  qa_rating: {d7.get('qa_rating')}")
print(f"  share_of_voice: {d7.get('share_of_voice')}")
print(f"  suggested_action: {d7.get('suggested_action')}")
print(f"  emotion: {d7.get('emotion')}")
print(f"  recommended_actions: {d7.get('recommended_actions')}")
for key in [
    "share_of_voice",
    "suggested_action",
    "emotion",
    "qa_rating",
    "qa_rating_basis",
    "recommended_actions",
    "transcript_lines",
]:
    assert key in d7, f"Missing {key} in /api/manual/calls/5400"

# 8. GET /api/manual/calls/m5400?role=sales_1
req8 = urllib.request.urlopen("http://localhost:8000/api/manual/calls/m5400?role=sales_1")
d8 = json.loads(req8.read())
print("[TEST 8] GET /api/manual/calls/m5400?role=sales_1:")
print(f"  id: {d8.get('id')}, qa_rating: {d8.get('qa_rating')}")

# 9. GET /api/calls/5400?role=sales_1
req9 = urllib.request.urlopen("http://localhost:8000/api/calls/5400?role=sales_1")
d9 = json.loads(req9.read())
print("[TEST 9] GET /api/calls/5400?role=sales_1:")
print(f"  id: {d9.get('id')}, qa_rating: {d9.get('qa_rating')}")

print("==================================================")
print("ALL 9 LIVE ENDPOINT CHECKS PASSED PERFECTLY!")
print("==================================================")
