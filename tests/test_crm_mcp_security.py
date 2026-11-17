"""SSRF Defense, Connector Security, and Bidirectional Lead Sync Test Suite.

Verifies:
1. validate_safe_url blocks private RFC 1918, loopback, link-local, cloud metadata (169.254.169.254).
2. create_connector, test_connector, and sync_connector reject malicious internal URLs.
3. Bidirectional lead sync with valid mocked external endpoints (MCP Server & Client).
"""

import json
import os
import sys
import uuid
import httpx
from fastapi import HTTPException
from fastapi.testclient import TestClient

# Ensure backend root is on sys.path
sys.path.insert(0, "/app/backend")

from core.storage import init_db, _get_conn
from core.auth import create_token
from api.routes.mcp import validate_safe_url
from main import app

init_db("/app/backend/data")
client = TestClient(app)

auth_data = create_token("operator@aicall.ai", "sales_1")
TOKEN = auth_data["token"]
HEADERS = {"Authorization": f"Bearer {TOKEN}"}

PASSED = []
FAILED = []

def check(name: str, condition: bool, detail: str = ""):
    if condition:
        PASSED.append(name)
        print(f"  PASS: {name}")
    else:
        FAILED.append(name)
        print(f"  FAIL: {name} -> {detail}")

print("=== 1. Testing validate_safe_url SSRF Defense ===")

malicious_urls = [
    # Loopback
    ("http://127.0.0.1:8000/mcp", "127.0.0.1"),
    ("http://localhost:8000/mcp", "localhost"),
    ("http://127.0.0.2:9000", "127.0.0.2"),
    ("http://[::1]:8000", "::1"),
    ("http://0x7f000001:8000", "0x7f000001 (hex loopback)"),
    ("http://2130706433:8000", "2130706433 (dword loopback)"),
    ("http://0.0.0.0:8000", "0.0.0.0"),
    ("http://[::]:8000", "[::]"),
    # RFC 1918 Private
    ("http://10.0.0.1:8080/mcp", "10.0.0.1"),
    ("http://10.254.254.254", "10.254.254.254"),
    ("http://172.16.0.1:5000", "172.16.0.1"),
    ("http://172.31.255.255", "172.31.255.255"),
    ("http://192.168.1.1:8000", "192.168.1.1"),
    ("http://192.168.100.50", "192.168.100.50"),
    # Link Local & Cloud Metadata (AWS, Azure, GCP, Alibaba, Oracle, DigitalOcean)
    ("http://169.254.169.254/latest/meta-data", "169.254.169.254 (Cloud metadata)"),
    ("http://169.254.1.1", "169.254.1.1 (Link local)"),
    ("http://[fe80::1]", "[fe80::1] (IPv6 link local)"),
    ("http://metadata.google.internal/computeMetadata/v1/", "metadata.google.internal"),
    ("http://instance-data/latest/meta-data/", "instance-data"),
    ("http://metadata/meta-data", "metadata"),
    ("http://100.100.100.200/latest/meta-data", "100.100.100.200 (Alibaba metadata)"),
    ("http://100.64.0.1", "100.64.0.1 (Carrier-grade NAT)"),
    # Schemes
    ("ftp://127.0.0.1/resource", "ftp scheme"),
    ("file:///etc/passwd", "file scheme"),
    ("gopher://127.0.0.1:70", "gopher scheme"),
]

for url, label in malicious_urls:
    try:
        validate_safe_url(url)
        check(f"Block {label}", False, f"Expected exception for {url} but succeeded")
    except HTTPException as exc:
        check(f"Block {label}", exc.status_code == 400, f"Blocked with {exc.status_code}: {exc.detail}")
    except Exception as exc:
        check(f"Block {label}", False, f"Unexpected exception: {type(exc).__name__}: {exc}")

# Verify safe external URL passes
try:
    validate_safe_url("https://8.8.8.8/mcp")
    check("Allow valid public IP URL (8.8.8.8)", True)
except Exception as exc:
    check("Allow valid public IP URL (8.8.8.8)", False, str(exc))

print("\n=== 2. Testing create_connector Rejects Malicious URLs ===")

for url, label in [
    ("http://127.0.0.1:8000/mcp", "127.0.0.1"),
    ("http://169.254.169.254/latest/meta-data", "169.254.169.254"),
    ("http://10.0.0.5:8000/mcp", "10.0.0.5"),
    ("http://metadata.google.internal/mcp", "metadata.google.internal"),
]:
    res = client.post(
        "/api/mcp/connectors",
        headers=HEADERS,
        json={"name": f"Malicious {label}", "url": url, "campaign_id": "cmp_test"},
    )
    check(
        f"create_connector rejects {label}",
        res.status_code == 400 and ("Blocked" in res.text or "not permitted" in res.text or "restricted" in res.text),
        f"Status: {res.status_code}, Body: {res.text}",
    )

# Setup a clean test campaign in DB
conn = _get_conn()
test_campaign_id = "cmp_test_mcp_" + uuid.uuid4().hex[:6]
conn.execute(
    "INSERT INTO campaigns (id, name, role, status) VALUES (%s, %s, %s, 'draft')",
    (test_campaign_id, "Test MCP Campaign", "sales_1"),
)

# Create a valid connector pointing to a public URL (example.com resolves to public IP)
res_valid = client.post(
    "/api/mcp/connectors",
    headers=HEADERS,
    json={
        "name": "Valid External CRM",
        "url": "https://example.com/mcp",
        "campaign_id": test_campaign_id,
        "lead_tool": "get_new_leads",
        "secret": "test_shared_secret_123",
    },
)
check("create_connector accepts valid external URL", res_valid.status_code == 200, res_valid.text)
valid_connector_id = res_valid.json().get("connector_id")

print("\n=== 3. Testing test_connector & sync_connector Reject Malicious URLs ===")

# Create a connector row with an internal malicious URL directly in DB (simulating legacy or tampered row)
malicious_conn_id = "mcp_evil_" + uuid.uuid4().hex[:6]
conn.execute(
    "INSERT INTO mcp_connectors (id, name, provider, url, secret, lead_tool, enabled, last_sync_count, last_error, campaign_id) "
    "VALUES (%s, 'Evil Internal Connector', 'custom', 'http://169.254.169.254/latest/meta-data', 'sec123', 'get_leads', 1, 0, '', %s)",
    (malicious_conn_id, test_campaign_id),
)

# Test test_connector rejects it
res_test_malicious = client.post(
    f"/api/mcp/connectors/{malicious_conn_id}/test",
    headers=HEADERS,
)
check(
    "test_connector rejects malicious URL",
    res_test_malicious.status_code == 400 and "Blocked" in res_test_malicious.text,
    f"Status: {res_test_malicious.status_code}, Body: {res_test_malicious.text}",
)

# Test sync_connector rejects it
res_sync_malicious = client.post(
    f"/api/mcp/connectors/{malicious_conn_id}/sync",
    headers=HEADERS,
)
check(
    "sync_connector rejects malicious URL",
    res_sync_malicious.status_code == 400 and "Blocked" in res_sync_malicious.text,
    f"Status: {res_sync_malicious.status_code}, Body: {res_sync_malicious.text}",
)

print("\n=== 4. Testing Bidirectional Lead Sync with Mocked External Endpoints ===")

# Test 4A: Inbound Sync via sync_connector (AICall pulls leads from Mocked External MCP Server)
class MockTransport(httpx.AsyncBaseTransport):
    async def handle_async_request(self, request: httpx.Request) -> httpx.Response:
        data = json.loads(request.content.decode("utf-8"))
        method = data.get("method")
        req_id = data.get("id")

        if method == "initialize":
            resp_body = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "protocolVersion": "2024-11-05",
                    "capabilities": {"tools": {}},
                    "serverInfo": {"name": "MockExternalCRM", "version": "1.0.0"},
                },
            }
        elif method == "tools/list":
            resp_body = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "tools": [
                        {
                            "name": "get_new_leads",
                            "description": "Returns newly qualified leads from External CRM",
                            "inputSchema": {"type": "object"},
                        }
                    ]
                },
            }
        elif method == "tools/call":
            resp_body = {
                "jsonrpc": "2.0",
                "id": req_id,
                "result": {
                    "structuredContent": {
                        "leads": [
                            {
                                "name": "Alice Green",
                                "phone": "+19876543210",
                                "email": "alice.green@example.com",
                                "company": "Green Horizon LLC",
                            },
                            {
                                "name": "Bob Taylor",
                                "phone": "+19876543211",
                                "email": "bob.taylor@example.com",
                                "company": "Taylor Enterprises",
                            },
                        ]
                    }
                },
            }
        else:
            resp_body = {"jsonrpc": "2.0", "id": req_id, "error": {"code": -32601, "message": "Method not found"}}

        return httpx.Response(200, json=resp_body, request=request)

import api.routes.mcp as mcp_module

orig_async_client = httpx.AsyncClient

def mock_async_client(*args, **kwargs):
    kwargs["transport"] = MockTransport()
    return orig_async_client(*args, **kwargs)

mcp_module.httpx.AsyncClient = mock_async_client

try:
    # Test connector tool discovery
    res_test = client.post(f"/api/mcp/connectors/{valid_connector_id}/test", headers=HEADERS)
    check("test_connector returns tools from remote server", res_test.status_code == 200, res_test.text)
    tools = res_test.json().get("tools", [])
    check("test_connector discovered get_new_leads tool", any(t["name"] == "get_new_leads" for t in tools))

    # Test sync_connector pulling leads into campaign
    res_sync = client.post(f"/api/mcp/connectors/{valid_connector_id}/sync", headers=HEADERS)
    check("sync_connector executes successfully", res_sync.status_code == 200, res_sync.text)
    sync_data = res_sync.json()
    check("sync_connector imported 2 leads", sync_data.get("inserted") == 2, str(sync_data))

    # Verify leads exist in DB
    lead_rows = conn.execute(
        "SELECT name, phone, email, company, details FROM leads WHERE campaign_id = %s ORDER BY name ASC",
        (test_campaign_id,),
    ).fetchall()
    check("2 leads persisted in DB for campaign", len(lead_rows) >= 2, f"Found: {len(lead_rows)}")
    check(
        "Lead names match mocked external CRM",
        any(r["name"] == "Alice Green" for r in lead_rows) and any(r["name"] == "Bob Taylor" for r in lead_rows),
        str(lead_rows),
    )

    # Verify connector status updated in DB
    conn_row = conn.execute(
        "SELECT last_sync_count, last_error, last_sync_at FROM mcp_connectors WHERE id = %s",
        (valid_connector_id,),
    ).fetchone()
    check("mcp_connectors.last_sync_count updated to 2", conn_row["last_sync_count"] == 2)
    check("mcp_connectors.last_error is empty", conn_row["last_error"] == "")
    check("mcp_connectors.last_sync_at is set", bool(conn_row["last_sync_at"]))

finally:
    mcp_module.httpx.AsyncClient = orig_async_client

# Test 4B: Inbound Push via POST /api/mcp/inbound/leads (External CRM pushes leads into AICall)
res_push = client.post(
    "/api/mcp/inbound/leads",
    json={
        "connector_id": valid_connector_id,
        "secret": "test_shared_secret_123",
        "leads": [
            {
                "name": "Charlie Parker",
                "phone": "+19876543299",
                "email": "charlie@example.com",
                "company": "Birdland Jazz",
            }
        ],
    },
)
check("inbound_leads pushes lead with connector secret", res_push.status_code == 200, res_push.text)
check("inbound_leads inserted 1 lead", res_push.json().get("inserted") == 1, res_push.text)

# Test 4C: Outbound MCP Server (External CRM calling AICall's MCP server endpoints)
# External CRM calls POST /mcp tools/call -> aicall_list_leads
res_mcp_list = client.post(
    "/mcp",
    headers=HEADERS,
    json={
        "jsonrpc": "2.0",
        "id": 101,
        "method": "tools/call",
        "params": {
            "name": "aicall_list_leads",
            "arguments": {"campaign_id": test_campaign_id},
        },
    },
)
check("POST /mcp aicall_list_leads returns 200", res_mcp_list.status_code == 200, res_mcp_list.text)
rpc_res = res_mcp_list.json().get("result", {})
leads_returned = rpc_res.get("structuredContent", {}).get("leads", [])
check("aicall_list_leads returned at least 3 leads", len(leads_returned) >= 3, f"Got: {len(leads_returned)}")

# External CRM calls POST /mcp tools/call -> aicall_import_leads
res_mcp_import = client.post(
    "/mcp",
    headers=HEADERS,
    json={
        "jsonrpc": "2.0",
        "id": 102,
        "method": "tools/call",
        "params": {
            "name": "aicall_import_leads",
            "arguments": {
                "campaign_id": test_campaign_id,
                "leads": [
                    {
                        "name": "Diana Prince",
                        "phone": "+19876543288",
                        "email": "diana@themyscira.com",
                        "company": "Amazon Inc",
                    }
                ],
            },
        },
    },
)
check("POST /mcp aicall_import_leads returns 200", res_mcp_import.status_code == 200, res_mcp_import.text)
import_data = res_mcp_import.json().get("result", {}).get("structuredContent", {})
check("aicall_import_leads inserted 1 lead", import_data.get("inserted") == 1, str(import_data))

if __name__ == "__main__":
    print(f"\n==========================================")
    print(f"RESULTS: {len(PASSED)} PASSED, {len(FAILED)} FAILED")
    print(f"==========================================")
    if FAILED:
        sys.exit(1)
    sys.exit(0)
