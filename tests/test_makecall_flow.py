"""Comprehensive Make a Call & Dialing Flow Contracts Test Suite."""

import json
import time
import urllib.request
import urllib.error

BASE_URL = "http://127.0.0.1:8000"


def req(path, method="GET", body=None, headers=None):
    url = f"{BASE_URL}{path}"
    h = {"User-Agent": "MakeCall-Tester/1.0"}
    if headers:
        h.update(headers)
    data = None
    if body is not None:
        h["Content-Type"] = "application/json"
        data = json.dumps(body).encode("utf-8")
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    try:
        with urllib.request.urlopen(r, timeout=10.0) as resp:
            content = resp.read().decode("utf-8")
            try:
                return resp.status, json.loads(content)
            except Exception:
                return resp.status, content
    except urllib.error.HTTPError as e:
        content = e.read().decode("utf-8")
        try:
            return e.code, json.loads(content)
        except Exception:
            return e.code, content
    except Exception as exc:
        return 0, str(exc)


def test_makecall_contracts():
    print("=== Testing Make a Call Contracts ===")

    # 1. Dynamic Agent Variables
    status, res = req("/api/roles/sales_1/variables")
    assert status == 200, f"Expected 200, got {status}: {res}"
    base_keys = [v["key"] for v in res.get("base_variables", [])]
    assert "callee_name" in base_keys, f"callee_name missing: {base_keys}"
    assert "to" in base_keys, f"to missing: {base_keys}"
    assert "address" in base_keys, f"address missing: {base_keys}"
    print("[PASS] Dynamic Agent Variables - Base variables contract verified.")

    # 2. Dynamic Custom Variable Extraction
    # Save a prompt section with custom variables
    p_stat, p_res = req(
        "/api/tuning/prompt?role=sales_1",
        method="POST",
        body={"field": "system", "value": "Hello {{name}}, we have a property with {{budget}} and {{property_type}} in {{address}}."},
    )
    status2, res2 = req("/api/roles/sales_1/variables")
    assert status2 == 200
    custom_keys = [v["key"] for v in res2.get("custom_variables", [])]
    assert "budget" in custom_keys, f"budget missing in custom_keys: {custom_keys}"
    assert "property_type" in custom_keys, f"property_type missing in custom_keys: {custom_keys}"
    assert "address" not in custom_keys, f"address should not be in custom_keys: {custom_keys}"
    assert "name" not in custom_keys, f"name should not be in custom_keys: {custom_keys}"
    print("[PASS] Dynamic Custom Variable Extraction verified (extracted {{budget}} and {{property_type}}, ignored {{address}} and {{name}}).")

    # 3. Caller ID Validation
    # Short number
    s_short, r_short = req("/api/manual/call?role=sales_1", method="POST", body={"to": "+919876543210", "callee_name": "Lead", "from_number": "123"})
    assert s_short == 400, f"Expected 400 for short caller ID, got {s_short}: {r_short}"
    assert "not authorized" in str(r_short).lower()
    print("[PASS] Short Caller ID rejected with HTTP 400.")

    # Unauthorized 10-digit number (spoofed)
    s_unauth, r_unauth = req("/api/manual/call?role=sales_1", method="POST", body={"to": "+919876543210", "callee_name": "Lead", "from_number": "+19998887777"})
    assert s_unauth == 400, f"Expected 400 for unauthorized caller ID, got {s_unauth}: {r_unauth}"
    assert "not authorized" in str(r_unauth).lower()
    print("[PASS] Unauthorized Caller ID (+19998887777) rejected with HTTP 400.")

    # Authorized caller ID
    # Query configured numbers first
    s_nums, r_nums = req("/api/phone-numbers?role=sales_1")
    authorized_num = r_nums.get("numbers", ["+918000000014"])[0]
    # Place call with authorized number (might fail downstream at mock telephony if mock gateway, but must NOT fail with 400 unauthorized caller ID)
    s_auth, r_auth = req(
        "/api/manual/call?role=sales_1",
        method="POST",
        body={"to": "+919876543210", "from_number": authorized_num, "callee_name": "Test Lead", "address": "123 Test Ave"},
    )
    assert s_auth != 400, f"Authorized caller ID unexpectedly rejected with 400: {r_auth}"
    print(f"[PASS] Authorized Caller ID ({authorized_num}) accepted (status: {s_auth}).")

    # 4. Idempotency Key Handling
    # In request body
    key1 = f"test-body-idem-{int(time.time() * 1000)}"
    s_idem1, r_idem1 = req("/api/manual/call?role=sales_1", method="POST", body={"to": "+919876543210", "idempotency_key": key1})
    s_idem2, r_idem2 = req("/api/manual/call?role=sales_1", method="POST", body={"to": "+919876543210", "idempotency_key": key1})
    assert s_idem2 == 409, f"Expected 409 for duplicate body idempotency key, got {s_idem2}: {r_idem2}"
    print("[PASS] Duplicate body idempotency key rejected with HTTP 409 Conflict.")

    # In header
    key2 = f"test-hdr-idem-{int(time.time() * 1000)}"
    s_h1, r_h1 = req("/api/manual/call?role=sales_1", method="POST", headers={"Idempotency-Key": key2}, body={"to": "+919876543210"})
    s_h2, r_h2 = req("/api/manual/call?role=sales_1", method="POST", headers={"Idempotency-Key": key2}, body={"to": "+919876543210"})
    assert s_h2 == 409, f"Expected 409 for duplicate header idempotency key, got {s_h2}: {r_h2}"
    print("[PASS] Duplicate header Idempotency-Key rejected with HTTP 409 Conflict.")

    print("\nALL MAKE A CALL CONTRACTS PASSED PERFECTLY!")


if __name__ == "__main__":
    test_makecall_contracts()
